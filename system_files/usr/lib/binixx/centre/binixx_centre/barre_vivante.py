"""La barre qui s'agrandit (à l'essai) : ce qu'elle montre, ce qu'elle ouvre, et comment on l'active. Aucune dépendance à Qt.

L'interface est un composant de Plasma (org.binixx.barre) qui prend la place du menu de démarrage dans la barre. Il ne sait que
dessiner : il lance /usr/libexec/binixx/binixx-barre-vivante, qui répond en JSON avec la recherche unique de BinixX OS (recherche.py).

Plasma lance les commandes de ses composants par un shell. Le texte tapé et les actions passent donc toujours en hexadécimal
(« word » : 776f7264) : aucun caractère tapé ne peut y être compris comme une commande.

Testé seul (tests/image/centre/test_barre_vivante.py). Voir docs/barre-vivante.md.
"""

import argparse
import ast
import base64
import configparser
import json
import operator
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET

from . import barre, comprendre, demandes, icones, launch, recherche, theme

COMPOSANT = "org.binixx.barre"
MENU = "org.kde.plasma.kickoff"
FAVORIS = "/etc/xdg/kicker-extra-favoritesrc"
RECENTS = "~/.local/share/recently-used.xbel"
NAVIGATEUR = "org.mozilla.firefox.desktop"
MAX_RECENTS = 4
TAILLE_MAX = 5_000_000      # au-delà, la liste des fichiers récents n'est pas lue

# --- le calcul ---------------------------------------------------------------------------------------------------

OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
              ast.Pow: operator.pow}
CALCUL = re.compile(r"[\d.,\s()+\-*/x×÷^%]+")
DATE = re.compile(r"\s*\d{1,4}([/.-])\d{1,2}\1\d{1,4}\s*")


def _valeur(noeud):
    if isinstance(noeud, ast.Expression):
        return _valeur(noeud.body)
    if isinstance(noeud, ast.Constant) and type(noeud.value) in (int, float):
        return noeud.value
    if isinstance(noeud, ast.UnaryOp) and isinstance(noeud.op, (ast.UAdd, ast.USub)):
        valeur = _valeur(noeud.operand)
        return -valeur if isinstance(noeud.op, ast.USub) else valeur
    if isinstance(noeud, ast.BinOp) and type(noeud.op) in OPERATIONS:
        gauche, droite = _valeur(noeud.left), _valeur(noeud.right)
        if isinstance(noeud.op, ast.Pow) and (abs(droite) > 100 or abs(gauche) > 1e6):
            raise ValueError("puissance trop grande")
        return OPERATIONS[type(noeud.op)](gauche, droite)
    raise ValueError("calcul non pris en charge")


def calcul(texte):
    """« 12*7,5 » -> « 90 » ; None si ce n'est pas un calcul (un nombre seul, une date, des mots)."""
    if len(texte) > 100 or not CALCUL.fullmatch(texte) or DATE.fullmatch(texte) or not re.search(r"\d\s*[+\-*/x×÷^%]", texte):
        return None
    propre = re.sub(r"(?<=\d)[\s\u00a0\u202f]+(?=\d{3}(?!\d))", "", texte).replace(",", ".")
    propre = re.sub(r"[x×]", "*", propre).replace("÷", "/").replace("^", "**")
    propre = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", propre)
    propre = re.sub(r"(?<![\d.])0+(?=\d)", "", propre)       # « 007 » n'est pas un nombre pour Python
    try:
        valeur = _valeur(ast.parse(propre.strip(), mode="eval"))
        if isinstance(valeur, complex) or abs(valeur) > 1e15:
            return None
        arrondi = round(float(valeur), 10)
    except (ValueError, SyntaxError, ArithmeticError, TypeError, RecursionError, MemoryError):
        return None
    ecrit = f"{arrondi:.10f}".rstrip("0").rstrip(".").replace(".", ",")
    return "0" if ecrit in ("-0", "") else ecrit


# --- ce qu'on montre ---------------------------------------------------------------------------------------------

def image_de(nom, couleurs=theme.ACCENTS["bleu-fonce"]):
    """L'icône d'un résultat pour QML : un nom du thème tel quel ; un pictogramme de BinixX OS (« :wifi ») devient une image, blanc
    sur une plaque de couleur comme les icônes des applications."""
    if not nom.startswith(":"):
        return nom or "application-x-executable"
    dessin = icones.ICONES.get(nom[1:], icones.ICONES["info"])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 48 48"><defs>'
           f'<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{couleurs[0]}"/>'
           f'<stop offset="1" stop-color="{couleurs[-1]}"/></linearGradient></defs><rect width="48" height="48" rx="14" fill="url(#f)"/>'
           '<g transform="translate(12 12)" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" '
           f'stroke-linejoin="round">{dessin}</g></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


AUBE = ("#F0803C", "#FFB27A")       # la couleur de ce que BinixX propose de lui-même
COULEURS = {"Réglages": theme.ACCENTS["indigo"], "Logiciels Windows": theme.ACCENTS["bleu-fonce"]}


def _element(resultat):
    return {"titre": resultat.titre, "precision": resultat.precision, "action": list(resultat.action),
            "icone": image_de(resultat.icone, COULEURS.get(resultat.categorie, theme.ACCENTS["bleu-fonce"]))}


def _groupes(groupes):
    return [{"titre": categorie, "elements": [_element(r) for r in liste]} for categorie, liste in groupes]


def propositions(texte, trouve):
    """Ce que BinixX OS propose de faire pour `texte` (docs/barre-ia.md). Un seul mot est d'abord une recherche : on ne propose que si elle
    ne donne rien."""
    if len(texte.strip()) < 4 or (trouve and len(texte.split()) < 2) or not demandes.lire_journal()["actif"]:
        return []
    connues = [(nom, demandes.DEMANDES[nom]) for nom in comprendre.actions_pour(texte) if nom in demandes.DEMANDES]
    return [{"titre": d.titre, "precision": d.precision, "icone": image_de(":" + d.icone, AUBE),
             "action": ["demande", nom, "direct" if d.direct else "question"]} for nom, d in connues]


def chercher(texte, index=None):
    """Les groupes de résultats pour `texte` ; un calcul passe devant, puis ce que BinixX OS propose de faire, sauf si la recherche a
    trouvé quelque chose qui porte ce nom."""
    trouves = (index or recherche.Index()).chercher(texte, 4)
    groupes = _groupes(trouves)
    proposees = propositions(texte, bool(trouves)) if calcul(texte) is None else []
    if proposees:
        groupes.insert(1 if trouves and trouves[0][1][0].score >= 70 else 0, {"titre": "BinixX propose", "elements": proposees})
    resultat = calcul(texte)
    if resultat is not None:
        groupes.insert(0, {"titre": "Calcul", "elements": [{
            "titre": f"{texte.strip()} = {resultat}", "precision": "Entrée pour copier le résultat",
            "action": ["copier", resultat], "icone": "accessories-calculator"}]})
    return groupes


def chercher_fichiers(texte, run=launch.run):
    """Les fichiers dont le nom ou le contenu répond à `texte` (index de KDE) ; à part, car plus lent."""
    commande = recherche.commande_fichiers(texte)
    if not commande:
        return []
    code, sortie = run(commande, timeout=recherche.DELAI_FICHIERS)
    trouves = [r for r in recherche.lire_fichiers(sortie) if os.path.exists(r.action[1])] if code == 0 else []
    return _groupes([("Fichiers", trouves[:4])]) if trouves else []


def _application(lanceur):
    return {"titre": lanceur["nom"], "precision": lanceur["generique"] or lanceur["commentaire"],
            "icone": lanceur["icone"] or "application-x-executable", "action": ["lanceur", lanceur["chemin"]]}


def favoris(liste, chemin=FAVORIS, run=launch.run):
    """Les applications à montrer d'abord : les favoris de BinixX OS, ceux du menu de démarrage d'un compte neuf."""
    lecteur = configparser.ConfigParser(interpolation=None, strict=False)
    lecteur.optionxform = str
    try:
        lecteur.read(chemin, encoding="utf-8")
        voulus = lecteur.get("General", "Prepend", fallback="").split(";")
    except (configparser.Error, UnicodeDecodeError):
        voulus = []
    par_nom = {lanceur["id"] + ".desktop": lanceur for lanceur in liste}
    trouves = []
    for nom in voulus:
        if nom == "preferred://browser":
            code, sortie = run(["xdg-settings", "get", "default-web-browser"], timeout=5)
            nom = sortie.strip() if code == 0 and sortie.strip() in par_nom else NAVIGATEUR
        if nom in par_nom and par_nom[nom] not in trouves:
            trouves.append(par_nom[nom])
    return trouves


def recents(chemin=RECENTS, maximum=MAX_RECENTS):
    """Les derniers fichiers ouverts, du plus récent au plus ancien (liste commune à KDE et aux autres applications)."""
    chemin = os.path.expanduser(chemin)
    try:
        if os.path.getsize(chemin) > TAILLE_MAX:
            return []
        racine = ET.parse(chemin).getroot()
    except (OSError, ET.ParseError):
        return []
    marques = [m for m in racine.iter("bookmark") if m.get("href", "").startswith("file://")]
    marques.sort(key=lambda m: max(m.get("modified", ""), m.get("visited", "")), reverse=True)
    trouves = []
    for marque in marques:
        fichier = urllib.parse.unquote(marque.get("href")[len("file://"):])
        if not os.path.isfile(fichier):
            continue
        genre = next((e.get("type", "") for e in marque.iter() if e.tag.endswith("mime-type")), "")
        trouves.append({"titre": os.path.basename(fichier), "precision": os.path.basename(os.path.dirname(fichier)),
                        "icone": genre.replace("/", "-") or "text-x-generic", "action": ["fichier", fichier]})
        if len(trouves) == maximum:
            break
    return trouves


def accueil(liste=None, run=launch.run, chemin_favoris=FAVORIS, chemin_recents=RECENTS):
    """Ce que montre la barre quand on n'a encore rien tapé."""
    liste = recherche.lanceurs() if liste is None else liste
    return {"favoris": [_application(x) for x in favoris(liste, chemin_favoris, run)],
            "applications": [_application(x) for x in sorted(liste, key=lambda x: recherche.catalogue.normaliser(x["nom"]))],
            "recents": recents(chemin_recents)}


# --- ce qu'on ouvre ----------------------------------------------------------------------------------------------

def _invite(methode):
    return launch._start(["busctl", "--user", "call", "org.kde.LogoutPrompt", "/LogoutPrompt", "org.kde.LogoutPrompt", methode])


SESSION = {
    "verrouiller": lambda: launch._start(["loginctl", "lock-session"]),
    "redemarrer": lambda: _invite("promptReboot"),
    "eteindre": lambda: _invite("promptShutDown"),
}


def ouvrir(action, centre=launch):
    """Ouvre un élément montré par la barre. Les genres possibles sont ceux de recherche.ouvrir ; tout autre est refusé."""
    if not isinstance(action, list) or not action or not all(isinstance(x, str) for x in action):
        return False
    try:
        return bool(recherche.ouvrir(recherche.Resultat("", "", "", "", tuple(action), 0), centre))
    except (KeyError, IndexError, ValueError, TypeError):
        return False


# --- l'activer, revenir en arrière -------------------------------------------------------------------------------

def script_d_echange(ancien, nouveau, reglages=()):
    """Le script Plasma qui remplace `ancien` par `nouveau` au même endroit de la barre. Le nouveau est ajouté d'abord : s'il ne peut
    pas l'être, l'ancien reste, et la barre n'est jamais sans menu."""
    ecrire = "".join(f"n.writeConfig({json.dumps(cle)}, {json.dumps(valeur)}); " for cle, valeur in reglages)
    return (f"var fait = 0; var p = panels(); for (var i = 0; i < p.length; i++) {{ var w = p[i].widgets({json.dumps(ancien)}); "
            f"for (var j = 0; j < w.length; j++) {{ var place = w[j].index; var n = p[i].addWidget({json.dumps(nouveau)}); "
            f"if (!n || n.type !== {json.dumps(nouveau)}) {{ continue; }} "
            f'n.currentConfigGroup = ["General"]; {ecrire}'
            "n.index = place; w[j].remove(); fait++; } } print(\"echanges=\" + fait);")


SCRIPT_ETAT = ("var p = panels(); var v = 0; var m = 0; for (var i = 0; i < p.length; i++) { "
               f"v += p[i].widgets({json.dumps(COMPOSANT)}).length; m += p[i].widgets({json.dumps(MENU)}).length; }} "
               'print("vivante=" + v + " menu=" + m);')
# Les réglages du menu de démarrage d'origine (org.kde.plasma.desktop-layout.js) : logo BinixX, applications en grille
REGLAGES_MENU = (("icon", "binixx"), ("applicationsDisplay", 0))


def _script(texte, run):
    code, sortie = run(barre.SERVICE + ["evaluateScript", "s", texte], timeout=15)
    return sortie if code == 0 else None


def etat(run=launch.run):
    """True : la barre qui s'agrandit est en place ; False : le menu habituel ; None : le bureau ne répond pas."""
    trouve = re.search(r"vivante=(\d+) menu=(\d+)", _script(SCRIPT_ETAT, run) or "")
    return int(trouve.group(1)) > 0 if trouve else None


def activer(oui, run=launch.run):
    """Met la barre qui s'agrandit, ou remet le menu de démarrage habituel : (réussi, message)."""
    actuel = etat(run)
    if actuel is None:
        return False, "Le bureau ne répond pas. Essayez depuis une session ouverte."
    if actuel == oui:
        return True, "La barre qui s'agrandit est déjà en place." if oui else "Le menu Démarrer habituel est déjà en place."
    script = script_d_echange(MENU, COMPOSANT) if oui else script_d_echange(COMPOSANT, MENU, REGLAGES_MENU)
    trouve = re.search(r"echanges=(\d+)", _script(script, run) or "")
    if not trouve or trouve.group(1) == "0":
        return False, "Rien n'a changé : le menu Démarrer n'a pas été trouvé dans la barre."
    return True, "C'est fait : cliquez sur le logo BinixX." if oui else "Le menu Démarrer habituel est de retour."


# --- la ligne de commande ----------------------------------------------------------------------------------------

def de_hex(texte):
    return bytes.fromhex(texte).decode("utf-8")


def main(argv=None, sortie=print, run=launch.run):
    parser = argparse.ArgumentParser(prog="binixx-barre-vivante", description="La barre qui s'agrandit (à l'essai).")
    sous = parser.add_subparsers(dest="action", required=True)
    for nom, aide in (("oui", "l'essayer"), ("non", "remettre le menu Démarrer habituel"), ("etat", "dire laquelle est en place"),
                      ("accueil", "applications et fichiers récents, en JSON")):
        sous.add_parser(nom, help=aide)
    for nom, aide in (("chercher", "résultats en JSON"), ("fichiers", "fichiers en JSON"), ("ouvrir", "ouvrir un résultat")):
        sous.add_parser(nom, help=aide).add_argument("hex", type=de_hex, help="texte en hexadécimal (UTF-8)")
    for nom, aide in (("preparer", "dire ce qu'une demande va changer, en JSON"), ("faire", "faire ce qui est demandé")):
        sous.add_parser(nom, help=aide).add_argument("demande", choices=sorted(demandes.DEMANDES))
    sous.add_parser("annuler", help="remettre comme avant la dernière chose demandée")
    sous.add_parser("session", help="verrouiller, redémarrer ou éteindre").add_argument("geste", choices=sorted(SESSION))
    args = parser.parse_args(argv)
    if args.action in ("oui", "non"):
        reussi, message = activer(args.action == "oui", run)
        sortie(message)
        return 0 if reussi else 1
    if args.action == "etat":
        actuel = etat(run)
        sortie({True: "vivante", False: "habituelle", None: "inconnue"}[actuel])
        return 1 if actuel is None else 0
    if args.action == "accueil":
        sortie(json.dumps({"genre": "accueil", **accueil(run=run)}))
        return 0
    if args.action in ("chercher", "fichiers"):
        groupes = chercher(args.hex) if args.action == "chercher" else chercher_fichiers(args.hex, run)
        sortie(json.dumps({"genre": args.action, "texte": args.hex, "groupes": groupes}))
        return 0
    if args.action == "preparer":
        prete = demandes.preparer(args.demande, run)
        sortie(json.dumps({"genre": "carte", "demande": args.demande, "titre": demandes.DEMANDES[args.demande].titre,
                           **{cle: prete[cle] for cle in ("phrase", "detail", "bouton")}}))
        return 0
    if args.action in ("faire", "annuler"):
        fait = demandes.faire(args.demande, run) if args.action == "faire" else demandes.annuler(run)
        sortie(json.dumps({"genre": "fait", **fait}))
        return 0      # l'échec est dit dans la réponse
    if args.action == "ouvrir":
        try:
            return 0 if ouvrir(json.loads(args.hex)) else 1
        except ValueError:
            return 1
    return 0 if SESSION[args.geste]() else 1
