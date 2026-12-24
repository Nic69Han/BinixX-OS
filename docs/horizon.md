# Horizon, le fond d'écran vivant

Le marcheur du fond BinixX avance sur l'horizon **avec l'heure** : à gauche au petit matin, au sommet à midi, à droite le soir. Il
marche vers le soleil le jour, vers la lune la nuit. Le ciel passe de l'aube au plein jour, puis au crépuscule et à la nuit étoilée.

- **La saison compte** : l'hiver, la nuit tombe vers 17 h, l'été vers 22 h. Le lever et le coucher sont calculés sur le PC d'après la
  date et le fuseau horaire, pour la latitude de la France, à une vingtaine de minutes près. Aucune localisation, aucun réseau.
- **Presque gratuit pour la batterie** : la scène est un empilement d'images déjà prêtes, dont seules la place, la couleur et la
  transparence changent, une fois par minute. Aucune animation ne tourne entre deux.
- **Tous les écrans** : large, très large ou à la verticale.

## Le changer

Clic droit sur le bureau, **Configurer le bureau et le fond d'écran** :
- « Moment » : suivre l'heure, ou garder toujours l'aube, le jour, le soir ou la nuit ;
- « Type de fond d'écran » : **Image** pour retrouver le fond fixe BinixX, ou mettre une photo.

## Qui le reçoit

- Les **nouveaux comptes**, d'office (disposition du bureau `org.binixx.desktop`).
- Les **comptes existants** restés sur le fond BinixX d'origine, à leur prochaine ouverture de session, une seule fois
  (`plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_horizon.js`). Une photo choisie par l'utilisateur n'est jamais
  remplacée.
- **Pas encore** : l'écran de verrouillage et l'écran de connexion gardent l'image fixe. Un deuxième écran branché plus tard aussi :
  Plasma lui donne toujours une image ; on choisit alors « Horizon BinixX » pour lui.

Le thème clair ou sombre reste celui de la bascule Aube / Nuit de KDE, réglée dans le Centre. Le fond ne le change pas : les deux suivent
le soleil chacun de leur côté, et peuvent différer de quelques minutes.

## Comment c'est fait

| Fichier (`usr/share/plasma/wallpapers/org.binixx.horizon`) | Rôle |
| --- | --- |
| `contents/ui/ciel.js` | De l'heure au ciel : lever et coucher, couleurs, place du marcheur |
| `contents/ui/Scene.qml` | La scène en calques, sans rien de propre à Plasma (testée seule) |
| `contents/ui/main.qml`, `config.qml` | Le greffon de Plasma : l'horloge et le réglage « Moment » |
| `contents/images/` | Les calques, dessinés par `branding/horizon.py` avec les outils du fond fixe ; aucune image tierce |

Tests : `tests/themes/test_horizon.py` (saisons, continuité minute par minute, pieds posés sur le sol sur quatre formats d'écran),
`tests/branding/test_horizon_images.py`, `92-horizon.sh` dans l'image et dans la machine virtuelle.
