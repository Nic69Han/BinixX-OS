# shellcheck shell=bash
section "Entourer à l'écran (Windows + Maj + T)"
check "outil binixx-entourer exécutable" test -x /usr/libexec/binixx/binixx-entourer
check "lanceur valide" desktop-file-validate /usr/share/applications/binixx-entourer.desktop
check "touche fournie par l'image" grep -qx '_launch=Meta+Shift+T' /etc/xdg/kglobalshortcutsrc
check "le lanceur déclare la même touche" grep -qx 'X-KDE-Shortcuts=Meta+Shift+T' /usr/share/applications/binixx-entourer.desktop
check "icône du lanceur présente" bash -c 'find /usr/share/icons/breeze -name "edit-select-lasso.*" | grep -q .'
check "photo de l'écran, lecture, presse-papiers, dossier Images" bash -c 'command -v spectacle && command -v tesseract && command -v wl-copy && command -v xdg-user-dir'
check "lecture du français et de l'anglais" bash -c 'langues="$(tesseract --list-langs 2>&1)" && grep -qx fra <<<"${langues}" && grep -qx eng <<<"${langues}"'
# Les options de Spectacle dont l'outil dépend : si l'une disparaît, plus rien n'est photographié
aide_spectacle="$(QT_QPA_PLATFORM=offscreen spectacle --help 2>&1 || true)"
manquantes=""
for option in --background --nonotify --fullscreen --output; do grep -q -- "${option}" <<<"${aide_spectacle}" || manquantes+=" ${option}"; done
if [[ -z "${manquantes}" ]]; then pass "options de Spectacle présentes"; else fail "options de Spectacle absentes :${manquantes} ; ${aide_spectacle:0:300}"; fi
# La vraie lecture, en clair et en sombre, à la taille du texte d'une fenêtre
for couleurs in "#ffffff #101828" "#1e1f29 #f2f4fa"; do
    image="$(mktemp --suffix=.png)"
    # shellcheck disable=SC2086  # deux couleurs
    QT_QPA_PLATFORM=offscreen python3 - "${image}" ${couleurs} <<'PYEOF'
import sys
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter
app = QGuiApplication([])
image = QImage(620, 120, QImage.Format_RGB32)
image.fill(QColor(sys.argv[2]))
peintre = QPainter(image)
peintre.setPen(QColor(sys.argv[3]))
peintre.setFont(QFont("Inter", 10))
peintre.drawText(20, 40, "Facture n° 2026-1187 : 84,50 € à régler avant le 15 janvier")
peintre.drawText(20, 80, "Merci de votre fidélité, à bientôt.")
peintre.end()
image.save(sys.argv[1])
PYEOF
    out="$(/usr/libexec/binixx/binixx-entourer --lire "${image}" 2>&1 || true)"
    if grep -q "2026-1187" <<<"${out}" && grep -q "84,50" <<<"${out}" && grep -q "fidélité, à bientôt" <<<"${out}"; then
        pass "texte lu sur fond ${couleurs%% *}"
    else
        fail "texte mal lu sur fond ${couleurs%% *} : ${out:0:400}"
    fi
    rm -f "${image}"
done
# Les tests du texte, des liens et de la fenêtre
if out="$(BINIXX_CENTRE=/usr/lib/binixx/centre QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s /tests/centre -p 'test_entourer.py' 2>&1)"; then
    pass "entourer : tests (${out##*$'\n'})"
else
    fail "entourer : tests ; ${out: -900}"
fi
