#!/usr/bin/env python3
"""Sunflower Backup Center (org.sunflower.backup)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from backup_bridge import BackupBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.backup"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = BackupBridge(actions)
    bridge.refreshSnapper()
    bridge.listSnapshots()
    return {"backup": bridge}


def parser():
    return app.parser("Sunflower — Sauvegardes")


def main(argv=None) -> int:
    return app.run(APP_ID, "Sauvegardes", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
