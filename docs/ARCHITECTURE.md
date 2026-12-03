# Architecture de Sunflower OS

## Principe : une couche au-dessus de CachyOS, pas un fork d'Arch

Sunflower OS = **CachyOS inchangé** (dépôts, noyaux `linux-cachyos*`, optimisations x86-64-v3/v4,
scheduler, `chwd`, mises à jour pacman) **+ une couche Sunflower** livrée sous forme de paquets.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Applications Sunflower (Qt6 / QML, Python)                           │
│  Welcome · System · Software · AI · Debug · Network · … Centers      │
├──────────────────────────────────────────────────────────────────────┤
│ sunflower-core  (bibliothèque Python + CLI `sunflower`)              │
│  hw · drivers · modules · pkg · ai · doctor · appearance             │
├──────────────────────────────────────────────────────────────────────┤
│ Bureau : KDE Plasma 6 + KWin (Wayland, XWayland)                     │
│  look-and-feel Sunflower : barre supérieure + Dock, Overview,        │
│  KRunner (recherche), Dolphin + aperçus, schémas de couleurs         │
├──────────────────────────────────────────────────────────────────────┤
│ CachyOS : noyau, dépôts, chwd (pilotes), pacman, Calamares, systemd  │
└──────────────────────────────────────────────────────────────────────┘
```

## Paquets Sunflower (dossier `packages/`)

| Paquet | Contenu |
|---|---|
| `sunflower-branding` | logos, fonds d'écran, os-release override, splash |
| `sunflower-core` | bibliothèque + CLI `sunflower`, manifestes de modules |
| `sunflower-desktop` | look-and-feel Plasma, schémas de couleurs, défauts `/etc/xdg` |
| `sunflower-welcome` | Welcome Center (autostart au premier démarrage) |
| `sunflower-meta-<profil>` | méta-paquets des profils d'installation |

Ces paquets sont servis par un dépôt pacman dédié (`[sunflower]`) ajouté *après* les dépôts
CachyOS dans `pacman.conf` : Sunflower n'écrase jamais un paquet CachyOS.

## Modules optionnels

Chaque module (gaming, IA, dev, cyber, virtualisation…) est un fichier TOML dans `modules/`.
Il liste les paquets dépôts, Flatpak et (optionnellement) AUR. Le même manifeste alimente :
l'installateur (profils), le Welcome Center, le Software Center et la CLI
(`sunflower modules install gaming`). Une seule source de vérité → pas de divergence.

## Privilèges

Les applications tournent en utilisateur. Toute action système passe par `pkexec`
(Polkit) avec une commande explicite affichée à l'utilisateur avant exécution.
`sunflower-core` construit les commandes ; il n'exécute rien en root de lui-même
(mode `--dry-run` par défaut dans la CLI pour les opérations système).

## ISO

L'ISO est construite avec les outils officiels CachyOS (`CachyOS-Live-ISO`, archiso,
`buildiso.sh -p desktop`). `iso/` contient un **overlay** appliqué sur leur profil :
paquets supplémentaires, fichiers `airootfs`, branding Calamares. Voir `BUILD_ISO.md`.
