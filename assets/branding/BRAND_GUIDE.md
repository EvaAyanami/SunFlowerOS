# Sunflower OS — Guide d'identité visuelle

> **Statut : v1 en cours.** La palette, les tokens du design system (`tokens.json`), la typographie
> et les fonds d'écran sont **validés et utilisables**. Le **logo est au stade des concepts** :
> trois directions attendent un choix (voir `concepts/concepts.png`). Tout ce qui concerne le logo
> ci-dessous (construction, zone de protection, tailles minimales) est **provisoire** et sera figé
> pour la direction retenue, avec le kit complet (`logo-symbol.svg`, versions mono, lockups
> horizontal/empilé/compact, boot, installateur, connexion, favicon, gabarit d'icône d'application).

## 1. Personnalité

Chaleureux, clair, précis. Sunflower OS associe la puissance d'une base CachyOS à la simplicité
d'un bureau KDE Plasma 6 inspiré de macOS. L'identité doit évoquer :

- **le soleil et le tournesol** — chaleur, lumière, ouverture ;
- **la technologie** — géométrie exacte, algorithme (la phyllotaxie, l'angle d'or 137,5°) ;
- **l'évolution** — croissance, mouvement, rotation.

Mots-clés : *lumineux, calme, soigné, accessible, vivant*.

## 2. Logo — concepts (tour 1)

Fichiers : `concepts/<x>-symbol.svg`, `concepts/<x>-symbol-small.svg` (coupe petite taille, ≤ 32 px),
`concepts/<x>-lockup.svg`, aperçu `concepts/concepts.png`, PNG d'essai dans `concepts/png/`.
Générateur reproductible : `concepts/build_concepts.py` (PySide6). Les concepts sont présentés
**en noir d'abord** ; la couleur n'est appliquée qu'à la direction choisie.

| | Concept | Type | Idée en une phrase |
|---|---|---|---|
| **A** (recommandé) | Couronne de Fibonacci | symbole abstrait-figuratif | 21 rayons inclinés autour d'un cœur de 21 graines placées à l'angle d'or : la croissance en mouvement. |
| B | Orbites d'or | symbole abstrait | Un noyau et trois orbites de 3, 5 et 8 arcs, chacune tournée de 137,5° : le soleil vu comme un système. |
| C | Le « o » graine | mot-symbole | Le « o » de *sunflower* devient la tête du tournesol : un anneau semé de graines en phyllotaxie. |

Les trois ont été comparés aux logos de CachyOS (« C »/vortex vert-sarcelle), d'Apple (pomme
croquée) et de Zorin OS (Z en bandes dans un hexagone), ainsi qu'à Debian, Grafana, Let's Encrypt
et Realm (soleils/spirales de la bibliothèque de référence) : aucune ressemblance de silhouette.

### Mot-symbole (commun aux trois concepts)

« sunflower OS » est **dessiné géométriquement** (pas de police) : monoline à bouts ronds,
hauteur d'x 100, ascendantes et capitales 136, graisse 17 (17 % de la hauteur d'x), « o » et « O »
légèrement élargis (proportions larges), « s » construit sur deux demi-ellipses, approche de base 15
avec crénage optique (`we`, `ow`, `fl`). Les traits sont convertis en contours pleins
(`QPainterPathStroker`) : aucun `<text>`, aucune police à installer.

### Construction du concept A (provisoire)

Grille 256 × 256, centre (128, 128).

- **Cœur** : disque r = 56, percé de 21 graines (nombre de Fibonacci) en phyllotaxie de Vogel :
  graine *k* à rayon `c·√(k−½)`, angle `k × 137,5°`, diamètre croissant de 8,4 à 14,8 vers l'extérieur.
- **Couronne** : 21 rayons-capsules (rectangles à bouts ronds) de largeur 16 et longueur 54, posés
  sur le cercle r = 68 et inclinés de 12° dans le même sens : la rotation exprime l'évolution.
- **Coupe petite taille** (≤ 32 px) : 13 rayons de largeur 22, disque plein r = 58 sans graines.
- Inclinaisons non orthogonales voulues (21 divisions de 360°) : l'avertissement « near-miss angle »
  de l'audit est attendu pour ce motif.

### Zone de protection et tailles minimales (provisoire)

- Zone de protection : **¼ du diamètre du symbole** sur chaque côté (≈ la longueur d'un rayon).
- Symbole seul : 16 px minimum à l'écran (coupe petite taille en dessous de 33 px), 8 mm en impression.
- Lockup horizontal : 120 px de large minimum ; en dessous, utiliser le symbole seul.

## 3. Palette

### Couleurs de marque

| Nom | Hex | Rôle |
|---|---|---|
| Or tournesol (`gold`) | `#F5B700` | Couleur signature, accent principal |
| Or clair (`gold_light`) | `#FFD34D` | Reflets, dégradés, survols sur fond sombre |
| Or profond (`gold_deep`) | `#D98E00` | Dégradés, ombres colorées |
| Graine (`seed`) | `#2E2110` | Cœur du symbole en couleur |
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
- Utiliser les fichiers fournis, sans redessiner ni reconstituer le mot-symbole avec une police.
- Garder l'or pour l'action principale et la marque ; une seule action dorée par vue.
- Poser le logo couleur sur crème, blanc, graphite ou minuit ; la version mono ailleurs.
- Utiliser la coupe petite taille sous 33 px.

**À éviter**
- Texte doré sur fond clair ; or et indigo côte à côte en aplats de même surface.
- Déformer, faire pivoter, ajouter ombre portée, contour ou effet 3D au logo.
- Changer le nombre ou l'inclinaison des rayons/graines : ce sont des nombres de Fibonacci.
- Placer le logo sur une photo chargée sans voile uniforme.
- Utiliser du vert-sarcelle ou des tourbillons en « C » (confusion avec CachyOS), ou une pomme.

## 7. Exemples d'usage

| Contexte | Version (une fois la direction choisie) |
|---|---|
| Écran de démarrage Plymouth | symbole couleur sur `midnight` `#0E1116`, animation de rotation lente des rayons (480 ms, `standard`) |
| SDDM / écran de connexion | symbole + mot-symbole clair, sur le fond d'écran « Minuit » |
| Installateur (Calamares) | lockup horizontal sur `bg` du thème |
| Lanceur / bouton de la barre du haut | symbole mono (`text` du thème), 16–18 px |
| Site web, favicon | coupe petite taille |
| Icônes d'applications Sunflower | squircle 22,37 %, fond dégradé or ou graphite, pictogramme blanc |

## 8. Fonds d'écran

Dossier `../wallpapers/` — SVG maîtres + PNG 3840 × 2160 (< 1,3 Mo chacun) :

- **Aube** (`sunflower-aube-light`) — crème chaude, halo doré, champ de graines en phyllotaxie.
- **Minuit** (`sunflower-minuit-dark`) — graphite minuit, braise orangée, graines dorées qui s'estompent.
- **Crépuscule** (`sunflower-crepuscule-dark`) — indigo profond, soleil couchant et orbites en arcs.

Régénération : `python3 ../wallpapers/build_wallpapers.py` puis `python export_png.py --wallpapers`.

## 9. Fichiers et outils

| Fichier | Rôle |
|---|---|
| `tokens.json` | Tokens du design system (couleurs, rayons, espacements, ombres, opacités, mouvement, polices) |
| `contrast_check.py` | Vérification WCAG des paires de couleurs (Python 3 pur) |
| `export_png.py` | Export PNG (logos, favicon.ico, fonds d'écran) via PySide6 `QSvgRenderer` |
| `concepts/` | Concepts de logo, générateur, aperçus |

## 10. Licence

Tous les éléments de ce dossier et de `../wallpapers/` (logos, concepts, fonds d'écran, tokens,
textes et scripts associés) sont des créations originales du projet Sunflower OS, publiées sous
**Creative Commons Attribution – Partage dans les mêmes conditions 4.0 International (CC BY-SA 4.0)**.
Les scripts peuvent aussi être réutilisés sous la licence du dépôt. Les noms et logos de tiers
cités (CachyOS, KDE, Apple, Zorin OS) appartiennent à leurs propriétaires et ne sont mentionnés
qu'à des fins de différenciation. Une recherche d'antériorité de marque reste recommandée avant
dépôt du logo.
