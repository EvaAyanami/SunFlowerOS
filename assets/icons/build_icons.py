#!/usr/bin/env python3
"""Génère la famille d'icônes d'applications Sunflower.

  python3 build_icons.py            # SVG (src/, src/small/) + PNG hicolor + overview.png
  python3 build_icons.py --svg      # SVG seulement
  python3 build_icons.py --png      # PNG hicolor + scalable seulement (depuis les SVG existants)
  python3 build_icons.py --overview # planche de contrôle seulement

Dépendance : PySide6 (paquet Arch/CachyOS `pyside6`) pour la géométrie (conversion des traits en
contours, opérations booléennes) et le rendu PNG. Si `rsvg-convert` est présent et que
SUNFLOWER_ICONS_RENDERER=rsvg, il est utilisé pour les PNG.

Couleurs : palette.json (source unique). Si ../branding/tokens.json existe, les jetons
accent, graphite, light, indigo y sont relus (voir TOKEN_MAP) et remplacent ceux de palette.json.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QPainter,  # noqa: E402
                           QPainterPath, QTransform)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

import glyphs  # noqa: E402

SIZES = (16, 24, 32, 48, 64, 128, 256, 512)
SMALL_SIZES = (16, 24, 32)          # tailles rendues depuis src/small/
TOKENS_JSON = os.path.join(HERE, "..", "branding", "tokens.json")
# jeton d'icône <- (groupe, clé) dans tokens.json, par ordre de préférence
TOKEN_MAP = {
    "accent": (("light", "accent"), ("brand", "gold")),
    "graphite": (("brand", "graphite"), ("light", "text")),
    "light": (("light", "bg"), ("brand", "cream")),
    "indigo": (("light", "accent_secondary"), ("brand", "indigo")),
}

# Grille 1024 -------------------------------------------------------------------------------
MAIN = dict(body=(100, 100, 924, 924), glyph_scale=4.7, glyph_center=(512, 504), w=14, shadow=True)
SMALL = dict(body=(64, 64, 960, 960), glyph_scale=6.4, glyph_center=(512, 512), w=20, shadow=False)


# ---------------------------------------------------------------- couleur (OKLCH)

def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_oklch(h):
    h = h.lstrip("#")
    r, g, b = (_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    bb = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def _oklch_rgb(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)


def oklch_to_hex(L, C, H):
    L = min(max(L, 0), 1)
    for _ in range(40):  # réduit la chroma jusqu'à rentrer dans sRGB
        rgb = _oklch_rgb(L, C, H)
        if all(-1e-4 <= v <= 1 + 1e-4 for v in rgb):
            break
        C *= 0.95
    return "#" + "".join(f"{round(_gam(min(max(v, 0), 1)) * 255):02X}" for v in rgb)


def mix(h1, h2, t):
    a = [int(h1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(h2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def load_palette():
    with open(os.path.join(HERE, "palette.json"), encoding="utf-8") as fh:
        pal = json.load(fh)
    tokens = dict(pal["tokens"])
    if os.path.exists(TOKENS_JSON):
        try:
            with open(TOKENS_JSON, encoding="utf-8") as fh:
                tj = json.load(fh)
            col = tj.get("color", tj)

            def val(group, key):
                v = col.get(group, {}).get(key)
                if isinstance(v, dict):
                    v = v.get("$value", v.get("value"))
                return v.upper() if isinstance(v, str) and v.startswith("#") and len(v) == 7 else None
            for key, sources in TOKEN_MAP.items():
                for group, k in sources:
                    if val(group, k):
                        tokens[key] = val(group, k)
                        break
        except (OSError, ValueError) as exc:
            print(f"tokens.json ignoré : {exc}", file=sys.stderr)
    apps = {}
    for name, spec in pal["apps"].items():
        base = spec["base"]
        base_hex = tokens[base["token"]] if "token" in base else oklch_to_hex(*base["oklch"])
        L, C, H = hex_to_oklch(base_hex)
        top = oklch_to_hex(L + 0.075, C * 0.92, H - 4)      # lumière venant du haut
        bottom = oklch_to_hex(L - 0.035, C * 1.04, H + 2)
        glyph = "#FFFFFF" if spec["glyph"] == "white" else tokens["graphite"]
        apps[name] = dict(label=spec["label"], base=base_hex, top=top, bottom=bottom, glyph=glyph,
                          secondary=mix(glyph, base_hex, 0.42), accent=tokens["accent"],
                          dark_base=L < 0.3, L=L)
    return tokens, apps


# ---------------------------------------------------------------- géométrie

def squircle_d(x0, y0, x1, y1, extent=0.27, handle=0.66):
    """Carré à coins continus (« squircle ») : côtés droits + une cubique par coin.

    extent : longueur du coin (fraction du côté) ; handle : longueur des poignées (fraction
    de extent). 0.5523 donnerait un arc de cercle ; 0.66 étale la courbure (pas d'effet « os »).
    """
    k = extent * min(x1 - x0, y1 - y0)
    h = handle * k
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    pts = [
        f"M{f(x0 + k)} {f(y0)}H{f(x1 - k)}",
        f"C{f(x1 - k + h)} {f(y0)} {f(x1)} {f(y0 + k - h)} {f(x1)} {f(y0 + k)}V{f(y1 - k)}",
        f"C{f(x1)} {f(y1 - k + h)} {f(x1 - k + h)} {f(y1)} {f(x1 - k)} {f(y1)}H{f(x0 + k)}",
        f"C{f(x0 + k - h)} {f(y1)} {f(x0)} {f(y1 - k + h)} {f(x0)} {f(y1 - k)}V{f(y0 + k)}",
        f"C{f(x0)} {f(y0 + k - h)} {f(x0 + k - h)} {f(y0)} {f(x0 + k)} {f(y0)}Z",
    ]
    return "".join(pts)


def path_d(path):
    """QPainterPath -> attribut d SVG (absolu, 1 décimale)."""
    out, i, n = [], 0, path.elementCount()
    start = None
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    while i < n:
        e = path.elementAt(i)
        if e.type == QPainterPath.ElementType.MoveToElement:
            if start is not None:
                out.append("Z")
            start = (e.x, e.y)
            out.append(f"M{f(e.x)} {f(e.y)}")
            i += 1
        elif e.type == QPainterPath.ElementType.LineToElement:
            if not (start and abs(e.x - start[0]) < 1e-3 and abs(e.y - start[1]) < 1e-3 and
                    (i + 1 == n or path.elementAt(i + 1).type == QPainterPath.ElementType.MoveToElement)):
                out.append(f"L{f(e.x)} {f(e.y)}")
            i += 1
        else:  # CurveTo + 2 CurveToData
            c1, c2, p = e, path.elementAt(i + 1), path.elementAt(i + 2)
            out.append(f"C{f(c1.x)} {f(c1.y)} {f(c2.x)} {f(c2.y)} {f(p.x)} {f(p.y)}")
            i += 3
    if start is not None:
        out.append("Z")
    return "".join(out)


class G:
    def __init__(self, small, w):
        self.small, self.w = small, w


def build_svg(name, app, grid, small):
    x0, y0, x1, y1 = grid["body"]
    s = grid["glyph_scale"]
    cx, cy = grid["glyph_center"]
    tf = QTransform(s, 0, 0, s, cx, cy)
    parts = glyphs.GLYPHS[name](G(small, grid["w"]))
    col = {"primary": app["glyph"], "secondary": app["secondary"], "accent": app["accent"]}
    if app["base"].upper() == app["accent"].upper():
        col["accent"] = app["glyph"]
    body = squircle_d(x0, y0, x1, y1)
    L = []
    L.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">')
    L.append(f'<title>{app["label"]}</title>')
    L.append("<defs>")
    L.append(f'<linearGradient id="bg" x1="0" y1="{y0}" x2="0" y2="{y1}" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="{app["top"]}"/><stop offset="1" stop-color="{app["bottom"]}"/>'
             "</linearGradient>")
    L.append(f'<linearGradient id="rim" x1="0" y1="{y0}" x2="0" y2="{y1}" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="{0.32 if app["dark_base"] else 0.22}"/>'
             f'<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="{0.08 if app["dark_base"] else 0.0}"/>'
             f'<stop offset="1" stop-color="#FFFFFF" stop-opacity="{0.10 if app["dark_base"] else 0.0}"/>'
             "</linearGradient>")
    L.append("</defs>")
    if grid["shadow"]:
        # ombre portée sans filtre : trois silhouettes décalées, opacités faibles
        for dy, grow, op in ((4, 0, 0.08), (10, 3, 0.055), (18, 8, 0.035), (27, 14, 0.02)):
            L.append(f'<path fill="#000000" fill-opacity="{op}" d="{squircle_d(x0 - grow, y0 - grow + dy, x1 + grow, y1 + grow + dy)}"/>')
    L.append(f'<path fill="url(#bg)" d="{body}"/>')
    rim_w = 6 if not small else 32
    L.append(f'<path fill="url(#rim)" fill-rule="evenodd" d="{body}{squircle_d(x0 + rim_w, y0 + rim_w, x1 - rim_w, y1 - rim_w)}"/>')
    if grid["shadow"]:
        allg = QPainterPath()
        for p, _ in parts:
            allg = allg.united(p)
        sh = tf.map(allg.simplified()).translated(0, 10)
        L.append(f'<path fill="#000000" fill-opacity="0.14" fill-rule="evenodd" d="{path_d(sh)}"/>')
    for p, tone in parts:
        rule = ' fill-rule="evenodd"' if p.fillRule() == Qt.OddEvenFill else ""
        L.append(f'<path fill="{col[tone]}"{rule} d="{path_d(tf.map(p))}"/>')
    L.append("</svg>")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- rendu

def render(svg_path, size):
    if os.environ.get("SUNFLOWER_ICONS_RENDERER") == "rsvg" and shutil.which("rsvg-convert"):
        data = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), svg_path],
                              check=True, capture_output=True).stdout
        img = QImage()
        img.loadFromData(data, "PNG")
        return img
    r = QSvgRenderer(svg_path)
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    r.render(p, QRectF(0, 0, size, size))
    p.end()
    return img


def cmd_svg(apps):
    os.makedirs(os.path.join(HERE, "src", "small"), exist_ok=True)
    for name, app in apps.items():
        for grid, small, sub in ((MAIN, False, "src"), (SMALL, True, os.path.join("src", "small"))):
            with open(os.path.join(HERE, sub, f"{name}.svg"), "w", encoding="utf-8") as fh:
                fh.write(build_svg(name, app, grid, small))
    print(f"SVG : {len(apps)} x 2 dans src/ et src/small/")


def cmd_png(apps):
    for size in SIZES:
        d = os.path.join(HERE, "hicolor", f"{size}x{size}", "apps")
        os.makedirs(d, exist_ok=True)
        for name in apps:
            sub = os.path.join("src", "small") if size in SMALL_SIZES else "src"
            render(os.path.join(HERE, sub, f"{name}.svg"), size).save(os.path.join(d, f"{name}.png"))
    sc = os.path.join(HERE, "hicolor", "scalable", "apps")
    os.makedirs(sc, exist_ok=True)
    for name in apps:
        shutil.copyfile(os.path.join(HERE, "src", f"{name}.svg"), os.path.join(sc, f"{name}.svg"))
    print(f"PNG : {len(apps)} x {len(SIZES)} tailles dans hicolor/")


def cmd_overview(apps, tokens):
    names = list(apps)
    cols = 6
    rows = math.ceil(len(names) / cols)
    cell = 176
    pad = 28
    panel_w = cols * cell + 2 * pad
    big_h = rows * (cell + 24)
    small_h = rows * 64 + 40
    zoom_h = 96
    panel_h = big_h + small_h + zoom_h + 3 * pad
    W, H = panel_w * 2, panel_h
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    font = QFont()
    font.setPixelSize(12)
    p.setFont(font)
    hic = lambda n, s: QImage(os.path.join(HERE, "hicolor", f"{s}x{s}", "apps", f"{n}.png"))  # noqa: E731
    for k, (bg, fg) in enumerate(((tokens["light"], "#3A3D44"), (tokens["graphite"], "#C9CBD1"))):
        ox = k * panel_w
        p.fillRect(ox, 0, panel_w, H, QColor(bg))
        p.setPen(QColor(fg))
        for i, n in enumerate(names):
            r, c = divmod(i, cols)
            x = ox + pad + c * cell + (cell - 128) // 2
            y = pad + r * (cell + 24)
            p.drawImage(x, y, hic(n, 128))
            p.drawText(QRectF(ox + pad + c * cell, y + 132, cell, 20), Qt.AlignHCenter,
                       n.replace("sunflower-", ""))
        y0 = pad * 2 + big_h
        for i, n in enumerate(names):
            r, c = divmod(i, cols)
            x = ox + pad + c * cell + (cell - 80) // 2
            y = y0 + r * 64
            p.drawImage(x, y, hic(n, 32))
            p.drawImage(x + 44, y + 8, hic(n, 16))
            p.drawImage(x + 64, y + 4, hic(n, 24))
        # 16 px agrandis x4 (pixels nets) pour juger la netteté
        y1 = y0 + small_h
        for i, n in enumerate(names):
            im = hic(n, 16).scaled(48, 48, Qt.IgnoreAspectRatio, Qt.FastTransformation)
            p.drawImage(ox + pad + i * 56, y1 + 16, im)
    p.end()
    out = os.path.join(HERE, "overview.png")
    img.save(out)
    print(f"Planche : {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--svg", action="store_true")
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--overview", action="store_true")
    a = ap.parse_args()
    everything = not (a.svg or a.png or a.overview)
    _app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841
    tokens, apps = load_palette()
    if everything or a.svg:
        cmd_svg(apps)
    if everything or a.png:
        cmd_png(apps)
    if everything or a.overview:
        cmd_overview(apps, tokens)


if __name__ == "__main__":
    main()
