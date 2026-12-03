import QtQuick
import QtQuick.Layouts

// Notification passagère : toast.show("texte", "success" | "danger" | "info" | "warning")
Item {
    id: root
    property string message: ""
    property string tone: "info"
    property int timeout: 4500
    width: Math.min(parent ? parent.width - 48 : 480, Math.max(260, label.implicitWidth + 64))
    height: 46
    anchors.horizontalCenter: parent ? parent.horizontalCenter : undefined
    anchors.bottom: parent ? parent.bottom : undefined
    anchors.bottomMargin: shown ? 24 : -height
    property bool shown: false
    opacity: shown ? 1 : 0
    z: 1000
    Behavior on anchors.bottomMargin { NumberAnimation { duration: Theme.durNormal; easing.type: Easing.OutCubic } }
    Behavior on opacity { NumberAnimation { duration: Theme.durFast } }
    Accessible.role: Accessible.AlertMessage
    Accessible.name: message

    function show(text, t) { message = text; tone = t || "info"; shown = true; timer.restart() }
    Timer { id: timer; interval: root.timeout; onTriggered: root.shown = false }

    SfShadow { anchors.fill: bg; radius: bg.radius; elevation: 2 }
    Rectangle {
        id: bg
        anchors.fill: parent
        radius: Theme.radiusLg
        color: Theme.dark ? Theme.surfaceAlt : "#1E2128"
        border.width: Theme.highContrast ? 2 : 0
        border.color: Theme.tone(root.tone)
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 16; anchors.rightMargin: 16
        spacing: 10
        Rectangle { width: 8; height: 8; radius: 4; color: Theme.tone(root.tone) }
        Text {
            id: label
            Layout.fillWidth: true
            text: root.message
            color: Theme.dark ? Theme.text : "#F3F1EC"
            font.pixelSize: Theme.fBody
            elide: Text.ElideRight
        }
    }
    MouseArea { anchors.fill: parent; onClicked: root.shown = false }
}
