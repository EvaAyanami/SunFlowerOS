# Sunflower OS — Guide d'identité visuelle

> **Statut : v1.0 — identité validée.** Direction retenue : **« Couronne de Fibonacci »**.
> Le logo, la palette, les tokens du design system (`tokens.json`), la typographie et les fonds
> d'écran sont définitifs. Les concepts écartés restent archivés dans `concepts/`.

## 1. Personnalité

Chaleureux, clair, précis. Sunflower OS associe la puissance d'une base CachyOS à la simplicité
d'un bureau KDE Plasma 6 inspiré de macOS. L'identité doit évoquer :

- **le soleil et le tournesol** — chaleur, lumière, ouverture ;
- **la technologie** — géométrie exacte, algorithme (la phyllotaxie, l'angle d'or 137,5°) ;
- **l'évolution** — croissance, mouvement, rotation.

Mots-clés : *lumineux, calme, soigné, accessible, vivant*.

## 2. Logo

### Concept

Le symbole est une **couronne de 21 rayons** inclinés autour d'un **cœur semé de 21 graines**.
Les graines sont placées comme dans un vrai capitule de tournesol : chacune tourne de l'**angle
d'or (137,5°)** par rapport à la précédente (phyllotaxie de Vogel), et 21 est un nombre de
Fibonacci. La nature fournit la forme, l'algorithme fournit la construction : c'est l'alliance
de la chaleur et de la technique. Les rayons, tous inclinés de 12° dans le même sens, mettent la
fleur en rotation — une distribution qui évolue en continu.

Le symbole a été comparé aux logos de CachyOS (« C »/vortex vert-sarcelle), d'Apple et de Zorin OS
(Z en bandes dans un hexagone), ainsi qu'à des marques « soleil »/« spirale » (Debian, Grafana,
Let's Encrypt, Realm) : aucune ressemblance de silhouette. Une recherche d'antériorité de marque
reste recommandée avant tout dépôt.

### Construction (grille 256 × 256, centre 128, 128)

| Élément | Symbole complet | Coupe petite taille |
|---|---|---|
| Rayons | 21 capsules, largeur 16, longueur 54, base sur le cercle r = 68, inclinaison +12° | 13 capsules, largeur 22, longueur 50, base r = 74, +12° |
| Cœur | disque r = 56, couleur graine | disque r = 58, couleur graine |
| Graines / œil | 21 graines en phyllotaxie : graine *k* à `c·√(k−½)` (c = 44/√21), angle `k × 137,5°`, diamètre 8,4 → 14,8 | un « œil » or r = 22 au centre |
| Écart rayons–cœur | 12 (≥ 1 px dès 22 px) | 16 |

- Version **monochrome** : une seule couleur, graines **évidées** (vrais trous, `fill-rule` respecté).
- Version **inversée** (blanc sur sombre) : affinée pour compenser l'irradiation — rayons −1,5,
  cœur −1, graines +0,5.
- **Lanceur** (`logo-start-here*.svg`, 22–32 px) : 12 rayons de largeur 26, cœur r = 62, œil r = 26.
- Les angles non orthogonaux sont voulus (21 divisions de 360°, inclinaison 12°).
- Générateur reproductible : `build_logo.py` (PySide6) ; primitives et mot-symbole dans
  `concepts/build_concepts.py`.

### Mot-symbole

« sunflower OS » est **dessiné géométriquement**, sans police : monoline à bouts ronds, hauteur
d'x 100, ascendantes et capitales 136, graisse 17, « o » et « O » élargis, « s » construit sur deux
demi-ellipses, approche 15 avec crénage optique (`we`, `ow`, `fl`). Les traits sont convertis en
contours pleins : aucun `<text>`, aucune police à installer. Il est toujours en minuscules, « OS »
en capitales, séparés d'une espace de 46 unités. Ne jamais le recomposer avec Inter ou une autre police.

Dans les lockups : symbole de 216 unités de haut, hauteur d'x = 0,42 × hauteur du symbole,
espace symbole–texte = 44, texte centré optiquement sur le cœur.

### Zone de protection

Unité **x = longueur d'un rayon = 1/5 du diamètre du symbole** (54 unités sur 256).
Laisser au moins **x** libre tout autour du symbole seul, et tout autour des lockups (mesuré sur
le symbole du lockup). Aucun texte, bord d'écran ou autre logo dans cette zone.

### Tailles minimales

| Version | Écran | Impression |
|---|---|---|
| Symbole complet (`logo-symbol.svg`) | ≥ 40 px | ≥ 12 mm |
| Coupe petite taille (`logo-symbol-small.svg`, favicon) | 16 – 39 px | 5 – 12 mm |
| Lanceur (`logo-start-here*.svg`) | 22 – 32 px | — |
| Lockup horizontal (`logo-horizontal-*.svg`) | ≥ 64 px de haut (≈ 350 px de large) | ≥ 18 mm de haut |
| Lockup compact (`logo-compact*.svg`, coupe petite taille) | 24 – 63 px de haut | 7 – 18 mm |
| Lockup empilé (`logo-stacked.svg`, `boot-logo.svg`) | ≥ 160 px de large | ≥ 30 mm |

Sous 16 px (ou 24 px de haut pour un lockup), ne pas utiliser le logo. Les 21 graines du symbole
complet disparaissent sous 40 px : c'est la raison d'être de la coupe petite taille et du lockup compact.

### Couleurs du logo

Or tournesol `#F5B700` (rayons, graines/œil) + graine `#2E2110` (cœur). Sur fond sombre, le cœur
passe en `#5C4018` (`seed_on_dark`) pour que le disque reste lisible : versions `*-on-dark`,
`logo-horizontal-dark`, `login-logo`, `boot-logo`. Le logo reste lisible en niveaux de gris
(rayons clairs, cœur foncé) et en une couleur (versions mono).

### Fonds autorisés

| Fond | Version |
|---|---|
| Blanc, crème `#F7F5F0`, gris clairs (`surface_alt`) | couleur standard ; `logo-horizontal-light` ; mono sombre |
| Graphite `#16181D`, minuit `#0E1116`, fonds d'écran « Minuit » et « Crépuscule » | `*-on-dark`, `logo-horizontal-dark`, `login-logo`, `boot-logo` ; mono clair |
| Or `#F5B700` | **mono sombre uniquement** (`logo-symbol-mono-dark`) |
| Indigo `#4F5BD5` | mono clair uniquement |
| Photo ou fond d'écran « Aube » | sur une zone calme ; sinon voile uni (crème 80 % ou minuit 70 %) |

## 3. Palette

### Couleurs de marque

| Nom | Hex | Rôle |
|---|---|---|
| Or tournesol (`gold`) | `#F5B700` | Couleur signature, accent principal |
| Or clair (`gold_light`) | `#FFD34D` | Reflets, dégradés, survols sur fond sombre |
| Or profond (`gold_deep`) | `#D98E00` | Dégradés, ombres colorées |
| Graine (`seed`) | `#2E2110` | Cœur du symbole en couleur |
| Graine sur sombre (`seed_on_dark`) | `#5C4018` | Cœur du symbole sur fond sombre |
| Graphite (`graphite`) | `#16181D` | Texte, fonds sombres |
| Minuit (`midnight`) | `#0E1116` | Fond du thème sombre, écran de démarrage |
| Indigo (`indigo`) | `#4F5BD5` | Accent secondaire (focus, info, liens alternatifs) |
| Crème (`cream`) | `#F7F5F0` | Fond du thème clair |

L'or et l'indigo sont complémentaires : l'indigo sert au **focus clavier** et à l'information,
pour ne jamais confondre « sélectionné/action principale » (or) et « focus » (indigo).

### Thèmes

| Token | Clair | Sombre | Haut contraste |
|---|---|---|---|
| `accent` | `#F5B700` | `#F5B700` | `#FFD000` |
| `accent_fg` | `#16181D` | `#16181D` | `#000000` |
| `accent_text` | `#8A5800` | `#FFC933` | `#FFD000` |
| `accent_secondary` | `#4F5BD5` | `#8C95FF` | `#A8B2FF` |
| `accent_secondary_fg` | `#FFFFFF` | `#0E1116` | `#000000` |
| `bg` | `#F7F5F0` | `#0E1116` | `#000000` |
| `surface` | `#FFFFFF` | `#171A20` | `#000000` |
| `surface_alt` | `#EFECE5` | `#20242C` | `#121212` |
| `text` | `#16181D` | `#F3F1EC` | `#FFFFFF` |
| `text_muted` | `#5B5F68` | `#A4A8B1` | `#E8E8E8` |
| `border` | `#D8D4CB` | `#2F343E` | `#FFFFFF` |
| `focus` | `#4F5BD5` | `#8C95FF` | `#FFD000` |
| `selection` | `#FBE3A1` | `#5A4300` | `#FFD000` |
| `success` | `#1B7A4A` | `#3DD68C` | `#5CFFB0` |
| `warning` | `#8F5A00` | `#FFB547` | `#FFD000` |
| `danger` | `#BF2E24` | `#FF6F61` | `#FF8A80` |
| `info` | `#3A49C4` | `#8C95FF` | `#A8B2FF` |

**Règle d'or :** l'or `#F5B700` n'est **jamais** utilisé pour du texte sur fond clair (1,6:1).
Sur fond clair, le texte d'accent (liens) utilise `accent_text` `#8A5800` ; une surface dorée
(bouton principal, interrupteur actif) porte toujours son libellé ou son icône en `accent_fg`.

### Contrastes WCAG 2.x (calculés par `contrast_check.py`)

Seuils : texte courant 7:1 (AAA), texte secondaire et statuts 4,5:1 (AA), focus 3:1 ;
en haut contraste, **tout texte ≥ 7:1**. Toutes les paires passent.

**Clair**

| Premier plan | Fond | Ratio |
|---|---|---|
| `text` #16181D | `bg` #F7F5F0 | 16,30:1 |
| `text` #16181D | `surface` #FFFFFF | 17,76:1 |
| `text` #16181D | `surface_alt` #EFECE5 | 15,05:1 |
| `text_muted` #5B5F68 | `bg` / `surface` / `surface_alt` | 5,87 / 6,40 / 5,42:1 |
| `accent_fg` #16181D | `accent` #F5B700 | 9,86:1 |
| `accent_text` #8A5800 | `bg` / `surface` | 5,54 / 6,04:1 |
| `accent_secondary_fg` #FFFFFF | `accent_secondary` #4F5BD5 | 5,54:1 |
| `success` / `warning` / `danger` / `info` | `surface` #FFFFFF | 5,34 / 5,78 / 5,78 / 7,17:1 |
| `focus` #4F5BD5 | `bg` | 5,09:1 |

**Sombre**

| Premier plan | Fond | Ratio |
|---|---|---|
| `text` #F3F1EC | `bg` #0E1116 | 16,75:1 |
| `text` #F3F1EC | `surface` / `surface_alt` | 15,44 / 13,78:1 |
| `text_muted` #A4A8B1 | `bg` / `surface` / `surface_alt` | 7,94 / 7,31 / 6,53:1 |
| `accent_fg` #16181D | `accent` #F5B700 | 9,86:1 |
| `accent_text` #FFC933 | `bg` / `surface` | 12,30 / 11,33:1 |
| `accent_secondary_fg` #0E1116 | `accent_secondary` #8C95FF | 7,08:1 |
| `success` / `warning` / `danger` / `info` | `surface` #171A20 | 9,29 / 9,92 / 6,39 / 6,52:1 |
| `focus` #8C95FF | `bg` | 7,08:1 |

**Haut contraste**

| Premier plan | Fond | Ratio |
|---|---|---|
| `text` #FFFFFF | `bg` #000000 | 21,00:1 |
| `text_muted` #E8E8E8 | `bg` / `surface_alt` | 17,14 / 15,29:1 |
| `accent_fg` #000000 | `accent` #FFD000 | 14,27:1 |
| `accent_text` #FFD000 | `bg` | 14,27:1 |
| `accent_secondary_fg` #000000 | `accent_secondary` #A8B2FF | 10,48:1 |
| `success` / `warning` / `danger` / `info` | `surface` #000000 | 16,39 / 14,27 / 9,20 / 10,48:1 |

Pour régénérer le tableau complet : `python3 contrast_check.py --markdown` (code de sortie 1 si une
paire échoue — utilisable en CI).

## 4. Typographie

| Usage | Famille | Licence |
|---|---|---|
| Interface, titres, documents | **Inter** (repli : Noto Sans) | SIL Open Font License 1.1 |
| Terminal, code, valeurs techniques | **JetBrains Mono** (repli : Noto Sans Mono) | SIL Open Font License 1.1 |

Les polices ne sont **pas** incluses dans ce dépôt : elles sont installées par les paquets de la
distribution (`inter-font`, `ttf-jetbrains-mono`). Le logo n'en dépend pas (mot-symbole dessiné).

Échelle (px, à 100 %) : légende 11 · petit 12 · **corps 13** · corps large 15 · titre 17 ·
gros titre 22 · affichage 32. Graisses : 400, 500 (libellés, barre du haut), 600 (titres), 700.
Interlignage conseillé : 1,4 pour le corps, 1,2 pour les titres.

## 5. Tokens du design system

Source de vérité : **`tokens.json`** (consommé par le thème Plasma, les applications Sunflower et
l'installateur). Clés de premier niveau : `color` (`brand`, `light`, `dark`, `high_contrast`),
`radius`, `spacing`, `shadow`, `opacity`, `motion`, `font`.

### Rayons (px)

`xs` 4 · `sm` 6 (champs, cases) · `md` 10 (boutons, menus) · `lg` 14 (cartes, popovers) ·
`xl` 20 (feuilles, dialogues) · `window` 12 (coins de fenêtre) · `dock` 22 · `icon` 22,37 %
de la taille d'icône (squircle) · `pill` 999.

### Espacements (grille de 4 px)

`1`=4 · `2`=8 · `3`=12 · `4`=16 · `5`=20 · `6`=24 · `8`=32 · `10`=40 · `12`=48 · `16`=64.
Marges internes de fenêtre : 16 ; entre groupes : 24 ; barre du haut : hauteur 28, marges 8.

### Ombres

`sm` (contrôles), `md` (menus, popovers), `lg` (dialogues), `window` / `dark_window`
(fenêtres actives). Les ombres sont teintées graphite, jamais noires pures en thème clair.

### Transparence et flou

Barre du haut : opacité 0,72 (clair) / 0,68 (sombre) ; dock : 0,60 / 0,55 ; flou d'arrière-plan
24 px. États : désactivé 0,38 ; survol = calque `text` à 8 % ; pression = 14 %.
En haut contraste : **aucune transparence**, aucun flou.

### Mouvement

Durées (ms) : `instant` 80 · `fast` 140 (survols, interrupteurs) · `normal` 220 (menus, panneaux) ·
`slow` 320 (fenêtres, transitions de vue) · `emphasis` 480 (ouverture du lanceur, connexion).
Courbes : `standard` cubic-bezier(0.2, 0, 0, 1) · `decelerate` (entrées) · `accelerate` (sorties) ·
`spring` cubic-bezier(0.34, 1.36, 0.64, 1) pour le rebond léger du dock.
Si « réduire les animations » est actif : durée 0 (`reduced_motion_duration`), fondus seulement.

## 6. À faire / à éviter

**À faire**
- Utiliser les fichiers fournis tels quels ; choisir la version selon la taille (§2) et le fond.
- Garder l'or pour l'action principale et la marque ; une seule action dorée par vue.
- Respecter la zone de protection x autour du logo.

**À éviter (exemples de mauvais usage)**
- Recomposer le mot-symbole avec une police, changer la casse (« Sunflower Os », « SUNFLOWER »).
- Déformer, étirer, faire pivoter le symbole, ou changer l'inclinaison/le sens des rayons.
- Modifier le nombre de rayons ou de graines (21/21 ; 13 pour la coupe petite taille).
- Ajouter ombre portée, contour, lueur, biseau ou effet 3D ; mettre le logo dans un cercle/badge.
- Recolorer les rayons (vert, bleu, dégradé arc-en-ciel) ; utiliser du vert-sarcelle (confusion CachyOS).
- Poser le logo couleur sur un fond or ou indigo, ou sur une photo chargée sans voile.
- Utiliser le symbole complet sous 40 px (graines illisibles) ou la coupe petite taille en grand.
- Écrire du texte doré sur fond clair (1,6:1) ; placer or et indigo côte à côte en aplats égaux.

## 7. Exemples d'usage

| Contexte | Fichier |
|---|---|
| Écran de démarrage Plymouth | `boot-logo.svg` / `png/boot-logo-512.png` sur minuit `#0E1116` ; animation conseillée : rotation lente des rayons (`emphasis`, 480 ms, `standard`) |
| SDDM / écran de connexion | `login-logo.svg` / `png/login-logo-1024.png` sur le fond « Minuit » |
| Installateur (Calamares, `productLogo`) | `installer-logo.svg` (symbole carré avec marge) |
| Bouton lanceur de la barre du haut | `logo-start-here-symbolic.svg` (suit la couleur du thème, classe `ColorScheme-Text`) ou `logo-start-here.svg` en couleur |
| Écran « À propos », site, documentation | `logo-horizontal-light.svg` / `logo-horizontal-dark.svg` ; `logo-lockup.svg` = horizontal clair |
| En-têtes étroits, barres d'outils | `logo-compact.svg` / `logo-compact-dark.svg` |
| Affiches, pages de garde | `logo-stacked.svg` |
| Navigateur, PWA | `favicon.svg`, `favicon.ico`, dossier `web/` (manifest, icônes 180/192/512, maskable) |
| Icônes des applications Sunflower | `app-icon-template.svg` : squircle 224/256 (rayon 22,37 %, coins continus), dégradé or `#FFD34D → #D98E00`, reflet haut, pictogramme blanc dans le cercle-repère r = 72, trait 14–16 ; variantes de fond graphite ou indigo |

Planche de présentation (maquettes README, terminal, icône d'app, site, autocollant, onglet) :
`board/slide-01.png` à `board/slide-05.png` (source `board/board.html`, `board/spec.json`).

## 8. Fonds d'écran

Dossier `../wallpapers/` — SVG maîtres + PNG 3840 × 2160 (< 1,3 Mo chacun) :

- **Aube** (`sunflower-aube-light`) — crème chaude, halo doré, champ de graines en phyllotaxie.
- **Minuit** (`sunflower-minuit-dark`) — graphite minuit, braise orangée, graines dorées qui s'estompent.
- **Crépuscule** (`sunflower-crepuscule-dark`) — indigo profond, soleil couchant et orbites en arcs.

Régénération : `python3 ../wallpapers/build_wallpapers.py` puis `python export_png.py --wallpapers`.

## 9. Fichiers et outils

| Fichier | Rôle |
|---|---|
| `logo-symbol.svg` | Symbole couleur (≥ 40 px) |
| `logo-symbol-small.svg` | Coupe petite taille couleur (16–39 px) |
| `logo-symbol-on-dark.svg`, `logo-symbol-small-on-dark.svg` | Idem, cœur éclairci pour fonds sombres |
| `logo-symbol-mono-dark.svg` / `logo-symbol-mono-light.svg` | Une couleur graphite / blanc (inversé affiné) |
| `logo-symbol-small-mono-dark.svg` | Coupe petite taille monochrome |
| `logo-horizontal-light.svg` (= `logo-lockup.svg`) / `logo-horizontal-dark.svg` | Lockups horizontaux |
| `logo-compact.svg` / `logo-compact-dark.svg` | Lockups horizontaux à coupe petite taille |
| `logo-stacked.svg` | Lockup empilé (fond clair) |
| `boot-logo.svg` | Empilé, texte clair (Plymouth, fond sombre) |
| `login-logo.svg` | Horizontal, texte clair (SDDM) |
| `installer-logo.svg` | Symbole carré avec marge (Calamares) |
| `logo-start-here.svg`, `logo-start-here-symbolic.svg` | Lanceur 22–32 px, couleur / symbolique |
| `favicon.svg`, `favicon.ico` | Favicon (16/32/48) |
| `app-icon-template.svg` | Gabarit d'icône d'application (squircle) |
| `png/` | Exports PNG : symbole 16–512 (clair et sombre), mono 64/256, lockups 1024 px, boot 256/512, installateur et lanceur 22–256, favicon 32 |
| `web/` | Jeu d'icônes web/PWA (via `export_variants.py --web-icons`) |
| `board/` | Planche de présentation (HTML + PNG) |
| `tokens.json` | Tokens du design system |
| `contrast_check.py` | Vérification WCAG des paires de couleurs |
| `build_logo.py` | Génère tous les SVG du logo |
| `export_png.py` | Exporte les PNG (logos, favicon.ico, fonds d'écran) via PySide6 |
| `concepts/` | Concepts du tour 1 (archive) et générateur des primitives |

Régénération complète : `python build_logo.py && python export_png.py` (PySide6 ≥ 6.5).

## 10. Licence

Tous les éléments de ce dossier et de `../wallpapers/` (logos, concepts, fonds d'écran, tokens,
textes et scripts associés) sont des créations originales du projet Sunflower OS, publiées sous
**Creative Commons Attribution – Partage dans les mêmes conditions 4.0 International (CC BY-SA 4.0)**.
Les scripts peuvent aussi être réutilisés sous la licence du dépôt. Les noms et logos de tiers
cités (CachyOS, KDE, Apple, Zorin OS) appartiennent à leurs propriétaires et ne sont mentionnés
qu'à des fins de différenciation. Une recherche d'antériorité de marque reste recommandée avant
dépôt du logo.
