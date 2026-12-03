"""Debug Center : exécute sunflower_core.doctor.collect en arrière-plan et exporte le rapport."""
from __future__ import annotations

import datetime as dt
from dataclasses import asdict
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import run_async

paths.ensure_core()
from sunflower_core import doctor  # noqa: E402


def default_report_path(now: dt.datetime | None = None, home: Path | None = None) -> Path:
    now = now or dt.datetime.now()
    return (home or Path.home()) / f"sunflower-diagnostic-{now:%Y%m%d-%H%M}.md"


def write_report(path: Path, markdown: str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")
    return path


class DebugBridge(QObject):
    changed = Signal()
    _progress = Signal(int, int, str)     # émis depuis le thread de collecte

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._done_count, self._total = 0, len(doctor.CHECKS)
        self._current = ""
        self._sections: list[dict] = []
        self._findings: list[dict] = []
        self._markdown = ""
        self._error = ""
        self._ran_at = ""
        self._progress.connect(self._on_progress)

    @Property(bool, notify=changed)
    def running(self):
        return self._running

    @Property(float, notify=changed)
    def progress(self):
        return self._done_count / self._total if self._total else 0.0

    @Property(str, notify=changed)
    def current(self):
        return self._current

    @Property(int, constant=True)
    def total(self):
        return self._total

    @Property("QVariantList", notify=changed)
    def sections(self):
        return self._sections

    @Property("QVariantList", notify=changed)
    def findings(self):
        return self._findings

    @Property(int, notify=changed)
    def availableCount(self):
        return sum(1 for s in self._sections if s["available"])

    @Property(str, notify=changed)
    def markdown(self):
        return self._markdown

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property(str, notify=changed)
    def ranAt(self):
        return self._ran_at

    @Property(str, constant=True)
    def defaultPath(self):
        return str(default_report_path())

    @Slot()
    def run(self):
        if self._running:
            return
        self._running, self._error, self._done_count, self._current = True, "", 0, ""
        self.changed.emit()
        emit = self._progress.emit
        run_async(lambda: doctor.collect(lambda i, n, s: emit(i, n, s.title)), self._done, self._fail)

    def _on_progress(self, i, n, title):
        self._done_count, self._total, self._current = i, n, title
        self.changed.emit()

    def _done(self, res):
        sections, findings = res
        self._sections = [asdict(s) for s in sections]
        self._findings = [asdict(f) for f in findings]
        self._markdown = doctor.report_markdown(sections, findings)
        self._ran_at = dt.datetime.now().strftime("%H:%M")
        self._running = False
        self.changed.emit()

    def _fail(self, msg):
        self._running, self._error = False, msg
        self.changed.emit()

    @Slot(str, result=str)
    def exportTo(self, target: str) -> str:
        """Écrit le rapport Markdown ; renvoie le chemin écrit ou '' (erreur dans .error)."""
        if not self._markdown:
            return ""
        path = QUrl(target).toLocalFile() if target.startswith("file:") else (target or str(default_report_path()))
        try:
            return str(write_report(Path(path), self._markdown))
        except OSError as e:
            self._error = tr("debug_export_error", e)
            self.changed.emit()
            return ""

    @Slot()
    def copy(self):
        cb = QGuiApplication.clipboard()
        if cb is not None and self._markdown:
            cb.setText(self._markdown)
