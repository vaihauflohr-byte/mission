#!/usr/bin/env python3
"""Vignettes : une petite version de chaque image, pour les listes (72 à 152 px de large sur un téléphone).

  assets/images/<nom>.webp          (800 × 600)   →  assets/images/p/<nom>.webp          (288 px de large)
  assets/images/shorts/<nom>.webp   (720 × 1280)  →  assets/images/p/shorts/<nom>.webp   (320 px de large)

À relancer après tout ajout ou remplacement d'image : ne refait que ce qui manque ou a changé.
Sans vignette, le site affiche l'image entière (app.js, reessayer) : rien ne casse, c'est seulement plus lourd.
"""
import glob, os, sys
from PIL import Image

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "images")
faites = 0
for motif, dossier, largeur, qualite in (("*.webp", "p", 288, 74), ("shorts/*.webp", "p/shorts", 320, 60)):
    os.makedirs(os.path.join(RACINE, dossier), exist_ok=True)
    for src in sorted(glob.glob(os.path.join(RACINE, motif))):
        dest = os.path.join(RACINE, dossier, os.path.basename(src))
        if os.path.exists(dest) and os.path.getmtime(dest) >= os.path.getmtime(src):
            continue
        im = Image.open(src).convert("RGB")
        im = im.resize((largeur, round(im.height * largeur / im.width)), Image.LANCZOS)
        im.save(dest, "WEBP", quality=qualite, method=6)
        faites += 1
# une vignette dont l'image a disparu s'en va aussi
for dossier, origine in (("p", ""), ("p/shorts", "shorts")):
    for v in glob.glob(os.path.join(RACINE, dossier, "*.webp")):
        if not os.path.exists(os.path.join(RACINE, origine, os.path.basename(v))):
            os.remove(v); print("retirée :", os.path.relpath(v, RACINE))
print(f"{faites} vignette(s) faite(s)")
