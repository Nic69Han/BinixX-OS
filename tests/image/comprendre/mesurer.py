"""Mesure ce que la barre comprend, avec le vrai modèle : mesurer.py [--detail]. Code 1 si la qualité baisse sous les seuils.

- comprises : la bonne action est proposée (deux au plus), parmi les demandes que BinixX OS sait traiter ;
- en premier : elle est la première des deux ;
- de travers : hors sujet, la barre propose quand même quelque chose (l'utilisateur voit une proposition inutile, rien n'est fait)."""

import os
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("BINIXX_CENTRE", os.path.join(ICI, "../../../system_files/usr/lib/binixx/centre")))

from binixx_centre import comprendre  # noqa: E402

COMPRISES_MINIMUM = 0.80
PREMIERES_MINIMUM = 0.78
TRAVERS_MAXIMUM = 0.12


def main():
    demandes = comprendre.lire_exemples(os.path.join(ICI, "demandes.tsv"))
    deja = {phrase.lower() for _, phrase in comprendre.lire_exemples()}
    copiees = [phrase for _, phrase in demandes if phrase.lower() in deja]
    debut = time.monotonic()
    tout = comprendre.Comprehension()
    charge = time.monotonic() - debut
    comprises, premieres, travers, connues, detail = 0, 0, 0, 0, []
    debut = time.monotonic()
    for attendue, phrase in demandes:
        proposees = tout.actions_pour(phrase)
        if attendue == comprendre.AUCUNE:
            faute = bool(proposees)
            travers += faute
        else:
            connues += 1
            faute = attendue not in proposees
            comprises += not faute
            premieres += proposees[:1] == [attendue]
        if faute:
            detail.append(f"    {phrase} : {attendue} attendue, {proposees or 'rien'}")
    duree = (time.monotonic() - debut) / len(demandes)
    hors_sujet = len(demandes) - connues
    print(f"comprises {comprises}/{connues}, en premier {premieres}/{connues}, de travers {travers}/{hors_sujet}, chargement {charge:.2f} s, {duree * 1000:.0f} ms par demande")
    # Les phrases d'exemple elles-mêmes : jamais le contraire de ce qui est demandé
    inversees = [phrase for action, phrase in comprendre.lire_exemples() if action != comprendre.AUCUNE and action not in tout.actions_pour(phrase)]
    if inversees:
        print("exemples mal compris :", inversees)
    if "--detail" in sys.argv:
        print("\n".join(detail))
    if copiees:
        print("phrases de mesure recopiées dans les exemples :", copiees)
    return 0 if not copiees and not inversees and premieres >= PREMIERES_MINIMUM * connues and comprises >= COMPRISES_MINIMUM * connues and travers <= TRAVERS_MAXIMUM * hors_sujet else 1


if __name__ == "__main__":
    sys.exit(main())
