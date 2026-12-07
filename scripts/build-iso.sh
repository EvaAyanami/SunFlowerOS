#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Construit l'ISO de Sunflower OS à partir des outils officiels CachyOS :
#   1. vérifie l'hôte (Arch/CachyOS x86_64, outils) et que les fichiers générés sont à jour ;
#   2. construit les paquets packages/* avec makepkg et en fait un dépôt local (repo-add) ;
#   3. clone https://github.com/CachyOS/CachyOS-Live-ISO (GPL-3.0) ;
#   4. applique l'overlay iso/ (paquets, airootfs, pacman.conf, branding Calamares, nom de l'ISO) ;
#   5. lance « sudo ./buildiso.sh -p desktop -v -w » (commande du README CachyOS).
#
# Usage : scripts/build-iso.sh [options]
#   --repo-url URL     URL publique du dépôt [sunflower] (ex. https://exemple/repo/$arch)
#                      utilisée par le système live et l'installation. Aussi : $SUNFLOWER_REPO_URL.
#   --live-only        ISO de démonstration sans URL de dépôt : l'installateur est désactivé.
#   --workdir DIR      dossier de travail (défaut : <dépôt>/build/iso)
#   --cachyos-ref REF  branche, tag ou commit de CachyOS-Live-ISO (défaut : master)
#   --skip-packages    réutilise le dépôt local déjà construit dans le dossier de travail
#   --packages-only    construit seulement les paquets et le dépôt local (CI), sans ISO
#   -h, --help         aide
#
# Voir docs/BUILD_ISO.md.

set -euo pipefail
shopt -s nullglob

readonly CACHYOS_ISO_GIT="https://github.com/CachyOS/CachyOS-Live-ISO.git"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
readonly REPO_ROOT

WORKDIR="$REPO_ROOT/build/iso"
CACHYOS_REF="master"
REPO_URL="${SUNFLOWER_REPO_URL:-}"
LIVE_ONLY=false
SKIP_PACKAGES=false
PACKAGES_ONLY=false

# ------------------------------------------------------------------ affichage
msg()  { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
msg2() { printf '\033[1;34m  ->\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m==> ATTENTION :\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m==> ERREUR :\033[0m %s\n' "$*" >&2; exit 1; }

usage() { sed -n '3,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

# ------------------------------------------------------------------ options
while (($#)); do
    case "$1" in
        --repo-url)      [[ $# -ge 2 ]] || die "--repo-url attend une URL"; REPO_URL="$2"; shift 2 ;;
        --live-only)     LIVE_ONLY=true; shift ;;
        --workdir)       [[ $# -ge 2 ]] || die "--workdir attend un dossier"; WORKDIR="$2"; shift 2 ;;
        --cachyos-ref)   [[ $# -ge 2 ]] || die "--cachyos-ref attend une référence git"; CACHYOS_REF="$2"; shift 2 ;;
        --skip-packages) SKIP_PACKAGES=true; shift ;;
        --packages-only) PACKAGES_ONLY=true; shift ;;
        -h|--help)       usage 0 ;;
        *)               warn "option inconnue : $1"; usage 1 ;;
    esac
done

if [[ -z "$REPO_URL" && "$LIVE_ONLY" != true && "$PACKAGES_ONLY" != true ]]; then
    die "aucune URL de dépôt [sunflower] : passez --repo-url URL (ou SUNFLOWER_REPO_URL),
    ou --live-only pour une ISO de démonstration sans installateur.
    Raison : l'installation de CachyOS est « en ligne » (pacstrap) : les paquets Sunflower
    doivent être téléchargeables depuis le système installé."
fi
if [[ -n "$REPO_URL" && ! "$REPO_URL" =~ ^(https?|ftp)://[^[:space:]]+$ ]]; then
    die "URL de dépôt invalide : $REPO_URL"
fi

mkdir -p "$WORKDIR"
WORKDIR="$(cd "$WORKDIR" && pwd -P)"
readonly LOCAL_REPO="$WORKDIR/repo"
readonly CLONE="$WORKDIR/CachyOS-Live-ISO"
readonly PROFILE="$CLONE/archiso"

# ------------------------------------------------------------------ 1. vérifications
check_host() {
    msg "Vérification de l'hôte"
    [[ "$(uname -s)" == Linux ]] || die "hôte Linux requis (détecté : $(uname -s))"
    [[ "$(uname -m)" == x86_64 ]] || die "hôte x86_64 requis (détecté : $(uname -m))"
    [[ -f /etc/arch-release ]] || die "hôte Arch Linux ou CachyOS requis (/etc/arch-release absent)"
    ((EUID != 0)) || die "ne lancez pas ce script en root : makepkg le refuse. sudo est appelé quand il faut."

    local missing=() c
    for c in git pacman makepkg repo-add rsync python3 sudo rsvg-convert; do
        command -v "$c" >/dev/null 2>&1 || missing+=("$c")
    done
    ((${#missing[@]} == 0)) || die "commandes manquantes : ${missing[*]}
    Installez : sudo pacman -S --needed base-devel git rsync python librsvg"

    [[ "$PACKAGES_ONLY" == true ]] && return 0
    local pkgs=(archiso mkinitcpio-archiso git squashfs-tools grub) absent=() p
    for p in "${pkgs[@]}"; do pacman -Qq "$p" >/dev/null 2>&1 || absent+=("$p"); done
    ((${#absent[@]} == 0)) || die "paquets requis par CachyOS-Live-ISO absents : ${absent[*]}
    Installez : sudo pacman -S ${pkgs[*]} --needed"

    sudo -v || die "sudo est nécessaire (mkarchiso tourne en root)"
}

check_generated() {
    msg "Vérification des fichiers générés (source unique : modules/, tokens.json)"
    python3 "$REPO_ROOT/desktop/tools/gen_colorschemes.py" --check ||
        die "schémas de couleurs pas à jour : python3 desktop/tools/gen_colorschemes.py"
    python3 "$REPO_ROOT/iso/tools/gen_packages.py" --check ||
        die "iso/packages_sunflower.x86_64 pas à jour : python3 iso/tools/gen_packages.py"
    python3 "$REPO_ROOT/installer/tools/gen_netinstall.py" --check ||
        die "netinstall pas à jour : python3 installer/tools/gen_netinstall.py"
}

# ------------------------------------------------------------------ 2. paquets + dépôt local
build_packages() {
    if [[ "$SKIP_PACKAGES" == true ]]; then
        [[ -f "$LOCAL_REPO/sunflower.db.tar.gz" ]] || die "--skip-packages : aucun dépôt dans $LOCAL_REPO"
        msg "Paquets : réutilisation de $LOCAL_REPO"
        return
    fi
    msg "Construction des paquets Sunflower"
    # Dépendances de construction (les depends sunflower-* ne sont pas encore dans un dépôt :
    # makepkg tourne donc avec --nodeps, et on installe ici les makedepends/checkdepends).
    sudo pacman -S --needed --noconfirm python python-build python-installer \
        python-setuptools python-wheel \
        aurorae cmake extra-cmake-modules ninja qt6-tools ||
        die "installation des dépendances de construction impossible"

    rm -rf "$LOCAL_REPO"
    mkdir -p "$LOCAL_REPO"
    local order=(sunflower-branding sunflower-boot sunflower-core sunflower-desktop sunflower-welcome
                 sunflower-decoration) p
    for p in "${order[@]}"; do
        [[ -f "$REPO_ROOT/packages/$p/PKGBUILD" ]] || die "packages/$p/PKGBUILD introuvable"
        msg2 "makepkg : $p"
        (
            cd "$REPO_ROOT/packages/$p"
            BUILDDIR="$WORKDIR/makepkg" PKGDEST="$LOCAL_REPO" SRCDEST="$WORKDIR/makepkg-src" \
                makepkg --nodeps --force --cleanbuild --noconfirm
        ) || die "échec de makepkg pour $p (voir ci-dessus)"
    done
    local built=("$LOCAL_REPO"/*.pkg.tar.*)
    ((${#built[@]} > 0)) || die "aucun paquet produit dans $LOCAL_REPO"
    msg2 "repo-add : dépôt local [sunflower]"
    repo-add "$LOCAL_REPO/sunflower.db.tar.gz" "${built[@]}" ||
        die "repo-add a échoué"
}

# ------------------------------------------------------------------ 3. clone CachyOS
clone_cachyos() {
    msg "Clonage de CachyOS-Live-ISO ($CACHYOS_REF)"
    if [[ -d "$CLONE" ]]; then
        # Un build précédent laisse des fichiers root (build/, out/) : sudo pour nettoyer.
        sudo rm -rf "$CLONE"
    fi
    git clone --quiet "$CACHYOS_ISO_GIT" "$CLONE" || die "git clone a échoué"
    git -C "$CLONE" checkout --quiet "$CACHYOS_REF" || die "référence introuvable : $CACHYOS_REF"
    msg2 "commit : $(git -C "$CLONE" rev-parse --short HEAD)"

    local f
    for f in buildiso.sh util-iso.sh archiso/profiledef.sh archiso/pacman.conf \
             archiso/packages_desktop.x86_64 archiso/airootfs/etc/pacman.conf \
             archiso/airootfs/usr/local/bin/calamares-online.sh; do
        [[ -e "$CLONE/$f" ]] || die "structure CachyOS-Live-ISO inattendue : $f absent
    (le projet a peut-être changé : vérifiez docs/BUILD_ISO.md)"
    done
}

# ------------------------------------------------------------------ 4. overlay
sunflower_section() { # $1 = valeur de Server
    sed "s|@SUNFLOWER_SERVER@|$1|" "$REPO_ROOT/iso/pacman-sunflower.conf"
}

append_repo() { # $1 = pacman.conf, $2 = serveur
    if grep -q '^\[sunflower\]' "$1"; then
        die "$1 contient déjà [sunflower] (clone non vierge ?)"
    fi
    printf '\n' >> "$1"
    sunflower_section "$2" >> "$1"
}

replace_or_die() { # $1 = fichier, $2 = motif grep -E attendu, $3 = expression sed
    grep -Eq "$2" "$1" || die "motif introuvable dans ${1#"$CLONE"/} : $2 (CachyOS-Live-ISO a changé ?)"
    sed -i -E "$3" "$1"
}

render_png() { # $1 svg, $2 png, $3 largeur
    rsvg-convert --width "$3" --keep-aspect-ratio --output "$2" "$1" ||
        die "conversion SVG → PNG impossible : $1"
}

first_existing() {
    local f
    for f in "$@"; do [[ -f "$f" ]] && { printf '%s\n' "$f"; return 0; }; done
    return 1
}

apply_overlay() {
    msg "Application de l'overlay Sunflower"
    local air="$PROFILE/airootfs"

    # --- liste de paquets (sans doublons avec celle de CachyOS)
    msg2 "paquets : iso/packages_sunflower.x86_64 → packages_desktop.x86_64"
    local pkg
    {
        printf '\n# --- Sunflower OS (overlay iso/packages_sunflower.x86_64)\n'
        while IFS= read -r pkg; do
            pkg="${pkg%%#*}"; pkg="${pkg//[[:space:]]/}"
            [[ -n "$pkg" ]] || continue
            if ! grep -Eq "^[[:space:]]*${pkg//+/\\+}[[:space:]]*$" "$PROFILE/packages_desktop.x86_64"; then
                printf '%s\n' "$pkg"
            fi
        done < "$REPO_ROOT/iso/packages_sunflower.x86_64"
    } > "$WORKDIR/packages.add"
    cat "$WORKDIR/packages.add" >> "$PROFILE/packages_desktop.x86_64"
    msg2 "$(grep -cv '^#\|^$' "$WORKDIR/packages.add" || true) paquet(s) ajouté(s)"
    # Le Welcome Sunflower remplace CachyOS Hello (sinon les deux s'ouvrent au démarrage du live).
    sed -i -E '/^[[:space:]]*cachyos-hello[[:space:]]*$/d' "$PROFILE/packages_desktop.x86_64"
    ! grep -Eq '^[[:space:]]*cachyos-hello[[:space:]]*$' "$PROFILE/packages_desktop.x86_64" || die "cachyos-hello toujours présent"

    # --- dépôt [sunflower], toujours APRÈS les dépôts CachyOS / Arch (fin de fichier)
    msg2 "pacman.conf de construction : [sunflower] → file://$LOCAL_REPO"
    append_repo "$PROFILE/pacman.conf" "file://$LOCAL_REPO"
    if [[ -n "$REPO_URL" ]]; then
        msg2 "pacman.conf du live et de la cible : [sunflower] → $REPO_URL"
        append_repo "$air/etc/pacman.conf" "$REPO_URL"
        # CachyOS copie /etc/pacman-more.conf vers la cible (shellprocess-before-online).
        [[ -f "$air/etc/pacman-more.conf" ]] && append_repo "$air/etc/pacman-more.conf" "$REPO_URL"
    fi

    # --- fichiers airootfs
    msg2 "airootfs : iso/airootfs/"
    rsync -a "$REPO_ROOT/iso/airootfs/" "$air/"
    if [[ "$LIVE_ONLY" == true ]]; then
        rm -f "$air/etc/xdg/autostart/org.sunflower.installer.desktop" \
              "$air/usr/share/applications/org.sunflower.installer.desktop"
    fi
    install -Dm755 "$REPO_ROOT/installer/calamares/sunflower-calamares-setup" \
        "$air/usr/local/bin/sunflower-calamares-setup"

    # --- Calamares : branding, instances de modules, groupes netinstall
    msg2 "Calamares : branding « sunflower »"
    local brand="$air/usr/share/calamares/branding/sunflower"
    install -d "$brand"
    install -m644 "$REPO_ROOT"/installer/calamares/branding/sunflower/{branding.desc,show.qml,stylesheet.qss,calamares-sidebar.qml,calamares-navigation.qml} "$brand/"
    local logo welcome
    logo="$(first_existing "$REPO_ROOT/assets/branding/logo-symbol.svg" \
                           "$REPO_ROOT/assets/icons/src/sunflower-welcome.svg")" ||
        die "aucun logo SVG trouvé (assets/branding/logo-symbol.svg)"
    welcome="$(first_existing "$REPO_ROOT/assets/branding/logo-lockup.svg" "$logo")"
    [[ "$logo" == */logo-symbol.svg ]] ||
        warn "logo définitif absent : icône provisoire ${logo#"$REPO_ROOT"/} utilisée pour Calamares"
    render_png "$logo" "$brand/logo.png" 256
    render_png "$welcome" "$brand/welcome.png" 640
    install -Dm644 -t "$air/etc/calamares/modules" \
        "$REPO_ROOT/installer/calamares/modules/netinstall-sunflower.conf" \
        "$REPO_ROOT/installer/calamares/modules/shellprocess-sunflowerrepo.conf"
    install -Dm644 "$REPO_ROOT/installer/calamares/netinstall-sunflower.yaml" \
        "$air/usr/share/sunflower/calamares/netinstall-sunflower.yaml"

    # --- menus de démarrage (GRUB, systemd-boot, syslinux) : titres visibles « Sunflower OS ».
    # Seul le mot exact « CachyOS » change : les id (cachyos) et $CACHYOS_VERSION restent.
    msg2 "menus de démarrage : titres Sunflower OS"
    local menus=("$PROFILE"/grub/*.cfg "$PROFILE"/efiboot/loader/entries/*.conf "$PROFILE"/syslinux/*.cfg)
    ((${#menus[@]} > 0)) || die "aucun menu de démarrage trouvé dans le profil CachyOS"
    sed -i 's/CachyOS/Sunflower OS/g' "${menus[@]}"
    grep -q "Sunflower OS" "$PROFILE/grub/grub.cfg" || die "titre GRUB non remplacé"

    # --- démarrage silencieux (Plymouth « sunflower », paquet sunflower-boot) : « quiet splash »
    # sur les entrées live, sauf les entrées de secours « nomodeset » (texte, pour dépanner).
    if grep -Eq '^[[:space:]]*plymouth[[:space:]]*$' "$PROFILE/packages_desktop.x86_64"; then
        msg2 "démarrage : quiet splash + hook plymouth"
        sed -i '/archisobasedir=/{/nomodeset/!{/ splash\b/!s/[[:space:]]*$/ quiet splash/}}' "${menus[@]}"
        grep -q 'archisobasedir=.* quiet splash' "$PROFILE/grub/grub.cfg" || die "options quiet splash non ajoutées"
        replace_or_die "$air/etc/mkinitcpio.conf.d/archiso.conf" '^HOOKS=\(base udev ' \
            '/[( ]plymouth[ )]/!s/^HOOKS=\(base udev /HOOKS=(base udev plymouth /'
    else
        warn "plymouth absent de la liste de paquets : démarrage en mode texte"
    fi

    # --- profiledef.sh : nom, étiquette, éditeur ; permissions de nos scripts
    msg2 "profiledef.sh : nom et étiquette sunfloweros"
    local pd="$PROFILE/profiledef.sh"
    replace_or_die "$pd" '^iso_name="cachyos"$' 's|^iso_name="cachyos"$|iso_name="sunfloweros"|'
    replace_or_die "$pd" '^iso_label="COS_' 's|^iso_label="COS_|iso_label="SUNFLOWER_|'
    replace_or_die "$pd" '^iso_publisher=' 's|^iso_publisher=.*$|iso_publisher="Sunflower OS (base CachyOS)"|'
    replace_or_die "$pd" '^iso_application=' 's|^iso_application=.*$|iso_application="Sunflower OS Live"|'
    replace_or_die "$pd" '^file_permissions=\($' \
        's|^file_permissions=\($|file_permissions=(\n  ["/usr/local/bin/sunflower-installer"]="0:0:755"\n  ["/usr/local/bin/sunflower-target-repo"]="0:0:755"\n  ["/usr/local/bin/sunflower-calamares-setup"]="0:0:755"|'
    bash -n "$pd" || die "profiledef.sh invalide après modification"

    # --- util-iso.sh : le nom du fichier ISO est codé en dur à partir de « cachyos »
    replace_or_die "$CLONE/util-iso.sh" '"\$outFolder/\$_profile/cachyos-\$\(date' \
        's|"\$outFolder/\$_profile/cachyos-\$\(date|"$outFolder/$_profile/sunfloweros-$(date|'
    replace_or_die "$CLONE/util-iso.sh" 'vars\+=\("cachyos"\)' 's|vars\+=\("cachyos"\)|vars+=("sunfloweros")|'
    bash -n "$CLONE/util-iso.sh" || die "util-iso.sh invalide après modification"
}

# ------------------------------------------------------------------ 5. construction
run_buildiso() {
    msg "Construction de l'ISO (sudo ./buildiso.sh -p desktop -v -w) — long"
    (cd "$CLONE" && sudo ./buildiso.sh -p desktop -v -w) || die "buildiso.sh a échoué"
    local isos=("$CLONE"/out/desktop/sunfloweros-*.iso)
    ((${#isos[@]} > 0)) || die "aucune ISO produite dans $CLONE/out/desktop"
    msg "ISO prête :"
    local i; for i in "${isos[@]}"; do msg2 "$i"; done
    msg2 "Test : scripts/test-iso-qemu.sh --uefi \"${isos[-1]}\""
}

main() {
    check_host
    check_generated
    build_packages
    [[ "$PACKAGES_ONLY" == true ]] && { msg "Paquets prêts : $LOCAL_REPO"; return 0; }
    clone_cachyos
    apply_overlay
    run_buildiso
}

main
