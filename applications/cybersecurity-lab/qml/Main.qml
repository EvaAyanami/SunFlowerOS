import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_cyberlab
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⛨"
    queue: actions
    pages: [
        { label: Tr.cyber_nav_ethics, glyph: "⚖" },
        { label: Tr.cyber_nav_tools, glyph: "⇣" },
        { label: Tr.cyber_nav_nmap, glyph: "⌖", header: Tr.cyber_nav_header_labs },
        { label: Tr.cyber_nav_john, glyph: "#" },
        { label: Tr.cyber_nav_yara, glyph: "Y" },
        { label: Tr.cyber_nav_files, glyph: "⌕" }
    ]
    readonly property bool ack: cyber.acknowledged

    Connections {
        target: cyber
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }

    // Bandeau rappelé sur chaque atelier.
    component LegalBanner: SfBanner { tone: "warning"; text: win.ack ? Tr.cyber_banner : Tr.cyber_banner_ack }
    component Steps: SfCard {
        id: stepsCard
        property string steps: ""
        title: Tr.cyber_steps
        glyph: "≡"
        SfLabel { text: stepsCard.steps; Layout.fillWidth: true; textFormat: Text.StyledText; lineHeight: 1.2 }
    }
    component ToolRow: Flow {
        id: toolRow
        property string lab: ""
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: cyber.tools[toolRow.lab] || []
            SfBadge { required property var modelData; tone: modelData.ok ? "success" : "danger"; text: modelData.name + (modelData.ok ? "" : " — " + Tr.cyber_tool_missing) }
        }
    }

    // 0 — Éthique et cadre légal --------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_ethics_title
        subtitle: Tr.cyber_ethics_sub
        SfBanner { tone: "danger"; glyph: "!"; text: Tr.cyber_legal }
        SfCard {
            title: Tr.cyber_rules_title
            glyph: "⚖"
            SfLabel { text: Tr.cyber_rules; Layout.fillWidth: true; textFormat: Text.StyledText; lineHeight: 1.2 }
        }
        SfCard {
            title: Tr.cyber_links_title
            glyph: "↗"
            SfLabel { text: Tr.cyber_links; Layout.fillWidth: true; textFormat: Text.StyledText; lineHeight: 1.3 }
        }
        SfCard {
            highlighted: !win.ack
            SfSwitch {
                text: Tr.cyber_ack
                description: Tr.cyber_ack_desc
                checked: cyber.acknowledged
                onToggled: cyber.acknowledged = checked
            }
        }
    }

    // 1 — Outils (module) ----------------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_tools_title
        subtitle: Tr.cyber_tools_sub
        SfModulesPanel { bridge: cyberModules; showProfiles: false }
    }

    // 2 — nmap -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_nmap_title
        subtitle: Tr.cyber_nmap_sub
        LegalBanner {}
        Steps { steps: Tr.cyber_nmap_steps }
        SfCard {
            title: Tr.cyber_run_title
            glyph: "▶"
            ToolRow { lab: "nmap" }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.cyber_target; Layout.preferredWidth: 100 }
                SfTextField { id: target; Layout.fillWidth: true; monospace: true; text: "127.0.0.1"; placeholderText: "127.0.0.1" }
                SfButton { variant: "primary"; text: Tr.cyber_run; enabled: win.ack && cyber.checkTarget(target.text) === "" && target.text.trim() !== ""; onClicked: cyber.run("nmap", target.text, "", "") }
            }
            SfLabel { visible: text !== ""; text: cyber.checkTarget(target.text); color: Theme.danger; Layout.fillWidth: true }
            SfLabel { text: Tr.cyber_target_rule; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 3 — john -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_john_title
        subtitle: Tr.cyber_john_sub
        LegalBanner {}
        Steps { steps: Tr.cyber_john_steps }
        SfCard {
            title: Tr.cyber_hashes
            subtitle: Tr.cyber_hashes_sub
            glyph: "#"
            headerExtra: SfButton { compact: true; text: Tr.cyber_new_hashes; onClicked: cyber.newHashes() }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: hashText.implicitHeight + 20
                radius: Theme.radiusMd
                color: Theme.surfaceAlt
                SfLabel { id: hashText; x: 12; y: 10; width: parent.width - 24; text: cyber.hashes.trim(); font.family: Theme.mono; font.pixelSize: Theme.fSmall; textFormat: Text.PlainText }
            }
            ToolRow { lab: "john" }
            SfButton { variant: "primary"; text: Tr.cyber_run; enabled: win.ack; onClicked: cyber.run("john", "", "", "") }
        }
    }

    // 4 — YARA -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_yara_title
        subtitle: Tr.cyber_yara_sub
        LegalBanner {}
        Steps { steps: Tr.cyber_yara_steps }
        SfCard {
            title: Tr.cyber_rule
            subtitle: Tr.cyber_rule_sub.arg(cyber.workDir + "/samples")
            glyph: "Y"
            SfTextArea { id: rule; Layout.fillWidth: true; Layout.preferredHeight: 230; monospace: true; text: cyber.rule; accessibleName: Tr.cyber_rule }
            ToolRow { lab: "yara" }
            SfButton { variant: "primary"; text: Tr.cyber_run; enabled: win.ack && rule.text.trim() !== ""; onClicked: cyber.run("yara", "", "", rule.text) }
        }
    }

    // 5 — Analyse de fichiers ------------------------------------------------------------------------
    SfPage {
        title: Tr.cyber_files_title
        subtitle: Tr.cyber_files_sub
        LegalBanner {}
        Steps { steps: Tr.cyber_files_steps }
        SfCard {
            id: fileCard
            property string path: cyber.sampleBinary
            title: Tr.cyber_file
            glyph: "⌕"
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: fileCard.path; font.family: Theme.mono; font.pixelSize: Theme.fSmall; Layout.fillWidth: true; elide: Text.ElideMiddle; wrapMode: Text.NoWrap }
                SfButton { compact: true; text: Tr.cyber_choose; onClicked: fileDlg.open() }
                SfButton { compact: true; variant: "ghost"; text: Tr.cyber_sample; onClicked: fileCard.path = cyber.sampleBinary }
            }
            ToolRow { lab: "files" }
            RowLayout {
                spacing: 8
                SfButton { variant: "primary"; text: "file"; enabled: win.ack; onClicked: cyber.run("file", "", fileCard.path, "") }
                SfButton { text: "strings"; enabled: win.ack; onClicked: cyber.run("strings", "", fileCard.path, "") }
                SfButton { text: "binwalk"; enabled: win.ack; onClicked: cyber.run("binwalk", "", fileCard.path, "") }
            }
        }
        FileDialog { id: fileDlg; onAccepted: fileCard.path = cyber.localPath(selectedFile.toString()) }
    }
}
