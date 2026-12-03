import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ligne de réglage façon macOS : libellé + description à gauche, interrupteur à droite.
Switch {
    id: control
    property string description: ""
    Layout.fillWidth: true
    hoverEnabled: true
    padding: 0
    spacing: 16
    Accessible.name: text
    Accessible.description: description
    Accessible.role: Accessible.CheckBox
    Accessible.checked: checked

    indicator: Rectangle {
        x: control.width - width
        anchors.verticalCenter: parent.verticalCenter
        implicitWidth: 40; implicitHeight: 24
        radius: 12
        color: control.checked ? Theme.accent : (Theme.dark ? Theme.surfaceAlt : Theme.border)
        border.width: Theme.highContrast || control.visualFocus ? 2 : 0
        border.color: control.visualFocus ? Theme.focus : Theme.text
        opacity: control.enabled ? 1 : 0.45
        Behavior on color { ColorAnimation { duration: Theme.durFast } }
        Rectangle {
            width: 20; height: 20; radius: 10
            y: 2
            x: control.checked ? parent.width - width - 2 : 2
            color: Theme.highContrast ? Theme.text : "#FFFFFF"
            border.width: Theme.dark ? 0 : 1
            border.color: Qt.rgba(0, 0, 0, 0.08)
            Behavior on x { NumberAnimation { duration: Theme.durFast; easing.type: Easing.OutCubic } }
        }
    }
    contentItem: ColumnLayout {
        spacing: 2
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.rightMargin: control.indicator.width + control.spacing
        SfLabel { text: control.text; Layout.fillWidth: true; opacity: control.enabled ? 1 : 0.5 }
        SfLabel { text: control.description; variant: "caption"; visible: text !== ""; Layout.fillWidth: true }
    }
}
