// SPDX-License-Identifier: GPL-3.0-or-later
// Écran de démarrage de session Sunflower : le logo seul, centré, en fondu. Aucun texte.
// ksplashqml (plasma-workspace/ksplash) fixe la propriété racine « stage » de 1 à 6 au
// fil du démarrage et ferme la fenêtre après la dernière étape.
// L'image est installée par le paquet sunflower-desktop (images/logo.svg).

import QtQuick

Rectangle {
    id: root
    color: "#0E1116"            // midnight (assets/branding/tokens.json)

    property int stage

    onStageChanged: {
        if (stage === 2) {
            fadeIn.start();
        } else if (stage === 5) {
            fadeOut.start();
        }
    }

    Image {
        id: logo
        anchors.centerIn: parent
        opacity: 0
        asynchronous: true
        source: "images/logo.svg"
        sourceSize.width: 112
        sourceSize.height: 112

        OpacityAnimator on opacity {
            id: fadeIn
            running: false
            from: 0
            to: 1
            duration: 600
            easing.type: Easing.OutCubic
        }
    }

    OpacityAnimator {
        id: fadeOut
        target: logo
        from: 1
        to: 0
        duration: 400
        easing.type: Easing.InCubic
    }
}
