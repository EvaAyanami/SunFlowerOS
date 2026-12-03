import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Barre latérale : model = [{ label, glyph, icon?, header? }] ; flèches haut/bas pour naviguer.
Rectangle {
    id: root
    property var model: []
    property int currentIndex: 0
    property string appName: ""
    property string appSubtitle: ""
    property string appGlyph: "✿"
    property alias footer: footerSlot.data
    signal activated(int index)
    property bool keyboardUsed: false
    implicitWidth: 248
    color: Theme.sidebar
    Accessible.role: Accessible.List
    Accessible.name: appName

    onCurrentIndexChanged: if (list.currentIndex !== currentIndex) list.currentIndex = currentIndex

    Rectangle { anchors.right: parent.right; width: Theme.borderWidth; height: parent.height; color: Theme.border }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        anchors.topMargin: 20
        spacing: 8
        RowLayout {
            Layout.leftMargin: 8
            Layout.bottomMargin: 12
            spacing: 10
            SfLogo { visible: root.appGlyph === ""; size: 36 }
            Rectangle {
                visible: root.appGlyph !== ""
                width: 36; height: 36; radius: 10
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.lighter(Theme.accent, 1.15) }
                    GradientStop { position: 1; color: Qt.darker(Theme.accent, 1.12) }
                }
                Text { anchors.centerIn: parent; text: root.appGlyph; color: Theme.accentFg; font.pixelSize: 19; font.bold: true }
            }
            ColumnLayout {
                spacing: 0
                SfLabel { text: root.appName; font.weight: Font.Bold; font.pixelSize: Theme.fBodyLarge }
                SfLabel { text: root.appSubtitle; variant: "caption"; visible: text !== "" }
            }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: root.model
            clip: true
            spacing: 2
            focus: true
            activeFocusOnTab: true
            keyNavigationEnabled: true
            boundsBehavior: Flickable.StopAtBounds
            currentIndex: root.currentIndex
            highlightMoveDuration: 0
            onCurrentIndexChanged: if (currentIndex !== root.currentIndex && currentIndex >= 0) root.activated(currentIndex)
            Accessible.role: Accessible.List
            Accessible.name: root.appName
            Keys.onPressed: root.keyboardUsed = true
            delegate: Column {
                id: entry
                required property var modelData
                required property int index
                width: ListView.view.width
                spacing: 2
                SfLabel {
                    visible: !!entry.modelData.header
                    text: entry.modelData.header || ""
                    variant: "caption"
                    font.weight: Font.DemiBold
                    leftPadding: 10
                    topPadding: entry.index === 0 ? 0 : 14
                    bottomPadding: 4
                }
                ItemDelegate {
                    id: item
                    width: parent.width
                    height: 36
                    hoverEnabled: true
                    focusPolicy: Qt.NoFocus
                    readonly property bool current: entry.index === list.currentIndex
                    Accessible.role: Accessible.ListItem
                    Accessible.name: entry.modelData.label
                    Accessible.selected: current
                    onClicked: { list.currentIndex = entry.index; root.activated(entry.index) }
                    background: Rectangle {
                        radius: Theme.radiusMd
                        color: item.current ? Theme.accentSoft : (item.hovered ? Theme.hover : "transparent")
                        border.width: item.current && ((list.activeFocus && root.keyboardUsed) || Theme.highContrast) ? 2 : 0
                        border.color: list.activeFocus && root.keyboardUsed ? Theme.focus : Theme.accent
                    }
                    contentItem: RowLayout {
                        spacing: 10
                        SfIcon {
                            name: entry.modelData.icon || ""
                            glyph: entry.modelData.glyph || "•"
                            size: 18
                            color: item.current ? Theme.accentText : Theme.textMuted
                        }
                        Text {
                            Layout.fillWidth: true
                            text: entry.modelData.label
                            color: Theme.text
                            font.pixelSize: Theme.fBody
                            font.weight: item.current ? Font.DemiBold : Font.Normal
                            elide: Text.ElideRight
                        }
                        Text {
                            visible: !!entry.modelData.external
                            text: "↗"
                            color: Theme.textMuted
                            font.pixelSize: Theme.fSmall
                        }
                    }
                }
            }
        }
        ColumnLayout { id: footerSlot; Layout.fillWidth: true; Layout.fillHeight: false; spacing: 6 }
    }
}
