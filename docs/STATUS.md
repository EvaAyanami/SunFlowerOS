# État réel du projet — 2026-12-03

Légende : ✅ écrit **et testé** · 🧪 écrit, testé seulement hors Linux (macOS, mode dégradé) ou par validation de syntaxe · ⬜ pas commencé.
Machine de développement : MacBook M1 (arm64), sans Docker ni QEMU → **aucune ISO construite, aucun démarrage testé.**

## Fondation
| Élément | État | Preuve |
|---|---|---|
| `sunflower-core` (hw, drivers, modules, pkg, ai, doctor, appearance, kcm, CLI) | ✅ | 25 tests `core/tests` |
| Modules optionnels + 6 profils d'installation | ✅ | tests de cohérence |
| Overlay ISO CachyOS + `scripts/build-iso.sh` | 🧪 | `bash -n`, motifs testés sur les vrais fichiers CachyOS-Live-ISO ; **jamais exécuté** |
| Installateur (Calamares CachyOS + netinstall Sunflower) | 🧪 | YAML validé, patch testé sur les vrais `settings.conf` ; **jamais lancé** |
| PKGBUILD (core, desktop, branding, welcome) | 🧪 | `bash -n` ; **makepkg jamais exécuté** |
| Dépôt pacman `[sunflower]` en ligne (requis pour l'ISO installable) | ⬜ | |

## Bureau
| Élément | État |
|---|---|
| Layout barre supérieure + Dock, layout « classique » | 🧪 exécuté contre une API Plasma simulée |
| Schémas de couleurs clair / sombre / contraste élevé | 🧪 générés depuis `tokens.json` |
| Raccourcis (Meta+Espace recherche, Meta+Tab Overview…) | 🧪 |
| Coins arrondis des fenêtres | ⬜ impossible sans effet KWin tiers (choix : non inclus) |

## Applications (Qt 6 / QML)
| Application | État |
|---|---|
| Welcome Center, System Center, Software Center, Debug Center, AI Center, Toolbox | 🧪 64 tests + chargement QML sans erreur (3 thèmes) ; commandes système (pkexec, pacman, chwd, flatpak) construites et prévisualisées, **jamais exécutées sur Linux** |
| Learning Lab, Project Studio, Network, Cybersecurity Lab, Windows, Virtualization, AI Lab, Gaming, Security, Backup, File Center, Terminal | ⬜ (icônes prêtes ; modules d'installation prêts) |

## Identité
| Élément | État |
|---|---|
| Palette, tokens, contrastes WCAG | ✅ `contrast_check.py` |
| Logo | 🧪 3 concepts — **choix en attente**, kit non construit |
| 18 icônes d'applications (hicolor 16→512 + SVG) | ✅ rendues et vérifiées visuellement |
| Fonds d'écran (3) | ✅ |

## Non vérifié (aucun résultat n'est revendiqué)
Boot BIOS/UEFI, Live, installation, Wayland/XWayland, pilotes AMD/NVIDIA/Intel/hybrides sur matériel réel,
audio, Wi-Fi, Bluetooth, performances, mises à jour. Prochaine étape : un hôte CachyOS x86_64
(`docs/BUILD_ISO.md`) puis `scripts/test-iso-qemu.sh`.

Captures (macOS, hors écran) : [docs/screenshots/](screenshots/).
