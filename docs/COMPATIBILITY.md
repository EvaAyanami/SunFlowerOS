# Compatibilité matérielle — GPU

> **Tout ce document est « non testé sur matériel ».** Sunflower OS n'a encore démarré sur
> aucune machine. Les informations sur `chwd` viennent de son code source
> (`github.com/CachyOS/chwd`, fichier `profiles/pci/graphic_drivers/profiles.toml` et
> `src/args.rs`, lus le 2026-12-03). Les résultats de tests seront consignés dans
> `tests/results/` (voir `docs/TESTING.md`).

## Qui installe les pilotes ?

Sunflower **délègue à `chwd`** (CachyOS Hardware Detection) : c'est lui qui choisit et
installe un *profil* selon les identifiants PCI (classe, fabricant, modèle). Sunflower ne
réimplémente rien : `sunflower-core` (`drivers.py`) explique la situation, affiche la
commande, puis lance `pkexec chwd -a` sur confirmation (décision D2, `TECHNOLOGY_DECISIONS.md`).

Commandes `chwd` (d'après `src/args.rs`) :

| Commande | Effet |
|---|---|
| `chwd --list` | profils disponibles pour les périphériques de cette machine |
| `chwd --list-installed` | profils installés |
| `chwd --list-all` | tous les profils connus |
| `chwd -d --list` | idem avec détails (`--detail`) |
| `sudo chwd -a` | configuration automatique (`--autoconfigure`, classe `any` par défaut) |
| `sudo chwd -i <profil>` | installer un profil (`-f` pour forcer la réinstallation) |
| `sudo chwd -r <profil>` | retirer un profil |
| `chwd -c <profil>` | vérifier un profil |

## Matrice

| Matériel | Profil `chwd` | Paquets principaux (profil) | État |
|---|---|---|---|
| **AMD** Radeon (amdgpu) | `amd` | `mesa`, `vulkan-radeon` (RADV), `xf86-video-amdgpu`, `linux-firmware-amdgpu` (+ 32 bits) | non testé sur matériel |
| **Intel** (iGPU, Arc) | `intel` | `mesa`, `vulkan-intel` (ANV), `linux-firmware-intel`, pilote VA-API selon le modèle | non testé sur matériel |
| **NVIDIA** Turing et plus récent (GTX 16xx, RTX) | `nvidia-open-dkms` | `nvidia-utils`, `egl-wayland`, `nvidia-settings`, modules ouverts : `linux-cachyos*-nvidia-open` précompilés pour les noyaux CachyOS, sinon `nvidia-open-dkms` | non testé sur matériel |
| **NVIDIA** Maxwell / Pascal / Volta (GTX 9xx, 10xx…) | `nvidia-dkms-580xx` (liste d'IDs `nvidia-580.ids`) | branche propriétaire 580xx : `nvidia-580xx-utils`, `nvidia-580xx-settings` | non testé sur matériel |
| **NVIDIA** Kepler et plus ancien (IDs des branches 470/390) | `nouveau` | `mesa`, `nouveau-fw` (pilote libre ; performances 3D limitées) | non testé sur matériel |
| **Portable hybride** Intel/AMD + NVIDIA | `nvidia-open-dkms.prime` ou `nvidia-dkms-580xx.prime` (types de châssis portables) | + `nvidia-prime`, `switcheroo-control` (service activé) ; `nvidia-powerd` activé sauf Turing, qui reçoit `NVreg_DynamicPowerManagement=0x02` | non testé sur matériel |
| **Hybride** AMD + AMD / Intel + AMD | `amd` / `intel` (Mesa pour les deux) | PRIME Mesa : `DRI_PRIME=1 <appli>` | non testé sur matériel |
| **VM QEMU/KVM** | `qemu` | `spice-vdagent`, `qemu-guest-agent`, `vulkan-virtio` | non testé |
| **VM VirtualBox** | `virtualbox` | `virtualbox-guest-utils` | non testé |
| **VM VMware** | `vmware` | `open-vm-tools`, `xf86-input-vmmouse`, `vulkan-swrast` | non testé |
| Inconnu | `fallback` | `mesa`, `vulkan-swrast`, `xf86-video-vesa` | non testé |

Remarques tirées du code des profils :
- les profils NVIDIA écrivent `/etc/mkinitcpio.conf.d/10-chwd-kms.conf` qui **retire le hook
  `kms`** de l'initramfs (supprimé quand on retire le profil) ;
- les profils NVIDIA d'un même groupe (`driver_conflict_group = "nvidia"`) s'excluent.

## GPU hybrides (PRIME render offload)

Par défaut, le bureau tourne sur le GPU intégré (économie de batterie) ; une application
peut être lancée sur le GPU NVIDIA :

- `prime-run <commande>` (paquet `nvidia-prime`, installé par le profil `.prime`) ;
- Steam : options de lancement du jeu → `prime-run %command%` ;
- Plasma : clic droit sur une application → *Lancer avec la carte graphique dédiée* (proposé
  quand `switcheroo-control` tourne — attendu, non observé) ;
- vérification : `prime-run glxinfo | grep "OpenGL renderer"` (paquet `mesa-utils`).

## `nvidia_drm.modeset` (Wayland)

Wayland avec NVIDIA exige le *kernel modesetting* (`nvidia_drm.modeset=1`). Les versions
récentes du pilote l'activent par défaut (à partir de la branche 560 selon les notes de
version NVIDIA — **à vérifier**). Contrôle sur la machine :

```sh
cat /sys/module/nvidia_drm/parameters/modeset   # attendu : Y
```

Si `N` : ajouter `nvidia_drm.modeset=1` à la ligne de commande du noyau (fichier du
chargeur d'amorçage choisi à l'installation : `/etc/default/grub` puis
`grub-mkconfig -o /boot/grub/grub.cfg`, ou l'entrée systemd-boot / Limine correspondante),
puis redémarrer. Note : les profils `chwd` lus ne posent **pas** ce paramètre eux-mêmes
(ils retirent seulement le hook `kms` de l'initramfs).

## Récupération

### L'écran reste noir après l'installation d'un pilote

1. Passer en console : **Ctrl+Alt+F3**, se connecter.
2. Voir ce qui est installé : `chwd --list-installed`.
3. Retirer le profil fautif puis revenir au pilote libre ou à la détection auto :
   ```sh
   sudo chwd -r nvidia-open-dkms        # nom exact donné par --list-installed
   sudo chwd -a                          # ou : sudo chwd -i nouveau
   sudo reboot
   ```

### Démarrer sans le pilote graphique

Dans le menu du chargeur d'amorçage, éditer l'entrée (touche `e` sous GRUB) et ajouter à la
ligne du noyau :
- `nomodeset` (affichage de base, sans accélération), ou
- `module_blacklist=nvidia,nvidia_modeset,nvidia_uvm,nvidia_drm` (c'est ce que fait l'entrée
  « NVIDIA désactivé » de l'ISO live CachyOS, `archiso/grub/grub.cfg`).

### Autre noyau / entrée de secours

Si un noyau `linux-cachyos-lts` est installé, il apparaît comme entrée séparée : l'utiliser
si le noyau principal ne démarre plus. Les images *fallback* de mkinitcpio (si le preset les
génère sur l'installation CachyOS — **non vérifié**) contiennent tous les modules.

### Revenir à une version précédente d'un pilote

pacman garde les paquets dans `/var/cache/pacman/pkg/` :

```sh
ls /var/cache/pacman/pkg/ | grep nvidia-utils
sudo pacman -U /var/cache/pacman/pkg/nvidia-utils-<version>-x86_64.pkg.tar.zst \
               /var/cache/pacman/pkg/<module-noyau-assorti>.pkg.tar.zst
```

Les modules noyau et `nvidia-utils` doivent avoir **exactement la même version**. Sur Btrfs
avec instantanés (module « Sauvegardes » : `snapper`), restaurer l'instantané précédant la
mise à jour est l'option la plus simple.

## À tester en priorité (quand du matériel sera disponible)

- [ ] VM QEMU/KVM UEFI + BIOS (`scripts/test-iso-qemu.sh`), avec et sans `--gl`
- [ ] Portable Intel seul · AMD seul (APU) · desktop AMD dGPU
- [ ] NVIDIA RTX (open) sur bureau · portable hybride Intel + RTX (PRIME, veille, batterie)
- [ ] NVIDIA Pascal (branche 580xx) · NVIDIA Kepler (nouveau)
- [ ] Chaque cas : session Wayland, Overview, gestes, multi-écran, veille/reprise,
      `sunflower doctor`, journal `journalctl -b -p warning`
