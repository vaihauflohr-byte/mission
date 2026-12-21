#!/usr/bin/env python3
"""Empreinte de chaque texte du mode lecture, notée dans donnees/lecture.js (champ « h »).

L'adresse d'un texte porte son empreinte (lecture/….html?v=<h>, voir adresseLecture dans assets/app.js) : un texte
qui n'a pas changé garde la même adresse d'une mise en ligne à l'autre. L'application, qui garde toutes les études sur
l'appareil pour qu'elles se lisent sans réseau, ne retélécharge donc que les textes retouchés.

À relancer après toute retouche d'un fichier de lecture/ : convertir.py le fait de lui-même, et ce script le refait
pour tous les textes (utile après une retouche à la main).

    python3 outils/lecture/empreintes.py
"""
import hashlib
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
INDEX = RACINE / "donnees" / "lecture.js"
ENTETE = "/* Généré par outils/lecture/convertir.py : documents qui ont une version lecture. */\n"


def empreinte(f):
    """Les huit premiers chiffres du SHA-1 du fichier lecture/<f>.html, tel qu'il est sur le disque."""
    return hashlib.sha1((RACINE / "lecture" / f"{f}.html").read_bytes()).hexdigest()[:8]


def poser(index):
    """Note l'empreinte de chaque document de l'index (dictionnaire de donnees/lecture.js)."""
    for f, x in index.items():
        x["h"] = empreinte(f)
    return index


def ecrire(index):
    INDEX.write_text(ENTETE + "window.LECTURE = "
                     + json.dumps(dict(sorted(index.items())), ensure_ascii=False, separators=(",", ":")) + ";\n",
                     encoding="utf-8")


def main():
    src = INDEX.read_text(encoding="utf-8")
    index = json.loads(src[src.index("{"):src.rindex("}") + 1])
    avant = {f: x.get("h") for f, x in index.items()}
    poser(index)
    changees = [f for f, x in index.items() if avant[f] != x["h"]]
    if changees:
        ecrire(index)
    print(f"{len(index)} textes, {len(changees)} empreinte(s) changée(s)")


if __name__ == "__main__":
    main()
