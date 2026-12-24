# shellcheck shell=bash
# Fond d'écran vivant « Horizon » (docs/horizon.md) dans la vraie session : c'est le fond du bureau, Plasma le charge sans erreur, et il
# reste en place après les changements d'ambiance (phase theme-fin). Les captures bureau.png et theme-*.png le montrent.
check_horizon() {
    section "Fond d'écran vivant « Horizon »"
    local reglages="${TEST_HOME}/.config/plasma-org.kde.plasma.desktop-appletsrc" erreurs
    if wait_for 60 grep -q '^wallpaperplugin=org.binixx.horizon$' "${reglages}"; then
        pass "fond du bureau : org.binixx.horizon"
    else
        fail "fond du bureau : $(grep '^wallpaperplugin=' "${reglages}" 2>&1 | sort -u | tr '\n' ' ' | cut -c1-300)"
    fi
    erreurs="$(journalctl -b --no-pager -o cat 2>/dev/null | grep -i 'org\.binixx\.horizon' | grep -i 'error\|warn\|unable\|cannot\|not ' | sort -u | head -n 5)"
    if [[ -z "${erreurs}" ]]; then pass "Plasma charge le fond sans erreur"; else fail "erreurs du fond Horizon : ${erreurs:0:600}"; fi
}
register_check base check_horizon
register_check theme-fin check_horizon
