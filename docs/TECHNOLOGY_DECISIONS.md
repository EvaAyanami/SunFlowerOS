# Décisions techniques

Chaque décision : options comparées, choix, raison. Licences vérifiées le 2026-12-03.

## D1 — Base : overlay sur le profil ISO CachyOS
- **Options** : (a) Arch depuis zéro avec archiso ; (b) fork complet de CachyOS-Live-ISO ;
  (c) overlay appliqué sur un clone de CachyOS-Live-ISO + dépôt `[sunflower]`.
- **Choix : (c).** On garde `buildiso.sh`, les paquets, `profiledef.sh` et les mises à jour
  de CachyOS ; on ajoute nos paquets et fichiers. Une mise à jour de CachyOS = re-cloner.
- CachyOS-Live-ISO : GPL-3.0. Build : `sudo ./buildiso.sh -p desktop -v -w` sur hôte Arch/CachyOS
  (`archiso mkinitcpio-archiso git squashfs-tools grub`). Listes : `archiso/packages_desktop.x86_64`.

## D2 — Pilotes GPU : déléguer à `chwd`
- `chwd` (CachyOS Hardware Detection, Rust, GPL-3.0) installe les profils matériels
  (`chwd -a`). Le réimplémenter serait plus fragile.
- `sunflower-core.drivers` **ne remplace pas chwd** : il détecte et *explique* (fabricant,
  GPU hybride, VM, recommandation) et produit un diagnostic après installation. L'exécution
  passe par `chwd`. Repli documenté si chwd est absent (Arch pur).

## D3 — Bureau : KDE Plasma 6
- **Options** : GNOME + extensions (Zorin OS est basé sur GNOME), Plasma 6, COSMIC, Hyprland.
- **Choix : Plasma 6.** Raisons : édition proposée par CachyOS ; layouts scriptables
  (`layout.js` dans un look-and-feel) → barre supérieure + Dock *sans extension tierce qui
  casse à chaque version* (problème connu des extensions GNOME) ; Overview KWin ≈ Mission
  Control ; KRunner ≈ Spotlight ; Dolphin + aperçus ; Wayland mature, NVIDIA explicit sync.
- Zorin : on reprend ses *principes* (layouts choisissables façon Windows / macOS, simplicité),
  pas son code ni ses thèmes. Plasma permet ces layouts nativement.

## D4 — Applications : Python 3 + PySide6 (Qt 6 / QML)
- Cohérent avec Plasma (Qt), dépendance déjà présente sur le système, rapide à itérer,
  LGPL-3.0. Alternative Rust + GTK4 écartée : toolkit étranger à Plasma.
- Logique métier dans `sunflower-core` (stdlib uniquement, testable sans GUI).

## D5 — Installateur : Calamares (celui de CachyOS)
- Calamares (GPL-3.0) est l'installateur de CachyOS. On fournit un **branding** Calamares et
  la liste `netinstall` générée depuis `modules/*.toml`. Écrire un installateur maison serait
  un risque majeur (partitionnement, chiffrement, bootloader) sans bénéfice.

## D6 — Logiciels : PackageKit ? Non — pacman/Flatpak directs via Polkit
- Discover (PackageKit) reste disponible. Le Software Center Sunflower appelle `pacman`,
  `flatpak` et, sur consentement explicite, un helper AUR (`paru`), et affiche la provenance
  (« Dépôt CachyOS », « Arch », « Flathub », « AUR — non vérifié »).

## D7 — IA locale : Ollama par défaut, llama.cpp en option
- Ollama (MIT) : gestion de modèles simple, CUDA / ROCm / CPU. llama.cpp (MIT) pour Vulkan
  (utile sur GPU AMD non supportés par ROCm). Estimations mémoire calculées, jamais de
  benchmark inventé : l'AI Lab mesure sur la machine.

## D8 — Polices et licences des assets
- Typographie : **Inter** (OFL-1.1) pour l'UI, **JetBrains Mono** (OFL-1.1) pour le code.
  Le logo est dessiné en formes SVG (pas de police embarquée). Aucun asset Apple, Zorin ou
  CachyOS n'est copié.

## D9 — Apparence : dessin original sur les moteurs KDE
- Décoration, style Plasma, contrôles **Kvantum** et icônes sont dessinés pour Sunflower et
  générés depuis `tokens.json` : aucune copie de WhiteSur, de MacTahoe, de macOS ni d'asset Apple.
- **Kvantum** (GPL-3.0, dépôt Arch) plutôt qu'un style Qt compilé : un SVG et un fichier de
  réglages suffisent.
- **Décoration** : Aurorae recompilé avec un correctif court (`sunflower-decoration`), parce que
  l'original n'arrondit pas les coins bas. Écarté : l'effet KDE-Rounded-Corners (voir DESKTOP.md §5).
- **Icônes** : thème Sunflower pour ce que l'on voit tous les jours, Breeze pour le reste. Un thème
  complet est hors de portée.
- Démarrage : Plymouth `two-step` (module fourni par plymouth) plutôt qu'un script Plymouth.
