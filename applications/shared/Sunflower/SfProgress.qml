import QtQuick
import QtQuick.Controls

ProgressBar {
    id: control
    implicitHeight: 6
    Accessible.role: Accessible.ProgressBar
    background: Rectangle {
        implicitWidth: 200; implicitHeight: 6
        radius: 3
        color: Theme.dark ? Theme.surfaceAlt : Theme.border
    }
    contentItem: Item {
        implicitHeight: 6
        clip: true
        Rectangle {
            visible: !control.indeterminate
            width: control.visualPosition * parent.width
            height: parent.height
            radius: 3
            color: Theme.accent
            Behavior on width { NumberAnimation { duration: Theme.durNormal } }
        }
        Rectangle {
            id: runner
            visible: control.indeterminate
            width: Theme.reduceMotion ? parent.width : parent.width * 0.35
            height: parent.height
            radius: 3
            color: Theme.reduceMotion ? Theme.soft(Theme.accent, 0.6) : Theme.accent
            XAnimator on x {
                running: control.indeterminate && control.visible && !Theme.reduceMotion
                from: -runner.width; to: control.width
                duration: 1200; loops: Animation.Infinite
            }
        }
    }
}
