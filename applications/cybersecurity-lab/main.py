#!/usr/bin/env python3
"""Sunflower Cybersecurity Lab (org.sunflower.cyberlab)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from cyberlab_bridge import CyberLabBridge, CyberModules  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.cyberlab"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = CyberLabBridge(actions)
    mods = CyberModules(actions)
    mods.refresh()
    return {"cyber": bridge, "cyberModules": mods}


def parser():
    return app.parser("Sunflower — Cybersecurity Lab")


def main(argv=None) -> int:
    return app.run(APP_ID, "Cybersecurity Lab", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
