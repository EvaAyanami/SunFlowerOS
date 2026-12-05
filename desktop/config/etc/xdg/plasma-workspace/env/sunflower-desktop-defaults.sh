# SPDX-License-Identifier: GPL-3.0-or-later
# Sunflower OS — mise en place, une seule fois par utilisateur, des défauts du bureau.
#
# Ce fichier est SOURCÉ (pas exécuté) par startplasma avant le lancement de plasmashell,
# kglobalacceld et KWin (plasma-workspace/startkde/startplasma.cpp, runEnvironmentScripts).
# Il doit donc rester en sh POSIX, ne jamais appeler `exit`, et ne rien casser en cas
# d'erreur.
#
# Pourquoi ce script ?
# 1. Raccourcis globaux : kglobalacceld ouvre kglobalshortcutsrc en KConfig::SimpleConfig
#    (kglobalacceld/src/globalshortcutsregistry.cpp) : PAS de cascade /etc/xdg. Un fichier
#    /etc/xdg/kglobalshortcutsrc serait ignoré. On écrit donc dans ~/.config, seulement
#    si l'utilisateur n'a pas déjà défini le raccourci.
# 2. Le paquet cachyos-kde-settings dépose dans /etc/skel des fichiers utilisateur
#    (kdeglobals, kwinrc, kcminputrc, plasma-org.kde.plasma.desktop-appletsrc,
#    plasmashellrc, kdedefaults/*) qui masqueraient le Global Theme Sunflower et
#    /etc/xdg. On supprime UNIQUEMENT les copies restées identiques à /etc/skel
#    (jamais modifiées par l'utilisateur), plus la disposition de panneaux CachyOS ;
#    Plasma applique alors nos défauts. Filet de sécurité si, malgré tout, la session
#    démarre sans aucun panneau : /usr/lib/sunflower/sunflower-ensure-panels (autostart).
#
# Drapeau : ~/.local/state/sunflower/desktop-defaults-v1 (supprimez-le pour rejouer).

_sunflower_desktop_defaults() {
    _sf_state="${XDG_STATE_HOME:-$HOME/.local/state}/sunflower"
    _sf_flag="$_sf_state/desktop-defaults-v1"
    _sf_cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
    [ -e "$_sf_flag" ] && return 0
    mkdir -p "$_sf_state" "$_sf_cfg" 2>/dev/null || return 0

    # --- 2. copies /etc/skel non modifiées venant de cachyos-kde-settings
    for _sf_f in plasma-org.kde.plasma.desktop-appletsrc plasmashellrc kdeglobals kwinrc \
                 kcminputrc kdedefaults/kdeglobals kdedefaults/kwinrc; do
        if [ -f "/etc/skel/.config/$_sf_f" ] && [ -f "$_sf_cfg/$_sf_f" ] &&
           cmp -s "/etc/skel/.config/$_sf_f" "$_sf_cfg/$_sf_f"; then
            rm -f "$_sf_cfg/$_sf_f"
        fi
    done
    # Disposition CachyOS reconnaissable (lanceur org.cachyos.hello) mais pas identique à
    # /etc/skel (paquet mis à jour depuis la copie, copie retouchée par un outil…) : au
    # premier démarrage seulement, on la retire aussi, avec plasmashellrc (épaisseurs de ses
    # panneaux « Panel N », qui s'appliqueraient sinon aux nouveaux panneaux de même numéro).
    # Sans fichier de disposition, plasmashell exécute celle du Global Theme Sunflower
    # (ShellCorona::load → loadDefaultLayout, si aucun conteneur n'est chargé).
    _sf_lay="$_sf_cfg/plasma-org.kde.plasma.desktop-appletsrc"
    if [ -f "$_sf_lay" ] && grep -q 'org\.cachyos\.hello' "$_sf_lay" 2>/dev/null; then
        rm -f "$_sf_lay" "$_sf_cfg/plasmashellrc"
    elif [ ! -f "$_sf_lay" ]; then
        rm -f "$_sf_cfg/plasmashellrc"
    fi
    # Sans fichier kdedefaults/package, startplasma réapplique le Global Theme par défaut.
    if [ ! -f "$_sf_cfg/kdedefaults/package" ]; then
        rm -f "$_sf_cfg/kdedefaults/kdeglobals" "$_sf_cfg/kdedefaults/kwinrc" 2>/dev/null
    fi

    # --- 1. raccourcis globaux (format : actuel,défaut,libellé ; « \t » sépare les touches)
    if command -v kwriteconfig6 >/dev/null 2>&1 && command -v kreadconfig6 >/dev/null 2>&1; then
        # Meta+Tab → Vue d'ensemble (Mission Control) ; Meta+W reste actif (défaut KDE).
        if [ -z "$(kreadconfig6 --file kglobalshortcutsrc --group kwin --key Overview)" ]; then
            kwriteconfig6 --file kglobalshortcutsrc --group kwin --key Overview \
                "$(printf 'Meta+W\tMeta+Tab,Meta+W,Toggle Overview')"
        fi
        # Meta+Espace → KRunner (Spotlight) ; Alt+Espace, Alt+F2 et Search restent actifs.
        if [ -z "$(kreadconfig6 --file kglobalshortcutsrc --group services \
                    --group org.kde.krunner.desktop --key _launch)" ]; then
            kwriteconfig6 --file kglobalshortcutsrc --group services \
                --group org.kde.krunner.desktop --key _launch \
                "$(printf 'Alt+Space\tAlt+F2\tSearch\tMeta+Space,Alt+Space\tAlt+F2\tSearch,KRunner')"
        fi
    fi

    : > "$_sf_flag"
    return 0
}

_sunflower_desktop_defaults || true
unset -f _sunflower_desktop_defaults
unset _sf_state _sf_flag _sf_cfg _sf_f _sf_lay
