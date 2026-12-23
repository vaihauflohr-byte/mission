#!/usr/bin/env python3
"""La Bible en BD : prépare une bande dessinée pour le site.

    python3 outils/bd/decouper.py outils/bd/samson.json <dossier des bandes>

Le dossier contient une bande verticale de 1000 px de large par chapitre (samson-01.jpg…), la couverture (samson-00.jpg)
et la page de fin (samson-16.jpg), montées par outils/bd/montage/. Les textes de chaque bande, dans l'ordre de lecture et
avec leur hauteur, sont à côté de la fiche : samson-textes.json.
Chaque bande est coupée en tranches d'environ 1400 px, toujours dans le blanc (ou le noir) entre deux cases : rien ne se
voit à la lecture, le téléphone charge la suite au fur et à mesure, et une grande image ne remplit pas sa mémoire.
Écrit assets/images/bd/<id>/NN-K.webp, v00.webp (la petite couverture) et donnees/bd.js (titres, références, tranches : hauteur, couleur du blanc et
texte, lu par les lecteurs d'écran et par la recherche du site)."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
BLANCS = [(247, 242, 232), (22, 18, 16)]      # le blanc entre les cases : crème le jour, noir la nuit
VISEE, MINI, MAXI, QUALITE = 1400, 650, 2300, 72


def coupes(a):
    """Les rangées où couper : des rangées entièrement de la couleur du blanc, au milieu d'un espace libre."""
    H = a.shape[0]
    libre = np.zeros(H, bool)
    for c in BLANCS:
        libre |= (np.abs(a.astype(np.int16) - np.array(c, np.int16)).max(axis=(1, 2)) < 16)
    milieux, y = [], 0
    while y < H:
        if libre[y]:
            z = y
            while z < H and libre[z]:
                z += 1
            if z - y >= 8:
                milieux.append((y + z) // 2)
            y = z
        else:
            y += 1
    sortie, debut = [], 0
    while H - debut > MAXI or (H - debut > VISEE + MINI):
        choix = [m for m in milieux if debut + MINI <= m <= min(debut + MAXI, H - MINI)]
        if not choix:
            loin = [m for m in milieux if m > debut + MAXI and m <= H - 60]
            if not loin:
                break
            choix = loin[:1]
        m = min(choix, key=lambda v: abs(v - debut - VISEE))
        sortie.append(m)
        debut = m
    return sortie


def fond(a, y):
    """La couleur du blanc sur la rangée y (pour qu'aucun trait ne paraisse entre deux tranches)."""
    r = np.median(a[min(max(y, 0), a.shape[0] - 1)].astype(np.int16), axis=0)
    return 1 if np.abs(r - np.array(BLANCS[1])).max() < 40 else 0


def main():
    fiche = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    source = Path(sys.argv[2])
    ident = fiche["id"]
    textes = json.loads(Path(sys.argv[1]).with_name(f"{ident}-textes.json").read_text(encoding="utf-8"))
    dossier = RACINE / "assets/images/bd" / ident
    dossier.mkdir(parents=True, exist_ok=True)
    for f in dossier.glob("[0-9][0-9]-*.webp"):
        f.unlink()
    total = 0

    def tranches(num):
        nonlocal total
        a = np.asarray(Image.open(source / f"{ident}-{num:02d}.jpg").convert("RGB"))
        bords = [0, *coupes(a), a.shape[0]]
        sortie = []
        for k, (y0, y1) in enumerate(zip(bords, bords[1:]), 1):
            f = dossier / f"{num:02d}-{k}.webp"
            Image.fromarray(a[y0:y1]).save(f, "WEBP", quality=QUALITE, method=6)
            total += f.stat().st_size
            dits = [t for y, t in textes.get(f"{num:02d}", []) if y0 <= y < y1]
            sortie.append([y1 - y0, fond(a, y1 - 1), " ".join(dits)])
        corps = [(dossier / f"{num:02d}-{k}.webp").read_bytes() for k in range(1, len(bords))]
        # l'empreinte des images va dans leur adresse (?v=…) : un chapitre refait remplace l'ancien sur les appareils
        return sortie, sum(map(len, corps)), hashlib.md5(b"".join(corps)).hexdigest()[:6]

    for c in fiche["chapitres"]:
        c["i"], c["o"], c["v"] = tranches(c["n"])
    if fiche.get("fin"):
        fiche["fin"]["i"], fiche["fin"]["o"], fiche["fin"]["v"] = tranches(fiche["fin"]["n"])
    im = Image.open(source / f"{ident}-00.jpg").convert("RGB")
    im.resize((480, round(480 * im.height / im.width)), Image.LANCZOS).save(dossier / "v00.webp", "WEBP", quality=74, method=6)
    # le reste du dossier est posé à la main : v01.webp… (une vignette 3:4 par chapitre, 480 px), tete.webp (la photo de la page)
    fiche["o"] = total + sum(f.stat().st_size for f in [*dossier.glob("v*.webp"), *dossier.glob("tete.webp")])
    toutes = [fiche]
    sortie = RACINE / "donnees/bd.js"
    if sortie.exists():
        t = sortie.read_text(encoding="utf-8")
        toutes = [x if x["id"] != ident else fiche for x in json.loads(t[t.index("["):t.rindex("]") + 1])]
        if ident not in [x["id"] for x in toutes]:
            toutes.append(fiche)
    sortie.write_text("/* La Bible en BD : fait par outils/bd/decouper.py */\nwindow.BD = " + json.dumps(toutes, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    n = sum(len(c["i"]) for c in fiche["chapitres"])
    hauteurs = [t[0] for c in fiche["chapitres"] for t in c["i"]]
    print(f"{ident} : {len(fiche['chapitres'])} chapitres, {n} tranches de {min(hauteurs)} à {max(hauteurs)} px, {total / 1e6:.1f} Mo ; donnees/bd.js {sortie.stat().st_size / 1e3:.0f} ko")


if __name__ == "__main__":
    main()
