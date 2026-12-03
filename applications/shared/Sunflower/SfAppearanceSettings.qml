import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Réglages d'apparence appliqués à Plasma via sunflower_core.appearance (pont AppearanceBridge).
ColumnLayout {
    id: root
    property var bridge: null
    property var toast: null
    property bool showTheme: true
    property bool showDock: true
    property bool showMotion: true
    Layout.fillWidth: true
    spacing: Theme.sp(4)

    property string theme: bridge && bridge.plasmaTheme !== "" ? bridge.plasmaTheme
                          : (Native.scheme === "high_contrast" ? "high-contrast" : Native.scheme)
    property bool themeDirty: false
    property string dockEdge: "bottom"
    property bool edgeDirty: false
    property int dockSize: 56
    property bool sizeDirty: false
    property bool autohide: false
    property bool autohideDirty: false
    property bool reduce: Native.reduceMotion
    property bool reduceDirty: false
    readonly property bool dirty: themeDirty || edgeDirty || sizeDirty || autohideDirty || reduceDirty
    property bool showCommands: false

    function args() {
        return [themeDirty ? theme : "", edgeDirty ? dockEdge : "", sizeDirty ? dockSize : 0,
                autohideDirty ? autohide : undefined, reduceDirty ? reduce : undefined]
    }

    Connections {
        target: root.bridge
        function onApplied(ok, msg) {
            if (!root.visible) return
            if (root.toast) root.toast.show(msg, ok ? "success" : "danger")
            if (ok) { root.themeDirty = root.edgeDirty = root.sizeDirty = root.autohideDirty = root.reduceDirty = false }
        }
    }

    SfBanner {
        visible: root.bridge && !root.bridge.available
        tone: "warning"
        text: root.bridge ? Tr.appearance_unavailable.arg(root.bridge.missingTools) : ""
    }

    SfCard {
        visible: root.showTheme
        title: Tr.appearance_theme_title
        subtitle: Tr.appearance_theme_sub
        glyph: "◐"
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.sp(4)
            Repeater {
                model: [{ value: "light", label: Tr.theme_light, key: "light" },
                        { value: "dark", label: Tr.theme_dark, key: "dark" },
                        { value: "high-contrast", label: Tr.theme_hc, key: "high_contrast" }]
                AbstractButton {
                    id: tile
                    required property var modelData
                    readonly property bool active: root.theme === modelData.value
                    readonly property var pal: Native.palettes[modelData.key]
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: 128
                    hoverEnabled: true
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.label
                    Accessible.checked: active
                    onClicked: {
                        root.theme = modelData.value; root.themeDirty = true
                        if (root.bridge) root.bridge.previewTheme(modelData.value)
                    }
                    contentItem: ColumnLayout {
                        spacing: 8
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 88
                            radius: Theme.radiusMd
                            color: tile.pal.bg
                            border.width: tile.active ? 3 : 1
                            border.color: tile.active ? Theme.accent : (tile.visualFocus ? Theme.focus : Theme.border)
                            Rectangle { x: 10; y: 10; width: parent.width * 0.28; height: parent.height - 20; radius: 6; color: tile.pal.surface_alt }
                            Rectangle {
                                x: parent.width * 0.28 + 18; y: 10; width: parent.width - x - 10; height: 30; radius: 6; color: tile.pal.surface
                                border.width: 1; border.color: tile.pal.border
                                Rectangle { x: 8; y: 8; width: parent.width * 0.5; height: 5; radius: 2; color: tile.pal.text }
                                Rectangle { x: 8; y: 18; width: parent.width * 0.35; height: 4; radius: 2; color: tile.pal.text_muted }
                            }
                            Rectangle { x: parent.width * 0.28 + 18; y: 48; width: 44; height: 16; radius: 8; color: tile.pal.accent }
                        }
                        RowLayout {
                            Layout.alignment: Qt.AlignHCenter
                            spacing: 6
                            Rectangle {
                                width: 16; height: 16; radius: 8
                                color: tile.active ? Theme.accent : "transparent"
                                border.width: 2; border.color: tile.active ? Theme.accent : Theme.border
                                Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: Theme.accentFg; visible: tile.active }
                            }
                            SfLabel { text: tile.modelData.label; font.weight: tile.active ? Font.DemiBold : Font.Normal }
                        }
                    }
                    background: Rectangle { radius: Theme.radiusLg; color: tile.hovered ? Theme.hover : "transparent" }
                }
            }
        }
    }

    SfCard {
        visible: root.showDock
        title: Tr.appearance_dock_title
        subtitle: Tr.appearance_dock_sub
        glyph: "▭"
        RowLayout {
            Layout.fillWidth: true
            SfLabel { text: Tr.appearance_dock_position; Layout.fillWidth: true }
            SfSegmented {
                accessibleName: Tr.appearance_dock_position
                value: root.dockEdge
                model: [{ value: "left", label: Tr.dock_left }, { value: "bottom", label: Tr.dock_bottom },
                        { value: "right", label: Tr.dock_right }]
                onSelected: function (v) { root.dockEdge = v; root.edgeDirty = true }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            SfLabel { text: Tr.appearance_dock_size; Layout.fillWidth: true }
            SfSlider {
                Layout.preferredWidth: 260
                accessibleName: Tr.appearance_dock_size
                from: 32; to: 128; stepSize: 4
                value: root.dockSize
                onMoved: { root.dockSize = value; root.sizeDirty = true }
            }
            SfLabel { text: Tr.unit_px.arg(root.dockSize); variant: "muted"; Layout.preferredWidth: 56 }
        }
        SfSwitch {
            text: Tr.appearance_dock_autohide
            description: Tr.appearance_dock_autohide_desc
            checked: root.autohide
            onToggled: { root.autohide = checked; root.autohideDirty = true }
        }
    }

    SfCard {
        visible: root.showMotion
        title: Tr.appearance_motion_title
        glyph: "◎"
        SfSwitch {
            text: Tr.appearance_reduce_motion
            description: Tr.appearance_reduce_motion_desc
            checked: root.reduce
            onToggled: { root.reduce = checked; root.reduceDirty = true; Native.reduceMotion = checked }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        SfButton {
            variant: "ghost"
            text: root.showCommands ? Tr.appearance_hide_commands : Tr.appearance_show_commands
            enabled: root.dirty
            onClicked: root.showCommands = !root.showCommands
        }
        Item { Layout.fillWidth: true }
        SfProgress { visible: root.bridge && root.bridge.busy; indeterminate: true; Layout.preferredWidth: 120 }
        SfButton {
            variant: "primary"
            text: Tr.appearance_apply
            enabled: root.dirty && root.bridge && root.bridge.available && !root.bridge.busy
            onClicked: { var a = root.args(); root.bridge.apply(a[0], a[1], a[2], a[3], a[4]) }
        }
    }
    SfTextArea {
        visible: root.showCommands && root.dirty
        Layout.fillWidth: true
        Layout.preferredHeight: 110
        monospace: true
        readOnly: true
        accessibleName: Tr.appearance_show_commands
        text: { var a = root.args(); return root.bridge ? root.bridge.commandText(a[0], a[1], a[2], a[3], a[4]) : "" }
    }
}
