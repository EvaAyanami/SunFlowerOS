/* SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Diaporama d'installation Sunflower OS — API de diaporama Calamares v2
 * (branding.desc : slideshowAPI: 2). Structure reprise de l'exemple
 * calamares/src/branding/default/show.qml : racine Presentation, éléments Slide,
 * minuterie active seulement quand Calamares affiche le diaporama
 * (activatedInCalamares), fonctions onActivate() / onLeave().
 */
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation

    // Couleurs : assets/branding/tokens.json (thème sombre).
    readonly property color sfBackground: "#0E1116"
    readonly property color sfText: "#F3F1EC"
    readonly property color sfMuted: "#A4A8B1"
    readonly property color sfAccent: "#F5B700"

    function nextSlide() {
        presentation.goToNextSlide();
    }

    Timer {
        id: advanceTimer
        interval: 8000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    Rectangle {
        anchors.fill: parent
        color: presentation.sfBackground
        z: -1
    }

    // Diapositive générique : titre + texte, logo en haut.
    component SfSlide: Slide {
        id: s
        property string heading: ""
        property string body: ""

        Image {
            id: logo
            source: "logo.png"
            width: 72
            height: 72
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 24
        }
        Text {
            id: title
            text: s.heading
            color: presentation.sfAccent
            font.pixelSize: 26
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: logo.bottom
            anchors.topMargin: 20
        }
        Text {
            text: s.body
            color: presentation.sfText
            font.pixelSize: 16
            lineHeight: 1.25
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            width: parent.width * 0.7
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: title.bottom
            anchors.topMargin: 16
        }
    }

    SfSlide {
        heading: qsTr("Bienvenue dans Sunflower OS")
        body: qsTr("Un bureau simple et soigné, construit sur CachyOS et KDE Plasma 6. "
                   + "L'installation se poursuit pendant que vous découvrez ces quelques pages.")
    }
    SfSlide {
        heading: qsTr("Barre supérieure et Dock")
        body: qsTr("Le menu de l'application active en haut, vos applications favorites dans le Dock. "
                   + "Vous préférez une barre des tâches unique ? La disposition « Classic » est "
                   + "proposée dans le Welcome Center.")
    }
    SfSlide {
        heading: qsTr("Tout trouver en un instant")
        body: qsTr("Meta + Espace ouvre la recherche (applications, fichiers, calculs). "
                   + "Meta + Tab affiche la Vue d'ensemble de vos fenêtres et bureaux.")
    }
    SfSlide {
        heading: qsTr("Pilotes et modules")
        body: qsTr("Au premier démarrage, le Welcome Center explique le matériel détecté et "
                   + "propose les pilotes adaptés, puis des modules optionnels : jeux, "
                   + "développement, IA locale, virtualisation…")
    }
    SfSlide {
        heading: qsTr("Vos données restent chez vous")
        body: qsTr("Aucune télémétrie. Les actions système demandent votre mot de passe et "
                   + "affichent la commande exécutée avant de la lancer.")
    }

    function onActivate() {
        presentation.currentSlide = 0;
    }

    function onLeave() {
    }
}
