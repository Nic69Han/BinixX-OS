# shellcheck shell=bash
section "Fond d'écran vivant « Horizon »"
HORIZON=/usr/share/plasma/wallpapers/org.binixx.horizon
check "fond Horizon installé (métadonnées, scène, calques)" bash -c \
    "test -s ${HORIZON}/metadata.json && test -s ${HORIZON}/contents/ui/main.qml && test -s ${HORIZON}/contents/ui/Scene.qml && test -s ${HORIZON}/contents/images/marcheur.png"
check "fond Horizon posé sur les nouveaux comptes" \
    grep -q 'wallpaperPlugin = "org.binixx.horizon"' /usr/share/plasma/look-and-feel/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js
check "fond Horizon proposé une fois aux comptes restés sur le fond BinixX" \
    grep -q 'org.binixx.horizon' /usr/share/plasma/shells/org.kde.plasma.desktop/contents/updates/binixx_horizon.js
