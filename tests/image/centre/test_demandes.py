"""Tests des demandes à la barre (docs/barre-ia.md), sans Qt ni modèle : la liste fermée, dire avant de faire, annuler, le journal.

python3 -m unittest discover -s tests/image/centre -p 'test_demandes.py'
"""

import datetime
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.join(ICI, "../../..")
RACINE = os.environ.get("BINIXX_CENTRE", os.path.join(DEPOT, "system_files/usr/lib/binixx/centre"))
sys.path.insert(0, RACINE)
EXEMPLES = os.path.join(RACINE, "../../../share/binixx/comprendre/demandes.tsv")

from binixx_centre import barre_vivante, comprendre, demandes, icones  # noqa: E402

try:
    import numpy
except ImportError:
    numpy = None


class PC:
    """Un PC qui répond comme les vrais outils ; `lents` : ce qui échoue."""

    def __init__(self, **etat):
        self.etat = {"volume": 60, "coupe": False, "lumiere": 50, "bluetooth": False, "wifi": "enabled", "reseau": "full",
                     "imprimantes": "printer HP is idle.", "file": "", "refuse": ()} | etat
        self.vus = []

    def __call__(self, argv, timeout=120, env=None):
        self.vus.append(argv)
        e, mots = self.etat, " ".join(argv)
        if argv[0] in e["refuse"] or set(argv) & set(e["refuse"]):
            return 1, ""
        if "get-volume" in argv:
            return (1, "") if e["volume"] is None else (0, f"Volume: {e['volume'] / 100:.2f}" + (" [MUTED]" if e["coupe"] else ""))
        if "set-volume" in argv:
            e["volume"] = round(float(argv[-1]) * 100)
        elif "set-mute" in argv:
            e["coupe"] = argv[-1] == "1"
        elif argv[-1] in ("brightness", "brightnessMax"):
            return (1, "") if e["lumiere"] is None else (0, f"i {e['lumiere'] if argv[-1] == 'brightness' else 100}\n")
        elif "setBrightness" in argv:
            e["lumiere"] = int(argv[-1])
        elif mots == "bluetoothctl show":
            return (0, "No default controller available") if e["bluetooth"] is None else (0, f"\tPowered: {'yes' if e['bluetooth'] else 'no'}\n")
        elif "power" in argv:
            e["bluetooth"] = argv[-1] == "on"
        elif mots == "nmcli radio wifi":
            return 0, e["wifi"] + "\n"
        elif "connectivity" in argv:
            return (1, "") if e["reseau"] is None or ("check" in argv and e.get("sans_droit")) else (0, e["reseau"] + "\n")
        elif "STATE" in argv:
            return 0, e.get("general", "connected") + "\n"
        elif argv[0] == "kreadconfig6":
            return 0, e.get("silence", "") + "\n"
        elif argv[0] == "lpstat":
            return 0, e["imprimantes"] if "-p" in argv else e["file"]
        return 0, ""

    def changements(self):
        return [a for a in self.vus if {"set-volume", "set-mute", "setBrightness", "power", "on", "off", "cancel", "kwriteconfig6"} & set(a)]


class Liste(unittest.TestCase):
    def test_chaque_demande_est_complete(self):
        self.assertEqual(set(demandes.DEMANDES), set(demandes.PREPARER))
        for nom, demande in demandes.DEMANDES.items():
            with self.subTest(nom=nom):
                self.assertRegex(nom, r"^[a-z_]+$")
                self.assertIn(demande.icone, icones.ICONES)
                self.assertTrue(demande.titre)

    def test_les_exemples_couvrent_la_liste(self):
        lignes = comprendre.lire_exemples(EXEMPLES)
        compte = {}
        for action, _ in lignes:
            compte[action] = compte.get(action, 0) + 1
        self.assertEqual(set(compte), set(demandes.DEMANDES) | {comprendre.AUCUNE})
        self.assertGreaterEqual(min(compte.values()), 4)
        phrases = [p.lower() for _, p in lignes]
        self.assertEqual(len(phrases), len(set(phrases)))

    def test_sans_confirmation_seulement_si_rien_ne_change(self):
        for nom, demande in demandes.DEMANDES.items():
            if demande.direct:
                self.assertIn(demandes.preparer(nom, PC())["geste"][0], ("session", "capture", "entourer", "ouvrir"))


class Preparer(unittest.TestCase):
    def test_rien_ne_change_avant_le_oui(self):
        for nom in demandes.DEMANDES:
            pc = PC()
            with self.subTest(nom=nom):
                prete = demandes.preparer(nom, pc)
                self.assertEqual(pc.changements(), [])
                self.assertEqual(bool(prete["bouton"]), bool(prete["geste"]))
                if prete["geste"]:
                    self.assertIn(prete["geste"][0], demandes.GESTES)

    def test_phrases(self):
        for nom, etat, morceau, geste in (
                ("son_baisser", {}, "de 60 % à 40 %", ("son", 40, False)), ("son_monter", {"volume": 90}, "à 100 %", ("son", 100, False)),
                ("son_monter", {"volume": 100}, "déjà au maximum", None), ("son_couper", {"coupe": True}, "déjà coupé", None),
                ("son_panne", {"coupe": True}, "le son est coupé", ("son", 60, False)), ("son_panne", {"volume": 4}, "à 4 %", ("son", 50, False)),
                ("son_panne", {"volume": None}, "branchés", demandes.VOIR_LE_SON), ("son_panne", {}, "autre appareil", demandes.VOIR_LE_SON),
                ("luminosite_monter", {}, "de 50 % à 75 %", ("lumiere", 75)), ("luminosite_baisser", {"lumiere": 10}, "déjà", None),
                ("luminosite_monter", {"lumiere": None}, "ses propres boutons", None),
                ("bluetooth_oui", {}, "Allumer", ("bluetooth", True)), ("bluetooth_oui", {"bluetooth": None}, "Je ne trouve pas", None),
                ("bluetooth_oui", {"bluetooth": True}, "déjà allumé", demandes.VOIR_LE_BLUETOOTH),
                ("internet_panne", {"wifi": "disabled", "reseau": "none"}, "Wi-Fi est éteint", ("wifi", True)),
                ("internet_panne", {"reseau": "limited"}, "box", demandes.VOIR_LES_RESEAUX),
                ("internet_panne", {"sans_droit": True}, "Internet marche", demandes.VOIR_LES_RESEAUX),
                ("internet_panne", {"reseau": None}, "bien relié", demandes.VOIR_LES_RESEAUX),
                ("internet_panne", {"reseau": "unknown"}, "bien relié", demandes.VOIR_LES_RESEAUX),
                ("internet_panne", {"reseau": "none", "general": "disconnected"}, "aucun réseau", demandes.VOIR_LES_RESEAUX),
                ("internet_panne", {"wifi": "disabled"}, "Internet marche", demandes.VOIR_LES_RESEAUX),
                ("imprimante_panne", {"imprimantes": ""}, "Aucune imprimante", demandes.VOIR_LES_IMPRIMANTES),
                ("imprimante_panne", {"file": "HP-12 lea 1024 ven.\nHP-13 lea 9 ven.\n"}, "2 impressions attendent", ("impression", "HP-12")),
                ("imprimante_panne", {}, "Rien n'est bloqué", demandes.VOIR_LES_IMPRIMANTES)):
            with self.subTest(nom=nom, etat=etat):
                prete = demandes.preparer(nom, PC(**etat))
                self.assertIn(morceau, prete["phrase"])
                self.assertEqual(prete["geste"], geste)

    def test_l_application_la_plus_lourde(self):
        lanceurs = [{"id": "org.mozilla.firefox", "nom": "Firefox"}, {"id": "org.kde.dolphin", "nom": "Fichiers"}]
        with tempfile.TemporaryDirectory() as d:
            for groupe, octets in (("app-flatpak-org.mozilla.firefox-12.scope", 9e8), ("app-org.mozilla.firefox@ab12.service", 6e8),
                                   ("app-org.kde.dolphin-7.scope", 1e9), ("app-inconnu-3.scope", 9e9)):
                os.mkdir(os.path.join(d, groupe))
                with open(os.path.join(d, groupe, "memory.stat"), "w", encoding="ascii") as f:
                    f.write(f"anon {int(octets)}\nfile 99\n")
            os.mkdir(os.path.join(d, "app-vide.scope"))
            self.assertEqual(demandes.plus_lourde(d, lanceurs), ("Firefox", 1.5))
            self.assertIsNone(demandes.plus_lourde(os.path.join(d, "absent"), lanceurs))
        with mock.patch.object(demandes, "plus_lourde", return_value=("Mon.App", 1.52)):
            self.assertIn("Mon.App : 1,5 Go", demandes.preparer("lent", PC())["phrase"])


class FaireEtAnnuler(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.journal = os.path.join(dossier.name, "etat", "demandes.json")

    def test_reglages_faits_puis_remis(self):
        for nom, cle, attendu in (("son_baisser", "volume", 40), ("son_couper", "coupe", True), ("luminosite_baisser", "lumiere", 25),
                                  ("bluetooth_oui", "bluetooth", True)):
            pc = PC()
            avant = pc.etat[cle]
            with self.subTest(nom=nom):
                fait = demandes.faire(nom, pc, self.journal)
                self.assertEqual((fait["reussi"], fait["annulable"], pc.etat[cle]), (True, True, attendu))
                self.assertTrue(demandes.annuler(pc, self.journal)["reussi"])
                self.assertEqual(pc.etat[cle], avant)
                self.assertFalse(demandes.annuler(pc, self.journal)["reussi"])      # une seule fois

    def test_silence(self):
        pc = PC()
        fait = demandes.faire("silence", pc, self.journal)
        quand = datetime.datetime.strptime(pc.vus[-1][-1], "%Y,%m,%d,%H,%M,%S") - datetime.datetime.now()
        self.assertTrue(fait["reussi"] and datetime.timedelta(minutes=118) < quand <= datetime.timedelta(hours=2))
        demandes.annuler(pc, self.journal)
        self.assertEqual(pc.vus[-1][-1], "--delete")

    def test_silence_deja_en_cours_retrouve_sa_fin(self):
        demain = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y,%m,%d,%H,%M,%S")
        for avant, remis in ((demain, demain), ("2020,1,1,8,0,0", "--delete"), ("n'importe quoi", "--delete")):
            with self.subTest(avant=avant):
                pc = PC(silence=avant)
                self.assertTrue(demandes.faire("silence", pc, self.journal)["reussi"])
                self.assertTrue(demandes.annuler(pc, self.journal)["reussi"])
                self.assertEqual(pc.vus[-1][-1], remis)

    def test_le_son_n_est_jamais_regle_a_moitie(self):
        pc = PC(refuse=("set-mute",))
        fait = demandes.faire("son_baisser", pc, self.journal)
        self.assertEqual((fait["reussi"], fait["annulable"], pc.etat["volume"]), (False, False, 60))

    def test_un_echec_est_dit_et_pas_note(self):
        fait = demandes.faire("son_baisser", PC(refuse=()), self.journal)
        self.assertTrue(fait["reussi"])
        pc = PC()
        with mock.patch.dict(demandes.GESTES, {"son": lambda run, *a: (False, "Le son n'a pas pu être réglé.", None)}):
            self.assertEqual(demandes.faire("son_monter", pc, self.journal), {"reussi": False, "message": "Le son n'a pas pu être réglé.", "annulable": False})
        self.assertEqual(len(demandes.lire_journal(self.journal)["faits"]), 1)

    def test_impression_retiree(self):
        pc = PC(file="HP-12 lea 1024 ven.\n")
        fait = demandes.faire("imprimante_panne", pc, self.journal)
        self.assertEqual((fait["reussi"], fait["annulable"], pc.vus[-1]), (True, False, ["cancel", "HP-12"]))
        self.assertFalse(demandes._faire_impression(pc, "-a")[0])

    def test_un_journal_abime_ou_piege(self):
        os.makedirs(os.path.dirname(self.journal))
        for contenu in ("", "[]", "{", '{"faits": 3}', '{"faits": [{"quand": "x", "texte": "y", "retour": ["ouvrir", "app", "x"]}]}',
                        '{"faits": [{"quand": "x", "texte": "y", "retour": ["impression", "HP-1"]}]}',
                        '{"faits": [{"quand": "x", "texte": "y", "retour": ["son", "$(id)", 1]}]}'):
            with open(self.journal, "w", encoding="utf-8") as f:
                f.write(contenu)
            pc = PC()
            with self.subTest(contenu=contenu):
                self.assertFalse(demandes.annuler(pc, self.journal)["reussi"])
                self.assertEqual(pc.changements(), [])

    def test_interrupteur_et_oubli(self):
        demandes.faire("son_baisser", PC(), self.journal)
        self.assertTrue(demandes.activer(False, self.journal))
        self.assertEqual((demandes.lire_journal(self.journal)["actif"], len(demandes.lire_journal(self.journal)["faits"])), (False, 1))
        demandes.oublier(self.journal)
        self.assertEqual(demandes.lire_journal(self.journal), {"actif": False, "faits": []})


class DansLaBarre(unittest.TestCase):
    def proposer(self, texte, trouve=False, actions=("son_baisser",), actif=True):
        with mock.patch.object(comprendre, "actions_pour", return_value=list(actions)), \
                mock.patch.object(demandes, "lire_journal", return_value={"actif": actif, "faits": []}):
            return [e["action"] for e in barre_vivante.propositions(texte, trouve)]

    def test_quand_elle_propose(self):
        self.assertEqual(self.proposer("trop fort"), [["demande", "son_baisser", "question"]])
        self.assertEqual(self.proposer("trop fort", actions=("verrouiller",)), [["demande", "verrouiller", "direct"]])
        self.assertEqual(self.proposer("excel", trouve=True), [])
        self.assertEqual(self.proposer("ça"), [])
        self.assertEqual(self.proposer("trop fort", actif=False), [])
        self.assertEqual(self.proposer("trop fort", actions=("rm -rf",)), [])

    def test_ligne_de_commande(self):
        lignes = []
        with mock.patch.object(demandes, "_noter"):
            self.assertEqual(barre_vivante.main(["preparer", "son_baisser"], run=PC(), sortie=lignes.append), 0)
            self.assertEqual(barre_vivante.main(["faire", "son_baisser"], run=PC(), sortie=lignes.append), 0)
        self.assertEqual([json.loads(x)["genre"] for x in lignes], ["carte", "fait"])
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            barre_vivante.main(["faire", "tout_effacer"], run=PC(), sortie=lignes.append)


class Comprendre(unittest.TestCase):
    def test_choisir(self):
        for notes, attendu in (({"a": 0.6, "b": 0.3, "aucune": 0.1}, ["a", "b"]), ({"a": 0.6, "b": 0.1, "aucune": 0.1}, ["a"]),
                               ({"a": 0.3, "aucune": 0.5}, []), ({"a": 0.1, "aucune": 0.05}, []), ({}, [])):
            self.assertEqual(comprendre.choisir(notes), attendu)

    def test_sans_modele_la_recherche_continue(self):
        with mock.patch.dict(os.environ, {"BINIXX_COMPRENDRE": "/nulle/part"}):
            self.assertEqual(comprendre.actions_pour("le son est trop fort"), [])

    def test_decoupage(self):
        couper = comprendre.Decoupage([["<s>", 0], ["<pad>", 0], ["</s>", 0], ["<unk>", 0], ["▁", -3], ["▁le", -1], ["▁son", -1], ["s", -4], ["on", -4]])
        self.assertEqual(couper("le  son"), [0, 5, 6, 2])
        self.assertEqual(couper("le €"), [0, 5, 4, 3, 2])
        self.assertLessEqual(len(couper("son " * 500)), comprendre.LONGUEUR)

    @unittest.skipUnless(numpy, "numpy absent")
    def test_le_classement_apprend(self):
        sens = numpy.eye(6)[[0, 0, 1, 1, 2, 2]] + numpy.eye(6)[[3, 4, 3, 4, 3, 4]] * 0.2
        appris = comprendre.apprendre(numpy, sens, numpy.array([0, 0, 1, 1, 2, 2]), 3)
        self.assertEqual([int(comprendre.classer(numpy, appris, s).argmax()) for s in sens], [0, 0, 1, 1, 2, 2])


class Dependances(unittest.TestCase):
    def test_numpy_seulement_a_la_demande(self):
        with open(os.path.join(RACINE, "binixx_centre/comprendre.py"), encoding="utf-8") as f:
            self.assertIsNone(re.search(r"^(import|from) numpy", f.read(), re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
