import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_debug
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⚕"
    queue: actions
    pages: [
        { label: Tr.debug_nav_analysis, glyph: "⚕", icon: "tools-report-bug" },
        { label: Tr.debug_nav_data, glyph: "☰", icon: "view-list-text" },
        { label: Tr.debug_nav_export, glyph: "⇪", icon: "document-export" }
    ]
    readonly property bool hasData: debug.sections.length > 0

    component RunCard: SfCard {
        glyph: "⚕"
        title: debug.running ? Tr.debug_running : (win.hasData ? Tr.debug_ran_at.arg(debug.ranAt) : Tr.debug_ready)
        subtitle: debug.running ? Tr.debug_step.arg(debug.current) : Tr.debug_intro
        headerExtra: SfButton {
            variant: "primary"
            text: win.hasData ? Tr.debug_rerun : Tr.debug_run
            enabled: !debug.running
            onClicked: debug.run()
        }
        SfProgress { visible: debug.running; Layout.fillWidth: true; value: debug.progress }
        SfLabel {
            visible: win.hasData && !debug.running
            variant: "caption"
            text: Tr.debug_coverage.arg(debug.availableCount).arg(debug.sections.length)
        }
        SfLabel { visible: debug.error !== ""; text: debug.error; color: Theme.danger; Layout.fillWidth: true }
    }

    // 0 — Analyse ---------------------------------------------------------------------------------
    SfPage {
        title: Tr.debug_title
        subtitle: Tr.debug_sub
        RunCard {}
        SfLabel { visible: win.hasData; text: Tr.debug_findings; variant: "title" }
        SfCard {
            visible: win.hasData && debug.findings.length === 0
            SfEmptyState { glyph: "✓"; tone: "success"; title: Tr.debug_no_findings; text: Tr.debug_no_findings_text }
        }
        Repeater {
            model: debug.findings
            SfCard {
                required property var modelData
                glyph: "!"
                title: modelData.title
                SfInfoRow { label: Tr.debug_probable_cause; value: modelData.probable_cause }
                SfInfoRow { label: Tr.debug_suggestion; value: modelData.suggestion }
                SfInfoRow { label: Tr.debug_evidence; value: modelData.evidence; monospace: true }
            }
        }
        SfBanner { visible: win.hasData; tone: "info"; text: Tr.debug_probable_note }
    }

    // 1 — Données collectées -----------------------------------------------------------------------
    SfPage {
        title: Tr.debug_nav_data
        subtitle: Tr.debug_data_sub
        SfCard {
            visible: !win.hasData
            SfEmptyState { glyph: "☰"; title: Tr.debug_no_data; text: Tr.debug_no_data_text }
            SfButton { Layout.alignment: Qt.AlignHCenter; variant: "primary"; text: Tr.debug_run; enabled: !debug.running; onClicked: debug.run() }
        }
        Repeater {
            model: debug.sections
            SfCard {
                id: sec
                required property var modelData
                property bool open: false
                title: modelData.title
                subtitle: "$ " + modelData.command
                headerExtra: [
                    SfBadge { text: sec.modelData.available ? Tr.debug_collected : Tr.common_unavailable; tone: sec.modelData.available ? "success" : "neutral" },
                    SfButton { compact: true; variant: "ghost"; text: sec.open ? Tr.debug_hide : Tr.debug_show; onClicked: sec.open = !sec.open }
                ]
                SfTextArea {
                    visible: sec.open
                    Layout.fillWidth: true
                    Layout.preferredHeight: Math.min(320, textArea.contentHeight + 24)
                    monospace: true
                    readOnly: true
                    text: sec.modelData.output
                    accessibleName: sec.modelData.title
                }
            }
        }
    }

    // 2 — Exporter --------------------------------------------------------------------------------
    SfPage {
        title: Tr.debug_nav_export
        subtitle: Tr.debug_export_sub
        SfBanner { tone: "info"; text: Tr.debug_privacy_note }
        SfCard {
            visible: !win.hasData
            SfEmptyState { glyph: "⇪"; title: Tr.debug_no_data; text: Tr.debug_no_data_text }
        }
        SfCard {
            visible: win.hasData
            title: Tr.debug_report
            glyph: "⇪"
            headerExtra: [
                SfButton { compact: true; text: Tr.common_copy; onClicked: { debug.copy(); win.toast.show(Tr.common_copied, "success") } },
                SfButton { compact: true; text: Tr.debug_save_as; onClicked: saveDialog.open() },
                SfButton {
                    compact: true; variant: "primary"; text: Tr.debug_save_home
                    onClicked: { var p = debug.exportTo(""); if (p !== "") win.toast.show(Tr.debug_saved.arg(p), "success") }
                }
            ]
            SfTextArea {
                Layout.fillWidth: true
                Layout.preferredHeight: 420
                monospace: true
                readOnly: true
                text: debug.markdown
                accessibleName: Tr.debug_report
            }
        }
    }

    FileDialog {
        id: saveDialog
        fileMode: FileDialog.SaveFile
        nameFilters: [Tr.debug_md_filter]
        selectedFile: "file://" + debug.defaultPath
        onAccepted: { var p = debug.exportTo(selectedFile.toString()); if (p !== "") win.toast.show(Tr.debug_saved.arg(p), "success") }
    }
}
