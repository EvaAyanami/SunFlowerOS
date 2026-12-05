import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.virt_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "▤"
    queue: actions
    pages: [
        { label: Tr.virt_nav_status, glyph: "✓", icon: "cpu" },
        { label: Tr.virt_nav_vms, glyph: "▤", icon: "computer" },
        { label: Tr.virt_nav_new, glyph: "+", icon: "list-add" }
    ]
    readonly property var d: virt.data
    readonly property bool ready: d.vms !== undefined
    readonly property bool kvmOk: ready && d.kvmDev && d.kvmAccess
    readonly property var mod: modulesBridge.items.find(function (m) { return m.id === "virtualization" })
    property string isoUrl: ""

    function report(err) { if (err !== "") win.toast.show(err, "danger") }

    component Amount: RowLayout {
        property alias from: sl.from
        property alias to: sl.to
        property alias step: sl.stepSize
        property alias value: sl.value
        property string unit: ""
        property string label: ""
        Layout.fillWidth: true
        SfSlider { id: sl; Layout.fillWidth: true; accessibleName: parent.label; snapMode: Slider.SnapAlways }
        SfLabel { text: Math.round(sl.value) + (parent.unit ? " " + parent.unit : ""); variant: "muted"; Layout.preferredWidth: 80; horizontalAlignment: Text.AlignRight }
    }
    component RefreshButton: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; enabled: !virt.loading; onClicked: virt.refresh() }
    component Check: RowLayout {
        property string label: ""
        property string value: ""
        property string tone: "neutral"
        Layout.fillWidth: true
        spacing: 10
        Rectangle { width: 10; height: 10; radius: 5; color: Theme.tone(parent.tone) }
        SfLabel { text: parent.label; Layout.preferredWidth: 220 }
        SfLabel { text: parent.value; variant: "muted"; Layout.fillWidth: true; wrapMode: Text.Wrap }
    }

    // 0 — État ------------------------------------------------------------------------------------
    SfPage {
        title: Tr.virt_status_title
        subtitle: Tr.virt_status_sub
        headerExtra: RefreshButton {}
        SfProgress { visible: virt.loading; indeterminate: true; Layout.fillWidth: true }
        SfBanner { visible: virt.error !== ""; tone: "danger"; text: virt.error }
        SfCard {
            visible: win.ready
            title: Tr.virt_kvm
            glyph: "✓"
            Check {
                label: Tr.virt_cpu_flag
                value: !win.ready ? "" : !win.d.cpuinfo ? Tr.common_unavailable_here : win.d.cpuFlag === "vmx" ? "Intel VT-x (vmx)" : win.d.cpuFlag === "svm" ? "AMD-V (svm)" : Tr.virt_no_flag
                tone: !win.ready || !win.d.cpuinfo ? "neutral" : win.d.cpuFlag !== "" ? "success" : "danger"
            }
            Check {
                label: "/dev/kvm"
                value: !win.ready ? "" : !win.d.kvmDev ? Tr.virt_no_kvm_dev : win.d.kvmAccess ? Tr.virt_kvm_ok : Tr.virt_kvm_noaccess
                tone: win.kvmOk ? "success" : (win.ready && win.d.kvmDev ? "warning" : "danger")
            }
            Check {
                visible: win.ready && win.d.guest !== ""
                label: Tr.virt_guest
                value: win.ready ? Tr.virt_guest_text.arg(win.d.guest) : ""
                tone: "warning"
            }
        }
        SfCard {
            visible: win.ready
            title: "libvirt"
            subtitle: "$ virsh -c qemu:///system list --all"
            glyph: "▤"
            Check {
                label: "virsh"
                value: !win.ready ? "" : !win.d.virsh ? Tr.virt_no_virsh : win.d.virshError !== "" ? win.d.virshError : Tr.virt_virsh_ok.arg(win.d.vms.length)
                tone: win.ready && win.d.virsh && win.d.virshError === "" ? "success" : "danger"
            }
            Check { label: "virt-install"; value: win.ready && win.d.virtInstall ? Tr.virt_present : Tr.common_unavailable_here; tone: win.ready && win.d.virtInstall ? "success" : "neutral" }
            Check { label: Tr.virt_ovmf; value: win.ready && win.d.ovmf ? Tr.virt_present : Tr.virt_no_ovmf; tone: win.ready && win.d.ovmf ? "success" : "neutral" }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                SfButton { visible: win.ready && win.d.virsh && win.d.virshError !== ""; text: Tr.virt_start_libvirt; onClicked: virt.startLibvirt() }
                SfButton { visible: !!win.mod && win.ready && (!win.d.virsh || !win.d.virtInstall); variant: "primary"; text: Tr.virt_install_module; onClicked: modulesBridge.install("virtualization", false) }
                SfButton { visible: win.ready && win.d.virtManager; text: Tr.virt_open_manager; onClicked: if (!virt.openManager()) win.toast.show(Tr.virt_open_failed, "danger") }
            }
            SfLabel { text: Tr.virt_group_hint; variant: "caption"; Layout.fillWidth: true }
        }
    }

    // 1 — Machines --------------------------------------------------------------------------------
    SfPage {
        title: Tr.virt_nav_vms
        subtitle: Tr.virt_vms_sub
        headerExtra: [RefreshButton {}, SfButton { visible: win.ready && win.d.virtManager; compact: true; text: Tr.virt_open_manager; onClicked: virt.openManager() }]
        SfCard {
            visible: win.ready && win.d.vms.length === 0
            SfEmptyState {
                glyph: "▤"
                title: win.d.virsh && win.d.virshError === "" ? Tr.virt_no_vms : Tr.common_unavailable
                text: win.d.virsh && win.d.virshError === "" ? Tr.virt_no_vms_text : Tr.virt_see_status
            }
        }
        Repeater {
            model: win.ready ? win.d.vms : []
            SfCard {
                id: vc
                required property var modelData
                readonly property var snaps: virt.snapshots[modelData.name]
                title: modelData.name
                glyph: "▤"
                headerExtra: SfBadge { text: ({ "running": Tr.virt_state_running, "shut off": Tr.virt_state_off, "paused": Tr.virt_state_paused })[vc.modelData.state] || vc.modelData.state; tone: vc.modelData.running ? "success" : "neutral" }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    SfButton { visible: !vc.modelData.running; variant: "primary"; text: Tr.virt_start; onClicked: virt.act("start", vc.modelData.name) }
                    SfButton { visible: vc.modelData.running; text: Tr.virt_shutdown; onClicked: virt.act("shutdown", vc.modelData.name) }
                    SfButton {
                        visible: vc.modelData.running
                        variant: "ghost"
                        text: Tr.virt_destroy
                        onClicked: confirm.ask(Tr.virt_destroy_q.arg(vc.modelData.name), Tr.virt_destroy_text, function () { virt.act("destroy", vc.modelData.name) })
                    }
                    SfButton { variant: "ghost"; text: Tr.virt_snapshots; onClicked: virt.listSnapshots(vc.modelData.name) }
                }
                ColumnLayout {
                    visible: vc.snaps !== undefined
                    Layout.fillWidth: true
                    spacing: 8
                    SfLabel { text: vc.snaps && vc.snaps.length ? vc.snaps.join(" · ") : Tr.virt_no_snapshots; variant: "muted"; font.family: Theme.mono; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    RowLayout {
                        Layout.fillWidth: true
                        SfTextField { id: snapName; Layout.fillWidth: true; placeholderText: Tr.virt_snap_placeholder; monospace: true }
                        SfButton { text: Tr.virt_snap_create; enabled: snapName.text.trim() !== ""; onClicked: { var e = virt.createSnapshot(vc.modelData.name, snapName.text); win.report(e); if (e === "") snapName.text = "" } }
                    }
                }
            }
        }
    }

    // 2 — Nouvelle machine ------------------------------------------------------------------------
    SfPage {
        title: Tr.virt_nav_new
        subtitle: Tr.virt_new_sub
        SfBanner { tone: "info"; text: Tr.virt_no_iso }
        SfCard {
            title: Tr.virt_new_card
            glyph: "+"
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 16
                rowSpacing: 10
                SfLabel { text: Tr.virt_name; variant: "muted" }
                SfTextField { id: vmName; Layout.fillWidth: true; placeholderText: "debian-13"; monospace: true }
                SfLabel { text: Tr.virt_iso; variant: "muted" }
                RowLayout {
                    Layout.fillWidth: true
                    SfLabel { text: win.isoUrl !== "" ? decodeURIComponent(win.isoUrl.replace("file://", "")) : Tr.virt_no_iso_chosen; Layout.fillWidth: true; elide: Text.ElideMiddle; font.family: win.isoUrl !== "" ? Theme.mono : font.family }
                    SfButton { compact: true; text: Tr.virt_choose_iso; onClicked: isoDialog.open() }
                }
                SfLabel { text: Tr.virt_ram; variant: "muted" }
                Amount { id: ram; from: 1024; to: 32768; step: 1024; value: 4096; unit: Tr.virt_unit_mib; label: Tr.virt_ram }
                SfLabel { text: Tr.virt_cpus; variant: "muted" }
                Amount { id: cpus; from: 1; to: 16; step: 1; value: 2; unit: ""; label: Tr.virt_cpus }
                SfLabel { text: Tr.virt_disk; variant: "muted" }
                Amount { id: disk; from: 8; to: 512; step: 8; value: 40; unit: Tr.virt_unit_gb; label: Tr.virt_disk }
            }
            SfSwitch { id: uefi; text: Tr.virt_uefi; description: win.ready && !win.d.ovmf ? Tr.virt_uefi_no_ovmf : Tr.virt_uefi_desc; checked: true }
            RowLayout {
                Layout.fillWidth: true
                SfLabel { text: Tr.virt_create_hint; variant: "caption"; Layout.fillWidth: true }
                SfButton {
                    variant: "primary"
                    text: win.ready && win.d.virtInstall ? Tr.virt_create : "virt-install — " + Tr.common_unavailable_here
                    enabled: win.ready && win.d.virtInstall && vmName.text.trim() !== "" && win.isoUrl !== ""
                    onClicked: win.report(virt.createVm(vmName.text, win.isoUrl, Math.round(ram.value), Math.round(cpus.value), Math.round(disk.value), uefi.checked))
                }
            }
        }
    }

    SfConfirm { id: confirm; confirmText: Tr.virt_destroy }
    FileDialog { id: isoDialog; nameFilters: [Tr.virt_iso_filter]; onAccepted: win.isoUrl = selectedFile.toString() }
}
