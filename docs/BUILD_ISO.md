# Construire l'ISO de Sunflower OS

> **État : jamais exécuté.** Les scripts ont été écrits et relus (syntaxe `bash -n`, motifs
> de remplacement testés sur une copie de CachyOS-Live-ISO du 2026-12-03), mais aucune ISO n'a
> été construite : il faut un hôte **Arch Linux ou CachyOS x86_64**.

## Principe

On ne maintient pas notre propre profil archiso. `scripts/build-iso.sh` :

1. vérifie l'hôte et que les fichiers générés sont à jour (schémas de couleurs, liste de
   paquets, netinstall — tous dérivés de `modules/*.toml` et `assets/branding/tokens.json`) ;
2. construit `packages/sunflower-{branding,core,desktop,welcome}` avec `makepkg` et crée un
   dépôt local `[sunflower]` (`repo-add`) dans `build/iso/repo/` ;
3. clone **CachyOS-Live-ISO** (`https://github.com/CachyOS/CachyOS-Live-ISO`, GPL-3.0) ;
4. applique l'overlay `iso/` sur son profil `archiso/` ;
5. lance la commande officielle `sudo ./buildiso.sh -p desktop -v -w`.

Une nouvelle version de CachyOS = relancer le script (il re-clone à chaque fois ;
`--cachyos-ref` permet de figer un commit).

## Prérequis (hôte Arch/CachyOS x86_64)

```sh
sudo pacman -S --needed archiso mkinitcpio-archiso git squashfs-tools grub   # README CachyOS
sudo pacman -S --needed base-devel rsync python librsvg                     # Sunflower
```

- ~30 Go d'espace libre, connexion Internet (paquets CachyOS/Arch téléchargés) ;
- utilisateur normal avec `sudo` (ne **pas** lancer le script en root : `makepkg` refuse).

## Le dépôt `[sunflower]` (obligatoire pour une ISO installable)

L'installateur de CachyOS installe **en ligne** (`pacstrap` + `packages`) : le disque cible
ne reçoit pas le contenu de l'ISO, il télécharge les paquets. Les paquets `sunflower-*`
doivent donc être publiés sur un serveur HTTP(S) :

```sh
# après un premier build, publier build/iso/repo/ (sunflower.db*, sunflower.files*, *.pkg.tar.zst)
rsync -av build/iso/repo/ serveur:/srv/repo/sunflower/x86_64/
scripts/build-iso.sh --repo-url 'https://exemple.org/sunflower/$arch'
```

(`$arch` entre apostrophes : c'est pacman qui le remplace.)

Le dépôt est ajouté **à la fin** de `pacman.conf` (`iso/pacman-sunflower.conf`), après
`[cachyos*]`, `[core]`, `[extra]`, `[multilib]` : pacman prenant un paquet dans le premier
dépôt qui le contient, Sunflower ne peut jamais remplacer un paquet CachyOS ou Arch.

Sans serveur : `scripts/build-iso.sh --live-only` produit une ISO de **démonstration** (session
live avec le bureau Sunflower) dont l'installateur est désactivé.

⚠️ Paquets **non signés** pour l'instant (`SigLevel = Optional TrustAll`). Avant toute
diffusion : clé GPG, `makepkg --sign`, `repo-add --sign`, `SigLevel = Required`.

## Commandes

```sh
scripts/build-iso.sh --repo-url 'https://exemple.org/sunflower/$arch'
scripts/build-iso.sh --live-only                       # démo sans installateur
scripts/build-iso.sh --repo-url URL --skip-packages    # réutilise build/iso/repo
scripts/build-iso.sh --repo-url URL --cachyos-ref <commit>
```

Résultat : `build/iso/CachyOS-Live-ISO/out/desktop/sunfloweros-desktop-linux-AAMMJJ.iso`
(+ `.sha256`, liste des paquets).

## Ce que l'overlay modifie dans CachyOS-Live-ISO

| Cible | Modification |
|---|---|
| `archiso/packages_desktop.x86_64` | + paquets de `iso/packages_sunflower.x86_64` absents de la liste (générée depuis les modules `base-desktop` et `sunflower-apps` : `python3 iso/tools/gen_packages.py`) |
| `archiso/pacman.conf` (construction) | + `[sunflower]` → `file://…/build/iso/repo` |
| `airootfs/etc/pacman.conf`, `airootfs/etc/pacman-more.conf` | + `[sunflower]` → `--repo-url` (CachyOS copie `pacman-more.conf` vers le système installé) |
| `airootfs/` | + `iso/airootfs/` : `sunflower-installer`, `sunflower-target-repo`, autostart de l'installateur dans la session live, entrée de menu « Installer Sunflower OS » |
| `airootfs/usr/share/calamares/branding/sunflower/` | branding Calamares + `logo.png`/`welcome.png` rendus depuis `assets/` |
| `airootfs/etc/calamares/modules/` | `netinstall-sunflower.conf`, `shellprocess-sunflowerrepo.conf` |
| `airootfs/usr/share/sunflower/calamares/` | `netinstall-sunflower.yaml` (généré) |
| `archiso/profiledef.sh` | `iso_name="sunfloweros"`, `iso_label="SUNFLOWER_AAAAMM"`, éditeur/application, permissions 755 de nos scripts |
| `util-iso.sh` | nom du fichier ISO (`cachyos-…` codé en dur → `sunfloweros-…`) |

Chaque remplacement vérifie d'abord que le motif attendu existe : si CachyOS change ses
fichiers, le script **s'arrête avec un message** au lieu de produire une ISO incohérente.
Les entrées de démarrage GRUB/syslinux utilisent `archisosearchuuid` (pas l'étiquette) :
changer `iso_label` ne les casse pas.

Détails de l'intégration Calamares : `installer/README.md`.

## Pourquoi le Welcome Center n'est pas dans `iso/airootfs`

Le système installé ne reçoit pas `airootfs` (installation en ligne). Le lancement du
Welcome Center au premier login est donc livré par le **paquet** `sunflower-welcome` :
`/etc/xdg/autostart/org.sunflower.welcome-firstrun.desktop` → `sunflower-welcome --first-run`
(ignoré dans la session live, où `/run/archiso` existe ; le Welcome Center gère son propre
drapeau « afficher au démarrage », et l'utilisateur peut désactiver l'entrée dans
Configuration du système → Démarrage automatique).

## Tester

```sh
scripts/test-iso-qemu.sh --uefi build/iso/CachyOS-Live-ISO/out/desktop/sunfloweros-*.iso
scripts/test-iso-qemu.sh --bios <iso>
scripts/test-iso-qemu.sh --uefi --disk /var/tmp/sunflower.qcow2 <iso>   # installation
scripts/test-iso-qemu.sh --uefi --disk /var/tmp/sunflower.qcow2 --boot-disk  # 1er démarrage
```

Machine virtuelle : q35, KVM, `virtio-vga` (ajouter `--gl` pour virgl), réseau virtio,
tablette USB. UEFI : OVMF de `edk2-ovmf` (variables copiées à côté du disque).
Paquets : `sudo pacman -S qemu-desktop edk2-ovmf`.

Liste de contrôle minimale (à consigner dans `tests/results/`, cf. `docs/TESTING.md`) :
démarrage BIOS et UEFI · session live Wayland · l'installateur s'ouvre avec le branding
Sunflower · groupe « Bureau Sunflower » présent et verrouillé · installation complète ·
premier démarrage : disposition barre + Dock, Welcome Center ouvert, Meta+Espace, Meta+Tab.

## Construire seulement les paquets

```sh
cd packages/sunflower-core && makepkg -sf     # idem pour les autres dossiers
```

Les PKGBUILD lisent l'arbre du dépôt (`$startdir/../..`) au lieu d'une source distante.
`sunflower-desktop` dépend de `sunflower-branding` : installer d'abord ce dernier, ou
utiliser `makepkg -d` (comme le fait `build-iso.sh`).
