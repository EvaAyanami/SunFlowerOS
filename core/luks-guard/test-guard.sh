#!/usr/bin/env bash
# Test réel (root, Linux) : volume LUKS2 dans un fichier, mots de passe simulés.
# Vérifie : remise à zéro après succès, compteur qui survit, effacement au N-ième échec.
set -euo pipefail
((EUID == 0)) || { echo "root requis"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'cryptsetup close sfg-test 2>/dev/null || true; losetup -d "$dev" 2>/dev/null || true; rm -rf "$t"' EXIT
truncate -s 64M "$t/disk"; dev=$(losetup --find --show "$t/disk")
printf 'bon-mot-de-passe' | cryptsetup luksFormat -q --type luks2 --pbkdf pbkdf2 --pbkdf-force-iterations 1000 "$dev" -
echo "MAX_FAILURES=5" > "$t/conf"
run() {  # run <fichier de mots de passe, un par ligne>
    cp "$1" "$t/answers"
    SFG_CONF="$t/conf" SFG_DEVICE="$dev" SFG_NAME=sfg-test SFG_POWEROFF=true \
        SFG_ASK='head -n1 "'"$t"'/answers"; sed -i 1d "'"$t"'/answers"' "$here/sunflower-luks-guard"
}
counter() { cryptsetup luksDump "$dev" | sed -n 's/^Subsystem:[[:space:]]*sunflower-failures=//p'; }
fail() { echo "ÉCHEC : $*"; exit 1; }

printf 'faux\nfaux\nbon-mot-de-passe\n' > "$t/a1"; run "$t/a1" || fail "déverrouillage après 2 échecs"
[[ -e /dev/mapper/sfg-test ]] || fail "volume non ouvert"
[[ "$(counter)" == 0 ]] || fail "compteur non remis à zéro ($(counter))"
cryptsetup close sfg-test
echo "OK 1 : 2 échecs puis succès → ouvert, compteur à 0"

cryptsetup config --subsystem "sunflower-failures=3" "$dev"   # 3 échecs lors d'un démarrage précédent
printf 'faux\nfaux\n' > "$t/a2"
run "$t/a2" && fail "aurait dû échouer"
printf 'bon-mot-de-passe' | cryptsetup open --test-passphrase --key-file=- "$dev" &&
    fail "les clés existent encore après 5 échecs d'affilée"
echo "OK 2 : 3 échecs précédents + 2 → clés détruites, ancien mot de passe refusé"
echo "TOUS LES TESTS PASSENT"
