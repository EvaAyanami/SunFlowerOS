import QtQuick
import QtQuick.Layouts

// Ligne « libellé : valeur » (valeur sélectionnable).
RowLayout {
    id: root
    property string label: ""
    property string value: ""
    property bool monospace: false
    Layout.fillWidth: true
    spacing: 16
    SfLabel { text: root.label; variant: "muted"; Layout.preferredWidth: 180; Layout.alignment: Qt.AlignTop }
    TextEdit {
        Layout.fillWidth: true
        text: root.value
        readOnly: true
        selectByMouse: true
        wrapMode: TextEdit.Wrap
        color: Theme.text
        selectionColor: Theme.selection
        font.pixelSize: Theme.fBody
        font.family: root.monospace ? Theme.mono : font.family
        Accessible.name: root.label + " : " + root.value
        Accessible.role: Accessible.StaticText
    }
}
