#!/usr/bin/env python3
"""Dessins des espaces de bureau (docs/espaces.md) : les lieux posés sur la planète, l'arbre, le halo et les trois pictogrammes.

Chaque lieu existe de jour et de nuit : la scène superpose les deux et fond l'un dans l'autre, comme les sols d'« Horizon ». Le sol est à
y = 0 et le dessin descend un peu dessous, pour rester ancré quand la planète tourne. Aucune image tierce.

    python3 branding/espaces.py [dossier]
"""
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "system_files/usr/share/kwin/effects/binixx-espaces/contents/images"
CADRE = (-80, -150, 160, 160)       # le même pour tous les lieux ; PIED de Planete.qml : 150 / 160
TEINTES = {"jour": ("#14386f", "#cfe4ff"), "nuit": ("#070d22", "#ffd08a")}
AUBE = "#ffb27a"


def _svg(cadre, corps):
    x, y, l, h = cadre
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{l * 2}" height="{h * 2}" viewBox="{x} {y} {l} {h}">{corps}</svg>\n')


def _bloc(x, l, h, c):
    return f'<path d="M{x} 6V{3 - h}q0-3 3-3h{l - 6}q3 0 3 3V6z" fill="{c}"/>'


def _fenetres(x, h, l, n, c):
    pas = (l - 10) / n
    return "".join(f'<rect x="{x + 7 + i * pas:.1f}" y="{y - h}" width="6" height="8" rx="1" fill="{c}"/>'
                   for y in range(12, h - 8, 16) for i in range(n))


def _arbre(x, e, c):
    return (f'<rect x="{x - 1.5 * e:.1f}" y="{-16 * e:.1f}" width="{3 * e:.1f}" height="{16 * e + 5:.1f}" fill="{c}"/>'
            f'<ellipse cx="{x}" cy="{-28 * e:.1f}" rx="{11 * e:.1f}" ry="{17 * e:.1f}" fill="{c}"/>')


def parc(c, v):
    return (_arbre(-22, 1.3, c) + _arbre(4, 1.8, c) + f'<path d="M30-13h34v3.500H30zM34-10h3V5h-3zM57-10h3V5h-3zM30-21h34v3.500H30z" fill="{c}"/>')


def ville(c, v):
    return "".join(_bloc(x, l, h, c) + _fenetres(x, h, l, n, v) for x, l, h, n in ((-66, 30, 58, 2), (-32, 34, 106, 3), (6, 28, 76, 2), (38, 32, 44, 2)))


def maison(c, v):
    return (f'<path d="M20-70h10v26H20zM-46-40-6-78q2-2 4 0l40 38z" fill="{c}"/>' + _bloc(-38, 68, 42, c) +
            f'<rect x="-26" y="-31" width="15" height="15" rx="2" fill="{v}"/><path d="M2 5v-32q0-3 3-3h9q3 0 3 3V5z" fill="{v}"/>' +
            _arbre(56, 1.6, c) + _arbre(-60, 1.1, c))


def roue(c, v):
    import math
    rayons, nacelles = "", ""
    for i in range(8):
        a = math.pi * i / 4 + math.pi / 8
        x, y = 50 * math.cos(a), -76 + 50 * math.sin(a)
        rayons += f'<path d="M0-76 {x:.1f} {y:.1f}" stroke="{c}" stroke-width="2"/>'
        nacelles += f'<rect x="{x - 7:.1f}" y="{y - 2:.1f}" width="14" height="13" rx="5" fill="{AUBE if i % 2 else v}" stroke="{c}" stroke-width="2"/>'
    return (f'<path d="M0-76-26 6M0-76 26 6" stroke="{c}" stroke-width="6" stroke-linecap="round"/>{rayons}'
            f'<circle cy="-76" r="50" fill="none" stroke="{c}" stroke-width="5"/>{nacelles}<circle cy="-76" r="8" fill="{c}"/>')


def voilier(c, v):
    return (f'<path d="M-3-104h5V-18h-5z" fill="{c}"/><path d="M6-102Q50-62 46-28H6z" fill="{AUBE}"/><path d="M-7-88Q-36-54-34-28H-7z" fill="{v}"/>'
            f'<path d="M-46-20h98q-8 26-22 26h-54q-16 0-22-26z" fill="{c}"/>')


def grue(c, v):
    return (_bloc(-6, 54, 52, c) + _fenetres(-6, 52, 54, 4, v) +
            f'<path d="M-38 5V-128M-66-112H66M-38-130 46-112M-38-130-62-112" stroke="{c}" stroke-width="5" fill="none" stroke-linejoin="round"/>'
            f'<path d="M44-112v36" stroke="{c}" stroke-width="2"/><rect x="31" y="-76" width="26" height="10" rx="2" fill="{AUBE}"/>')


def phare(c, v):
    return (f'<path d="M-50 6q14-22 50-22T52 6z" fill="{c}"/><path d="M-17-12-10-92h20l7 80z" fill="{c}"/>'
            f'<path d="M-14.300-42l1.900-22h24.800l1.900 22z" fill="{v}"/><path d="M-15-96h30v5h-30zM-12-114Q0-128 12-114z" fill="{c}"/>'
            f'<rect x="-9" y="-114" width="18" height="18" fill="{AUBE}"/>')


def montagne(c, v):
    return (f'<path d="M-74 6-22-92q4-7 8 0l22 40 16-24q4-6 8 0L74 6z" fill="{c}"/>'
            f'<path d="M-36-66-22-92q4-7 8 0l14 25-9 7-8-8-9 9z" fill="{v}"/>' + _arbre(-52, .9, c) + _arbre(52, 1, c))


LIEUX = {"parc": parc, "ville": ville, "maison": maison, "roue": roue, "voilier": voilier, "grue": grue, "phare": phare, "montagne": montagne}
TRAITS = {"plus": '<path d="M12 5v14M5 12h14"/>', "croix": '<path d="M6 6l12 12M18 6 6 18"/>',
          "crayon": '<path d="M4 20l1-5L16.500 3.500a2 2 0 0 1 3 0l1 1a2 2 0 0 1 0 3L9 19z"/>'}


def dessins():
    """{nom de fichier : SVG}"""
    faits = {}
    for moment, (silhouette, lumiere) in TEINTES.items():
        for nom, dessin in LIEUX.items():
            faits[f"{nom}-{moment}.svg"] = _svg(CADRE, dessin(silhouette, lumiere))
        faits[f"arbre-{moment}.svg"] = _svg((-12, -46, 24, 52), _arbre(0, 1, silhouette))
    for nom, trait in TRAITS.items():
        for teinte, couleur in (("clair", "#f5f6fa"), ("sombre", "#1d1f2a")):
            faits[f"{nom}-{teinte}.svg"] = _svg((0, 0, 24, 24), f'<g fill="none" stroke="{couleur}" stroke-width="2.200" stroke-linecap="round" '
                                                                f'stroke-linejoin="round">{trait}</g>')
    # la lumière autour de la planète : le bord de la planète est à 100 / 150 du halo
    faits["halo.svg"] = _svg((-150, -150, 300, 300), '<defs><radialGradient id="h" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="150">'
                             '<stop offset=".62" stop-color="#fff" stop-opacity=".75"/><stop offset=".76" stop-color="#fff" stop-opacity=".28"/>'
                             '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs><circle r="150" fill="url(#h)"/>')
    return faits


def main():
    dossier = Path(sys.argv[1]) if len(sys.argv) > 1 else DOSSIER
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, svg in dessins().items():
        (dossier / nom).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
