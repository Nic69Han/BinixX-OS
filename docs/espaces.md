# Espaces de bureau

**Windows + Tab**, ou la petite planète dans la barre : le bureau s'éloigne et devient une planète. Chaque espace y a son lieu, avec son nom et
les applications qui y sont ouvertes. On clique, la planète tourne, on y est.

- **Travail**, **Maison** et **Jeux** sont proposés ; ils n'existent qu'une fois choisis. « Nouvel espace » demande un nom.
- **Déplacer une fenêtre** : glisser son icône vers un autre espace. Un clic sur l'icône ouvre l'espace et la fenêtre.
- **Renommer, retirer** : le crayon et la croix, au survol. Les fenêtres d'un espace retiré passent dans un autre, rien ne se ferme. « Accueil » reste.
- Le fond d'écran [Horizon](horizon.md) montre le lieu où l'on est, et la barre son nom dès qu'il y a deux espaces.

| Touche | Effet |
| --- | --- |
| Windows + Tab | Ouvrir ou fermer la planète |
| Flèches, Tab, Entrée | Choisir un espace ; 1 à 8 pour y aller directement |
| F2, Suppr | Renommer, retirer l'espace choisi |
| Windows + Ctrl + D | Nouvel espace |
| Windows + Ctrl + ← → | Espace voisin |

Au pavé tactile : pincer à quatre doigts. Sur le bouton de la barre : la molette passe d'un espace à l'autre.

Ce sont les touches de Windows 11. KDE donne d'office Windows + Tab au passage d'une fenêtre à l'autre, comme Alt + Tab : à l'ouverture de
session, `binixx-raccourcis ceder` la donne aux espaces. Alt + Tab ne change pas, et qui rend la touche à KDE dans ses réglages la garde.

## Comment c'est fait

Les espaces sont les bureaux virtuels de KWin : tout ce qui les connaît déjà continue de marcher.

| Fichier | Rôle |
| --- | --- |
| `usr/share/kwin/effects/binixx-espaces/contents/ui/Planete.qml` | Le dessin, la souris, le clavier |
| `usr/share/kwin/effects/binixx-espaces/contents/ui/main.qml` | Le lien avec KWin : espaces, fenêtres, touches, gestes |
| `usr/share/kwin/effects/binixx-espaces/contents/ui/espaces.js` | Les noms, les lieux, les espaces proposés (partagé avec la barre et le fond d'écran) |
| `usr/share/plasma/plasmoids/org.binixx.espaces/` | Le bouton de la barre |
| `usr/share/plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_espaces.js` | Le bouton, ajouté une fois aux comptes existants |
| `branding/espaces.py` | Les lieux, de jour et de nuit |

Le lieu vient du nom (« Travail » : la ville, « École » : le phare, « Projet Dupont » : la grue), sinon c'est le premier libre. Huit espaces au plus.
Sans animations dans les réglages du système, la planète s'affiche d'un coup. En contraste élevé : fond noir et contours blancs.

Tests : `tests/themes/test_espaces.py`, `97-espaces.sh` dans l'image et dans la machine virtuelle, où « Travail » est créé, quitté, puis retiré au
clavier (captures `espaces-planete`, `espaces-travail`, `espaces-deux`).
