// La barre qui s'agrandit (docs/barre-vivante.md) : le logo BinixX dans la barre, et le panneau plein écran transparent où elle grandit.
// Le dessin est dans Panneau.qml ; ici, seulement ce qui touche à Plasma : la touche Windows, l'écran, les couleurs, les commandes.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.kirigami as Kirigami
import org.kde.layershell as LayerShell

import "commandes.js" as Commandes

PlasmoidItem {
    id: racine

    preferredRepresentation: fullRepresentation
    toolTipMainText: "Démarrer"
    toolTipSubText: "Demander, chercher, ouvrir"
    Plasmoid.icon: "binixx"

    Component.onCompleted: {
        if (Plasmoid.hasOwnProperty("activationTogglesExpanded"))
            Plasmoid.activationTogglesExpanded = false;
        Plasmoid.activated.connect(basculer);       // la touche Windows
    }

    function basculer() {
        if (panneau.ouvert) {
            panneau.fermer();
            return;
        }
        var ecran = racine.Screen.name;
        for (var i = 0; i < Qt.application.screens.length; i++) {
            if (Qt.application.screens[i].name === ecran)
                fenetre.screen = Qt.application.screens[i];
        }
        repos.stop();
        fenetre.visible = true;
        executer(Commandes.accueil());
        panneau.ouvrir();
        fenetre.requestActivate();
    }

    function executer(commande) {
        if (commande) {
            commandes.disconnectSource(commande);
            commandes.connectSource(commande);
        }
    }

    Plasma5Support.DataSource {
        id: commandes
        engine: "executable"
        connectedSources: []
        onNewData: (commande, reponse) => {
            disconnectSource(commande);
            var donnees;
            try {
                donnees = JSON.parse(reponse["stdout"] || "null");
            } catch (erreur) {
                donnees = null;
            }
            if (!donnees) {
                if (commande === Commandes.chercher(panneau.texte)) {
                    panneau.groupes = [];
                    panneau.enRecherche = false;
                } else if (panneau.carte) {
                    panneau.montrerResultat({echec: true, reussi: false, message: "Cela n'a pas marché, rien n'a changé.", annulable: false});
                }
                return;
            }
            if (donnees.genre === "accueil") {
                panneau.donnees = donnees;
            } else if (donnees.genre === "carte") {
                panneau.montrerPreparation(donnees);
            } else if (donnees.genre === "fait") {
                panneau.montrerResultat(donnees);
            } else if (donnees.texte === panneau.texte) {       // sinon, le texte a changé entre-temps
                if (donnees.genre === "chercher") {
                    panneau.groupes = donnees.groupes;
                    panneau.enRecherche = false;
                    racine.executer(Commandes.fichiers(donnees.texte));
                } else if (donnees.genre === "fichiers" && donnees.groupes.length) {
                    panneau.groupes = panneau.groupes.concat(donnees.groupes);
                }
            }
        }
    }

    Timer {
        id: frappe
        interval: panneau.texte.trim().indexOf(" ") > 0 ? 260 : 110     // une phrase : on attend une petite pause
        onTriggered: if (panneau.cherche) racine.executer(Commandes.chercher(panneau.texte))
    }

    fullRepresentation: MouseArea {
        id: logo
        Layout.minimumWidth: height
        Layout.preferredWidth: height
        Layout.fillHeight: true
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: "Démarrer"
        Accessible.onPressAction: racine.basculer()
        Keys.onReturnPressed: racine.basculer()
        Keys.onSpacePressed: racine.basculer()
        onClicked: racine.basculer()
        Kirigami.Icon {
            anchors.fill: parent
            source: "binixx"
            active: logo.containsMouse
        }
    }

    Window {
        id: fenetre
        title: "BinixX"
        transientParent: null
        visible: false
        color: "transparent"
        flags: Qt.FramelessWindowHint
        width: Screen.width
        height: Screen.height
        LayerShell.Window.scope: "binixx-barre"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive

        Panneau {
            id: panneau
            anchors.fill: parent
            enHaut: Plasmoid.location !== PlasmaCore.Types.BottomEdge
            depart: {
                var barre = racine.Window.window;
                var large = barre && barre.width > 100 ? Math.min(barre.width, width) : 470;
                return Qt.rect((width - large) / 2, 0, large, Math.max(36, racine.height));
            }
            // Le fond du menu et des fenêtres de BinixX OS (blanc bleuté, bleu nuit) ; en Contraste élevé, celui du bureau, tel quel
            readonly property color fondDuBureau: Kirigami.Theme.backgroundColor
            fond: contraste ? fondDuBureau : fondDuBureau.hslLightness < 0.5 ? "#1d1f2a" : "#f5f6fa"
            encre: Kirigami.Theme.textColor
            accent: Kirigami.Theme.highlightColor
            surAccent: Kirigami.Theme.highlightedTextColor
            contraste: fondDuBureau.hslLightness < 0.06
            police: Kirigami.Theme.defaultFont.family
            duree: Kirigami.Units.longDuration > 1 ? 260 : 0
            // une icône du thème, ou une image fournie avec le résultat (les pictogrammes de BinixX OS)
            icone: Component {
                Item {
                    property string source
                    readonly property bool dessinee: source.indexOf("data:") === 0
                    Kirigami.Icon {
                        anchors.fill: parent
                        visible: !parent.dessinee
                        source: parent.dessinee ? "" : parent.source
                        fallback: "application-x-executable"
                        roundToIconSize: false      // sinon 44 points deviennent 32
                    }
                    Image {
                        anchors.fill: parent
                        visible: parent.dessinee
                        source: parent.dessinee ? parent.source : ""
                        sourceSize: Qt.size(96, 96)
                    }
                }
            }

            Kirigami.Theme.inherit: false
            Kirigami.Theme.colorSet: Kirigami.Theme.Window

            onDemande: frappe.restart()
            onChoisi: action => racine.executer(Commandes.ouvrir(action))
            onPreparation: nom => racine.executer(Commandes.demande("preparer", nom))
            onExecution: nom => racine.executer(Commandes.demande("faire", nom))
            onAnnulation: racine.executer(Commandes.annuler())
            onSession: geste => racine.executer(Commandes.session(geste))
            onFerme: repos.restart()
        }

        // La fenêtre disparaît une fois la barre revenue à sa taille
        Timer {
            id: repos
            interval: panneau.duree + 20
            onTriggered: if (!panneau.ouvert) fenetre.visible = false
        }
    }
}
