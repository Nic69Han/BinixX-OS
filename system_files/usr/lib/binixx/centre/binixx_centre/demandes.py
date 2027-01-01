"""Ce que la barre sait faire quand on le lui demande avec ses mots (docs/barre-ia.md). Aucune dépendance à Qt.

Une demande suit toujours le même chemin :
  1. comprendre.py désigne une action de DEMANDES, et rien d'autre ;
  2. preparer() regarde l'état du PC et dit, en une phrase, ce qui va changer : rien n'est encore fait ;
  3. faire() l'exécute, après un clic, et garde de quoi l'annuler ;
  4. annuler() remet comme avant.
Les gestes possibles sont ceux de GESTES. Aucun texte tapé n'entre dans une commande : seul le nom de l'action voyage.
"""

import datetime
import glob
import json
import os
import re
import shutil
import time
from dataclasses import dataclass

from . import ambiances, barre, launch, recherche, reparations, taille_texte

JOURNAL = "~/.local/state/binixx/demandes.json"
MAX_JOURNAL = 30
SORTIE = "@DEFAULT_AUDIO_SINK@"
ECRAN = ["busctl", "--user", "call", "org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement/Actions/BrightnessControl",
         "org.kde.Solid.PowerManagement.Actions.BrightnessControl"]
SILENCE = ["kwriteconfig6", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until", "--notify"]
FIN_DU_SILENCE = ["kreadconfig6", "--file", "plasmanotifyrc", "--group", "DoNotDisturb", "--key", "Until"]
HEURES_DE_SILENCE = 2
ANGLAIS = {"LC_ALL": "C"}       # les outils qu'on lit répondent toujours dans la même langue


@dataclass(frozen=True)
class Demande:
    titre: str
    precision: str             # vide, sauf ce qu'il faut savoir avant d'accepter : le titre et l'icône suffisent
    icone: str
    direct: bool = False        # rien à confirmer : cela ne change aucun réglage, ou le bureau pose lui-même la question


DEMANDES = {
    "son_couper": Demande("Couper le son", "", "volume"),
    "son_monter": Demande("Monter le son", "", "volume"),
    "son_baisser": Demande("Baisser le son", "", "volume"),
    "son_panne": Demande("Retrouver le son", "", "volume"),
    "luminosite_monter": Demande("Éclairer l'écran", "", "sun"),
    "luminosite_baisser": Demande("Adoucir l'écran", "", "sun"),
    "sombre": Demande("Passer en couleurs sombres", "", "moon"),
    "clair": Demande("Passer en couleurs claires", "", "sun"),
    "texte_grand": Demande("Agrandir le texte", "", "type"),
    "texte_normal": Demande("Remettre le texte à sa taille", "", "type"),
    "barre_bas": Demande("Mettre la barre en bas", "", "taskbar"),
    "barre_haut": Demande("Mettre la barre en haut", "", "taskbar"),
    "silence": Demande("Couper les notifications 2 heures", "", "bell"),
    "silence_fin": Demande("Remettre les notifications", "", "bell"),
    "bluetooth_oui": Demande("Allumer le Bluetooth", "", "bluetooth"),
    "bluetooth_non": Demande("Éteindre le Bluetooth", "Les appareils se déconnectent", "bluetooth"),
    "internet_panne": Demande("Retrouver Internet", "", "wifi"),
    "imprimante_panne": Demande("Débloquer l'imprimante", "", "printer"),
    "micro_panne": Demande("Retrouver le micro", "", "volume"),
    "heure_panne": Demande("Remettre le PC à l'heure", "", "clock"),
    "disque_plein": Demande("Libérer de la place", "", "hard-drive"),
    "appli_bloquee": Demande("Fermer une application bloquée", "", "x"),
    "lent": Demande("Voir ce qui ralentit le PC", "", "zap"),
    "capture": Demande("Photographier l'écran", "", "image", True),
    "entourer": Demande("Entourer à l'écran", "", "type", True),
    "mises_a_jour": Demande("Mettre le PC à jour", "", "refresh", True),
    "verrouiller": Demande("Verrouiller", "", "lock", True),
    "redemarrer": Demande("Redémarrer", "", "refresh", True),
    "eteindre": Demande("Éteindre", "", "power", True),
}


def _reponse(phrase, bouton="", geste=None, detail=""):
    """Ce que la barre montre avant d'agir. Sans geste, il n'y a rien à faire : la phrase suffit."""
    return {"phrase": phrase, "detail": detail, "bouton": bouton, "geste": geste}


# --- lire l'état du PC -------------------------------------------------------------------------------------------

def lire_son(run):
    """(volume de 0 à 100, coupé ?) de la sortie en cours ; None si aucune ne répond."""
    code, sortie = run(["wpctl", "get-volume", SORTIE], timeout=5, env=ANGLAIS)
    trouve = re.search(r"Volume:\s*([\d.]+)", sortie or "")
    return (round(float(trouve.group(1)) * 100), "MUTED" in sortie) if code == 0 and trouve else None


def lire_silence(run):
    """La fin du silence en cours, telle que Plasma l'écrit (« 2026,12,28,9,0,0 ») ; None s'il n'y en a pas."""
    code, sortie = run(FIN_DU_SILENCE, timeout=5)
    lu = (sortie or "").strip()
    try:
        return lu if code == 0 and datetime.datetime(*[int(float(n)) for n in lu.split(",")][:6]) > datetime.datetime.now() else None
    except (TypeError, ValueError):
        return None


def lire_lumiere(run):
    """(luminosité, maximum) de l'écran, en unités de l'écran ; None s'il ne se règle pas d'ici."""
    valeurs = []
    for question in ("brightness", "brightnessMax"):
        code, sortie = run(ECRAN + [question], timeout=5)
        trouve = re.fullmatch(r"i (\d+)", (sortie or "").strip())
        if code != 0 or not trouve:
            return None
        valeurs.append(int(trouve.group(1)))
    return tuple(valeurs) if valeurs[1] > 0 else None


def lire_bluetooth(run):
    """True : allumé ; False : éteint ; None : ce PC n'en a pas."""
    code, sortie = run(["bluetoothctl", "show"], timeout=5, env=ANGLAIS)
    trouve = re.search(r"Powered:\s*(yes|no)", sortie or "")
    return trouve.group(1) == "yes" if code == 0 and trouve else None


def plus_lourde(base=None, lanceurs=None):
    """(nom, gigaoctets) de l'application qui occupe le plus de mémoire ; None si on ne sait pas. Plasma range chaque application dans
    son groupe (app-…) : une application à plusieurs processus compte une fois, en entier."""
    uid = os.getuid()
    base = base or f"/sys/fs/cgroup/user.slice/user-{uid}.slice/user@{uid}.service/app.slice"
    pesees = {}
    for groupe in glob.glob(os.path.join(base, "app-*")):
        nom = re.sub(r"^app-(flatpak-)?", "", os.path.basename(groupe))
        nom = re.sub(r"(-\d+)?\.scope$|(@[^@]*)?\.service$", "", nom).replace("\\x2d", "-")
        try:
            with open(os.path.join(groupe, "memory.stat"), encoding="ascii") as fichier:
                octets = int(next(ligne for ligne in fichier if ligne.startswith("anon ")).split()[1])
        except (OSError, StopIteration, ValueError):
            continue
        pesees[nom] = pesees.get(nom, 0) + octets
    noms = {x["id"]: x["nom"] for x in (recherche.lanceurs() if lanceurs is None else lanceurs)}
    connues = [(octets, noms[nom]) for nom, octets in pesees.items() if nom in noms]
    if not connues:
        return None
    octets, nom = max(connues)
    return nom, octets / 1e9


# --- préparer : dire ce qui va changer ----------------------------------------------------------------------------

VOIR_LE_SON = ("ouvrir", "kcm", "kcm_pulseaudio")
VOIR_LES_RESEAUX = ("ouvrir", "kcm", "kcm_networkmanagement")
VOIR_LES_IMPRIMANTES = ("ouvrir", "kcm", "kcm_printer_manager")
VOIR_LE_BLUETOOTH = ("ouvrir", "kcm", "kcm_bluetooth")
VOIR_L_HEURE = ("ouvrir", "kcm", "kcm_clock")
VOIR_LES_DISQUES = ("ouvrir", "app", "binixx-administration")


def _son(change):
    def preparer(run):
        actuel = lire_son(run)
        if actuel is None:
            return _reponse("Aucune sortie de son ne répond.", "Ouvrir les réglages du son", VOIR_LE_SON)
        volume, coupe = actuel
        if change is None:
            return _reponse("Le son est déjà coupé.") if coupe else _reponse(f"Couper le son, aujourd'hui à {volume} % ?", "Couper le son",
                                                                                 ("son", volume, True))
        voulu = max(0, min(100, volume + change))
        if voulu == volume and not coupe:
            return _reponse("Le son est déjà au maximum." if change > 0 else "Le son est déjà au minimum.")
        return _reponse(f"Passer le son de {volume} % à {voulu} % ?" + (" Il est coupé : je le remets." if coupe else ""),
                        "Monter le son" if change > 0 else "Baisser le son", ("son", voulu, False))
    return preparer


def _son_panne(run):
    actuel = lire_son(run)
    if actuel is None:
        return _reponse("Aucune sortie de son ne répond. Le casque ou les haut-parleurs sont-ils branchés ?", "Ouvrir les réglages du son",
                        VOIR_LE_SON)
    volume, coupe = actuel
    if coupe or volume < 15:
        voulu = max(volume, 50)
        return _reponse("J'ai trouvé : le son est coupé." if coupe else f"J'ai trouvé : le volume est à {volume} %.",
                        f"Remettre le son à {voulu} %", ("son", voulu, False))
    return _reponse(f"Le volume est à {volume} % et n'est pas coupé. Le son part sans doute vers un autre appareil : casque, écran ou enceinte.",
                    "Choisir l'appareil", VOIR_LE_SON)


def _lumiere(sens):
    def preparer(run):
        actuelle = lire_lumiere(run)
        if actuelle is None:
            return _reponse("Cet écran ne se règle pas depuis le PC : utilisez ses propres boutons.")
        valeur, maximum = actuelle
        voulue = max(round(maximum * 0.1), min(maximum, round(valeur + sens * maximum * 0.25)))
        if voulue == valeur:
            return _reponse("L'écran est déjà au maximum." if sens > 0 else "L'écran est déjà très doux.")
        avant, apres = (round(100 * x / maximum) for x in (valeur, voulue))
        return _reponse(f"Passer la lumière de l'écran de {avant} % à {apres} % ?", "Éclairer" if sens > 0 else "Adoucir",
                        ("lumiere", voulue))
    return preparer


def _couleurs(cle, mot):
    def preparer(run):
        actuelle = ambiances.ambiance_actuelle(run)
        if actuelle is not None and actuelle.cle == cle:
            return _reponse(f"Le bureau est déjà en couleurs {mot}.")
        return _reponse(f"Passer tout le bureau en couleurs {mot} ?", f"Passer en {'sombre' if cle == 'nuit' else 'clair'}",
                        ("ambiance", cle))
    return preparer


def _texte(voulu):
    def preparer(run):
        actuel = taille_texte.pourcentage_actuel()
        cible = min(200, actuel + 25) if voulu is None else voulu
        if cible == actuel:
            return _reponse("Le texte est déjà à sa taille normale." if voulu else "Le texte est déjà au plus grand.")
        return _reponse(f"Passer le texte de {actuel} % à {cible} % ?", "Agrandir" if cible > actuel else "Remettre", ("texte", cible))
    return preparer


def _barre(position):
    def preparer(run):
        if barre.position_actuelle(run) == position:
            return _reponse(f"La barre est déjà {barre.NOMS[position]}.")
        return _reponse(f"Mettre la barre {barre.NOMS[position]} de l'écran ?", "Déplacer la barre", ("barre", position))
    return preparer


def _silence(run, maintenant=None):
    fin = (maintenant or datetime.datetime.now()) + datetime.timedelta(hours=HEURES_DE_SILENCE)
    return _reponse(f"Couper les notifications jusqu'à {fin:%H h %M} ?", "Couper", ("silence", HEURES_DE_SILENCE))


def _silence_fin(run):
    return _reponse("Recevoir à nouveau les notifications ?", "Remettre", ("silence", 0))


def _bluetooth(oui):
    def preparer(run):
        actuel = lire_bluetooth(run)
        if actuel is None:
            return _reponse("Je ne trouve pas de Bluetooth sur ce PC.")
        if actuel and oui:
            return _reponse("Le Bluetooth est déjà allumé. Mettez votre appareil en mode association, puis choisissez-le dans la liste.",
                            "Voir les appareils", VOIR_LE_BLUETOOTH)
        if actuel == oui:
            return _reponse("Le Bluetooth est déjà éteint.")
        return _reponse("Allumer le Bluetooth ?" if oui else "Éteindre le Bluetooth ?", "Allumer" if oui else "Éteindre", ("bluetooth", oui),
                        "" if oui else "Une souris, un clavier ou un casque sans fil s'arrêtera aussi.")
    return preparer


def _internet(run):
    _, radio = run(["nmcli", "radio", "wifi"], timeout=5, env=ANGLAIS)
    code, etat = run(["nmcli", "-t", "networking", "connectivity", "check"], timeout=15, env=ANGLAIS)
    if code != 0:       # vérifier demande un droit que cette session peut ne pas avoir : on lit alors le dernier état connu
        code, etat = run(["nmcli", "-t", "networking", "connectivity"], timeout=5, env=ANGLAIS)
    etat = etat.strip() if code == 0 else ""
    _, general = run(["nmcli", "-t", "-f", "STATE", "general"], timeout=5, env=ANGLAIS)
    relie = general.strip().startswith("connected")
    if etat == "full":
        return _reponse("Internet marche sur ce PC. Si un seul site ne s'ouvre pas, la panne vient de ce site.", "Voir les réseaux",
                        VOIR_LES_RESEAUX)
    if radio.strip() == "disabled":
        return _reponse("J'ai trouvé : le Wi-Fi est éteint.", "Allumer le Wi-Fi", ("wifi", True))
    if etat == "portal":
        return _reponse("Ce réseau attend que vous acceptiez sa page d'accueil, comme dans un hôtel ou un train.", "Voir les réseaux",
                        VOIR_LES_RESEAUX)
    if etat == "limited":
        return _reponse("Le PC est relié au réseau, mais la box ne donne pas Internet. Débranchez-la 30 secondes, puis rebranchez-la.",
                        "Voir les réseaux", VOIR_LES_RESEAUX)
    if relie:
        return _reponse("Le PC est bien relié à un réseau. Si rien ne s'ouvre, débranchez la box 30 secondes, puis rebranchez-la.",
                        "Voir les réseaux", VOIR_LES_RESEAUX)
    return _reponse("Le PC n'est relié à aucun réseau.", "Choisir un réseau", VOIR_LES_RESEAUX)


def _imprimante(run):
    code, liste = run(["lpstat", "-p"], timeout=10, env=ANGLAIS)
    if code != 0 or not liste.strip():
        return _reponse("Aucune imprimante n'est installée sur ce PC.", "Ajouter une imprimante", VOIR_LES_IMPRIMANTES)
    _, attente = run(["lpstat", "-u", os.environ.get("USER", ""), "-o"], timeout=10, env=ANGLAIS)
    travaux = [ligne.split()[0] for ligne in attente.splitlines() if re.match(r"[\w.-]+-\d+\s", ligne)]
    if travaux:
        nombre = len(travaux)
        return _reponse(f"J'ai trouvé : {'une impression attend' if nombre == 1 else f'{nombre} impressions attendent'}. La plus ancienne "
                        "bloque peut-être les autres.", "La retirer", ("impression", travaux[0]))
    return _reponse("Rien n'est bloqué côté PC. L'imprimante est-elle allumée, avec du papier et sur le même réseau ?",
                    "Ouvrir les imprimantes", VOIR_LES_IMPRIMANTES)


def _lent(run):
    trouvee = plus_lourde()
    phrase = (f"L'application la plus lourde est {trouvee[0]} : {f'{trouvee[1]:.1f}'.replace('.', ',')} Go de mémoire."
              if trouvee and trouvee[1] >= 0.1 else "Aucune application ne pèse lourd en ce moment.")
    return _reponse(phrase, "Voir ce qui tourne", ("ouvrir", "app", "org.kde.plasma-systemmonitor"))


def _micro_panne(run):
    lu = reparations.lire_micro(run)
    return _reponse("Aucun micro ne répond." if lu is None else f"Le micro est à {lu[0]} % et n'est pas coupé.", "Choisir le micro", VOIR_LE_SON)


def _heure_panne(run):
    return _reponse("Le PC se met à l'heure tout seul. Le fuseau horaire est-il le bon ?", "Voir la date et l'heure", VOIR_L_HEURE)


def _disque_plein(run):
    libre = shutil.disk_usage(os.path.expanduser("~")).free
    return _reponse(f"Il reste {reparations.giga(libre)} et la corbeille est vide.", "Voir les disques", VOIR_LES_DISQUES)


def _appli_bloquee(run):
    return _reponse("", "Choisir la fenêtre", ("fermer_bloquee",), "Ce qui n'y est pas enregistré sera perdu.")


PREPARER = {
    "son_couper": _son(None), "son_monter": _son(20), "son_baisser": _son(-20), "son_panne": _son_panne,
    "luminosite_monter": _lumiere(1), "luminosite_baisser": _lumiere(-1),
    "sombre": _couleurs("nuit", "sombres"), "clair": _couleurs("aube", "claires"),
    "texte_grand": _texte(None), "texte_normal": _texte(100), "barre_bas": _barre("bas"), "barre_haut": _barre("haut"),
    "silence": _silence, "silence_fin": _silence_fin, "bluetooth_oui": _bluetooth(True), "bluetooth_non": _bluetooth(False),
    "internet_panne": _internet, "imprimante_panne": _imprimante, "lent": _lent,
    "micro_panne": _micro_panne, "heure_panne": _heure_panne, "disque_plein": _disque_plein, "appli_bloquee": _appli_bloquee,
    "capture": lambda run: _reponse("", "Photographier", ("capture",)),
    "entourer": lambda run: _reponse("", "Entourer", ("entourer",)),
    "mises_a_jour": lambda run: _reponse("", "Ouvrir", ("ouvrir", "centre", "mises_a_jour", "")),
    "verrouiller": lambda run: _reponse("", "Verrouiller", ("session", "verrouiller")),
    "redemarrer": lambda run: _reponse("", "Redémarrer", ("session", "redemarrer")),
    "eteindre": lambda run: _reponse("", "Éteindre", ("session", "eteindre")),
}


def preparer(nom, run=launch.run):
    """Une panne : d'abord les causes du carnet (reparations.py), puis ce que la barre sait dire sans elles."""
    return reparations.chercher(nom, run) or PREPARER[nom](run)


# --- faire : (réussi, message, geste qui remet comme avant ou None) -----------------------------------------------

def _faire_son(run, volume, coupe):
    avant = lire_son(run)
    volume = max(0, min(100, int(volume)))
    if run(["wpctl", "set-volume", SORTIE, f"{volume / 100:.2f}"], timeout=5)[0] != 0:
        return False, "Le son n'a pas pu être réglé.", None
    if run(["wpctl", "set-mute", SORTIE, "1" if coupe else "0"], timeout=5)[0] != 0:
        if avant:
            run(["wpctl", "set-volume", SORTIE, f"{avant[0] / 100:.2f}"], timeout=5)      # rien à moitié
        return False, "Le son n'a pas pu être réglé.", None
    return True, "Le son est coupé." if coupe else f"Le son est à {volume} %.", ("son", *avant) if avant else None


def _faire_lumiere(run, valeur):
    avant = lire_lumiere(run)
    if avant is None or run(ECRAN + ["setBrightness", "i", str(max(1, min(avant[1], int(valeur))))], timeout=5)[0] != 0:
        return False, "La lumière de l'écran n'a pas pu être réglée.", None
    return True, f"L'écran est à {round(100 * int(valeur) / avant[1])} %.", ("lumiere", avant[0])


def _faire_ambiance(run, cle):
    auto, avant = ambiances.bascule_auto_active(run), ambiances.ambiance_actuelle(run)
    retour = ("ambiance", "auto") if auto else ("ambiance", avant.cle) if avant else None
    if cle == "auto":
        reussi, _ = ambiances.activer_bascule_auto(run)
        return reussi, "Le bureau suit à nouveau l'heure." if reussi else "Les couleurs n'ont pas pu changer.", None
    reussi, _ = ambiances.appliquer(cle, run)
    noms = {"aube": "claires", "nuit": "sombres"}
    message = f"Le bureau est en couleurs {noms[cle]}." if cle in noms else "Le contraste élevé est de retour."
    return reussi, message if reussi else "Les couleurs n'ont pas pu changer.", retour


def _faire_texte(run, pourcentage):
    avant = taille_texte.pourcentage_actuel()
    reussi, message = taille_texte.retablir(run) if pourcentage == 100 else taille_texte.appliquer(pourcentage, run)
    return reussi, message, ("texte", avant)


def _faire_barre(run, position):
    avant = barre.position_actuelle(run)
    reussi, message = barre.deplacer(position, run)
    return reussi, message, ("barre", avant) if avant else None


def _faire_silence(run, heures, jusqu_a=None):
    if jusqu_a:         # annuler : la fin du silence qui était déjà en cours
        if not re.fullmatch(r"\d+(,\d+(\.\d+)?){2,6}", jusqu_a):
            return False, "Les notifications n'ont pas pu être remises.", None
        reussi = run(SILENCE + [jusqu_a], timeout=10)[0] == 0
        return reussi, "Les notifications restent coupées." if reussi else "Les notifications n'ont pas pu être remises.", None
    if heures:
        avant = lire_silence(run)
        fin = datetime.datetime.now() + datetime.timedelta(hours=min(12, int(heures)))
        reussi = run(SILENCE + [fin.strftime("%Y,%m,%d,%H,%M,%S")], timeout=10)[0] == 0
        return reussi, f"Pas de notification jusqu'à {fin:%H h %M}." if reussi else "Les notifications n'ont pas pu être coupées.", \
            ("silence", 0, avant) if avant else ("silence", 0)
    reussi = run(SILENCE + ["--delete"], timeout=10)[0] == 0
    return reussi, "Les notifications sont de retour." if reussi else "Les notifications n'ont pas pu être remises.", None


def _faire_bluetooth(run, oui):
    if oui:
        run(["rfkill", "unblock", "bluetooth"], timeout=5)      # le bouton Bluetooth de Plasma le bloque à ce niveau
    reussi = run(["bluetoothctl", "power", "on" if oui else "off"], timeout=15, env=ANGLAIS)[0] == 0 and lire_bluetooth(run) == bool(oui)
    return reussi, f"Le Bluetooth est {'allumé' if oui else 'éteint'}." if reussi else "Le Bluetooth ne répond pas.", ("bluetooth", not oui)


def _faire_wifi(run, oui):
    reussi = run(["nmcli", "radio", "wifi", "on" if oui else "off"], timeout=15, env=ANGLAIS)[0] == 0
    return reussi, f"Le Wi-Fi est {'allumé : la connexion revient dans un instant' if oui else 'éteint'}." if reussi \
        else "Le Wi-Fi ne répond pas.", ("wifi", not oui)


def _faire_impression(run, travail):
    if not re.fullmatch(r"[\w.-]+-\d+", travail) or travail.startswith("-"):
        return False, "Cette impression n'existe plus.", None
    reussi = run(["cancel", travail], timeout=15)[0] == 0
    return reussi, "L'impression bloquée est retirée. Relancez-la depuis votre document." if reussi \
        else "L'impression n'a pas pu être retirée.", None


def _faire_ouvrir(run, *action):
    return recherche.ouvrir(recherche.Resultat("", "", "", "", action, 0)), "C'est ouvert.", None


def _faire_capture(run):
    time.sleep(0.6)     # la barre a le temps de se refermer, sinon elle serait sur la photo
    return launch._start(["spectacle", "--region"]), "Choisissez la zone à garder.", None


def _faire_entourer(run):
    time.sleep(0.6)     # même raison
    return launch._start(["/usr/libexec/binixx/binixx-entourer"]), "Entourez quelque chose à l'écran.", None


def _faire_session(run, geste):
    from . import barre_vivante     # il nous importe aussi
    return barre_vivante.SESSION[geste](), "", None


GESTES = {"son": _faire_son, "lumiere": _faire_lumiere, "ambiance": _faire_ambiance, "texte": _faire_texte, "barre": _faire_barre,
          "silence": _faire_silence, "bluetooth": _faire_bluetooth, "wifi": _faire_wifi, "impression": _faire_impression,
          "ouvrir": _faire_ouvrir, "capture": _faire_capture, "entourer": _faire_entourer, "session": _faire_session,
          **reparations.GESTES}


# --- le journal, l'interrupteur -----------------------------------------------------------------------------------

def lire_journal(chemin=None):
    """{"actif": bool, "faits": [{"quand", "texte", "retour"}]}, du plus récent au plus ancien."""
    try:
        with open(os.path.expanduser(chemin or JOURNAL), encoding="utf-8") as fichier:
            lu = json.load(fichier)
        faits = [f for f in lu.get("faits", []) if isinstance(f, dict) and isinstance(f.get("texte"), str) and isinstance(f.get("quand"), str)]
        return {"actif": lu.get("actif") is not False, "faits": faits[:MAX_JOURNAL]}
    except (OSError, ValueError, AttributeError, TypeError):
        return {"actif": True, "faits": []}


def ecrire_journal(journal, chemin=None):
    chemin = os.path.expanduser(chemin or JOURNAL)
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin + ".neuf", "w", encoding="utf-8") as fichier:
            json.dump({**journal, "faits": journal["faits"][:MAX_JOURNAL]}, fichier, ensure_ascii=False)
        os.replace(chemin + ".neuf", chemin)
        return True
    except OSError:
        return False


def activer(oui, chemin=None):
    return ecrire_journal({**lire_journal(chemin), "actif": bool(oui)}, chemin)


def oublier(chemin=None):
    return ecrire_journal({**lire_journal(chemin), "faits": []}, chemin)


def _noter(texte, retour, chemin):
    journal = lire_journal(chemin)
    journal["faits"].insert(0, {"quand": datetime.datetime.now().isoformat(timespec="minutes"), "texte": texte, "retour": retour})
    ecrire_journal(journal, chemin)


def _executer(geste, run):
    try:
        reussi, message, retour = GESTES[geste[0]](run, *geste[1:])
    except (KeyError, TypeError, ValueError, OSError):
        return False, "Cela n'a pas marché, rien n'a changé.", None
    return bool(reussi), message, list(retour) if reussi and retour else None


def faire(nom, run=launch.run, chemin=None):
    """Exécute la demande `nom`, d'après l'état du PC à cet instant : {reussi, message, annulable}."""
    prete = preparer(nom, run)
    if not prete["geste"]:
        return {"reussi": True, "message": prete["phrase"], "annulable": False}
    reussi, message, retour = _executer(prete["geste"], run)
    if reussi and prete["geste"][0] not in ("ouvrir", "session", "capture", "entourer", "fermer_bloquee"):
        _noter(message, retour, chemin)
    return {"reussi": reussi, "message": message, "annulable": bool(retour)}


def annuler(run=launch.run, chemin=None):
    """Remet comme avant la dernière chose faite."""
    journal = lire_journal(chemin)
    retour = journal["faits"][0].get("retour") if journal["faits"] else None
    if not isinstance(retour, list) or not retour or retour[0] not in ("son", "lumiere", "ambiance", "texte", "barre", "silence", "bluetooth", "wifi", "micro"):
        return {"reussi": False, "message": "Il n'y a rien à annuler.", "annulable": False}
    reussi, message, _ = _executer(retour, run)
    if reussi:
        journal["faits"][0]["retour"] = None
        ecrire_journal(journal, chemin)
        _noter("Annulé : " + message, None, chemin)
    return {"reussi": reussi, "message": "C'est comme avant. " + message if reussi else message, "annulable": False}
