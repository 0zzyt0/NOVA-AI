"""Pruebas del puente con STAR CITIZEN QUIZ! (core/quiz_bridge.py).

Solo biblioteca estándar:  python -m unittest discover -s tests
"""
from __future__ import annotations

import http.client
import json
import socket
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import quiz_bridge as qb  # noqa: E402


class FakeSettings:
    def __init__(self, **kw) -> None:
        self.data = dict(kw)
        self.saves = 0

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value, save=True):
        self.data[key] = value
        if save:
            self.saves += 1


class Rig:
    def __init__(self, **settings) -> None:
        self.said: list[str] = []
        self.silenced = 0
        self.settings = FakeSettings(**settings)
        self.bridge = qb.QuizBridge(self.settings, speak=self.said.append, silence=self._silence,
                                    speaking=lambda: False, version="9.9")

    def _silence(self) -> None:
        self.silenced += 1

    def headers(self, **extra) -> dict:
        h = {"Host": f"127.0.0.1:{self.bridge.port}", "Authorization": "Bearer " + self.bridge.key(),
             "Content-Type": "application/json"}
        h.update(extra)
        return {k: v for k, v in h.items() if v is not None}

    def say(self, text="Hola, ciudadanos", rid="e1", **extra):
        body = json.dumps({"v": 1, "id": rid, "tipo": "pregunta", "texto": text}).encode()
        return self.bridge.handle("POST", "/quiz/v1/decir", self.headers(**extra), body)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class HandleTests(unittest.TestCase):
    def test_key_is_generated_and_long(self):
        r = Rig()
        k = r.bridge.key()
        self.assertGreaterEqual(len(k), 40)
        self.assertEqual(k, r.bridge.key())
        self.assertNotEqual(k, r.bridge.rotate_key())

    def test_says_valid_text(self):
        r = Rig()
        code, data = r.say("Pregunta 1 de 20")
        self.assertEqual(code, 202)
        self.assertTrue(data["ok"])
        self.assertEqual(r.said, ["Pregunta 1 de 20"])
        self.assertEqual(r.bridge.status()["frases"], 1)

    def test_wrong_or_missing_key(self):
        r = Rig()
        self.assertEqual(r.say(Authorization="Bearer nope")[0], 401)
        self.assertEqual(r.say(Authorization=None)[0], 401)
        self.assertEqual(r.said, [])

    def test_blocks_after_many_failures(self):
        r = Rig()
        for _ in range(qb.FAIL_LIMIT):
            r.say(Authorization="Bearer mal")
        self.assertEqual(r.say()[0], 401)  # bloqueado aunque ahora la clave sea buena

    def test_rejects_browsers_and_foreign_hosts(self):
        r = Rig()
        self.assertEqual(r.say(Origin="https://evil.example")[0], 403)
        self.assertEqual(r.say(**{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(r.say(Host="evil.example:2957")[0], 403)
        self.assertEqual(r.say(Host="localhost:2957")[0], 202)
        self.assertEqual(r.said, ["Hola, ciudadanos"])

    def test_validates_body(self):
        r = Rig()
        h = r.headers()
        bad = [b"no json", b"[]", json.dumps({"v": 2, "id": "a", "texto": "x"}).encode(),
               json.dumps({"v": 1, "id": "con espacios", "texto": "x"}).encode(),
               json.dumps({"v": 1, "id": "a", "texto": "x" * (qb.MAX_TEXT + 1)}).encode(),
               json.dumps({"v": 1, "id": "a", "texto": "\u0000\u200b  "}).encode(),
               json.dumps({"v": 1, "id": "a", "tipo": "<script>", "texto": "x"}).encode()]
        for body in bad:
            self.assertEqual(r.bridge.handle("POST", "/quiz/v1/decir", h, body)[0], 400, body)
        self.assertEqual(r.bridge.handle("POST", "/quiz/v1/decir", r.headers(**{"Content-Type": "text/plain"}),
                                         b"{}")[0], 415)
        self.assertEqual(r.said, [])

    def test_cleans_control_characters(self):
        r = Rig()
        r.say("Hola\u202e\n\tciudadanos\u0007")
        self.assertEqual(r.said, ["Hola ciudadanos"])

    def test_duplicate_ids_are_spoken_once(self):
        r = Rig()
        self.assertEqual(r.say(rid="x")[0], 202)
        code, data = r.say(rid="x")
        self.assertEqual(code, 200)
        self.assertTrue(data["repetida"])
        self.assertEqual(len(r.said), 1)

    def test_rate_limit(self):
        r = Rig()
        codes = [r.say(rid=f"r{i}")[0] for i in range(qb.RATE_BURST + 2)]
        self.assertEqual(codes.count(202), qb.RATE_BURST)
        self.assertEqual(codes[-1], 429)

    def test_limiter_refills(self):
        now = [0.0]
        lim = qb.RateLimiter(burst=2, per_min=60, clock=lambda: now[0])
        self.assertTrue(lim.take() and lim.take())
        self.assertFalse(lim.take())
        now[0] = 1.0
        self.assertTrue(lim.take())

    def test_status_and_silence_and_unknown(self):
        r = Rig()
        code, data = r.bridge.handle("GET", "/quiz/v1/estado", r.headers(), b"")
        self.assertEqual((code, data["protocolo"], data["version"]), (200, 1, "9.9"))
        self.assertNotIn("clave", json.dumps(data))
        self.assertEqual(r.bridge.handle("POST", "/quiz/v1/callar", r.headers(), b"{}")[0], 200)
        self.assertEqual(r.silenced, 1)
        self.assertEqual(r.bridge.handle("GET", "/api/call", r.headers(), b"")[0], 404)
        self.assertEqual(r.bridge.handle("POST", "/quiz/v1/estado", r.headers(), b"{}")[0], 404)

    def test_configure_validates_port(self):
        r = Rig()
        with self.assertRaises(ValueError):
            r.bridge.configure(True, 80)
        self.assertFalse(r.bridge.listening)


class CommentaryVolumeTests(unittest.TestCase):
    def test_gain_is_per_phrase_and_default_remains_full(self):
        r = Rig(volumen=0.8)
        calls = []
        r.bridge.speak_with_gain = lambda text, gain: calls.append((text, gain))
        code, status = r.bridge.handle("GET", "/quiz/v1/estado", r.headers(), b"")
        self.assertEqual(code, 200)
        self.assertTrue(status["volumen_frase"])
        for i, volume in enumerate((25, 0, 100)):
            body = json.dumps({"v": 1, "id": f"gain{i}", "texto": "Prueba",
                               "volumen": volume}).encode()
            self.assertEqual(r.bridge.handle("POST", "/quiz/v1/decir", r.headers(), body)[0], 202)
        self.assertEqual(r.say(rid="default")[0], 202)
        self.assertEqual(calls, [("Prueba", .25), ("Prueba", 0), ("Prueba", 1),
                                 ("Hola, ciudadanos", 1)])
        self.assertEqual(r.settings.get("volumen"), .8)
        self.assertEqual(r.settings.saves, 1)  # pairing key only

    def test_rejects_invalid_gain_and_unsupported_gain_without_speaking(self):
        r = Rig()
        headers = r.headers()
        for volume in (-1, 101, 2.5, True, "50", None, 50):
            body = json.dumps({"v": 1, "id": "gain", "texto": "Prueba",
                               "volumen": volume}).encode()
            self.assertEqual(r.bridge.handle("POST", "/quiz/v1/decir", headers, body)[0], 400)
        self.assertEqual(r.said, [])
        self.assertEqual(r.say(rid="gain")[0], 202)


class ServerTests(unittest.TestCase):
    def test_off_by_default(self):
        r = Rig()
        r.bridge.apply()
        self.assertFalse(r.bridge.listening)

    def test_real_socket_roundtrip_and_shutdown(self):
        port = free_port()
        r = Rig(quiz_puente=True, quiz_puente_puerto=port)
        r.bridge.apply()
        try:
            self.assertTrue(r.bridge.listening)
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            body = json.dumps({"v": 1, "id": "net1", "texto": "Respuesta correcta: B"})
            conn.request("POST", "/quiz/v1/decir", body=body, headers={
                "Authorization": "Bearer " + r.bridge.key(), "Content-Type": "application/json"})
            resp = conn.getresponse()
            self.assertEqual(resp.status, 202)
            resp.read()
            conn.request("POST", "/quiz/v1/decir", body="x" * (qb.MAX_BODY + 1), headers={
                "Authorization": "Bearer " + r.bridge.key(), "Content-Type": "application/json"})
            self.assertEqual(conn.getresponse().status, 413)
            conn.close()
            self.assertEqual(r.said, ["Respuesta correcta: B"])
        finally:
            r.bridge.configure(False)
        self.assertFalse(r.bridge.listening)

    def test_busy_port_reports_error(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            port = s.getsockname()[1]
            r = Rig(quiz_puente=True, quiz_puente_puerto=port)
            r.bridge.apply()
            self.assertFalse(r.bridge.listening)
            self.assertIn(str(port), r.bridge.status()["error"])


if __name__ == "__main__":
    unittest.main()
