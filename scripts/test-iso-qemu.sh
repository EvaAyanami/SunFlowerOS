#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Démarre une ISO Sunflower OS dans QEMU/KVM pour tester la session live et l'installation.
#
# Usage : scripts/test-iso-qemu.sh [options] <fichier.iso>
#   --uefi            démarrage UEFI avec OVMF (défaut)
#   --bios            démarrage BIOS (SeaBIOS)
#   --disk FICHIER    disque virtuel qcow2 (créé s'il n'existe pas) pour tester l'installation
#   --disk-size N     taille du disque à créer (défaut : 40G)
#   --boot-disk       démarre sur le disque (après installation) au lieu de l'ISO
#   --mem MIO         mémoire en Mio (défaut : 6144)
#   --cpus N          nombre de vCPU (défaut : 4)
#   --gl              accélération 3D virgl (virtio-vga-gl, affichage GTK avec OpenGL)
#   --no-kvm          émulation pure (TCG), très lente : seulement si KVM est indisponible
#   -h, --help        aide
#
# Paquets (Arch/CachyOS) : qemu-full (ou qemu-desktop) edk2-ovmf
# Les variables UEFI (OVMF_VARS) sont copiées à côté du disque (ou dans /tmp) : la VM peut
# enregistrer ses entrées de démarrage sans toucher au fichier système.

set -euo pipefail

die()  { printf '\033[1;31merreur :\033[0m %s\n' "$*" >&2; exit 1; }
info() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
usage() { sed -n '3,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

MODE=uefi
DISK=""
DISK_SIZE=40G
BOOT_DISK=false
MEM=6144
CPUS=4
GL=false
KVM=true
ISO=""

while (($#)); do
    case "$1" in
        --uefi) MODE=uefi; shift ;;
        --bios) MODE=bios; shift ;;
        --disk) [[ $# -ge 2 ]] || die "--disk attend un fichier"; DISK="$2"; shift 2 ;;
        --disk-size) [[ $# -ge 2 ]] || die "--disk-size attend une taille"; DISK_SIZE="$2"; shift 2 ;;
        --boot-disk) BOOT_DISK=true; shift ;;
        --mem) [[ $# -ge 2 && "$2" =~ ^[0-9]+$ ]] || die "--mem attend un nombre (Mio)"; MEM="$2"; shift 2 ;;
        --cpus) [[ $# -ge 2 && "$2" =~ ^[0-9]+$ ]] || die "--cpus attend un nombre"; CPUS="$2"; shift 2 ;;
        --gl) GL=true; shift ;;
        --no-kvm) KVM=false; shift ;;
        -h|--help) usage 0 ;;
        -*) die "option inconnue : $1" ;;
        *) [[ -z "$ISO" ]] || die "une seule ISO à la fois"; ISO="$1"; shift ;;
    esac
done

command -v qemu-system-x86_64 >/dev/null 2>&1 ||
    die "qemu-system-x86_64 introuvable (sudo pacman -S qemu-desktop edk2-ovmf)"

if [[ "$BOOT_DISK" == true ]]; then
    [[ -n "$DISK" && -f "$DISK" ]] || die "--boot-disk demande un --disk existant"
else
    [[ -n "$ISO" ]] || usage 1
    [[ -f "$ISO" ]] || die "ISO introuvable : $ISO"
fi

args=(
    -name "Sunflower OS test ($MODE)"
    -machine q35
    -m "$MEM"
    -smp "$CPUS"
    -device virtio-net-pci,netdev=n0 -netdev user,id=n0
    -device qemu-xhci -device usb-tablet
)

if [[ "$KVM" == true ]]; then
    [[ -r /dev/kvm && -w /dev/kvm ]] ||
        die "/dev/kvm inaccessible (virtualisation désactivée dans le firmware, ou utilisateur hors du groupe kvm). Relancez avec --no-kvm pour l'émulation lente."
    args+=(-enable-kvm -cpu host)
else
    args+=(-cpu max)
fi

if [[ "$GL" == true ]]; then
    args+=(-device virtio-vga-gl -display gtk,gl=on)
else
    args+=(-device virtio-vga -display gtk)
fi

if [[ "$MODE" == uefi ]]; then
    code="" vars_tpl=""
    for pair in \
        "/usr/share/edk2/x64/OVMF_CODE.4m.fd:/usr/share/edk2/x64/OVMF_VARS.4m.fd" \
        "/usr/share/edk2/x64/OVMF_CODE.fd:/usr/share/edk2/x64/OVMF_VARS.fd" \
        "/usr/share/edk2-ovmf/x64/OVMF_CODE.fd:/usr/share/edk2-ovmf/x64/OVMF_VARS.fd" \
        "/usr/share/OVMF/OVMF_CODE.fd:/usr/share/OVMF/OVMF_VARS.fd"; do
        if [[ -f "${pair%%:*}" && -f "${pair##*:}" ]]; then
            code="${pair%%:*}"; vars_tpl="${pair##*:}"; break
        fi
    done
    [[ -n "$code" ]] || die "firmware OVMF introuvable (sudo pacman -S edk2-ovmf)"
    if [[ -n "$DISK" ]]; then
        vars="${DISK%.*}.OVMF_VARS.fd"
    else
        vars="$(mktemp --tmpdir sunflower-ovmf-vars.XXXXXX.fd)"
    fi
    [[ -f "$vars" ]] || cp "$vars_tpl" "$vars"
    args+=(
        -drive "if=pflash,format=raw,unit=0,file=$code,readonly=on"
        -drive "if=pflash,format=raw,unit=1,file=$vars"
    )
    info "UEFI : $code"
else
    info "BIOS : SeaBIOS (défaut de QEMU)"
fi

if [[ -n "$DISK" ]]; then
    if [[ ! -f "$DISK" ]]; then
        command -v qemu-img >/dev/null 2>&1 || die "qemu-img introuvable"
        info "création du disque $DISK ($DISK_SIZE)"
        qemu-img create -f qcow2 "$DISK" "$DISK_SIZE" >/dev/null
    fi
    args+=(-drive "file=$DISK,format=qcow2,if=virtio")
fi

if [[ "$BOOT_DISK" != true ]]; then
    args+=(-drive "file=$ISO,media=cdrom,readonly=on")
    [[ "$MODE" == bios ]] && args+=(-boot once=d)
fi

info "qemu-system-x86_64 ${args[*]}"
exec qemu-system-x86_64 "${args[@]}"
