"""AI Center : pont QML (matériel + recommandations, Ollama, discussion, fournisseurs cloud)."""
from __future__ import annotations

import shutil
import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

import ai_backend as be

paths.ensure_core()
from sunflower_core import ai, hw, pkg  # noqa: E402


def hardware_summary(h: hw.Hardware | None = None, vram: int | None = -1) -> dict:
    h = h or hw.detect()
    if vram == -1:
        vram = hw.detect_vram_bytes()
    recs = ai.recommend(h, vram)
    return {
        "backend": ai.backend_for(h),
        "ram": f"{h.ram_bytes / 1e9:.1f}" if h.ram_bytes else "",
        "vram": f"{vram / 1e9:.1f}" if vram else "",
        "detected": bool(h.ram_bytes),
        "recommendations": [{"tag": r.model.tag, "use": r.model.use, "license": r.model.license,
                             "params": r.model.params_b, "quant": r.quant,
                             "need": f"{r.need_bytes / 1e9:.1f}", "target": r.target, "reason": r.reason}
                            for r in recs],
    }


class AiBridge(QObject):
    changed = Signal()
    chatChanged = Signal()
    notify = Signal(str, str)                 # message, ton (toast)
    _chunk = Signal(str)                      # émis depuis les threads de travail
    _pull = Signal(str, float)

    def __init__(self, actions: ActionQueue, history_path=None, secrets: be.SecretStore | None = None,
                 ollama: be.Ollama | None = None, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._ollama = ollama or be.Ollama()
        self._secrets = secrets or be.SecretStore()
        self._history = be.History(history_path if history_path is not None else paths.data_dir() / "ai" / "history.json")
        self._hw: dict = {}
        self._ollama_state = "unknown"        # unknown | checking | running | stopped
        self._ollama_version = ""
        self._models: list[dict] = []
        self._pulling, self._pull_status, self._pull_frac, self._pull_name = False, "", -1.0, ""
        self._stop_pull = threading.Event()
        self._chat_busy = False
        self._stop_chat = threading.Event()
        self._streaming = ""
        self._target, self._model = "local", ""
        self._cloud_models: dict[str, list[str]] = {}
        self._chunk.connect(self._on_chunk)
        self._pull.connect(self._on_pull)

    # ------------------------------------------------------------------ matériel
    @Property("QVariantMap", notify=changed)
    def hardware(self):
        return self._hw

    @Slot()
    def refreshHardware(self):
        run_async(hardware_summary, self._hw_done, lambda m: self.notify.emit(m, "danger"))

    def _hw_done(self, d):
        self._hw = d
        self.changed.emit()

    # ------------------------------------------------------------------ Ollama
    @Property(str, notify=changed)
    def ollamaState(self):
        return self._ollama_state

    @Property(str, notify=changed)
    def ollamaVersion(self):
        return self._ollama_version

    @Property(bool, constant=True)
    def ollamaInstalled(self):
        return shutil.which("ollama") is not None

    @Property(str, constant=True)
    def ollamaUrl(self):
        return self._ollama.base

    @Property("QVariantList", notify=changed)
    def models(self):
        return self._models

    @Slot()
    def refreshOllama(self):
        self._ollama_state = "checking"
        self.changed.emit()

        def work():
            v = self._ollama.version()
            return (v, self._ollama.tags()) if v else (None, [])
        run_async(work, self._ollama_done, self._ollama_fail)

    def _ollama_done(self, res):
        v, tags = res
        self._ollama_state = "running" if v else "stopped"
        self._ollama_version = v or ""
        self._models = [dict(t, sizeText=be.human_size(t["size"])) for t in tags]
        if self._target == "local" and self._models and self._model not in {m["name"] for m in self._models}:
            self._model = self._models[0]["name"]
        self.changed.emit()

    def _ollama_fail(self, msg):
        self._ollama_state = "stopped"
        self.changed.emit()
        self.notify.emit(tr("ai_ollama_error", msg), "danger")

    @Slot()
    def startOllama(self):
        self._actions.propose(tr("ai_start_ollama_title"), [pkg.service_command("start", "ollama")],
                              lambda ok: self.refreshOllama())

    @Property(bool, notify=changed)
    def pulling(self):
        return self._pulling

    @Property(str, notify=changed)
    def pullStatus(self):
        return self._pull_status

    @Property(float, notify=changed)
    def pullProgress(self):
        return self._pull_frac

    @Property(str, notify=changed)
    def pullName(self):
        return self._pull_name

    @Slot(str)
    def pull(self, name: str):
        name = name.strip()
        if self._pulling or not name or self._ollama_state != "running":
            return
        try:
            pkg._check([name.replace(":", "").replace("/", "")])   # même règle de nommage que les paquets
        except ValueError as e:
            self.notify.emit(str(e), "danger"); return
        self._pulling, self._pull_status, self._pull_frac, self._pull_name = True, tr("ai_pull_starting"), -1.0, name
        self._stop_pull.clear()
        self.changed.emit()
        emit = self._pull.emit
        run_async(lambda: self._ollama.pull(name, emit, self._stop_pull), self._pull_done, self._pull_fail)

    def _on_pull(self, status, frac):
        self._pull_status, self._pull_frac = status, frac
        self.changed.emit()

    def _pull_done(self, _):
        cancelled = self._stop_pull.is_set()
        self._pulling = False
        self.changed.emit()
        self.notify.emit(tr("ai_pull_cancelled") if cancelled else tr("ai_pull_done", self._pull_name),
                         "info" if cancelled else "success")
        self.refreshOllama()

    def _pull_fail(self, msg):
        self._pulling = False
        self.changed.emit()
        self.notify.emit(tr("ai_pull_failed", msg), "danger")

    @Slot()
    def cancelPull(self):
        self._stop_pull.set()

    @Slot(str)
    def deleteModel(self, name: str):
        run_async(lambda: self._ollama.delete(name),
                  lambda _: (self.notify.emit(tr("ai_deleted", name), "success"), self.refreshOllama()),
                  lambda m: self.notify.emit(tr("ai_delete_failed", m), "danger"))

    # ------------------------------------------------------------------ fournisseurs cloud
    @Property(bool, constant=True)
    def keyringAvailable(self):
        return self._secrets.available

    @Property(str, constant=True)
    def keyringReason(self):
        return {"no_module": tr("ai_keyring_no_module"), "no_backend": tr("ai_keyring_no_backend")}.get(self._secrets.reason, "")

    @Property("QVariantList", notify=changed)
    def providers(self):
        return [{"id": p.id, "name": p.name, "hint": p.model_hint, "console": p.console,
                 "configured": bool(self._secrets.get(p.id)), "models": self._cloud_models.get(p.id, [])}
                for p in be.PROVIDERS.values()]

    @Slot(str, str, result=bool)
    def saveKey(self, provider_id: str, key: str) -> bool:
        key = key.strip()
        if provider_id not in be.PROVIDERS or not key:
            return False
        if not self._secrets.available:
            self.notify.emit(tr("ai_key_refused"), "danger")
            return False
        try:
            self._secrets.set(provider_id, key)
        except Exception as e:  # message sans la clé
            self.notify.emit(tr("ai_key_error", be.scrub(str(e), key)), "danger")
            return False
        self.changed.emit()
        self.notify.emit(tr("ai_key_saved", be.PROVIDERS[provider_id].name), "success")
        return True

    @Slot(str)
    def deleteKey(self, provider_id: str):
        self._secrets.delete(provider_id)
        if self._target == provider_id:
            self._target, self._model = "local", ""
        self.changed.emit()
        self.notify.emit(tr("ai_key_deleted"), "info")

    @Slot(str)
    def listCloudModels(self, provider_id: str):
        key = self._secrets.get(provider_id)
        if not key:
            return
        run_async(lambda: be.cloud_models(provider_id, key),
                  lambda ms: (self._cloud_models.__setitem__(provider_id, ms), self.changed.emit()),
                  lambda m: self.notify.emit(tr("ai_models_failed", m), "danger"))

    # ------------------------------------------------------------------ discussion
    @Property(str, notify=changed)
    def target(self):
        return self._target

    @Property(str, notify=changed)
    def model(self):
        return self._model

    @Property(bool, notify=changed)
    def targetIsCloud(self):
        return self._target != "local"

    @Slot(str, str)
    def setTarget(self, target: str, model: str):
        if target != "local" and target not in be.PROVIDERS:
            return
        self._target, self._model = target, model.strip()
        self.changed.emit()

    @Property("QVariantList", notify=chatChanged)
    def messages(self):
        out = list(self._history.messages)
        if self._chat_busy:
            out.append({"role": "assistant", "content": self._streaming or "…", "origin": self._origin(),
                        "model": self._model, "pending": True})
        return out

    @Property(bool, notify=chatChanged)
    def chatBusy(self):
        return self._chat_busy

    @Property(bool, notify=changed)
    def canSend(self):
        if self._chat_busy or not self._model:
            return False
        if self._target == "local":
            return self._ollama_state == "running"
        return bool(self._secrets.get(self._target))

    def _origin(self) -> str:
        return "local" if self._target == "local" else f"cloud:{self._target}"

    @Slot(str)
    def send(self, text: str):
        text = text.strip()
        if not text or not self.canSend:
            return
        origin, model, target = self._origin(), self._model, self._target
        context = self._history.for_model(origin, model) + [{"role": "user", "content": text}]
        self._history.add("user", text, origin, model)
        self._chat_busy, self._streaming = True, ""
        self._stop_chat.clear()
        self.chatChanged.emit(); self.changed.emit()
        if target == "local":
            emit = self._chunk.emit
            job = lambda: self._ollama.chat(model, context, emit, self._stop_chat)  # noqa: E731
        else:
            key = self._secrets.get(target) or ""
            job = lambda: be.cloud_chat(target, model, context, key)  # noqa: E731
        run_async(job, lambda reply: self._chat_done(reply, origin, model), self._chat_fail)

    def _on_chunk(self, piece):
        self._streaming += piece
        self.chatChanged.emit()

    def _chat_done(self, reply, origin, model):
        self._history.add("assistant", reply or self._streaming, origin, model)
        self._finish_chat()

    def _chat_fail(self, msg):
        self._history.add("error", tr("ai_chat_failed", msg), self._origin(), self._model)
        self._finish_chat()

    def _finish_chat(self):
        self._chat_busy, self._streaming = False, ""
        try:
            self._history.save()
        except OSError as e:
            self.notify.emit(tr("ai_history_save_failed", e), "warning")
        self.chatChanged.emit(); self.changed.emit()

    @Slot()
    def stopChat(self):
        self._stop_chat.set()

    @Slot()
    def clearHistory(self):
        try:
            self._history.clear()
        except OSError as e:
            self.notify.emit(str(e), "danger"); return
        self.chatChanged.emit()
        self.notify.emit(tr("ai_history_cleared"), "success")

    @Property(str, constant=True)
    def historyPath(self):
        return str(self._history.path or "")
