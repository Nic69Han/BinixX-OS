// Les espaces de bureau : leurs noms, leurs lieux, ceux qu'on propose. Aucune dépendance à KWin (testé par tests/themes/test_espaces.py).
.pragma library

const PROPOSES = ["Travail", "Maison", "Jeux"];
const MAXIMUM = 8;
const LONGUEUR = 24;

// Le lieu d'un espace d'après son nom ; sinon le premier lieu libre. Le premier espace, celui de toujours, est le parc.
const MOTS = [
    ["ville", /travail|bureau|boulot|entreprise|societe|compta/],
    ["maison", /maison|famille|enfant|perso|chez/],
    ["roue", /jeu|gaming|loisir|musique|film|video/],
    ["voilier", /vacance|voyage|week|mer|plage/],
    ["grue", /projet|chantier|atelier|travaux|client/],
    ["phare", /etude|ecole|cours|recherche|memoire/],
    ["montagne", /sport|photo|nature|montagne|rando/],
];

function simple(nom) { return nom.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim(); }

// KWin nomme lui-même les espaces sans nom : « Bureau 2 », « Desktop 2 »
function nomAffiche(nom, rang) {
    const propre = (nom || "").trim();
    if (propre && !/^(Bureau|Desktop) \d+$/i.test(propre))
        return propre;
    return rang === 0 ? "Accueil" : "Espace " + (rang + 1);
}

function lieux(noms) {
    const pris = noms.map((nom, i) => i === 0 ? "parc" : (MOTS.find(m => m[1].test(simple(nom))) || [""])[0]);
    return pris.map(lieu => {
        if (!lieu) {
            lieu = (MOTS.slice().reverse().find(m => pris.indexOf(m[0]) < 0) || MOTS[0])[0];
            pris[pris.indexOf("")] = lieu;
        }
        return lieu;
    });
}

// Le lieu à montrer sur le fond d'écran : aucun dans le premier espace
function lieuCourant(noms, rang) {
    return rang > 0 && rang < noms.length ? lieux(noms.map(nomAffiche))[rang] : "";
}

// Les espaces du PC, puis ceux qu'on propose tant qu'il y en a peu, puis la place d'un nouveau
function places(espaces) {
    const noms = espaces.map(e => e.nom);
    const connus = noms.map(simple);
    const propositions = PROPOSES.filter(p => connus.indexOf(simple(p)) < 0).slice(0, Math.max(0, PROPOSES.length + 1 - noms.length));
    const dessins = lieux(noms.concat(propositions, noms.length < MAXIMUM ? ["\u2060"] : []));
    const liste = espaces.map((e, i) => Object.assign({ genre: "espace", rang: i, lieu: dessins[i] }, e));
    propositions.forEach(nom => liste.push({ genre: "propose", rang: -1, nom: nom, lieu: dessins[liste.length], courant: false, fenetres: [] }));
    if (noms.length < MAXIMUM)
        liste.push({ genre: "nouveau", rang: -1, nom: "Nouvel espace", lieu: dessins[liste.length], courant: false, fenetres: [] });
    return liste;
}

function nomValable(nom, autres) {
    const propre = nom.replace(/\s+/g, " ").trim().slice(0, LONGUEUR);
    return propre && autres.map(simple).indexOf(simple(propre)) < 0 ? propre : "";
}

// Le chemin le plus court pour amener la place `i` en haut
function tour(actuel, i, n) {
    const vise = -360 * i / n;
    return actuel + ((vise - actuel) % 360 + 540) % 360 - 180;
}
