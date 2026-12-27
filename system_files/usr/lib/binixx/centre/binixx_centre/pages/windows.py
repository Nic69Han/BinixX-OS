"""Windows dans une machine virtuelle : pour le logiciel indispensable qui n'existe pas sous BinixX OS."""

from PySide6.QtWidgets import QLabel, QWidget

from .. import launch, theme, virtualisation, widgets

ORDER = 25
KEY = "windows"
TITLE = "Windows complet"
ICONE = "monitor"
ACCENT = theme.ACCENTS["cyan"]

BOXES = "org.gnome.Boxes"
WINBOAT = "https://www.winboat.app/"
WINDOWS365 = "https://windows365.microsoft.com/"
# pictogramme et couleur de chaque résultat de vérification : vert, orange, rouge
ETATS = {
    virtualisation.OK: ("check", theme.ACCENTS["vert"]),
    virtualisation.ATTENTION: ("alert", theme.ACCENTS["ambre"]),
    virtualisation.KO: ("x", theme.ACCENTS["rouge"]),
}


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.verifications = virtualisation.verifier()
        self.outils = virtualisation.outils_winboat()
        installees = launch.installed_flatpaks()
        self.cartes = []

        contenu, page = widgets.page_de_cartes()
        page.addWidget(widgets.entete("Windows complet", ICONE, ACCENT))

        page.addWidget(widgets.section("Ce PC est-il prêt ?", ACCENT))
        self.verifs = []
        for verification in self.verifications:
            icone, couleurs = ETATS[verification.etat]
            carte = widgets.carte(verification.titre, "" if verification.etat == virtualisation.OK else verification.detail, icone=icone, couleurs=couleurs)
            carte.etat = verification.etat
            self.verifs.append(carte)
            page.addWidget(carte)

        page.addWidget(widgets.section("Ouvrir Windows", ACCENT))
        installe = BOXES in installees
        boxes = widgets.carte("Dans une fenêtre", "Licence Windows nécessaire", "Ouvrir" if installe else "Installer",
                              (lambda: launch.run_flatpak(BOXES)) if installe else (lambda: launch.install_application(BOXES)),
                              icone="monitor", couleurs=ACCENT)
        self.cartes.append(boxes)
        page.addWidget(boxes)

        manquants = [nom for nom, present in self.outils if not present]
        winboat = widgets.carte(
            "Mêlé au bureau de BinixX", "Indisponible sur ce PC" if manquants else "Expérimental", "Télécharger", lambda: launch.open_url(WINBOAT), icone="layers", couleurs=theme.ACCENTS["indigo"])
        winboat.bouton.setEnabled(not manquants)
        self.cartes.append(winboat)
        page.addWidget(winboat)

        nuage = widgets.carte(
            "En ligne", "Abonnement Microsoft", "Ouvrir le site", lambda: launch.open_url(WINDOWS365),
            icone="cloud", couleurs=theme.ACCENTS["bleu"])
        self.cartes.append(nuage)
        page.addWidget(nuage)

        page.addStretch(1)
        widgets.remplir(self, contenu)


def build(centre):
    return Page(centre)
