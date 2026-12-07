# Le bureau Sunflower (KDE Plasma 6)

> **Vérifié à l'écran le 2026-12-07** dans une vraie session Plasma 6.8 sans écran physique
> (banc `.github/workflows/desktop-shots.yml`, rendu logiciel) : îlots, Dock, lanceur, Fichiers,
> Réglages, Terminal, recherche, thèmes clair et sombre. **Pas encore vérifié** : matériel réel,
> disposition Classic, gestes, plusieurs écrans, mise à l'échelle.

![Bureau sombre](screenshots/desktop-dark.png)
![Lanceur](screenshots/desktop-launcher.png)
![Thème clair](screenshots/desktop-light.png)

Tout ce qui est décrit ici est livré par le paquet **`sunflower-desktop`**
(sources : `desktop/`). Ce ne sont que des **valeurs par défaut** : l'utilisateur peut tout
changer dans la Configuration du système, ses réglages (`~/.config`) l'emportent toujours.

## 1. Deux dispositions au choix (façon Zorin)

| Global Theme | Disposition | Pour qui |
|---|---|---|
| `org.sunflower.desktop` — **Sunflower** (défaut) | Deux **îlots** flottants en haut + **Dock** flottant centré en bas | habitués de macOS, écrans larges |
| `org.sunflower.desktop.classic` — **Sunflower Classic** | Une barre des tâches unique en bas, pleine largeur | habitués de Windows |

**Îlots du haut** : à gauche, le lanceur (`org.sunflower.launcher`), le nom de l'application
active (`org.sunflower.appname`) et son menu (`org.kde.plasma.appmenu`) ; à droite, l'état du
système et l'horloge « jeu. 4 déc. 09:41 ». L'horloge n'est pas centrée : un menu long
(Terminal en français) passait dessous sur un écran de 1440 px.

**Lanceur** : une couronne de 8 favoris autour du logo, la recherche et la grille des
applications. Clic droit sur une application : l'ajouter à la couronne ou l'en retirer. Il
s'appuie sur `org.kde.plasma.private.kicker`, une API privée de KDE : à revérifier à chaque
version de Plasma.

**Dock** : `lengthMode = "fit"`, centré, flottant, toujours visible ; icônes de 48 px, une
« graine » dorée sous l'application active, grise sous les autres applications ouvertes ;
corbeille à droite. Un lanceur n'est ajouté que si l'application est installée, et un widget
absent est ignoré au lieu de laisser le bureau sans barre.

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

Couleurs, icônes (`Sunflower`), curseur (`breeze_cursors`), style (`kvantum-dark`) et fond d'écran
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

Décoration **Aurorae « Sunflower »** (moteur `org.sunflower.decoration`, thèmes
`Sunflower` clair et `Sunflower-Dark` sombre, `/usr/share/aurorae/themes/`) : barre de titre
fine (24 px) de la couleur de la fenêtre, titre centré, **trois pastilles rondes à gauche**
(corail = fermer, or = réduire, indigo = agrandir ; symbole au survol du groupe), quatre coins
arrondis (12 px), liseré d'1 px, ombre douce. Fenêtre inactive : pastilles grises.
`BorderSize=None` et `BorderSizeAuto=false` (sinon KWin ignore la première) : pas de bordure visible, les zones de redimensionnement invisibles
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

**Coins ronds** : le paquet `sunflower-decoration` compile le moteur SVG d'Aurorae (KDE) avec un
petit correctif (`sunflower.patch`) qui demande à KWin d'arrondir la fenêtre, comme Breeze. L'effet
tiers KDE-Rounded-Corners a été essayé puis écarté : lié à une version exacte de KWin, et écran
vide en rendu logiciel sur notre banc.

**Clair / sombre** : Réglages → page d'accueil, *Sunflower clair* (`org.sunflower.light`, couleurs
seules) ou *Sunflower*. `sunflower_core.appearance` change aussi décoration et contrôles.

### Style Plasma « Sunflower »

`/usr/share/plasma/desktoptheme/Sunflower` (`plasmarc [Theme] name=Sunflower`) : fonds des
panneaux, du Dock, des menus/fenêtres contextuelles et des infobulles arrondis, translucides
(flou si KWin le permet, sinon version opaque `solid/`), recolorés par le schéma de couleurs
(classes `ColorScheme-*`). Boutons, champs, listes, onglets, curseurs, interrupteurs, barres de
défilement et Dock sont aussi redessinés ; le reste retombe sur Breeze. Fond d'écran par défaut du thème : `Sunflower`.

### Contrôles, icônes et noms

- **Contrôles des applications Qt** : thème Kvantum `Sunflower`, généré par
  `desktop/tools/gen_kvantum.py` depuis `tokens.json`.
- **Icônes** : thème `Sunflower` généré par `assets/icons/build_theme.py` (dossiers indigo au
  pétale d'or, état du système, applications courantes) ; tout le reste vient de Breeze.
- **Noms** : `sunflower-rename-apps`, lancé par un hook pacman, copie les `.desktop` de KDE dans
  `/usr/local/share/applications` avec un nom simple (Dolphin → Fichiers, Konsole → Terminal).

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

- Rendu sur matériel réel et avec un vrai GPU (flou, animations) ; disposition Classic.
- La cause exacte de l'absence de panneaux observée dans UTM n'a pas pu être reproduite ;
  les deux correctifs (§6) couvrent les causes plausibles.
- Le menu global n'affiche que les menus des applications qui l'exportent (Qt/KDE ;
  GTK seulement via `appmenu-gtk-module`, non installé par défaut).
- Interaction exacte entre le script de premier démarrage et `cachyos-kde-settings`.

## 8. Ce qui reste visiblement KDE / Plasma

| Où | Pourquoi |
|---|---|
| « À propos » : versions *KDE Plasma* / *KDE Frameworks* / *Qt* | lignes codées en dur dans kinfocenter |
| Menus *Aide → À propos de KDE* des applications KDE | KXmlGui, non configurable |
| Titres de fenêtres : « — Dolphin », « — Configuration du système » | écrits par les applications elles-mêmes |
| Écran de verrouillage | thème Breeze de kscreenlocker (fond d'écran Sunflower, mise en page KDE) |
| Écran de connexion `plasma-login-manager` | réglé par CachyOS (`/etc/plasmalogin.conf`) ; suit probablement le Global Theme (non vérifié) |
| Icônes des pages de Réglages et icônes rares | héritées de Breeze |
| Curseur de la souris | `breeze_cursors` |
