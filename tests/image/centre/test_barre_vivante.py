"""Tests de la barre qui s'agrandit, sans Qt : calcul, applications et fichiers montrés, ouverture, échange avec le menu de démarrage.

python3 -m unittest discover -s tests/image/centre -p 'test_barre_vivante.py'
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.join(ICI, "../../..")
RACINE = os.environ.get("BINIXX_CENTRE", os.path.join(DEPOT, "system_files/usr/lib/binixx/centre"))
sys.path.insert(0, RACINE)
PARTAGE = os.path.join(DEPOT, "system_files/usr/share/binixx")
DONNEES = {"BINIXX_CATALOGUE": os.path.join(PARTAGE, "catalogue-windows/catalogue.tsv"),
           "BINIXX_PARAMETRES": os.path.join(PARTAGE, "parametres/parametres.tsv")}

from binixx_centre import barre_vivante as vivante  # noqa: E402
from binixx_centre import launch, recherche  # noqa: E402


def lanceur(ident, nom, icone="i"):
    return {"id": ident, "chemin": f"/usr/share/applications/{ident}.desktop", "nom": nom, "generique": "", "commentaire": "Pour essayer",
            "mots": [], "icone": icone}


class Plasma:
    """Un bureau qui répond aux scripts : il a soit le menu, soit la barre qui s'agrandit."""

    def __init__(self, vivante_en_place=False, obeit=True, repond=True):
        self.en_place, self.obeit, self.repond, self.scripts = vivante_en_place, obeit, repond, []

    def __call__(self, argv, timeout=120):
        self.scripts.append(argv[-1])
        if not self.repond:
            return 1, ""
        if "echanges=" in argv[-1]:
            if self.obeit:
                self.en_place = not self.en_place
            return 0, f's "echanges={int(self.obeit)}"'
        return 0, f's "vivante={int(self.en_place)} menu={int(not self.en_place)}"'


class Calcul(unittest.TestCase):
    def test_calculs(self):
        for texte, attendu in (("12*7,5", "90"), ("1 200 + 300", "1500"), ("20% * 50", "10"), ("(2+3)x4", "20"), ("1/3", "0,3333333333"),
                               ("0,1+0,2", "0,3"), ("2^10", "1024"), ("5-8", "-3"), ("3-3", "0"), ("007+1", "8"), ("10÷4", "2,5")):
            with self.subTest(texte=texte):
                self.assertEqual(vivante.calcul(texte), attendu)

    def test_ce_qui_n_est_pas_un_calcul(self):
        for texte in ("", "word", "12", "24/12/2026", "24-12-2026", "5-", "1/0", "9**9**9", "100000^90", "__import__('os')", "1,2,3+1", "a+1",
                      "(" * 90 + "1+1", "1+1" * 60, "(-8)^0,5"):
            with self.subTest(texte=texte):
                self.assertIsNone(vivante.calcul(texte))


class Recherche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(os.environ, DONNEES):
            cls.index = recherche.Index(applications=[lanceur("firefox", "Firefox")])

    def test_word_propose_l_equivalent(self):
        titres = {g["titre"]: g["elements"] for g in vivante.chercher("word", self.index)}
        self.assertEqual(titres["Logiciels Windows"][0]["action"], ["centre", "catalogue", "word"])
        self.assertTrue(titres["Logiciels Windows"][0]["icone"].startswith("data:image/svg+xml;base64,"))

    def test_le_calcul_passe_devant(self):
        groupe = vivante.chercher("12*7,5", self.index)[0]
        self.assertEqual((groupe["titre"], groupe["elements"][0]["titre"]), ("Calcul", "12*7,5 = 90"))
        self.assertEqual(groupe["elements"][0]["action"], ["copier", "90"])

    def test_fichiers(self):
        with tempfile.TemporaryDirectory() as dossier:
            present = os.path.join(dossier, "facture.pdf")
            open(present, "w").close()
            groupes = vivante.chercher_fichiers("facture", lambda argv, timeout=0: (0, f"{present}\n{dossier}/disparu.pdf\n"))
        self.assertEqual([[e["titre"] for e in g["elements"]] for g in groupes], [["facture.pdf"]])
        self.assertEqual(vivante.chercher_fichiers("facture", lambda argv, timeout=0: (1, "")), [])


class Accueil(unittest.TestCase):
    def test_favoris_du_menu_dans_l_ordre(self):
        liste = [lanceur(i, i) for i in ("org.kde.dolphin", "org.mozilla.firefox", "org.autre")]
        with tempfile.NamedTemporaryFile("w", suffix="rc") as fichier:
            fichier.write("[General]\nPrepend=preferred://browser;absente.desktop;org.kde.dolphin.desktop;org.mozilla.firefox.desktop\n")
            fichier.flush()
            trouves = vivante.favoris(liste, fichier.name, lambda *a, **k: (1, ""))
            self.assertEqual([x["id"] for x in trouves], ["org.mozilla.firefox", "org.kde.dolphin"])
            autre = vivante.favoris(liste, fichier.name, lambda *a, **k: (0, "org.autre.desktop\n"))
            self.assertEqual(autre[0]["id"], "org.autre")
        self.assertEqual(vivante.favoris(liste, "/absent", lambda *a, **k: (1, "")), [])

    def test_toutes_les_applications_par_ordre_alphabetique(self):
        page = vivante.accueil([lanceur("z", "Zèbre"), lanceur("e", "Écran"), lanceur("d", "dossier")], lambda *a, **k: (1, ""), "/absent", "/absent")
        self.assertEqual([x["titre"] for x in page["applications"]], ["dossier", "Écran", "Zèbre"])
        self.assertEqual(page["applications"][0]["action"], ["lanceur", "/usr/share/applications/d.desktop"])

    def test_fichiers_recents(self):
        with tempfile.TemporaryDirectory() as dossier:
            for nom in ("vieux.txt", "été & fêtes.pdf"):
                open(os.path.join(dossier, nom), "w").close()
            liste = os.path.join(dossier, "recents.xbel")
            with open(liste, "w", encoding="utf-8") as fichier:
                fichier.write(f'''<?xml version="1.0"?><xbel xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
<bookmark href="file://{dossier}/vieux.txt" modified="2026-01-01T00:00:00Z" visited="2026-01-01T00:00:00Z"/>
<bookmark href="file://{dossier}/disparu.txt" modified="2026-12-01T00:00:00Z"/>
<bookmark href="https://exemple.fr/" modified="2026-12-02T00:00:00Z"/>
<bookmark href="file://{dossier}/%C3%A9t%C3%A9%20&amp;%20f%C3%AAtes.pdf" modified="2026-06-01T00:00:00Z"><info><metadata>
<mime:mime-type type="application/pdf"/></metadata></info></bookmark></xbel>''')
            trouves = vivante.recents(liste)
        self.assertEqual([x["titre"] for x in trouves], ["été & fêtes.pdf", "vieux.txt"])
        self.assertEqual(trouves[0]["icone"], "application-pdf")
        self.assertEqual(vivante.recents("/absent"), [])


class Ouvrir(unittest.TestCase):
    def test_seuls_les_genres_connus(self):
        for action in (None, [], "ls", ["shell", "ls"], ["copier", "1"], ["lanceur"], [["lanceur"]], {"a": 1}, ["lanceur", 3]):
            with self.subTest(action=action):
                self.assertFalse(vivante.ouvrir(action, launch))

    def test_ouvre_un_lanceur(self):
        ouverts = []
        centre = type("Centre", (), {"open_desktop_file": staticmethod(lambda chemin: ouverts.append(chemin) or True)})
        self.assertTrue(vivante.ouvrir(["lanceur", "/x.desktop"], centre))
        self.assertEqual(ouverts, ["/x.desktop"])


class Echange(unittest.TestCase):
    def test_essayer_puis_revenir(self):
        plasma = Plasma()
        self.assertFalse(vivante.etat(plasma))
        self.assertTrue(vivante.activer(True, plasma)[0])
        self.assertTrue(vivante.etat(plasma))
        self.assertTrue(vivante.activer(False, plasma)[0])
        self.assertFalse(vivante.etat(plasma))
        retour = next(s for s in reversed(plasma.scripts) if "echanges=" in s)
        self.assertIn('writeConfig("icon", "binixx")', retour)

    def test_deja_en_place(self):
        plasma = Plasma(True)
        self.assertTrue(vivante.activer(True, plasma)[0])
        self.assertFalse(any("echanges=" in s for s in plasma.scripts))

    def test_echecs(self):
        self.assertFalse(vivante.activer(True, Plasma(repond=False))[0])
        self.assertFalse(vivante.activer(True, Plasma(obeit=False))[0])

    def test_l_ancien_n_est_retire_qu_apres_le_nouveau(self):
        script = vivante.script_d_echange("a", "b")
        self.assertLess(script.index('addWidget("b")'), script.index("continue"))
        self.assertLess(script.index("continue"), script.index(".remove()"))

    def test_le_menu_revient_comme_dans_la_disposition_d_origine(self):
        with open(os.path.join(DEPOT, "system_files/usr/share/plasma/look-and-feel/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"),
                  encoding="utf-8") as fichier:
            origine = fichier.read().replace("'", '"')
        for cle, valeur in vivante.REGLAGES_MENU:
            self.assertIn(f'writeConfig("{cle}", {json.dumps(valeur)})', origine)


class LigneDeCommande(unittest.TestCase):
    def test_chercher_en_hexadecimal(self):
        lignes = []
        with mock.patch.dict(os.environ, DONNEES):
            self.assertEqual(vivante.main(["chercher", "2*3".encode().hex()], lignes.append), 0)
        reponse = json.loads(lignes[0])
        self.assertEqual((reponse["genre"], reponse["texte"], reponse["groupes"][0]["elements"][0]["titre"]), ("chercher", "2*3", "2*3 = 6"))

    def test_entrees_refusees(self):
        for argv in (["chercher", "pas du hexa"], ["session", "tout-effacer"], ["autre"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), open(os.devnull, "w") as rien:
                erreurs, sys.stderr = sys.stderr, rien
                try:
                    vivante.main(argv)
                finally:
                    sys.stderr = erreurs
        self.assertEqual(vivante.main(["ouvrir", b"{".hex()]), 1)


if __name__ == "__main__":
    unittest.main()
