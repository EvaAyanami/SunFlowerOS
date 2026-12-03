"""AI Center : client Ollama (serveur HTTP local simulé), fournisseurs cloud, secrets, historique."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from tests import _helpers as H

import ai_backend as be
import ai_bridge
from sunflower_core import hw

SEEN: list[dict] = []


class FakeServer(BaseHTTPRequestHandler):
    """Imite les points d'accès d'Ollama et d'API cloud ; enregistre les requêtes reçues."""

    def log_message(self, *a):
        pass

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def _send(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _stream(self, events):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        for e in events:
            self.wfile.write((json.dumps(e) + "\n").encode())

    def do_GET(self):
        SEEN.append({"path": self.path, "headers": dict(self.headers)})
        if self.path == "/api/version":
            return self._send({"version": "0.9.0"})
        if self.path == "/api/tags":
            return self._send({"models": [{"name": "llama3.2:3b", "size": 2019393189, "modified_at": "x",
                                           "details": {"family": "llama", "parameter_size": "3.2B",
                                                       "quantization_level": "Q4_K_M"}}]})
        if self.path == "/v1/models":
            return self._send({"data": [{"id": "b-model"}, {"id": "a-model"}]})
        self._send({"error": "not found"}, 404)

    def do_POST(self):
        body = self._body()
        SEEN.append({"path": self.path, "headers": dict(self.headers), "body": body})
        if self.path == "/api/pull":
            return self._stream([{"status": "pulling manifest"},
                                 {"status": "downloading", "total": 100, "completed": 50},
                                 {"status": "success"}])
        if self.path == "/api/chat":
            return self._stream([{"message": {"content": "Bon"}}, {"message": {"content": "jour"}}, {"done": True}])
        if self.path == "/v1/chat/completions":
            if self.headers.get("Authorization") != "Bearer sk-test-123":
                return self._send({"error": "bad key sk-test-123"}, 401)
            return self._send({"choices": [{"message": {"content": "réponse cloud"}}]})
        self._send({"error": "not found"}, 404)

    def do_DELETE(self):
        SEEN.append({"path": self.path, "body": self._body()})
        self._send({})


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeServer)
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        SEEN.clear()


class OllamaClient(Base):
    def test_version_tags_pull_delete_chat(self):
        o = be.Ollama(self.url)
        self.assertEqual(o.version(), "0.9.0")
        tags = o.tags()
        self.assertEqual(tags[0]["name"], "llama3.2:3b")
        self.assertEqual(tags[0]["quant"], "Q4_K_M")
        prog = []
        o.pull("llama3.2:3b", lambda s, f: prog.append((s, f)))
        self.assertEqual(prog[1], ("downloading", 0.5))
        self.assertEqual(prog[0][1], -1.0)
        o.delete("llama3.2:3b")
        self.assertEqual(SEEN[-1]["body"], {"model": "llama3.2:3b"})
        chunks = []
        self.assertEqual(o.chat("m", [{"role": "user", "content": "salut"}], chunks.append), "Bonjour")
        self.assertEqual(chunks, ["Bon", "jour"])

    def test_stopped_service(self):
        self.assertIsNone(be.Ollama("http://127.0.0.1:9").version(timeout=0.5))


class Cloud(Base):
    def test_requests_per_kind(self):
        msgs = [{"role": "system", "content": "sys"}, {"role": "user", "content": "q"}]
        url, body = be.build_cloud_request(be.PROVIDERS["anthropic"], "m", msgs)
        self.assertEqual(body["system"], "sys")
        self.assertEqual(body["messages"], [{"role": "user", "content": "q"}])
        url, body = be.build_cloud_request(be.PROVIDERS["gemini"], "gm", msgs)
        self.assertIn("/models/gm:generateContent", url)
        self.assertNotIn("key", url)
        self.assertEqual(body["contents"][0]["parts"][0]["text"], "q")
        self.assertEqual(be._auth_headers(be.PROVIDERS["gemini"], "K"), {"x-goog-api-key": "K"})
        self.assertEqual(be.parse_cloud_reply(be.PROVIDERS["anthropic"], {"content": [{"type": "text", "text": "a"}]}), "a")
        self.assertEqual(be.parse_cloud_reply(be.PROVIDERS["gemini"],
                                              {"candidates": [{"content": {"parts": [{"text": "g"}]}}]}), "g")

    def test_openai_compatible_roundtrip_and_key_scrubbed(self):
        p = be.Provider("test", "Test", "openai", self.url + "/v1/chat/completions", self.url + "/v1/models", "", "")
        with mock.patch.dict(be.PROVIDERS, {"test": p}):
            self.assertEqual(be.cloud_chat("test", "m", [{"role": "user", "content": "q"}], "sk-test-123"), "réponse cloud")
            self.assertEqual(be.cloud_models("test", "sk-test-123"), ["a-model", "b-model"])
            with self.assertRaises(be.HttpError) as cm:
                be.cloud_chat("test", "m", [], "sk-wrong-999")
            self.assertNotIn("sk-wrong-999", str(cm.exception))
        self.assertEqual(be.scrub("clé sk-1 ici", "sk-1"), "clé <clé masquée> ici")


class FakeKeyring:
    def __init__(self):
        self.d = {}

    def get_password(self, s, u):
        return self.d.get((s, u))

    def set_password(self, s, u, p):
        self.d[(s, u)] = p

    def delete_password(self, s, u):
        self.d.pop((s, u), None)


class Secrets(unittest.TestCase):
    def test_refuses_without_keyring(self):
        with mock.patch.dict("sys.modules", {"keyring": None}):
            s = be.SecretStore()
        self.assertFalse(s.available)
        self.assertEqual(s.reason, "no_module")
        with self.assertRaises(RuntimeError):
            s.set("openai", "sk")
        self.assertIsNone(s.get("openai"))

    def test_store_with_backend(self):
        s = be.SecretStore(FakeKeyring())
        s.set("openai", "sk-1")
        self.assertEqual(s.get("openai"), "sk-1")
        s.delete("openai")
        self.assertIsNone(s.get("openai"))


class HistoryTests(unittest.TestCase):
    def test_save_clear_and_isolation(self):
        p = H.tmpdir() / "ai" / "history.json"
        h = be.History(p)
        h.add("user", "secret local", "local", "llama")
        h.add("assistant", "ok", "local", "llama")
        h.add("user", "question cloud", "cloud:openai", "gpt")
        h.save()
        self.assertEqual(oct(p.stat().st_mode & 0o777), "0o600")
        self.assertEqual(len(be.History(p).messages), 3)
        ctx = h.for_model("cloud:openai", "gpt")
        self.assertEqual(ctx, [{"role": "user", "content": "question cloud"}])   # le local ne fuit pas vers le cloud
        h.clear()
        self.assertFalse(p.exists())
        self.assertEqual(h.messages, [])


class Bridge(Base):
    def test_bridge_end_to_end(self):
        H.qapp()
        from sunflower_ui.tasks import ActionQueue
        kr = FakeKeyring()
        hist = H.tmpdir() / "h.json"
        b = ai_bridge.AiBridge(ActionQueue(), hist, be.SecretStore(kr), be.Ollama(self.url))
        b.refreshOllama()
        self.assertTrue(H.wait_until(lambda: b.ollamaState == "running"))
        self.assertEqual(b.model, "llama3.2:3b")
        self.assertTrue(b.canSend)
        b.send("salut")
        self.assertTrue(H.wait_until(lambda: not b.chatBusy))
        self.assertEqual(b.messages[-1]["content"], "Bonjour")
        self.assertEqual(b.messages[-1]["origin"], "local")
        self.assertTrue(hist.exists())
        self.assertNotIn("sk-", hist.read_text())
        # clé : uniquement via le trousseau
        self.assertTrue(b.saveKey("openai", "sk-abc"))
        self.assertEqual(kr.d[(be.KEYRING_SERVICE, "openai")], "sk-abc")
        self.assertTrue(next(p for p in b.providers if p["id"] == "openai")["configured"])
        b.setTarget("openai", "gpt-x")
        self.assertTrue(b.targetIsCloud)
        b.deleteKey("openai")
        self.assertFalse(b.targetIsCloud)
        b.clearHistory()
        self.assertEqual(b.messages, [])
        self.assertFalse(hist.exists())

    def test_save_key_refused_without_keyring(self):
        H.qapp()
        from sunflower_ui.tasks import ActionQueue
        with mock.patch.dict("sys.modules", {"keyring": None}):
            b = ai_bridge.AiBridge(ActionQueue(), H.tmpdir() / "h.json", be.SecretStore(), be.Ollama(self.url))
        msgs = []
        b.notify.connect(lambda m, t: msgs.append(m))
        self.assertFalse(b.saveKey("openai", "sk-abc"))
        self.assertFalse(b.keyringAvailable)
        self.assertTrue(msgs and "sk-abc" not in msgs[0])

    def test_hardware_summary_labels_estimates(self):
        h = hw.Hardware(ram_bytes=16 * 10**9)
        d = ai_bridge.hardware_summary(h, vram=None)
        self.assertEqual(d["backend"], "CPU")
        self.assertTrue(d["detected"])
        self.assertEqual({r["target"] for r in d["recommendations"]} - {"CPU", "trop gros"}, set())


if __name__ == "__main__":
    unittest.main()
