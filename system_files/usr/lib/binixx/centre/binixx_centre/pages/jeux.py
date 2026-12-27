"""Jeux : boutiques et outils à la demande, carte graphique, manettes. Rien n'est installé d'office."""

from PySide6.QtWidgets import QLabel, QWidget

from .. import catalogue, launch, materiel, theme, widgets

ORDER = 50
KEY = "jeux"
TITLE = "Jeux"
ICONE = "gamepad"
ACCENT = theme.ACCENTS["rouge"]

CATEGORIE = "Jeux"
PROTONDB = "https://www.protondb.com/"


def texte_cartes(cartes, variante=""):
    """Le nom des cartes graphiques du PC, et s'il manque le pilote officiel d'une carte NVIDIA."""
    noms = [carte["nom"] for carte in cartes]
    if variante != "nvidia" and any("nvidia" in nom.lower() for nom in noms):
        noms.append("sans pilote NVIDIA")
    return "  ·  ".join(noms) or "Non identifiée"


def variante():
    """VARIANT_ID de /etc/os-release (« nvidia » pour l'image binixx-nvidia), sinon chaîne vide."""
    try:
        with open("/etc/os-release", encoding="utf-8") as fichier:
            for ligne in fichier:
                if ligne.startswith("VARIANT_ID="):
                    return ligne.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""


class Page(QWidget):
    def __init__(self, centre):
        super().__init__()
        self.centre = centre
        self.cartes = []
        self.erreur = ""
        try:
            entrees = catalogue.charger()
        except (OSError, ValueError) as erreur:
            entrees = []
            self.erreur = str(erreur)
        installees = launch.installed_flatpaks()
        fournies = catalogue.fournies()

        contenu, page = widgets.page_de_cartes()
        page.addWidget(widgets.entete("Jeux", ICONE, ACCENT))

        page.addWidget(widgets.section("Mes boutiques", ACCENT))
        if self.erreur:
            page.addWidget(QLabel(f"Le catalogue n'a pas pu être lu : {self.erreur}"))
        for remplacant in catalogue.remplacants(entrees, CATEGORIE):
            _, bouton, action = catalogue.etat(remplacant.entree, installees, fournies)
            autres = [w for w in remplacant.remplace
                      if " : " not in w and catalogue.normaliser(w) not in catalogue.normaliser(remplacant.nom)]
            details = "Remplace " + ", ".join(autres) if autres else ""
            carte = widgets.carte(
                remplacant.nom, "", bouton, (lambda _=False, a=action: launch.executer(a)) if action else None,
                details=details, icone=ICONE, couleurs=ACCENT)
            self.cartes.append(carte)
            page.addWidget(carte)

        page.addWidget(widgets.section("Mon matériel", ACCENT))
        cartes, _ = materiel.cartes_graphiques()
        page.addWidget(widgets.carte("Carte graphique", texte_cartes(cartes, variante()),
                                     "Écrans", lambda: launch.open_settings("kcm_kscreen"),
                                     icone="monitor", couleurs=theme.ACCENTS["indigo"]))
        page.addWidget(widgets.carte("Manettes", "", "Tester et régler", lambda: launch.open_settings("kcm_gamecontroller"),
                                     icone="gamepad", couleurs=theme.ACCENTS["violet"]))
        page.addWidget(widgets.carte("Un jeu ne démarre pas ?", "", "Chercher une solution", lambda: launch.open_url(PROTONDB),
                                     icone="life-buoy", couleurs=theme.ACCENTS["orange"]))
        page.addStretch(1)
        widgets.remplir(self, contenu)


def build(centre):
    return Page(centre)
