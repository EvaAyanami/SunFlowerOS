import QtQuick
import QtQuick.Controls

CheckBox {
    id: control
    hoverEnabled: true
    Accessible.name: text
    indicator: Rectangle {
        implicitWidth: 18; implicitHeight: 18
        x: control.leftPadding
        anchors.verticalCenter: parent.verticalCenter
        radius: 5
        color: control.checked ? Theme.accent : Theme.surface
        border.width: control.visualFocus ? 2 : Theme.borderWidth
        border.color: control.visualFocus ? Theme.focus : (control.checked ? Theme.accent : Theme.border)
        Text { anchors.centerIn: parent; text: "✓"; visible: control.checked; color: Theme.accentFg; font.pixelSize: 13; font.bold: true }
    }
    contentItem: SfLabel {
        text: control.text
        leftPadding: control.indicator.width + 8
        verticalAlignment: Text.AlignVCenter
    }
}
