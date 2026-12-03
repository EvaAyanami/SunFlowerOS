import QtQuick

// Tournesol dessiné en formes simples (aucun fichier externe requis).
Item {
    id: root
    property real size: 96
    property int petals: 14
    width: size; height: size
    Accessible.role: Accessible.Graphic
    Accessible.name: "Sunflower OS"
    // Symbole officiel s'il est installé ; sinon le dessin de repli ci-dessous.
    readonly property string officialSource: typeof sunflowerLogoUrl !== "undefined" ? sunflowerLogoUrl : ""
    Image {
        anchors.fill: parent
        visible: root.officialSource !== ""
        source: root.officialSource
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        fillMode: Image.PreserveAspectFit
        smooth: true
    }
    Item {
        id: fallback
        anchors.fill: parent
        visible: root.officialSource === ""
    Repeater {
        model: root.petals
        Item {
            required property int index
            anchors.fill: parent
            rotation: index * 360 / root.petals
            Rectangle {
                width: root.size * 0.17
                height: root.size * 0.36
                radius: width / 2
                x: (root.size - width) / 2
                y: root.size * 0.02
                color: index % 2 ? Theme.accent : Qt.lighter(Theme.accent, 1.18)
                antialiasing: true
            }
        }
    }
    Rectangle {
        anchors.centerIn: parent
        width: root.size * 0.46; height: width; radius: width / 2
        color: "#2E2110"
        border.width: root.size * 0.02
        border.color: Qt.darker(Theme.accent, 1.5)
        Grid {
            anchors.centerIn: parent
            columns: 4; spacing: root.size * 0.035
            Repeater {
                model: 16
                Rectangle { width: root.size * 0.04; height: width; radius: width / 2; color: "#5A4318" }
            }
        }
    }
    }
}
