import QtQuick
import QtQuick.Controls

ComboBox {
    id: control
    implicitHeight: 34
    font.pixelSize: Theme.fBody
    Accessible.name: displayText
    contentItem: Text {
        leftPadding: 12
        rightPadding: 28
        text: control.displayText
        color: Theme.text
        font: control.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        x: control.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        text: "⌄"
        color: Theme.textMuted
        font.pixelSize: 14
    }
    background: Rectangle {
        implicitWidth: 160
        radius: Theme.radiusMd
        color: Theme.surface
        border.width: control.visualFocus ? 2 : Theme.borderWidth
        border.color: control.visualFocus ? Theme.focus : Theme.border
    }
    delegate: ItemDelegate {
        required property int index
        required property var modelData
        width: control.width
        highlighted: control.highlightedIndex === index
        contentItem: Text {
            text: control.textRole ? parent.modelData[control.textRole] : parent.modelData
            color: Theme.text
            font.pixelSize: Theme.fBody
        }
        background: Rectangle { color: parent.highlighted ? Theme.accentSoft : Theme.surface }
    }
    popup.background: Rectangle {
        color: Theme.surface; radius: Theme.radiusMd
        border.width: Theme.borderWidth; border.color: Theme.border
    }
}
