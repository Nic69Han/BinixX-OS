# shellcheck shell=bash
section "Espaces de bureau"
ESPACES=/usr/share/kwin/effects/binixx-espaces
check "la planète installée (métadonnées, dessin, lieux)" bash -c \
    "test -s ${ESPACES}/metadata.json && test -s ${ESPACES}/contents/ui/main.qml && test -s ${ESPACES}/contents/ui/Planete.qml && test -s ${ESPACES}/contents/images/ville-jour.svg"
check "bouton des espaces installé" test -s /usr/share/plasma/plasmoids/org.binixx.espaces/contents/ui/main.qml
check "bouton des espaces dans la barre des nouveaux comptes" \
    grep -q 'addWidget("org.binixx.espaces")' /usr/share/plasma/look-and-feel/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js
check "bouton des espaces ajouté une fois aux comptes existants" test -s /usr/share/plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_espaces.js
check "espaces sur une seule rangée" bash -c '[[ "$(kreadconfig6 --file /etc/xdg/kwinrc --group Desktops --key Rows)" == 1 ]]'
check "lanceur des espaces valide" desktop-file-validate /usr/share/applications/binixx-espaces.desktop
check "touche Meta+Tab fournie par l'image" grep -q '^_launch=Meta+Tab$' /etc/xdg/kglobalshortcutsrc
check "Windows + Tab donnée aux espaces à l'ouverture de session" grep -q 'binixx-raccourcis ceder' /etc/xdg/autostart/binixx-touches.desktop
check "module de Plasma pour les espaces présent" bash -c 'compgen -G "/usr/lib64/qt6/qml/org/kde/taskmanager/qmldir"'
