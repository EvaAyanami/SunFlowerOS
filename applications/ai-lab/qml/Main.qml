import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_ailab
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⚗"
    queue: actions
    pages: [
        { label: Tr.ailab_nav_hw, glyph: "▦" },
        { label: Tr.ailab_nav_compat, glyph: "≋" },
        { label: Tr.ailab_nav_bench, glyph: "⏱", header: Tr.ailab_nav_header_measure },
        { label: Tr.ailab_nav_results, glyph: "≡" }
    ]
    readonly property var hwi: lab.hardware
    readonly property bool running: lab.ollamaState === "running"

    Connections {
        target: lab
        function onNotify(msg, tone) { win.toast.show(msg, tone) }
    }
    SfConfirm { id: confirm }
    FileDialog {
        id: csvDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: "csv"
        nameFilters: ["CSV (*.csv)"]
        currentFile: "file://" + lab.resultsFile.replace(/\.json$/, ".csv")
        onAccepted: lab.exportCsv(selectedFile.toString())
    }

    component OllamaStatus: SfBanner {
        tone: win.running ? "success" : lab.ollamaState === "checking" ? "info" : "warning"
        text: win.running ? Tr.ailab_ollama_running.arg(lab.ollamaUrl).arg(lab.models.length)
            : lab.ollamaState === "checking" ? Tr.common_loading
            : lab.ollamaInstalled ? Tr.ailab_ollama_stopped.arg(lab.ollamaUrl) : Tr.ailab_ollama_missing
    }
    component Stat: ColumnLayout {
        property string value: ""
        property string label: ""
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        spacing: 0
        SfLabel { text: parent.value; font.pixelSize: Theme.fHeadline; font.weight: Font.Bold; color: Theme.accentText }
        SfLabel { text: parent.label; variant: "caption" }
    }

    // 0 — Matériel et piles de calcul ---------------------------------------------------------------
    SfPage {
        title: Tr.ailab_hw_title
        subtitle: Tr.ailab_hw_sub
        headerExtra: SfButton { compact: true; text: Tr.common_refresh; enabled: !lab.loading; onClicked: lab.refresh() }
        SfProgress { visible: lab.loading; indeterminate: true; Layout.fillWidth: true }
        SfCard {
            visible: win.hwi.cpu !== undefined
            title: Tr.ailab_machine
            glyph: "▦"
            SfInfoRow { label: Tr.ailab_cpu; value: win.hwi.cpu ? win.hwi.cpu + " · " + Tr.ailab_threads.arg(win.hwi.threads) : Tr.common_unavailable_here }
            SfInfoRow { label: Tr.hw_ram; value: win.hwi.ramText ? Tr.unit_gb.arg(win.hwi.ramText) : Tr.common_unavailable_here }
            SfInfoRow { label: Tr.hw_vram; value: win.hwi.vramText ? Tr.unit_gb.arg(win.hwi.vramText) : Tr.ailab_vram_unknown }
            Repeater {
                model: win.hwi.gpus || []
                SfInfoRow { required property var modelData; required property int index; label: Tr.ailab_gpu.arg(index + 1); value: modelData.name + (modelData.driver ? " · " + modelData.driver : "") }
            }
            SfInfoRow { label: Tr.ailab_backend; value: win.hwi.backend || "" }
        }
        SfLabel { text: Tr.ailab_stacks; variant: "title"; visible: win.hwi.stacks !== undefined }
        Repeater {
            model: win.hwi.stacks || []
            SfCard {
                required property var modelData
                title: Tr["ailab_stack_" + modelData.id]
                subtitle: Tr.ailab_stack_tool.arg(modelData.tool)
                glyph: modelData.status === "ok" ? "✓" : "–"
                headerExtra: SfBadge {
                    tone: modelData.status === "ok" ? "success" : "neutral"
                    text: modelData.status === "ok" ? (modelData.version ? Tr.ailab_detected_v.arg(modelData.version) : Tr.ailab_detected)
                        : modelData.status === "absent" ? Tr.ailab_tool_absent : Tr.ailab_not_detected
                }
                Repeater {
                    model: modelData.details
                    SfLabel { required property var modelData; text: "• " + modelData; Layout.fillWidth: true }
                }
                SfLabel {
                    visible: modelData.status !== "ok"
                    text: Tr["ailab_stack_" + modelData.id + "_hint"]
                    variant: "caption"
                    Layout.fillWidth: true
                }
            }
        }
    }

    // 1 — Compatibilité des modèles ----------------------------------------------------------------
    SfPage {
        title: Tr.ailab_compat_title
        subtitle: Tr.ailab_compat_sub
        SfBanner { tone: "info"; text: Tr.ailab_estimation_note }
        SfBanner { visible: win.hwi.cpu !== undefined && !win.hwi.ram && !win.hwi.vram; tone: "warning"; text: Tr.ailab_hw_unknown }
        RowLayout {
            Layout.fillWidth: true
            SfLabel { text: Tr.ailab_quant; variant: "muted" }
            SfSegmented {
                accessibleName: Tr.ailab_quant
                value: lab.quant
                model: lab.quants.map(function (q) { return { value: q, label: q } })
                onSelected: function (v) { lab.quant = v }
            }
            Item { Layout.fillWidth: true }
        }
        SfCard {
            padding: 8
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 12; Layout.rightMargin: 12; Layout.bottomMargin: 6
                spacing: 12
                SfLabel { text: Tr.ailab_col_model; variant: "caption"; Layout.fillWidth: true }
                SfLabel { text: Tr.ailab_col_need; variant: "caption"; Layout.preferredWidth: 120 }
                SfLabel { text: Tr.ailab_col_target; variant: "caption"; Layout.preferredWidth: 90 }
                SfLabel { text: Tr.ailab_col_measured; variant: "caption"; Layout.preferredWidth: 120 }
            }
            SfLabel { visible: lab.compat.length === 0; text: Tr.common_loading; variant: "muted"; Layout.margins: 12 }
            Repeater {
                model: lab.compat
                Rectangle {
                    id: row
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true
                    implicitHeight: 56
                    radius: Theme.radiusMd
                    color: index % 2 ? "transparent" : Theme.soft(Theme.text, 0.025)
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 12; anchors.rightMargin: 12
                        spacing: 12
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            RowLayout {
                                spacing: 6
                                SfLabel { text: row.modelData.tag; font.family: Theme.mono; font.weight: Font.DemiBold }
                                SfBadge { visible: row.modelData.installed; provenance: "local"; text: Tr.ailab_installed }
                            }
                            SfLabel { text: Tr.ailab_params.arg(row.modelData.params) + " · " + row.modelData.use; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                        }
                        ColumnLayout {
                            Layout.preferredWidth: 120
                            spacing: 0
                            SfLabel { text: Tr.unit_gb.arg(row.modelData.need) }
                            SfLabel { text: Tr.ailab_estimation; variant: "caption" }
                        }
                        SfBadge {
                            Layout.preferredWidth: 90
                            text: row.modelData.target || Tr.common_unknown
                            tone: row.modelData.target === "GPU" ? "success" : row.modelData.target === "CPU" ? "info" : row.modelData.target ? "danger" : "neutral"
                        }
                        ColumnLayout {
                            Layout.preferredWidth: 120
                            spacing: 0
                            SfLabel { text: row.modelData.measured >= 0 ? Tr.ailab_tps.arg(row.modelData.measured) : "—"; font.weight: row.modelData.measured >= 0 ? Font.DemiBold : Font.Normal }
                            SfLabel { text: row.modelData.measured >= 0 ? Tr.ailab_measured_here : Tr.ailab_not_measured; variant: "caption" }
                        }
                    }
                }
            }
        }
    }

    // 2 — Banc d'essai ---------------------------------------------------------------------------
    SfPage {
        title: Tr.ailab_bench_title
        subtitle: Tr.ailab_bench_sub
        headerExtra: SfButton { compact: true; text: Tr.common_refresh; onClicked: lab.refreshOllama() }
        OllamaStatus {}
        SfButton { visible: lab.ollamaState === "stopped" && lab.ollamaInstalled; variant: "primary"; glyph: "🔒"; text: Tr.ailab_start_ollama; onClicked: lab.startOllama() }
        SfCard {
            title: Tr.ailab_bench_card
            glyph: "⏱"
            headerExtra: SfBadge { provenance: "local"; text: Tr.badge_local }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.ailab_model; Layout.preferredWidth: 120 }
                SfComboBox { id: modelBox; Layout.fillWidth: true; model: lab.models; enabled: win.running && lab.models.length > 0; displayText: count === 0 ? Tr.ailab_no_model : currentText }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfLabel { text: Tr.ailab_num_predict; Layout.preferredWidth: 120 }
                SfSlider { id: npred; Layout.fillWidth: true; from: 32; to: 512; stepSize: 32; value: 128; accessibleName: Tr.ailab_num_predict }
                SfLabel { text: npred.value; Layout.preferredWidth: 40 }
            }
            SfTextArea { id: prompt; Layout.fillWidth: true; Layout.preferredHeight: 80; text: lab.defaultPrompt; accessibleName: Tr.ailab_prompt }
            RowLayout {
                SfButton {
                    variant: "primary"
                    text: lab.running ? Tr.ailab_running : Tr.ailab_run
                    enabled: win.running && !lab.running && modelBox.currentText !== "" && prompt.text.trim() !== ""
                    onClicked: lab.benchmark(modelBox.currentText, prompt.text, npred.value)
                }
                SfProgress { visible: lab.running; indeterminate: true; Layout.preferredWidth: 160 }
            }
            SfLabel { text: Tr.ailab_method; variant: "caption"; Layout.fillWidth: true }
        }
        SfCard {
            id: lastCard
            visible: lab.results.length > 0
            readonly property var last: lab.results.length > 0 ? lab.results[0] : ({})
            title: Tr.ailab_last.arg(lastCard.last.model || "")
            subtitle: lastCard.last.date || ""
            glyph: "✓"
            RowLayout {
                Layout.fillWidth: true
                Stat { value: lastCard.last.tokens_per_s !== undefined ? String(lastCard.last.tokens_per_s) : ""; label: Tr.ailab_gen_tps }
                Stat { value: lastCard.last.prompt_tokens_per_s ? String(lastCard.last.prompt_tokens_per_s) : "—"; label: Tr.ailab_prompt_tps }
                Stat { value: String(lastCard.last.tokens || 0); label: Tr.ailab_tokens }
                Stat { value: lastCard.last.load_s !== undefined ? lastCard.last.load_s + " s" : ""; label: Tr.ailab_load }
            }
        }
    }

    // 3 — Résultats ------------------------------------------------------------------------------
    SfPage {
        title: Tr.ailab_results_title
        subtitle: Tr.ailab_results_sub.arg(lab.resultsFile)
        headerExtra: [
            SfButton { compact: true; text: Tr.ailab_export; enabled: lab.results.length > 0; onClicked: csvDlg.open() },
            SfButton { compact: true; variant: "ghost"; text: Tr.ailab_clear; enabled: lab.results.length > 0; onClicked: confirm.ask(Tr.ailab_clear_title, Tr.ailab_clear_text, function () { lab.clearResults() }) }
        ]
        SfCard {
            visible: lab.results.length === 0
            SfEmptyState { glyph: "⏱"; title: Tr.ailab_no_results; text: Tr.ailab_no_results_text }
        }
        SfCard {
            visible: lab.results.length > 0
            padding: 8
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 12; Layout.rightMargin: 12; Layout.bottomMargin: 6
                spacing: 12
                SfLabel { text: Tr.ailab_col_date; variant: "caption"; Layout.preferredWidth: 140 }
                SfLabel { text: Tr.ailab_col_model; variant: "caption"; Layout.fillWidth: true }
                SfLabel { text: Tr.ailab_gen_tps; variant: "caption"; Layout.preferredWidth: 110 }
                SfLabel { text: Tr.ailab_prompt_tps; variant: "caption"; Layout.preferredWidth: 110 }
                SfLabel { text: Tr.ailab_tokens; variant: "caption"; Layout.preferredWidth: 60 }
            }
            Repeater {
                model: lab.results
                Rectangle {
                    id: rr
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true
                    implicitHeight: 40
                    radius: Theme.radiusMd
                    color: index % 2 ? "transparent" : Theme.soft(Theme.text, 0.025)
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 12; anchors.rightMargin: 12
                        spacing: 12
                        SfLabel { text: rr.modelData.date; variant: "caption"; Layout.preferredWidth: 140 }
                        SfLabel { text: rr.modelData.model; font.family: Theme.mono; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                        SfLabel { text: String(rr.modelData.tokens_per_s); font.weight: Font.DemiBold; Layout.preferredWidth: 110 }
                        SfLabel { text: rr.modelData.prompt_tokens_per_s ? String(rr.modelData.prompt_tokens_per_s) : "—"; Layout.preferredWidth: 110 }
                        SfLabel { text: String(rr.modelData.tokens); Layout.preferredWidth: 60 }
                    }
                }
            }
        }
    }
}
