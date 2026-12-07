#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Prépare un conteneur Arch jetable (root) puis lance ci-desktop-shots.sh. CI seulement.
set -euo pipefail
pacman-key --init
pacman-key --populate
pacman-key --recv-keys F3B607488DB35A47 --keyserver keyserver.ubuntu.com
pacman-key --lsign-key F3B607488DB35A47
printf '\n[cachyos]\nServer = https://mirror.cachyos.org/repo/$arch/$repo\n' >> /etc/pacman.conf
sed -i '/NoExtract/d' /etc/pacman.conf     # l'image retire les fichiers de langue
pacman -Syu --noconfirm glibc git rsync python librsvg plasma-desktop plasma-workspace kwin \
    aurorae krunner kdeplasma-addons dolphin konsole kdialog systemsettings spectacle ark kate \
    plasma-nm plasma-pa bluedevil powerdevil kscreen kvantum firefox inter-font ttf-jetbrains-mono \
    pyside6 mesa gdb xdg-user-dirs plasma-systemmonitor kinfocenter partitionmanager
echo 'fr_FR.UTF-8 UTF-8' > /etc/locale.gen && locale-gen

useradd builder -m
echo "builder ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers
chmod a+rw /dev/dri/*
chmod -R a+rw .
git config --system --add safe.directory '*'
sudo -H -u builder scripts/build-iso.sh --packages-only --workdir "$PWD/build/iso"
pacman -Udd --noconfirm build/iso/repo/sunflower-{branding,core,desktop,welcome,decoration}-*.pkg.tar.*
mkdir -p shots && chown builder shots
sudo -H -u builder scripts/ci-desktop-shots.sh shots
