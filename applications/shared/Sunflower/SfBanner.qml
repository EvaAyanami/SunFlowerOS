import QtQuick
import QtQuick.Layouts

// Bandeau d'information (tone : info | warning | danger | success).
Rectangle {
    id: root
    property string text: ""
    property string tone: "info"
    property string glyph: tone === "danger" ? "✕" : tone === "warning" ? "!" : tone === "success" ? "✓" : "i"
    Layout.fillWidth: true
    implicitHeight: row.implicitHeight + 24
    radius: Theme.radiusMd
    color: Theme.soft(Theme.tone(tone), Theme.dark ? 0.12 : 0.09)
    border.width: Theme.borderWidth
    border.color: Theme.soft(Theme.tone(tone), Theme.highContrast ? 1 : 0.35)
    Accessible.role: Accessible.StaticText
    Accessible.name: text
    RowLayout {
        id: row
        anchors.fill: parent
        anchors.margins: 12
        spacing: 10
        Rectangle {
            Layout.alignment: Qt.AlignTop
            width: 20; height: 20; radius: 10
            color: Theme.tone(root.tone)
            Text { anchors.centerIn: parent; text: root.glyph; color: Theme.dark ? "#16181D" : "#FFFFFF"; font.pixelSize: 12; font.bold: true }
        }
        SfLabel { Layout.fillWidth: true; text: root.text }
    }
}
