# BinixX OS : règles de développement

Elles valent pour tout développement : application, fenêtre, pop-up, barre, menu, notification.

## Pas d'explications

Une action se comprend d'elle-même. S'il faut l'expliquer, c'est l'action qu'on refait, pas une phrase qu'on ajoute.

- Une icône, un titre court, un bouton qui dit ce qu'il fait (« Installer », « Revenir en arrière »). Rien d'autre.
- Pas de phrase d'introduction, de sous-titre, de « bon à savoir », d'info-bulle ni de message de réussite quand le résultat se voit.
- Un choix visuel se montre en images, côte à côte.
- Ce qui ne peut pas servir est masqué ou grisé, pas commenté.

Restent affichés, en quelques mots : un état (« ✓ À jour », « 8 Go conseillés »), une erreur, et ce qu'on perd **avant** un geste sans retour.

`tests/image/centre/test_sans_explications.py` le vérifie sur toutes les pages. Les explications vont dans `docs/` ; les mots utiles à la
recherche, dans les mots-clés.

## Le public

Des gens qui viennent de Windows : leur vocabulaire, des icônes qui parlent, aucun nom technique (moteur, format, projet) à l'écran.
