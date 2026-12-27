// Les commandes envoyées à binixx-barre-vivante. Plasma les passe à un shell : tout texte y voyage en hexadécimal (UTF-8), si bien
// qu'aucun caractère tapé ne peut y être lu comme une commande.
var OUTIL = "/usr/libexec/binixx/binixx-barre-vivante";
var GESTES = ["verrouiller", "redemarrer", "eteindre"];

function hexa(texte) {
    var octets, sortie = "";
    try {
        octets = encodeURIComponent(String(texte));
    } catch (erreur) { // moitié d'emoji
        return "";
    }
    for (var i = 0; i < octets.length; i++) {
        if (octets[i] === "%") {
            sortie += octets.substr(i + 1, 2).toLowerCase();
            i += 2;
        } else {
            sortie += ("0" + octets.charCodeAt(i).toString(16)).slice(-2);
        }
    }
    return sortie;
}

function accueil() { return OUTIL + " accueil"; }
function chercher(texte) { return OUTIL + " chercher " + hexa(texte); }
function fichiers(texte) { return OUTIL + " fichiers " + hexa(texte); }
function ouvrir(action) { return OUTIL + " ouvrir " + hexa(JSON.stringify(action)); }
function session(geste) { return GESTES.indexOf(geste) >= 0 ? OUTIL + " session " + geste : ""; }
function demande(ordre, nom) { return /^[a-z_]+$/.test(nom) ? OUTIL + " " + ordre + " " + nom : ""; }
function annuler() { return OUTIL + " annuler"; }
