#!/usr/bin/env python3
"""Génère les trois concepts de symbole Sunflower OS (noir d'abord) et leurs lockups.

Toutes les formes sont construites géométriquement ; les traits (mot-symbole, orbites)
sont convertis en contours pleins avec QPainterPathStroker (PySide6), donc aucun
<text> ni police n'est nécessaire.

Usage : QT_QPA_PLATFORM=offscreen python build_concepts.py
"""
import math
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QPainterPath, QPainterPathStroker  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])
OUT = Path(__file__).resolve().parent
INK = "#111111"
GA = math.pi * (3 - math.sqrt(5))  # angle d'or, 137,5°


# ---------------------------------------------------------------- utilitaires
def f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def path_to_d(p: QPainterPath, dx=0.0, dy=0.0, k=1.0):
    """QPainterPath -> attribut d SVG (courbes cubiques conservées)."""
    out, i, n = [], 0, p.elementCount()
    ET = QPainterPath.ElementType
    while i < n:
        e = p.elementAt(i)
        x, y = e.x * k + dx, e.y * k + dy
        if e.type == ET.MoveToElement:
            if out:
                out.append("Z")
            out.append(f"M{f(x)} {f(y)}")
            i += 1
        elif e.type == ET.LineToElement:
            out.append(f"L{f(x)} {f(y)}")
            i += 1
        else:  # CurveToElement + 2 data elements
            c2, end = p.elementAt(i + 1), p.elementAt(i + 2)
            out.append(f"C{f(x)} {f(y)} {f(c2.x*k+dx)} {f(c2.y*k+dy)} {f(end.x*k+dx)} {f(end.y*k+dy)}")
            i += 3
    out.append("Z")
    return "".join(out)


def stroke(p: QPainterPath, w, cap=Qt.RoundCap):
    s = QPainterPathStroker()
    s.setWidth(w)
    s.setCapStyle(cap)
    s.setJoinStyle(Qt.RoundJoin)
    return s.createStroke(p)


def capsule(cx, cy, ang_deg, r0, r1, w):
    """Capsule (rectangle à bouts ronds) radiale de r0 à r1, largeur w."""
    a = math.radians(ang_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    h = w / 2
    a0 = (cx + ux * (r0 + h), cy + uy * (r0 + h))
    a1 = (cx + ux * (r1 - h), cy + uy * (r1 - h))
    return (f"M{f(a0[0]+nx*h)} {f(a0[1]+ny*h)}L{f(a1[0]+nx*h)} {f(a1[1]+ny*h)}"
            f"A{f(h)} {f(h)} 0 0 0 {f(a1[0]-nx*h)} {f(a1[1]-ny*h)}"
            f"L{f(a0[0]-nx*h)} {f(a0[1]-ny*h)}A{f(h)} {f(h)} 0 0 0 {f(a0[0]+nx*h)} {f(a0[1]+ny*h)}Z")


def tilted_capsule(cx, cy, ang_deg, tilt_deg, r0, length, w):
    """Capsule dont la base est sur le cercle r0 et qui s'incline de tilt_deg."""
    a = math.radians(ang_deg)
    bx, by = cx + math.cos(a) * r0, cy + math.sin(a) * r0
    d = math.radians(ang_deg + tilt_deg)
    ux, uy = math.cos(d), math.sin(d)
    nx, ny = -uy, ux
    h = w / 2
    a0 = (bx + ux * h, by + uy * h)
    a1 = (bx + ux * (length - h), by + uy * (length - h))
    return (f"M{f(a0[0]+nx*h)} {f(a0[1]+ny*h)}L{f(a1[0]+nx*h)} {f(a1[1]+ny*h)}"
            f"A{f(h)} {f(h)} 0 0 0 {f(a1[0]-nx*h)} {f(a1[1]-ny*h)}"
            f"L{f(a0[0]-nx*h)} {f(a0[1]-ny*h)}A{f(h)} {f(h)} 0 0 0 {f(a0[0]+nx*h)} {f(a0[1]+ny*h)}Z")


def circle_d(cx, cy, r, ccw=False):
    s = 0 if ccw else 1
    return (f"M{f(cx+r)} {f(cy)}A{f(r)} {f(r)} 0 1 {s} {f(cx-r)} {f(cy)}"
            f"A{f(r)} {f(r)} 0 1 {s} {f(cx+r)} {f(cy)}Z")


def seeds(cx, cy, R, n, rmin, rmax, offset=0.5):
    """Graines en phyllotaxie (angle d'or), rayon croissant vers l'extérieur."""
    c = R / math.sqrt(n)
    out = []
    for k in range(1, n + 1):
        r = c * math.sqrt(k - offset)
        t = k * GA
        out.append((cx + r * math.cos(t), cy + r * math.sin(t), rmin + (rmax - rmin) * k / n))
    return out


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(w)} {f(h)}" width="{f(w)}" '
            f'height="{f(h)}" role="img" aria-labelledby="t">\n<title id="t">{title}</title>\n{body}\n</svg>\n')


# ---------------------------------------------------------------- mot-symbole
T = 17.0     # graisse (épaisseur du trait) pour une hauteur d'x de 100
XH = 100.0   # hauteur d'x
AH = 136.0   # hauteur des ascendantes et capitales
SB = 15.0    # approche latérale entre glyphes (espacement optique de base)


def _arc(p, rect, start, sweep, move=True):
    if move:
        p.arcMoveTo(rect, start)
    p.arcTo(rect, start, sweep)


def glyph(ch):
    """Renvoie (QPainterPath de squelette, largeur d'encombrement)."""
    h = T / 2
    p = QPainterPath()
    if ch == "o":
        W = 112
        p.addEllipse(QRectF(h, -XH + h, W - T, XH - T))
        return p, W
    if ch == "s":
        W = 82
        top = QRectF(h, -XH + h, W - T, (XH - T) / 2)
        bot = QRectF(h, -XH / 2, W - T, (XH - T) / 2)
        _arc(p, top, 28, 242)
        _arc(p, bot, 90, -242, move=False)
        return p, W
    if ch in "un":
        W = 92
        r = (W - T) / 2
        if ch == "u":
            cy = -h - r
            p.moveTo(h, -XH + h); p.lineTo(h, cy)
            p.arcTo(QRectF(h, cy - r, 2 * r, 2 * r), 180, 180)
            p.moveTo(W - h, -XH + h); p.lineTo(W - h, -h)
        else:
            cy = -XH + h + r
            p.moveTo(h, -h); p.lineTo(h, -XH + h)
            p.moveTo(h, cy)
            p.arcTo(QRectF(h, cy - r, 2 * r, 2 * r), 180, -180)
            p.lineTo(W - h, -h)
        return p, W
    if ch == "r":
        W = 60
        r = 37.5
        cy = -XH + h + r
        p.moveTo(h, -h); p.lineTo(h, -XH + h)
        p.moveTo(h, cy)
        p.arcTo(QRectF(h, cy - r, 2 * r, 2 * r), 180, -62)
        return p, W
    if ch == "l":
        W = T
        p.moveTo(h, -h); p.lineTo(h, -AH + h)
        return p, W
    if ch == "f":
        W = 56
        r = 26
        x = h + 6
        p.moveTo(x, -h); p.lineTo(x, -AH + h + r)
        p.arcTo(QRectF(x, -AH + h, 2 * r, 2 * r), 180, -110)
        p.moveTo(h - 2, -XH + h); p.lineTo(W - h, -XH + h)
        return p, W
    if ch == "e":
        W = 106
        rect = QRectF(h, -XH + h, W - T, XH - T)
        p.moveTo(h, -XH / 2); p.lineTo(W - h, -XH / 2)
        p.arcTo(rect, 0, 318)
        return p, W
    if ch == "w":
        W = 146
        top, bot = -XH + h, -h
        pts = [(h + 2, top), (W * 0.27, bot), (W / 2, top), (W * 0.73, bot), (W - h - 2, top)]
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        return p, W
    if ch == "O":
        W = 148
        p.addEllipse(QRectF(h, -AH + h, W - T, AH - T))
        return p, W
    if ch == "S":
        W = 104
        top = QRectF(h, -AH + h, W - T, (AH - T) / 2)
        bot = QRectF(h, -AH / 2, W - T, (AH - T) / 2)
        _arc(p, top, 28, 242)
        _arc(p, bot, 90, -242, move=False)
        return p, W
    raise ValueError(ch)


KERN = {("w", "e"): -6, ("r", "OS"): 0, ("f", "l"): 4, ("o", "w"): -4, ("l", "o"): 2}


def wordmark(text="sunflower", os_text="OS", gap=46):
    """Renvoie (contour QPainterPath du mot complet, largeur, hauteur asc)."""
    skel = QPainterPath()
    x = 0.0
    prev = None
    for ch in text:
        if prev:
            x += SB + KERN.get((prev, ch), 0)
        g, w = glyph(ch)
        g.translate(x, 0)
        skel.addPath(g)
        x += w
        prev = ch
    if os_text:
        x += gap
        for i, ch in enumerate(os_text):
            if i:
                x += SB + 4
            g, w = glyph(ch)
            g.translate(x, 0)
            skel.addPath(g)
            x += w
    return stroke(skel, T), x


# ---------------------------------------------------------------- symboles (256)
C = 128.0


def concept_a(small=False):
    """A — Couronne de Fibonacci : 21 rayons inclinés + disque à 21 graines évidées."""
    if small:
        n, w, r0, ln, tilt, R = 13, 22, 74, 50, 12, 58
        parts = [tilted_capsule(C, C, 360 * i / n - 90, tilt, r0, ln, w) for i in range(n)]
        parts.append(circle_d(C, C, R))
        return f'<path fill="{INK}" d="{"".join(parts)}"/>'
    n, w, r0, ln, tilt, R = 21, 16, 68, 54, 12, 56
    parts = [tilted_capsule(C, C, 360 * i / n - 90, tilt, r0, ln, w) for i in range(n)]
    disc = circle_d(C, C, R)
    holes = "".join(circle_d(x, y, r, ccw=True) for x, y, r in seeds(C, C, R - 12, 21, 4.2, 7.4))
    return f'<path fill="{INK}" d="{"".join(parts)}"/>\n<path fill="{INK}" d="{disc}{holes}"/>'


def ring_segments(cx, cy, r, count, rot_deg, gap_px, w):
    p = QPainterPath()
    gap = math.degrees((gap_px + w) / r)
    span = 360 / count - gap
    rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)
    for i in range(count):
        start = rot_deg + i * 360 / count
        p.arcMoveTo(rect, -start)
        p.arcTo(rect, -start, -span)
    return stroke(p, w)


def concept_b(small=False):
    """B — Orbites d'or : disque + anneaux de 3, 5, 8 arcs, chacun tourné de l'angle d'or."""
    if small:
        rings = [(62, 3, 24), (102, 5, 24)]
        R = 34
    else:
        rings = [(58, 3, 18), (86, 5, 18), (114, 8, 18)]
        R = 32
    p = QPainterPath()
    p.setFillRule(Qt.WindingFill)
    rot = -90.0
    for r, cnt, w in rings:
        rot += math.degrees(GA)
        p.addPath(ring_segments(C, C, r, cnt, rot, 14 if not small else 16, w))
    return f'<path fill="{INK}" d="{circle_d(C, C, R)}{path_to_d(p)}"/>'


def concept_c(small=False):
    """C — Le « o » graine : anneau + 21 graines en phyllotaxie ; le o du mot-symbole."""
    if small:
        ring = stroke(_ellipse_path(C, C, 104), 30)
        dots = "".join(circle_d(x, y, r) for x, y, r in seeds(C, C, 66, 8, 11, 13, 0.3))
        return f'<path fill="{INK}" d="{path_to_d(ring)}{dots}"/>'
    ring = stroke(_ellipse_path(C, C, 104), 26)
    dots = "".join(circle_d(x, y, r) for x, y, r in seeds(C, C, 72, 13, 6, 12))
    return f'<path fill="{INK}" d="{path_to_d(ring)}{dots}"/>'


def _ellipse_path(cx, cy, r):
    p = QPainterPath()
    p.addEllipse(QPointF(cx, cy), r, r)
    return p


# ---------------------------------------------------------------- lockups
def lockup(symbol_body, word_scale=0.9):
    """Symbole (hauteur 216) + mot-symbole, hauteur totale 256."""
    word, ww = wordmark()
    k = word_scale
    sym_size = 216
    pad = 28
    gap = 44
    x0 = pad + sym_size + gap
    base = 128 + XH * k / 2  # centre optique : hauteur d'x centrée sur le symbole
    W = x0 + ww * k + pad
    sym = f'<g transform="translate({pad} {f(128 - sym_size/2)}) scale({f(sym_size/256)})">{symbol_body}</g>'
    wm = f'<path fill="{INK}" d="{path_to_d(word, x0, base, k)}"/>'
    return W, f'{sym}\n{wm}'


def lockup_c():
    """Concept C : mot-symbole seul, le « o » remplacé par la graine."""
    k = 1.0
    skel = QPainterPath()
    x = 0.0
    prev = None
    o_pos = None
    for ch in "sunflower":
        if prev:
            x += SB + KERN.get((prev, ch), 0)
        g, w = glyph(ch)
        if ch == "o":
            o_pos = (x, w)
        else:
            g.translate(x, 0)
            skel.addPath(g)
        x += w
        prev = ch
    x += 46
    for i, ch in enumerate("OS"):
        if i:
            x += SB + 4
        g, w = glyph(ch)
        g.translate(x, 0)
        skel.addPath(g)
        x += w
    word = stroke(skel, T)
    pad = 40
    base = 128 + XH / 2
    # graine : cercle de diamètre = hauteur d'x (+ léger débord optique)
    ox, ow = o_pos
    cx, cy, R = pad + ox + ow / 2, base - XH / 2, XH / 2 + 1.5
    ring = stroke(_ellipse_path(cx, cy, R - T / 2), T)
    dots = "".join(circle_d(x_, y_, r) for x_, y_, r in seeds(cx, cy, R - T - 6, 8, 3.8, 5.2, 0.3))
    W = pad * 2 + x
    body = f'<path fill="{INK}" d="{path_to_d(word, pad, base)}{path_to_d(ring)}{dots}"/>'
    return W, body


def main():
    specs = {
        "a": ("Sunflower OS — concept A, Couronne de Fibonacci", concept_a),
        "b": ("Sunflower OS — concept B, Orbites d'or", concept_b),
        "c": ("Sunflower OS — concept C, le o graine", concept_c),
    }
    for key, (title, fn) in specs.items():
        (OUT / f"{key}-symbol.svg").write_text(svg(256, 256, fn(), title))
        (OUT / f"{key}-symbol-small.svg").write_text(svg(256, 256, fn(small=True), title + " (petites tailles)"))
        if key == "c":
            W, body = lockup_c()
        else:
            W, body = lockup(fn())
        (OUT / f"{key}-lockup.svg").write_text(svg(math.ceil(W), 256, body, title + " — lockup horizontal"))
    print("ok")


if __name__ == "__main__":
    main()
