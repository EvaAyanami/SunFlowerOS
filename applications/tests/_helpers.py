"""Préparation commune des tests : chemins, environnement isolé, application Qt hors écran."""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from pathlib import Path

APPS = Path(__file__).resolve().parents[1]
APP_DIRS = ["welcome-center", "system-center", "software-center", "debug-center", "ai-center", "toolbox"]

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_TMP = tempfile.mkdtemp(prefix="sunflower-tests-")
os.environ["XDG_CONFIG_HOME"] = str(Path(_TMP) / "config")      # jamais la config réelle de l'utilisateur
os.environ["XDG_DATA_HOME"] = str(Path(_TMP) / "data")
os.environ["SUNFLOWER_LANG"] = "fr"

for p in [str(APPS / "shared")] + [str(APPS / d) for d in APP_DIRS]:
    if p not in sys.path:
        sys.path.insert(0, p)

from sunflower_ui import paths  # noqa: E402

paths.ensure_core()


def tmpdir() -> Path:
    return Path(tempfile.mkdtemp(dir=_TMP))


def qapp():
    from sunflower_ui import app
    return app.ensure_app()


def wait_until(cond, timeout_ms: int = 5000) -> bool:
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QThread
    t = QElapsedTimer(); t.start()
    while not cond():
        if t.elapsed() > timeout_ms:
            return False
        QCoreApplication.processEvents()
        QThread.msleep(10)
    return True


def load_main(app_dir: str):
    spec = importlib.util.spec_from_file_location(f"main_{app_dir.replace('-', '_')}", APPS / app_dir / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
