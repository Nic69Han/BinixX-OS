# Demander à la barre avec ses mots (à l'essai)

Dans [la barre qui s'agrandit](barre-vivante.md), on écrit ce qu'on veut comme on le dirait : « le son est trop fort », « je n'ai plus
internet », « ça rame ». BinixX OS **propose**, on **décide**, et on peut **annuler**.

1. La proposition apparaît au-dessus des résultats habituels, sous « BinixX propose ».
2. Un clic ou Entrée : une phrase dit ce qui va changer (« Passer le son de 60 % à 40 % ? »). Rien n'est encore fait.
3. On accepte : c'est fait, avec un bouton **Annuler** qui remet comme avant.

## Ce qu'elle sait faire

| Sujet | Demandes |
| --- | --- |
| Son | couper, monter, baisser, « je n'entends rien » |
| Écran | plus ou moins de lumière, couleurs sombres ou claires, texte plus grand ou normal |
| Barre des tâches | en bas ou en haut |
| Notifications | couper deux heures, remettre |
| Bluetooth | allumer, éteindre |
| Pannes | son, micro, Internet, imprimante, heure, disque plein, application bloquée, PC lent : elle cherche la cause, puis propose de la réparer ([le carnet](reparations.md)) |
| PC | photographier l'écran, [entourer un texte](entourer.md) pour le copier, mettre à jour, verrouiller, redémarrer, éteindre |

Pour tout le reste, elle ne propose rien et montre la recherche habituelle. Un mot seul (« excel ») reste une recherche. L'interrupteur et la
liste des derniers changements sont dans le Centre, **Paramètres**, **Barre des tâches**.

## Les garde-fous

Ceux de [ia-copilote.md](ia-copilote.md), au niveau 2 :
- **Le modèle désigne, il n'écrit pas.** Sa seule réponse possible est une action de la liste (`demandes.py`) ou rien. Un texte piégé ne peut
  donc rien lui faire faire d'autre, et rien de ce qui est tapé n'entre dans une commande.
- **Jamais sans un clic.** Les gestes sans question (verrouiller, photographier, ouvrir les mises à jour) ne changent aucun réglage ; pour
  redémarrer et éteindre, le bureau pose lui-même la question.
- **Annulable.** Chaque réglage changé garde sa valeur d'avant. Exception, dite avant : une impression retirée se relance du document.
- **Tout reste sur le PC** : pas d'Internet, pas de compte. Le journal (`~/.local/state/binixx/demandes.json`) garde ce qui a été fait,
  jamais ce qui a été tapé.

## Le moteur

`multilingual-e5-small` (licence MIT) transforme une phrase en nombres qui représentent son sens ; un petit classement appris sur les exemples
(`demandes.tsv`), aidé par l'exemple le plus proche, en déduit l'action. À la construction de l'image, il est figé à une révision, vérifié par empreinte et allégé (470 Mo
deviennent 65). Le calcul est en numpy, sans service permanent : il ne prend de la mémoire que pendant une recherche.

Mesures sur des demandes en français jamais vues par le modèle, avec deux cœurs :

| Moteur | Bonne action | Temps | Mémoire |
| --- | --- | --- | --- |
| Qwen3-1.7B, qui rédige | 21 sur 34 | 8,5 s | 2,5 Go |
| **multilingual-e5-small allégé et classement** | **81 sur 95** (78 en premier), 2 propositions inutiles sur 26 demandes hors sujet | 0,3 s puis 13 ms | environ 0,2 Go |

Les deux lignes n'ont pas été mesurées sur le même jeu : les 34 demandes de la première font partie des 121 de la seconde. Un modèle qui
discute pourra venir plus tard, au choix de l'utilisateur.

## Ajouter une demande

1. L'action dans `demandes.py` : son titre, ce qu'elle regarde avant (`PREPARER`), son geste et comment l'annuler (`GESTES`).
2. Six à dix phrases d'exemple variées dans `usr/share/binixx/comprendre/demandes.tsv`.
3. Deux ou trois phrases **différentes** dans `tests/image/comprendre/demandes.tsv`, qui mesurent la qualité à chaque image : le build échoue
   sous 80 % de demandes comprises, sous 78 % en premier, ou au-dessus de 12 % de propositions hors sujet.

Tests : `tests/image/centre/test_demandes.py`, `tests/themes/test_barre_vivante.py`, `93-barre-vivante.sh` dans l'image et dans la machine
virtuelle (captures `barre-propose`, `barre-question`, `barre-fait`).
