#!/usr/bin/env python3
"""Fabrique donnees/palettes.js : la teinte de chaque étude et de chaque série, pour la palette du mode lecture.

    python3 outils/palettes/construire.py            # écrit donnees/palettes.js
    python3 outils/palettes/construire.py --planche  # écrit aussi une planche de contrôle (HTML) à regarder

La teinte vient de la photo de l'étude (assets/images/p/<nom>.webp) : on cherche la couleur qui y pèse le plus, en
comptant davantage les couleurs vives que les gris. Une forêt donne un vert, un désert un ocre, la mer un bleu.
Quand la photo est en noir et blanc (les gravures d'Historacles) ou qu'elle trompe, la teinte est choisie à la main
dans outils/palettes/choix.json : { "<nom de l'image>": [teinte 0-359, force 0-100, "ambiance"] }.
Chaque entrée de donnees/palettes.js vaut [teinte, force] ; assets/palette.js en tire les couleurs.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
IMAGES = RACINE / "assets" / "images"
CHOIX = Path(__file__).resolve().parent / "choix.json"
SORTIE = RACINE / "donnees" / "palettes.js"


def oklab(rvb):
    """rvb : tableau (n, 3) de 0 à 1 (sRGB) → L, chroma, teinte en degrés."""
    lin = np.where(rvb <= 0.04045, rvb / 12.92, ((rvb + 0.055) / 1.055) ** 2.4)
    l = np.cbrt(0.4122214708 * lin[:, 0] + 0.5363325363 * lin[:, 1] + 0.0514459929 * lin[:, 2])
    m = np.cbrt(0.2119034982 * lin[:, 0] + 0.6806995451 * lin[:, 1] + 0.1073969566 * lin[:, 2])
    s = np.cbrt(0.0883024619 * lin[:, 0] + 0.2817188376 * lin[:, 1] + 0.6299787005 * lin[:, 2])
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360


def teinte_image(chemin):
    """→ (teinte, force) ou None si la photo est grise."""
    im = Image.open(chemin).convert("RGB").resize((64, 48), Image.LANCZOS)
    L, C, H = oklab(np.asarray(im, dtype=np.float64).reshape(-1, 3) / 255)
    utile = (L > 0.18) & (L < 0.96)
    if utile.sum() < 200:
        utile = np.ones_like(L, dtype=bool)
    poids = np.where(utile, C ** 1.5, 0)
    moyenne = float((C * utile).sum() / max(1, utile.sum()))
    if moyenne < 0.012 or poids.sum() == 0:
        return None
    # histogramme des teintes (pas de 5°), lissé en rond ; la teinte retenue est le centre de gravité du pic
    histo = np.bincount((H // 5).astype(int) % 72, weights=poids, minlength=72)
    noyau = np.array([1, 2, 3, 4, 3, 2, 1], dtype=float)
    lisse = sum(np.roll(histo, d) * w for d, w in zip(range(-3, 4), noyau))
    pic = int(lisse.argmax())
    ecart = (H - (pic * 5 + 2.5) + 180) % 360 - 180
    lobe = utile & (np.abs(ecart) <= 25)
    w = poids * lobe
    angle = np.radians(H)
    teinte = float(np.degrees(np.arctan2((np.sin(angle) * w).sum(), (np.cos(angle) * w).sum())) % 360)
    # force : la vivacité du pic et sa place dans l'image
    vif = float((C * w).sum() / max(1e-9, w.sum()))
    part = float(w.sum() / poids.sum())
    force = 100 * min(1.0, max(0.0, vif / 0.085)) * (0.55 + 0.45 * min(1.0, part / 0.5))
    return round(teinte) % 360, int(round(min(100, max(30, force))))


def main():
    src = (RACINE / "donnees" / "bibliotheque.js").read_text(encoding="utf-8")
    biblio = json.loads(src[src.index("=") + 1:].strip().rstrip(";"))
    choix = json.loads(CHOIX.read_text(encoding="utf-8")) if CHOIX.exists() else {}
    palettes, lignes = {}, []
    for s in biblio["series"]:
        noms = [(s.get("image"), s["titre"], None)] + [(l.get("image"), l["titre"], s.get("image")) for l in s["lecons"]]
        for nom, titre, repli in noms:
            if not nom or nom in palettes:
                continue
            source = "photo"
            if nom in choix:
                p, source = (choix[nom][0], choix[nom][1]), "choix : " + (choix[nom][2] if len(choix[nom]) > 2 else "")
            else:
                petite = IMAGES / "p" / f"{nom}.webp"
                fichier = petite if petite.exists() else IMAGES / f"{nom}.webp"
                p = teinte_image(fichier) if fichier.exists() else None
                if p is None:           # photo grise : la teinte de la série, en plus discret
                    p, source = ((palettes[repli][0], 35) if repli in palettes else None), "série (photo grise)"
            if p is None:
                lignes.append((nom, titre, None, "aucune"))
                continue
            palettes[nom] = [int(p[0]), int(p[1])]
            lignes.append((nom, titre, palettes[nom], source))
    SORTIE.write_text("/* Généré par outils/palettes/construire.py : [teinte, force] de la palette de chaque étude. */\n"
                      "window.PALETTES = " + json.dumps(palettes, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    sans = [l for l in lignes if l[2] is None]
    print(f"{len(palettes)} palettes ; sans palette : {len(sans)} {[l[0] for l in sans][:8]}")
    if "--planche" in sys.argv:
        planche = Path(sys.argv[sys.argv.index("--planche") + 1]) if len(sys.argv) > sys.argv.index("--planche") + 1 else Path("/tmp/planche-palettes.html")
        cases = "".join(
            f'<figure data-p="{p[0]},{p[1]}"><img src="{(IMAGES / "p" / (nom + ".webp")).as_uri() if (IMAGES / "p" / (nom + ".webp")).exists() else (IMAGES / (nom + ".webp")).as_uri()}">'
            f'<div class="b"></div><figcaption>{nom}<br>{titre[:34]}<br><small>{p[0]}° · {p[1]} · {source}</small></figcaption></figure>'
            for nom, titre, p, source in lignes if p)
        planche.write_text(f"""<!doctype html><meta charset="utf-8"><title>Palettes</title>
<style>body{{font:11px/1.25 sans-serif;margin:8px;display:grid;grid-template-columns:repeat(8,1fr);gap:6px}}figure{{margin:0;border:1px solid #ccc}}
img{{display:block;width:100%;aspect-ratio:4/3;object-fit:cover}}.b{{display:flex;height:26px}}.b i{{flex:1}}figcaption{{padding:2px 3px;overflow:hidden;white-space:nowrap}}</style>
{cases}<script src="{(RACINE / 'assets' / 'palette.js').as_uri()}"></script>
<script>document.querySelectorAll("figure").forEach((f) => {{ const [t, k] = f.dataset.p.split(",").map(Number), c = MissionPalette.couleurs(t, k);
  f.querySelector(".b").innerHTML = ["barre", "accent", "pale", "fond"].map((n) => `<i style="background:${{c.clair[n]}}"></i>`).join("") + ["fond", "pale", "accent"].map((n) => `<i style="background:${{c.nuit[n]}}"></i>`).join(""); }});</script>""", encoding="utf-8")
        print("planche :", planche)


if __name__ == "__main__":
    main()
