import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_studio
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "◆"
    queue: actions
    pages: [
        { label: Tr.studio_nav_project, glyph: "◆" },
        { label: Tr.studio_nav_new, glyph: "+" },
        { label: Tr.studio_nav_build, glyph: "▶", header: Tr.studio_nav_header_work },
        { label: Tr.studio_nav_git, glyph: "⑂" },
        { label: Tr.studio_nav_learn, glyph: "?" }
    ]
    readonly property bool hasProject: studio.path !== ""
    readonly property var sum: studio.summary
    readonly property var git: studio.git

    Connections {
        target: studio
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }
    FolderDialog { id: openDlg; onAccepted: { studio.open(selectedFolder.toString()); win.currentPage = 0 } }

    component NoProject: SfCard {
        visible: !win.hasProject
        SfEmptyState { glyph: "◆"; title: Tr.studio_none_title; text: Tr.studio_none_text }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            SfButton { variant: "primary"; text: Tr.studio_open; onClicked: openDlg.open() }
            SfButton { text: Tr.studio_nav_new; onClicked: win.currentPage = 1 }
        }
    }
    component Mono: SfLabel {
        font.family: Theme.mono
        font.pixelSize: Theme.fSmall
        wrapMode: Text.WrapAnywhere
        textFormat: Text.PlainText
    }

    // 0 — Projet -----------------------------------------------------------------------------------
    SfPage {
        title: win.hasProject ? studio.name : Tr.studio_nav_project
        subtitle: win.hasProject ? studio.path : Tr.studio_project_sub
        headerExtra: SfButton { compact: true; text: Tr.studio_open; onClicked: openDlg.open() }
        NoProject {}
        SfCard {
            visible: win.hasProject
            title: Tr.studio_overview
            glyph: "◆"
            Flow {
                Layout.fillWidth: true
                spacing: 6
                Repeater {
                    model: studio.kinds
                    SfBadge { required property var modelData; tone: "accent"; text: modelData }
                }
                SfBadge { visible: studio.kinds.length === 0; text: Tr.studio_kind_unknown }
                SfBadge { visible: win.git.repo === true; tone: "info"; glyph: "⑂"; text: win.git.branch || "git" }
            }
            SfInfoRow { label: Tr.studio_files; value: win.sum.files !== undefined ? Tr.studio_files_value.arg(win.sum.files).arg(win.sum.sizeText) : Tr.common_loading }
            SfInfoRow { label: Tr.studio_languages; value: (win.sum.languages || []).slice(0, 4).map(function (l) { return l.name + " " + l.percent + " %" }).join(" · ") }
        }
        SfCard {
            visible: win.hasProject
            title: Tr.studio_open_with
            subtitle: Tr.studio_open_with_sub
            glyph: "↗"
            Flow {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: studio.editors
                    SfButton { required property var modelData; text: modelData.name; onClicked: studio.openEditor(modelData.id) }
                }
                SfButton { text: Tr.studio_terminal; enabled: studio.konsoleAvailable; onClicked: studio.openTerminal() }
                SfButton { text: Tr.studio_files_app; enabled: studio.dolphinAvailable; onClicked: studio.openFiles() }
            }
            SfLabel {
                visible: studio.editors.length === 0 || !studio.konsoleAvailable
                text: Tr.studio_missing_apps
                variant: "caption"
                Layout.fillWidth: true
            }
        }
        SfCard {
            visible: studio.recent.length > 0
            title: Tr.studio_recent
            glyph: "↺"
            Repeater {
                model: studio.recent
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        SfLabel { text: modelData.name; font.weight: Font.Medium }
                        Mono { text: modelData.path; variant: "caption"; Layout.fillWidth: true }
                    }
                    SfBadge { visible: !modelData.exists; tone: "warning"; text: Tr.studio_missing }
                    SfButton { compact: true; text: Tr.common_open; enabled: modelData.exists && modelData.path !== studio.path; onClicked: studio.open(modelData.path) }
                    SfButton { compact: true; variant: "ghost"; text: Tr.studio_forget; onClicked: studio.forget(modelData.path) }
                }
            }
        }
    }

    // 1 — Nouveau projet ---------------------------------------------------------------------------
    SfPage {
        title: Tr.studio_new_title
        subtitle: Tr.studio_new_sub
        SfCard {
            id: newCard
            property string parentDir: studio.defaultParent
            readonly property var prev: studio.preview(tpl.value, parentDir, newName.text)
            SfSegmented { id: tpl; accessibleName: Tr.studio_template; value: "python"; model: studio.templates }
            SfLabel { text: Tr["studio_tpl_" + tpl.value + "_desc"]; variant: "muted"; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.studio_name; Layout.preferredWidth: 110 }
                SfTextField { id: newName; Layout.fillWidth: true; monospace: true; placeholderText: Tr.studio_name_placeholder }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.studio_parent; Layout.preferredWidth: 110 }
                Mono { text: newCard.parentDir; Layout.fillWidth: true }
                SfButton { compact: true; text: Tr.studio_choose; onClicked: parentDlg.open() }
            }
            SfLabel { text: Tr.studio_commands; variant: "caption"; font.weight: Font.DemiBold }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: cmdText.implicitHeight + 20
                radius: Theme.radiusMd
                color: Theme.surfaceAlt
                Mono { id: cmdText; x: 12; y: 10; width: parent.width - 24; text: newCard.prev.text }
            }
            SfLabel { visible: newName.text !== "" && newCard.prev.error !== ""; text: newCard.prev.error; color: Theme.danger; Layout.fillWidth: true }
            SfLabel { visible: tpl.value === "web"; text: Tr.studio_web_network; variant: "caption"; color: Theme.warning; Layout.fillWidth: true }
            SfButton {
                variant: "primary"
                text: Tr.studio_create
                enabled: newName.text !== "" && newCard.prev.error === ""
                onClicked: studio.create(tpl.value, newCard.parentDir, newName.text)
            }
            FolderDialog { id: parentDlg; onAccepted: newCard.parentDir = studio.localPath(selectedFolder.toString()) }
        }
    }

    // 2 — Compiler et tester -----------------------------------------------------------------------
    SfPage {
        title: Tr.studio_build_title
        subtitle: Tr.studio_build_sub
        NoProject {}
        SfCard {
            visible: win.hasProject && studio.commands.length === 0
            SfEmptyState { glyph: "▶"; title: Tr.studio_no_commands; text: Tr.studio_no_commands_text }
        }
        Repeater {
            model: win.hasProject ? studio.commands : []
            SfCard {
                required property var modelData
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        RowLayout {
                            spacing: 8
                            SfLabel { text: modelData.label; font.weight: Font.DemiBold }
                            SfBadge { text: modelData.kind }
                            SfBadge { visible: !modelData.available; tone: "danger"; text: Tr.studio_tool_missing.arg(modelData.argv[0]) }
                        }
                        Mono { text: modelData.text; variant: "muted"; Layout.fillWidth: true }
                    }
                    SfButton { variant: "primary"; compact: true; text: Tr.studio_run; enabled: modelData.available; onClicked: studio.run(modelData.id) }
                }
            }
        }
    }

    // 3 — Git ----------------------------------------------------------------------------------------
    SfPage {
        title: Tr.studio_nav_git
        subtitle: Tr.studio_git_sub
        headerExtra: SfButton { visible: win.hasProject; compact: true; text: Tr.common_refresh; onClicked: studio.refreshGit() }
        NoProject {}
        SfBanner { visible: !studio.gitAvailable; tone: "warning"; text: Tr.studio_git_missing }
        SfCard {
            visible: win.hasProject && studio.gitAvailable && win.git.repo !== true
            SfEmptyState { glyph: "⑂"; title: Tr.studio_not_repo; text: Tr.studio_not_repo_text }
            SfButton { Layout.alignment: Qt.AlignHCenter; text: Tr.studio_git_init; onClicked: studio.gitInit() }
        }
        SfCard {
            visible: win.git.repo === true
            title: Tr.studio_changes.arg(win.git.files ? win.git.files.length : 0)
            subtitle: Tr.studio_branch.arg(win.git.branch || "?") + (win.git.ahead ? " · ↑" + win.git.ahead : "") + (win.git.behind ? " · ↓" + win.git.behind : "")
            glyph: "±"
            SfLabel { visible: win.git.files && win.git.files.length === 0; text: Tr.studio_clean; variant: "muted" }
            Repeater {
                model: (win.git.files || []).slice(0, 200)
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 10
                    SfBadge {
                        Layout.preferredWidth: 36
                        text: modelData.code.trim() || "·"
                        tone: modelData.code === "??" ? "neutral" : modelData.code.indexOf("D") >= 0 ? "danger" : modelData.code.indexOf("A") >= 0 ? "success" : "warning"
                    }
                    Mono { text: modelData.path; Layout.fillWidth: true }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 6
                SfTextField { id: msg; Layout.fillWidth: true; placeholderText: Tr.studio_commit_placeholder }
                SfButton {
                    variant: "primary"
                    text: Tr.studio_commit
                    enabled: msg.text.trim() !== "" && win.git.files && win.git.files.length > 0
                    onClicked: { studio.commit(msg.text); msg.text = "" }
                }
            }
        }
        SfCard {
            visible: win.git.repo === true
            title: Tr.studio_log
            glyph: "≡"
            SfLabel { visible: win.git.log && win.git.log.length === 0; text: Tr.studio_no_commits; variant: "muted" }
            Repeater {
                model: win.git.log || []
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    Mono { text: modelData.hash; color: Theme.accentText }
                    SfLabel { text: modelData.subject; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                }
            }
        }
    }

    // 4 — Comprendre ce projet ---------------------------------------------------------------------
    SfPage {
        title: Tr.studio_learn_title
        subtitle: Tr.studio_learn_sub
        headerExtra: SfButton { visible: win.hasProject; compact: true; text: Tr.studio_rescan; enabled: !studio.scanning; onClicked: studio.rescan() }
        NoProject {}
        SfProgress { visible: studio.scanning; indeterminate: true; Layout.fillWidth: true }
        SfCard {
            visible: win.hasProject && win.sum.files !== undefined
            title: Tr.studio_languages
            subtitle: Tr.studio_files_value.arg(win.sum.files || 0).arg(win.sum.sizeText || "") + (win.sum.truncated ? " · " + Tr.studio_truncated : "")
            glyph: "▤"
            SfLabel { visible: (win.sum.languages || []).length === 0; text: Tr.studio_no_lang; variant: "muted" }
            Repeater {
                model: (win.sum.languages || []).slice(0, 8)
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    SfLabel { text: modelData.name; Layout.preferredWidth: 120 }
                    SfProgress { Layout.fillWidth: true; value: modelData.percent / 100 }
                    SfLabel { text: Tr.studio_lang_files.arg(modelData.files).arg(modelData.percent); variant: "caption"; Layout.preferredWidth: 130; horizontalAlignment: Text.AlignRight }
                }
            }
        }
        RowLayout {
            visible: win.hasProject && win.sum.files !== undefined
            Layout.fillWidth: true
            spacing: Theme.sp(4)
            SfCard {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: 1
                title: Tr.studio_tree
                glyph: "▸"
                Mono { text: (win.sum.top || []).map(function (e) { return (e.dir ? "▸ " : "  ") + e.name }).join("\n"); Layout.fillWidth: true }
            }
            SfCard {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: 2
                title: win.sum.readmeName || "README"
                glyph: "¶"
                SfLabel { text: win.sum.readme ? win.sum.readme.substring(0, 2500) : Tr.studio_no_readme; variant: win.sum.readme ? "body" : "muted"; textFormat: (win.sum.readmeName || "").toLowerCase().endsWith(".md") ? Text.MarkdownText : Text.PlainText; Layout.fillWidth: true }
            }
        }
        SfCard {
            visible: win.hasProject && win.sum.files !== undefined
            title: Tr.studio_ai_title
            subtitle: Tr.studio_ai_sub
            glyph: "✦"
            headerExtra: SfBadge { provenance: "local"; text: Tr.badge_local }
            SfButton {
                variant: "primary"
                text: studio.aiBusy ? Tr.preview_stop : Tr.studio_ai_button
                onClicked: studio.aiBusy ? studio.stopAi() : studio.explain()
            }
            SfLabel { visible: studio.aiText !== ""; text: studio.aiText; textFormat: Text.PlainText; Layout.fillWidth: true }
        }
    }
}
