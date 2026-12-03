import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_system
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "⚙"
    queue: actions

    readonly property var fixedPages: [
        { label: Tr.sys_nav_appearance, glyph: "◐", icon: "preferences-desktop-theme", header: Tr.sys_nav_header_perso },
        { label: Tr.sys_nav_dock, glyph: "▭", icon: "preferences-desktop" },
        { label: Tr.sys_nav_gpu, glyph: "▣", icon: "video-display", header: Tr.sys_nav_header_hw },
        { label: Tr.sys_nav_info, glyph: "ℹ", icon: "help-about" },
        { label: Tr.sys_nav_modules, glyph: "▤", icon: "package-x-generic", header: Tr.sys_nav_header_sw },
        { label: Tr.sys_nav_updates, glyph: "↻", icon: "system-software-update" }
    ]
    pages: {
        var p = fixedPages.slice()
        var k = system.sidebarKcms
        for (var i = 0; i < k.length; i++)
            p.push({ label: k[i].label, glyph: k[i].glyph, icon: k[i].icon, external: true,
                     header: i === 0 ? Tr.sys_nav_header_kde : undefined })
        p.push({ label: Tr.sys_nav_more, glyph: "⋯", external: true })
        return p
    }

    function openKcm(id) {
        if (!system.openKcm(id)) toast.show(Tr.kcm_unavailable, "warning")
    }

    // 0 — Apparence
    SfPage {
        title: Tr.sys_nav_appearance
        subtitle: Tr.sys_appearance_sub
        SfAppearanceSettings { bridge: appearance; toast: win.toast; showDock: false }
    }
    // 1 — Dock
    SfPage {
        title: Tr.sys_nav_dock
        subtitle: Tr.sys_dock_sub
        SfAppearanceSettings { bridge: appearance; toast: win.toast; showTheme: false; showMotion: false }
    }
    // 2 — GPU
    SfPage {
        title: Tr.sys_nav_gpu
        subtitle: Tr.sys_gpu_sub
        SfDriversPanel { bridge: hardware }
    }
    // 3 — Informations système
    SfPage {
        title: Tr.sys_nav_info
        subtitle: Tr.sys_info_sub
        headerExtra: SfButton { text: Tr.common_refresh; compact: true; onClicked: system.refreshInfo() }
        SfCard {
            title: Tr.sys_info_software
            glyph: "ℹ"
            Repeater {
                model: system.info
                SfInfoRow { required property var modelData; label: modelData.label; value: modelData.value }
            }
        }
        SfDriversPanel { bridge: hardware; showPlan: false }
    }
    // 4 — Modules
    SfPage {
        title: Tr.sys_nav_modules
        subtitle: Tr.sys_modules_sub
        SfModulesPanel { bridge: modulesBridge; showProfiles: false }
    }
    // 5 — Mises à jour
    SfPage {
        title: Tr.sys_nav_updates
        subtitle: Tr.updates_sub
        SfBanner { visible: !system.updatesAvailable; tone: "warning"; text: Tr.updates_unavailable }
        SfCard {
            visible: system.updatesAvailable
            title: system.checking ? Tr.updates_checking
                 : !system.checked ? Tr.updates_not_checked
                 : system.updatesError !== "" ? Tr.updates_error_title
                 : system.updates.length === 0 ? Tr.updates_none : Tr.updates_count.arg(system.updates.length)
            glyph: "↻"
            headerExtra: SfButton { text: Tr.updates_check; compact: true; enabled: !system.checking; onClicked: system.checkUpdates() }
            SfProgress { visible: system.checking; indeterminate: true; Layout.fillWidth: true }
            SfLabel { visible: system.updatesError !== ""; text: system.updatesError; color: Theme.danger; Layout.fillWidth: true; font.family: Theme.mono }
            ListView {
                visible: system.updates.length > 0
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(contentHeight, 360)
                clip: true
                model: system.updates
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width
                    height: 30
                    SfLabel { text: modelData.name; Layout.fillWidth: true; font.weight: Font.Medium }
                    SfLabel { text: modelData.old; variant: "muted"; font.family: Theme.mono }
                    SfLabel { text: "→"; variant: "muted" }
                    SfLabel { text: modelData.new; color: Theme.success; font.family: Theme.mono }
                }
            }
        }
        SfCard {
            title: Tr.updates_full_title
            subtitle: Tr.updates_full_sub
            glyph: "🔒"
            SfLabel { text: system.updateCommand; font.family: Theme.mono; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                SfButton { variant: "primary"; text: Tr.updates_run; onClicked: system.update() }
            }
        }
    }
    // 6.. — Rubriques KDE (vrais modules de configuration Plasma)
    Repeater {
        model: system.sidebarKcms
        SfPage {
            required property var modelData
            title: modelData.label
            subtitle: modelData.desc
            SfCard {
                glyph: modelData.glyph
                title: Tr.kcm_card_title
                subtitle: Tr.kcm_card_sub
                SfInfoRow { label: Tr.kcm_module; value: modelData.kcm; monospace: true }
                SfInfoRow { label: Tr.kcm_package; value: modelData.package; monospace: true }
                SfInfoRow {
                    label: Tr.kcm_state
                    value: modelData.installed === "yes" ? Tr.kcm_installed
                         : modelData.installed === "no" ? Tr.kcm_missing.arg(modelData.package) : Tr.kcm_no_plasma
                }
                RowLayout {
                    Layout.fillWidth: true
                    Item { Layout.fillWidth: true }
                    SfButton {
                        variant: "primary"
                        glyph: "↗"
                        text: Tr.kcm_open
                        enabled: system.kdeSettingsAvailable
                        onClicked: win.openKcm(modelData.id)
                    }
                }
                SfLabel { visible: !system.kdeSettingsAvailable; text: Tr.kcm_unavailable; color: Theme.warning; Layout.fillWidth: true }
            }
        }
    }
    // Dernière — Plus de réglages KDE
    SfPage {
        title: Tr.sys_nav_more
        subtitle: Tr.kcm_more_sub
        SfBanner { visible: !system.kdeSettingsAvailable; tone: "warning"; text: Tr.kcm_unavailable }
        GridLayout {
            Layout.fillWidth: true
            columns: width > 720 ? 3 : 2
            columnSpacing: Theme.sp(3)
            rowSpacing: Theme.sp(3)
            Repeater {
                model: system.kcms
                AbstractButton {
                    id: tile
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: 76
                    hoverEnabled: true
                    enabled: system.kdeSettingsAvailable && modelData.installed !== "no"
                    Accessible.name: modelData.label
                    Accessible.description: modelData.desc
                    onClicked: win.openKcm(modelData.id)
                    background: Item {
                        SfShadow { anchors.fill: parent; radius: Theme.radiusLg; elevation: 0 }
                        Rectangle {
                            anchors.fill: parent
                            radius: Theme.radiusLg
                            color: tile.hovered ? Qt.lighter(Theme.surface, Theme.dark ? 1.15 : 1.0) : Theme.surface
                            border.width: tile.visualFocus ? 2 : Theme.borderWidth
                            border.color: tile.visualFocus ? Theme.focus : Theme.border
                            opacity: tile.enabled ? 1 : 0.6
                        }
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Rectangle {
                            Layout.leftMargin: 14
                            width: 36; height: 36; radius: 10
                            color: Theme.surfaceAlt
                            SfIcon { anchors.centerIn: parent; name: tile.modelData.icon; glyph: tile.modelData.glyph; size: 18; color: Theme.textMuted }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.rightMargin: 12
                            spacing: 1
                            SfLabel { text: tile.modelData.label; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight; maximumLineCount: 1 }
                            SfLabel { text: tile.modelData.desc; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideRight; maximumLineCount: 2 }
                        }
                    }
                }
            }
        }
    }
}
