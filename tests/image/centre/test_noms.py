"""Tests des noms clairs des applications (binixx_centre/noms.py).

python3 -m unittest discover -s tests/image/centre -p 'test_noms.py'
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

DEPOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")
sys.path.insert(0, os.environ.get("BINIXX_CENTRE", os.path.join(DEPOT, "system_files/usr/lib/binixx/centre")))
LISTE = os.path.join(DEPOT, "system_files/usr/share/binixx/noms/noms.tsv")

from binixx_centre import noms, recherche  # noqa: E402

DOLPHIN = """[Desktop Entry]
Name=Dolphin
Name[de]=Dolphin
Name[fr]=Dolphin
GenericName=File Manager
GenericName[fr]=Gestionnaire de fichiers
Keywords=files;explorer;
Keywords[fr]=fichiers;
Exec=dolphin %u
Icon=org.kde.dolphin
Type=Application
Actions=NewWindow;

[Desktop Action NewWindow]
Name=New Window
Name[fr]=Nouvelle fenêtre
Exec=dolphin --new-window
"""


class Liste(unittest.TestCase):
    def test_complete_et_sans_doublon(self):
        liste = noms.lire(LISTE)
        with open(LISTE, encoding="utf-8") as fichier:
            lignes = [x for x in fichier if x.strip() and not x.startswith("#")]
        self.assertEqual(len(liste), len(lignes))
        francais = [x[0] for x in liste.values()]
        self.assertEqual(len(francais), len(set(francais)))
        for nom in francais:
            self.assertLessEqual(len(nom), 18, f"« {nom} » serait coupé dans la grille")

    def test_le_catalogue_dit_les_memes_noms(self):
        # « Mon logiciel Windows » doit citer l'application par le nom que l'on voit ensuite dans le menu
        liste = noms.lire(LISTE)
        with open(os.path.join(DEPOT, "system_files/usr/share/binixx/catalogue-windows/catalogue.tsv"), encoding="utf-8") as fichier:
            for ligne in fichier:
                champs = ligne.rstrip("\n").split("\t")
                if len(champs) > 5 and champs[4] in liste:
                    self.assertTrue(champs[5].startswith(liste[champs[4]][0]), champs[:6])

    def test_liste_absente(self):
        self.assertEqual(noms.lire("/absent"), {})


class Renommer(unittest.TestCase):
    def test_un_lanceur(self):
        texte = noms.renommer(DOLPHIN, "Fichiers", "Files", "Explorateur de fichiers")
        bloc, action = texte.split("\n[Desktop Action NewWindow]\n")
        lignes = bloc.splitlines()
        for attendu in ("Name=Files", "Name[fr]=Fichiers", "Name[de]=Dolphin", "GenericName[fr]=Explorateur de fichiers", "GenericName=File Manager",
                        "Keywords=files;explorer;Dolphin;", "Keywords[fr]=fichiers;Dolphin;", "Exec=dolphin %u"):
            self.assertEqual(lignes.count(attendu), 1, attendu)
        cles = [x.split("=")[0] for x in lignes if "=" in x]
        self.assertEqual(len(cles), len(set(cles)))
        self.assertIn("Name[fr]=Nouvelle fenêtre", action)

    def test_deux_fois_ne_change_plus_rien(self):
        une = noms.renommer(DOLPHIN, "Fichiers", "Files", "Explorateur de fichiers")
        self.assertEqual(sorted(noms.renommer(une, "Fichiers", "Files", "Explorateur de fichiers").split()), sorted(une.split()))

    def test_un_dossier(self):
        with tempfile.TemporaryDirectory() as dossier, mock.patch.dict(os.environ, {"BINIXX_NOMS": LISTE}):
            chemin = os.path.join(dossier, "org.kde.dolphin.desktop")
            with open(chemin, "w", encoding="utf-8") as fichier:
                fichier.write(DOLPHIN)
            sortie = []
            self.assertEqual(noms.main(dossier, sortie.append), 0)
            self.assertEqual(sortie, ["org.kde.dolphin : Fichiers"])
            lanceur = recherche.lire_lanceur(chemin)
            self.assertEqual((lanceur["nom"], "Dolphin" in lanceur["mots"]), ("Fichiers", True))


class Session(unittest.TestCase):
    OKULAR = "[Desktop Entry]\nType=Application\nName=Okular\nExec=/usr/bin/flatpak run org.kde.okular %U\n"

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.session, self.flatpak, self.image = (os.path.join(dossier.name, x) for x in ("session", "flatpak", "image"))
        os.mkdir(self.flatpak)
        os.mkdir(self.image)
        liste = mock.patch.dict(os.environ, {"BINIXX_NOMS": LISTE})
        liste.start()
        self.addCleanup(liste.stop)
        self.source = os.path.join(self.flatpak, "org.kde.okular.desktop")
        self.copie = os.path.join(self.session, "org.kde.okular.desktop")
        self.ecrire(self.source, self.OKULAR)

    def ecrire(self, chemin, texte):
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(texte)

    def lire(self, chemin):
        with open(chemin, encoding="utf-8") as fichier:
            return fichier.read()

    def accorder(self):
        return noms.accorder_session(self.session, (self.flatpak,), self.image)

    def test_copie_mise_a_jour_et_retrait(self):
        self.assertEqual(self.accorder(), (["org.kde.okular"], []))
        self.assertEqual(recherche.lire_lanceur(self.copie)["nom"], "Lecteur PDF")
        self.assertIn("Exec=/usr/bin/flatpak run org.kde.okular %U", self.lire(self.copie))
        self.assertEqual(self.lire(self.source), self.OKULAR)
        self.assertEqual(self.accorder(), ([], []))
        self.assertEqual(os.listdir(self.session), ["org.kde.okular.desktop"])
        self.ecrire(self.source, self.OKULAR.replace("%U", "--neuf %U"))
        self.assertEqual(self.accorder(), (["org.kde.okular"], []))
        self.assertIn("--neuf", self.lire(self.copie))
        os.remove(self.source)
        self.assertEqual(self.accorder(), ([], ["org.kde.okular"]))
        self.assertEqual(os.listdir(self.session), [])

    def test_ce_que_l_utilisateur_a_fait_reste(self):
        self.ecrire(self.copie, self.OKULAR.replace("Okular", "Mes PDF"))
        self.assertEqual(self.accorder(), ([], []))
        self.assertIn("Mes PDF", self.lire(self.copie))
        os.remove(self.copie)
        self.accorder()
        modifie = self.lire(self.copie).replace("Lecteur PDF", "Mes PDF")
        self.ecrire(self.copie, modifie)
        self.assertEqual(self.accorder(), ([], []))
        os.remove(self.source)
        self.assertEqual(self.accorder(), ([], []))
        self.assertEqual(self.lire(self.copie), modifie)

    def test_deja_dans_l_image_ou_illisible(self):
        self.ecrire(self.source, "rien")
        self.assertEqual(self.accorder(), ([], []))
        self.ecrire(self.source, self.OKULAR)
        self.ecrire(os.path.join(self.image, "org.kde.okular.desktop"), self.OKULAR)
        self.assertEqual(self.accorder(), ([], []))


class Recherche(unittest.TestCase):
    def test_un_flatpak_non_renomme_l_est_a_l_affichage(self):
        with tempfile.TemporaryDirectory() as dossier, mock.patch.dict(os.environ, {"BINIXX_NOMS": LISTE}):
            with open(os.path.join(dossier, "org.kde.okular.desktop"), "w", encoding="utf-8") as fichier:
                fichier.write("[Desktop Entry]\nType=Application\nName=Okular\nGenericName[fr]=Afficheur de documents\nExec=okular\n")
            liste = recherche.lanceurs([dossier], "fr")
            self.assertEqual(liste[0]["nom"], "Lecteur PDF")
            for mot in ("okular", "lecteur", "pdf"):
                self.assertEqual([r.titre for r in recherche.chercher_applications([mot], liste)], ["Lecteur PDF"], mot)
            # une autre langue que le français et l'anglais garde le nom d'origine
            self.assertEqual(recherche.lanceurs([dossier], "de")[0]["nom"], "Okular")


if __name__ == "__main__":
    unittest.main()
