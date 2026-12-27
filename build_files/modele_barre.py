"""Allège le modèle de la barre (docs/barre-ia.md) : modele_barre.py DOSSIER_SOURCE DOSSIER_CIBLE.

Source : model.safetensors et tokenizer.json de intfloat/multilingual-e5-small (MIT). Les poids passent de 32 à 8 bits, et le vocabulaire
ne garde que les morceaux de mots en alphabet latin : 470 Mo deviennent environ 65 Mo, pour un sens presque identique."""

import json
import os
import struct
import sys

import numpy as np

COUCHES = {"q": "attention.self.query", "k": "attention.self.key", "v": "attention.self.value", "o": "attention.output.dense",
           "i": "intermediate.dense", "s": "output.dense"}
NORMES = {"na": "attention.output.LayerNorm", "ns": "output.LayerNorm"}
PLACES = 130


class Source:
    def __init__(self, chemin):
        with open(chemin, "rb") as fichier:
            taille = struct.unpack("<Q", fichier.read(8))[0]
            self.tables = json.loads(fichier.read(taille))
        self.octets = np.memmap(chemin, np.uint8, "r", 8 + taille)

    def lire(self, nom):
        table = self.tables[nom]
        if table["dtype"] != "F32":
            raise SystemExit(f"{nom} : {table['dtype']} au lieu de F32")
        debut, fin = table["data_offsets"]
        return np.frombuffer(self.octets[debut:fin].tobytes(), "<f4").reshape(table["shape"])


def en_entiers(table):
    echelle = np.abs(table).max(1) / 127
    echelle[echelle == 0] = 1
    return np.round(table / echelle[:, None]).astype(np.int8), echelle.astype(np.float32)


def latin(morceau):
    return all(c == "▁" or ord(c) < 0x250 or c in "’‘“”«»…–—€" for c in morceau)


def main(source, cible):
    with open(os.path.join(source, "tokenizer.json"), encoding="utf-8") as fichier:
        vocabulaire = json.load(fichier)["model"]["vocab"]
    gardes = [rang for rang, (mot, _) in enumerate(vocabulaire) if rang < 4 or latin(mot)]
    modele, poids = Source(os.path.join(source, "model.safetensors")), {}
    poids["mots"], poids["mots_echelle"] = en_entiers(modele.lire("embeddings.word_embeddings.weight")[gardes])
    poids["places"] = modele.lire("embeddings.position_embeddings.weight")[:PLACES]
    poids["genre"] = modele.lire("embeddings.token_type_embeddings.weight")[0]
    poids["norme"], poids["norme_b"] = (modele.lire(f"embeddings.LayerNorm.{x}") for x in ("weight", "bias"))
    for c in range(12):
        for court, long in COUCHES.items():
            poids[f"{court}{c}"], poids[f"{court}{c}_echelle"] = en_entiers(modele.lire(f"encoder.layer.{c}.{long}.weight"))
            poids[f"{court}{c}_b"] = modele.lire(f"encoder.layer.{c}.{long}.bias")
        for court, long in NORMES.items():
            poids[f"{court}{c}"], poids[f"{court}{c}_b"] = (modele.lire(f"encoder.layer.{c}.{long}.{x}") for x in ("weight", "bias"))
    os.makedirs(cible, exist_ok=True)
    np.savez(os.path.join(cible, "modele.npz"), **poids)
    with open(os.path.join(cible, "mots.json"), "w", encoding="utf-8") as fichier:
        json.dump([[vocabulaire[r][0], round(vocabulaire[r][1], 4)] for r in gardes], fichier, ensure_ascii=False, separators=(",", ":"))
    print(f"modèle de la barre : {len(gardes)} morceaux de mots sur {len(vocabulaire)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
