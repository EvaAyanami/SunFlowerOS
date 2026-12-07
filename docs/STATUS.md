# État réel du projet

Une ligne par livrable du cahier des charges. `scripts/progress.py` calcule le pourcentage affiché
dans le README à partir de ce tableau : ✅ = 1 point, 🧪 = ½ point, ⬜ = 0.

- ✅ écrit **et testé** (tests automatisés ou vérification visuelle)
- 🧪 écrit, mais testé seulement hors Linux (macOS) ou par validation de syntaxe : **jamais exécuté sur CachyOS**
- ⬜ pas commencé (ou seulement préparé)

ISO construite en CI (GitHub Actions) et démarrée dans QEMU (UEFI + BIOS) avec captures ; installation complète et matériel réel **non testés**.

| Livrable | État | Détail |
|---|---|---|
| Base CachyOS configurée | 🧪 | overlay sur CachyOS-Live-ISO, jamais construit |
| Détection et pilotes AMD / NVIDIA / Intel / hybride | 🧪 | `sunflower-core` testé sur des sorties lspci réelles ; jamais sur matériel |
| Logo original + kit | ✅ | `assets/branding/`, rendu vérifié de 16 à 512 px |
| Design system (tokens + composants QML) | ✅ | contrastes WCAG vérifiés, composants chargés dans 3 thèmes |
| Icônes des applications | ✅ | 31 icônes, 16 → 512 px, et thème d'icônes Sunflower |
| Fonds d'écran | ✅ | 3 fonds |
| Bureau Sunflower (îlots, Dock, lanceur, contrôles, décoration) | ✅ | vraie session Plasma 6.8 capturée en CI, clair et sombre : [capture](screenshots/desktop-dark.png) ; disposition Classic et matériel réel non vérifiés |
| Dock | ✅ | visible au démarrage réel de l'ISO (QEMU, CI) : [capture](screenshots/live-installer.png) |
| Barre supérieure | ✅ | visible au démarrage réel de l'ISO (QEMU, CI) |
| Centre de contrôle | 🧪 | zone de notification Plasma (native), non personnalisée |
| Welcome Center | 🧪 | tests + captures ; commandes système jamais exécutées |
| System Center | 🧪 | |
| Software Center | 🧪 | |
| AI Center | 🧪 | client Ollama testé contre un faux serveur |
| Debug Center | 🧪 | |
| Toolbox | 🧪 | |
| Mises à jour sans réinstallation | 🧪 | `sunflower update` + page du Welcome et du System Center ; script root testé en syntaxe, jamais lancé sur CachyOS |
| Chiffrement + effacement après 5 échecs (options) | 🧪 | chiffrement : installateur CachyOS ; effacement **testé en CI sur un vrai volume LUKS2** (2 scénarios OK), jamais au démarrage réel |
| Learning Lab | 🧪 | 4 cours × 5 leçons, exercices simulés (jamais exécutés) ; tests |
| Project Studio | 🧪 | modèles via les vrais outils, build/test/git ; tests |
| Network Center | 🧪 | Réseau : ip, nmcli, diagnostics ; tests sur sorties écrites à la main |
| Cybersecurity Lab | 🧪 | labos limités aux réseaux privés, avertissement légal ; tests |
| Windows Center | 🧪 | préfixes Wine, Bottles ; tests sur fixtures |
| Virtualization Center | 🧪 | KVM / libvirt / virt-install ; tests sur fixtures |
| AI Lab | 🧪 | compatibilité (estimation) + vraie mesure tokens/s via Ollama ; testé contre un faux serveur |
| Gaming Center | 🧪 | lanceurs, profils d'énergie, MangoHud ; tests sur fixtures |
| Security Center | 🧪 | pare-feu, ports, services, lynis/clamav ; tests sur fixtures |
| Backup Center | 🧪 | restic (+ check systématique), snapper ; tests sur fixtures |
| File Center | 🧪 | compagnon de Dolphin : favoris, récents, aperçus ; tests |
| Terminal | 🧪 | profils et couleurs Konsole, SSH, mode explication ; tests |
| Installateur (Calamares + profils) | 🧪 | moteur CachyOS, interface Sunflower, bureau imposé ; s'ouvre seul dans le live en UEFI et BIOS (QEMU, CI) : [capture](screenshots/live-installer.png) ; installation jamais menée jusqu'au bout |
| Image Live | ✅ | démarre en UEFI et BIOS (QEMU, CI) jusqu'au bureau Sunflower ; écran Plymouth : [capture](screenshots/live-boot-plymouth.png) |
| ISO installable | 🧪 | construite en CI avec le dépôt `[sunflower]` ; démarrage vérifié en CI, installation complète non testée. **ISO 261207 : écran noir sur les PC sans AVX-512** (module de décoration compilé pour le processeur du serveur, constaté dans UTM) ; corrigé dans sunflower-decoration 6.8.4-2, nouvelle ISO à vérifier |
| Scripts de build | ✅ | build-iso.sh a produit l'ISO en CI |
| Paquets (PKGBUILD) | ✅ | makepkg réussi sur Arch Linux en CI (GitHub Actions) |
| Dépôt pacman `[sunflower]` publié | ✅ | release « repo » du dépôt GitHub, mise à jour à chaque push (paquets non signés) |
| Tests automatisés | ✅ | 27 (core, aussi lancés sur Arch en CI) + 122 (applications) |
| Documentation | ✅ | |
| Roadmap | ✅ | |
| Rapport de compatibilité | 🧪 | écrit, aucun résultat matériel |
| Rapport des fonctionnalités (ce fichier) | ✅ | |

## Non vérifié (aucun résultat n'est revendiqué)
Boot BIOS/UEFI, Live, installation, Wayland/XWayland, pilotes sur matériel réel, audio, Wi-Fi,
Bluetooth, performances, exécution réelle des mises à jour. Prochaine étape : un hôte CachyOS x86_64 (`docs/BUILD_ISO.md`).

Captures (macOS, hors écran) : [docs/screenshots/](screenshots/).
