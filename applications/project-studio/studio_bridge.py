"""Project Studio : un carrefour de projets, pas un IDE.

Ouvre ou crée un dossier de projet avec les vrais outils (cargo new, python -m venv, meson init,
npm create vite), détecte le type, lance compilation et tests via l'aperçu de commandes
(ActionQueue : commande montrée, journal en direct), affiche git status/log et valide via le
CLI git, ouvre le projet dans l'éditeur installé (code, kate…), Konsole ou Dolphin.
« Comprendre ce projet » résume l'arborescence localement ; l'explication facultative passe par
Ollama en local (structure + extrait du README, jamais le code, jamais le cloud).

Les commandes n'utilisent pas de dossier de travail : chacune désigne le projet explicitement
(`git -C`, `--manifest-path`, `make -C`…) pour que le texte affiché soit exactement ce qui tourne.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

import ai_backend as be

SKIP_DIRS = {".git", "node_modules", "target", ".venv", "venv", "__pycache__", "build", "dist", ".mypy_cache",
             ".pytest_cache", ".tox", ".idea", ".vscode"}
MAX_FILES = 20000
LANGS = {".py": "Python", ".rs": "Rust", ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++",
         ".js": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
         ".html": "HTML", ".css": "CSS", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".sh": "Shell",
         ".qml": "QML", ".rb": "Ruby", ".php": "PHP", ".lua": "Lua", ".zig": "Zig", ".md": "Markdown",
         ".toml": "TOML", ".json": "JSON", ".yaml": "YAML", ".yml": "YAML"}
MARKERS = [("rust", "Cargo.toml"), ("python", "pyproject.toml"), ("python", "setup.py"),
           ("python", "requirements.txt"), ("node", "package.json"), ("meson", "meson.build"),
           ("cmake", "CMakeLists.txt"), ("go", "go.mod"), ("make", "Makefile")]
TEMPLATES = ("python", "rust", "c", "web")
EDITORS = [("code", "Visual Studio Code"), ("codium", "VSCodium"), ("kate", "Kate"), ("kwrite", "KWrite"),
           ("gnome-text-editor", "Éditeur de texte")]
_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


# ---------------------------------------------------------------------------------------------
# Logique pure
# ---------------------------------------------------------------------------------------------
def detect_kinds(p: Path) -> list[str]:
    out = []
    for kind, marker in MARKERS:
        if (p / marker).exists() and kind not in out:
            out.append(kind)
    return out


def project_commands(p: Path, kind: str) -> list[dict]:
    """Commandes de compilation / test / exécution pour un type de projet (argv explicites)."""
    s = str(p)
    py = str(p / ".venv/bin/python") if (p / ".venv/bin/python").exists() else "python3"
    table = {
        "rust": [("build", ["cargo", "build", "--manifest-path", f"{s}/Cargo.toml"]),
                 ("test", ["cargo", "test", "--manifest-path", f"{s}/Cargo.toml"]),
                 ("run", ["cargo", "run", "--manifest-path", f"{s}/Cargo.toml"])],
        "python": [("check", [py, "-m", "compileall", "-q", s]),
                   ("test", [py, "-m", "pytest", s])],
        "node": [("install", ["npm", "--prefix", s, "install"]),
                 ("build", ["npm", "--prefix", s, "run", "build"]),
                 ("test", ["npm", "--prefix", s, "test"])],
        "meson": [("configure", ["meson", "setup", f"{s}/build", s]),
                  ("build", ["meson", "compile", "-C", f"{s}/build"]),
                  ("test", ["meson", "test", "-C", f"{s}/build"])],
        "cmake": [("configure", ["cmake", "-S", s, "-B", f"{s}/build"]),
                  ("build", ["cmake", "--build", f"{s}/build"]),
                  ("test", ["ctest", "--test-dir", f"{s}/build"])],
        "go": [("build", ["go", "-C", s, "build", "./..."]), ("test", ["go", "-C", s, "test", "./..."])],
        "make": [("build", ["make", "-C", s]), ("test", ["make", "-C", s, "test"])],
    }
    return [{"id": f"{kind}:{i}", "action": a, "argv": argv, "text": " ".join(argv)}
            for i, (a, argv) in enumerate(table.get(kind, []))]


def validate_new(parent: str, name: str) -> str:
    """Message d'erreur (clé de traduction) ou "" si la création est possible."""
    if not _NAME.match(name or ""):
        return "studio_err_name"
    if not parent or not Path(parent).is_dir():
        return "studio_err_parent"
    if (Path(parent) / name).exists():
        return "studio_err_exists"
    return ""


def template_commands(kind: str, parent: str, name: str) -> list[tuple[list[str], str]]:
    d = str(Path(parent) / name)
    if kind == "python":
        return [(["mkdir", "-p", d], tr("studio_why_mkdir")),
                (["python3", "-m", "venv", f"{d}/.venv"], tr("studio_why_venv")),
                (["git", "init", d], tr("studio_why_git"))]
    if kind == "rust":
        return [(["cargo", "new", d], tr("studio_why_cargo"))]
    if kind == "c":
        return [(["mkdir", "-p", d], tr("studio_why_mkdir")),
                (["meson", "init", "-C", d, "--name", name, "--language", "c"], tr("studio_why_meson")),
                (["git", "init", d], tr("studio_why_git"))]
    if kind == "web":
        return [(["npm", "create", "--yes", "vite@latest", d, "--", "--template", "vanilla"], tr("studio_why_vite")),
                (["git", "init", d], tr("studio_why_git"))]
    raise ValueError(kind)


def parse_git_status(text: str) -> dict:
    """`git status --porcelain=v1 -b` → branche, avance/retard, fichiers."""
    out = {"branch": "", "ahead": 0, "behind": 0, "files": []}
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:]
            m = re.match(r"(?:No commits yet on |Initial commit on )(\S+)", head)
            if m:
                out["branch"] = m.group(1)
                continue
            out["branch"] = head.split("...")[0].split(" ")[0]
            for k in ("ahead", "behind"):
                mm = re.search(rf"{k} (\d+)", head)
                if mm:
                    out[k] = int(mm.group(1))
        elif len(line) > 3:
            path = line[3:]
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            out["files"].append({"code": line[:2], "path": path.strip('"')})
    return out


def summarize(p: Path, max_files: int = MAX_FILES) -> dict:
    """Résumé local d'un dossier : fichiers, langages, entrées de premier niveau, README."""
    counts: dict[str, int] = {}
    n_files = size = 0
    truncated = False
    for root, dirs, files in os.walk(p):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for f in files:
            n_files += 1
            fp = Path(root) / f
            try:
                size += fp.stat().st_size
            except OSError:
                pass
            lang = LANGS.get(fp.suffix.lower())
            if lang:
                counts[lang] = counts.get(lang, 0) + 1
        if n_files >= max_files:
            truncated = True
            break
    total = sum(counts.values()) or 1
    langs = [{"name": k, "files": v, "percent": round(100 * v / total)} for k, v in
             sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    try:
        entries = sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
    except OSError:
        entries = []
    top = [{"name": e.name + ("/" if e.is_dir() else ""), "dir": e.is_dir()} for e in entries
           if e.name not in (".git",)][:60]
    readme_name, readme = "", ""
    for cand in ("README.md", "README.rst", "README.txt", "README", "readme.md"):
        if (p / cand).is_file():
            readme_name = cand
            try:
                readme = (p / cand).read_text(encoding="utf-8", errors="replace")[:6000]
            except OSError:
                pass
            break
    return {"files": n_files, "size": size, "languages": langs, "top": top, "readme": readme,
            "readmeName": readme_name, "kinds": detect_kinds(p), "truncated": truncated,
            "git": (p / ".git").exists()}


def explain_messages(name: str, s: dict) -> list[dict]:
    """Contexte envoyé au modèle LOCAL : structure et README uniquement, pas de code source."""
    tree = "\n".join(e["name"] for e in s["top"])
    langs = ", ".join(f"{l['name']} ({l['files']} fichiers)" for l in s["languages"][:8])
    user = (f"Projet « {name} ». Types détectés : {', '.join(s['kinds']) or 'inconnu'}. Langages : {langs}.\n"
            f"Contenu du dossier racine :\n{tree}\n\nREADME ({s['readmeName'] or 'absent'}) :\n{s['readme'][:3000]}\n\n"
            "Explique à un débutant, en français et en quelques paragraphes, à quoi sert ce projet, "
            "comment il est organisé et par où commencer pour le lire, le compiler et le tester.")
    return [{"role": "user", "content": user}]


def human_size(n: float) -> str:
    for unit in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or unit == "Go":
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def recent_path() -> Path:
    return paths.data_dir() / "studio.json"


def load_recent(path: Path) -> list[str]:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return [p for p in d.get("recent", []) if isinstance(p, str)][:10]
    except (OSError, ValueError, AttributeError):
        return []


def save_recent(path: Path, items: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"recent": items[:10]}, ensure_ascii=False, indent=2), encoding="utf-8")


def _git(p: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(p), *args], capture_output=True, text=True, timeout=15)
    return r.stdout if r.returncode == 0 else ""


# ---------------------------------------------------------------------------------------------
# Pont QML
# ---------------------------------------------------------------------------------------------
class StudioBridge(QObject):
    changed = Signal()
    gitChanged = Signal()
    aiChanged = Signal()
    notify = Signal(str, str)
    _chunk = Signal(str)

    def __init__(self, actions: ActionQueue, recent_file: Path | None = None, ollama: be.Ollama | None = None,
                 parent=None):
        super().__init__(parent)
        self._actions = actions
        self._recent_file = recent_file or recent_path()
        self._recent = load_recent(self._recent_file)
        self._path: Path | None = None
        self._summary: dict = {}
        self._scanning = False
        self._git = {"repo": False, "branch": "", "ahead": 0, "behind": 0, "files": [], "log": []}
        self._ollama = ollama or be.Ollama()
        self._ai_text, self._ai_busy = "", False
        self._stop = threading.Event()
        self._chunk.connect(self._on_chunk)

    # ---- projet ------------------------------------------------------------------------------
    @Property(str, notify=changed)
    def path(self):
        return str(self._path) if self._path else ""

    @Property(str, notify=changed)
    def name(self):
        return self._path.name if self._path else ""

    @Property("QVariantList", notify=changed)
    def recent(self):
        return [{"path": p, "name": Path(p).name, "exists": Path(p).is_dir()} for p in self._recent]

    @Property("QVariantMap", notify=changed)
    def summary(self):
        s = dict(self._summary)
        if s:
            s["sizeText"] = human_size(s["size"])
        return s

    @Property(bool, notify=changed)
    def scanning(self):
        return self._scanning

    @Property("QVariantList", notify=changed)
    def kinds(self):
        return detect_kinds(self._path) if self._path else []

    @Property("QVariantList", notify=changed)
    def commands(self):
        if not self._path:
            return []
        out = []
        for k in detect_kinds(self._path):
            for c in project_commands(self._path, k):
                out.append(dict(c, kind=k, label=tr(f"studio_action_{c['action']}"),
                                available=shutil.which(c["argv"][0]) is not None or os.path.isfile(c["argv"][0])))
        return out

    @Slot(str)
    def open(self, url: str):
        p = Path(QUrl(url).toLocalFile() if url.startswith("file:") else url).expanduser()
        if not p.is_dir():
            self.notify.emit(tr("studio_not_dir", str(p)), "danger")
            return
        self._path = p.resolve()
        self._recent = [str(self._path)] + [r for r in self._recent if r != str(self._path)]
        save_recent(self._recent_file, self._recent)
        self._summary, self._ai_text = {}, ""
        self.changed.emit()
        self.aiChanged.emit()
        self.rescan()
        self.refreshGit()

    @Slot()
    def rescan(self):
        if not self._path or self._scanning:
            return
        self._scanning = True
        self.changed.emit()
        p = self._path
        run_async(lambda: summarize(p), self._scanned, self._scan_failed)

    def _scanned(self, s):
        self._summary, self._scanning = s, False
        self.changed.emit()

    def _scan_failed(self, msg):
        self._scanning = False
        self.changed.emit()
        self.notify.emit(msg, "danger")

    @Slot(str)
    def forget(self, p: str):
        self._recent = [r for r in self._recent if r != p]
        save_recent(self._recent_file, self._recent)
        self.changed.emit()

    # ---- création ----------------------------------------------------------------------------
    @Property("QVariantList", constant=True)
    def templates(self):
        return [{"value": k, "label": tr(f"studio_tpl_{k}")} for k in TEMPLATES]

    @Property(str, constant=True)
    def defaultParent(self):
        for c in (Path.home() / "Projets", Path.home() / "Projects", Path.home()):
            if c.is_dir():
                return str(c)
        return str(Path.home())

    @Slot(str, result=str)
    def localPath(self, url: str) -> str:
        return QUrl(url).toLocalFile() if url.startswith("file:") else url

    @Slot(str, str, str, result="QVariantMap")
    def preview(self, kind: str, parent: str, name: str):
        parent = QUrl(parent).toLocalFile() if parent.startswith("file:") else parent
        err = validate_new(parent, name.strip())
        cmds = template_commands(kind, parent or "…", name.strip() or "…")
        return {"error": tr(err) if err else "", "text": "\n".join(" ".join(a) for a, _ in cmds)}

    @Slot(str, str, str)
    def create(self, kind: str, parent: str, name: str):
        parent = QUrl(parent).toLocalFile() if parent.startswith("file:") else parent
        name = name.strip()
        err = validate_new(parent, name)
        if err:
            self.notify.emit(tr(err), "danger")
            return
        target = str(Path(parent) / name)
        self._actions.propose(tr("studio_create_title", name), template_commands(kind, parent, name),
                              lambda ok: ok and self.open(target))

    # ---- compilation / tests -----------------------------------------------------------------
    @Slot(str)
    def run(self, cid: str):
        c = next((c for c in self.commands if c["id"] == cid), None)
        if c:
            self._actions.propose(tr("studio_run_title", c["label"], self.name), [(c["argv"], c["text"], False)],
                                  lambda ok: self.refreshGit())

    # ---- git ---------------------------------------------------------------------------------
    @Property("QVariantMap", notify=gitChanged)
    def git(self):
        return self._git

    @Property(bool, constant=True)
    def gitAvailable(self):
        return shutil.which("git") is not None

    @Slot()
    def refreshGit(self):
        p = self._path
        if not p or not self.gitAvailable:
            return

        def work():
            if not _git(p, "rev-parse", "--git-dir"):
                return {"repo": False, "branch": "", "ahead": 0, "behind": 0, "files": [], "log": []}
            st = parse_git_status(_git(p, "status", "--porcelain=v1", "-b"))
            log = [{"hash": l.split(" ", 1)[0], "subject": l.split(" ", 1)[1] if " " in l else ""}
                   for l in _git(p, "log", "--oneline", "--no-color", "-n", "20").splitlines() if l]
            return dict(st, repo=True, log=log)
        run_async(work, self._git_done, lambda m: self.notify.emit(m, "danger"))

    def _git_done(self, g):
        self._git = g
        self.gitChanged.emit()

    @Slot()
    def gitInit(self):
        if self._path:
            self._actions.propose(tr("studio_git_init_title"), [(["git", "init", str(self._path)], tr("studio_why_git"), False)],
                                  lambda ok: self.refreshGit())

    @Slot(str)
    def commit(self, message: str):
        message = message.strip()
        if not self._path or not message:
            return
        s = str(self._path)
        self._actions.propose(tr("studio_commit_title"),
                              [(["git", "-C", s, "add", "-A"], tr("studio_why_add"), False),
                               (["git", "-C", s, "commit", "-m", message], tr("studio_why_commit"), False)],
                              lambda ok: self.refreshGit())

    # ---- ouvrir ailleurs ---------------------------------------------------------------------
    @Property("QVariantList", constant=True)
    def editors(self):
        return [{"id": cmd, "name": name} for cmd, name in EDITORS if shutil.which(cmd)]

    @Property(bool, constant=True)
    def konsoleAvailable(self):
        return shutil.which("konsole") is not None

    @Property(bool, constant=True)
    def dolphinAvailable(self):
        return shutil.which("dolphin") is not None

    def _detach(self, argv: list[str]):
        if not QProcess.startDetached(argv[0], argv[1:]):
            self.notify.emit(tr("studio_launch_failed", argv[0]), "danger")

    @Slot(str)
    def openEditor(self, cmd: str):
        if self._path and cmd in {c for c, _ in EDITORS}:
            self._detach([cmd, str(self._path)])

    @Slot()
    def openTerminal(self):
        if self._path:
            self._detach(["konsole", "--workdir", str(self._path)])

    @Slot()
    def openFiles(self):
        if self._path:
            self._detach(["dolphin", str(self._path)])

    # ---- comprendre (Ollama local) -----------------------------------------------------------
    @Property(str, notify=aiChanged)
    def aiText(self):
        return self._ai_text

    @Property(bool, notify=aiChanged)
    def aiBusy(self):
        return self._ai_busy

    @Slot()
    def explain(self):
        if not self._summary or self._ai_busy:
            return
        self._ai_busy, self._ai_text = True, ""
        self._stop.clear()
        self.aiChanged.emit()
        msgs = explain_messages(self.name, self._summary)
        ollama = self._ollama

        def work():
            if not ollama.version():
                raise be.HttpError(tr("studio_ai_stopped"))
            tags = ollama.tags()
            if not tags:
                raise be.HttpError(tr("studio_ai_nomodel"))
            return ollama.chat(tags[0]["name"], msgs, self._chunk.emit, self._stop)
        run_async(work, self._ai_done, self._ai_fail)

    def _on_chunk(self, piece):
        self._ai_text += piece
        self.aiChanged.emit()

    def _ai_done(self, _):
        self._ai_busy = False
        self.aiChanged.emit()

    def _ai_fail(self, msg):
        self._ai_busy = False
        self._ai_text = tr("studio_ai_error", msg.split(": ", 1)[-1])
        self.aiChanged.emit()

    @Slot()
    def stopAi(self):
        self._stop.set()
