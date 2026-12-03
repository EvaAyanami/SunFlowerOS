import QtQuick
import QtQuick.Controls

TextField {
    id: control
    property bool monospace: false
    implicitHeight: 34
    leftPadding: 12; rightPadding: 12
    color: Theme.text
    placeholderTextColor: Theme.textMuted
    selectionColor: Theme.selection
    selectedTextColor: Theme.text
    font.pixelSize: Theme.fBody
    font.family: monospace ? Theme.mono : font.family
    Accessible.name: placeholderText
    background: Rectangle {
        radius: Theme.radiusMd
        color: Theme.surface
        border.width: control.activeFocus ? 2 : Theme.borderWidth
        border.color: control.activeFocus ? Theme.focus : Theme.border
    }
}
