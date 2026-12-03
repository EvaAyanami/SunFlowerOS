import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_ai
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "✦"
    queue: actions
    pages: [
        { label: Tr.ai_nav_machine, glyph: "▦", icon: "computer" },
        { label: Tr.ai_nav_models, glyph: "⌂", icon: "folder-download" },
        { label: Tr.ai_nav_chat, glyph: "✎", icon: "dialog-messages" },
        { label: Tr.ai_nav_cloud, glyph: "☁", icon: "folder-cloud" }
    ]
    readonly property var hwi: aiBridge.hardware
    readonly property bool running: aiBridge.ollamaState === "running"

    Connections {
        target: aiBridge
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }
    SfConfirm { id: confirm }

    component OllamaStatus: SfBanner {
        tone: win.running ? "success" : aiBridge.ollamaState === "checking" ? "info" : "warning"
        text: win.running ? Tr.ai_ollama_running.arg(aiBridge.ollamaVersion).arg(aiBridge.ollamaUrl)
            : aiBridge.ollamaState === "checking" ? Tr.ai_ollama_checking
            : aiBridge.ollamaInstalled ? Tr.ai_ollama_stopped.arg(aiBridge.ollamaUrl) : Tr.ai_ollama_missing
    }

    // 0 — Votre machine ----------------------------------------------------------------------------
    SfPage {
        title: Tr.ai_machine_title
        subtitle: Tr.ai_machine_sub
        SfCard {
            title: Tr.ai_hw_title
            glyph: "▦"
            SfProgress { visible: win.hwi.backend === undefined; indeterminate: true; Layout.fillWidth: true }
            SfInfoRow { label: Tr.ai_backend; value: win.hwi.backend || "" }
            SfInfoRow { label: Tr.hw_ram; value: win.hwi.ram ? Tr.unit_gb.arg(win.hwi.ram) : Tr.common_unavailable_here }
            SfInfoRow { label: Tr.hw_vram; value: win.hwi.vram ? Tr.unit_gb.arg(win.hwi.vram) : Tr.ai_vram_unknown }
        }
        SfBanner { visible: win.hwi.detected === false; tone: "warning"; text: Tr.ai_hw_not_detected }
        SfLabel { text: Tr.ai_reco_title; variant: "title" }
        SfBanner { tone: "info"; text: Tr.ai_estimation_note }
        SfCard {
            padding: 8
            spacing: 0
            Repeater {
                model: win.hwi.recommendations || []
                Rectangle {
                    id: rec
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true
                    implicitHeight: 62
                    radius: Theme.radiusMd
                    color: index % 2 ? "transparent" : Theme.soft(Theme.text, 0.025)
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 12; anchors.rightMargin: 12
                        spacing: 12
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            SfLabel { text: rec.modelData.tag; font.family: Theme.mono; font.weight: Font.DemiBold }
                            SfLabel { text: rec.modelData.use + " · " + rec.modelData.license; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideRight; maximumLineCount: 1 }
                        }
                        ColumnLayout {
                            spacing: 0
                            Layout.preferredWidth: 130
                            SfLabel { text: Tr.ai_need.arg(rec.modelData.need); font.weight: Font.Medium }
                            SfLabel { text: Tr.ai_estimation; variant: "caption" }
                        }
                        SfBadge {
                            Layout.preferredWidth: 90
                            text: rec.modelData.target
                            tone: rec.modelData.target === "GPU" ? "success" : rec.modelData.target === "CPU" ? "info" : "danger"
                        }
                        SfButton {
                            compact: true
                            text: Tr.ai_download
                            enabled: win.running && !aiBridge.pulling && rec.modelData.target !== "trop gros"
                            onClicked: { aiBridge.pull(rec.modelData.tag); win.currentPage = 1 }
                        }
                    }
                }
            }
        }
    }

    // 1 — Modèles locaux ---------------------------------------------------------------------------
    SfPage {
        title: Tr.ai_models_title
        subtitle: Tr.ai_models_sub
        headerExtra: SfButton { compact: true; text: Tr.common_refresh; onClicked: aiBridge.refreshOllama() }
        OllamaStatus {}
        RowLayout {
            visible: aiBridge.ollamaState === "stopped"
            SfButton { visible: aiBridge.ollamaInstalled; variant: "primary"; glyph: "🔒"; text: Tr.ai_start_ollama; onClicked: aiBridge.startOllama() }
            SfLabel { visible: !aiBridge.ollamaInstalled; text: Tr.ai_install_hint; variant: "muted"; Layout.fillWidth: true }
        }
        SfCard {
            title: Tr.ai_pull_title
            subtitle: Tr.ai_pull_sub
            glyph: "⇣"
            RowLayout {
                Layout.fillWidth: true
                SfTextField { id: pullName; Layout.fillWidth: true; placeholderText: Tr.ai_pull_placeholder; monospace: true; enabled: win.running && !aiBridge.pulling; onAccepted: aiBridge.pull(text) }
                SfButton { variant: "primary"; text: Tr.ai_download; enabled: win.running && !aiBridge.pulling && pullName.text.trim() !== ""; onClicked: aiBridge.pull(pullName.text) }
            }
            ColumnLayout {
                visible: aiBridge.pulling
                Layout.fillWidth: true
                spacing: 6
                RowLayout {
                    SfLabel { text: aiBridge.pullName + " — " + aiBridge.pullStatus; Layout.fillWidth: true; font.family: Theme.mono }
                    SfLabel { visible: aiBridge.pullProgress >= 0; text: Math.round(aiBridge.pullProgress * 100) + " %"; variant: "muted" }
                    SfButton { compact: true; text: Tr.common_cancel; onClicked: aiBridge.cancelPull() }
                }
                SfProgress { Layout.fillWidth: true; indeterminate: aiBridge.pullProgress < 0; value: Math.max(0, aiBridge.pullProgress) }
            }
        }
        SfCard {
            title: Tr.ai_installed_title
            glyph: "⌂"
            SfEmptyState {
                visible: aiBridge.models.length === 0
                glyph: "⌂"
                title: win.running ? Tr.ai_no_models : Tr.ai_models_unavailable
                text: win.running ? Tr.ai_no_models_text : ""
            }
            Repeater {
                model: aiBridge.models
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        SfLabel { text: modelData.name; font.family: Theme.mono; font.weight: Font.DemiBold }
                        SfLabel { text: [modelData.params, modelData.quant, modelData.family].filter(function (x) { return x }).join(" · "); variant: "caption" }
                    }
                    SfBadge { provenance: "local"; text: modelData.sizeText }
                    SfButton {
                        compact: true; variant: "ghost"; text: Tr.common_delete
                        onClicked: confirm.ask(Tr.ai_delete_title.arg(modelData.name), Tr.ai_delete_text, function () { aiBridge.deleteModel(modelData.name) })
                    }
                }
            }
        }
    }

    // 2 — Discussion -------------------------------------------------------------------------------
    Item {
        ColumnLayout {
            anchors.fill: parent
            anchors.leftMargin: Theme.pagePad
            anchors.rightMargin: Theme.pagePad
            anchors.topMargin: Theme.sp(6)
            anchors.bottomMargin: Theme.sp(5)
            spacing: Theme.sp(3)

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.ai_nav_chat; variant: "headline"; Layout.fillWidth: true }
                SfButton {
                    compact: true; variant: "ghost"; text: Tr.ai_clear_history
                    onClicked: confirm.ask(Tr.ai_clear_title, Tr.ai_clear_text.arg(aiBridge.historyPath), function () { aiBridge.clearHistory() })
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfComboBox {
                    id: targetBox
                    Layout.preferredWidth: 300
                    textRole: "label"
                    model: {
                        var out = []
                        var ms = aiBridge.models
                        for (var i = 0; i < ms.length; i++) out.push({ label: "⌂ " + Tr.badge_local + " — " + ms[i].name, target: "local", model: ms[i].name })
                        var ps = aiBridge.providers
                        for (var j = 0; j < ps.length; j++) if (ps[j].configured) out.push({ label: "☁ " + ps[j].name, target: ps[j].id, model: "", hint: ps[j].hint })
                        return out
                    }
                    displayText: count === 0 ? Tr.ai_no_target : currentText
                    onActivated: function (i) { var e = model[i]; aiBridge.setTarget(e.target, e.target === "local" ? e.model : cloudModel.text) }
                }
                SfTextField {
                    id: cloudModel
                    visible: aiBridge.targetIsCloud
                    Layout.fillWidth: true
                    monospace: true
                    placeholderText: Tr.ai_cloud_model
                    onTextEdited: aiBridge.setTarget(aiBridge.target, text)
                }
                Item { visible: !aiBridge.targetIsCloud; Layout.fillWidth: true }
                SfBadge {
                    provenance: aiBridge.targetIsCloud ? "cloud" : "local"
                    text: aiBridge.targetIsCloud ? Tr.ai_cloud_badge : Tr.ai_local_badge
                }
            }
            SfBanner { visible: aiBridge.targetIsCloud; tone: "warning"; text: Tr.ai_cloud_warning }
            SfBanner { visible: !aiBridge.targetIsCloud && !win.running; tone: "warning"; text: Tr.ai_chat_needs_ollama }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: Theme.radiusLg
                color: Theme.surface
                border.width: Theme.borderWidth
                border.color: Theme.border
                SfEmptyState {
                    anchors.centerIn: parent
                    width: parent.width - 40
                    visible: aiBridge.messages.length === 0
                    glyph: "✎"
                    title: Tr.ai_chat_empty
                    text: Tr.ai_chat_empty_text
                }
                ListView {
                    id: chat
                    anchors.fill: parent
                    anchors.margins: 16
                    clip: true
                    spacing: 12
                    model: aiBridge.messages
                    onCountChanged: positionViewAtEnd()
                    Accessible.role: Accessible.List
                    Accessible.name: Tr.ai_nav_chat
                    delegate: Item {
                        id: msg
                        required property var modelData
                        readonly property bool mine: modelData.role === "user"
                        readonly property bool cloud: String(modelData.origin).indexOf("cloud") === 0
                        width: ListView.view.width
                        implicitHeight: bubble.height + meta.height + 4
                        Accessible.role: Accessible.StaticText
                        Accessible.name: (mine ? Tr.ai_you : modelData.model) + " (" + (cloud ? Tr.ai_meta_cloud : Tr.ai_meta_local) + ") : " + modelData.content
                        SfLabel {
                            id: meta
                            anchors.right: msg.mine ? parent.right : undefined
                            anchors.left: msg.mine ? undefined : parent.left
                            variant: "caption"
                            text: (msg.mine ? Tr.ai_you : modelData.model) + "  ·  " + (msg.cloud ? Tr.ai_meta_cloud : Tr.ai_meta_local)
                            color: msg.cloud ? Theme.warning : Theme.textMuted
                        }
                        Rectangle {
                            id: bubble
                            anchors.top: meta.bottom
                            anchors.topMargin: 4
                            anchors.right: msg.mine ? parent.right : undefined
                            width: Math.min(body.implicitWidth + 28, msg.width * 0.78)
                            height: body.implicitHeight + 20
                            radius: Theme.radiusLg
                            color: modelData.role === "error" ? Theme.soft(Theme.danger, 0.15)
                                 : msg.mine ? Theme.accentSoft : Theme.surfaceAlt
                            border.width: msg.cloud && !msg.mine ? 1 : 0
                            border.color: Theme.soft(Theme.warning, 0.6)
                            TextEdit {
                                id: body
                                x: 14; y: 10
                                width: Math.min(implicitWidth, msg.width * 0.78 - 28)
                                text: modelData.content
                                readOnly: true
                                selectByMouse: true
                                wrapMode: TextEdit.Wrap
                                color: modelData.role === "error" ? Theme.danger : Theme.text
                                selectionColor: Theme.selection
                                font.pixelSize: Theme.fBody
                            }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfTextField {
                    id: prompt
                    Layout.fillWidth: true
                    placeholderText: aiBridge.targetIsCloud ? Tr.ai_prompt_cloud : Tr.ai_prompt_local
                    enabled: aiBridge.canSend
                    onAccepted: { aiBridge.send(text); text = "" }
                }
                SfButton {
                    visible: !aiBridge.chatBusy
                    variant: "primary"
                    text: aiBridge.targetIsCloud ? Tr.ai_send_cloud : Tr.ai_send
                    enabled: aiBridge.canSend && prompt.text.trim() !== ""
                    onClicked: { aiBridge.send(prompt.text); prompt.text = "" }
                }
                SfButton { visible: aiBridge.chatBusy; text: Tr.preview_stop; onClicked: aiBridge.stopChat() }
            }
        }
    }

    // 3 — Fournisseurs cloud -----------------------------------------------------------------------
    SfPage {
        title: Tr.ai_cloud_title
        subtitle: Tr.ai_cloud_sub
        SfBanner { tone: "success"; text: Tr.ai_local_default }
        SfBanner { visible: !aiBridge.keyringAvailable; tone: "danger"; text: Tr.ai_keyring_missing.arg(aiBridge.keyringReason) }
        Repeater {
            model: aiBridge.providers
            SfCard {
                id: prov
                required property var modelData
                title: modelData.name
                glyph: "☁"
                headerExtra: SfBadge { text: prov.modelData.configured ? Tr.ai_key_configured : Tr.ai_key_missing; tone: prov.modelData.configured ? "success" : "neutral" }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    SfTextField {
                        id: keyField
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: prov.modelData.configured ? Tr.ai_key_replace : Tr.ai_key_placeholder
                        enabled: aiBridge.keyringAvailable
                        Accessible.name: Tr.ai_key_a11y.arg(prov.modelData.name)
                    }
                    SfButton {
                        text: Tr.common_save
                        variant: "primary"
                        enabled: aiBridge.keyringAvailable && keyField.text !== ""
                        onClicked: { if (aiBridge.saveKey(prov.modelData.id, keyField.text)) keyField.text = "" }
                    }
                    SfButton {
                        visible: prov.modelData.configured
                        text: Tr.common_delete
                        variant: "ghost"
                        onClicked: confirm.ask(Tr.ai_key_delete_title.arg(prov.modelData.name), Tr.ai_key_delete_text, function () { aiBridge.deleteKey(prov.modelData.id) })
                    }
                }
                RowLayout {
                    visible: prov.modelData.configured
                    SfButton { compact: true; text: Tr.ai_list_models; onClicked: aiBridge.listCloudModels(prov.modelData.id) }
                    SfLabel { text: Tr.ai_model_hint.arg(prov.modelData.hint); variant: "caption"; Layout.fillWidth: true }
                }
                Flow {
                    visible: prov.modelData.models.length > 0
                    Layout.fillWidth: true
                    spacing: 4
                    Repeater {
                        model: prov.modelData.models.slice(0, 40)
                        SfBadge { required property var modelData; text: modelData }
                    }
                }
                SfLabel { text: Tr.ai_console.arg(prov.modelData.console); variant: "caption"; textFormat: Text.StyledText; Layout.fillWidth: true }
            }
        }
    }
}
