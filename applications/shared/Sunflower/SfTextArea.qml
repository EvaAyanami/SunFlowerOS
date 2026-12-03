import QtQuick
import QtQuick.Controls

// Zone de texte multi-ligne défilante (monospace en option).
ScrollView {
    id: root
    property alias text: area.text
    property alias readOnly: area.readOnly
    property alias placeholderText: area.placeholderText
    property alias textArea: area
    property bool monospace: false
    property string accessibleName: placeholderText
    implicitHeight: 140
    clip: true
    background: Rectangle {
        radius: Theme.radiusMd
        color: area.readOnly ? Theme.surfaceAlt : Theme.surface
        border.width: area.activeFocus ? 2 : Theme.borderWidth
        border.color: area.activeFocus ? Theme.focus : Theme.border
    }
    TextArea {
        id: area
        wrapMode: TextEdit.Wrap
        color: Theme.text
        placeholderTextColor: Theme.textMuted
        selectionColor: Theme.selection
        selectedTextColor: Theme.text
        selectByMouse: true
        font.pixelSize: root.monospace ? Theme.fSmall : Theme.fBody
        font.family: root.monospace ? Theme.mono : font.family
        padding: 10
        background: null
        Accessible.name: root.accessibleName
    }
}
