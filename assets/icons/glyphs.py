"""Géométrie des glyphes Sunflower (une fonction par application).

Chaque glyphe est dessiné dans une boîte unité de -50..50 (y vers le bas), puis placé
sur la grille 1024 par build_icons.py. Une même fonction sert aux deux tailles :
  g.small == False -> maître 1024 (trait W = 14 unités = 62 px sur 1024)
  g.small == True  -> variante 16/24/32 px (trait 20 unités = 2 px à 16 px), détails retirés
En petite taille, 10 unités = 1 pixel à 16 px : les coordonnées multiples de 5 tombent sur
le demi-pixel, celles multiples de 10 sur le pixel.

Une fonction renvoie une liste de (QPainterPath, ton) avec ton dans
  "primary"   couleur du glyphe (blanc ou graphite)
  "secondary" couleur du glyphe mélangée au fond (plan arrière)
  "accent"    jaune tournesol (signature, utilisé avec parcimonie)
Les traits sont convertis en contours pleins (QPainterPathStroker) : aucun stroke dans les SVG.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QTransform


T30 = math.tan(math.radians(30))

# ---------------------------------------------------------------- primitives

def rrect(x0, y0, x1, y1, r):
    p = QPainterPath()
    p.addRoundedRect(QRectF(x0, y0, x1 - x0, y1 - y0), r, r)
    return p


def circle(cx, cy, r):
    p = QPainterPath()
    p.addEllipse(QPointF(cx, cy), r, r)
    return p


def poly(*pts, close=False):
    p = QPainterPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    if close:
        p.closeSubpath()
    return p


def arc(cx, cy, r, start, sweep):
    """Arc de cercle (degrés, 0 = 3 h, sens anti-horaire à l'écran)."""
    p = QPainterPath()
    rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)
    p.arcMoveTo(rect, start)
    p.arcTo(rect, start, sweep)
    return p


def stroke(path, w, cap="round", join="round"):
    s = QPainterPathStroker()
    s.setWidth(w)
    s.setCapStyle({"round": Qt.RoundCap, "flat": Qt.FlatCap, "square": Qt.SquareCap}[cap])
    s.setJoinStyle({"round": Qt.RoundJoin, "miter": Qt.MiterJoin}[join])
    return s.createStroke(path).simplified()


def union(*paths):
    out = QPainterPath()
    for p in paths:
        out = out.united(p)
    return out.simplified()


def minus(a, *bs):
    for b in bs:
        a = a.subtracted(b)
    return a.simplified()


def sparkle(cx, cy, r, waist=0.22):
    """Étoile à quatre branches aux flancs concaves."""
    p = QPainterPath()
    k = r * waist
    p.moveTo(cx, cy - r)
    p.cubicTo(cx + k * 0.4, cy - k, cx + k, cy - k * 0.4, cx + r, cy)
    p.cubicTo(cx + k, cy + k * 0.4, cx + k * 0.4, cy + k, cx, cy + r)
    p.cubicTo(cx - k * 0.4, cy + k, cx - k, cy + k * 0.4, cx - r, cy)
    p.cubicTo(cx - k, cy - k * 0.4, cx - k * 0.4, cy - k, cx, cy - r)
    p.closeSubpath()
    return p


# ---------------------------------------------------------------- glyphes

def welcome(g):
    """Lever de soleil : demi-disque posé sur l'horizon, rayons."""
    w = g.w
    hy = 24
    out = [stroke(poly((-46, hy), (46, hy)), w)]
    sun = QPainterPath()
    r = 24 if not g.small else 22
    sun.moveTo(-r, hy)
    sun.arcTo(QRectF(-r, hy - r, 2 * r, 2 * r), 180, -180)
    sun.closeSubpath()
    out.append(sun)
    if g.small:
        rays = QPainterPath()
        for a in (150, 90, 30):
            t = math.radians(a)
            rays.addPath(poly((33 * math.cos(t), hy - 33 * math.sin(t)), (45 * math.cos(t), hy - 45 * math.sin(t))))
        return [(union(out[0], sun, stroke(rays, 10)), "primary")]
    angles = (150, 120, 90, 60, 30)
    r0, r1 = r + 14, r + 28
    rays = QPainterPath()
    for a in angles:
        t = math.radians(a)
        rays.addPath(poly((r0 * math.cos(t), hy - r0 * math.sin(t)),
                          (r1 * math.cos(t), hy - r1 * math.sin(t))))
    out.append(stroke(rays, w * (0.85 if not g.small else 0.9)))
    return [(union(*out), "primary")]


def system(g):
    """Trois curseurs de réglage (rails + boutons)."""
    xs = (-30, 0, 30)
    knobs = (14, -20, 4) if not g.small else (15, -15, 5)
    rail_w = g.w * 0.45 if not g.small else 10
    kr = g.w * 0.95 if not g.small else 12.5
    rails = QPainterPath()
    for x in xs:
        rails.addPath(poly((x, -42), (x, 42)))
    rails = stroke(rails, rail_w)
    kn = union(*[circle(x, y, kr) for x, y in zip(xs, knobs)])
    if not g.small:
        rails = minus(rails, *[circle(x, y, kr + 6) for x, y in zip(xs, knobs)])
    return [(rails, "secondary"), (kn, "primary")]


def software(g):
    """Grille d'applications 2x2, la quatrième case devient un « + »."""
    a, b, gap = -45, 45, (12 if not g.small else 10)
    s = (b - a - gap) / 2
    r = 11 if not g.small else 8
    sq = union(rrect(a, a, a + s, a + s, r), rrect(b - s, a, b, a + s, r), rrect(a, b - s, a + s, b, r))
    cx = cy = b - s / 2
    pw = g.w if not g.small else 10
    plus = stroke(poly((cx - s / 2 + 3, cy), (cx + s / 2 - 3, cy)), pw)
    plus = union(plus, stroke(poly((cx, cy - s / 2 + 3), (cx, cy + s / 2 - 3)), pw))
    return [(sq, "primary"), (plus, "primary")]


def ai(g):
    """Bulle de dialogue avec une étincelle en réserve."""
    bub = QPainterPath()
    bub.addRoundedRect(QRectF(-46, -42, 92, 72), 26, 26)
    tail = poly((-30, 20), (-30 - 26 * math.tan(math.radians(15)), 46), (-6, 46 - (24 + 26 * math.tan(math.radians(15))) * T30), close=True)
    tail = stroke(tail, 6, join="round").united(tail)
    bub = union(bub, tail)
    sp = sparkle(0, -6, 26 if not g.small else 24, 0.26 if not g.small else 0.34)
    out = minus(bub, sp)
    if not g.small:
        out = minus(out, sparkle(24, -26, 8, 0.3))
    return [(out, "primary")]


def learning(g):
    """Livre ouvert : deux pages incurvées, dos en réserve."""
    gap = 4 if not g.small else 5
    def page(sign):
        p = QPainterPath()
        x0 = sign * gap
        p.moveTo(x0, -26)
        p.cubicTo(sign * 16, -38, sign * 34, -38, sign * 46, -32)
        p.lineTo(sign * 46, 32)
        p.cubicTo(sign * 34, 26, sign * 16, 28, x0, 40)
        p.closeSubpath()
        return p
    left, right = page(-1), page(1)
    if not g.small:
        lines = QPainterPath()
        for y in (-14, 0):
            lines.addPath(poly((14, y - 4), (34, y - 6)))
        right = minus(right, stroke(lines, 6))
    return [(left, "primary"), (right, "primary")]


def studio(g):
    """Accolades de code encadrant un losange (le projet)."""
    def brace(s):
        p = QPainterPath()
        p.moveTo(s * -18, -42)
        p.cubicTo(s * -30, -42, s * -32, -36, s * -32, -26)
        p.lineTo(s * -32, -10)
        p.cubicTo(s * -32, -3, s * -36, 0, s * -44, 0)
        p.cubicTo(s * -36, 0, s * -32, 3, s * -32, 10)
        p.lineTo(s * -32, 26)
        p.cubicTo(s * -32, 36, s * -30, 42, s * -18, 42)
        return p
    w = g.w if not g.small else 12
    braces = union(stroke(brace(1), w), stroke(brace(-1), w))
    d = 15 if not g.small else 13
    dia = poly((0, -d), (d, 0), (0, d), (-d, 0), close=True)
    dia = stroke(dia, 6).united(dia).simplified()
    return [(braces, "primary"), (dia, "accent" if not g.small else "primary")]


def debug(g):
    """Insecte stylisé : dôme de tête, corps ovale, pattes ; raie des élytres en réserve."""
    sm = g.small
    body = QPainterPath()
    body.addEllipse(QPointF(0, 12), 24 if not sm else 25, 30)
    head = QPainterPath()
    hr = 15 if not sm else 15
    head.moveTo(-hr, -20)
    head.arcTo(QRectF(-hr, -20 - hr, 2 * hr, 2 * hr), 180, -180)
    head.closeSubpath()
    head = minus(head, circle(0, 12, 30 + (5 if not sm else 6)))
    legs = QPainterPath()
    if not sm:
        segs = [((-20, -6), (-42, -6 - 22 * T30)), ((-22, 12), (-44, 12)), ((-18, 30), (-38, 30 + 20 * T30))]
    else:
        segs = [((-20, -4), (-42, -4 - 22 * T30)), ((-20, 28), (-40, 28 + 20 * T30))]
    for (a, b) in segs:
        legs.addPath(poly(a, b))
        legs.addPath(poly((-a[0], a[1]), (-b[0], b[1])))
    if not sm:
        legs.addPath(poly((-7, -34), (-15, -44)))
        legs.addPath(poly((7, -34), (15, -44)))
    legs = stroke(legs, g.w * 0.62 if not sm else 10)
    shape = union(body, head, legs)
    if sm:
        return [(shape, "primary")]
    seam = stroke(poly((0, -12), (0, 44)), 5, cap="flat")
    return [(minus(shape, seam), "primary")]


def network(g):
    """Ondes de réseau : point d'origine et arcs concentriques."""
    cy = 34
    radii = (28, 52, 76) if not g.small else (30, 60)
    arcs = QPainterPath()
    for r in radii:
        arcs.addPath(arc(0, cy, r, 45, 90))
    out = union(stroke(arcs, g.w), circle(0, cy, g.w * 0.75 if not g.small else 11))
    return [(out, "primary")]


def cyberlab(g):
    """Mire de visée : anneau, réticule, point central."""
    w = g.w
    r = 30 if not g.small else 28
    ring = minus(circle(0, 0, r + w / 2), circle(0, 0, r - w / 2))
    ticks = QPainterPath()
    lo, hi = (16, 46) if not g.small else (18, 45)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ticks.addPath(poly((dx * lo, dy * lo), (dx * hi, dy * hi)))
    ticks = stroke(ticks, w * 0.8 if not g.small else 10)
    dot = circle(0, 0, 7 if not g.small else 8)
    out = [(union(ring, ticks), "primary"), (dot, "accent" if not g.small else "primary")]
    return out


def windows(g):
    """Deux fenêtres génériques superposées (compatibilité d'applications)."""
    def window(x0, y0, x1, y1, bar):
        frame = rrect(x0, y0, x1, y1, 10)
        inner = rrect(x0 + g.w * 0.6, y0 + bar, x1 - g.w * 0.6, y1 - g.w * 0.6, 4)
        return minus(frame, inner)
    if not g.small:
        back = window(-46, -42, 26, 14, 16)
        front_box = rrect(-26, -20, 46, 40, 10)
        front = window(-26, -20, 46, 40, 18)
        back = minus(back, stroke(front_box, 10).united(front_box))
        return [(back, "secondary"), (front, "primary")]
    back = window(-45, -45, 25, 15, 20)
    front_box = rrect(-25, -15, 45, 45, 8)
    front = window(-25, -15, 45, 45, 22)
    back = minus(back, stroke(front_box, 10).united(front_box))
    return [(back, "secondary"), (front, "primary")]


def virt(g):
    """Couches empilées : machines dans la machine."""
    def plate(y):
        return poly((0, y - 22), (44, y), (0, y + 22), (-44, y), close=True)
    w = g.w if not g.small else 10
    top = plate(-16)
    top = stroke(top, 8).united(top).simplified()
    lower = QPainterPath()
    for y in ((6, 26) if not g.small else (10,)):
        lower.addPath(poly((-44, y), (0, y + 22), (44, y)))
    lower = stroke(lower, w)
    if g.small:
        top = plate(-12)
        top = stroke(top, 8).united(top).simplified()
    return [(lower, "secondary"), (top, "primary")]


def ailab(g):
    """Fiole d'Erlenmeyer, étincelle en réserve dans le liquide."""
    p = QPainterPath()
    nw = 11 if not g.small else 10
    p.moveTo(-nw, -40)
    p.lineTo(-nw, -16)
    bx = nw + 46 / math.tan(math.radians(60))   # flancs exactement à 60°
    p.lineTo(-bx, 30)
    p.cubicTo(-bx - 4, 37, -bx, 44, -bx + 8, 44)
    p.lineTo(bx - 8, 44)
    p.cubicTo(bx, 44, bx + 4, 37, bx, 30)
    p.lineTo(nw, -16)
    p.lineTo(nw, -40)
    p.closeSubpath()
    flask = stroke(p, 6).united(p).simplified()
    lip = rrect(-nw - 7, -48, nw + 7, -38, 5)
    flask = union(flask, lip)
    sp = sparkle(0, 20, 16 if not g.small else 15, 0.3 if not g.small else 0.4)
    out = minus(flask, sp)
    if not g.small:
        out = minus(out, circle(-15, 34, 4), circle(16, 34, 3))
    return [(out, "primary")]


def gaming(g):
    """Manette : croix directionnelle et deux boutons en réserve."""
    body = union(rrect(-48, -28, 48, 16, 24), circle(-29, 18, 20), circle(29, 18, 20),
                 rrect(-28, -6, 28, 30, 8))
    cx, cy = -23, -6
    arm = 12 if not g.small else 12
    bw = 7 if not g.small else 8
    dpad = union(rrect(cx - arm, cy - bw / 2, cx + arm, cy + bw / 2, 2),
                 rrect(cx - bw / 2, cy - arm, cx + bw / 2, cy + arm, 2))
    btns = [circle(18, 0, 6), circle(30, -12, 6)] if not g.small else [circle(24, -5, 7)]
    return [(minus(body, dpad, *btns), "primary")]


def security(g):
    """Bouclier, coche en réserve."""
    p = QPainterPath()
    p.moveTo(0, -44)
    p.cubicTo(12, -36, 26, -32, 40, -32)
    p.lineTo(40, 0)
    p.cubicTo(40, 22, 24, 38, 0, 48)
    p.cubicTo(-24, 38, -40, 22, -40, 0)
    p.lineTo(-40, -32)
    p.cubicTo(-26, -32, -12, -36, 0, -44)
    p.closeSubpath()
    shield = stroke(p, 6).united(p).simplified()
    chk = stroke(poly((-17, 2), (-4, 15), (21, -10)), g.w * 0.85 if not g.small else 11)
    return [(minus(shield, chk), "primary")]


def backup(g):
    """Boîte d'archives : couvercle, caisson ; flèche de restauration (ou poignée) en réserve."""
    lid = rrect(-46, -36, 46, -16, 7)
    body = rrect(-40, -10, 40, 42, 9)
    if not g.small:
        cy, r, end = 16, 14, 0
        ring = stroke(arc(0, cy, r, 70, 290), 7, cap="flat")  # antihoraire : « restaurer »
        t = math.radians(end)
        px, py = r * math.cos(t), cy - r * math.sin(t)
        tx, ty = -math.sin(t), -math.cos(t)            # tangente (sens antihoraire écran)
        nx, ny = math.cos(t), -math.sin(t)             # normale radiale
        head = poly((px + tx * 10, py + ty * 10), (px + nx * 10, py + ny * 10), (px - nx * 10, py - ny * 10), close=True)
        head = stroke(head, 2).united(head)
        body = minus(body, ring, head)
    else:
        body = minus(body, rrect(-15, 5, 15, 15, 5))
    return [(lid, "primary"), (body, "primary")]


def files(g):
    """Dossier : dos avec onglet (plan arrière) et face avant."""
    back = QPainterPath()
    back.moveTo(-46, -30)
    back.cubicTo(-46, -36, -43, -38, -38, -38)
    back.lineTo(-14, -38)
    back.cubicTo(-10, -38, -8, -37, -6, -34)
    back.lineTo(-2, -28)
    back.lineTo(38, -28)
    back.cubicTo(43, -28, 46, -25, 46, -20)
    back.lineTo(46, 0)
    back.lineTo(-46, 0)
    back.closeSubpath()
    if g.small:
        back = poly((-45, -35), (-10, -35), (-5, -25), (45, -25), (45, 0), (-45, 0), close=True)
        back = stroke(back, 6).united(back).simplified()
    front = rrect(-46, -16, 46, 40, 8) if not g.small else rrect(-45, -15, 45, 40, 6)
    return [(back, "secondary"), (front, "primary")]


def terminal(g):
    """Invite de commande : chevron et curseur jaune."""
    w = g.w * 1.05 if not g.small else 12
    chev = stroke(poly((-34, -22), (-8, 0), (-34, 22)), w)
    cur = stroke(poly((6, 24), (34, 24)), w)
    if g.small:
        chev = stroke(poly((-30, -20), (-5, 0), (-30, 20)), w)
        cur = stroke(poly((10, 20), (30, 20)), w)
    return [(chev, "primary"), (cur, "accent")]


def toolbox(g):
    """Caisse à outils : poignée, caisson, bande et fermoir en réserve."""
    handle = stroke(poly((-16, -24), (-16, -38), (16, -38), (16, -24)), g.w * 0.8 if not g.small else 10)
    body = rrect(-46, -26, 46, 40, 10)
    band = rrect(-50, 0, 50, 7 if not g.small else 8, 0)
    latch = rrect(-9, -6, 9, 14, 4) if not g.small else rrect(-10, -5, 10, 15, 3)
    body = union(minus(body, band), latch)
    return [(handle, "primary"), (body, "primary")]


# ---------------------------------------------------------------- applications du système

def settings(g):
    """Fleur-engrenage : huit pétales autour d'un moyeu en réserve."""
    petals = []
    for k in range(8):
        t = math.radians(45 * k)
        p = QPainterPath()
        p.addEllipse(QPointF(0, -30), 11 if not g.small else 12, 17)
        petals.append(QTransform().rotateRadians(t).map(p))
    ring = union(circle(0, 0, 30), *petals)
    return [(minus(ring, circle(0, 0, 13 if not g.small else 14)), "primary")]


def explorer(g):
    """Meuble à deux tiroirs, poignées en réserve."""
    h = 5 if not g.small else 6
    top = minus(rrect(-42, -42, 42, -4, 9), stroke(poly((-12, -23), (12, -23)), h * 1.6))
    low = minus(rrect(-42, 4, 42, 42, 9), stroke(poly((-12, 23), (12, 23)), h * 1.6))
    return [(top, "primary"), (low, "secondary" if not g.small else "primary")]


def archive(g):
    """Paquet fermé par une fermeture à glissière."""
    body = rrect(-36, -44, 36, 44, 11)
    teeth = [rrect(-9 if k % 2 else 1, -44 + 12 * k, -1 if k % 2 else 9, -35 + 12 * k, 1) for k in range(5)]
    if g.small:
        return [(minus(body, rrect(-5, -44, 5, 5, 0), rrect(-10, 10, 10, 30, 4)), "primary")]
    return [(minus(body, *teeth, rrect(-9, 18, 9, 36, 5)), "primary")]


def screenshot(g):
    """Quatre coins de cadrage et un point."""
    w = g.w * 0.85 if not g.small else 12
    p = QPainterPath()
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p.addPath(poly((40 * sx, 18 * sy), (40 * sx, 40 * sy), (18 * sx, 40 * sy)))
    return [(stroke(p, w), "primary"), (circle(0, 0, 13), "accent" if not g.small else "primary")]


def text(g):
    """Lignes de texte et curseur de saisie."""
    w = g.w * 0.75 if not g.small else 10
    p = QPainterPath()
    for y, x1 in ((-30, 36), (-5, 36), (20, 0)):
        p.addPath(poly((-36, y), (x1, y)))
    return [(stroke(p, w), "primary"), (stroke(poly((20, 12), (20, 36)), w), "accent" if not g.small else "primary")]


def document(g):
    """Page au coin replié, deux lignes en réserve."""
    page = poly((-32, -44), (12, -44), (32, -24), (32, 44), (-32, 44), close=True)
    page = union(page, stroke(page, 5))
    w = 7 if not g.small else 8
    lines = [stroke(poly((-16, y), (16, y)), w) for y in ((2, 22) if not g.small else (5, 25))]
    return [(minus(page, *lines), "primary")]


def image(g):
    """Colline et soleil dans un cadre."""
    frame = rrect(-44, -36, 44, 36, 11)
    hill = poly((-34, 26), (-10, -6), (6, 12), (16, 2), (34, 26), close=True)
    return [(minus(frame, union(hill, stroke(hill, 3)), circle(20, -15, 8 if not g.small else 9)), "primary")]


def music(g):
    """Deux croches liées."""
    w = g.w * 0.75 if not g.small else 10
    return [(union(stroke(poly((-18, 28), (-18, -30), (30, -38), (30, 20)), w), circle(-28, 28, 13), circle(20, 20, 13)), "primary")]


def video(g):
    """Triangle de lecture aux angles ronds."""
    t = poly((-20, -30), (30, 0), (-20, 30), close=True)
    return [(union(t, stroke(t, 14)), "primary")]


def calc(g):
    """Écran et touches ; la touche « = » est dorée."""
    out = [(rrect(-36, -44, 36, -20, 7), "primary")]
    keys = [circle(x, y, 8.5) for y in (-2, 18, 38) for x in (-27, 0, 27)]
    out.append((union(*keys[:-1]), "primary"))
    out.append((keys[-1], "accent" if not g.small else "primary"))
    return out


def activity(g):
    """Pouls du système."""
    w = g.w * 0.8 if not g.small else 12
    return [(stroke(poly((-46, 4), (-22, 4), (-8, -34), (10, 34), (22, 4), (46, 4)), w), "primary")]


def disk(g):
    """Lecteur : plateau, axe et témoin."""
    body = rrect(-36, -46, 36, 46, 12)
    plate = minus(circle(0, -12, 25), circle(0, -12, 8))
    return [(minus(body, plate, circle(20, 31, 5)), "primary")]


def info(g):
    """La lettre i."""
    return [(union(circle(0, -32, 10), stroke(poly((0, -6), (0, 36)), g.w * 1.2 if not g.small else 18)), "primary")]


GLYPHS = {
    "sunflower-welcome": welcome,
    "sunflower-system": system,
    "sunflower-software": software,
    "sunflower-ai": ai,
    "sunflower-learning": learning,
    "sunflower-studio": studio,
    "sunflower-debug": debug,
    "sunflower-network": network,
    "sunflower-cyberlab": cyberlab,
    "sunflower-windows": windows,
    "sunflower-virt": virt,
    "sunflower-ailab": ailab,
    "sunflower-gaming": gaming,
    "sunflower-security": security,
    "sunflower-backup": backup,
    "sunflower-files": files,
    "sunflower-terminal": terminal,
    "sunflower-toolbox": toolbox,
    "sunflower-settings": settings,
    "sunflower-explorer": explorer,
    "sunflower-archive": archive,
    "sunflower-screenshot": screenshot,
    "sunflower-text": text,
    "sunflower-document": document,
    "sunflower-image": image,
    "sunflower-music": music,
    "sunflower-video": video,
    "sunflower-calc": calc,
    "sunflower-activity": activity,
    "sunflower-disk": disk,
    "sunflower-info": info,
}
