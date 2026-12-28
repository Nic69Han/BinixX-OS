// Horizon BinixX : fond d'écran vivant de BinixX OS (docs/horizon.md). La scène est dans Scene.qml ; ici, l'horloge et les réglages.
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager
import "../../../../../kwin/effects/binixx-espaces/contents/ui/espaces.js" as Espaces

WallpaperItem {
    id: fond

    Scene {
        id: scene
        anchors.fill: parent
        moment: fond.configuration.Moment
        lieu: Espaces.lieuCourant(bureaux.desktopNames, bureaux.desktopIds.indexOf(bureaux.currentDesktop))
    }
    TaskManager.VirtualDesktopInfo { id: bureaux }
    Timer {
        interval: 60000
        repeat: true
        running: scene.moment === "heure"
        triggeredOnStart: true
        onTriggered: scene.date = new Date()
    }
}
