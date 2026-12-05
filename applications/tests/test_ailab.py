"""AI Lab : analyse de nvidia-smi / rocminfo / vulkaninfo, calcul du débit à partir des compteurs
d'Ollama (serveur HTTP local simulé), refus des réponses sans compteurs, CSV."""
import csv
import io
import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tests import _helpers as H

sys.path[:0] = [str(H.APPS / "ai-lab"), str(H.APPS / "ai-center")]
import ai_backend as be  # noqa: E402
import ailab_bridge as al  # noqa: E402
from sunflower_ui.tasks import ActionQueue  # noqa: E402

GEN = {"model": "llama3.2:3b", "response": "…", "done": True, "total_duration": 5_200_000_000,
       "load_duration": 1_000_000_000, "prompt_eval_count": 26, "prompt_eval_duration": 130_000_000,
       "eval_count": 128, "eval_duration": 3_200_000_000}
SEEN = []


class Fake(BaseHTTPRequestHandler):
    reply = GEN

    def log_message(self, *a):
        pass

    def _send(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send({"version": "0.9"} if self.path == "/api/version" else {"models": [{"name": "llama3.2:3b", "size": 1}]})

    def do_POST(self):
        SEEN.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self._send(Fake.reply)


NVIDIA = """+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 550.78                 Driver Version: 550.78         CUDA Version: 12.4     |
"""
ROCM = """*******
Agent 1
*******
  Name:                    AMD Ryzen 7 7800X3D
  Device Type:             CPU
*******
Agent 2
*******
  Name:                    gfx1100
  Marketing Name:          AMD Radeon RX 7900 XTX
  Device Type:             GPU
"""
VULKAN = """Devices:
========
GPU0:
	apiVersion         = 1.3.278
	deviceType         = PHYSICAL_DEVICE_TYPE_DISCRETE_GPU
	deviceName         = AMD Radeon RX 7900 XTX (RADV NAVI31)
	driverName         = radv
	driverInfo         = Mesa 24.1.0
GPU1:
	apiVersion         = 1.3.278
	deviceType         = PHYSICAL_DEVICE_TYPE_CPU
	deviceName         = llvmpipe (LLVM 17.0.6, 256 bits)
	driverName         = llvmpipe
"""


class Parsers(unittest.TestCase):
    def test_nvidia(self):
        n = al.parse_nvidia_smi(NVIDIA, "NVIDIA GeForce RTX 4070, 550.78, 12282 MiB\n")
        self.assertEqual((n["cuda"], n["driver"]), ("12.4", "550.78"))
        self.assertEqual(n["gpus"][0]["name"], "NVIDIA GeForce RTX 4070")

    def test_rocm_vulkan(self):
        self.assertEqual(al.parse_rocminfo(ROCM), [{"gfx": "gfx1100", "name": "AMD Radeon RX 7900 XTX"}])
        v = al.parse_vulkan_summary(VULKAN)
        self.assertEqual([d["deviceName"] for d in v], ["AMD Radeon RX 7900 XTX (RADV NAVI31)", "llvmpipe (LLVM 17.0.6, 256 bits)"])
        self.assertEqual(v[0]["apiVersion"], "1.3.278")
        self.assertEqual(al.parse_vulkan_summary(""), [])


class Bench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.ollama = be.Ollama(f"http://127.0.0.1:{cls.srv.server_port}")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_rate_math(self):
        self.assertAlmostEqual(al.rate(128, 3_200_000_000), 40.0)
        for bad in ((128, 0), (None, 10), (5, None)):
            with self.assertRaises(ValueError):
                al.rate(*bad)

    def test_real_request_and_counters(self):
        SEEN.clear()
        r = al.run_benchmark(self.ollama, "llama3.2:3b", "Bonjour", 128)
        self.assertEqual(SEEN[0], {"model": "llama3.2:3b", "prompt": "Bonjour", "stream": False, "options": {"num_predict": 128}})
        self.assertEqual(r["tokens_per_s"], 40.0)                 # 128 / 3,2 s
        self.assertEqual(r["prompt_tokens_per_s"], 200.0)         # 26 / 0,13 s
        self.assertEqual((r["load_s"], r["total_s"], r["tokens"]), (1.0, 5.2, 128))

    def test_missing_counters_refused(self):
        Fake.reply = {"response": "x", "done": True}
        try:
            with self.assertRaises(ValueError):
                al.run_benchmark(self.ollama, "m", "p", 32)
        finally:
            Fake.reply = GEN
        cached = dict(GEN, prompt_eval_duration=0)
        self.assertIsNone(al.bench_result(cached, "m", 32)["prompt_tokens_per_s"])   # jamais inventé

    def test_bridge_saves_and_exports(self):
        H.qapp()
        f = H.tmpdir() / "bench.json"
        b = al.AiLabBridge(ActionQueue(), results_file=f, ollama=self.ollama)
        b.refreshOllama()
        self.assertTrue(H.wait_until(lambda: b.ollamaState == "running"))
        b.benchmark("llama3.2:3b", "Bonjour", 128)
        self.assertTrue(H.wait_until(lambda: len(b.results) == 1))
        self.assertEqual(al.load_results(f)[0]["tokens_per_s"], 40.0)
        out = H.tmpdir() / "r.csv"
        b.exportCsv(str(out))
        rows = list(csv.DictReader(io.StringIO(out.read_text())))
        self.assertEqual(rows[0]["tokens_per_s"], "40.0")
        self.assertEqual(al.best_by_model(al.load_results(f)), {"llama3.2:3b": 40.0})


if __name__ == "__main__":
    unittest.main()
