# Le carnet de réparations (à l'essai)

On dit ce qui ne va pas à [la barre](barre-ia.md) ; elle cherche la cause sur le PC, propose la réparation, et vérifie ensuite que la panne a
disparu. Le savoir est dans un carnet relu et testé (`binixx_centre/reparations.py`), pas dans le modèle : il reconnaît le problème, il
n'invente jamais une réparation.

| On dit | Cause cherchée | Réparation |
| --- | --- | --- |
| Je n'entends rien | les services du son ne tournent plus | les relancer |
| On ne m'entend pas | son arrêté ; micro coupé ou presque à zéro | relancer ; rallumer le micro (annulable) |
| Plus d'Internet | réseau entier éteint | le rallumer |
| L'imprimante n'imprime pas | imprimante en pause | la remettre en marche |
| L'heure est fausse | mise à l'heure automatique arrêtée | la remettre (mot de passe de l'administrateur) |
| Le disque est plein | plus de 0,1 Go dans la corbeille | la vider, après avoir dit que c'est définitif |
| Une application est bloquée | | choisir la fenêtre à fermer |

Aucune cause trouvée : la barre ouvre le bon réglage, comme avant.

## Ajouter une réparation

1. Une `Cause` dans `CAUSES` : comment la **constater** (jamais la supposer), la phrase, le bouton, le geste. Dans l'ordre où chercher.
2. Le geste dans `GESTES`. Il relit l'état du PC et ne se dit réussi que si la cause a disparu.
3. La panne dans `tests/image/centre/test_reparations.py` (faux PC) **et** dans `tests/vm/checks.d/94-reparations.sh`, qui la provoque sur un
   vrai système. Une réparation qui n'y est pas réparée n'entre pas dans le carnet.

## D'où viennent les priorités

Titres et nombres de vues de 1,26 million de questions publiques : archives Stack Exchange d'avril 2024 (Ask Ubuntu, Unix & Linux, Super User ;
CC BY-SA), forums de Zorin, Fedora, KDE, Manjaro, EndeavourOS, Garuda, Framework, Ubuntu et Universal Blue, et le forum francophone Fedora-fr.
558 000 parlent d'un problème de particulier. Les plus fréquents : Wi-Fi et Internet, clés USB et disques, fichiers, applications, mises à jour.
Aucun texte ni nom d'auteur n'est repris ici. Les forums qui refusent la lecture automatique ont été laissés de côté.
