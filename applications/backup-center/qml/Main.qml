import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.bak_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⟲"
    queue: actions
    pages: [
        { label: Tr.bak_nav_repo, glyph: "▣", icon: "drive-harddisk" },
        { label: Tr.bak_nav_backup, glyph: "⟲", icon: "document-save" },
        { label: Tr.bak_nav_restore, glyph: "⤺", icon: "document-revert" },
        { label: Tr.bak_nav_btrfs, glyph: "❖", icon: "camera-photo" }
    ]
    readonly property bool ready: backup.resticAvailable && backup.repo !== "" && backup.hasPassword
    property string restoreId: ""

    function report(err) { if (err !== "") win.toast.show(err, "danger") }

    component ResticMissing: SfCard {
        visible: !backup.resticAvailable
        SfEmptyState { glyph: "⟲"; title: Tr.bak_no_restic; text: Tr.bak_no_restic_text }
        SfButton { Layout.alignment: Qt.AlignHCenter; variant: "primary"; text: Tr.bak_install_restic; onClicked: backup.installRestic() }
    }
    component NotReady: SfBanner {
        visible: backup.resticAvailable && !win.ready
        tone: "info"
        text: Tr.bak_not_ready
    }

    // 0 — Dépôt -----------------------------------------------------------------------------------
    SfPage {
        title: Tr.bak_repo_title
        subtitle: Tr.bak_repo_sub
        ResticMissing {}
        SfCard {
            title: Tr.bak_repo_card
            glyph: "▣"
            headerExtra: SfButton { compact: true; text: Tr.bak_choose_folder; onClicked: repoDialog.open() }
            SfInfoRow { label: Tr.bak_repo_path; value: backup.repo || Tr.bak_none; monospace: backup.repo !== "" }
            SfLabel { text: Tr.bak_repo_hint; variant: "caption"; Layout.fillWidth: true }
        }
        SfCard {
            visible: backup.repo !== ""
            title: Tr.bak_password_card
            subtitle: backup.hasPassword ? Tr.bak_password_set : Tr.bak_password_sub
            glyph: "🔑"
            headerExtra: SfButton { visible: backup.hasPassword; compact: true; variant: "ghost"; text: Tr.bak_forget; onClicked: backup.forgetPassword() }
            RowLayout {
                Layout.fillWidth: true
                SfTextField { id: pw; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: Tr.bak_password_placeholder }
                SfButton {
                    text: Tr.bak_use_password
                    enabled: pw.text !== ""
                    onClicked: { var e = backup.setPassword(pw.text, remember.checked); win.report(e); if (e === "") pw.text = "" }
                }
            }
            SfCheckBox { id: remember; text: Tr.bak_remember; enabled: backup.keyringAvailable }
            SfLabel { visible: !backup.keyringAvailable; text: Tr.bak_keyring_unavailable; variant: "caption"; Layout.fillWidth: true }
            SfBanner { tone: "warning"; text: Tr.bak_password_warning }
        }
        SfCard {
            visible: backup.resticAvailable && backup.repo !== ""
            title: Tr.bak_repo_actions
            RowLayout {
                spacing: 8
                SfButton { text: Tr.bak_init; enabled: win.ready; onClicked: win.report(backup.initRepo()) }
                SfButton { text: Tr.bak_check; enabled: win.ready; onClicked: win.report(backup.check()) }
            }
            SfLabel { text: Tr.bak_init_hint; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 1 — Sauvegarder -----------------------------------------------------------------------------
    SfPage {
        title: Tr.bak_nav_backup
        subtitle: Tr.bak_backup_sub
        ResticMissing {}
        NotReady {}
        SfCard {
            title: Tr.bak_sources
            glyph: "⟲"
            headerExtra: SfButton { compact: true; text: Tr.bak_add_folder; onClicked: sourceDialog.open() }
            SfLabel { visible: backup.sources.length === 0; text: Tr.bak_no_sources; variant: "muted" }
            Repeater {
                model: backup.sources
                RowLayout {
                    required property string modelData
                    Layout.fillWidth: true
                    SfLabel { text: modelData; font.family: Theme.mono; Layout.fillWidth: true; elide: Text.ElideMiddle }
                    SfButton { compact: true; variant: "ghost"; text: Tr.bak_remove; onClicked: backup.removeSource(modelData) }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            SfLabel { text: Tr.bak_backup_hint; variant: "caption"; Layout.fillWidth: true }
            SfButton {
                variant: "primary"
                text: Tr.bak_run_backup
                enabled: win.ready && backup.sources.length > 0
                onClicked: win.report(backup.backup())
            }
        }
        SfBanner { visible: backup.result !== ""; tone: backup.resultOk ? "success" : "danger"; text: backup.result }
    }

    // 2 — Restaurer -------------------------------------------------------------------------------
    SfPage {
        title: Tr.bak_nav_restore
        subtitle: Tr.bak_restore_sub
        headerExtra: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; enabled: win.ready && !backup.loading; onClicked: backup.listSnapshots() }
        ResticMissing {}
        NotReady {}
        SfProgress { visible: backup.loading; indeterminate: true; Layout.fillWidth: true }
        SfBanner { visible: backup.error !== ""; tone: "danger"; text: backup.error }
        SfCard {
            visible: win.ready && !backup.loading && backup.snapshots.length === 0
            SfEmptyState { glyph: "⤺"; title: Tr.bak_no_snapshots; text: Tr.bak_no_snapshots_text }
        }
        SfCard {
            visible: backup.snapshots.length > 0
            title: Tr.bak_snapshots.arg(backup.snapshots.length)
            subtitle: "$ restic snapshots"
            Repeater {
                model: backup.snapshots
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    SfLabel { text: modelData.id; font.family: Theme.mono; color: Theme.accentText }
                    SfLabel { text: modelData.time; Layout.preferredWidth: 130 }
                    SfLabel { text: modelData.paths; variant: "muted"; Layout.fillWidth: true; elide: Text.ElideMiddle }
                    SfButton { compact: true; text: Tr.bak_restore; onClicked: { win.restoreId = modelData.id; targetDialog.open() } }
                }
            }
        }
        SfLabel { text: Tr.bak_restore_hint; variant: "caption"; Layout.fillWidth: true }
    }

    // 3 — Instantanés Btrfs -----------------------------------------------------------------------
    SfPage {
        title: Tr.bak_nav_btrfs
        subtitle: Tr.bak_btrfs_sub
        headerExtra: SfButton { visible: backup.snapper.available; compact: true; variant: "ghost"; text: Tr.common_refresh; onClicked: backup.refreshSnapper() }
        SfCard {
            visible: !backup.snapper.available
            SfEmptyState { glyph: "❖"; title: Tr.common_unavailable; text: Tr.bak_no_snapper }
        }
        SfCard {
            visible: backup.snapper.available && backup.snapper.error !== ""
            title: Tr.bak_snapper_error
            SfLabel { text: backup.snapper.error; font.family: Theme.mono; Layout.fillWidth: true; wrapMode: Text.Wrap }
            SfButton { text: Tr.bak_snapper_admin; onClicked: backup.snapperAsAdmin() }
        }
        SfCard {
            visible: backup.snapper.output !== ""
            title: "snapper list"
            SfTextArea { Layout.fillWidth: true; Layout.preferredHeight: 360; monospace: true; readOnly: true; text: backup.snapper.output; accessibleName: "snapper list" }
        }
    }

    FolderDialog { id: repoDialog; onAccepted: backup.setRepo(selectedFolder.toString()) }
    FolderDialog { id: sourceDialog; onAccepted: backup.addSource(selectedFolder.toString()) }
    FolderDialog { id: targetDialog; onAccepted: win.report(backup.restore(win.restoreId, selectedFolder.toString())) }
}
