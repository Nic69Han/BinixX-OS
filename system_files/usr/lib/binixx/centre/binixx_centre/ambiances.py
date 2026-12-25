"""Ambiances : l'allure du bureau en un clic (Aube, Nuit, Contraste élevé) et un interrupteur « Grand texte ».

Aucune dépendance à Qt : testé seul (tests/image/centre/test_ambiances.py) ; l'outil en ligne de commande est
/usr/libexec/binixx/binixx-ambiance.

Deux choses indépendantes, pour qu'on puisse avoir une ambiance sombre ET un grand texte :
  - l'allure : Aube (thème BinixX OS clair), Nuit (thème BinixX OS sombre) ou Contraste élevé (noir, blanc et jaune) ;
  - « Grand texte » : le texte à 130 % (voir taille_texte.py) et un pointeur de souris plus gros.
Et la bascule automatique « Aube le jour, Nuit le soir », activée d'office (voir activer_bascule_auto) : choisir une allure à la main
la coupe, sinon Plasma reviendrait à Aube ou à Nuit au prochain lever ou coucher du soleil (un contraste élevé perdu le soir).

L'allure se pose avec les outils de Plasma (plasma-apply-lookandfeel, plasma-apply-colorscheme), qui changent tout de suite
les couleurs, les icônes, le style des fenêtres et les applications ouvertes ; le fond d'écran, lui, suit l'heure
(docs/horizon.md) ; l'image fixe a deux versions, claire et sombre, que Plasma choisit selon les couleurs. On relit toujours kdeglobals pour vérifier que ça a marché : on
n'annonce rien sur la foi du code de sortie d'un outil. L'ambiance en cours se reconnaît à son schéma de couleurs.

Aube et Nuit prennent le style Windows 11 du projet Win11OS KDE (docs/theme-windows-11.md) : les boutons, cases et barres de
défilement des applications sont dessinés par Kvantum, qui a un thème clair et un thème sombre (variantes opaques de BinixX OS). Le choix du thème Kvantum n'est pas
dans les réglages de Plasma mais dans un fichier à part (~/.config/Kvantum/kvantum.kvconfig) : on le garde d'accord avec les
couleurs (voir synchroniser_kvantum), sans quoi des couleurs sombres sous un thème clair rendraient le texte illisible.
"""

import configparser
import json
import os
import time
from collections import namedtuple

from . import launch, taille_texte

DOSSIER_REGLAGES = "~/.config/binixx"
MARQUEUR = os.path.join(DOSSIER_REGLAGES, "grand-texte.json")
POINTEUR_GRAND = 36
POINTEUR_NORMAL = 24          # la taille de KDE quand rien n'est écrit
TEXTE_GRAND = 130
THEME_CURSEUR = "binixx-curseurs"   # le pointeur BinixX : blanc, fin, contour bleu BinixX pastel (branding/curseurs.py)
# Thème Kvantum de chaque schéma de couleurs (le contraste élevé garde le style Breeze, qui suit toutes les couleurs à la lettre).
# BinixX-Win11-* : les thèmes Kvantum de Win11OS KDE rendus opaques à la construction (build_files/variantes-themes.py), posés par défaut.
# Win11OS-* : les thèmes d'origine, translucides, qu'on peut choisir à la main dans Kvantum Manager sur un PC qui sait flouter : on les suit
# aussi (un thème clair sous des couleurs sombres serait illisible), sans jamais les remplacer par les opaques.
# BinixX-Win11-*-verre : les mêmes fenêtres pleines, avec les menus et les bulles en verre dépoli, posé à la place des
# opaques quand le flou de KWin est actif, et inversement (machine virtuelle, vieux PC, profil léger) : voir synchroniser_kvantum.
KVANTUM_PAR_COULEURS = {"BinixXClair": "BinixX-Win11-light", "BinixXSombre": "BinixX-Win11-dark"}
KVANTUM_VERRE_PAR_COULEURS = {"BinixXClair": "BinixX-Win11-light-verre", "BinixXSombre": "BinixX-Win11-dark-verre"}
KVANTUM_TRANSLUCIDE_PAR_COULEURS = {"BinixXClair": "Win11OS-light", "BinixXSombre": "Win11OS-dark"}
FAMILLES_KVANTUM = (KVANTUM_PAR_COULEURS, KVANTUM_VERRE_PAR_COULEURS, KVANTUM_TRANSLUCIDE_PAR_COULEURS)
THEMES_KVANTUM = tuple(theme for famille in FAMILLES_KVANTUM for theme in famille.values())

# cle, titre, texte, thème global de Plasma, schéma de couleurs, aperçu (fond, texte, accent, barre de titre)
Ambiance = namedtuple("Ambiance", "cle titre texte theme couleurs apercu")
AMBIANCES = (
    Ambiance("aube", "Aube", "Le thème clair de BinixX OS : fond clair, bleu BinixX OS, icônes sombres. Le plus proche de "
                             "Windows en mode clair.",
             "org.binixx.desktop", "BinixXClair", ("#F4F6FB", "#1B2230", "#0C6EEE", "#FFFFFF")),
    Ambiance("nuit", "Nuit", "Le thème sombre de BinixX OS : fond sombre, bleu clair, icônes clairs. Repose les yeux le soir et "
                             "dans une pièce peu éclairée.",
             "org.binixx.dark.desktop", "BinixXSombre", ("#1E232E", "#EEF1F8", "#ADCFFB", "#2A3040")),
    Ambiance("contraste", "Contraste élevé", "Texte blanc sur fond noir, sélection en jaune : chaque élément se détache "
                                              "nettement, pour mieux lire quand la vue est fatiguée ou l'écran très "
                                              "lumineux.",
             "org.binixx.contraste.desktop", "BinixXContraste", ("#000000", "#FFFFFF", "#FFDD00", "#FFDD00")),
)
CLES = tuple(a.cle for a in AMBIANCES)
# Bascule automatique de Plasma (6.5 et plus) : le module « lookandfeelautoswitcher » de kded pose le thème global clair le jour et le
# sombre la nuit, aux heures du lever et du coucher du soleil (celles de « Couleur de nuit » ; 6 h et 18 h quand la position est
# inconnue). Ses réglages sont dans kdeglobals, groupe KDE ; /etc/xdg/kdeglobals l'active d'office avec la paire Aube / Nuit.
AUTO_JOUR, AUTO_NUIT = "aube", "nuit"
ATTENTE_AUTO = 10           # secondes laissées à Plasma pour poser l'ambiance de l'heure


def trouver(cle):
    """L'ambiance de ce nom, ou None."""
    return next((a for a in AMBIANCES if a.cle == cle), None)


def lire(fichier, groupe, cle, run=None):
    """La valeur d'une clé de KDE d'après kreadconfig6 (celle qui s'applique vraiment, réglages du système compris) ; "" si rien."""
    run = run or launch.run
    code, sortie = run(["kreadconfig6", "--file", fichier, "--group", groupe, "--key", cle], timeout=15)
    return sortie.strip() if code == 0 else ""


def couleurs_actuelles(run=None):
    """Le schéma de couleurs en place. Tant qu'on n'a rien choisi, il n'est pas dans kdeglobals : Plasma le range dans
    ~/.config/kdedefaults/kdeglobals, d'après le thème global (c'est lui qui dit « Aube » sur une installation neuve)."""
    schema = lire("kdeglobals", "General", "ColorScheme", run)
    if schema:
        return schema
    base = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
    return lire(os.path.expanduser(os.path.join(base, "kdedefaults", "kdeglobals")), "General", "ColorScheme", run)


def ambiance_actuelle(run=None):
    """L'ambiance en cours (reconnue à son schéma de couleurs), ou None si le schéma n'est pas l'un des nôtres."""
    couleurs = couleurs_actuelles(run)
    return next((a for a in AMBIANCES if a.couleurs == couleurs), None)


def fichier_kvantum():
    """Le fichier où Kvantum range le thème choisi (celui de l'utilisateur : il n'en lit aucun autre)."""
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "Kvantum", "kvantum.kvconfig")


def _lire_kvantum(chemin):
    lecteur = configparser.ConfigParser(interpolation=None, strict=False)
    lecteur.optionxform = str  # Kvantum écrit des clés en minuscules ; on ne touche pas à la casse
    try:
        with open(chemin, encoding="utf-8") as fichier:
            lecteur.read_file(fichier)
    except (OSError, configparser.Error, UnicodeDecodeError):
        return None
    return lecteur


def theme_kvantum(chemin=None):
    """Le thème Kvantum choisi ; "" si le fichier n'existe pas, est illisible ou n'en nomme aucun."""
    lecteur = _lire_kvantum(chemin or fichier_kvantum())
    return lecteur.get("General", "theme", fallback="").strip() if lecteur else ""


def poser_theme_kvantum(theme, chemin=None):
    """Écrit le thème dans [General] en gardant le reste du fichier (réglages par application) ; écriture atomique."""
    chemin = chemin or fichier_kvantum()
    lecteur = _lire_kvantum(chemin) or configparser.ConfigParser(interpolation=None, strict=False)
    lecteur.optionxform = str
    if not lecteur.has_section("General"):
        lecteur.add_section("General")
    lecteur.set("General", "theme", theme)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    temporaire = f"{chemin}.{os.getpid()}.tmp"
    with open(temporaire, "w", encoding="utf-8") as fichier:
        lecteur.write(fichier, space_around_delimiters=False)
    os.replace(temporaire, chemin)


def flou_actif(run=None):
    """True si l'effet de flou de KWin tourne (PC avec accélération graphique, profil léger coupé) ; False sans session graphique ou si
    KWin ne répond pas : dans le doute, les fenêtres restent opaques, donc lisibles."""
    run = run or launch.run
    code, sortie = run(["busctl", "--user", "call", "org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "isEffectLoaded", "s", "blur"],
                       timeout=15)
    return code == 0 and sortie.strip() == "b true"


def synchroniser_kvantum(couleurs=None, run=None, chemin=None):
    """Met le thème Kvantum d'accord avec les couleurs (celles données, sinon celles en place) et avec le flou ; (modifié, message).
    Les thèmes de BinixX OS : le verre (BinixX-Win11-*-verre) quand le flou de KWin est actif, l'opaque sinon. Un thème de Win11OS KDE
    choisi à la main (translucide) est suivi dans sa propre famille ; un autre thème (Kvantum Manager) n'est jamais remplacé, et les
    couleurs qui ne sont pas à nous (contraste élevé, couleurs de KDE) ne touchent à rien."""
    couleurs = couleurs or couleurs_actuelles(run)
    if couleurs not in KVANTUM_PAR_COULEURS:
        return False, f"Couleurs « {couleurs or 'inconnues'} » : le thème Kvantum n'est pas touché."
    actuel = theme_kvantum(chemin)
    famille = next((f for f in FAMILLES_KVANTUM if actuel in f.values()), None)
    if actuel and famille is None:
        return False, f"Un autre thème Kvantum est choisi (« {actuel} ») : il est laissé tel quel."
    if famille is not KVANTUM_TRANSLUCIDE_PAR_COULEURS:
        famille = KVANTUM_VERRE_PAR_COULEURS if flou_actif(run) else KVANTUM_PAR_COULEURS
    voulu = famille[couleurs]
    if actuel == voulu:
        return False, f"Le thème Kvantum « {voulu} » est déjà en place."
    poser_theme_kvantum(voulu, chemin)
    return True, f"Thème Kvantum « {voulu} » en place."


def icones_voulues(run=None):
    """Le thème d'icônes en place : celui choisi par l'utilisateur, sinon celui du thème global (rangé par Plasma dans kdedefaults)."""
    base = os.path.expanduser(os.environ.get("XDG_CONFIG_HOME") or "~/.config")
    return (lire(os.path.join(base, "kdeglobals"), "Icons", "Theme", run)
            or lire(os.path.join(base, "kdedefaults", "kdeglobals"), "Icons", "Theme", run))


def icones_gtk():
    """Le thème d'icônes que kde-gtk-config a donné aux applications GTK du compte ; "" s'il n'a rien écrit."""
    base = os.path.expanduser(os.environ.get("XDG_CONFIG_HOME") or "~/.config")
    lecteur = _lire_kvantum(os.path.join(base, "gtk-3.0", "settings.ini"))
    return lecteur.get("Settings", "gtk-icon-theme-name", fallback="").strip() if lecteur else ""


def synchroniser_icones_gtk(run=None, attente=2, dormir=time.sleep):
    """Fait suivre le thème d'icônes aux applications GTK (Firefox) ; (prévenu, message). Au changement de thème global, kde-gtk-config
    relit tout dès que le nom du thème change, donc avant que Plasma ait écrit les icônes dans kdedefaults ; et cette écriture-là
    est signalée sous un autre nom que /kdeglobals, le seul qu'il écoute. Firefox gardait alors les icônes de l'ambiance précédente. On envoie le signal qui manque, celui de KConfig :
    kde-gtk-config relit les réglages et reporte les icônes lui-même."""
    if not icones_gtk() or icones_gtk() == icones_voulues(run):
        return False, "Icônes des applications GTK : déjà d'accord."
    dormir(attente)     # kde-gtk-config est peut-être en train de le faire
    voulu = icones_voulues(run)
    if not voulu or icones_gtk() == voulu:
        return False, "Icônes des applications GTK : déjà d'accord."
    cle = [str(octet) for octet in b"Theme"]
    code, _ = (run or launch.run)(["busctl", "--user", "emit", "/kdeglobals", "org.kde.kconfig.notify", "ConfigChanged", "a{saay}",
                                   "1", "Icons", "1", str(len(cle)), *cle], timeout=15)
    return code == 0, f"Icônes des applications GTK : passage à « {voulu} » demandé."


def _etat_des_couleurs():
    """De quoi voir qu'un des deux fichiers surveillés par binixx-kvantum.path a été réécrit (KConfig remplace le fichier)."""
    base = os.path.expanduser(os.environ.get("XDG_CONFIG_HOME") or "~/.config")
    etat = []
    for nom in ("kdeglobals", os.path.join("kdedefaults", "kdeglobals")):
        try:
            infos = os.stat(os.path.join(base, nom))
            etat.append((infos.st_ino, infos.st_mtime_ns, infos.st_size))
        except OSError:
            etat.append(None)
    return etat


def suivre_couleurs(run=None, dormir=time.sleep, calme=1, passages=30):
    """Ce que fait binixx-kvantum.service : le thème Kvantum puis les icônes GTK suivent les couleurs ; rend les messages.
    systemd ne regarde plus les fichiers tant que le service tourne : un changement arrivé pendant ce temps (la bascule du soir juste
    après un choix à la main) serait perdu, et les boutons resteraient clairs sur un bureau sombre. On recommence donc jusqu'à ce que
    plus rien n'ait bougé, `calme` seconde comprise (un thème global s'écrit en plusieurs fois)."""
    messages = []
    for _ in range(passages):
        avant = _etat_des_couleurs()
        _, message = synchroniser_kvantum(None, run)
        messages.append(message)
        prevenu, message = synchroniser_icones_gtk(run, dormir=dormir)
        if prevenu:
            messages.append(message)
        dormir(calme)
        if _etat_des_couleurs() == avant:
            break
    return messages


def _sans_ecran():
    """Les outils plasma-apply-* démarrent une application Qt : sans écran (ssh, test, tâche programmée) elle s'arrête avant
    d'avoir rien fait. On leur donne alors la plateforme « offscreen » : ils écrivent les réglages et préviennent les
    applications par D-Bus, sans rien afficher."""
    return None if os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY") else {"QT_QPA_PLATFORM": "offscreen"}


def _essayer(commandes, run, verifie=None):
    """Lance les commandes l'une après l'autre ; s'arrête à la première qui réussit ET dont le résultat se vérifie
    (`verifie()` renvoie True) : un outil qui répond « réussi » sans rien changer ne suffit pas. True si c'est le cas."""
    env = _sans_ecran()
    for argv in commandes:
        if env and argv[0].startswith(("plasma-apply-", "lookandfeeltool")):
            code, _ = run(argv, timeout=60, env=env)
        else:
            code, _ = run(argv, timeout=60)
        if code == 0 and (verifie is None or verifie()):
            return True
    return False


def bascule_auto_active(run=None):
    """True si Plasma passe tout seul d'Aube à Nuit et retour (réglage du système compris)."""
    return lire("kdeglobals", "KDE", "AutomaticLookAndFeel", run).lower() == "true"


def _ecrire_reglage_auto(cle, valeur, run):
    """Écrit un réglage de la bascule ; --notify prévient tout de suite le module de Plasma (il surveille kdeglobals par D-Bus)."""
    code, _ = run(["kwriteconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", cle, "--notify", valeur], timeout=15)
    return code == 0


def _couper_bascule_auto(run):
    """Coupe la bascule si elle est active ; True si elle l'était (et l'est plus)."""
    if not bascule_auto_active(run):
        return False
    _ecrire_reglage_auto("AutomaticLookAndFeel", "false", run)
    return not bascule_auto_active(run)


def activer_bascule_auto(run=None, attente=ATTENTE_AUTO, dormir=time.sleep):
    """Aube le jour, Nuit le soir ; (réussi, message). La paire Aube / Nuit est reposée (un autre thème a pu y être mis à la main dans
    Configuration du système). Plasma pose aussitôt l'ambiance de l'heure : on l'attend un peu pour la dire ; sans session ouverte, elle
    viendra à la prochaine."""
    run = run or launch.run
    for cle, valeur in (("DefaultLightLookAndFeel", trouver(AUTO_JOUR).theme), ("DefaultDarkLookAndFeel", trouver(AUTO_NUIT).theme),
                        ("AutomaticLookAndFeel", "true")):
        _ecrire_reglage_auto(cle, valeur, run)
    if not bascule_auto_active(run):
        return False, "La bascule automatique n'a pas pu être activée : le réglage n'a pas pu être écrit."
    for _ in range(attente):
        courante = ambiance_actuelle(run)
        if courante is not None and courante.cle in (AUTO_JOUR, AUTO_NUIT):
            break
        dormir(1)
    courante = ambiance_actuelle(run)
    if courante is not None and courante.cle in (AUTO_JOUR, AUTO_NUIT):
        synchroniser_kvantum(courante.couleurs, run)
        return True, f"Aube le jour, Nuit le soir : c'est activé (en ce moment : {courante.titre})."
    return True, "Aube le jour, Nuit le soir : c'est activé ; l'ambiance de l'heure arrive dans un instant."


def desactiver_bascule_auto(run=None):
    """Plus de changement tout seul : l'ambiance en place reste ; (réussi, message)."""
    run = run or launch.run
    if not bascule_auto_active(run):
        return True, "La bascule automatique était déjà coupée."
    if not _couper_bascule_auto(run):
        return False, "La bascule automatique n'a pas pu être coupée : le réglage n'a pas pu être écrit."
    courante = ambiance_actuelle(run)
    return True, ("Bascule automatique coupée : le bureau reste en « %s »." % courante.titre if courante is not None
                  else "Bascule automatique coupée.")


def appliquer(cle, run=None):
    """Pose l'ambiance `cle` ; (réussi, message en français). Choisir à la main coupe la bascule automatique Aube / Nuit."""
    run = run or launch.run
    ambiance = trouver(cle)
    if ambiance is None:
        return False, "Cette ambiance n'existe pas : " + ", ".join(CLES) + "."
    # D'abord : sinon Plasma remettrait Aube ou Nuit au prochain lever ou coucher du soleil
    bascule_coupee = _couper_bascule_auto(run)
    if ambiance.cle == "contraste":
        # Une couleur d'accentuation choisie à la main écraserait le jaune : on l'enlève (elle n'existe pas la plupart du temps)
        run(["kwriteconfig6", "--file", "kdeglobals", "--group", "General", "--key", "AccentColor", "--delete"], timeout=15)
    # Le thème Kvantum d'abord : les applications qui changent de style avec le thème global le trouvent déjà en place
    synchroniser_kvantum(ambiance.couleurs, run)
    _essayer([["plasma-apply-lookandfeel", "--apply", ambiance.theme], ["lookandfeeltool", "--apply", ambiance.theme]], run)
    # Le thème global pose déjà ses couleurs ; pour le contraste élevé, on les remplace par les nôtres. Dans tous les cas on
    # force le schéma voulu : c'est lui qui dit quelle ambiance est en cours. Pas de secours par écriture directe du nom :
    # sans les couleurs que l'outil copie dans kdeglobals, le nom seul ne changerait rien à l'écran.
    _essayer([["plasma-apply-colorscheme", ambiance.couleurs]], run, lambda: couleurs_actuelles(run) == ambiance.couleurs)
    if couleurs_actuelles(run) != ambiance.couleurs:
        synchroniser_kvantum(None, run)  # rien n'a changé : le thème Kvantum redevient celui des couleurs qui sont toujours là
        return False, ("L'ambiance « %s » n'a pas pu être appliquée : le bureau ne répond pas. Essayez depuis une session "
                       "ouverte." % ambiance.titre)
    if bascule_coupee:
        return True, (f"L'ambiance « {ambiance.titre} » est en place. Elle ne changera plus toute seule le soir et le matin "
                      "(« Aube le jour, Nuit le soir » est coupé).")
    return True, f"L'ambiance « {ambiance.titre} » est en place."


def pointeur_actuel(run=None):
    """La taille du pointeur ('' si rien n'est écrit : KDE prend alors 24)."""
    return lire("kcminputrc", "Mouse", "cursorSize", run)


def poser_pointeur(taille, run=None):
    """Règle la taille du pointeur, tout de suite si Plasma sait le faire, sinon à la prochaine ouverture de session.
    On relit la valeur : l'outil de Plasma peut répondre « réussi » sans l'avoir écrite, l'écriture directe prend alors le relais."""
    run = run or launch.run
    theme = lire("kcminputrc", "Mouse", "cursorTheme", run) or THEME_CURSEUR
    juste = lambda: (pointeur_actuel(run) or str(POINTEUR_NORMAL)) == str(taille)  # noqa: E731
    return _essayer([["plasma-apply-cursortheme", "--size", str(taille), theme],
                     ["kwriteconfig6", "--file", "kcminputrc", "--group", "Mouse", "--key", "cursorSize", str(taille)]],
                    run, juste)


def lire_marqueur(chemin=None):
    """{"curseur": taille d'origine du pointeur ou None} ; None s'il n'y a rien (ou si le fichier est illisible)."""
    try:
        with open(os.path.expanduser(chemin or MARQUEUR), encoding="utf-8") as fichier:
            donnees = json.load(fichier)
    except (OSError, ValueError):
        return None
    if not isinstance(donnees, dict) or "curseur" not in donnees:
        return None
    curseur = donnees["curseur"]
    return {"curseur": curseur if isinstance(curseur, str) and curseur.isdigit() else None}


def ecrire_marqueur(curseur, chemin=None):
    chemin = os.path.expanduser(chemin or MARQUEUR)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump({"curseur": curseur or None}, fichier)


def grand_texte_actif(chemin_marqueur=None, chemin_texte=None):
    """True si « Grand texte » est en place : le marqueur existe et le texte est à 130 %."""
    return lire_marqueur(chemin_marqueur) is not None and taille_texte.pourcentage_actuel(chemin_texte) == TEXTE_GRAND


def activer_grand_texte(run=None, chemin_marqueur=None, chemin_texte=None):
    """Texte à 130 % et pointeur plus gros ; (réussi, message). Les tailles d'avant sont gardées pour « désactiver »."""
    run = run or launch.run
    if lire_marqueur(chemin_marqueur) is None:  # première fois : on garde la taille d'origine du pointeur
        ecrire_marqueur(pointeur_actuel(run), chemin_marqueur)
    reussi, message = taille_texte.appliquer(TEXTE_GRAND, run, chemin_texte)
    if not reussi:
        return False, message
    if not poser_pointeur(POINTEUR_GRAND, run):
        return False, "Le texte est agrandi, mais le pointeur n'a pas pu l'être : le bureau ne répond pas."
    return True, "« Grand texte » est en place : texte à 130 % et pointeur plus gros."


def desactiver_grand_texte(run=None, chemin_marqueur=None, chemin_texte=None):
    """Remet le texte et le pointeur comme avant ; (réussi, message). Un texte réglé à la main sur une autre taille est laissé."""
    run = run or launch.run
    marqueur = lire_marqueur(chemin_marqueur)
    if marqueur is None:
        return True, "« Grand texte » n'était pas activé."
    if taille_texte.pourcentage_actuel(chemin_texte) == TEXTE_GRAND:
        reussi, message = taille_texte.retablir(run, chemin_texte)
        if not reussi:
            return False, message
    if not poser_pointeur(int(marqueur["curseur"] or POINTEUR_NORMAL), run):
        return False, "Le texte est remis, mais le pointeur n'a pas pu l'être : le bureau ne répond pas."
    try:
        os.remove(os.path.expanduser(chemin_marqueur or MARQUEUR))
    except OSError:
        pass
    return True, "Le texte et le pointeur ont retrouvé leur taille d'origine."


def main(argv=None, run=None, sortie=print, chemin_marqueur=None, chemin_texte=None):
    """binixx-ambiance liste | etat | appliquer AMBIANCE | auto oui|non | grand-texte oui|non | kvantum ; code de sortie 1 en cas
    d'échec."""
    import argparse

    parser = argparse.ArgumentParser(prog="binixx-ambiance", description="Ambiances du bureau : Aube, Nuit, Contraste élevé.")
    sous = parser.add_subparsers(dest="action", required=True)
    sous.add_parser("liste", help="les ambiances proposées")
    sous.add_parser("etat", help="l'ambiance en cours et l'état de « Grand texte »")
    poser = sous.add_parser("appliquer", help="poser une ambiance")
    poser.add_argument("ambiance", choices=CLES)
    auto = sous.add_parser("auto", help="Aube le jour, Nuit le soir : activer (oui) ou couper (non) la bascule automatique")
    auto.add_argument("choix", choices=("oui", "non"))
    sous.add_parser("kvantum", help="mettre le thème Kvantum d'accord avec les couleurs en place (lancé à l'ouverture de session "
                                    "et quand les couleurs changent)")
    grand = sous.add_parser("grand-texte", help="activer ou désactiver « Grand texte »")
    grand.add_argument("choix", choices=("oui", "non"))
    args = parser.parse_args(argv)
    if args.action == "liste":
        for ambiance in AMBIANCES:
            sortie(f"{ambiance.cle}\t{ambiance.titre}")
        return 0
    if args.action == "etat":
        courante = ambiance_actuelle(run)
        sortie(f"ambiance={courante.cle if courante else 'aucune'}")
        sortie(f"grand-texte={'oui' if grand_texte_actif(chemin_marqueur, chemin_texte) else 'non'}")
        sortie(f"auto={'oui' if bascule_auto_active(run) else 'non'}")
        return 0
    if args.action == "kvantum":
        for message in suivre_couleurs(run):
            sortie(message)
        return 0
    if args.action == "appliquer":
        reussi, message = appliquer(args.ambiance, run)
    elif args.action == "auto":
        reussi, message = activer_bascule_auto(run) if args.choix == "oui" else desactiver_bascule_auto(run)
    elif args.choix == "oui":
        reussi, message = activer_grand_texte(run, chemin_marqueur, chemin_texte)
    else:
        reussi, message = desactiver_grand_texte(run, chemin_marqueur, chemin_texte)
    sortie(message)
    return 0 if reussi else 1
