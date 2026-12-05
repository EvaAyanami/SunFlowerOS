import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.sec_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⛨"
    queue: actions
    pages: [
        { label: Tr.sec_nav_overview, glyph: "⛨", icon: "security-high" },
        { label: Tr.sec_nav_ports, glyph: "⇄", icon: "network-server" },
        { label: Tr.sec_nav_accounts, glyph: "☺", icon: "system-users" },
        { label: Tr.sec_nav_audit, glyph: "⌕", icon: "system-search" }
    ]
    readonly property var d: security.data
    readonly property bool ready: d.updates !== undefined
    readonly property bool fwActive: ready && d.firewalls.some(function (f) { return f.active })
    readonly property var cyber: modulesBridge.items.find(function (m) { return m.id === "cybersecurity" })

    component RefreshButton: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; enabled: !security.loading; onClicked: security.refresh() }

    // Carte d'état : titre, valeur, ton (success / warning / danger / neutral), commande source.
    component StatusCard: SfCard {
        id: sc
        property string value: ""
        property string tone: "neutral"
        property string source: ""
        default property alias extra: more.data
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.fillHeight: true
        RowLayout {
            Layout.fillWidth: true
            Rectangle { width: 10; height: 10; radius: 5; color: Theme.tone(sc.tone) }
            SfLabel { text: sc.value; font.weight: Font.DemiBold; Layout.fillWidth: true; wrapMode: Text.Wrap }
        }
        ColumnLayout { id: more; Layout.fillWidth: true; spacing: 8 }
        SfLabel { visible: sc.source !== ""; text: "$ " + sc.source; variant: "caption"; font.family: Theme.mono }
    }

    // 0 — Aperçu ----------------------------------------------------------------------------------
    SfPage {
        title: Tr.sec_overview_title
        subtitle: Tr.sec_overview_sub
        headerExtra: RefreshButton {}
        RowLayout {
            visible: security.loading
            spacing: 12
            SfProgress { indeterminate: true; Layout.preferredWidth: 160 }
            SfLabel { text: Tr.sec_loading; variant: "muted" }
        }
        SfBanner { visible: security.error !== ""; tone: "danger"; text: security.error }
        GridLayout {
            visible: win.ready
            Layout.fillWidth: true
            columns: 2
            columnSpacing: Theme.sp(4)
            rowSpacing: Theme.sp(4)
            StatusCard {
                title: Tr.sec_updates
                glyph: "⟳"
                source: "checkupdates"
                value: !win.ready ? "" : !win.d.updates.available ? Tr.sec_no_checkupdates
                     : win.d.updates.error !== "" ? win.d.updates.error
                     : win.d.updates.count === 0 ? Tr.sec_up_to_date : Tr.sec_updates_pending.arg(win.d.updates.count)
                tone: !win.ready || !win.d.updates.available || win.d.updates.error !== "" ? "neutral" : win.d.updates.count === 0 ? "success" : "warning"
                SfButton { visible: win.ready && win.d.updates.count > 0; compact: true; text: Tr.sec_update_now; onClicked: security.update() }
            }
            StatusCard {
                title: Tr.sec_firewall
                glyph: "▦"
                source: "systemctl is-active"
                value: !win.ready ? "" : win.d.firewalls.length === 0 ? Tr.sec_no_firewall
                     : win.d.firewalls.map(function (f) { return f.name + " : " + (f.active ? Tr.sec_active : Tr.sec_inactive) }).join(" · ")
                tone: win.fwActive ? "success" : (win.ready && win.d.firewalls.length > 0 ? "warning" : "danger")
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: win.ready ? win.d.firewalls : []
                        SfButton { required property var modelData; compact: true; text: Tr.sec_fw_details.arg(modelData.name); onClicked: security.firewallDetails(modelData.name) }
                    }
                }
            }
            StatusCard {
                title: Tr.sec_failed
                glyph: "!"
                source: "systemctl --failed"
                value: !win.ready ? "" : !win.d.systemd ? Tr.common_unavailable_here
                     : win.d.failed.length === 0 ? Tr.sec_no_failed : win.d.failed.join(", ")
                tone: !win.ready || !win.d.systemd ? "neutral" : win.d.failed.length === 0 ? "success" : "danger"
            }
            StatusCard {
                title: Tr.sec_encryption
                glyph: "🔒"
                source: "lsblk -o TYPE"
                value: !win.ready ? "" : !win.d.lsblk ? Tr.common_unavailable_here
                     : win.d.crypt.length === 0 ? Tr.sec_no_crypt : Tr.sec_crypt.arg(win.d.crypt.join(", "))
                tone: !win.ready || !win.d.lsblk ? "neutral" : win.d.crypt.length > 0 ? "success" : "warning"
            }
        }
        SfLabel { visible: win.ready; text: Tr.sec_no_score; variant: "caption"; Layout.fillWidth: true }
    }

    // 1 — Ports ouverts ---------------------------------------------------------------------------
    SfPage {
        title: Tr.sec_nav_ports
        subtitle: Tr.sec_ports_sub
        headerExtra: RefreshButton {}
        SfCard {
            visible: win.ready && win.d.ports.length === 0
            SfEmptyState { glyph: "⇄"; title: win.d.ss ? Tr.sec_no_ports : Tr.common_unavailable; text: win.d.ss ? "" : Tr.sec_no_ss }
        }
        SfCard {
            visible: win.ready && win.d.ports.length > 0
            title: Tr.sec_ports_count.arg(win.ready ? win.d.ports.length : 0)
            subtitle: "$ ss -tulpn"
            Repeater {
                model: win.ready ? win.d.ports : []
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    SfLabel { text: modelData.proto; variant: "caption"; Layout.preferredWidth: 36 }
                    SfLabel { text: modelData.local; font.family: Theme.mono; Layout.fillWidth: true; elide: Text.ElideMiddle }
                    SfLabel { text: modelData.process || "—"; variant: "muted"; Layout.preferredWidth: 160; elide: Text.ElideRight }
                    SfBadge { text: modelData.loopback ? Tr.sec_local_only : Tr.sec_exposed; tone: modelData.loopback ? "neutral" : "warning" }
                }
            }
            SfLabel { text: Tr.sec_ports_hint; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 2 — Comptes ---------------------------------------------------------------------------------
    SfPage {
        title: Tr.sec_nav_accounts
        subtitle: Tr.sec_accounts_sub
        headerExtra: RefreshButton {}
        SfCard {
            visible: win.ready
            title: Tr.sec_sudoers
            subtitle: "$ getent group wheel"
            glyph: "☺"
            SfLabel {
                Layout.fillWidth: true
                text: !win.ready ? "" : !win.d.getent ? Tr.common_unavailable_here
                    : win.d.sudoers.length === 0 ? Tr.sec_no_sudoers : win.d.sudoers.join(", ")
                font.family: win.ready && win.d.sudoers.length ? Theme.mono : font.family
            }
        }
        SfCard {
            visible: win.ready
            title: Tr.sec_last
            subtitle: "$ last -n 10"
            glyph: "◷"
            SfLabel { visible: win.ready && !win.d.lastAvailable; text: Tr.common_unavailable_here; variant: "muted" }
            SfTextArea {
                visible: win.ready && win.d.lastAvailable
                Layout.fillWidth: true
                Layout.preferredHeight: 240
                monospace: true
                readOnly: true
                text: win.ready ? win.d.last.join("\n") : ""
                accessibleName: Tr.sec_last
            }
        }
    }

    // 3 — Audit -----------------------------------------------------------------------------------
    SfPage {
        title: Tr.sec_nav_audit
        subtitle: Tr.sec_audit_sub
        SfCard {
            visible: win.ready && (!win.d.lynis || !win.d.clamscan)
            title: Tr.sec_install_title
            subtitle: win.cyber ? Tr.sec_install_sub.arg(win.cyber.repo.length) : Tr.sec_install_sub_nomod
            glyph: "▤"
            headerExtra: SfButton {
                variant: "primary"
                text: Tr.sec_install_module
                enabled: !!win.cyber
                onClicked: modulesBridge.install("cybersecurity", false)
            }
            SfLabel { visible: !!win.cyber; text: win.cyber ? win.cyber.repo.join(", ") : ""; variant: "caption"; Layout.fillWidth: true; font.family: Theme.mono }
        }
        SfCard {
            title: Tr.sec_lynis
            subtitle: Tr.sec_lynis_sub
            glyph: "⌕"
            headerExtra: SfButton {
                text: win.d.lynis ? Tr.sec_lynis_run : "lynis — " + Tr.common_unavailable_here
                enabled: win.ready && win.d.lynis
                onClicked: security.lynisAudit()
            }
        }
        SfCard {
            title: Tr.sec_clam
            subtitle: Tr.sec_clam_sub
            glyph: "✚"
            RowLayout {
                spacing: 8
                SfButton {
                    variant: "primary"
                    text: win.d.clamscan ? Tr.sec_clam_choose : "clamscan — " + Tr.common_unavailable_here
                    enabled: win.ready && win.d.clamscan
                    onClicked: clamDialog.open()
                }
                SfButton { text: Tr.sec_freshclam; enabled: win.ready && win.d.freshclam; onClicked: security.freshclam() }
            }
            SfLabel { text: Tr.sec_clam_hint; variant: "caption"; Layout.fillWidth: true }
        }
    }

    FolderDialog { id: clamDialog; onAccepted: security.clamScan(selectedFolder.toString()) }
}
