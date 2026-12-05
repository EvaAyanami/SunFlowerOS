"""Petites lectures d'informations système (fichiers standard, aucune donnée inventée)
et lancement des autres centres Sunflower."""
from __future__ import annotations

import os
import platform
import shlex
import subprocess
import sys
from pathlib import Path

from . import paths


def os_release(path: str = "/etc/os-release") -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            try:
                v = shlex.split(v)[0] if v.strip() else ""
            except ValueError:
                v = v.strip().strip('"')
            out[k.strip()] = v
    return out


def uptime_seconds(path: str = "/proc/uptime") -> float | None:
    try:
        return float(Path(path).read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def kernel() -> str:
    return f"{platform.system()} {platform.release()}"


def session() -> dict[str, str]:
    return {"type": os.environ.get("XDG_SESSION_TYPE", ""), "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "")}


APPS = {"welcome": "welcome-center", "system": "system-center", "software": "software-center",
        "debug": "debug-center", "ai": "ai-center", "toolbox": "toolbox",
        "network": "network-center", "backup": "backup-center", "security": "security-center",
        "gaming": "gaming-center", "windows": "windows-center", "virt": "virtualization-center",
        "learning": "learning-lab", "studio": "project-studio", "ailab": "ai-lab",
        "cyberlab": "cybersecurity-lab", "files": "file-center", "terminal": "terminal"}


def launch_app(short: str) -> bool:
    """Lance un autre centre Sunflower (même interpréteur Python, processus détaché)."""
    folder = APPS.get(short)
    if not folder:
        return False
    main = paths.APPS_ROOT / folder / "main.py"
    if not main.exists():
        return False
    try:
        subprocess.Popen([sys.executable, str(main)], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
