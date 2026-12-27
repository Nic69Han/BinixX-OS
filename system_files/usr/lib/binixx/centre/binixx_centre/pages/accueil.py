"""Accueil : les premiers pas d'un utilisateur qui vient de Windows."""

from PySide6.QtWidgets import QFrame, QGridLayout, QLabel

from .. import launch, theme, widgets

ORDER = 10
KEY = "accueil"
TITLE = "Accueil"
ICONE = "home"
ACCENT = theme.ACCENTS["bleu"]

# (titre, action, icône, couleur)
TUILES = [
    ("Me connecter à Internet", lambda centre: launch.open_settings("kcm_networkmanagement"), "wifi", theme.ACCENTS["cyan"]),
    ("Récupérer mes fichiers Windows", lambda centre: centre.show_page("migration"), "folder", theme.ACCENTS["vert"]),
    ("Retrouver mes logiciels Windows", lambda centre: centre.show_page("catalogue"), "search", theme.ACCENTS["orange"]),
    ("Installer des applications", lambda centre: centre.show_page("applications"), "download", theme.ACCENTS["violet"]),
    ("Brancher OneDrive", lambda centre: launch.open_app("binixx-onedrive"), "cloud", theme.ACCENTS["bleu"]),
    ("Choisir clair ou sombre", lambda centre: centre.show_page("ambiances"), "sun", theme.ACCENTS["ambre"]),
]


def build(centre):
    contenu, page = widgets.page_de_cartes()
    page.setSpacing(18)
    page.addWidget(widgets.entete("Bienvenue", "home", ACCENT))
    page.addWidget(widgets.Grille([widgets.Tuile(titre, lambda _=False, a=action: a(centre), icone, couleurs)
                                   for titre, action, icone, couleurs in TUILES]))
    page.addStretch(1)
    return widgets.defilante(contenu)
