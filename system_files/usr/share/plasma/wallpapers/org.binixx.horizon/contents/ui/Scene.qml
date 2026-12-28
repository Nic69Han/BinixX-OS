// Horizon BinixX : la scène, en calques. Elle ne bouge que lorsque `date` change (une fois par minute) : rien ne tourne entre deux.
import QtQuick
import "ciel.js" as Ciel

Item {
    id: scene

    property date date: new Date()
    property string moment: "heure"
    property string lieu: ""            // l'espace de bureau où l'on est (docs/espaces.md) ; rien pour « Accueil »
    readonly property var etat: Ciel.etat(date, moment)
    readonly property real taille: Math.min(width, height)
    // le soleil et la lune sont un peu devant le marcheur : il marche vers la lumière
    readonly property real astre: Math.min(0.97, etat.marcheur + 0.075)

    component Calque: Image {
        asynchronous: false
        smooth: true
        mipmap: true
        visible: opacity > 0.003
    }

    component Halo: Calque {
        property real y0
        width: scene.taille * 1.9
        height: width
        x: scene.astre * scene.width - width / 2
        y: y0 - height / 2
    }

    clip: true

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: scene.etat.haut }
            GradientStop { position: 0.52; color: scene.etat.milieu }
            GradientStop { position: 0.86; color: scene.etat.bas }
        }
    }
    Calque {
        anchors.fill: parent
        source: "../images/voie-lactee.png"
        fillMode: Image.PreserveAspectCrop
        opacity: scene.etat.etoiles
    }
    Calque {
        anchors.fill: parent
        source: "../images/etoiles.png"
        fillMode: Image.PreserveAspectCrop
        opacity: scene.etat.etoiles
    }

    Item {
        id: soleil
        readonly property real cy: Ciel.sol(scene.astre) * scene.height - (0.012 + 0.58 * scene.etat.soleil) * scene.height
        // couché, il laisse encore sa lueur sur l'horizon
        readonly property real lueur: scene.etat.soleil >= 0 ? cy : Ciel.sol(scene.astre) * scene.height
        Halo { source: "../images/halo-bas.png"; y0: soleil.lueur; opacity: scene.etat.haloBas }
        Halo { source: "../images/halo-jour.png"; y0: soleil.lueur; opacity: scene.etat.haloJour }
        Rectangle {
            visible: scene.etat.soleil >= 0
            width: scene.taille * 0.072
            height: width
            radius: width / 2
            antialiasing: true
            color: "#fffdf4"
            x: scene.astre * scene.width - width / 2
            y: soleil.cy - height / 2
        }
    }
    Item {
        id: lune
        visible: scene.etat.lune >= 0
        readonly property real cy: Ciel.sol(scene.astre) * scene.height - 0.60 * scene.etat.lune * scene.height
        Halo { source: "../images/halo-nuit.png"; y0: lune.cy; opacity: scene.etat.haloNuit }
        Calque {
            source: "../images/lune.png"
            width: scene.taille * 0.056
            height: width
            x: scene.astre * scene.width - width / 2
            y: lune.cy - height / 2
            // au crépuscule, la place est encore au soleil : la lune vient en fondu, une fois la nuit tombée
            opacity: Math.min(1, Math.max(0, scene.etat.haloNuit * 1.6 - 0.3))
        }
    }

    Calque {
        id: nuit
        source: "../images/sol-nuit.png"
        width: parent.width
        y: Ciel.HAUT_DU_SOL * parent.height
        height: parent.height - y
    }
    Calque {
        source: "../images/sol-jour.png"
        width: nuit.width
        y: nuit.y
        height: nuit.height
        opacity: scene.etat.solJour
    }
    // au même endroit et à la même taille qu'à l'arrivée de la planète (binixx-espaces, Planete.qml)
    component Lieu: Calque {
        property string heure
        visible: scene.lieu !== "" && opacity > 0.003
        source: scene.lieu ? "../../../../../kwin/effects/binixx-espaces/contents/images/" + scene.lieu + "-" + heure + ".svg" : ""
        width: scene.taille * 0.2045
        height: width
        sourceSize: Qt.size(Math.ceil(width), Math.ceil(width))
        x: (scene.width - width) / 2
        y: Ciel.HAUT_DU_SOL * scene.height - height * 150 / 160
    }
    Lieu { heure: "nuit" }
    Lieu { heure: "jour"; opacity: scene.etat.solJour }
    Calque {
        objectName: "marcheur"
        source: "../images/marcheur.png"
        height: scene.taille * 0.105
        width: height * implicitWidth / Math.max(1, implicitHeight)
        // le pied dans l'image : PIEDS de branding/horizon.py
        x: scene.etat.marcheur * scene.width - width * 0.60
        y: Ciel.sol(scene.etat.marcheur) * scene.height - height * 0.975
    }
}
