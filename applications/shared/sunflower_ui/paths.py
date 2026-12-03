"""Emplacements (arbre source ou système installé) et accès à sunflower-core."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APPS_ROOT = Path(__file__).resolve().parents[2]          # applications/
REPO_ROOT = APPS_ROOT.parent
SHARED_DIR = APPS_ROOT / "shared"


def ensure_core() -> None:
    """Rend `sunflower_core` importable : paquet installé, sinon arbre source `core/`."""
    try:
        import sunflower_core  # noqa: F401
    except ImportError:
        sys.path.insert(0, str(REPO_ROOT / "core"))


def qml_import_paths() -> list[str]:
    """Dossiers contenant le module QML `Sunflower`."""
    paths = []
    env = os.environ.get("SUNFLOWER_QML_PATH")
    if env:
        paths += [p for p in env.split(os.pathsep) if p]
    paths += [str(SHARED_DIR), "/usr/share/sunflower/qml"]
    return [p for p in paths if (Path(p) / "Sunflower" / "qmldir").exists()]


def tokens_candidates() -> list[Path]:
    out = []
    env = os.environ.get("SUNFLOWER_TOKENS")
    if env:
        out.append(Path(env))
    out += [Path("/usr/share/sunflower/branding/tokens.json"), REPO_ROOT / "assets/branding/tokens.json"]
    return out


def logo_url() -> str:
    """URL du symbole officiel (assets/branding/logo-symbol.svg), ou "" s'il est absent."""
    for c in (Path("/usr/share/sunflower/branding/logo-symbol.svg"), REPO_ROOT / "assets/branding/logo-symbol.svg"):
        if c.exists():
            return c.as_uri()
    return ""


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "sunflower"


def data_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    return Path(base) / "sunflower"
