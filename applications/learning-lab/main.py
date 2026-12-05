#!/usr/bin/env python3
"""Sunflower Learning Lab (org.sunflower.learning)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE), str(HERE.parent / "ai-center")]

from sunflower_ui import app, strings_fr  # noqa: E402
from learning_bridge import LearningBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.learning"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    bridge = LearningBridge()
    bridge.checkAi()
    return {"learn": bridge}


def parser():
    return app.parser("Sunflower — Learning Lab")


def main(argv=None) -> int:
    return app.run(APP_ID, "Learning Lab", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
