"""Coupures de mots françaises (règle ordinaire des syllabes), quand le module pyphen n'est pas installé.
Même usage que pyphen : Pyphen(lang, left, right).inserted(mot, hyphen=…)."""
import re
V = "aeiouyàâäéèêëîïôöùûüœæ"
INSEPARABLES = {"bl","br","ch","cl","cr","dr","fl","fr","gh","gl","gn","gr","ph","pl","pr","th","tr","vr","qu","gu","ck"}


class Pyphen:
    def __init__(self, lang='fr_FR', left=2, right=2, **k):
        self.left, self.right = left, right

    def positions(self, mot):
        m = mot.lower()
        res = []
        # groupes de voyelles et de consonnes (« qu », « gu » + voyelle : consonnes)
        types = []
        i = 0
        while i < len(m):
            if m[i] in V and not (m[i] == 'u' and i and m[i - 1] in 'qg' and i + 1 < len(m) and m[i + 1] in V):
                types.append('v')
            else:
                types.append('c')
            i += 1
        i = 0
        while i < len(m):
            if types[i] == 'c':
                j = i
                while j < len(m) and types[j] == 'c':
                    j += 1
                if i > 0 and j < len(m):               # consonnes entre deux voyelles
                    g = m[i:j]
                    if len(g) == 1:
                        res.append(i)
                    elif g[-2:] in INSEPARABLES or g in ('qu', 'gu'):
                        res.append(j - 2)
                    else:
                        res.append(j - 1)
                i = j
            else:
                i += 1
        # pas de coupure avant une syllabe muette finale (« -tre », « -que », « -ment » permis)
        out = []
        for p in res:
            if p < self.left or len(m) - p < self.right:
                continue
            fin = m[p:]
            if re.fullmatch(r"[^" + V + r"]*(?:qu|gu)?e(?:s|nt)?", fin) and len(fin) <= 4 and not fin.endswith('ent'):
                continue
            if m[p - 1] == 'x' or (p < len(m) and m[p] == 'x'):
                continue
            out.append(p)
        return out

    def inserted(self, mot, hyphen='-'):
        r, d = [], 0
        for p in self.positions(mot):
            r.append(mot[d:p]); d = p
        r.append(mot[d:])
        return hyphen.join(r)


if __name__ == '__main__':
    P = Pyphen(left=3, right=3)
    for w in "découragement mécontentement abondance véritable contentement épanouissement connaissance quelqu transgresseurs questionnaire enseignement resplendissant accomplissement extraordinaire psaume Apocalypse Thessaloniciens royaume chercher longueur baptême certainement chrétiens".split():
        print(P.inserted(w), end='  ')
    print()
