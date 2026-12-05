#!/usr/bin/env python3
"""Sunflower Gaming Center (org.sunflower.gaming)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from sunflower_ui.bridges import HardwareBridge, ModulesBridge  # noqa: E402
from gaming_bridge import GamingBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.gaming"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    hardware = HardwareBridge(actions)
    mods = ModulesBridge(actions, hardware)
    hardware.refresh()
    mods.refresh()
    bridge = GamingBridge()
    bridge.refresh()
    return {"gaming": bridge, "hardware": hardware, "modulesBridge": mods}


def parser():
    return app.parser("Sunflower — Jeux")


def main(argv=None) -> int:
    return app.run(APP_ID, "Jeux", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
