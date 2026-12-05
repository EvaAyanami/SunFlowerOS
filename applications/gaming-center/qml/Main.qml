import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.gam_app
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "◆"
    queue: actions
    pages: [
        { label: Tr.gam_nav_launchers, glyph: "◆", icon: "input-gaming" },
        { label: Tr.gam_nav_perf, glyph: "⚡", icon: "speedometer" },
        { label: Tr.gam_nav_gpu, glyph: "▣", icon: "video-display" }
    ]
    readonly property var d: gaming.data
    readonly property bool ready: d.launchers !== undefined
    readonly property var mod: modulesBridge.items.find(function (m) { return m.id === "gaming" })

    // 0 — Lanceurs --------------------------------------------------------------------------------
    SfPage {
        title: Tr.gam_launchers_title
        subtitle: Tr.gam_launchers_sub
        headerExtra: SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; enabled: !gaming.loading; onClicked: gaming.refresh() }
        SfBanner { tone: "info"; text: Tr.gam_no_promise }
        GridLayout {
            visible: win.ready
            Layout.fillWidth: true
            columns: 2
            columnSpacing: Theme.sp(4)
            rowSpacing: Theme.sp(4)
            Repeater {
                model: win.ready ? win.d.launchers : []
                SfCard {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    title: modelData.name
                    glyph: "◆"
                    RowLayout {
                        Layout.fillWidth: true
                        SfBadge {
                            text: modelData.source === "repo" ? Tr.badge_repos : modelData.source === "flathub" ? "Flathub" : Tr.gam_not_installed
                            provenance: modelData.source
                        }
                        Item { Layout.fillWidth: true }
                        SfButton {
                            visible: modelData.installed
                            compact: true
                            text: Tr.common_open
                            onClicked: if (!gaming.launch(modelData.id)) win.toast.show(Tr.gam_launch_failed, "danger")
                        }
                    }
                }
            }
        }
        SfCard {
            title: Tr.gam_module_title
            subtitle: win.mod ? win.mod.description : Tr.gam_module_missing
            glyph: "▤"
            headerExtra: SfButton {
                variant: "primary"
                text: Tr.gam_module_install
                enabled: !!win.mod && !modulesBridge.loading
                onClicked: modulesBridge.install("gaming", false)
            }
            SfLabel {
                visible: !!win.mod
                Layout.fillWidth: true
                variant: "caption"
                text: win.mod ? (win.mod.installed === "yes" ? Tr.modules_installed + " · " : "") + win.mod.repo.concat(win.mod.flatpak).join(", ") : ""
            }
        }
    }

    // 1 — Performance -----------------------------------------------------------------------------
    SfPage {
        title: Tr.gam_nav_perf
        subtitle: Tr.gam_perf_sub
        SfBanner { visible: gaming.error !== ""; tone: "danger"; text: gaming.error }
        SfCard {
            title: Tr.gam_profile_title
            subtitle: "powerprofilesctl"
            glyph: "⚡"
            SfLabel { visible: win.ready && !win.d.ppd; text: Tr.gam_no_ppd; variant: "muted"; Layout.fillWidth: true }
            SfSegmented {
                visible: win.ready && win.d.ppd
                accessibleName: Tr.gam_profile_title
                value: win.ready ? win.d.profile : ""
                enabled: !gaming.loading
                model: (win.ready ? win.d.profiles : []).map(function (p) {
                    return { value: p, label: ({ "power-saver": Tr.gam_power_saver, "balanced": Tr.gam_balanced, "performance": Tr.gam_performance })[p] }
                })
                onSelected: function (v) { gaming.setProfile(v) }
            }
            SfLabel { visible: win.ready && win.d.ppd; text: Tr.gam_profile_hint; variant: "caption"; Layout.fillWidth: true }
        }
        SfCard {
            title: "GameMode"
            subtitle: Tr.gam_gamemode_sub
            glyph: "▶"
            headerExtra: SfBadge {
                text: !win.ready || !win.d.gamemode ? Tr.common_unavailable
                    : win.d.gamemodeStatus === "active" ? Tr.gam_gm_active : Tr.gam_gm_inactive
                tone: win.ready && win.d.gamemodeStatus === "active" ? "success" : "neutral"
            }
            SfLabel { text: win.ready && win.d.gamemode ? Tr.gam_gamemode_how : Tr.gam_no_gamemode; variant: "muted"; Layout.fillWidth: true }
            SfInfoRow { visible: win.ready && win.d.gamemode; label: Tr.gam_steam_option; value: "gamemoderun %command%"; monospace: true }
        }
        SfCard {
            title: "MangoHud"
            subtitle: Tr.gam_mangohud_sub
            glyph: "▤"
            SfLabel { visible: win.ready && !win.d.mangohud; text: Tr.gam_no_mangohud; variant: "muted"; Layout.fillWidth: true }
            RowLayout {
                visible: win.ready && win.d.mangohud
                Layout.fillWidth: true
                SfInfoRow { label: Tr.gam_steam_option; value: gaming.mangohudLaunchOption; monospace: true }
                SfButton { compact: true; text: Tr.common_copy; onClicked: { gaming.copy(gaming.mangohudLaunchOption); win.toast.show(Tr.common_copied, "success") } }
            }
            SfSwitch {
                visible: win.ready && win.d.mangohud
                text: Tr.gam_mangohud_global
                description: Tr.gam_mangohud_global_desc.arg(gaming.mangohudEnvPath)
                checked: win.ready && win.d.mangohudGlobal
                onToggled: { var e = gaming.setMangohudGlobal(checked); if (e !== "") win.toast.show(e, "danger") }
            }
        }
    }

    // 2 — Carte graphique -------------------------------------------------------------------------
    SfPage {
        title: Tr.gam_nav_gpu
        subtitle: Tr.gam_gpu_sub
        SfDriversPanel { bridge: hardware; showPlan: false }
    }
}
