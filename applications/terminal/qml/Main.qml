import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_terminal
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "›_"
    queue: actions
    pages: [
        { label: Tr.term_nav_explain, glyph: "?" },
        { label: Tr.term_nav_profiles, glyph: "▭", header: Tr.term_nav_header_konsole },
        { label: Tr.term_nav_schemes, glyph: "◐" },
        { label: Tr.term_nav_ssh, glyph: "⇄" }
    ]
    readonly property var ex: term.explanation

    Connections {
        target: term
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }
    onPageShown: function (i) { if (i > 0) term.refresh() }

    component Mono: SfLabel {
        font.family: Theme.mono
        font.pixelSize: Theme.fSmall
        textFormat: Text.PlainText
        wrapMode: Text.WrapAnywhere
    }
    component KonsoleMissing: SfBanner { visible: !term.konsoleAvailable; tone: "warning"; text: Tr.term_no_konsole }

    // 0 — Mode pédagogique ---------------------------------------------------------------------------
    SfPage {
        title: Tr.term_explain_title
        subtitle: Tr.term_explain_sub
        SfCard {
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfTextField {
                    id: cmdIn
                    Layout.fillWidth: true
                    monospace: true
                    placeholderText: Tr.term_explain_placeholder
                    text: "ls -la ~/Documents | grep pdf"
                    onAccepted: term.explain(text)
                }
                SfButton { variant: "primary"; text: Tr.term_explain_button; enabled: !term.explaining && cmdIn.text.trim() !== ""; onClicked: term.explain(cmdIn.text) }
            }
            SfLabel { text: Tr.term_explain_safe; variant: "caption"; Layout.fillWidth: true }
        }
        SfProgress { visible: term.explaining; indeterminate: true; Layout.fillWidth: true }
        Repeater {
            model: win.ex.dangers || []
            SfBanner { required property var modelData; tone: "danger"; text: modelData }
        }
        Repeater {
            model: win.ex.segments || []
            SfCard {
                id: seg
                required property var modelData
                required property int index
                title: modelData.program || modelData.text
                subtitle: modelData.op !== "" ? Tr["term_op_" + ({ "|": "pipe", "&&": "and", "||": "or", ";": "seq" })[modelData.op]] : ""
                glyph: String(index + 1)
                headerExtra: [
                    SfBadge { visible: seg.modelData.root; provenance: "privileged"; text: Tr.term_root },
                    SfBadge {
                        tone: seg.modelData.kind === "missing" ? "warning" : "neutral"
                        text: seg.modelData.kind === "builtin" ? Tr.term_builtin : seg.modelData.kind === "program" ? Tr.term_program : Tr.term_not_installed
                    }
                ]
                Mono { text: seg.modelData.text; color: Theme.accentText; Layout.fillWidth: true }
                SfLabel { text: seg.modelData.summary || Tr.term_no_summary; variant: seg.modelData.summary ? "body" : "muted"; Layout.fillWidth: true; textFormat: Text.PlainText }
                Repeater {
                    model: seg.modelData.options
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 12
                        Mono { text: modelData.option; Layout.preferredWidth: 90; Layout.alignment: Qt.AlignTop; font.weight: Font.DemiBold; wrapMode: Text.NoWrap }
                        SfLabel { text: modelData.help || Tr.term_option_unknown; variant: modelData.help ? "body" : "muted"; Layout.fillWidth: true; textFormat: Text.PlainText }
                    }
                }
                ColumnLayout {
                    visible: seg.modelData.tldr !== ""
                    Layout.fillWidth: true
                    spacing: 4
                    SfLabel { text: Tr.term_tldr; variant: "caption"; font.weight: Font.DemiBold }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: tl.implicitHeight + 20
                        radius: Theme.radiusMd
                        color: Theme.surfaceAlt
                        Mono { id: tl; x: 12; y: 10; width: parent.width - 24; text: seg.modelData.tldr; wrapMode: Text.Wrap }
                    }
                }
            }
        }
        SfLabel {
            visible: win.ex.tools !== undefined && (!win.ex.tools.man || !win.ex.tools.tldr)
            text: Tr.term_tools_hint
            variant: "caption"
            Layout.fillWidth: true
        }
    }

    // 1 — Profils Konsole ------------------------------------------------------------------------------
    SfPage {
        title: Tr.term_profiles_title
        subtitle: Tr.term_profiles_sub.arg(term.profileDir)
        KonsoleMissing {}
        SfCard {
            visible: term.profiles.length === 0
            SfEmptyState { glyph: "▭"; title: Tr.term_no_profiles; text: Tr.term_no_profiles_text }
        }
        Repeater {
            model: term.profiles
            SfCard {
                required property var modelData
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        RowLayout {
                            spacing: 8
                            SfLabel { text: modelData.name; variant: "title" }
                            SfBadge { visible: modelData.isDefault; tone: "accent"; text: Tr.term_default }
                        }
                        SfLabel {
                            text: [modelData.scheme || Tr.term_scheme_default, modelData.fontFamily ? modelData.fontFamily + " " + modelData.fontSize : "", modelData.command].filter(function (x) { return x }).join(" · ")
                            variant: "caption"
                            Layout.fillWidth: true
                        }
                    }
                    SfButton { compact: true; variant: "ghost"; text: Tr.term_edit; onClicked: editor.load(modelData) }
                    SfButton { compact: true; text: Tr.term_set_default; visible: !modelData.isDefault; onClicked: term.setDefault(modelData.file) }
                    SfButton { compact: true; variant: "primary"; text: Tr.term_open; enabled: term.konsoleAvailable; onClicked: term.openProfile(modelData.path) }
                }
            }
        }
        SfCard {
            id: editor
            title: Tr.term_editor_title
            subtitle: Tr.term_editor_sub
            glyph: "✎"
            function load(p) {
                pName.text = p.name
                var si = term.schemes.indexOf(p.scheme); pScheme.currentIndex = si >= 0 ? si : 0
                var fi = term.monoFonts.indexOf(p.fontFamily); pFont.currentIndex = fi >= 0 ? fi : 0
                pSize.value = p.fontSize || 11
                pCmd.text = p.command; pDir.text = p.directory
            }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 12
                rowSpacing: 10
                SfLabel { text: Tr.term_name }
                SfTextField { id: pName; Layout.fillWidth: true; text: "Sunflower" }
                SfLabel { text: Tr.term_scheme }
                SfComboBox { id: pScheme; Layout.fillWidth: true; model: term.schemes }
                SfLabel { text: Tr.term_font }
                RowLayout {
                    Layout.fillWidth: true
                    SfComboBox { id: pFont; Layout.fillWidth: true; model: term.monoFonts }
                    SfSlider { id: pSize; Layout.preferredWidth: 160; from: 8; to: 24; stepSize: 1; value: 11; accessibleName: Tr.term_font_size }
                    SfLabel { text: pSize.value + " pt"; Layout.preferredWidth: 44 }
                }
                SfLabel { text: Tr.term_command }
                SfTextField { id: pCmd; Layout.fillWidth: true; monospace: true; placeholderText: Tr.term_command_placeholder }
                SfLabel { text: Tr.term_workdir }
                SfTextField { id: pDir; Layout.fillWidth: true; monospace: true; placeholderText: Tr.term_workdir_placeholder }
            }
            SfLabel { visible: pScheme.currentText.indexOf("Sunflower") === 0 && !term.sunflowerSchemes.every(function (s) { return s.installed }); text: Tr.term_scheme_not_installed; variant: "caption"; color: Theme.warning; Layout.fillWidth: true }
            RowLayout {
                SfButton { variant: "primary"; text: Tr.term_save; enabled: pName.text.trim() !== ""; onClicked: term.saveProfile(pName.text, pScheme.currentText, pFont.currentText, pSize.value, pCmd.text, pDir.text) }
                Mono { text: term.profileDir + "/" + pName.text.trim() + ".profile"; variant: "caption"; Layout.fillWidth: true }
            }
        }
    }

    // 2 — Thèmes de couleurs -------------------------------------------------------------------------
    SfPage {
        title: Tr.term_schemes_title
        subtitle: Tr.term_schemes_sub
        headerExtra: SfButton { compact: true; variant: "primary"; text: Tr.term_install_schemes; onClicked: term.installSchemes() }
        GridLayout {
            Layout.fillWidth: true
            columns: 2
            columnSpacing: Theme.sp(4)
            Repeater {
                model: term.sunflowerSchemes
                SfCard {
                    id: sc
                    required property var modelData
                    readonly property var c: modelData.colors
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    title: modelData.description
                    headerExtra: SfBadge { tone: sc.modelData.installed ? "success" : "neutral"; text: sc.modelData.installed ? Tr.term_installed : Tr.term_not_installed_scheme }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: sample.implicitHeight + 24
                        radius: Theme.radiusMd
                        color: sc.c.Background
                        border.width: 1
                        border.color: Theme.border
                        Column {
                            id: sample
                            x: 14; y: 12
                            spacing: 2
                            Text { font.family: Theme.mono; font.pixelSize: Theme.fSmall; color: sc.c.Foreground; textFormat: Text.StyledText
                                   text: "<font color='" + sc.c.Color2 + "'>eleve@sunflower</font>:<font color='" + sc.c.Color4 + "'>~/projets</font>$ ls" }
                            Text { font.family: Theme.mono; font.pixelSize: Theme.fSmall; color: sc.c.Foreground; textFormat: Text.StyledText
                                   text: "<font color='" + sc.c.Color4 + "'>docs</font>  <font color='" + sc.c.Color2 + "'>build.sh</font>  notes.txt  <font color='" + sc.c.Color6 + "'>lien</font>" }
                            Text { font.family: Theme.mono; font.pixelSize: Theme.fSmall; color: sc.c.Color1; text: "erreur : fichier introuvable" }
                            Text { font.family: Theme.mono; font.pixelSize: Theme.fSmall; color: sc.c.Color3; text: "attention : 3 mises à jour" }
                        }
                    }
                    Row {
                        spacing: 4
                        Repeater {
                            model: ["Color0", "Color1", "Color2", "Color3", "Color4", "Color5", "Color6", "Color7"]
                            Rectangle { required property var modelData; width: 22; height: 22; radius: 6; color: sc.c[modelData]; border.width: 1; border.color: Theme.border }
                        }
                    }
                    Mono { text: sc.modelData.path; variant: "caption"; Layout.fillWidth: true }
                }
            }
        }
        SfLabel { text: Tr.term_schemes_note; variant: "caption"; Layout.fillWidth: true }
    }

    // 3 — SSH --------------------------------------------------------------------------------------------
    SfPage {
        title: Tr.term_ssh_title
        subtitle: Tr.term_ssh_sub.arg(term.sshConfig)
        KonsoleMissing {}
        SfCard {
            visible: term.sshHosts.length === 0
            SfEmptyState { glyph: "⇄"; title: Tr.term_no_hosts; text: Tr.term_no_hosts_text }
            Mono { Layout.alignment: Qt.AlignHCenter; text: "Host serveur\n    HostName 192.168.1.20\n    User eleve"; color: Theme.textMuted; wrapMode: Text.NoWrap }
        }
        SfCard {
            visible: term.sshHosts.length > 0
            padding: 12
            spacing: 2
            Repeater {
                model: term.sshHosts
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.margins: 4
                    spacing: 12
                    Rectangle {
                        width: 32; height: 32; radius: 9
                        color: Theme.accentSoft
                        Text { anchors.centerIn: parent; text: "⇄"; color: Theme.accentText; font.pixelSize: 15 }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        SfLabel { text: modelData.alias; font.weight: Font.DemiBold }
                        Mono {
                            text: (modelData.user ? modelData.user + "@" : "") + (modelData.hostname || modelData.alias) + (modelData.port ? ":" + modelData.port : "")
                            variant: "caption"
                            Layout.fillWidth: true
                        }
                    }
                    SfBadge { visible: modelData.identity !== ""; tone: "info"; glyph: "⚿"; text: Tr.term_key }
                    SfButton { compact: true; variant: "primary"; text: Tr.term_connect; enabled: term.konsoleAvailable; onClicked: term.openSsh(modelData.alias) }
                }
            }
        }
    }
}
