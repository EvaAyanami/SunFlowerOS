#!/usr/bin/env python3
"""Sunflower Project Studio (org.sunflower.studio)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE), str(HERE.parent / "ai-center")]

from sunflower_ui import app, strings_fr  # noqa: E402
from studio_bridge import StudioBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.studio"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = StudioBridge(actions)
    if args.project:
        bridge.open(args.project)
    return {"studio": bridge}


def parser():
    ap = app.parser("Sunflower — Project Studio")
    ap.add_argument("project", nargs="?", help="dossier de projet à ouvrir")
    return ap


def main(argv=None) -> int:
    return app.run(APP_ID, "Project Studio", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
