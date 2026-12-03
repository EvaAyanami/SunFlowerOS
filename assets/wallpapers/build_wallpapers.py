#!/usr/bin/env python3
"""Génère les fonds d'écran SVG de Sunflower OS (palette de ../branding/tokens.json).

Usage : python3 build_wallpapers.py   (pur Python, sans dépendance)
Le rendu PNG est fait par ../branding/export_png.py.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
W, H = 3840, 2160
GA = math.pi * (3 - math.sqrt(5))


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def phyllotaxis(cx, cy, n, spacing, rmin, rmax, color, op_in, op_out, skip=0):
    """Champ de graines : rayon et opacité varient du centre vers l'extérieur."""
    out = []
    for k in range(skip + 1, n + 1):
        r = spacing * math.sqrt(k)
        t = k * GA
        x, y = cx + r * math.cos(t), cy + r * math.sin(t)
        if x < -rmax or x > W + rmax or y < -rmax or y > H + rmax:
            continue
        u = k / n
        rad = rmin + (rmax - rmin) * u
        op = op_in + (op_out - op_in) * u
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad)}" fill="{color}" fill-opacity="{op:.3f}"/>')
    return "".join(out)


def doc(title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
            f'<title>{title}</title>\n{body}\n</svg>\n')


def aube():
    """Clair : crème chaude, halo doré, tête de tournesol abstraite en bas à droite."""
    cx, cy = 2950, 1650
    return doc("Sunflower OS — Aube (clair)", f'''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FBFAF6"/><stop offset=".55" stop-color="#F7F1E2"/><stop offset="1" stop-color="#F6E3B0"/></linearGradient>
<radialGradient id="halo" cx="{cx}" cy="{cy}" r="1900" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFC21A" stop-opacity=".55"/><stop offset=".35" stop-color="#FFD34D" stop-opacity=".28"/>
<stop offset="1" stop-color="#FFD34D" stop-opacity="0"/></radialGradient>
<radialGradient id="cool" cx="300" cy="150" r="1500" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#C9CDF5" stop-opacity=".45"/><stop offset="1" stop-color="#C9CDF5" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#cool)"/>
<rect width="{W}" height="{H}" fill="url(#halo)"/>
<g>{phyllotaxis(cx, cy, 1400, 46, 6, 28, "#F5B700", .60, 0)}</g>
<g>{phyllotaxis(cx, cy, 260, 46, 3, 9, "#FFFFFF", .55, .25)}</g>''')


def minuit():
    """Sombre : minuit graphite, braise dorée en bas à gauche, graines qui s'estompent."""
    cx, cy = 820, 1880
    return doc("Sunflower OS — Minuit (sombre)", f'''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#0B0E13"/><stop offset=".6" stop-color="#11151D"/><stop offset="1" stop-color="#191C2C"/></linearGradient>
<radialGradient id="ember" cx="{cx}" cy="{cy}" r="2100" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FF9F1A" stop-opacity=".38"/><stop offset=".3" stop-color="#E0761A" stop-opacity=".12"/>
<stop offset="1" stop-color="#E0761A" stop-opacity="0"/></radialGradient>
<radialGradient id="indigo" cx="3500" cy="200" r="1800" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#4F5BD5" stop-opacity=".30"/><stop offset="1" stop-color="#4F5BD5" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#indigo)"/>
<rect width="{W}" height="{H}" fill="url(#ember)"/>
<g>{phyllotaxis(cx, cy, 1600, 48, 5, 24, "#FFC933", .80, 0)}</g>''')


def crepuscule():
    """Sombre alternatif : indigo profond, orbites concentriques et soleil couchant doré."""
    cx, cy = W / 2, H + 380
    rings = []
    for i, r in enumerate([700, 960, 1260, 1600, 1980, 2400]):
        op = 0.20 - i * 0.025
        rings.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{r}" fill="none" stroke="#FFD34D" '
                     f'stroke-opacity="{op:.3f}" stroke-width="{14 - i*1.5:.1f}" stroke-linecap="round" '
                     f'stroke-dasharray="{f(2*math.pi*r/(3+i*2)*0.86)} {f(2*math.pi*r/(3+i*2)*0.14)}" '
                     f'transform="rotate({(i*137.5)%360:.1f} {f(cx)} {f(cy)})"/>')
    return doc("Sunflower OS — Crépuscule (sombre)", f'''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#0E1116"/><stop offset=".55" stop-color="#1C1F3A"/><stop offset="1" stop-color="#3A2E4A"/></linearGradient>
<radialGradient id="sun" cx="{f(cx)}" cy="{f(cy)}" r="1500" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFD34D" stop-opacity=".95"/><stop offset=".33" stop-color="#F5B700" stop-opacity=".55"/>
<stop offset=".6" stop-color="#D98E00" stop-opacity=".18"/><stop offset="1" stop-color="#D98E00" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#sun)"/>
<g>{"".join(rings)}</g>
<circle cx="{f(cx)}" cy="{f(cy)}" r="520" fill="#FFC933" fill-opacity=".9"/>''')


def main():
    for name, fn in (("sunflower-aube-light", aube), ("sunflower-minuit-dark", minuit),
                     ("sunflower-crepuscule-dark", crepuscule)):
        (OUT / f"{name}.svg").write_text(fn())
        print("wrote", name + ".svg")


if __name__ == "__main__":
    main()
