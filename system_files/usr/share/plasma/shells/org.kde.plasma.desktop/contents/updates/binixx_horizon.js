// BinixX OS : les comptes créés avant le fond d'écran vivant « Horizon » (docs/horizon.md) le reçoivent à leur prochaine ouverture
// de session. Plasma n'exécute ce script qu'une fois par compte : qui remet ensuite une image la garde.
// Seuls les bureaux restés sur le fond BinixX d'origine changent ; une photo choisie par l'utilisateur n'est jamais remplacée.
var bureaux = desktops();
for (var i = 0; i < bureaux.length; i++) {
    var bureau = bureaux[i];
    if (bureau.wallpaperPlugin !== "org.kde.image") {
        continue;
    }
    bureau.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    var image = String(bureau.readConfig("Image", ""));
    if (/^(file:\/\/)?\/usr\/share\/wallpapers\/BinixX(\/|$)/.test(image)) {
        bureau.wallpaperPlugin = "org.binixx.horizon";
    }
}
