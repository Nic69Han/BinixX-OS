# Des noms que tout le monde comprend

Quelqu'un qui vient de Windows ne sait pas ce qu'est « Dolphin », « Okular » ou « Discover ». BinixX OS nomme donc les applications
fournies par ce qu'elles font :

| On voit | L'application |
| --- | --- |
| Fichiers | Dolphin |
| Boutique | Discover |
| Lecteur PDF | Okular |
| Scanner | Skanpage |
| Capture d'écran | Spectacle |
| Photos | Gwenview |
| Lecteur vidéo | Haruna |
| Calculatrice, Archives ZIP, Bloc-notes, Éditeur de texte, Terminal | KCalc, Ark, KWrite, Kate, Konsole |
| Bureau à distance, Sauvegardes | Remmina, Déjà Dup |

Les marques connues (Firefox, Thunderbird, ONLYOFFICE) gardent leur nom. **Le vrai nom reste trouvable** : taper « dolphin » donne
« Fichiers ». Les noms existent en français et en anglais ; les autres langues gardent ceux d'origine.

## Comment c'est fait

Une seule liste, `usr/share/binixx/noms/noms.tsv`, lue par `binixx_centre/noms.py` :
- **à la construction** (`build_files/modules.d/52-noms.sh`), les lanceurs de l'image sont renommés : menu Démarrer, barre, bureau ;
- **dans la session** (`binixx-noms`, lancé avec les icônes par `binixx-plaques.service`), chaque Flatpak de la liste reçoit une copie
  renommée de son lanceur dans `~/.local/share/applications`, que KDE lit avant celui de Flathub. Elle suit les mises à jour et disparaît
  quand l'application est désinstallée. Un raccourci que l'utilisateur a créé ou modifié n'est jamais touché ;
- **à l'usage**, la barre qui s'agrandit et Windows + S renomment aussi à l'affichage, sans attendre cette copie.

**Limite** : le titre des fenêtres reste celui de l'application.

Tests : `tests/image/centre/test_noms.py`, `94-noms.sh` dans l'image et dans la machine virtuelle.
