"""Installer des applications : on coche ce qu'on utilisait sous Windows, BinixX OS installe le tout d'un coup."""

import os

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from .. import applications, catalogue, launch, theme, widgets

ORDER = 22
KEY = "applications"
TITLE = "Installer des applications"
ICONE = "download"
ACCENT = theme.ACCENTS["violet"]


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.cases = {}  # identifiant -> case à cocher
        self.etiquettes = {}  # identifiant -> étiquette d'état
        self.processus = None
        self.sortie = ""
        self.demandees = []
        self.erreur = ""
        try:
            entrees = catalogue.charger()
        except (OSError, ValueError) as erreur:
            entrees = []
            self.erreur = str(erreur)
        self.proposees = applications.proposees(entrees, catalogue.fournies())

        racine = QVBoxLayout(self)
        racine.setContentsMargins(0, 0, 0, 0)
        racine.setSpacing(0)
        contenu, page = widgets.page_de_cartes()
        page.addWidget(widgets.entete("Installer des applications", ICONE, ACCENT))
        if self.erreur:
            page.addWidget(QLabel(f"Le catalogue n'a pas pu être lu : {self.erreur}"))

        self.sites = widgets.carte("Un site en application", "", "Ajouter un site", lambda: centre.show_page("sites"), icone="globe", couleurs=theme.ACCENTS["ocean"])
        page.addWidget(self.sites)

        installees = launch.installed_flatpaks()
        for categorie, groupe in applications.par_categorie(self.proposees):
            page.addWidget(widgets.section(categorie, ACCENT))
            for application in groupe:
                page.addWidget(self._ligne(application, installees))
        page.addStretch(1)
        racine.addWidget(widgets.defilante(contenu), 1)

        # la barre d'action reste visible en bas, quelle que soit la longueur de la liste
        barre = QFrame()
        barre.setObjectName("barre")
        ligne = QHBoxLayout(barre)
        ligne.setContentsMargins(28, 12, 28, 12)
        ligne.setSpacing(12)
        texte = QVBoxLayout()
        texte.setSpacing(4)
        self.statut = QLabel("")
        self.statut.setWordWrap(True)
        self.progression = QProgressBar()
        self.progression.setRange(0, 0)
        self.progression.setMaximumHeight(8)
        self.progression.setTextVisible(False)
        self.progression.setVisible(False)
        texte.addWidget(self.statut)
        texte.addWidget(self.progression)
        ligne.addLayout(texte, 1)
        self.annuler = QPushButton("Annuler")
        self.annuler.setObjectName("secondaire")
        self.annuler.setCursor(Qt.PointingHandCursor)
        self.annuler.setVisible(False)
        self.annuler.clicked.connect(self.arreter)
        self.bouton = QPushButton("Installer la sélection")
        self.bouton.setObjectName("primary")
        self.bouton.setCursor(Qt.PointingHandCursor)
        self.bouton.clicked.connect(self.installer)
        ligne.addWidget(self.annuler)
        ligne.addWidget(self.bouton)
        racine.addWidget(barre)
        self.mettre_a_jour_bouton()

    # --- la liste ----------------------------------------------------------------------------------------------------

    def _ligne(self, application, installees):
        cadre = QFrame()
        cadre.setObjectName("card")
        ligne = QHBoxLayout(cadre)
        ligne.setContentsMargins(14, 10, 18, 10)
        ligne.setSpacing(14)
        ligne.addWidget(widgets.pastille_label(catalogue.icone_de(application.categorie), ACCENT, 38), 0, Qt.AlignVCenter)
        case = QCheckBox(application.nom)
        case.setStyleSheet("font-weight: 600;")
        case.toggled.connect(self.mettre_a_jour_bouton)
        self.cases[application.identifiant] = case
        remplace = applications.remplace_vraiment(application)
        colonne = QVBoxLayout()
        colonne.setSpacing(2)
        colonne.addWidget(case)
        if remplace:
            colonne.addWidget(widgets.discret("Remplace " + ", ".join(remplace)))
        ligne.addLayout(colonne, 1)
        etat = QLabel()
        etat.setObjectName("installee")
        self.etiquettes[application.identifiant] = etat
        ligne.addWidget(etat, 0, Qt.AlignVCenter)
        self._marquer(application.identifiant, application.identifiant in installees)
        return cadre

    def _marquer(self, identifiant, installee):
        case = self.cases[identifiant]
        if installee:
            case.setChecked(False)
        case.setEnabled(not installee)
        self.etiquettes[identifiant].setText("✓ Installée" if installee else "")

    def choisies(self):
        return [i for i, case in self.cases.items() if case.isChecked() and case.isEnabled()]

    def mettre_a_jour_bouton(self, _=None):
        nombre = len(self.choisies())
        self.bouton.setText("Installer la sélection" + (f" ({nombre})" if nombre else ""))
        self.bouton.setEnabled(nombre > 0 and not self.en_cours())

    def en_cours(self):
        return self.processus is not None and self.processus.state() != QProcess.NotRunning

    # --- l'installation ----------------------------------------------------------------------------------------------

    def installer(self):
        identifiants = self.choisies()
        try:
            argv = applications.commande(identifiants, os.environ.get("BINIXX_FLATPAK", "flatpak"))
        except ValueError as erreur:
            self.statut.setText(str(erreur))
            return
        self.demandees = identifiants
        self.sortie = ""
        self.statut.setText("Installation…")
        self.progression.setVisible(True)
        self.annuler.setVisible(True)
        self.bouton.setEnabled(False)
        processus = QProcess(self)
        processus.setProcessChannelMode(QProcess.MergedChannels)
        processus.setProgram(argv[0])
        processus.setArguments(argv[1:])
        processus.readyRead.connect(lambda p=processus: self._lire(p))
        processus.finished.connect(lambda code, _s, p=processus: self._fini(p, code))
        processus.errorOccurred.connect(lambda _e, p=processus: self._introuvable(p))
        self.processus = processus
        processus.start()

    def arreter(self):
        if self.en_cours():
            self.processus.terminate()
            self.statut.setText("Annulation…")

    def _lire(self, processus):
        self.sortie += bytes(processus.readAll()).decode("utf-8", "replace")
        ligne = applications.derniere_ligne(self.sortie)
        if ligne:
            self.statut.setText(ligne)

    def _introuvable(self, processus):
        if processus.error() == QProcess.FailedToStart:
            self.progression.setVisible(False)
            self.annuler.setVisible(False)
            self.statut.setText("Flatpak n'a pas pu démarrer sur ce PC.")
            self.mettre_a_jour_bouton()

    def _fini(self, processus, code):
        self._lire(processus)
        self.progression.setVisible(False)
        self.annuler.setVisible(False)
        installees = launch.installed_flatpaks()
        for identifiant in self.cases:
            self._marquer(identifiant, identifiant in installees)
        reussies = [i for i in self.demandees if i in installees]
        if code == 0:
            self.statut.setText(f"✓ {len(reussies)} application(s) installée(s)")
        else:
            cause = applications.explication_echec(self.sortie)
            detail = applications.derniere_ligne(self.sortie)
            debut = f"{len(reussies)} application(s) installée(s) sur {len(self.demandees)}. " if reussies else ""
            self.statut.setText(debut + "L'installation s'est arrêtée. " + (cause or detail or f"Code {code}."))
        self.mettre_a_jour_bouton()


def build(centre):
    return Page(centre)
