"""Puente con STAR CITIZEN QUIZ! (NOVA como presentadora del concurso).

STAR CITIZEN QUIZ! es la aplicación de concursos y sorteos del canal. Con este puente le pasa a NOVA frases
YA ESCRITAS («Pregunta 3 de 20…», «¡Respuesta correcta: la B!») y NOVA solo las dice en voz alta.

Lo que el puente NO hace, a propósito:
- No pasa nada a la IA: el texto va directo a la voz. Ni el chat de Twitch ni QUIZ! pueden darle órdenes a NOVA.
- No ejecuta comandos, no pulsa teclas, no lee ni devuelve datos de NOVA (memoria, ajustes, claves…).
- No decide nada del concurso: QUIZ! funciona igual con NOVA cerrada (usa sus propias frases en pantalla).

Seguridad:
- Solo escucha en 127.0.0.1 (este PC), en un puerto fijo configurable (2957 de fábrica) y apagado de fábrica.
- Cada petición lleva la clave de emparejamiento (Authorization: Bearer …). La clave la genera NOVA; se copia
  una vez en QUIZ! y no viaja en las copias de seguridad.
- Rechaza a los navegadores (cabecera Origin o Sec-Fetch-*) y las cabeceras Host que no sean este PC
  (protege del «DNS rebinding»): una página web no puede hacer hablar a NOVA.
- Límites: cuerpo de 4 KB, frases de 400 caracteres, 20 frases por minuto, identificadores repetidos ignorados
  y bloqueo temporal tras varios intentos con la clave mal.
"""
from __future__ import annotations

import collections
import hmac
import json
import logging
import re
import secrets
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

log = logging.getLogger("nova.quiz")

PROTOCOL = 1
DEFAULT_PORT = 2957
MAX_BODY = 4096
MAX_TEXT = 400
RATE_BURST = 6  # frases seguidas como máximo…
RATE_PER_MIN = 20  # …y 20 por minuto de media
FAIL_LIMIT = 10  # intentos con la clave mal en un minuto antes de bloquear
FAIL_BLOCK_S = 60
ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
KIND_RE = re.compile(r"^[a-z0-9_]{1,32}$")
CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]")


def new_key() -> str:
    """Clave de emparejamiento: 32 bytes aleatorios (43 caracteres)."""
    return secrets.token_urlsafe(32)


def clean_text(text: object) -> str:
    """Texto que se puede decir: sin caracteres de control ni invisibles, espacios normalizados."""
    if not isinstance(text, str):
        return ""
    t = CTRL_RE.sub(" ", text)
    return re.sub(r"\s+", " ", t).strip()


def parse_say(raw: bytes) -> tuple[str, str, str]:
    """Valida el cuerpo de /decir. Devuelve (id, tipo, texto) o lanza ValueError con el motivo."""
    try:
        req = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError("JSON no válido") from e
    if not isinstance(req, dict):
        raise ValueError("Se esperaba un objeto")
    if req.get("v") != PROTOCOL:
        raise ValueError("Versión de protocolo no compatible")
    rid = req.get("id")
    if not isinstance(rid, str) or not ID_RE.match(rid):
        raise ValueError("Identificador no válido")
    kind = req.get("tipo", "frase")
    if not isinstance(kind, str) or not KIND_RE.match(kind):
        raise ValueError("Tipo no válido")
    raw_text = req.get("texto")
    if not isinstance(raw_text, str) or len(raw_text) > MAX_TEXT:
        raise ValueError(f"El texto debe tener como máximo {MAX_TEXT} caracteres")
    text = clean_text(raw_text)
    if not text:
        raise ValueError("Texto vacío")
    return rid, kind, text


class RateLimiter:
    """Cubo de fichas: RATE_BURST seguidas y RATE_PER_MIN por minuto."""

    def __init__(self, burst: int = RATE_BURST, per_min: int = RATE_PER_MIN, clock: Callable[[], float] = time.monotonic):
        self.burst, self.rate, self.clock = burst, per_min / 60.0, clock
        self.tokens, self.last = float(burst), clock()

    def take(self) -> bool:
        now = self.clock()
        self.tokens = min(self.burst, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # en Windows, SO_REUSEADDR dejaría a otro programa compartir el puerto

    def server_bind(self) -> None:
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class QuizBridge:
    """Servidor local del puente. `speak(texto)` dice la frase; `silence()` calla; `speaking()` → bool."""

    def __init__(self, settings, speak: Callable[[str], None], silence: Callable[[], None],
                 speaking: Callable[[], bool], version: str = "",
                 speak_with_gain: Callable[[str, float], None] | None = None) -> None:
        self.settings = settings
        self.speak, self.silence, self.speaking = speak, silence, speaking
        self.version = version
        self.speak_with_gain = speak_with_gain
        self._lock = threading.Lock()
        self._httpd: _Server | None = None
        self._port = 0
        self.error = ""
        self.last_at = 0.0
        self.last_kind = ""
        self.said = 0
        self.rejected = 0
        self._seen: collections.OrderedDict[str, None] = collections.OrderedDict()
        self._limiter = RateLimiter()
        self._fails: collections.deque[float] = collections.deque()
        self._blocked_until = 0.0

    # ------------------------------------------------------------ ajustes
    @property
    def enabled(self) -> bool:
        return bool(self.settings.get("quiz_puente", False))

    @property
    def port(self) -> int:
        try:
            p = int(self.settings.get("quiz_puente_puerto", DEFAULT_PORT) or DEFAULT_PORT)
        except (TypeError, ValueError):
            p = DEFAULT_PORT
        return p if 1024 <= p <= 65535 else DEFAULT_PORT

    def key(self) -> str:
        k = str(self.settings.get("quiz_puente_clave", "") or "")
        if len(k) < 32:
            k = new_key()
            self.settings.set("quiz_puente_clave", k)
        return k

    def rotate_key(self) -> str:
        """Clave nueva: QUIZ! deja de poder hablar hasta que se pegue la nueva."""
        k = new_key()
        self.settings.set("quiz_puente_clave", k)
        return k

    def configure(self, enabled: bool, port: int | None = None) -> dict:
        if port is not None:
            port = int(port)
            if not 1024 <= port <= 65535:
                raise ValueError("El puerto debe estar entre 1024 y 65535")
            self.settings.set("quiz_puente_puerto", port, save=False)
        self.settings.set("quiz_puente", bool(enabled))
        self.apply()
        return self.status()

    # ------------------------------------------------------------ servidor
    def apply(self) -> None:
        """Arranca, para o cambia de puerto según los ajustes."""
        with self._lock:
            want = self.port if self.enabled else 0
            if self._httpd and self._port == want:
                return
            self._close_locked()
            self.error = ""
            if not want:
                return
            self.key()  # que exista antes de escuchar
            try:
                httpd = _Server(("127.0.0.1", want), self._handler())
            except OSError as e:
                self.error = f"No se pudo abrir el puerto {want}: ¿lo está usando otro programa?"  # traducible: patrón {p}
                log.warning("Puente QUIZ!: puerto %s: %s", want, e)
                return
            self._httpd, self._port = httpd, want
            threading.Thread(target=httpd.serve_forever, daemon=True, name="quiz-bridge").start()
            log.info("Puente QUIZ! escuchando en 127.0.0.1:%s", want)

    def close(self) -> None:
        with self._lock:
            self._close_locked()

    def _close_locked(self) -> None:
        if self._httpd:
            httpd, self._httpd, self._port = self._httpd, None, 0
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:  # noqa: BLE001
                log.debug("Cerrando el puente", exc_info=True)

    @property
    def listening(self) -> bool:
        return self._httpd is not None

    def status(self) -> dict:
        return {"activo": self.enabled, "puerto": self.port, "escuchando": self.listening, "error": self.error,
                "frases": self.said, "rechazadas": self.rejected, "ultimo": self.last_at, "ultimo_tipo": self.last_kind,
                "clave_lista": len(str(self.settings.get("quiz_puente_clave", "") or "")) >= 32}

    # ------------------------------------------------------------ peticiones
    def _auth_ok(self, header: str | None) -> bool:
        now = time.monotonic()
        if now < self._blocked_until:
            return False
        given = (header or "")[7:] if (header or "").startswith("Bearer ") else ""
        if given and hmac.compare_digest(given.encode("utf-8"), self.key().encode("utf-8")):
            return True
        self._fails.append(now)
        while self._fails and now - self._fails[0] > 60:
            self._fails.popleft()
        if len(self._fails) >= FAIL_LIMIT:
            self._blocked_until = now + FAIL_BLOCK_S
            self._fails.clear()
            log.warning("Puente QUIZ!: demasiados intentos con la clave mal; bloqueado %s s", FAIL_BLOCK_S)
        return False

    def _seen_before(self, rid: str) -> bool:
        if rid in self._seen:
            return True
        self._seen[rid] = None
        while len(self._seen) > 256:
            self._seen.popitem(last=False)
        return False

    def handle(self, method: str, path: str, headers, body: bytes) -> tuple[int, dict]:
        """Lógica de una petición, sin sockets (así se puede probar). Devuelve (código, respuesta)."""
        if headers.get("Origin") is not None or any(k.lower().startswith("sec-fetch-") for k in headers.keys()):
            return 403, {"ok": False, "error": "Solo para aplicaciones de este PC"}
        host = (headers.get("Host") or "").lower()
        if host not in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"):
            return 403, {"ok": False, "error": "Host no permitido"}
        with self._lock:
            authorized = self._auth_ok(headers.get("Authorization"))
            if not authorized:
                self.rejected += 1
        if not authorized:
            return 401, {"ok": False, "error": "Clave de emparejamiento incorrecta"}
        if method == "GET" and path == "/quiz/v1/estado":
            return 200, {"ok": True, "protocolo": PROTOCOL, "app": "NOVA AI", "version": self.version,
                         "hablando": bool(self.speaking()), "volumen_frase": self.speak_with_gain is not None}
        if method != "POST" or path not in ("/quiz/v1/decir", "/quiz/v1/callar"):
            return 404, {"ok": False, "error": "No existe"}
        if (headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            return 415, {"ok": False, "error": "Se esperaba application/json"}
        if path == "/quiz/v1/callar":
            self.silence()
            return 200, {"ok": True}
        try:
            rid, kind, text = parse_say(body)
            volume = json.loads(body.decode('utf-8')).get('volumen', 100)
            if type(volume) is not int or not 0 <= volume <= 100:
                raise ValueError('Volumen no válido')
            if volume != 100 and self.speak_with_gain is None:
                raise ValueError('Volumen individual no disponible')
        except ValueError as e:
            self.rejected += 1
            return 400, {"ok": False, "error": str(e)}
        with self._lock:
            if self._seen_before(rid):
                return 200, {"ok": True, "repetida": True}
            if not self._limiter.take():
                self._seen.pop(rid, None)  # que se pueda reintentar más tarde
                self.rejected += 1
                return 429, {"ok": False, "error": "Demasiadas frases seguidas"}
            self.said += 1
            self.last_at, self.last_kind = time.time(), kind
        if self.speak_with_gain is not None:
            self.speak_with_gain(text, volume / 100.0)
        else:
            self.speak(text)
        return 202, {"ok": True}

    def _handler(self):
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = 5  # nadie se queda la conexión abierta sin mandar nada
            server_version = "NOVA-Quiz"
            sys_version = ""

            def log_message(self, *a):  # silencio en consola
                pass

            def _reply(self, code: int, data: dict) -> None:
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            def _serve(self, method: str) -> None:
                body = b""
                if method == "POST":
                    try:
                        length = int(self.headers.get("Content-Length") or 0)
                    except ValueError:
                        length = -1
                    if length < 0 or length > MAX_BODY:
                        self.close_connection = True
                        return self._reply(413, {"ok": False, "error": "Petición demasiado grande"})
                    body = self.rfile.read(length)
                try:
                    code, data = bridge.handle(method, self.path, self.headers, body)
                except Exception:  # noqa: BLE001  nunca tumba a NOVA
                    log.exception("Puente QUIZ!")
                    code, data = 500, {"ok": False, "error": "Error interno"}
                self._reply(code, data)

            def do_GET(self):  # noqa: N802
                self._serve("GET")

            def do_POST(self):  # noqa: N802
                self._serve("POST")

            def _no(self):
                self.close_connection = True
                self._reply(405, {"ok": False, "error": "Método no permitido"})

            do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = _no  # noqa: N815

        return Handler
