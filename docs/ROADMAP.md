# Roadmap

Statut honnête à chaque jalon : ✅ fait et testé · 🧪 écrit, non testé sur Linux réel · ⬜ à faire.

## v0.1 — Fondation (en cours)
- ✅ Architecture, décisions techniques, licences
- ✅ `sunflower-core` : détection GPU (lspci/sysfs), plan de pilotes (délégué à chwd), modules, IA, diagnostic, apparence — 25 tests unitaires
- 🧪 Bureau Plasma 6 (layout barre supérieure + Dock, schémas de couleurs, raccourcis)
- 🧪 Overlay ISO CachyOS + script de build, branding Calamares, netinstall généré
- 🧪 PKGBUILD des paquets Sunflower
- 🧪 Welcome Center, System Center, Software Center, Debug Center, AI Center, Toolbox (testés hors Linux en mode dégradé)

## v0.2 — Premier ISO amorçable
- ⬜ Construire l'ISO sur un hôte CachyOS x86_64 (impossible sur la machine de dev actuelle : Mac Apple Silicon)
- ⬜ Tests QEMU BIOS + UEFI, installation complète, premier démarrage → Welcome Center
- ⬜ Dépôt pacman `[sunflower]` signé (clé GPG du projet) + CI GitHub Actions (conteneur archlinux)
- ⬜ Tests matériels réels : AMD, NVIDIA (Turing+ et Pascal), Intel, hybride portable

## v0.3 — Applications avancées
- ⬜ Learning Lab (parcours, terminal pédagogique simulé, XP/badges)
- ⬜ Network Center, Backup Center (restic/borg + vérification), Security Center
- ⬜ Virtualization Center (libvirt via D-Bus/`virsh`), Windows Center (préfixes Wine), Gaming Center (profils, MangoHud)

## v0.4 — Finitions
- ⬜ Project Studio (probablement : intégration Kate/VS Code OSS + assistant « Learn This Project » plutôt qu'un IDE maison)
- ⬜ AI Lab (benchmarks mesurés sur la machine, export)
- ⬜ Thème Plymouth, SDDM, icônes d'applications, traductions (anglais)
