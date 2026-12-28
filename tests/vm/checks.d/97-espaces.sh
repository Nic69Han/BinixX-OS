# shellcheck shell=bash
# Espaces de bureau (docs/espaces.md) dans la vraie session. run-vm-test.sh fait les gestes au clavier entre les phases :
#  - base : l'effet est chargé par KWin, le bouton est dans la barre, il n'y a qu'un espace ;
#  - espaces-travail : « Travail » vient d'être créé sur la planète, et on y est ;
#  - espaces-fin : revenu à « Accueil », « Travail » est retiré.
espaces_kwin() {
    local uid
    uid="$(id -u "${TEST_USER}")"
    runuser -u "${TEST_USER}" -- env XDG_RUNTIME_DIR="/run/user/${uid}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/${uid}/bus" busctl --user "$@"
}
espaces_etat() { # « nom|nom » puis le nom de l'espace où l'on est
    { espaces_kwin --json=short get-property org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager desktops
      espaces_kwin --json=short get-property org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager current; } 2>/dev/null |
        python3 -c 'import json, sys
espaces, ici = (json.loads(ligne)["data"] for ligne in sys.stdin)
print("|".join(e[2] for e in espaces), "/", next(e[2] for e in espaces if e[1] == ici))'
}
espaces_erreurs() {
    local lignes
    lignes="$(journalctl -b --no-pager -o cat 2>/dev/null | grep -E 'binixx-espaces|org\.binixx\.(espaces|horizon)' | grep -E 'Error|error|not a type|not installed|Cannot|Unable' | sort -u | head -n 8)" || true
    if [[ -z "${lignes}" ]]; then pass "aucune erreur dans le journal"; else fail "erreurs : ${lignes}"; fi
}

check_espaces_base() {
    section "Espaces de bureau"
    local out
    if wait_for 90 espaces_kwin status org.kde.KWin; then pass "KWin répond"; else fail "KWin ne répond pas"; fi
    out="$(espaces_kwin call org.kde.KWin /Effects org.kde.kwin.Effects isEffectLoaded s binixx-espaces 2>&1)" || true
    if [[ "${out}" == "b true" ]]; then pass "la planète est prête"; else fail "effet binixx-espaces : ${out}"; fi
    if grep -qs '^plugin=org.binixx.espaces$' "$(getent passwd "${TEST_USER}" | cut -d: -f6)/.config/plasma-org.kde.plasma.desktop-appletsrc"; then
        pass "le bouton est dans la barre"
    else
        fail "bouton des espaces absent de la barre"
    fi
    espaces_erreurs
}
register_check base check_espaces_base

check_espaces_travail() {
    section "Espaces de bureau : « Travail » créé sur la planète"
    local out
    out="$(espaces_etat)" || true
    if [[ "${out}" == *"|Travail / Travail" ]]; then pass "créé, et on y est : ${out}"; else fail "espaces : « ${out} »"; fi
    espaces_erreurs
}
register_check espaces-travail check_espaces_travail

check_espaces_fin() {
    section "Espaces de bureau : « Travail » retiré"
    local out
    out="$(espaces_etat)" || true
    if [[ -n "${out}" && "${out}" != *"|"* ]]; then pass "un seul espace : ${out}"; else fail "espaces : « ${out} »"; fi
}
register_check espaces-fin check_espaces_fin
