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
- **à l'usage**, la barre qui s'agrandit et Windows + S renomment aussi les Flatpak (Okular, Gwenview, KCalc…).

**Limite** : dans le menu Démarrer de KDE, les Flatpak gardent leur nom d'origine (« Okular »), car leurs lanceurs viennent de Flathub et
changent avec leurs mises à jour. Le titre des fenêtres est aussi celui de l'application.

Tests : `tests/image/centre/test_noms.py`, `94-noms.sh` dans l'image et dans la machine virtuelle.
