# shellcheck shell=bash
section "Barre qui s'agrandit (à l'essai)"
BARRE=/usr/share/plasma/plasmoids/org.binixx.barre
VIVANTE=/usr/libexec/binixx/binixx-barre-vivante
check "composant installé (métadonnées, panneau, colle Plasma)" bash -c \
    "test -s ${BARRE}/metadata.json && test -s ${BARRE}/contents/ui/main.qml && test -s ${BARRE}/contents/ui/Panneau.qml && test -s ${BARRE}/contents/ui/commandes.js"
check "outil binixx-barre-vivante exécutable" test -x "${VIVANTE}"
# Chaque module QML importé par le composant existe dans l'image : sans l'un d'eux, le logo de la barre resterait vide
manquants=""
for module in org/kde/layershell org/kde/plasma/plasmoid org/kde/plasma/core org/kde/plasma/plasma5support org/kde/kirigami; do
    test -s "/usr/lib64/qt6/qml/${module}/qmldir" || manquants+=" ${module}"
done
if [[ -z "${manquants}" ]]; then pass "modules QML du composant présents"; else fail "modules QML absents :${manquants}"; fi
# À l'essai : la disposition d'origine garde le menu de démarrage de KDE
check "les comptes neufs gardent le menu Démarrer habituel" bash -c \
    "! grep -q org.binixx.barre /usr/share/plasma/look-and-feel/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"
out="$("${VIVANTE}" chercher "$(printf '12*7,5' | od -An -tx1 | tr -d ' \n')" 2>&1 || true)"
if grep -q '12\*7,5 = 90' <<<"${out}"; then pass "« 12*7,5 » donne 90"; else fail "calcul : ${out:0:300}"; fi
out="$("${VIVANTE}" oui 2>&1 || true)"
if grep -q "Le bureau ne répond pas" <<<"${out}"; then pass "sans session de bureau : message clair"; else fail "binixx-barre-vivante oui sans session : ${out:0:200}"; fi

section "Demander à la barre avec ses mots"
check "modèle, mots et classement présents" bash -c "cd /usr/share/binixx/comprendre && test -s modele.npz && test -s mots.json && test -s classement.npz"
check "licence du modèle présente" grep -q "MIT License" /usr/share/licenses/multilingual-e5-small/LICENSE
if out="$(BINIXX_CENTRE=/usr/lib/binixx/centre python3 "${HERE}/comprendre/mesurer.py" --detail 2>&1)"; then pass "qualité mesurée : ${out%%$'\n'*}"; else fail "qualité insuffisante : ${out:0:1500}"; fi
out="$("${VIVANTE}" chercher "$(printf 'le son est trop fort' | od -An -tx1 | tr -d ' \n')" 2>&1 || true)"
if grep -q '"demande", "son_baisser", "question"' <<<"${out}" && ! grep -q 'son_monter' <<<"${out%%son_baisser*}"; then pass "« le son est trop fort » : baisser le son est proposé"; else fail "proposition absente : ${out:0:400}"; fi
manquants=""
for outil in wpctl nmcli bluetoothctl lpstat cancel spectacle kwriteconfig6 rfkill busctl; do command -v "${outil}" >/dev/null || manquants+=" ${outil}"; done
if [[ -z "${manquants}" ]]; then pass "outils des demandes présents"; else fail "outils absents :${manquants}"; fi
