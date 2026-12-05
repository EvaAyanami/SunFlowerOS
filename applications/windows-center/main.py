#!/usr/bin/env python3
"""Sunflower Windows Center (org.sunflower.windows)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from windows_bridge import WindowsBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.windows"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = WindowsBridge(actions)
    bridge.refresh()
    return {"wine": bridge}


def parser():
    return app.parser("Sunflower — Windows")


def main(argv=None) -> int:
    return app.run(APP_ID, "Windows", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
