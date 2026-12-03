import QtQuick
import QtQuick.Controls

// Contrôle segmenté : model = [{ value, label, glyph? }], value = valeur sélectionnée.
Rectangle {
    id: root
    property var model: []
    property string value: ""
    property string accessibleName: ""
    signal selected(string value)
    implicitHeight: 36
    implicitWidth: row.implicitWidth + 8
    radius: Theme.radiusMd + 2
    color: Theme.dark ? Theme.surfaceAlt : Theme.surfaceAlt
    border.width: Theme.borderWidth
    border.color: Theme.border
    Accessible.role: Accessible.PageTabList
    Accessible.name: accessibleName
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 2
        Repeater {
            model: root.model
            AbstractButton {
                id: seg
                required property var modelData
                readonly property bool active: root.value === modelData.value
                implicitHeight: 28
                implicitWidth: Math.max(72, lbl.implicitWidth + 28)
                hoverEnabled: true
                Accessible.role: Accessible.PageTab
                Accessible.name: modelData.label
                Accessible.checked: active
                onClicked: { root.value = modelData.value; root.selected(modelData.value) }
                Keys.onLeftPressed: nextItemInFocusChain(false).forceActiveFocus()
                Keys.onRightPressed: nextItemInFocusChain(true).forceActiveFocus()
                background: Rectangle {
                    radius: Theme.radiusMd
                    color: seg.active ? Theme.surface : (seg.hovered ? Theme.hover : "transparent")
                    border.width: seg.visualFocus ? 2 : (seg.active && Theme.highContrast ? 2 : 0)
                    border.color: seg.visualFocus ? Theme.focus : Theme.accent
                    SfShadow { anchors.fill: parent; radius: parent.radius; elevation: 0; visible: seg.active && !Theme.highContrast; z: -1 }
                }
                contentItem: Text {
                    id: lbl
                    text: (seg.modelData.glyph ? seg.modelData.glyph + "  " : "") + seg.modelData.label
                    color: seg.active ? Theme.text : Theme.textMuted
                    font.pixelSize: Theme.fBody
                    font.weight: seg.active ? Font.DemiBold : Font.Normal
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }
}
