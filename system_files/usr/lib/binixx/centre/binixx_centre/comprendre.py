"""Comprendre une demande tapée dans la barre : « ça rame » → l'action « lent ». Tout se passe sur le PC, sans Internet ni carte graphique.

Un petit modèle de langue (multilingual-e5-small, licence MIT, allégé par build_files/modele_barre.py) transforme une phrase en 384 nombres
qui représentent son sens. Un classement appris sur les phrases d'exemple (demandes.tsv), à la construction de l'image, dit à quelle action
elle ressemble. Rien ici n'écrit de texte ni n'agit : la seule réponse possible est une action de la liste, que la barre propose ensuite.
Voir docs/barre-ia.md.

numpy n'est chargé qu'à la première demande. Sans le modèle ou sans numpy, la barre cherche comme avant.
"""

import json
import math
import os
import unicodedata

DOSSIER = "/usr/share/binixx/comprendre"
AUCUNE = "aucune"
# Réglés par validation croisée sur les exemples, jamais sur les phrases de tests/image/comprendre
SEUIL = 0.15          # en dessous, la phrase ne ressemble à aucune action
PART = 0.4            # une deuxième action est proposée si elle atteint cette part de la première
FREIN, PASSAGES, ECHELLE = 0.01, 300, 4.0
VOISIN = 3.0          # poids de l'exemple le plus proche : sans lui, « le son est trop fort » ferait d'abord monter le son
LONGUEUR = 64         # morceaux de mots lus au plus
COUCHES, TETES, LARGEUR = 12, 12, 384


def dossier():
    return os.environ.get("BINIXX_COMPRENDRE", DOSSIER)


def lire_exemples(chemin=None):
    """[(action, phrase)] de demandes.tsv."""
    with open(chemin or os.path.join(dossier(), "demandes.tsv"), encoding="utf-8") as fichier:
        lignes = [ligne.rstrip("\n").split("\t") for ligne in fichier if ligne.strip() and not ligne.startswith("#")]
    return [(action, phrase) for action, phrase in lignes]


class Decoupage:
    """Coupe une phrase en morceaux de mots connus du modèle (méthode « unigram » : la suite de morceaux la plus probable)."""

    def __init__(self, vocabulaire):
        self.rangs = {mot: (rang, note) for rang, (mot, note) in enumerate(vocabulaire)}
        self.plus_long = max(map(len, self.rangs))
        self.inconnu = min(note for _, note in vocabulaire) - 10

    def __call__(self, phrase):
        texte = "▁" + "▁".join(unicodedata.normalize("NFKC", phrase).split())
        n = len(texte)
        chemins = [(0.0, 0, 0)] + [(-math.inf, 0, 0)] * n        # (note, début du dernier morceau, son rang)
        for debut in range(n):
            for fin in range(debut + 1, min(n, debut + self.plus_long) + 1):
                rang, note = self.rangs.get(texte[debut:fin], (3, self.inconnu if fin == debut + 1 else None))
                if note is not None and chemins[debut][0] + note > chemins[fin][0]:
                    chemins[fin] = (chemins[debut][0] + note, debut, rang)
        morceaux = []
        while n:
            morceaux.append(chemins[n][2])
            n = chemins[n][1]
        return [0] + morceaux[::-1][:LONGUEUR - 2] + [2]


class Modele:
    """Le calcul du modèle, en numpy. Les poids sont des entiers sur 8 bits, avec une échelle par ligne."""

    def __init__(self, ou=None):
        import numpy
        self.np = numpy
        ou = ou or dossier()
        with open(os.path.join(ou, "mots.json"), encoding="utf-8") as fichier:
            self.decouper = Decoupage(json.load(fichier))
        self.poids = {}
        with numpy.load(os.path.join(ou, "modele.npz")) as archive:
            for nom in archive.files:
                if nom.endswith("_echelle") and nom != "mots_echelle":
                    continue
                valeur = archive[nom]
                if nom + "_echelle" in archive.files and nom != "mots":     # les mots restent en entiers : on n'en lit que quelques-uns
                    valeur = (valeur.astype(numpy.float32) * archive[nom + "_echelle"][:, None]).T
                self.poids[nom] = valeur

    def _normer(self, h, nom):
        np = self.np
        ecart = h - h.mean(-1, keepdims=True)
        return ecart / np.sqrt((ecart ** 2).mean(-1, keepdims=True) + 1e-12) * self.poids[nom] + self.poids[nom + "_b"]

    def _gelu(self, x):
        """x·Φ(x), avec la fonction d'erreur approchée à 1,5·10⁻⁷ près (Abramowitz et Stegun, 7.1.26)."""
        np = self.np
        a = np.abs(x) / math.sqrt(2)
        t = 1 / (1 + 0.3275911 * a)
        erf = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-a * a)
        return x * 0.5 * (1 + np.sign(x) * erf)

    def sens(self, phrase):
        """Le sens de `phrase` : 384 nombres, de longueur 1."""
        np, poids = self.np, self.poids
        rangs = self.decouper("query: " + phrase)
        n = len(rangs)

        def dense(h, nom):
            return h @ poids[nom] + poids[nom + "_b"]

        h = poids["mots"][rangs].astype(np.float32) * poids["mots_echelle"][rangs][:, None] + poids["places"][:n] + poids["genre"]
        h = self._normer(h, "norme")
        for c in range(COUCHES):
            q, k, v = (dense(h, f"{x}{c}").reshape(n, TETES, -1).transpose(1, 0, 2) for x in ("q", "k", "v"))
            attention = q @ k.transpose(0, 2, 1) / math.sqrt(LARGEUR // TETES)
            attention = np.exp(attention - attention.max(-1, keepdims=True))
            attention /= attention.sum(-1, keepdims=True)
            h = self._normer(h + dense((attention @ v).transpose(1, 0, 2).reshape(n, LARGEUR), f"o{c}"), f"na{c}")
            h = self._normer(h + dense(self._gelu(dense(h, f"i{c}")), f"s{c}"), f"ns{c}")
        sens = h.mean(0)
        return sens / np.linalg.norm(sens)


def choisir(par_action):
    """Les actions à proposer (deux au plus), la meilleure d'abord ; aucune si la phrase est hors sujet."""
    classees = sorted(((n, a) for a, n in par_action.items() if a != AUCUNE), reverse=True)
    if not classees or classees[0][0] < SEUIL or classees[0][0] <= par_action.get(AUCUNE, 0.0):
        return []
    return [action for note, action in classees[:2] if note >= max(SEUIL, PART * classees[0][0])]


def disponible():
    return all(os.path.isfile(os.path.join(dossier(), nom)) for nom in ("modele.npz", "mots.json", "classement.npz"))


def _sans_accents(phrase):
    return "".join(c for c in unicodedata.normalize("NFD", phrase) if not unicodedata.combining(c)).lower()


def _parts(np, scores):
    parts = np.exp(scores - scores.max(-1, keepdims=True))
    return parts / parts.sum(-1, keepdims=True)


def apprendre(np, sens, rangs, nombre):
    """Le classement appris (régression logistique) : {poids, biais, centre, echelle}. Sans hasard : mêmes exemples, même résultat."""
    centre = sens.mean(0)
    echelle = ECHELLE / np.sqrt(((sens - centre) ** 2).sum(1).mean())
    x = (sens - centre) * echelle
    voulu = np.eye(nombre)[rangs]
    importance = (1 / voulu.sum(0))[rangs]          # une action pèse autant qu'une autre, quel que soit son nombre d'exemples
    importance = importance / importance.sum()
    poids, biais = np.zeros((nombre, x.shape[1])), np.zeros(nombre)
    elan_p, elan_b = np.zeros_like(poids), np.zeros_like(biais)
    for _ in range(PASSAGES):
        faute = (_parts(np, x @ poids.T + biais) - voulu) * importance[:, None]
        elan_p = 0.9 * elan_p - (faute.T @ x + FREIN * poids)
        elan_b = 0.9 * elan_b - faute.sum(0)
        poids, biais = poids + elan_p, biais + elan_b
    return {"poids": poids.astype(np.float32), "biais": biais.astype(np.float32), "centre": centre.astype(np.float32),
            "echelle": np.float32(echelle), "exemples": _directions(np, sens - centre).astype(np.float32), "rangs": np.asarray(rangs)}


def _directions(np, x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def classer(np, classement, sens):
    """La part de chaque action, de 0 à 1 : ce que le classement a appris, et la ressemblance avec l'exemple le plus proche."""
    ecart = sens - classement["centre"]
    scores = classement["poids"] @ (ecart * classement["echelle"]) + classement["biais"]
    voisins = np.full(len(scores), -1.0)
    np.maximum.at(voisins, classement["rangs"], classement["exemples"] @ _directions(np, ecart))
    return _parts(np, scores + VOISIN * voisins)


def preparer_classement(ou):
    """À la construction de l'image : apprend le classement à partir des exemples, avec et sans accents (on tape souvent sans)."""
    import numpy
    modele, lignes = Modele(ou), lire_exemples(os.path.join(ou, "demandes.tsv"))
    actions = sorted({action for action, _ in lignes})
    sens = numpy.stack([modele.sens(phrase) for _, phrase in lignes] + [modele.sens(_sans_accents(phrase)) for _, phrase in lignes])
    rangs = numpy.array([actions.index(action) for action, _ in lignes] * 2)
    numpy.savez(os.path.join(ou, "classement.npz"), actions=numpy.array(actions), **apprendre(numpy, sens, rangs, len(actions)))


class Comprehension:
    """Le modèle et son classement, prêts à répondre."""

    def __init__(self, ou=None):
        import numpy
        ou = ou or dossier()
        self.np, self.modele = numpy, Modele(ou)
        with numpy.load(os.path.join(ou, "classement.npz")) as archive:
            self.classement = {nom: archive[nom] for nom in archive.files}

    def notes(self, phrase):
        """{action: part de 0 à 1}"""
        c = self.classement
        return dict(zip(c["actions"].tolist(), classer(self.np, c, self.modele.sens(phrase)).tolist()))

    def actions_pour(self, phrase):
        return choisir(self.notes(phrase))


def actions_pour(phrase):
    """Les actions qui répondent à `phrase` ; [] si elle est hors sujet, ou si le modèle manque : la recherche marche toujours."""
    if not phrase.strip() or not disponible():
        return []
    try:
        return Comprehension().actions_pour(phrase)
    except (ImportError, OSError, ValueError, KeyError):
        return []
