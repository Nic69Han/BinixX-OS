# shellcheck shell=bash
# Entourer à l'écran (docs/entourer.md), dans la vraie session. run-vm-test.sh fait les gestes entre les deux phases :
#  - entourer-page : une page au texte connu est ouverte en plein écran ;
#  - entourer-copie : le texte entouré est dans le presse-papiers, et il ne reste aucune photo de l'écran.
entourer_session() {
    local uid ecran
    uid="$(id -u "${TEST_USER}")"
    ecran="$(find "/run/user/${uid}" -maxdepth 1 -name 'wayland-[0-9]*' ! -name '*.lock' -printf '%f\n' 2>/dev/null | sort | head -n 1)"
    runuser -u "${TEST_USER}" -- env XDG_RUNTIME_DIR="/run/user/${uid}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/${uid}/bus" \
        WAYLAND_DISPLAY="${ecran}" QT_QPA_PLATFORM=wayland "$@"
}

check_entourer_page() {
    section "Entourer à l'écran : la page de test"
    cat >/var/tmp/binixx-page.py <<'PYEOF'
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication(sys.argv)
page = QLabel("Facture numéro 2026-1187\n\nMontant à régler : 84,50 €\n\nPayez sur www.exemple-energie.fr\n\nMerci, à bientôt.")
page.setAlignment(Qt.AlignCenter)
page.setStyleSheet("background: #ffffff; color: #101828; font-size: 15pt;")
page.showFullScreen()
sys.exit(app.exec())
PYEOF
    chmod 0644 /var/tmp/binixx-page.py
    entourer_session wl-copy --clear || true
    if entourer_session systemd-run --user --quiet --collect --unit=binixx-page --setenv=WAYLAND_DISPLAY="$(entourer_session printenv WAYLAND_DISPLAY)" \
        --setenv=QT_QPA_PLATFORM=wayland python3 /var/tmp/binixx-page.py && sleep 5 && entourer_session systemctl --user is-active --quiet binixx-page; then
        pass "page ouverte"
    else
        fail "page de test : $(entourer_session systemctl --user status binixx-page 2>&1 | tail -n 5)"
    fi
}
register_check entourer-page check_entourer_page

check_entourer_copie() {
    section "Entourer à l'écran : le texte est copié"
    local out uid
    uid="$(id -u "${TEST_USER}")"
    out="$(entourer_session timeout 10 wl-paste --no-newline 2>&1)" || true
    if grep -q "2026-1187" <<<"${out}" && grep -q "84,50" <<<"${out}"; then
        pass "entouré à la souris, lu et copié : ${out//$'\n'/ / }"
    else
        fail "presse-papiers : « ${out:0:400} » ; $(pgrep -af binixx-entourer || echo "outil fermé") ; $(journalctl -b --no-pager -o cat 2>/dev/null | grep -i 'entourer\|spectacle' | tail -n 6)"
    fi
    if pgrep -f libexec/binixx/binixx-entourer >/dev/null; then fail "la fenêtre est restée ouverte"; else pass "la fenêtre s'est refermée"; fi
    if compgen -G "/run/user/${uid}/binixx-entourer-*" >/dev/null; then fail "photo de l'écran restée sur le PC"; else pass "aucune photo de l'écran n'est gardée"; fi
    entourer_session systemctl --user stop binixx-page 2>/dev/null || true
    rm -f /var/tmp/binixx-page.py
}
register_check entourer-copie check_entourer_copie
