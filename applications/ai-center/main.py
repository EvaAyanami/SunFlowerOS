#!/usr/bin/env python3
"""Sunflower AI Center (org.sunflower.ai)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app  # noqa: E402
from ai_bridge import AiBridge  # noqa: E402

APP_ID = "org.sunflower.ai"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = AiBridge(actions)
    bridge.refreshHardware()
    bridge.refreshOllama()
    return {"aiBridge": bridge}


def parser():
    return app.parser("Sunflower — Centre IA")


def main(argv=None) -> int:
    return app.run(APP_ID, "Centre IA", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
