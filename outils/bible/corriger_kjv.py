"""King James (donnees/bible-kjv/*.json) : ce que la source y laisse de trop.

- l’espace devant la ponctuation (« the LORD . », « thou art , and ») ;
- 41 notes de marge restées au bout d’un verset (« … a mighty hand? : Heb. the face of the LORD »), retrouvées en comparant
  mot à mot avec une autre édition (github.com/aruljohn/Bible-kjv) : NOTES.

    python3 outils/bible/corriger_kjv.py [--ecrire]      (relancer ne change plus rien)

Augmenter ensuite le « ?v= » de donnees/bible-kjv dans assets/bible.js.
"""
import json
import re
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[2] / "donnees" / "bible-kjv"
# (livre, chapitre, verset) : (la fin du verset, avec la note ; la ponctuation qui doit le finir)
NOTES = {
    (2, 6, 2): (":: or, JEHOVAH", ":"),
    (2, 17, 15): (": my banner", ":"),
    (2, 17, 16): ("., therefore, etc hath…: Heb. the hand upon the throne of the LORD", "."),
    (2, 32, 11): ("?: Heb. the face of the LORD", "?"),
    (2, 32, 29): ("., because every man hath been against his brother, etc", "."),
    (5, 29, 22): ("; hath made it sick", ";"),
    (5, 32, 27): (". hath done", "."),
    (6, 23, 9): (". …: or, Then the LORD will drive", "."),
    (7, 6, 24): (". send peace", "."),
    (9, 3, 7): ("., and before the word of the LORD was revealed unto him", "."),
    (9, 20, 42): (". be witness of that which etc", "."),
    (10, 6, 2): (". of hosts, was called upon", "."),
    (11, 13, 6): ("., and: Heb. the face of the LORD, etc", "."),
    (12, 6, 27): ("? save thee", "?"),
    (13, 21, 7): (". concerning this thing", "."),
    (14, 5, 10): (".: or, where, etc", "."),
    (14, 29, 25): (".: Heb. commandment by the hand of the LORD", "."),
    (15, 3, 6): (". was not yet founded", "."),
    (19, 89, 18): (". …: or, our shield is of the LORD, and our king is of the Holy One of Israel", "."),
    (19, 118, 23): (". …: Heb. from the LORD", "."),
    (19, 148, 1): (".. Praise: Heb. Hallelujah, etc", "."),
    (23, 5, 9): ("., etc", "."),
    (23, 7, 10): (", added to speak", ","),
    (23, 45, 24): (". is all righteousness and strength", "."),
    (23, 62, 6): (", remembrancers", ","),
    (24, 16, 21): (".: or, JEHOVAH", "."),
    (24, 23, 6): (". …: Heb. Jehovah-tsidkenu", "."),
    (24, 26, 19): ("., and the: Heb. the face of the LORD, etc", "."),
    (24, 27, 2): (", said", ","),
    (24, 33, 2): ("; is: or, JEHOVAH, etc", ";"),
    (24, 33, 16): (". …: Heb. Jehovah-tsidkenu", "."),
    (26, 35, 10): (": was there", ":"),
    (26, 48, 35): (". …: Heb. Jehovah-shammah", "."),
    (29, 3, 11): (". shall bring down", "."),
    (29, 3, 21): (". that", "."),
    (30, 3, 6): ("? …: or, shall not the LORD do somewhat?", "?"),
    (32, 1, 9): (".: or, JEHOVAH", "."),
    (32, 1, 16): ("., and vowed vows", "."),
    (34, 1, 2): (". is a jealous God, and a revenger, etc", "."),
    (36, 2, 7): (".: or, when, etc", "."),
    (38, 4, 10): (". shall rejoice", "."),
}


def propre(t):
    t = re.sub(r"[ \t]+([,.;:?!’)])", r"\1", t)
    t = re.sub(r"\([ \t]+", "(", t)
    return re.sub(r"[ \t]{2,}", " ", t).strip()


def main():
    n = 0
    for p in sorted(DOSSIER.glob("*.json")):
        brut = p.read_text(encoding="utf-8")
        d = json.loads(brut)
        for n_c, c in enumerate(d["chapitres"], 1):
            for i, v in enumerate(c):
                x = propre(v)
                note, fin = NOTES.get((int(p.stem), n_c, i + 1), ("", ""))
                if note and x.endswith(note):
                    x = x[:-len(note)] + fin
                if x != v:
                    if n < 8:
                        print(repr(v[:110]), "→", repr(x[:110]))
                    c[i] = x
                    n += 1
        if "--ecrire" in sys.argv and json.loads(brut) != d:
            p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ("\n" if brut.endswith("\n") else ""), encoding="utf-8")
    print(n, "versets", "corrigés" if "--ecrire" in sys.argv else "à corriger (rien d’écrit)")


if __name__ == "__main__":
    main()
