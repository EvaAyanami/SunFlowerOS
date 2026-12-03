"""Software Center : recherche pacman + Flatpak, détails, installation/suppression via aperçu."""
from __future__ import annotations

import shutil
import subprocess

from PySide6.QtCore import Property, QObject, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import pkg  # noqa: E402

MAX_RESULTS = 200
OFFICIAL = {"core", "extra", "multilib"}


def provenance(source: str, kind: str) -> str:
    if kind == "flatpak":
        return "flathub"
    if source == "sunflower":
        return "sunflower"
    if source == "aur":
        return "aur"
    return "repo"


def valid_term(term: str) -> bool:
    t = term.strip()
    return 2 <= len(t) <= 80 and not t.startswith("-") and "\n" not in t


def _run(argv: list[str], timeout: int = 60) -> tuple[int, str, str]:
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def search(term: str) -> dict:
    """Recherche réelle : `pacman -Ss` et `flatpak search`. Un outil absent est signalé, jamais simulé."""
    term = term.strip()
    out = {"results": [], "pacman": shutil.which("pacman") is not None,
           "flatpak": shutil.which("flatpak") is not None, "errors": []}
    if not valid_term(term):
        out["errors"].append(tr("software_bad_term"))
        return out
    results: list[pkg.SearchResult] = []
    if out["pacman"]:
        try:
            code, so, se = _run(["pacman", "-Ss", "--", term])
            if code == 0:          # 1 = aucun résultat
                results += pkg.parse_pacman_ss(so)
            elif se.strip():
                out["errors"].append(f"pacman : {se.strip()[:300]}")
        except (OSError, subprocess.SubprocessError) as e:
            out["errors"].append(f"pacman : {e}")
    if out["flatpak"]:
        try:
            code, so, se = _run(["flatpak", "search", f"--columns={pkg.FLATPAK_SEARCH_COLUMNS}", term])
            if code == 0:
                results += pkg.parse_flatpak_search(so)
            elif se.strip():
                out["errors"].append(f"flatpak : {se.strip()[:300]}")
        except (OSError, subprocess.SubprocessError) as e:
            out["errors"].append(f"flatpak : {e}")
    out["results"] = [to_dict(r) for r in results[:MAX_RESULTS]]
    out["truncated"] = len(results) > MAX_RESULTS
    return out


def to_dict(r: pkg.SearchResult) -> dict:
    return {"name": r.name, "version": r.version, "description": r.description, "source": r.source,
            "sourceLabel": r.source_label, "kind": r.kind, "installed": r.installed,
            "appId": r.app_id or "", "provenance": provenance(r.source, r.kind),
            "official": r.source in OFFICIAL or r.source.startswith("cachyos")}


def parse_flatpak_info(text: str) -> dict[str, str]:
    info: dict[str, str] = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip() and v.strip():
                info[k.strip()] = v.strip()
    return info


def details(name: str, kind: str, remote: str = "flathub") -> dict:
    if kind == "flatpak":
        if not shutil.which("flatpak"):
            return {"error": tr("software_flatpak_missing"), "fields": []}
        code, so, se = _run(["flatpak", "remote-info", remote, name], timeout=60)
        info = parse_flatpak_info(so) if code == 0 else {}
    else:
        if not shutil.which("pacman"):
            return {"error": tr("software_pacman_missing"), "fields": []}
        code, so, se = _run(["pacman", "-Si", "--", name], timeout=30)
        info = pkg.parse_pacman_si(so) if code == 0 else {}
    if not info:
        return {"error": (se or "").strip()[:300] or tr("software_no_details"), "fields": []}
    return {"error": "", "fields": [{"key": k, "value": v} for k, v in info.items()]}


class SoftwareBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._res = {"results": [], "pacman": shutil.which("pacman") is not None,
                     "flatpak": shutil.which("flatpak") is not None, "errors": [], "truncated": False}
        self._busy = False
        self._term = ""
        self._details = {"error": "", "fields": []}
        self._details_busy = False

    @Property("QVariantList", notify=changed)
    def results(self):
        return self._res["results"]

    @Property(bool, notify=changed)
    def pacmanAvailable(self):
        return self._res["pacman"]

    @Property(bool, notify=changed)
    def flatpakAvailable(self):
        return self._res["flatpak"]

    @Property("QVariantList", notify=changed)
    def errors(self):
        return self._res["errors"]

    @Property(bool, notify=changed)
    def truncated(self):
        return bool(self._res.get("truncated"))

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property(str, notify=changed)
    def term(self):
        return self._term

    @Property("QVariantMap", notify=changed)
    def detailsData(self):
        return self._details

    @Property(bool, notify=changed)
    def detailsBusy(self):
        return self._details_busy

    @Property("QVariantList", constant=True)
    def sourceLabels(self):
        return [{"key": k, "label": v, "provenance": provenance(k, "flatpak" if k == "flathub" else "pacman")}
                for k, v in pkg.SOURCE_LABELS.items()]

    @Slot(str)
    def search(self, term: str):
        if self._busy:
            return
        self._term = term.strip()
        self._busy = True
        self.changed.emit()
        run_async(lambda: search(term), self._done, self._fail)

    def _done(self, res):
        self._res, self._busy = res, False
        self.changed.emit()

    def _fail(self, msg):
        self._res["errors"], self._busy = [msg], False
        self.changed.emit()

    @Slot(str, str, str)
    def loadDetails(self, name: str, kind: str, remote: str):
        self._details_busy = True
        self._details = {"error": "", "fields": []}
        self.changed.emit()
        run_async(lambda: details(name, kind, remote or "flathub"), self._details_done,
                  lambda m: self._details_done({"error": m, "fields": []}))

    def _details_done(self, d):
        self._details, self._details_busy = d, False
        self.changed.emit()

    @Slot(str, str, str)
    def install(self, name: str, kind: str, remote: str):
        try:
            cmd = pkg.package_install_command(name, kind, remote or "flathub")
        except ValueError as e:
            self._res["errors"] = [str(e)]; self.changed.emit(); return
        self._actions.propose(tr("software_install_title", name), [cmd], lambda ok: self._after())

    @Slot(str, str)
    def remove(self, name: str, kind: str):
        try:
            cmd = pkg.package_remove_command(name, kind)
        except ValueError as e:
            self._res["errors"] = [str(e)]; self.changed.emit(); return
        self._actions.propose(tr("software_remove_title", name), [cmd], lambda ok: self._after())

    def _after(self):
        if self._term:
            self.search(self._term)
