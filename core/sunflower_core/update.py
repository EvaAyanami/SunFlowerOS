"""Mises à jour du système sans réinstallation : `sunflower update` et page « Mises à jour » du Welcome."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess

from .pkg import Command, parse_checkupdates

HELPER = "/usr/lib/sunflower/sunflower-system-update"


def pending() -> list[tuple[str, str, str]] | None:
    """Paquets à mettre à jour (nom, actuelle, nouvelle) ; None si checkupdates absent ou en échec."""
    if not shutil.which("checkupdates"):
        return None
    r = subprocess.run(["checkupdates"], capture_output=True, text=True)
    # checkupdates : 0 = mises à jour, 2 = aucune, autre = erreur (réseau…)
    if r.returncode not in (0, 2):
        return None
    return parse_checkupdates(r.stdout)


def reboot_required(release: str | None = None, modules_root: str = "/usr/lib/modules") -> bool:
    """Le noyau en cours n'a plus ses modules : il a été remplacé par la mise à jour."""
    if not os.path.isdir(modules_root):  # pas un système Linux à modules (ex. macOS en dev)
        return False
    return not os.path.isdir(os.path.join(modules_root, release or platform.release()))


def commands(gui: bool = False) -> list[Command]:
    """Système (root via Polkit, une seule fois) puis Flatpak de l'utilisateur (sans root)."""
    cmds = [Command(["pkexec", HELPER, *(["--noconfirm"] if gui else [])],
                    "Mettre à jour Sunflower OS (CachyOS, Arch et dépôt Sunflower)", True)]
    if shutil.which("flatpak"):
        cmds.append(Command(["flatpak", "update", "--user", "-y", "--noninteractive"],
                            "Mettre à jour les applications Flatpak", False))
    return cmds
