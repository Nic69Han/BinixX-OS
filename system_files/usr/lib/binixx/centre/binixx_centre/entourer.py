"""« Entourer » (Windows + Maj + T) : ce qui ne dépend pas de la fenêtre. Voir docs/entourer.md.

L'écran est photographié par Spectacle, la zone entourée est lue par Tesseract, sur le PC : rien n'est envoyé. La photo de l'écran vit dans
un dossier temporaire en mémoire, lisible du seul utilisateur, effacé à la fermeture. Aucune dépendance à Qt (tests/image/centre)."""

import datetime
import os
import re
import subprocess
from urllib.parse import urlsplit

LANGUES = "fra+eng"
CONFIANCE = 35          # note de Tesseract (0 à 100) sous laquelle un « mot » est du bruit : icône, bord de fenêtre
MAX_RECHERCHE = 200
IMAGES = "Captures d'écran"
# Sans « http » ni « www », seules les fins qui ne sont pas un mot : « fin.De la page », espace mal lu, n'est pas un site allemand.
SITE = re.compile(r"(?<![\w@.-])(?:https?://[^\s<>«»\"]+"
                  r"|(?:www\.(?:[a-z0-9-]+\.)+[a-z]{2,}|(?:[a-z0-9-]+\.)+(?:fr|com|org|net|eu|be|ch|ca|lu|io|info|uk|nl|pt|pl|dk|cz|app|dev))"
                  r"(?![\w-])(?:/[^\s<>«»\"]*)?)", re.IGNORECASE)
ADRESSE = re.compile(r"(?<![\w.+/-])[\w.+-]+@(?:[a-z0-9-]+\.)+[a-z]{2,}(?![\w-])", re.IGNORECASE)


def commande_photo(fichier):
    """Tous les écrans d'un coup : la fenêtre ne montre ensuite que le sien."""
    return ["spectacle", "--background", "--nonotify", "--fullscreen", "--output", fichier]


def commande_lecture(fichier):
    return ["tesseract", fichier, "stdout", "-l", LANGUES, "--psm", "6", "tsv"]


def texte_lu(tsv):
    """Le texte d'une réponse « tsv » de Tesseract, ligne par ligne, sans les mots dont il n'est pas sûr."""
    lignes, precedente, bloc = [], None, None
    for rangee in tsv.splitlines()[1:]:
        cases = rangee.split("\t")
        if len(cases) < 12 or cases[0] != "5":
            continue
        try:
            sur = float(cases[10]) >= CONFIANCE
        except ValueError:
            continue
        mot = cases[11].strip()
        if not mot or not sur:
            continue
        ici = tuple(cases[1:5])
        if ici != precedente:
            if bloc is not None and ici[:3] != bloc:
                lignes.append([])
            lignes.append([])
            precedente, bloc = ici, ici[:3]
        lignes[-1].append(mot)
    texte = "\n".join(" ".join(ligne) for ligne in lignes).strip()
    return texte if re.search(r"\w\w|\d", texte) else ""


def trouvailles(texte):
    """[("site" | "adresse", valeur, ce qu'on montre)] dans l'ordre de lecture, trois au plus. Pour un site on montre son vrai nom de
    domaine, jamais le texte autour : on sait où l'on va avant de cliquer."""
    trouvees = []
    for m in ADRESSE.finditer(texte):
        trouvees.append((m.start(), "adresse", m.group(), m.group()))
    for m in SITE.finditer(ADRESSE.sub(lambda a: " " * len(a.group()), texte)):
        lien = m.group().rstrip(".,;:!?)]'’")
        lien = lien if re.match(r"https?://", lien, re.IGNORECASE) else "https://" + lien
        try:
            hote = urlsplit(lien).hostname
        except ValueError:
            continue
        if hote and "." in hote and "@" not in urlsplit(lien).netloc:
            trouvees.append((m.start(), "site", lien, hote.removeprefix("www.")))
    vues, sortie = set(), []
    for _, genre, valeur, montre in sorted(trouvees):
        if (genre, montre) not in vues:
            vues.add((genre, montre))
            sortie.append((genre, valeur, montre))
    return sortie[:3]


def commande_recherche(texte):
    """Firefox cherche avec le moteur que l'utilisateur y a choisi ; [] s'il n'y a rien à chercher."""
    question = " ".join(texte.split())[:MAX_RECHERCHE].lstrip("-").strip()
    return ["firefox", "--search", question] if question else []


def nouveau_fichier(maintenant=None, dossier=None):
    """Où enregistrer l'image entourée, dans Images/Captures d'écran, sans jamais écraser un fichier."""
    if dossier is None:
        try:
            images = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True, timeout=5, check=False).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            images = ""
        dossier = os.path.join(images or os.path.expanduser("~/Images"), IMAGES)
    os.makedirs(dossier, exist_ok=True)
    base = f"Entouré le {(maintenant or datetime.datetime.now()):%Y-%m-%d à %H.%M.%S}"
    chemin, n = os.path.join(dossier, base + ".png"), 2
    while os.path.exists(chemin):
        chemin, n = os.path.join(dossier, f"{base} ({n}).png"), n + 1
    return chemin


def copier(donnees, genre=None):
    """Met du texte (str) ou une image PNG (octets) dans le presse-papiers ; True si c'est fait. wl-copy reste en arrière-plan pour servir
    la copie : elle survit à la fermeture de la fenêtre."""
    argv = ["wl-copy"] + (["--type", genre] if genre else [])
    try:
        # pas de capture de la sortie : le processus resté en arrière-plan la garderait ouverte
        return subprocess.run(argv, input=donnees if isinstance(donnees, bytes) else donnees.encode("utf-8"), stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=5, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
