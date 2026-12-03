#!/usr/bin/env python3
"""Génère installer/calamares/netinstall-sunflower.yaml (module netinstall de Calamares)
à partir de modules/*.toml et modules/profiles.toml (source unique, via sunflower_core).

Format Calamares netinstall : liste de groupes (name, description, packages, selected,
critical, immutable, hidden, expanded, subgroups) — cf. calamares/src/modules/netinstall/
netinstall.yaml.

Règles :
- un groupe par module ; seuls les paquets dépôt (pacman) y figurent : Calamares installe
  avec pacman, les Flatpak / AUR / variantes GPU sont proposés après installation par le
  Welcome Center (la description le signale) ;
- modules « required » : critical + immutable + selected (un échec arrête l'installation :
  sans eux ce ne serait pas Sunflower OS) ;
- autres modules : présélectionnés s'ils font partie du profil par défaut (« standard ») ;
- les profils sont rappelés dans la description de chaque groupe (netinstall n'a pas de
  notion de profil exclusif).

Usage : python3 installer/tools/gen_netinstall.py [--profile standard] [--out F] [--check]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from sunflower_core import modules as sfmod  # noqa: E402

DEFAULT_OUT = REPO / "installer" / "calamares" / "netinstall-sunflower.yaml"


def q(s: str) -> str:
    """Chaîne YAML sûre : une chaîne JSON est un scalaire YAML valide."""
    return json.dumps(s, ensure_ascii=False)


def render(default_profile: str) -> str:
    mods = sfmod.load_all(REPO / "modules")
    profiles = sfmod.load_profiles(REPO / "modules")
    if default_profile not in profiles:
        raise SystemExit(f"profil inconnu : {default_profile} (connus : {', '.join(profiles)})")
    for p in profiles.values():
        for mid in p.modules:
            if mid not in mods:
                raise SystemExit(f"profil {p.id} : module inconnu {mid}")
    preselected = set(profiles[default_profile].modules)

    # ordre : obligatoires, puis ordre d'apparition dans les profils, puis le reste
    order: list[str] = [m for m in mods if mods[m].required]
    for p in profiles.values():
        order += [m for m in p.modules if m not in order]
    order += [m for m in mods if m not in order]

    out = ["# FICHIER GÉNÉRÉ par installer/tools/gen_netinstall.py — ne pas modifier à la main.",
           "# Source : modules/*.toml + modules/profiles.toml",
           f"# Présélection : profil « {profiles[default_profile].name} »",
           "---"]
    for mid in order:
        m = mods[mid]
        if not m.repo:
            continue
        in_profiles = [p.name for p in profiles.values() if mid in p.modules]
        desc = m.description
        extras = []
        if in_profiles:
            extras.append("Profils : " + ", ".join(in_profiles) + ".")
        if m.flatpak or m.aur:
            extras.append("Flatpak/AUR proposés ensuite par le Welcome Center.")
        if m.variants:
            extras.append("Variante GPU (" + ", ".join(m.variants) + ") choisie après installation.")
        if extras:
            desc = desc + " " + " ".join(extras)
        out.append(f"- name: {q(m.name)}")
        out.append(f"  description: {q(desc)}")
        if m.required:
            out += ["  critical: true", "  immutable: true", "  selected: true"]
        else:
            out.append(f"  selected: {'true' if mid in preselected else 'false'}")
        out.append("  expanded: false")
        out.append("  packages:")
        out += [f"    - {q(pkg)}" for pkg in m.repo]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", default="standard")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    content = render(a.profile)
    if a.check:
        if not a.out.is_file() or a.out.read_text(encoding="utf-8") != content:
            print(f"{a.out} pas à jour : relancez installer/tools/gen_netinstall.py", file=sys.stderr)
            return 1
        return 0
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(content, encoding="utf-8")
    print(f"écrit : {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
