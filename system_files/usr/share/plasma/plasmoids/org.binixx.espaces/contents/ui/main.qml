// Le bouton des espaces de bureau dans la barre (docs/espaces.md) : la planète, et le nom de l'espace quand il y en a plusieurs.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.taskmanager as TaskManager
import org.kde.kirigami as Kirigami
import "../../../../../kwin/effects/binixx-espaces/contents/ui/espaces.js" as Espaces

PlasmoidItem {
    id: racine

    readonly property int rang: bureaux.desktopIds.indexOf(bureaux.currentDesktop)
    readonly property bool couchee: Plasmoid.formFactor !== PlasmaCore.Types.Vertical
    readonly property string nom: couchee && bureaux.numberOfDesktops > 1 && rang >= 0 ? Espaces.nomAffiche(bureaux.desktopNames[rang], rang) : ""

    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    Plasmoid.icon: "binixx-espaces"
    Component.onCompleted: Plasmoid.activated.connect(ouvrir)

    function ouvrir() {
        commandes.connectSource("busctl --user call org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component invokeShortcut s binixx-espaces");
    }

    TaskManager.VirtualDesktopInfo { id: bureaux }
    Plasma5Support.DataSource {
        id: commandes
        engine: "executable"
        connectedSources: []
        onNewData: commande => disconnectSource(commande)
    }

    fullRepresentation: MouseArea {
        id: bouton
        property int molette: 0
        Layout.minimumWidth: racine.couchee ? ligne.implicitWidth : 0
        Layout.preferredWidth: Layout.minimumWidth
        Layout.minimumHeight: racine.couchee ? 0 : width
        Layout.fillHeight: racine.couchee
        Layout.fillWidth: !racine.couchee
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: racine.nom ? "Espaces de bureau, " + racine.nom : "Espaces de bureau"
        Accessible.onPressAction: racine.ouvrir()
        Keys.onReturnPressed: racine.ouvrir()
        Keys.onSpacePressed: racine.ouvrir()
        onClicked: racine.ouvrir()
        onWheel: evenement => {
            molette += evenement.angleDelta.y || evenement.angleDelta.x;
            if (Math.abs(molette) >= 120) {
                const vers = racine.rang + (molette < 0 ? 1 : -1);
                molette = 0;
                if (vers >= 0 && vers < bureaux.numberOfDesktops)
                    bureaux.requestActivate(bureaux.desktopIds[vers]);
            }
        }
        Row {
            id: ligne
            anchors.centerIn: parent
            Kirigami.Icon {
                width: Math.min(bouton.height, racine.couchee ? bouton.height : bouton.width)
                height: width
                source: "binixx-espaces"
                active: bouton.containsMouse
            }
            Text {
                visible: racine.nom !== ""
                height: parent.height
                rightPadding: Kirigami.Units.largeSpacing
                leftPadding: Kirigami.Units.smallSpacing
                verticalAlignment: Text.AlignVCenter
                text: racine.nom
                color: Kirigami.Theme.textColor
                font.family: Kirigami.Theme.defaultFont.family
                font.pointSize: Kirigami.Theme.defaultFont.pointSize
                font.weight: Font.DemiBold
            }
        }
    }
}
