#!/usr/bin/env python3
"""Génère les schémas de couleurs KDE (.colors) de Sunflower OS.

Source : assets/branding/tokens.json (clés color.{light,dark,high_contrast}.*).
Si tokens.json est absent ou incomplet, une palette intégrée de repli est utilisée
(et un avertissement est affiché).

Sortie : SunflowerLight.colors, SunflowerDark.colors, SunflowerHighContrast.colors
dans desktop/plasma/color-schemes/ (modifiable avec --out).

Format : celui des fichiers .colors de KDE (cf. BreezeDark.colors du dépôt
plasma/breeze) : groupes Colors:{Button,Complementary,Header,Selection,Tooltip,View,Window},
Colors:Header][Inactive, ColorEffects:{Disabled,Inactive}, General, KDE, WM.
Valeurs au format « R,G,B » décimal.

Usage : python3 desktop/tools/gen_colorschemes.py [--tokens CHEMIN] [--out DOSSIER] [--check]
  --check : n'écrit rien, échoue (code 1) si les fichiers du dépôt ne sont pas à jour.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_TOKENS = REPO / "assets" / "branding" / "tokens.json"
DEFAULT_OUT = REPO / "desktop" / "plasma" / "color-schemes"

REQUIRED_KEYS = ("accent", "accent_fg", "bg", "surface", "surface_alt", "text", "text_muted",
                 "border", "success", "warning", "danger", "info")

# Palette de repli (utilisée seulement si tokens.json manque ou est incomplet).
FALLBACK = {
    "light": {"accent": "#F5B700", "accent_fg": "#16181D", "bg": "#F7F6F2", "surface": "#FFFFFF",
              "surface_alt": "#EFECE5", "text": "#16181D", "text_muted": "#5B5F68",
              "border": "#D8D4CB", "success": "#1B7A4A", "warning": "#8F5A00",
              "danger": "#BF2E24", "info": "#3A49C4"},
    "dark": {"accent": "#F5B700", "accent_fg": "#16181D", "bg": "#16181D", "surface": "#1E2128",
             "surface_alt": "#262A32", "text": "#F3F1EC", "text_muted": "#A4A8B1",
             "border": "#2F343E", "success": "#3DD68C", "warning": "#FFB547",
             "danger": "#FF6F61", "info": "#8C95FF"},
    "high_contrast": {"accent": "#FFD000", "accent_fg": "#000000", "bg": "#000000",
                      "surface": "#000000", "surface_alt": "#121212", "text": "#FFFFFF",
                      "text_muted": "#E8E8E8", "border": "#FFFFFF", "success": "#5CFFB0",
                      "warning": "#FFD000", "danger": "#FF8A80", "info": "#A8B2FF"},
}

SCHEMES = {
    # fichier/ColorScheme, nom affiché, variante de tokens, variante « complémentaire »
    "SunflowerLight": ("Sunflower Light", "light", "dark"),
    "SunflowerDark": ("Sunflower Dark", "dark", "dark"),
    "SunflowerHighContrast": ("Sunflower High Contrast", "high_contrast", "high_contrast"),
}


# --------------------------------------------------------------------------- couleurs
def rgb(hexstr: str) -> tuple[int, int, int]:
    h = hexstr.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError(f"couleur invalide : {hexstr!r} (attendu #RRGGBB)")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Mélange linéaire sRGB : t=0 → a, t=1 → b."""
    ca, cb = rgb(a), rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def kde(hexstr: str) -> str:
    return ",".join(str(c) for c in rgb(hexstr))


def luminance(hexstr: str) -> float:
    def ch(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(hexstr)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# --------------------------------------------------------------------------- tokens
def load_palettes(path: Path) -> tuple[dict[str, dict[str, str]], str]:
    """Renvoie (palettes, provenance). Complète clé par clé avec le repli si besoin."""
    if not path.is_file():
        print(f"avertissement : {path} introuvable, palette intégrée utilisée", file=sys.stderr)
        return {k: dict(v) for k, v in FALLBACK.items()}, "palette intégrée (tokens.json absent)"
    data = json.loads(path.read_text(encoding="utf-8"))
    colors = data.get("color", {})
    out: dict[str, dict[str, str]] = {}
    missing: list[str] = []
    for variant, fb in FALLBACK.items():
        src = colors.get(variant, {})
        pal = {}
        for key in REQUIRED_KEYS:
            if key in src:
                rgb(src[key])  # validation
                pal[key] = src[key].upper()
            else:
                pal[key] = fb[key]
                missing.append(f"{variant}.{key}")
        # clés facultatives utiles si présentes
        for opt in ("focus", "selection", "accent_text", "accent_secondary"):
            if opt in src:
                pal[opt] = src[opt].upper()
        out[variant] = pal
    if missing:
        print("avertissement : clés absentes de tokens.json, repli utilisé : " + ", ".join(missing),
              file=sys.stderr)
    try:
        rel = path.resolve().relative_to(REPO)
    except ValueError:
        rel = path
    return out, f"{rel}"


# --------------------------------------------------------------------------- génération
def color_set(bg: str, alt: str, p: dict[str, str], *, fg: str | None = None,
              inactive: str | None = None) -> dict[str, str]:
    fg = fg or p["text"]
    link = p.get("accent_secondary", p["info"])
    return {
        "BackgroundAlternate": kde(alt),
        "BackgroundNormal": kde(bg),
        "DecorationFocus": kde(p.get("focus", p["accent"])),
        "DecorationHover": kde(p["accent"]),
        "ForegroundActive": kde(p.get("accent_text", p["accent"])),
        "ForegroundInactive": kde(inactive or p["text_muted"]),
        "ForegroundLink": kde(link),
        "ForegroundNegative": kde(p["danger"]),
        "ForegroundNeutral": kde(p["warning"]),
        "ForegroundNormal": kde(fg),
        "ForegroundPositive": kde(p["success"]),
        "ForegroundVisited": kde(mix(link, fg, 0.35)),
    }


def build(scheme_id: str, pretty: str, p: dict[str, str], comp: dict[str, str],
          provenance: str, hc: bool) -> str:
    dark = luminance(p["bg"]) < 0.2
    groups: dict[str, dict[str, str]] = {}

    groups["ColorEffects:Disabled"] = {
        "Color": kde(p["bg"]), "ColorAmount": "0", "ColorEffect": "0",
        "ContrastAmount": "0.65" if not hc else "0.3", "ContrastEffect": "1",
        "IntensityAmount": "0.1", "IntensityEffect": "2",
    }
    groups["ColorEffects:Inactive"] = {
        "ChangeSelectionColor": "true", "Color": kde(p["bg"]), "ColorAmount": "0.025",
        "ColorEffect": "2", "ContrastAmount": "0.1", "ContrastEffect": "2",
        # Pas d'effet « fenêtre inactive » en contraste élevé (lisibilité).
        "Enable": "false",
        "IntensityAmount": "0", "IntensityEffect": "0",
    }

    # Boutons : surface légèrement détachée du fond.
    btn_bg = p["surface_alt"] if not hc else p["surface"]
    groups["Colors:Button"] = color_set(btn_bg, mix(btn_bg, p["text"], 0.06), p)

    # Complémentaire (zones à contraste inversé : OSD, écran de connexion…).
    groups["Colors:Complementary"] = color_set(comp["bg"], comp["surface_alt"], comp)

    # En-têtes (barres d'outils / titres) et leur variante inactive.
    head_bg = p["surface_alt"] if dark else mix(p["bg"], p["surface_alt"], 0.6)
    groups["Colors:Header"] = color_set(head_bg, p["bg"], p)
    groups["Colors:Header][Inactive"] = color_set(p["bg"], head_bg, p)

    # Sélection : fond = accent, texte = accent_fg (contraste vérifié plus bas).
    sel_fg = p["accent_fg"]
    sel = color_set(p["accent"], mix(p["accent"], p["bg"], 0.25), p, fg=sel_fg,
                    inactive=mix(sel_fg, p["accent"], 0.3))
    sel["ForegroundActive"] = kde(sel_fg)
    sel["ForegroundLink"] = kde(sel_fg)
    sel["ForegroundVisited"] = kde(sel_fg)
    groups["Colors:Selection"] = sel

    groups["Colors:Tooltip"] = color_set(p["surface"], p["surface_alt"], p)
    groups["Colors:View"] = color_set(p["surface"], p["surface_alt"] if not hc else "#121212", p)
    groups["Colors:Window"] = color_set(p["bg"], p["surface_alt"], p)

    groups["General"] = {
        "ColorScheme": scheme_id,
        "Name": pretty,
        "shadeSortColumn": "true",
    }
    groups["KDE"] = {"contrast": "10" if hc else "4"}
    groups["WM"] = {
        "activeBackground": kde(head_bg),
        "activeBlend": kde(p["text"]),
        "activeForeground": kde(p["text"]),
        "inactiveBackground": kde(p["bg"]),
        "inactiveBlend": kde(p["text_muted"]),
        "inactiveForeground": kde(p["text_muted"]),
    }

    lines = [
        f"# {scheme_id}.colors — schéma de couleurs KDE de Sunflower OS",
        "# FICHIER GÉNÉRÉ par desktop/tools/gen_colorschemes.py — ne pas modifier à la main.",
        f"# Source des couleurs : {provenance}",
        "# SPDX-License-Identifier: CC-BY-SA-4.0",
        "",
    ]
    for name, keys in groups.items():
        lines.append(f"[{name}]")
        lines += [f"{k}={v}" for k, v in keys.items()]
        lines.append("")
    return "\n".join(lines)


def checks(name: str, p: dict[str, str]) -> list[str]:
    """Contrôles de lisibilité WCAG (avertissements, non bloquants)."""
    warn = []
    for a, b, minimum, what in ((p["text"], p["bg"], 4.5, "texte/fond"),
                                (p["text"], p["surface"], 4.5, "texte/surface"),
                                (p["accent_fg"], p["accent"], 4.5, "sélection")):
        c = contrast(a, b)
        if c < minimum:
            warn.append(f"{name} : contraste {what} {c:.2f} < {minimum}")
    return warn


def generate(tokens: Path) -> dict[str, str]:
    palettes, provenance = load_palettes(tokens)
    files = {}
    for scheme_id, (pretty, variant, comp_variant) in SCHEMES.items():
        p = palettes[variant]
        for w in checks(scheme_id, p):
            print("avertissement : " + w, file=sys.stderr)
        files[f"{scheme_id}.colors"] = build(scheme_id, pretty, p, palettes[comp_variant],
                                             provenance, hc=(variant == "high_contrast"))
    return files


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tokens", type=Path, default=DEFAULT_TOKENS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="vérifie que les fichiers sont à jour")
    a = ap.parse_args(argv)

    files = generate(a.tokens)
    stale = []
    for fname, content in files.items():
        target = a.out / fname
        if a.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                stale.append(str(target))
            continue
        a.out.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print(f"écrit : {target}")
    if stale:
        print("fichiers .colors pas à jour (relancez gen_colorschemes.py) : " + ", ".join(stale),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
