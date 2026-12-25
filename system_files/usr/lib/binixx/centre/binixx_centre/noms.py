"""Noms clairs des applications fournies : « Fichiers » plutôt que Dolphin, « Lecteur PDF » plutôt qu'Okular. Aucune dépendance à Qt.

Une seule liste (noms.tsv), deux usages :
 - à la construction, renommer() change les lanceurs de l'image (menu Démarrer, barre des tâches) : `python3 -m binixx_centre.noms DOSSIER` ;
 - à l'usage, recherche.py l'applique aussi aux Flatpak, dont les lanceurs ne nous appartiennent pas (barre, Windows + S).
Le vrai nom devient un mot-clé : « dolphin » trouve toujours « Fichiers ». Voir docs/noms-clairs.md.
"""

import os
import sys

NOMS = "/usr/share/binixx/noms/noms.tsv"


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
