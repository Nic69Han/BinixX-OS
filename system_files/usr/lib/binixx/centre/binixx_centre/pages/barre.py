"""Barre des tâches : en bas (comme Windows) ou en haut de l'écran, en un clic. Page ouverte depuis Paramètres."""

import time

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from .. import barre, barre_vivante, demandes, theme, widgets

ORDER = 12
KEY = "barre"
TITLE = "Barre des tâches"
ICONE = "taskbar"
ACCENT = theme.ACCENTS["bleu-fonce"]
MENU = False          # pas de bouton dans la barre latérale : on l'ouvre depuis Paramètres
PARENT = "parametres"

CHOIX = (
    ("bas", "En bas"),
    ("haut", "En haut"),
)


class Apercu(QWidget):
    """Une petite maquette d'écran qui montre où serait la barre ; cerclée de la couleur de la page si c'est le choix actuel."""

    def __init__(self, position, parent=None):
        super().__init__(parent)
        self.position = position
        self.actif = False
        self.setFixedSize(QSize(200, 118))

    def paintEvent(self, evenement):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ecran = QRectF(2, 2, self.width() - 4, self.height() - 4)
        fond = QLinearGradient(ecran.topLeft(), ecran.bottomRight())
        fond.setColorAt(0, QColor("#10163A"))
        fond.setColorAt(1, QColor("#0C6EEE"))
        chemin = QPainterPath()
        chemin.addRoundedRect(ecran, 10, 10)
        p.fillPath(chemin, QBrush(fond))
        # une fenêtre ouverte, pour que la maquette ressemble à un bureau
        fenetre = QRectF(ecran.left() + 40, ecran.top() + 30, ecran.width() - 80, ecran.height() - 60)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 215))
        p.drawRoundedRect(fenetre, 5, 5)
        # la barre, flottante comme celle de BinixX OS
        barre_h = 16
        haut = ecran.top() + 7 if self.position == "haut" else ecran.bottom() - 7 - barre_h
        cadre = QRectF(ecran.left() + 12, haut, ecran.width() - 24, barre_h)
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawRoundedRect(cadre, 6, 6)
        p.setBrush(QColor(ACCENT[0]))
        p.drawRoundedRect(QRectF(cadre.left() + 5, cadre.top() + 4, 8, 8), 2.5, 2.5)
        p.setBrush(QColor("#9AA3B8"))
        for numero in range(3):
            p.drawRoundedRect(QRectF(cadre.left() + 20 + numero * 12, cadre.top() + 5, 7, 6), 2, 2)
        p.drawRoundedRect(QRectF(cadre.right() - 26, cadre.top() + 6, 20, 4), 2, 2)
        stylo = QPen(QColor(ACCENT[0]) if self.actif else QColor(128, 128, 128, 90), 3 if self.actif else 1)
        p.setPen(stylo)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(ecran, 10, 10)


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.actuelle = None
        self.voulue = None
        self.fin = 0.0
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(600)
        self.minuteur.timeout.connect(self.verifier)
        self.cartes = {}
        contenu, page = widgets.page_de_cartes()

        retour = QPushButton("← Retour aux Paramètres")
        retour.setObjectName("secondaire")
        retour.setCursor(Qt.PointingHandCursor)
        retour.clicked.connect(lambda: centre.show_page("parametres"))
        page.addWidget(retour, 0, Qt.AlignLeft)
        page.addWidget(widgets.entete("Barre des tâches", ICONE, ACCENT))

        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        self.etat.setObjectName("etatBarre")
        page.addWidget(self.etat)
        for position, titre in CHOIX:
            self.cartes[position] = widgets.Choix(titre, Apercu(position), "Choisir", lambda _=False, c=position: self.choisir(c))
        page.addWidget(widgets.Grille(list(self.cartes.values()), colonnes=2, largeur_min=240))

        page.addWidget(widgets.section("À l'essai", ACCENT))
        self.vivante = widgets.carte(
            "La barre qui s'agrandit", "", "Essayer", lambda _=False: self.essayer(),
            icone="search", couleurs=ACCENT)
        self.etat_essai = QLabel("")
        self.etat_essai.setWordWrap(True)
        page.addWidget(self.etat_essai)
        self.essai = None       # True : la barre qui s'agrandit est en place ; None : le bureau ne répond pas
        page.addWidget(self.vivante)
        self.demandes = widgets.carte(
            "Demander avec vos mots", "", "Désactiver", lambda _=False: self.basculer_demandes(), icone="zap",
            couleurs=theme.ACCENTS["orange"])
        self.faits = widgets.discret("")
        page.addWidget(self.demandes)
        page.addWidget(self.faits)

        page.addStretch(1)
        widgets.remplir(self, contenu)
        self.actualiser()

    def showEvent(self, evenement):
        super().showEvent(evenement)
        self.actuelle = barre.position_actuelle()
        self.actualiser()
        self.essai = barre_vivante.etat()
        self.montrer_essai()

    def essayer(self):
        """Met la barre qui s'agrandit, ou remet le menu Démarrer habituel."""
        reussi, message = barre_vivante.activer(not self.essai)
        self.essai = barre_vivante.etat()
        self.montrer_essai("" if reussi else message)

    def basculer_demandes(self):
        demandes.activer(not demandes.lire_journal()["actif"])
        self.montrer_demandes()

    def montrer_demandes(self):
        """Le bouton pour couper ou remettre les demandes, et ce qu'elles ont changé sur le PC (docs/barre-ia.md)."""
        journal = demandes.lire_journal()
        self.demandes.setVisible(bool(self.essai))
        self.demandes.bouton.setText("Désactiver" if journal["actif"] else "Activer")
        self.faits.setText("\n".join(f"{f['quand'][8:10]}/{f['quand'][5:7]} à {f['quand'][11:16]} : {f['texte']}"
                                                            for f in journal["faits"][:5]))
        self.faits.setVisible(bool(self.essai and journal["faits"]))

    def montrer_essai(self, message=None):
        self.montrer_demandes()
        self.vivante.bouton.setText("Revenir au menu habituel" if self.essai else "Essayer")
        self.vivante.bouton.setEnabled(self.essai is not None)
        self.etat_essai.setText(message or "")
        self.etat_essai.setVisible(bool(message))

    def choisir(self, position):
        """Envoie l'ordre à Plasma, puis relit la position sans bloquer la fenêtre : Plasma met quelques secondes."""
        reussi, message = barre.envoyer(position)
        if not reussi:
            self.actualiser(message)
            return
        self.voulue = position
        self.fin = time.monotonic() + barre.ATTENTE
        for carte in self.cartes.values():
            carte.bouton.setEnabled(False)
        self.dire("")
        self.minuteur.start()

    def verifier(self):
        """Relit la position tant que Plasma n'a pas appliqué le déplacement (appelé par le minuteur)."""
        lue = barre.position_actuelle()
        if barre.a_bouge(self.voulue, lue):
            self.minuteur.stop()
            self.actuelle = self.voulue if lue is not None else self.actuelle
            self.actualiser()
        elif time.monotonic() >= self.fin:
            self.minuteur.stop()
            self.actuelle = lue
            self.actualiser("La barre n'a pas pu être déplacée.")

    def dire(self, message):
        self.etat.setText(message)
        self.etat.setVisible(bool(message))

    def actualiser(self, message=""):
        """`message` : seulement quand le déplacement a échoué ; sinon la maquette cerclée dit où est la barre."""
        self.dire(message or ("" if barre.position_actuelle() else "La position de la barre n'a pas pu être lue."))
        for position, carte in self.cartes.items():
            actif = position == self.actuelle
            carte.apercu.actif = actif
            carte.apercu.update()
            carte.nommer("En place" if actif else "Choisir")
            carte.bouton.setEnabled(not actif)


def build(centre):
    return Page(centre)
