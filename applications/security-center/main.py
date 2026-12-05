#!/usr/bin/env python3
"""Sunflower Security Center (org.sunflower.security)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app, strings_fr  # noqa: E402
from sunflower_ui.bridges import ModulesBridge  # noqa: E402
from security_bridge import SecurityBridge  # noqa: E402

strings_fr.STRINGS.update(runpy.run_path(str(HERE / "strings_fr.py"))["STRINGS"])   # chaînes propres à l'app

APP_ID = "org.sunflower.security"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    mods = ModulesBridge(actions)
    mods.refresh()
    bridge = SecurityBridge(actions)
    bridge.refresh()
    return {"security": bridge, "modulesBridge": mods}


def parser():
    return app.parser("Sunflower — Sécurité")


def main(argv=None) -> int:
    return app.run(APP_ID, "Sécurité", QML, build, argv, ap=parser())


if __name__ == "__main__":
    sys.exit(main())
