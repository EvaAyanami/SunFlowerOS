#!/usr/bin/env python3
"""Vérifie les contrastes WCAG 2.x des paires de couleurs de tokens.json.

Usage : python3 contrast_check.py [--markdown]
Code de sortie 1 si une paire requise n'atteint pas son seuil.
"""
import json
import sys
from pathlib import Path

TOKENS = Path(__file__).with_name("tokens.json")

# (premier plan, arrière-plan, seuil minimal, usage)
PAIRS = [
    ("text", "bg", 7.0, "texte courant"),
    ("text", "surface", 7.0, "texte courant sur carte"),
    ("text", "surface_alt", 7.0, "texte sur surface secondaire"),
    ("text_muted", "bg", 4.5, "texte secondaire"),
    ("text_muted", "surface", 4.5, "texte secondaire sur carte"),
    ("text_muted", "surface_alt", 4.5, "texte secondaire sur surface secondaire"),
    ("accent_fg", "accent", 4.5, "libellé de bouton principal"),
    ("accent_text", "bg", 4.5, "liens / texte d'accent"),
    ("accent_text", "surface", 4.5, "liens sur carte"),
    ("accent_secondary_fg", "accent_secondary", 4.5, "bouton secondaire"),
    ("success", "surface", 4.5, "texte succès"),
    ("warning", "surface", 4.5, "texte avertissement"),
    ("danger", "surface", 4.5, "texte erreur"),
    ("info", "surface", 4.5, "texte information"),
    ("border", "bg", 1.0, "bordure décorative (informatif, pas de seuil)"),
    ("focus", "bg", 3.0, "anneau de focus"),
]


def lum(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main():
    md = "--markdown" in sys.argv
    colors = json.loads(TOKENS.read_text())["color"]
    failed = False
    for theme in ("light", "dark", "high_contrast"):
        t = colors[theme]
        if md:
            print(f"\n**{theme}**\n\n| Premier plan | Fond | Ratio | Seuil | Usage |\n|---|---|---|---|---|")
        else:
            print(f"\n[{theme}]")
        for fg, bg, minimum, usage in PAIRS:
            r = ratio(t[fg], t[bg])
            # en haut contraste, tout texte doit atteindre 7:1
            need = 7.0 if theme == "high_contrast" and minimum >= 4.5 else minimum
            ok = r >= need
            failed |= not ok
            mark = "OK" if ok else "ÉCHEC"
            if md:
                print(f"| `{fg}` {t[fg]} | `{bg}` {t[bg]} | {r:.2f}:1 | {need}:1 {mark} | {usage} |")
            else:
                print(f"  {fg:20} {t[fg]} on {bg:12} {t[bg]}  {r:5.2f}:1  (min {need})  {mark}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
