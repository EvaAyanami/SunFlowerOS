import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Matériel détecté + plan pilotes (sunflower_core.hw / drivers) + vérification.
ColumnLayout {
    id: root
    property var bridge: null
    property bool showPlan: true
    readonly property var info: bridge ? bridge.info : ({})
    readonly property bool ready: !!info && info.plan !== undefined
    readonly property bool detected: ready && info.detected
    Layout.fillWidth: true
    spacing: Theme.sp(4)

    RowLayout {
        visible: root.bridge && root.bridge.loading
        Layout.fillWidth: true
        spacing: 12
        SfProgress { indeterminate: true; Layout.preferredWidth: 160 }
        SfLabel { text: Tr.hw_detecting; variant: "muted" }
    }
    SfBanner { visible: root.bridge && root.bridge.error !== ""; tone: "danger"; text: root.bridge ? root.bridge.error : "" }

    SfCard {
        visible: root.ready
        title: Tr.hw_title
        subtitle: Tr.hw_sub
        glyph: "▦"
        headerExtra: SfButton { text: Tr.common_refresh; compact: true; variant: "ghost"; onClicked: root.bridge.refresh() }
        SfInfoRow { visible: root.detected; label: Tr.hw_cpu; value: root.ready ? root.info.cpu + " · " + Tr.hw_threads.arg(root.info.threads) : "" }
        SfInfoRow { visible: root.detected; label: Tr.hw_ram; value: root.ready ? root.info.ram : "" }
        SfInfoRow { visible: root.detected; label: Tr.hw_vram; value: root.ready ? root.info.vram : "" }
        SfInfoRow { visible: root.detected; label: Tr.hw_virt; value: root.ready ? root.info.virtualization : "" }
        SfEmptyState {
            visible: root.ready && !root.detected
            glyph: "?"
            title: Tr.hw_not_detected
            text: Tr.hw_not_detected_desc
        }
        Rectangle { visible: root.detected; Layout.fillWidth: true; height: 1; color: Theme.border }
        SfLabel { visible: root.detected; text: Tr.hw_gpus; variant: "muted" }
        SfEmptyState {
            visible: root.detected && root.info.gpus.length === 0
            glyph: "?"
            title: Tr.hw_no_gpu
            text: Tr.hw_no_gpu_desc
        }
        Repeater {
            model: root.ready ? root.info.gpus : []
            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 8
                Rectangle {
                    width: 34; height: 34; radius: 9
                    color: Theme.surfaceAlt
                    Text { anchors.centerIn: parent; text: "▣"; color: Theme.textMuted; font.pixelSize: 16 }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    SfLabel { text: modelData.name; font.weight: Font.Medium; Layout.fillWidth: true }
                    SfLabel { text: Tr.hw_gpu_line.arg(modelData.slot).arg(modelData.driver); variant: "caption"; Layout.fillWidth: true }
                }
                SfBadge { text: modelData.vendor.toUpperCase(); tone: "neutral" }
                SfBadge { text: modelData.kind; tone: "info" }
                SfBadge { visible: modelData.virtual; text: Tr.hw_virtual; tone: "warning" }
            }
        }
        SfBadge { visible: root.ready && root.info.hybrid; text: Tr.hw_hybrid; tone: "accent" }
    }

    SfCard {
        visible: root.ready && root.showPlan
        title: Tr.drivers_title
        subtitle: root.ready ? root.info.plan.summary : ""
        glyph: "⚙"
        headerExtra: SfBadge {
            text: root.ready ? Tr.drivers_confidence.arg(root.info.plan.confidence) : ""
            tone: root.ready && root.info.plan.confidence === "élevée" ? "success" : "warning"
        }
        Repeater {
            model: root.ready ? root.info.plan.notes : []
            SfLabel { required property var modelData; text: "•  " + modelData; Layout.fillWidth: true; variant: "muted" }
        }
        SfLabel { visible: root.ready && root.info.plan.packages.length > 0; text: Tr.drivers_packages; variant: "caption"; font.weight: Font.DemiBold }
        Flow {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: root.ready ? root.info.plan.packages : []
                SfBadge { required property var modelData; text: modelData; tone: "neutral" }
            }
        }
        SfLabel { visible: root.ready && root.info.plan.steps.length > 0; text: Tr.drivers_steps; variant: "caption"; font.weight: Font.DemiBold }
        Repeater {
            model: root.ready ? root.info.plan.steps : []
            SfLabel { required property var modelData; required property int index; text: (index + 1) + ". " + modelData; Layout.fillWidth: true }
        }
        SfBanner {
            visible: root.ready && root.info.plan.command === ""
            tone: "warning"
            text: Tr.drivers_no_command
        }
        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            SfButton {
                variant: "primary"
                glyph: "🔒"
                text: Tr.drivers_install
                enabled: root.ready && root.info.plan.command !== ""
                onClicked: root.bridge.installDrivers()
            }
        }
    }

    SfCard {
        visible: root.ready && root.info.verify.length > 0
        title: Tr.drivers_verify_title
        subtitle: Tr.drivers_verify_sub
        glyph: "✓"
        Repeater {
            model: root.ready ? root.info.verify : []
            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 10
                Text { text: modelData.ok ? "✔" : "✘"; color: modelData.ok ? Theme.success : Theme.danger; font.pixelSize: 16 }
                SfLabel { text: modelData.name; Layout.fillWidth: true }
                SfLabel { text: modelData.msg; variant: "muted" }
            }
        }
    }
}
