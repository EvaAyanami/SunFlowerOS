"""AI Lab : matériel et piles de calcul détectés, compatibilité (ESTIMATIONS de core.ai),
banc d'essai RÉEL via Ollama local.

Aucun chiffre n'est inventé : le débit vient des compteurs renvoyés par Ollama
(`eval_count` jetons générés en `eval_duration` nanosecondes) pour une vraie requête
/api/generate sur cette machine. Si un compteur manque, le résultat est refusé.
"""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

import ai_backend as be

paths.ensure_core()
from sunflower_core import ai, hw, pkg  # noqa: E402

DEFAULT_PROMPT = "Explique en trois phrases ce qu'est un système d'exploitation."
CSV_FIELDS = ["date", "model", "tokens", "eval_s", "tokens_per_s", "prompt_tokens", "prompt_tokens_per_s",
              "load_s", "total_s", "num_predict"]


# ---------------------------------------------------------------------------------------------
# Détection des piles de calcul (sorties des outils officiels)
# ---------------------------------------------------------------------------------------------
def parse_nvidia_smi(header: str, query_csv: str) -> dict:
    """`nvidia-smi` (en-tête : versions) + `nvidia-smi --query-gpu=name,driver_version,memory.total
    --format=csv,noheader`."""
    cuda = re.search(r"CUDA Version:\s*([\d.]+)", header)
    driver = re.search(r"Driver Version:\s*([\d.]+)", header)
    gpus = []
    for line in query_csv.splitlines():
        cols = [c.strip() for c in line.split(",")]
        if len(cols) >= 3 and cols[0]:
            gpus.append({"name": cols[0], "driver": cols[1], "memory": cols[2]})
    return {"cuda": cuda.group(1) if cuda else "", "driver": driver.group(1) if driver else
            (gpus[0]["driver"] if gpus else ""), "gpus": gpus}


def parse_rocminfo(text: str) -> list[dict]:
    """Agents GPU de `rocminfo` : nom gfx et nom commercial."""
    out = []
    for block in re.split(r"\*{5,}\s*\n\s*Agent \d+\s*\n\s*\*{5,}", text)[1:]:
        if not re.search(r"Device Type:\s*GPU", block):
            continue
        name = re.search(r"^\s*Name:\s*(\S+)", block, re.M)
        market = re.search(r"Marketing Name:\s*(.+)", block)
        out.append({"gfx": name.group(1) if name else "", "name": market.group(1).strip() if market else ""})
    return out


def parse_vulkan_summary(text: str) -> list[dict]:
    """Périphériques de `vulkaninfo --summary` (blocs GPU0:, GPU1:…)."""
    out: list[dict] = []
    cur = None
    for line in text.splitlines():
        if re.match(r"^GPU\d+:\s*$", line.strip()):
            cur = {}
            out.append(cur)
            continue
        m = re.match(r"^\s+(\w+)\s*=\s*(.+)$", line)
        if cur is not None and m and m.group(1) in ("deviceName", "apiVersion", "driverName", "driverInfo", "deviceType"):
            cur[m.group(1)] = m.group(2).strip()
    return [d for d in out if d.get("deviceName")]


def _run(argv: list[str], timeout: float = 10) -> str | None:
    """Sortie standard, ou None si l'outil est absent ou échoue."""
    if not shutil.which(argv[0]):
        return None
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def detect_stacks() -> list[dict]:
    """État de CUDA, ROCm et Vulkan. status : ok | absent (outil non installé) | none (rien détecté)."""
    out = []
    head = _run(["nvidia-smi"])
    if head is None:
        out.append({"id": "cuda", "tool": "nvidia-smi", "status": "absent" if not shutil.which("nvidia-smi") else "none",
                    "details": []})
    else:
        n = parse_nvidia_smi(head, _run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                                          "--format=csv,noheader"]) or "")
        out.append({"id": "cuda", "tool": "nvidia-smi", "status": "ok" if n["gpus"] or n["cuda"] else "none",
                    "version": n["cuda"], "details": [f"{g['name']} · {g['memory']} · pilote {g['driver']}" for g in n["gpus"]]})
    roc = _run(["rocminfo"])
    agents = parse_rocminfo(roc) if roc else []
    out.append({"id": "rocm", "tool": "rocminfo", "status": "ok" if agents else ("absent" if not shutil.which("rocminfo") else "none"),
                "version": "", "details": [f"{a['name'] or a['gfx']} ({a['gfx']})" for a in agents]})
    vk = _run(["vulkaninfo", "--summary"])
    devs = parse_vulkan_summary(vk) if vk else []
    out.append({"id": "vulkan", "tool": "vulkaninfo", "status": "ok" if devs else ("absent" if not shutil.which("vulkaninfo") else "none"),
                "version": devs[0].get("apiVersion", "") if devs else "",
                "details": [f"{d['deviceName']} · {d.get('driverName', '')} {d.get('driverInfo', '')}".strip() for d in devs]})
    return out


def hardware_snapshot() -> dict:
    h = hw.detect()
    vram = hw.detect_vram_bytes()
    return {"cpu": h.cpu_model or "", "threads": h.cpu_threads or 0, "ram": h.ram_bytes or 0, "vram": vram or 0,
            "gpus": [{"name": g.name or f"{g.vendor_id}:{g.device_id}", "vendor": g.vendor, "driver": g.driver or ""}
                     for g in h.gpus],
            "backend": ai.backend_for(h), "stacks": detect_stacks(), "_hw": h}


def compat_rows(h: hw.Hardware, vram: int | None, quant: str, measured: dict[str, float], installed: set[str]) -> list[dict]:
    return [{"tag": r.model.tag, "params": r.model.params_b, "use": r.model.use, "need": f"{r.need_bytes / 1e9:.1f}",
             "target": r.target if (h.ram_bytes or vram) else "", "installed": r.model.tag in installed,
             "measured": round(measured[r.model.tag], 1) if r.model.tag in measured else -1}
            for r in ai.recommend(h, vram, quant)]


# ---------------------------------------------------------------------------------------------
# Banc d'essai (mesures d'Ollama)
# ---------------------------------------------------------------------------------------------
def rate(count, duration_ns) -> float:
    """Jetons par seconde à partir des compteurs d'Ollama (durées en nanosecondes)."""
    if not isinstance(count, (int, float)) or not isinstance(duration_ns, (int, float)) or duration_ns <= 0:
        raise ValueError("compteur absent ou nul")
    return count / (duration_ns / 1e9)


def bench_result(resp: dict, model: str, num_predict: int, now: float | None = None) -> dict:
    if "eval_count" not in resp or "eval_duration" not in resp:
        raise ValueError(tr("ailab_no_counters"))
    r = {"date": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)), "model": model,
         "tokens": int(resp["eval_count"]), "eval_s": round(resp["eval_duration"] / 1e9, 3),
         "tokens_per_s": round(rate(resp["eval_count"], resp["eval_duration"]), 2),
         "prompt_tokens": int(resp.get("prompt_eval_count", 0) or 0),
         "load_s": round((resp.get("load_duration") or 0) / 1e9, 3),
         "total_s": round((resp.get("total_duration") or 0) / 1e9, 3), "num_predict": num_predict}
    try:
        r["prompt_tokens_per_s"] = round(rate(resp.get("prompt_eval_count"), resp.get("prompt_eval_duration")), 2)
    except ValueError:
        r["prompt_tokens_per_s"] = None        # prompt en cache : Ollama ne l'a pas réévalué
    return r


def run_benchmark(ollama: be.Ollama, model: str, prompt: str, num_predict: int) -> dict:
    resp = be._json(f"{ollama.base}/api/generate", "POST",
                    {"model": model, "prompt": prompt, "stream": False, "options": {"num_predict": num_predict}},
                    timeout=900)
    if "error" in resp:
        raise be.HttpError(resp["error"])
    return bench_result(resp, model, num_predict)


def results_path() -> Path:
    return paths.data_dir() / "ailab" / "benchmarks.json"


def load_results(path: Path) -> list[dict]:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return [r for r in d.get("results", []) if isinstance(r, dict) and "tokens_per_s" in r]
    except (OSError, ValueError, AttributeError):
        return []


def save_results(path: Path, results: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def to_csv(results: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in results:
        w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in CSV_FIELDS})
    return buf.getvalue()


def best_by_model(results: list[dict]) -> dict[str, float]:
    best: dict[str, float] = {}
    for r in results:
        best[r["model"]] = max(best.get(r["model"], 0.0), float(r["tokens_per_s"]))
    return best


# ---------------------------------------------------------------------------------------------
# Pont QML
# ---------------------------------------------------------------------------------------------
class AiLabBridge(QObject):
    changed = Signal()
    notify = Signal(str, str)

    def __init__(self, actions: ActionQueue, results_file: Path | None = None, ollama: be.Ollama | None = None,
                 parent=None):
        super().__init__(parent)
        self._actions = actions
        self._file = results_file or results_path()
        self._results = load_results(self._file)
        self._ollama = ollama or be.Ollama()
        self._hw: dict = {}
        self._loading = False
        self._quant = "q4_K_M"
        self._ollama_state, self._models = "unknown", []
        self._running = False

    # ---- matériel ----------------------------------------------------------------------------
    @Property("QVariantMap", notify=changed)
    def hardware(self):
        d = {k: v for k, v in self._hw.items() if not k.startswith("_")}
        if d:
            d["ramText"] = f"{d['ram'] / 1e9:.1f}" if d["ram"] else ""
            d["vramText"] = f"{d['vram'] / 1e9:.1f}" if d["vram"] else ""
        return d

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Slot()
    def refresh(self):
        if self._loading:
            return
        self._loading = True
        self.changed.emit()
        run_async(hardware_snapshot, self._hw_done, self._hw_fail)
        self.refreshOllama()

    def _hw_done(self, d):
        self._hw, self._loading = d, False
        self.changed.emit()

    def _hw_fail(self, msg):
        self._loading = False
        self.changed.emit()
        self.notify.emit(msg, "danger")

    # ---- compatibilité -----------------------------------------------------------------------
    @Property(str, notify=changed)
    def quant(self):
        return self._quant

    @quant.setter
    def quant(self, q):
        if q in ai.BITS and q != self._quant:
            self._quant = q
            self.changed.emit()

    @Property("QVariantList", constant=True)
    def quants(self):
        return list(ai.BITS)

    @Property("QVariantList", notify=changed)
    def compat(self):
        if "_hw" not in self._hw:
            return []
        return compat_rows(self._hw["_hw"], self._hw["vram"] or None, self._quant, best_by_model(self._results),
                           {m["name"] for m in self._models})

    # ---- Ollama + banc d'essai ---------------------------------------------------------------
    @Property(str, notify=changed)
    def ollamaState(self):
        return self._ollama_state

    @Property(bool, constant=True)
    def ollamaInstalled(self):
        return shutil.which("ollama") is not None

    @Property(str, constant=True)
    def ollamaUrl(self):
        return self._ollama.base

    @Property("QVariantList", notify=changed)
    def models(self):
        return [m["name"] for m in self._models]

    @Slot()
    def refreshOllama(self):
        self._ollama_state = "checking"
        self.changed.emit()

        def work():
            return self._ollama.tags() if self._ollama.version() else None
        run_async(work, self._ollama_done, lambda m: self._ollama_done(None))

    def _ollama_done(self, tags):
        self._ollama_state = "running" if tags is not None else "stopped"
        self._models = tags or []
        self.changed.emit()

    @Slot()
    def startOllama(self):
        self._actions.propose(tr("ailab_start_ollama"), [pkg.service_command("start", "ollama")],
                              lambda ok: self.refreshOllama())

    @Property(str, constant=True)
    def defaultPrompt(self):
        return DEFAULT_PROMPT

    @Property(bool, notify=changed)
    def running(self):
        return self._running

    @Slot(str, str, int)
    def benchmark(self, model: str, prompt: str, num_predict: int):
        if self._running or not model or not prompt.strip() or self._ollama_state != "running":
            return
        self._running = True
        self.changed.emit()
        run_async(lambda: run_benchmark(self._ollama, model, prompt, int(num_predict)), self._bench_done, self._bench_fail)

    def _bench_done(self, r):
        self._running = False
        self._results.append(r)
        save_results(self._file, self._results)
        self.changed.emit()
        self.notify.emit(tr("ailab_bench_done", r["model"], r["tokens_per_s"]), "success")

    def _bench_fail(self, msg):
        self._running = False
        self.changed.emit()
        self.notify.emit(tr("ailab_bench_failed", msg.split(": ", 1)[-1]), "danger")

    @Property("QVariantList", notify=changed)
    def results(self):
        return list(reversed(self._results))

    @Property(str, constant=True)
    def resultsFile(self):
        return str(self._file)

    @Slot(str)
    def exportCsv(self, url: str):
        path = Path(QUrl(url).toLocalFile() if url.startswith("file:") else url)
        try:
            path.write_text(to_csv(self._results), encoding="utf-8")
        except OSError as e:
            self.notify.emit(tr("ailab_export_failed", e.strerror or str(e)), "danger")
            return
        self.notify.emit(tr("ailab_exported", str(path)), "success")

    @Slot()
    def clearResults(self):
        self._results = []
        save_results(self._file, self._results)
        self.changed.emit()
