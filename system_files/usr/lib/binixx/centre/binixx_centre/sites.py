"""Un site en application : n'importe quel site (banque, impôts, logiciel de gestion) dans le menu, avec sa fenêtre et son icône.

On écrit un lanceur dans le dossier de l'utilisateur ; il ouvre le site par binixx-webapp, comme Teams ou Outlook. L'icône est dessinée
ici, avec l'initiale du nom : rien n'est demandé au site ni à un autre service. Aucune dépendance à Qt : testé seul
(tests/image/centre/test_sites.py). Voir docs/sites-en-applications.md.
"""

import html
import os
import re
import urllib.parse
import zlib

from . import catalogue, theme

LANCEURS = "~/.local/share/applications"
ICONES = "~/.local/share/binixx/sites"
PREFIXE = "binixx-site-"
MARQUE = "X-BinixX-Site"
OUTIL = "/usr/libexec/binixx/binixx-webapp"
COULEURS = ("bleu-fonce", "violet", "rose", "orange", "vert", "sarcelle", "cyan", "indigo")


def adresse(texte):
    """« impots.gouv.fr » -> « https://impots.gouv.fr/ » ; ValueError, avec une phrase pour l'utilisateur, si ce n'est pas un site."""
    texte = texte.strip()
    if not texte:
        raise ValueError("Tapez l'adresse du site, par exemple impots.gouv.fr.")
    if re.search(r"[\s\x00-\x1f\x7f]", texte) or len(texte) > 2000:
        raise ValueError("Cette adresse contient des espaces : copiez-la depuis la barre du navigateur.")
    if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*://", texte):
        if re.match(r"[A-Za-z][A-Za-z0-9+-]*:(?!\d)", texte):       # javascript:, mailto:… mais pas « serveur:8080 »
            raise ValueError("Seules les adresses de sites web sont acceptées.")
        texte = "https://" + texte
    try:
        morceaux = urllib.parse.urlsplit(texte)
        hote, port = morceaux.hostname or "", morceaux.port
        hote = hote.encode("idna").decode("ascii")
    except (ValueError, UnicodeError):
        raise ValueError("Cette adresse n'est pas valide.") from None
    if morceaux.scheme.lower() not in ("http", "https"):
        raise ValueError("Seules les adresses de sites web sont acceptées.")
    if morceaux.username is not None or morceaux.password is not None:
        raise ValueError("Retirez le nom et le mot de passe de l'adresse : le site vous les demandera.")
    if not re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?", hote) or ".." in hote:
        raise ValueError("Cette adresse n'est pas valide.")
    # Tout ce qui a un sens dans la ligne Exec d'un lanceur ou pour un shell est codé ; « % » déjà codé est gardé
    def coder(partie):
        return urllib.parse.quote(partie, safe="/%:@!*,;=+&?~-._()[]")
    return urllib.parse.urlunsplit((morceaux.scheme.lower(), hote + (f":{port}" if port else ""), coder(morceaux.path) or "/",
                                    coder(morceaux.query), coder(morceaux.fragment)))


def nom_propose(url):
    """« https://www.impots.gouv.fr/ » -> « Impots » : un nom de départ, que l'on peut changer."""
    hote = urllib.parse.urlsplit(url).hostname or ""
    return re.sub(r"^(www|app|mon|my|portail)\.", "", hote).split(".")[0].capitalize()


def _cle(nom):
    """Pour comparer deux noms : sans accents ni ponctuation ; un nom en alphabet non latin est comparé tel quel."""
    return catalogue.normaliser(nom) or nom.casefold()


def nom_propre(texte):
    nom = " ".join("".join(c if c.isprintable() else " " for c in texte).split())[:40].strip()
    if not nom:
        raise ValueError("Donnez un nom à l'application.")
    return nom


def classe_de_fenetre(url):
    """Le nom que Chromium donne à la fenêtre : c'est ce qui la range sous sa propre icône dans la barre."""
    morceaux = urllib.parse.urlsplit(url)
    return f"chrome-{morceaux.hostname}_{morceaux.path.replace('/', '_')}-Default"


def icone(nom):
    """Une plaque de couleur avec l'initiale, dans le style des icônes de BinixX OS ; la couleur dépend du nom."""
    fonce, clair = theme.ACCENTS[COULEURS[zlib.crc32(nom.encode()) % len(COULEURS)]]
    lettre = html.escape(next((c for c in nom if c.isalnum()), "•").upper())
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128"><defs><linearGradient id="f" x1="0" y1="0" '
            f'x2="1" y2="1"><stop stop-color="{fonce}"/><stop offset="1" stop-color="{clair}"/></linearGradient></defs>'
            '<rect x="8" y="8" width="112" height="112" rx="30" fill="url(#f)"/><text x="64" y="86" text-anchor="middle" fill="#fff" '
            f'font-family="Inter, sans-serif" font-weight="700" font-size="62">{lettre}</text></svg>\n')


def lanceur(nom, url, chemin_icone):
    valeur = nom.replace("\\", "\\\\")
    return ("[Desktop Entry]\nType=Application\n"
            f"Name={valeur}\nComment={urllib.parse.urlsplit(url).hostname}\n"
            f'Exec={OUTIL} "{url.replace("%", "%%")}"\nIcon={chemin_icone}\n'
            "Terminal=false\nCategories=Network;\nStartupNotify=true\n"
            f"StartupWMClass={classe_de_fenetre(url)}\n{MARQUE}={url}\n")


def _dossiers(maison=None):
    maison = maison or os.path.expanduser("~")
    return tuple(d.replace("~", maison, 1) for d in (LANCEURS, ICONES))


def liste(maison=None):
    """Les sites déjà ajoutés : [{nom, url, chemin, icone}], par nom."""
    dossier, _ = _dossiers(maison)
    trouves = []
    try:
        fichiers = [f for f in os.listdir(dossier) if f.startswith(PREFIXE) and f.endswith(".desktop")]
    except OSError:
        return []
    for fichier in fichiers:
        chemin = os.path.join(dossier, fichier)
        try:
            with open(chemin, encoding="utf-8") as contenu:
                champs = dict(x.rstrip("\n").split("=", 1) for x in contenu if "=" in x)
        except (OSError, UnicodeDecodeError):
            continue
        if champs.get(MARQUE) and champs.get("Name"):
            trouves.append({"nom": champs["Name"].replace("\\\\", "\\"), "url": champs[MARQUE], "chemin": chemin, "icone": champs.get("Icon", "")})
    return sorted(trouves, key=lambda x: _cle(x["nom"]))


def _ecrire(chemin, texte):
    provisoire = chemin + ".partiel"
    with open(provisoire, "w", encoding="utf-8") as fichier:
        fichier.write(texte)
    os.replace(provisoire, chemin)


def ajouter(texte, nom="", maison=None):
    """Crée l'application et la renvoie ; ValueError, avec une phrase à montrer, si l'adresse ou le nom ne va pas."""
    url = adresse(texte)
    nom = nom_propre(nom or nom_propose(url))
    presents = liste(maison)
    if any(_cle(s["nom"]) == _cle(nom) for s in presents):
        raise ValueError(f"« {nom} » existe déjà : choisissez un autre nom.")
    base = re.sub(r"[^a-z0-9]+", "-", catalogue.normaliser(nom)).strip("-")[:40] or "site"
    dossier, icones = _dossiers(maison)
    os.makedirs(dossier, exist_ok=True)
    os.makedirs(icones, exist_ok=True)
    ident, numero = base, 2
    while os.path.exists(os.path.join(dossier, f"{PREFIXE}{ident}.desktop")):
        ident, numero = f"{base}-{numero}", numero + 1
    chemin_icone = os.path.join(icones, ident + ".svg")
    chemin = os.path.join(dossier, f"{PREFIXE}{ident}.desktop")
    _ecrire(chemin_icone, icone(nom))
    _ecrire(chemin, lanceur(nom, url, chemin_icone))
    return {"nom": nom, "url": url, "chemin": chemin, "icone": chemin_icone}


def retirer(chemin, maison=None):
    """Retire une application ajoutée ici (et seulement celles-là). Le compte sur le site n'est pas touché."""
    if chemin not in [s["chemin"] for s in liste(maison)]:
        return False
    _, icones = _dossiers(maison)
    os.remove(chemin)
    try:
        os.remove(os.path.join(icones, os.path.basename(chemin)[len(PREFIXE):-len(".desktop")] + ".svg"))
    except OSError:
        pass
    return True
