import QtQuick
import QtQuick.Layouts

// État vide ou fonction indisponible : affiché honnêtement, jamais de fausses données.
ColumnLayout {
    id: root
    property string glyph: "○"
    property string title: ""
    property string text: ""
    property string tone: "neutral"
    Layout.fillWidth: true
    spacing: 8
    Accessible.role: Accessible.StaticText
    Accessible.name: title + ". " + text
    Rectangle {
        Layout.alignment: Qt.AlignHCenter
        width: 52; height: 52; radius: 26
        color: Theme.soft(Theme.tone(root.tone), 0.14)
        Text { anchors.centerIn: parent; text: root.glyph; font.pixelSize: 22; color: Theme.tone(root.tone) }
    }
    SfLabel { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: root.title; variant: "title" }
    SfLabel { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: root.text; variant: "muted"; visible: text !== "" }
}
