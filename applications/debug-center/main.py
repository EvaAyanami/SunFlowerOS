#!/usr/bin/env python3
"""Sunflower Debug Center (org.sunflower.debug)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app  # noqa: E402
from debug_bridge import DebugBridge  # noqa: E402

APP_ID = "org.sunflower.debug"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    return {"debug": DebugBridge()}


def parser():
    return app.parser("Sunflower — Diagnostic")


def main(argv=None) -> int:
    return app.run(APP_ID, "Diagnostic", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
