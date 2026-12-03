import QtQuick

// Ombre douce dessinée (sans effet GPU, fonctionne avec tous les moteurs de rendu).
Item {
    id: root
    property real radius: Theme.radiusLg
    property int elevation: 1
    visible: !Theme.highContrast
    Repeater {
        model: root.elevation + 1
        Rectangle {
            required property int index
            x: -index; y: index * 1.5 - index + 1
            width: root.width + 2 * index; height: root.height + index
            radius: root.radius + index
            color: Qt.rgba(Theme.shadow.r, Theme.shadow.g, Theme.shadow.b, Theme.shadow.a / (index + 1.6))
        }
    }
}
