"""Tests de la barre qui s'agrandit (org.binixx.barre) : elle grandit depuis la barre, se conduit au clavier et à la souris, et aucun
texte tapé n'arrive tel quel dans une commande.

Panneau.qml ne dépend pas de Plasma : il est dessiné ici par Qt, sans écran.
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests/themes
"""

import json
import os
import re
import shutil
import subprocess
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
BARRE = os.path.abspath(os.path.join(RACINE, "system_files/usr/share/plasma/plasmoids/org.binixx.barre"))
UI = os.path.join(BARRE, "contents/ui")

try:
    from PySide6.QtCore import Q_ARG, QMetaObject, QPoint, QPointF, QRectF, Qt, QUrl
    from PySide6.QtGui import QColor, QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    from PySide6.QtQuick import QQuickItem, QQuickView
    from PySide6.QtTest import QTest
    AVEC_QT = True
except ImportError:
    AVEC_QT = False


def lire(*chemin):
    with open(os.path.join(*chemin), encoding="utf-8") as fichier:
        return fichier.read()


def element(titre, *action):
    return {"titre": titre, "precision": "", "icone": "x", "action": list(action) or ["lanceur", f"/{titre}.desktop"]}


class Paquet(unittest.TestCase):
    def test_metadonnees(self):
        meta = json.loads(lire(BARRE, "metadata.json"))
        self.assertEqual(meta["KPackageStructure"], "Plasma/Applet")
        self.assertEqual(meta["KPlugin"]["Id"], os.path.basename(BARRE))
        # c'est ce qui la fait ouvrir par la touche Windows
        self.assertEqual(meta["X-Plasma-Provides"], ["org.kde.plasma.launchermenu"])

    def test_toute_commande_passe_par_commandes_js(self):
        appels = re.findall(r"executer\(([^)]*\(?)", lire(UI, "main.qml"))
        self.assertTrue(appels)
        for appel in appels:
            self.assertRegex(appel, r"^(commande|Commandes\.\w+\()", appel)

    def test_les_icones_gardent_leur_taille(self):
        # Kirigami.Icon ramène 44 points à 32 si on ne le lui interdit pas
        self.assertIn("roundToIconSize: false", lire(UI, "main.qml"))

    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_aucun_texte_tape_n_est_lisible_par_un_shell(self):
        textes = ["word", "$(rm -rf ~)", "`id`; reboot", "a'b\"c", "été 🎄", "x\ny", "", "\ud83c"]
        script = lire(UI, "commandes.js") + """
;const t = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify({c: t.map(chercher), o: ouvrir(["lanceur", "/a b;c.desktop"]), s: [session("eteindre"), session("x; y"), demande("faire", "son_baisser"), demande("faire", "a; b")]}));"""
        sortie = subprocess.run(["node", "-e", script], input=json.dumps(textes), capture_output=True, text=True, check=True).stdout
        reponse = json.loads(sortie)
        for texte, commande in zip(textes, reponse["c"]):
            self.assertRegex(commande, r"^/usr/libexec/binixx/binixx-barre-vivante chercher [0-9a-f]*$")
            if texte != "\ud83c":
                self.assertEqual(bytes.fromhex(commande.split(" ")[2]).decode(), texte)
        self.assertEqual(json.loads(bytes.fromhex(reponse["o"].split(" ")[2])), ["lanceur", "/a b;c.desktop"])
        self.assertEqual(reponse["s"], ["/usr/libexec/binixx/binixx-barre-vivante session eteindre", "",
                                        "/usr/libexec/binixx/binixx-barre-vivante faire son_baisser", ""])


@unittest.skipUnless(AVEC_QT, "PySide6 absent")
class Panneau(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.vue = QQuickView()
        self.addCleanup(self.vue.deleteLater)
        self.vue.setResizeMode(QQuickView.SizeRootObjectToView)
        self.avertissements = []
        self.vue.engine().warnings.connect(lambda liste: self.avertissements.extend(x.toString() for x in liste))
        self.vue.setSource(QUrl.fromLocalFile(os.path.join(UI, "Panneau.qml")))
        self.assertEqual([e.toString() for e in self.vue.errors()], [])
        self.p = self.vue.rootObject()
        self.icone = QQmlComponent(self.vue.engine())
        self.icone.setData(b"import QtQuick\nItem { property string source }", QUrl())
        self.p.setProperty("icone", self.icone)
        self.p.setProperty("duree", 0)
        self.p.setProperty("donnees", {"favoris": [element(f"A{i}") for i in range(6)], "applications": [element(f"T{i}") for i in range(30)],
                                       "recents": [element("R0", "fichier", "/r0"), element("R1", "fichier", "/r1")]})
        self.vue.resize(1280, 800)
        self.vue.show()
        self.choisis, self.demandes, self.gestes = [], [], []
        self.p.choisi.connect(lambda a: self.choisis.append(a.toVariant() if hasattr(a, "toVariant") else a))
        self.p.demande.connect(self.demandes.append)
        self.p.session.connect(self.gestes.append)
        QMetaObject.invokeMethod(self.p, "ouvrir")
        QTest.qWait(30)

    def tearDown(self):
        self.assertEqual(self.avertissements, [])

    def touche(self, *touches):
        for t in touches:
            QTest.keyClick(self.vue, t)

    def taper(self, texte):
        for lettre in texte:
            QTest.keyClick(self.vue, lettre)

    def repondre(self, *groupes):
        self.p.setProperty("groupes", list(groupes))
        self.p.setProperty("enRecherche", False)

    def plaque(self):
        return next(i for i in self.p.childItems() if i.objectName() == "plaque")

    def test_elle_part_de_la_barre_et_y_revient(self):
        plaque = self.plaque()
        self.assertGreaterEqual(plaque.width(), 640)
        self.assertGreater(plaque.height(), 300)
        self.assertAlmostEqual(plaque.x() + plaque.width() / 2, 640, delta=1)
        self.p.setProperty("depart", QRectF(340, 0, 600, 40))
        self.touche(Qt.Key_Escape)
        self.assertFalse(self.p.property("ouvert"))
        self.assertEqual((plaque.width(), plaque.height(), plaque.isVisible()), (600, 40, False))

    def test_barre_en_bas(self):
        self.p.setProperty("enHaut", False)
        plaque = self.plaque()
        self.assertAlmostEqual(plaque.y() + plaque.height(), 792, delta=1)

    def test_tient_dans_les_petits_ecrans(self):
        for taille in ((1024, 600), (1366, 768), (800, 1280), (2560, 1080)):
            self.vue.resize(*taille)
            QTest.qWait(20)
            plaque = self.plaque()
            with self.subTest(taille=taille):
                self.assertGreaterEqual(plaque.x(), 0)
                self.assertLessEqual(plaque.x() + plaque.width(), taille[0])
                self.assertLessEqual(plaque.y() + plaque.height(), taille[1])

    def test_un_clic_a_cote_referme_pas_un_clic_dedans(self):
        plaque = self.plaque()
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, QPoint(int(plaque.x()) + 30, int(plaque.y() + plaque.height()) - 20))
        self.assertTrue(self.p.property("ouvert"))
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, QPoint(40, 700))
        self.assertFalse(self.p.property("ouvert"))

    def test_clavier_dans_la_grille_puis_les_fichiers(self):
        self.touche(Qt.Key_Right, Qt.Key_Down)
        self.assertEqual(self.p.property("choix"), 5)
        self.touche(Qt.Key_Down)
        self.assertEqual(self.p.property("choix"), 6)       # premier fichier récent
        self.touche(Qt.Key_Down, Qt.Key_Down, Qt.Key_Down)
        self.assertEqual(self.p.property("choix"), 7)
        self.touche(Qt.Key_Return)
        self.assertEqual(self.choisis, [["fichier", "/r1"]])
        self.assertFalse(self.p.property("ouvert"))

    def test_taper_cherche_et_entree_ouvre_le_premier(self):
        self.taper("word")
        self.assertEqual(self.demandes[-1], "word")
        self.repondre({"titre": "Applications", "elements": [element("W", "centre", "catalogue", "word"), element("X")]})
        self.touche(Qt.Key_Return)
        self.assertEqual(self.choisis, [["centre", "catalogue", "word"]])

    def test_entree_avant_la_reponse(self):
        self.taper("word")
        self.touche(Qt.Key_Return)
        self.assertEqual(self.choisis, [])
        self.repondre({"titre": "Applications", "elements": [element("W")]})
        self.assertEqual(self.choisis, [["lanceur", "/W.desktop"]])
        self.assertFalse(self.p.property("ouvert"))

    def test_entree_sans_resultat_ne_ferme_pas(self):
        self.taper("zz")
        self.repondre()
        self.touche(Qt.Key_Return)
        self.assertEqual(self.choisis, [])
        self.assertTrue(self.p.property("ouvert"))

    def test_echap_efface_puis_referme(self):
        self.taper("word")
        self.touche(Qt.Key_Escape)
        self.assertEqual(self.p.property("texte"), "")
        self.assertTrue(self.p.property("ouvert"))
        self.touche(Qt.Key_Escape)
        self.assertFalse(self.p.property("ouvert"))

    def test_un_calcul_se_copie(self):
        self.app.clipboard().clear()
        self.taper("2*3")
        self.repondre({"titre": "Calcul", "elements": [element("2*3 = 6", "copier", "6")]})
        self.touche(Qt.Key_Return)
        self.assertEqual(self.app.clipboard().text(), "6")
        self.assertEqual(self.choisis, [])

    def test_toutes_les_applications_defilent(self):
        self.p.setProperty("toutes", True)
        for _ in range(8):
            self.touche(Qt.Key_Down)
        self.assertEqual(self.p.property("choix"), 28)
        zone = self.p.findChild(object, "zone")
        self.assertGreater(zone.property("contentY"), 0)
        self.touche(*[Qt.Key_Up] * 8)
        self.assertEqual(zone.property("contentY"), 0)

    # --- demander avec ses mots (docs/barre-ia.md)
    def demander(self, *mode):
        """Tape une demande, choisit la proposition ; rend les signaux reçus."""
        recus = {"preparer": [], "faire": [], "annuler": []}
        self.p.preparation.connect(recus["preparer"].append)
        self.p.execution.connect(recus["faire"].append)
        self.p.annulation.connect(lambda: recus["annuler"].append(True))
        self.taper("trop fort")
        self.repondre({"titre": "BinixX propose", "elements": [element("Baisser le son", "demande", "son_baisser", *(mode or ("question",)))]})
        self.touche(Qt.Key_Return)
        return recus

    def appeler(self, fonction, reponse):
        moteur = self.vue.engine()
        self.assertTrue(QMetaObject.invokeMethod(self.p, fonction, Q_ARG("QVariant", moteur.toScriptValue(reponse))))
        QTest.qWait(20)

    def carte(self):
        valeur = self.p.property("carte")
        return valeur.toVariant() if hasattr(valeur, "toVariant") else valeur

    def bouton(self, nom):
        objet = self.p.findChild(QQuickItem, nom)
        centre = objet.mapToScene(QPointF(objet.width() / 2, objet.height() / 2)).toPoint()
        QTest.mouseClick(self.vue, Qt.LeftButton, Qt.NoModifier, centre)

    QUESTION = {"demande": "son_baisser", "titre": "Baisser le son", "phrase": "Passer le son de 60 % à 40 % ?", "detail": "", "bouton": "Baisser le son"}

    def test_rien_n_est_fait_avant_le_oui(self):
        recus = self.demander()
        self.assertEqual((recus["preparer"], recus["faire"], self.choisis), (["son_baisser"], [], []))
        self.assertTrue(self.p.property("ouvert"))
        self.touche(Qt.Key_Return)                  # Entrée pendant « Je regarde… » ne vaut pas accord
        self.assertEqual(recus["faire"], [])
        self.appeler("montrerPreparation", self.QUESTION)
        self.assertEqual(self.carte()["phrase"], "Passer le son de 60 % à 40 % ?")
        self.assertEqual(recus["faire"], [])
        self.touche(Qt.Key_Return)
        self.assertEqual(recus["faire"], ["son_baisser"])
        self.touche(Qt.Key_Return)                  # une deuxième pression ne le fait pas deux fois
        self.assertEqual(recus["faire"], ["son_baisser"])

    def test_fait_puis_annule_a_la_souris(self):
        recus = self.demander()
        self.appeler("montrerPreparation", self.QUESTION)
        self.bouton("principal")
        self.assertEqual(recus["faire"], ["son_baisser"])
        self.appeler("montrerResultat", {"reussi": True, "message": "Le son est à 40 %.", "annulable": True})
        self.assertEqual((self.carte()["phrase"], self.carte()["bouton"]), ("Le son est à 40 %.", "Annuler"))
        self.bouton("principal")
        self.assertEqual(recus["annuler"], [True])
        self.appeler("montrerResultat", {"reussi": True, "message": "C'est comme avant.", "annulable": False})
        self.bouton("secondaire")
        self.assertFalse(self.p.property("ouvert"))

    def test_entree_apres_coup_ferme_sans_annuler(self):
        recus = self.demander()
        self.appeler("montrerPreparation", self.QUESTION)
        self.touche(Qt.Key_Return)
        self.appeler("montrerResultat", {"reussi": True, "message": "Fait.", "annulable": True})
        self.touche(Qt.Key_Return)
        self.assertEqual((recus["annuler"], self.p.property("ouvert")), ([], False))

    def test_le_bouton_reste_lisible(self):
        def clarte(c):
            canaux = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in (c.redF(), c.greenF(), c.blueF())]
            return 0.2126 * canaux[0] + 0.7152 * canaux[1] + 0.0722 * canaux[2]
        for accent in ("#0c6eee", "#4cc2ff", "#3daee9", "#000000", "#ffffff", "#e5484d"):
            self.p.setProperty("accent", QColor(accent))
            fond, texte = sorted((clarte(QColor(accent)), clarte(self.p.property("surBouton"))))
            with self.subTest(accent=accent):
                self.assertGreaterEqual((texte + 0.05) / (fond + 0.05), 4.5)

    def test_le_bouton_entourer(self):
        recus = []
        self.p.execution.connect(recus.append)
        self.taper("a")
        self.assertFalse(self.p.findChild(QQuickItem, "entourer").isVisible())      # sa place est alors celle de la croix
        self.touche(Qt.Key_Backspace)
        self.bouton("entourer")
        self.assertEqual((recus, self.p.property("ouvert")), (["entourer"], False))

    def test_dire_non(self):
        for geste in ("touche", "souris", "texte"):
            with self.subTest(geste=geste):
                recus = self.demander()
                self.appeler("montrerPreparation", self.QUESTION)
                {"touche": lambda: self.touche(Qt.Key_Escape), "souris": lambda: self.bouton("secondaire"), "texte": lambda: self.taper("x")}[geste]()
                self.assertIsNone(self.carte())
                self.assertEqual((recus["faire"], self.p.property("ouvert")), ([], True))
                self.appeler("montrerPreparation", self.QUESTION)       # une réponse en retard ne rouvre rien
                self.assertIsNone(self.carte())
                QMetaObject.invokeMethod(self.p, "ouvrir")

    def test_rien_a_faire_ou_direct(self):
        recus = self.demander()
        self.appeler("montrerPreparation", {**self.QUESTION, "phrase": "Le son est déjà au minimum.", "bouton": ""})
        self.touche(Qt.Key_Return)
        self.assertEqual((recus["faire"], self.carte(), self.p.property("ouvert")), ([], None, True))
        QMetaObject.invokeMethod(self.p, "ouvrir")
        recus = self.demander("direct")
        self.assertEqual((recus["faire"], self.p.property("ouvert")), (["son_baisser"], False))

    def test_elle_se_rouvre_vide(self):
        self.taper("word")
        self.touche(Qt.Key_Escape, Qt.Key_Escape)
        QMetaObject.invokeMethod(self.p, "ouvrir")
        self.assertEqual((self.p.property("texte"), self.p.property("choix"), self.p.property("ouvert")), ("", 0, True))

    def test_se_dessine_dans_chaque_ambiance(self):
        for fond, encre in (("#eff0f1", "#232629"), ("#202326", "#fcfcfc"), ("#000000", "#ffffff")):
            with self.subTest(fond=fond):
                self.p.setProperty("fond", QColor(fond))
                self.p.setProperty("encre", QColor(encre))
                self.p.setProperty("contraste", fond == "#000000")
                QTest.qWait(30)
                image = self.vue.grabWindow()
                k = image.width() / 1280
                self.assertEqual(image.pixelColor(int(340 * k), int((self.plaque().y() + self.plaque().height() - 30) * k)).name(), fond)


if __name__ == "__main__":
    unittest.main()
