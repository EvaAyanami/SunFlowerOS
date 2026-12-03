#!/usr/bin/env python3
"""Génère iso/packages_sunflower.x86_64 : paquets ajoutés à la liste
archiso/packages_desktop.x86_64 de CachyOS-Live-ISO.

Source unique : modules/*.toml (via sunflower_core.modules). Par défaut, modules
« base-desktop » et « sunflower-apps ». Seuls les paquets dépôt (repo) sont retenus :
Flatpak / AUR ne peuvent pas aller dans une image archiso.

Usage : python3 iso/tools/gen_packages.py [--modules a,b] [--out FICHIER] [--check]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from sunflower_core import modules as sfmod  # noqa: E402

DEFAULT_MODULES = ["base-desktop", "sunflower-apps"]
DEFAULT_OUT = REPO / "iso" / "packages_sunflower.x86_64"


def render(module_ids: list[str]) -> str:
    mods = sfmod.load_all(REPO / "modules")
    lines = ["# FICHIER GÉNÉRÉ par iso/tools/gen_packages.py — ne pas modifier à la main.",
             "# Paquets Sunflower ajoutés à archiso/packages_desktop.x86_64 (CachyOS-Live-ISO).",
             "# Modules : " + ", ".join(module_ids)]
    seen: set[str] = set()
    for mid in module_ids:
        if mid not in mods:
            raise SystemExit(f"module inconnu : {mid}")
        m = mods[mid]
        lines.append(f"\n# --- {m.id} : {m.name}")
        for pkg in m.repo:
            if pkg not in seen:
                seen.add(pkg)
                lines.append(pkg)
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", default=",".join(DEFAULT_MODULES))
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    content = render([m.strip() for m in a.modules.split(",") if m.strip()])
    if a.check:
        if not a.out.is_file() or a.out.read_text(encoding="utf-8") != content:
            print(f"{a.out} pas à jour : relancez iso/tools/gen_packages.py", file=sys.stderr)
            return 1
        return 0
    a.out.write_text(content, encoding="utf-8")
    print(f"écrit : {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
