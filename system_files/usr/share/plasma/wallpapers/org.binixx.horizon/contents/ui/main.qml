// Horizon BinixX : fond d'écran vivant de BinixX OS (docs/horizon.md). La scène est dans Scene.qml ; ici, l'horloge et les réglages.
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: fond

    Scene {
        id: scene
        anchors.fill: parent
        moment: fond.configuration.Moment
    }
    Timer {
        interval: 60000
        repeat: true
        running: scene.moment === "heure"
        triggeredOnStart: true
        onTriggered: scene.date = new Date()
    }
}
