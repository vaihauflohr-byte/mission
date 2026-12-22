#!/usr/bin/env python3
"""Les alinéas perdus : dans certains PDF, un paragraphe ne se voit qu'au retrait de sa première ligne.

convertir.py sépare les paragraphes d'après l'espace entre les lignes ; un texte serré, aux paragraphes marqués par un
simple retrait (« En quête de certitude »), devenait un seul bloc de cinquante lignes sur un téléphone. Ici, on relève
dans le PDF les lignes en retrait qui suivent une fin de phrase, et on coupe le paragraphe au même endroit.

    python3 outils/lecture/alineas.py                 # montre les coupes, sans rien écrire
    python3 outils/lecture/alineas.py --relever       # refait donnees des alinéas (outils/lecture/alineas.json)

Le relevé est gardé dans alineas.json (document → [fin de phrase, début du paragraphe suivant]) : reprises.py s'en sert,
sans avoir besoin de relire les PDF.
"""
import json
import re
import sys
import warnings
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
RELEVE = Path(__file__).resolve().parent / "alineas.json"
FIN = re.compile(r"[.!?…][\s\u00a0\u202f]*[»”)\]]*[\s\u00a0\u202f]*(?:\d{1,2})?$")


def releve(pdf):
    warnings.filterwarnings("ignore")
    import fitz
    paires = []
    for page in fitz.open(pdf):
        L = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"])
                if t.strip() and abs(l["dir"][1]) < 0.01:
                    lettre = next((s for s in l["spans"] if s["text"].strip()), None)
                    retrait = (len(t) - len(t.lstrip())) * 0.25 * lettre["size"]        # des espaces au début de la ligne
                    L.append((l["bbox"][0] + retrait, l["bbox"][1], l["bbox"][2], l["bbox"][3], round(lettre["size"], 1), t.strip()))
        for x0, y0, x1, y1, z, t in L:
            if len(t) < 12 or not re.match(r"[A-ZÀ-Ý«“\"(]", t):
                continue
            def voisine(signe):
                """la ligne juste au-dessus (−1) ou juste au-dessous (+1), dans la même colonne et le même corps"""
                c = [m for m in L if abs(m[4] - z) < 0.7 and 0.55 * z < signe * (m[1] - y0) < 1.75 * z and min(x1, m[2]) - max(x0, m[0]) > 0.4 * min(x1 - x0, m[2] - m[0])]
                return min(c, key=lambda m: abs(m[1] - y0)) if c else None
            haut, bas = voisine(-1), voisine(1)
            if not haut or not bas or not FIN.search(haut[5]):
                continue
            if 4.5 < x0 - bas[0] < 42 and abs(haut[0] - bas[0]) < 3:
                paires.append([haut[5][-34:], t[:34]])
    return paires


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    index = (RACINE / "donnees" / "lecture.js").read_text(encoding="utf-8")
    donnees = json.loads(index[index.index("{"):index.rindex("}") + 1])
    R = {}
    for f in sorted(donnees):
        pdf = RACINE / "documents" / f"{f}.pdf"
        if pdf.exists():
            p = releve(pdf)
            if p:
                R[f] = p
    print(sum(len(v) for v in R.values()), "alinéas dans", len(R), "documents")
    if "--relever" in sys.argv:
        RELEVE.write_text(json.dumps(R, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
