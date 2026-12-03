import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_toolbox
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⚒"
    queue: actions
    pages: [
        { label: Tr.tool_nav_base, glyph: "#", header: Tr.tool_nav_header_data },
        { label: Tr.tool_nav_encode, glyph: "⇄" },
        { label: Tr.tool_nav_json, glyph: "{}" },
        { label: Tr.tool_nav_diff, glyph: "±" },
        { label: Tr.tool_nav_hash, glyph: "⌗", header: Tr.tool_nav_header_security },
        { label: Tr.tool_nav_password, glyph: "✱" },
        { label: Tr.tool_nav_units, glyph: "⚖", header: Tr.tool_nav_header_other },
        { label: Tr.tool_nav_qr, glyph: "▦" }
    ]

    function copy(t) { tools.copy(t); win.toast.show(Tr.common_copied, "success") }

    component ResultRow: RowLayout {
        property string label: ""
        property string value: ""
        Layout.fillWidth: true
        spacing: 12
        SfLabel { text: parent.label; variant: "muted"; Layout.preferredWidth: 110 }
        SfTextField { Layout.fillWidth: true; readOnly: true; monospace: true; text: parent.value; Accessible.name: parent.label }
        SfButton { compact: true; text: Tr.common_copy; enabled: parent.value !== ""; onClicked: win.copy(parent.value) }
    }

    // 0 — Bases numériques --------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_base
        subtitle: Tr.tool_base_sub
        SfCard {
            id: baseCard
            property var res: tools.convertBase(baseIn.text, Number(baseSel.value))
            RowLayout {
                Layout.fillWidth: true
                SfTextField { id: baseIn; Layout.fillWidth: true; monospace: true; placeholderText: Tr.tool_base_input; text: "255" }
                SfSegmented {
                    id: baseSel
                    accessibleName: Tr.tool_base_from
                    value: "10"
                    model: [{ value: "2", label: "2" }, { value: "8", label: "8" }, { value: "10", label: "10" }, { value: "16", label: "16" }]
                }
            }
            SfLabel { visible: baseIn.text !== "" && !baseCard.res.ok; text: baseCard.res.error; color: Theme.danger }
            ResultRow { label: Tr.tool_base_bin; value: baseCard.res.ok ? baseCard.res.result.bin : "" }
            ResultRow { label: Tr.tool_base_oct; value: baseCard.res.ok ? baseCard.res.result.oct : "" }
            ResultRow { label: Tr.tool_base_dec; value: baseCard.res.ok ? baseCard.res.result.dec : "" }
            ResultRow { label: Tr.tool_base_hex; value: baseCard.res.ok ? baseCard.res.result.hex : "" }
        }
    }

    // 1 — Hex / Base64 -----------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_encode
        subtitle: Tr.tool_encode_sub
        SfCard {
            id: encCard
            property var res: tools.encode(encMode.value, encIn.text, urlSafe.checked)
            RowLayout {
                Layout.fillWidth: true
                SfSegmented {
                    id: encMode
                    accessibleName: Tr.tool_encode_mode
                    value: "b64-enc"
                    model: [{ value: "b64-enc", label: Tr.tool_b64_enc }, { value: "b64-dec", label: Tr.tool_b64_dec },
                            { value: "hex-enc", label: Tr.tool_hex_enc }, { value: "hex-dec", label: Tr.tool_hex_dec }]
                }
                Item { Layout.fillWidth: true }
                SfCheckBox { id: urlSafe; text: Tr.tool_urlsafe; visible: encMode.value.indexOf("b64") === 0 }
            }
            SfTextArea { id: encIn; Layout.fillWidth: true; placeholderText: Tr.tool_input; text: "Bonjour Sunflower 🌻"; monospace: true }
            SfLabel { visible: encIn.text !== "" && !encCard.res.ok; text: encCard.res.error; color: Theme.danger; Layout.fillWidth: true }
            SfTextArea { Layout.fillWidth: true; readOnly: true; monospace: true; text: encCard.res.ok ? encCard.res.result : ""; accessibleName: Tr.tool_output }
            SfButton { compact: true; text: Tr.common_copy; enabled: encCard.res.ok && encCard.res.result !== ""; onClicked: win.copy(encCard.res.result) }
        }
    }

    // 2 — JSON -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_json
        subtitle: Tr.tool_json_sub
        SfCard {
            id: jsonCard
            property var res: ({ ok: true, result: "", error: "" })
            function run(indent) { res = tools.jsonFormat(jsonIn.text, indent, sortKeys.checked) }
            SfTextArea { id: jsonIn; Layout.fillWidth: true; Layout.preferredHeight: 180; monospace: true; placeholderText: Tr.tool_json_placeholder; text: "{\"nom\": \"Sunflower\", \"version\": 1, \"modules\": [\"gaming\", \"ai-local\"]}" }
            RowLayout {
                SfButton { variant: "primary"; text: Tr.tool_json_format; onClicked: jsonCard.run(2) }
                SfButton { text: Tr.tool_json_minify; onClicked: jsonCard.run(0) }
                SfCheckBox { id: sortKeys; text: Tr.tool_json_sort }
                Item { Layout.fillWidth: true }
                SfBadge {
                    visible: jsonCard.res.result !== "" || !jsonCard.res.ok
                    text: jsonCard.res.ok ? Tr.tool_json_valid : Tr.tool_json_invalid
                    tone: jsonCard.res.ok ? "success" : "danger"
                }
            }
            SfLabel { visible: !jsonCard.res.ok; text: jsonCard.res.error; color: Theme.danger; Layout.fillWidth: true }
            SfTextArea { Layout.fillWidth: true; Layout.preferredHeight: 200; readOnly: true; monospace: true; text: jsonCard.res.result; accessibleName: Tr.tool_output }
            SfButton { compact: true; text: Tr.common_copy; enabled: jsonCard.res.result !== ""; onClicked: win.copy(jsonCard.res.result) }
        }
    }

    // 3 — Diff -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_diff
        subtitle: Tr.tool_diff_sub
        maxWidth: 1100
        SfCard {
            id: diffCard
            property var res: tools.diff(diffA.text, diffB.text)
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                SfTextArea { id: diffA; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: 160; monospace: true; placeholderText: Tr.tool_diff_a; text: "ligne un\nligne deux\nligne trois" }
                SfTextArea { id: diffB; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: 160; monospace: true; placeholderText: Tr.tool_diff_b; text: "ligne un\nligne 2\nligne trois\nligne quatre" }
            }
            SfLabel { text: diffCard.res.identical ? Tr.tool_diff_identical : Tr.tool_diff_ratio.arg(diffCard.res.ratio); variant: "muted" }
            Rectangle {
                visible: !diffCard.res.identical
                Layout.fillWidth: true
                implicitHeight: diffCol.implicitHeight + 16
                radius: Theme.radiusMd
                color: Theme.surfaceAlt
                Column {
                    id: diffCol
                    x: 8; y: 8
                    width: parent.width - 16
                    Repeater {
                        model: diffCard.res.lines
                        Rectangle {
                            required property var modelData
                            width: diffCol.width
                            height: dl.implicitHeight + 2
                            color: modelData.kind === "add" ? Theme.soft(Theme.success, 0.15)
                                 : modelData.kind === "del" ? Theme.soft(Theme.danger, 0.15) : "transparent"
                            Text {
                                id: dl
                                x: 6
                                width: parent.width - 12
                                text: modelData.text
                                wrapMode: Text.WrapAnywhere
                                font.family: Theme.mono
                                font.pixelSize: Theme.fSmall
                                color: modelData.kind === "hunk" || modelData.kind === "file" ? Theme.info
                                     : modelData.kind === "add" ? Theme.success : modelData.kind === "del" ? Theme.danger : Theme.text
                            }
                        }
                    }
                }
            }
        }
    }

    // 4 — Empreintes -------------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_hash
        subtitle: Tr.tool_hash_sub
        SfCard {
            id: hashCard
            property string fileResult: ""
            property string filePath: ""
            property bool fileBusy: false
            readonly property string textResult: tools.hashText(hashIn.text, algo.currentText)
            readonly property string current: hashSrc.value === "text" ? textResult : fileResult
            Connections {
                target: tools
                function onFileHashed(r) {
                    hashCard.fileBusy = false
                    hashCard.filePath = r.path
                    hashCard.fileResult = r.ok ? r.result : ""
                    if (!r.ok) win.toast.show(r.error, "danger")
                }
            }
            RowLayout {
                Layout.fillWidth: true
                SfSegmented {
                    id: hashSrc
                    accessibleName: Tr.tool_hash_source
                    value: "text"
                    model: [{ value: "text", label: Tr.tool_hash_text }, { value: "file", label: Tr.tool_hash_file }]
                }
                Item { Layout.fillWidth: true }
                SfComboBox { id: algo; model: tools.hashAlgos; currentIndex: 2; Layout.preferredWidth: 150 }
            }
            SfTextArea { id: hashIn; visible: hashSrc.value === "text"; Layout.fillWidth: true; Layout.preferredHeight: 90; placeholderText: Tr.tool_input; text: "Sunflower OS" }
            RowLayout {
                visible: hashSrc.value === "file"
                Layout.fillWidth: true
                SfButton { text: Tr.tool_hash_choose; onClicked: fileDlg.open() }
                SfLabel { text: hashCard.filePath || Tr.tool_hash_nofile; variant: "muted"; Layout.fillWidth: true; elide: Text.ElideMiddle }
                SfProgress { visible: hashCard.fileBusy; indeterminate: true; Layout.preferredWidth: 100 }
            }
            ResultRow { label: algo.currentText; value: hashCard.current }
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                SfLabel { text: Tr.tool_hash_verify; variant: "muted"; Layout.preferredWidth: 110 }
                SfTextField { id: expected; Layout.fillWidth: true; monospace: true; placeholderText: Tr.tool_hash_expected }
                SfBadge {
                    visible: expected.text.trim() !== "" && hashCard.current !== ""
                    text: tools.verify(expected.text, hashCard.current) ? Tr.tool_hash_match : Tr.tool_hash_mismatch
                    tone: tools.verify(expected.text, hashCard.current) ? "success" : "danger"
                }
            }
            SfLabel { visible: algo.currentText === "md5" || algo.currentText === "sha1"; text: Tr.tool_hash_weak; variant: "caption"; color: Theme.warning; Layout.fillWidth: true }
        }
        FileDialog {
            id: fileDlg
            onAccepted: { hashCard.fileBusy = true; hashCard.filePath = selectedFile.toString(); tools.hashFile(selectedFile.toString(), algo.currentText) }
        }
    }

    // 5 — Mots de passe ----------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_password
        subtitle: Tr.tool_pw_sub
        SfCard {
            id: pwCard
            property var res: ({ ok: false, result: "", error: "", bits: 0 })
            function gen() { res = tools.password(pwLen.value, pwLower.checked, pwUpper.checked, pwDigits.checked, pwSymbols.checked, pwAvoid.checked) }
            Component.onCompleted: gen()
            RowLayout {
                Layout.fillWidth: true
                SfTextField { Layout.fillWidth: true; readOnly: true; monospace: true; text: pwCard.res.result; font.pixelSize: Theme.fBodyLarge; Accessible.name: Tr.tool_nav_password }
                SfButton { variant: "primary"; text: Tr.tool_pw_generate; onClicked: pwCard.gen() }
                SfButton { text: Tr.common_copy; enabled: pwCard.res.ok; onClicked: win.copy(pwCard.res.result) }
            }
            SfLabel { visible: !pwCard.res.ok && pwCard.res.error !== ""; text: pwCard.res.error; color: Theme.danger }
            RowLayout {
                Layout.fillWidth: true
                SfLabel { text: Tr.tool_pw_length; Layout.preferredWidth: 110 }
                SfSlider { id: pwLen; Layout.fillWidth: true; from: 8; to: 64; stepSize: 1; value: 20; accessibleName: Tr.tool_pw_length; onMoved: pwCard.gen() }
                SfLabel { text: pwLen.value; Layout.preferredWidth: 30 }
            }
            Flow {
                Layout.fillWidth: true
                spacing: 16
                SfCheckBox { id: pwLower; text: "a–z"; checked: true; onToggled: pwCard.gen() }
                SfCheckBox { id: pwUpper; text: "A–Z"; checked: true; onToggled: pwCard.gen() }
                SfCheckBox { id: pwDigits; text: "0–9"; checked: true; onToggled: pwCard.gen() }
                SfCheckBox { id: pwSymbols; text: "!#$…"; checked: true; onToggled: pwCard.gen() }
                SfCheckBox { id: pwAvoid; text: Tr.tool_pw_avoid; onToggled: pwCard.gen() }
            }
            SfBadge {
                text: Tr.tool_pw_entropy.arg(pwCard.res.bits)
                tone: pwCard.res.bits >= 100 ? "success" : pwCard.res.bits >= 70 ? "info" : "warning"
            }
            SfLabel { text: Tr.tool_pw_note; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 6 — Unités -----------------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_units
        subtitle: Tr.tool_units_sub
        SfCard {
            id: unitCard
            readonly property var cats: [{ value: "length", label: Tr.tool_unit_length }, { value: "mass", label: Tr.tool_unit_mass },
                                         { value: "temperature", label: Tr.tool_unit_temp }, { value: "data", label: Tr.tool_unit_data },
                                         { value: "speed", label: Tr.tool_unit_speed }, { value: "time", label: Tr.tool_unit_time }]
            readonly property var list: tools.units[unitCat.value] || []
            property var res: tools.convertUnit(unitIn.text, unitCat.value, unitFrom.currentText, unitTo.currentText)
            SfSegmented { id: unitCat; accessibleName: Tr.tool_nav_units; value: "length"; model: unitCard.cats }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                SfTextField { id: unitIn; Layout.fillWidth: true; text: "1"; monospace: true; placeholderText: Tr.tool_unit_value }
                SfComboBox { id: unitFrom; model: unitCard.list; Layout.preferredWidth: 110 }
                SfLabel { text: "→" }
                SfComboBox { id: unitTo; model: unitCard.list; currentIndex: Math.min(1, unitCard.list.length - 1); Layout.preferredWidth: 110 }
            }
            SfLabel {
                text: unitCard.res.ok ? unitIn.text + " " + unitFrom.currentText + " = " + unitCard.res.result + " " + unitTo.currentText : unitCard.res.error
                color: unitCard.res.ok ? Theme.text : Theme.danger
                font.pixelSize: Theme.fTitle
                font.weight: Font.DemiBold
            }
            SfLabel { visible: unitCat.value === "data"; text: Tr.tool_unit_data_note; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 7 — QR code ----------------------------------------------------------------------------------
    SfPage {
        title: Tr.tool_nav_qr
        subtitle: Tr.tool_qr_sub
        SfCard {
            visible: !tools.qrAvailable
            SfEmptyState { glyph: "▦"; tone: "warning"; title: Tr.tool_qr_unavailable; text: Tr.tool_qr_unavailable_text }
        }
        SfCard {
            visible: tools.qrAvailable
            SfTextField { id: qrIn; Layout.fillWidth: true; placeholderText: Tr.tool_qr_placeholder; text: "https://" }
            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                width: 240; height: 240; radius: Theme.radiusMd
                color: "#FFFFFF"
                Image { anchors.fill: parent; anchors.margins: 8; source: tools.qrAvailable ? tools.qr(qrIn.text) : ""; fillMode: Image.PreserveAspectFit; smooth: false }
            }
        }
    }
}
