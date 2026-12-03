import QtQuick
import QtQuick.Layouts

// Carte arrondie avec ombre légère ; les enfants sont empilés verticalement.
Item {
    id: root
    property string title: ""
    property string subtitle: ""
    property string glyph: ""
    property real padding: Theme.pad
    property int spacing: Theme.gap
    property color color: Theme.surface
    property bool highlighted: false
    default property alias content: body.data
    property alias headerExtra: extra.data
    implicitWidth: 320
    implicitHeight: col.implicitHeight + 2 * padding
    Layout.fillWidth: true
    Accessible.role: Accessible.Grouping
    Accessible.name: title

    SfShadow { anchors.fill: bg; radius: bg.radius }
    Rectangle {
        id: bg
        anchors.fill: parent
        radius: Theme.radiusLg
        color: root.color
        border.width: root.highlighted ? 2 : Theme.borderWidth
        border.color: root.highlighted ? Theme.accent : Theme.border
    }
    ColumnLayout {
        id: col
        anchors.fill: parent
        anchors.margins: root.padding
        spacing: 0
        RowLayout {
            visible: root.title !== ""
            Layout.fillWidth: true
            Layout.bottomMargin: body.implicitHeight > 0 ? root.spacing : 0
            spacing: 10
            Rectangle {
                visible: root.glyph !== ""
                width: 32; height: 32; radius: 9
                color: Theme.accentSoft
                Text { anchors.centerIn: parent; text: root.glyph; font.pixelSize: 16; color: Theme.accentText }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                SfLabel { text: root.title; variant: "title"; Layout.fillWidth: true }
                SfLabel { text: root.subtitle; variant: "muted"; visible: root.subtitle !== ""; Layout.fillWidth: true }
            }
            Row { id: extra; spacing: 8; Layout.alignment: Qt.AlignVCenter }
        }
        ColumnLayout {
            id: body
            Layout.fillWidth: true
            spacing: root.spacing
        }
    }
}
