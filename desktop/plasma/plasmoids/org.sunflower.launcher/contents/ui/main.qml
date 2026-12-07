// SPDX-License-Identifier: GPL-3.0-or-later
// Lanceur Sunflower : à gauche la « couronne » (8 favoris autour du symbole), à droite la
// recherche et toutes les applications. Modèles de données : ceux du menu de Plasma
// (org.kde.plasma.private.kicker, import privé : à revérifier à chaque version de Plasma).
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    readonly property bool french: Qt.locale().name.startsWith("fr")
    property alias rootModel: rootModel
    property alias runnerModel: runnerModel
    property string query: ""

    // shortcut: deux langues (fr, sinon en) ; passer à i18n/.po si d'autres traductions arrivent.
    function tr(fr, en) { return french ? fr : en }

    Plasmoid.icon: "start-here-sunflower"
    toolTipMainText: "Sunflower OS"
    toolTipSubText: tr("Applications et recherche", "Applications and search")
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: true

    Kicker.RootModel {
        id: rootModel
        autoPopulate: false
        appletInterface: root
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: true
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        showFavoritesPlaceholder: false
        Component.onCompleted: {
            favoritesModel.initForClient("org.sunflower.launcher.favorites.instance-" + Plasmoid.id)
            if (!Plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites(Plasmoid.configuration.favorites)
                }
                Plasmoid.configuration.favoritesPortedToKAstats = true
            }
            refresh()
        }
    }

    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: root
        mergeResults: true
        favoritesModel: rootModel.favoritesModel
        query: root.query
    }

    compactRepresentation: MouseArea {
        Layout.minimumWidth: height + Kirigami.Units.smallSpacing
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.name: root.toolTipSubText
        Accessible.role: Accessible.Button
        onClicked: root.expanded = !root.expanded
        Keys.onReturnPressed: root.expanded = !root.expanded
        Keys.onSpacePressed: root.expanded = !root.expanded

        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.min(parent.height, parent.width) - Kirigami.Units.smallSpacing
            height: width
            source: Plasmoid.icon
            rotation: root.expanded ? 45 : 0
            Behavior on rotation { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
        }
    }

    fullRepresentation: LauncherPopup { launcher: root }
}
