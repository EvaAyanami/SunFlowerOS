// SPDX-License-Identifier: GPL-3.0-or-later
// Disposition « Sunflower Classic » (façon Windows) pour Plasma 6 :
// une seule barre des tâches en bas, pleine largeur : lanceur, tâches (icônes + lanceurs
// épinglés), zone de notification, horloge + date, « afficher le bureau ».
// API : https://develop.kde.org/docs/plasma/scripting/api/

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}

function existingLaunchers(candidates) {
    var out = [];
    for (var i = 0; i < candidates.length; i++) {
        var url = candidates[i];
        if (url.indexOf("applications:") === 0) {
            if (applicationExists(url.substring("applications:".length))) {
                out.push(url);
            }
        } else {
            out.push(url);
        }
    }
    return out;
}

var SUNFLOWER_ICON = "start-here-sunflower";
var hasSunflowerIcon =
    fileExists("/usr/share/icons/hicolor/scalable/apps/" + SUNFLOWER_ICON + ".svg") ||
    fileExists("/usr/share/icons/hicolor/48x48/apps/" + SUNFLOWER_ICON + ".png");

var LAUNCHERS = existingLaunchers([
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:org.kde.konsole.desktop",
    "applications:org.sunflower.welcome.desktop",
    "applications:org.sunflower.software.desktop",
    "applications:org.sunflower.system.desktop"
]);

var panel = new Panel;
panel.location = "bottom";
// Même calcul que le panneau par défaut de Plasma (hauteur paire, ~2,5 unités).
panel.height = 2 * Math.ceil(gridUnit * 2.5 / 2);
panel.floating = false;
panel.hiding = "none";

// Pas plus large qu'un écran 21:9 (comme le panneau par défaut de Plasma).
var maximumAspectRatio = 21 / 9;
if (panel.formFactor === "horizontal") {
    var geo = screenGeometry(panel.screen);
    var maximumWidth = Math.ceil(geo.height * maximumAspectRatio);
    if (geo.width > maximumWidth) {
        panel.alignment = "center";
        panel.minimumLength = maximumWidth;
        panel.maximumLength = maximumWidth;
    }
}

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

var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("favorites", MENU_FAVORITES);
kickoff.writeConfig("favoritesPortedToKAstats", false);
if (hasSunflowerIcon) {
    kickoff.currentConfigGroup = ["General"];
    kickoff.writeConfig("icon", SUNFLOWER_ICON);
}

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", LAUNCHERS);

panel.addWidget("org.kde.plasma.marginsseparator");

var imeLangs = ["as", "bn", "bo", "brx", "doi", "gu", "hi", "ja", "kn", "ko", "kok", "ks", "lep",
                "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "si", "ta", "te",
                "th", "ur", "vi", "zh_CN", "zh_TW"];
if (imeLangs.indexOf(languageId) !== -1) {
    panel.addWidget("org.kde.plasma.kimpanel");
}

panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "shortDate");

panel.addWidget("org.kde.plasma.showdesktop");
