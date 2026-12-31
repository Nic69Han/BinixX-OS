#!/usr/bin/env bash
# Démarre l'ISO d'essai dans un PC virtuel, visible dans le navigateur (port 6080) : docs/essai-en-ligne.md
# La première fois, prend l'ISO dans les artefacts de build-iso.yml ; ensuite, repart du disque déjà installé.
#   demarrer.sh             démarrer, ou retrouver le PC déjà démarré
#   demarrer.sh --a-zero    effacer le disque et recommencer l'installation
# Variables : BINIXX_ISO (une ISO déjà là), BINIXX_ESSAI (dossier), VM_CPUS, VM_RAM (Mio).
set -euo pipefail

DEPOT="${GITHUB_REPOSITORY:-Nic69Han/BinixX-OS}"
ARTEFACT="${BINIXX_ARTEFACT:-binixx-iso-essai}"
dossier="${BINIXX_ESSAI:-}"
if [[ -z "${dossier}" ]]; then
    # /workspaces est gardé quand le codespace s'arrête, /tmp non, mais il est parfois le seul assez grand
    dossier=/workspaces/.binixx-essai
    libre="$(df --output=avail -BG /workspaces 2>/dev/null | tail -n 1 | tr -dc 0-9)"
    if [[ ! -d "${dossier}" && "${libre:-0}" -lt 24 ]]; then dossier=/tmp/binixx-essai; fi
fi
if ! mkdir -p "${dossier}" 2>/dev/null; then
    sudo mkdir -p "${dossier}" && sudo chown "$(id -u):$(id -g)" "${dossier}"
fi
cd "${dossier}"

dire() { printf '\n\033[1m%s\033[0m\n' "$*"; }
arreter() { dire "✗ $*"; exit 1; }
en_marche() { [[ -f "$1" ]] && kill -0 "$(<"$1")" 2>/dev/null; }

if [[ "${1:-}" == --a-zero ]]; then
    if en_marche qemu.pid; then
        kill "$(<qemu.pid)"
        for _ in $(seq 20); do en_marche qemu.pid || break; sleep 0.5; done
    fi
    rm -f disque.qcow2 vars.fd qemu.pid
fi

prendre_iso() {
    local id jeton
    jeton="${GITHUB_TOKEN:-${GH_TOKEN:-}}"
    [[ -n "${jeton}" ]] || jeton="$(gh auth token)"
    id="$(curl -fsSL -H "Authorization: Bearer ${jeton}" "https://api.github.com/repos/${DEPOT}/actions/artifacts?name=${ARTEFACT}&per_page=20" |
        python3 -c 'import json, sys; print(next((a["id"] for a in json.load(sys.stdin)["artifacts"] if not a["expired"]), ""))')"
    [[ -n "${id}" ]] || arreter "Aucune ISO d'essai disponible"
    dire "Téléchargement de l'ISO (6,5 Go)"
    if ! curl -fL --retry 3 --progress-bar -H "Authorization: Bearer ${jeton}" -o iso.zip "https://api.github.com/repos/${DEPOT}/actions/artifacts/${id}/zip"; then
        # le jeton du codespace n'a pas toujours le droit de lire les artefacts : on se connecte alors avec son compte
        dire "Connectez-vous à GitHub pour prendre l'ISO"
        env -u GITHUB_TOKEN -u GH_TOKEN gh auth login --hostname github.com --git-protocol https --web
        jeton="$(env -u GITHUB_TOKEN -u GH_TOKEN gh auth token)"
        curl -fL --retry 3 --progress-bar -H "Authorization: Bearer ${jeton}" -o iso.zip "https://api.github.com/repos/${DEPOT}/actions/artifacts/${id}/zip" ||
            arreter "ISO impossible à télécharger"
    fi
    dire "Préparation"
    unzip -p iso.zip '*.iso' >iso.partiel
    rm -f iso.zip
    mv iso.partiel binixx.iso
}

if ! en_marche qemu.pid; then
    if [[ -n "${BINIXX_ISO:-}" ]]; then ln -sf "$(realpath "${BINIXX_ISO}")" binixx.iso; fi
    [[ -s binixx.iso ]] || prendre_iso
    [[ -f disque.qcow2 ]] || qemu-img create -q -f qcow2 disque.qcow2 40G
    [[ -f vars.fd ]] || cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd

    if [[ -c /dev/kvm ]]; then sudo chmod 666 /dev/kvm 2>/dev/null || true; fi
    # la vraie épreuve est l'ouverture : le fichier existe parfois sans que la machine l'autorise
    if [[ -c /dev/kvm ]] && (exec 3<>/dev/kvm) 2>/dev/null; then
        acceleration=(-accel kvm -cpu host)
        dire "Démarrage de BinixX OS"
    else
        acceleration=(-accel tcg,thread=multi -cpu Nehalem)
        dire "Démarrage de BinixX OS (machine sans accélération : ce sera très lent)"
    fi
    # Le disque passe avant l'ISO : vide, il laisse démarrer l'installation ; installé, il démarre BinixX OS
    qemu-system-x86_64 -name "BinixX OS" -machine q35 "${acceleration[@]}" -smp "${VM_CPUS:-4}" -m "${VM_RAM:-8192}" \
        -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd -drive if=pflash,format=raw,file=vars.fd \
        -drive file=disque.qcow2,if=none,id=disque,discard=unmap,cache=unsafe -device virtio-blk-pci,drive=disque,bootindex=0 \
        -drive file=binixx.iso,if=none,id=iso,media=cdrom,readonly=on -device ide-cd,drive=iso,bootindex=1 \
        -device virtio-vga,xres=1280,yres=800 -device qemu-xhci -device usb-tablet -device usb-kbd \
        -nic user,model=virtio-net-pci -device virtio-rng-pci \
        -vnc 127.0.0.1:0 -daemonize -pidfile qemu.pid
fi

if ! en_marche web.pid; then
    rm -rf web && cp -rL /usr/share/novnc web
    echo '<!DOCTYPE html><title>BinixX OS</title><meta http-equiv="refresh" content="0; url=vnc.html?autoconnect=1&resize=scale&reconnect=1">' >web/index.html
    setsid nohup websockify --web "${PWD}/web" 127.0.0.1:6080 127.0.0.1:5900 >web.log 2>&1 </dev/null &
    echo $! >web.pid
fi
for _ in $(seq 20); do if curl -fs -o /dev/null http://127.0.0.1:6080/; then break; fi; sleep 0.5; done
curl -fs -o /dev/null http://127.0.0.1:6080/ || arreter "L'écran ne s'ouvre pas : $(tail -n 3 web.log)"
dire "✓ Prêt : onglet « Ports », ligne « BinixX OS », icône du globe"
