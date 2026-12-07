// SPDX-License-Identifier: GPL-3.0-or-later
// Disposition « Sunflower » pour Plasma 6 :
//   - deux îlots flottants en haut : lanceur + application active + son menu (gauche),
//     état du système, date et heure (droite) ;
//   - « Dock » en bas : flottant, centré, largeur ajustée au contenu, gestionnaire de tâches
//     à icônes avec lanceurs épinglés, corbeille.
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

var DOCK_LAUNCHERS = existingLaunchers([
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:org.kde.konsole.desktop",
    "applications:org.sunflower.welcome.desktop",
    "applications:org.sunflower.software.desktop",
    "applications:org.sunflower.system.desktop",
    "applications:systemsettings.desktop"
]);

// ---------------------------------------------------------------- îlots du haut
function island(alignment) {
    var p = new Panel;
    p.location = "top";
    p.height = 2 * Math.ceil(gridUnit * 1.8 / 2);   // ≈ 32 px, hauteur paire
    p.alignment = alignment;
    p.lengthMode = "fit";
    p.floating = true;
    p.hiding = "none";
    p.opacity = "translucent";
    return p;
}

// Favoris de la couronne (8 au plus ; migrés vers KActivitiesStats au premier chargement).
var CROWN = existingLaunchers([
    "preferred://browser",
    "applications:org.kde.dolphin.desktop",
    "applications:org.sunflower.software.desktop",
    "applications:systemsettings.desktop",
    "applications:org.sunflower.ai.desktop",
    "applications:org.sunflower.toolbox.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.sunflower.welcome.desktop"
]).map(function (l) { return l.replace(/^applications:/, ""); });

var left = island("left");
configure(add(left, "org.sunflower.launcher"), "General",
          { favorites: CROWN, favoritesPortedToKAstats: false });
add(left, "org.sunflower.appname");
add(left, "org.kde.plasma.appmenu");      // menu global (applications Qt/KDE, GTK partiel)

var right = island("right");
// Méthode de saisie pour les langues qui en ont besoin (même liste que le panneau par défaut KDE).
var imeLangs = ["as", "bn", "bo", "brx", "doi", "gu", "hi", "ja", "kn", "ko", "kok", "ks", "lep",
                "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "si", "ta", "te",
                "th", "ur", "vi", "zh_CN", "zh_TW"];
if (imeLangs.indexOf(languageId) !== -1) {
    add(right, "org.kde.plasma.kimpanel");
}
add(right, "org.kde.plasma.systemtray");

// L'horloge vit à droite : centrée, elle serait recouverte par les menus longs (LibreOffice,
// Konsole en français) sur un écran de portable.
// Horloge : « jeu. 4 déc. 09:41 » (format QLocale, traduit selon la langue).
configure(add(right, "org.kde.plasma.digitalclock"), "Appearance", {
    showDate: true,
    dateFormat: "custom",
    customDateFormat: "ddd d MMM",
    dateDisplayFormat: 1,         // 1 = BesideTime (date à côté de l'heure)
    autoFontAndSize: false,       // sinon le texte remplit toute la hauteur de l'îlot
    fontFamily: "Inter",
    fontSize: 10,
    fontWeight: 700
});

// ---------------------------------------------------------------- Dock
var dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.ceil(gridUnit * 3.7 / 2);   // 60 px : icônes de 48
dock.alignment = "center";
dock.lengthMode = "fit";      // largeur = contenu
dock.floating = true;
dock.hiding = "none";         // visible en permanence : plus simple pour débuter
dock.opacity = "translucent";

configure(add(dock, "org.kde.plasma.icontasks"), "General",
          { launchers: DOCK_LAUNCHERS, fill: false, iconSpacing: 1, indicateAudioStreams: false });
add(dock, "org.kde.plasma.marginsseparator");
add(dock, "org.kde.plasma.trash");
