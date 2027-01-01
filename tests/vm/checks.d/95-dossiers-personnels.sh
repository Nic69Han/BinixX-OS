# shellcheck shell=bash
# Étiquettes SELinux du dossier personnel d'un compte créé à l'installation (build_files/modules.d/95-dossiers-personnels.sh)
check_dossiers_personnels() {
    section "Étiquettes du dossier personnel"
    local chemin attendu etiquette
    while read -r chemin attendu; do
        etiquette="$(stat -c %C "${chemin}" 2>&1)"
        if [[ "${etiquette}" == *":${attendu}:"* ]]; then pass "${chemin} : ${attendu}"; else fail "${chemin} : ${etiquette}, ${attendu} attendue"; fi
    done <<FIN
${TEST_HOME} user_home_dir_t
${TEST_HOME}/.ssh ssh_home_t
FIN
}
register_check base check_dossiers_personnels
