import QtQuick
import QtQuick.Controls

Slider {
    id: control
    property string accessibleName: ""
    Accessible.name: accessibleName
    background: Rectangle {
        x: control.leftPadding
        y: control.topPadding + control.availableHeight / 2 - height / 2
        implicitWidth: 200; implicitHeight: 4
        width: control.availableWidth; height: 4; radius: 2
        color: Theme.dark ? Theme.surfaceAlt : Theme.border
        Rectangle { width: control.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.accent }
    }
    handle: Rectangle {
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        y: control.topPadding + control.availableHeight / 2 - height / 2
        implicitWidth: 20; implicitHeight: 20; radius: 10
        color: Theme.highContrast ? Theme.text : "#FFFFFF"
        border.width: control.visualFocus ? 3 : 1
        border.color: control.visualFocus ? Theme.focus : Theme.border
    }
}
