#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Banc d'essai du bureau : lance KWin sans écran (sortie virtuelle), le vrai plasmashell avec le
# thème Sunflower, ouvre quelques scènes et les capture. Beaucoup plus rapide que l'ISO.
# Prérequis : paquets Sunflower et Plasma installés, utilisateur non root.
# Usage : scripts/ci-desktop-shots.sh <dossier de sortie>
set -uo pipefail
OUT=$(realpath -m "$1"); mkdir -p "$OUT"
export OUT XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/tmp/run-$UID}
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
export XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_SESSION_TYPE=wayland
export XDG_CONFIG_DIRS="$HOME/.config/kdedefaults:/etc/xdg" XDG_DATA_DIRS=/usr/local/share:/usr/share
export XDG_MENU_PREFIX=plasma- LANG=fr_FR.UTF-8 LC_ALL=fr_FR.UTF-8 LIBGL_ALWAYS_SOFTWARE=1 KWIN_COMPOSE=O2
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1

cat > "$XDG_RUNTIME_DIR/scenes.sh" <<'S'
set -uo pipefail
export QT_QPA_PLATFORM=wayland
shot() { sleep "${2:-3}"; timeout 30 spectacle -b -n -f -o "$OUT/$1.png" 2>>"$OUT/spectacle.log"; echo "capture $1"; }
js()   { busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$1"; }
key()  { busctl --user call org.kde.kglobalaccel /component/plasmashell org.kde.kglobalaccel.Component invokeShortcut s "$1"; }
closeall() { kill "$@" 2>/dev/null; sleep 1; }

source /etc/xdg/plasma-workspace/env/sunflower-desktop-defaults.sh
mkdir -p ~/Documents ~/Images ~/Musique ~/Bureau ~/Vidéos ~/Téléchargements ~/Public ~/Modèles
xdg-user-dirs-update 2>/dev/null
kbuildsycoca6 >/dev/null 2>&1
/usr/lib/kactivitymanagerd >/dev/null 2>&1 & kded6 >/dev/null 2>&1 &
sleep 2
plasma-apply-lookandfeel --apply org.sunflower.desktop > "$OUT/lookandfeel.log" 2>&1
busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure
QT_LOGGING_RULES="qml=true" plasmashell --no-respawn > "$OUT/plasmashell.log" 2>&1 &
for _ in $(seq 60); do js 'print(panels().length)' 2>/dev/null | grep -q '[1-9]' && break; sleep 1; done
js 'print(panels().map(function(p){return p.location+":"+p.alignment+":"+p.height+":"+p.widgets().map(function(w){return w.type}).join("+")}).join(" | "))' | tee "$OUT/panels.txt"
shot 01-bureau 12
key "activate application launcher"; shot 02-lanceur 4
key "activate application launcher"; sleep 1
dolphin ~ >"$OUT/dolphin.log" 2>&1 & D=$!
shot 03-fichiers 6
systemsettings >"$OUT/settings.log" 2>&1 & S=$!
shot 04-reglages 9
closeall $S $D
kdialog --title "Essai" --warningyesno "Supprimer le fichier « photo.png » ?" & K=$!
konsole >/dev/null 2>&1 & T=$!
shot 05-dialogue 5
closeall $K $T
krunner >/dev/null 2>&1 & sleep 3
busctl --user call org.kde.krunner /App org.kde.krunner.App query s "fich"; shot 06-recherche 4
pkill krunner
plasma-apply-lookandfeel --apply org.sunflower.light >> "$OUT/lookandfeel.log" 2>&1
busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure
dolphin ~ >/dev/null 2>&1 & D=$!
shot 07-clair 7
closeall $D
busctl --user call org.kde.KWin /Effects org.freedesktop.DBus.Properties Get ss org.kde.kwin.Effects loadedEffects > "$OUT/effects.txt"
S
# gdb : pile d'appels dans kwin.log si KWin plante.
dbus-run-session -- timeout 280 gdb -q -batch -ex "handle SIGPIPE nostop noprint" -ex run -ex bt --args kwin_wayland --virtual --width 1440 --height 900 --no-lockscreen \
    --exit-with-session "bash $XDG_RUNTIME_DIR/scenes.sh" > "$OUT/kwin.log" 2>&1
ls -la "$OUT"
[[ -s $OUT/01-bureau.png ]]
