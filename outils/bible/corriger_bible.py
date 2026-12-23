"""Corrige les coquilles du texte de la Bible (donnees/bible/*.json), après construire_bible.py.

L’édition numérique de la Louis Segond 1910 dont nous partons (UBS) porte des fautes que l’imprimée n’a pas :
- une majuscule mise d’office après chaque « ! » et « ? », même au milieu de la phrase (« Parle! Dit Laban. »,
  « Ta droite, ô Éternel! A signalé sa force ») : on reprend la casse de 1910 dans FrenchBible.xml (dépôt Beblia) ;
- des accents absents sur les capitales (« A cause de », « O Dieu », « Ote », « Iles », « Eve ») ;
- quelques lettres tombées ou en trop (« de bonnes chose », « cela n’aua lieu »…) : COQUILLES.

    python3 outils/bible/corriger_bible.py <FrenchBible.xml de Beblia>            (montre)
    python3 outils/bible/corriger_bible.py <FrenchBible.xml de Beblia> --ecrire

Relancer ne change plus rien. Augmenter ensuite VERSION_TEXTE dans assets/bible.js, puis relancer
outils/shorts/construire_shorts.py et l’index des versets.
"""
import difflib
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[2] / "donnees" / "bible"

# (livre, chapitre, verset, texte fautif, texte de 1910)
COQUILLES = [
    (1, 12, 1, "Vat’en", "Va-t’en"),
    (1, 50, 10, "audelà", "au-delà"),
    (4, 26, 34, "cinquante deux mille", "cinquante-deux mille"),
    (5, 32, 40, "Je vis Éternellement!", "Je vis éternellement!"),
    (5, 33, 15, "collines Éternelles", "collines éternelles"),
    (5, 33, 27, "bras Éternels", "bras éternels"),
    (7, 11, 25, "lui a-t-il fait la guerre!", "lui a-t-il fait la guerre?"),
    (7, 13, 25, "Et l’Esprit de l’Éternel", "Et l’esprit de l’Éternel"),
    (9, 1, 28, "devant l’Éternel", "devant l’Éternel."),
    (9, 28, 12, "Pourquoi m’as-tu trompée! Tu es Saül?", "Pourquoi m’as-tu trompée? Tu es Saül!"),
    (10, 1, 27, "leurs armes se sont-elles perdues!", "leurs armes se sont-elles perdues?"),
    (12, 6, 15, "Ah? Mon seigneur, comment ferons-nous!", "Ah! mon seigneur, comment ferons-nous?"),
    (2, 15, 2, "célèbrerai", "célébrerai"),
    (18, 19, 12, "se sont frayées leur chemin", "se sont frayé leur chemin"),
    (23, 66, 8, "entendu pareille chose\n", "entendu pareille chose?\n"),
    (26, 21, 27, "n’aua lieu", "n’aura lieu"),
    (32, 1, 5, "afin de se le rendre plus léger", "afin de le rendre plus léger"),
    (35, 3, 1, "Prière d’Habacuc", "Prière d’Habakuk"),
    (38, 10, 4, "tous les chefs ensembles", "tous les chefs ensemble"),
    (40, 12, 34, "de bonnes chose,", "de bonnes choses,"),
    (44, 1, 11, "reviendra de la même manière", "viendra de la même manière"),
    (45, 12, 18, "autant que cela dépende de vous", "autant que cela dépend de vous"),
    (66, 2, 22, "Voici je vais", "Voici, je vais"),
]
# « A » en tête de vers, mais du verbe avoir
AVOIR = {(25, 4, 20), (26, 29, 18), (40, 4, 16), (43, 13, 18)}
CAPITALES = {"Ote": "Ôte", "Otez": "Ôtez", "Oter": "Ôter", "Iles": "Îles", "Ile": "Île", "Anesse": "Ânesse", "Ane": "Âne", "Ame": "Âme",
             "Epouvantés": "Épouvantés", "Etranglait": "Étranglait", "Eve": "Ève"}
MOT = re.compile(r"[^\W_]+(?:-[^\W_]+)*")


def normaliser(m):
    m = unicodedata.normalize("NFD", m.lower().replace("œ", "oe").replace("æ", "ae"))
    return "".join(c for c in m if unicodedata.category(c) != "Mn")


def reference(chemin):
    livres = [l for l in ET.parse(chemin).getroot().iter() if l.tag.lower().endswith("book")]
    return {(i, int(c.attrib["number"]), int(v.attrib["number"])): "".join(v.itertext())
            for i, l in enumerate(livres, 1) for c in l for v in c}


def casse(texte, modele):
    """remet en minuscule les mots qui suivent « ! » ou « ? » au milieu d’une ligne, quand l’édition de 1910 les écrit ainsi"""
    a = list(MOT.finditer(texte))
    b = [m.group(0) for m in MOT.finditer(modele)]
    s = difflib.SequenceMatcher(None, [normaliser(m.group(0)) for m in a], [normaliser(x) for x in b], autojunk=False)
    sortie = list(texte)
    for i, j, n in s.get_matching_blocks():
        for m, y in zip(a[i:i + n], b[j:j + n]):
            if m.group(0)[0].isupper() and y[0].islower() and re.search(r"[!?] ?[«“(]? ?$", texte[:m.start()]):
                sortie[m.start()] = sortie[m.start()].lower()
    return "".join(sortie)


def capitales(cle, t):
    if cle not in AVOIR:
        t = re.sub(r"(?<![\w’'-])A(?= )", "À", t)
    t = re.sub(r"(?<![\w’'-])O(?= )", "Ô", t)
    return re.sub(r"(?<![\w’'])(" + "|".join(CAPITALES) + r")(?!\w)", lambda m: CAPITALES[m.group(1)], t)


def main():
    modele = reference(sys.argv[1])
    ecrire = "--ecrire" in sys.argv
    coquilles = {}
    for l, c, v, avant, apres in COQUILLES:
        coquilles.setdefault((l, c, v), []).append((avant, apres))
    changes = 0
    for l in range(1, 67):
        chemin = DOSSIER / f"{l:02d}.json"
        brut = chemin.read_text(encoding="utf-8")
        d = json.loads(brut)
        for c, versets in enumerate(d["chapitres"], 1):
            for v, t in enumerate(versets, 1):
                cle, neuf = (l, c, v), t
                for avant, apres in coquilles.get(cle, []):
                    if avant in neuf and not (apres in neuf and len(apres) > len(avant)):
                        neuf = neuf.replace(avant, apres, 1)
                    elif apres not in neuf:
                        raise SystemExit(f"{cle} : introuvable : {avant}")
                neuf = capitales(cle, casse(neuf, modele[cle]))
                if neuf != t:
                    versets[v - 1] = neuf
                    changes += 1
                    if "--tout" in sys.argv:
                        print(cle, "|", t.replace("\n", " / "), "\n      →", neuf.replace("\n", " / "))
        neuf_brut = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
        if ecrire and json.loads(brut) != d:
            chemin.write_text(neuf_brut + ("\n" if brut.endswith("\n") else ""), encoding="utf-8")
    print(changes, "versets corrigés" + ("" if ecrire else " (rien d’écrit)"))


if __name__ == "__main__":
    main()
