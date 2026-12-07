// SPDX-License-Identifier: GPL-3.0-or-later
// Nom de l'application active, en gras devant son menu ; « Sunflower » si aucune.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root
    property string activeName: ""

    preferredRepresentation: fullRepresentation

    function update() {
        const i = tasks.activeTask
        activeName = i.valid ? (tasks.data(i, TaskManager.AbstractTasksModel.AppName) || "") : ""
    }

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        onActiveTaskChanged: root.update()
        onDataChanged: root.update()
    }

    fullRepresentation: PC3.Label {
        Layout.minimumWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
        leftPadding: Kirigami.Units.smallSpacing
        rightPadding: Kirigami.Units.largeSpacing
        verticalAlignment: Text.AlignVCenter
        font.weight: Font.Bold
        textFormat: Text.PlainText
        text: root.activeName || "Sunflower"
    }
}
