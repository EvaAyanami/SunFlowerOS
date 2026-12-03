#!/usr/bin/env python3
"""Génère le kit de logo Sunflower OS (direction A « Couronne de Fibonacci »).

Usage : QT_QPA_PLATFORM=offscreen python build_logo.py   (PySide6 requis)
Les primitives géométriques et le mot-symbole viennent de concepts/build_concepts.py.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "concepts"))
from build_concepts import (XH, T, circle_d, f, path_to_d, seeds,  # noqa: E402
                            tilted_capsule, wordmark)

GOLD = "#F5B700"
SEED = "#2E2110"
SEED_ON_DARK = "#5C4018"  # cœur éclairci pour les fonds sombres (silhouette du disque lisible)
GRAPHITE = "#16181D"
LIGHT = "#F3F1EC"
C = 128.0


# ------------------------------------------------------------------ symbole
def rays(n, w, r0, ln, tilt, cx=C, cy=C, k=1.0):
    return "".join(tilted_capsule(cx, cy, 360 * i / n - 90, tilt, r0 * k, ln * k, w * k) for i in range(n))


# Géométrie de référence (grille 256) — voir BRAND_GUIDE.md §2
FULL = dict(n=21, w=16, r0=68, ln=54, tilt=12, R=56)
SMALL = dict(n=13, w=22, r0=74, ln=50, tilt=12, R=58, eye=22)
START = dict(n=12, w=26, r0=78, ln=46, tilt=12, R=62, eye=26)  # lanceur 22–32 px


def seed_list(cx=C, cy=C, k=1.0, grow=0.0):
    R = FULL["R"] * k
    return [(x, y, (r + grow) * k) for x, y, r in seeds(cx, cy, R - 12 * k, 21, 4.2, 7.4)]


def symbol_colour(cx=C, cy=C, k=1.0, small=False, spec=None, heart=SEED):
    """Rayons or, cœur graine ; graines or posées sur le cœur (lisible sur tout fond)."""
    g = spec or (SMALL if small else FULL)
    out = [f'<path fill="{GOLD}" d="{rays(g["n"], g["w"], g["r0"], g["ln"], g["tilt"], cx, cy, k)}"/>',
           f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(g["R"]*k)}" fill="{heart}"/>']
    if "eye" in g:  # coupe petite taille : un « œil » or remplace les graines
        out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(g["eye"]*k)}" fill="{GOLD}"/>')
    else:
        dots = "".join(circle_d(x, y, r) for x, y, r in seed_list(cx, cy, k))
        out.append(f'<path fill="{GOLD}" d="{dots}"/>')
    return "\n".join(out)


def symbol_mono(color, cx=C, cy=C, k=1.0, small=False, reversed_=False, spec=None):
    """Une couleur, graines évidées (vrais trous). Version inversée affinée (irradiation)."""
    g = dict(spec or (SMALL if small else FULL))
    thin = 1.0 if reversed_ else 0.0
    d = rays(g["n"], g["w"] - thin * (1.5 if not small else 2), g["r0"], g["ln"], g["tilt"], cx, cy, k)
    disc = circle_d(cx, cy, (g["R"] - thin) * k)
    if "eye" in g:  # anneau : le cœur est évidé autour de l'œil
        holes = circle_d(cx, cy, (g["eye"] + 12 + thin) * k, ccw=True) + circle_d(cx, cy, (g["eye"] - thin) * k)
    else:
        holes = "".join(circle_d(x, y, r, ccw=True) for x, y, r in seed_list(cx, cy, k, grow=0.5 * thin))
    return f'<path fill="{color}" d="{d}{disc}{holes}"/>'


# ------------------------------------------------------------------ fichiers
def doc(w, h, body, title, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(w)} {f(h)}" width="{f(w)}" '
            f'height="{f(h)}" role="img" aria-labelledby="t"{extra}>\n<title id="t">{title}</title>\n'
            f'{body}\n</svg>\n')


def word(color, x0, base, k):
    p, ww = wordmark()
    return f'<path fill="{color}" d="{path_to_d(p, x0, base, k)}"/>', ww * k


def horizontal(text_color, small=False, title="Sunflower OS"):
    heart = SEED_ON_DARK if text_color == LIGHT else SEED
    """Lockup horizontal : symbole 216 sur hauteur 256, hauteur d'x = 0,9 × 100."""
    k = 0.9
    pad, sym, gap = 20, 216, 44
    s = sym / 256
    x0 = pad + sym + gap
    base = 128 + XH * k / 2
    _, ww = wordmark()
    W = math.ceil(x0 + ww * k + pad + T * k / 2)
    body = [f'<g id="symbol">{symbol_colour(pad + sym/2, 128, s, small=small, heart=heart)}</g>',
            f'<g id="wordmark">{word(text_color, x0, base, k)[0]}</g>']
    return doc(W, 256, "\n".join(body), title)


def stacked(text_color, title, sym_colour=True):
    sym = 300
    k = 0.8
    _, ww = wordmark()
    W = math.ceil(ww * k + 80)
    cx = W / 2
    s = sym / 256
    top = 30
    base = top + sym + 52 + XH * k + 6
    H = math.ceil(base + 40)
    heart = SEED_ON_DARK if text_color == LIGHT else SEED
    symb = symbol_colour(cx, top + sym / 2, s, heart=heart) if sym_colour else symbol_mono(text_color, cx, top + sym / 2, s)
    body = [f'<g id="symbol">{symb}</g>',
            f'<g id="wordmark">{word(text_color, cx - ww * k / 2, base, k)[0]}</g>']
    return doc(W, H, "\n".join(body), title)


def squircle(x0, y0, size, r):
    """Carré à coins continus (type « squircle ») : 4 cubiques de coin, tangentes allongées."""
    p = 1.6 * r          # longueur absorbée par le coin (lissage ~60 %)
    c = 0.20 * p         # poignées proches du coin : courbure progressive
    x1, y1 = x0 + size, y0 + size
    return (f"M{f(x0+p)} {f(y0)}L{f(x1-p)} {f(y0)}C{f(x1-c)} {f(y0)} {f(x1)} {f(y0+c)} {f(x1)} {f(y0+p)}"
            f"L{f(x1)} {f(y1-p)}C{f(x1)} {f(y1-c)} {f(x1-c)} {f(y1)} {f(x1-p)} {f(y1)}"
            f"L{f(x0+p)} {f(y1)}C{f(x0+c)} {f(y1)} {f(x0)} {f(y1-c)} {f(x0)} {f(y1-p)}"
            f"L{f(x0)} {f(y0+p)}C{f(x0)} {f(y0+c)} {f(x0+c)} {f(y0)} {f(x0+p)} {f(y0)}Z")


def app_icon_template():
    sq = squircle(16, 16, 224, 0.2237 * 224)
    return doc(256, 256, f'''<defs>
<linearGradient id="tile" x1="128" y1="16" x2="128" y2="240" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFD34D"/><stop offset="1" stop-color="#D98E00"/></linearGradient>
<linearGradient id="sheen" x1="128" y1="16" x2="128" y2="128" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFFFFF" stop-opacity=".35"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<!-- Gabarit d'icône Sunflower : squircle (rayon 22,37 %, coins continus) de 224 px sur 256, marge 16.
     Remplacer le dégradé #tile par une variante (or, graphite #16181D -> #2F343E, indigo #4F5BD5 -> #3A49C4).
     Pictogramme : blanc #FFFFFF (ou graphite sur or), contenu dans le cercle-repère r=72,
     épaisseur de trait 14–16 px. Les repères (#keylines) sont masqués : display="none". -->
<g id="base">
<path d="{sq}" fill="url(#tile)"/>
<path d="{sq}" fill="url(#sheen)"/>
<path d="{sq}" fill="none" stroke="#000000" stroke-opacity=".08" stroke-width="1"/>
</g>
<g id="keylines" display="none" fill="none" stroke="#FF00FF" stroke-width=".75">
<circle cx="128" cy="128" r="72"/><circle cx="128" cy="128" r="96"/>
<rect x="56" y="56" width="144" height="144" rx="8"/><rect x="72" y="40" width="112" height="176" rx="8"/>
<rect x="40" y="72" width="176" height="112" rx="8"/>
</g>
<g id="glyph"><!-- pictogramme de l'application --></g>''', "Sunflower OS — gabarit d'icône d'application")


def main():
    w = lambda name, txt: (HERE / name).write_text(txt)  # noqa: E731
    t = "Sunflower OS"
    w("logo-symbol.svg", doc(256, 256, symbol_colour(), t))
    w("logo-symbol-on-dark.svg", doc(256, 256, symbol_colour(heart=SEED_ON_DARK), t + " — fond sombre"))
    w("logo-symbol-small-on-dark.svg", doc(256, 256, symbol_colour(small=True, heart=SEED_ON_DARK),
                                           t + " — petites tailles, fond sombre"))
    w("logo-symbol-small.svg", doc(256, 256, symbol_colour(small=True), t + " — petites tailles"))
    w("logo-symbol-mono-dark.svg", doc(256, 256, symbol_mono(GRAPHITE), t + " — monochrome sombre"))
    w("logo-symbol-mono-light.svg", doc(256, 256, symbol_mono("#FFFFFF", reversed_=True), t + " — monochrome clair"))
    w("logo-horizontal-light.svg", horizontal(GRAPHITE, title=t))
    w("logo-lockup.svg", horizontal(GRAPHITE, title=t))
    w("logo-horizontal-dark.svg", horizontal(LIGHT, title=t + " — fond sombre"))
    w("logo-compact.svg", horizontal(GRAPHITE, small=True, title=t + " — compact (petites tailles)"))
    w("logo-compact-dark.svg", horizontal(LIGHT, small=True, title=t + " — compact, fond sombre"))
    w("logo-symbol-small-mono-dark.svg", doc(256, 256, symbol_mono(GRAPHITE, small=True), t + " — petites tailles, monochrome"))
    w("logo-stacked.svg", stacked(GRAPHITE, t + " — empilé"))
    w("boot-logo.svg", stacked(LIGHT, t + " — démarrage (fond sombre)"))
    w("login-logo.svg", horizontal(LIGHT, title=t + " — connexion (fond sombre)"))
    w("installer-logo.svg", doc(256, 256, f'<g transform="translate(16 16) scale(.875)">{symbol_colour()}</g>',
                                t + " — installateur"))
    # favicon : coupe petite taille, recadrée serrée
    w("favicon.svg", doc(256, 256, f'<g transform="translate(-6 -6) scale(1.047)">{symbol_colour(small=True)}</g>',
                         t))
    w("logo-start-here.svg", doc(256, 256, symbol_colour(spec=START), t + " — lanceur"))
    w("logo-start-here-symbolic.svg", doc(256, 256,
      '<style>.ColorScheme-Text{color:#16181D}</style>\n<g class="ColorScheme-Text" fill="currentColor">'
      + symbol_mono("currentColor", spec=START).replace('fill="currentColor" ', '') + '</g>',
      t + " — lanceur symbolique"))
    w("app-icon-template.svg", app_icon_template())
    print("ok")


if __name__ == "__main__":
    main()
