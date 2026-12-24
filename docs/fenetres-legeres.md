# Fenêtres légères

Étape 2 d'« Horizon » : moins de traits et de cadres, quatre coins arrondis, plus d'espace. Tout est dessiné par
`build_files/fenetres_legeres.py`, appelé par `variantes-themes.py` et `build.sh` à la construction de l'image.

## Ce qui change

| | Avant | Maintenant |
| --- | --- | --- |
| Barre de titre | d'un autre gris que la fenêtre, translucide | la même surface que la fenêtre, sans séparation |
| Coins | 6 px | 12 px, en haut et en bas |
| Ombre | courte | large et douce, plus légère sur les fenêtres inactives |
| Boutons de la fenêtre | carrés collés | pastille arrondie au survol, rouge pour fermer |
| Listes de fichiers | fond gris | blanc en Aube, bleu nuit en Nuit |
| Ligne choisie | bloc gris carré | arrondie, teintée de bleu |
| Boutons, champs, onglets | bords tracés | surfaces arrondies sans trait ; le champ actif a un contour bleu |
| Menus | lisibles seulement avec le flou | pleins sans flou, verre dépoli avec ; lignes plus hautes |

Les couleurs sont dans `PALETTES`. Les schémas `BinixXClair` et `BinixXSombre` reçoivent les mêmes surfaces : le Centre BinixX et les
applications GTK s'accordent aux autres. Le contraste élevé ne change pas (Breeze).

## Pourquoi des fenêtres pleines

La barre de titre était en verre fumé. Elle ne pouvait pas avoir la teinte du contenu, qui est plein : une séparation se voyait toujours.
Le verre reste sur la barre des tâches, le menu de démarrage, les notifications, et les menus des applications quand le flou est actif.

## Limites

- Les coins ne dépassent pas 12 px : KWin (Aurorae) ne coupe pas le contenu des applications, qui dépasserait d'un coin plus rond. Il
  faudrait une décoration compilée.
- Firefox, Chrome et les logiciels Windows gardent leur propre intérieur ; seul leur cadre change, quand ils utilisent celui du système.
- Une application déjà ouverte garde l'ancien style jusqu'à son prochain lancement.

## Vérifications

- `tests/themes/test_fenetres_legeres.py` : morceaux du cadre, contenu qui tient dans l'arrondi, contraste d'au moins 7:1 sur les
  surfaces, menus pleins sans flou ;
- `tests/image/checks.d/82-theme-windows-11.sh` : même teinte pour le cadre, l'intérieur et le schéma de couleurs ;
- `tests/vm/checks.d/82-theme-windows-11.sh` : captures d'Aube et de Nuit.
