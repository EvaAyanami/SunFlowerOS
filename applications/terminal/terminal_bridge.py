"""Terminal : lanceur et gestionnaire de profils pour Konsole (l'émulateur de terminal de Plasma).

- profils Konsole (~/.local/share/konsole/*.profile) : création, modification, profil par défaut
  (~/.config/konsolerc, [Desktop Entry] DefaultProfile=) ;
- thèmes de couleurs Sunflower générés depuis assets/branding/tokens.json (*.colorscheme) ;
- favoris SSH lus dans ~/.ssh/config, ouverts dans Konsole (`konsole -e ssh <alias>`) ;
- mode pédagogique : explique une commande avec man, tldr et l'aide des commandes internes de
  bash, SANS JAMAIS l'exécuter (on ne lance ni la commande ni son --help).
"""
from __future__ import annotations

import configparser
import io
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot
from PySide6.QtGui import QFont, QFontDatabase

from sunflower_ui import tokens
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import run_async

SCHEMES = {"Sunflower-Sombre": ("dark", "Sunflower Sombre"), "Sunflower-Clair": ("light", "Sunflower Clair")}
BUILTINS = {"cd", "echo", "export", "alias", "unalias", "source", ".", "set", "unset", "exit", "history", "type",
            "ulimit", "umask", "read", "jobs", "fg", "bg", "wait", "eval", "exec", "printf", "test", "[", "kill",
            "pushd", "popd", "dirs", "shopt", "trap", "hash", "command", "builtin", "let", "local", "declare"}
DANGERS = [
    (re.compile(r"\brm\s+(-\w*[rR]\w*\s+)+(-\S+\s+)*(/|~|\*|/\*)(\s|$)"), "term_danger_rm"),
    (re.compile(r"\b(mkfs(\.\w+)?|wipefs)\b"), "term_danger_mkfs"),
    (re.compile(r"\bdd\b.*\bof=/dev/"), "term_danger_dd"),
    (re.compile(r":\(\)\s*\{"), "term_danger_fork"),
    (re.compile(r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b"), "term_danger_pipe"),
    (re.compile(r"\bchmod\s+(-R\s+)?777\b"), "term_danger_chmod"),
    (re.compile(r">\s*/dev/(sd|nvme|vd)"), "term_danger_dd"),
    (re.compile(r"^\s*(sudo|pkexec|doas)\b"), "term_danger_root"),
]
_ALIAS = re.compile(r"^[A-Za-z0-9_.@-]+$")
_PROFILE = re.compile(r"^[\w][\w .-]{0,60}$")


def konsole_dir() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "konsole"


def konsolerc() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "konsolerc"


def _ini() -> configparser.ConfigParser:
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str                         # KConfig est sensible à la casse
    return cp


def _write_ini(cp: configparser.ConfigParser, path: Path) -> None:
    buf = io.StringIO()
    cp.write(buf, space_around_delimiters=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue(), encoding="utf-8")


# ---------------------------------------------------------------------------------------------
# Thèmes de couleurs (jetons Sunflower → .colorscheme Konsole)
# ---------------------------------------------------------------------------------------------
def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _mix(a: str, b: str, t: float = 0.5) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ra, rb))


def ansi_palette(p: dict, dark: bool) -> dict[str, str]:
    """Couleurs Konsole dérivées des jetons. shortcut: magenta et cyan n'existent pas dans les
    jetons, ils sont mélangés (danger+info, success+info) ; à remplacer si tokens.json les ajoute."""
    base = {"Background": p["bg"], "Foreground": p["text"],
            "Color0": p["surface_alt"] if dark else p["text"], "Color1": p["danger"], "Color2": p["success"],
            "Color3": p["accent"] if dark else p["warning"], "Color4": p["focus"], "Color5": _mix(p["danger"], p["info"]),
            "Color6": _mix(p["success"], p["info"]), "Color7": p["text_muted"] if dark else p["border"]}
    target = "#FFFFFF" if dark else "#000000"
    out = dict(base)
    for k, v in base.items():
        out[k + "Intense"] = _mix(v, target, 0.25) if k != "Background" else v
    return out


def colorscheme_text(description: str, colors: dict[str, str]) -> str:
    cp = _ini()
    for k, v in colors.items():
        cp[k] = {"Color": ",".join(str(c) for c in _rgb(v))}
    cp["General"] = {"Description": description, "Opacity": "1", "Wallpaper": ""}
    buf = io.StringIO()
    cp.write(buf, space_around_delimiters=False)
    return buf.getvalue()


def sunflower_schemes(palettes: dict | None = None) -> dict[str, dict]:
    pal = palettes or tokens.load()[0]["colors"]
    return {name: {"description": desc, "colors": ansi_palette(pal[mode], mode == "dark")}
            for name, (mode, desc) in SCHEMES.items()}


def install_schemes(directory: Path, palettes: dict | None = None) -> list[str]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for name, s in sunflower_schemes(palettes).items():
        f = directory / f"{name}.colorscheme"
        f.write_text(colorscheme_text(s["description"], s["colors"]), encoding="utf-8")
        written.append(str(f))
    return written


# ---------------------------------------------------------------------------------------------
# Profils
# ---------------------------------------------------------------------------------------------
def read_profile(path: Path) -> dict:
    cp = _ini()
    cp.read(path, encoding="utf-8")
    font = cp.get("Appearance", "Font", fallback="")
    fam, size = (font.split(",") + ["", ""])[:2] if font else ("", "")
    return {"file": path.name, "path": str(path), "name": cp.get("General", "Name", fallback=path.stem),
            "scheme": cp.get("Appearance", "ColorScheme", fallback=""), "fontFamily": fam,
            "fontSize": int(size) if size.isdigit() else 0, "command": cp.get("General", "Command", fallback=""),
            "directory": cp.get("General", "Directory", fallback="")}


def list_profiles(directory: Path) -> list[dict]:
    return [read_profile(p) for p in sorted(directory.glob("*.profile"))] if directory.is_dir() else []


def save_profile(directory: Path, name: str, scheme: str, family: str, size: int, command: str = "",
                 workdir: str = "") -> Path:
    """Crée ou met à jour <nom>.profile en conservant les clés que Sunflower ne gère pas."""
    name = name.strip()
    if not _PROFILE.match(name):
        raise ValueError(tr("term_err_profile_name"))
    path = directory / f"{name}.profile"
    cp = _ini()
    if path.exists():
        cp.read(path, encoding="utf-8")
    for sec in ("Appearance", "General"):
        if not cp.has_section(sec):
            cp.add_section(sec)
    cp["General"]["Name"] = name
    cp["General"].setdefault("Parent", "FALLBACK/")
    for key, val in (("Command", command.strip()), ("Directory", workdir.strip())):
        if val:
            cp["General"][key] = val
        else:
            cp.remove_option("General", key)
    if scheme:
        cp["Appearance"]["ColorScheme"] = scheme
    if family:
        cp["Appearance"]["Font"] = QFont(family, int(size) or 11).toString()
    _write_ini(cp, path)
    return path


def default_profile(rc: Path) -> str:
    cp = _ini()
    cp.read(rc, encoding="utf-8")
    return cp.get("Desktop Entry", "DefaultProfile", fallback="")


def set_default_profile(rc: Path, filename: str) -> None:
    cp = _ini()
    if rc.exists():
        cp.read(rc, encoding="utf-8")
    if not cp.has_section("Desktop Entry"):
        cp.add_section("Desktop Entry")
    cp["Desktop Entry"]["DefaultProfile"] = filename
    _write_ini(cp, rc)


def scheme_names(directory: Path) -> list[str]:
    names = set(SCHEMES)
    for d in (directory, Path("/usr/share/konsole")):
        if d.is_dir():
            names |= {f.stem for f in d.glob("*.colorscheme")}
    return sorted(names, key=lambda n: (not n.startswith("Sunflower"), n.lower()))


# ---------------------------------------------------------------------------------------------
# SSH
# ---------------------------------------------------------------------------------------------
def parse_ssh_config(text: str) -> list[dict]:
    """Entrées `Host` sans motif (*, ?, !) de ~/.ssh/config ; les blocs `Match` sont ignorés."""
    hosts: list[dict] = []
    current: list[dict] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.match(r"^(\S+?)\s*(?:=\s*|\s+)(.+)$", line)
        if not m:
            continue
        key, val = m.group(1).lower(), m.group(2).strip()
        if key == "host":
            current = []
            for alias in shlex.split(val):
                if not any(c in alias for c in "*?!"):
                    h = {"alias": alias, "hostname": "", "user": "", "port": "", "identity": ""}
                    hosts.append(h)
                    current.append(h)
        elif key == "match":
            current = []
        else:
            field = {"hostname": "hostname", "user": "user", "port": "port", "identityfile": "identity"}.get(key)
            for h in current:
                if field and not h[field]:          # ssh : la première valeur l'emporte
                    h[field] = val
    return hosts


def ssh_config_path() -> Path:
    return Path.home() / ".ssh" / "config"


# ---------------------------------------------------------------------------------------------
# Mode pédagogique (rien n'est exécuté, sauf man / tldr / help sur le NOM de la commande)
# ---------------------------------------------------------------------------------------------
def split_segments(cmd: str) -> list[dict]:
    """Découpe aux opérateurs |, ||, &&, ; et renvoie [{text, op, words}]."""
    out = []
    parts = re.split(r"(\|\||&&|\||;)", cmd)
    op = ""
    for part in parts:
        if part in ("|", "||", "&&", ";"):
            op = part
            continue
        text = part.strip()
        if not text:
            continue
        try:
            words = shlex.split(text)
        except ValueError:
            words = text.split()
        out.append({"text": text, "op": op, "words": words})
        op = ""
    return out


def program_of(words: list[str]) -> tuple[str, bool]:
    """(programme, précédé de sudo/pkexec/doas). Ignore les affectations VAR=val en tête."""
    i, root = 0, False
    while i < len(words) and re.match(r"^\w+=", words[i]):
        i += 1
    while i < len(words) and words[i] in ("sudo", "pkexec", "doas", "env", "time", "nice"):
        root = root or words[i] in ("sudo", "pkexec", "doas")
        i += 1
        while i < len(words) and words[i].startswith("-"):
            i += 1
    return (words[i] if i < len(words) else ""), root


def strip_overstrike(text: str) -> str:
    """Retire le gras/souligné des pages man formatées (x\\bx, _\\bx) et les séquences ANSI."""
    text = re.sub(r".\x08", "", text)
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text)


def man_name_line(man: str) -> str:
    """Ligne de la section NAME/NOM : « ls - list directory contents »."""
    lines = man.splitlines()
    for i, l in enumerate(lines):
        if l.strip().upper() in ("NAME", "NOM"):
            body = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and not nxt.startswith((" ", "\t")):
                    break
                if nxt.strip():
                    body.append(nxt.strip())
            return " ".join(body)
    return ""


def option_help(man: str, opt: str) -> str:
    """Paragraphe de la page man qui documente l'option (ex. -l, --all, -la → -l puis -a)."""
    lines = man.splitlines()
    key = opt.split("=", 1)[0]
    rx = re.compile(rf"^\s+(?:-\w,\s+)?{re.escape(key)}(?![\w-])")
    for i, l in enumerate(lines):
        if rx.match(l):
            indent = len(l) - len(l.lstrip())
            out = [l.strip()]
            for nxt in lines[i + 1:i + 8]:
                if not nxt.strip() or (len(nxt) - len(nxt.lstrip())) <= indent:
                    break
                out.append(nxt.strip())
            return " ".join(out)
    return ""


def expand_options(words: list[str]) -> list[str]:
    """-la → -l, -a ; --all reste tel quel."""
    out = []
    for w in words:
        if w.startswith("--") and len(w) > 2:
            out.append(w)
        elif re.match(r"^-[A-Za-z]{2,}$", w):
            out += [f"-{c}" for c in w[1:]]
        elif re.match(r"^-[A-Za-z0-9]$", w):
            out.append(w)
    return out


def dangers(cmd: str) -> list[str]:
    return [tr(key) for rx, key in DANGERS if rx.search(cmd)]


def _capture(argv: list[str], timeout: float = 8) -> str:
    if not shutil.which(argv[0]):
        return ""
    env = dict(os.environ, MANWIDTH="90", MANPAGER="cat", PAGER="cat", NO_COLOR="1", TERM="dumb")
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return strip_overstrike(r.stdout) if r.returncode == 0 else ""


def explain(cmd: str) -> dict:
    segs = []
    for seg in split_segments(cmd)[:5]:
        prog, root = program_of(seg["words"])
        info = {"text": seg["text"], "op": seg["op"], "program": prog, "root": root, "kind": "missing",
                "summary": "", "tldr": "", "options": []}
        if not prog or not re.match(r"^[\w.+\[-]+$", prog):
            segs.append(info)
            continue
        if prog in BUILTINS:
            info["kind"] = "builtin"
            info["summary"] = _capture(["bash", "-c", f"help -d {shlex.quote(prog)}"]).strip()
            man = ""
        else:
            info["kind"] = "program" if shutil.which(prog) else "missing"
            man = _capture(["man", "-P", "cat", prog])
            info["summary"] = man_name_line(man)
        info["tldr"] = _capture(["tldr", prog]).strip()[:2500]
        idx = seg["words"].index(prog) if prog in seg["words"] else 0
        for o in expand_options(seg["words"][idx + 1:]):
            info["options"].append({"option": o, "help": option_help(man, o) if man else ""})
        segs.append(info)
    return {"command": cmd, "segments": segs, "dangers": dangers(cmd),
            "tools": {"man": shutil.which("man") is not None, "tldr": shutil.which("tldr") is not None}}


# ---------------------------------------------------------------------------------------------
# Pont QML
# ---------------------------------------------------------------------------------------------
class TerminalBridge(QObject):
    changed = Signal()
    explained = Signal()
    notify = Signal(str, str)

    def __init__(self, directory: Path | None = None, rc: Path | None = None, ssh_config: Path | None = None,
                 parent=None):
        super().__init__(parent)
        self._dir = directory or konsole_dir()
        self._rc = rc or konsolerc()
        self._ssh = ssh_config or ssh_config_path()
        self._explain: dict = {}
        self._busy = False

    @Property(bool, constant=True)
    def konsoleAvailable(self):
        return shutil.which("konsole") is not None

    @Property(str, constant=True)
    def profileDir(self):
        return str(self._dir)

    # ---- profils -----------------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def profiles(self):
        d = default_profile(self._rc)
        return [dict(p, isDefault=p["file"] == d) for p in list_profiles(self._dir)]

    @Property("QVariantList", notify=changed)
    def schemes(self):
        return scheme_names(self._dir)

    @Property("QVariantList", constant=True)
    def monoFonts(self):
        fams = [f for f in QFontDatabase.families() if QFontDatabase.isFixedPitch(f)]
        pref = [f for f in ("JetBrains Mono", "Noto Sans Mono", "Hack", "DejaVu Sans Mono") if f in fams]
        return pref + sorted(f for f in fams if f not in pref and not f.startswith("."))

    @Slot(str, str, str, int, str, str)
    def saveProfile(self, name, scheme, family, size, command, workdir):
        try:
            p = save_profile(self._dir, name, scheme, family, size, command, workdir)
        except (ValueError, OSError) as e:
            self.notify.emit(str(e), "danger")
            return
        self.changed.emit()
        self.notify.emit(tr("term_profile_saved", str(p)), "success")

    @Slot(str)
    def setDefault(self, filename: str):
        try:
            set_default_profile(self._rc, filename)
        except OSError as e:
            self.notify.emit(str(e), "danger")
            return
        self.changed.emit()
        self.notify.emit(tr("term_default_set", filename), "success")

    @Slot(str)
    def openProfile(self, path: str):
        self._konsole(["--profile", path])

    def _konsole(self, args: list[str]):
        if not shutil.which("konsole"):
            self.notify.emit(tr("term_no_konsole"), "warning")
        elif not QProcess.startDetached("konsole", args):
            self.notify.emit(tr("term_launch_failed"), "danger")

    # ---- thèmes ------------------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def sunflowerSchemes(self):
        return [{"name": n, "description": s["description"], "colors": s["colors"],
                 "installed": (self._dir / f"{n}.colorscheme").exists(),
                 "path": str(self._dir / f"{n}.colorscheme")} for n, s in sunflower_schemes().items()]

    @Slot()
    def installSchemes(self):
        try:
            files = install_schemes(self._dir)
        except OSError as e:
            self.notify.emit(str(e), "danger")
            return
        self.changed.emit()
        self.notify.emit(tr("term_schemes_installed", len(files)), "success")

    # ---- SSH ---------------------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def sshHosts(self):
        try:
            return parse_ssh_config(self._ssh.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return []

    @Property(str, constant=True)
    def sshConfig(self):
        return str(self._ssh)

    @Slot(str)
    def openSsh(self, alias: str):
        if not _ALIAS.match(alias) or alias.startswith("-"):
            self.notify.emit(tr("term_err_alias"), "danger")
            return
        self._konsole(["-e", "ssh", alias])

    @Slot()
    def refresh(self):
        self.changed.emit()

    # ---- mode pédagogique --------------------------------------------------------------------
    @Property("QVariantMap", notify=explained)
    def explanation(self):
        return self._explain

    @Property(bool, notify=explained)
    def explaining(self):
        return self._busy

    @Slot(str)
    def explain(self, cmd: str):
        cmd = cmd.strip()
        if not cmd or self._busy:
            return
        self._busy = True
        self.explained.emit()
        run_async(lambda: explain(cmd), self._explained, self._explain_failed)

    def _explained(self, d):
        self._explain, self._busy = d, False
        self.explained.emit()

    def _explain_failed(self, msg):
        self._busy = False
        self.explained.emit()
        self.notify.emit(msg, "danger")
