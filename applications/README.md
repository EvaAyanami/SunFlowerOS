# Applications Sunflower OS

Six applications Qt 6 / QML écrites en Python (PySide6). Toute la logique système vient de
`sunflower-core` (`core/sunflower_core/`) ; les applications ne font que l'afficher, l'exécuter
sans bloquer l'interface et **montrer chaque commande privilégiée avant de la lancer**.

| Dossier | Identifiant (.desktop) | Icône | Lanceur |
|---|---|---|---|
| `welcome-center/` | `org.sunflower.welcome` | `sunflower-welcome` | `sunflower-welcome [--first-run]` |
| `system-center/` | `org.sunflower.system` | `sunflower-system` | `sunflower-system` |
| `software-center/` | `org.sunflower.software` | `sunflower-software` | `sunflower-software` |
| `debug-center/` | `org.sunflower.debug` | `sunflower-debug` | `sunflower-debug` |
| `ai-center/` | `org.sunflower.ai` | `sunflower-ai` | `sunflower-ai` |
| `toolbox/` | `org.sunflower.toolbox` | `sunflower-toolbox` | `sunflower-toolbox` |

Les lanceurs sont dans `bin/` (script `sh` qui suit les liens symboliques : un lien
`/usr/bin/sunflower-ai → …/applications/bin/sunflower-ai` suffit).
`welcome-center/org.sunflower.welcome-autostart.desktop` est à installer dans `/etc/xdg/autostart/`.

## Lancer en développement

Prérequis : Python ≥ 3.11 et PySide6 ≥ 6.5 (`pacman -S pyside6` ou un venv `pip install PySide6`).

```sh
python applications/welcome-center/main.py
python applications/system-center/main.py --theme dark
python applications/ai-center/main.py --theme high-contrast --reduce-motion
python applications/toolbox/main.py --page 4 --screenshot /tmp/toolbox.png   # capture puis quitte
```

Options communes : `--theme auto|light|dark|high-contrast`, `--reduce-motion`, `--page N`,
`--screenshot fichier.png`, `--lang fr`. Variables utiles : `SUNFLOWER_TOKENS` (chemin de
`tokens.json`), `SUNFLOWER_MODULES_DIR`, `SUNFLOWER_QML_PATH`, `SUNFLOWER_THEME`,
`SUNFLOWER_REDUCE_MOTION=1`.

Tests (sans écran) :

```sh
cd applications
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -t . -v
```

Les tests isolent `XDG_CONFIG_HOME` / `XDG_DATA_HOME` dans un dossier temporaire.

## Architecture

```
applications/
  shared/Sunflower/        module QML : Theme (singleton) + composants Sf*
  shared/sunflower_ui/     ponts Python : app (démarrage), native (jetons, schéma, icônes),
                           tasks (threads + ActionQueue/QProcess), bridges (apparence,
                           matériel/pilotes, modules), sysinfo, i18n + strings_fr.py
  <app>/main.py            point d'entrée ; <app>/<nom>_bridge.py ; <app>/qml/Main.qml
  tests/                   unittest (logique) + smoke test QML (3 thèmes × 6 apps)
```

* **Design system** (`Sunflower`) : `Theme`, `SfAppWindow`, `SfSidebar`, `SfPage`, `SfCard`,
  `SfButton`, `SfSwitch`, `SfCheckBox`, `SfSegmented`, `SfSlider`, `SfComboBox`, `SfTextField`,
  `SfTextArea`, `SfBadge` (badges de provenance : dépôt, Sunflower, Flathub, AUR, cloud, local,
  administrateur), `SfBanner`, `SfCommandPreview`, `SfConfirm`, `SfProgress`, `SfToast`,
  `SfEmptyState`, `SfInfoRow`, `SfIcon` (icône du thème système, glyphe de repli), `SfLogo`,
  `SfShadow`, et trois panneaux partagés `SfAppearanceSettings`, `SfDriversPanel`, `SfModulesPanel`.
* **Jetons** : `assets/branding/tokens.json` lu au démarrage (`SUNFLOWER_TOKENS`,
  `/usr/share/sunflower/branding/tokens.json`, puis l'arbre source). Fichier absent ou partiel →
  valeurs de repli (accent `#F5B700`, fond sombre `#16181D`, fond clair `#F7F6F2`).
  Clair / sombre / contraste élevé ; le schéma suit Qt (`colorScheme`) sauf `--theme`.
* **Réduction des animations** : `--reduce-motion`, `SUNFLOWER_REDUCE_MOTION=1` ou
  `AnimationDurationFactor=0` dans `kdeglobals` (le réglage posé par `core.appearance`).
  Toutes les durées passent à 0 et les barres de progression indéterminées deviennent fixes.
* **Accessibilité** : navigation clavier (flèches dans la barre latérale, Tab, Espace/Entrée,
  `Ctrl+PgPréc/PgSuiv` entre pages, `Ctrl+Q`), anneau de focus visible, `Accessible.name`
  sur les contrôles, contraste élevé.
* **Chaînes** : toutes dans `shared/sunflower_ui/strings_fr.py` (clé → texte, paramètres `%1`).
  Le QML les lit via le singleton `Tr` (`Tr.welcome_title`), le Python via `i18n.tr()`.
  Traduire = ajouter `strings_<langue>.py`. Un test vérifie que chaque clé utilisée existe.
* **Actions système** : un pont appelle `sunflower_core` pour *construire* les commandes
  (`pkg.install_commands`, `update.commands`, `drivers.plan().command`…), puis
  `ActionQueue.propose()` ; `SfCommandPreview` affiche la commande exacte, signale les lignes
  `pkexec` et les programmes absents (bouton désactivé), et n'exécute (QProcess, journal en
  direct, arrêt à la première erreur) qu'après confirmation. Aucune commande n'est lancée en
  root autrement que par `pkexec`.

## Ce que fait chaque application

### Welcome Center (prioritaire)
Pages : **Bienvenue** (présentation, distribution lue dans `/etc/os-release`), **Apparence**
(thème clair/sombre/contraste élevé avec aperçu immédiat dans la fenêtre, position / taille /
masquage du Dock, réduction des animations → `core.appearance`, bouton « Voir les commandes »),
**Pilotes** (`core.hw` + `core.drivers.plan` + `verify`, installation via `pkexec chwd -a`),
**Profils et modules** (`core.modules` ; installation par module ou par profil via
`core.pkg`, badges de provenance, AUR désactivé par défaut et marqué « non vérifié »),
**Confidentialité** (aucune télémétrie ; liste des seules connexions réseau possibles),
**Terminé** (raccourcis vers les autres centres ; case « Afficher l'accueil à l'ouverture de
session » → `~/.config/sunflower/welcome.toml`, `show_at_startup = true|false`).
`--first-run` (utilisé par l'autostart) quitte immédiatement si `show_at_startup = false` ;
un lancement manuel ouvre toujours la fenêtre.

### System Center
Apparence, Dock, Carte graphique (même panneau que l'accueil), Informations système
(distribution, noyau, architecture, machine, durée d'allumage, session, disque `/`,
versions), Modules, **Mises à jour** (sortie de `checkupdates` si `pacman-contrib` est présent,
sinon « non disponible » ; « Mettre à jour… » = `pkexec pacman -Syu --noconfirm` après aperçu),
puis les rubriques KDE (Wi-Fi, Bluetooth, Écrans, Audio, Imprimantes, Utilisateurs) et « Plus de
réglages » (19 modules) qui **ouvrent les vrais KCM de Plasma 6** via `systemsettings kcm_…`
(repli `kcmshell6`). Les noms ont été vérifiés le 2026-12-03 dans les listes de fichiers des
paquets Arch (`/usr/lib/qt6/plugins/plasma/kcms/systemsettings{,_qwidgets}/`) ; la table est
dans `core/sunflower_core/kcm.py`. La présence de chaque greffon est vérifiée à l'exécution.

### Software Center
Recherche réelle `pacman -Ss` + `flatpak search` (analysées par `core.pkg`), filtre Tout /
Dépôts / Flathub, libellés de provenance de `core.pkg.SOURCE_LABELS`, détails `pacman -Si`
(`core.pkg.parse_pacman_si`) ou `flatpak remote-info`, installation / suppression via aperçu
(`pkexec pacman -S/-Rns` ; Flatpak en `--user`, sans mot de passe). Onglet Modules (catalogue
`core.modules`) et page Provenance expliquant chaque source.

### Debug Center
`core.doctor.collect` dans un thread avec progression, constats « cause probable » +
piste + indice, chaque section avec sa commande et sa sortie brute (absente = « non
disponible »), export Markdown (`core.doctor.report_markdown`) dans le dossier personnel ou
« Enregistrer sous… », copie dans le presse-papiers. Les secrets sont masqués par `core.doctor`.

### AI Center
Matériel + moteur conseillé (`core.ai.backend_for`), VRAM (`core.hw.detect_vram_bytes`),
recommandations `core.ai.recommend` avec mémoire marquée **« estimation »**. Ollama via son API
HTTP locale `http://127.0.0.1:11434` : `/api/version`, `/api/tags`, `/api/pull` (progression en
flux, annulable), `/api/delete`, `/api/chat` (réponse en flux, interruptible). État clair si
Ollama est absent ou arrêté (démarrage proposé : `pkexec systemctl start ollama`). Fournisseurs
cloud facultatifs : OpenAI, Anthropic, Google Gemini, Mistral, OpenRouter (liste des modèles via
leur API). **Local par défaut** ; chaque message cloud est marqué « ☁ cloud » ; le contexte
envoyé à un modèle ne contient que les échanges faits avec ce même modèle (une discussion locale
n'est jamais transmise au cloud). Clés : **uniquement** via le Secret Service (`keyring`) ; si
`keyring` est absent ou sans trousseau, l'enregistrement est refusé et expliqué ; les clés sont
retirées des messages d'erreur. Historique : `~/.local/share/sunflower/ai/history.json` (0600),
bouton « Effacer l'historique » (mémoire + fichier).

### Toolbox
Bases numériques (entiers de taille illimitée), Hex / Base64 (dont variante URL), JSON
(mise en forme, compactage, tri, erreur ligne/colonne), comparaison de textes (`difflib`),
empreintes texte et fichier (MD5, SHA-1, SHA-256, SHA-512, SHA3-256, BLAKE2b ; fichier haché en
arrière-plan ; vérification en temps constant), générateur de mots de passe (`secrets`,
entropie affichée), convertisseur d'unités (longueur, masse, température, données SI/IEC,
vitesse, durée), QR code **seulement si** le module `qrcode` est importable (sinon message).

### Centres Réseau, Sauvegardes, Sécurité, Jeux, Windows, Virtualisation
Même structure (`main.py`, `<x>_bridge.py`, `qml/Main.qml`, `org.sunflower.<x>.desktop`, lanceur
`bin/sunflower-<x>`) ; leurs chaînes sont dans `<app>/strings_fr.py`, fusionnées dans `Tr` par `main.py`.
Les sorties analysées sont lues avec `LC_ALL=C` ; chaque action passe par l'aperçu de commande.

* **Réseau** (`network-center`, `sunflower-network`) : `ip -j addr/route`, `resolvectl dns` (repli
  `/etc/resolv.conf`), Wi-Fi et VPN via `nmcli -t`, diagnostics `ping` / `traceroute` (repli `mtr`) /
  `dig` / `iperf3` vers un hôte saisi (aucun serveur par défaut), connexion VPN `nmcli connection up|down`,
  édition dans le KCM `kcm_networkmanagement`.
* **Sauvegardes** (`backup-center`, `sunflower-backup`) : restic sur un dossier choisi (`init`,
  `backup` **toujours suivi de** `check`, `snapshots --json`, `restore --verify`), mot de passe jamais en
  ligne de commande (fichier 0600 temporaire / `RESTIC_PASSWORD`), mémorisé seulement via `keyring` ;
  `snapper list` (ou `pkexec snapper list`). Réglages : `~/.config/sunflower/backup.json`.
* **Sécurité** (`security-center`, `sunflower-security`) : `checkupdates`, pare-feu détecté (ufw /
  firewalld / nftables + `systemctl is-active`), `systemctl --failed`, `ss -tulpnH`, `getent group wheel`,
  `lsblk` (volumes `crypt`), `last` ; `pkexec lynis audit system`, `clamscan -r -i`, `pkexec freshclam` ;
  installation via le module `cybersecurity`.
* **Jeux** (`gaming-center`, `sunflower-gaming`) : Steam / Lutris / Heroic / Bottles (natif ou Flatpak),
  module `gaming`, `powerprofilesctl`, `gamemoded -s`, MangoHud (option Steam à copier, ou `MANGOHUD=1`
  dans `~/.config/environment.d/sunflower-mangohud.conf`), carte graphique via `SfDriversPanel`.
* **Windows** (`windows-center`, `sunflower-windows`) : préfixes `~/.wine` et
  `$XDG_DATA_HOME/wineprefixes/*`, création `wineboot --init`, lancement `.exe`/`.msi`, `winecfg`,
  `winetricks -q`, mise à la **corbeille** d'un préfixe (après confirmation), ouverture de Bottles.
* **Virtualisation** (`virtualization-center`, `sunflower-virt`) : `/dev/kvm`, drapeaux `vmx`/`svm`,
  `systemd-detect-virt`, `virsh -c qemu:///system` (list, start, shutdown, destroy confirmé,
  snapshot-list / snapshot-create-as), `virt-install --boot uefi` depuis une ISO choisie, virt-manager,
  module `virtualization`.

### Learning Lab, Project Studio, AI Lab, Cybersecurity Lab, File Center, Terminal

Lanceurs `sunflower-learning`, `-studio`, `-ailab`, `-cyberlab`, `-files`, `-terminal` ; chaînes dans
`<app>/strings_fr.py` ; tests `tests/test_{learning,studio,ailab,cyberlab,files,terminal}.py` et
`tests/test_qml_smoke_labs.py`. Aucune réimplémentation d'outil existant :

* **Learning Lab** (`learning-lab`) : cours en données (`courses/*.toml`, schéma validé par
  `learning_bridge.validate_course` : Linux/terminal, Git, réseau TCP/IP, Python — 4 × 5 leçons avec
  explication, exemple, exercice, solution, quiz corrigé). **Exercices simulés : la saisie n'est jamais
  exécutée** ; elle est comparée à des expressions régulières (`accept` → sortie écrite dans le cours,
  `mistakes` → explication de l'erreur) et les commandes dangereuses (`rm -rf /`, `dd of=/dev/…`,
  `curl | sh`…) sont expliquées, pas lancées. Progression, XP et badges (calculés à partir des faits
  enregistrés) dans `~/.local/share/sunflower/learning.json`. « Demander à l'IA » : client Ollama de
  l'AI Center, local uniquement, si le service répond.
* **Project Studio** (`project-studio`) : pas un IDE. Ouvre/crée un dossier (`cargo new`,
  `python3 -m venv`, `meson init`, `npm create vite`), détecte le type, lance compilation/tests via
  l'aperçu de commandes (projet désigné explicitement : `--manifest-path`, `make -C`, `git -C`…),
  `git status/log/commit` par le CLI, ouvre dans code/codium/kate/kwrite, Konsole, Dolphin.
  « Comprendre » : résumé local ; explication facultative par Ollama local (structure + README, jamais le code).
* **AI Lab** (`ai-lab`) : `core.hw`, CUDA (`nvidia-smi`), ROCm (`rocminfo`), Vulkan (`vulkaninfo --summary`) ;
  table `core.ai` marquée « estimation » ; banc d'essai réel `/api/generate` → jetons/s =
  `eval_count / eval_duration` d'Ollama (refus si les compteurs manquent), résultats
  `~/.local/share/sunflower/ailab/benchmarks.json`, export CSV.
* **Cybersecurity Lab** (`cybersecurity-lab`) : bandeau légal + acceptation obligatoire ; modules
  `cybersecurity` et `network-tools` via `SfModulesPanel` ; ateliers nmap (cible validée : boucle locale ou
  réseau privé ≤ 256 adresses, pas de nom d'hôte), John (empreintes MD5 d'entraînement, pot isolé), YARA
  (règle éditable, échantillons générés), file/strings/binwalk. Outils réels, sans privilège, après aperçu.
* **File Center** (`file-center`) : **Dolphin reste le gestionnaire de fichiers** ; ceci est un compagnon :
  dossiers standard + favoris, récents (`recently-used.xbel`), aperçu image/texte/PDF (QtPdf si présent),
  occupation des volumes (`QStorageInfo`, même source statfs que `df`, sans analyse de texte).
* **Terminal** (`terminal`) : pas d'émulateur ; profils Konsole (`~/.local/share/konsole/*.profile`,
  défaut dans `konsolerc`), thèmes `Sunflower-Sombre/Clair.colorscheme` générés depuis `tokens.json`, hôtes de
  `~/.ssh/config` ouverts par `konsole -e ssh <alias>`, mode pédagogique : man, tldr et `help` de bash sur le
  **nom** de la commande — la commande elle-même (ni son `--help`) n'est jamais lancée.

## Ajouts faits dans sunflower-core (rétrocompatibles)

* `pkg.py` : `SearchResult`, `parse_pacman_ss`, `parse_flatpak_search` (+
  `FLATPAK_SEARCH_COLUMNS`), `parse_checkupdates`, `package_install_command`,
  `package_remove_command`, `service_command` ; `update.commands` (mises à jour).
* `hw.py` : `detect_vram_bytes()` (sysfs amdgpu `mem_info_vram_total`, puis `nvidia-smi`).
* `doctor.py` : `collect(on_progress=None)` — paramètre optionnel, appel sans argument inchangé.
* `kcm.py` (nouveau) : table des KCM Plasma 6, `is_installed`, `open_command`.

## Implémenté / non implémenté (honnêtement)

Implémenté et testé hors Linux (macOS, `QT_QPA_PLATFORM=offscreen`) : chargement QML sans
erreur des 6 applications dans les 3 thèmes, logique des ponts, file de commandes (exécution
réelle de commandes inoffensives), client Ollama et API cloud contre un serveur HTTP local de
test, stockage des clés via un trousseau simulé, refus sans `keyring`.

Non vérifié faute de système CachyOS/Plasma : exécution réelle de `pkexec`, `chwd`, `pacman`,
`flatpak`, `checkupdates`, des scripts `plasmashell` du Dock et de l'ouverture des KCM ;
rendu avec le thème d'icônes Breeze (ici : glyphes de repli) et la police Inter.

Limites connues :
* les réglages actuels du Dock ne sont pas relus depuis Plasma (valeurs par défaut affichées,
  seules les valeurs modifiées sont appliquées) ; le thème actif est lu dans `kdeglobals` ;
* l'installation AUR passe par `paru`/`yay`, qui peuvent demander une confirmation interactive :
  l'aperçu prévient qu'un terminal peut être nécessaire ;
* la Logithèque ne connaît pas l'état « installé » des Flatpak issus de `flatpak search` ;
* les requêtes cloud ne sont pas diffusées en flux (réponse complète) ; la discussion locale l'est ;
* aucune traduction autre que le français n'est fournie (l'infrastructure est prête) ;
* pas d'Open WebUI / conteneur (mentionné dans le manifeste `ai-local`, non fait ici).
