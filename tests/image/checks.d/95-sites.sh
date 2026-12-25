# shellcheck shell=bash
section "Un site en application"
site_valide() (
    set -e
    HOME="$(mktemp -d)"
    export HOME
    PYTHONPATH=/usr/lib/binixx/centre python3 -c 'from binixx_centre import sites; sites.ajouter("impots.gouv.fr/?a=1&b=%20", "Impôts")'
    desktop-file-validate "${HOME}/.local/share/applications/binixx-site-impots.desktop"
    test -s "${HOME}/.local/share/binixx/sites/impots.svg"
)
check "le lanceur créé pour un site est valide, avec son icône" site_valide
