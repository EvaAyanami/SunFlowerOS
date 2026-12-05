"""Backup Center : sauvegardes restic (dépôt local), vérification `restic check`, instantanés snapper.

Le mot de passe du dépôt n'apparaît jamais dans une ligne de commande : il est passé à restic par
un fichier temporaire 0600 (`--password-file`, supprimé dès la fin de l'action) ou par la variable
RESTIC_PASSWORD pour la lecture des instantanés. Il est gardé en mémoire pour la session, et dans
le trousseau (Secret Service via `keyring`) seulement si l'utilisateur le demande.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import pkg  # noqa: E402

KEYRING_SERVICE = "sunflower-backup"
SNAP_ID = re.compile(r"^[0-9a-f]{8,64}$")


def config_path() -> Path:
    return paths.config_dir() / "backup.json"


def load_config(path: Path | None = None) -> dict:
    try:
        d = json.loads((path or config_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {"repo": str(d.get("repo", "")), "sources": [str(s) for s in d.get("sources", []) if s]}


def save_config(cfg: dict, path: Path | None = None) -> None:
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def parse_snapshots(text: str) -> list[dict]:
    """`restic snapshots --json` → du plus récent au plus ancien."""
    out = [{"id": s.get("short_id") or s.get("id", "")[:8], "time": s.get("time", "")[:16].replace("T", " "),
            "paths": ", ".join(s.get("paths", [])), "host": s.get("hostname", "")}
           for s in json.loads(text or "[]")]
    return sorted(out, key=lambda s: s["time"], reverse=True)


def restic_base(repo: str, pwfile: str) -> list[str]:
    if not repo or not os.path.isabs(repo):
        raise ValueError(repo)
    return ["restic", "-r", repo, "--password-file", pwfile]


def backup_commands(repo: str, pwfile: str, sources: list[str]) -> list[tuple]:
    """Sauvegarde PUIS vérification : la file s'arrête à la première erreur, donc « réussi »
    n'est affiché que si `restic check` a validé le dépôt."""
    if not sources or not all(os.path.isabs(s) for s in sources):
        raise ValueError(sources)
    base = restic_base(repo, pwfile)
    return [(base + ["backup", "--", *sources], tr("bak_why_backup")),
            (base + ["check"], tr("bak_why_check"))]


def restore_command(repo: str, pwfile: str, snap: str, target: str) -> tuple:
    if not SNAP_ID.match(snap) or not os.path.isabs(target):
        raise ValueError(snap)
    return (restic_base(repo, pwfile) + ["restore", snap, "--target", target, "--verify"], tr("bak_why_restore", target))


class Secrets:
    """Mot de passe par dépôt dans le Secret Service ; refus explicite si `keyring` est absent."""

    def __init__(self):
        self._kr = None
        try:
            import keyring  # type: ignore
            import keyring.backends.fail  # type: ignore
            if not isinstance(keyring.get_keyring(), keyring.backends.fail.Keyring):
                self._kr = keyring
        except Exception:  # module absent ou trousseau cassé : jamais de repli en clair
            self._kr = None

    @property
    def available(self) -> bool:
        return self._kr is not None

    def get(self, repo: str) -> str:
        try:
            return (self._kr.get_password(KEYRING_SERVICE, repo) or "") if self._kr else ""
        except Exception:
            return ""

    def set(self, repo: str, pw: str) -> None:
        self._kr.set_password(KEYRING_SERVICE, repo, pw)

    def delete(self, repo: str) -> None:
        try:
            if self._kr:
                self._kr.delete_password(KEYRING_SERVICE, repo)
        except Exception:
            pass


def _local(url_or_path: str) -> str:
    return QUrl(url_or_path).toLocalFile() if url_or_path.startswith("file:") else url_or_path


class BackupBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, cfg_path: Path | None = None, secrets: Secrets | None = None, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._cfg_path = cfg_path
        self._cfg = load_config(cfg_path)
        self._secrets = secrets or Secrets()
        self._restic = shutil.which("restic") is not None
        self._pw = ""
        self._pwfile = ""
        self._snaps: list[dict] = []
        self._loading = False
        self._error = ""
        self._result, self._result_ok = "", False
        self._snapper = {"available": shutil.which("snapper") is not None, "output": "", "error": ""}
        actions.changed.connect(self._cleanup)

    # ---- état ---------------------------------------------------------------------------------
    @Property(bool, notify=changed)
    def resticAvailable(self):
        return self._restic

    @Property(str, notify=changed)
    def repo(self):
        return self._cfg["repo"]

    @Property("QStringList", notify=changed)
    def sources(self):
        return self._cfg["sources"]

    @Property(bool, notify=changed)
    def hasPassword(self):
        return bool(self._pw or (self._cfg["repo"] and self._secrets.get(self._cfg["repo"])))

    @Property(bool, constant=True)
    def keyringAvailable(self):
        return self._secrets.available

    @Property("QVariantList", notify=changed)
    def snapshots(self):
        return self._snaps

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property(str, notify=changed)
    def result(self):
        return self._result

    @Property(bool, notify=changed)
    def resultOk(self):
        return self._result_ok

    @Property("QVariantMap", notify=changed)
    def snapper(self):
        return self._snapper

    # ---- configuration ------------------------------------------------------------------------
    def _save(self):
        try:
            save_config(self._cfg, self._cfg_path)
        except OSError as e:
            self._error = tr("common_error", e)
        self.changed.emit()

    @Slot(str)
    def setRepo(self, url: str):
        self._cfg["repo"], self._pw, self._snaps = _local(url), "", []
        self._save()

    @Slot(str)
    def addSource(self, url: str):
        p = _local(url)
        if p and p not in self._cfg["sources"]:
            self._cfg["sources"].append(p)
            self._save()

    @Slot(str)
    def removeSource(self, p: str):
        self._cfg["sources"] = [s for s in self._cfg["sources"] if s != p]
        self._save()

    @Slot(str, bool, result=str)
    def setPassword(self, pw: str, remember: bool) -> str:
        if not pw:
            return tr("bak_need_password")
        self._pw = pw
        if remember:
            if not self._secrets.available:
                return tr("bak_keyring_unavailable")
            try:
                self._secrets.set(self._cfg["repo"], pw)
            except Exception as e:
                return tr("common_error", type(e).__name__)
        self.changed.emit()
        return ""

    @Slot()
    def forgetPassword(self):
        self._pw = ""
        self._secrets.delete(self._cfg["repo"])
        self.changed.emit()

    def _password(self) -> str:
        return self._pw or self._secrets.get(self._cfg["repo"])

    # ---- actions restic -----------------------------------------------------------------------
    def _write_pwfile(self, pw: str) -> str:
        self._cleanup(force=True)
        fd, name = tempfile.mkstemp(prefix="sunflower-restic-", dir=os.environ.get("XDG_RUNTIME_DIR") or None)
        with os.fdopen(fd, "w") as f:      # mkstemp : fichier 0600
            f.write(pw)
        self._pwfile = name
        return name

    def _cleanup(self, force: bool = False):
        if self._pwfile and (force or self._actions.state not in ("pending", "running")):
            try:
                os.unlink(self._pwfile)
            except OSError:
                pass
            self._pwfile = ""

    def _propose(self, title: str, build, on_done=None) -> str:
        """Construit les commandes avec un fichier de mot de passe frais ; renvoie une erreur ou ""."""
        pw = self._password()
        if not pw:
            return tr("bak_need_password")
        try:
            cmds = build(self._write_pwfile(pw))
        except ValueError:
            self._cleanup(force=True)
            return tr("bak_bad_config")
        self._actions.propose(title, cmds, on_done)
        return ""

    @Slot(result=str)
    def initRepo(self) -> str:
        return self._propose(tr("bak_init_title"),
                             lambda f: [(restic_base(self.repo, f) + ["init"], tr("bak_why_init", self.repo))])

    @Slot(result=str)
    def backup(self) -> str:
        self._result = ""
        return self._propose(tr("bak_backup_title"), lambda f: backup_commands(self.repo, f, self.sources),
                             self._backup_done)

    def _backup_done(self, ok: bool):
        failed_step = self._actions.currentIndex
        self._result_ok = ok
        self._result = tr("bak_result_ok") if ok else (tr("bak_result_check_failed") if failed_step == 1
                                                       else tr("bak_result_failed"))
        self.changed.emit()
        if ok:
            self.listSnapshots()

    @Slot(result=str)
    def check(self) -> str:
        return self._propose(tr("bak_check_title"),
                             lambda f: [(restic_base(self.repo, f) + ["check"], tr("bak_why_check"))])

    @Slot(str, str, result=str)
    def restore(self, snap: str, target_url: str) -> str:
        target = _local(target_url)
        return self._propose(tr("bak_restore_title", snap), lambda f: [restore_command(self.repo, f, snap, target)])

    @Slot()
    def listSnapshots(self):
        pw, repo = self._password(), self.repo
        if self._loading or not pw or not repo or not self.resticAvailable:
            return
        self._loading, self._error = True, ""
        self.changed.emit()

        def work():
            env = dict(os.environ, RESTIC_PASSWORD=pw)
            p = subprocess.run(["restic", "-r", repo, "snapshots", "--json"], capture_output=True, text=True,
                               timeout=120, env=env)
            if p.returncode != 0:
                raise RuntimeError(p.stderr.strip()[-400:] or str(p.returncode))
            return parse_snapshots(p.stdout)
        run_async(work, self._snaps_done, self._snaps_fail)

    def _snaps_done(self, snaps):
        self._snaps, self._loading = snaps, False
        self.changed.emit()

    def _snaps_fail(self, msg):
        self._loading, self._error = False, msg
        self.changed.emit()

    @Slot()
    def installRestic(self):
        self._actions.propose(tr("bak_install_title"), [pkg.package_install_command("restic")])

    # ---- snapper (Btrfs) ----------------------------------------------------------------------
    @Slot()
    def refreshSnapper(self):
        if not self._snapper["available"]:
            return

        def work():
            p = subprocess.run(["snapper", "list"], capture_output=True, text=True, timeout=30)
            return {"available": True, "output": p.stdout if p.returncode == 0 else "",
                    "error": "" if p.returncode == 0 else (p.stderr.strip() or str(p.returncode))}
        run_async(work, self._snapper_done, lambda m: self._snapper_done({"available": True, "output": "", "error": m}))

    def _snapper_done(self, d):
        self._snapper = d
        self.changed.emit()

    @Slot()
    def snapperAsAdmin(self):
        self._actions.propose(tr("bak_snapper_title"), [(["pkexec", "snapper", "list"], tr("bak_why_snapper"))])
