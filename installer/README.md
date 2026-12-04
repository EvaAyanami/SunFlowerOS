# Installateur — Calamares de CachyOS + couche Sunflower

Sunflower OS **n'écrit pas d'installateur**. On réutilise Calamares tel que CachyOS le
livre, et on ajoute : un *branding*, une instance `netinstall` avec les composants Sunflower,
et une étape qui déclare le dépôt `[sunflower]` sur le système installé.

État : **rien de ceci n'a été exécuté** (pas d'hôte x86_64 Arch disponible). Ce qui suit
décrit ce qui a été lu dans les sources de CachyOS le 2026-12-03 et ce qui reste à vérifier.

## 1. Comment CachyOS livre Calamares (lu dans les sources)

| Élément | Où | Constat |
|---|---|---|
| Fork Calamares | `github.com/CachyOS/cachyos-calamares`, branche `cachyos` | Branding dans `src/branding/cachyos/` (`branding.desc`, `show.qml`, `calamares-sidebar.qml`, `stylesheet.qss`, images) |
| Paquet sur l'ISO | `CachyOS-Live-ISO/archiso/packages_desktop.x86_64` | `cachyos-calamares` |
| Lancement | `archiso/airootfs/usr/local/bin/calamares-online.sh` | Réinitialise les trousseaux, **réinstalle `cachyos-calamares` depuis les dépôts** (`pacman -Sy`), copie `/usr/share/calamares/settings_online.conf` → `/etc/calamares/settings.conf`, puis `pkexec-wrapper calamares -D6` |
| Mode d'installation | `settings_online.conf` | **En ligne** : `pacstrap` puis `packages@online` téléchargent les paquets. Le squashfs live n'est **pas** copié sur le disque : les fichiers de `airootfs` n'arrivent jamais sur le système installé |
| pacman.conf de la cible | `shellprocess-before-online.conf` | `cp /etc/pacman-more.conf ${ROOT}/etc/pacman.conf`, puis `detect-architecture` |
| Choix du bureau | `settings_online.conf` | `packagechooser@desktop` (config `packagechooser_desktop.conf`, non lue) puis `netinstall` |
| netinstall CachyOS | `src/modules/netinstall/netinstall.conf` | `groupsUrl` : d'abord le YAML distant de CachyOS, puis `file:///etc/calamares/modules/netinstall.yaml` (le premier qui se charge gagne, pas de fusion) |
| Variables shellprocess | `shellprocess_initialize_pacman.conf` | `${ROOT}` est utilisé par CachyOS → substitution confirmée par l'usage |

Conséquence : on **ne remplace pas** le `netinstall` de CachyOS (on perdrait ses groupes),
on ajoute une **seconde instance** `netinstall@sunflower`.

## 2. Ce que Sunflower ajoute

| Fichier du dépôt | Installé sur l'ISO dans | Rôle |
|---|---|---|
| `calamares/branding/sunflower/branding.desc` | `/usr/share/calamares/branding/sunflower/` | Textes, couleurs de la barre latérale, diaporama API v2 |
| `calamares/branding/sunflower/show.qml` | idem | Diaporama (5 diapositives, `import calamares.slideshow 1.0`) |
| `logo.png`, `welcome.png` | idem | **Générés** par `scripts/build-iso.sh` depuis `assets/` (rsvg-convert) |
| `calamares/modules/netinstall-sunflower.conf` | `/etc/calamares/modules/` | Instance `netinstall@sunflower`, `groupsUrl: file:///usr/share/sunflower/calamares/netinstall-sunflower.yaml`, `required: true` |
| `calamares/netinstall-sunflower.yaml` | `/usr/share/sunflower/calamares/` | Groupes **générés** depuis `modules/*.toml` (`tools/gen_netinstall.py`) |
| `calamares/modules/shellprocess-sunflowerrepo.conf` | `/etc/calamares/modules/` | Instance `shellprocess@sunflowerrepo` : `sunflower-target-repo ${ROOT}` |
| `../iso/airootfs/usr/local/bin/sunflower-target-repo` | `/usr/local/bin/` | Recopie la section `[sunflower]` du pacman.conf live vers `${ROOT}/etc/pacman.conf` si absente |
| `calamares/sunflower-calamares-setup` | `/usr/local/bin/` | Modifie `/etc/calamares/settings.conf` (voir §3) |
| `../iso/airootfs/usr/local/bin/sunflower-installer` | `/usr/local/bin/` | Lanceur : mêmes étapes que `calamares-online.sh`, plus `sunflower-calamares-setup` avant `calamares` |
| `../iso/airootfs/etc/xdg/autostart/org.sunflower.installer.desktop` | `/etc/xdg/autostart/` | Démarre `sunflower-installer` dans la session live (si `/run/archiso` existe) |

### Groupes netinstall (générés)

```
python3 installer/tools/gen_netinstall.py          # écrit calamares/netinstall-sunflower.yaml
python3 installer/tools/gen_netinstall.py --check  # échoue si le fichier n'est pas à jour
```

- un groupe par module ; seuls les paquets **dépôt** (pacman) y figurent ;
- modules `required = true` (Bureau Sunflower) : `critical`, `immutable`, `selected` — un
  échec arrête l'installation, sinon on obtiendrait un CachyOS sans Sunflower ;
- autres modules présélectionnés s'ils font partie du profil `standard` (option `--profile`) ;
- Flatpak, AUR et variantes GPU (ex. `ollama-cuda`) : **pas** dans Calamares ; le Welcome
  Center les propose au premier démarrage (la description du groupe le dit).
- Les profils de `profiles.toml` sont rappelés dans les descriptions : netinstall n'a pas de
  choix exclusif. Un vrai sélecteur de profil (`packagechooser@sunflowerprofile`) est une
  piste, non faite.

## 3. Modifications de `settings.conf` (`sunflower-calamares-setup`)

Testé sur les `settings.conf` et `settings_online.conf` de la branche `cachyos`
(récupérés le 2026-12-03) ; résultat relu avec un parseur YAML :

1. `branding: cachyos` → `branding: sunflower`
2. `instances:` + `netinstall@sunflower` et `shellprocess@sunflowerrepo`
3. `show` : `netinstall@sunflower` juste après `netinstall`
4. `exec` : `shellprocess@sunflowerrepo` juste après `shellprocess@before-online`
   (donc après la copie de `pacman-more.conf` vers la cible, avant `pacstrap`) ; à défaut,
   avant `pacstrap` / `packages`.

Idempotent. Si un repère manque, le script échoue et `sunflower-installer` affiche une erreur
au lieu de lancer une installation incomplète. Une copie d'origine est gardée
(`settings.conf.cachyos`).

## 4. Dépôt `[sunflower]` et installation en ligne

L'installation étant en ligne, les paquets `sunflower-*` doivent être **téléchargeables** :
`scripts/build-iso.sh --repo-url URL` écrit `[sunflower]` (à la fin, après les dépôts
CachyOS/Arch) dans `/etc/pacman.conf` **et** `/etc/pacman-more.conf` de l'ISO. Sans URL,
seule une ISO `--live-only` (sans installateur) peut être construite.

## 5. Non vérifié — à tester sur une vraie ISO

- [ ] Calamares cherche bien les configurations d'instance dans `/etc/calamares/modules/`
      avec `modules-search: [ local ]` (comportement documenté de Calamares, non observé ici).
- [ ] Le module `pacstrap` de CachyOS utilise le pacman.conf de la **cible** (ou de l'hôte) :
      dans les deux cas `[sunflower]` est présent, mais l'ordre exact n'a pas été lu (le code
      du module pacstrap n'a pas été lu).
- [ ] `packages@online` installe bien les groupes de **toutes** les instances netinstall
      (clé `packageOperations` partagée en global storage — comportement attendu de Calamares).
- [ ] `packagechooser@desktop` : si l'utilisateur choisit un autre bureau que KDE, le groupe
      « Bureau Sunflower » installe quand même Plasma. Décision à prendre (masquer le choix
      ou le forcer à KDE).
- [ ] `cachyos-kde-settings` (installé avec le bureau KDE de CachyOS) dépose des fichiers
      dans `/etc/skel` ; `sunflower-desktop` les neutralise au premier login (voir
      `docs/DESKTOP.md`). À observer sur une installation réelle.
- [x] `cachyos-hello` retiré de l'ISO live (build-iso.sh) : seul le Welcome Sunflower s'ouvre
      (fichier d'autostart non lu) : risque de deux fenêtres au démarrage.
- [ ] Le diaporama QML utilise un composant en ligne (`component SfSlide: Slide`) : requiert
      Qt ≥ 5.15 (Calamares de CachyOS : Qt 6 attendu, non vérifié).
- [ ] `sunflower-installer` recopie la logique de `calamares-online.sh` : à resynchroniser à
      chaque changement de ce script chez CachyOS.
- [ ] Paquets non signés (`SigLevel = Optional TrustAll`) : à remplacer par une clé de
      signature avant toute diffusion publique.

## Bureau verrouillé
L'installateur n'installe que le bureau Sunflower OS : `sunflower-calamares-setup` retire la page
« Bureau » de CachyOS et réécrit `/etc/calamares/modules/netinstall.conf` vers une copie filtrée des
groupes CachyOS (plus aucun autre bureau ; `KDE-Desktop`, base du bureau Sunflower, imposé et caché).
Test : `python3 -m unittest discover -s installer/tests` (aussi lancé en CI).
