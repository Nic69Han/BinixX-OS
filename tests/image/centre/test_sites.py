"""Tests des sites en applications (binixx_centre/sites.py et sa page).

python3 -m unittest discover -s tests/image/centre -p 'test_sites.py'
"""

import os
import shlex
import sys
import tempfile
import unittest
import xml.dom.minidom
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DEPOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")
sys.path.insert(0, os.environ.get("BINIXX_CENTRE", os.path.join(DEPOT, "system_files/usr/lib/binixx/centre")))

from binixx_centre import recherche, sites  # noqa: E402

try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    QApplication = None


class Adresse(unittest.TestCase):
    def test_ce_que_l_on_tape(self):
        for tape, attendu in (("impots.gouv.fr", "https://impots.gouv.fr/"), ("  HTTPS://Banque.fr/Compte?a=1&b=2 ", "https://banque.fr/Compte?a=1&b=2"),
                              ("http://serveur:8080", "http://serveur:8080/"), ("serveur:8080/erp", "https://serveur:8080/erp"),
                              ("https://é.fr/été", "https://xn--9ca.fr/%C3%A9t%C3%A9"), ("a.fr/x%20y#/accueil", "https://a.fr/x%20y#/accueil")):
            self.assertEqual(sites.adresse(tape), attendu, tape)

    def test_ce_qui_est_refuse(self):
        for tape in ("", "   ", "deux mots", "javascript:alert(1)", "file:///etc/passwd", "mailto:a@b.fr", "https://", "https://moi:secret@a.fr/",
                     "https://a.fr:99999/", "https://-a.fr", "https://a..fr", "a.fr\nExec=x", "https://$(id).fr", "x" * 3000):
            with self.assertRaises(ValueError, msg=repr(tape)) as refus:
                sites.adresse(tape)
            self.assertRegex(str(refus.exception), r"\.$")

    def test_rien_ne_sort_de_la_ligne_exec(self):
        for tape in ('a.fr/"$(id)`x`\\', "a.fr/?q=';ls", "a.fr/%f/%U"):
            texte = sites.lanceur("X", sites.adresse(tape), "/i.svg")
            exec_ = next(x for x in texte.splitlines() if x.startswith("Exec="))[5:]
            self.assertFalse(set("$`\\") & set(exec_), exec_)
            mots = shlex.split(exec_)
            self.assertEqual((len(mots), mots[0]), (2, sites.OUTIL))
            self.assertEqual(mots[1].replace("%%", "%"), sites.adresse(tape))

    def test_nom_propose(self):
        self.assertEqual(sites.nom_propose("https://www.impots.gouv.fr/"), "Impots")
        self.assertEqual(sites.nom_propose("https://app.sage.com/x"), "Sage")

    def test_fenetre_comme_les_lanceurs_fournis(self):
        # même règle que les applications web déjà dans l'image (Outlook, Slack…)
        dossier = os.path.join(DEPOT, "system_files/usr/share/applications")
        vus = 0
        for fichier in os.listdir(dossier):
            if fichier.startswith("binixx-webapp-"):
                with open(os.path.join(dossier, fichier), encoding="utf-8") as contenu:
                    champs = dict(x.rstrip("\n").split("=", 1) for x in contenu if "=" in x)
                self.assertEqual(sites.classe_de_fenetre(champs["Exec"].split()[1]), champs["StartupWMClass"])
                vus += 1
        self.assertGreater(vus, 5)


class Ajouter(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.maison = dossier.name

    def test_ajouter_trouver_retirer(self):
        site = sites.ajouter("impots.gouv.fr", "Mes impôts", self.maison)
        self.assertEqual(os.path.basename(site["chemin"]), "binixx-site-mes-impots.desktop")
        self.assertEqual(sites.liste(self.maison), [site])
        lanceur = recherche.lire_lanceur(site["chemin"])
        self.assertEqual(lanceur["nom"], "Mes impôts")
        with open(lanceur["icone"], encoding="utf-8") as icone:
            self.assertIn(">M</text>", icone.read())
        self.assertTrue(sites.retirer(site["chemin"], self.maison))
        self.assertEqual(sites.liste(self.maison), [])
        self.assertFalse(os.path.exists(lanceur["icone"]))

    def test_deux_noms_voisins_et_un_doublon(self):
        un = sites.ajouter("a.fr", "日本", self.maison)
        deux = sites.ajouter("b.fr", "東京", self.maison)
        self.assertNotEqual(un["chemin"], deux["chemin"])
        sites.ajouter("c.fr", "Été", self.maison)
        for nom in ("ÉTÉ !", "日本"):
            with self.assertRaisesRegex(ValueError, "existe déjà"):
                sites.ajouter("d.fr", nom, self.maison)
        self.assertEqual(len(sites.liste(self.maison)), 3)

    def test_nom_piege(self):
        site = sites.ajouter("a.fr", "A\nExec=mal & <b>\\n", self.maison)
        with open(site["chemin"], encoding="utf-8") as fichier:
            self.assertEqual(sum(x.startswith("Exec=") for x in fichier), 1)
        self.assertEqual(sites.liste(self.maison)[0]["nom"], site["nom"])
        for nom in ("<", "&co", "日本"):
            xml.dom.minidom.parseString(sites.icone(nom))

    def test_ne_retire_que_les_siens(self):
        os.makedirs(os.path.join(self.maison, ".local/share/applications"))
        autre = os.path.join(self.maison, ".local/share/applications/binixx-site-autre.desktop")
        with open(autre, "w", encoding="utf-8") as fichier:
            fichier.write("[Desktop Entry]\nName=Autre\n")
        self.assertFalse(sites.retirer(autre, self.maison))
        self.assertFalse(sites.retirer("/etc/passwd", self.maison))
        self.assertTrue(os.path.exists(autre))


@unittest.skipIf(QApplication is None, "PySide6 absent")
class LaPage(unittest.TestCase):
    def test_ajouter_puis_retirer(self):
        QApplication.instance() or QApplication([])
        from binixx_centre.pages import sites as page_sites
        with tempfile.TemporaryDirectory() as maison, mock.patch.dict(os.environ, {"HOME": maison}):
            page = page_sites.build(mock.Mock())
            self.assertTrue(page.titre.isHidden())
            page.bouton.click()
            self.assertIn("Tapez l'adresse", page.message.text())
            page.adresse.setText("www.impots.gouv.fr")
            self.assertEqual(page.nom.placeholderText(), "Impots")
            page.bouton.click()
            self.assertIn("est dans le menu", page.message.text())
            self.assertEqual((page.adresse.text(), len(page.lignes), page.titre.isHidden()), ("", 1, False))
            with mock.patch.object(page_sites.launch, "open_desktop_file") as ouvrir:
                page.lignes[0].bouton.click()
            ouvrir.assert_called_once_with(sites.liste()[0]["chemin"])
            page.lignes[0].retirer.click()
            self.assertEqual((page.lignes, sites.liste()), ([], []))


if __name__ == "__main__":
    unittest.main()
