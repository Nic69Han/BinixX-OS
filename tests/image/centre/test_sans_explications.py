"""Pas d'explications dans l'interface (CLAUDE.md) : un titre, une icône, un bouton. Ce test empêche les phrases de revenir."""

import glob
import os
import re
import sys
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(ICI)))
CENTRE = os.environ.get("BINIXX_CENTRE") or os.path.join(RACINE, "system_files/usr/lib/binixx/centre")
sys.path.insert(0, CENTRE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DONNEES = os.path.join(RACINE, "system_files/usr/share/binixx")

try:
    from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel, QWidget
    AVEC_QT = True
except ImportError:
    AVEC_QT = False

LONGUEUR = 70                       # au-delà, un texte n'est plus un titre, un nom ou un état
PHRASE = re.compile(r"[.;!?] +\w+|: +(\w+ ){3}")      # une phrase qui en suit une autre
LANCEURS = os.path.join(RACINE, "system_files/usr/share/applications")
if not os.path.isdir(LANCEURS):     # dans l'image, les tests sont montés à part
    LANCEURS = "/usr/share/applications"


def bavard(texte):
    texte = re.sub(r"<[^>]+>", "", texte)
    return len(texte) > LONGUEUR or bool(PHRASE.search(texte))


class Regle(unittest.TestCase):
    def test_le_controle_reconnait_une_explication(self):
        for texte in ("Pour s'y retrouver quand on vient de Windows : cherchez un réglage par son nom de Windows.",
                      "C'est fait. Redémarrez le PC maintenant."):
            self.assertTrue(bavard(texte), texte)
        for texte in ("Réinitialiser le bureau", "Ce PC est-il prêt ?", "Windows + Maj + T", "VLC  ·  Propriétaire"):
            self.assertFalse(bavard(texte), texte)

    def test_les_lanceurs_n_ont_ni_sous_titre_ni_info_bulle(self):
        lanceurs = glob.glob(os.path.join(LANCEURS, "binixx-*.desktop"))
        self.assertTrue(lanceurs)
        for chemin in lanceurs:
            with open(chemin, encoding="utf-8") as fichier:
                texte = fichier.read()
            self.assertNotRegex(texte, r"(?m)^(Comment|GenericName)", chemin)
            self.assertRegex(texte, r"(?m)^Keywords=", chemin)      # leurs mots servent à la recherche

    def test_les_demandes_n_ont_qu_un_titre(self):
        from binixx_centre import demandes
        for nom, demande in demandes.DEMANDES.items():
            self.assertFalse(bavard(demande.titre), nom)
            if nom != "bluetooth_non":          # la souris peut s'arrêter : on le dit avant
                self.assertEqual(demande.precision, "", nom)


@unittest.skipUnless(AVEC_QT, "PySide6 absent")
class Pages(unittest.TestCase):
    def test_aucune_page_n_explique(self):
        from binixx_centre import app, theme
        if os.path.isdir(DONNEES):          # hors de l'image : les listes du dépôt
            fichiers = {"BINIXX_PARAMETRES": "parametres/parametres.tsv", "BINIXX_CATALOGUE": "catalogue-windows/catalogue.tsv",
                        "BINIXX_RACCOURCIS": "raccourcis/raccourcis.tsv", "BINIXX_LICENCES": "catalogue-windows/licences.tsv"}
            remplacement = mock.patch.dict(os.environ, {cle: os.path.join(DONNEES, nom) for cle, nom in fichiers.items()})
            remplacement.start()
            self.addCleanup(remplacement.stop)
        qt = QApplication.instance() or QApplication([])
        qt.setStyleSheet(theme.STYLE)
        centre = app.Centre()
        self.assertEqual(centre.errors, [])
        self.assertGreaterEqual(len(centre.widgets), 9)
        for cle, page in centre.widgets.items():
            for widget in page.findChildren(QWidget):
                self.assertEqual(widget.toolTip(), "", cle)
                if isinstance(widget, (QLabel, QAbstractButton)):
                    self.assertFalse(bavard(widget.text()), f"page {cle} : « {widget.text()} »")
        centre.close()


if __name__ == "__main__":
    unittest.main()
