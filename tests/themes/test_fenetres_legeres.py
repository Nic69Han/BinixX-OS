"""Tests des fenêtres légères (build_files/fenetres_legeres.py) et de leur pose (build_files/variantes-themes.py) : cadre complet et de la
même couleur que l'intérieur, quatre coins arrondis sans que le contenu dépasse, textes lisibles, menus pleins quand le flou manque.

python3 -m unittest discover -s tests/themes
"""
import configparser
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(RACINE, "build_files"))
import fenetres_legeres as F

KVANTUM = os.path.join(RACINE, "system_files", "usr", "share", "Kvantum")
VARIANTES = ("light", "dark")


def origine(variante, extension):
    with open(os.path.join(KVANTUM, f"Win11OS-{variante}", f"Win11OS-{variante}.{extension}"), encoding="utf-8") as fichier:
        return fichier.read()


def elements(texte):
    return {e.get("id"): e for e in ET.fromstring(texte.encode()).iter() if e.get("id")}


def reglages(texte):
    lecture = configparser.RawConfigParser(strict=False)
    lecture.optionxform = str
    lecture.read_string(texte)
    return lecture


def melange(dessus, opacite, dessous):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (dessus, dessous))
    return "#" + "".join(f"{round(x * opacite + y * (1 - opacite)):02X}" for x, y in zip(a, b))


def contraste(un, deux):
    def luminance(couleur):
        v = [int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    clair, sombre = sorted((luminance(un), luminance(deux)), reverse=True)
    return (clair + 0.05) / (sombre + 0.05)


class Cadre(unittest.TestCase):
    def test_tous_les_morceaux_du_cadre_sont_la(self):
        for variante in VARIANTES:
            ids = elements(F.decoration(variante))
            for etat in ("decoration", "decoration-inactive"):
                for cote in F.COTES:
                    self.assertIn(f"{etat}-{cote or 'center'}", ids)

    def test_les_identifiants_sont_uniques(self):
        for variante in VARIANTES:
            ids = re.findall(r'\bid="([^"]+)"', F.decoration(variante))
            self.assertEqual(len(ids), len(set(ids)))

    def test_le_cadre_est_plein_et_de_la_couleur_de_la_fenetre(self):
        for variante in VARIANTES:
            texte = F.decoration(variante)
            centre = elements(texte)["decoration-center"]
            fonds = [e for e in centre if e.get("fill") == F.PALETTES[variante].fenetre]
            self.assertEqual([e.get("fill-opacity") for e in fonds], ["1"])
            self.assertNotIn('id="mask-', texte)

    def test_un_contenu_carre_ne_depasse_pas_du_coin_arrondi(self):
        """Aurorae ne coupe pas le contenu : son coin, à CADRE pixels des bords, doit rester dans l'arrondi."""
        ecart = (F.RAYON - F.CADRE) * 2 ** 0.5
        self.assertLess(ecart, F.RAYON)
        self.assertLess(F.RAYON, F.MORCEAU)

    def test_les_mesures_suivent_le_dessin(self):
        for variante in VARIANTES:
            mesures = reglages(F.decoration_reglages(variante))["Layout"]
            self.assertEqual(tuple(int(mesures[f"Padding{c}"]) for c in ("Top", "Right", "Bottom", "Left")), F.MARGES)
            self.assertEqual({int(mesures[f"Border{c}"]) for c in ("Left", "Right", "Bottom")}, {F.CADRE})
            self.assertEqual(int(mesures["TitleHeight"]), int(mesures["ButtonHeight"]))

    def test_les_boutons_ont_tous_leurs_etats(self):
        for variante in VARIANTES:
            for nom in F.GLYPHES:
                ids = elements(F.bouton(nom, variante))
                for etat in ("active", "inactive", "deactivated", "hover", "pressed"):
                    self.assertIn(f"{etat}-center", ids, nom)
            self.assertIn(F.ROUGE, F.bouton("close", variante))
            self.assertNotIn(F.ROUGE, F.bouton("maximize", variante))


class Interieur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dessins = {(v, verre): F.interieur_dessin(origine(v, "svg"), v, verre) for v in VARIANTES for verre in (False, True)}
        cls.ids = {cle: elements(texte) for cle, texte in cls.dessins.items()}

    def test_chaque_piece_redessinee_a_ses_neuf_morceaux_une_seule_fois(self):
        for (variante, verre), texte in self.dessins.items():
            tous = re.findall(r'\bid="([^"]+)"', texte)
            for piece in F.pieces(F.PALETTES[variante]):
                for cote in F.COTES:
                    self.assertEqual(tous.count(piece + (f"-{cote}" if cote else "")), 1, f"{variante} {piece} {cote}")

    def test_aucun_lien_vers_une_piece_retiree(self):
        for cle, texte in self.dessins.items():
            for lien in re.findall(r'href="#([^"]+)"', texte):
                if lien not in elements(origine(cle[0], "svg")):
                    continue        # lien déjà mort dans le dessin d'origine
                self.assertIn(lien, self.ids[cle], cle)

    def test_la_fenetre_a_la_couleur_du_cadre_active_ou_non(self):
        for (variante, _), ids in self.ids.items():
            for nom in ("window-normal", "window-normal-inactive"):
                self.assertIn(f"fill:{F.PALETTES[variante].fenetre};fill-opacity:1", ids[nom].get("style"))

    def test_les_menus_sont_pleins_sans_flou_et_translucides_avec(self):
        for (variante, verre), ids in self.ids.items():
            attendu = f"{F.VERRE_MENUS:g}" if verre else "1"
            for nom in ("menu-normal", "menu-shadow-topright", "tooltip-normal"):
                fonds = [e.get("style") for e in ids[nom].iter() if f"fill:{F.PALETTES[variante].contenu}" in e.get("style", "")]
                self.assertTrue(fonds, f"{variante} {nom}")
                for style in fonds:
                    self.assertRegex(style, rf"(^|;)opacity:{re.escape(attendu)}(;|$)")

    def test_les_textes_se_lisent_sur_toutes_les_surfaces(self):
        for variante in VARIANTES:
            p = F.PALETTES[variante]
            for fond in (p.fenetre, p.contenu, p.alterne, p.creux):
                self.assertGreaterEqual(contraste(p.encre, fond), 7, f"{variante} {fond}")
            for nom, (_, couleur, opacite, _, _) in F.pieces(p).items():
                for dessous in (p.fenetre, p.contenu):
                    self.assertGreaterEqual(contraste(p.encre, melange(couleur, opacite, dessous)), 7, f"{variante} {nom}")
            self.assertGreaterEqual(contraste(p.encre, p.selection), 4.0 if variante == "dark" else 7, variante)

    def test_les_reglages_ont_les_couleurs_de_la_palette(self):
        for variante in VARIANTES:
            p = F.PALETTES[variante]
            lus = reglages(F.interieur_reglages(origine(variante, "kvconfig"), variante))
            self.assertEqual(lus["GeneralColors"]["window.color"], p.fenetre)
            self.assertEqual(lus["GeneralColors"]["base.color"], p.contenu)
            self.assertEqual(lus["ItemView"]["text.normal.color"], p.encre)
            self.assertEqual(lus["%General"]["layout_margin"], "12")

    def test_un_style_d_origine_change_arrete_la_construction(self):
        with self.assertRaises(SystemExit):
            F.interieur_dessin(origine("light", "svg").replace('id="itemview-toggled', 'id="autre'), "light")
        with self.assertRaises(SystemExit):
            F.interieur_dessin(origine("light", "svg").replace("#f0f0f0", "#eeeeee").replace("#f5f5f5", "#eeeeee"), "light")
        with self.assertRaises(SystemExit):
            F.interieur_reglages(origine("dark", "kvconfig").replace("[ItemView]", "[Autre]"), "dark")


class Schema(unittest.TestCase):
    TEXTE = "".join(f"[{s}]\nBackgroundAlternate=1,1,1\nBackgroundNormal=2,2,2\nForegroundNormal=3,3,3\nForegroundLink=4,4,4\n\n"
                    for s in ("Colors:Button", "Colors:Header", "Colors:Header][Inactive", "Colors:Selection", "Colors:View", "Colors:Window"))

    def test_les_surfaces_sont_posees_et_le_reste_garde(self):
        texte = F.poser_schema(self.TEXTE, "light")
        self.assertEqual(texte.count("BackgroundNormal=246,248,252"), 3)
        self.assertIn("[Colors:View]\nBackgroundAlternate=248,250,253\nBackgroundNormal=255,255,255\n", texte)
        self.assertIn("[Colors:Selection]\nBackgroundAlternate=1,1,1\nBackgroundNormal=2,2,2\n", texte)
        self.assertEqual(texte.count("ForegroundLink=4,4,4"), 6)

    def test_une_section_absente_arrete_la_construction(self):
        with self.assertRaises(SystemExit):
            F.poser_schema(self.TEXTE.replace("[Colors:View]", "[Autre]"), "dark")


if __name__ == "__main__":
    unittest.main()
