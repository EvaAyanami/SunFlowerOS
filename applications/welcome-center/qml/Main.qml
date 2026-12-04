import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.welcome_app
    appSubtitle: Tr.welcome_app_sub
    queue: actions
    appGlyph: ""
    pages: [
        { label: Tr.welcome_nav_hello, glyph: "✿", header: Tr.welcome_nav_header },
        { label: Tr.welcome_nav_appearance, glyph: "◐", icon: "preferences-desktop-theme" },
        { label: Tr.welcome_nav_drivers, glyph: "▣", icon: "video-display" },
        { label: Tr.welcome_nav_modules, glyph: "▤", icon: "package-x-generic" },
        { label: Tr.welcome_nav_privacy, glyph: "⛨", icon: "security-high" },
        { label: Tr.welcome_nav_updates, glyph: "↻", icon: "system-software-update" },
        { label: Tr.welcome_nav_done, glyph: "✓" }
    ]

    sidebarFooter: ColumnLayout {
        Layout.fillWidth: true
        spacing: 6
        SfLabel { text: Tr.welcome_step.arg(win.currentPage + 1).arg(win.pages.length); variant: "caption"; Layout.leftMargin: 10 }
        SfProgress { Layout.fillWidth: true; Layout.leftMargin: 10; Layout.rightMargin: 10; value: (win.currentPage + 1) / win.pages.length }
    }

    component NavRow: RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: Theme.sp(2)
        property string nextLabel: Tr.common_next
        SfButton { visible: win.currentPage > 0; text: Tr.common_previous; variant: "ghost"; onClicked: win.currentPage-- }
        Item { Layout.fillWidth: true }
        SfButton { variant: "primary"; text: parent.nextLabel; onClicked: win.currentPage++ }
    }

    // 0 — Bienvenue -----------------------------------------------------------------------------
    SfPage {
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: hero.implicitHeight + 64
            radius: Theme.radiusXl
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.highContrast ? Theme.surface : Theme.soft(Theme.accent, Theme.dark ? 0.22 : 0.30) }
                GradientStop { position: 1; color: Theme.surface }
            }
            border.width: Theme.borderWidth
            border.color: Theme.border
            RowLayout {
                id: hero
                anchors.fill: parent
                anchors.margins: 32
                spacing: 32
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    SfLabel { text: Tr.welcome_hello_kicker; color: Theme.accentText; font.weight: Font.DemiBold; font.letterSpacing: 1 }
                    SfLabel { text: Tr.welcome_hello_title; variant: "display"; Layout.fillWidth: true; Accessible.role: Accessible.Heading }
                    SfLabel { text: Tr.welcome_hello_text; font.pixelSize: Theme.fBodyLarge; color: Theme.textMuted; Layout.fillWidth: true }
                    RowLayout {
                        Layout.topMargin: 8
                        spacing: 10
                        SfButton { variant: "primary"; text: Tr.welcome_start; onClicked: win.currentPage = 1 }
                        SfButton { variant: "ghost"; text: Tr.welcome_skip; onClicked: win.currentPage = win.pages.length - 1 }
                    }
                }
                SfLogo { size: 150; Layout.alignment: Qt.AlignVCenter }
            }
        }
        GridLayout {
            Layout.fillWidth: true
            columns: 2
            columnSpacing: Theme.sp(4)
            rowSpacing: Theme.sp(4)
            Repeater {
                model: [
                    { g: "⚡", t: Tr.welcome_f1_title, d: Tr.welcome_f1_text },
                    { g: "▭", t: Tr.welcome_f2_title, d: Tr.welcome_f2_text },
                    { g: "▤", t: Tr.welcome_f3_title, d: Tr.welcome_f3_text },
                    { g: "⛨", t: Tr.welcome_f4_title, d: Tr.welcome_f4_text }
                ]
                SfCard {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.fillHeight: true
                    glyph: modelData.g
                    title: modelData.t
                    SfLabel { text: modelData.d; variant: "muted"; Layout.fillWidth: true }
                }
            }
        }
        SfLabel {
            Layout.fillWidth: true
            variant: "caption"
            text: welcome.osName !== "" ? Tr.welcome_os_line.arg(welcome.osName).arg(welcome.kernel)
                                        : Tr.welcome_os_unknown.arg(welcome.kernel)
        }
    }

    // 1 — Apparence -----------------------------------------------------------------------------
    SfPage {
        title: Tr.welcome_appearance_title
        subtitle: Tr.welcome_appearance_sub
        SfAppearanceSettings { bridge: appearance; toast: win.toast }
        NavRow {}
    }

    // 2 — Pilotes -------------------------------------------------------------------------------
    SfPage {
        title: Tr.welcome_drivers_title
        subtitle: Tr.welcome_drivers_sub
        SfDriversPanel { bridge: hardware }
        NavRow {}
    }

    // 3 — Profils & modules ---------------------------------------------------------------------
    SfPage {
        title: Tr.welcome_modules_title
        subtitle: Tr.welcome_modules_sub
        SfModulesPanel { bridge: modulesBridge }
        NavRow {}
    }

    // 4 — Confidentialité -----------------------------------------------------------------------
    SfPage {
        title: Tr.welcome_privacy_title
        subtitle: Tr.welcome_privacy_sub
        SfCard {
            highlighted: true
            glyph: "⛨"
            title: Tr.privacy_no_telemetry_title
            SfLabel { text: Tr.privacy_no_telemetry_text; Layout.fillWidth: true }
        }
        SfCard {
            title: Tr.privacy_network_title
            subtitle: Tr.privacy_network_sub
            Repeater {
                model: [
                    { b: "repo", t: Tr.privacy_net_updates },
                    { b: "flathub", t: Tr.privacy_net_flathub },
                    { b: "local", t: Tr.privacy_net_ollama },
                    { b: "cloud", t: Tr.privacy_net_cloud }
                ]
                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 10
                    SfBadge { provenance: modelData.b; text: ({ repo: Tr.badge_repos, flathub: "Flathub", local: Tr.badge_local, cloud: Tr.badge_cloud })[modelData.b]; Layout.preferredWidth: 110 }
                    SfLabel { text: modelData.t; Layout.fillWidth: true }
                }
            }
        }
        SfCard {
            title: Tr.guard_title
            subtitle: guard.encrypted ? Tr.guard_encrypted : Tr.guard_not_encrypted
            SfSwitch {
                visible: guard.encrypted
                text: Tr.guard_switch
                description: Tr.guard_warning
                checked: guard.enabled
                onToggled: { guard.setEnabled(checked); checked = Qt.binding(() => guard.enabled) }
            }
        }
        SfCard {
            title: Tr.privacy_local_title
            SfLabel { text: Tr.privacy_local_text; variant: "muted"; Layout.fillWidth: true }
        }
        NavRow {}
    }

    // 5 — Mises à jour -----------------------------------------------------------------------
    SfPage {
        title: Tr.welcome_updates_title
        subtitle: Tr.welcome_updates_sub
        SfCard {
            SfLabel { text: Tr.updates_how; variant: "muted"; Layout.fillWidth: true; wrapMode: Text.WordWrap }
            SfBanner { visible: updates.rebootRequired; tone: "warning"; text: Tr.updates_reboot; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                SfLabel {
                    Layout.fillWidth: true
                    font.weight: Font.DemiBold
                    text: updates.loading ? Tr.updates_checking
                        : !updates.known ? Tr.updates_unknown
                        : updates.items.length === 0 ? Tr.updates_none
                        : Tr.updates_count.arg(updates.items.length)
                }
                SfButton { text: Tr.updates_check; variant: "ghost"; enabled: !updates.loading; onClicked: updates.check() }
                SfButton { text: Tr.updates_install; variant: "primary"; enabled: !updates.loading && (!updates.known || updates.items.length !== 0); onClicked: updates.install() }
            }
            Repeater {
                model: updates.items.slice(0, 50)
                SfInfoRow { required property var modelData; label: modelData.name; value: modelData.old + " → " + modelData.new }
            }
        }
        NavRow {}
    }

    // 6 — Terminé -------------------------------------------------------------------------------
    SfPage {
        ColumnLayout {
            Layout.fillWidth: true
            Layout.topMargin: Theme.sp(6)
            spacing: 14
            SfLogo { size: 96; Layout.alignment: Qt.AlignHCenter }
            SfLabel { text: Tr.welcome_done_title; variant: "display"; Layout.alignment: Qt.AlignHCenter; horizontalAlignment: Text.AlignHCenter }
            SfLabel { text: Tr.welcome_done_text; variant: "muted"; font.pixelSize: Theme.fBodyLarge; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter }
        }
        GridLayout {
            Layout.fillWidth: true
            columns: 3
            columnSpacing: Theme.sp(3)
            rowSpacing: Theme.sp(3)
            Repeater {
                model: [
                    { id: "system", g: "⚙", t: Tr.app_system, d: Tr.app_system_desc },
                    { id: "software", g: "▤", t: Tr.app_software, d: Tr.app_software_desc },
                    { id: "ai", g: "✦", t: Tr.app_ai, d: Tr.app_ai_desc },
                    { id: "debug", g: "⚕", t: Tr.app_debug, d: Tr.app_debug_desc },
                    { id: "toolbox", g: "⚒", t: Tr.app_toolbox, d: Tr.app_toolbox_desc }
                ]
                AbstractButton {
                    id: appTile
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: 92
                    hoverEnabled: true
                    Accessible.name: modelData.t
                    Accessible.description: modelData.d
                    onClicked: if (!welcome.openApp(modelData.id)) win.toast.show(Tr.welcome_open_failed, "danger")
                    background: Item {
                        SfShadow { anchors.fill: parent; radius: Theme.radiusLg; elevation: appTile.hovered ? 2 : 1 }
                        Rectangle {
                            anchors.fill: parent
                            radius: Theme.radiusLg
                            color: appTile.hovered ? Qt.lighter(Theme.surface, Theme.dark ? 1.15 : 1.0) : Theme.surface
                            border.width: appTile.visualFocus ? 2 : Theme.borderWidth
                            border.color: appTile.visualFocus ? Theme.focus : Theme.border
                        }
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Rectangle {
                            Layout.leftMargin: 14
                            width: 40; height: 40; radius: 11
                            color: Theme.accentSoft
                            Text { anchors.centerIn: parent; text: appTile.modelData.g; color: Theme.accentText; font.pixelSize: 19 }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.rightMargin: 12
                            spacing: 2
                            SfLabel { text: appTile.modelData.t; font.weight: Font.DemiBold; Layout.fillWidth: true }
                            SfLabel { text: appTile.modelData.d; variant: "caption"; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                        }
                    }
                }
            }
        }
        SfCard {
            SfSwitch {
                text: Tr.welcome_show_at_startup
                description: Tr.welcome_show_at_startup_desc.arg(welcome.configPath)
                checked: welcome.showAtStartup
                onToggled: welcome.showAtStartup = checked
            }
            SfLabel { visible: welcome.error !== ""; text: welcome.error; color: Theme.danger; Layout.fillWidth: true }
        }
        RowLayout {
            Layout.fillWidth: true
            SfButton { text: Tr.common_previous; variant: "ghost"; onClicked: win.currentPage-- }
            Item { Layout.fillWidth: true }
            SfButton { variant: "primary"; text: Tr.welcome_finish; onClicked: Qt.quit() }
        }
    }
}
