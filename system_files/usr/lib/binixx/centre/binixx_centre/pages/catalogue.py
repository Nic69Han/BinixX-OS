"""Mon logiciel Windows : l'équivalent sous BinixX OS de ce que l'on utilisait sous Windows."""

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import catalogue, launch, theme, widgets

ORDER = 20
KEY = "catalogue"
TITLE = "Mon logiciel Windows"
ICONE = "search"
ACCENT = theme.ACCENTS["orange"]

MAX_RESULTATS = 30
OUVRIR = "/usr/libexec/binixx/binixx-ouvrir-windows"


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.entrees = []
        self.erreur = ""
        try:
            self.entrees = catalogue.charger()
        except (OSError, ValueError) as erreur:
            self.erreur = str(erreur)
        self.installees = launch.installed_flatpaks()
        self.fournies = catalogue.fournies()

        page = QVBoxLayout(self)
        page.setContentsMargins(28, 24, 28, 18)
        page.setSpacing(12)
        hero = widgets.entete("Mon logiciel Windows", ICONE, ACCENT)
        self.recherche = widgets.recherche("Quel logiciel Windows utilisiez-vous ?")
        self.recherche.textChanged.connect(self.afficher)
        hero.ajouter(self.recherche)
        page.addWidget(hero)

        self.liste = QVBoxLayout()
        self.liste.setSpacing(10)
        contenu = QWidget()
        contenu_layout = QVBoxLayout(contenu)
        contenu_layout.setContentsMargins(0, 2, 8, 2)
        contenu_layout.addLayout(self.liste)
        contenu_layout.addStretch(1)
        page.addWidget(widgets.defilante(contenu), 1)

        pied = QFrame()
        pied.setObjectName("card")
        pied_layout = QHBoxLayout(pied)
        pied_layout.setContentsMargins(18, 14, 18, 14)
        pied_layout.setSpacing(12)
        texte = QLabel("Rien ne convient ?")
        texte.setObjectName("cardTitle")
        programme = QPushButton("Ouvrir un programme Windows…")
        programme.setObjectName("primary")
        programme.setCursor(Qt.PointingHandCursor)
        programme.clicked.connect(self.choisir_programme)
        windows = QPushButton("Windows complet")
        windows.setObjectName("primary")
        windows.setCursor(Qt.PointingHandCursor)
        windows.clicked.connect(lambda: self.centre.show_page("windows") if self.centre else None)
        pied_layout.addWidget(texte, 1)
        pied_layout.addWidget(programme)
        pied_layout.addWidget(windows)
        page.addWidget(pied)

        self.afficher("")

    def choisir_programme(self):
        """Un .exe ou un .msi choisi ici s'ouvre comme avec un double-clic."""
        fichier, _ = QFileDialog.getOpenFileName(self, "Ouvrir un programme Windows", os.path.expanduser("~"),
                                                 "Programmes Windows (*.exe *.msi *.EXE *.MSI)")
        if fichier:
            launch._start([OUVRIR, fichier])

    def ouvrir_fichier(self, chemin):
        """Appelé quand on ouvre un .exe ou un .msi : cherche d'après le nom du fichier."""
        requete, _ = catalogue.chercher_fichier(self.entrees, chemin)
        self.recherche.setText(requete)

    def afficher(self, texte):
        while self.liste.count():
            element = self.liste.takeAt(0)
            widget = element.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        if self.erreur:
            self.liste.addWidget(QLabel(f"Le catalogue n'a pas pu être lu : {self.erreur}"))
            return
        resultats = catalogue.chercher(self.entrees, texte)
        if not resultats:
            vide = QLabel("Aucun résultat")
            self.liste.addWidget(vide)
            return
        for entree in resultats[:MAX_RESULTATS]:
            self.liste.addWidget(self._ligne(entree))
        if len(resultats) > MAX_RESULTATS:
            self.liste.addWidget(QLabel(f"… et {len(resultats) - MAX_RESULTATS} autres"))

    def _etat(self, entree):
        """(texte du badge, libellé du bouton ou None, action)."""
        badge, bouton, action = catalogue.etat(entree, self.installees, self.fournies)
        return badge, bouton, (lambda: launch.executer(action)) if action else None

    def _ligne(self, entree):
        badge, bouton, action = self._etat(entree)
        etat = "" if bouton else badge      # le bouton dit déjà s'il faut ouvrir ou installer
        return widgets.carte(entree.remplacant or badge, etat if entree.remplacant else "", bouton, action, avant=None if catalogue.normaliser(entree.windows) == catalogue.normaliser(entree.remplacant) else f"{entree.windows}  →",
                             icone=catalogue.icone_de(entree.categorie), couleurs=ACCENT)



def build(centre):
    return Page(centre)
