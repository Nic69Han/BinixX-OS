// Les espaces de bureau autour de la planète (docs/espaces.md) : le dessin, la souris et le clavier. Rien de propre à KWin (testé seul).
import QtQuick
import "espaces.js" as Espaces
import "../../../../../plasma/wallpapers/org.binixx.horizon/contents/ui/ciel.js" as Ciel

Item {
    id: planete

    property var espaces: []            // [{nom, courant, fenetres: [{icone, titre}]}]
    property bool principal: true       // les autres écrans n'ont que le ciel
    property date date: new Date()
    property string moment: "heure"
    property color fond: "#f5f6fa"
    property color encre: "#1d1f2a"
    property color accent: "#0c6eee"
    property color surAccent: "#ffffff"
    property bool contraste: false
    property string police: "Inter"
    property int duree: 420             // 0 : sans animation
    property Component icone: Component { Image { property string nom; source: nom } }

    signal choisi(int rang)
    signal cree(string nom)
    signal renomme(int rang, string nom)
    signal retire(int rang)
    signal deplace(int depuis, int fenetre, int vers)
    signal fenetreChoisie(int rang, int fenetre)
    signal ferme()

    readonly property var places: Espaces.places(espaces)
    readonly property int courant: Math.max(0, espaces.findIndex(e => e.courant))
    readonly property var etat: Ciel.etat(date, moment)
    readonly property string teinte: fond.hslLightness < 0.5 ? "clair" : "sombre"
    property int vise: courant          // la place choisie au clavier
    property int saisie: -1             // la place dont on écrit le nom
    property int survol: -1             // la place sous la fenêtre qu'on déplace
    property bool part: false
    property real zoom: 0               // 0 : l'horizon du bureau ; 1 : la planète entière
    property real tour: 0

    // Le sol d'« Horizon » est le haut d'une très grande planète : on s'en éloigne, puis on y revient
    readonly property real sol: Ciel.HAUT_DU_SOL * height
    readonly property real grand: width * width / (8 * (1 - Ciel.HAUT_DU_SOL) * Ciel.COURBURE * Math.max(1, height))
    readonly property real petit: Math.min(width, height) * 0.19
    readonly property real rayon: Math.exp(Math.log(Math.max(1, grand)) * (1 - zoom) + Math.log(Math.max(1, petit)) * zoom)
    readonly property real sommet: sol * (1 - zoom) + (height * 0.49 - petit) * zoom
    readonly property real echelle: Math.min(width, height) / 1080 * (1.5 * (1 - zoom) + 0.92 * zoom)

    function angle(i) { return 360 * i / Math.max(1, places.length); }

    function ouvrir() {
        depart.stop();
        part = false;
        saisie = -1;
        survol = -1;
        vise = courant;
        tour = -angle(courant);
        zoom = 0;
        opacity = 0;
        arrivee.restart();
        forceActiveFocus();
    }
    function fermer() {
        if (!part) {
            part = true;
            saisie = -1;
            arrivee.stop();
            depart.restart();
        }
    }
    function aller(i) {
        const place = places[i];
        if (part || !place)
            return;
        if (place.genre === "nouveau") {
            vise = i;
            saisie = i;
            return;
        }
        if (place.genre === "propose") {
            creer(i, place.nom);
        } else {
            tourner.to = Espaces.tour(tour, i, places.length);
            tourner.restart();
            choisi(place.rang);
            fermer();
        }
    }
    // Un espace créé prend sa place après les autres : la planète repart d'où il était, et l'amène en haut
    function creer(i, nom) {
        const vu = tour + angle(i);
        cree(nom);
        const place = Math.max(0, places.findIndex(p => p.genre === "espace" && p.nom === nom));
        tour = vu - angle(place);
        tourner.to = Espaces.tour(tour, place, places.length);
        tourner.restart();
        fermer();
    }
    function ecrire(i, texte) {
        const place = places[i];
        const autres = espaces.map(e => e.nom).filter(nom => place.genre === "nouveau" || nom !== place.nom);
        const nom = Espaces.nomValable(texte, autres);
        if (!nom)
            return false;
        saisie = -1;
        forceActiveFocus();
        if (place.genre === "nouveau") {
            creer(i, nom);
        } else {
            renomme(place.rang, nom);
        }
        return true;
    }
    function sous(x, y) {
        for (let i = 0; i < etiquettes.count; i++) {
            const e = etiquettes.itemAt(i);
            const p = e.mapFromItem(planete, x, y);
            if (places[i].genre !== "nouveau" && p.x > -30 && p.y > -30 && p.x < e.width + 30 && p.y < e.height + 30)
                return i;
        }
        return -1;
    }

    opacity: 0
    clip: true
    focus: true
    Accessible.role: Accessible.Pane
    Accessible.name: "Espaces de bureau"

    Keys.onPressed: evenement => {
        const n = places.length;
        const chiffre = evenement.key - Qt.Key_1;
        evenement.accepted = true;
        if (saisie >= 0 || part)
            return;     // ces touches-là sont au nom qu'on écrit
        if (evenement.key === Qt.Key_Escape)
            fermer();
        else if (evenement.key === Qt.Key_Right || evenement.key === Qt.Key_Down || (evenement.key === Qt.Key_Tab && !(evenement.modifiers & Qt.ShiftModifier)))
            vise = (vise + 1) % n;
        else if (evenement.key === Qt.Key_Left || evenement.key === Qt.Key_Up || evenement.key === Qt.Key_Backtab)
            vise = (vise + n - 1) % n;
        else if (evenement.key === Qt.Key_Return || evenement.key === Qt.Key_Enter || evenement.key === Qt.Key_Space)
            aller(vise);
        else if (evenement.key === Qt.Key_F2 && places[vise].genre === "espace")
            saisie = vise;
        else if (evenement.key === Qt.Key_Delete && places[vise].genre === "espace" && vise > 0)
            retire(places[vise].rang);
        else if (chiffre >= 0 && chiffre < espaces.length)
            aller(chiffre);
        else
            evenement.accepted = false;
    }
    onPlacesChanged: if (vise >= places.length) vise = courant

    ParallelAnimation {
        id: arrivee
        NumberAnimation { target: planete; property: "opacity"; to: 1; duration: planete.duree / 2 }
        NumberAnimation { target: planete; property: "zoom"; to: 1; duration: planete.duree; easing.type: Easing.OutCubic }
    }
    NumberAnimation { id: tourner; target: planete; property: "tour"; duration: planete.duree; easing.type: Easing.InOutCubic }
    SequentialAnimation {
        id: depart
        ParallelAnimation {
            NumberAnimation { target: planete; property: "zoom"; to: 0; duration: planete.duree; easing.type: Easing.InOutCubic }
            SequentialAnimation {
                PauseAnimation { duration: planete.duree / 2 }
                NumberAnimation { target: planete; property: "opacity"; to: 0; duration: planete.duree / 2 }
            }
        }
        ScriptAction { script: planete.ferme() }
    }

    // --- le ciel, celui d'« Horizon » ---
    component Fondu: Image {
        smooth: true
        mipmap: true
        visible: opacity > 0.003
    }
    // le même dessin de jour et de nuit
    component Dessin: Item {
        id: dessin
        property string nom
        property real finesse: 1
        Fondu {
            anchors.fill: parent
            source: "../images/" + dessin.nom + "-nuit.svg"
            sourceSize: Qt.size(Math.ceil(dessin.width * dessin.finesse), Math.ceil(dessin.height * dessin.finesse))
        }
        Fondu {
            anchors.fill: parent
            source: "../images/" + dessin.nom + "-jour.svg"
            sourceSize: Qt.size(Math.ceil(dessin.width * dessin.finesse), Math.ceil(dessin.height * dessin.finesse))
            opacity: planete.etat.solJour
        }
    }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: planete.contraste ? "#000000" : planete.etat.haut }
            GradientStop { position: 0.52; color: planete.contraste ? "#000000" : planete.etat.milieu }
            GradientStop { position: 0.95; color: planete.contraste ? "#000000" : planete.etat.bas }
        }
    }
    Fondu {
        anchors.fill: parent
        source: "../../../../../plasma/wallpapers/org.binixx.horizon/contents/images/etoiles.png"
        fillMode: Image.PreserveAspectCrop
        opacity: planete.contraste ? 0 : planete.etat.etoiles
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.AllButtons
        onClicked: planete.saisie >= 0 ? planete.saisie = -1 : planete.fermer()
        onWheel: evenement => evenement.accepted = true
    }

    // --- la planète ---
    Item {
        id: globe
        objectName: "globe"
        visible: planete.principal
        x: planete.width / 2
        y: planete.sommet + planete.rayon

        Image {
            source: "../images/halo.svg"
            sourceSize: Qt.size(planete.petit * 3, planete.petit * 3)
            width: planete.rayon * 3
            height: width
            x: -width / 2
            y: -height / 2
            opacity: planete.contraste ? 0 : planete.zoom * (0.25 + 0.75 * planete.etat.solJour)
        }

        Item {
            rotation: planete.tour
            Repeater {
                model: 26
                Item {
                    id: ancreArbre
                    required property int index
                    // au hasard, mais toujours les mêmes ; jamais sur un lieu
                    readonly property real place: index * 360 / 26 + (index * 37 % 11) * 0.7
                    readonly property real ecart: {
                        const pas = 360 / Math.max(1, planete.places.length);
                        const reste = place % pas;
                        return Math.min(reste, pas - reste);
                    }
                    visible: ecart > 17 && Math.abs((place + planete.tour + 21) % 360) > 5 && Math.abs((place + planete.tour + 21) % 360) < 355
                    rotation: place
                    Dessin {
                        nom: "arbre"
                        width: height * 24 / 52
                        height: 52 * planete.echelle * (0.55 + (ancreArbre.index * 29 % 10) / 20)
                        x: -width / 2
                        y: -planete.rayon - height * 46 / 52
                    }
                }
            }
            Repeater {
                model: planete.places
                Item {
                    id: ancreLieu
                    required property int index
                    required property var modelData
                    rotation: planete.angle(index)
                    // le fond d'écran montre le lieu où l'on arrive, sauf le parc : il s'efface en chemin
                    opacity: (modelData.genre === "espace" ? 1 : 0.55) * (modelData.lieu === "parc" ? Math.min(1, planete.zoom * 3) : 1)
                    Dessin {
                        nom: ancreLieu.modelData.lieu
                        width: 160 * planete.echelle * 0.92
                        height: width
                        finesse: 1.5
                        x: -width / 2
                        y: -planete.rayon - height * 150 / 160
                    }
                }
            }
        }

        Rectangle {
            id: disque
            width: planete.rayon * 2
            height: width
            x: -planete.rayon
            y: -planete.rayon
            radius: planete.rayon
            antialiasing: true
            border.width: planete.contraste ? 2 : 1
            border.color: planete.contraste ? "#ffffff" : Qt.alpha("#ffffff", 0.55)
            readonly property color haut: planete.contraste ? "#000000" : Ciel.melange("#101a42", "#3d73bd", planete.etat.solJour)
            readonly property color bas: planete.contraste ? "#000000" : Ciel.melange("#050a1c", "#123a78", planete.etat.solJour)
            readonly property real fin: Math.min(1, planete.height * 0.45 / Math.max(1, height))
            gradient: Gradient {
                GradientStop { position: 0; color: disque.haut }
                GradientStop { position: disque.fin; color: disque.bas }
            }
        }
        Item {
            rotation: planete.tour
            visible: !planete.contraste
            opacity: planete.zoom
            Repeater {
                model: 16
                Item {
                    id: ancreTache
                    required property int index
                    rotation: index * 22.5 + (index * 31 % 9)
                    Rectangle {
                        width: planete.rayon * (0.12 + (ancreTache.index * 17 % 7) * 0.03)
                        height: width * 0.2
                        radius: height / 2
                        antialiasing: true
                        x: -width / 2
                        y: -planete.rayon * (0.95 - (ancreTache.index * 23 % 8) * 0.03)
                        color: Ciel.melange("#24336b", "#6ea1e2", planete.etat.solJour)
                        opacity: 0.38
                    }
                }
            }
        }
        // le marcheur reste près du sommet, juste avant le lieu ; c'est la planète qui tourne sous ses pieds
        Item {
            rotation: -21 * planete.zoom
            Image {
                source: "../../../../../plasma/wallpapers/org.binixx.horizon/contents/images/marcheur.png"
                smooth: true
                mipmap: true
                height: Math.min(planete.width, planete.height) * (0.105 * (1 - planete.zoom) + 0.06 * planete.zoom)
                width: height * implicitWidth / Math.max(1, implicitHeight)
                x: -width * 0.60
                y: -planete.rayon - height * 0.975
            }
        }
    }

    // --- les noms, et les fenêtres de chaque espace ---
    Repeater {
        id: etiquettes
        model: planete.principal ? planete.places : []
        Rectangle {
            id: etiquette
            required property int index
            required property var modelData
            objectName: "place-" + index
            readonly property bool ecrit: planete.saisie === index
            readonly property bool actuel: modelData.courant === true
            readonly property color texte: actuel ? planete.surAccent : planete.encre
            readonly property real a: (planete.angle(index) + planete.tour) * Math.PI / 180
            readonly property real loin: planete.petit + 168 * planete.echelle
            readonly property int montrees: Math.min(6, modelData.fenetres.length)

            width: Math.max(contenu.implicitWidth + 40, 96)
            height: contenu.implicitHeight + 24
            radius: 22
            color: actuel ? planete.accent : planete.fond
            opacity: planete.part ? 0 : Math.max(0, planete.zoom * 3 - 2) * (modelData.genre === "espace" || ecrit || zone.containsMouse || planete.vise === index ? 1 : 0.72)
            visible: opacity > 0.01
            border.width: planete.contraste ? 2 : 0
            border.color: planete.contraste ? "#ffffff" : "transparent"
            x: Math.max(16, Math.min(planete.width - width - 16, planete.width / 2 + Math.sin(a) * (loin + width / 2) - width / 2))
            y: Math.max(16, Math.min(planete.height - height - 16, planete.height * 0.49 - Math.cos(a) * (loin + height / 2 - 12) - height / 2))
            Accessible.role: Accessible.Button
            Accessible.name: modelData.nom
            Accessible.onPressAction: planete.aller(index)

            // la place choisie au clavier, ou celle où la fenêtre va tomber
            Rectangle {
                anchors.fill: parent
                anchors.margins: -5
                radius: parent.radius + 5
                color: "transparent"
                border.width: 3
                border.color: planete.contraste ? "#ffff00" : planete.survol === etiquette.index ? "#ffb27a" : "#ffffff"
                visible: planete.survol === etiquette.index || (planete.vise === etiquette.index && !etiquette.actuel && planete.survol < 0)
            }
            MouseArea {
                id: zone
                anchors.fill: parent
                anchors.margins: -8
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: planete.aller(etiquette.index)
            }
            Column {
                id: contenu
                anchors.centerIn: parent
                spacing: 10
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 8
                    Image {
                        visible: etiquette.modelData.genre !== "espace" && !etiquette.ecrit
                        source: "../images/plus-" + planete.teinte + ".svg"
                        sourceSize: Qt.size(18, 18)
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        visible: !etiquette.ecrit
                        text: etiquette.modelData.nom
                        color: etiquette.texte
                        font { family: planete.police; pixelSize: 16; weight: Font.DemiBold }
                    }
                    TextInput {
                        id: champ
                        objectName: "champ-" + etiquette.index
                        visible: etiquette.ecrit
                        width: Math.max(150, contentWidth + 6)
                        maximumLength: Espaces.LONGUEUR
                        color: etiquette.texte
                        selectionColor: etiquette.actuel ? planete.surAccent : planete.accent
                        selectedTextColor: etiquette.actuel ? planete.accent : planete.surAccent
                        selectByMouse: true
                        font { family: planete.police; pixelSize: 16; weight: Font.DemiBold }
                        Accessible.name: "Nom de l'espace"
                        onVisibleChanged: if (visible) {
                            text = etiquette.modelData.genre === "nouveau" ? "" : etiquette.modelData.nom;
                            selectAll();
                            forceActiveFocus();
                        }
                        Keys.onEscapePressed: { planete.saisie = -1; planete.forceActiveFocus(); }
                        Keys.onTabPressed: {}
                        Keys.onReturnPressed: valider()
                        Keys.onEnterPressed: valider()
                        function valider() {
                            if (!planete.ecrire(etiquette.index, text))
                                refus.restart();
                        }
                        SequentialAnimation {
                            id: refus
                            NumberAnimation { target: contenu; property: "anchors.horizontalCenterOffset"; to: 8; duration: 50 }
                            NumberAnimation { target: contenu; property: "anchors.horizontalCenterOffset"; to: -8; duration: 90 }
                            NumberAnimation { target: contenu; property: "anchors.horizontalCenterOffset"; to: 0; duration: 50 }
                        }
                    }
                }
                Row {
                    visible: etiquette.montrees > 0
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 6
                    Repeater {
                        model: etiquette.montrees
                        Item {
                            id: fenetre
                            required property int index
                            readonly property var donnees: etiquette.modelData.fenetres[index]
                            objectName: "fenetre-" + etiquette.index + "-" + index
                            width: 36
                            height: 36
                            Loader {
                                id: image
                                width: 36
                                height: 36
                                sourceComponent: planete.icone
                                onLoaded: item.nom = Qt.binding(() => fenetre.donnees ? fenetre.donnees.icone : "")
                                x: prise.tire ? prise.mouseX - 18 : 0
                                y: prise.tire ? prise.mouseY - 18 : 0
                                scale: prise.tire ? 1.25 : 1
                            }
                            MouseArea {
                                id: prise
                                property bool tire: false
                                property point debut
                                anchors.fill: parent
                                cursorShape: tire ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                preventStealing: true
                                Accessible.role: Accessible.Button
                                Accessible.name: fenetre.donnees ? fenetre.donnees.titre : ""
                                onPressed: evenement => { debut = Qt.point(evenement.x, evenement.y); etiquette.z = 10; }
                                onPositionChanged: evenement => {
                                    if (Math.abs(evenement.x - debut.x) + Math.abs(evenement.y - debut.y) > 10)
                                        tire = true;
                                    if (tire) {
                                        const p = mapToItem(planete, evenement.x, evenement.y);
                                        const i = planete.sous(p.x, p.y);
                                        planete.survol = i === etiquette.index ? -1 : i;
                                    }
                                }
                                onReleased: {
                                    const vers = planete.survol, etaitTire = tire;
                                    tire = false;
                                    planete.survol = -1;
                                    etiquette.z = 0;
                                    if (vers >= 0)
                                        planete.deplace(etiquette.modelData.rang, fenetre.index, vers);
                                    else if (!etaitTire)
                                        planete.fenetreChoisie(etiquette.modelData.rang, fenetre.index);
                                }
                                onCanceled: { tire = false; planete.survol = -1; etiquette.z = 0; }
                            }
                        }
                    }
                    Text {
                        visible: etiquette.modelData.fenetres.length > etiquette.montrees
                        text: "+" + (etiquette.modelData.fenetres.length - etiquette.montrees)
                        color: etiquette.texte
                        anchors.verticalCenter: parent.verticalCenter
                        font { family: planete.police; pixelSize: 14; weight: Font.DemiBold }
                    }
                }
            }

            // renommer, retirer : au survol, ou sur la place choisie au clavier
            Row {
                spacing: 4
                anchors { right: parent.right; bottom: parent.top; bottomMargin: -14; rightMargin: 8 }
                visible: etiquette.modelData.genre === "espace" && !etiquette.ecrit && planete.survol < 0
                    && (zone.containsMouse || crayon.containsMouse || croix.containsMouse || (planete.vise === etiquette.index && !etiquette.actuel))
                component Bouton: MouseArea {
                    property string trait
                    width: 28
                    height: 28
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    Accessible.role: Accessible.Button
                    Rectangle {
                        anchors.fill: parent
                        radius: 14
                        color: planete.fond
                        border.width: 1
                        border.color: Qt.alpha(planete.encre, parent.containsMouse ? 0.6 : 0.18)
                    }
                    Image {
                        anchors.centerIn: parent
                        source: "../images/" + parent.trait + "-" + planete.teinte + ".svg"
                        sourceSize: Qt.size(16, 16)
                    }
                }
                Bouton {
                    id: crayon
                    trait: "crayon"
                    Accessible.name: "Renommer"
                    onClicked: planete.saisie = etiquette.index
                }
                Bouton {
                    id: croix
                    trait: "croix"
                    visible: etiquette.index > 0
                    Accessible.name: "Retirer"
                    onClicked: planete.retire(etiquette.modelData.rang)
                }
            }
        }
    }
}
