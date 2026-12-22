#!/usr/bin/env python3
"""Illustrations d'Historacles et Prophétie : celles des dépliants, en grand, teintées dans la couleur de l'étude.

    python3 outils/images/historacles.py            # refait les images du site
    python3 outils/images/historacles.py --planche  # écrit aussi une planche de contrôle (/tmp/historacles.jpg)

Les dépliants n'ont que de petites images grises (187 × 240). Elles ont été agrandies quatre fois une fois pour toutes
(décembre 2026, Real-ESRGAN x4plus calculé sur le processeur, puis mêlé pour moitié à un agrandissement ordinaire,
pour garder le grain de l'original) : outils/images/historacles/01.webp … 24.webp, en gris, 748 × 960.
Ici, on les cadre et on les teinte : les ombres et les lumières prennent la teinte choisie pour l'étude dans
outils/palettes/choix.json (« historacles-8 » : l'or du royaume), la même que celle de sa page.

  assets/images/historacles-<n>.webp          800 × 600   toute la largeur du dessin (vignettes, tête de la lecture)
  assets/images/shorts/historacles-<n>.webp   720 × 1280  le dessin entier en haut, qui se fond dans sa couleur

Puis : python3 outils/photos/petites.py (les vignettes) et python3 outils/couvertures/construire.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
SOURCES = Path(__file__).resolve().parent / "historacles"
IMAGES = RACINE / "assets" / "images"
CHOIX = json.loads((RACINE / "outils" / "palettes" / "choix.json").read_text(encoding="utf-8"))
# hauteur du cadrage 4:3 dans le dessin (0 : le haut, 100 : le bas) : les visages d'abord
HAUT = {1: 30, 2: 78, 3: 10, 4: 15, 5: 14, 6: 10, 7: 8, 8: 20, 9: 48, 10: 28, 11: 47, 12: 68, 13: 72, 14: 47, 15: 8, 16: 3,
        17: 36, 18: 80, 19: 5, 20: 40, 21: 3, 22: 14, 23: 20, 24: 45}
# le short de l'étude 1 a sa propre photo (la porte de Babylone) : on n'y touche pas
SANS_SHORT = {1}


def rvb(L, C, H):
    """OKLCH → sRGB de 0 à 1 (tableaux)."""
    a, b = C * np.cos(np.radians(H)), C * np.sin(np.radians(H))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = np.stack([4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s], axis=-1).clip(0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def teinter(gris, teinte, force):
    """Le gris de 0 à 255 devient un camaïeu : ombres profondes, lumières presque blanches, la couleur au milieu."""
    k = 0.35 + 0.65 * force / 100
    x = np.linspace(0, 1, 256)
    clarte = 0.17 + 0.80 * x ** 0.92
    chroma = (0.026 + 0.072 * np.sin(np.pi * x ** 0.85)) * k
    table = (rvb(clarte, chroma, teinte) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(table[np.asarray(gris)])


def etaler(gris):
    """Contraste : les 1 % les plus sombres et les plus clairs servent de bornes."""
    a = np.asarray(gris, dtype=np.float32)
    bas, haut = np.percentile(a, (1, 99))
    return Image.fromarray(((a - bas) / max(1, haut - bas) * 255).clip(0, 255).astype(np.uint8))


def fondre(im, hauteur, teinte, force):
    """Le dessin entier en haut d'une image verticale ; son bas se fond dans la couleur sombre de l'étude."""
    L = im.width
    fond = (rvb(np.array([0.19]), np.array([0.045 * (0.35 + 0.65 * force / 100)]), teinte)[0] * 255)
    toile = np.empty((hauteur, L, 3), dtype=np.float32)
    toile[:] = fond
    h = im.height
    voile = np.ones(h, dtype=np.float32)
    debut = int(h * 0.60)
    voile[debut:] = np.cos(np.linspace(0, np.pi / 2, h - debut)) ** 1.4
    toile[:h] = np.asarray(im, dtype=np.float32) * voile[:, None, None] + fond * (1 - voile[:, None, None])
    return Image.fromarray(toile.clip(0, 255).astype(np.uint8))


def main():
    vues = []
    for f in sorted(SOURCES.glob("[0-9][0-9].webp")):
        n = int(f.stem)
        teinte, force = CHOIX[f"historacles-{n}"][:2]
        gris = etaler(Image.open(f).convert("L"))
        h = round(gris.width * 3 / 4)
        y = round((gris.height - h) * HAUT[n] / 100)
        large = teinter(gris.crop((0, y, gris.width, y + h)).resize((800, 600), Image.LANCZOS), teinte, force)
        large.save(IMAGES / f"historacles-{n}.webp", "WEBP", quality=80, method=6)
        debout = fondre(teinter(gris.resize((720, round(gris.height * 720 / gris.width)), Image.LANCZOS), teinte, force), 1280, teinte, force)
        if n not in SANS_SHORT:
            debout.save(IMAGES / "shorts" / f"historacles-{n}.webp", "WEBP", quality=78, method=6)
        vues.append((large, debout))
    print(len(vues), "illustrations teintées")
    if "--planche" in sys.argv:
        toile = Image.new("RGB", (12 * 200, 4 * 150 + 2 * 340 + 40), "white")
        for i, (large, debout) in enumerate(vues):
            toile.paste(large.resize((192, 144)), ((i % 12) * 200, (i // 12) * 150))
            toile.paste(debout.resize((190, 338)), ((i % 12) * 200, 320 + (i // 12) * 345))
        toile.save("/tmp/historacles.jpg", quality=88)


if __name__ == "__main__":
    main()
