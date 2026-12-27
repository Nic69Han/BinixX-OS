# Entourer à l'écran (à l'essai)

**Windows + Maj + T**, ou le bouton à droite dans [la barre qui s'agrandit](barre-vivante.md) : l'écran se fige, on entoure quelque chose à la
souris, et BinixX OS propose quoi en faire.

- **Copier le texte** : même s'il est dans une image, une vidéo en pause ou un message d'erreur qu'on ne peut pas sélectionner.
- **Ouvrir le site** ou **écrire à l'adresse** qui s'y trouve. Le vrai nom du site est affiché avant de cliquer.
- **Copier l'image**, ou **l'enregistrer** dans Images, « Captures d'écran ».
- **Chercher sur Internet** : Firefox cherche ce texte avec le moteur que vous y avez choisi.

Pas d'explications à l'écran : une croix pour quitter, puis seulement les boutons, et « Pas de texte ici » quand il n'y en a pas. Au clavier : Entrée prend tout l'écran, puis choisit le premier bouton ; les flèches passent aux suivants ; Échap revient, puis quitte.
Le geste s'ajoute à ceux qui existent : Windows + Maj + S et Impr. écran ne changent pas. Windows + Maj + T est la touche de
« l'Extracteur de texte » de Windows.

## Ce qui reste sur le PC

Tout, sauf si l'on choisit « Chercher sur Internet », « Ouvrir » ou « Écrire à ». La lecture se fait sur le PC, sans carte graphique et sans
connexion, en une seconde environ. La photo de l'écran est gardée en mémoire, dans un dossier que seul l'utilisateur peut lire, et effacée à la
fermeture. Le texte lu n'est qu'un texte : rien de ce qui est écrit à l'écran ne peut déclencher une action.

## Comment c'est fait

| Fichier | Rôle |
| --- | --- |
| `usr/lib/binixx/centre/binixx_centre/entourer.py` | Les commandes, le texte lu, les sites et adresses trouvés, le presse-papiers |
| `usr/lib/binixx/centre/binixx_centre/entourer_fenetre.py` | La fenêtre : la photo, le tracé, les boutons |
| `usr/share/applications/binixx-entourer.desktop`, `etc/xdg/kglobalshortcutsrc` | Le lanceur et la touche |

- **La photo** : Spectacle (KDE), que le bureau autorise à photographier l'écran sans demander à chaque fois. Tous les écrans sont pris ; la fenêtre
  montre le sien.
- **La lecture** : Tesseract (Apache-2.0), en français et en anglais. L'image est d'abord mise en gris, en foncé sur clair, et agrandie trois
  fois. Les mots dont il n'est pas sûr sont écartés.
- **Le presse-papiers** : `wl-copy`, qui garde la copie après la fermeture de la fenêtre.

Limites : l'écriture à la main et les textes très stylisés sont mal lus ; les autres langues ne sont pas installées.

Tests : `tests/image/centre/test_entourer.py`, `96-entourer.sh` dans l'image (lecture réelle, en clair et en sombre) et dans la machine
virtuelle, où une page est entourée à la souris puis relue dans le presse-papiers (captures `entourer-trace`, `entourer-choix`).
En ligne de commande : `/usr/libexec/binixx/binixx-entourer --lire IMAGE`.
