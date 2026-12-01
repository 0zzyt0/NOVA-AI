"""Servidor local de la interfaz (solo 127.0.0.1, con contraseña aleatoria por sesión).

La ventana de Nova es una página web servida aquí y abierta en modo aplicación
de Microsoft Edge. Habla con Nova por:
  POST /api/call    {"fn": "...", "args": {...}}  -> {"ok": true, "data": ...}
  GET  /api/events  flujo en vivo (mensajes, estado, niveles de audio)
"""
from __future__ import annotations

import json
import logging
import os
import re
import queue
import secrets
import subprocess
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from core import i18n, sc_actions, survey, triggers, wake
from core.audio import list_devices
from core.config import (APP_DIR, COMMANDS_FILE, DATA_DIR, DEFAULTS, FINAL_PHRASE, LOG_FILE, PROVIDERS, VERSION,
                         is_installed)
from core.training import calibrate, check_exercise, check_phrase, extract_name
from core.gamelog import CATEGORIES
from core.overlay import RESOLUTIONS, list_monitors
from core.tts import PIPER_VOICES, list_edge_voices, piper_voices

log = logging.getLogger("nova.ui")
WEB = Path(__file__).resolve().parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".png": "image/png", ".ico": "image/x-icon", ".svg": "image/svg+xml",
         ".ogg": "audio/ogg", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".pdf": "application/pdf"}

# Ajustes que, al cambiar, necesitan hacer algo más que guardarse.
RELOAD_COMMANDS = {"teclas_juego_sync", "actionmaps_ruta", "comandos_auto_juego"}


class UIServer:
    def __init__(self, nova, overlay=None, session=None) -> None:
        self.nova = nova
        self.overlay = overlay
        self.session = session
        self._setup_samples: list[dict] = []  # ruido y volumen de voz medidos en el entrenamiento
        self._listen_lock = threading.Lock()
        self.update_skip = threading.Event()
        self._tr_busy = threading.Event()
        self.tr_reminder = False  # se calcula al arrancar: ¿toca el aviso trimestral de la traducción?
        nova.updater.on_progress = lambda ev: self.broadcast({"t": "upd", **ev})
        self.token = secrets.token_urlsafe(18)
        self._clients: list[queue.Queue] = []
        self._clients_lock = threading.Lock()
        self.last_client_seen = 0.0
        self.ever_connected = False
        # Últimos mensajes, para quien abra la ventana más tarde (y los de la sesión anterior).
        self._history: list[dict] = session.previous_chat() if session else []
        self._voices: list[str] | None = None
        self.on_shutdown = lambda: None
        self.on_hide = lambda: False  # 1.4: cerrar la ventana y seguir en la bandeja (lo pone nova.py)
        try:
            survey.ensure_clock(nova.settings)  # el aviso del cuestionario, 3 días después de estrenar versión
        except Exception:  # noqa: BLE001
            log.exception("Cuestionario")
        self.tray_ok = lambda: False
        self.httpd: ThreadingHTTPServer | None = None
        self.quiz_bridge = None  # puente con STAR CITIZEN QUIZ! (lo pone nova.py)
        nova.on_message = self._on_message
        nova.on_ui = self._on_ui
        nova.open_manual = self.api_open_manual
        self.stats_job: dict = {"activo": False}
        nova.on_status = lambda text: self.broadcast({"t": "status", "text": text})

    # ------------------------------------------------------------ eventos
    @property
    def clients(self) -> int:
        with self._clients_lock:
            return len(self._clients)

    def broadcast(self, ev: dict) -> None:
        with self._clients_lock:
            for q in self._clients:
                if q.qsize() < 500:
                    q.put(ev)

    def _on_message(self, who: str, text: str) -> None:
        ev = {"t": "msg", "who": who, "text": text, "ts": time.strftime("%H:%M:%S")}
        if who == self.nova.name:
            ev["ai"] = True  # mensaje de la IA (aunque luego le cambies el nombre)
        self._history = (self._history + [ev])[-80:]
        cabin = getattr(self.nova, "cabin", None)
        if cabin is not None:  # 2.1.7: copia de la sesión de Cabina (no se borra con 🧹)
            cabin.record(who, text, bool(ev.get("ai")), self.nova.name)
        if self.session:
            self.session.update(chat=self._history)
        self.broadcast(ev)

    def _on_ui(self, ev: dict) -> None:
        if ev.get("t") == "timers":
            ev = {"t": "timers", "lista": self.api_timers()}
        elif ev.get("t") == "estado_rsi":
            ev = {"t": "estado_rsi", **self.api_rsi_status()}
        self.broadcast(ev)

    def _ticker(self) -> None:
        while True:
            if self.clients:
                self.last_client_seen = time.time()
                mode, level, tint = self.nova.state()
                li = self.nova.listener
                mic = li.level if li else 0.0
                md = "reposo" if self.nova.asleep and not li else (li.health() if li else "cerrado")
                self.broadcast({"t": "lv", "mode": mode, "lvl": round(level, 3), "mic": round(mic, 3),
                                "md": md, "tint": tint, "paused": self.nova.paused, "sleep": self.nova.asleep})
            time.sleep(0.08)

    # ------------------------------------------------------------- arranque
    def start(self) -> str:
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # silencio en consola
                pass

            def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # noqa: N802
                path, _, query = self.path.partition("?")
                if path == "/api/events":
                    if f"token={server.token}" not in query:
                        return self._send(403, b"no", "text/plain")
                    return server._serve_events(self)
                if path in ("/", "/index.html"):
                    lang = i18n.norm(server.nova.settings.get("idioma"))
                    cat = json.dumps(i18n.client_catalog(lang), ensure_ascii=False).replace("</", "<\\/")
                    html = (WEB / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", server.token)
                    html = html.replace('"__LANG__"', json.dumps(lang)).replace("__I18N__", cat)
                    theme = server.nova.settings.get("tema", "cian")
                    if theme != "cian":  # v2.0: temas de color
                        from core.themes import recolor_html
                        html = recolor_html(html, theme).replace("<body", f'<body data-tema="{theme}"', 1)
                    return self._send(200, html.encode("utf-8"), TYPES[".html"])
                if path == "/overlay_logo.png":  # v2.0: el logo elegido para el overlay
                    from core.overlay import logo_path
                    f = logo_path(server.nova.settings)
                    return self._send(200, f.read_bytes(), TYPES.get(f.suffix.lower(), "image/png"))
                if path == "/overlay_logo_actual":  # 2.1.7: el que se ve ahora (animado o fijo, según los efectos)
                    from core.overlay import active_logo
                    f = active_logo(server.nova.settings)
                    return self._send(200, f.read_bytes(), TYPES.get(f.suffix.lower(), "image/png"))
                m = re.fullmatch(r"/logos/animados/([a-z_]+)\.webp", path)
                if m:  # 2.1.7: logos animados del overlay
                    from core.overlay import animated_path
                    f = animated_path(m.group(1))
                    if not f:
                        return self._send(404, b"", "text/plain")
                    return self._send(200, f.read_bytes(), "image/webp")
                if path in ("/logo.png", "/favicon.ico"):
                    f = APP_DIR / "recursos" / ("nova.png" if path == "/logo.png" else "nova.ico")
                elif path in ("/logos/made_by_the_community.png", "/logos/logo_0zzyt0.png"):
                    f = APP_DIR / "recursos" / path.rsplit("/", 1)[-1]
                elif re.fullmatch(r"/logos/(nucleo|onda|hexagono|radar|reticula)\.png", path):  # v2.0
                    f = APP_DIR / "recursos" / "logos" / path.rsplit("/", 1)[-1]
                elif re.fullmatch(r"/manual/(en|ca|fr|de)/?", path):  # v1.5: manual traducido con sus capturas
                    f = WEB / "manual" / path.strip("/").split("/")[1] / "index.html"
                    if not path.endswith("/"):
                        return self._send(302, b"", "text/plain", {"Location": path + "/"})
                elif path in ("/manual", "/manual/"):
                    f = WEB / "manual" / "index.html"
                    lang = i18n.norm(server.nova.settings.get("idioma"))
                    if lang != "es" and (WEB / "manual" / lang / "index.html").is_file():
                        return self._send(302, b"", "text/plain", {"Location": f"/manual/{lang}/"})
                    if lang != "es" and f.is_file():  # v1.3: el manual en tu idioma (traducido y guardado)
                        from core import manual_tr
                        cache = DATA_DIR / "cache"
                        if manual_tr.ensure(f, cache, lang):
                            f = manual_tr.cached(f, cache, lang) or f
                        else:
                            return self._send(200, manual_tr.waiting_page(f, lang).encode("utf-8"), TYPES[".html"])
                else:
                    f = (WEB / path.lstrip("/")).resolve()
                    if WEB.resolve() not in f.parents:
                        return self._send(404, b"", "text/plain")
                if not f.is_file():
                    return self._send(404, b"", "text/plain")
                theme = server.nova.settings.get("tema", "cian")
                if theme != "cian" and f.suffix == ".css" and f.parent == WEB.resolve():  # v2.0: la ventana con el tema elegido
                    from core.themes import recolor
                    return self._send(200, recolor(f.read_text(encoding="utf-8"), theme).encode("utf-8"), TYPES[".css"])
                return self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))

            def do_POST(self):  # noqa: N802
                if self.path != "/api/call" or self.headers.get("X-Nova-Token") != server.token:
                    return self._send(403, b"{}", "application/json")
                req = {}
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    req = json.loads(self.rfile.read(length) or b"{}")
                    data = server.call(req.get("fn", ""), req.get("args") or {})
                    out = {"ok": True, "data": data}
                except ValueError as e:  # aviso para el usuario («Primero pega el webhook…»): no es un fallo
                    log.info("API %s: %s", req.get("fn", "") if isinstance(req, dict) else "", e)
                    out = {"ok": False, "error": str(e)}
                except Exception as e:  # cualquier fallo vuelve a la ventana, nunca tumba a Nova
                    log.exception("API %s", self.path)
                    out = {"ok": False, "error": str(e)}
                self._send(200, json.dumps(out, ensure_ascii=False, default=str).encode("utf-8"), "application/json")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, daemon=True, name="ui-http").start()
        threading.Thread(target=self._ticker, daemon=True, name="ui-ticker").start()
        port = self.httpd.server_address[1]
        (DATA_DIR / "ui_puerto.txt").write_text(str(port), encoding="utf-8")
        log.info("Interfaz en http://127.0.0.1:%s/", port)
        return f"http://127.0.0.1:{port}/"

    def _serve_events(self, h: BaseHTTPRequestHandler) -> None:
        q: queue.Queue = queue.Queue()
        for ev in self._history:
            q.put(ev)
        with self._clients_lock:
            self._clients.append(q)
        self.ever_connected = True
        self.last_client_seen = time.time()
        try:
            h.send_response(200)
            h.send_header("Content-Type", "text/event-stream")
            h.send_header("Cache-Control", "no-store")
            h.send_header("Connection", "keep-alive")
            h.end_headers()
            while True:
                try:
                    ev = q.get(timeout=10)
                    h.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8"))
                except queue.Empty:
                    h.wfile.write(b": ping\n\n")
                h.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            with self._clients_lock:
                if q in self._clients:
                    self._clients.remove(q)
            self.last_client_seen = time.time()

    # ------------------------------------------------------------------ API
    def call(self, fn: str, args: dict):
        method = getattr(self, "api_" + fn, None)
        if not method:
            raise ValueError(f"Función desconocida: {fn}")
        return method(**args)

    def api_state(self) -> dict:
        n, s = self.nova, self.nova.settings
        return {
            "settings": {k: s.get(k) for k in DEFAULTS if k not in ("claves", "quiz_puente_clave")},
            "keys_set": {p: bool(s.key_for(p)) for p in PROVIDERS},
            "motores": self.api_engines(),
            "controles_preguntas": list(self.nova.controls.pending.values()),
            "providers": {k: {"nombre": v["nombre"], "modelos": v["modelos"], "url": v["clave_url"],
                              "oculto": bool(v.get("oculto"))} for k, v in PROVIDERS.items()},
            "piper_voices": piper_voices(i18n.norm(s.get("idioma"))),
            "ptt_text": triggers.pretty(s.get("ptt_tecla")),
            "stt": {"mode": n.stt.mode(), "status": n.stt.status},
            "game": {"status": n.gamelog.status, "location": n.gamelog.location, "ship": n.gamelog.ship,
                     "contracts": list(n.gamelog.contracts)},
            "telemetria": n.telemetry.info(),
            "arranque": {"comprobando": n.updater.running.is_set() and not self.update_skip.is_set(),
                         "informe": n.updater.report},
            "fuentes": self.api_sources(),
            "traduccion": self.api_translation_status(),
            "traduccion_aviso": self.tr_reminder,
            "overlay": self._overlay_info(),
            "resolutions": RESOLUTIONS,
            "monitors": [{"id": m["id"], "label": m["label"]} for m in list_monitors()],
            "event_categories": CATEGORIES,
            "final_phrase": FINAL_PHRASE,
            "history": self._history,
            "platform": sys.platform,
            "setup": self._setup_info(),
            "session": {"seccion": self.session.get("seccion") if self.session else None},
            "app": {"version": VERSION, "datos": str(DATA_DIR), "instalado": is_installed()},
            "name_warning": wake.name_warning(s.get("nombre_asistente")),
            "timers": self.api_timers(),
            "estado_rsi": self.api_rsi_status(),
            "actualizacion": self.nova.selfupdate.info(),
            "ahorro": self.api_savings(),
            "discord_last": self.nova.discord_last,
            "sfx_presets": self._sfx_presets(),
            "reposo": self.nova.asleep,
            "bandeja": bool(self.tray_ok()),
            "cuestionario": self.api_survey(),
        }

    # --- puente con STAR CITIZEN QUIZ! (core/quiz_bridge.py)
    def _bridge(self):
        if self.quiz_bridge is None:
            raise ValueError("El puente con STAR CITIZEN QUIZ! no está disponible")
        return self.quiz_bridge

    def api_quiz_bridge(self) -> dict:
        return self._bridge().status()

    def api_quiz_bridge_set(self, activo: bool, puerto: int | None = None) -> dict:
        return self._bridge().configure(bool(activo), puerto)

    def api_quiz_bridge_key(self, nueva: bool = False) -> dict:
        """La clave solo sale de NOVA cuando la pides (COPIAR o NUEVA CLAVE): la ventana puede salir en directo."""
        b = self._bridge()
        return {"clave": b.rotate_key() if nueva else b.key(), "estado": b.status()}

    def api_quiz_bridge_test(self) -> bool:
        self.nova.say_external(i18n.tr("Atención, ciudadanos. Aquí NOVA, presentadora del QUIZ! "
                                       "Enlace con el concurso preparado."))
        return True

    # --- cabina
    def api_send_text(self, text: str) -> bool:
        if text.strip():
            self.nova.submit_text(text.strip())
        return True

    def api_ptt(self, down: bool) -> bool:
        (self.nova._ptt_down if down else self.nova._ptt_up)()
        return True

    def api_stop_voice(self) -> bool:
        self.nova.tts.stop()
        return True

    def api_preview_voice(self) -> bool:
        return self.nova.preview_voice()

    # --- 2.1.6: copias de seguridad de los controles de Star Citizen y de NOVA
    def api_controls(self) -> dict:
        return self.nova.controls.status()

    def api_controls_backup(self, canal: str) -> dict:
        m = self.nova.controls.backup_now(canal)
        from core.controls_backup import summary_text

        return {"texto": i18n.tr("Copia hecha: {s}.", s=summary_text(m.get("resumen") or {})),
                "estado": self.nova.controls.status()}

    def api_controls_restore(self, canal: str, copia: str = "") -> dict:
        r = self.nova.controls.restore(canal, copia)
        r["estado"] = self.nova.controls.status()
        return r

    def api_controls_answer(self, id: str, respuesta: str) -> dict:  # noqa: A002
        r = self.nova.controls.answer(id, respuesta)
        r["estado"] = self.nova.controls.status()
        return r

    def api_controls_check(self) -> dict:
        self.nova.controls.check("manual")
        return self.nova.controls.status()

    def api_nova_backup_now(self) -> dict:
        from core.controls_backup import nova_backup

        path = nova_backup(self.nova.settings, "manual")
        return {"ruta": path, "texto": i18n.tr("Copia de NOVA guardada: {f}", f=Path(path).name)}

    # --- v2.0: copias de seguridad (exportar / importar)
    def _ps_dialog(self, kind: str, title: str, name: str = "") -> str:
        """Ventana de Windows para guardar o abrir una copia de NOVA. Devuelve la ruta o ''."""
        if sys.platform != "win32":
            return ""
        cls = "SaveFileDialog" if kind == "save" else "OpenFileDialog"
        script = ("Add-Type -AssemblyName System.Windows.Forms;"
                  f"$d = New-Object System.Windows.Forms.{cls};"
                  f"$d.Title = '{title.replace(chr(39), '')}';"
                  "$d.Filter = 'Copia de NOVA AI (*.novacopia)|*.novacopia|Zip (*.zip)|*.zip';"
                  "$d.InitialDirectory = [Environment]::GetFolderPath('MyDocuments');"
                  + (f"$d.FileName = '{name}';" if name else "") +
                  "$f = New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
                  "if ($d.ShowDialog($f) -eq 'OK') { [Console]::Out.Write($d.FileName) }")
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], capture_output=True,
                               text=True, timeout=300, creationflags=0x08000000)
            return (r.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    def api_backup_export(self, partes: list | None = None) -> dict:
        from core import backup

        self.nova.settings.save()
        name = time.strftime("NOVA_copia_%Y-%m-%d") + backup.EXT
        if sys.platform == "win32":
            dest = self._ps_dialog("save", i18n.tr("Guardar copia de NOVA AI"), name)
            if not dest:
                return {"cancelado": True}
        else:
            dest = str(DATA_DIR / "copias" / name)
        return backup.export(Path(dest), partes)

    def api_backup_pick(self) -> dict:
        from core import backup

        src = self._ps_dialog("open", i18n.tr("Abrir copia de NOVA AI"))
        if not src:
            return {"cancelado": True}
        info = backup.inspect(Path(src))
        info["ruta"] = src
        return info

    def api_backup_import(self, ruta: str, partes: list | None = None) -> dict:
        from core import backup

        r = backup.restore(Path(ruta), partes)
        n = self.nova
        if "ajustes" in r["partes"]:
            n.settings.load()
            own = DATA_DIR / "logo_overlay.png"
            if own.is_file():
                n.settings.set("overlay_logo_ruta", str(own))
            n.settings.save()
        if "comandos" in r["partes"]:
            try:
                n.reload_commands()
            except Exception:  # noqa: BLE001
                log.exception("recargar comandos")
        if "memoria" in r["partes"]:
            try:
                n.memory.load()
            except Exception:  # noqa: BLE001
                log.exception("recargar memoria")
        return r

    # --- v2.0: logos del overlay
    def api_overlay_logos(self) -> dict:
        from core.overlay import LOGOS

        s = self.nova.settings
        from core.overlay import ANIMATED, animated_path

        return {"logos": list(LOGOS), "actual": s.get("overlay_logo", "nova"), "propio": s.get("overlay_logo_ruta", ""),
                "animados": [a for a in ANIMATED if animated_path(a)], "animado": s.get("overlay_logo_animado", "fijo"),
                "efectos": s.get("efectos_nivel", "cine")}

    def api_pick_overlay_logo(self) -> dict:
        """Ventana de Windows para elegir tu propio PNG (fondo transparente) como logo del overlay."""
        s = self.nova.settings
        if sys.platform == "win32":
            script = ("Add-Type -AssemblyName System.Windows.Forms;"
                      "$d = New-Object System.Windows.Forms.OpenFileDialog;"
                      "$d.Title = 'Logo del overlay (PNG con fondo transparente)';"
                      "$d.Filter = 'Imagen PNG|*.png|WebP|*.webp';"
                      "$f = New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
                      "if ($d.ShowDialog($f) -eq 'OK') { [Console]::Out.Write($d.FileName) }")
            try:
                r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], capture_output=True,
                                   text=True, timeout=300, creationflags=0x08000000)
                path = (r.stdout or "").strip()
            except (OSError, subprocess.SubprocessError):
                path = ""
            if path:
                from PIL import Image

                try:  # se copia a los datos de NOVA (cuadrado, 512 px como mucho) por si mueves el original
                    im = Image.open(path).convert("RGBA")
                    side = max(im.size)
                    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
                    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
                    if side > 512:
                        sq = sq.resize((512, 512), Image.LANCZOS)
                    dest = DATA_DIR / "logo_overlay.png"
                    sq.save(dest)
                    s.set("overlay_logo_ruta", str(dest))
                    s.set("overlay_logo", "personal")
                except Exception as e:  # noqa: BLE001
                    raise ValueError(f"No he podido abrir esa imagen: {e}") from e
        return self.api_overlay_logos()

    # --- v2.0: temas de color
    def api_themes(self) -> dict:
        from core.themes import theme_list

        return {"temas": theme_list(), "actual": self.nova.settings.get("tema", "cian")}

    # --- v2.0: estilos de voz
    def api_voice_styles(self) -> dict:
        from core.voices import style_list

        lang = i18n.norm(self.nova.settings.get("idioma"))
        avail = self.api_voices()
        return {"estilos": style_list(lang, avail), "actual": self.nova.settings.get("tts_estilo") or ""}

    def api_voice_style(self, estilo: str, probar: bool = True) -> dict:
        from core.voices import apply_style

        lang = i18n.norm(self.nova.settings.get("idioma"))
        r = apply_style(self.nova.settings, estilo, lang, self.api_voices())
        if probar:
            self.nova.tts.stop()
            self.nova.preview_voice()
        return r

    # --- ajustes
    def api_set(self, key: str, value):
        if key not in DEFAULTS or key in ("claves", "quiz_puente", "quiz_puente_puerto", "quiz_puente_clave"):
            raise ValueError(f"Ajuste desconocido: {key}")  # el puente QUIZ! tiene sus propias funciones
        default = DEFAULTS[key]
        if isinstance(default, bool):
            value = bool(value)
        elif isinstance(default, int) and not isinstance(default, bool) and value is not None:
            value = int(float(value))
        elif isinstance(default, float) and value is not None:
            value = float(value)
        s, n = self.nova.settings, self.nova
        if key == "discord_webhook":
            from core import discord
            value = str(value or "").strip()
            if value and not discord.valid(value):
                raise ValueError("Ese enlace no es un webhook de Discord (https://discord.com/api/webhooks/…).")
        elif key == "overlay_prueba_segundos":
            value = max(1, min(int(value or 5), 30))
        elif key == "overlay_logo_animado":
            from core.overlay import ANIMATED
            value = value if value in ANIMATED else "fijo"
        elif key == "perfiles_nave":
            if not isinstance(value, dict):
                raise ValueError("Perfil de nave no válido")
            value = {str(k)[:80]: {c: bool(v) for c, v in (p or {}).items() if c in CATEGORIES}
                     for k, p in value.items() if isinstance(p, dict) and str(k).strip()}
        if key == "nombre_asistente":
            return wake.rename(s, str(value or ""))
        s.set(key, value)
        if key == "nombre_piloto" and value:
            n.memory.profile.set_field("nombre", str(value))  # v2.0.1: también en lo que sabe de ti
        if key in ("tts_voz_edge", "tts_velocidad", "tts_tono", "tts_efecto_radio", "tts_efecto", "tts_efecto_fuerza", "tts_motor"):
            s.set("tts_estilo", "")  # v2.0: retocada a mano = ya no es un estilo
        if key == "sensibilidad_vad" and n.listener:
            n.listener.vad.set_sensitivity(value)
        elif key == "dispositivo_entrada":
            if n.listener:
                try:
                    n.listener.restart()
                except Exception as e:
                    n.listener = None
                    raise ValueError(str(e))
            elif not n.asleep:  # en reposo se abrirá el elegido al despertar
                err = n.start_audio()
                if err:
                    raise ValueError(err)
        elif key in ("stt_modelo_local", "stt_motor"):
            n.stt.warm_up()
        elif key in ("ia_cadena", "ia_auto", "ia_orden", "ia_ollama"):
            n.brain.engines.reset()
        elif key in RELOAD_COMMANDS:
            n.reload_commands()
        return s.get(key)

    def api_set_key(self, provider: str, value: str) -> bool:
        if provider not in PROVIDERS:
            raise ValueError("Proveedor desconocido")
        claves = dict(self.nova.settings.get("claves"))
        claves[provider] = value.strip()
        self.nova.settings.set("claves", claves)
        # 1.3.2: si pones la clave de un proveedor que no está en tu cadena manual de motores, se añade al final
        chain = list(self.nova.settings.get("ia_cadena") or [])
        if (value.strip() and provider != "ollama" and len(chain) < 5
                and not any(e.get("proveedor") == provider for e in chain)):
            chain.append({"proveedor": provider, "modelo": PROVIDERS[provider]["modelos"][0]})
            self.nova.settings.set("ia_cadena", chain)
        if value.strip() and provider in (self.nova.settings.get("claves_fabrica_quitadas") or []):
            self.nova.settings.set("claves_fabrica_quitadas",
                                   [p for p in self.nova.settings.get("claves_fabrica_quitadas") if p != provider])
        self.nova.brain.engines.reset(provider)
        if provider == "groq":
            try:
                self.nova.stt.warm_up()  # el reconocimiento de voz también usa la clave de Groq
            except Exception:  # noqa: BLE001
                pass
        return bool(value.strip())

    # --- 2.1.5: motores de IA fáciles
    def api_engines(self) -> dict:
        """Semáforo de cada servicio de IA (se pide cada pocos segundos con la pestaña abierta)."""
        st = self.nova.brain.engines.status()
        st["claves"] = {p: bool(self.nova.settings.key_for(p)) for p in PROVIDERS}
        st["quitadas"] = list(self.nova.settings.get("claves_fabrica_quitadas") or [])
        return st

    def api_paste_key(self, value: str) -> dict:
        """Pegas una clave cualquiera: NOVA reconoce de qué servicio es, la guarda y la prueba."""
        from core.engines import detect_provider, provider_name
        key = re.sub(r"\s+", "", value or "").strip("'\"")
        if not key:
            raise ValueError("Pega una clave.")
        prov = detect_provider(key)
        if not prov:
            raise ValueError("No reconozco esta clave. Las de Gemini empiezan por «AIza» o «AQ.», las de Groq por «gsk_» "
                             "y las de OpenRouter por «sk-or-».")
        self.api_set_key(prov, key)
        res = self.nova.brain.test(prov)
        return {"proveedor": prov, "nombre": provider_name(prov), "ok": res.startswith("OK"), "texto": res,
                "estado": self.api_engines()}

    def api_engine_test(self, provider: str) -> dict:
        if provider not in PROVIDERS:
            raise ValueError("Proveedor desconocido")
        if not self.nova.settings.key_for(provider) and provider != "ollama":
            raise ValueError("Primero pega la clave.")
        self.nova.brain.engines.reset(provider)
        res = self.nova.brain.test(provider)
        return {"ok": res.startswith("OK"), "texto": res, "estado": self.api_engines()}

    def api_engines_reset(self) -> dict:
        """Vuelve a probar todos los motores ya, sin esperar a que acaben sus pausas."""
        self.nova.brain.engines.reset()
        return self.api_engines()

    def api_test_provider(self, provider: str, model: str) -> str:
        return self.nova.brain.test(provider, model)

    def api_list_models(self, provider: str) -> list[str]:
        return self.nova.brain.list_models(provider)

    def api_voices(self) -> list[str]:
        lang = i18n.norm(self.nova.settings.get("idioma"))
        if not isinstance(self._voices, dict):
            self._voices = {}
        if lang not in self._voices:
            self._voices[lang] = list_edge_voices(lang)
        return self._voices[lang]

    def api_devices(self) -> dict:
        ins, outs = list_devices()
        return {"inputs": ins, "outputs": outs}

    def api_assign_ptt(self) -> dict:
        ptt = self.nova.ptt
        if ptt:
            ptt.paused = True
        try:
            joys = ptt.joysticks if ptt else triggers.Joysticks()
            hit = triggers.capture_next_input(joys)
        finally:
            if ptt:
                ptt.paused = False
        if hit and hit["tipo"] == "tecla":
            self.nova.settings.set("ptt_tecla", hit["tecla"])
        elif hit:
            self.nova.settings.set("ptt_joystick", {"nombre": hit["nombre"], "boton": hit["boton"]})
        return {"hit": hit, "ptt_tecla": self.nova.settings.get("ptt_tecla"),
                "ptt_text": triggers.pretty(self.nova.settings.get("ptt_tecla")),
                "ptt_joystick": self.nova.settings.get("ptt_joystick")}

    def api_clear_joystick(self) -> bool:
        self.nova.settings.set("ptt_joystick", None)
        return True

    def api_status(self) -> dict:
        n = self.nova
        return {"stt": {"mode": n.stt.mode(), "status": n.stt.status},
                "game": {"status": n.gamelog.status, "location": n.gamelog.location, "ship": n.gamelog.ship,
                         "contracts": list(n.gamelog.contracts)},
                "telemetria": n.telemetry.info(),
                "overlay": self._overlay_info()}

    def _overlay_info(self) -> dict:
        return self.overlay.info() if self.overlay else {"status": "no disponible", "res": "", "source": ""}

    def api_pause(self, on: bool) -> bool:
        self.nova.set_paused(bool(on))
        return self.nova.paused

    # --- comandos
    def api_commands(self) -> dict:
        b = self.nova.commands
        return {"commands": b.as_list(), "sync": b.sync, "warnings": b.warnings, "hidden": b.hidden_commands()}

    def api_catalog(self) -> list[dict]:
        from core.commands import _lang, lang_overlay
        cats = lang_overlay(_lang()).get("categorias", {})
        rows = [{"id": k, "nombre": sc_actions.label(k), "tecla": v[1], "mantener": v[2],
                 "categoria": cats.get(v[4], v[4])} for k, v in sc_actions.CATALOG.items()]
        return sorted(rows, key=lambda r: (r["categoria"], r["nombre"]))

    def api_save_command(self, data: dict) -> dict:
        cmd = self.nova.commands.save_command(data)
        return {"id": cmd.id, **self.api_commands()}

    def api_delete_command(self, id: str) -> dict:  # noqa: A002
        self.nova.commands.delete_command(id)
        return self.api_commands()

    def api_restore_command(self, id: str) -> dict:  # noqa: A002
        self.nova.commands.restore_command(id)
        return self.api_commands()

    def api_sync_keys(self) -> dict:
        self.nova.reload_commands()
        return self.api_commands()

    def api_test_command(self, data: dict, delay: float = 3.0) -> bool:
        """Prueba un comando (guardado o del editor) tras una cuenta atrás, para que te dé tiempo a ir al juego."""
        from core.commands import Command

        cmd = Command(id="prueba", nombre=data.get("nombre") or "Prueba", acciones=data.get("acciones") or [])

        def run():
            time.sleep(max(0.0, min(float(delay), 10.0)))
            result = self.nova.commands.execute(cmd)
            self._on_message("sistema", f"⚙ Prueba: {result}")
        threading.Thread(target=run, daemon=True).start()
        return True

    # --- memoria · v2.0.1: lo que sabe de ti, en un archivo de texto
    def api_memory(self) -> dict:
        pr = self.nova.memory.profile
        if not pr.exists():
            pr.ensure(self.nova.settings.get("nombre_piloto") or "")
        try:
            mt = pr.path.stat().st_mtime
        except OSError:
            mt = 0
        return {"texto": pr.read(), "ruta": str(pr.path), "cambiado": mt,
                "naves": len(pr.items("naves")), "misiones": len(pr.items("misiones")),
                "planos": len(pr.items("planos")), "otros": len(pr.items("otros"))}

    def api_memory_save(self, texto: str) -> dict:
        self.nova.memory.profile.save_text(str(texto or ""))
        return self.api_memory()

    def api_memory_open(self) -> bool:
        pr = self.nova.memory.profile
        if not pr.exists():
            pr.ensure(self.nova.settings.get("nombre_piloto") or "")
        if sys.platform == "win32":
            os.startfile(str(pr.path))  # noqa: S606 — se abre con el Bloc de notas (o el editor de .txt)
        return True

    def api_forget(self, text: str) -> dict:
        self.nova.memory.forget(text)
        return self.api_memory()

    def api_clear_facts(self) -> dict:
        self.nova.memory.profile.reset(self.nova.settings.get("nombre_piloto") or "")
        return self.api_memory()

    def api_clear_chat(self) -> bool:
        """🧹 Limpiar transmisiones: vacía la cabina (la memoria de Nova y la bitácora no se tocan)."""
        self._history = []
        if self.session:
            self.session.update(chat=[])
            self.session.save()
        self.broadcast({"t": "chat_limpio"})
        return True

    # --- v1.1: temporizadores, estado de RSI, estadísticas y Discord
    def api_timers(self) -> list[dict]:
        out = []
        for t in self.nova.timers.active():
            out.append({"id": t["id"], "motivo": t["motivo"], "lugar": t["lugar"], "tipo": t["tipo"],
                        "inicio": t["inicio"], "fin": t["fin"], "queda": max(0, round(t["queda"])),
                        "hora": time.strftime("%H:%M", time.localtime(t["fin"])),
                        "dia": time.strftime("%d/%m", time.localtime(t["fin"]))})
        return out

    def api_timer_add(self, minutos: float, motivo: str, lugar: str = "", tipo: str = "general") -> list[dict]:
        t = self.nova.timers.add(float(minutos), str(motivo or "")[:120], str(lugar or "")[:80], str(tipo or "general"))
        self.nova._timer_added(t)
        return self.api_timers()

    def api_timer_cancel(self, id: str) -> list[dict]:  # noqa: A002
        self.nova.timers.cancel(str(id))
        return self.api_timers()

    def api_rsi_status(self, refrescar: bool = False) -> dict:
        sc = self.nova.status_check
        if refrescar:
            sc.run()
        st = sc.last or {}
        return {"comprobado": sc.when, "ok": st.get("ok"), "componentes": st.get("componentes") or {},
                "avisos": st.get("avisos") or [], "error": st.get("error", ""), "texto": sc.text() if st else ""}

    def api_stats(self) -> dict:
        st = self.nova.stats
        try:
            self.nova.diary.flush()
        except Exception:
            log.exception("Diario")
        return {"semanas": st.weeks(10), "total": st.totals(None), "mes": st.totals(30),
                "recalculando": self.stats_job}

    def _log_backups(self) -> list[Path]:
        from core.gamelog import find_game_log
        g = self.nova.gamelog.path or find_game_log()
        if not g:
            return []
        folder = Path(g).parent / "logbackups"
        files = sorted(folder.glob("*.log"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
        return files[-400:]

    def api_stats_rebuild(self) -> dict:
        if self.stats_job.get("activo"):
            return self.stats_job
        files = self._log_backups()
        if not files:
            raise ValueError("No encuentro la carpeta logbackups junto a tu Game.log.")
        self.stats_job = {"activo": True, "hecho": 0, "total": len(files), "nuevas": 0}

        def progress(i: int, n: int) -> None:
            self.stats_job.update(hecho=i, total=n)
            self.broadcast({"t": "stats_job", **self.stats_job})

        def work() -> None:
            try:
                added = self.nova.stats.rebuild(files, self.nova.settings, progress)
                self.stats_job.update(activo=False, nuevas=added)
            except Exception as e:
                log.exception("Recalcular estadísticas")
                self.stats_job.update(activo=False, error=str(e))
            self.broadcast({"t": "stats_job", **self.stats_job})
        threading.Thread(target=work, daemon=True, name="estadisticas").start()
        return self.stats_job

    def api_discord_test(self) -> str:
        """Manda una ficha de ejemplo con el mismo formato que las de verdad (así se prueba todo el camino)."""
        from core import extras
        from core.rsi import Citizen, Org
        url = self.nova.settings.get("discord_webhook")
        if not url:
            raise ValueError("Primero pega el webhook del canal.")
        c = Citizen(apodo_juego="Kaelen Voss (EJEMPLO)", handle="Nebula_Rider", expediente="#4872210",
                    alta="Mar 14, 2019", idiomas="Spanish, Portuguese",
                    org=Org(sid="ORIONVG", nombre="Orión Vanguard", rango="Navegante", miembros="245",
                            etiquetas=["PMC", "Casual"]))
        st = dict(self.nova.settings.data)
        st["discord_enviar_jugadores"] = True
        sent = extras.send_player_to_discord(_Dict(st), c)
        self.nova.discord_last = {"ok": sent.startswith("📨"), "texto": sent, "hora": time.time(), "jugador": "prueba"}
        self.nova.on_ui({"t": "discord", **self.nova.discord_last})
        if not sent.startswith("📨"):
            raise ValueError(sent.lstrip("⚠ ").replace("No pude mandarla a Discord: ", ""))
        return "Ficha de ejemplo enviada al canal"

    # --- v1.2: hologramas
    def _holo_png(self, card) -> str:
        import base64
        from core import holo
        from core.overlay import _hex
        holo.set_weight(self.nova.settings.get("holo_letra", "gruesa"))
        holo.set_model(self.nova.settings.get("holo_modelo", "clasico"))
        png = holo.preview_png(card, _hex(self.nova.settings.get("overlay_color")), 0.9)
        return "data:image/png;base64," + base64.b64encode(png).decode()

    def api_holo_preview(self) -> dict:
        card = self.nova.last_holo
        return {"png": self._holo_png(card) if card else "", "status": self.nova.holo.status}

    def _sample_card(self, tipo: str):
        from core import holo
        from core.rsi import Citizen, Org
        from core.verseguide import Body, Place
        n = self.nova
        if tipo.startswith("alerta:"):  # 2.1.1: alerta de telemetría de ejemplo (2.1.2: y estado, salto, tren, contrato)
            from core.gamelog import GameEvent
            from core.telemetry import ALERT_HOLO, HOLO_KINDS, holo_card, status_card
            kind = tipo.split(":", 1)[1]
            tel = n.telemetry
            live = tel.live()
            demo = {
                "actor": {"health": 0.82, "thirst": 0.09, "hunger": 0.22, "oxygen": 0.18, "player": "Nebula_Rider",
                          "location": "Stanton › microTech › New Babbage",
                          "contract": {"titulo": "Entrega urgente en Levski", "de": "Covalex Shipping",
                                       "objetivo": "Recoge la carga y llévala al hangar 04", "hechos": 2, "total": 5,
                                       "fin": time.time() + 262}},
                "vehicle": {"label": "Drake Cutlass Black", "health": 0.41, "shields": 0.0, "hydrogen": 0.16,
                            "quantum": 0.12, "annunciators": {"cool": "MAJOR_FLASHING", "pwr": "MINOR_ON"},
                            "speed": 38, "radar_alt": 46, "vsi": -3.4, "gear": "RETRACTED", "landed": False,
                            "qt": {"state": "TRAVELING", "dest": "Levski", "eta": 95, "dist": 4.2e9}},
                "weapons": {"contramedidas": {"señuelos": 12, "ruido": 6}}}
            snap = tel.snap if live else demo
            note = "Con tus valores en directo" if live else "Ejemplo con valores ficticios"
            if kind == "estado":
                return status_card(snap), note
            if kind not in HOLO_KINDS:
                kind = "hidrogeno_bajo"
            cat = ""
            if kind in ALERT_HOLO:
                src = ALERT_HOLO[kind][3]
                cat = "cuerpo" if src and src[0] == "actor" else "sistemas"
            ev = GameEvent(kind, "", cat, time.time(), {"x": "refrigeración" if kind == "averia_grave" else None,
                                                         "nave": "Drake Cutlass Black", "eta": 240}, False)
            card = holo_card(ev, snap, None)
            if card is None:  # en directo pero sin salto, tren o contrato ahora mismo: el ejemplo
                card, note = holo_card(ev, demo, None), "Ejemplo con valores ficticios"
            return card, note
        if tipo in ("jugador", "recompensa"):
            c = Citizen(apodo_juego="Kaelen Voss", handle="Nebula_Rider", expediente="#4872210", alta="Mar 14, 2019",
                        idiomas="Spanish, Portuguese", org=Org(sid="ORIONVG", nombre="Orión Vanguard", rango="Navegante",
                                                               miembros="245", etiquetas=["PMC", "Casual"]))
            return holo.card_player(c, "recompensa" if tipo == "recompensa" else "consulta"), \
                "Ejemplo con un jugador ficticio"
        try:  # Daymar de verseguide.com (si hay conexión) para ver un ejemplo real, ya traducido
            b = n.vg.body("STANTON", "2B")
            tex = n._texture(b)
            if tipo == "lugar":
                p = next((x for x in b.lugares if x.tipo == "underground" and not x.oculto and x.descripcion), None) \
                    or next((x for x in b.lugares if not x.oculto), b.lugares[0])
                n._translate(b, p)
                return holo.card_place(b, p, tex), "Ejemplo real de verseguide.com"
            n._translate(b)
            return holo.card_body(b, tex), "Ejemplo real de verseguide.com"
        except Exception:
            b = Body(sistema="STANTON", codigo="2B", nombre="Daymar", designacion="Stanton 2b", tipo="Planetary Moon",
                     subtipo="Planetary Moon", radio_km=295, gravedad_g=0.36, dia_h=2.5, peligro=4, economia=2, poblacion=1,
                     descripcion=i18n.tr("Ejemplo sin conexión: la ficha real se descarga de verseguide.com."),
                     color=[0.9, 0.8, 0.6], lugares=[Place("Security Post Prashad", "underground", "security-post",
                                                           temp_media=41, temp_min=22, temp_max=60)])
            if tipo == "lugar":
                return holo.card_place(b, b.lugares[0]), "Sin conexión con verseguide.com: ejemplo de muestra"
            return holo.card_body(b), "Sin conexión con verseguide.com: ejemplo de muestra"

    def api_holo_test(self, tipo: str = "jugador") -> dict:
        card, nota = self._sample_card(str(tipo))
        if card.kind != "jugador" and self.nova.settings.get("holo_traducir", True) and card.desc \
                and re.search(r"\b(the|and|of|is|this|with)\b", card.desc):
            nota += " · la descripción sigue en inglés: comprueba que tu motor de IA responde (Inteligencia)"
        self.nova._show_holo(card, force=True)
        if self.nova.holo.status not in ("activo", "inactivo"):
            nota += f" · overlay: {self.nova.holo.status}"
        return {"png": self._holo_png(card), "nota": nota}

    def api_sfx_test(self, nombre: str = "holo_on") -> bool:
        self.nova.play_sfx(str(nombre), force=True)
        return True

    # --- v1.2.2: sonidos propios, chat del juego y ahorro de tokens
    @staticmethod
    def _sfx_presets() -> dict:
        from core import sfx
        return sfx.presets()

    def api_sfx_upload(self, evento: str, nombre: str, datos: str) -> dict:
        """Un audio tuyo (WAV, MP3, OGG o FLAC, máx. 4 MB) para encender, apagar o la alerta."""
        import base64

        from core import sfx
        key = self.nova.SFX_KEYS.get(evento)
        if not key:
            raise ValueError("Sonido desconocido")
        ext = Path(nombre or "").suffix.lower()
        if ext not in sfx.CUSTOM_EXT:
            raise ValueError("Usa un archivo WAV, MP3, OGG o FLAC")
        raw = base64.b64decode(datos.split(",", 1)[-1], validate=False)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError("El archivo es demasiado grande (máximo 4 MB)")
        folder = DATA_DIR / "sonidos"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f"{evento}.*"):
            old.unlink(missing_ok=True)
        dest = folder / f"{evento}{ext}"
        dest.write_bytes(raw)
        try:
            data = sfx.decode_file(dest)
        except ValueError:
            dest.unlink(missing_ok=True)
            raise
        s = self.nova.settings
        s.set(key + "_archivo", str(dest))
        s.set(key + "_nombre", Path(nombre).name[:80])
        s.set(key, "archivo")
        self.nova.play_sfx(evento, force=True)
        return {"valor": "archivo", "segundos": round(len(data) / sfx.RATE, 1), "nombre": Path(nombre).name}

    def api_chat_test(self, texto: str, enviar: bool = False) -> dict:
        from core import gamechat
        texto = gamechat.clean(texto)
        if not texto:
            raise ValueError("Escribe un mensaje")
        target = self.nova.settings.get("chat_idioma", "en") or "en"
        tr, motor = self.nova.translator.translate(texto, target, "es")
        if not tr:
            raise ValueError("No pude traducirlo (sin conexión con Google Translate ni con la IA)")
        if enviar:
            def later() -> None:
                time.sleep(5)  # tiempo para volver al juego
                self.nova._chat_type(texto, gamechat.clean(tr), motor)
            threading.Thread(target=later, daemon=True, name="chat-prueba").start()
        return {"traduccion": tr, "motor": motor}

    def api_savings(self) -> dict:
        n = self.nova
        d = dict(n.savings.data)
        d.update(total=n.savings.total(), respuestas=n.answers.count(), traducciones=n.translator.count(),
                 recientes=n.answers.recent(12))
        return d

    # --- v1.2.2: Diccionario de consultas
    def api_dictionary_info(self) -> dict:
        d = self.nova.dictionary
        d.load()
        groups = d.groups_count()
        learned = sum(1 for e in d.entries.values() if e.source in ("internet", "ia", "wiki"))
        edited = sum(1 for e in d.entries.values() if e.source == "tú")
        return {"existe": d.exists(), "ruta": str(d.path), "entradas": len(d.entries), "grupos": groups,
                "aprendidas": learned, "editadas": edited,
                "tamano_kb": round(d.path.stat().st_size / 1024) if d.exists() else 0}

    def api_dictionary_search(self, consulta: str) -> dict:
        from core import dictionary as D
        e, fam = self.nova.dictionary.find(str(consulta or ""))
        if e is None and not fam:
            return {"texto": "", "encontrado": False}
        return {"texto": D.card_text(e, fam), "encontrado": True}

    def api_dictionary_open(self) -> bool:
        d = self.nova.dictionary
        if not d.exists():
            d.save()
        if sys.platform == "win32":
            os.startfile(str(d.path))  # noqa: S606 — se abre con el Bloc de notas (o el editor de .txt)
        return True

    def api_dictionary_refresh(self) -> int:
        return self.nova._dictionary_refresh(force=True)

    def api_answers_clear(self) -> int:
        return self.nova.answers.clear()

    def api_translations_clear(self) -> int:
        return self.nova.translator.clear()

    def api_holo_hide(self) -> bool:
        self.nova.holo.dismiss()
        return True

    # --- v1.3: actualizaciones del programa
    def api_update_info(self) -> dict:
        return self.nova.selfupdate.info()

    def api_update_check(self) -> dict:
        from core.selfupdate import is_dev_copy
        if is_dev_copy():
            raise ValueError("Esta es una copia de desarrollo (git): no se actualiza sola.")
        self.nova.selfupdate.check()
        return self.nova.selfupdate.info()

    def api_update_choice(self, eleccion: str) -> str:
        if eleccion not in ("ahora", "no", "al_cerrar"):
            raise ValueError("Opción no válida")
        return self.nova.update_choice(eleccion)

    def api_clear_history(self) -> bool:
        self.nova.memory.clear_history()
        self._history = []
        if self.session:
            self.session.update(chat=[])
            self.session.save()
        return True

    # --- sesión: dónde lo dejaste
    def api_ui_state(self, seccion: str | None = None, ventana: dict | None = None) -> bool:
        if not self.session:
            return False
        if seccion:
            self.session.update(seccion=str(seccion)[:20])
        if isinstance(ventana, dict):
            self.session.update(ventana={k: int(ventana.get(k) or 0) for k in ("x", "y", "w", "h")})
        return True

    # --- nombre: lo que ha aprendido de cómo lo pronuncias
    def api_forget_variants(self) -> list:
        self.nova.settings.set("nombre_variantes", [])
        return []

    # --- configuración inicial y entrenamiento del oído
    def _phrases(self) -> list[str]:
        """Frases del entrenamiento: las tuyas si las cambiaste; si no, 3 al azar sobre Star Citizen
        (se eligen al empezar la configuración y no cambian hasta la siguiente)."""
        from core.training import OLD_DEFAULT_PHRASES, random_phrases
        s = self.nova.settings
        name, pilot = s.get("nombre_asistente"), s.get("nombre_piloto") or s.get("tratamiento")
        frases = s.get("frases_entrenamiento") or []
        if not frases or frases == OLD_DEFAULT_PHRASES:
            if not getattr(self, "_random_phrases", None):
                self._random_phrases = random_phrases()
            frases = self._random_phrases
        return [f.replace("{nombre}", name).replace("{piloto}", pilot) for f in frases][:6]

    def _setup_info(self) -> dict:
        s, n = self.nova.settings, self.nova
        return {"done": bool(s.get("asistente_completado")), "nombre": s.get("nombre_asistente"),
                "piloto": s.get("nombre_piloto"), "tratamiento": s.get("tratamiento"),
                "variantes": s.get("nombre_variantes"), "frases": self._phrases(),
                "mic": bool(n.listener and n.listener.ok), "stt": {"mode": n.stt.mode(), "status": n.stt.status},
                "keys": {p: bool(s.key_for(p)) for p in ("groq", "gemini", "openrouter")},
                "aviso": wake.name_warning(s.get("nombre_asistente"))}

    def api_setup_begin(self) -> dict:
        self.nova.training = True
        self.nova.tts.stop()
        self._setup_samples = []
        return self._setup_info()

    def api_setup_say(self, text: str) -> bool:
        n = self.nova
        n.tts.stop()
        n._spoken.append((time.time(), wake.simplify(text)))
        n.tts.say(text)
        return True

    def api_setup_check_name(self, nombre: str) -> str:
        return wake.name_warning(nombre)

    def api_setup_save(self, piloto: str, nombre: str, tratamiento: str = "") -> dict:
        s = self.nova.settings
        s.set("nombre_piloto", " ".join((piloto or "").split())[:40], save=False)
        self.nova.memory.profile.set_field("nombre", s.get("nombre_piloto"))  # v2.0.1
        if tratamiento.strip():
            s.set("tratamiento", tratamiento.strip()[:30], save=False)
        wake.rename(s, nombre)
        return self._setup_info()

    def api_setup_listen(self, kind: str, index: int = 0) -> dict:
        """Graba una respuesta y la califica: ✓ (ok) o ✗. kind: piloto | ia | ejercicio | frase"""
        n, s = self.nova, self.nova.settings
        if not n.listener:
            return {"ok": False, "heard": "", "diag": "cerrado",
                    "note": "No puedo abrir el micrófono. Elige otro en la lista del paso 1 o revisa que esté conectado y activado en Windows. También puedes escribir la respuesta."}
        if not self._listen_lock.acquire(blocking=False):
            return {"ok": False, "heard": "", "note": "Ya te estoy escuchando."}
        try:
            t0 = time.time()
            while (n.tts.speaking or n.tts.busy()) and time.time() - t0 < 20:
                time.sleep(0.1)  # que termine de hablar antes de escucharte
            time.sleep(0.3)
            self.broadcast({"t": "setup", "phase": "listening"})
            audio, stats = n.listener.capture()
            if audio is None:
                return {"ok": False, "heard": "", "note": self._mic_note(stats), "diag": stats.get("diag", "")}
            self._setup_samples.append(stats)
            self.broadcast({"t": "setup", "phase": "processing"})
            heard = n.stt.transcribe(audio)
        finally:
            self._listen_lock.release()
        name = s.get("nombre_asistente")
        names = wake.wake_names(s)
        if kind in ("piloto", "ia"):
            value, ok = extract_name(heard, kind)
            if ok:
                note = f"Te he entendido: {value}." if kind == "piloto" else f"Me llamaré {value}."
                return {"ok": True, "heard": heard, "value": value, "note": note,
                        "aviso": wake.name_warning(value) if kind == "ia" else ""}
            return {"ok": False, "heard": heard, "value": value,
                    "note": "No te he entendido bien. Repite o escríbelo en la casilla." if heard
                    else "No te he entendido nada. Repite o escríbelo en la casilla."}
        if kind == "ejercicio":
            r = check_exercise(heard, name, names)
        else:
            phrases = self._phrases()
            r = check_phrase(heard, phrases[max(0, min(int(index), len(phrases) - 1))], name, names)
        if r.get("learn"):
            r["learned"] = wake.add_variant(s, r["learn"])
        r["heard"] = heard
        r["variantes"] = s.get("nombre_variantes")
        return r

    def _mic_note(self, stats: dict) -> str:
        """Explica por qué no se oyó nada y, si la voz llega muy floja, sube la ganancia sola."""
        s = self.nova.settings
        d = stats.get("diag", "")
        if d == "silenciado":
            return "Tienes el micrófono silenciado con el botón MUTE del medidor (lateral izquierdo). Quítalo y repite."
        if d == "sin_audio":
            return "Este micrófono no me envía sonido. Elige otro en la lista del paso 1 o revisa que esté conectado."
        if d == "silencio":
            return ("Tu micrófono me llega en silencio total. Suele ser el botón de silencio de los auriculares "
                    "(muchos encienden una luz roja) o que Windows no deja usar el micrófono a las aplicaciones de "
                    "escritorio: Configuración › Privacidad y seguridad › Micrófono.")
        if d == "bajo":
            g = float(s.get("ganancia_mic") or 1.0)
            if g < 8.0:
                pico = max(float(stats.get("pico") or 0.0), 1e-4)
                s.set("ganancia_mic", round(min(8.0, max(g * 2.0, g * 0.03 / pico)), 1))
                log.info("Voz muy floja en el entrenamiento: ganancia %.1f → %.1f", g, s.get("ganancia_mic"))
                return ("Te oigo muy bajo, así que he subido la ganancia del micrófono. Repite, por favor. Si sigue "
                        "igual, sube su volumen en Windows: Sonido › Grabación › Propiedades › Niveles.")
            return ("Te oigo muy bajo incluso con la ganancia al máximo. Sube el volumen del micrófono en Windows "
                    "(Sonido › Grabación › Propiedades › Niveles) o acércatelo a la boca.")
        return "No he oído nada. Comprueba que el medidor se mueve al hablar y habla un poco más alto."

    def api_mic_status(self) -> dict:
        li = self.nova.listener
        asleep = self.nova.asleep and not li
        return {"ok": bool(li and li.ok) or asleep, "dispositivo": li.device_text if li else "",
                "reserva": bool(li and li.fallback),
                "estado": "reposo" if asleep else (li.health() if li else "cerrado"),
                "ganancia": self.nova.settings.get("ganancia_mic"),
                "silenciado": bool(self.nova.settings.get("microfono_silenciado")),
                "elegido": self.nova.settings.get("dispositivo_entrada") or ""}

    def api_setup_finish(self) -> dict:
        self._random_phrases = None  # la próxima configuración tendrá frases nuevas al azar
        n, s = self.nova, self.nova.settings
        # voz muy floja (auriculares inalámbricos, micrófonos lejos de la boca): sube la ganancia
        # para que la voz quede hacia -28 dBFS, y recalcula las medidas con esa ganancia
        voice = sorted(x["voz"] for x in self._setup_samples if x.get("voz"))
        if len(voice) >= 2 and voice[len(voice) // 2] < 0.02:
            g0 = float(s.get("ganancia_mic") or 1.0)
            g = round(min(8.0, g0 * 0.04 / max(voice[len(voice) // 2], 1e-4)), 1)
            if g > g0:
                s.set("ganancia_mic", g, save=False)
                k = g / g0
                self._setup_samples = [{**x, "voz": x.get("voz", 0) * k, "ruido": x.get("ruido", 0) * k}
                                       for x in self._setup_samples]
                log.info("Ganancia del micrófono ajustada a x%.1f", g)
        sens = calibrate(self._setup_samples)
        if sens is not None:
            s.set("sensibilidad_vad", sens, save=False)
            if n.listener:
                n.listener.vad.set_sensitivity(sens)
        s.set("asistente_completado", True)
        n.training = False
        pilot = s.get("nombre_piloto") or s.get("tratamiento")
        n.on_message("sistema", f"✓ Configuración completada · {n.name} reconoce su nombre en tu voz.")
        key = triggers.pretty(s.get("ptt_tecla"))
        n._say(f"Configuración completada. Un placer, {pilot}. A partir de ahora respondo al nombre de {n.name}. "
               f"Mantenga {key} para hablarme, o diga «{n.name}» y su orden.")
        return {"sensibilidad": sens, "ganancia": s.get("ganancia_mic"), **self._setup_info()}

    def api_setup_close(self) -> bool:
        """Cerrar la ventana de configuración sin terminar (solo si ya se había hecho antes)."""
        self.nova.training = False
        return True

    # --- overlay y varios
    def api_overlay_test(self, segundos: float | None = None) -> str:
        """«Probar en pantalla»: el tiempo lo eliges tú (1–30 s; por defecto, el de Vista previa)."""
        if not self.overlay:
            return "no disponible"
        try:
            secs = float(segundos if segundos is not None else self.nova.settings.get("overlay_prueba_segundos", 5))
        except (TypeError, ValueError):
            secs = 5.0
        self.overlay.test(max(1.0, min(secs, 30.0)))
        return self.overlay.status

    # --- traducción al español (0zzyt0) en la carpeta LIVE
    def _live(self):
        from core import translation as T
        dirs = T.find_live_dirs(self.nova.settings, self.nova.gamelog.path)
        return dirs[0] if dirs else None, dirs

    def api_translation_status(self) -> dict:
        from core import translation as T
        live, dirs = self._live()
        st = T.status(self.nova.settings, live)
        st["carpetas"] = [str(d) for d in dirs]
        st["instalando"] = self._tr_busy.is_set()
        st["preguntar"] = bool(self.nova.settings.get("traduccion_preguntar"))
        return st

    def api_pick_folder(self, titulo: str = "Elige la carpeta de Star Citizen") -> str:
        """Ventana de Windows para elegir carpeta. Devuelve la ruta o ''."""
        if sys.platform != "win32":
            return ""
        script = ("Add-Type -AssemblyName System.Windows.Forms;"
                  "$d = New-Object System.Windows.Forms.FolderBrowserDialog;"
                  f"$d.Description = '{titulo.replace(chr(39), '')}';"
                  "$d.ShowNewFolderButton = $false;"
                  "$f = New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
                  "if ($d.ShowDialog($f) -eq 'OK') { [Console]::Out.Write($d.SelectedPath) }")
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], capture_output=True,
                               text=True, timeout=300, creationflags=0x08000000)
            path = (r.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            return ""
        if path:
            self.nova.settings.set("juego_carpeta", path)
        return path

    # --- v2.0: el Game.log en el primer inicio
    def api_gamelog_info(self) -> dict:
        """Qué Game.log uso: el elegido por el jugador o el que encuentro solo."""
        from core.gamelog import find_game_log, game_log_in

        s = self.nova.settings
        custom = (s.get("gamelog_ruta") or "").strip()
        if custom:
            return {"ruta": custom, "existe": Path(custom).is_file(), "elegido": True}
        found = self.nova.gamelog.path or game_log_in(s.get("juego_carpeta") or "") or find_game_log()
        return {"ruta": str(found) if found else "", "existe": bool(found), "elegido": False}

    def api_pick_gamelog(self, limpiar: bool = False) -> dict:
        """Ventana de Windows para elegir el Game.log (o volver a buscarlo solo)."""
        s = self.nova.settings
        if limpiar:
            s.set("gamelog_ruta", "")
            return self.api_gamelog_info()
        if sys.platform != "win32":
            return self.api_gamelog_info()
        script = ("Add-Type -AssemblyName System.Windows.Forms;"
                  "$d = New-Object System.Windows.Forms.OpenFileDialog;"
                  "$d.Title = 'Game.log de Star Citizen';"
                  "$d.Filter = 'Game.log|Game.log|Registros (*.log)|*.log';"
                  "$f = New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
                  "if ($d.ShowDialog($f) -eq 'OK') { [Console]::Out.Write($d.FileName) }")
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], capture_output=True,
                               text=True, timeout=300, creationflags=0x08000000)
            path = (r.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            path = ""
        if path:
            s.set("gamelog_ruta", path)
        return self.api_gamelog_info()

    # --- empezar de cero
    def api_reset_all(self, conservar_claves: bool = True, conservar_comandos: bool = True) -> bool:
        """Borra todo lo aprendido del jugador y vuelve a la configuración inicial."""
        import shutil

        from core.config import SESSION_FILE
        from core.diary import DIARY_DIR
        n = self.nova
        n.tts.stop()
        n.training = True
        n.memory.wipe()
        if self.session:
            self.session.data = {}
            self.session.dirty = False
            try:
                SESSION_FILE.unlink()
            except OSError:
                pass
        self._history = []
        n.diary.reset(None)
        n.diary.file = None
        shutil.rmtree(DIARY_DIR, ignore_errors=True)
        cabin = getattr(self.nova, "cabin", None)
        if cabin is not None:  # 2.1.7: la copia de la Cabina también se va (y no se vuelve a escribir al cerrar)
            with cabin._lock:
                cabin.lines, cabin.talk, cabin.dirty = [], 0, False
        if not conservar_comandos:
            try:
                n.commands.reset_personal()
            except Exception:
                log.exception("Borrando comandos personales")
        n.settings.reset(keep_keys=bool(conservar_claves))
        if n.listener:
            n.listener.vad.set_sensitivity(n.settings.get("sensibilidad_vad"))
        log.info("Datos del jugador borrados: empezamos de cero")
        self.broadcast({"t": "reset"})
        return True

    # --- fuentes de datos (páginas de consulta) y diario de la sesión
    def api_sources(self) -> dict:
        n = self.nova
        return {"paginas": n.updater.overview(), "enciclopedia": n.knowledge.summary(),
                "comprobando": n.updater.running.is_set(),
                "globalini": {"ruta": str(n.gamelog.text.path or ""), "idioma": n.gamelog.text.language,
                              "textos": len(n.gamelog.text.entries), "reglas": len(n.gamelog.text.rules)}}

    def api_motherlode_test(self, clave: str = "") -> dict:
        """2.0.3: prueba la clave de Motherlode (cryon.rocks) con /api/public/v1/me."""
        from core.motherlode import MotherlodeError
        if clave is not None and str(clave).strip():
            self.nova.settings.set("motherlode_clave", str(clave).strip())
        try:
            return self.nova.tools.motherlode().test()
        except MotherlodeError as e:
            return {"ok": False, "texto": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "texto": f"No responde: {e}"}

    # --- 2.1: telemetría en directo del juego
    def api_telemetry_status(self) -> dict:
        from core import telemetry_setup
        n = self.nova
        st = telemetry_setup.status(n.settings, n.gamelog)
        st["lector"] = n.telemetry.info()
        return st

    def api_telemetry_enable(self, on: bool = True) -> dict:
        """Botón ACTIVAR / DESACTIVAR: user.cfg de cada canal y la variable de entorno (para la 4.10)."""
        from core import telemetry_setup
        n = self.nova
        res = telemetry_setup.enable(n.settings, n.gamelog, bool(on))
        if on:
            n.settings.set("telemetria_activa", True)
        n.telemetry.restart()
        log.info("Telemetría %s: %s", "activada" if on else "desactivada", res.get("mensaje"))
        res["lector"] = n.telemetry.info()
        return res

    def api_telemetry_install(self) -> dict:
        """Instala el componente gRPC (grpcio + protobuf) en el entorno de NOVA."""
        from core import telemetry_setup
        res = telemetry_setup.install_component()
        self.nova.telemetry.restart()
        return res

    def api_telemetry_sample(self) -> dict:
        """Guarda el último fotograma (para comparar con el HUD o enviarlo si algo no cuadra)."""
        tel = self.nova.telemetry
        frame = tel.last_frame_raw
        if frame is None:
            return {"ok": False, "texto": i18n.tr("Todavía no ha llegado ningún dato del juego.")}
        try:
            from google.protobuf.json_format import MessageToDict
            raw = MessageToDict(frame, preserving_proto_field_name=True)
        except Exception as e:  # noqa: BLE001
            raw = {"error": str(e)}
        folder = DATA_DIR / "telemetria"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"muestra_{time.strftime('%Y%m%d_%H%M%S')}.json"
        path.write_text(json.dumps({"build": tel.build, "canal": tel.channel, "fotograma": raw, "estado": tel.snap},
                                   ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        if sys.platform == "win32":
            try:
                subprocess.Popen(["explorer", "/select,", str(path)])
            except OSError:
                pass
        return {"ok": True, "texto": i18n.tr("Guardada en {p}", p=path)}

    def api_sources_check(self) -> list[dict]:
        """Comprueba (sin abrir el navegador) que cada página de consulta responde desde este PC."""
        from core import sources_check
        res = sources_check.run()
        bad = [r["nombre"] for r in res if not r["ok"]]
        log.info("Comprobación de páginas: %s", "todo bien" if not bad else "fallan " + ", ".join(bad))
        return res

    def api_update_now(self) -> bool:
        if self.nova.updater.running.is_set():
            return False
        threading.Thread(target=self.nova.updater.run, daemon=True, name="actualizar").start()
        return True

    def api_update_skip(self) -> bool:
        """«Continuar sin esperar»: Nova arranca y la comprobación sigue en segundo plano."""
        self.update_skip.set()
        return True

    def api_kb_search(self, q: str) -> list[dict]:
        from core.knowledge import KIND_LABEL
        src = {"juego": "textos del juego", "scmdb": "scmdb.net", "uex": "UEX Corp"}
        docs = self.nova.knowledge.search(str(q)[:200], k=8) if self.nova.knowledge.docs else []
        return [{"titulo": d.title, "texto": d.text[:400], "tipo": KIND_LABEL.get(d.kind, d.kind),
                 "fuente": src.get(d.source, d.source)} for d in docs]

    def api_cabin_last(self) -> dict:
        """2.1.7: la copia de la última sesión de Cabina (la de la sesión anterior hasta que hables en esta)."""
        from core.cabin import read_last
        return read_last(max_chars=60000)

    def api_open_cabin(self) -> bool:
        from core.cabin import CABIN_FILE
        cabin = getattr(self.nova, "cabin", None)
        if cabin is not None:
            cabin.save()
        if not CABIN_FILE.is_file():
            raise ValueError("Todavía no hay ninguna sesión de Cabina guardada: se guarda al cerrar NOVA AI.")
        if sys.platform == "win32":
            subprocess.Popen(["notepad.exe", str(CABIN_FILE)], creationflags=0x08000000)
        return True

    def api_diary(self) -> dict:
        d = self.nova.diary
        return {"resumen": d.summary_text(), "estado": d.state(), "archivos": d.recent_files(12)}

    def api_open_diary(self, nombre: str = "") -> bool:
        from core.diary import DIARY_DIR
        if nombre == "carpeta":
            target = DIARY_DIR
        else:
            target = DIARY_DIR / Path(nombre).name if nombre else (self.nova.diary.file or DIARY_DIR)
        if not Path(target).exists():
            DIARY_DIR.mkdir(parents=True, exist_ok=True)
            target = DIARY_DIR
        if sys.platform == "win32":
            os.startfile(str(target))  # noqa: S606
        return True

    def api_open(self, what: str) -> bool:
        from core.controls_backup import safe_root
        from core.knowledge import KNOW_DIR
        copies = safe_root(self.nova.settings)
        target = {"log": LOG_FILE, "comandos": COMMANDS_FILE, "datos": DATA_DIR, "conocimiento": KNOW_DIR,
                  "actionmaps": Path(self.nova.commands.sync.get("ruta") or DATA_DIR),
                  "copias_controles": copies / "Controles", "copias_nova": copies / "NOVA"}.get(what)
        if what in ("conocimiento", "copias_controles", "copias_nova") and target:
            target.mkdir(parents=True, exist_ok=True)
        if not target:
            raise ValueError("Nada que abrir")
        if sys.platform == "win32":
            if what == "actionmaps" and target.is_file():
                subprocess.Popen(["explorer", "/select,", str(target)])
            else:
                os.startfile(str(target))  # noqa: S606
        return True

    # ------------------------------------------------------------ v1.3: idiomas
    def api_languages(self) -> dict:
        s = self.nova.settings
        return {"idioma": i18n.norm(s.get("idioma")), "elegido": bool(s.get("idioma_elegido")),
                "sistema": i18n.detect_windows(),
                "lista": [{"codigo": c, "nombre": d["nombre"]} for c, d in i18n.LANGS.items()],
                "voces": i18n.EDGE_VOICES, "tratamientos": {c: d["tratamientos"] for c, d in i18n.LANGS.items()}}

    def api_set_language(self, idioma: str) -> dict:
        """Cambia el idioma de toda la app: ventana, voz de Nova, lo que entiende y sus comandos."""
        n, s = self.nova, self.nova.settings
        new = i18n.norm(idioma)
        old = i18n.norm(s.get("idioma"))
        changes = i18n.apply_language(s, new, old)
        s.set("idioma_elegido", True, save=False)
        s.save()
        i18n.set_lang(new)
        self._random_phrases = None  # frases de entrenamiento en el idioma nuevo
        try:
            n.on_language()
        except Exception:  # noqa: BLE001
            log.exception("cambio de idioma")
        log.info("Idioma: %s → %s (%s)", old, new, changes)
        if new != "es" and (WEB / "manual" / "index.html").exists():  # el manual se va traduciendo ya
            try:
                from core import manual_tr
                manual_tr.ensure(WEB / "manual" / "index.html", DATA_DIR / "cache", new)
            except Exception:  # noqa: BLE001
                log.exception("Manual")
        return {"idioma": new, "recargar": new != old, "cambios": changes}

    def api_globalini_info(self) -> dict:
        from core import translation as TR
        s = self.nova.settings
        lives = TR.find_live_dirs(s, self.nova.gamelog.path)
        live = lives[0] if lives else None
        lang = i18n.norm(s.get("idioma"))
        return {"propio": s.get("globalini_propio") or "", "propio_idioma": s.get("globalini_propio_idioma") or "",
                "live": str(live) if live else "", "idioma_juego": TR.read_cfg_language(live) if live else "",
                "huecos": list(TR.GAME_LANG_CODES), "hueco": i18n.GAME_LANG.get(lang, "english")}

    def api_globalini_install(self, nombre: str, datos: str, hueco: str = "") -> dict:
        """«Add your language global.ini [HERE]»: lo instala en el juego con copia, user.cfg y lo usa Nova."""
        import base64

        from core import translation as TR
        if not str(nombre or "").lower().endswith(".ini"):
            raise ValueError("Elige un archivo global.ini")
        raw = base64.b64decode(datos.split(",", 1)[-1], validate=False)
        s = self.nova.settings
        lives = TR.find_live_dirs(s, self.nova.gamelog.path)
        if not lives:
            raise ValueError("No encuentro la carpeta de Star Citizen. Indícala en «Carpeta de Star Citizen».")
        hueco = hueco or i18n.GAME_LANG.get(i18n.norm(s.get("idioma")), "english")
        res = TR.install_custom_ini(raw, lives[0], hueco, s)
        try:
            self.nova.gamelog.load_texts(force=True)
        except Exception:  # noqa: BLE001
            log.exception("recargar global.ini")
        return res

    def api_globalini_undo(self) -> dict:
        from core import translation as TR
        res = TR.uninstall_custom_ini(self.nova.settings)
        try:
            self.nova.gamelog.load_texts(force=True)
        except Exception:  # noqa: BLE001
            log.exception("recargar global.ini")
        return res

    def api_open_manual(self) -> str:
        """El manual de NOVA AI (versión web, dentro del programa) en el navegador de Windows."""
        port = self.httpd.server_address[1] if getattr(self, "httpd", None) else 0
        url = f"http://127.0.0.1:{port}/manual/"
        if not (WEB / "manual" / "index.html").exists():
            raise ValueError("El manual no está en la carpeta del programa. Reinstala NOVA AI.")
        if sys.platform == "win32":
            os.startfile(url)  # noqa: S606 — el navegador predeterminado
        else:
            import webbrowser
            webbrowser.open(url)
        return url

    # --- 1.4: modo reposo y bandeja
    def api_sleep(self, on: bool) -> bool:
        """Botón «Modo reposo» / «Despertar» (cabina y bandeja). Devuelve si queda en reposo."""
        if on:
            self.nova.sleep()
        else:
            self.nova.wake()
        return self.nova.asleep

    def api_to_tray(self) -> bool:
        """Cierra la ventana y Nova sigue en la bandeja. False si no hay icono en la bandeja."""
        return bool(self.on_hide())

    # --- 1.4: cuestionario anónimo
    def api_survey(self) -> dict:
        s = self.nova.settings
        return {"disponible": survey.available(), "aviso": survey.due(s), "estado": s.get("cuestionario_estado"),
                "preguntas": list(survey.QUESTIONS), "max": survey.IDEA_MAX}

    def api_survey_send(self, respuestas: dict, idea: str = "") -> str:
        msg = survey.send(respuestas, idea, i18n.norm(self.nova.settings.get("idioma")))
        survey.sent(self.nova.settings)
        log.info("Cuestionario enviado")
        return msg

    def api_survey_later(self, recordar: bool) -> dict:
        survey.later(self.nova.settings, bool(recordar))
        return self.api_survey()

    def api_shutdown(self) -> bool:
        threading.Thread(target=self.on_shutdown, daemon=True, name="apagado").start()
        return True


class _Dict(dict):
    """Ajustes sueltos con la misma forma que Settings (get con valor por defecto)."""

    def get(self, key, default=None):
        return dict.get(self, key, default if default is not None else DEFAULTS.get(key))
