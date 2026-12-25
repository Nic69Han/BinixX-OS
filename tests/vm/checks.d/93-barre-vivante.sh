# shellcheck shell=bash
# Barre qui s'agrandit, à l'essai (docs/barre-vivante.md), dans la vraie session.
#  - phase base : un compte neuf garde le menu Démarrer habituel ;
#  - phase barre-essai : on la met en place comme le fait le Centre ; elle prend la place du menu, Plasma la charge sans erreur, et ses
#    réponses (applications, recherche, calcul) sont justes. run-vm-test.sh l'ouvre ensuite par la touche Windows et la photographie ;
#  - phase barre-retour : le menu habituel revient au même endroit, avec le logo BinixX.
VIVANTE=/usr/libexec/binixx/binixx-barre-vivante

vivante_session() {
    local uid
    uid="$(id -u "${TEST_USER}")"
    runuser -u "${TEST_USER}" -- env XDG_RUNTIME_DIR="/run/user/${uid}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/${uid}/bus" "$@"
}

vivante_etat_est() { [[ "$(vivante_session "${VIVANTE}" etat 2>/dev/null)" == "$1" ]]; }

vivante_ordre() { # les composants de la barre, dans l'ordre où on les voit
    vivante_session busctl --user --json=short call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s \
        'var w = panels()[0].widgets().slice(); w.sort(function (a, b) { return a.index - b.index; }); print(w.map(function (x) { return x.type; }).join(" "));' 2>/dev/null |
        python3 -c 'import json,sys; print(json.load(sys.stdin)["data"][0].strip())'
}

vivante_erreurs() { journalctl -b --no-pager -o cat 2>/dev/null | grep 'org\.binixx\.barre' | grep -i 'error\|warn\|unable\|cannot\|not \|undefined\|binding loop' | sort -u | head -n 8; }

check_vivante_depart() {
    section "Barre qui s'agrandit : pas avant qu'on la demande"
    if wait_for 60 vivante_etat_est habituelle; then pass "un compte neuf garde le menu Démarrer habituel"; else fail "état : $(vivante_session "${VIVANTE}" etat 2>&1)"; fi
}
register_check base check_vivante_depart

check_vivante_essai() {
    section "Barre qui s'agrandit : mise à l'essai"
    local out avant apres erreurs
    avant="$(vivante_ordre)"
    out="$(vivante_session "${VIVANTE}" oui 2>&1)" && pass "binixx-barre-vivante oui : ${out}" || fail "binixx-barre-vivante oui : ${out}"
    if wait_for 30 vivante_etat_est vivante; then pass "elle est en place"; else fail "état : $(vivante_session "${VIVANTE}" etat 2>&1)"; fi
    sleep 3
    apres="$(vivante_ordre)"
    if [[ -n "${avant}" && "${apres}" == "${avant/org.kde.plasma.kickoff/org.binixx.barre}" ]]; then
        pass "elle a pris la place du menu, le reste de la barre n'a pas bougé : ${apres}"
    else
        fail "ordre de la barre : « ${avant} » puis « ${apres} »"
    fi
    if out="$(vivante_session "${VIVANTE}" accueil 2>&1)" && python3 -c 'import json,sys
d = json.loads(sys.argv[1])
assert len(d["favoris"]) >= 5 and len(d["applications"]) > len(d["favoris"]), (len(d["favoris"]), len(d["applications"]))
print("            info :", ", ".join(x["titre"] for x in d["favoris"]))' "${out}"; then
        pass "applications proposées"
    else
        fail "accueil : ${out:0:400}"
    fi
    out="$(vivante_session "${VIVANTE}" chercher "$(printf word | od -An -tx1 | tr -d ' \n')" 2>&1)" || true
    if grep -q '"catalogue", "word"' <<<"${out}"; then pass "« word » trouve l'équivalent de Word"; else fail "« word » : ${out:0:400}"; fi
    erreurs="$(vivante_erreurs)"
    if [[ -z "${erreurs}" ]]; then pass "Plasma la charge sans erreur"; else fail "erreurs : ${erreurs:0:900}"; fi
}
register_check barre-essai check_vivante_essai

check_vivante_retour() {
    section "Barre qui s'agrandit : retour au menu habituel"
    local out ordre erreurs
    erreurs="$(vivante_erreurs)"
    if [[ -z "${erreurs}" ]]; then pass "ouverte, utilisée et refermée sans erreur"; else fail "erreurs à l'usage : ${erreurs:0:900}"; fi
    ordre="$(vivante_ordre)"
    out="$(vivante_session "${VIVANTE}" non 2>&1)" && pass "binixx-barre-vivante non : ${out}" || fail "binixx-barre-vivante non : ${out}"
    if wait_for 30 vivante_etat_est habituelle; then pass "le menu habituel est revenu"; else fail "état : $(vivante_session "${VIVANTE}" etat 2>&1)"; fi
    sleep 3
    out="$(vivante_ordre)"
    if [[ -n "${ordre}" && "${out}" == "${ordre/org.binixx.barre/org.kde.plasma.kickoff}" ]]; then pass "à la même place : ${out}"; else fail "ordre de la barre : « ${ordre} » puis « ${out} »"; fi
    if wait_for 120 bash -c "grep -A4 -F '[Configuration][General]' '${TEST_HOME}/.config/plasma-org.kde.plasma.desktop-appletsrc' | grep -qx icon=binixx"; then
        pass "avec le logo BinixX"
    else
        fail "logo du menu absent de la configuration"
    fi
}
register_check barre-retour check_vivante_retour
