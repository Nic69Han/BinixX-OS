# Essayer BinixX OS dans le navigateur

Un ordinateur prêté par GitHub ([Codespaces](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces), gratuit dans la limite
du quota du compte) démarre l'ISO d'essai, et son écran s'affiche dans un onglet.

1. Ouvrir le lien `https://codespaces.new/Nic69Han/BinixX-OS/tree/ccr-f9c97934-essai-en-ligne?devcontainer_path=.devcontainer%2Fessai%2Fdevcontainer.json`, puis
   « Create codespace ».
2. L'ISO se télécharge, puis l'écran s'ouvre. S'il ne s'ouvre pas : onglet « Ports », ligne « BinixX OS », icône du globe.
3. Installer, comme sur un vrai PC. Au redémarrage, BinixX OS démarre depuis le disque.
4. Ensuite, supprimer le codespace sur <https://github.com/codespaces> : arrêté, il occupe encore le quota de stockage.

- **Vitesse** : correcte si la machine donne l'accélération matérielle (`/dev/kvm`), très lente sinon ; le terminal le dit au démarrage.
- **Windows + Tab** est prise par l'ordinateur d'où l'on regarde : utiliser la planète dans la barre.
- **Mises à jour** : comme toute installation, celle-ci suit le canal `stable`. Une mise à jour remplace donc la version d'essai.
- **Recommencer** : `bash .devcontainer/essai/demarrer.sh --a-zero`.
- L'écran n'est visible que par le propriétaire du codespace, tant que le port reste « Private ».

## L'ISO d'essai

Actions → « Build installer ISO » → choisir la branche, cocher `build`. L'image est construite depuis la branche et mise dans l'ISO sans être
publiée ; l'artefact `binixx-iso-essai` est gardé 14 jours.
