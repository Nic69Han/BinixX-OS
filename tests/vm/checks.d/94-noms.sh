# shellcheck shell=bash
# Noms clairs des applications (docs/noms-clairs.md) : dans la vraie session, la barre montre « Lecteur PDF » pour Okular, un Flatpak
# dont le lanceur n'est pas à nous, et l'ancien nom le trouve toujours.
check_noms() {
    section "Noms clairs des applications"
    local out
    out="$(runuser -u "${TEST_USER}" -- env LANG=fr_FR.UTF-8 /usr/libexec/binixx/binixx-barre-vivante accueil 2>&1)" || true
    if python3 -c 'import json,sys
noms = [x["titre"] for x in json.loads(sys.argv[1])["favoris"]]
print("            info :", ", ".join(noms))
assert {"Fichiers", "Boutique", "Lecteur PDF", "Scanner"} <= set(noms), noms
assert not {"Dolphin", "Discover", "Okular", "SKanpage", "Skanpage"} & set(noms), noms' "${out}"; then
        pass "les applications de départ ont un nom clair"
    else
        fail "noms des applications de départ : ${out:0:400}"
    fi
    out="$(runuser -u "${TEST_USER}" -- env LANG=fr_FR.UTF-8 /usr/libexec/binixx/binixx-recherche --texte okular 2>&1)" || true
    if grep -q "Lecteur PDF" <<<"${out}"; then pass "« okular » trouve « Lecteur PDF »"; else fail "recherche « okular » : ${out:0:300}"; fi
}
register_check base check_noms
