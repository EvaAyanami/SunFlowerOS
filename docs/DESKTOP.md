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
horloge avec la date à côté de l'heure.

**Dock** : panneau `lengthMode = "fit"` (largeur = contenu), centré, flottant, toujours
visible ; gestionnaire de tâches à icônes avec lanceurs épinglés : Dolphin, navigateur par
défaut (`preferred://browser`), Konsole, Bienvenue, Logithèque, Centre système, Configuration
du système. Un lanceur n'est ajouté que si l'application est installée
(`applicationExists()`).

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

## 5. Boutons de fenêtre

Décision : **à droite** (défaut KDE), familier pour la majorité des personnes qui arrivent
de Windows. Pour les mettre à gauche façon macOS (fermer, réduire, agrandir) :

```sh
sunflower-window-buttons left     # retour : sunflower-window-buttons right
```

(clés `kwinrc [org.kde.kdecoration2] ButtonsOnLeft/ButtonsOnRight`, rechargement de KWin par
`qdbus6 org.kde.KWin /KWin reconfigure`).

**Coins arrondis** : KWin n'arrondit pas les fenêtres nativement (Breeze arrondit seulement
le haut de la décoration). Il faudrait un effet tiers (ex. « KDE Rounded Corners »), non
inclus : ce type d'effet compilé contre KWin casse souvent à chaque version.

## 6. Cohabitation avec `cachyos-kde-settings`

Le bureau KDE de CachyOS installe `cachyos-kde-settings`, qui dépose dans `/etc/skel/.config`
des fichiers utilisateur (`kdeglobals`, `kwinrc`, `kcminputrc`,
`plasma-org.kde.plasma.desktop-appletsrc`, `plasmashellrc`, `kdedefaults/*`). Copiés dans
le dossier personnel à la création du compte, ils masqueraient le Global Theme et `/etc/xdg`.

`sunflower-desktop` ne crée **pas** de conflit de paquets : au premier démarrage de session,
`sunflower-desktop-defaults.sh` supprime **seulement les copies restées identiques** à
`/etc/skel` (comparaison `cmp`), puis Plasma applique la disposition et les réglages
Sunflower. Un fichier modifié par l'utilisateur n'est jamais touché. Le script ne s'exécute
qu'une fois (drapeau `~/.local/state/sunflower/desktop-defaults-v1`, à supprimer pour le
rejouer).

## 7. Points non vérifiés

- Rendu réel des deux dispositions (hauteurs calculées depuis `gridUnit`, Dock `fit`).
- Le menu global n'affiche que les menus des applications qui l'exportent (Qt/KDE ;
  GTK seulement via `appmenu-gtk-module`, non installé par défaut).
- Interaction exacte entre le script de premier démarrage et `cachyos-kde-settings`.
- Les icônes monochromes `breeze` sur le schéma sombre (Plasma 6 les recolore selon le schéma,
  attendu mais non observé).

## Menu des applications
- **Barre du haut** : menu Plasma (Kickoff) avec l'icône Sunflower et des favoris préconfigurés
  (navigateur, Welcome, System, Software, Dolphin, Konsole, AI Center, Toolbox — seulement ceux installés).
- **Dock, en premier** : grille plein écran des applications (« Application Dashboard », paquet
  `kdeplasma-addons`), pour ceux qui viennent de macOS.
- Les favoris sont écrits dans la configuration du widget ; Plasma les migre lui-même au premier
  chargement (`favoritesPortedToKAstats=false`). Non vérifié sur un vrai Plasma.
