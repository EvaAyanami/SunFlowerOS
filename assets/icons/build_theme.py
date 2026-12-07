#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Génère le thème d'icônes « Sunflower » dans un dossier (appelé par sunflower-branding).

  python3 assets/icons/build_theme.py <destination>      # ex. $pkgdir/usr/share/icons/Sunflower

Contenu : dossiers et corbeille en couleur, pictogrammes d'état au trait (recolorés par le
schéma, classe ColorScheme-Text) et alias des applications du système vers les icônes
sunflower-* (assets/icons/src). Tout le reste est hérité de Breeze. Aucune dépendance.
"""
from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"

# icône Sunflower → noms demandés par les .desktop
ALIASES = {
    "explorer": "org.kde.dolphin system-file-manager file-manager",
    "terminal": "org.kde.konsole utilities-terminal konsole terminal",
    "settings": "systemsettings org.kde.systemsettings",
    "archive": "org.kde.ark ark utilities-file-archiver",
    "screenshot": "org.kde.spectacle spectacle accessories-screenshot",
    "text": "org.kde.kate org.kde.kwrite kate kwrite accessories-text-editor",
    "document": "org.kde.okular okular",
    "image": "org.kde.gwenview gwenview",
    "music": "org.kde.elisa elisa",
    "video": "org.kde.haruna haruna org.kde.dragonplayer",
    "calc": "org.kde.kcalc kcalc accessories-calculator",
    "activity": "org.kde.plasma-systemmonitor utilities-system-monitor ksysguardd",
    "disk": "org.kde.partitionmanager partitionmanager org.kde.filelight filelight",
    "info": "org.kde.kinfocenter kinfocenter hwinfo",
    "software": "org.kde.discover plasmadiscover system-software-install",
}

# ------------------------------------------------------------------ pictogrammes (grille 22, trait 1,6)
STROKE = 'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'


def line(d: str, op: float = 1) -> str:
    return f'<path class="ColorScheme-Text" d="{d}" {STROKE} stroke-opacity="{op}"/>'


def solid(d: str, op: float = 1) -> str:
    return f'<path class="ColorScheme-Text" d="{d}" fill="currentColor" fill-opacity="{op}"/>'


def mono(body: str) -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22"><defs>'
            '<style type="text/css" id="current-color-scheme">.ColorScheme-Text{color:#232629}</style></defs>'
            f'{body}</svg>\n')


SPEAKER = line("M4,9 V13 H6.5 L10,16 V6 L6.5,9 Z")
WAVES = ("M12.8,9 A3,3 0 0 1 12.8,13", "M15,7 A6,6 0 0 1 15,15", "M17.2,5 A9,9 0 0 1 17.2,17")
WIFI = ("M8.6,13.6 A3.6,3.6 0 0 1 13.4,13.6", "M6,10.8 A7.4,7.4 0 0 1 16,10.8", "M3.4,8 A11.2,11.2 0 0 1 18.6,8")
DOT = solid("M11,15 a1.3,1.3 0 1 0 0.01,0 Z")
BT = line("M6.8,7.4 L15,14.6 L11,18 V4 L15,7.4 L6.8,14.6")
SLASH = line("M4,4 L18,18")


def volume(n: int) -> str:
    return SPEAKER + "".join(line(w, 1 if i < n else 0.28) for i, w in enumerate(WAVES))


def wifi(n: int, extra: str = "") -> str:
    return DOT + "".join(line(w, 1 if i < n else 0.28) for i, w in enumerate(WIFI)) + extra


def battery(pct: int, charging: bool) -> str:
    w = round(11 * pct / 100, 2)
    out = line("M4.5,7 H15.5 A2,2 0 0 1 17.5,9 V13 A2,2 0 0 1 15.5,15 H4.5 A2,2 0 0 1 2.5,13 V9 A2,2 0 0 1 4.5,7 Z", 0.6)
    out += solid("M19,9.5 V12.5 A1.6,1.6 0 0 0 19,9.5 Z", 0.6)
    if w:
        out += solid(f"M4.5,8.7 H{4.5 + w} V13.3 H4.5 Z", 0.45 if charging else 1)
    return out + (solid("M11.4,5 L6.8,11.6 H9.8 L8.8,17 L13.4,10.4 H10.4 Z") if charging else "")


def status_icons() -> dict[str, str]:
    i = {
        "audio-volume-muted": SPEAKER + line("M13.5,9 L17.5,13 M17.5,9 L13.5,13"),
        "audio-volume-low": volume(1), "audio-volume-medium": volume(2), "audio-volume-high": volume(3),
        "network-wired": line("M8,4 H14 V9 H8 Z M11,9 V12 M5,17 V12 H17 V17 M11,12 V17"),
        "network-bluetooth": BT,
        "brightness-high": line("M11,8 a3,3 0 1 0 0.01,0 Z M11,3 V4.5 M11,17.5 V19 M3,11 H4.5 M17.5,11 H19 "
                                "M5.4,5.4 L6.4,6.4 M15.6,15.6 L16.6,16.6 M16.6,5.4 L15.6,6.4 M6.4,15.6 L5.4,16.6"),
        "notifications": line("M5.5,15 C7,13.5 7,12 7,9.5 A4,4 0 0 1 15,9.5 C15,12 15,13.5 16.5,15 Z M9.5,17.5 A1.6,1.6 0 0 0 12.5,17.5"),
        "klipper": line("M8,5 H6 V18 H16 V5 H14 M8,3.8 H14 V6.5 H8 Z"),
        "video-display": line("M3.5,5 H18.5 V14.5 H3.5 Z M11,14.5 V18 M7.5,18 H14.5"),
        "input-keyboard": line("M3,6.5 H19 V15.5 H3 Z M6,9.5 H6.01 M9.3,9.5 H9.31 M12.6,9.5 H12.61 M16,9.5 H16.01 M7.5,12.6 H14.5"),
        "device-notifier": line("M6,8 V15 A2,2 0 0 0 8,17 H14 A2,2 0 0 0 16,15 V8 Z M8,8 V4 H14 V8"),
        "system-shutdown": line("M11,4 V10.5 M7,6.3 A6.2,6.2 0 1 0 15,6.3"),
        "system-reboot": line("M16.6,8.2 A6.2,6.2 0 1 0 17.2,11.6 M17,4.5 V8.4 H13.1"),
        "system-suspend": line("M17.5,13 A7,7 0 1 1 9,4.5 A5.6,5.6 0 0 0 17.5,13 Z"),
        "system-log-out": line("M13,7 V5 H5 V17 H13 V15 M9,11 H18 M15.2,8.2 L18,11 L15.2,13.8"),
        "system-lock-screen": line("M6,10 H16 V17.5 H6 Z M8,10 V7.5 A3,3 0 0 1 14,7.5 V10"),
        "search": line("M9.5,4.5 a5,5 0 1 0 0.01,0 Z M13.2,13.2 L17.5,17.5"),
    }
    for pct in range(0, 101, 10):
        i[f"battery-{pct:03d}"] = battery(pct, False)
        i[f"battery-{pct:03d}-charging"] = battery(pct, True)
    for pct, n in ((0, 0), (20, 1), (40, 1), (60, 2), (80, 3), (100, 3)):
        i[f"network-wireless-{pct:02d}" if pct < 100 else "network-wireless-100"] = wifi(n)
        i[f"network-wireless-connected-{pct:02d}" if pct < 100 else "network-wireless-connected-100"] = wifi(n)
    off = {"network-wireless-disconnected": wifi(0, SLASH), "network-wireless-off": wifi(0, SLASH),
           "network-wireless-on": wifi(3), "network-wireless": wifi(3), "network-wireless-acquiring": wifi(1),
           "network-wired-activated": i["network-wired"], "network-wired-available": i["network-wired"],
           "network-wired-disconnected": i["network-wired"] + SLASH, "network-unavailable": wifi(0, SLASH),
           "network-disconnect": i["network-wired"] + SLASH,
           "network-bluetooth-activated": BT, "network-bluetooth-inactive": BT + SLASH,
           "brightness-low": i["brightness-high"], "video-display-brightness": i["brightness-high"],
           "high-brightness": i["brightness-high"], "notification-active": i["notifications"],
           "notification-inactive": i["notifications"], "notification-disabled": i["notifications"] + SLASH,
           "notifications-disabled": i["notifications"] + SLASH, "computer": i["video-display"]}
    i.update(off)
    i.update({f"{k}-symbolic": v for k, v in list(i.items())})
    return i


# ------------------------------------------------------------------ dossiers
# Dossier indigo aux coins continus ; un pétale d'or dépasse derrière la face avant.
MARKS = {
    "folder": "", "folder-open": "",
    "folder-documents": "M25,33 H39 M25,38 H39 M25,43 H34",
    "folder-download": "M32,31 V43 M27,38.5 L32,43.5 L37,38.5",
    "folder-music": "M28,43 V32.5 L38,30.5 V41 M28,43 a2.4,2.4 0 1 1 -0.01,-0.01 M38,41 a2.4,2.4 0 1 1 -0.01,-0.01",
    "folder-pictures": "M22.5,44 L29,35 L33.5,40.5 L36.5,37 L41.5,44 Z M38,32 h0.01",
    "folder-videos": "M27,31 L39,38 L27,45 Z",
    "user-home": "M23.5,38 L32,30.5 L40.5,38 M26,37 V45 H38 V37",
    "user-desktop": "M23,31 H41 V41.5 H23 Z M28,45 H36",
    "folder-public": "M32,30.5 a3,3 0 1 0 0.01,0 Z M25.5,45 C25.5,38.5 38.5,38.5 38.5,45",
    "folder-templates": "M25,31 H39 V45 H25 Z M25,36 H39 M30,36 V45",
    "folder-remote": "M32,30.5 a7.2,7.2 0 1 0 0.01,0 Z M24.8,37.7 H39.2 M32,30.5 C28,35 28,40.5 32,45 C36,40.5 36,35 32,30.5",
    "folder-favorites": "M32,44.5 C20,37.5 25,29 32,34.5 C39,29 44,37.5 32,44.5 Z",
}
PLACE_ALIASES = {
    "folder": "inode-directory folder-blue folder-yellow", "folder-documents": "folder-document folder-text",
    "folder-download": "folder-downloads", "folder-music": "folder-sound folder-audio",
    "folder-pictures": "folder-picture folder-image folder-images", "folder-videos": "folder-video",
    "folder-public": "folder-publicshare", "folder-remote": "folder-network network-workgroup folder-cloud",
    "user-home": "folder-home", "folder-favorites": "folder-bookmark",
}
MONO_PLACES = {
    "folder": "M3.5,6.5 V16 A1.5,1.5 0 0 0 5,17.5 H17 A1.5,1.5 0 0 0 18.5,16 V8.5 A1.5,1.5 0 0 0 17,7 H11 L9.3,5 H5 A1.5,1.5 0 0 0 3.5,6.5 Z",
    "folder-documents": "M6,3.5 H12.5 L16,7 V18.5 H6 Z M8.5,11 H13.5 M8.5,14 H13.5",
    "folder-download": "M11,4 V13.5 M7,9.8 L11,13.8 L15,9.8 M5,17.5 H17",
    "folder-music": "M8,16 V6 L16.5,4.3 V14.3 M8,16 a2,2 0 1 1 -0.01,-0.01 M16.5,14.3 a2,2 0 1 1 -0.01,-0.01",
    "folder-pictures": "M3.5,5 H18.5 V17 H3.5 Z M4,16 L9,10.5 L12.5,14 L14.5,12 L18,15.5 M14.5,8.5 H14.51",
    "folder-videos": "M3.5,5 H18.5 V17 H3.5 Z M9.5,8.5 L13.5,11 L9.5,13.5 Z",
    "user-home": "M3.5,11 L11,4.5 L18.5,11 M5.8,9.5 V17.5 H16.2 V9.5",
    "user-desktop": "M3.5,5 H18.5 V14.5 H3.5 Z M7.5,18 H14.5",
    "folder-public": "M11,4 a3,3 0 1 0 0.01,0 Z M5,18 C5,11.5 17,11.5 17,18",
    "folder-templates": "M4,4.5 H18 V17.5 H4 Z M4,9 H18 M9,9 V17.5",
    "folder-remote": "M11,3.8 a7.2,7.2 0 1 0 0.01,0 Z M3.8,11 H18.2 M11,3.8 C7,8 7,14 11,18.2 C15,14 15,8 11,3.8",
    "folder-favorites": "M11,17.5 C0.5,11 5,3 11,7.5 C17,3 21.5,11 11,17.5 Z",
    "user-trash": "M5,6.5 H17 M8.5,6.5 V4.5 H13.5 V6.5 M6.2,6.5 L7,18 H15 L15.8,6.5",
    "drive-harddisk": "M5,4 H17 L19,13 V18 H3 V13 Z M3,13 H19 M15.5,15.5 H15.51",
}


def folder(mark: str) -> str:
    glyph = (f'<path d="{mark}" fill="none" stroke="#FFFFFF" stroke-opacity="0.82" stroke-width="2.4" '
             'stroke-linecap="round" stroke-linejoin="round"/>') if mark else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>
<linearGradient id="b" x1="0" y1="10" x2="0" y2="40" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5560C4"/><stop offset="1" stop-color="#434DA8"/></linearGradient>
<linearGradient id="f" x1="0" y1="22" x2="0" y2="54" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#8F98F5"/><stop offset="1" stop-color="#656FE0"/></linearGradient></defs>
<path d="M8,54.5 H56 C58,54.5 59,55 58,56 H6 C5,55 6,54.5 8,54.5 Z" fill="#000" fill-opacity="0.14"/>
<path d="M5,18 C5,13.5 7.5,11 12,11 H22 C24.5,11 26,11.8 27.5,13.5 L29.5,15.8 H52 C56.5,15.8 59,18.3 59,22.8 V42 H5 Z" fill="url(#b)"/>
<path d="M35,24 C35,15.5 43,12.5 52,13 C53.5,20 50,27 41,27 H35 Z" fill="#F5B700"/>
<path d="M5,29 C5,24.5 7.5,22 12,22 H52 C56.5,22 59,24.5 59,29 V47 C59,52 56.5,54.5 51.5,54.5 H12.5 C7.5,54.5 5,52 5,47 Z" fill="url(#f)"/>
<path d="M5.6,27.6 C6.2,24.3 8.6,22.6 12,22.6 H52 C55.4,22.6 57.8,24.3 58.4,27.6" fill="none" stroke="#FFF" stroke-opacity="0.35" stroke-width="1"/>
{glyph}</svg>
'''


def trash(full: bool) -> str:
    petals = ('<path d="M20,20 C18,12 25,8 30,12 C33,7 41,8 41,14 C46,13 47,18 44,20 Z" fill="#F5B700"/>'
              '<path d="M30,20 C29,15 34,13 37,16 C40,14 42,17 41,20 Z" fill="#D98E00"/>') if full else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>
<linearGradient id="t" x1="0" y1="18" x2="0" y2="58" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#C9CCD6"/><stop offset="1" stop-color="#8B90A0"/></linearGradient></defs>
<ellipse cx="32" cy="57.5" rx="17" ry="2" fill="#000" fill-opacity="0.16"/>{petals}
<path d="M14,21 H50 L46.4,52 C46,55.5 44,57 40.5,57 H23.5 C20,57 18,55.5 17.6,52 Z" fill="url(#t)" fill-opacity="0.92"/>
<path d="M25,28 L26.4,49 M32,28 V49 M39,28 L37.6,49" fill="none" stroke="#4A4E5C" stroke-opacity="0.55" stroke-width="2.2" stroke-linecap="round"/>
<rect x="11" y="17" width="42" height="6" rx="3" fill="#E4E6EC"/></svg>
'''


DIRS = {  # dossier : (taille, min, max, contexte)
    "apps/small": (24, 8, 32, "Applications"), "apps/scalable": (64, 33, 1024, "Applications"),
    "places/small": (22, 8, 24, "Places"), "places/scalable": (64, 25, 1024, "Places"),
    "status/scalable": (22, 8, 256, "Status"),
}


def build(dest: Path) -> None:
    def put(rel: str, text: str) -> None:
        f = dest / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def link(folder_: str, name: str, target: str) -> None:
        f = dest / folder_ / f"{name}.svg"
        if not f.exists():
            f.symlink_to(f"{target}.svg")

    index = ["[Icon Theme]", "Name=Sunflower", "Comment=Sunflower OS", "Inherits=breeze,hicolor",
             "Example=folder", "FollowsColorScheme=true", "Directories=" + ",".join(DIRS), ""]
    for d, (size, lo, hi, ctx) in DIRS.items():
        index += [f"[{d}]", f"Size={size}", f"MinSize={lo}", f"MaxSize={hi}", f"Context={ctx}", "Type=Scalable", ""]
    put("index.theme", "\n".join(index))

    for icon, names in ALIASES.items():
        for d, src in (("apps/small", SRC / "small"), ("apps/scalable", SRC)):
            put(f"{d}/sunflower-{icon}.svg", (src / f"sunflower-{icon}.svg").read_text(encoding="utf-8"))
            for n in names.split():
                link(d, n, f"sunflower-{icon}")
    for name, mark in MARKS.items():
        put(f"places/scalable/{name}.svg", folder(mark))
    put("places/scalable/user-trash.svg", trash(False))
    put("places/scalable/user-trash-full.svg", trash(True))
    for n in ("user-trash", "user-trash-full"):          # nom demandé par la corbeille du Dock
        link("places/scalable", f"{n}-symbolic", n)
    for name, d in MONO_PLACES.items():
        put(f"places/small/{name}.svg", mono(line(d)))
    link("places/small", "user-trash-full", "user-trash")
    link("places/small", "user-trash-full-symbolic", "user-trash")
    for name, aliases in PLACE_ALIASES.items():
        for a in aliases.split():
            link("places/scalable", a, name)
            if name in MONO_PLACES:
                link("places/small", a, name)
    for name in MONO_PLACES:
        link("places/small", f"{name}-symbolic", name)
    for name, body in status_icons().items():
        put(f"status/scalable/{name}.svg", mono(body))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    build(Path(sys.argv[1]))
