#!/usr/bin/env python3
"""Sunflower Software Center (org.sunflower.software)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app  # noqa: E402
from sunflower_ui.bridges import HardwareBridge, ModulesBridge  # noqa: E402
from software_bridge import SoftwareBridge  # noqa: E402

APP_ID = "org.sunflower.software"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    hardware = HardwareBridge(actions)       # fabricant GPU → variantes de modules
    mods = ModulesBridge(actions, hardware)
    hardware.refresh()
    mods.refresh()
    return {"software": SoftwareBridge(actions), "modulesBridge": mods, "hardware": hardware}


def parser():
    return app.parser("Sunflower — Logithèque")


def main(argv=None) -> int:
    return app.run(APP_ID, "Logithèque", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
