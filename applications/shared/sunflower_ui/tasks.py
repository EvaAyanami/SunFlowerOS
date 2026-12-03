"""Exécution non bloquante : appels Python en arrière-plan et file de commandes système.

- `run_async(fn, on_done, on_error)` : exécute `fn` dans le pool de threads Qt ; les rappels
  sont livrés dans le thread de l'interface.
- `ActionQueue` : file de commandes (sunflower_core.pkg.Command) *montrée* à l'utilisateur
  (SfCommandPreview), exécutée seulement après `confirm()`, via QProcess avec journal en direct.
  Les commandes privilégiées sont exactement celles construites par sunflower-core (pkexec …).
"""
from __future__ import annotations

import shutil
import traceback
from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import (Property, QObject, QProcess, QRunnable, QThreadPool, Signal, Slot)

from .i18n import tr

LOG_LIMIT = 200_000


class _Relay(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Job(QRunnable):
    def __init__(self, fn, relay):
        super().__init__()
        self.fn, self.relay = fn, relay

    def run(self):
        try:
            res = self.fn()
        except Exception as e:  # erreur transmise à l'interface, jamais avalée
            traceback.print_exc()
            self.relay.failed.emit(f"{type(e).__name__}: {e}")
        else:
            self.relay.done.emit(res)


_alive: set[_Relay] = set()


def run_async(fn: Callable[[], object], on_done: Callable[[object], None],
              on_error: Callable[[str], None] | None = None) -> None:
    relay = _Relay()            # créé dans le thread de l'interface → signaux livrés ici

    def _ok(res):
        _alive.discard(relay)
        on_done(res)

    def _ko(msg):
        _alive.discard(relay)
        (on_error or (lambda m: None))(msg)

    relay.done.connect(_ok)
    relay.failed.connect(_ko)
    _alive.add(relay)
    QThreadPool.globalInstance().start(_Job(fn, relay))


@dataclass
class Step:
    argv: list[str]
    why: str
    privileged: bool

    @property
    def text(self) -> str:
        return " ".join(self.argv)

    @property
    def available(self) -> bool:
        return shutil.which(self.argv[0]) is not None


def as_step(c) -> Step:
    """Accepte un sunflower_core.pkg.Command, un Step ou (argv, why[, privileged])."""
    if isinstance(c, Step):
        return c
    if hasattr(c, "argv"):
        return Step(list(c.argv), c.why, bool(getattr(c, "privileged", c.argv[0] == "pkexec")))
    argv, why = c[0], c[1]
    return Step(list(argv), why, c[2] if len(c) > 2 else argv[0] == "pkexec")


class ActionQueue(QObject):
    """État : idle → pending (aperçu) → running → done | failed."""
    changed = Signal()
    logAppended = Signal(str)
    finished = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._title = ""
        self._steps: list[Step] = []
        self._state = "idle"
        self._log = ""
        self._index = -1
        self._message = ""
        self._proc: QProcess | None = None
        self._on_done: Callable[[bool], None] | None = None

    # ---- API Python -------------------------------------------------------------------------
    def propose(self, title: str, commands, on_done: Callable[[bool], None] | None = None) -> bool:
        if self._state == "running":
            return False
        self._title = title
        self._steps = [as_step(c) for c in commands]
        self._state = "pending" if self._steps else "idle"
        self._log, self._index, self._message = "", -1, ""
        self._on_done = on_done
        self.changed.emit()
        return bool(self._steps)

    # ---- Propriétés QML ---------------------------------------------------------------------
    @Property(str, notify=changed)
    def title(self):
        return self._title

    @Property("QVariantList", notify=changed)
    def commands(self):
        return [{"text": s.text, "why": s.why, "privileged": s.privileged, "available": s.available,
                 "program": s.argv[0]} for s in self._steps]

    @Property(str, notify=changed)
    def state(self):
        return self._state

    @Property(bool, notify=changed)
    def canConfirm(self):
        return self._state == "pending" and all(s.available for s in self._steps)

    @Property(bool, notify=changed)
    def hasPrivileged(self):
        return any(s.privileged for s in self._steps)

    @Property(str, notify=changed)
    def missingPrograms(self):
        return ", ".join(sorted({s.argv[0] for s in self._steps if not s.available}))

    @Property(str, notify=logAppended)
    def log(self):
        return self._log

    @Property(int, notify=changed)
    def currentIndex(self):
        return self._index

    @Property(int, notify=changed)
    def count(self):
        return len(self._steps)

    @Property(str, notify=changed)
    def message(self):
        return self._message

    # ---- Slots ------------------------------------------------------------------------------
    @Slot()
    def confirm(self):
        if self._state != "pending":
            return
        self._state = "running"
        self._index = -1
        self.changed.emit()
        self._next()

    @Slot()
    def cancel(self):
        if self._state == "running" and self._proc:
            self._append(tr("actions_cancelled_running"))
            self._proc.kill()
            return
        self._reset()

    @Slot()
    def close(self):
        if self._state != "running":
            self._reset()

    # ---- Interne ----------------------------------------------------------------------------
    def _reset(self):
        self._state, self._steps, self._title, self._index = "idle", [], "", -1
        self.changed.emit()

    def _append(self, text: str):
        self._log = (self._log + text)[-LOG_LIMIT:]
        self.logAppended.emit(text)

    def _next(self):
        self._index += 1
        if self._index >= len(self._steps):
            return self._finish(True, tr("actions_done"))
        step = self._steps[self._index]
        self.changed.emit()
        self._append(f"$ {step.text}\n")
        if not step.available:
            return self._finish(False, tr("actions_missing_program", step.argv[0]))
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._append(bytes(p.readAllStandardOutput()).decode(errors="replace")))
        p.finished.connect(self._step_finished)
        p.errorOccurred.connect(self._step_error)
        self._proc = p
        p.start(step.argv[0], step.argv[1:])

    def _step_error(self, err):
        if err == QProcess.FailedToStart:
            self._finish(False, tr("actions_failed_start", self._steps[self._index].argv[0]))

    def _step_finished(self, code, status):
        if self._state != "running":
            return
        if status != QProcess.NormalExit or code != 0:
            why = tr("actions_auth_refused") if code in (126, 127) and self._steps[self._index].privileged else ""
            return self._finish(False, tr("actions_failed_code", code) + (f" — {why}" if why else ""))
        self._append("\n")
        self._next()

    def _finish(self, ok: bool, msg: str):
        if self._state != "running":
            return
        self._state = "done" if ok else "failed"
        self._message = msg
        self._append(f"\n{msg}\n")
        self._proc = None
        self.changed.emit()
        self.finished.emit(ok)
        if self._on_done:
            self._on_done(ok)
