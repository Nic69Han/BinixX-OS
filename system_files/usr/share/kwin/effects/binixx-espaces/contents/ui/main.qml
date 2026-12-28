// Les espaces de bureau (docs/espaces.md), dans KWin : les vrais espaces, les vraies fenêtres. Le dessin est dans Planete.qml.
import QtQuick
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami
import "espaces.js" as Espaces

KWin.SceneEffect {
    id: effet

    property var espaces: []
    property var fenetres: []           // les fenêtres de chaque espace, dans le même ordre
    readonly property int duree: Kirigami.Units.longDuration > 1 ? 420 : 0

    visible: false

    function basculer() {
        if (effet.visible) {
            effet.fermeture();
        } else {
            KWin.Workspace.desktopGridHeight = 1;       // une seule rangée : le suivant est toujours à droite
            relever();
            effet.visible = true;
        }
    }
    signal fermeture()

    function relever() {
        const bureaux = KWin.Workspace.desktops;
        const toutes = KWin.Workspace.stackingOrder.filter(f => f.normalWindow && !f.skipTaskbar && !f.deleted);
        fenetres = bureaux.map(b => toutes.filter(f => f.desktops.length === 0 || f.desktops.indexOf(b) >= 0).reverse());
        espaces = bureaux.map((b, i) => ({
            nom: Espaces.nomAffiche(b.name, i),
            courant: b === KWin.Workspace.currentDesktop,
            fenetres: fenetres[i].map(f => ({ icone: f.icon, titre: f.caption })),
        }));
    }
    function aller(rang) { KWin.Workspace.currentDesktop = KWin.Workspace.desktops[rang]; }
    function creer(nom) {
        KWin.Workspace.createDesktop(KWin.Workspace.desktops.length, nom);
        relever();
    }

    Connections {
        target: KWin.Workspace
        enabled: effet.visible
        function onDesktopsChanged() { effet.relever(); }
        function onCurrentDesktopChanged() { effet.relever(); }
        function onWindowAdded() { effet.relever(); }
        function onWindowRemoved() { effet.relever(); }
    }

    // Windows + Tab est donné par le lanceur binixx-espaces.desktop, qui appelle ce raccourci
    KWin.ShortcutHandler {
        name: "binixx-espaces"
        text: "Espaces de bureau"
        onActivated: effet.basculer()
    }
    // Windows + Ctrl + D, comme sous Windows
    KWin.ShortcutHandler {
        name: "binixx-espace-nouveau"
        text: "Nouvel espace"
        sequence: "Meta+Ctrl+D"
        onActivated: {
            const n = KWin.Workspace.desktops.length;
            if (n < Espaces.MAXIMUM) {
                KWin.Workspace.desktopGridHeight = 1;
                KWin.Workspace.createDesktop(n, "");
                effet.aller(n);
                effet.relever();
            }
        }
    }
    // Pincer à quatre doigts sur le pavé tactile
    KWin.PinchGestureHandler {
        direction: KWin.PinchGestureHandler.Contracting
        fingerCount: 4
        onActivated: if (!effet.visible) effet.basculer()
    }

    delegate: Planete {
        id: vue

        readonly property var ecran: KWin.SceneView.screen
        readonly property color fondDuBureau: Kirigami.Theme.backgroundColor

        espaces: effet.espaces
        principal: ecran === KWin.Workspace.activeScreen
        contraste: fondDuBureau.hslLightness < 0.06
        fond: contraste ? fondDuBureau : fondDuBureau.hslLightness < 0.5 ? "#1d1f2a" : "#f5f6fa"
        encre: Kirigami.Theme.textColor
        accent: Kirigami.Theme.highlightColor
        surAccent: Kirigami.Theme.highlightedTextColor
        police: Kirigami.Theme.defaultFont.family
        duree: effet.duree
        icone: Component {
            Kirigami.Icon {
                property var nom
                source: nom
                fallback: "application-x-executable"
                roundToIconSize: false
            }
        }

        Kirigami.Theme.inherit: false
        Kirigami.Theme.colorSet: Kirigami.Theme.Window

        Component.onCompleted: {
            date = new Date();
            ouvrir();
        }
        Connections {
            target: effet
            function onFermeture() { vue.fermer(); }
        }

        onChoisi: rang => effet.aller(rang)
        onCree: nom => { effet.creer(nom); effet.aller(KWin.Workspace.desktops.length - 1); }
        onRenomme: (rang, nom) => { KWin.Workspace.desktops[rang].name = nom; effet.relever(); }
        onRetire: rang => KWin.Workspace.removeDesktop(KWin.Workspace.desktops[rang])
        onDeplace: (depuis, fenetre, vers) => {
            const place = places[vers];
            const f = effet.fenetres[depuis][fenetre];
            if (place.genre === "propose")
                effet.creer(place.nom);
            f.desktops = [KWin.Workspace.desktops[place.genre === "propose" ? KWin.Workspace.desktops.length - 1 : place.rang]];
            effet.relever();
        }
        onFenetreChoisie: (rang, fenetre) => {
            const f = effet.fenetres[rang][fenetre];
            effet.aller(rang);
            KWin.Workspace.activeWindow = f;
            fermer();
        }
        onFerme: effet.visible = false
    }
}
