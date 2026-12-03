import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower.Native

// Montre la commande EXACTE avant toute action système, puis l'exécution avec journal en direct.
// queue : ActionQueue (Python) — états idle / pending / running / done / failed.
Popup {
    id: root
    property var queue: null
    readonly property string st: queue ? queue.state : "idle"
    readonly property var cmds: queue ? queue.commands : []
    readonly property bool hasAur: cmds.some(function (c) { return c.program === "paru" || c.program === "yay" })
    visible: st !== "idle"
    modal: true
    focus: true
    closePolicy: Popup.NoAutoClose
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(680, (parent ? parent.width : 800) - 64)
    height: Math.min(implicitHeight, (parent ? parent.height : 700) - 64)
    padding: 24

    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.durFast } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.durFast } }
    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, Theme.dark ? 0.55 : 0.35) }
    background: Item {
        SfShadow { anchors.fill: parent; radius: Theme.radiusXl; elevation: 3 }
        Rectangle {
            anchors.fill: parent
            radius: Theme.radiusXl
            color: Theme.surface
            border.width: Theme.borderWidth
            border.color: Theme.border
        }
    }

    Connections {
        target: root.queue
        function onLogAppended() { logView.textArea.cursorPosition = logView.textArea.length }
    }

    contentItem: ColumnLayout {
        spacing: 16
        Keys.onEscapePressed: if (root.st !== "running") root.queue.cancel()
        RowLayout {
            spacing: 12
            Rectangle {
                width: 40; height: 40; radius: 12
                color: root.st === "failed" ? Theme.soft(Theme.danger, 0.15)
                     : root.st === "done" ? Theme.soft(Theme.success, 0.15) : Theme.accentSoft
                Text {
                    anchors.centerIn: parent
                    font.pixelSize: 18
                    text: root.st === "failed" ? "✕" : root.st === "done" ? "✓" : (root.queue && root.queue.hasPrivileged ? "🔒" : "›_")
                    color: root.st === "failed" ? Theme.danger : root.st === "done" ? Theme.success : Theme.accentText
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                SfLabel { text: root.queue ? root.queue.title : ""; variant: "title"; Layout.fillWidth: true }
                SfLabel {
                    Layout.fillWidth: true
                    variant: "muted"
                    text: root.st === "pending" ? (root.queue.hasPrivileged ? Tr.preview_intro_privileged : Tr.preview_intro)
                        : root.st === "running" ? Tr.preview_running.arg(root.queue.currentIndex + 1).arg(root.queue.count)
                        : (root.queue ? root.queue.message : "")
                }
            }
        }

        ScrollView {
            visible: root.st === "pending"
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(cmdCol.implicitHeight, 320)
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                id: cmdCol
                width: parent.width
                spacing: 10
                Repeater {
                    model: root.cmds
                    Rectangle {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        implicitHeight: cc.implicitHeight + 24
                        radius: Theme.radiusMd
                        color: Theme.surfaceAlt
                        border.width: Theme.borderWidth
                        border.color: modelData.available ? Theme.border : Theme.danger
                        ColumnLayout {
                            id: cc
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            RowLayout {
                                spacing: 8
                                SfLabel { text: (index + 1) + ". " + modelData.why; Layout.fillWidth: true; font.weight: Font.Medium }
                                SfBadge { visible: modelData.privileged; provenance: "privileged"; text: Tr.preview_admin }
                                SfBadge { visible: !modelData.available; tone: "danger"; text: Tr.common_unavailable }
                            }
                            TextEdit {
                                Layout.fillWidth: true
                                text: modelData.text
                                readOnly: true
                                selectByMouse: true
                                wrapMode: TextEdit.WrapAnywhere
                                color: Theme.text
                                selectionColor: Theme.selection
                                font.family: Theme.mono
                                font.pixelSize: Theme.fSmall
                                Accessible.name: Tr.preview_command_a11y.arg(modelData.text)
                            }
                        }
                    }
                }
            }
        }

        SfLabel {
            visible: root.st === "pending" && root.queue && !root.queue.canConfirm
            Layout.fillWidth: true
            color: Theme.danger
            text: root.queue ? Tr.preview_missing.arg(root.queue.missingPrograms) : ""
        }
        SfLabel {
            visible: root.st === "pending" && root.hasAur
            Layout.fillWidth: true
            color: Theme.warning
            text: Tr.preview_aur_warning
        }

        SfProgress {
            visible: root.st === "running"
            Layout.fillWidth: true
            indeterminate: true
        }
        SfTextArea {
            id: logView
            visible: root.st !== "pending"
            Layout.fillWidth: true
            Layout.preferredHeight: 220
            monospace: true
            readOnly: true
            text: root.queue ? root.queue.log : ""
            accessibleName: Tr.preview_log
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Item { Layout.fillWidth: true }
            SfButton {
                visible: root.st === "pending" || root.st === "running"
                text: root.st === "running" ? Tr.preview_stop : Tr.common_cancel
                onClicked: root.queue.cancel()
            }
            SfButton {
                visible: root.st === "pending"
                variant: "primary"
                text: root.queue && root.queue.hasPrivileged ? Tr.preview_confirm_admin : Tr.preview_confirm
                enabled: root.queue && root.queue.canConfirm
                onClicked: root.queue.confirm()
            }
            SfButton {
                visible: root.st === "done" || root.st === "failed"
                variant: "primary"
                text: Tr.common_close
                onClicked: root.queue.close()
            }
        }
    }
}
