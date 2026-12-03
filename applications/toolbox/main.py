#!/usr/bin/env python3
"""Sunflower Toolbox (org.sunflower.toolbox)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app  # noqa: E402
from toolbox_bridge import ToolboxBridge  # noqa: E402

APP_ID = "org.sunflower.toolbox"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    return {"tools": ToolboxBridge()}


def parser():
    return app.parser("Sunflower — Boîte à outils")


def main(argv=None) -> int:
    return app.run(APP_ID, "Boîte à outils", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
