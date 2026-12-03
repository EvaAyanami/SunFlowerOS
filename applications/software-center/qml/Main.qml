import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_software
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "▤"
    queue: actions
    pages: [
        { label: Tr.software_nav_search, glyph: "⌕", icon: "system-search" },
        { label: Tr.software_nav_modules, glyph: "▤", icon: "package-x-generic" },
        { label: Tr.software_nav_sources, glyph: "⛨", icon: "security-high" }
    ]

    property string filter: "all"
    property var selected: null
    readonly property var shown: software.results.filter(function (r) {
        return filter === "all" || (filter === "repo" ? r.kind === "pacman" : r.kind === "flatpak")
    })

    // 0 — Recherche -------------------------------------------------------------------------------
    Item {
        ColumnLayout {
            anchors.fill: parent
            anchors.leftMargin: Theme.pagePad
            anchors.rightMargin: Theme.pagePad
            anchors.topMargin: Theme.sp(6)
            spacing: Theme.sp(4)

            ColumnLayout {
                spacing: 4
                SfLabel { text: Tr.software_title; variant: "headline" }
                SfLabel { text: Tr.software_sub; variant: "muted"; font.pixelSize: Theme.fBodyLarge; Layout.fillWidth: true }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfTextField {
                    id: query
                    Layout.fillWidth: true
                    placeholderText: Tr.software_placeholder
                    focus: true
                    onAccepted: if (text.trim().length >= 2) { win.selected = null; software.search(text) }
                }
                SfButton {
                    variant: "primary"
                    text: Tr.common_search
                    enabled: query.text.trim().length >= 2 && !software.busy
                    onClicked: { win.selected = null; software.search(query.text) }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                SfSegmented {
                    accessibleName: Tr.software_filter
                    value: win.filter
                    model: [{ value: "all", label: Tr.software_filter_all }, { value: "repo", label: Tr.software_filter_repo },
                            { value: "flatpak", label: "Flathub" }]
                    onSelected: function (v) { win.filter = v }
                }
                Item { Layout.fillWidth: true }
                SfBadge { text: software.pacmanAvailable ? "pacman ✓" : Tr.software_pacman_absent; tone: software.pacmanAvailable ? "success" : "warning" }
                SfBadge { text: software.flatpakAvailable ? "flatpak ✓" : Tr.software_flatpak_absent; tone: software.flatpakAvailable ? "success" : "warning" }
            }
            SfBanner {
                visible: !software.pacmanAvailable && !software.flatpakAvailable
                tone: "warning"
                text: Tr.software_none_available
            }
            Repeater {
                model: software.errors
                SfBanner { required property var modelData; tone: "danger"; text: modelData }
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: Theme.sp(4)

                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    SfProgress { visible: software.busy; indeterminate: true; width: parent.width; anchors.top: parent.top }
                    SfEmptyState {
                        anchors.centerIn: parent
                        width: parent.width
                        visible: !software.busy && win.shown.length === 0
                        glyph: "⌕"
                        title: software.term === "" ? Tr.software_empty_title : Tr.software_no_result.arg(software.term)
                        text: software.term === "" ? Tr.software_empty_text : ""
                    }
                    ListView {
                        id: list
                        anchors.fill: parent
                        anchors.topMargin: 10
                        clip: true
                        spacing: 8
                        model: win.shown
                        activeFocusOnTab: true
                        keyNavigationEnabled: true
                        Accessible.role: Accessible.List
                        Accessible.name: Tr.software_results
                        footer: SfLabel { visible: software.truncated; text: Tr.software_truncated; variant: "caption"; topPadding: 8 }
                        delegate: AbstractButton {
                            id: row
                            required property var modelData
                            required property int index
                            width: ListView.view.width
                            implicitHeight: 72
                            hoverEnabled: true
                            readonly property bool isSel: win.selected && win.selected.name === modelData.name && win.selected.source === modelData.source
                            Accessible.name: modelData.name + ", " + modelData.sourceLabel
                            Accessible.description: modelData.description
                            onClicked: {
                                list.currentIndex = index
                                win.selected = modelData
                                software.loadDetails(modelData.kind === "flatpak" ? modelData.appId : modelData.name, modelData.kind, modelData.source)
                            }
                            background: Rectangle {
                                radius: Theme.radiusLg
                                color: row.isSel ? Theme.accentSoft : (row.hovered ? Theme.hover : Theme.surface)
                                border.width: row.visualFocus || (list.activeFocus && list.currentIndex === row.index) ? 2 : Theme.borderWidth
                                border.color: row.visualFocus || (list.activeFocus && list.currentIndex === row.index) ? Theme.focus : Theme.border
                            }
                            contentItem: RowLayout {
                                spacing: 12
                                Rectangle {
                                    Layout.leftMargin: 12
                                    width: 42; height: 42; radius: 11
                                    color: Qt.hsla((row.modelData.name.charCodeAt(0) * 37 % 360) / 360, 0.45, Theme.dark ? 0.35 : 0.80, 1)
                                    Text { anchors.centerIn: parent; text: row.modelData.name.charAt(0).toUpperCase(); font.pixelSize: 18; font.bold: true; color: Theme.text }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    spacing: 3
                                    RowLayout {
                                        spacing: 8
                                        SfLabel { text: row.modelData.name; font.weight: Font.DemiBold; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.maximumWidth: 220 }
                                        SfLabel { text: row.modelData.version; variant: "caption"; font.family: Theme.mono }
                                        SfBadge { visible: row.modelData.installed; text: Tr.modules_installed; tone: "success" }
                                    }
                                    SfLabel { text: row.modelData.description; variant: "muted"; elide: Text.ElideRight; maximumLineCount: 1; Layout.fillWidth: true; wrapMode: Text.NoWrap }
                                }
                                SfBadge { provenance: row.modelData.provenance; text: row.modelData.sourceLabel; Layout.rightMargin: 12; Layout.maximumWidth: 260 }
                            }
                        }
                    }
                }

                // Panneau de détails
                Item {
                    visible: win.selected !== null
                    Layout.preferredWidth: 340
                    Layout.fillHeight: true
                    Layout.topMargin: 10
                    Layout.bottomMargin: Theme.sp(6)
                    SfShadow { anchors.fill: panel; radius: Theme.radiusLg }
                    Rectangle {
                        id: panel
                        anchors.fill: parent
                        radius: Theme.radiusLg
                        color: Theme.surface
                        border.width: Theme.borderWidth
                        border.color: Theme.border
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: Theme.pad
                            spacing: 10
                            SfLabel { text: win.selected ? win.selected.name : ""; variant: "title"; Layout.fillWidth: true }
                            SfBadge { visible: win.selected !== null; provenance: win.selected ? win.selected.provenance : ""; text: win.selected ? win.selected.sourceLabel : "" }
                            SfLabel { text: win.selected ? win.selected.description : ""; variant: "muted"; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                SfButton {
                                    visible: win.selected && !win.selected.installed
                                    variant: "primary"
                                    glyph: win.selected && win.selected.kind === "pacman" ? "🔒" : ""
                                    text: Tr.common_install
                                    onClicked: software.install(win.selected.kind === "flatpak" ? win.selected.appId : win.selected.name, win.selected.kind, win.selected.source)
                                }
                                SfButton {
                                    visible: win.selected && (win.selected.installed || win.selected.kind === "flatpak")
                                    variant: "secondary"
                                    text: Tr.common_remove
                                    onClicked: software.remove(win.selected.kind === "flatpak" ? win.selected.appId : win.selected.name, win.selected.kind)
                                }
                            }
                            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.border }
                            SfLabel { text: Tr.software_details; variant: "caption"; font.weight: Font.DemiBold }
                            SfProgress { visible: software.detailsBusy; indeterminate: true; Layout.fillWidth: true }
                            SfLabel { visible: software.detailsData.error !== ""; text: software.detailsData.error; color: Theme.warning; Layout.fillWidth: true }
                            ListView {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                model: software.detailsData.fields
                                spacing: 6
                                delegate: ColumnLayout {
                                    required property var modelData
                                    width: ListView.view.width
                                    spacing: 0
                                    SfLabel { text: modelData.key; variant: "caption" }
                                    SfLabel { text: modelData.value; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // 1 — Modules -----------------------------------------------------------------------------------
    SfPage {
        title: Tr.software_nav_modules
        subtitle: Tr.software_modules_sub
        SfModulesPanel { bridge: modulesBridge }
    }

    // 2 — Provenance --------------------------------------------------------------------------------
    SfPage {
        title: Tr.software_nav_sources
        subtitle: Tr.software_sources_sub
        SfCard {
            Repeater {
                model: software.sourceLabels
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    SfLabel { text: modelData.key; font.family: Theme.mono; Layout.preferredWidth: 160 }
                    SfBadge { provenance: modelData.provenance; text: modelData.label }
                    Item { Layout.fillWidth: true }
                }
            }
        }
        SfBanner { tone: "danger"; text: Tr.software_aur_explain }
        SfBanner { tone: "info"; text: Tr.software_flatpak_explain }
    }
}
