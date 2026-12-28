// Disposition par défaut du bureau BinixX OS, appliquée à la première ouverture de session
// (thèmes BinixX OS et BinixX OS sombre). Une barre des tâches en haut de l'écran, en pilule
// centrée, avec de gauche à droite le menu de démarrage, les applications épinglées et
// ouvertes, la zone de notification, l'horloge et le bouton « Afficher le bureau ».
//
// Adapté du modèle upstream org.kde.plasma.desktop.defaultPanel (plasma-desktop, GPL-2.0-or-later).
// API de script : https://develop.kde.org/docs/plasma/scripting/

var panel = new Panel
panel.location = "top"
// Barre flottante aux coins arrondis, comme Zorin OS 18 et Windows 11 : détachée du bord,
// elle s'y colle d'elle-même quand une fenêtre est agrandie
panel.floating = true
// Pilule « verre fumé » : la barre prend la largeur de son contenu, centrée, au lieu de toute la
// largeur de l'écran (fond dessiné par le thème Plasma, build_files/verre_plasma.py)
panel.lengthMode = "fit"
panel.alignment = "center"

// Même hauteur que le panneau Plasma par défaut (≈ 46 px à l'échelle 100 %),
// arrondie à un nombre pair car le réglage de taille n'affiche que des valeurs paires
panel.height = 2 * Math.ceil(gridUnit * 2.5 / 2)

// Menu de démarrage (Kickoff), ouvert aussi par la touche Windows, avec le logo BinixX OS.
// « Toutes les applications » et les catégories en grille d'icônes, comme le menu Démarrer de Windows 11 (les favoris le sont déjà).
var kickoff = panel.addWidget("org.kde.plasma.kickoff")
kickoff.currentConfigGroup = ["General"]
kickoff.writeConfig("icon", "binixx")
kickoff.writeConfig("applicationsDisplay", 0)

// Les espaces de bureau autour de la planète (docs/espaces.md), à la place du bouton « Vue des tâches » de Windows
panel.addWidget("org.binixx.espaces")

// Barre des tâches à icônes, avec les applications épinglées
var tasks = panel.addWidget("org.kde.plasma.icontasks")
tasks.currentConfigGroup = ["General"]
tasks.writeConfig("launchers", [
    "preferred://browser",
    "applications:org.kde.dolphin.desktop",
    "applications:org.mozilla.thunderbird_esr.desktop",
    "applications:org.onlyoffice.desktopeditors.desktop"
])

panel.addWidget("org.kde.plasma.marginsseparator")

// Méthode de saisie pour les langues qui en ont besoin (liste reprise du modèle upstream)
var langIds = ["as", "bn", "bo", "brx", "doi", "gu", "hi", "ja", "kn", "ko", "kok", "ks",
               "lep", "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "si",
               "ta", "te", "th", "ur", "vi", "zh_CN", "zh_TW"]
if (langIds.indexOf(languageId) != -1) {
    panel.addWidget("org.kde.plasma.kimpanel")
}

panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")
panel.addWidget("org.kde.plasma.showdesktop")

// Fond d'écran vivant « Horizon » (docs/horizon.md) : le marcheur avance avec l'heure, le ciel suit. L'image fixe BinixX est
// réglée aussi : c'est elle qu'on retrouve en choisissant « Image » dans les réglages du fond d'écran.
var desktopsArray = desktopsForActivity(currentActivity())
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.binixx.horizon"
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"]
    desktopsArray[j].writeConfig("Image", "file:///usr/share/wallpapers/BinixX/")
}
