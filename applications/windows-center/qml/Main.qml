import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.wine_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⊞"
    queue: actions
    pages: [
        { label: Tr.wine_nav_prefixes, glyph: "⊞", icon: "wine" },
        { label: Tr.wine_nav_new, glyph: "+", icon: "list-add" }
    ]
    property string target: ""

    function report(err) { if (err !== "") win.toast.show(err, "danger") }

    component WineMissing: SfBanner { visible: !wine.wine; tone: "warning"; text: Tr.wine_no_wine }

    // 0 — Préfixes --------------------------------------------------------------------------------
    SfPage {
        title: Tr.wine_prefixes_title
        subtitle: Tr.wine_prefixes_sub
        headerExtra: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; onClicked: wine.refresh() }
        SfBanner { tone: "info"; text: Tr.wine_no_promise }
        WineMissing {}
        SfCard {
            visible: wine.prefixes.length === 0
            SfEmptyState { glyph: "⊞"; title: Tr.wine_no_prefix; text: Tr.wine_no_prefix_text }
            SfButton { Layout.alignment: Qt.AlignHCenter; variant: "primary"; text: Tr.wine_nav_new; onClicked: win.currentPage = 1 }
        }
        Repeater {
            model: wine.prefixes
            SfCard {
                id: pc
                required property var modelData
                title: modelData.name
                subtitle: modelData.path
                glyph: "⊞"
                headerExtra: SfBadge {
                    text: pc.modelData.initialized ? (pc.modelData.arch || Tr.common_unknown) : Tr.wine_not_initialized
                    tone: pc.modelData.initialized ? "neutral" : "warning"
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    SfButton {
                        variant: "primary"
                        text: Tr.wine_run
                        enabled: wine.wine
                        onClicked: { win.target = pc.modelData.path; exeDialog.open() }
                    }
                    SfButton { text: Tr.wine_winecfg; enabled: wine.wine; onClicked: if (!wine.winecfg(pc.modelData.path)) win.toast.show(Tr.wine_launch_failed, "danger") }
                    SfButton {
                        variant: "ghost"
                        text: Tr.wine_trash
                        onClicked: confirm.ask(Tr.wine_trash_title.arg(pc.modelData.name), Tr.wine_trash_text.arg(pc.modelData.path), function () {
                            var ok = wine.trash(pc.modelData.path)
                            win.toast.show(ok ? Tr.wine_trashed : Tr.wine_trash_failed, ok ? "success" : "danger")
                        })
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    SfTextField { id: verbs; Layout.fillWidth: true; monospace: true; placeholderText: Tr.wine_verbs_placeholder; enabled: wine.winetricks }
                    SfButton {
                        text: wine.winetricks ? Tr.wine_verbs_install : "winetricks — " + Tr.common_unavailable_here
                        enabled: wine.winetricks && verbs.text.trim() !== ""
                        onClicked: win.report(wine.installVerbs(pc.modelData.path, verbs.text))
                    }
                }
            }
        }
        SfCard {
            title: "Bottles"
            subtitle: Tr.wine_bottles_sub
            glyph: "◫"
            headerExtra: SfButton {
                text: wine.bottles ? Tr.common_open : "Bottles — " + Tr.common_unavailable_here
                enabled: wine.bottles
                onClicked: if (!wine.openBottles()) win.toast.show(Tr.wine_launch_failed, "danger")
            }
        }
    }

    // 1 — Nouveau préfixe -------------------------------------------------------------------------
    SfPage {
        title: Tr.wine_nav_new
        subtitle: Tr.wine_new_sub
        WineMissing {}
        SfCard {
            title: Tr.wine_new_name
            glyph: "+"
            RowLayout {
                Layout.fillWidth: true
                SfTextField { id: newName; Layout.fillWidth: true; placeholderText: Tr.wine_name_placeholder; monospace: true }
                SfButton {
                    variant: "primary"
                    text: Tr.wine_create
                    enabled: wine.wine && newName.text.trim() !== ""
                    onClicked: { var e = wine.create(newName.text); win.report(e); if (e === "") newName.text = "" }
                }
            }
            SfInfoRow { label: Tr.wine_location; value: wine.root + "/" + (newName.text.trim() || "…"); monospace: true }
            SfLabel { text: Tr.wine_new_hint; variant: "caption"; Layout.fillWidth: true }
        }
    }

    SfConfirm { id: confirm; confirmText: Tr.wine_trash_confirm }
    FileDialog {
        id: exeDialog
        nameFilters: [Tr.wine_exe_filter]
        onAccepted: {
            var cmd = wine.run(win.target, selectedFile.toString())
            win.toast.show(cmd !== "" ? Tr.wine_started.arg(cmd) : Tr.wine_launch_failed, cmd !== "" ? "success" : "danger")
        }
    }
}
