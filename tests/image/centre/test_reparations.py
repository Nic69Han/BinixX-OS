"""Tests du carnet de réparations (docs/reparations.md) : on casse un faux PC, la barre doit trouver la cause, la réparer et le vérifier.

python3 -m unittest discover -s tests/image/centre -p 'test_reparations.py'
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("BINIXX_CENTRE", os.path.join(ICI, "../../../system_files/usr/lib/binixx/centre")))

from binixx_centre import demandes, reparations  # noqa: E402

LECTURES = ("is-active", "get-volume", "show", "-p", "-o", "-t", "radio")


class PC:
    """Un PC dont on choisit la panne. `sourd` : il accepte les ordres sans rien changer, comme un vrai outil qui échoue en silence."""

    def __init__(self, sourd=False, refuse=False, **etat):
        self.etat = {"son": "active", "micro": (80, False), "reseau": "enabled", "pause": False, "ntp": "yes", "file": ""} | etat
        self.sourd, self.refuse, self.ordres = sourd, refuse, []

    def __call__(self, argv, timeout=120, env=None):
        e = self.etat
        if argv[0] == "nmcli" and argv[1:] == ["networking"]:
            return 0, e["reseau"] + "\n"
        if argv[0] == "nmcli" and "STATE" in argv:
            return 0, "connected\n"
        if argv[0] == "nmcli" and "connectivity" in argv:
            return 0, "full\n"
        if set(argv) & set(LECTURES):
            if "is-active" in argv:
                return (0 if e["son"] == "active" else 3), "\n".join([e["son"]] * 2) + "\n"
            if "get-volume" in argv:
                volume, coupe = e["micro"] if argv[-1] == reparations.MICRO else (60, False)
                return 0, f"Volume: {volume / 100:.2f}" + (" [MUTED]" if coupe else "")
            if argv[0] == "timedatectl":
                return 0, e["ntp"] + "\n"
            if argv[0] == "lpstat":
                return 0, (f"printer HP-Salon {'disabled since lun.' if e['pause'] else 'is idle.'}\n\tReason unknown\n" if "-p" in argv else e["file"])
            return 0, ""
        self.ordres.append(argv)
        if self.refuse:
            return 1, ""
        if self.sourd:
            return 0, ""
        if "restart" in argv:
            e["son"] = "active"
        elif "set-volume" in argv:
            e["micro"] = (round(float(argv[-1]) * 100), e["micro"][1])
        elif "set-mute" in argv:
            e["micro"] = (e["micro"][0], argv[-1] == "1")
        elif argv[:2] == ["nmcli", "networking"]:
            e["reseau"] = "enabled" if argv[2] == "on" else "disabled"
        elif argv[0] == "cupsenable":
            e["pause"] = False
        elif "set-ntp" in argv:
            e["ntp"] = "yes"
        elif argv[0] == "ktrash6":
            for nom in os.listdir(reparations.corbeille()):
                os.remove(os.path.join(reparations.corbeille(), nom))
        return 0, ""


PANNES = (      # (demande, panne, morceau de phrase)
    ("son_panne", {"son": "failed"}, "s'est arrêté"),
    ("son_panne", {"son": "inactive"}, "s'est arrêté"),
    ("micro_panne", {"son": "failed"}, "s'est arrêté"),
    ("micro_panne", {"micro": (80, True)}, "micro est coupé"),
    ("micro_panne", {"micro": (3, False)}, "à 3 %"),
    ("internet_panne", {"reseau": "disabled"}, "réseau est éteint"),
    ("imprimante_panne", {"pause": True}, "en pause"),
    ("imprimante_panne", {"pause": True, "file": "HP-Salon-12 lea 1024 ven.\n"}, "en pause"),
    ("heure_panne", {"ntp": "no"}, "ne se met plus à l'heure"),
    ("disque_plein", {}, "dans la corbeille"),
)


class Carnet(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.journal = os.path.join(dossier.name, "demandes.json")
        for remplacement in (mock.patch.dict(os.environ, {"XDG_DATA_HOME": dossier.name}), mock.patch.object(reparations.time, "sleep"),
                             mock.patch.object(reparations, "attendre", lambda condition, *_: condition())):
            remplacement.start()
            self.addCleanup(remplacement.stop)
        os.makedirs(reparations.corbeille())

    def remplir_la_corbeille(self):
        with open(os.path.join(reparations.corbeille(), "film.mkv"), "wb") as fichier:
            fichier.truncate(2_300_000_000)      # fichier creux : il ne prend pas de place

    def test_chaque_panne_est_trouvee_reparee_et_ne_revient_pas(self):
        for nom, panne, morceau in PANNES:
            pc = PC(**panne)
            if nom == "disque_plein":
                self.remplir_la_corbeille()
            with self.subTest(nom=nom, panne=panne):
                prete = demandes.preparer(nom, pc)
                self.assertIn(morceau, prete["phrase"])
                self.assertEqual(pc.ordres, [])      # chercher ne change rien
                self.assertTrue(demandes.faire(nom, pc, self.journal)["reussi"])
                self.assertNotIn(morceau, demandes.preparer(nom, pc)["phrase"])

    def test_une_reparation_sans_effet_ne_se_dit_pas_reussie(self):
        for nom, panne, _ in PANNES:
            if nom == "disque_plein":
                self.remplir_la_corbeille()
            for defaut in ("sourd", "refuse"):
                with self.subTest(nom=nom, panne=panne, defaut=defaut):
                    self.assertFalse(demandes.faire(nom, PC(**{defaut: True}, **panne), self.journal)["reussi"])
        self.assertEqual(demandes.lire_journal(self.journal)["faits"], [])

    def test_un_pc_sain_n_est_jamais_repare(self):
        for nom in reparations.CAUSES:
            with self.subTest(nom=nom):
                self.assertIsNone(reparations.chercher(nom, PC()))
                self.assertIn(demandes.preparer(nom, PC())["geste"][0], ("ouvrir",))

    def test_un_outil_absent_n_est_pas_une_panne(self):
        for reponse in ((1, ""), (1, "No such file or directory"), (0, ""), (1, None)):
            for nom in reparations.CAUSES:
                with self.subTest(nom=nom, reponse=reponse):
                    self.assertIsNone(reparations.chercher(nom, lambda argv, timeout=0, env=None, r=reponse: r))

    def test_le_micro_s_annule(self):
        pc = PC(micro=(40, True))
        self.assertTrue(demandes.faire("micro_panne", pc, self.journal)["annulable"])
        self.assertEqual(pc.etat["micro"], (70, False))
        self.assertTrue(demandes.annuler(pc, self.journal)["reussi"])
        self.assertEqual(pc.etat["micro"], (40, True))

    def test_ce_qu_on_perd_est_dit_avant(self):
        self.remplir_la_corbeille()
        prete = demandes.preparer("disque_plein", PC())
        self.assertIn("2,3 Go", prete["phrase"])
        self.assertIn("perdus", prete["detail"])
        self.assertIn("perdu", demandes.preparer("appli_bloquee", PC())["detail"])

    def test_un_nom_d_imprimante_piege(self):
        pc = PC()
        for nom in ("-a", "HP;id", "", "a b"):
            self.assertFalse(reparations.GESTES["imprimante"](pc, nom)[0])
        self.assertEqual(pc.ordres, [])

    def test_le_carnet_ne_cite_que_des_demandes_et_des_gestes_connus(self):
        self.assertLessEqual(set(reparations.CAUSES), set(demandes.DEMANDES))
        self.assertLessEqual(set(reparations.GESTES), set(demandes.GESTES))


if __name__ == "__main__":
    unittest.main()
