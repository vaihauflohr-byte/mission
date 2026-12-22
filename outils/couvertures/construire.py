#!/usr/bin/env python3
"""Couvertures des séries : une par série, comme un livret, pour les étagères de l'accueil et la tête de la page de série.

    python3 outils/couvertures/construire.py

Lit outils/couvertures/choix.json : pour chaque série, la photo (« image » : un fichier de assets/images/, sans .webp ;
« @21 » : l'illustration 21 des Historacles), son cadrage (« x », « y » en %, 50 = au milieu ; « zoom »), et au besoin
« gx », « gy » (le cadrage de la grande photo sur ordinateur, en tête de la page de la série),
« titre » (plus court que celui du catalogue), « marque » (petite étiquette : FAST), « teinte » ([0-359, 0-100], quand la
couleur trouvée dans la photo ne va pas).

Écrit
  assets/images/livrets/<série>.webp   480 × 640, la couverture déjà cadrée
  donnees/couvertures.js               la teinte de chaque couverture, son titre, la grande photo et son cadrage

Après un changement : avancer « donnees/couvertures.js?v= » dans index.html et sw.js.
"""
import json
import sys
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "outils" / "palettes"))
sys.path.insert(0, str(RACINE / "outils" / "images"))
import construire as palettes          # noqa: E402  (teinte_image)
import historacles                     # noqa: E402  (les illustrations agrandies, à teinter)

ICI = Path(__file__).resolve().parent
IMAGES = RACINE / "assets" / "images"
SORTIE = IMAGES / "livrets"
L, H = 480, 640


def cadrer(im, x, y, zoom):
    r = L / H
    if im.width / im.height > r:
        h = im.height / zoom
        w = h * r
    else:
        w = im.width / zoom
        h = w / r
    g, t = (im.width - w) * x / 100, (im.height - h) * y / 100
    return im.crop((round(g), round(t), round(g + w), round(t + h))).resize((L, H), Image.LANCZOS)


def main():
    choix = json.loads((ICI / "choix.json").read_text(encoding="utf-8"))
    src = (RACINE / "donnees" / "bibliotheque.js").read_text(encoding="utf-8")
    biblio = json.loads(src[src.index("=") + 1:].strip().rstrip(";"))
    SORTIE.mkdir(parents=True, exist_ok=True)
    sortie, manque = {}, []
    for s in biblio["series"]:
        c = choix.get(s["id"])
        if not c:
            manque.append(s["id"])
            continue
        x, y, zoom = c.get("x", 50), c.get("y", 50), c.get("zoom", 1)
        nom = c["image"]
        if nom.startswith("@"):
            n = int(nom[1:])
            teinte, force = historacles.CHOIX[f"historacles-{n}"][:2]
            im = historacles.teinter(historacles.etaler(Image.open(historacles.SOURCES / f"{n:02d}.webp").convert("L")), teinte, force)
            nom = f"shorts/historacles-{n}"
            t = (teinte, force)
        else:
            im = Image.open(IMAGES / f"{nom}.webp").convert("RGB")
            t = None
        livret = cadrer(im, x, y, zoom)
        fichier = SORTIE / f"{s['id']}.webp"
        livret.save(fichier, "WEBP", quality=80, method=6)
        t = tuple(c["teinte"]) if "teinte" in c else t or palettes.teinte_image(fichier) or (170, 40)
        e = {"t": list(t), "g": nom, "x": x, "y": y}
        for cle in ("gx", "gy", "titre", "marque"):
            if c.get(cle):
                e[cle] = c[cle]
        sortie[s["id"]] = e
    (RACINE / "donnees" / "couvertures.js").write_text(
        "/* Généré par outils/couvertures/construire.py : la couverture de chaque série (teinte, titre, grande photo et cadrage). */\n"
        "window.COUVERTURES = " + json.dumps(sortie, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    poids = sum(f.stat().st_size for f in SORTIE.glob("*.webp"))
    for f in SORTIE.glob("*.webp"):          # une série retirée emporte sa couverture
        if f.stem not in sortie:
            f.unlink()
    print(len(sortie), "couvertures,", round(poids / 1000), "ko", ("; sans choix : " + ", ".join(manque)) if manque else "")


if __name__ == "__main__":
    main()
