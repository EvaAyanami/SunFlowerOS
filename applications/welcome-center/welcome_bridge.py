"""Welcome Center : réglage « afficher au démarrage » et logique --first-run."""
from __future__ import annotations

import tomllib
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from sunflower_ui import paths, sysinfo
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import guard, update  # noqa: E402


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


class UpdatesBridge(QObject):
    """Page « Mises à jour » : liste (checkupdates, sans root) puis mise à jour via la file d'actions."""
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._items: list | None = []
        self._loading = False
        self._reboot = update.reboot_required()

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(bool, notify=changed)
    def known(self):
        return self._items is not None

    @Property("QVariantList", notify=changed)
    def items(self):
        return [{"name": n, "old": o, "new": v} for n, o, v in (self._items or [])]

    @Property(bool, notify=changed)
    def rebootRequired(self):
        return self._reboot

    @Slot()
    def check(self):
        if self._loading:
            return
        self._loading = True
        self.changed.emit()
        run_async(update.pending, self._done, lambda _msg: self._done(None))

    def _done(self, items):
        self._items, self._loading = items, False
        self._reboot = update.reboot_required()
        self.changed.emit()

    @Slot()
    def install(self):
        self._actions.propose(tr("updates_install_title"), update.commands(gui=True), lambda ok: self.check())


class GuardBridge(QObject):
    """Carte « Chiffrement du disque » : état, et option d'effacement après N échecs."""
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._st = guard.status()

    @Property(bool, notify=changed)
    def available(self):
        return self._st is not None

    @Property(bool, notify=changed)
    def encrypted(self):
        return bool(self._st and self._st["encrypted"])

    @Property(bool, notify=changed)
    def enabled(self):
        return bool(self._st and self._st["enabled"])

    @Slot(bool)
    def setEnabled(self, on: bool):
        self._actions.propose(tr("guard_title"), [guard.command(on, 5)], lambda ok: self._refresh())

    def _refresh(self):
        self._st = guard.status()
        self.changed.emit()
