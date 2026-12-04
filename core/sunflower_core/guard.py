"""Option « effacer le disque après N mots de passe faux d'affilée » (disque chiffré LUKS2)."""
from __future__ import annotations

import subprocess

from .pkg import Command

SETUP = "/usr/lib/sunflower/sunflower-luks-guard-setup"


def parse_status(text: str) -> dict:
    """Sortie `status` (clé=valeur) → {"encrypted": bool, "enabled": bool, "max": int}."""
    kv = dict(l.split("=", 1) for l in text.splitlines() if "=" in l)
    return {"encrypted": kv.get("encrypted") == "yes", "enabled": kv.get("guard") == "on",
            "max": int(kv.get("max", "5")) if kv.get("max", "5").isdigit() else 5}


def status() -> dict | None:
    """None si l'outil n'est pas installé (hors Sunflower OS)."""
    try:
        r = subprocess.run([SETUP, "status"], capture_output=True, text=True)
    except OSError:
        return None
    return parse_status(r.stdout) if r.returncode == 0 else None


def command(enable: bool, max_failures: int = 5) -> Command:
    if enable:
        if not 3 <= max_failures <= 20:
            raise ValueError("entre 3 et 20 essais")
        return Command(["pkexec", SETUP, "enable", str(max_failures)],
                       f"Effacer le disque après {max_failures} mots de passe faux d'affilée", True)
    return Command(["pkexec", SETUP, "disable"], "Désactiver l'effacement automatique du disque", True)
