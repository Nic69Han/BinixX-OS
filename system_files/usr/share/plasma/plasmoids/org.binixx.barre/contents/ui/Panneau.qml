// La barre qui s'agrandit : le dessin et le clavier, sans rien de propre à Plasma (testé seul, tests/themes/test_barre_vivante.py).
// Il remplit l'écran ; la plaque part de la taille de la barre (`depart`) et grandit. Un clic à côté, ou Échap, la referme.
import QtQuick

Item {
    id: panneau

    // La barre d'où l'on part : centre et largeur en travers de l'écran, hauteur, bord de l'écran
    property rect depart: Qt.rect(width / 2 - 235, 0, 470, 44)
    property bool enHaut: true
    property int marge: 8
    // Couleurs de l'ambiance en cours (Aube, Nuit, Contraste élevé)
    property color fond: "#f7f9fd"
    property color encre: "#13203a"
    property color accent: "#0c6eee"
    property color surAccent: "#ffffff"
    // Le bouton qui agit : blanc sur un bleu soutenu, nuit sur un bleu clair (4,5 de contraste au moins)
    readonly property color surBouton: contraste ? surAccent : clarte(accent) > 0.18 ? "#0b1220" : "#ffffff"
    function clarte(c) {
        var canal = v => v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
        return 0.2126 * canal(c.r) + 0.7152 * canal(c.g) + 0.0722 * canal(c.b);
    }
    property bool contraste: false
    property string police: "Inter"
    property int duree: 260
    // Comment dessiner une icône : un composant avec `source` (nom du thème, ou image)
    property Component icone

    property var donnees: ({favoris: [], applications: [], recents: []})
    property var groupes: []
    property bool enRecherche: false        // une réponse est attendue pour le texte tapé
    property bool entreeEnAttente: false
    property bool toutes: false             // toutes les applications, au lieu des favorites
    property bool ouvert: false
    property int choix: 0
    // Une demande en cours (docs/barre-ia.md) : null, ou {etat: "attente" | "question" | "fait", titre, phrase, detail, bouton, secondaire}
    property var carte: null
    property string demandeEnCours: ""
    readonly property color aube: contraste ? accent : "#ffb27a"

    readonly property alias texte: champ.text
    readonly property bool cherche: champ.text.trim() !== ""
    readonly property int colonnes: 4
    readonly property color doux: contraste ? encre : Qt.rgba(encre.r, encre.g, encre.b, 0.72)
    readonly property color creux: contraste ? fond : Qt.rgba(encre.r, encre.g, encre.b, 0.07)
    readonly property color survol: contraste ? fond : Qt.rgba(encre.r, encre.g, encre.b, 0.10)
    readonly property color trait: contraste ? encre : Qt.rgba(encre.r, encre.g, encre.b, 0.13)

    // Tout ce qu'on peut choisir au clavier, dans l'ordre où on le voit : [{genre, element}]
    readonly property var grille: cherche ? [] : (toutes ? donnees.applications : donnees.favoris) || []
    readonly property var sections: cherche ? groupes
        : (!toutes && donnees.recents && donnees.recents.length ? [{titre: "Fichiers récents", elements: donnees.recents}] : [])
    readonly property var liste: {
        var tout = grille.slice();
        for (var i = 0; i < sections.length; i++)
            tout = tout.concat(sections[i].elements);
        return tout;
    }

    signal demande(string texte)
    signal choisi(var action)
    signal session(string geste)
    signal preparation(string nom)          // dire ce qui va changer
    signal execution(string nom)            // le faire
    signal annulation()                     // remettre comme avant
    signal ferme()

    function ouvrir() {
        champ.text = "";
        carte = null;
        groupes = [];
        toutes = false;
        choix = 0;
        zone.contentY = 0;
        ouvert = true;
        champ.forceActiveFocus();
    }
    function fermer() {
        if (ouvert) {
            ouvert = false;
            ferme();
        }
    }
    function valider(numero) {
        var element = liste[numero];
        if (cherche && enRecherche) {       // Entrée avant la réponse : on ouvrira le premier résultat dès qu'il arrive
            entreeEnAttente = true;
            return;
        }
        if (!element)
            return;
        if (element.action[0] === "demande") {
            if (element.action[2] === "direct") {
                execution(element.action[1]);
                fermer();
                return;
            }
            demandeEnCours = element.action[1];
            carte = {etat: "attente", titre: element.titre, phrase: "Je regarde…", detail: "", bouton: "", secondaire: ""};
            zone.contentY = 0;
            preparation(demandeEnCours);
            return;
        }
        if (element.action[0] === "copier") {
            pressePapiers.text = element.action[1];
            pressePapiers.selectAll();
            pressePapiers.copy();
        } else {
            choisi(element.action);
        }
        fermer();
    }
    // Les réponses de binixx-barre-vivante : ce qui va changer, puis ce qui a été fait
    function montrerPreparation(reponse) {
        if (!carte || carte.etat !== "attente" || reponse.demande !== demandeEnCours)
            return;
        carte = {etat: "question", titre: reponse.titre, phrase: reponse.phrase, detail: reponse.detail, bouton: reponse.bouton,
            secondaire: reponse.bouton ? "Non merci" : "D'accord"};
    }
    function montrerResultat(reponse) {
        if (!carte || carte.etat !== "attente" || (!carte.agit && !reponse.echec))
            return;
        carte = {etat: "fait", titre: carte.titre, phrase: reponse.message, detail: "", bouton: reponse.annulable ? "Annuler" : "", secondaire: "Fermer",
            rate: !reponse.reussi};
    }
    function accepter() {
        if (!carte || carte.etat === "attente")
            return;
        var fait = carte.etat === "fait";
        // Entrée ferme la carte quand il n'y a rien à faire, et n'annule jamais ce qui vient d'être fait
        if (!carte.bouton || fait) {
            refuser();
            return;
        }
        attendre("Un instant…");
        execution(demandeEnCours);
    }
    function defaire() {
        attendre("Je remets comme avant…");
        annulation();
    }
    function attendre(phrase) { carte = {etat: "attente", agit: true, titre: carte.titre, phrase: phrase, detail: "", bouton: "", secondaire: ""}; }
    function refuser() {
        if (carte && carte.etat === "fait")
            fermer();
        carte = null;
        champ.forceActiveFocus();
    }
    function deplacer(vertical, horizontal) {
        var n = liste.length, suivant = choix;
        if (!n)
            return;
        if (horizontal) {
            suivant += horizontal;
        } else if (choix < grille.length) {
            suivant += vertical * colonnes;
            // du bas de la grille, on passe au premier élément de la liste qui suit
            if (vertical > 0 && suivant >= grille.length)
                suivant = Math.floor(choix / colonnes) < Math.floor((grille.length - 1) / colonnes) ? grille.length - 1
                    : (n > grille.length ? grille.length : choix);
        } else {
            suivant += vertical;
        }
        choix = Math.max(0, Math.min(n - 1, suivant));
        montrer();
    }
    // Fait défiler pour garder l'élément choisi en vue
    function montrer() {
        // Qt place la grille et les listes à l'image suivante : on le fait tout de suite, sinon les positions lues sont fausses
        grilleDessinee.forceLayout();
        for (var b = 0; b < blocs.count; b++)
            blocs.itemAt(b).forceLayout();
        contenu.forceLayout();
        var objet = choix < grille.length ? cases.itemAt(choix) : null;
        for (var i = 0, base = grille.length; !objet && i < blocs.count; i++) {
            var bloc = blocs.itemAt(i);
            if (choix < base + bloc.nombre)
                objet = bloc.ligne(choix - base);
            base += bloc.nombre;
        }
        if (!objet)
            return;
        var y = objet.mapToItem(contenu, 0, 0).y;
        if (y < zone.contentY)
            zone.contentY = choix < colonnes ? 0 : y;
        else if (y + objet.height > zone.contentY + zone.height)
            zone.contentY = y + objet.height - zone.height;
    }

    onChercheChanged: choix = 0
    onEnRechercheChanged: {
        if (!enRecherche && entreeEnAttente) {
            entreeEnAttente = false;
            if (ouvert && cherche)
                valider(0);
        }
    }
    onGroupesChanged: if (choix >= liste.length) choix = 0

    // Un clic à côté referme
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.AllButtons
        onClicked: panneau.fermer()
    }

    TextEdit {
        id: pressePapiers
        visible: false
    }

    // Ombre douce, sans effet graphique (elle se dessine aussi sans carte graphique)
    Repeater {
        model: panneau.contraste ? 0 : 7
        Rectangle {
            required property int index
            readonly property int pas: (index + 1) * 3
            x: plaque.x - pas
            y: plaque.y - pas + 5
            width: plaque.width + 2 * pas
            height: plaque.height + 2 * pas
            radius: plaque.radius + pas
            color: "#050a1e"
            opacity: 0.028 * plaque.avance
        }
    }

    Rectangle {
        id: plaque
        objectName: "plaque"
        property real avance: panneau.ouvert ? 1 : 0
        readonly property int large: Math.min(panneau.width - 2 * panneau.marge, Math.max(640, panneau.depart.width))
        readonly property int haute: Math.min(panneau.height - 2 * panneau.marge - 40,
            entete.height + pied.height + Math.min(panneau.carte ? laCarte.implicitHeight : contenu.implicitHeight, 520) + 8)
        property real hauteVivante: haute

        width: panneau.depart.width + (large - panneau.depart.width) * avance
        height: panneau.depart.height + (hauteVivante - panneau.depart.height) * avance
        x: Math.max(panneau.marge, Math.min(panneau.width - width - panneau.marge,
            panneau.depart.x + panneau.depart.width / 2 - width / 2))
        y: panneau.enHaut ? panneau.marge : panneau.height - panneau.marge - height
        radius: Math.min(height / 2, 28)
        color: panneau.fond
        border.width: panneau.contraste ? 2 : 1
        border.color: panneau.trait
        clip: true
        visible: avance > 0

        Behavior on avance { NumberAnimation { duration: panneau.duree; easing.type: Easing.OutCubic } }
        Behavior on hauteVivante {
            enabled: panneau.ouvert && plaque.avance === 1
            NumberAnimation { duration: panneau.duree * 0.6; easing.type: Easing.OutCubic }
        }

        MouseArea { anchors.fill: parent }      // un clic dans un vide de la plaque ne la referme pas

        Item {
            id: interieur
            width: plaque.large
            height: plaque.haute
            anchors.horizontalCenter: parent.horizontalCenter
            y: panneau.enHaut ? 0 : plaque.height - height
            opacity: Math.max(0, plaque.avance * 2 - 1)

            // --- le champ de recherche
            Item {
                id: entete
                width: parent.width
                height: 80
                Rectangle {
                    anchors { fill: parent; margins: 16; bottomMargin: 10 }
                    radius: 20
                    color: panneau.creux
                    border.width: panneau.contraste ? 2 : 0
                    border.color: panneau.accent
                    Image {
                        id: loupe
                        x: 18
                        anchors.verticalCenter: parent.verticalCenter
                        sourceSize: Qt.size(40, 40)
                        width: 20
                        height: 20
                        source: panneau.dessin('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/>', panneau.doux)
                    }
                    TextInput {
                        id: champ
                        objectName: "champ"
                        anchors { left: loupe.right; leftMargin: 12; right: effacer.left; rightMargin: 6; top: parent.top; bottom: parent.bottom }
                        verticalAlignment: TextInput.AlignVCenter
                        font { family: panneau.police; pixelSize: 18 }
                        color: panneau.encre
                        selectionColor: panneau.accent
                        selectedTextColor: panneau.surAccent
                        selectByMouse: true
                        clip: true
                        maximumLength: 200
                        Accessible.role: Accessible.EditableText
                        Accessible.name: "Demander, chercher ou calculer"
                        onTextChanged: {
                            panneau.entreeEnAttente = false;
                            panneau.carte = null;
                            panneau.enRecherche = panneau.cherche;
                            zone.contentY = 0;
                            panneau.choix = 0;
                            if (panneau.ouvert)
                                panneau.demande(text);
                        }
                        Keys.onPressed: evenement => {
                            var pris = true;
                            if (panneau.carte) {
                                if (evenement.key === Qt.Key_Escape)
                                    panneau.refuser();
                                else if (evenement.key === Qt.Key_Return || evenement.key === Qt.Key_Enter)
                                    panneau.accepter();
                                else
                                    pris = [Qt.Key_Up, Qt.Key_Down].indexOf(evenement.key) >= 0;
                            } else if (evenement.key === Qt.Key_Escape) {
                                if (text !== "") text = ""; else if (panneau.toutes) panneau.toutes = false; else panneau.fermer();
                            } else if (evenement.key === Qt.Key_Return || evenement.key === Qt.Key_Enter) {
                                panneau.valider(panneau.choix);
                            } else if (evenement.key === Qt.Key_Down) {
                                panneau.deplacer(1, 0);
                            } else if (evenement.key === Qt.Key_Up) {
                                panneau.deplacer(-1, 0);
                            } else if (text === "" && evenement.key === Qt.Key_Right) {
                                panneau.deplacer(0, 1);
                            } else if (text === "" && evenement.key === Qt.Key_Left) {
                                panneau.deplacer(0, -1);
                            } else {
                                pris = false;
                            }
                            evenement.accepted = pris;
                        }
                        Text {
                            anchors.fill: parent
                            verticalAlignment: Text.AlignVCenter
                            visible: champ.text === ""
                            text: "Demandez, cherchez ou calculez"
                            font: champ.font
                            color: panneau.doux
                            elide: Text.ElideRight
                        }
                    }
                    Bouton {
                        id: effacer
                        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                        visible: champ.text !== ""
                        nom: "Effacer"
                        seulementIcone: true
                        trace: '<path d="M6 6l12 12M18 6 6 18"/>'
                        onClique: { champ.text = ""; champ.forceActiveFocus(); }
                    }
                    Bouton {        // docs/entourer.md
                        objectName: "entourer"
                        anchors.fill: effacer
                        visible: !effacer.visible
                        nom: "Entourer à l'écran"
                        seulementIcone: true
                        trace: '<path d="M8 3H6a3 3 0 0 0-3 3v2M16 3h2a3 3 0 0 1 3 3v2M8 21H6a3 3 0 0 1-3-3v-2M16 21h2a3 3 0 0 0 3-3v-2"/><path d="M8 9V8h8v1M12 8v8M10.5 16h3"/>'
                        onClique: { panneau.execution("entourer"); panneau.fermer(); }
                    }
                }
            }

            // --- applications, fichiers récents ou résultats
            Flickable {
                id: zone
                objectName: "zone"
                anchors { top: entete.bottom; left: parent.left; right: parent.right; bottom: pied.top; leftMargin: 16; rightMargin: 16 }
                contentHeight: contenu.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                visible: !panneau.carte

                Column {
                    id: contenu
                    width: zone.width
                    spacing: 2

                    Titre {
                        visible: panneau.grille.length > 0
                        texte: panneau.toutes ? "Toutes les applications" : "Applications"
                        lien: panneau.toutes ? "Revenir" : "Tout voir"
                        onSuivi: { panneau.toutes = !panneau.toutes; panneau.choix = 0; zone.contentY = 0; }
                    }
                    Grid {
                        id: grilleDessinee
                        width: parent.width
                        columns: panneau.colonnes
                        visible: panneau.grille.length > 0
                        Repeater {
                            id: cases
                            model: panneau.grille
                            Item {
                                id: laCase
                                required property int index
                                required property var modelData
                                width: Math.floor(contenu.width / panneau.colonnes)
                                height: 100
                                Accessible.role: Accessible.Button
                                Accessible.name: modelData.titre
                                Accessible.onPressAction: panneau.valider(index)
                                Rectangle {
                                    anchors { fill: parent; margins: 2 }
                                    radius: 18
                                    color: panneau.survol
                                    border.width: panneau.contraste ? 2 : 0
                                    border.color: panneau.accent
                                    visible: panneau.choix === laCase.index
                                }
                                Loader {
                                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 14 }
                                    width: 44
                                    height: 44
                                    sourceComponent: panneau.icone
                                    onLoaded: item.source = laCase.modelData.icone
                                }
                                Text {
                                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 8; bottomMargin: 14 }
                                    horizontalAlignment: Text.AlignHCenter
                                    text: laCase.modelData.titre
                                    textFormat: Text.PlainText
                                    elide: Text.ElideRight
                                    font { family: panneau.police; pixelSize: 13 }
                                    color: panneau.encre
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onPositionChanged: panneau.choix = laCase.index
                                    onClicked: panneau.valider(laCase.index)
                                }
                            }
                        }
                    }

                    Repeater {
                        id: blocs
                        model: panneau.sections
                        Column {
                            id: bloc
                            required property int index
                            required property var modelData
                            readonly property int nombre: modelData.elements.length
                            readonly property int base: {
                                var n = panneau.grille.length;
                                for (var i = 0; i < index; i++)
                                    n += panneau.sections[i] ? panneau.sections[i].elements.length : 0;
                                return n;
                            }
                            function ligne(numero) { return lignes.itemAt(numero); }
                            width: contenu.width
                            Titre { texte: bloc.modelData.titre }
                            Repeater {
                                id: lignes
                                model: bloc.modelData.elements
                                Item {
                                    id: laLigne
                                    required property int index
                                    required property var modelData
                                    readonly property int rang: bloc.base + index
                                    width: bloc.width
                                    height: 56
                                    Accessible.role: Accessible.Button
                                    Accessible.name: modelData.titre
                                    Accessible.description: modelData.precision
                                    Accessible.onPressAction: panneau.valider(rang)
                                    Rectangle {
                                        anchors { fill: parent; margins: 1 }
                                        radius: 16
                                        color: panneau.survol
                                        border.width: panneau.contraste ? 2 : 0
                                        border.color: panneau.accent
                                        visible: panneau.choix === laLigne.rang
                                    }
                                    Loader {
                                        x: 12
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 34
                                        height: 34
                                        sourceComponent: panneau.icone
                                        onLoaded: item.source = laLigne.modelData.icone
                                    }
                                    Column {
                                        anchors { left: parent.left; leftMargin: 60; right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                                        spacing: 1
                                        Text {
                                            width: parent.width
                                            text: laLigne.modelData.titre
                                            textFormat: Text.PlainText
                                            elide: Text.ElideRight
                                            font { family: panneau.police; pixelSize: 15; weight: Font.Medium }
                                            color: panneau.encre
                                        }
                                        Text {
                                            width: parent.width
                                            visible: text !== ""
                                            text: laLigne.modelData.precision
                                            textFormat: Text.PlainText
                                            elide: Text.ElideRight
                                            font { family: panneau.police; pixelSize: 12 }
                                            color: panneau.doux
                                        }
                                    }
                                    MouseArea {
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onPositionChanged: panneau.choix = laLigne.rang
                                        onClicked: panneau.valider(laLigne.rang)
                                    }
                                }
                            }
                        }
                    }

                    Text {
                        objectName: "vide"
                        width: parent.width
                        height: 72
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        visible: panneau.cherche && !panneau.enRecherche && panneau.groupes.length === 0
                        text: "Rien trouvé. Essayez un autre mot."
                        font { family: panneau.police; pixelSize: 15 }
                        color: panneau.doux
                    }
                }
            }

            // --- une demande : ce qui va changer, un bouton pour l'accepter, puis de quoi revenir en arrière
            Column {
                id: laCarte
                objectName: "carte"
                anchors { top: entete.bottom; left: parent.left; right: parent.right; leftMargin: 28; rightMargin: 28 }
                visible: panneau.carte !== null
                topPadding: 6
                bottomPadding: 10
                spacing: 8
                Accessible.role: Accessible.AlertMessage
                Accessible.name: panneau.carte ? panneau.carte.phrase : ""
                Row {
                    spacing: 9
                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: 10
                        height: 10
                        radius: 5
                        color: panneau.aube
                        SequentialAnimation on opacity {
                            running: panneau.carte !== null && panneau.carte.etat === "attente" && panneau.duree > 0
                            loops: Animation.Infinite
                            alwaysRunToEnd: true
                            NumberAnimation { to: 0.3; duration: 450 }
                            NumberAnimation { to: 1; duration: 450 }
                        }
                    }
                    Text {
                        text: panneau.carte ? panneau.carte.titre : ""
                        textFormat: Text.PlainText
                        font { family: panneau.police; pixelSize: 13; weight: Font.DemiBold }
                        color: panneau.doux
                    }
                }
                Text {
                    objectName: "phrase"
                    width: parent.width
                    text: panneau.carte ? panneau.carte.phrase : ""
                    textFormat: Text.PlainText
                    wrapMode: Text.WordWrap
                    font { family: panneau.police; pixelSize: 21; weight: Font.DemiBold }
                    color: panneau.encre
                }
                Text {
                    width: parent.width
                    visible: text !== ""
                    text: panneau.carte ? panneau.carte.detail : ""
                    textFormat: Text.PlainText
                    wrapMode: Text.WordWrap
                    font { family: panneau.police; pixelSize: 14 }
                    color: panneau.doux
                }
                Item { width: 1; height: 4; visible: boutons.visible }
                Row {
                    id: boutons
                    spacing: 8
                    visible: panneau.carte !== null && panneau.carte.etat !== "attente"
                    Bouton {
                        objectName: "principal"
                        readonly property bool retour: panneau.carte !== null && panneau.carte.etat === "fait"
                        visible: nom !== ""
                        nom: panneau.carte ? panneau.carte.bouton : ""
                        plein: !retour
                        borde: retour
                        implicitHeight: 42
                        onClique: retour ? panneau.defaire() : panneau.accepter()
                    }
                    Bouton {
                        objectName: "secondaire"
                        visible: nom !== ""
                        nom: panneau.carte ? panneau.carte.secondaire : ""
                        implicitHeight: 42
                        onClique: panneau.refuser()
                    }
                }
            }

            // --- le bas : quitter
            Item {
                id: pied
                anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
                height: 64
                Row {
                    anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                    spacing: 4
                    Bouton {
                        nom: "Verrouiller"
                        trace: '<rect x="5" y="11" width="14" height="10" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'
                        onClique: { panneau.session("verrouiller"); panneau.fermer(); }
                    }
                    Bouton {
                        nom: "Redémarrer"
                        trace: '<path d="M20 12a8 8 0 1 1-2.6-5.9"/><path d="M20 3v5h-5"/>'
                        onClique: { panneau.session("redemarrer"); panneau.fermer(); }
                    }
                    Bouton {
                        nom: "Éteindre"
                        trace: '<path d="M12 3v9"/><path d="M17.7 6.8a8 8 0 1 1-11.4 0"/>'
                        onClique: { panneau.session("eteindre"); panneau.fermer(); }
                    }
                }
            }
        }
    }

    function dessin(trace, couleur) {
        return "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" '
            + 'viewBox="0 0 24 24" fill="none" stroke="rgb(' + [couleur.r, couleur.g, couleur.b].map(v => Math.round(v * 255)).join(",")
            + ')" stroke-opacity="' + couleur.a.toFixed(2) + '" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            + trace + '</svg>');
    }

    component Titre: Item {
        id: titre
        property string texte
        property string lien: ""
        signal suivi()
        width: parent ? parent.width : 0
        height: 36
        Text {
            anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
            text: titre.texte
            textFormat: Text.PlainText
            font { family: panneau.police; pixelSize: 13; weight: Font.DemiBold }
            color: panneau.doux
        }
        Bouton {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            visible: titre.lien !== ""
            nom: titre.lien
            onClique: titre.suivi()
        }
    }

    component Bouton: Rectangle {
        id: bouton
        property string nom
        property string trace: ""
        property bool seulementIcone: false
        property bool plein: false          // le bouton qui agit
        property bool borde: false
        signal clique()
        implicitWidth: seulementIcone ? 36 : rangee.implicitWidth + 28
        implicitHeight: 36
        radius: height / 2
        color: plein ? panneau.accent : souris.containsMouse || activeFocus ? panneau.survol : "transparent"
        border.width: activeFocus || (panneau.contraste && souris.containsMouse) ? 2 : borde ? 1 : 0
        border.color: plein ? panneau.encre : borde && !activeFocus ? panneau.trait : panneau.accent
        activeFocusOnTab: visible
        Accessible.role: Accessible.Button
        Accessible.name: nom
        Accessible.onPressAction: clique()
        Keys.onReturnPressed: clique()
        Keys.onEnterPressed: clique()
        Keys.onSpacePressed: clique()
        Keys.onEscapePressed: panneau.fermer()
        Row {
            id: rangee
            anchors.centerIn: parent
            spacing: 8
            Image {
                visible: bouton.trace !== ""
                anchors.verticalCenter: parent.verticalCenter
                sourceSize: Qt.size(36, 36)
                width: 18
                height: 18
                source: bouton.trace !== "" ? panneau.dessin(bouton.trace, panneau.encre) : ""
            }
            Text {
                visible: !bouton.seulementIcone
                anchors.verticalCenter: parent.verticalCenter
                text: bouton.nom
                font { family: panneau.police; pixelSize: bouton.plein || bouton.borde ? 14 : 13; weight: Font.Medium }
                color: bouton.plein ? panneau.surBouton : panneau.encre
            }
        }
        MouseArea {
            id: souris
            anchors.fill: parent
            hoverEnabled: true
            onClicked: bouton.clique()
        }
    }
}
