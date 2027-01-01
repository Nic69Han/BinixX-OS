"""Le carnet de réparations de la barre (docs/reparations.md). Aucune dépendance à Qt.

Un problème (« je n'ai plus Internet ») a plusieurs causes possibles. CAUSES les range dans l'ordre où les chercher : la première trouvée
sur ce PC est proposée, avec sa réparation. Rien n'est deviné : une cause qui ne se constate pas n'est pas dans le carnet.
Chercher ne change rien. Chaque réparation vérifie ensuite que la cause a disparu ; sinon, elle dit qu'elle n'a pas marché.
"""

import os
import re
import time
from dataclasses import dataclass
from typing import Callable

ANGLAIS = {"LC_ALL": "C"}       # les outils qu'on lit répondent toujours dans la même langue
MICRO = "@DEFAULT_AUDIO_SOURCE@"
SERVICES_DU_SON = ["pipewire.service", "wireplumber.service", "pipewire-pulse.service"]
PRISES_DU_SON = ["pipewire.socket", "pipewire-pulse.socket"]
CORBEILLE_LOURDE = 100_000_000      # octets : en dessous, la vider ne rend pas de place utile


@dataclass(frozen=True)
class Cause:
    trouver: Callable       # run -> ce qui est trouvé, ou None
    phrase: Callable        # trouvé -> « J'ai trouvé : … »
    bouton: str
    geste: Callable         # trouvé -> le geste, un de GESTES
    detail: str = ""        # seulement ce qu'on perd


def attendre(condition, secondes=10, pause=0.5):
    """Vrai dès que `condition()` l'est ; faux au bout de `secondes`."""
    fin = time.monotonic() + secondes
    while not condition():
        if time.monotonic() >= fin:
            return False
        time.sleep(pause)
    return True


# --- constater ------------------------------------------------------------------------------------------------------

def son_arrete(run):
    """Les services du son qui ne tournent plus ; None si tout va bien ou si on ne sait pas."""
    _, sortie = run(["systemctl", "--user", "is-active", *SERVICES_DU_SON[:2]], timeout=5, env=ANGLAIS)
    return True if {"inactive", "failed"} & set((sortie or "").split()) else None


def reseau_coupe(run):
    """Le réseau entier est éteint : ni Wi-Fi ni câble."""
    code, sortie = run(["nmcli", "networking"], timeout=5, env=ANGLAIS)
    return True if code == 0 and sortie.strip() == "disabled" else None


def imprimante_en_pause(run):
    """Le nom de la première imprimante en pause."""
    code, sortie = run(["lpstat", "-p"], timeout=10, env=ANGLAIS)
    trouvee = re.search(r"^printer ([\w.][\w.-]*) disabled", sortie or "", re.MULTILINE)
    return trouvee.group(1) if code == 0 and trouvee else None


def lire_micro(run):
    """(volume de 0 à 100, coupé ?) ; None sans micro."""
    code, sortie = run(["wpctl", "get-volume", MICRO], timeout=5, env=ANGLAIS)
    trouve = re.search(r"Volume:\s*([\d.]+)", sortie or "")
    return (round(float(trouve.group(1)) * 100), "MUTED" in sortie) if code == 0 and trouve else None


def micro_muet(run):
    lu = lire_micro(run)
    return lu if lu and (lu[1] or lu[0] < 15) else None


def heure_non_reglee(run):
    """Le PC ne se met plus à l'heure tout seul."""
    code, sortie = run(["timedatectl", "show", "-p", "NTP", "--value"], timeout=5, env=ANGLAIS)
    return True if code == 0 and sortie.strip() == "no" else None


def poids(dossier):
    """Les octets d'un dossier, sans suivre les liens."""
    total = 0
    for racine, _, fichiers in os.walk(dossier):
        for nom in fichiers:
            try:
                total += os.lstat(os.path.join(racine, nom)).st_size
            except OSError:
                continue
    return total


def corbeille():
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "Trash", "files")


def corbeille_lourde(_run):
    octets = poids(corbeille())
    return octets if octets >= CORBEILLE_LOURDE else None


def giga(octets):
    return f"{octets / 1e9:.1f}".replace(".", ",") + " Go"


# --- le carnet ------------------------------------------------------------------------------------------------------

_SON_ARRETE = Cause(son_arrete, lambda _: "J'ai trouvé : le son s'est arrêté.", "Le relancer", lambda _: ("relancer_son",))

CAUSES = {
    "son_panne": [_SON_ARRETE],
    "micro_panne": [
        _SON_ARRETE,
        Cause(micro_muet, lambda lu: "J'ai trouvé : le micro est coupé." if lu[1] else f"J'ai trouvé : le micro est à {lu[0]} %.",
              "Rallumer le micro", lambda lu: ("micro", max(lu[0], 70), False)),
    ],
    "internet_panne": [Cause(reseau_coupe, lambda _: "J'ai trouvé : le réseau est éteint.", "Rallumer le réseau", lambda _: ("reseau", True))],
    # Avant la file d'attente : retirer une impression ne sert à rien quand l'imprimante est en pause
    "imprimante_panne": [Cause(imprimante_en_pause, lambda _: "J'ai trouvé : l'imprimante est en pause.", "La remettre en marche",
                               lambda nom: ("imprimante", nom))],
    "heure_panne": [Cause(heure_non_reglee, lambda _: "J'ai trouvé : le PC ne se met plus à l'heure tout seul.", "Remettre à l'heure",
                          lambda _: ("heure",))],
    "disque_plein": [Cause(corbeille_lourde, lambda octets: f"J'ai trouvé : {giga(octets)} dans la corbeille.", "Vider la corbeille",
                           lambda _: ("corbeille",), "Ces fichiers seront perdus.")],
}


def chercher(probleme, run):
    """La première cause constatée : {phrase, detail, bouton, geste} ; None si aucune ne l'est."""
    for cause in CAUSES.get(probleme, ()):
        trouve = cause.trouver(run)
        if trouve is not None:
            return {"phrase": cause.phrase(trouve), "detail": cause.detail, "bouton": cause.bouton, "geste": cause.geste(trouve)}
    return None


# --- réparer : (réussi, message, geste qui remet comme avant ou None) ----------------------------------------------

def _relancer_son(run):
    run(["systemctl", "--user", "reset-failed", *SERVICES_DU_SON, *PRISES_DU_SON], timeout=10)
    reussi = run(["systemctl", "--user", "restart", *PRISES_DU_SON, *SERVICES_DU_SON], timeout=30)[0] == 0 \
        and attendre(lambda: not son_arrete(run))
    return reussi, "Le son est relancé." if reussi else "Le son n'a pas pu être relancé.", None


def _micro(run, volume, coupe):
    avant, volume = lire_micro(run), max(0, min(100, int(volume)))
    reussi = run(["wpctl", "set-volume", MICRO, f"{volume / 100:.2f}"], timeout=5)[0] == 0 \
        and run(["wpctl", "set-mute", MICRO, "1" if coupe else "0"], timeout=5)[0] == 0 and lire_micro(run) == (volume, bool(coupe))
    return reussi, ("Le micro est coupé." if coupe else f"Le micro est à {volume} %.") if reussi else "Le micro n'a pas pu être réglé.", \
        ("micro", *avant) if avant else None


def _reseau(run, oui):
    reussi = run(["nmcli", "networking", "on" if oui else "off"], timeout=30, env=ANGLAIS)[0] == 0 and bool(reseau_coupe(run)) != bool(oui)
    return reussi, "Le réseau est rallumé : la connexion revient dans un instant." if reussi else "Le réseau n'a pas pu être rallumé.", None


def _imprimante(run, nom):
    if not re.fullmatch(r"[\w.][\w.-]*", nom):
        return False, "Cette imprimante n'existe plus.", None
    reussi = run(["cupsenable", nom], timeout=15)[0] == 0 and imprimante_en_pause(run) != nom
    return reussi, "L'imprimante est remise en marche." if reussi else "L'imprimante n'a pas pu être remise en marche.", None


def _heure(run):
    # Plasma demande le mot de passe s'il le faut : on lui laisse le temps
    reussi = run(["timedatectl", "set-ntp", "true"], timeout=120)[0] == 0 and not heure_non_reglee(run)
    return reussi, "Le PC se remet à l'heure tout seul." if reussi else "L'heure n'a pas pu être réglée.", None


def _corbeille(run):
    avant = poids(corbeille())
    reussi = run(["ktrash6", "--empty"], timeout=300)[0] == 0 and attendre(lambda: poids(corbeille()) < CORBEILLE_LOURDE)
    return reussi, f"{giga(avant)} de place en plus." if reussi else "La corbeille n'a pas pu être vidée.", None


def _fermer_bloquee(run):
    time.sleep(0.6)     # la barre a le temps de se refermer, sinon elle serait sous le pointeur
    reussi = run(["busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "killWindow"], timeout=10)[0] == 0
    return reussi, "Cliquez sur la fenêtre bloquée." if reussi else "La fenêtre n'a pas pu être fermée.", None


GESTES = {"relancer_son": _relancer_son, "micro": _micro, "reseau": _reseau, "imprimante": _imprimante, "heure": _heure,
          "corbeille": _corbeille, "fermer_bloquee": _fermer_bloquee}
