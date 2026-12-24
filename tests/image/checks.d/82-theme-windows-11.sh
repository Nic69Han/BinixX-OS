# shellcheck shell=bash
section "Style Windows 11 (Win11OS KDE, GPL-3.0) : fenêtres, Plasma, Kvantum"
LICENCES=/usr/share/licenses/binixx-win11os-kde
LNF=/usr/share/plasma/look-and-feel
check "kvantum installé" rpm -q kvantum
check "le style Kvantum de Qt 6 est présent" test -s /usr/lib64/qt6/plugins/styles/libkvantum.so

for variante in light dark; do
    nom="Win11OS-${variante}"
    check "${nom} : décoration des fenêtres (Aurorae) complète" bash -c \
        "cd /usr/share/aurorae/themes/${nom} && test -s metadata.desktop && test -s ${nom}rc && test -s decoration.svg && test -s close.svg && test -s maximize.svg && test -s minimize.svg"
    check "${nom} : thème Kvantum complet (réglages et dessin)" bash -c \
        "test -s /usr/share/Kvantum/${nom}/${nom}.kvconfig && test -s /usr/share/Kvantum/${nom}/${nom}.svg"
    check "${nom} : thème Plasma complet (barre des tâches, fenêtres, bulles)" bash -c \
        "cd /usr/share/plasma/desktoptheme/${nom} && test -s metadata.desktop && test -s widgets/panel-background.svg && test -s widgets/tasks.svgz && test -s dialogs/background.svgz && test -s translucent/widgets/panel-background.svg"
done

# Variantes (build_files/variantes-themes.py), posées par défaut. Les thèmes d'origine restent installés, inchangés.
# Plasma lit les fonds (menu de démarrage, barre des tâches, bulles) dans « translucent » quand le flou de KWin est actif, dans « dialogs » et
# « widgets » sinon (machine virtuelle, vieux PC : translucides dans l'original, ils avaient laissé voir les fenêtres du dessous à travers le
# menu dans le test VM), et dans « solid » quand un élément demande un fond plein. Sans flou, les variantes doivent donc mener aux fonds de
# « solid », sans qu'un « .svgz » d'origine cache un « .svg » opaque (Plasma cherche « .svgz » d'abord) ; avec le flou, au verre d'origine
# (Aube, Nuit) ou encore à « solid » (contraste élevé).

# fond_reel <dossier d'un thème> <fond> : chemin réel (liens suivis) du seul fichier « fond.svg » ou « fond.svgz » ; échoue s'il n'y en a pas
# ou s'il y en a deux
fond_reel() {
    local f existants=()
    for f in "$1/$2.svg" "$1/$2.svgz"; do
        if [[ -e "${f}" ]]; then existants+=("${f}"); fi
    done
    [[ ${#existants[@]} -eq 1 ]] && readlink -f "${existants[0]}"
}

plasma_fonds() ( # plasma_fonds <thème d'origine> <variante> <dossier lu avec le flou : translucent ou solid>
    set -e
    racine=/usr/share/plasma/desktoptheme
    amont="${racine}/$1"
    aval="${racine}/$2"
    test "$(readlink -f "${aval}/solid")" = "${amont}/solid"
    test "$(readlink -f "${aval}/translucent")" = "${amont}/$3"
    for fond in dialogs/background widgets/background widgets/panel-background widgets/tooltip; do
        reel="$(fond_reel "${aval}" "${fond}")"
        [[ "${reel}" == "${amont}/solid/${fond}".svg* ]]
        fond_reel "${aval}/translucent" "${fond}" >/dev/null
    done
    # le reste du thème est celui d'origine
    test "$(readlink -f "${aval}/widgets/tasks.svgz")" = "${amont}/widgets/tasks.svgz"
)

# Verre fumé de BinixX OS (build_files/verre_plasma.py) dans Aube et Nuit : barre des tâches, menus et bulles dessinés par BinixX OS, en
# verre dans « translucent » (lu avec le flou) et du même dessin opaque dans « dialogs » et « widgets » (lus sans flou), sans « .svgz »
# d'origine qui les cacherait. Le reste vient du thème d'origine.
plasma_verre() ( # plasma_verre <thème d'origine> <variante>
    set -e
    racine=/usr/share/plasma/desktoptheme
    amont="${racine}/$1"
    aval="${racine}/$2"
    test "$(readlink -f "${aval}/solid")" = "${amont}/solid"
    test -d "${aval}/translucent" && test ! -L "${aval}/translucent"
    for fond in dialogs/background widgets/panel-background widgets/tooltip; do
        for dossier in "${aval}" "${aval}/translucent"; do
            reel="$(fond_reel "${dossier}" "${fond}")"
            test "${reel}" = "${dossier}/${fond}.svg" && test ! -L "${reel}"
            grep -q 'build_files/verre_plasma.py' "${reel}"
            for morceau in topleft top topright left center right bottomleft bottom bottomright hint-top-margin shadow-topleft shadow-hint-top-margin; do
                grep -q "id=\"${morceau}\"" "${reel}"
            done
        done
        # opaque sans flou, translucide avec
        grep -q '<rect id="center"[^>]*fill-opacity="1"' "${aval}/${fond}.svg"
        grep -q '<rect id="center"[^>]*fill-opacity="0\.' "${aval}/translucent/${fond}.svg"
    done
    # les autres fonds : ceux d'origine (opaques de « solid » sans flou, verre d'origine avec)
    [[ "$(fond_reel "${aval}" widgets/background)" == "${amont}/solid/widgets/background".svg* ]]
    [[ "$(fond_reel "${aval}/translucent" widgets/background)" == "${amont}/translucent/widgets/background".svg* ]]
    test "$(readlink -f "${aval}/widgets/tasks.svgz")" = "${amont}/widgets/tasks.svgz"
)

# Fenêtres légères (build_files/fenetres_legeres.py) : cadre plein, de la couleur de la fenêtre, aux quatre coins arrondis, boutons de
# BinixX OS ; Kvantum « -verre » (menus et bulles floutés, fenêtres pleines), posé seulement quand le flou de KWin est actif
fenetres_verre() ( # fenetres_verre <light|dark>
    set -e
    a=/usr/share/aurorae/themes
    d="${a}/BinixX-Verre-$1"
    test -f "${d}/decoration.svg" && test ! -L "${d}/decoration.svg"
    grep -q 'build_files/fenetres_legeres.py' "${d}/decoration.svg"
    for morceau in topleft top topright left center right bottomleft bottom bottomright; do
        grep -q "id=\"decoration-${morceau}\"" "${d}/decoration.svg"
        grep -q "id=\"decoration-inactive-${morceau}\"" "${d}/decoration.svg"
    done
    # la fenêtre, la barre de titre et les couleurs de Plasma : une seule teinte
    teinte='#F6F8FC'; rvb=246,248,252; schema=BinixXClair
    if [[ "$1" == dark ]]; then teinte='#1B1F2B'; rvb=27,31,43; schema=BinixXSombre; fi
    grep -q "fill=\"${teinte}\"" "${d}/decoration.svg"
    grep -qx "window.color=${teinte}" "/usr/share/Kvantum/BinixX-Win11-$1/BinixX-Win11-$1.kvconfig"
    test "$(kreadconfig6 --file "/usr/share/color-schemes/${schema}.colors" --group Colors:Window --key BackgroundNormal)" = "${rvb}"
    grep -qx "X-KDE-PluginInfo-Name=BinixX-Verre-$1" "${d}/metadata.desktop"
    grep -q '^\[Layout\]' "${d}/BinixX-Verre-$1rc"
    for bouton in close maximize minimize restore; do
        test ! -L "${d}/${bouton}.svg" && grep -q 'id="hover-center"' "${d}/${bouton}.svg"
    done
    k="/usr/share/Kvantum/BinixX-Win11-$1-verre/BinixX-Win11-$1-verre.kvconfig"
    grep -qx 'popup_blurring=true' "${k}"
    for c in translucent_windows blurring transparent_dolphin_view transparent_pcmanfm_view; do grep -qx "${c}=false" "${k}"; done
    for theme in "BinixX-Win11-$1" "BinixX-Win11-$1-verre"; do
        grep -q 'id="binixx-fenetres-legeres"' "/usr/share/Kvantum/${theme}/${theme}.svg"
    done
)
check "fenêtres d'Aube légères (cadre BinixX-Verre-light, Kvantum et couleurs de la même teinte, menus en verre avec le flou)" fenetres_verre light
check "fenêtres de Nuit légères (cadre BinixX-Verre-dark, Kvantum et couleurs de la même teinte, menus en verre avec le flou)" fenetres_verre dark
check "à l'ouverture de session, les menus passent au verre si le flou est actif (autostart binixx-verre-fenetres)" bash -c \
    "grep -qx 'Exec=/usr/libexec/binixx/binixx-ambiance kvantum' /etc/xdg/autostart/binixx-verre-fenetres.desktop && grep -qx 'X-KDE-autostart-phase=2' /etc/xdg/autostart/binixx-verre-fenetres.desktop"

# Le bleu BinixX dans Kvantum (build_files/variantes-themes.py) : la couleur d'accent du dessin d'origine remplacée par #0C6EEE ; sélection et liens du .kvconfig au bleu BinixX
kvantum_bleu() ( # kvantum_bleu <thème d'origine> <variante> <light|dark>
    set -e
    k=/usr/share/Kvantum
    accent='#007de6'
    lien='#0A5CC8'
    if [[ "$3" == dark ]]; then accent='#4bc8ff'; lien='#ADCFFB'; fi
    ! grep -qi "${accent}" "${k}/$2/$2.svg"
    grep -qi '#0c6eee' "${k}/$2/$2.svg"
    selection='#ADCFFB'
    if [[ "$3" == dark ]]; then selection='#0C6EEE'; fi
    grep -qx "highlight.color=${selection}" "${k}/$2/$2.kvconfig"
    grep -qx "link.color=${lien}" "${k}/$2/$2.kvconfig"
)

for variante in light dark; do
    amont="Win11OS-${variante}"
    aval="BinixX-Win11-${variante}"
    check "${aval} : thème Kvantum sans transparence ni flou (huit réglages à false)" bash -c \
        "k=/usr/share/Kvantum/${aval}/${aval}.kvconfig; for c in translucent_windows blurring popup_blurring transparent_dolphin_view transparent_pcmanfm_sidepane transparent_pcmanfm_view transparent_menutitle blur_translucent; do grep -qx \"\${c}=false\" \${k} || exit 1; done"
    check "${aval} : thème Kvantum au bleu BinixX (accent #0C6EEE, sélection et liens)" kvantum_bleu "${amont}" "${aval}" "${variante}"
    check "${amont} : le thème Kvantum d'origine est resté translucide (inchangé)" bash -c \
        "grep -qx 'translucent_windows=true' /usr/share/Kvantum/${amont}/${amont}.kvconfig"
    check "${aval} : thème Plasma sans la section Wallpaper du thème d'origine, nommé ${aval}" bash -c \
        "d=/usr/share/plasma/desktoptheme/${aval}; grep -qx 'Name=${aval}' \${d}/metadata.desktop && grep -qx 'X-KDE-PluginInfo-Name=${aval}' \${d}/metadata.desktop && ! grep -q 'Wallpaper' \${d}/metadata.desktop"
    check "${aval} : thème Plasma en verre fumé adaptatif (barre, menus et bulles de BinixX OS : verre avec le flou, opaques sans)" plasma_verre "${amont}" "${aval}"
done

check "BinixX-contraste : thème Plasma du contraste élevé, Breeze opaque avec ou sans flou" plasma_fonds default BinixX-contraste solid
check "BinixX-contraste : nommé BinixX-contraste, sans la section Wallpaper de Breeze" bash -c \
    "d=/usr/share/plasma/desktoptheme/BinixX-contraste; python3 -c 'import json, sys; m = json.load(open(sys.argv[1]))[\"KPlugin\"]; sys.exit(m[\"Id\"] != \"BinixX-contraste\")' \${d}/metadata.json && ! grep -q Wallpaper \${d}/plasmarc"

# Barre de titre épurée : l'icône de l'application à gauche (pas « sur tous les bureaux »), réduire, agrandir et fermer à droite (pas « aide »)
check "barre de titre : icône de l'application à gauche, réduire, agrandir et fermer à droite (/etc/xdg/kwinrc)" bash -c \
    "test \"\$(kreadconfig6 --file /etc/xdg/kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft)\" = M && test \"\$(kreadconfig6 --file /etc/xdg/kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight)\" = IAX"

# Licence : ces fichiers sont du projet Win11OS KDE, sous GNU GPL v3, copiés sans modification ; le texte de la licence, les auteurs et
# la source (adresse et version exacte) accompagnent l'image.
check "licence GPL v3, auteurs et source du thème fournis avec l'image" bash -c \
    "head -n 3 ${LICENCES}/COPYING | grep -q 'GNU GENERAL PUBLIC LICENSE' && grep -q 'Version 3' ${LICENCES}/COPYING && test -s ${LICENCES}/AUTHORS && grep -q 'github.com/yeyushengfan258/Win11OS-kde' ${LICENCES}/SOURCE.txt && grep -Eq 'commit [0-9a-f]{40}' ${LICENCES}/SOURCE.txt"
# Rien d'autre du projet : ses fonds d'écran (dessins proches du fond de Windows 11) et son écran de connexion ne sont pas dans l'image
check "les fonds d'écran et l'écran de connexion du projet ne sont pas dans l'image" bash -c \
    '! ls -d /usr/share/wallpapers/Win11OS* /usr/share/sddm/themes/Win11OS* /usr/share/plasma/look-and-feel/com.github.yeyushengfan258.* /usr/share/color-schemes/Win11OS* 2>/dev/null | grep -q .'

# Les thèmes globaux de BinixX OS posent ces thèmes, avec des noms qui existent vraiment
style_theme_global() ( # style_theme_global thème variante couleurs icônes
    set -e
    f="${LNF}/$1/contents/defaults"
    nom="BinixX-Verre-$2"
    opaque="BinixX-Win11-$2"
    grep -qx 'widgetStyle=kvantum' "${f}"
    grep -qx "ColorScheme=$3" "${f}"
    grep -qx "name=${opaque}" "${f}"
    grep -qx "theme=__aurorae__svg__${nom}" "${f}"
    grep -qx 'library=org.kde.kwin.aurorae' "${f}"
    grep -qx 'ButtonsOnRight=IAX' "${f}"
    grep -qx "Theme=$4" "${f}"
    test -d "/usr/share/aurorae/themes/${nom}" -a -d "/usr/share/plasma/desktoptheme/${opaque}" -a -d "/usr/share/Kvantum/${opaque}"
    test -s "/usr/share/color-schemes/$3.colors"
    test -s "/usr/share/icons/$4/index.theme"
)
check "Aube : Kvantum et thème Plasma BinixX-Win11-light, fenêtres BinixX-Verre-light (verre fumé), couleurs BinixXClair" style_theme_global org.binixx.desktop light BinixXClair binixx-os
check "Nuit : Kvantum et thème Plasma BinixX-Win11-dark, fenêtres BinixX-Verre-dark (verre fumé), couleurs BinixXSombre" style_theme_global org.binixx.dark.desktop dark BinixXSombre binixx-os-dark
check "Contraste élevé : style Breeze, décoration Breeze, thème Plasma Breeze opaque (pas de style Windows 11)" bash -c \
    "f=${LNF}/org.binixx.contraste.desktop/contents/defaults; grep -qx 'widgetStyle=Breeze' \${f} && grep -qx 'ColorScheme=BinixXContraste' \${f} && grep -qx 'library=org.kde.breeze' \${f} && grep -qx 'name=BinixX-contraste' \${f} && ! grep -v '^#' \${f} | grep -qi 'kvantum\|aurorae\|Win11'"
# Dossiers pastel : les icônes de BinixX OS sont celles de Breeze, avec des dossiers arrondis d'une couleur par contenu, le pictogramme de
# Breeze gardé (build_files/icones-binixx.py) ; en Nuit, les mêmes dans des tons plus profonds.
check "icônes BinixX OS (clair) : hérite de Breeze, dossier de 32 à 96 pixels redessiné, jaune clair, sans les couleurs du bureau" bash -c \
    "grep -qx 'Inherits=breeze' /usr/share/icons/binixx-os/index.theme && for t in 32 48 64 96; do f=/usr/share/icons/binixx-os/places/\${t}/folder.svg; grep -q 'build_files/icones-binixx.py' \${f} && grep -q 'fill=\"#FFE58A\"' \${f} && ! grep -q 'current-color-scheme' \${f} || exit 1; done"
check "icônes BinixX OS : petits dossiers (16, 22 et 24 pixels) redessinés aussi, ouverts comme fermés" bash -c \
    "for t in 16 22 24; do for f in folder folder-open; do grep -q 'build_files/icones-binixx.py' /usr/share/icons/binixx-os/places/\${t}/\${f}.svg || exit 1; done; done"
check "icônes BinixX OS : une couleur par contenu (Documents bleu, Images vert, Musique rose, Vidéos violet, Téléchargements orange), pictogramme gardé" bash -c \
    "d=/usr/share/icons/binixx-os/places/64; grep -q '#A9CBFF' \${d}/folder-documents.svg && grep -q '#AEE8BC' \${d}/folder-pictures.svg && grep -q '#FFBBD4' \${d}/folder-music.svg && grep -q '#CDBBFF' \${d}/folder-videos.svg && grep -q '#FFCFA3' \${d}/folder-download.svg && test \$(grep -o '<path' \${d}/folder-documents.svg | wc -l) -gt \$(grep -o '<path' \${d}/folder.svg | wc -l)"
check "icônes BinixX OS : dossiers de couleur pour le choix libre (folder-blue, folder-green…)" bash -c \
    "for f in folder-yellow folder-blue folder-green folder-magenta folder-violet folder-orange folder-grey folder-cyan folder-red folder-brown; do grep -q 'build_files/icones-binixx.py' /usr/share/icons/binixx-os/places/64/\${f}.svg || exit 1; done"
check "icônes BinixX OS : le type « dossier » (inode-directory) mène au dossier BinixX" bash -c \
    "test \"\$(readlink -f /usr/share/icons/binixx-os/mimetypes/64/inode-directory.svg)\" = /usr/share/icons/binixx-os/places/64/folder.svg"
check "icônes BinixX OS sombres : Breeze sombre pour le reste, dossiers en tons profonds (pas ceux du thème clair)" bash -c \
    "grep -qx 'Inherits=breeze-dark' /usr/share/icons/binixx-os-dark/index.theme && grep -q 'fill=\"#C9A43A\"' /usr/share/icons/binixx-os-dark/places/64/folder.svg && test \"\$(readlink -f /usr/share/icons/binixx-os-dark/mimetypes/64/inode-directory.svg)\" = /usr/share/icons/binixx-os-dark/places/64/folder.svg"
check "icônes BinixX OS : licence de Breeze et note sur la modification fournies" bash -c \
    "test -s /usr/share/icons/binixx-os/LISEZMOI.txt && ls /usr/share/icons/binixx-os | grep -qi 'COPYING\|LICENSE'"
check "couleur d'un dossier au clic droit : menu de Dolphin et outil binixx-couleur-dossier" bash -c \
    "m=/usr/share/kio/servicemenus/binixx-couleur-dossier.desktop; grep -q 'inode/directory' \${m} && grep -q 'binixx-couleur-dossier bleu %F' \${m} && test -x /usr/libexec/binixx/binixx-couleur-dossier && /usr/libexec/binixx/binixx-couleur-dossier fuchsia /tmp | grep -q 'Couleur inconnue'"
check "Contraste élevé garde les icônes de Breeze sombre (pas de dossiers pastel : le contraste se vérifie sur les couleurs)" bash -c \
    "grep -qx 'Theme=breeze-dark' ${LNF}/org.binixx.contraste.desktop/contents/defaults"
check "contraste élevé : thème global complet (métadonnées, disposition du panneau, aperçus hérités de Brise sombre)" bash -c \
    "grep -q '\"Id\": \"org.binixx.contraste.desktop\"' ${LNF}/org.binixx.contraste.desktop/metadata.json && cmp ${LNF}/org.binixx.desktop/contents/layouts/org.kde.plasma.desktop-layout.js ${LNF}/org.binixx.contraste.desktop/contents/layouts/org.kde.plasma.desktop-layout.js && test -f ${LNF}/org.binixx.contraste.desktop/contents/previews/preview.png && test -f ${LNF}/org.binixx.contraste.desktop/contents/previews/fullscreenpreview.jpg"

# Kvantum ne lit le thème que dans le dossier de l'utilisateur : un compte neuf reçoit le thème clair (celui d'Aube) de /etc/skel
style_skel() (
    f=/etc/skel/.config/Kvantum/kvantum.kvconfig
    test -s "${f}" && [[ "$(kreadconfig6 --file "${f}" --group General --key theme)" == BinixX-Win11-light ]]
)
check "un compte neuf reçoit le thème Kvantum BinixX-Win11-light (/etc/skel/.config/Kvantum)" style_skel

# Le thème Kvantum suit les couleurs : service et surveillance de ~/.config/kdeglobals dans chaque session, et la commande qui les relie
check "service utilisateur binixx-kvantum : une commande, pas de limite de démarrages" bash -c \
    "grep -qx 'ExecStart=/usr/libexec/binixx/binixx-ambiance kvantum' /usr/lib/systemd/user/binixx-kvantum.service && grep -qx 'StartLimitIntervalSec=0' /usr/lib/systemd/user/binixx-kvantum.service"
check "surveillance de kdeglobals (binixx-kvantum.path) qui lance ce service" bash -c \
    "grep -qx 'PathChanged=%h/.config/kdeglobals' /usr/lib/systemd/user/binixx-kvantum.path && grep -qx 'Unit=binixx-kvantum.service' /usr/lib/systemd/user/binixx-kvantum.path"
check "service et surveillance activés pour tous les utilisateurs" bash -c \
    "test -L /etc/systemd/user/default.target.wants/binixx-kvantum.service && test -L /etc/systemd/user/default.target.wants/binixx-kvantum.path"

style_synchronisation() (
    set -e
    home="$(mktemp -d)"
    trap 'rm -rf "${home}"' EXIT
    export HOME="${home}" XDG_CONFIG_HOME="${home}/.config"
    mkdir -p "${home}/.config"
    outil=/usr/libexec/binixx/binixx-ambiance
    # sous les couleurs sombres, le thème sombre ; puis le thème clair sous les couleurs claires ; un thème translucide de Win11OS KDE choisi à la main
    # est suivi dans sa famille ; un autre thème choisi n'est pas remplacé
    printf '[General]\nColorScheme=BinixXSombre\n' >"${home}/.config/kdeglobals"
    "${outil}" kvantum >/dev/null
    [[ "$(kreadconfig6 --file "${home}/.config/Kvantum/kvantum.kvconfig" --group General --key theme)" == BinixX-Win11-dark ]]
    printf '[General]\nColorScheme=BinixXClair\n' >"${home}/.config/kdeglobals"
    "${outil}" kvantum >/dev/null
    [[ "$(kreadconfig6 --file "${home}/.config/Kvantum/kvantum.kvconfig" --group General --key theme)" == BinixX-Win11-light ]]
    printf '[General]\ntheme=Win11OS-light\n' >"${home}/.config/Kvantum/kvantum.kvconfig"
    printf '[General]\nColorScheme=BinixXSombre\n' >"${home}/.config/kdeglobals"
    "${outil}" kvantum >/dev/null
    [[ "$(kreadconfig6 --file "${home}/.config/Kvantum/kvantum.kvconfig" --group General --key theme)" == Win11OS-dark ]]
    printf '[General]\ntheme=KvArc\n' >"${home}/.config/Kvantum/kvantum.kvconfig"
    printf '[General]\nColorScheme=BinixXSombre\n' >"${home}/.config/kdeglobals"
    "${outil}" kvantum >/dev/null
    [[ "$(kreadconfig6 --file "${home}/.config/Kvantum/kvantum.kvconfig" --group General --key theme)" == KvArc ]]
)
check "binixx-ambiance kvantum : le thème suit les couleurs en gardant la famille d'un thème Win11OS translucide choisi à la main, sans remplacer un autre thème" style_synchronisation
