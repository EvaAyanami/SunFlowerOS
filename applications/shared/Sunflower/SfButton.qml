import QtQuick
import QtQuick.Controls

// variant : "primary" | "secondary" | "ghost" | "danger"
Button {
    id: control
    property string variant: "secondary"
    property string glyph: ""
    property bool compact: false
    implicitHeight: compact ? 28 : 34
    leftPadding: compact ? 10 : 16
    rightPadding: compact ? 10 : 16
    font.pixelSize: compact ? Theme.fSmall : Theme.fBody
    font.weight: Font.Medium
    hoverEnabled: true
    Accessible.name: text
    Accessible.role: Accessible.Button

    readonly property color fill: variant === "primary" ? Theme.accent
                                : variant === "danger" ? Theme.danger
                                : variant === "ghost" ? "transparent" : Theme.surface
    readonly property color ink: variant === "primary" ? Theme.accentFg
                               : variant === "danger" ? (Theme.dark ? "#16181D" : "#FFFFFF")
                               : variant === "ghost" ? Theme.accentText : Theme.text

    contentItem: Row {
        spacing: 6
        Text {
            visible: control.glyph !== ""
            text: control.glyph
            color: control.ink
            font.pixelSize: control.font.pixelSize + 1
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: control.text
            font: control.font
            color: control.ink
            anchors.verticalCenter: parent.verticalCenter
            elide: Text.ElideRight
        }
    }
    background: Rectangle {
        radius: Theme.radiusMd
        color: control.fill
        border.width: control.variant === "secondary" || Theme.highContrast ? Theme.borderWidth : 0
        border.color: Theme.highContrast && control.variant !== "secondary" ? Theme.text : Theme.border
        opacity: control.enabled ? 1 : 0.45
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: control.down ? Theme.pressed : (control.hovered ? Theme.hover : "transparent")
            Behavior on color { ColorAnimation { duration: Theme.durFast } }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: parent.radius + 3
            color: "transparent"
            border.width: 2
            border.color: Theme.focus
            visible: control.visualFocus
        }
    }
}
