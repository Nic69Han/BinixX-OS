#!/usr/bin/bash
# Noms clairs des applications (docs/noms-clairs.md) : « Fichiers » plutôt que Dolphin, dans les lanceurs de l'image.
# Ceux des Flatpak n'y sont pas : la barre et la recherche de BinixX OS les renomment à l'affichage.

set -ouex pipefail

PYTHONPATH=/usr/lib/binixx/centre python3 -m binixx_centre.noms /usr/share/applications
