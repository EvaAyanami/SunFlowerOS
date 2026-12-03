import QtQuick
import Sunflower.Native

// Icône du thème système (Breeze sous Plasma) ; à défaut, glyphe Unicode de repli.
Item {
    id: root
    property string name: ""
    property string glyph: "•"
    property real size: 20
    property color color: Theme.text
    implicitWidth: size
    implicitHeight: size
    Accessible.ignored: true
    readonly property bool themed: name !== "" && Native.hasIcon(name)
    Image {
        anchors.fill: parent
        visible: root.themed
        source: root.themed ? "image://sficon/" + root.name : ""
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        smooth: true
    }
    Text {
        anchors.centerIn: parent
        visible: !root.themed
        text: root.glyph
        color: root.color
        font.pixelSize: root.size * 0.82
    }
}
