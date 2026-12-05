#!/usr/bin/env python3
"""Sunflower File Center (org.sunflower.files)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from files_bridge import FilesBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.files"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = FilesBridge()
    if args.file:
        bridge.preview(args.file)
    return {"files": bridge}


def parser():
    ap = app.parser("Sunflower — File Center")
    ap.add_argument("file", nargs="?", help="fichier à prévisualiser")
    return ap


def main(argv=None) -> int:
    return app.run(APP_ID, "File Center", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
