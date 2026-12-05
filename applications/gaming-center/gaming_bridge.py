"""Gaming Center : lanceurs installés, profils d'énergie (powerprofilesctl), GameMode, MangoHud."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot
from PySide6.QtGui import QGuiApplication

from sunflower_ui.i18n import tr
from sunflower_ui.tasks import run_async

# id, nom, programme natif, identifiant Flatpak
LAUNCHERS = [("steam", "Steam", "steam", "com.valvesoftware.Steam"),
             ("lutris", "Lutris", "lutris", "net.lutris.Lutris"),
             ("heroic", "Heroic Games Launcher", "heroic", "com.heroicgameslauncher.hgl"),
             ("bottles", "Bottles", "bottles", "com.usebottles.bottles")]
PROFILES = ("power-saver", "balanced", "performance")
MANGOHUD_LAUNCH_OPTION = "MANGOHUD=1 %command%"


def _out(argv: list[str], timeout: int = 10) -> str | None:
    if not shutil.which(argv[0]):
        return None
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C"))  # sorties non traduites : analysables
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def mangohud_env_file() -> Path:
    """Variable d'environnement de session (systemd environment.d), lue à la prochaine connexion."""
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "environment.d" / "sunflower-mangohud.conf"


def parse_ppd_list(text: str) -> tuple[str, list[str]]:
    """`powerprofilesctl list` : « * performance: » (actif) puis des lignes de détail indentées."""
    current, found = "", []
    for line in text.splitlines():
        m = re.match(r"^(\*?)\s*([a-z-]+):\s*$", line)
        if m:
            found.append(m.group(2))
            if m.group(1):
                current = m.group(2)
    return current, [p for p in PROFILES if p in found]


def parse_gamemode_status(text: str) -> str:
    """`gamemoded -s` → « gamemode is active » / « gamemode is inactive »."""
    t = text.strip().lower()
    return "active" if t.endswith(" active") else "inactive" if "inactive" in t else ""


def snapshot() -> dict:
    flatpaks = set((_out(["flatpak", "list", "--app", "--columns=application"]) or "").split())
    launchers = []
    for lid, name, prog, app_id in LAUNCHERS:
        native, fp = shutil.which(prog) is not None, app_id in flatpaks
        launchers.append({"id": lid, "name": name, "installed": native or fp,
                          "source": "repo" if native else "flathub" if fp else ""})
    ppd = _out(["powerprofilesctl", "list"])
    current, profiles = parse_ppd_list(ppd) if ppd else ("", [])
    gm = _out(["gamemoded", "-s"])
    return {"launchers": launchers,
            "ppd": ppd is not None, "profile": current, "profiles": profiles,
            "gamemode": shutil.which("gamemoded") is not None, "gamemodeStatus": parse_gamemode_status(gm or ""),
            "mangohud": shutil.which("mangohud") is not None, "mangohudGlobal": mangohud_env_file().exists()}


class GamingBridge(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: dict = {}
        self._loading = False
        self._error = ""

    @Property("QVariantMap", notify=changed)
    def data(self):
        return self._data

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property(str, constant=True)
    def mangohudLaunchOption(self):
        return MANGOHUD_LAUNCH_OPTION

    @Property(str, constant=True)
    def mangohudEnvPath(self):
        return str(mangohud_env_file())

    @Slot()
    def refresh(self):
        if self._loading:
            return
        self._loading, self._error = True, ""
        self.changed.emit()
        run_async(snapshot, self._done, self._fail)

    def _done(self, d):
        self._data, self._loading = d, False
        self.changed.emit()

    def _fail(self, msg):
        self._loading, self._error = False, msg
        self.changed.emit()

    @Slot(str, result=bool)
    def launch(self, lid: str) -> bool:
        entry = next((l for l in LAUNCHERS if l[0] == lid), None)
        if not entry:
            return False
        argv = [entry[2]] if shutil.which(entry[2]) else ["flatpak", "run", entry[3]]
        return bool(QProcess.startDetached(argv[0], argv[1:])[0])

    @Slot(str)
    def setProfile(self, profile: str):
        if profile not in PROFILES:
            return

        def work():
            p = subprocess.run(["powerprofilesctl", "set", profile], capture_output=True, text=True, timeout=15)
            if p.returncode != 0:
                raise RuntimeError(p.stderr.strip() or str(p.returncode))
        self._loading = True
        self.changed.emit()
        run_async(work, self._profile_set, self._fail)

    def _profile_set(self, _):
        self._loading = False
        self.refresh()

    @Slot(bool, result=str)
    def setMangohudGlobal(self, on: bool) -> str:
        f = mangohud_env_file()
        try:
            if on:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("# Sunflower OS — MangoHud pour toutes les applications Vulkan\nMANGOHUD=1\n")
            else:
                f.unlink(missing_ok=True)
        except OSError as e:
            return tr("common_error", e)
        self._data = dict(self._data, mangohudGlobal=on)
        self.changed.emit()
        return ""

    @Slot(str)
    def copy(self, text: str):
        cb = QGuiApplication.clipboard()
        if cb is not None:
            cb.setText(text)
