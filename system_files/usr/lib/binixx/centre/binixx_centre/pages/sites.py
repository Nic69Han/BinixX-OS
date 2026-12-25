"""Un site en application : une adresse, un nom, et le site a sa place dans le menu. Page ouverte depuis « Installer des applications »."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .. import launch, sites, theme, widgets

ORDER = 23
KEY = "sites"
TITLE = "Un site en application"
ICONE = "globe"
ACCENT = theme.ACCENTS["ocean"]
MENU = False
PARENT = "applications"


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        contenu, page = widgets.page_de_cartes()
        retour = QPushButton("← Retour aux applications")
        retour.setObjectName("secondaire")
        retour.setCursor(Qt.PointingHandCursor)
        retour.clicked.connect(lambda: centre.show_page("applications"))
        page.addWidget(retour, 0, Qt.AlignLeft)
        page.addWidget(widgets.entete(
            "Un site en application", "Votre banque, les impôts, le logiciel de votre entreprise : le site s'ouvre dans sa propre fenêtre, "
                                      "avec son icône dans le menu et dans la barre.", ICONE, ACCENT))
        page.addWidget(widgets.section("Ajouter un site", ACCENT))
        cadre = QFrame()
        cadre.setObjectName("card")
        colonne = QVBoxLayout(cadre)
        colonne.setContentsMargins(20, 18, 20, 18)
        colonne.setSpacing(8)
        self.adresse = self._champ(colonne, "Adresse du site", "impots.gouv.fr")
        self.nom = self._champ(colonne, "Nom dans le menu", "Impôts")
        self.adresse.textChanged.connect(self._proposer)
        self.nom.returnPressed.connect(self.ajouter)
        self.adresse.returnPressed.connect(self.ajouter)
        ligne = QHBoxLayout()
        self.message = QLabel("")
        self.message.setWordWrap(True)
        self.bouton = QPushButton("Ajouter au menu")
        self.bouton.setObjectName("primary")
        self.bouton.setCursor(Qt.PointingHandCursor)
        self.bouton.clicked.connect(self.ajouter)
        ligne.addWidget(self.message, 1)
        ligne.addWidget(self.bouton)
        colonne.addLayout(ligne)
        page.addWidget(cadre)

        self.titre = widgets.section("Vos sites", ACCENT)
        page.addWidget(self.titre)
        self.zone = QVBoxLayout()
        self.zone.setSpacing(12)
        page.addLayout(self.zone)
        page.addStretch(1)
        widgets.remplir(self, contenu)
        self.actualiser()

    @staticmethod
    def _champ(colonne, titre, exemple):
        etiquette = QLabel(titre)
        etiquette.setStyleSheet("font-weight: 600;")
        champ = QLineEdit()
        champ.setPlaceholderText(exemple)
        champ.setMinimumHeight(40)
        champ.setObjectName("champ")
        champ.setAccessibleName(titre)
        etiquette.setBuddy(champ)
        colonne.addWidget(etiquette)
        colonne.addWidget(champ)
        return champ

    def _proposer(self, texte):
        """Montre le nom qui sera donné si l'on n'en tape pas."""
        try:
            self.nom.setPlaceholderText(sites.nom_propose(sites.adresse(texte)))
        except ValueError:
            self.nom.setPlaceholderText("Impôts")

    def ajouter(self):
        try:
            site = sites.ajouter(self.adresse.text(), self.nom.text().strip())
        except ValueError as erreur:
            self.message.setText(str(erreur))
            return
        except OSError:
            self.message.setText("L'application n'a pas pu être enregistrée dans votre dossier personnel.")
            return
        self.adresse.clear()
        self.nom.clear()
        self.message.setText(f"« {site['nom']} » est dans le menu.")
        self.actualiser()

    def retirer(self, site):
        sites.retirer(site["chemin"])
        self.message.setText(f"« {site['nom']} » n'est plus dans le menu. Votre compte sur le site n'est pas touché.")
        self.actualiser()

    def actualiser(self):
        while self.zone.count():
            self.zone.takeAt(0).widget().deleteLater()
        self.lignes = []
        for site in sites.liste():
            carte = widgets.carte(site["nom"], site["url"].split("://", 1)[1].rstrip("/"), "Ouvrir",
                                  lambda _=False, s=site: launch.open_desktop_file(s["chemin"]))
            image = QLabel()
            image.setPixmap(QIcon(site["icone"]).pixmap(48, 48))
            carte.layout().insertWidget(0, image)
            retirer = QPushButton("Retirer")
            retirer.setObjectName("secondaire")
            retirer.setCursor(Qt.PointingHandCursor)
            retirer.setAccessibleName(f"Retirer {site['nom']}")
            retirer.clicked.connect(lambda _=False, s=site: self.retirer(s))
            carte.layout().addWidget(retirer)
            carte.retirer = retirer
            self.lignes.append(carte)
            self.zone.addWidget(carte)
        self.titre.setVisible(bool(self.lignes))


def build(centre):
    return Page(centre)
