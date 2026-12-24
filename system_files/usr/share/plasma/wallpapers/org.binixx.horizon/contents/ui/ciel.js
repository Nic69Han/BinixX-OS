// Horizon BinixX : de l'heure au ciel. Aucune dépendance à Plasma (testé par tests/themes/test_horizon.py).
.pragma library

// Couleurs et lumières aux moments clés d'une journée type (soleil levé à 7 h, couché à 19 h), mélangées entre deux :
// haut, milieu et bas du ciel ; étoiles ; halo du plein jour, halo de l'aube et du soir, halo de la lune ; sol de jour.
const MOMENTS = [
    [0,    "#0a0e25", "#141c42", "#2c3b7a", 1.0, 0.0,  0.0, 0.9, 0.0],
    [5,    "#0f1636", "#2a3270", "#6c5ca4", 0.9, 0.0,  0.3, 0.5, 0.0],
    [7,    "#1f2d6b", "#7a6fbb", "#ffc3bd", 0.4, 0.1,  1.0, 0.0, 0.2],
    [9,    "#4a8ce4", "#9cc6fb", "#ffe8d2", 0.0, 0.8,  0.3, 0.0, 1.0],
    [13,   "#2f7fe6", "#8abcf9", "#e2efff", 0.0, 1.0,  0.0, 0.0, 1.0],
    [17,   "#3f7fd6", "#a5c1f3", "#ffdcae", 0.0, 0.8,  0.4, 0.0, 1.0],
    [19,   "#1f2f72", "#8660ac", "#ff9d84", 0.3, 0.1,  1.0, 0.0, 0.2],
    [20.5, "#121a40", "#33337a", "#7f5fa8", 0.8, 0.0,  0.4, 0.4, 0.0],
    [22,   "#0b1029", "#182049", "#33407f", 1.0, 0.0,  0.0, 0.9, 0.0],
    [24,   "#0a0e25", "#141c42", "#2c3b7a", 1.0, 0.0,  0.0, 0.9, 0.0],
];
const FIXES = { aube: 7.3, midi: 13, soir: 18.8, nuit: 23 };

function composantes(c) { return [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); }

function melange(a, b, k) {
    if (typeof a === "number")
        return a + (b - a) * k;
    const p = composantes(a), q = composantes(b);
    return "#" + p.map((v, i) => Math.round(v + (q[i] - v) * k).toString(16).padStart(2, "0")).join("");
}

// Lever et coucher du soleil, à l'heure de la montre, à une vingtaine de minutes près : la saison compte (l'hiver il fait
// nuit à 17 h), pas la ville exacte. Latitude de la France ; de l'autre côté de l'équateur si l'heure d'été y est en janvier.
function soleil(date) {
    const annee = date.getFullYear();
    const jour = Math.round((Date.UTC(annee, date.getMonth(), date.getDate()) - Date.UTC(annee, 0, 1)) / 86400000);
    const janvier = new Date(annee, 0, 1).getTimezoneOffset(), juillet = new Date(annee, 6, 1).getTimezoneOffset();
    const ete = (Math.max(janvier, juillet) - date.getTimezoneOffset()) / 60;
    const latitude = (janvier < juillet ? -35 : 46.5) * Math.PI / 180;
    const inclinaison = -23.44 * Math.PI / 180 * Math.cos(2 * Math.PI * (jour + 10) / 365);
    const cosinus = (Math.sin(-0.0145) - Math.sin(latitude) * Math.sin(inclinaison)) / (Math.cos(latitude) * Math.cos(inclinaison));
    const demi = Math.acos(Math.max(-1, Math.min(1, cosinus))) * 12 / Math.PI;
    return { lever: 12.8 + ete - demi, coucher: 12.8 + ete + demi };
}

// L'heure de la journée type qui a le même ciel : le lever devient 7 h, le coucher 19 h.
function heureType(heure, lever, coucher) {
    if (heure >= lever && heure <= coucher)
        return 7 + 12 * (heure - lever) / (coucher - lever);
    const nuit = 24 - (coucher - lever);
    const depuis = heure > coucher ? heure - coucher : heure + 24 - coucher;
    // le crépuscule et l'aube gardent leur durée ; c'est le cœur de la nuit qui s'étire l'hiver
    if (depuis < 3)
        return 19 + depuis;
    if (nuit - depuis < 3)
        return 7 - (nuit - depuis);
    const t = 22 + 6 * (depuis - 3) / (nuit - 6);
    return t >= 24 ? t - 24 : t;
}

// Tout ce que la scène doit savoir. `moment` : « heure » (suit l'horloge) ou un moment fixe.
function etat(date, moment) {
    let heure = date.getHours() + date.getMinutes() / 60 + date.getSeconds() / 3600;
    let s = soleil(date);
    if (FIXES[moment] !== undefined) {
        heure = FIXES[moment];
        s = { lever: 7, coucher: 19 };
    }
    const t = heureType(heure, s.lever, s.coucher);
    let i = 0;
    while (i < MOMENTS.length - 2 && MOMENTS[i + 1][0] <= t)
        i++;
    const a = MOMENTS[i], b = MOMENTS[i + 1], k = (t - a[0]) / (b[0] - a[0]);
    const v = a.map((x, n) => melange(x, b[n], k));
    const jour = (heure - s.lever) / (s.coucher - s.lever);
    const nuit = (heure > s.coucher ? heure - s.coucher : heure + 24 - s.coucher) / (24 - s.coucher + s.lever);
    const leve = jour >= 0 && jour <= 1;
    return {
        type: t, haut: v[1], milieu: v[2], bas: v[3], etoiles: v[4], haloJour: v[5], haloBas: v[6], haloNuit: v[7], solJour: v[8],
        marcheur: 0.07 + 0.86 * heure / 24,             // place du marcheur, en part de la largeur
        soleil: leve ? Math.sin(Math.PI * jour) : -1,   // hauteur du soleil, puis de la lune : 0 à l'horizon, 1 au plus haut
        lune: leve ? -1 : Math.sin(Math.PI * nuit),
    };
}

// Hauteur du sol sous le point `u` (0 à 1), en part de la hauteur de l'écran ; même courbe que branding/horizon.py.
const HAUT_DU_SOL = 0.80, COURBURE = 0.60;
function sol(u) { return HAUT_DU_SOL + (1 - HAUT_DU_SOL) * COURBURE * Math.pow(2 * u - 1, 2); }
