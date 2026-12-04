"""System Center : KCM KDE, informations système, mises à jour."""
from __future__ import annotations

import platform
import shutil
import subprocess

from PySide6 import __version__ as PYSIDE_VERSION
from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot, qVersion

from sunflower_ui import paths, sysinfo
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
import sunflower_core  # noqa: E402
from sunflower_core import kcm, pkg, update  # noqa: E402

# Ordre d'affichage + glyphes de repli ; libellés dans strings_fr (kcm_<id>, kcm_<id>_desc).
KCM_ORDER = [("wifi", "◠", "network-wireless"), ("bluetooth", "ᛒ", "preferences-system-bluetooth"),
             ("displays", "▭", "preferences-desktop-display"), ("audio", "♪", "audio-volume-high"),
             ("printers", "⎙", "printer"), ("users", "☺", "system-users"),
             ("power", "⚡", "preferences-system-power-management"), ("keyboard", "⌨", "input-keyboard"),
             ("mouse", "⌖", "input-mouse"), ("touchpad", "▢", "input-touchpad"),
             ("datetime", "◷", "preferences-system-time"), ("region", "⚑", "preferences-desktop-locale"),
             ("notifications", "✉", "preferences-desktop-notification"),
             ("defaultapps", "★", "preferences-desktop-default-applications"),
             ("nightlight", "☾", "redshift-status-on"), ("accessibility", "♿", "preferences-desktop-accessibility"),
             ("shortcuts", "⌘", "preferences-desktop-keyboard-shortcut"), ("fonts", "A", "preferences-desktop-font"),
             ("autostart", "▶", "system-run")]
SIDEBAR_KCMS = ["wifi", "bluetooth", "displays", "audio", "printers", "users"]


def kcm_entries() -> list[dict]:
    out = []
    for key, glyph, icon in KCM_ORDER:
        name, package = kcm.KCMS[key]
        inst = kcm.is_installed(name)
        out.append({"id": key, "kcm": name, "package": package, "glyph": glyph, "icon": icon,
                    "label": tr(f"kcm_{key}"), "desc": tr(f"kcm_{key}_desc"),
                    "installed": "unknown" if inst is None else ("yes" if inst else "no")})
    return out


def _fmt_uptime(sec: float | None) -> str:
    if sec is None:
        return tr("common_unavailable_here")
    d, rem = divmod(int(sec), 86400)
    h, m = divmod(rem // 60, 60)
    return tr("sys_uptime_fmt", d, h, m) if d else tr("sys_uptime_fmt_short", h, m)


def system_info() -> list[dict]:
    rel = sysinfo.os_release()
    sess = sysinfo.session()
    na = tr("common_unavailable_here")
    try:
        du = shutil.disk_usage("/")
        disk = tr("sys_disk_fmt", f"{du.used / 1e9:.0f}", f"{du.total / 1e9:.0f}")
    except OSError:
        disk = na
    return [
        {"label": tr("sys_os"), "value": rel.get("PRETTY_NAME") or na},
        {"label": tr("sys_kernel"), "value": sysinfo.kernel()},
        {"label": tr("sys_arch"), "value": platform.machine() or na},
        {"label": tr("sys_host"), "value": platform.node() or na},
        {"label": tr("sys_uptime"), "value": _fmt_uptime(sysinfo.uptime_seconds())},
        {"label": tr("sys_session"), "value": " · ".join(v for v in (sess["desktop"], sess["type"]) if v) or na},
        {"label": tr("sys_disk"), "value": disk},
        {"label": tr("sys_versions"), "value": f"sunflower-core {sunflower_core.__version__} · Qt {qVersion()} · "
                                               f"PySide6 {PYSIDE_VERSION} · Python {platform.python_version()}"},
    ]


def check_updates() -> dict:
    """`checkupdates` (pacman-contrib) : base de synchronisation temporaire, sans root.
    Codes de sortie : 0 = mises à jour, 2 = aucune, autre = erreur."""
    if not shutil.which("checkupdates"):
        return {"available": False, "items": [], "error": ""}
    try:
        p = subprocess.run(["checkupdates"], capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return {"available": True, "items": [], "error": tr("updates_timeout")}
    if p.returncode not in (0, 2):
        return {"available": True, "items": [], "error": (p.stderr or p.stdout).strip()[-500:] or str(p.returncode)}
    items = [{"name": n, "old": o, "new": v} for n, o, v in pkg.parse_checkupdates(p.stdout)]
    return {"available": True, "items": items, "error": ""}


class SystemBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._kcms = kcm_entries()
        self._info = system_info()
        self._updates = {"available": shutil.which("checkupdates") is not None, "items": [], "error": ""}
        self._checking = False
        self._checked = False

    @Property("QVariantList", constant=True)
    def kcms(self):
        return self._kcms

    @Property("QVariantList", constant=True)
    def sidebarKcms(self):
        return [k for k in self._kcms if k["id"] in SIDEBAR_KCMS]

    @Property(bool, constant=True)
    def kdeSettingsAvailable(self):
        return bool(shutil.which("systemsettings") or shutil.which("kcmshell6"))

    @Property("QVariantList", notify=changed)
    def info(self):
        return self._info

    @Slot(str, result=bool)
    def openKcm(self, key: str) -> bool:
        entry = kcm.KCMS.get(key)
        if not entry:
            return False
        cmd = kcm.open_command(entry[0])
        if not cmd:
            return False
        ok, _pid = QProcess.startDetached(cmd[0], cmd[1:])
        return bool(ok)

    @Slot(str, result=str)
    def kcmCommand(self, key: str) -> str:
        entry = kcm.KCMS.get(key)
        return f"systemsettings {entry[0]}" if entry else ""

    # Mises à jour --------------------------------------------------------------------------
    @Property(bool, notify=changed)
    def updatesAvailable(self):
        return self._updates["available"]

    @Property("QVariantList", notify=changed)
    def updates(self):
        return self._updates["items"]

    @Property(str, notify=changed)
    def updatesError(self):
        return self._updates["error"]

    @Property(bool, notify=changed)
    def checking(self):
        return self._checking

    @Property(bool, notify=changed)
    def checked(self):
        return self._checked

    @Property(str, constant=True)
    def updateCommand(self):
        return "\n".join(str(c) for c in update.commands(gui=True))

    @Slot()
    def checkUpdates(self):
        if self._checking or not self._updates["available"]:
            return
        self._checking = True
        self.changed.emit()
        run_async(check_updates, self._checked_done, self._checked_fail)

    def _checked_done(self, res):
        self._updates, self._checking, self._checked = res, False, True
        self.changed.emit()

    def _checked_fail(self, msg):
        self._updates["error"], self._checking = msg, False
        self.changed.emit()

    @Slot()
    def update(self):
        self._actions.propose(tr("updates_title"), update.commands(gui=True), lambda ok: self.checkUpdates())

    @Slot()
    def refreshInfo(self):
        self._info = system_info()
        self.changed.emit()
