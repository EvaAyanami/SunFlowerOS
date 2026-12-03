"""Modules de configuration KDE (KCM) de Plasma 6 réutilisés par le System Center.

Noms vérifiés le 2026-12-03 dans les listes de fichiers des paquets Arch
(`/usr/lib/qt6/plugins/plasma/kcms/systemsettings*/kcm_*.so`). Le System Center ouvre
les vrais panneaux KDE au lieu d'en imiter.
"""
from __future__ import annotations

import shutil
from pathlib import Path

PLUGIN_DIRS = [Path("/usr/lib/qt6/plugins/plasma/kcms/systemsettings"),
               Path("/usr/lib/qt6/plugins/plasma/kcms/systemsettings_qwidgets")]

# id -> (nom du KCM, paquet qui le fournit)
KCMS: dict[str, tuple[str, str]] = {
    "wifi": ("kcm_networkmanagement", "plasma-nm"),
    "bluetooth": ("kcm_bluetooth", "bluedevil"),
    "displays": ("kcm_kscreen", "kscreen"),
    "audio": ("kcm_pulseaudio", "plasma-pa"),
    "printers": ("kcm_printer_manager", "print-manager"),
    "users": ("kcm_users", "plasma-workspace"),
    "power": ("kcm_powerdevilprofilesconfig", "powerdevil"),
    "keyboard": ("kcm_keyboard", "plasma-desktop"),
    "mouse": ("kcm_mouse", "plasma-desktop"),
    "touchpad": ("kcm_touchpad", "plasma-desktop"),
    "datetime": ("kcm_clock", "plasma-desktop"),
    "region": ("kcm_regionandlang", "plasma-workspace"),
    "notifications": ("kcm_notifications", "plasma-workspace"),
    "defaultapps": ("kcm_componentchooser", "plasma-workspace"),
    "nightlight": ("kcm_nightlight", "plasma-workspace"),
    "accessibility": ("kcm_access", "plasma-desktop"),
    "shortcuts": ("kcm_keys", "plasma-desktop"),
    "fonts": ("kcm_fonts", "plasma-workspace"),
    "autostart": ("kcm_autostart", "plasma-workspace"),
}


def is_installed(kcm: str, dirs: list[Path] | None = None) -> bool | None:
    """True/False si le greffon est trouvé ou non ; None si le répertoire Plasma n'existe pas."""
    dirs = dirs if dirs is not None else PLUGIN_DIRS
    existing = [d for d in dirs if d.is_dir()]
    if not existing:
        return None
    return any((d / f"{kcm}.so").exists() for d in existing)


def open_command(kcm: str) -> list[str] | None:
    """`systemsettings <kcm>` (fenêtre complète) sinon `kcmshell6 <kcm>` ; None si aucun des deux."""
    if not kcm.startswith("kcm_") or not kcm.replace("_", "").isalnum():
        raise ValueError(f"nom de KCM invalide : {kcm!r}")
    if shutil.which("systemsettings"):
        return ["systemsettings", kcm]
    if shutil.which("kcmshell6"):
        return ["kcmshell6", kcm]
    return None
