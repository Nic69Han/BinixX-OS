# shellcheck shell=bash
# Le carnet de réparations (docs/reparations.md), sur un vrai système : on provoque chaque panne, la barre doit en trouver la cause, la
# réparer, et la panne doit avoir vraiment disparu. Un compte rendu « N pannes réparées sur N » termine la phase.
REPARER=/usr/libexec/binixx/binixx-barre-vivante
reparees=0
provoquees=0

# Comme la barre : lancé par la session graphique, donc avec ses droits (une connexion SSH n'a pas ceux de la personne devant l'écran)
rep_session() {
    local uid
    uid="$(id -u "${TEST_USER}")"
    runuser -u "${TEST_USER}" -- env XDG_RUNTIME_DIR="/run/user/${uid}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/${uid}/bus" \
        systemd-run --user --quiet --collect --pipe --wait -- "$@"
}

# panne NOM DEMANDE MORCEAU CONSTAT : la panne est déjà provoquée ; CONSTAT est une fonction vraie quand le PC va bien
panne() {
    local nom="$1" demande="$2" morceau="$3" constat="$4" out
    provoquees=$((provoquees + 1))
    if "${constat}"; then fail "${nom} : la panne n'a pas pu être provoquée, rien n'est prouvé"; return; fi
    out="$(rep_session "${REPARER}" preparer "${demande}" 2>&1)"
    if ! python3 -c 'import json,sys; sys.exit(sys.argv[2] not in json.loads(sys.argv[1])["phrase"])' "${out}" "${morceau}" 2>/dev/null; then
        fail "${nom} : cause non trouvée : ${out:0:400}"
        return
    fi
    if "${constat}"; then fail "${nom} : réparée avant le oui"; return; fi
    out="$(rep_session "${REPARER}" faire "${demande}" 2>&1)"
    if grep -q '"reussi": true' <<<"${out}" && wait_for 30 "${constat}"; then
        reparees=$((reparees + 1))
        pass "${nom} : trouvée et réparée"
    else
        fail "${nom} : pas réparée : ${out:0:400}"
    fi
}

son_va_bien() { [[ "$(rep_session systemctl --user is-active pipewire.service wireplumber.service 2>/dev/null | sort -u)" == active ]]; }
micro_va_bien() { rep_session wpctl get-volume @DEFAULT_AUDIO_SOURCE@ 2>/dev/null | grep -v MUTED | grep -q Volume; }
reseau_va_bien() { [[ "$(LC_ALL=C nmcli networking)" == enabled ]]; }
imprimante_va_bien() { ! LC_ALL=C lpstat -p Cups-PDF 2>/dev/null | grep -q disabled; }
corbeille_va_bien() { [[ ! -e "${TEST_HOME}/.local/share/Trash/files/film.bin" ]]; }

check_reparations() {
    section "Pannes provoquées puis réparées par la barre"
    local out filet

    # WirePlumber relie les applications aux haut-parleurs : arrêté, plus aucun son, et rien ne le relance. Arrêter PipeWire ne
    # prouverait rien : la première application qui cherche le son le redémarre aussitôt.
    rep_session systemctl --user stop wireplumber.service
    sleep 2
    panne "son arrêté" son_panne "s'est arrêté" son_va_bien
    if wait_for 30 rep_session wpctl get-volume @DEFAULT_AUDIO_SINK@; then pass "la sortie de son répond à nouveau"; else fail "aucune sortie de son après la réparation"; fi

    wait_for 30 rep_session wpctl get-volume @DEFAULT_AUDIO_SOURCE@ || true
    rep_session wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 1
    panne "micro coupé" micro_panne "micro est coupé" micro_va_bien

    cupsdisable Cups-PDF
    panne "imprimante en pause" imprimante_panne "en pause" imprimante_va_bien
    cupsenable Cups-PDF

    install -d -o "${TEST_USER}" -g "${TEST_USER}" -m 700 "${TEST_HOME}/.local/share/Trash" "${TEST_HOME}/.local/share/Trash/files" "${TEST_HOME}/.local/share/Trash/info"
    runuser -u "${TEST_USER}" -- truncate -s 300M "${TEST_HOME}/.local/share/Trash/files/film.bin"
    printf '[Trash Info]\nPath=%s/film.bin\nDeletionDate=2026-01-01T00:00:00\n' "${TEST_HOME}" |
        runuser -u "${TEST_USER}" -- tee "${TEST_HOME}/.local/share/Trash/info/film.bin.trashinfo" >/dev/null
    panne "corbeille pleine" disque_plein "dans la corbeille" corbeille_va_bien

    # Le réseau porte aussi la connexion de ce test : s'il n'est pas réparé, un filet le rallume
    (sleep 120; nmcli networking on) >/dev/null 2>&1 &
    filet=$!
    nmcli networking off
    sleep 2
    panne "réseau éteint" internet_panne "réseau est éteint" reseau_va_bien
    nmcli networking on
    kill "${filet}" 2>/dev/null || true
    if wait_for 60 curl -fsS --max-time 10 -o /dev/null https://dl.flathub.org/repo/flathub.flatpakrepo; then pass "Internet répond à nouveau"; else fail "pas d'Internet après la réparation"; fi

    # Remettre à l'heure demande le mot de passe de l'administrateur : ici, on vérifie que la cause est trouvée
    timedatectl set-ntp false
    out="$(rep_session "${REPARER}" preparer heure_panne 2>&1)"
    timedatectl set-ntp true
    if grep -q "l'heure tout seul" <<<"${out}" && grep -q "trouv" <<<"${out}"; then pass "heure non réglée : cause trouvée"; else fail "heure non réglée : ${out:0:400}"; fi

    pass "bilan : ${reparees} pannes réparées sur ${provoquees} provoquées"
}
register_check reparations check_reparations
