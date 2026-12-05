#!/usr/bin/env python3
"""Génère les thèmes visuels Sunflower à partir de assets/branding/tokens.json.

Sorties (fichiers texte, commités) :
  desktop/plasma/aurorae/Sunflower/       décoration de fenêtre claire (Aurorae SVG)
  desktop/plasma/aurorae/Sunflower-Dark/  décoration de fenêtre sombre
  desktop/plasma/desktoptheme/Sunflower/  style Plasma (panneaux, Dock, menus, infobulles)
  desktop/boot/plymouth/sunflower/        thème Plymouth (fichier .plymouth + sources SVG)

Les PNG Plymouth et les aperçus sont rendus à part par render_previews.py (PySide6).

Formats vérifiés dans les sources KDE (branches Plasma/6.8) :
  - Aurorae : plasma/aurorae v2/decorationtheme.cpp (clés [General]/[Layout] du fichier
    <Thème>rc, fichiers decoration/close/minimize/maximize/restore.svg),
    v2/decoration.cpp (préfixes decoration, decoration-inactive, decoration-maximized…),
    v2/decorationbutton.cpp (préfixes active, hover, pressed, inactive, deactivated…),
    v2/decorationthemeprovider.cpp (metadata.desktop obligatoire, nom
    __aurorae__svg__<dossier>).
  - Style Plasma : plasma/libplasma src/desktoptheme/breeze (structure widgets/, dialogs/,
    translucent/, solid/, éléments [prefix-]topleft…center, hint-*-margin, mask-*,
    shadow-*, classes ColorScheme-*), src/plasmaquick/dialogshadows.cpp
    (shadow-hint-*-margin = débord de l'ombre).
  - Plymouth : plymouth src/plugins/splash/two-step/plugin.c (watermark.png,
    throbber-NNNN.png, lock.png, entry.png, bullet.png, clés [two-step]).

Usage : python3 desktop/tools/gen_themes.py [--check]
  --check : n'écrit rien, échoue (code 1) si les fichiers du dépôt ne sont pas à jour.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOKENS = json.loads((REPO / "assets" / "branding" / "tokens.json").read_text(encoding="utf-8"))
C = TOKENS["color"]
OUT = REPO / "desktop"

HEADER = "<!-- FICHIER GÉNÉRÉ par desktop/tools/gen_themes.py depuis tokens.json — ne pas modifier. -->"


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def svg(w: int, h: int, body: str, style: str = "") -> str:
    style_el = f'<style type="text/css" id="current-color-scheme">{style}</style>' if style else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n{HEADER}\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs>{style_el}</defs>\n{body}</svg>\n')


def box(x: float, y: float, w: float, h: float) -> str:
    """Rectangle invisible : fixe la boîte englobante exacte d'un élément."""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#000" fill-opacity="0"/>'


def stops(alpha: float, color: str = "#000", n: int = 8) -> str:
    """Décroissance douce (≈ gaussienne) de alpha à 0 : ombres sans filtre SVG."""
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(f'<stop offset="{t:.3f}" stop-color="{color}" stop-opacity="{alpha * (1 - t) ** 2.2:.4f}"/>')
    return "".join(out)


# =========================================================================== Aurorae
# Géométrie (px logiques à 96 ppp) — cf. [Layout] du fichier rc ci-dessous.
PAD_L = PAD_R = 24          # débord de l'ombre à gauche/droite
PAD_T, PAD_B = 18, 30       # ombre décalée vers le bas (lumière zénithale)
SHADOW_DY = 6               # décalage vertical de la « boîte » d'ombre
SHADOW = 24                 # longueur du dégradé d'ombre
R_WIN = TOKENS["radius"]["window"]   # 12 : coins supérieurs de la barre de titre
TITLE_H, TITLE_EDGE = 24, 4          # barre de titre totale : 32 px
BTN, BTN_GAP, BTN_EDGE = 12, 8, 12   # pastilles Ø 12, espacées de 8, marge 12


def aurorae_variant(dark: bool) -> dict:
    t = C["dark" if dark else "light"]
    # Couleurs de la barre = [WM] des schémas Sunflower (gen_colorschemes.py) : la barre de
    # titre se fond dans l'en-tête (Colors:Header) des applications KDE.
    if dark:
        bar, bar_in = "#20242C", t["bg"]
        shadow, shadow_in, ring, ring_a = 0.55, 0.32, "#FFFFFF", 0.07
        idle = "#3A3F4A"
    else:
        bar, bar_in = "#F2F0E9", t["bg"]
        shadow, shadow_in, ring, ring_a = 0.24, 0.13, "#000000", 0.10
        idle = t["border"]
    return dict(bar=bar, bar_in=bar_in, text=t["text"], text_in=t["text_muted"],
                shadow=shadow, shadow_in=shadow_in, ring=ring, ring_a=ring_a, idle=idle)


def aurorae_decoration(v: dict) -> str:
    """decoration.svg : cadre à 9 morceaux (ombre + barre de titre aux coins arrondis).

    Cadre type 80×80 : fenêtre = [24,56]×[18,50], marges des morceaux = 36 px partout.
    """
    m = 36
    xs = [(0, m), (m, 44), (44, 80)]
    ys = [(0, m), (m, 44), (44, 80)]
    names = [["topleft", "top", "topright"], ["left", "center", "right"],
             ["bottomleft", "bottom", "bottomright"]]
    wx0, wx1, wy0, wy1 = PAD_L, 80 - PAD_R, PAD_T, 80 - PAD_B
    sy0, sy1 = wy0 + SHADOW_DY, wy1 + SHADOW_DY          # boîte d'ombre [24,56]×[24,56]
    rs = R_WIN

    def piece(prefix: str, gid: str, alpha: float, bar: str, ox: int) -> str:
        defs, body = [], []
        r, c = next((ri, ci) for ri, row in enumerate(names) for ci, n in enumerate(row) if n == gid)
        (x0, x1), (y0, y1) = xs[c], ys[r]
        gname = f"g-{prefix}-{gid}"
        # --- ombre
        if gid == "center":
            body.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#000" fill-opacity="{alpha:.3f}"/>')
        elif r != 1 and c != 1:   # coin : dégradé radial autour du coin de la boîte d'ombre
            cx = (wx0 + rs) if c == 0 else (wx1 - rs)
            cy = (sy0 + rs) if r == 0 else (sy1 - rs)
            full = rs + SHADOW        # opaque jusqu'au rayon rs, puis décroissance sur SHADOW
            g = "".join(f'<stop offset="{(rs + i / 8 * SHADOW) / full:.3f}" stop-color="#000" '
                        f'stop-opacity="{alpha * (1 - i / 8) ** 2.2:.4f}"/>' for i in range(9))
            defs.append(f'<radialGradient id="{gname}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{full}">'
                        f'<stop offset="0" stop-color="#000" stop-opacity="{alpha:.4f}"/>{g}</radialGradient>')
            body.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="url(#{gname})"/>')
        else:                     # bord : dégradé linéaire perpendiculaire
            if r == 0:
                a, b = (0, sy0), (0, sy0 - SHADOW)
            elif r == 2:
                a, b = (0, sy1), (0, sy1 + SHADOW)
            elif c == 0:
                a, b = (wx0, 0), (wx0 - SHADOW, 0)
            else:
                a, b = (wx1, 0), (wx1 + SHADOW, 0)
            defs.append(f'<linearGradient id="{gname}" gradientUnits="userSpaceOnUse" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}">'
                        + stops(alpha) + '</linearGradient>')
            body.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="url(#{gname})"/>')
        # --- liseré d'1 px autour de la fenêtre (dans l'ombre, hors fenêtre). Formes pleines :
        # un trait (stroke) élargirait la boîte englobante de l'élément et décalerait le cadre.
        ring = f'fill="{v["ring"]}" fill-opacity="{v["ring_a"]}"'
        ro = rs + 1

        def rect(x, y, w, h):
            return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {ring}/>'
        if gid == "topleft":
            body.append(f'<path d="M{wx0-1},{wy0+rs} A{ro},{ro} 0 0 1 {wx0+rs},{wy0-1} V{wy0} '
                        f'A{rs},{rs} 0 0 0 {wx0},{wy0+rs} Z" {ring}/>' + rect(wx0 - 1, wy0 + rs, 1, m - wy0 - rs))
        elif gid == "topright":
            body.append(f'<path d="M{wx1-rs},{wy0-1} A{ro},{ro} 0 0 1 {wx1+1},{wy0+rs} H{wx1} '
                        f'A{rs},{rs} 0 0 0 {wx1-rs},{wy0} Z" {ring}/>' + rect(wx1, wy0 + rs, 1, m - wy0 - rs))
        elif gid == "top":
            body.append(rect(x0, wy0 - 1, x1 - x0, 1))
        elif gid == "left":
            body.append(rect(wx0 - 1, y0, 1, y1 - y0))
        elif gid == "right":
            body.append(rect(wx1, y0, 1, y1 - y0))
        elif gid == "bottomleft":
            body.append(rect(wx0 - 1, y0, 1, wy1 + 1 - y0) + rect(wx0, wy1, x1 - wx0, 1))
        elif gid == "bottomright":
            body.append(rect(wx1, y0, 1, wy1 + 1 - y0) + rect(x0, wy1, wx1 - x0, 1))
        elif gid == "bottom":
            body.append(rect(x0, wy1, x1 - x0, 1))
        # --- barre de titre (partie de la fenêtre comprise dans ce morceau)
        fx0, fx1 = max(x0, wx0), min(x1, wx1)
        fy0, fy1 = max(y0, wy0), min(y1, wy1)
        if gid == "topleft":
            body.append(f'<path d="M{wx0},{m} V{wy0+rs} A{rs},{rs} 0 0 1 {wx0+rs},{wy0} V{m} Z" fill="{bar}"/>')
        elif gid == "topright":
            body.append(f'<path d="M{wx1-rs},{wy0} A{rs},{rs} 0 0 1 {wx1},{wy0+rs} V{m} H{wx1-rs} Z" fill="{bar}"/>')
        elif fx1 > fx0 and fy1 > fy0:
            body.append(f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="{bar}"/>')
        return defs, (f'<g id="{prefix}-{gid}" transform="translate({ox},0)">{box(x0, y0, x1-x0, y1-y0)}'
                      + "".join(body) + "</g>")

    defs, groups = [], []
    for prefix, alpha, bar, ox in (("decoration", v["shadow"], v["bar"], 0),
                                   ("decoration-inactive", v["shadow_in"], v["bar_in"], 100)):
        for row in names:
            for gid in row:
                d, g = piece(prefix, gid, alpha, bar, ox)
                defs += d
                groups.append(g)
    # Fenêtre agrandie : seul l'élément center est utilisé (doc Aurorae).
    groups.append(f'<rect id="decoration-maximized-center" x="200" y="0" width="16" height="16" fill="{v["bar"]}"/>')
    groups.append(f'<rect id="decoration-maximized-inactive-center" x="220" y="0" width="16" height="16" fill="{v["bar_in"]}"/>')
    body = "<defs>" + "".join(defs) + "</defs>\n" + "\n".join(groups) + "\n"
    return svg(240, 80, body)


# Pastilles : couleurs propres à Sunflower (corail / or / indigo), pas de vert.
BUTTON_COLORS = {"close": C["dark"]["danger"], "minimize": C["brand"]["gold"],
                 "maximize": C["dark"]["accent_secondary"], "restore": C["dark"]["accent_secondary"]}
GLYPH = "#0E1116"


def darken(h: str, f: float) -> str:
    r, g, b = rgb(h)
    return "#%02X%02X%02X" % (round(r * f), round(g * f), round(b * f))


def glyph(kind: str) -> str:
    s = f'stroke="{GLYPH}" stroke-opacity="0.72" stroke-width="1.3" stroke-linecap="round" fill="none"'
    cx, cy = BTN / 2, 12
    if kind == "close":
        d = 2.1
        return f'<path d="M{cx-d},{cy-d} L{cx+d},{cy+d} M{cx+d},{cy-d} L{cx-d},{cy+d}" {s}/>'
    if kind == "minimize":
        return f'<path d="M{cx-2.6},{cy} H{cx+2.6}" {s}/>'
    if kind == "maximize":   # petit carré : « plus grand »
        return f'<rect x="{cx-2.4}" y="{cy-2.4}" width="4.8" height="4.8" rx="1" {s}/>'
    # restore : carré plein réduit : « revenir à la taille d'avant »
    return f'<rect x="{cx-1.7}" y="{cy-1.7}" width="3.4" height="3.4" rx="0.8" fill="{GLYPH}" fill-opacity="0.72"/>'


def aurorae_button(kind: str, v: dict, dark: bool) -> str:
    col = BUTTON_COLORS[kind]
    edge = "" if dark else ' stroke="#000" stroke-opacity="0.12" stroke-width="0.5"'
    r = BTN / 2 - 0.25

    def state(name: str, i: int, fill: str, with_glyph: bool) -> str:
        ox = i * 20
        circle = f'<circle cx="{BTN/2}" cy="12" r="{r}" fill="{fill}"{edge}/>'
        g = glyph(kind) if with_glyph else ""
        return (f'<g id="{name}-center" transform="translate({ox},0)">{box(0, 0, BTN, 24)}'
                f'{circle}{g}</g>')

    states = [("active", col, False), ("hover", col, True), ("pressed", darken(col, 0.82), True),
              ("inactive", v["idle"], False), ("hover-inactive", col, True),
              ("deactivated", v["idle"], False), ("deactivated-inactive", v["idle"], False)]
    body = "\n".join(state(n, i, f, g) for i, (n, f, g) in enumerate(states))
    return svg(20 * len(states), 24, body + "\n")


def aurorae_rc(v: dict) -> str:
    def c(h: str) -> str:
        return ",".join(map(str, rgb(h)))
    group = 3 * BTN + 2 * BTN_GAP      # largeur du groupe fermer/réduire/agrandir
    return f"""# FICHIER GÉNÉRÉ par desktop/tools/gen_themes.py — ne pas modifier.
# Clés lues par plasma/aurorae v2/decorationtheme.cpp.

[General]
ActiveTextColor={c(v["text"])}
InactiveTextColor={c(v["text_in"])}
TitleAlignment=Center
TitleVerticalAlignment=Center
# Survol du groupe : les symboles apparaissent sur les trois pastilles à la fois.
ButtonGroupHover=true

[Layout]
BorderLeft=0
BorderRight=0
BorderBottom=0
BorderTop=0
TitleEdgeTop={TITLE_EDGE}
TitleEdgeBottom={TITLE_EDGE}
TitleEdgeLeft={BTN_EDGE}
TitleEdgeRight={BTN_EDGE}
TitleEdgeTopMaximized={TITLE_EDGE}
TitleEdgeBottomMaximized={TITLE_EDGE}
TitleEdgeLeftMaximized={BTN_EDGE}
TitleEdgeRightMaximized={BTN_EDGE}
TitleBorderLeft=12
TitleBorderRight=12
TitleHeight={TITLE_H}
ButtonWidth={BTN}
ButtonHeight={TITLE_H}
ButtonSpacing={BTN_GAP}
ButtonMarginTop=0
# Espaceur « _ » = largeur du groupe de pastilles : placé de l'autre côté, il centre
# exactement le titre (ButtonsOnRight=_ dans kwinrc).
ExplicitButtonSpacer={group}
PaddingLeft={PAD_L}
PaddingRight={PAD_R}
PaddingTop={PAD_T}
PaddingBottom={PAD_B}
"""


def aurorae_metadata(name: str, label: str) -> str:
    return f"""# FICHIER GÉNÉRÉ par desktop/tools/gen_themes.py — ne pas modifier.
[Desktop Entry]
Name={label}
Comment=Décoration de fenêtre Sunflower OS
X-KDE-PluginInfo-Name={name}
X-KDE-PluginInfo-Author=Sunflower OS
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL-3.0-or-later
"""


def aurorae_files() -> dict[str, str]:
    files = {}
    for name, label, dark in (("Sunflower", "Sunflower", False), ("Sunflower-Dark", "Sunflower sombre", True)):
        v = aurorae_variant(dark)
        base = f"plasma/aurorae/{name}/"
        files[base + "metadata.desktop"] = aurorae_metadata(name, label)
        files[base + f"{name}rc"] = aurorae_rc(v)
        files[base + "decoration.svg"] = aurorae_decoration(v)
        for kind in ("close", "minimize", "maximize", "restore"):
            files[base + f"{kind}.svg"] = aurorae_button(kind, v, dark)
    return files


# =========================================================================== style Plasma
SCHEME_STYLE = (".ColorScheme-Text{color:#232629;stop-color:#232629}"
                ".ColorScheme-Background{color:#eff0f1;stop-color:#eff0f1}")


def frame_svg(radius: int, fill_opacity: float, shadow_len: int, shadow_alpha: float,
              hint_v: int, hint_h: int) -> str:
    """Cadre à 9 morceaux arrondi, couleurs du schéma (classes ColorScheme-*),
    liseré interne d'1 px, masque de flou et tuiles d'ombre (comme Breeze)."""
    R, S = radius, shadow_len
    inner = 8                       # taille des morceaux centraux
    W = 2 * R + inner
    fill = f'class="ColorScheme-Background" fill="currentColor" fill-opacity="{fill_opacity}"'
    line = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.13"'
    out = []

    # ---------------------------------------------------------------- cadre (y = 0)
    def corner(x: float, y: float, sx: int, sy: int) -> list[str]:
        # sx, sy = direction vers l'extérieur (-1 gauche/haut, +1 droite/bas)
        ox, oy = (x + R if sx < 0 else x), (y + R if sy < 0 else y)   # centre de l'arc
        px, py = ox + sx * R, oy + sy * R
        sweep = 1 if sx * sy > 0 else 0   # arc de 90° passant par le coin extérieur
        # quart de disque
        a = (px, oy)
        b = (ox, py)
        quad = f'M{ox},{oy} L{a[0]},{a[1]} A{R},{R} 0 0 {sweep} {b[0]},{b[1]} Z'
        ri = R - 1
        a2 = (ox + sx * ri, oy)
        b2 = (ox, oy + sy * ri)
        ring = (f'M{a[0]},{a[1]} A{R},{R} 0 0 {sweep} {b[0]},{b[1]} '
                f'L{b2[0]},{b2[1]} A{ri},{ri} 0 0 {1 - sweep} {a2[0]},{a2[1]} Z')
        return [quad, ring]

    pos = {"topleft": (0, 0, -1, -1), "topright": (R + inner, 0, 1, -1),
           "bottomleft": (0, R + inner, -1, 1), "bottomright": (R + inner, R + inner, 1, 1)}
    masks = []
    for name, (x, y, sx, sy) in pos.items():
        quad, ring = corner(x, y, sx, sy)
        out.append(f'<g id="{name}">{box(x, y, R, R)}<path d="{quad}" {fill}/><path d="{ring}" {line}/></g>')
        masks.append(f'<g id="mask-{name}">{box(x, y, R, R)}<path d="{quad}" fill="#000"/></g>')
    edges = {"top": (R, 0, inner, R, (R, 0, inner, 1)),
             "bottom": (R, R + inner, inner, R, (R, W - 1, inner, 1)),
             "left": (0, R, R, inner, (0, R, 1, inner)),
             "right": (R + inner, R, R, inner, (W - 1, R, 1, inner))}
    for name, (x, y, w, h, (lx, ly, lw, lh)) in edges.items():
        out.append(f'<g id="{name}"><rect x="{x}" y="{y}" width="{w}" height="{h}" {fill}/>'
                   f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" {line}/></g>')
        masks.append(f'<rect id="mask-{name}" x="{x}" y="{y}" width="{w}" height="{h}" fill="#000"/>')
    out.append(f'<rect id="center" x="{R}" y="{R}" width="{inner}" height="{inner}" {fill}/>')
    masks.append(f'<rect id="mask-center" x="{R}" y="{R}" width="{inner}" height="{inner}" fill="#000"/>')
    # Marges du contenu plus petites que les coins (sinon = taille des coins).
    out.append(f'<rect id="hint-top-margin" x="{W+4}" y="0" width="1" height="{hint_v}" fill="#f0f" fill-opacity="0"/>')
    out.append(f'<rect id="hint-bottom-margin" x="{W+6}" y="0" width="1" height="{hint_v}" fill="#f0f" fill-opacity="0"/>')
    out.append(f'<rect id="hint-left-margin" x="{W+8}" y="0" width="{hint_h}" height="1" fill="#f0f" fill-opacity="0"/>')
    out.append(f'<rect id="hint-right-margin" x="{W+8}" y="2" width="{hint_h}" height="1" fill="#f0f" fill-opacity="0"/>')
    # masque décalé sous le cadre (mêmes dimensions)
    my = W + 10
    out.append(f'<g transform="translate(0,{my})">' + "".join(masks) + "</g>")

    # ---------------------------------------------------------------- ombre (y = 2W+20)
    T = S + R                         # épaisseur d'une tuile : S dehors + R dedans
    oy = 2 * W + 20
    tiles, defs = [], []
    side = 2 * T + inner
    px0, px1 = S, side - S            # rectangle du panneau dans la zone d'ombre
    cs = {"shadow-topleft": (0, 0, px0 + R, px0 + R), "shadow-topright": (side - T, 0, px1 - R, px0 + R),
          "shadow-bottomleft": (0, side - T, px0 + R, px1 - R),
          "shadow-bottomright": (side - T, side - T, px1 - R, px1 - R)}
    for name, (x, y, cx, cy) in cs.items():
        gid = f"sg-{name}"
        st = "".join(f'<stop offset="{(R + t / 8 * S) / (R + S):.3f}" stop-color="#000" stop-opacity="{shadow_alpha * (1 - t / 8) ** 2.2:.4f}"/>'
                     for t in range(9))
        defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy + oy}" r="{R + S}">{st}</radialGradient>')
        # tuile moins le quart de disque du panneau (règle evenodd)
        sx = -1 if "left" in name else 1
        sy = -1 if "top" in name else 1
        ax, ay = cx + sx * R, cy
        bx, by = cx, cy + sy * R
        sweep = 1 if sx * sy > 0 else 0
        hole = f'M{cx},{cy + oy} L{ax},{ay + oy} A{R},{R} 0 0 {sweep} {bx},{by + oy} Z'
        rect = f'M{x},{y + oy} h{T} v{T} h{-T} Z'
        tiles.append(f'<g id="{name}">{box(x, y + oy, T, T)}<path d="{rect} {hole}" fill-rule="evenodd" fill="url(#{gid})"/></g>')
    ed = {"shadow-top": (T, 0, inner, T, (0, px0), (0, 0), (T, 0, inner, S)),
          "shadow-bottom": (T, side - T, inner, T, (0, px1), (0, side), (T, px1, inner, S)),
          "shadow-left": (0, T, T, inner, (px0, 0), (0, 0), (0, T, S, inner)),
          "shadow-right": (side - T, T, T, inner, (px1, 0), (side, 0), (px1, T, S, inner))}
    for name, (x, y, w, h, a, b, (rx, ry, rw, rh)) in ed.items():
        gid = f"sg-{name}"
        defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{a[0]}" y1="{a[1] + oy}" '
                    f'x2="{b[0]}" y2="{b[1] + oy}">' + stops(shadow_alpha) + "</linearGradient>")
        tiles.append(f'<g id="{name}">{box(x, y + oy, w, h)}<rect x="{rx}" y="{ry + oy}" width="{rw}" height="{rh}" fill="url(#{gid})"/></g>')
    tiles.append(f'<g id="shadow-center">{box(T, T + oy, inner, inner)}</g>')
    for name, (x, y, w, h) in {"shadow-hint-top-margin": (side + 4, oy, 1, S),
                               "shadow-hint-bottom-margin": (side + 6, oy, 1, S),
                               "shadow-hint-left-margin": (side + 8, oy, S, 1),
                               "shadow-hint-right-margin": (side + 8, oy + 2, S, 1)}.items():
        tiles.append(f'<rect id="{name}" x="{x}" y="{y}" width="{w}" height="{h}" fill="#f0f" fill-opacity="0"/>')

    body = "<defs>" + "".join(defs) + "</defs>\n" + "\n".join(out + tiles) + "\n"
    return svg(max(side, W) + 40, oy + side, body, SCHEME_STYLE)


def desktoptheme_files() -> dict[str, str]:
    base = "plasma/desktoptheme/Sunflower/"
    files = {
        base + "metadata.json": json.dumps({
            "KPlugin": {
                "Authors": [{"Name": "Sunflower OS"}],
                "Category": "",
                "Description": "Sunflower : panneaux translucides et arrondis, suit le schéma de couleurs",
                "EnabledByDefault": True,
                "Id": "Sunflower",
                "License": "GPL-3.0-or-later",
                "Name": "Sunflower",
                "Version": "1.0",
            },
            "X-Plasma-API": "5.0",
        }, indent=4, ensure_ascii=False) + "\n",
        base + "plasmarc": (
            "# FICHIER GÉNÉRÉ par desktop/tools/gen_themes.py — ne pas modifier.\n"
            "# Clés lues par libplasma src/plasma/private/theme_p.cpp.\n\n"
            "[Wallpaper]\n# Fond par défaut si ni l'utilisateur ni le Global Theme n'en fixent un.\n"
            "defaultWallpaperTheme=Sunflower\ndefaultFileSuffix=.png\ndefaultWidth=3840\ndefaultHeight=2160\n\n"
            "[AdaptiveTransparency]\nenabled=true\n"),
    }
    radius = TOKENS["radius"]
    # (fichier, rayon, opacité translucide, ombre, alpha d'ombre, marges contenu v/h)
    specs = [("widgets/panel-background.svg", 16, 0.62, 16, 0.22, 4, 8),
             ("dialogs/background.svg", radius["lg"], 0.80, 24, 0.30, 6, 6),
             ("widgets/tooltip.svg", radius["md"], 0.88, 16, 0.24, 6, 8)]
    for rel, r, op, s, sa, hv, hh in specs:
        files[base + "translucent/" + rel] = frame_svg(r, op, s, sa, hv, hh)
        opaque = frame_svg(r, 1.0, s, sa, hv, hh)
        files[base + rel] = opaque                 # sans composition (pas de flou)
        files[base + "solid/" + rel] = opaque      # panneau réglé « opaque »
    return files


# =========================================================================== Plymouth
SEEDS, FRAMES = 8, 24


def plymouth_files() -> dict[str, str]:
    base = "boot/plymouth/sunflower/"
    bg = C["brand"]["midnight"].lstrip("#")
    files = {base + "sunflower.plymouth": f"""# FICHIER GÉNÉRÉ par desktop/tools/gen_themes.py — ne pas modifier.
# Module two-step (plymouth/src/plugins/splash/two-step/plugin.c) : il gère aussi la saisie
# de la phrase de passe LUKS (lock.png, entry.png, bullet.png).
[Plymouth Theme]
Name=Sunflower
Description=Sunflower OS : symbole centré sur fond minuit, graines qui tournent
ModuleName=two-step

[two-step]
Font=Inter 11
TitleFont=Inter Light 20
ImageDir=/usr/share/plymouth/themes/sunflower
DialogHorizontalAlignment=.5
DialogVerticalAlignment=.75
TitleHorizontalAlignment=.5
TitleVerticalAlignment=.382
HorizontalAlignment=.5
VerticalAlignment=.75
WatermarkHorizontalAlignment=.5
WatermarkVerticalAlignment=.5
Transition=none
TransitionDuration=0.0
BackgroundStartColor=0x{bg}
BackgroundEndColor=0x{bg}
ProgressBarBackgroundColor=0x2F343E
ProgressBarForegroundColor=0xF5B700
MessageBelowAnimation=true

[boot-up]
UseEndAnimation=false

[shutdown]
UseEndAnimation=false

[reboot]
UseEndAnimation=false

[updates]
SuppressMessages=true
ProgressBarShowPercentComplete=true
UseProgressBar=true
Title=Installation des mises à jour…
SubTitle=N'éteignez pas l'ordinateur

[system-upgrade]
SuppressMessages=true
ProgressBarShowPercentComplete=true
UseProgressBar=true
Title=Mise à niveau du système…
SubTitle=N'éteignez pas l'ordinateur
"""}
    gold = C["brand"]["gold"]
    import math
    for f in range(FRAMES):
        dots = []
        for k in range(SEEDS):
            ang = 2 * math.pi * k / SEEDS + 2 * math.pi * f / FRAMES
            x, y = 16 + 10 * math.sin(ang), 16 - 10 * math.cos(ang)
            op = 0.18 + 0.82 * (k / (SEEDS - 1)) ** 1.6       # traîne : la tête est la plus vive
            deg = math.degrees(ang)
            dots.append(f'<ellipse cx="{x:.3f}" cy="{y:.3f}" rx="1.9" ry="2.7" '
                        f'transform="rotate({deg:.2f} {x:.3f} {y:.3f})" fill="{gold}" fill-opacity="{op:.3f}"/>')
        files[base + f"src/throbber-{f + 1:04d}.svg"] = svg(32, 32, "".join(dots) + "\n")
    files[base + "src/entry.svg"] = svg(240, 34, '<rect x="0.5" y="0.5" width="239" height="33" rx="10" '
                                        'fill="#171A20" stroke="#2F343E"/>\n')
    files[base + "src/bullet.svg"] = svg(10, 10, f'<circle cx="5" cy="5" r="4" fill="{C["dark"]["text"]}"/>\n')
    files[base + "src/lock.svg"] = svg(20, 22, f'<rect x="3" y="9" width="14" height="11" rx="3" fill="{gold}"/>'
                                       f'<path d="M6,9 V6.5 a4,4 0 0 1 8,0 V9" fill="none" stroke="{gold}" stroke-width="2"/>\n')
    return files


# =========================================================================== main
def generate() -> dict[str, str]:
    return {**aurorae_files(), **desktoptheme_files(), **plymouth_files()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="vérifie que les fichiers sont à jour")
    a = ap.parse_args(argv)
    stale = []
    for rel, content in generate().items():
        target = OUT / rel
        if a.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                stale.append(rel)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    if stale:
        print("thèmes pas à jour (relancez desktop/tools/gen_themes.py) : " + ", ".join(stale), file=sys.stderr)
        return 1
    if not a.check:
        print(f"{len(generate())} fichiers écrits sous {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
