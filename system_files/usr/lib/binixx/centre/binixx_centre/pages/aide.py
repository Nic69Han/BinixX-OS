"""Obtenir de l'aide : dépannage pas à pas, sans rien installer ni envoyer, et rapport pour le support."""

import json
import os
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from .. import launch, theme, widgets

ORDER = 30
KEY = "aide"
TITLE = "Obtenir de l'aide"
ICONE = "life-buoy"
ACCENT = theme.ACCENTS["rose"]

DIAGNOSTIC = "/usr/libexec/binixx/binixx-diagnostic"
REINITIALISER = "/usr/libexec/binixx/binixx-reinitialiser-bureau"
REPARER = "/usr/libexec/binixx/binixx-reparer-systeme"

ETATS = {"modifie": "Modifié", "supprime": "Supprimé (sera remis)", "ajoute": "Ajouté (sera retiré)"}

# Un pictogramme par action (voir icones.py)
ICONES_ACTIONS = {
    "reseau": "wifi", "imprimantes": "printer", "son": "volume", "ecrans": "monitor", "moniteur": "clock",
    "retour": "rotate", "bureau": "refresh", "reparer": "settings",
}

# (titre, mots de recherche jamais affichés, libellé du bouton, nom de l'action)
PROBLEMES = [
    ("Je n'ai plus Internet", "wi-fi wifi réseau box connexion câble", "Ouvrir les réseaux", "reseau"),
    ("Mon imprimante n'imprime pas", "impression imprimer papier bloquée", "Ouvrir les imprimantes", "imprimantes"),
    ("Je n'entends rien", "son volume haut-parleurs casque hdmi muet", "Ouvrir le son", "son"),
    ("L'écran n'a pas la bonne taille", "second écran noir résolution moniteur projecteur", "Ouvrir les écrans", "ecrans"),
    ("Le PC est lent", "mémoire processeur rame bloqué disque plein", "Voir ce qui le ralentit", "moniteur"),
    ("Ça ne marche plus depuis la mise à jour", "retour arrière version précédente", "Revenir en arrière", "retour"),
    ("Mon bureau est cassé", "barre icônes couleurs thème raccourcis réinitialiser", "Réinitialiser le bureau", "bureau"),
    ("Un réglage du système est cassé", "réparer origine pare-feu connexion modifié", "Voir les réglages modifiés", "reparer"),
]


class ReparationDialog(QDialog):
    """Réglages du système différents de l'image : l'utilisateur coche ceux qu'il veut remettre à l'origine."""

    def __init__(self, parent, changements, peut_annuler=False):
        super().__init__(parent)
        self.action = None
        self.setWindowTitle("Réparer le système")
        self.setMinimumSize(640, 420)
        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(24, 20, 24, 20)
        disposition.setSpacing(12)
        self.liste = QListWidget()
        for changement in changements:
            item = QListWidgetItem(f"{ETATS.get(changement['etat'], changement['etat'])} : {changement['chemin']}"
                                   f"   ({changement['categorie']})")
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            item.setData(Qt.UserRole, changement["chemin"])
            self.liste.addItem(item)
        self.liste.itemChanged.connect(self._mettre_a_jour)
        disposition.addWidget(self.liste, 1)
        if not changements:
            vide = QLabel("Aucun réglage modifié")
            disposition.addWidget(vide)
        ligne = QHBoxLayout()
        self.annuler_dernier = QPushButton("Annuler la dernière réparation")
        self.annuler_dernier.setVisible(peut_annuler)
        self.annuler_dernier.clicked.connect(lambda: self._terminer("annuler"))
        self.reparer = QPushButton("Remettre à l'origine")
        self.reparer.setObjectName("primary")
        self.reparer.setEnabled(False)
        self.reparer.clicked.connect(lambda: self._terminer("restaurer"))
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.reject)
        ligne.addWidget(self.annuler_dernier)
        ligne.addStretch(1)
        ligne.addWidget(fermer)
        ligne.addWidget(self.reparer)
        disposition.addLayout(ligne)

    def selection(self):
        """Chemins (relatifs à /etc) des éléments cochés."""
        return [self.liste.item(i).data(Qt.UserRole) for i in range(self.liste.count())
                if self.liste.item(i).checkState() == Qt.Checked]

    def _mettre_a_jour(self, _item=None):
        self.reparer.setEnabled(bool(self.selection()))

    def _terminer(self, action):
        self.action = action
        self.accept()


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.actions = {
            "reseau": lambda: launch.open_settings("kcm_networkmanagement"),
            "imprimantes": lambda: launch.open_settings("kcm_printer_manager"),
            "son": lambda: launch.open_settings("kcm_pulseaudio"),
            "ecrans": lambda: launch.open_settings("kcm_kscreen"),
            "moniteur": lambda: launch.open_app("org.kde.plasma-systemmonitor"),
            "retour": lambda: centre.show_page("mises_a_jour"),
            "bureau": self.reinitialiser_bureau,
            "reparer": self.reparer_systeme,
        }

        contenu, page = widgets.page_de_cartes()
        page.addWidget(widgets.entete("Obtenir de l'aide", ICONE, ACCENT))

        for titre_p, _mots, bouton, action in PROBLEMES:
            page.addWidget(self._carte(titre_p, bouton, self.actions[action], ICONES_ACTIONS[action]))

        self.rapport_texte = QLabel()
        self.rapport_texte.hide()
        self.rapport_texte.setWordWrap(True)
        self.rapport_carte = self._carte("Demander au support", "Créer un rapport",
                                         self.creer_rapport, "file-text", corps=self.rapport_texte)
        page.addWidget(self.rapport_carte)
        page.addStretch(1)
        widgets.remplir(self, contenu)

    def _carte(self, titre, bouton, action, icone, corps=None):
        return widgets.carte(titre, "", bouton, action, icone=icone, couleurs=ACCENT, corps=corps)

    def reinitialiser_bureau(self):
        reponse = self.confirmer_reinitialisation()
        if reponse is None:
            return
        launch.run([REINITIALISER, "programmer"])
        if reponse:
            launch.logout_prompt()

    def confirmer_reinitialisation(self):
        """True : tout de suite, en fermant la session ; False : à la prochaine ouverture ; None : non."""
        boite = QMessageBox(QMessageBox.Question, "Réinitialiser le bureau", "Remettre la barre, le thème et les raccourcis d'origine ?",
                            parent=self)
        maintenant = boite.addButton("Remettre et fermer la session", QMessageBox.AcceptRole)
        ensuite = boite.addButton("À la prochaine session", QMessageBox.ActionRole)
        boite.setDefaultButton(boite.addButton("Annuler", QMessageBox.RejectRole))
        boite.exec()
        return {maintenant: True, ensuite: False}.get(boite.clickedButton())

    # --- réparer le système (méthodes remplacées dans les tests : pas de boîte de dialogue) ----------------------

    def informer(self, titre, texte):
        QMessageBox.information(self, titre, texte)

    def choisir_reparations(self, changements, peut_annuler=False):
        """Liste de chemins à remettre à l'origine, ou « annuler » pour défaire la dernière réparation."""
        dialogue = ReparationDialog(self, changements, peut_annuler)
        if dialogue.exec() != QDialog.Accepted:
            return []
        return "annuler" if dialogue.action == "annuler" else dialogue.selection()

    def _json(self, argument):
        code, sortie = launch.run([REPARER, argument], timeout=60)
        if code != 0:
            return None
        try:
            return json.loads(sortie)
        except ValueError:
            return None

    def reparer_systeme(self):
        changements = self._json("liste")
        sauvegardes = self._json("sauvegardes")
        if changements is None or sauvegardes is None:
            self.informer("Réparer le système", "Impossible de lire la liste des réglages du système.")
            return
        peut_annuler = any(not s.get("annulee") for s in sauvegardes)
        if not changements and not peut_annuler:
            self.informer("Réparer le système",
                          "Aucun réglage modifié.")
            return
        choix = self.choisir_reparations(changements, peut_annuler)
        if not choix:
            return
        commande = ["annuler"] if choix == "annuler" else ["restaurer", *choix]
        code, _ = launch.run(["pkexec", REPARER, *commande], timeout=300)
        if code == 0:
            self.informer("Réparer le système",
                          "C'est fait. Redémarrez le PC.")
        elif code != 126:  # 126 : fenêtre d'authentification fermée, rien à dire
            self.informer("Réparer le système", f"La réparation n'a pas pu être faite (code {code}).")

    def creer_rapport(self):
        code, sortie = launch.run([DIAGNOSTIC], timeout=120)
        dossier = os.path.join(os.path.expanduser("~"), "Documents")
        os.makedirs(dossier, exist_ok=True)
        chemin = os.path.join(dossier, "Rapport-BinixX-OS-" + time.strftime("%Y%m%d-%H%M%S") + ".txt")
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(sortie)
        QGuiApplication.clipboard().setText(sortie)
        self.rapport_texte.setText("Rapport copié et enregistré dans Documents")
        self.rapport_texte.show()
        launch.open_app("org.kde.dolphin")
        return chemin


def build(centre):
    return Page(centre)
