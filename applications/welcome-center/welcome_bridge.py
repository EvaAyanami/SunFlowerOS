"""Welcome Center : réglage « afficher au démarrage » et logique --first-run."""
from __future__ import annotations

import tomllib
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from sunflower_ui import paths, sysinfo
from sunflower_ui.i18n import tr


def settings_path() -> Path:
    return paths.config_dir() / "welcome.toml"


def load_settings(path: Path | None = None) -> dict:
    path = path or settings_path()
    try:
        d = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        d = {}
    return {"show_at_startup": bool(d.get("show_at_startup", True))}


def save_settings(show_at_startup: bool, path: Path | None = None) -> Path:
    path = path or settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Sunflower OS — Welcome Center\n"
                    f"show_at_startup = {'true' if show_at_startup else 'false'}\n", encoding="utf-8")
    return path


def should_start(first_run: bool, path: Path | None = None) -> bool:
    """Lancement manuel : toujours. Lancement automatique (--first-run) : selon le réglage."""
    return (not first_run) or load_settings(path)["show_at_startup"]


class WelcomeBridge(QObject):
    changed = Signal()

    def __init__(self, path: Path | None = None, parent=None):
        super().__init__(parent)
        self._path = path or settings_path()
        self._show = load_settings(self._path)["show_at_startup"]
        self._error = ""
        rel = sysinfo.os_release()
        self._os = rel.get("PRETTY_NAME") or rel.get("NAME") or ""

    @Property(bool, notify=changed)
    def showAtStartup(self):
        return self._show

    @showAtStartup.setter
    def showAtStartup(self, v):
        v = bool(v)
        try:
            save_settings(v, self._path)
            self._show, self._error = v, ""
        except OSError as e:
            self._error = tr("welcome_save_error", e)
        self.changed.emit()

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property(str, constant=True)
    def configPath(self):
        return str(self._path)

    @Property(str, constant=True)
    def osName(self):
        return self._os

    @Property(str, constant=True)
    def kernel(self):
        return sysinfo.kernel()

    @Slot(str, result=bool)
    def openApp(self, short: str) -> bool:
        return sysinfo.launch_app(short)
