"""« Entourer » : le texte lu, les sites et adresses trouvés, et la fenêtre (docs/entourer.md)."""

import datetime
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "system_files", "usr", "lib", "binixx", "centre")
sys.path.insert(0, os.environ.get("BINIXX_CENTRE", RACINE))

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from binixx_centre import entourer, entourer_fenetre  # noqa: E402

app = QApplication.instance() or QApplication([])


def tsv(*mots):
    """mots : (bloc, ligne, confiance, texte)"""
    return "\n".join(["level\tpage\tblock\tpar\tline\tword\tleft\ttop\twidth\theight\tconf\ttext", "1\t1\t0\t0\t0\t0\t0\t0\t9\t9\t-1\t"]
                     + [f"5\t1\t{b}\t1\t{li}\t1\t0\t0\t9\t9\t{c}\t{t}" for b, li, c, t in mots])


FACTURE = tsv((1, 1, 96, "Facture"), (1, 1, 90, "1187"), (1, 1, 8, "|"), (1, 2, 91, "www.exemple.fr/payer"), (2, 1, 92, "contact@exemple.fr"))


class Lecture(unittest.TestCase):
    def test_lignes_blocs_et_bruit(self):
        self.assertEqual(entourer.texte_lu(FACTURE), "Facture 1187\nwww.exemple.fr/payer\n\ncontact@exemple.fr")
        for vide in ("", "n'importe quoi", tsv((1, 1, 90, "|"), (1, 1, 90, "—")), tsv((1, 1, 3, "mot"))):
            self.assertEqual(entourer.texte_lu(vide), "")

    def test_sites_et_adresses(self):
        t = entourer.trouvailles
        self.assertEqual(t("Voir www.exemple.fr/payer. Ou contact@exemple.fr, merci."),
                         [("site", "https://www.exemple.fr/payer", "exemple.fr"), ("adresse", "contact@exemple.fr", "contact@exemple.fr")])
        for rien in ("Total : 84.50 euros", "fichier.txt", "javascript:alert(1)", "file:///etc/passwd", "http://localhost/", "M.Dupont", "la fin.De la page", "www.exemple"):
            self.assertEqual(t(rien), [], rien)

    def test_sites_d_autres_pays(self):
        for site in ("www.example.de", "example.co.uk", "www.exemple.es/prix"):
            self.assertEqual(entourer.trouvailles(f"Voir {site} demain")[0][:2], ("site", "https://" + site), site)

    def test_le_vrai_domaine_est_montre(self):
        self.assertEqual(entourer.trouvailles("https://ma-banque.fr.pirate.com/x")[0][2], "ma-banque.fr.pirate.com")
        self.assertEqual(entourer.trouvailles("https://ma-banque.fr@pirate.com/x"), [])
        self.assertEqual(len(entourer.trouvailles("a1.fr b2.fr c3.fr d4.fr a1.fr")), 3)

    def test_recherche(self):
        self.assertEqual(entourer.commande_recherche(" deux\n mots "), ["firefox", "--search", "deux mots"])
        self.assertEqual(entourer.commande_recherche("--profile /tmp")[2], "profile /tmp")
        self.assertEqual(entourer.commande_recherche(" -- "), [])
        self.assertLessEqual(len(entourer.commande_recherche("mot " * 500)[2]), entourer.MAX_RECHERCHE)

    def test_enregistrer_sans_ecraser(self):
        quand = datetime.datetime(2026, 12, 27, 9, 5, 3)
        with tempfile.TemporaryDirectory() as d:
            un = entourer.nouveau_fichier(quand, d)
            self.assertEqual(os.path.basename(un), "Entouré le 2026-12-27 à 09.05.03.png")
            open(un, "w").close()
            self.assertEqual(os.path.basename(entourer.nouveau_fichier(quand, d)), "Entouré le 2026-12-27 à 09.05.03 (2).png")

    def test_presse_papiers_absent(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError):
            self.assertFalse(entourer.copier("x"))


class LaFenetre(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)
        photo = QImage(1600, 1000, QImage.Format_RGB32)
        photo.fill(QColor("#336699"))
        self.lues = []
        self.f = entourer_fenetre.Fenetre(photo, self.dossier.name, lire=self.lues.append)
        self.f.resize(800, 500)
        self.f.source = lambda: entourer_fenetre.QRectF(photo.rect())      # l'écran de test n'a pas cette taille
        self.f.show()
        self.addCleanup(self.f.close)

    def entourer(self, *points):
        QTest.mousePress(self.f, Qt.LeftButton, Qt.NoModifier, QPoint(*points[0]))
        for p in points[1:]:
            QTest.mouseMove(self.f, QPoint(*p))
        QTest.mouseRelease(self.f, Qt.LeftButton, Qt.NoModifier, QPoint(*points[-1]))

    def noms(self):
        return [b.accessibleName() for b in self.f.choix]

    def test_entourer_puis_copier(self):
        self.entourer((100, 100), (300, 100), (300, 200), (100, 200))
        self.assertEqual((self.lues[0].width(), self.lues[0].height()), (440, 240))     # deux pixels par point, et la marge
        self.assertEqual(self.noms(), [])
        self.f.lu(FACTURE)
        self.assertEqual(self.noms(), ["Copier le texte", "Ouvrir exemple.fr", "Écrire à contact@exemple.fr", "Copier l'image",
                                       "Enregistrer l'image", "Chercher sur Internet"])
        self.assertEqual(self.f.panneau.findChildren(entourer_fenetre.QLabel), [])     # des boutons, pas d'explications
        for bouton in self.f.choix:     # chacun entier dans le panneau, avec la place de son texte
            self.assertTrue(self.f.panneau.rect().contains(bouton.geometry()), bouton.accessibleName())
            self.assertGreaterEqual(bouton.height(), bouton.sizeHint().height())
        self.assertTrue(self.f.rect().contains(self.f.panneau.geometry()))
        with mock.patch.object(entourer, "copier", return_value=True) as copier:
            QTest.keyClick(self.f.choix[0], Qt.Key_Return)
            copier.assert_called_once_with("Facture 1187\nwww.exemple.fr/payer\n\ncontact@exemple.fr")
        self.assertTrue(self.f.fini)

    def test_rien_ne_part_sans_un_clic(self):
        with mock.patch.object(entourer_fenetre.launch, "_start") as lancer, mock.patch.object(entourer_fenetre.launch, "open_url") as ouvrir:
            self.entourer((100, 100), (300, 200))
            self.f.lu(FACTURE)
            lancer.assert_not_called()
            ouvrir.assert_not_called()

    def test_sans_texte(self):
        self.entourer((10, 10), (300, 200))
        self.f.lu("")
        self.assertEqual(self.noms(), ["Copier l'image", "Enregistrer l'image"])

    def test_le_panneau_reste_a_l_ecran(self):
        for points in (((700, 400), (798, 498)), ((2, 2), (60, 40)), ((2, 2), (797, 497))):
            self.entourer(*points)
            self.f.lu(FACTURE)
            self.assertTrue(self.f.rect().contains(self.f.panneau.geometry()), points)

    def test_un_clic_n_est_pas_un_trace(self):
        self.entourer((100, 100), (103, 102))
        self.assertEqual(self.lues, [])

    def test_clavier(self):
        QTest.keyClick(self.f, Qt.Key_Return)
        self.assertEqual(self.lues[0].width(), 1600)
        QTest.keyClick(self.f, Qt.Key_Escape)
        self.assertIsNone(self.f.zone)
        self.assertTrue(self.f.isVisible())
        QTest.keyClick(self.f, Qt.Key_Escape)
        self.assertFalse(self.f.isVisible())

    def test_un_echec_se_dit(self):
        self.entourer((100, 100), (300, 200))
        self.f.lu(FACTURE)
        with mock.patch.object(entourer, "copier", return_value=False):
            self.f.choix[0].click()
        self.assertEqual((self.f.fini, self.noms()), (False, ["Entourer à nouveau"]))


if __name__ == "__main__":
    unittest.main()
