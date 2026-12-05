# Le bureau Sunflower (KDE Plasma 6)

> **Non testé sur matériel ni en machine virtuelle.** Les noms de clés, d'applets et de
> raccourcis ci-dessous ont été vérifiés dans le code source de KDE (branches `master` de
> kwin, plasma-workspace, plasma-desktop, kglobalacceld, kscreenlocker, dolphin au
> 2026-12-03) ; le rendu réel reste à valider (`scripts/test-iso-qemu.sh`).

Tout ce qui est décrit ici est livré par le paquet **`sunflower-desktop`**
(sources : `desktop/`). Ce ne sont que des **valeurs par défaut** : l'utilisateur peut tout
changer dans la Configuration du système, ses réglages (`~/.config`) l'emportent toujours.

## 1. Deux dispositions au choix (façon Zorin)

| Global Theme | Disposition | Pour qui |
|---|---|---|
| `org.sunflower.desktop` — **Sunflower** (défaut) | Barre supérieure fine + **Dock** flottant centré en bas | habitués de macOS, écrans larges |
| `org.sunflower.desktop.classic` — **Sunflower Classic** | Une barre des tâches unique en bas, pleine largeur | habitués de Windows |

**Barre supérieure** (Sunflower) : lanceur d'applications (Kickoff, icône
`start-here-sunflower` si fournie par `sunflower-branding`, sinon icône KDE) · **menu
global** de l'application active (`org.kde.plasma.appmenu`) · espace · zone de notification ·
horloge « jeu. 4 déc. 09:41 » (`dateFormat=custom`, `customDateFormat=ddd d MMM`). Barre fine
(1,5 `gridUnit`) et toujours translucide (`opacity = "translucent"`, flou derrière).

**Dock** : panneau `lengthMode = "fit"` (largeur = contenu), centré, flottant, toujours
visible, translucide ; gestionnaire de tâches à icônes avec lanceurs épinglés : Dolphin, navigateur par
défaut (`preferred://browser`), Konsole, Bienvenue, Logithèque, Centre système, Configuration
du système. Un lanceur n'est ajouté que si l'application est installée
(`applicationExists()`). Un widget absent est ignoré (fonction `add()` du script) au lieu
d'interrompre le script : une erreur à cet endroit laissait le bureau sans barre ni Dock.

Aperçu (rendu hors Plasma par `desktop/tools/render_previews.py`, mêmes SVG que les thèmes) :
`desktop/previews/sunflower-desktop.png`, `desktop/previews/sunflower-boot.png`.

### Changer de disposition

- Configuration du système → Couleurs et thèmes → **Thème global** → choisir
  *Sunflower Classic*, cocher « Utiliser la disposition du bureau du thème », Appliquer, ou
- en ligne de commande :

```sh
plasma-apply-lookandfeel --apply org.sunflower.desktop.classic --resetLayout
plasma-apply-lookandfeel --apply org.sunflower.desktop --resetLayout
```

`--resetLayout` remplace les panneaux actuels (les widgets ajoutés à la main sont perdus).

### Réglages du Dock

`sunflower_core.appearance` (utilisé par les applications Sunflower) agit sur le Dock
(panneau non supérieur) par le scripting de plasmashell : position (bas, gauche, droite),
taille, masquage automatique. Sinon : clic droit sur le Dock → *Afficher le mode d'édition
du panneau*.

## 2. Raccourcis clavier

« Meta » = touche Windows / ⌘.

| Action | Raccourci | Origine |
|---|---|---|
| Recherche (KRunner, ≈ Spotlight) | **Meta+Espace**, Alt+Espace, Alt+F2 | Meta+Espace ajouté par Sunflower ; les autres sont les défauts KDE |
| Vue d'ensemble (≈ Mission Control) | **Meta+Tab**, Meta+W | Meta+Tab ajouté par Sunflower ; Meta+W défaut KDE |
| Vue en grille des bureaux | Meta+G | défaut KDE |
| Bureau virtuel précédent / suivant | **Meta+Ctrl+←** / **Meta+Ctrl+→** | défaut KDE |
| Aller au bureau 1 à 4 | Meta+F1 … Meta+F4 | défaut KDE |
| Capture d'écran (Spectacle) | **Impr. écran** ou Meta+Maj+S | défaut KDE |
| Verrouiller la session | **Meta+L** | défaut KDE |
| Lanceur d'applications | Meta (appui seul) | défaut KDE |
| Changer de fenêtre | Alt+Tab | défaut KDE |

**Ctrl+↑ n'est pas attribué** à la Vue d'ensemble, bien que ce soit le raccourci de Mission
Control sous macOS : un raccourci global le volerait à toutes les applications (éditeurs de
texte, terminaux, tableurs l'utilisent). Pour l'ajouter quand même : Configuration du
système → Clavier → Raccourcis → KWin → *Toggle Overview*.

### Pourquoi pas de fichier `/etc/xdg/kglobalshortcutsrc`

`kglobalacceld` ouvre `kglobalshortcutsrc` en `KConfig::SimpleConfig`
(`kglobalacceld/src/globalshortcutsregistry.cpp`) : **pas de cascade vers `/etc/xdg`**. Un
fichier système serait ignoré. Les deux raccourcis ajoutés sont donc écrits dans
`~/.config/kglobalshortcutsrc` au premier démarrage de session par
`/etc/xdg/plasma-workspace/env/sunflower-desktop-defaults.sh` (sourcé par `startplasma` avant
le démarrage de kglobalacceld), **uniquement si l'utilisateur n'a pas déjà défini** ces
raccourcis. Les autres raccourcis du tableau sont déjà les défauts de KDE : rien à écrire.

## 3. Gestes du pavé tactile (défauts de Plasma 6, rien à configurer)

D'après `kwin/src/plugins/overview/overvieweffect.cpp` et `kwin/src/virtualdesktops.cpp` :

| Geste | Action |
|---|---|
| 4 doigts vers le haut | Vue d'ensemble (encore vers le haut : grille) |
| 4 doigts vers le bas | Vue en grille |
| 3 ou 4 doigts gauche / droite | Bureau virtuel précédent / suivant |
| 3 doigts haut / bas | Bureau virtuel au-dessus / en dessous (si plusieurs rangées) |
| Écran tactile : 3 doigts vers le haut | Vue d'ensemble |

Ces gestes fonctionnent en session **Wayland** (défaut). Le pincement à 3 doigts pilote la
loupe / le zoom seulement si ces effets sont activés.

## 4. Valeurs par défaut système (`/etc/xdg`)

| Fichier | Réglages |
|---|---|
| `kwinrc` | `[Plugins]` `overviewEnabled=true`, `blurEnabled=true`, `wobblywindowsEnabled=false` ; `[Effect-overview] BorderActivate=9` (coin actif supérieur gauche désactivé, car le lanceur y est) |
| `kdeglobals` | Polices **Inter 10** (interface), **JetBrains Mono 10** (chasse fixe), Inter 8 (plus petite lisible), titre de fenêtre Inter 10 demi-gras ; `[KDE] LookAndFeelPackage=org.sunflower.desktop` |
| `krunnerrc` | `FreeFloating=true` (fenêtre centrée, comme Spotlight), `historyBehavior=CompletionSuggestion`, `RetainPriorSearch=true` |
| `kwinrc` (suite) | `[org.kde.kdecoration2]` décoration Aurorae Sunflower, `BorderSize=None`, boutons `XIA` à gauche (voir §5) |
| `ksplashrc` | `[KSplash] Engine=KSplashQML`, `Theme=org.sunflower.desktop` (logo seul) |
| `kcm-about-distrorc` | Page « À propos » : `Name=Sunflower OS`, `LogoPath=sunflower-logo`, site du projet (sinon : `/etc/os-release`, qui reste CachyOS) |
| `autostart/org.sunflower.ensure-panels.desktop` | Filet de sécurité des panneaux (voir §6) |
| `dolphinrc` | Infobulles avec aperçu (`ShowToolTips=true`), curseur de zoom (`ShowZoomSlider=true`). Les miniatures sont déjà actives par défaut (`PreviewsShown=true`) |

Couleurs, icônes (`breeze`), curseur (`breeze_cursors`), style (`Breeze`) et fond d'écran
(`Sunflower`, variantes clair/sombre) viennent du Global Theme (`contents/defaults`), que
Plasma recopie dans `~/.config/kdedefaults/` au démarrage. Schéma par défaut :
**SunflowerDark** ; aussi fournis : **SunflowerLight**, **SunflowerHighContrast**
(`plasma-apply-colorscheme SunflowerLight`).

L'accent des schémas est l'or Sunflower (`#F5B700`) sur la sélection, avec un texte sombre
(`accent_fg`) pour rester lisible ; l'anneau de focus utilise la couleur `focus` des jetons.

### Panneau Informations de Dolphin

Non activable par configuration : sa visibilité est enregistrée dans l'état binaire de la
fenêtre (`[MainWindow] State`). Raccourci : **F11**. Dolphin s'en souvient ensuite.

## 5. Fenêtres : décoration Sunflower et boutons

Décoration **Aurorae « Sunflower »** (moteur SVG `org.kde.kwin.aurorae.v2`, thèmes
`Sunflower` clair et `Sunflower-Dark` sombre, `/usr/share/aurorae/themes/`) : barre de titre
fine (24 px) de la couleur de la fenêtre, titre centré, **trois pastilles rondes à gauche**
(corail = fermer, or = réduire, indigo = agrandir ; symbole au survol du groupe), coins hauts
arrondis (12 px), liseré d'1 px, ombre douce. Fenêtre inactive : pastilles grises.
`BorderSize=None` : pas de bordure visible, les zones de redimensionnement invisibles
d'Aurorae restent actives sur les côtés et en bas.

Source unique : `desktop/tools/gen_themes.py` (couleurs lues dans `tokens.json`) ; les SVG
générés sont commités, `--check` vérifie qu'ils sont à jour (lancé par `makepkg`).

Boutons **à gauche** par défaut (Global Theme Sunflower, `contents/layouts/defaults` ; le
thème Classic les met à droite). Pour changer :

```sh
sunflower-window-buttons right    # retour : sunflower-window-buttons left
```

(clés `kwinrc [org.kde.kdecoration2] ButtonsOnLeft/ButtonsOnRight`, rechargement de KWin par
`qdbus6 org.kde.KWin /KWin reconfigure`).

**Clair / sombre** : la décoration ne suit pas seule le schéma de couleurs ; il faut écrire
`theme=__aurorae__svg__Sunflower` (clair) ou `__aurorae__svg__Sunflower-Dark` (sombre) dans
`kwinrc [org.kde.kdecoration2]` en même temps que le schéma (à faire dans
`sunflower_core.appearance`). **Coins bas** : Aurorae ne les arrondit pas ; il faudrait un
effet tiers, non inclus (il casse souvent entre deux versions de KWin).

### Style Plasma « Sunflower »

`/usr/share/plasma/desktoptheme/Sunflower` (`plasmarc [Theme] name=Sunflower`) : fonds des
panneaux, du Dock, des menus/fenêtres contextuelles et des infobulles arrondis, translucides
(flou si KWin le permet, sinon version opaque `solid/`), recolorés par le schéma de couleurs
(classes `ColorScheme-*`). Les autres éléments (boutons, curseurs, indicateurs de tâches)
retombent sur Breeze. Fond d'écran par défaut du thème : `Sunflower`.

### Démarrage

- **Session** : écran de démarrage KSplash du Global Theme (`contents/splash/Splash.qml`) :
  logo seul sur fond minuit, fondu à l'étape 2, disparition à l'étape 5, aucun texte.
- **Machine** : paquet `sunflower-boot`, thème Plymouth `sunflower` (module `two-step` :
  symbole au centre, graines qui tournent, saisie LUKS). Visible avec les options noyau
  `quiet splash` et le hook `plymouth` dans l'initramfs :
  - ISO live : `scripts/build-iso.sh` (entrées `nomodeset` de secours laissées en mode texte) ;
  - système installé : Calamares (CachyOS) ajoute `quiet` (bootloader.conf) puis `splash`
    et le hook `plymouth` dès que plymouth est dans la cible ; son module `plymouthcfg`
    applique `plymouth_theme` (CachyOS : `cachyos-bootanimation`, à remplacer par
    `sunflower` dans la configuration Calamares de Sunflower).
- **Écran de connexion** : l'ISO et CachyOS utilisent `plasma-login-manager` (pas SDDM) ;
  non thémé ici (voir §8).

## 6. Cohabitation avec `cachyos-kde-settings`

Le bureau KDE de CachyOS installe `cachyos-kde-settings`, qui dépose dans `/etc/skel/.config`
des fichiers utilisateur (`kdeglobals`, `kwinrc`, `kcminputrc`,
`plasma-org.kde.plasma.desktop-appletsrc`, `plasmashellrc`, `kdedefaults/*`). Copiés dans
le dossier personnel à la création du compte, ils masqueraient le Global Theme et `/etc/xdg`.

`sunflower-desktop` ne crée **pas** de conflit de paquets : au premier démarrage de session,
`sunflower-desktop-defaults.sh` supprime les copies restées identiques à `/etc/skel`
(comparaison `cmp`) et la disposition de panneaux CachyOS reconnaissable (lanceur
`org.cachyos.hello`) avec son `plasmashellrc`. Sans fichier de disposition, plasmashell
exécute celle du Global Theme Sunflower (`ShellCorona::load` → `loadDefaultLayout`). Un fichier
modifié par l'utilisateur n'est jamais touché. Le script ne s'exécute qu'une fois (drapeau
`~/.local/state/sunflower/desktop-defaults-v1`, à supprimer pour le rejouer).

**Filet de sécurité** (problème observé : session live sans barre ni Dock) :
`/usr/lib/sunflower/sunflower-ensure-panels`, lancé à l'ouverture de session. Une fois
plasmashell chargé, il demande par D-Bus (`org.kde.PlasmaShell.evaluateScript`) le nombre de
panneaux ; s'il est nul et que le Global Theme actif est Sunflower, il exécute la disposition du
thème. Il ne s'exécute qu'une fois avec succès (drapeau `panels-v1`).

Diagnostic si le problème persiste :

```sh
journalctl --user -b | grep -iE 'plasmashell|layout|Sunflower'
cat ~/.config/plasma-org.kde.plasma.desktop-appletsrc | grep -E '^\[Containments\]\[[0-9]+\]$|plugin='
ls ~/.local/state/sunflower/
```

## 7. Points non vérifiés

- **Rien n'a encore tourné sur un vrai Plasma 6.8** : décoration Aurorae, style Plasma,
  écran de démarrage et Plymouth sont vérifiés par rendu des SVG (Qt) et contre les sources
  KDE/Plymouth, pas à l'écran.
- La cause exacte de l'absence de panneaux observée dans UTM n'a pas pu être reproduite ;
  les deux correctifs (§6) couvrent les causes plausibles.
- Rendu réel des deux dispositions (hauteurs calculées depuis `gridUnit`, Dock `fit`).
- Le menu global n'affiche que les menus des applications qui l'exportent (Qt/KDE ;
  GTK seulement via `appmenu-gtk-module`, non installé par défaut).
- Interaction exacte entre le script de premier démarrage et `cachyos-kde-settings`.
- Les icônes monochromes `breeze` sur le schéma sombre (Plasma 6 les recolore selon le schéma,
  attendu mais non observé).

## 8. Ce qui reste visiblement KDE / Plasma

| Où | Pourquoi |
|---|---|
| « À propos » : versions *KDE Plasma* / *KDE Frameworks* / *Qt* | lignes codées en dur dans kinfocenter |
| Menus *Aide → À propos de KDE* des applications KDE | KXmlGui, non configurable |
| Noms d'applications : « KDE Partition Manager », « Configuration du système » et ses pages *Plasma* | renommer demande de copier les `.desktop` entiers dans `/usr/local/share/applications` (pas de surcharge partielle freedesktop), maintenance à chaque mise à jour : non fait |
| Écran de verrouillage | thème Breeze de kscreenlocker (fond d'écran Sunflower, mise en page KDE) |
| Écran de connexion `plasma-login-manager` | réglé par CachyOS (`/etc/plasmalogin.conf`) ; suit probablement le Global Theme (non vérifié) |
| Indicateurs de tâches du Dock, boutons et curseurs des widgets | éléments Breeze (`tasks.svg`, `button.svg`…) non redessinés |
| Icônes | Breeze (voir D9 dans `TECHNOLOGY_DECISIONS.md`) |

## Menu des applications
- **Barre du haut** : menu Plasma (Kickoff) avec l'icône Sunflower et des favoris préconfigurés
  (navigateur, Welcome, System, Software, Dolphin, Konsole, AI Center, Toolbox — seulement ceux installés).
- **Dock, en premier** : grille plein écran des applications (« Application Dashboard », paquet
  `kdeplasma-addons`), pour ceux qui viennent de macOS.
- Les favoris sont écrits dans la configuration du widget ; Plasma les migre lui-même au premier
  chargement (`favoritesPortedToKAstats=false`). Non vérifié sur un vrai Plasma.
