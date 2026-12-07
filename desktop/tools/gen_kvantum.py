#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Génère le thème Kvantum « Sunflower » (contrôles des applications Qt/KDE) depuis tokens.json.

Sorties : desktop/kvantum/Sunflower/Sunflower{,Dark}.{svg,kvconfig}. Le style Qt « kvantum »
prend la variante claire, « kvantum-dark » la variante <Thème>Dark du même dossier.
Noms d'éléments et de clés : Kvantum (doc/Theme-Config, style/themeconfig/default.{svg,kvconfig}) :
« <élément>-<état> » = intérieur, « <élément>-<état>-{top,topleft…} » = bords étirés à frame.*.

Usage : python3 desktop/tools/gen_kvantum.py [--check]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
C = json.loads((REPO / "assets/branding/tokens.json").read_text(encoding="utf-8"))["color"]
OUT = REPO / "desktop/kvantum/Sunflower"


def mix(a: str, b: str, t: float) -> str:
    x, y = (tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (a, b))
    return "#%02X%02X%02X" % tuple(round(p + (q - p) * t) for p, q in zip(x, y))


class Sheet:
    """Feuille SVG : chaque élément est posé dans sa propre case."""

    def __init__(self) -> None:
        self.x = self.y = 0
        self.items: list[str] = []

    def cell(self, body: str) -> None:
        self.items.append(f'<g transform="translate({self.x},{self.y})">{body}</g>')
        self.x += 60
        if self.x >= 1200:
            self.x, self.y = 0, self.y + 60

    def frame(self, name: str, r: int, fill: str, ring: str | None = None, ring_w: int = 1) -> None:
        """Rectangle arrondi à 9 morceaux (coins de rayon r, centre de 8) avec liseré interne."""
        n, w = 8, 2 * r + 8
        ring = ring or fill
        out = [f'<rect id="{name}" x="{r}" y="{r}" width="{n}" height="{n}" fill="{fill}"/>']
        for side, (x, y, sw, sh) in {"top": (r, 0, n, r), "bottom": (r, r + n, n, r),
                                     "left": (0, r, r, n), "right": (r + n, r, r, n)}.items():
            lx = {"right": w - ring_w}.get(side, x)
            ly = {"bottom": w - ring_w}.get(side, y)
            lw, lh = (n, ring_w) if side in ("top", "bottom") else (ring_w, n)
            out.append(f'<g id="{name}-{side}"><rect x="{x}" y="{y}" width="{sw}" height="{sh}" fill="{fill}"/>'
                       f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="{ring}"/></g>')
        q = r - ring_w
        for side, (sx, sy) in {"topleft": (-1, -1), "topright": (1, -1),
                               "bottomleft": (-1, 1), "bottomright": (1, 1)}.items():
            cx, cy = (r if sx < 0 else r + n), (r if sy < 0 else r + n)
            sweep = 1 if sx * sy > 0 else 0

            def quad(rad: int) -> str:
                return f"M{cx},{cy} H{cx + sx * rad} A{rad},{rad} 0 0 {sweep} {cx},{cy + sy * rad} Z"
            if fill == "none":           # anneau seul : pas de quartier plein sous le liseré
                out.append(f'<path id="{name}-{side}" fill="{ring}" d="M{cx + sx * r},{cy} A{r},{r} 0 0 {sweep} {cx},{cy + sy * r} '
                           f'V{cy + sy * q} A{q},{q} 0 0 {1 - sweep} {cx + sx * q},{cy} Z"/>')
                continue
            out.append(f'<g id="{name}-{side}"><path d="{quad(r)}" fill="{ring}"/><path d="{quad(q)}" fill="{fill}"/></g>')
        self.cell("".join(out))

    def shape(self, name: str, body: str) -> None:
        self.cell(f'<g id="{name}"><rect width="16" height="16" fill="#000" fill-opacity="0"/>{body}</g>')

    def svg(self) -> str:
        return ('<?xml version="1.0" encoding="UTF-8"?>\n<!-- FICHIER GÉNÉRÉ par desktop/tools/gen_kvantum.py -->\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{self.y + 60}">\n'
                + "\n".join(self.items) + "\n</svg>\n")


def palette(dark: bool) -> dict[str, str]:
    t = C["dark" if dark else "light"]
    white = "#FFFFFF"
    p = dict(t)
    p["button"] = mix(t["surface_alt"], white, 0.06) if dark else white
    p["button_hover"] = mix(p["button"], t["text"], 0.07)
    p["button_press"] = mix(p["button"], t["text"], 0.15)
    p["line"] = t["border"]
    p["bar"] = t["surface_alt"] if dark else "#F2F0E9"      # = barre de titre (gen_themes.py)
    p["soft"] = 0.60 if dark else 0.30
    p["hover"] = mix(t["surface"], t["text"], 0.08)
    p["track"] = mix(t["bg"], t["text"], 0.16)
    p["thumb"] = mix(t["bg"], t["text"], 0.34)
    p["menu"] = mix(t["surface"], white, 0.03) if dark else white
    return p


def build_svg(p: dict[str, str]) -> str:
    s = Sheet()
    gold, ink = p["accent"], p["accent_fg"]
    gold_h, gold_p = mix(gold, "#FFFFFF", 0.14), mix(gold, "#000000", 0.12)
    for el, r in (("button", 8), ("tbutton", 8), ("combo", 8), ("spin", 8)):
        s.frame(f"{el}-normal", r, p["button"], p["line"])
        s.frame(f"{el}-focused", r, p["button_hover"], p["line"])
        s.frame(f"{el}-pressed", r, p["button_press"], p["line"])
        s.frame(f"{el}-toggled", r, gold, gold)
    s.frame("lineedit-normal", 8, p["surface"], p["line"])
    s.frame("lineedit-focused", 8, p["surface"], p["accent"], 2)
    s.frame("common-normal", 8, p["surface"], p["line"])
    s.frame("group-normal", 10, p["surface"], p["surface"])
    s.frame("tabframe-normal", 8, p["surface"], p["line"])
    s.frame("menu-normal", 10, p["menu"], p["line"])
    s.frame("tooltip-normal", 8, p["menu"], p["line"])
    s.frame("focus", 8, "none", p["accent"])
    for el in ("menuitem", "menubaritem"):
        s.frame(f"{el}-focused", 6, gold)
        s.frame(f"{el}-pressed", 6, gold)
        s.frame(f"{el}-toggled", 6, gold)
    s.frame("itemview-focused", 7, p["hover"])
    s.frame("itemview-pressed", 7, gold_p)
    # Liste sans le focus : Fichiers y écrit en couleur normale, les Réglages en couleur de
    # sélection. En sombre, ce bronze reste lisible avec les deux (contraste ≈ 4:1).
    s.frame("itemview-toggled", 7, mix(p["bg"], gold, p["soft"]))
    s.frame("tab-normal", 8, p["bg"])
    s.frame("tab-focused", 8, p["hover"])
    s.frame("tab-toggled", 8, p["button_press"])
    s.frame("progress-normal", 3, p["track"])
    for st, col in (("normal", gold), ("focused", gold), ("toggled", gold), ("disabled", p["thumb"])):
        s.frame(f"progress-pattern-{st}", 3, col)
    s.frame("slider-normal", 2, p["track"])
    s.frame("slider-toggled", 2, gold)
    for st, col in (("normal", p["thumb"]), ("focused", mix(p["thumb"], p["text"], 0.3)), ("pressed", gold)):
        s.frame(f"scrollbarslider-{st}", 4, col)
    for st in ("normal", "focused"):
        s.shape(f"titlebar-{st}", f'<rect width="16" height="16" fill="{p["surface_alt"]}"/>')
        s.shape(f"dock-{st}", f'<rect width="16" height="16" fill="{p["bg"]}"/>')
        s.shape(f"header-{st}", f'<rect width="16" height="16" fill="{p["surface"] if st == "normal" else p["hover"]}"/>')
        s.shape(f"splitter-{st}", f'<rect width="16" height="16" fill="{p["bg"]}"/>')
    for st in ("pressed", "toggled"):
        s.shape(f"header-{st}", f'<rect width="16" height="16" fill="{p["hover"]}"/>')
    s.shape("header-separator", f'<rect x="7" y="3" width="1" height="10" fill="{p["line"]}"/>')
    s.shape("menuitem-separator", f'<rect y="7" width="16" height="1" fill="{p["line"]}"/>')
    s.shape("toolbar-separator", f'<rect x="7" y="2" width="1" height="12" fill="{p["line"]}"/>')
    s.shape("toolbar-normal", f'<rect width="16" height="16" fill="{p["bar"]}"/>')
    s.shape("toolbar-normal-inactive", f'<rect width="16" height="16" fill="{p["bg"]}"/>')

    # Curseur : graine (disque clair cerclé) ; or quand on le tient.
    for st, col in (("normal", "#FFFFFF"), ("focused", "#FFFFFF"), ("pressed", gold), ("disabled", p["thumb"])):
        s.shape(f"slidercursor-{st}", f'<circle cx="8" cy="8" r="7.5" fill="#000" fill-opacity="0.22"/>'
                                      f'<circle cx="8" cy="7.7" r="6.8" fill="{col}"/>')

    def box(name: str, round_: bool, on: bool, hover: bool, mark: str = "") -> None:
        fill = (gold_h if hover else gold) if on else (p["hover"] if hover else p["surface"])
        edge = fill if on else p["thumb"]
        shape = (lambda i, f: f'<circle cx="8" cy="8" r="{7.5 - i}" fill="{f}"/>') if round_ else \
                (lambda i, f: f'<rect x="{0.5 + i}" y="{0.5 + i}" width="{15 - 2 * i}" height="{15 - 2 * i}" rx="{5 - i}" fill="{f}"/>')
        s.shape(name, shape(0, edge) + shape(1, fill) + mark)
    tick = f'<path d="M4.6,8.3 L7,10.7 L11.5,5.6" fill="none" stroke="{ink}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
    dash = f'<rect x="4.5" y="7" width="7" height="2" rx="1" fill="{ink}"/>'
    dot = f'<circle cx="8" cy="8" r="2.8" fill="{ink}"/>'
    for st in ("normal", "focused"):
        h = st == "focused"
        box(f"checkbox-{st}", False, False, h)
        box(f"checkbox-checked-{st}", False, True, h, tick)
        box(f"checkbox-tristate-{st}", False, True, h, dash)
        box(f"radio-{st}", True, False, h)
        box(f"radio-checked-{st}", True, True, h, dot)
    # Menus : mêmes coches.
    for st in ("normal", "focused", "pressed", "toggled"):
        box(f"menuitem-checkbox-{st}", False, False, False)
        box(f"menuitem-checkbox-checked-{st}", False, True, False, tick)
        box(f"menuitem-radio-{st}", True, False, False)
        box(f"menuitem-radio-checked-{st}", True, True, False, dot)

    arrows = {"down": "M4,6 L8,10 L12,6", "up": "M4,10 L8,6 L12,10", "left": "M10,4 L6,8 L10,12",
              "right": "M6,4 L10,8 L6,12", "plus": "M8,3.5 V12.5 M3.5,8 H12.5", "minus": "M3.5,8 H12.5"}
    for st, col in (("normal", p["text_muted"]), ("focused", p["text"]), ("pressed", p["text"]),
                    ("toggled", ink), ("disabled", p["thumb"])):
        for d, path in arrows.items():
            s.shape(f"arrow-{d}-{st}", f'<path d="{path}" fill="none" stroke="{col}" stroke-width="1.7" '
                                       'stroke-linecap="round" stroke-linejoin="round"/>')
        s.shape(f"tab-close-{st}", f'<path d="M4.5,4.5 L11.5,11.5 M11.5,4.5 L4.5,11.5" fill="none" stroke="{col}" '
                                   'stroke-width="1.6" stroke-linecap="round"/>')
    for d, path in arrows.items():       # flèche d'un sous-menu sélectionné
        if d in ("left", "right", "down", "up"):
            for st in ("focused", "pressed"):
                s.shape(f"menuitem-arrow-{d}-{st}", f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="1.7" '
                                                    'stroke-linecap="round" stroke-linejoin="round"/>')
    return s.svg()


def build_conf(p: dict[str, str], dark: bool) -> str:
    def fr(n: int) -> str:
        return f"frame.top={n}\nframe.bottom={n}\nframe.left={n}\nframe.right={n}"

    def tm(v: int, h: int) -> str:
        return f"text.margin.top={v}\ntext.margin.bottom={v}\ntext.margin.left={h}\ntext.margin.right={h}"
    t, ink = p["text"], p["accent_fg"]
    return f"""# FICHIER GÉNÉRÉ par desktop/tools/gen_kvantum.py — ne pas modifier.
[%General]
author=Sunflower OS
comment=Contrôles Sunflower ({"sombre" if dark else "clair"})
respect_DE=true
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=false
joined_inactive_tabs=false
attach_active_tab=false
group_toolbar_buttons=false
composite=true
translucent_windows=false
blurring=false
popup_blurring=false
menu_shadow_depth=0
tooltip_shadow_depth=0
spread_menuitems=false
splitter_width=1
scroll_width=10
scroll_min_extent=40
scroll_arrows=false
transient_scrollbar=true
slider_width=4
slider_handle_width=18
slider_handle_length=18
check_size=16
progressbar_thickness=6
spread_progressbar=true
textless_progressbar=true
toolbutton_style=0
toolbar_icon_size=22
toolbar_item_spacing=4
toolbar_interior_spacing=3
layout_spacing=6
layout_margin=10
submenu_overlap=0
submenu_delay=150
menubar_mouse_tracking=true
combo_as_lineedit=false
combo_menu=true
inline_spin_indicators=true
vertical_spin_indicators=false
animate_states=true
button_contents_shift=false
tree_branch_line=false
dark_titlebar={"true" if dark else "false"}

[GeneralColors]
window.color={p["bg"]}
base.color={p["surface"]}
alt.base.color={mix(p["surface"], p["text"], 0.025)}
button.color={p["button"]}
light.color={mix(p["button"], "#FFFFFF", 0.2)}
mid.light.color={mix(p["button"], "#FFFFFF", 0.1)}
dark.color={mix(p["bg"], "#000000", 0.4)}
mid.color={p["line"]}
highlight.color={p["accent"]}
inactive.highlight.color={p["accent"]}
text.color={t}
window.text.color={t}
button.text.color={t}
disabled.text.color={p["thumb"]}
tooltip.base.color={p["menu"]}
tooltip.text.color={t}
highlight.text.color={ink}
link.color={p["accent_secondary"]}
link.visited.color={p["accent_secondary"]}
progress.indicator.text.color={ink}

[Hacks]
respect_darkness=true
transparent_dolphin_view=false
transparent_ktitle_label=true
transparent_menutitle=true
kcapacitybar_as_progressbar=true
normal_default_pushbutton=true
single_top_toolbar=true
iconless_menu=true
iconless_pushbutton=false
middle_click_scroll=false
tint_on_mouseover=0

[PanelButtonCommand]
frame=true
frame.element=button
{fr(8)}
interior=true
interior.element=button
indicator.size=10
indicator.element=arrow
text.normal.color={t}
text.focus.color={t}
text.press.color={t}
text.toggle.color={ink}
text.shadow=false
text.iconspacing=6
{tm(0, 6)}
min_height=+0.4font
min_width=+0.3font

[PanelButtonTool]
inherits=PanelButtonCommand
frame.element=tbutton
interior.element=tbutton
{tm(0, 0)}

[ToolbarButton]
inherits=PanelButtonTool
frame.element=tbutton
interior.element=tbutton

[Dock]
inherits=PanelButtonCommand
frame=false
interior=false

[DockTitle]
inherits=PanelButtonCommand
frame=false
interior=true
interior.element=dock
text.focus.color={t}
text.bold=true
{tm(4, 6)}

[IndicatorSpinBox]
inherits=PanelButtonCommand
frame.element=spin
interior.element=spin
{fr(4)}
indicator.size=10

[RadioButton]
inherits=PanelButtonCommand
frame=false
interior.element=radio
{tm(2, 4)}

[CheckBox]
inherits=PanelButtonCommand
frame=false
interior.element=checkbox
{tm(2, 4)}

[Focus]
inherits=PanelButtonCommand
interior=false
frame.element=focus
{fr(8)}

[GenericFrame]
inherits=PanelButtonCommand
interior=false
frame.element=common
interior.element=common
{fr(1)}

[LineEdit]
inherits=PanelButtonCommand
frame.element=lineedit
interior.element=lineedit
{tm(0, 2)}

[ComboBox]
inherits=PanelButtonCommand
frame.element=combo
interior.element=combo
indicator.element=arrow

[DropDownButton]
inherits=PanelButtonCommand
indicator.element=arrow-down

[IndicatorArrow]
indicator.element=arrow
indicator.size=10

[ToolboxTab]
inherits=PanelButtonCommand

[Tab]
inherits=PanelButtonCommand
frame.element=tab
interior.element=tab
indicator.element=tab
text.toggle.color={t}
{tm(0, 8)}

[TabFrame]
inherits=PanelButtonCommand
frame=false
interior=false
{fr(0)}

[TabBarFrame]
inherits=GenericFrame
frame=false
interior=false

[TreeExpander]
inherits=PanelButtonCommand
frame=false
interior=false
indicator.size=10

[HeaderSection]
inherits=PanelButtonCommand
frame=false
interior.element=header
text.normal.color={p["text_muted"]}
text.toggle.color={t}
{tm(4, 6)}

[SizeGrip]
indicator.element=none

[Toolbar]
inherits=PanelButtonCommand
indicator.element=toolbar
indicator.size=5
frame=false
interior.element=toolbar
{tm(0, 0)}

[Slider]
inherits=PanelButtonCommand
frame.element=slider
interior.element=slider
{fr(2)}

[SliderCursor]
inherits=PanelButtonCommand
frame=false
interior.element=slidercursor

[Progressbar]
inherits=PanelButtonCommand
frame.element=progress
interior.element=progress
{fr(3)}
{tm(0, 0)}

[ProgressbarContents]
inherits=PanelButtonCommand
frame.element=progress-pattern
interior.element=progress-pattern
{fr(3)}

[ItemView]
inherits=PanelButtonCommand
frame.element=itemview
interior.element=itemview
{fr(7)}
text.press.color={ink}
text.toggle.color={t}
{tm(0, 0)}
min_height=0
min_width=0

[Splitter]
inherits=PanelButtonCommand
frame=false
interior.element=splitter
indicator.size=0

[Scrollbar]
inherits=PanelButtonCommand
indicator.size=8

[ScrollbarSlider]
inherits=PanelButtonCommand
frame.element=scrollbarslider
interior.element=scrollbarslider
{fr(4)}
indicator.element=none

[ScrollbarGroove]
inherits=PanelButtonCommand
frame=false
interior=false

[MenuItem]
inherits=PanelButtonCommand
frame.element=menuitem
interior.element=menuitem
indicator.element=menuitem
{fr(6)}
text.focus.color={ink}
text.press.color={ink}
{tm(0, 4)}
min_height=0

[MenuBarItem]
inherits=MenuItem
frame.element=menubaritem
interior.element=menubaritem
{tm(0, 2)}

[MenuBar]
inherits=PanelButtonCommand
frame=false
interior=false

[TitleBar]
inherits=PanelButtonCommand
frame=false
interior.element=titlebar
indicator.size=12
text.normal.color={p["text_muted"]}
text.focus.color={t}

[Menu]
inherits=PanelButtonCommand
frame.element=menu
interior.element=menu
{fr(10)}
text.normal.color={t}

[GroupBox]
inherits=GenericFrame
interior=true
frame.element=group
interior.element=group
{fr(10)}
text.bold=true
{tm(4, 4)}

[ToolTip]
inherits=GenericFrame
interior=true
frame.element=tooltip
interior.element=tooltip
{fr(8)}
{tm(0, 2)}

[Window]
interior=false
"""


def generate() -> dict[str, str]:
    files = {}
    for name, dark in (("Sunflower", False), ("SunflowerDark", True)):
        p = palette(dark)
        files[f"{name}.svg"] = build_svg(p)
        files[f"{name}.kvconfig"] = build_conf(p, dark)
    return files


def main() -> int:
    check, stale = "--check" in sys.argv[1:], []
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in generate().items():
        f = OUT / name
        if check:
            if not f.is_file() or f.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            f.write_text(text, encoding="utf-8")
    if stale:
        print("thème Kvantum pas à jour (relancez desktop/tools/gen_kvantum.py) : " + ", ".join(stale), file=sys.stderr)
    return bool(stale)


if __name__ == "__main__":
    sys.exit(main())
