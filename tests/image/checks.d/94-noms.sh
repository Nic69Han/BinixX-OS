# shellcheck shell=bash
section "Noms clairs des applications"
nom_clair() { [[ "$(sed -n '/^\[Desktop Entry\]/,/^\[Desktop Action/s/^Name\[fr\]=//p' "/usr/share/applications/$1.desktop")" == "$2" ]]; }
check "Dolphin s'appelle « Fichiers »" nom_clair org.kde.dolphin Fichiers
check "Discover s'appelle « Boutique »" nom_clair org.kde.discover Boutique
check "Skanpage s'appelle « Scanner »" nom_clair org.kde.skanpage Scanner
check "Spectacle s'appelle « Capture d'écran »" nom_clair org.kde.spectacle "Capture d'écran"
# Un lanceur abîmé disparaîtrait du menu
abimes=""
while IFS=$'\t' read -r ident _; do
    lanceur="/usr/share/applications/${ident}.desktop"
    [[ -f "${lanceur}" ]] || continue
    python3 -c 'import configparser,sys
c = configparser.RawConfigParser(strict=True); c.optionxform = str; c.read(sys.argv[1], encoding="utf-8")
assert c["Desktop Entry"]["Exec"] and c["Desktop Entry"]["Type"] == "Application"' "${lanceur}" 2>/dev/null || abimes+=" ${ident}"
done < <(grep -v '^#' /usr/share/binixx/noms/noms.tsv)
if [[ -z "${abimes}" ]]; then pass "les lanceurs renommés sont entiers, sans clé en double"; else fail "lanceurs abîmés :${abimes}"; fi
if /usr/libexec/binixx/binixx-recherche --texte dolphin 2>/dev/null | grep -q Fichiers; then pass "« dolphin » trouve toujours « Fichiers »"; else fail "« dolphin » ne trouve plus « Fichiers »"; fi
