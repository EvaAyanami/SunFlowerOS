import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Confirmation simple : confirm.ask("titre", "texte", function () { … })
Popup {
    id: root
    property string title: ""
    property string text: ""
    property string confirmText: Tr.common_delete
    property bool destructive: true
    property var onYes: null
    function ask(t, body, cb) { title = t; text = body; onYes = cb; open() }
    modal: true
    focus: true
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(460, (parent ? parent.width : 600) - 64)
    padding: 24
    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, Theme.dark ? 0.55 : 0.35) }
    background: Item {
        SfShadow { anchors.fill: parent; radius: Theme.radiusXl; elevation: 3 }
        Rectangle { anchors.fill: parent; radius: Theme.radiusXl; color: Theme.surface; border.width: Theme.borderWidth; border.color: Theme.border }
    }
    contentItem: ColumnLayout {
        spacing: 14
        SfLabel { text: root.title; variant: "title"; Layout.fillWidth: true }
        SfLabel { text: root.text; variant: "muted"; Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            SfButton { text: Tr.common_cancel; onClicked: root.close() }
            SfButton {
                variant: root.destructive ? "danger" : "primary"
                text: root.confirmText
                onClicked: { root.close(); if (root.onYes) root.onYes() }
            }
        }
    }
}
