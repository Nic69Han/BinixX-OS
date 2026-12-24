"""Fenêtres légères de BinixX OS (étape 2 d'« Horizon », docs/fenetres-legeres.md) : une seule surface claire du titre jusqu'en bas,
quatre coins arrondis, plus de traits ni de cadres, des lignes plus aérées et une sélection teintée au lieu d'un bloc gris.

Deux parties, posées par variantes-themes.py à la construction de l'image :
  - l'intérieur des fenêtres (style Kvantum, d'après celui de Win11OS KDE) : les pièces nommées dans PIECES sont redessinées, le reste
    (cases à cocher, curseurs, flèches…) est gardé ;
  - le cadre des fenêtres (décoration Aurorae) : dessin et boutons de BinixX OS.
La construction échoue si une pièce ou un réglage attendu a disparu du style d'origine.
"""
import re
import xml.etree.ElementTree as ET
from collections import namedtuple

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

# fenetre : barre de titre, outils et volets ; contenu : listes, textes ; creux : champs et boutons ; encre : texte
Palette = namedtuple("Palette", "fenetre contenu alterne creux encre doux accent selection liseret force_liseret ombre")
PALETTES = {
    "light": Palette("#F6F8FC", "#FFFFFF", "#F8FAFD", "#E8EDF6", "#1B2230", "#8A93A6", "#0C6EEE", "#ADCFFB", "#102856", 0.16, 0.20),
    "dark": Palette("#1B1F2B", "#212635", "#252B3B", "#2D3447", "#EEF1F8", "#77819A", "#ADCFFB", "#0C6EEE", "#FFFFFF", 0.13, 0.42),
}
VERRE_MENUS = 0.82          # opacité des menus en verre dépoli
MENUS_ORIGINE = {"light": (("#f0f0f0", "#f5f5f5"), "0.5"), "dark": (("#2d2d2d",), "0.6")}    # fonds des menus et bulles de Win11OS KDE
RAYON = 12                  # coins des fenêtres
CADRE = 4                   # bord sous et à côté du contenu ; un contenu carré tient dans l'arrondi tant que RAYON < 3,41 × CADRE
MARGES = (32, 47, 76, 47)   # place de l'ombre autour de la fenêtre : haut, droite, bas, gauche (Padding* du thème)
MORCEAU = 25                # taille des morceaux du cadre, plus grande que RAYON
COTES = ("topleft", "top", "topright", "left", "", "right", "bottomleft", "bottom", "bottomright")


def _rect(x, y, l, h, couleur, opacite, ident=""):
    ident = f' id="{ident}"' if ident else ""
    return f'<rect{ident} x="{x:g}" y="{y:g}" width="{l:g}" height="{h:g}" fill="{couleur}" fill-opacity="{opacite:g}"/>'


def _quart(cx, cy, r, sx, sy):
    """Quart de disque de centre (cx, cy), vers le coin (sx, sy) : -1 à gauche ou en haut, 1 à droite ou en bas."""
    return f"M{cx:g} {cy:g}L{cx + sx * r:g} {cy:g}A{r:g} {r:g} 0 0 {1 if sx * sy > 0 else 0} {cx:g} {cy + sy * r:g}Z"


def _anneau(cx, cy, r, e, sx, sy):
    """Quart d'anneau d'épaisseur e, juste à l'intérieur du rayon r (rempli, et non tracé : la boîte du morceau reste exacte)."""
    b, i = (1 if sx * sy > 0 else 0), r - e
    return (f"M{cx + sx * r:g} {cy:g}A{r:g} {r:g} 0 0 {b} {cx:g} {cy + sy * r:g}L{cx:g} {cy + sy * i:g}"
            f"A{i:g} {i:g} 0 0 {1 - b} {cx + sx * i:g} {cy:g}Z")


def cadre(nom, x, y, r, couleur, opacite, trait=None, epaisseur=1):
    """Pièce arrondie en neuf morceaux (nom, nom-top, nom-topleft…) de rayon r, posée en (x, y) ; trait : (couleur, opacité) du bord."""
    c, sortie = 10, []
    for i, cote in enumerate(COTES):
        colonne, ligne = i % 3, i // 3
        px, py = x + (0, r, r + c)[colonne], y + (0, r, r + c)[ligne]
        l, h = (r, c, r)[colonne], (r, c, r)[ligne]
        dessin = [_rect(px, py, l, h, "#000000", 0)]
        if colonne != 1 and ligne != 1:
            sx, sy = colonne - 1, ligne - 1
            cx, cy = px + (r if sx < 0 else 0), py + (r if sy < 0 else 0)
            dessin.append(f'<path d="{_quart(cx, cy, r, sx, sy)}" fill="{couleur}" fill-opacity="{opacite:g}"/>')
            if trait:
                dessin.append(f'<path d="{_anneau(cx, cy, r, epaisseur, sx, sy)}" fill="{trait[0]}" fill-opacity="{trait[1]:g}"/>')
        else:
            dessin.append(_rect(px, py, l, h, couleur, opacite))
            if trait and cote:
                bord = {"top": (px, py, l, epaisseur), "bottom": (px, py + h - epaisseur, l, epaisseur),
                        "left": (px, py, epaisseur, h), "right": (px + l - epaisseur, py, epaisseur, h)}[cote]
                dessin.append(_rect(*bord, *trait))
        sortie.append(f'<g id="{nom}{"-" + cote if cote else ""}">{"".join(dessin)}</g>')
    return "".join(sortie)


def pieces(p):
    """Les pièces redessinées : nom → (rayon, couleur, opacité, bord ou None, épaisseur du bord)."""
    anneau, rien = (p.accent, 1), (p.encre, 0)
    return {
        "itemview-focused": (8, p.encre, 0.06, None, 1), "itemview-pressed": (8, p.accent, 0.22, None, 1),
        "itemview-toggled": (8, p.accent, 0.16, None, 1),
        "button-normal": (8, p.creux, 1, None, 1), "button-focused": (8, p.accent, 0.18, None, 1),
        "button-pressed": (8, p.accent, 0.25, None, 1), "button-toggled": (8, p.accent, 0.22, None, 1),
        "tbutton-normal": (8, *rien, None, 1), "tbutton-focused": (8, p.encre, 0.07, None, 1),
        "tbutton-pressed": (8, p.encre, 0.12, None, 1), "tbutton-toggled": (8, p.accent, 0.18, None, 1),
        "combo-normal": (8, p.creux, 1, None, 1), "combo-focused": (8, p.accent, 0.18, None, 1),
        "combo-pressed": (8, p.accent, 0.25, None, 1),
        "lineedit-normal": (8, p.creux, 1, None, 1), "lineedit-focused": (8, p.contenu, 1, anneau, 2),
        "common-normal": (4, *rien, None, 1), "common-focused": (4, *rien, None, 1),
        "menubar-normal": (4, *rien, None, 1),
        "menubar-normal-inactive": (4, *rien, None, 1),
        "tabframe-normal": (8, p.contenu, 1, None, 1),
        "menuitem-normal": (6, p.accent, 0.16, None, 1),
        "tab-normal": (8, *rien, None, 1), "tab-focused": (8, p.encre, 0.06, None, 1), "tab-toggled": (8, p.accent, 0.16, None, 1),
    }


# Réglages du style : section → clé → valeur (la clé doit exister dans la section ou dans PanelButtonCommand, dont tout hérite)
def reglages(p):
    bords = {f"frame.{c}": "8" for c in ("top", "bottom", "left", "right")}
    return {
        "%General": {"layout_spacing": "8", "layout_margin": "12", "toolbar_item_spacing": "4", "scroll_width": "8"},
        "GeneralColors": {"window.color": p.fenetre, "base.color": p.contenu, "alt.base.color": p.alterne, "button.color": p.creux,
                          "highlight.color": p.selection, "inactive.highlight.color": p.selection + "60",
                          "text.color": p.encre, "window.text.color": p.encre, "button.text.color": p.encre,
                          "tooltip.text.color": p.encre, "highlight.text.color": p.encre, "disabled.text.color": p.doux},
        "ItemView": {"frame.top": "6", "frame.bottom": "6", "frame.left": "8", "frame.right": "8"},
        "MenuItem": {"frame.top": "7", "frame.bottom": "7", "frame.left": "6", "frame.right": "6"},
        "LineEdit": bords, "ComboBox": bords, "PanelButtonCommand": bords,
        "ToolbarButton": bords | {"frame.expansion": "0"},
    }


def interieur_dessin(texte, variante, verre=False):
    """Le .svg du style avec les pièces de BinixX OS à la place de celles d'origine ; verre : menus et bulles en verre dépoli (à n'employer
    qu'avec le flou de KWin), pleins sinon. Ceux d'origine, à 50 ou 60 %, laissaient lire la fenêtre du dessous sans flou."""
    p = PALETTES[variante]
    fonds_menus, opacite = MENUS_ORIGINE[variante]
    racine = ET.fromstring(texte)
    menus = 0
    for element in racine.iter():
        style = dict(morceau.split(":", 1) for morceau in element.get("style", "").split(";") if ":" in morceau)
        if style.get("fill") in fonds_menus and style.get("opacity") == opacite:
            style.update({"fill": p.contenu, "opacity": f"{VERRE_MENUS if verre else 1:g}"})
            element.set("style", ";".join(f"{cle}:{valeur}" for cle, valeur in style.items()))
            menus += 1
    if menus < 20:
        raise SystemExit(f"Win11OS-{variante}.svg : {menus} fonds de menus et de bulles trouvés seulement, le style d'origine a changé, à revoir")
    nouvelles = pieces(p)
    motif = re.compile(rf"^({'|'.join(sorted(nouvelles, key=len, reverse=True))})(-(top|bottom)?(left|right)?2?)?$")
    retirees = set()
    for parent in list(racine.iter()):
        for enfant in list(parent):
            trouve = motif.match(enfant.get("id", ""))
            if trouve:
                parent.remove(enfant)
                retirees.add(trouve[1])
    absentes = set(nouvelles) - retirees - {"tbutton-focused"}      # celle-ci n'existait pas : le survol d'un bouton ne se voyait pas
    if absentes:
        raise SystemExit(f"Win11OS-{variante}.svg : pièces introuvables, le style d'origine a changé, à revoir : {sorted(absentes)}")
    # le fond des fenêtres, le même qu'elles soient actives ou non (l'ombre suffit à montrer laquelle est active)
    for nom in ("window-normal", "window-normal-inactive"):
        fonds = [e for e in racine.iter() if e.get("id") == nom]
        if len(fonds) != 1:
            raise SystemExit(f"Win11OS-{variante}.svg : « {nom} » trouvé {len(fonds)} fois")
        fonds[0].set("style", f"fill:{p.fenetre};fill-opacity:1;stroke:none")
    fragment = "".join(cadre(nom, 5000 + 60 * (i % 8), 60 * (i // 8), *valeurs) for i, (nom, valeurs) in enumerate(nouvelles.items()))
    racine.append(ET.fromstring(f'<g xmlns="{SVG}" id="binixx-fenetres-legeres">{fragment}</g>'))
    return ET.tostring(racine, encoding="unicode")


def interieur_reglages(texte, variante):
    """Le .kvconfig du style : palette, marges et textes lisibles ; SystemExit si une section attendue manque."""
    p = PALETTES[variante]
    morceaux = re.split(r"(?m)^\[(.+?)\]\n", texte)
    sections = dict(zip(morceaux[1::2], morceaux[2::2]))
    for section, valeurs in reglages(p).items():
        if section not in sections:
            raise SystemExit(f"Win11OS-{variante}.kvconfig : section [{section}] introuvable, le style d'origine a changé, à revoir")
        corps = sections[section]
        for cle, valeur in valeurs.items():
            corps, n = re.subn(rf"(?m)^{re.escape(cle)}=.*$", f"{cle}={valeur}", corps)
            if not n:
                corps = f"{cle}={valeur}\n" + corps
        sections[section] = corps
    # le texte de chaque pièce : une seule encre, au lieu de gris moyens
    for section in sections:
        if section not in ("%General", "GeneralColors", "Hacks"):
            sections[section] = re.sub(r"(?m)^(text\.\w+\.color)=.*$", rf"\1={p.encre}", sections[section])
    return morceaux[0] + "".join(f"[{nom}]\n{corps}" for nom, corps in sections.items())


def _ombre(force):
    """Ombre douce : forte près du bord, éteinte avant la limite de l'image."""
    return "".join(f'<stop offset="{o:g}" stop-color="#050A1E" stop-opacity="{force * a:.4f}"/>'
                   for o, a in ((0, 1), (0.12, 0.62), (0.3, 0.32), (0.55, 0.12), (0.8, 0.03), (1, 0)))


def decoration(variante):
    """decoration.svg : la fenêtre active (decoration-*) et inactive (ombre plus légère). Fond plein, de la couleur de
    la fenêtre : le titre et le contenu ne font qu'une surface, avec ou sans flou ; pas de masque, donc rien à flouter pour KWin."""
    p = PALETTES[variante]
    haut, droite, bas, gauche = MARGES
    m, r, c = MORCEAU, RAYON, 10
    defs, corps = [], []
    for n, (etat, force) in enumerate((("decoration", p.ombre), ("decoration-inactive", p.ombre * 0.55))):
        y0 = n * 220
        colonnes = ((0, gauche + m), (gauche + m, c), (gauche + m + c, droite + m))
        lignes = ((y0, haut + m), (y0 + haut + m, c), (y0 + haut + m + c, bas + m))
        for i, cote in enumerate(COTES):
            (px, l), (py, h) = colonnes[i % 3], lignes[i // 3]
            sx, sy = i % 3 - 1, i // 3 - 1
            ox, oy = {-1: gauche, 1: droite}.get(sx, 0), {-1: haut, 1: bas}.get(sy, 0)    # place de l'ombre dans ce morceau
            dessin = [_rect(px, py, l, h, "#000000", 0)]
            fx, fy = px + (ox if sx < 0 else 0), py + (oy if sy < 0 else 0)                # la fenêtre dans ce morceau
            fl, fh = l - ox, h - oy
            if sx and sy:
                cx, cy = fx + (r if sx < 0 else fl - r), fy + (r if sy < 0 else fh - r)    # centre de l'arrondi
                ident = f"o-{etat}-{cote}"
                # l'ombre d'un coin est un quart d'ellipse, rayons différents en largeur et en hauteur
                rx, ry = r + ox, r + oy
                defs.append(f'<radialGradient id="{ident}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" '
                            f'gradientTransform="translate({cx:g} {cy:g}) scale({rx:g} {ry:g})">{_ombre_coin(force, r, (rx + ry) / 2)}'
                            "</radialGradient>")
                x1, y1 = (px if sx < 0 else px + l), (py if sy < 0 else py + h)
                ax, ay = px + l if sx < 0 else px, py + h if sy < 0 else py
                # le coin de l'ombre, moins la fenêtre ; puis ses deux prolongements le long des bords
                zone = (f"M{x1:g} {y1:g}L{cx:g} {y1:g}L{cx:g} {cy + sy * r:g}A{r} {r} 0 0 {0 if sx * sy > 0 else 1} "
                        f"{cx + sx * r:g} {cy:g}L{x1:g} {cy:g}Z")
                dessin.append(f'<path d="{zone}" fill="url(#{ident})"/>')
                dessin.append(_rect(min(cx, ax), py if sy < 0 else fy + fh, abs(ax - cx), oy, f"url(#h-{etat}-{sy})", 1))
                dessin.append(_rect(px if sx < 0 else fx + fl, min(cy, ay), ox, abs(ay - cy), f"url(#v-{etat}-{sx})", 1))
                ix, iy = (cx if sx < 0 else fx), (cy if sy < 0 else fy)
                dessin.append(f'<path d="{_quart(cx, cy, r, sx, sy)}" fill="{p.fenetre}"/>')
                dessin.append(_rect(ix, fy, fl - r, fh, p.fenetre, 1))
                dessin.append(_rect(fx if sx < 0 else cx, iy, r, fh - r, p.fenetre, 1))
                trait = (p.liseret, p.force_liseret)
                dessin.append(f'<path d="{_anneau(cx, cy, r, 1, sx, sy)}" fill="{trait[0]}" fill-opacity="{trait[1]:g}"/>')
                dessin.append(_rect(ix, fy if sy < 0 else fy + fh - 1, fl - r, 1, *trait))
                dessin.append(_rect(fx if sx < 0 else fx + fl - 1, iy, 1, fh - r, *trait))
            else:
                dessin.append(_rect(fx, fy, fl, fh, p.fenetre, 1))
                if sy:
                    dessin.append(_rect(fx, fy if sy < 0 else fy + fh - 1, fl, 1, p.liseret, p.force_liseret))
                    dessin.append(_rect(px, py if sy < 0 else fy + fh, l, oy, f"url(#h-{etat}-{sy})", 1))
                elif sx:
                    dessin.append(_rect(fx if sx < 0 else fx + fl - 1, fy, 1, fh, p.liseret, p.force_liseret))
                    dessin.append(_rect(px if sx < 0 else fx + fl, py, ox, h, f"url(#v-{etat}-{sx})", 1))
            corps.append(f'<g id="{etat}-{cote or "center"}">{"".join(dessin)}</g>')
        arrets = _ombre(force)
        for sens in (-1, 1):
            # du bord de la fenêtre vers l'extérieur
            a, b = (1, 0) if sens < 0 else (0, 1)
            defs.append(f'<linearGradient id="h-{etat}-{sens}" x1="0" x2="0" y1="{a}" y2="{b}">{arrets}</linearGradient>')
            defs.append(f'<linearGradient id="v-{etat}-{sens}" y1="0" y2="0" x1="{a}" x2="{b}">{arrets}</linearGradient>')
    return _document(gauche + droite + 2 * m + c, 2 * 220, f'<defs>{"".join(defs)}</defs>{"".join(corps)}')


def _ombre_coin(force, r, total):
    d = r / total
    return f'<stop offset="0" stop-color="#050A1E" stop-opacity="{force:.4f}"/>' + "".join(
        f'<stop offset="{d + (1 - d) * o:.4f}" stop-color="#050A1E" stop-opacity="{force * a:.4f}"/>'
        for o, a in ((0, 1), (0.12, 0.62), (0.3, 0.32), (0.55, 0.12), (0.8, 0.03), (1, 0)))


def _document(largeur, hauteur, corps):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!-- BinixX OS : fenêtres légères, dessin de build_files/fenetres_legeres.py (Apache-2.0) -->\n'
            f'<svg xmlns="{SVG}" version="1.1" width="{largeur:g}" height="{hauteur:g}" viewBox="0 0 {largeur:g} {hauteur:g}">{corps}</svg>\n')


BOUTON = (44, 34)
ROUGE = "#D92D3A"
GLYPHES = {     # traits de 10 px centrés en (0, 0)
    "close": "M-4.5 -4.5L4.5 4.5M4.5 -4.5L-4.5 4.5",
    "minimize": "M-5 0H5",
    "maximize": "M-2.5 -4.5H2.5A2 2 0 0 1 4.5 -2.5V2.5A2 2 0 0 1 2.5 4.5H-2.5A2 2 0 0 1 -4.5 2.5V-2.5A2 2 0 0 1 -2.5 -4.5Z",
    "restore": "M-3 -2.5H1A1.5 1.5 0 0 1 2.5 -1V3A1.5 1.5 0 0 1 1 4.5H-3A1.5 1.5 0 0 1 -4.5 3V-1A1.5 1.5 0 0 1 -3 -2.5Z"
               "M-2 -4.5H2.5A2 2 0 0 1 4.5 -2.5V2",
}


def bouton(nom, variante):
    """Un bouton de la barre de titre : un trait fin, et au survol une pastille arrondie (rouge pour fermer)."""
    p, (l, h), corps = PALETTES[variante], BOUTON, []
    for i, (etat, fond, encre) in enumerate((("active", 0, 0.9), ("inactive", 0, 0.45), ("deactivated", 0, 0.25), ("hover", 0.10, 1),
                                             ("pressed", 0.17, 1))):
        y = i * (h + 10)
        couleur_fond, trait = p.encre, p.encre
        if nom == "close" and fond:
            couleur_fond, trait, fond = ROUGE, "#FFFFFF", (1 if etat == "hover" else 0.8)
        corps.append(f'<g id="{etat}-center">{_rect(0, y, l, h, "#000000", 0)}'
                     f'<rect x="4" y="{y + 4}" width="{l - 8}" height="{h - 8}" rx="9" fill="{couleur_fond}" fill-opacity="{fond:g}"/>'
                     f'<path transform="translate({l / 2:g} {y + h / 2:g})" d="{GLYPHES[nom]}" fill="none" stroke="{trait}" '
                     f'stroke-opacity="{encre:g}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return _document(l, 5 * (h + 10), "".join(corps))


def _rvb(couleur):
    return ",".join(str(int(couleur[i:i + 2], 16)) for i in (1, 3, 5))


def decoration_reglages(variante):
    """Les mesures de la décoration (fichier *rc d'Aurorae)."""
    p, (l, h) = PALETTES[variante], BOUTON
    haut, droite, bas, gauche = MARGES
    general = {"ActiveTextColor": _rvb(p.encre), "InactiveTextColor": _rvb(p.doux), "TitleAlignment": "Left",
               "TitleVerticalAlignment": "Center", "Animation": 120, "Shadow": "true"}
    mesures = {"BorderLeft": CADRE, "BorderRight": CADRE, "BorderBottom": CADRE,
               "TitleEdgeTop": 2, "TitleEdgeBottom": 0, "TitleEdgeLeft": 10, "TitleEdgeRight": 2, "TitleBorderLeft": 8, "TitleBorderRight": 0,
               "TitleHeight": h, "ButtonWidth": 26, "ButtonWidthClose": l, "ButtonWidthMaximizeRestore": l, "ButtonWidthMinimize": l,
               "ButtonWidthKeepabove": l, "ButtonWidthKeepbelow": l, "ButtonWidthHelp": l, "ButtonWidthAlldesktops": 30,
               "ButtonHeight": h, "ButtonSpacing": 0, "ButtonMarginTop": 0, "ExplicitButtonSpacer": 10,
               "PaddingTop": haut, "PaddingBottom": bas, "PaddingRight": droite, "PaddingLeft": gauche,
               "TitleEdgeTopMaximized": 0, "TitleEdgeBottomMaximized": 0, "TitleEdgeLeftMaximized": 10, "TitleEdgeRightMaximized": 0}
    return "\n".join(["[General]", *(f"{c}={v}" for c, v in general.items()), "", "[Layout]", *(f"{c}={v}" for c, v in mesures.items()), ""])


# Couleurs du schéma KDE (applications en Kirigami, le Centre) : les mêmes surfaces que ci-dessus
def schema_couleurs(variante):
    """{section: {clé: « r,v,b »}} à poser dans le schéma de couleurs de l'ambiance."""
    p = PALETTES[variante]
    fenetre = {"BackgroundNormal": _rvb(p.fenetre), "ForegroundNormal": _rvb(p.encre)}
    return {"Colors:Window": fenetre, "Colors:Header": fenetre, "Colors:Header][Inactive": fenetre,
            "Colors:View": {"BackgroundNormal": _rvb(p.contenu), "BackgroundAlternate": _rvb(p.alterne), "ForegroundNormal": _rvb(p.encre)},
            "Colors:Button": {"BackgroundNormal": _rvb(p.creux), "ForegroundNormal": _rvb(p.encre)}}


def poser_schema(texte, variante):
    """Le schéma de couleurs avec ces surfaces ; SystemExit si une section attendue manque."""
    for section, valeurs in schema_couleurs(variante).items():
        trouve = re.search(rf"(?m)^\[{re.escape(section)}\]\n((?:(?!\[).*\n?)*)", texte)
        if not trouve:
            raise SystemExit(f"schéma de couleurs {variante} : section [{section}] introuvable, Brise a changé, à revoir")
        corps = trouve[1]
        for cle, valeur in valeurs.items():
            corps, n = re.subn(rf"(?m)^{cle}=.*$", f"{cle}={valeur}", corps)
            if n != 1:
                raise SystemExit(f"schéma de couleurs {variante} : [{section}] {cle} trouvé {n} fois")
        texte = texte[:trouve.start(1)] + corps + texte[trouve.end(1):]
    return texte
