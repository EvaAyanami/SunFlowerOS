# Sunflower OS

Distribution Linux basée sur **CachyOS**, avec un bureau **KDE Plasma 6** pensé pour être aussi simple
que Zorin OS et aussi agréable que macOS : barre supérieure, Dock, vue des fenêtres (Overview),
recherche globale (KRunner), et une suite d'applications Sunflower qui configurent réellement le système.

> **État : pré-alpha (v0.1).** Aucune ISO n'a encore été construite ni démarrée : la machine de
> développement actuelle est un Mac Apple Silicon, et l'ISO exige un hôte CachyOS/Arch x86_64.
> Voir [docs/STATUS.md](docs/STATUS.md) pour la liste exacte de ce qui fonctionne et de ce qui est testé.

<!-- progress:start -->
**Avancement : 45 %** `█████████░░░░░░░░░░░`

✅ 10 livrables testés · 🧪 15 écrits mais non testés sur Linux · ⬜ 14 à faire — détail dans [docs/STATUS.md](docs/STATUS.md)
<!-- progress:end -->

![Logo](assets/branding/png/logo-horizontal-light-1024.png)

## Principe
CachyOS reste intact (noyaux, dépôts optimisés, `chwd` pour les pilotes, Calamares) ;
Sunflower ajoute une couche de paquets (`sunflower-core`, `sunflower-desktop`, `sunflower-branding`,
`sunflower-welcome`) et des modules optionnels (gaming, IA locale, dev, cybersécurité, virtualisation…).
Détails : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/TECHNOLOGY_DECISIONS.md](docs/TECHNOLOGY_DECISIONS.md).

## Arborescence
| Dossier | Contenu |
|---|---|
| `core/` | bibliothèque Python + CLI `sunflower` (matériel, pilotes, modules, IA, diagnostic, apparence) |
| `modules/` | manifestes TOML des modules optionnels et profils d'installation |
| `applications/` | applications Qt6/QML (Welcome, System, Software, Debug, AI Center, Toolbox) |
| `desktop/` | look-and-feel Plasma, schémas de couleurs, configuration par défaut |
| `installer/` | branding Calamares et liste netinstall générée depuis `modules/` |
| `iso/`, `scripts/` | overlay sur le profil ISO de CachyOS, scripts de build et de test QEMU |
| `packages/` | PKGBUILD des paquets Sunflower |
| `assets/` | logo, identité visuelle, fonds d'écran |
| `docs/` | documentation |

## Essayer la CLI (n'importe quel Linux, Python ≥ 3.11)
```bash
cd core
python3 -m sunflower_core hw              # matériel détecté
python3 -m sunflower_core drivers         # pilote recommandé (n'installe rien sans --apply)
python3 -m sunflower_core modules list
python3 -m sunflower_core modules install gaming   # affiche les commandes ; --yes pour exécuter
python3 -m sunflower_core ai --vram 8      # modèles locaux adaptés (estimations)
python3 -m sunflower_core doctor -o rapport.md
python3 -m unittest discover -s tests
```

## Licences
Code : GPL-3.0-or-later ([LICENSE](LICENSE)). Assets graphiques : CC BY-SA 4.0.
Aucun logo ou élément d'Apple, de CachyOS ou de Zorin OS n'est utilisé.
