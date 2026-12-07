// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.private.sessions as Sessions

FocusScope {
    id: view

    required property var launcher
    readonly property int unit: Kirigami.Units.gridUnit
    readonly property bool searching: search.text.length > 0
    // runnerModel.count est lu pour réévaluer la liaison quand les résultats arrivent.
    readonly property var gridModel: searching
        ? (launcher.runnerModel.count ? launcher.runnerModel.modelForRow(0) : null)
        : (launcher.rootModel.count ? launcher.rootModel.modelForRow(0) : null)

    Layout.preferredWidth: unit * 44
    Layout.preferredHeight: unit * 28
    Layout.minimumWidth: unit * 36
    Layout.minimumHeight: unit * 24
    focus: true

    function run(model, row) {
        if (model && row >= 0 && model.trigger(row, "", null)) {
            launcher.expanded = false
        }
    }

    Connections {
        target: view.launcher
        function onExpandedChanged() {
            if (view.launcher.expanded) {
                search.text = ""
                grid.currentIndex = -1
                search.forceActiveFocus()
            }
        }
    }

    Sessions.SessionManagement { id: session }

    RowLayout {
        anchors.fill: parent
        anchors.margins: view.unit
        spacing: view.unit * 1.5

        // ------------------------------------------------ couronne de favoris
        ColumnLayout {
            Layout.preferredWidth: view.unit * 17
            Layout.maximumWidth: view.unit * 17
            Layout.fillHeight: true
            spacing: 0

            Item {
                id: crown
                Layout.fillWidth: true
                Layout.fillHeight: true
                readonly property real side: Math.min(width, height)
                readonly property real cell: view.unit * 4
                readonly property real radius: side / 2 - cell / 2
                property string hovered: ""

                Kirigami.Icon {
                    roundToIconSize: false
                    anchors.centerIn: parent
                    width: view.unit * 3.4
                    height: width
                    source: "sunflower-logo"
                    opacity: crown.hovered ? 0 : 1
                    Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
                }
                PC3.Label {
                    anchors.centerIn: parent
                    width: crown.side - crown.cell * 2.3
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    font.weight: Font.DemiBold
                    text: crown.hovered
                }

                Repeater {
                    model: view.launcher.rootModel.favoritesModel
                    delegate: Item {
                        id: petal
                        required property int index
                        required property var model
                        readonly property real angle: (index / Math.min(8, Math.max(1, view.launcher.rootModel.favoritesModel.count))) * 2 * Math.PI - Math.PI / 2
                        visible: index < 8
                        width: crown.cell
                        height: crown.cell
                        x: crown.width / 2 + crown.radius * Math.cos(angle) - width / 2
                        y: crown.height / 2 + crown.radius * Math.sin(angle) - height / 2
                        activeFocusOnTab: visible
                        Accessible.role: Accessible.Button
                        Accessible.name: model.display
                        Keys.onReturnPressed: view.run(view.launcher.rootModel.favoritesModel, index)

                        Rectangle {
                            anchors.fill: parent
                            radius: width / 2
                            color: Kirigami.Theme.textColor
                            opacity: petalMouse.containsMouse || petal.activeFocus ? 0.12 : 0.05
                        }
                        Kirigami.Icon {
                            roundToIconSize: false
                            anchors.centerIn: parent
                            width: view.unit * 2.6
                            height: width
                            source: petal.model.decoration
                            scale: petalMouse.containsMouse ? 1.12 : 1
                            Behavior on scale { NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutCubic } }
                        }
                        MouseArea {
                            id: petalMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onContainsMouseChanged: crown.hovered = containsMouse ? petal.model.display : ""
                            onClicked: mouse => {
                                if (mouse.button === Qt.RightButton) {
                                    favMenu.openFor(petal.model.favoriteId)
                                } else {
                                    view.run(view.launcher.rootModel.favoritesModel, petal.index)
                                }
                            }
                        }
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: view.unit
                spacing: Kirigami.Units.smallSpacing
                Repeater {
                    model: [
                        { icon: "system-lock-screen", fr: "Verrouiller", en: "Lock", can: session.canLock, act: () => session.lock() },
                        { icon: "system-suspend", fr: "Suspendre", en: "Sleep", can: session.canSuspend, act: () => session.suspend() },
                        { icon: "system-log-out", fr: "Fermer la session", en: "Log out", can: session.canLogout, act: () => session.requestLogout() },
                        { icon: "system-reboot", fr: "Redémarrer", en: "Restart", can: session.canReboot, act: () => session.requestReboot() },
                        { icon: "system-shutdown", fr: "Éteindre", en: "Shut down", can: session.canShutdown, act: () => session.requestShutdown() }
                    ].filter(a => a.can)
                    delegate: PC3.ToolButton {
                        required property var modelData
                        icon.name: modelData.icon
                        display: PC3.AbstractButton.IconOnly
                        text: view.launcher.tr(modelData.fr, modelData.en)
                        PC3.ToolTip.text: text
                        PC3.ToolTip.visible: hovered
                        PC3.ToolTip.delay: Kirigami.Units.toolTipDelay
                        onClicked: { view.launcher.expanded = false; modelData.act() }
                    }
                }
            }
        }

        // ------------------------------------------------ recherche et applications
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: view.unit * 0.75

            PC3.TextField {
                id: search
                Layout.fillWidth: true
                focus: true
                placeholderText: view.launcher.tr("Rechercher…", "Search…")
                onTextChanged: { view.launcher.query = text; grid.currentIndex = text ? 0 : -1 }
                Keys.onDownPressed: { grid.currentIndex = Math.max(0, grid.currentIndex); grid.forceActiveFocus() }
                Keys.onEscapePressed: text ? text = "" : view.launcher.expanded = false
                onAccepted: view.run(view.gridModel, Math.max(0, grid.currentIndex))
            }

            PC3.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true

                GridView {
                    id: grid
                    clip: true
                    readonly property real usable: width - view.unit   // place de la barre de défilement
                    cellWidth: Math.floor(usable / Math.max(3, Math.floor(usable / (view.unit * 5.6))))
                    cellHeight: view.unit * 5.4
                    model: view.gridModel
                    currentIndex: -1
                    boundsBehavior: Flickable.StopAtBounds
                    keyNavigationEnabled: true
                    Keys.onReturnPressed: view.run(view.gridModel, currentIndex)
                    Keys.onEscapePressed: search.forceActiveFocus()
                    Keys.onPressed: event => {
                        if (event.text.trim().length === 1 && !event.modifiers) {
                            search.forceActiveFocus()
                            search.insert(search.length, event.text)
                            event.accepted = true
                        }
                    }

                    delegate: Item {
                        id: app
                        required property int index
                        required property var model
                        width: grid.cellWidth
                        height: grid.cellHeight
                        Accessible.role: Accessible.Button
                        Accessible.name: model.display

                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: 2
                            radius: 14
                            color: Kirigami.Theme.textColor
                            opacity: app.GridView.isCurrentItem ? 0.14 : appMouse.containsMouse ? 0.08 : 0
                        }
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: Kirigami.Units.smallSpacing * 2
                            spacing: Kirigami.Units.smallSpacing
                            Kirigami.Icon {
                                roundToIconSize: false
                                Layout.alignment: Qt.AlignHCenter
                                Layout.preferredWidth: view.unit * 2.6
                                Layout.preferredHeight: view.unit * 2.6
                                source: app.model.decoration
                            }
                            PC3.Label {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignTop
                                maximumLineCount: 2
                                wrapMode: Text.Wrap
                                elide: Text.ElideRight
                                font: Kirigami.Theme.smallFont
                                text: app.model.display
                            }
                        }
                        MouseArea {
                            id: appMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: mouse => {
                                if (mouse.button === Qt.RightButton) {
                                    favMenu.openFor(app.model.favoriteId)
                                } else {
                                    view.run(view.gridModel, app.index)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    PC3.Menu {
        id: favMenu
        property string favId
        property bool isFavorite
        function openFor(id) {
            if (!id) {
                return
            }
            favId = id
            isFavorite = view.launcher.rootModel.favoritesModel.isFavorite(id)
            popup()
        }
        PC3.MenuItem {
            icon.name: favMenu.isFavorite ? "list-remove" : "list-add"
            text: favMenu.isFavorite
                ? view.launcher.tr("Retirer de la couronne", "Remove from crown")
                : view.launcher.tr("Ajouter à la couronne", "Add to crown")
            enabled: favMenu.isFavorite || view.launcher.rootModel.favoritesModel.count < 8
            onTriggered: favMenu.isFavorite
                ? view.launcher.rootModel.favoritesModel.removeFavorite(favMenu.favId)
                : view.launcher.rootModel.favoritesModel.addFavorite(favMenu.favId)
        }
    }
}
