# shellcheck shell=bash
# Un site en application (docs/sites-en-applications.md) : créé dans le compte de test, trouvé par la recherche, puis retiré.
check_sites() {
    section "Un site en application"
    local out
    out="$(runuser -u "${TEST_USER}" -- env LANG=fr_FR.UTF-8 PYTHONPATH=/usr/lib/binixx/centre python3 -c '
from binixx_centre import recherche, sites
site = sites.ajouter("impots.gouv.fr", "Site de test")
trouves = [r.titre for r in recherche.chercher_applications(["site", "de", "test"], recherche.lanceurs())]
assert trouves[:1] == ["Site de test"], trouves
assert sites.retirer(site["chemin"]) and not sites.liste()
print("site-ok")' 2>&1)" || true
    if [[ "${out}" == *site-ok* ]]; then pass "un site s'ajoute au menu, se trouve et se retire"; else fail "site en application : ${out:0:400}"; fi
}
register_check base check_sites
