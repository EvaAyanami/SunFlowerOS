/* SPDX-License-Identifier: GPL-3.0-or-later
   Sunflower OS — barre latérale de l'installateur (étapes verticales, façon assistant macOS).
   API : calamares/src/calamares/calamares-sidebar.qml (ViewManager, Branding). */
import io.calamares.ui 1.0
import io.calamares.core 1.0

import QtQuick 2.15
import QtQuick.Layouts 1.3

Rectangle {
    id: side
    color: "#EFECE5"
    width: 240

    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: "#D8D4CB" }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 6

        Image {
            source: "file:/" + Branding.imagePath(Branding.ProductLogo)
            sourceSize.width: 56; sourceSize.height: 56
            Layout.preferredWidth: 56; Layout.preferredHeight: 56
        }
        Text {
            text: qsTr("Installer") + "\n" + Branding.string(Branding.ProductName)
            color: "#16181D"; font.pixelSize: 17; font.weight: Font.DemiBold
            Layout.topMargin: 8; Layout.bottomMargin: 18
        }

        Repeater {
            model: ViewManager
            RowLayout {
                readonly property bool current: index === ViewManager.currentStepIndex
                readonly property bool done: index < ViewManager.currentStepIndex
                Layout.fillWidth: true
                spacing: 10
                Rectangle {
                    width: 20; height: 20; radius: 10
                    color: parent.current || parent.done ? "#F5B700" : "transparent"
                    border.width: parent.current || parent.done ? 0 : 1.5
                    border.color: "#B9B4A9"
                    Text {
                        anchors.centerIn: parent
                        text: parent.parent.done ? "✓" : (index + 1)
                        color: parent.parent.current || parent.parent.done ? "#16181D" : "#5B5F68"
                        font.pixelSize: 11; font.weight: Font.DemiBold
                    }
                }
                Text {
                    text: display
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    color: parent.current ? "#16181D" : "#5B5F68"
                    font.pixelSize: 14
                    font.weight: parent.current ? Font.DemiBold : Font.Normal
                    Layout.topMargin: 6; Layout.bottomMargin: 6
                }
            }
        }
        Item { Layout.fillHeight: true }
        Text { text: Branding.string(Branding.VersionedName); color: "#8A8D95"; font.pixelSize: 11 }
    }
}
