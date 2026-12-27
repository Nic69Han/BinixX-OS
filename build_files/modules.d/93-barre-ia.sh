#!/usr/bin/bash
# La barre comprend les demandes (docs/barre-ia.md) : le modèle multilingual-e5-small (licence MIT), figé à une révision et vérifié par
# empreinte, est allégé puis classé ici. Rien n'est téléchargé sur le PC de l'utilisateur.

set -ouex pipefail

REVISION=614241f622f53c4eeff9890bdc4f31cfecc418b3
ADRESSE="https://huggingface.co/intfloat/multilingual-e5-small/resolve/${REVISION}"
CIBLE=/usr/share/binixx/comprendre

source="$(mktemp -d)"
for fichier in model.safetensors tokenizer.json; do
    curl --fail --silent --show-error --location --retry 8 --retry-all-errors --output "${source}/${fichier}" "${ADRESSE}/${fichier}"
done
sha256sum --check --strict <<EOF
1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477  ${source}/model.safetensors
0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39  ${source}/tokenizer.json
EOF
python3 /ctx/modele_barre.py "${source}" "${CIBLE}"
rm -rf "${source}"
PYTHONPATH=/usr/lib/binixx/centre python3 -c "from binixx_centre import comprendre; comprendre.preparer_classement('${CIBLE}')"
chmod 0644 "${CIBLE}"/*
