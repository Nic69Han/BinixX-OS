// BinixX OS : les comptes créés avant les espaces de bureau (docs/espaces.md) reçoivent leur bouton à côté du menu Démarrer, à leur
// prochaine ouverture de session. Plasma n'exécute ce script qu'une fois par compte : qui retire ensuite le bouton ne le revoit pas.
var barres = panels();
for (var i = 0; i < barres.length; i++) {
    var menu = barres[i].widgets("org.binixx.barre").concat(barres[i].widgets("org.kde.plasma.kickoff"))[0];
    if (!menu || barres[i].widgets("org.binixx.espaces").length > 0) {
        continue;
    }
    var place = menu.index + 1;
    var bouton = barres[i].addWidget("org.binixx.espaces");
    if (bouton) {
        bouton.index = place;
    }
}
