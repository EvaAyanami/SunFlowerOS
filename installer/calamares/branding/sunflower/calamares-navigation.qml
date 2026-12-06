/* SPDX-License-Identifier: GPL-3.0-or-later
   Sunflower OS — boutons de l'installateur (API : calamares/src/calamares/calamares-navigation.qml). */
import io.calamares.ui 1.0
import io.calamares.core 1.0

import QtQuick 2.15
import QtQuick.Controls.Basic
import QtQuick.Layouts 1.3

Rectangle {
    color: "#F7F5F0"
    height: 64

    Rectangle { width: parent.width; height: 1; color: "#D8D4CB" }

    component SfButton: Button {
        id: b
        property bool primary: false
        implicitHeight: 34
        leftPadding: 18; rightPadding: 18
        font.pixelSize: 14
        font.weight: primary ? Font.DemiBold : Font.Normal
        contentItem: Text {
            text: b.text.replace("&", ""); font: b.font
            color: !b.enabled ? "#A4A8B1" : b.primary ? "#16181D" : "#16181D"
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 9
            color: !b.enabled ? "#EFECE5" : b.primary ? (b.down ? "#D98E00" : b.hovered ? "#FFC21F" : "#F5B700")
                                                     : (b.down ? "#E4E0D7" : b.hovered ? "#F4F2EC" : "#FFFFFF")
            border.width: b.primary ? 0 : 1
            border.color: b.visualFocus ? "#4F5BD5" : "#D8D4CB"
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 20; anchors.rightMargin: 20
        spacing: 10
        SfButton {
            text: ViewManager.quitLabel
            enabled: ViewManager.quitEnabled
            visible: ViewManager.quitVisible
            ToolTip.visible: hovered; ToolTip.delay: 800; ToolTip.text: ViewManager.quitTooltip
            onClicked: ViewManager.quit()
        }
        Item { Layout.fillWidth: true }
        SfButton {
            text: ViewManager.backLabel
            enabled: ViewManager.backEnabled
            visible: ViewManager.backAndNextVisible
            onClicked: ViewManager.back()
        }
        SfButton {
            primary: true
            text: ViewManager.nextLabel
            enabled: ViewManager.nextEnabled
            visible: ViewManager.backAndNextVisible
            onClicked: ViewManager.next()
        }
    }
}
