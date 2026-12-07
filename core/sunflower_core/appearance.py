"""Réglages d'apparence réellement appliqués à Plasma 6 (System Center / Welcome Center).

Utilise les outils officiels KDE : plasma-apply-colorscheme, plasma-apply-lookandfeel,
kwriteconfig6, et le scripting de plasmashell via D-Bus (qdbus6) pour le Dock.
"""
from __future__ import annotations

import shutil
import subprocess

THEMES = {"light": "SunflowerLight", "dark": "SunflowerDark", "high-contrast": "SunflowerHighContrast"}
DOCK_EDGES = {"bottom", "left", "right"}


def _js_dock(edge: str | None = None, thickness: int | None = None, autohide: bool | None = None) -> str:
    """Script plasmashell : agit sur le panneau marqué comme Dock (le panneau non supérieur)."""
    body = ["var docks = panels().filter(function (p) { return p.location !== 'top'; });",
            "docks.forEach(function (p) {"]
    if edge:
        body.append(f"  p.location = '{edge}';")
    if thickness:
        body.append(f"  p.height = {int(thickness)};")
    if autohide is not None:
        body.append(f"  p.hiding = '{'autohide' if autohide else 'none'}';")
    body.append("});")
    return "\n".join(body)


def commands(theme: str | None = None, dock_edge: str | None = None, dock_size: int | None = None,
             dock_autohide: bool | None = None, reduce_motion: bool | None = None,
             accent: str | None = None) -> list[list[str]]:
    cmds: list[list[str]] = []
    if theme:
        if theme not in THEMES:
            raise ValueError(f"thème inconnu : {theme}")
        cmds.append(["plasma-apply-colorscheme", THEMES[theme]])
        # Contrôles des applications (Kvantum : variante choisie par le nom du style) ; lu au
        # lancement de chaque application. En contraste élevé, Breeze suit le schéma à la lettre.
        style = {"light": "kvantum", "dark": "kvantum-dark", "high-contrast": "Breeze"}[theme]
        cmds.append(["kwriteconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "widgetStyle", style])
    if accent:
        if not (accent.startswith("#") and len(accent) == 7):
            raise ValueError("couleur d'accent attendue au format #RRGGBB")
        cmds.append(["plasma-apply-colorscheme", "--accent-color", accent])
    if dock_edge or dock_size or dock_autohide is not None:
        if dock_edge and dock_edge not in DOCK_EDGES:
            raise ValueError(f"position du Dock invalide : {dock_edge}")
        if dock_size and not 32 <= dock_size <= 128:
            raise ValueError("taille du Dock entre 32 et 128 px")
        cmds.append(["qdbus6", "org.kde.plasmashell", "/PlasmaShell",
                     "org.kde.PlasmaShell.evaluateScript", _js_dock(dock_edge, dock_size, dock_autohide)])
    if reduce_motion is not None:
        # AnimationDurationFactor = 0 désactive les animations dans Plasma / Qt
        cmds.append(["kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
                     "--key", "AnimationDurationFactor", "0" if reduce_motion else "1"])
        cmds.append(["kwriteconfig6", "--file", "kwinrc", "--group", "Plugins",
                     "--key", "blurEnabled", "false" if reduce_motion else "true"])
        cmds.append(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
    if theme:
        # Décoration de fenêtre assortie (thèmes Aurorae de sunflower-desktop).
        deco = "Sunflower-Dark" if theme == "dark" else "Sunflower"
        cmds.append(["kwriteconfig6", "--file", "kwinrc", "--group", "org.kde.kdecoration2",
                     "--key", "theme", f"__aurorae__svg__{deco}"])
        cmds.append(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
    return cmds


def apply(cmds: list[list[str]]) -> list[tuple[str, bool, str]]:
    results = []
    for c in cmds:
        if not shutil.which(c[0]):
            results.append((" ".join(c[:3]), False, f"{c[0]} introuvable (pas une session Plasma ?)"))
            continue
        p = subprocess.run(c, capture_output=True, text=True)
        results.append((" ".join(c[:3]), p.returncode == 0, (p.stdout + p.stderr).strip()))
    return results
