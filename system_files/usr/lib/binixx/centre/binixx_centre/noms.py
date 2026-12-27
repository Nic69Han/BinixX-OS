"""Noms clairs des applications fournies : « Fichiers » plutôt que Dolphin, « Lecteur PDF » plutôt qu'Okular. Aucune dépendance à Qt.

Une seule liste (noms.tsv), trois usages :
 - à la construction, renommer() change les lanceurs de l'image (menu Démarrer, barre des tâches) : `python3 -m binixx_centre.noms DOSSIER` ;
 - dans la session, accorder_session() pose une copie renommée des lanceurs Flatpak dans ~/.local/share/applications, que KDE lit avant
   ceux de Flathub (menu Démarrer) : `binixx-noms`, lancé avec les icônes à l'ouverture de session et à chaque installation ;
 - à l'usage, recherche.py l'applique aussi à l'affichage (barre, Windows + S), sans attendre la copie.
Le vrai nom devient un mot-clé : « dolphin » trouve toujours « Fichiers ». Voir docs/noms-clairs.md.
"""

import glob
import hashlib
import os
import sys

NOMS = "/usr/share/binixx/noms/noms.tsv"
IMAGE = "/usr/share/applications"
FLATPAK = ("~/.local/share/flatpak/exports/share/applications", "/var/lib/flatpak/exports/share/applications")
SESSION = "~/.local/share/applications"
MARQUE = "X-BinixX-Nom="


def lire(chemin=None):
    """{identifiant: (français, anglais, usage)} ; vide si la liste manque. BINIXX_NOMS désigne un autre fichier (tests)."""
    trouves = {}
    try:
        with open(chemin or os.environ.get("BINIXX_NOMS", NOMS), encoding="utf-8") as fichier:
            for ligne in fichier:
                champs = ligne.rstrip("\n").split("\t")
                if len(champs) == 4 and not ligne.startswith("#"):
                    trouves[champs[0]] = tuple(champs[1:])
    except OSError:
        pass
    return trouves


def renommer(texte, francais, anglais, usage):
    """Le contenu d'un lanceur avec son nom clair en français et en anglais ; les autres langues et les actions ne changent pas."""
    lignes = texte.splitlines()
    debut = lignes.index("[Desktop Entry]")
    fin = next((i for i in range(debut + 1, len(lignes)) if lignes[i].startswith("[")), len(lignes))
    champs = {}
    for ligne in lignes[debut + 1:fin]:
        if "=" in ligne and not ligne.startswith("#"):
            cle, valeur = ligne.split("=", 1)
            champs[cle.strip()] = valeur.strip()
    vrai = champs.get("Name", "")
    neufs = {"Name": anglais, "Name[en_GB]": anglais, "Name[fr]": francais, "GenericName[fr]": usage}
    if "Name[en_GB]" not in champs:
        del neufs["Name[en_GB]"]
    for cle in ("Keywords", "Keywords[fr]"):
        mots = [m for m in champs.get(cle, champs.get("Keywords", "")).split(";") if m]
        for mot in (vrai, champs.get("Name[fr]", "")):
            if mot and mot not in mots and mot not in (francais, anglais):
                mots.append(mot)
        if mots:
            neufs[cle] = ";".join(mots) + ";"
    corps = [x for x in lignes[debut + 1:fin] if x.split("=", 1)[0].strip() not in neufs]
    while corps and not corps[-1].strip():
        corps.pop()
    bloc = [f"{cle}={valeur}" for cle, valeur in neufs.items()]
    suite = lignes[fin:]
    return "\n".join(lignes[:debut + 1] + corps + bloc + ([""] + suite if suite else [])) + "\n"


def appliquer(lanceur, noms, lang="fr"):
    """Le lanceur lu par recherche.lire_lanceur, avec son nom clair (il est peut-être déjà renommé dans l'image)."""
    if lanceur["id"] not in noms or lang not in ("fr", "en"):
        return lanceur
    francais, anglais, usage = noms[lanceur["id"]]
    nom = francais if lang == "fr" else anglais
    mots = lanceur["mots"] + ([lanceur["nom"]] if lanceur["nom"] != nom and lanceur["nom"] not in lanceur["mots"] else [])
    return {**lanceur, "nom": nom, "generique": usage if lang == "fr" else lanceur["generique"], "mots": mots}


def _empreinte(texte):
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:16]


def _marquer(texte):
    """Signe la copie : on reconnaît la nôtre, et on voit si l'utilisateur l'a modifiée depuis (éditeur de menus)."""
    return texte.replace("[Desktop Entry]\n", f"[Desktop Entry]\n{MARQUE}{_empreinte(texte)}\n", 1)


def _a_nous(chemin):
    """Vrai si ce lanceur est notre copie, intacte. Tout autre fichier appartient à l'utilisateur."""
    if os.path.islink(chemin):
        return False
    try:
        with open(chemin, encoding="utf-8") as fichier:
            texte = fichier.read()
    except (OSError, UnicodeDecodeError):
        return False
    marques = [x for x in texte.splitlines() if x.startswith(MARQUE)]
    return len(marques) == 1 and marques[0] == MARQUE + _empreinte(texte.replace(marques[0] + "\n", "", 1))


def accorder_session(cible=SESSION, sources=FLATPAK, image=IMAGE):
    """Une copie renommée par Flatpak de la liste, à jour ; retire celles des applications désinstallées. (écrites, retirées)."""
    cible = os.path.expanduser(cible)
    ecrites, retirees, voulues = [], [], set()
    for ident, (francais, anglais, usage) in lire().items():
        fichier = ident + ".desktop"
        source = next((x for x in (os.path.join(os.path.expanduser(d), fichier) for d in sources) if os.path.isfile(x)), None)
        if source is None or os.path.exists(os.path.join(image, fichier)):
            continue
        voulues.add(fichier)
        copie = os.path.join(cible, fichier)
        if os.path.lexists(copie) and not _a_nous(copie):
            continue
        try:
            with open(source, encoding="utf-8") as flux:
                texte = _marquer(renommer(flux.read(), francais, anglais, usage))
        except (OSError, ValueError):  # illisible ou sans [Desktop Entry] : l'application garde son nom d'origine
            continue
        if os.path.exists(copie):
            with open(copie, encoding="utf-8") as flux:
                if flux.read() == texte:
                    continue
        os.makedirs(cible, exist_ok=True)
        provisoire = f"{copie}.{os.getpid()}"
        with open(provisoire, "w", encoding="utf-8") as flux:
            flux.write(texte)
        os.replace(provisoire, copie)
        ecrites.append(ident)
    for copie in glob.glob(os.path.join(cible, "*.desktop")):
        if os.path.basename(copie) not in voulues and _a_nous(copie):
            os.remove(copie)
            retirees.append(os.path.basename(copie)[:-len(".desktop")])
    return ecrites, retirees


def main_session(sortie=print):
    ecrites, retirees = accorder_session()
    sortie(f"Noms clairs : {len(ecrites)} lanceurs renommés, {len(retirees)} retirés")
    return 0


def main(dossier, sortie=print):
    """Renomme les lanceurs présents dans `dossier` ; ceux des Flatpak n'y sont pas."""
    for ident, (francais, anglais, usage) in lire().items():
        chemin = os.path.join(dossier, ident + ".desktop")
        if not os.path.isfile(chemin):
            continue
        with open(chemin, encoding="utf-8") as fichier:
            texte = fichier.read()
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(renommer(texte, francais, anglais, usage))
        sortie(f"{ident} : {francais}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
