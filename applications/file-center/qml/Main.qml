import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_files
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "▤"
    queue: actions
    pages: [
        { label: Tr.files_nav_quick, glyph: "★", icon: "folder-favorites" },
        { label: Tr.files_nav_preview, glyph: "◉", icon: "document-preview" },
        { label: Tr.files_nav_disks, glyph: "◔", icon: "drive-harddisk" }
    ]
    readonly property var cur: files.current
    readonly property var placeGlyphs: ({ home: "⌂", desktop: "▭", documents: "≡", downloads: "⇣", pictures: "▨", music: "♪", videos: "▶", folder: "▸" })

    Connections {
        target: files
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }
    onPageShown: function (i) { if (i !== 1) files.refresh() }
    FileDialog { id: fileDlg; onAccepted: files.preview(selectedFile.toString()) }
    FolderDialog { id: favDlg; onAccepted: files.addFavorite(selectedFolder.toString()) }

    // 0 — Accès rapide -----------------------------------------------------------------------------
    SfPage {
        title: Tr.files_quick_title
        subtitle: Tr.files_quick_sub
        headerExtra: SfButton { compact: true; text: Tr.files_add_fav; onClicked: favDlg.open() }
        SfBanner { visible: !files.dolphinAvailable; tone: "info"; text: Tr.files_no_dolphin }
        GridLayout {
            Layout.fillWidth: true
            columns: 3
            columnSpacing: Theme.sp(3)
            rowSpacing: Theme.sp(3)
            Repeater {
                model: files.places
                ItemDelegate {
                    id: tile
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: 64
                    hoverEnabled: true
                    Accessible.name: Tr.files_open_in_dolphin_a11y.arg(modelData.name)
                    onClicked: files.openInDolphin(modelData.path)
                    background: Rectangle {
                        radius: Theme.radiusLg
                        color: tile.down ? Theme.pressed : tile.hovered ? Theme.hover : Theme.surface
                        border.width: tile.visualFocus ? 2 : Theme.borderWidth
                        border.color: tile.visualFocus ? Theme.focus : Theme.border
                    }
                    contentItem: RowLayout {
                        spacing: 10
                        Rectangle {
                            width: 34; height: 34; radius: 9
                            color: Theme.accentSoft
                            Text { anchors.centerIn: parent; text: win.placeGlyphs[tile.modelData.key] || "▸"; color: Theme.accentText; font.pixelSize: 16 }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            SfLabel { text: tile.modelData.name; font.weight: Font.Medium; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                            SfLabel { text: tile.modelData.path; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideLeft; wrapMode: Text.NoWrap }
                        }
                        Text {
                            visible: tile.modelData.custom
                            text: "✕"
                            color: Theme.textMuted
                            font.pixelSize: 12
                            MouseArea { anchors.fill: parent; anchors.margins: -6; onClicked: files.removeFavorite(tile.modelData.path) }
                            Accessible.role: Accessible.Button
                            Accessible.name: Tr.files_remove_fav
                        }
                    }
                }
            }
        }
        SfCard {
            title: Tr.files_recent
            subtitle: Tr.files_recent_sub
            glyph: "↺"
            padding: 12
            spacing: 0
            SfEmptyState { visible: files.recent.length === 0; glyph: "↺"; title: Tr.files_no_recent; text: Tr.files_no_recent_text }
            Repeater {
                model: files.recent
                ItemDelegate {
                    id: rrow
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: 48
                    hoverEnabled: true
                    Accessible.name: modelData.name
                    onClicked: { files.preview(modelData.path); win.currentPage = 1 }
                    background: Rectangle { radius: Theme.radiusMd; color: rrow.down ? Theme.pressed : rrow.hovered || rrow.visualFocus ? Theme.hover : "transparent" }
                    contentItem: RowLayout {
                        spacing: 10
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            SfLabel { text: rrow.modelData.name; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                            SfLabel { text: rrow.modelData.folder; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideLeft; wrapMode: Text.NoWrap }
                        }
                        SfLabel { text: rrow.modelData.whenText; variant: "caption" }
                        SfButton { compact: true; variant: "ghost"; text: Tr.files_show; onClicked: files.openInDolphin(rrow.modelData.path) }
                    }
                }
            }
        }
    }

    // 1 — Aperçu -------------------------------------------------------------------------------------
    SfPage {
        title: win.cur.name || Tr.files_preview_title
        subtitle: win.cur.name ? win.cur.mimeText + (win.cur.size ? " · " + win.cur.size : "") : Tr.files_preview_sub
        maxWidth: 1000
        headerExtra: SfButton { compact: true; text: Tr.files_choose; onClicked: fileDlg.open() }
        SfCard {
            visible: win.cur.kind === undefined
            SfEmptyState { glyph: "◉"; title: Tr.files_preview_empty; text: Tr.files_preview_empty_text }
            SfButton { Layout.alignment: Qt.AlignHCenter; variant: "primary"; text: Tr.files_choose; onClicked: fileDlg.open() }
        }
        SfCard {
            visible: win.cur.kind !== undefined
            padding: 12
            // Image
            Rectangle {
                visible: win.cur.kind === "image" || (win.cur.kind === "pdf" && win.cur.image !== "")
                Layout.fillWidth: true
                Layout.preferredHeight: 440
                radius: Theme.radiusMd
                color: Theme.surfaceAlt
                Image {
                    anchors.fill: parent
                    anchors.margins: 12
                    source: win.cur.kind === "image" ? win.cur.url : win.cur.kind === "pdf" ? win.cur.image : ""
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    cache: false
                    sourceSize.width: 1600
                    Accessible.name: win.cur.name || ""
                }
            }
            RowLayout {
                visible: win.cur.kind === "pdf" && win.cur.pages > 0
                Layout.alignment: Qt.AlignHCenter
                SfButton { compact: true; text: "‹"; enabled: win.cur.page > 0; onClicked: files.pdfPage(win.cur.page - 1); Accessible.name: Tr.files_prev_page }
                SfLabel { text: Tr.files_page.arg((win.cur.page || 0) + 1).arg(win.cur.pages || 0); variant: "muted" }
                SfButton { compact: true; text: "›"; enabled: win.cur.page < win.cur.pages - 1; onClicked: files.pdfPage(win.cur.page + 1); Accessible.name: Tr.files_next_page }
            }
            // Texte
            SfTextArea {
                visible: win.cur.kind === "text"
                Layout.fillWidth: true
                Layout.preferredHeight: 440
                readOnly: true
                monospace: true
                text: win.cur.text || ""
                accessibleName: win.cur.name || ""
            }
            SfLabel { visible: win.cur.truncated === true; text: Tr.files_truncated; variant: "caption" }
            // Autres
            SfEmptyState {
                visible: win.cur.kind === "other" || win.cur.kind === "dir" || (win.cur.kind === "pdf" && win.cur.error !== "")
                glyph: win.cur.kind === "dir" ? "▸" : "◇"
                title: win.cur.kind === "dir" ? Tr.files_dir_entries.arg(win.cur.entries) : win.cur.error || Tr.files_no_preview
                text: win.cur.kind === "dir" ? "" : Tr.files_no_preview_text
            }
            SfInfoRow { label: Tr.files_kind; value: win.cur.mimeText || "" }
            SfInfoRow { label: Tr.files_location; value: win.cur.folder || ""; monospace: true }
            SfInfoRow { label: Tr.files_modified; value: win.cur.modified || "" }
            RowLayout {
                spacing: 8
                SfButton { variant: "primary"; text: Tr.files_open_default; onClicked: files.openDefault(win.cur.path) }
                SfButton { text: Tr.files_show_in_dolphin; onClicked: files.openInDolphin(win.cur.path) }
            }
        }
    }

    // 2 — Disques ------------------------------------------------------------------------------------
    SfPage {
        title: Tr.files_disks_title
        subtitle: Tr.files_disks_sub
        headerExtra: SfButton { compact: true; text: Tr.common_refresh; onClicked: files.refresh() }
        SfCard {
            visible: files.volumes.length === 0
            SfEmptyState { glyph: "◔"; title: Tr.files_no_volumes }
        }
        Repeater {
            model: files.volumes
            SfCard {
                required property var modelData
                title: modelData.name
                subtitle: modelData.root + " · " + modelData.fs + (modelData.readOnly ? " · " + Tr.files_readonly : "")
                glyph: "◔"
                headerExtra: SfButton { compact: true; variant: "ghost"; text: Tr.files_show; onClicked: files.openInDolphin(modelData.root) }
                SfProgress { Layout.fillWidth: true; value: modelData.used }
                RowLayout {
                    Layout.fillWidth: true
                    SfLabel { text: Tr.files_used.arg(Math.round(modelData.used * 100)); variant: "caption"; color: modelData.used > 0.9 ? Theme.danger : Theme.textMuted }
                    Item { Layout.fillWidth: true }
                    SfLabel { text: Tr.files_free.arg(modelData.free).arg(modelData.total); variant: "caption" }
                }
            }
        }
    }
}
