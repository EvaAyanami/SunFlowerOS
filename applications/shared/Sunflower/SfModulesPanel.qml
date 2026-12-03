import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Profils et modules (manifestes TOML de sunflower_core.modules), installation via sunflower_core.pkg.
ColumnLayout {
    id: root
    property var bridge: null
    property bool showProfiles: true
    property bool showModules: true
    property bool includeAur: false
    Layout.fillWidth: true
    spacing: Theme.sp(4)

    function stateBadge(s) { return s === "yes" ? Tr.modules_installed : s === "no" ? Tr.modules_not_installed : Tr.modules_state_unknown }

    RowLayout {
        visible: root.bridge && root.bridge.loading
        spacing: 12
        SfProgress { indeterminate: true; Layout.preferredWidth: 160 }
        SfLabel { text: Tr.common_loading; variant: "muted" }
    }
    SfBanner { visible: root.bridge && root.bridge.error !== ""; tone: "danger"; text: root.bridge ? root.bridge.error : "" }
    SfBanner { visible: root.bridge && !root.bridge.pacmanAvailable; tone: "warning"; text: Tr.modules_no_pacman }

    SfCard {
        SfSwitch {
            text: Tr.modules_include_aur
            description: Tr.modules_include_aur_desc
            checked: root.includeAur
            onToggled: root.includeAur = checked
        }
    }

    SfLabel { visible: root.showProfiles; text: Tr.modules_profiles; variant: "title" }
    GridLayout {
        visible: root.showProfiles
        Layout.fillWidth: true
        columns: width > 760 ? 3 : 2
        columnSpacing: Theme.sp(4)
        rowSpacing: Theme.sp(4)
        Repeater {
            model: root.bridge ? root.bridge.profiles : []
            SfCard {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.fillHeight: true
                title: modelData.name
                SfLabel { text: modelData.description; variant: "muted"; Layout.fillWidth: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 4
                    Repeater {
                        model: modelData.modules
                        SfBadge { required property var modelData; text: modelData }
                    }
                }
                Item { Layout.fillHeight: true }
                SfButton {
                    text: Tr.modules_install_profile
                    compact: true
                    onClicked: root.bridge.installProfile(modelData.id, root.includeAur)
                }
            }
        }
    }

    SfLabel { visible: root.showModules; text: Tr.modules_modules; variant: "title"; Layout.topMargin: 8 }
    Repeater {
        model: root.showModules && root.bridge ? root.bridge.items : []
        SfCard {
            required property var modelData
            Layout.fillWidth: true
            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    RowLayout {
                        spacing: 8
                        SfLabel { text: modelData.name; variant: "title" }
                        SfBadge {
                            text: root.stateBadge(modelData.installed)
                            tone: modelData.installed === "yes" ? "success" : "neutral"
                        }
                        SfBadge { visible: modelData.required; text: Tr.modules_required; tone: "accent" }
                    }
                    SfLabel { text: modelData.description; variant: "muted"; Layout.fillWidth: true }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: modelData.sources
                            SfBadge { required property var modelData; provenance: modelData.kind; text: modelData.label }
                        }
                    }
                    SfLabel {
                        visible: modelData.aur.length > 0
                        Layout.fillWidth: true
                        variant: "caption"
                        color: Theme.danger
                        text: Tr.modules_aur_list.arg(modelData.aur.join(", "))
                    }
                    Repeater {
                        model: modelData.notes
                        SfLabel { required property var modelData; text: "ℹ  " + modelData; variant: "caption"; Layout.fillWidth: true }
                    }
                }
                ColumnLayout {
                    Layout.alignment: Qt.AlignTop
                    spacing: 6
                    SfButton {
                        Layout.fillWidth: true
                        variant: modelData.installed === "yes" ? "secondary" : "primary"
                        text: modelData.installed === "yes" ? Tr.modules_reinstall : Tr.modules_install
                        compact: true
                        onClicked: root.bridge.install(modelData.id, root.includeAur)
                    }
                    SfButton {
                        Layout.fillWidth: true
                        visible: !modelData.required && modelData.installed !== "no"
                        variant: "ghost"
                        text: Tr.modules_remove
                        compact: true
                        onClicked: root.bridge.remove(modelData.id)
                    }
                }
            }
        }
    }
}
