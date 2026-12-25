# La barre qui s'agrandit (à l'essai)

Un clic sur le logo BinixX, ou la touche **Windows**, et la petite barre s'ouvre en grand :
- vos **applications** (« Tout voir » pour les avoir toutes) et vos **derniers fichiers** ;
- une **recherche** : une application, un réglage (« wifi »), un logiciel que vous aviez sous Windows (« word »), un fichier ;
- un **calcul** : « 12*7,5 » donne 90, Entrée copie le résultat ;
- une **demande** avec vos mots, « le son est trop fort » : BinixX propose, vous décidez ([barre-ia.md](barre-ia.md)) ;
- **Verrouiller, Redémarrer, Éteindre**.

Échap, ou un clic à côté, la referme.

## L'essayer, revenir en arrière

Centre BinixX, **Paramètres**, **Barre des tâches**, « La barre qui s'agrandit » : **Essayer**, puis **Revenir au menu habituel**. Elle
prend la place du menu Démarrer ; le reste de la barre ne change pas. Rien ne change pour qui ne l'active pas, y compris sur un compte
neuf. En ligne de commande : `/usr/libexec/binixx/binixx-barre-vivante oui | non | etat`.

Pendant l'essai, le contenu de la grille est la liste de départ de BinixX OS : les favoris ajoutés au menu habituel n'y sont pas encore.

## Comment c'est fait

| Fichier | Rôle |
| --- | --- |
| `usr/share/plasma/plasmoids/org.binixx.barre/contents/ui/Panneau.qml` | Le dessin, la souris et le clavier, sans rien de propre à Plasma (testé seul) |
| `…/ui/main.qml` | Le composant de Plasma : le logo, la touche Windows, les couleurs de l'ambiance, la surface plein écran |
| `…/ui/commandes.js` | Les seules commandes que le composant peut lancer |
| `usr/lib/binixx/centre/binixx_centre/barre_vivante.py` | Ce qu'elle montre et ce qu'elle ouvre ; l'échange avec le menu Démarrer |

- **La recherche est celle de Windows + S** (`recherche.py`) : mêmes résultats aux deux endroits.
- **Rien de tapé n'est exécuté** : Plasma passe les commandes de ses composants à un shell ; le texte et les actions y voyagent donc en
  hexadécimal. Le calcul n'accepte que des nombres et des opérations. Seuls les genres d'actions de la recherche unique s'ouvrent.
- **Une surface transparente au-dessus des fenêtres** (module `org.kde.layershell`), affichée seulement pendant l'ouverture : la
  plaque peut ainsi grandir depuis la barre sans déplacer les fenêtres.
- **L'échange ne laisse jamais la barre sans menu** : le nouveau est ajouté avant que l'ancien soit retiré.

Tests : `tests/image/centre/test_barre_vivante.py`, `tests/themes/test_barre_vivante.py`, `93-barre-vivante.sh` dans l'image et dans la
machine virtuelle, où la touche Windows l'ouvre pour de vrai (captures `barre-ouverte`, `barre-recherche`, `barre-menu-habituel`).
