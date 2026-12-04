#!/usr/bin/env python3
"""Sunflower Welcome Center (org.sunflower.welcome)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "shared"), str(HERE)]

from sunflower_ui import app  # noqa: E402
from sunflower_ui.bridges import AppearanceBridge, HardwareBridge, ModulesBridge  # noqa: E402
from welcome_bridge import GuardBridge, UpdatesBridge, WelcomeBridge, should_start  # noqa: E402

APP_ID = "org.sunflower.welcome"
QML = HERE / "qml" / "Main.qml"


def build(args, native, actions):
    hardware = HardwareBridge(actions)
    mods = ModulesBridge(actions, hardware)
    hardware.refresh()
    mods.refresh()
    updates = UpdatesBridge(actions)
    updates.check()
    return {"updates": updates, "guard": GuardBridge(actions), "welcome": WelcomeBridge(), "hardware": hardware, "modulesBridge": mods,
            "appearance": AppearanceBridge(native)}


def parser():
    ap = app.parser("Sunflower — Bienvenue")
    ap.add_argument("--first-run", action="store_true",
                    help="lancement automatique à l'ouverture de session (respecte « afficher au démarrage »)")
    return ap


def pre(args):
    return 0 if not should_start(args.first_run) else None


def main(argv=None) -> int:
    return app.run(APP_ID, "Bienvenue", QML, build, argv, ap=parser(), pre=pre)


if __name__ == "__main__":
    sys.exit(main())
