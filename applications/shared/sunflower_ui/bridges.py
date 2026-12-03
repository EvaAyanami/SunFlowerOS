"""Ponts partagés (Welcome Center, System Center, Software Center) :
apparence, matériel/pilotes, modules. Chaque pont a une partie pure (fonctions `*_snapshot`,
testables sans interface) et une partie QObject qui l'exécute en arrière-plan."""
from __future__ import annotations

import configparser
import getpass
import os
import shutil
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from . import paths
from .i18n import tr
from .tasks import ActionQueue, Step, run_async

paths.ensure_core()
from sunflower_core import appearance, drivers, hw, modules, pkg  # noqa: E402

# ---------------------------------------------------------------------------------------------
# Apparence
# ---------------------------------------------------------------------------------------------
PLASMA_TOOLS = ("plasma-apply-colorscheme", "kwriteconfig6", "qdbus6")
_SCHEME_TO_THEME = {v: k for k, v in appearance.THEMES.items()}


def current_plasma_theme(config_home: str | None = None) -> str | None:
    """Lit le schéma de couleurs actif dans kdeglobals ([General] ColorScheme)."""
    base = config_home or os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    try:
        cp.read(Path(base) / "kdeglobals", encoding="utf-8")
    except (configparser.Error, OSError):
        return None
    return _SCHEME_TO_THEME.get(cp.get("General", "ColorScheme", fallback=""))


def missing_plasma_tools() -> list[str]:
    return [t for t in PLASMA_TOOLS if not shutil.which(t)]


class AppearanceBridge(QObject):
    changed = Signal()
    applied = Signal(bool, str)       # succès global, message lisible

    def __init__(self, native=None, parent=None):
        super().__init__(parent)
        self._native = native
        self._busy = False
        self._last: list[dict] = []
        self._plasma_theme = current_plasma_theme()

    @Property(bool, notify=changed)
    def available(self):
        return not missing_plasma_tools()

    @Property(str, notify=changed)
    def missingTools(self):
        return ", ".join(missing_plasma_tools())

    @Property(str, notify=changed)
    def plasmaTheme(self):
        return self._plasma_theme or ""

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property("QVariantList", notify=changed)
    def lastResults(self):
        return self._last

    @Property("QVariantList", constant=True)
    def dockEdges(self):
        return sorted(appearance.DOCK_EDGES)

    @staticmethod
    def build(theme="", edge="", size=0, autohide=None, reduce=None) -> list[list[str]]:
        return appearance.commands(theme=theme or None, dock_edge=edge or None, dock_size=int(size) or None,
                                   dock_autohide=autohide, reduce_motion=reduce)

    @Slot(str, result=str)
    def previewTheme(self, theme: str) -> str:
        """Aperçu immédiat dans l'application (sans toucher au bureau)."""
        if self._native is not None:
            self._native.scheme = theme
        return theme

    @Slot(str, str, int, "QVariant", "QVariant", result=str)
    def commandText(self, theme, edge, size, autohide, reduce) -> str:
        try:
            cmds = self.build(theme, edge, size, autohide, reduce)
        except ValueError as e:
            return str(e)
        return "\n".join(" ".join(c[:4]) + (" …" if len(c) > 4 else "") for c in cmds)

    @Slot(str, str, int, "QVariant", "QVariant")
    def apply(self, theme, edge, size, autohide, reduce):
        """Applique au bureau Plasma via sunflower_core.appearance (commandes utilisateur, sans root)."""
        try:
            cmds = self.build(theme, edge, size, autohide, reduce)
        except ValueError as e:
            self.applied.emit(False, str(e)); return
        if not cmds:
            self.applied.emit(True, tr("appearance_nothing")); return
        self._busy = True
        self.changed.emit()
        run_async(lambda: appearance.apply(cmds), self._done, self._fail)

    def _done(self, results):
        self._busy = False
        self._last = [{"label": l, "ok": ok, "msg": m} for l, ok, m in results]
        ok = all(r["ok"] for r in self._last)
        self._plasma_theme = current_plasma_theme()
        self.changed.emit()
        if ok:
            self.applied.emit(True, tr("appearance_applied"))
        else:
            bad = next(r for r in self._last if not r["ok"])
            self.applied.emit(False, tr("appearance_failed", bad["msg"] or bad["label"]))

    def _fail(self, msg):
        self._busy = False
        self.changed.emit()
        self.applied.emit(False, msg)


# ---------------------------------------------------------------------------------------------
# Matériel et pilotes
# ---------------------------------------------------------------------------------------------
def _gb(b) -> str:
    return tr("unit_gb", f"{b / 1e9:.1f}") if b else tr("common_unknown")


def hardware_snapshot(h: hw.Hardware | None = None, vram: int | None = -1) -> dict:
    """Résumé matériel + plan pilotes + vérification, en types simples pour le QML."""
    h = h or hw.detect()
    if vram == -1:
        vram = hw.detect_vram_bytes()
    kinds = {True: tr("gpu_integrated"), False: tr("gpu_dedicated"), None: tr("gpu_kind_unknown")}
    gpus = [{"name": g.name or f"{g.vendor_id}:{g.device_id}", "vendor": g.vendor, "kind": kinds[g.integrated],
             "driver": g.driver or tr("gpu_no_driver"), "slot": g.slot, "virtual": g.is_virtual,
             "bootVga": bool(g.boot_vga)} for g in h.gpus]
    p = drivers.plan(h)
    ver = [{"name": g.name or g.slot, "ok": ok, "msg": msg} for g, ok, msg in drivers.verify(h)]
    return {
        "cpu": h.cpu_model or tr("common_unknown"),
        "threads": str(h.cpu_threads or "?"),
        "cpuVendor": h.cpu_vendor or "",
        "ram": _gb(h.ram_bytes), "ramBytes": float(h.ram_bytes or 0),
        "vram": _gb(vram), "vramBytes": float(vram or 0),
        "virtualization": h.virtualization or tr("common_unknown"),
        "hybrid": h.hybrid,
        "gpus": gpus,
        "detected": bool(h.gpus or h.cpu_model or h.ram_bytes),
        "plan": {"summary": p.summary, "confidence": p.confidence, "notes": list(p.notes),
                 "packages": list(p.packages), "steps": list(p.steps),
                 "command": " ".join(p.command) if p.command else "",
                 "chwd": shutil.which("chwd") is not None},
        "verify": ver,
        "_plan_command": p.command,
        "_vendors": sorted({g.vendor for g in h.gpus}),
    }


class HardwareBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._data: dict = {}
        self._loading = False
        self._error = ""

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(bool, notify=changed)
    def ready(self):
        return bool(self._data)

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property("QVariantMap", notify=changed)
    def info(self):
        return {k: v for k, v in self._data.items() if not k.startswith("_")}

    def vendors(self) -> set[str]:
        return set(self._data.get("_vendors", []))

    @Slot()
    def refresh(self):
        if self._loading:
            return
        self._loading, self._error = True, ""
        self.changed.emit()
        run_async(hardware_snapshot, self._done, self._fail)

    def _done(self, d):
        self._data, self._loading = d, False
        self.changed.emit()

    def _fail(self, msg):
        self._loading, self._error = False, msg
        self.changed.emit()

    @Slot()
    def installDrivers(self):
        cmd = self._data.get("_plan_command")
        if cmd:
            self._actions.propose(tr("drivers_install_title"), [Step(cmd, tr("drivers_install_why"), True)],
                                  lambda ok: self.refresh())


# ---------------------------------------------------------------------------------------------
# Modules et profils
# ---------------------------------------------------------------------------------------------
def module_sources(m: modules.Module) -> list[dict]:
    out = []
    if m.repo:
        out.append({"kind": "repo", "label": tr("source_repo")})
    if m.flatpak:
        out.append({"kind": "flathub", "label": pkg.source_label("flathub")})
    if m.aur:
        out.append({"kind": "aur", "label": tr("source_aur_short")})
    return out


def modules_snapshot(directory: Path | None = None, check_installed: bool = True) -> dict:
    mods = modules.load_all(directory)
    profs = modules.load_profiles(directory)
    pacman = shutil.which("pacman") is not None
    items = []
    for m in mods.values():
        if not pacman or not check_installed or not m.repo:
            state = "unknown"
        else:
            state = "yes" if pkg.is_installed(m.repo[0]) else "no"
        items.append({"id": m.id, "name": m.name, "description": m.description, "category": m.category,
                      "required": m.required, "repo": list(m.repo), "flatpak": list(m.flatpak),
                      "aur": list(m.aur), "notes": list(m.notes), "installed": state,
                      "sources": module_sources(m), "services": list(m.services)})
    return {"modules": items, "pacman": pacman,
            "profiles": [{"id": p.id, "name": p.name, "description": p.description, "modules": list(p.modules)}
                         for p in profs.values()]}


class ModulesBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, hardware: HardwareBridge | None = None, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._hardware = hardware
        self._data = {"modules": [], "profiles": [], "pacman": shutil.which("pacman") is not None}
        self._loading = False
        self._error = ""
        self._mods: dict[str, modules.Module] = {}

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property("QVariantList", notify=changed)
    def items(self):
        return self._data["modules"]

    @Property("QVariantList", notify=changed)
    def profiles(self):
        return self._data["profiles"]

    @Property(bool, notify=changed)
    def pacmanAvailable(self):
        return self._data["pacman"]

    @Slot()
    def refresh(self):
        if self._loading:
            return
        self._loading, self._error = True, ""
        self.changed.emit()

        def work():
            return modules.load_all(), modules_snapshot()
        run_async(work, self._done, self._fail)

    def _done(self, res):
        self._mods, self._data = res
        self._loading = False
        self.changed.emit()

    def _fail(self, msg):
        self._loading = False
        self._error = tr("modules_load_error", msg)
        self.changed.emit()

    def _vendors(self) -> set[str]:
        return self._hardware.vendors() if self._hardware else set()

    def commands_for(self, ids: list[str], include_aur: bool) -> list:
        cmds = []
        user = getpass.getuser()
        for i in ids:
            m = self._mods.get(i)
            if m:
                cmds += pkg.install_commands(m, self._vendors(), include_aur=include_aur, user=user)
        return cmds

    @Slot(str, bool)
    def install(self, module_id: str, include_aur: bool):
        m = self._mods.get(module_id)
        if not m:
            return
        self._actions.propose(tr("modules_install_title", m.name), self.commands_for([module_id], include_aur),
                              lambda ok: self.refresh())

    @Slot(str)
    def remove(self, module_id: str):
        m = self._mods.get(module_id)
        if not m:
            return
        try:
            cmds = pkg.remove_commands(m)
        except ValueError as e:
            self._error = str(e); self.changed.emit(); return
        self._actions.propose(tr("modules_remove_title", m.name), cmds, lambda ok: self.refresh())

    @Slot(str, bool)
    def installProfile(self, profile_id: str, include_aur: bool):
        prof = next((p for p in self._data["profiles"] if p["id"] == profile_id), None)
        if not prof:
            return
        todo = [i for i in prof["modules"]
                if next((m for m in self._data["modules"] if m["id"] == i), {}).get("installed") != "yes"]
        self._actions.propose(tr("modules_profile_title", prof["name"]), self.commands_for(todo, include_aur),
                              lambda ok: self.refresh())
