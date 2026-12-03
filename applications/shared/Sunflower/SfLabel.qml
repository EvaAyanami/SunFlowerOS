import QtQuick
import QtQuick.Controls

// Texte standard : variant = "body" | "muted" | "caption" | "title" | "headline" | "display" | "mono"
Label {
    property string variant: "body"
    color: variant === "muted" || variant === "caption" ? Theme.textMuted : Theme.text
    font.pixelSize: ({ body: Theme.fBody, muted: Theme.fBody, caption: Theme.fSmall, title: Theme.fTitle,
                       headline: Theme.fHeadline, display: Theme.fDisplay, mono: Theme.fSmall })[variant] || Theme.fBody
    font.weight: variant === "title" ? Font.DemiBold : (variant === "headline" || variant === "display" ? Font.Bold : Font.Normal)
    font.family: variant === "mono" ? Theme.mono : font.family
    wrapMode: Text.Wrap
    linkColor: Theme.accentText
    onLinkActivated: function (l) { Qt.openUrlExternally(l) }
}
