"""Les espaces de bureau (docs/espaces.md) : les noms et les lieux, la planète (souris, clavier), et ce qui la branche au bureau."""

import json
import os
import re
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

DEPOT = os.environ.get("BINIXX_DEPOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PARTAGE = os.path.join(DEPOT, "system_files/usr/share")
EFFET = os.path.join(PARTAGE, "kwin/effects/binixx-espaces")
BOUTON = os.path.join(PARTAGE, "plasma/plasmoids/org.binixx.espaces")

try:
    from PySide6.QtCore import QObject, QPoint, Qt, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QJSEngine
    from PySide6.QtQuick import QQuickView
    from PySide6.QtTest import QTest

    APP = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
except ImportError:
    QGuiApplication = None


def lire(*chemin):
    with open(os.path.join(*chemin), encoding="utf-8") as fichier:
        return fichier.read()


class Fichiers(unittest.TestCase):
    def test_metadonnees(self):
        effet = json.loads(lire(EFFET, "metadata.json"))
        self.assertEqual((effet["KPlugin"]["Id"], effet["KPlugin"]["EnabledByDefault"], effet["KPackageStructure"]),
                         ("binixx-espaces", True, "KWin/Effect"))
        self.assertEqual(json.loads(lire(BOUTON, "metadata.json"))["KPlugin"]["Id"], "org.binixx.espaces")

    def test_tous_les_dessins_sont_fournis(self):
        images = set(os.listdir(os.path.join(EFFET, "contents/images")))
        lieux = {"parc"} | set(re.findall(r'\["(\w+)", /', lire(EFFET, "contents/ui/espaces.js")))
        self.assertEqual(len(lieux), 8)
        attendus = {f"{nom}-{heure}.svg" for nom in lieux | {"arbre"} for heure in ("jour", "nuit")}
        attendus |= {f"{nom}-{teinte}.svg" for nom in ("plus", "croix", "crayon") for teinte in ("clair", "sombre")} | {"halo.svg"}
        self.assertEqual(images, attendus)

    def test_chemins_relatifs(self):
        """L'effet, le fond d'écran et le bouton partagent leurs dessins : chaque chemin cité mène à un fichier."""
        fond = os.path.join(PARTAGE, "plasma/wallpapers/org.binixx.horizon")
        for dossier in (EFFET, BOUTON, fond):
            ui = os.path.join(dossier, "contents/ui")
            for fichier in os.listdir(ui):
                for cite in re.findall(r'"(\.\./[\w./-]+\.(?:js|png|svg))"', lire(ui, fichier)):
                    self.assertTrue(os.path.isfile(os.path.join(ui, cite)), f"{fichier} : {cite}")

    def test_meme_touche_partout(self):
        lanceur = lire(PARTAGE, "applications/binixx-espaces.desktop")
        self.assertIn("X-KDE-Shortcuts=Meta+Tab", lanceur)
        nom = re.search(r"invokeShortcut s (\S+)", lanceur).group(1)
        self.assertIn(f'name: "{nom}"', lire(EFFET, "contents/ui/main.qml"))
        self.assertIn(f"invokeShortcut s {nom}", lire(BOUTON, "contents/ui/main.qml"))

    def test_le_bouton_arrive_dans_la_barre(self):
        self.assertIn('panel.addWidget("org.binixx.espaces")',
                      lire(PARTAGE, "plasma/look-and-feel/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"))
        self.assertIn("org.binixx.espaces", lire(PARTAGE, "plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_espaces.js"))


@unittest.skipIf(QGuiApplication is None, "PySide6 absent")
class ComptesExistants(unittest.TestCase):
    def jouer(self, widgets):
        moteur = QJSEngine()
        moteur.evaluate("""
            var liste = %s.map((type, index) => ({type: type, index: index}));
            function panels() { return [{widgets: t => liste.filter(w => w.type === t),
                addWidget: t => { var w = {type: t, index: liste.length}; liste.push(w); return w; }}]; }""" % json.dumps(widgets))
        resultat = moteur.evaluate(lire(PARTAGE, "plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_espaces.js"))
        self.assertFalse(resultat.isError(), resultat.toString())
        return json.loads(moteur.evaluate("JSON.stringify(liste.filter(w => w.type === 'org.binixx.espaces').map(w => w.index))").toString())

    def test_a_cote_du_menu_une_seule_fois(self):
        self.assertEqual(self.jouer(["org.kde.plasma.kickoff", "org.kde.plasma.icontasks"]), [1])
        self.assertEqual(self.jouer(["autre", "org.binixx.barre", "org.kde.plasma.icontasks"]), [2])
        self.assertEqual(self.jouer(["org.kde.plasma.kickoff", "org.binixx.espaces"]), [1])
        self.assertEqual(self.jouer(["org.kde.plasma.icontasks"]), [])


@unittest.skipIf(QGuiApplication is None, "PySide6 absent")
class Noms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.moteur = QJSEngine()
        code = lire(EFFET, "contents/ui/espaces.js").replace(".pragma library", "")
        resultat = cls.moteur.evaluate(code)
        assert not resultat.isError(), resultat.toString()

    def js(self, expression):
        resultat = self.moteur.evaluate(f"JSON.stringify({expression})")
        self.assertFalse(resultat.isError(), resultat.toString())
        return json.loads(resultat.toString())

    def test_noms_de_kwin(self):
        self.assertEqual(self.js("['Bureau 1', 'Desktop 2', '', 'Travail', 'Bureau de Léa'].map(nomAffiche)"),
                         ["Accueil", "Espace 2", "Espace 3", "Travail", "Bureau de Léa"])

    def test_un_lieu_par_espace(self):
        self.assertEqual(self.js("lieux(['Accueil', 'Travail', 'École', 'Projet Dupont', 'Jeux vidéo'])"),
                         ["parc", "ville", "phare", "grue", "roue"])
        tous = self.js("lieux(['Accueil', 'a', 'b', 'c', 'd', 'e', 'f', 'g'])")
        self.assertEqual(len(set(tous)), 8, tous)

    def test_le_fond_d_ecran_montre_le_meme_lieu(self):
        for noms in (["Accueil"], ["", "Travail"], ["", "", ""], ["", "Jeux", "", "Mer"], ["", "a", "b", "c", "d", "e"]):
            vus = self.js(f"places({json.dumps(noms)}.map((n, i) => ({{nom: nomAffiche(n, i), fenetres: []}}))).filter(p => p.genre === 'espace').map(p => p.lieu)")
            fond = self.js(f"{json.dumps(noms)}.map((n, i, t) => lieuCourant(t, i))")
            self.assertEqual([""] + vus[1:], fond, noms)
        self.assertEqual(self.js("lieuCourant([], -1)"), "")

    def test_places(self):
        def genres(noms):
            return self.js(f"places({json.dumps(noms)}.map(n => ({{nom: n, fenetres: []}}))).map(p => p.genre + ' ' + p.nom)")
        self.assertEqual(genres(["Accueil"]), ["espace Accueil", "propose Travail", "propose Maison", "propose Jeux", "nouveau Nouvel espace"])
        self.assertEqual(genres(["Accueil", "travail"]), ["espace Accueil", "espace travail", "propose Maison", "propose Jeux", "nouveau Nouvel espace"])
        self.assertEqual(len(genres([str(i) for i in range(8)])), 8)

    def test_nom_valable(self):
        self.assertEqual(self.js("[nomValable('  Mon   projet ', []), nomValable('MAISON', ['Maison']), nomValable('   ', [])]"),
                         ["Mon projet", "", ""])
        self.assertEqual(len(self.js("nomValable('x'.repeat(80), [])")), 24)

    def test_chemin_le_plus_court(self):
        for depart in (0, -72, 720, -1000):
            for i in range(5):
                arrivee = self.js(f"tour({depart}, {i}, 5)")
                self.assertAlmostEqual((arrivee + 72 * i) % 360 % 360, 0, places=6)
                self.assertLessEqual(abs(arrivee - depart), 180)


@unittest.skipIf(QGuiApplication is None, "PySide6 absent")
class Planete(unittest.TestCase):
    def setUp(self):
        self.vue = QQuickView()
        self.vue.setResizeMode(QQuickView.SizeRootObjectToView)
        self.vue.setSource(QUrl.fromLocalFile(os.path.join(EFFET, "contents/ui/Planete.qml")))
        self.assertEqual([e.toString() for e in self.vue.errors()], [])
        self.vue.resize(1280, 720)
        self.p = self.vue.rootObject()
        self.p.setProperty("duree", 0)
        self.p.setProperty("espaces", [
            {"nom": "Accueil", "courant": True, "fenetres": [{"icone": "", "titre": "Facture"}, {"icone": "", "titre": "Photos"}]},
            {"nom": "Travail", "courant": False, "fenetres": []}])
        self.recu = []
        for nom in ("choisi", "cree", "renomme", "retire", "deplace", "fenetreChoisie", "ferme"):
            getattr(self.p, nom).connect(lambda *a, nom=nom: self.recu.append((nom, *a)))
        self.vue.show()
        self.p.ouvrir()
        QTest.qWait(60)

    def tearDown(self):
        self.vue.close()

    def objet(self, nom):
        def chercher(element):
            if element.objectName() == nom:
                return element
            for enfant in element.childItems():
                trouve = chercher(enfant)
                if trouve:
                    return trouve
            return None
        trouve = chercher(self.p) or self.p.findChild(QObject, nom)
        self.assertIsNotNone(trouve, nom)
        return trouve

    def centre(self, nom):
        element = self.objet(nom)
        point = element.mapToScene(element.boundingRect().center())
        return QPoint(round(point.x()), round(point.y()))

    def touche(self, *touches):
        for touche in touches:
            QTest.keyClick(self.vue, touche)
        QTest.qWait(40)

    def test_rien_ne_se_chevauche(self):
        for largeur, hauteur in ((1280, 720), (1920, 1080), (1024, 768), (2560, 1080)):
            self.vue.resize(largeur, hauteur)
            QTest.qWait(40)
            cadres = []
            for i in range(5):
                e = self.objet(f"place-{i}")
                cadre = e.mapRectToScene(e.boundingRect())
                self.assertTrue(0 <= cadre.left() and cadre.right() <= largeur and 0 <= cadre.top() and cadre.bottom() <= hauteur, (largeur, i))
                self.assertFalse(any(cadre.intersects(autre) for autre in cadres), (largeur, i))
                cadres.append(cadre)

    def test_un_clic_y_emmene(self):
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, self.centre("place-1"))
        QTest.qWait(60)
        self.assertEqual(self.recu, [("choisi", 1), ("ferme",)])

    def test_une_place_proposee_est_creee(self):
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, self.centre("place-2"))
        QTest.qWait(60)
        self.assertEqual(self.recu, [("cree", "Maison"), ("ferme",)])

    def test_l_espace_cree_arrive_en_haut(self):
        def cree(nom):
            espaces = [{"nom": n, "courant": n == nom, "fenetres": []} for n in ("Accueil", "Travail", nom)]
            self.p.setProperty("espaces", espaces)
        self.p.cree.connect(cree)
        for place, nom in ((3, "Jeux"), (4, "Mer")):
            self.p.setProperty("espaces", [{"nom": n, "courant": n == "Accueil", "fenetres": []} for n in ("Accueil", "Travail")])
            self.p.ouvrir()
            if place == 4:
                self.p.setProperty("saisie", 4)
                self.objet("champ-4").setProperty("text", nom)
                self.touche(Qt.Key_Return)
            else:
                self.p.aller(place)
                QTest.qWait(60)
            places = self.p.property("places").toVariant()
            rang = [p["nom"] for p in places].index(nom)
            self.assertEqual(rang, 2)
            self.assertAlmostEqual((self.p.property("tour") + 360 * rang / len(places)) % 360 % 360, 0, places=6)

    def test_clavier(self):
        self.touche(Qt.Key_Right, Qt.Key_Return)
        self.assertEqual(self.recu, [("choisi", 1), ("ferme",)])

    def test_echap_et_clic_a_cote(self):
        self.touche(Qt.Key_Escape)
        self.assertEqual(self.recu, [("ferme",)])
        self.p.ouvrir()
        QTest.qWait(40)
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, QPoint(5, 700))
        QTest.qWait(60)
        self.assertEqual(self.recu, [("ferme",)] * 2)

    def test_nouvel_espace_a_son_nom(self):
        self.touche(Qt.Key_Left, Qt.Key_Return)
        self.touche(*(getattr(Qt, f"Key_{c}") for c in "MER"))
        self.assertEqual(self.recu, [])
        self.touche(Qt.Key_Return)
        self.assertEqual([r[0] for r in self.recu], ["cree", "ferme"])
        self.assertEqual(self.recu[0][1].lower(), "mer")

    def test_un_nom_deja_pris_est_refuse(self):
        self.p.setProperty("saisie", 4)
        QTest.qWait(20)
        self.objet("champ-4").setProperty("text", "travail")
        self.touche(Qt.Key_Return)
        self.assertEqual((self.recu, self.p.property("saisie")), ([], 4))
        self.touche(Qt.Key_Escape)
        self.assertEqual((self.recu, self.p.property("saisie")), ([], -1))

    def test_renommer_et_retirer(self):
        self.touche(Qt.Key_Right, Qt.Key_F2)
        self.objet("champ-1").setProperty("text", "Compta")
        self.touche(Qt.Key_Return, Qt.Key_Delete)
        self.assertEqual(self.recu, [("renomme", 1, "Compta"), ("retire", 1)])

    def test_le_premier_espace_reste(self):
        self.touche(Qt.Key_Delete)
        self.assertEqual(self.recu, [])

    def test_une_fenetre_se_clique_ou_se_deplace(self):
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, self.centre("fenetre-0-1"))
        self.assertEqual(self.recu, [("fenetreChoisie", 0, 1)])
        self.recu.clear()
        depart, arrivee = self.centre("fenetre-0-0"), self.centre("place-1")
        QTest.mousePress(self.vue, Qt.LeftButton, Qt.NoModifier, depart)
        for part in (0.1, 0.5, 1):
            QTest.mouseMove(self.vue, depart + (arrivee - depart) * part)
            QTest.qWait(10)
        QTest.mouseRelease(self.vue, Qt.LeftButton, Qt.NoModifier, arrivee)
        QTest.qWait(20)
        self.assertEqual(self.recu, [("deplace", 0, 0, 1)])


if __name__ == "__main__":
    unittest.main()
