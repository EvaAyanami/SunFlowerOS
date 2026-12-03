import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Fenêtre type : barre latérale + pages (StackLayout) + aperçu de commandes + toast.
ApplicationWindow {
    id: win
    property var pages: []
    property int currentPage: 0
    property string appName: ""
    property string appSubtitle: ""
    property string appGlyph: "✿"
    property var queue: null
    property alias toast: toast
    property alias sidebarFooter: sidebar.footer
    default property alias pageItems: stack.data
    width: 1120
    height: 740
    minimumWidth: 860
    minimumHeight: 560
    visible: true
    title: appName
    color: Theme.bg
    font.pixelSize: Theme.fBody
    palette.highlight: Theme.selection
    palette.highlightedText: Theme.text

    signal pageShown(int index)

    onCurrentPageChanged: {
        if (!Theme.reduceMotion) fade.restart()
        pageShown(currentPage)
    }

    Shortcut { sequences: [StandardKey.Quit]; onActivated: Qt.quit() }
    Shortcut { sequence: "Ctrl+PgDown"; onActivated: win.currentPage = Math.min(win.pages.length - 1, win.currentPage + 1) }
    Shortcut { sequence: "Ctrl+PgUp"; onActivated: win.currentPage = Math.max(0, win.currentPage - 1) }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        SfSidebar {
            id: sidebar
            Layout.fillHeight: true
            Layout.preferredWidth: 248
            model: win.pages
            currentIndex: win.currentPage
            appName: win.appName
            appSubtitle: win.appSubtitle
            appGlyph: win.appGlyph
            onActivated: function (i) { win.currentPage = i }
        }
        StackLayout {
            id: stack
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: win.currentPage
            NumberAnimation on opacity { id: fade; from: 0.0; to: 1.0; duration: Theme.durNormal; running: false }
        }
    }

    SfCommandPreview { queue: win.queue }
    SfToast { id: toast }
}
