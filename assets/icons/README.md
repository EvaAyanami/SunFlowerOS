# Icônes d'applications Sunflower

Famille de 31 icônes pour les applications Sunflower OS. Elles suivent une grammaire proche de
macOS Sonoma (carré à coins continus, un seul glyphe simple, lumière venant du haut, ombre légère),
avec des glyphes originaux : aucun SF Symbol ni logo tiers n'est repris. Windows Center utilise deux
fenêtres génériques superposées, pas le logo Microsoft.

![Planche de contrôle](overview.png)

## Contenu

| Chemin | Rôle |
|---|---|
| `palette.json` | Source unique des couleurs : jetons et teinte de chaque application |
| `glyphs.py` | Géométrie des glyphes (une fonction par application, version maître et petite taille) |
| `build_icons.py` | Générateur : SVG, PNG hicolor, planche `overview.png` |
| `src/<nom>.svg` | Maîtres sur une grille 1024 |
| `src/small/<nom>.svg` | Variantes simplifiées, calées au pixel, utilisées en 16, 24 et 32 px |
| `hicolor/<N>x<N>/apps/<nom>.png` | PNG pour 16, 24, 32, 48, 64, 128, 256 et 512 px |
| `hicolor/scalable/apps/<nom>.svg` | Copie des maîtres |
| `overview.png` | Toutes les icônes en 128, 32, 24 et 16 px, sur fond clair et sur fond sombre, plus le 16 px agrandi ×3 |

Ces fichiers ne contiennent pas de `index.theme`. Le thème `hicolor` existe déjà sur le système :
il suffit de copier l'arborescence `hicolor/` dans `/usr/share/icons/hicolor/` (ou
`~/.local/share/icons/hicolor/`), puis de lancer `gtk-update-icon-cache -f /usr/share/icons/hicolor`
si le cache est utilisé. Dans les fichiers `.desktop`, indiquez `Icon=sunflower-<nom>`.

## Grammaire

**Grille maître (1024 × 1024)**
- Le fond est un carré de 824 unités placé en (100, 100). Ses coins sont continus : chaque coin est
  une seule cubique qui s'étend sur 27 % du côté, avec des poignées à 0,66, sans effet « os ».
- L'ombre portée n'utilise aucun filtre : ce sont quatre silhouettes du fond, décalées de 4 à
  27 unités vers le bas, avec une opacité de 8 % à 2 %.
- Le fond porte un dégradé vertical : le haut est plus clair (+0,075 en L OKLCH), le bas plus
  foncé (−0,035).
- Un liseré intérieur de 6 unités, blanc à 22 % et qui s'estompe vers le bas, accroche la lumière.
  Il est plus marqué sur les fonds sombres, comme Terminal, pour qu'ils restent lisibles sur un
  bureau sombre.
- Le glyphe est dessiné dans une boîte de 100 unités, multipliée par 4,7 (≈ 470 unités, soit 57 %
  du fond). Il est centré en (512, 504), c'est-à-dire légèrement remonté vers le centre optique.
- Le trait de base mesure 14 unités de boîte, soit 66 unités sur 1024. Tous les traits sont
  convertis en contours pleins : aucun `stroke` dans les SVG.
- Le glyphe a sa propre ombre : une copie décalée de 10 unités, en noir à 14 %.
- Le glyphe est blanc, ou graphite sur le fond jaune de Welcome Center. Un second plan peut utiliser
  la couleur du glyphe mêlée à 42 % au fond. Le jaune tournesol (`accent`) sert de signature, avec
  parcimonie : le losange de Project Studio, le point de mire de Cybersecurity Lab et le curseur
  de Terminal.

**Petite taille (16, 24 et 32 px)**
- Le fond est un carré de 896 unités placé en (64, 64), soit 1 px de marge à 16 px. Il n'y a pas
  d'ombre.
- Le glyphe est multiplié par 6,4 : 10 unités de boîte valent alors 1 px à 16 px, et les
  coordonnées multiples de 5 tombent sur les demi-pixels. Le trait mesure 2 px à 16 px.
- Certains détails sont retirés : rayons réduits à 3, pas de raie sur l'insecte, pas de bulles dans
  la fiole, une poignée au lieu de la flèche sur l'archive, un seul bouton sur la manette, et les
  accents jaunes deviennent blancs.

## Couleurs par application

Toutes les teintes de fond sont définies en OKLCH, avec une luminosité comprise entre 0,40 et 0,72
et une chroma comprise entre 0,035 et 0,20. Elles se répartissent par familles :
- bleus et sarcelles pour le système ;
- verts pour la sécurité ;
- tons chauds pour l'apprentissage et les outils ;
- rouges et roses pour le débogage et le jeu ;
- violets pour l'IA et le développement.

Trois fonds viennent directement des jetons de `assets/branding/tokens.json` : `accent` (jaune),
`graphite` et `indigo`.

| Icône | Application | Source | Fond | Dégradé haut → bas | Glyphe |
|---|---|---|---|---|---|
| sunflower-welcome | Welcome Center | jeton `accent` | #F5B700 | #FED38B → #E4AE11 | graphite |
| sunflower-system | System Center | oklch(0.52 0.035 255) | #5C6A7D | #718092 → #526074 | blanc |
| sunflower-software | Software Center | oklch(0.58 0.17 258) | #3177DC | #4492ED → #2A6AD4 | blanc |
| sunflower-files | File Center | oklch(0.68 0.13 236) | #31A3DD | #53BCEE → #1D97D5 | blanc |
| sunflower-network | Network Center | oklch(0.64 0.115 210) | #0A9EB1 | #46B5C2 → #1192A6 | blanc |
| sunflower-backup | Backup Center | oklch(0.60 0.105 182) | #0F9485 | #48AA97 → #09887C | blanc |
| sunflower-security | Security Center | oklch(0.60 0.15 150) | #25984D | #58AD61 → #018D48 | blanc |
| sunflower-cyberlab | Cybersecurity Lab | oklch(0.40 0.085 165) | #08553D | #31694F → #064A37 | blanc + accent |
| sunflower-learning | Learning Lab | oklch(0.72 0.16 62) | #EA8A18 | #FFA45A → #D98314 | blanc |
| sunflower-toolbox | Toolbox | oklch(0.64 0.17 42) | #DE6129 | #F47C56 → #D05814 | blanc |
| sunflower-debug | Debug Center | oklch(0.58 0.19 25) | #D33A3C | #E75B61 → #C92728 | blanc |
| sunflower-gaming | Gaming Center | oklch(0.60 0.20 2) | #D83977 | #EB5C96 → #CF2368 | blanc |
| sunflower-ailab | AI Lab | oklch(0.55 0.20 330) | #AD36A7 | #BD58C1 → #A5229A | blanc |
| sunflower-ai | AI Center | oklch(0.55 0.19 300) | #854ECE | #936CE4 → #7F3FC4 | blanc |
| sunflower-studio | Project Studio | jeton `indigo` | #4F5BD5 | #5B78E7 → #4A4DCD | blanc + accent |
| sunflower-virt | Virtualization Center | oklch(0.42 0.10 250) | #194F81 | #306693 → #0E4479 | blanc |
| sunflower-windows | Windows Center | oklch(0.64 0.12 282) | #8182D3 | #939CE8 → #7976C9 | blanc |
| sunflower-terminal | Terminal | jeton `graphite` | #16181D | #272A2F → #0E1015 | blanc + accent |

Glyphes :
- Welcome Center : lever de soleil.
- System Center : trois curseurs de réglage.
- Software Center : grille d'applications avec un « + ».
- File Center : dossier.
- Network Center : ondes.
- Backup Center : boîte d'archives avec une flèche de restauration.
- Security Center : bouclier avec une coche.
- Cybersecurity Lab : mire de visée.
- Learning Lab : livre ouvert.
- Toolbox : caisse à outils.
- Debug Center : insecte.
- Gaming Center : manette.
- AI Lab : fiole contenant une étincelle.
- AI Center : bulle de dialogue avec une étincelle.
- Project Studio : accolades autour d'un losange.
- Virtualization Center : couches empilées.
- Windows Center : deux fenêtres génériques.
- Terminal : invite `>_`.

## Régénérer

```sh
sudo pacman -S pyside6          # ou : pip install PySide6
python3 assets/icons/build_icons.py              # tout : SVG + PNG + overview.png
python3 assets/icons/build_icons.py --svg        # seulement les SVG
python3 assets/icons/build_icons.py --png        # seulement les PNG et scalable/ (depuis src/)
SUNFLOWER_ICONS_RENDERER=rsvg python3 assets/icons/build_icons.py --png   # rendu par rsvg-convert
```

- **Changer une couleur.** Modifiez `palette.json`. Les valeurs `oklch` sont à préférer, car la
  luminosité reste homogène d'une icône à l'autre.
- **Changer la charte.** Les jetons `accent`, `graphite`, `light` et `indigo` sont relus
  automatiquement dans `assets/branding/tokens.json` (voir `TOKEN_MAP` dans `build_icons.py`). Il
  suffit donc de relancer le script.
- **Changer un glyphe.** Modifiez sa fonction dans `glyphs.py`, en vérifiant les deux branches :
  `g.small` faux et vrai.
- **Vérifier.** Relancez le script, puis regardez `overview.png`.

## Licence

Les icônes, SVG, PNG et scripts de ce dossier sont publiés sous
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (© contributeurs Sunflower OS).
