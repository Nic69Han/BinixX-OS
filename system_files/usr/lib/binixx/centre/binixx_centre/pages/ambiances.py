"""Ambiances : Aube, Nuit, Contraste élevé en un clic, la bascule « Aube le jour, Nuit le soir » et l'interrupteur « Grand texte ».
Page ouverte depuis Paramètres.

La logique (outils de Plasma, vérification dans kdeglobals) est dans ambiances.py ; ici, seulement l'écran."""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import ambiances, leger, theme, widgets

ORDER = 17
KEY = "ambiances"
TITLE = "Ambiances"
ICONE = "sun"
ACCENT = theme.ACCENTS["ardoise"]
MENU = False          # pas de bouton dans la barre latérale : on l'ouvre depuis Paramètres
PARENT = "parametres"

ICONES = {"aube": "sun", "nuit": "moon", "contraste": "eye"}


class Apercu(QWidget):
    """Une petite maquette de bureau aux couleurs de l'ambiance ; cerclée de la couleur de la page si elle est en place."""

    def __init__(self, ambiance, parent=None):
        super().__init__(parent)
        self.ambiance = ambiance
        self.actif = False
        self.setFixedSize(QSize(200, 118))

    def paintEvent(self, evenement):
        fond, texte, accent, barre = (QColor(c) for c in self.ambiance.apercu)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ecran = QRectF(2, 2, self.width() - 4, self.height() - 4)
        chemin = QPainterPath()
        chemin.addRoundedRect(ecran, 10, 10)
        p.fillPath(chemin, fond.darker(135) if fond.lightness() > 128 else fond.lighter(150))
        fenetre = QRectF(ecran.left() + 22, ecran.top() + 16, ecran.width() - 44, ecran.height() - 32)
        p.setPen(QPen(texte, 1))
        p.setBrush(fond)
        p.drawRoundedRect(fenetre, 5, 5)
        # barre de titre
        p.setPen(Qt.NoPen)
        p.setBrush(barre)
        titre = QRectF(fenetre.left() + 1, fenetre.top() + 1, fenetre.width() - 2, 14)
        p.drawRoundedRect(titre, 4, 4)
        p.setBrush(QColor(0, 0, 0) if barre.lightness() > 128 else texte)
        p.drawRoundedRect(QRectF(titre.left() + 8, titre.top() + 5, 34, 4), 2, 2)
        # du texte, une ligne sélectionnée, un bouton
        p.setBrush(texte)
        for numero, largeur in enumerate((84, 62)):
            p.drawRoundedRect(QRectF(fenetre.left() + 10, fenetre.top() + 24 + numero * 11, largeur, 4), 2, 2)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(fenetre.left() + 10, fenetre.top() + 46, 96, 9), 3, 3)
        p.setBrush(QColor(0, 0, 0) if accent.lightness() > 128 else QColor(255, 255, 255))
        p.drawRoundedRect(QRectF(fenetre.left() + 14, fenetre.top() + 49, 48, 3), 1.5, 1.5)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(fenetre.right() - 40, fenetre.bottom() - 17, 30, 10), 4, 4)
        contour = QPen(QColor(ACCENT[0]) if self.actif else QColor(128, 128, 128, 90), 3 if self.actif else 1)
        p.setPen(contour)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(ecran, 10, 10)


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.cartes = {}
        contenu, page = widgets.page_de_cartes()

        retour = QPushButton("← Retour aux Paramètres")
        retour.setObjectName("secondaire")
        retour.setCursor(Qt.PointingHandCursor)
        retour.clicked.connect(lambda: centre.show_page("parametres"))
        page.addWidget(retour, 0, Qt.AlignLeft)
        page.addWidget(widgets.entete("Ambiances", ICONE, ACCENT))

        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        self.etat.setObjectName("etatAmbiance")
        page.addWidget(self.etat)
        for ambiance in ambiances.AMBIANCES:
            self.cartes[ambiance.cle] = widgets.Choix(ambiance.titre, Apercu(ambiance), "Choisir",
                                                      lambda _=False, c=ambiance.cle: self.choisir(c))
        page.addWidget(widgets.Grille(list(self.cartes.values()), colonnes=3, largeur_min=240))
        self.auto = widgets.carte(
            "Aube le jour, Nuit le soir", "", "Activer", self.basculer_auto, icone="clock", couleurs=ACCENT)
        page.addWidget(self.auto)

        self.grand = widgets.carte(
            "Grand texte et grand pointeur", "", "Activer", self.basculer_grand_texte, icone="type", couleurs=ACCENT)
        page.addWidget(self.grand)

        conseille = leger.conseille()
        self.leger = widgets.carte(
            "Bureau sans flou ni animations", "", "Activer", self.basculer_leger, icone="battery", couleurs=ACCENT,
            avant="Conseillé pour ce PC" if conseille else None)
        page.addWidget(self.leger)
        page.addWidget(widgets.carte(
            "Une suite bureautique plus légère", "", "Voir LibreOffice", self.voir_libreoffice, icone="file-text", couleurs=ACCENT))

        page.addWidget(widgets.carte(
            "Couleurs, icônes et pointeur", "", "Ouvrir", lambda: self.ouvrir("kcm_colors"),
            icone="sliders", couleurs=theme.ACCENTS["indigo"]))
        page.addStretch(1)
        widgets.remplir(self, contenu)
        self.actualiser()

    def ouvrir(self, module):
        from .. import launch
        launch.open_settings(module)

    def occupe(self, message):
        """Un instant : message affiché et boutons grisés pendant que Plasma change le bureau."""
        self.etat.setText(message)
        self.etat.show()
        for carte in list(self.cartes.values()) + [self.auto, self.grand]:
            carte.bouton.setEnabled(False)
        QApplication.processEvents()

    def actualiser(self, message=""):
        """`message` : seulement quand un changement a échoué ; sinon la maquette cerclée et les boutons disent où l'on en est."""
        courante = ambiances.ambiance_actuelle()
        auto = ambiances.bascule_auto_active()
        for cle, carte in self.cartes.items():
            actif = courante is not None and courante.cle == cle
            # Avec la bascule, l'allure du moment peut être choisie quand même : c'est la garder (et couper la bascule)
            carte.nommer(("Garder celle-ci" if auto else "En place") if actif else "Choisir")
            carte.bouton.setEnabled(not actif or auto)
            carte.apercu.actif = actif
            carte.apercu.update()
        self.auto.bouton.setText("Désactiver" if auto else "Activer")
        self.auto.bouton.setEnabled(True)
        grand = ambiances.grand_texte_actif()
        self.grand.bouton.setText("Désactiver" if grand else "Activer")
        self.grand.bouton.setEnabled(True)
        self.leger.bouton.setText("Désactiver" if leger.actif() else "Activer")
        self.leger.bouton.setEnabled(True)
        self.etat.setText(message or "")
        self.etat.setVisible(bool(message))

    def choisir(self, cle):
        self.occupe("Un instant…")
        QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            reussi, message = ambiances.appliquer(cle)
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.actualiser("" if reussi else message)

    def basculer_auto(self):
        activer = not ambiances.bascule_auto_active()
        self.occupe("Un instant…")
        QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            action = ambiances.activer_bascule_auto if activer else ambiances.desactiver_bascule_auto
            reussi, message = action()
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.actualiser("" if reussi else message)

    def basculer_grand_texte(self):
        activer = not ambiances.grand_texte_actif()
        self.occupe("Un instant…")
        QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            action = ambiances.activer_grand_texte if activer else ambiances.desactiver_grand_texte
            reussi, message = action()
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.actualiser("" if reussi else message)

    def basculer_leger(self):
        activer = not leger.actif()
        self.occupe("Un instant…")
        QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            reussi, message = (leger.activer if activer else leger.desactiver)()
            # Le flou vient de s'arrêter ou de reprendre : les menus (Kvantum) deviennent pleins ou en verre
            ambiances.synchroniser_kvantum()
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.actualiser("" if reussi else message)

    def voir_libreoffice(self):
        self.centre.show_page("catalogue")
        champ = getattr(getattr(self.centre, "widgets", {}).get("catalogue"), "recherche", None)
        if champ is not None:
            champ.setText("libreoffice")


def build(centre):
    return Page(centre)
