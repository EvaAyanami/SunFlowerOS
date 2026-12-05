// SPDX-License-Identifier: GPL-3.0-or-later
// Disposition « Sunflower » (façon macOS) pour Plasma 6 :
//   - barre supérieure fine : lanceur, menu global, espace, zone de notification, horloge + date ;
//   - « Dock » en bas : flottant, centré, largeur ajustée au contenu, gestionnaire de tâches
//     à icônes avec lanceurs épinglés.
// Exécuté par plasmashell (moteur de scripts du bureau) quand ce Global Theme est appliqué
// avec sa disposition, ou à la première session d'un nouvel utilisateur.
// API : https://develop.kde.org/docs/plasma/scripting/api/
//   Panel : location, height, alignment, lengthMode ("fit", depuis Plasma 6.0), floating, hiding.

// ---------------------------------------------------------------- fond d'écran
var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}

// ---------------------------------------------------------------- utilitaires
// Ne garde que les lanceurs dont l'application est installée (évite des icônes cassées).
function existingLaunchers(candidates) {
    var out = [];
    for (var i = 0; i < candidates.length; i++) {
        var url = candidates[i];
        if (url.indexOf("applications:") === 0) {
            if (applicationExists(url.substring("applications:".length))) {
                out.push(url);
            }
        } else {
            out.push(url); // ex. preferred://browser : résolu par Plasma
        }
    }
    return out;
}

// Ajoute un widget ; renvoie null (au lieu d'une erreur qui interromprait tout le script et
// laisserait le bureau sans barre) si le plasmoïde n'est pas installé.
function add(panel, plugin) {
    var w = panel.addWidget(plugin);
    if (!w || typeof w.writeConfig !== "function") {
        print("Sunflower : widget absent, ignoré : " + plugin);
        return null;
    }
    return w;
}

// Écrit des clés dans un groupe de configuration d'un widget (ignoré si le widget manque).
function configure(widget, group, values) {
    if (!widget) {
        return;
    }
    widget.currentConfigGroup = [group];
    for (var key in values) {
        widget.writeConfig(key, values[key]);
    }
}

var SUNFLOWER_ICON = "start-here-sunflower";
// Icône fournie par sunflower-branding ; à défaut, on garde l'icône par défaut du lanceur.
var hasSunflowerIcon =
    fileExists("/usr/share/icons/hicolor/scalable/apps/" + SUNFLOWER_ICON + ".svg") ||
    fileExists("/usr/share/icons/hicolor/48x48/apps/" + SUNFLOWER_ICON + ".png");

var DOCK_LAUNCHERS = existingLaunchers([
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:org.kde.konsole.desktop",
    "applications:org.sunflower.welcome.desktop",
    "applications:org.sunflower.software.desktop",
    "applications:org.sunflower.system.desktop",
    "applications:systemsettings.desktop"
]);

// ---------------------------------------------------------------- barre supérieure
var topBar = new Panel;
topBar.location = "top";
topBar.height = 2 * Math.ceil(gridUnit * 1.5 / 2);   // fine, hauteur paire (≈ 26 px)
topBar.floating = false;
topBar.hiding = "none";
topBar.opacity = "translucent";   // toujours translucide (flou derrière), même fenêtre agrandie

// Favoris du menu (Plasma les migre vers KActivitiesStats au premier chargement si
// favoritesPortedToKAstats=false — cf. plasma-desktop applets/kickoff/main.qml).
var MENU_FAVORITES = existingLaunchers([
    "preferred://browser",
    "applications:org.sunflower.welcome.desktop",
    "applications:org.sunflower.system.desktop",
    "applications:org.sunflower.software.desktop",
    "applications:org.kde.dolphin.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.sunflower.ai.desktop",
    "applications:org.sunflower.toolbox.desktop"
]).map(function (l) { return l.replace(/^applications:/, ""); });

var kickoff = add(topBar, "org.kde.plasma.kickoff");
configure(kickoff, "General", { favorites: MENU_FAVORITES, favoritesPortedToKAstats: false });
if (hasSunflowerIcon) {
    configure(kickoff, "General", { icon: SUNFLOWER_ICON });
}

add(topBar, "org.kde.plasma.appmenu");      // menu global (applications Qt/KDE, GTK partiel)
add(topBar, "org.kde.plasma.panelspacer");

// Méthode de saisie pour les langues qui en ont besoin (même liste que le panneau par défaut KDE).
var imeLangs = ["as", "bn", "bo", "brx", "doi", "gu", "hi", "ja", "kn", "ko", "kok", "ks", "lep",
                "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "si", "ta", "te",
                "th", "ur", "vi", "zh_CN", "zh_TW"];
if (imeLangs.indexOf(languageId) !== -1) {
    add(topBar, "org.kde.plasma.kimpanel");
}

add(topBar, "org.kde.plasma.systemtray");

// Horloge : « jeu. 4 déc. 09:41 » (format QLocale, traduit selon la langue).
configure(add(topBar, "org.kde.plasma.digitalclock"), "Appearance", {
    showDate: true,
    dateFormat: "custom",
    customDateFormat: "ddd d MMM",
    dateDisplayFormat: 1          // 1 = BesideTime (date à côté de l'heure)
});

// ---------------------------------------------------------------- Dock
var dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.ceil(gridUnit * 3 / 2);
dock.alignment = "center";
dock.lengthMode = "fit";      // largeur = contenu
dock.floating = true;
dock.hiding = "none";         // visible en permanence : plus simple pour débuter
dock.opacity = "translucent";

// Grille plein écran des applications (façon Launchpad), en tête du Dock — kdeplasma-addons.
configure(add(dock, "org.kde.plasma.kickerdash"), "General",
          { icon: "view-grid", favoriteApps: MENU_FAVORITES, favoritesPortedToKAstats: false });

configure(add(dock, "org.kde.plasma.icontasks"), "General",
          { launchers: DOCK_LAUNCHERS, fill: false });
