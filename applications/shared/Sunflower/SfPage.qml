import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Page défilante centrée, largeur de lecture confortable.
ScrollView {
    id: root
    property string title: ""
    property string subtitle: ""
    property real maxWidth: 880
    default property alias content: body.data
    property alias headerExtra: extra.data
    contentWidth: availableWidth
    clip: true
    Accessible.role: Accessible.Pane
    Accessible.name: title

    ColumnLayout {
        id: outer
        width: Math.max(200, Math.min(root.availableWidth - 2 * Theme.pagePad, root.maxWidth))
        x: (root.availableWidth - width) / 2
        spacing: Theme.sp(5)
        Item { Layout.preferredHeight: Theme.sp(4) }
        RowLayout {
            Layout.fillWidth: true
            visible: root.title !== ""
            spacing: 12
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                SfLabel { text: root.title; variant: "headline"; Layout.fillWidth: true; Accessible.role: Accessible.Heading }
                SfLabel { text: root.subtitle; variant: "muted"; visible: text !== ""; Layout.fillWidth: true; font.pixelSize: Theme.fBodyLarge }
            }
            Row { id: extra; spacing: 8; Layout.alignment: Qt.AlignBottom }
        }
        ColumnLayout {
            id: body
            Layout.fillWidth: true
            spacing: Theme.sp(4)
        }
        Item { Layout.preferredHeight: Theme.sp(8) }
    }
}
