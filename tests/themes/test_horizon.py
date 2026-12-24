"""Tests du fond d'écran vivant « Horizon » (org.binixx.horizon) : le ciel suit l'heure et la saison, le marcheur avance et reste posé
sur le sol, la scène se dessine à toute heure et sur tout format d'écran, et rien n'y tourne entre deux minutes.

La scène (Scene.qml) ne dépend pas de Plasma : elle est dessinée ici par Qt, sans écran.
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests/themes
"""

import json
import os
import re
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ["TZ"] = "Europe/Paris"

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FOND = os.path.abspath(os.path.join(RACINE, "system_files/usr/share/plasma/wallpapers/org.binixx.horizon"))
UI = os.path.join(FOND, "contents/ui")
sys.path.insert(0, os.path.join(RACINE, "branding"))

try:
    from PySide6.QtCore import QDate, QDateTime, QTime, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuick import QQuickView
    AVEC_QT = True
except ImportError:
    AVEC_QT = False


def lire(*chemin):
    with open(os.path.join(*chemin), encoding="utf-8") as fichier:
        return fichier.read()


class Paquet(unittest.TestCase):
    def test_metadonnees(self):
        meta = json.loads(lire(FOND, "metadata.json"))
        self.assertEqual(meta["KPackageStructure"], "Plasma/Wallpaper")
        self.assertEqual(meta["KPlugin"]["Id"], os.path.basename(FOND))

    def test_tous_les_calques_sont_fournis(self):
        cites = set(re.findall(r'"\.\./images/([\w-]+\.png)"', lire(UI, "Scene.qml")))
        self.assertEqual(cites, set(os.listdir(os.path.join(FOND, "contents/images"))))

    def test_meme_courbe_que_les_images(self):
        python = re.search(r"^COURBURE = ([\d.]+)", lire(RACINE, "branding/horizon.py"), re.M).group(1)
        self.assertEqual(float(re.search(r"COURBURE = ([\d.]+)", lire(UI, "ciel.js")).group(1)), float(python))

    def test_un_seul_reveil_par_minute(self):
        # pas d'animation : le fond ne doit rien coûter à la batterie
        self.assertEqual(re.findall(r"interval: (\d+)", lire(UI, "main.qml")), ["60000"])
        for fichier in ("main.qml", "Scene.qml"):
            self.assertNotRegex(lire(UI, fichier), r"Animation|Animator|Behavior|FrameAnimation|ShaderEffect")

    def test_choix_du_moment(self):
        proposes = re.findall(r'value: "(\w+)"', lire(UI, "config.qml"))
        fixes = re.findall(r"(\w+): [\d.]+", re.search(r"FIXES = \{(.*?)\}", lire(UI, "ciel.js")).group(1))
        self.assertEqual(proposes, ["heure"] + fixes)


@unittest.skipUnless(AVEC_QT, "PySide6 absent")
class Scene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])
        cls.vue = QQuickView()
        cls.vue.setResizeMode(QQuickView.SizeRootObjectToView)
        cls.vue.setSource(QUrl.fromLocalFile(os.path.join(UI, "Scene.qml")))
        cls.scene = cls.vue.rootObject()

    def setUp(self):
        self.assertEqual(self.vue.errors(), [])
        self.scene.setProperty("moment", "heure")
        self.vue.resize(960, 540)
        self.vue.show()
        self.app.processEvents()

    def etat(self, heure, jour=(2026, 3, 21)):
        h = int(heure)
        self.scene.setProperty("date", QDateTime(QDate(*jour), QTime(h, round((heure - h) * 60) % 60)))
        self.app.processEvents()
        etat = self.scene.property("etat")
        return etat.toVariant() if hasattr(etat, "toVariant") else etat

    def test_le_marcheur_avance_toute_la_journee(self):
        places = [self.etat(h)["marcheur"] for h in range(24)]
        self.assertEqual(places, sorted(places))
        self.assertGreater(places[0], 0)
        self.assertLess(places[-1], 1)

    def test_ciel_clair_le_jour_etoile_la_nuit(self):
        midi, minuit = self.etat(13), self.etat(1)
        self.assertEqual(midi["etoiles"], 0)
        self.assertGreater(midi["soleil"], 0.9)
        self.assertEqual(midi["lune"], -1)
        self.assertGreater(minuit["etoiles"], 0.9)
        self.assertEqual(minuit["soleil"], -1)

    def test_la_nuit_tombe_plus_tot_l_hiver(self):
        self.assertEqual(self.etat(18.5, (2026, 12, 21))["soleil"], -1)
        self.assertGreater(self.etat(18.5, (2026, 6, 21))["soleil"], 0.3)

    def test_rien_ne_saute_d_une_minute_a_l_autre(self):
        for jour in ((2026, 6, 21), (2026, 12, 21)):
            avant = None
            for minute in range(0, 1440):
                e = self.etat(minute / 60 + 1e-6, jour)
                valeurs = [e[c] for c in ("etoiles", "haloJour", "haloBas", "haloNuit", "solJour")]
                self.assertTrue(all(0 <= v <= 1 for v in valeurs), (jour, minute, valeurs))
                if avant:
                    self.assertLess(max(abs(a - b) for a, b in zip(avant, valeurs)), 0.03, (jour, minute))
                avant = valeurs

    def test_moment_fixe(self):
        self.scene.setProperty("moment", "nuit")
        self.assertEqual(self.etat(8)["marcheur"], self.etat(20)["marcheur"])
        self.assertGreater(self.etat(13)["etoiles"], 0.9)

    def test_pieds_sur_le_sol_sur_tous_les_ecrans(self):
        for taille in ((1920, 1080), (1280, 800), (2560, 1080), (1080, 1920)):
            self.vue.resize(*taille)
            for heure in (1, 8, 13, 20):
                with self.subTest(taille=taille, heure=heure):
                    self.etat(heure)
                    self.app.processEvents()
                    image = self.vue.grabWindow()
                    k = image.width() / taille[0]
                    m = next(i for i in self.scene.childItems() if i.objectName() == "marcheur")
                    # sous les pieds, le sol, opaque et sombre ; au-dessus de la tête, le ciel, plus clair
                    x = m.x() + m.width() * 0.60
                    sol = image.pixelColor(int(x * k), int((m.y() + m.height() * 0.975 + taille[1] * 0.02) * k))
                    ciel = image.pixelColor(int(x * k), int((m.y() - taille[1] * 0.04) * k))
                    self.assertLess(sol.lightness(), 75)
                    self.assertGreater(ciel.lightness(), sol.lightness() + 15)


if __name__ == "__main__":
    unittest.main()
