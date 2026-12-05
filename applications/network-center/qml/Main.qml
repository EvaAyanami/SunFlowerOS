import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.net_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⇅"
    queue: actions
    pages: [
        { label: Tr.net_nav_overview, glyph: "⇅", icon: "network-wired" },
        { label: Tr.net_nav_wifi, glyph: "◠", icon: "network-wireless" },
        { label: Tr.net_nav_diag, glyph: "⌁", icon: "network-workgroup" },
        { label: Tr.net_nav_vpn, glyph: "⛓", icon: "network-vpn" }
    ]
    readonly property var d: net.data
    readonly property bool ready: d.tools !== undefined

    component RefreshButton: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; enabled: !net.loading; onClicked: net.refresh() }
    component KcmButton: SfButton {
        compact: true
        text: Tr.net_open_kcm
        enabled: net.kcmAvailable
        onClicked: if (!net.openKcm()) win.toast.show(Tr.kcm_unavailable, "warning")
    }
    component Loading: RowLayout {
        visible: net.loading
        spacing: 12
        SfProgress { indeterminate: true; Layout.preferredWidth: 160 }
        SfLabel { text: Tr.common_loading; variant: "muted" }
    }

    // 0 — Aperçu ----------------------------------------------------------------------------------
    SfPage {
        title: Tr.net_overview_title
        subtitle: Tr.net_overview_sub
        headerExtra: [RefreshButton {}, KcmButton {}]
        Loading {}
        SfBanner { visible: net.error !== ""; tone: "danger"; text: net.error }
        SfCard {
            visible: win.ready
            title: Tr.net_interfaces
            subtitle: "$ ip -j addr"
            glyph: "⇅"
            SfEmptyState { visible: !win.d.ip; glyph: "?"; title: Tr.common_unavailable; text: Tr.net_no_ip }
            Repeater {
                model: win.ready ? win.d.interfaces : []
                ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 4
                    RowLayout {
                        spacing: 8
                        SfLabel { text: modelData.name; font.weight: Font.DemiBold; font.family: Theme.mono }
                        SfBadge { text: modelData.state; tone: modelData.state === "UP" ? "success" : "neutral" }
                        SfLabel { text: modelData.mac; variant: "caption"; font.family: Theme.mono }
                    }
                    SfLabel {
                        Layout.fillWidth: true
                        text: modelData.addrs.length ? modelData.addrs.join("   ") : Tr.net_no_address
                        variant: modelData.addrs.length ? "body" : "muted"
                        font.family: Theme.mono
                        wrapMode: Text.WrapAnywhere
                    }
                }
            }
        }
        SfCard {
            visible: win.ready && win.d.ip
            title: Tr.net_routes
            subtitle: "$ ip -j route"
            glyph: "➜"
            SfLabel { visible: win.d.routes !== undefined && win.d.routes.length === 0; text: Tr.net_no_route; variant: "muted" }
            Repeater {
                model: win.ready ? win.d.routes : []
                SfInfoRow { required property var modelData; label: Tr.net_gateway.arg(modelData.dev); value: modelData.gateway || "—"; monospace: true }
            }
        }
        SfCard {
            visible: win.ready
            title: Tr.net_dns
            subtitle: win.d.dnsSource ? "$ " + win.d.dnsSource : ""
            glyph: "≡"
            SfLabel { visible: win.ready && win.d.dns.length === 0; text: Tr.net_no_dns; variant: "muted" }
            Repeater {
                model: win.ready ? win.d.dns : []
                SfInfoRow { required property var modelData; label: modelData.scope; value: modelData.servers.join("  "); monospace: true }
            }
        }
    }

    // 1 — Wi-Fi -----------------------------------------------------------------------------------
    SfPage {
        title: Tr.net_nav_wifi
        subtitle: Tr.net_wifi_sub
        headerExtra: [RefreshButton {}, KcmButton {}]
        Loading {}
        SfCard {
            visible: win.ready && (!win.d.nmcli || win.d.wifi.length === 0)
            SfEmptyState { glyph: "◠"; title: win.d.nmcli ? Tr.net_no_wifi : Tr.common_unavailable; text: win.d.nmcli ? Tr.net_no_wifi_text : Tr.net_no_nmcli }
        }
        SfCard {
            visible: win.ready && win.d.wifi.length > 0
            title: Tr.net_wifi_found.arg(win.ready ? win.d.wifi.length : 0)
            subtitle: "$ nmcli -t dev wifi list"
            Repeater {
                model: win.ready ? win.d.wifi : []
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 10
                    SfLabel { text: modelData.ssid || Tr.net_hidden_ssid; Layout.fillWidth: true; font.weight: modelData.active ? Font.DemiBold : Font.Normal; elide: Text.ElideRight }
                    SfBadge { visible: modelData.active; text: Tr.net_connected; tone: "success" }
                    SfBadge { text: modelData.security || Tr.net_open_network; tone: modelData.security ? "neutral" : "warning" }
                    SfProgress { Layout.preferredWidth: 90; value: modelData.signal / 100 }
                    SfLabel { text: modelData.signal + " %"; variant: "caption"; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                }
            }
        }
        SfLabel { text: Tr.net_edit_in_kde; variant: "caption"; Layout.fillWidth: true }
    }

    // 2 — Diagnostic ------------------------------------------------------------------------------
    SfPage {
        title: Tr.net_nav_diag
        subtitle: Tr.net_diag_sub
        SfBanner { tone: "warning"; text: Tr.net_authorized_only }
        SfCard {
            title: Tr.net_diag_target
            glyph: "⌁"
            SfTextField { id: host; Layout.fillWidth: true; placeholderText: Tr.net_host_placeholder; monospace: true }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: [
                        { k: "ping", t: Tr.net_btn_ping, tool: ["ping"] },
                        { k: "trace", t: Tr.net_btn_trace, tool: ["traceroute", "mtr"] },
                        { k: "dig", t: Tr.net_btn_dig, tool: ["dig"] }
                    ]
                    SfButton {
                        required property var modelData
                        readonly property bool has: win.ready && modelData.tool.some(function (t) { return win.d.tools[t] })
                        text: has ? modelData.t : modelData.t + " — " + Tr.common_unavailable_here
                        enabled: has && host.text.trim() !== ""
                        onClicked: { var e = net.diagnose(modelData.k, host.text); if (e !== "") win.toast.show(e, "danger") }
                    }
                }
            }
        }
        SfCard {
            title: Tr.net_speed_title
            subtitle: Tr.net_speed_sub
            glyph: "⇶"
            RowLayout {
                Layout.fillWidth: true
                SfTextField { id: iperfHost; Layout.fillWidth: true; placeholderText: Tr.net_iperf_placeholder; monospace: true }
                SfButton {
                    readonly property bool has: win.ready && win.d.tools.iperf3
                    variant: "primary"
                    text: has ? Tr.net_btn_iperf : "iperf3 — " + Tr.common_unavailable_here
                    enabled: has && iperfHost.text.trim() !== ""
                    onClicked: { var e = net.diagnose("iperf", iperfHost.text); if (e !== "") win.toast.show(e, "danger") }
                }
            }
        }
    }

    // 3 — VPN -------------------------------------------------------------------------------------
    SfPage {
        title: Tr.net_nav_vpn
        subtitle: Tr.net_vpn_sub
        headerExtra: [RefreshButton {}, KcmButton {}]
        SfCard {
            visible: win.ready && win.d.vpns.length === 0
            SfEmptyState { glyph: "⛓"; title: win.d.nmcli ? Tr.net_no_vpn : Tr.common_unavailable; text: win.d.nmcli ? Tr.net_no_vpn_text : Tr.net_no_nmcli }
        }
        Repeater {
            model: win.ready ? win.d.vpns : []
            SfCard {
                required property var modelData
                title: modelData.name
                subtitle: modelData.type + (modelData.device ? " · " + modelData.device : "")
                glyph: "⛓"
                headerExtra: [
                    SfBadge { text: modelData.active ? Tr.net_connected : Tr.net_disconnected; tone: modelData.active ? "success" : "neutral" },
                    SfButton { compact: true; text: modelData.active ? Tr.net_disconnect : Tr.net_connect; onClicked: net.toggleVpn(modelData.name, modelData.active) }
                ]
            }
        }
    }
}
