pragma Singleton
import QtQuick
import Sunflower.Native

// Jetons de design Sunflower (assets/branding/tokens.json, chargés par Native).
QtObject {
    readonly property var p: Native.palette
    readonly property string scheme: Native.scheme
    readonly property bool dark: scheme !== "light"
    readonly property bool highContrast: scheme === "high_contrast"
    readonly property bool reduceMotion: Native.reduceMotion

    readonly property color accent: p.accent
    readonly property color accentFg: p.accent_fg
    readonly property color accentText: p.accent_text
    readonly property color bg: p.bg
    readonly property color surface: p.surface
    readonly property color surfaceAlt: p.surface_alt
    readonly property color text: p.text
    readonly property color textMuted: p.text_muted
    readonly property color border: p.border
    readonly property color focus: p.focus
    readonly property color selection: p.selection
    readonly property color success: p.success
    readonly property color warning: p.warning
    readonly property color danger: p.danger
    readonly property color info: p.info

    readonly property color sidebar: highContrast ? "#000000" : (dark ? Qt.darker(surface, 1.12) : Qt.rgba(surfaceAlt.r, surfaceAlt.g, surfaceAlt.b, 0.85))
    readonly property color hover: Qt.rgba(text.r, text.g, text.b, dark ? 0.07 : 0.05)
    readonly property color pressed: Qt.rgba(text.r, text.g, text.b, dark ? 0.12 : 0.09)
    readonly property color accentSoft: Qt.rgba(accent.r, accent.g, accent.b, highContrast ? 0.35 : (dark ? 0.16 : 0.20))
    readonly property color shadow: dark ? Qt.rgba(0, 0, 0, 0.45) : Qt.rgba(0.05, 0.07, 0.09, 0.10)
    readonly property int borderWidth: highContrast ? 2 : 1

    function soft(c, a) { return Qt.rgba(c.r, c.g, c.b, highContrast ? Math.min(1, a * 2) : a) }
    function tone(name) {
        switch (name) {
        case "success": return success
        case "warning": return warning
        case "danger": return danger
        case "info": return info
        case "accent": return accentText
        default: return textMuted
        }
    }

    readonly property real radiusXs: Native.radius.xs
    readonly property real radiusSm: Native.radius.sm
    readonly property real radiusMd: Native.radius.md
    readonly property real radiusLg: Native.radius.lg
    readonly property real radiusXl: Native.radius.xl
    readonly property real radiusWindow: Native.radius.window

    function sp(n) { var v = Native.spacing[String(n)]; return v === undefined ? n * 4 : v }
    readonly property int gap: sp(3)
    readonly property int pad: sp(5)
    readonly property int pagePad: sp(8)

    readonly property int durFast: reduceMotion ? 0 : Native.duration.fast
    readonly property int durNormal: reduceMotion ? 0 : Native.duration.normal
    readonly property int durSlow: reduceMotion ? 0 : Native.duration.slow

    readonly property string mono: Native.monoFamily
    readonly property int fCaption: Native.font.size.caption
    readonly property int fSmall: Native.font.size.small
    readonly property int fBody: Native.font.size.body
    readonly property int fBodyLarge: Native.font.size.body_large
    readonly property int fTitle: Native.font.size.title
    readonly property int fHeadline: Native.font.size.headline
    readonly property int fDisplay: Native.font.size.display
}
