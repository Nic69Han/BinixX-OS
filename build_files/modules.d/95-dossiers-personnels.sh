#!/usr/bin/env bash
# Étiquettes SELinux des dossiers personnels. Sur un système Atomic, ils sont dans /var/home : Fedora adapte pour cela
# file_contexts.subs_dist en fabriquant l'image de base (« /home /var/home » au lieu de « /var/home /home »). Une mise à jour de
# selinux-policy-targeted pendant notre construction remet le fichier du paquet : plus aucune règle ne s'applique alors aux dossiers
# personnels des comptes créés ensuite (default_t), et SELinux en refuse la lecture aux services, SSH par exemple.
set -ouex pipefail

ALIAS=/etc/selinux/targeted/contexts/files/file_contexts.subs_dist

sed -i -E 's|^/var/home[[:space:]]+/home[[:space:]]*$|# &|' "${ALIAS}"
grep -qE '^/home[[:space:]]+/var/home[[:space:]]*$' "${ALIAS}" || printf '/home /var/home\n' >>"${ALIAS}"

# La construction s'arrête si les dossiers personnels n'ont pas leurs étiquettes, quelle qu'en soit la raison
while read -r chemin attendu; do
    etiquette="$(matchpathcon -n "${chemin}")"
    if [[ "${etiquette}" != *":${attendu}:"* ]]; then
        echo "Étiquette SELinux de ${chemin} : ${etiquette}, ${attendu} attendue" >&2
        exit 1
    fi
done <<'FIN'
/var/home home_root_t
/var/home/essai user_home_dir_t
/var/home/essai/Documents user_home_t
/var/home/essai/.ssh/authorized_keys ssh_home_t
/home/essai/.ssh/authorized_keys ssh_home_t
/var/roothome/.ssh/authorized_keys ssh_home_t
FIN
