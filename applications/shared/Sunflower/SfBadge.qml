import QtQuick

// Pastille. tone : neutral | accent | success | warning | danger | info.
// provenance (prioritaire) : repo | sunflower | flathub | aur | cloud | local | privileged.
Rectangle {
    id: root
    property string text: ""
    property string tone: "neutral"
    property string provenance: ""
    property string glyph: ""
    readonly property var provTone: ({ repo: "success", official: "success", sunflower: "accent", flathub: "info",
                                       aur: "danger", cloud: "warning", local: "success", privileged: "warning" })
    readonly property var provGlyph: ({ repo: "✔", official: "✔", sunflower: "✿", flathub: "▣", aur: "⚠",
                                        cloud: "☁", local: "⌂", privileged: "🔒" })
    readonly property string effTone: provenance !== "" ? (provTone[provenance] || "neutral") : tone
    readonly property color ink: Theme.tone(effTone)
    readonly property string effGlyph: glyph !== "" ? glyph : (provGlyph[provenance] || "")
    implicitHeight: 22
    implicitWidth: row.implicitWidth + 16
    radius: height / 2
    color: Theme.soft(ink, Theme.dark ? 0.16 : 0.12)
    border.width: Theme.highContrast ? 1 : 0
    border.color: ink
    Accessible.role: Accessible.StaticText
    Accessible.name: text
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 4
        Text { visible: root.effGlyph !== ""; text: root.effGlyph; color: root.ink; font.pixelSize: Theme.fCaption }
        Text { text: root.text; color: root.ink; font.pixelSize: Theme.fCaption; font.weight: Font.DemiBold }
    }
}
