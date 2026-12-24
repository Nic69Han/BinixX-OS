#!/usr/bin/env python3
"""Images du fond d'écran vivant « Horizon » de BinixX OS : le marcheur avance sur l'horizon avec l'heure.

Le fond est un greffon de Plasma (org.binixx.horizon) qui empile des calques et n'en change que la place, la couleur et
l'opacité : aucun calcul d'image pendant l'utilisation du PC. Ce script dessine ces calques avec les mêmes outils que le
fond fixe « Le marcheur de l'aube » (fond_ecran.py : bruit fractal, étoiles, silhouette) ; aucune image tierce, même
résultat à chaque exécution.

    pip install numpy scipy pillow
    python3 branding/horizon.py [dossier]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import fond_ecran as F

DOSSIER = Path(__file__).resolve().parent.parent / "system_files/usr/share/plasma/wallpapers/org.binixx.horizon/contents/images"
# Le sol : la courbe descend du haut du calque (au milieu) jusqu'à cette part de sa hauteur (aux bords). Même valeur dans ciel.js.
COURBURE = 0.60
PIEDS = (0.66 / 1.10, 1.04 / 1.06)  # où le marcheur pose le pied dans son image, en part de sa largeur et de sa hauteur


def _image(couleur, opacite):
    """Image RGBA d'une couleur (h, w, 3) ou (3,) et d'une opacité (h, w), de 0 à 1."""
    h, w = opacite.shape
    rgba = np.empty((h, w, 4), np.float32)
    rgba[..., :3] = couleur
    rgba[..., 3] = opacite
    return Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def _trame(rng, forme):
    """Un bruit d'un demi-niveau : les dégradés très doux ne montrent pas de bandes."""
    return (rng.random(forme).astype(np.float32) - 0.5) / 255


def etoiles(largeur=2560):
    h = largeur * 9 // 16
    echelle = largeur / 1920
    rng = np.random.default_rng(F.GRAINE)
    toile = np.zeros((h, largeur, 3), np.float32)
    for _ in range(int(2600 * echelle * echelle)):
        teinte = F._vec(1.0, 0.86, 0.70) if rng.random() < 0.14 else F._vec(0.80, 0.88, 1.0)
        F.etoile(toile, rng.uniform(0, largeur), rng.uniform(0, h), min(rng.pareto(2.6) * 0.11 + 0.06, 0.6), teinte, False, echelle)
    for _ in range(9):
        F.etoile(toile, rng.uniform(0.03, 0.97) * largeur, rng.uniform(0.03, 0.55) * h, rng.uniform(0.35, 0.7), F._vec(0.85, 0.92, 1.0),
                 True, echelle)
    lum = toile.max(axis=2)
    lum[lum < 0.012] = 0
    return _image(toile / np.maximum(lum, 1e-3)[..., None], np.clip(lum * 1.15, 0, 1))


def voie_lactee(largeur=960):
    h = largeur * 9 // 16
    e = largeur / 1920
    rng = np.random.default_rng(F.GRAINE)
    yy, xx = np.mgrid[0:h, 0:largeur].astype(np.float32)
    diagonale = ((xx / largeur - 0.15) * 0.62 - (yy / h - 0.10)) * 2.3
    bande = np.exp(-(diagonale ** 2) / 0.050)
    brume = F.bruit_fractal(rng, h, largeur, [60 * e, 22 * e, 8 * e, 3 * e], [1.0, 0.7, 0.45, 0.2])
    teinte = F.melange(np.broadcast_to(F._vec(0.42, 0.46, 1.0), (h, largeur, 3)), np.broadcast_to(F._vec(0.72, 0.55, 1.0), (h, largeur, 3)), brume)
    chaud = np.clip((brume - 0.62) * 3.2, 0, 1) * bande
    teinte = F.melange(teinte, np.broadcast_to(F._vec(1.0, 0.78, 0.62), (h, largeur, 3)), chaud)
    opacite = np.clip(bande * (0.12 + 1.1 * brume ** 1.8), 0, 1) * 0.55
    return _image(teinte, opacite + _trame(rng, opacite.shape))


def halo(couleur, coeur, voile, taille=768):
    """Une lumière ronde qui s'éteint avant le bord de l'image ; `coeur` et `voile` : force près du centre et au loin."""
    rng = np.random.default_rng(F.GRAINE)
    y, x = np.mgrid[0:taille, 0:taille].astype(np.float32)
    r = np.hypot(x - taille / 2, y - taille / 2) / (taille / 2)
    fondu = np.clip(1 - r, 0, 1) ** 1.6
    opacite = (coeur * np.exp(-r / 0.07) + voile * np.exp(-r / 0.36)) * fondu
    return _image(F._vec(*couleur), opacite + _trame(rng, opacite.shape) * np.minimum(1, fondu * 40))


def lune(taille=256):
    rng = np.random.default_rng(F.GRAINE)
    y, x = np.mgrid[0:taille, 0:taille].astype(np.float32)
    dx, dy = (x - taille / 2) / (taille / 2 - 2), (y - taille / 2) / (taille / 2 - 2)
    r = np.hypot(dx, dy)
    mers = F.bruit_fractal(rng, taille, taille, [26, 11, 4], [1.0, 0.6, 0.25])
    clair = 0.97 - 0.20 * np.clip((mers - 0.45) * 2.4, 0, 1) - 0.10 * r ** 3
    return _image(clair[..., None] * F._vec(0.95, 0.97, 1.0), np.clip((1 - r) * (taille / 2) + 0.5, 0, 1))


def sol(haut, bas, filet, largeur=2560, hauteur=400):
    """La planète, vue de sa surface : une courbe douce, un grain de terre, un filet de lumière sur l'arête."""
    rng = np.random.default_rng(F.GRAINE)
    yy, xx = np.mgrid[0:hauteur, 0:largeur].astype(np.float32)
    dessus = COURBURE * hauteur * (2 * xx / largeur - 1) ** 2 + 2
    d = yy - dessus
    grain = F.bruit_fractal(rng, hauteur, largeur, [90, 30, 9], [1.0, 0.7, 0.3])
    descente = 1 - np.exp(-np.clip(d, 0, None) / 120)
    couleur = F.melange(np.broadcast_to(F._vec(*haut), (hauteur, largeur, 3)), np.broadcast_to(F._vec(*bas), (hauteur, largeur, 3)), descente)
    couleur = couleur * (0.82 + 0.36 * grain[..., None])
    lumiere = np.exp(-np.clip(d, 0, None) / 2.2) * 0.8 + np.exp(-np.clip(d, 0, None) / 16) * 0.22
    couleur = F.melange(couleur, np.broadcast_to(F._vec(*filet), couleur.shape), lumiere)
    return _image(couleur + _trame(rng, d.shape)[..., None], np.clip(d + 0.5, 0, 1))


def marcheur(hauteur=480):
    opacite, _, _ = F.marcheur(hauteur)
    return _image(F._vec(0.012, 0.016, 0.040), opacite)


def ecrire(dossier=DOSSIER):
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    calques = {
        "etoiles": etoiles(),
        "voie-lactee": voie_lactee(),
        "halo-jour": halo((1.0, 0.99, 0.93), 0.95, 0.55),
        "halo-bas": halo((1.0, 0.80, 0.64), 1.0, 0.95),
        "halo-nuit": halo((0.74, 0.82, 1.0), 0.45, 0.30),
        "lune": lune(),
        "sol-jour": sol((0.085, 0.215, 0.455), (0.020, 0.050, 0.140), (0.80, 0.90, 1.0)),
        "sol-nuit": sol((0.045, 0.055, 0.135), (0.012, 0.016, 0.050), (0.42, 0.55, 0.95)),
        "marcheur": marcheur(),
    }
    for nom, image in calques.items():
        image.save(dossier / f"{nom}.png", optimize=True)
    return sorted(calques)


if __name__ == "__main__":
    print("calques :", ", ".join(ecrire(sys.argv[1] if len(sys.argv) > 1 else DOSSIER)))
