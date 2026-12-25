# Un site en application

La banque, les impôts, la caisse, le logiciel de gestion : beaucoup de logiciels sont aujourd'hui des sites. **Installer des applications →
Ajouter un site** : une adresse, un nom, et le site est dans le menu, avec sa propre fenêtre et sa propre icône, comme Teams ou Outlook.

- **Retirer** l'enlève du menu ; le compte sur le site n'est pas touché.
- **Rien n'est demandé à Internet** au moment de l'ajout : l'icône est dessinée sur le PC, avec l'initiale du nom.
- Seules les adresses `http` et `https` sont acceptées, sans mot de passe dedans.
- C'est propre à chaque compte : aucun droit d'administrateur.

## Comment c'est fait

`binixx_centre/sites.py` écrit un lanceur `binixx-site-….desktop` dans `~/.local/share/applications` et l'icône dans
`~/.local/share/binixx/sites`. Il ouvre l'adresse par `/usr/libexec/binixx/binixx-webapp` (Chromium, sans barre d'adresse ; à défaut, le
navigateur). Tout caractère qui aurait un sens dans un lanceur ou un shell est codé dans l'adresse.

**Limite** : toutes ces applications partagent la même session de Chromium ; on ne peut pas ouvrir deux comptes différents d'un même site.

Tests : `tests/image/centre/test_sites.py`, `95-sites.sh` dans l'image et dans la machine virtuelle.
