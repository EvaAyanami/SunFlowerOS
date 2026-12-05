"""Windows Center : préfixes Wine (~/.wine et $XDG_DATA_HOME/wineprefixes), création (wineboot),
lancement d'un .exe/.msi, verbes Winetricks, mise à la corbeille d'un préfixe, ouverture de Bottles."""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from PySide6.QtCore import Property, QFile, QObject, QProcess, QUrl, Signal, Slot

from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue

NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,63}$")
VERB_RE = re.compile(r"^[a-z0-9_][a-z0-9_.=-]*$")
BOTTLES_FLATPAK = "com.usebottles.bottles"


def prefix_root() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    return Path(base) / "wineprefixes"


def parse_reg_arch(text: str) -> str:
    """En-tête de system.reg : « #arch=win64 » ou « #arch=win32 »."""
    m = re.search(r"^#arch=(\w+)", text, re.M)
    return m.group(1) if m else ""


def list_prefixes(home: Path | None = None, root: Path | None = None) -> list[dict]:
    home, root = home or Path.home(), root or prefix_root()
    cands = [home / ".wine"] + (sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else [])
    out = []
    for p in cands:
        if not p.is_dir():
            continue
        reg = p / "system.reg"
        try:
            arch = parse_reg_arch(reg.read_text(errors="replace")[:4096]) if reg.exists() else ""
        except OSError:
            arch = ""
        out.append({"name": "~/.wine" if p == home / ".wine" else p.name, "path": str(p),
                    "arch": arch, "initialized": reg.exists()})
    return out


def run_argv(prefix: str, exe: str) -> list[str]:
    ext = Path(exe).suffix.lower()
    if ext == ".msi":
        return ["env", f"WINEPREFIX={prefix}", "wine", "msiexec", "/i", exe]
    if ext == ".exe":
        return ["env", f"WINEPREFIX={prefix}", "wine", exe]
    raise ValueError(exe)


def winetricks_argv(prefix: str, verbs: str) -> list[str]:
    vs = verbs.split()
    if not vs or not all(VERB_RE.match(v) for v in vs):
        raise ValueError(verbs)
    return ["env", f"WINEPREFIX={prefix}", "winetricks", "-q", *vs]


def _local(u: str) -> str:
    return QUrl(u).toLocalFile() if u.startswith("file:") else u


class WindowsBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._prefixes: list[dict] = []
        self._bottles = False

    @Property("QVariantList", notify=changed)
    def prefixes(self):
        return self._prefixes

    @Property(bool, constant=True)
    def wine(self):
        return shutil.which("wine") is not None

    @Property(bool, constant=True)
    def winetricks(self):
        return shutil.which("winetricks") is not None

    @Property(bool, notify=changed)
    def bottles(self):
        return self._bottles

    @Property(str, constant=True)
    def root(self):
        return str(prefix_root())

    @Slot()
    def refresh(self):
        self._prefixes = list_prefixes()
        self._bottles = bool(shutil.which("bottles")) or (bool(shutil.which("flatpak")) and
                                                           QProcess.execute("flatpak", ["info", BOTTLES_FLATPAK]) == 0)
        self.changed.emit()

    def _known(self, path: str) -> bool:
        return any(p["path"] == path for p in self._prefixes)

    @Slot(str, result=str)
    def create(self, name: str) -> str:
        name = name.strip()
        if not NAME_RE.match(name):
            return tr("wine_bad_name")
        path = prefix_root() / name
        if path.exists():
            return tr("wine_exists")
        self._actions.propose(tr("wine_create_title", name),
                              [(["mkdir", "-p", str(path)], tr("wine_why_mkdir")),
                               (["env", f"WINEPREFIX={path}", "wineboot", "--init"], tr("wine_why_create"))],
                              lambda ok: self.refresh())
        return ""

    @Slot(str, str, result=str)
    def run(self, prefix: str, url: str) -> str:
        """Lance le programme détaché ; renvoie la commande lancée, ou "" en cas d'échec."""
        exe = _local(url)
        if not self._known(prefix) or not os.path.isfile(exe):
            return ""
        try:
            argv = run_argv(prefix, exe)
        except ValueError:
            return ""
        ok = QProcess.startDetached(argv[0], argv[1:], str(Path(exe).parent))[0]
        return " ".join(argv) if ok else ""

    @Slot(str, result=bool)
    def winecfg(self, prefix: str) -> bool:
        return self._known(prefix) and bool(QProcess.startDetached("env", [f"WINEPREFIX={prefix}", "winecfg"])[0])

    @Slot(str, str, result=str)
    def installVerbs(self, prefix: str, verbs: str) -> str:
        if not self._known(prefix):
            return tr("wine_bad_verbs")
        try:
            argv = winetricks_argv(prefix, verbs)
        except ValueError:
            return tr("wine_bad_verbs")
        self._actions.propose(tr("wine_tricks_title"), [(argv, tr("wine_why_tricks", verbs.strip()))])
        return ""

    @Slot(str, result=bool)
    def trash(self, prefix: str) -> bool:
        """Corbeille (récupérable), jamais de suppression définitive."""
        if not self._known(prefix):
            return False
        res = QFile.moveToTrash(prefix)
        ok = res[0] if isinstance(res, tuple) else bool(res)
        self.refresh()
        return ok

    @Slot(result=bool)
    def openBottles(self) -> bool:
        argv = ["bottles"] if shutil.which("bottles") else ["flatpak", "run", BOTTLES_FLATPAK]
        return bool(QProcess.startDetached(argv[0], argv[1:])[0])
