#!/usr/bin/env python3
"""Les questions restées dans une liste numérotée reçoivent leur cadre et leur case de réponse.

convertir.py reconnaît une question à son dernier signe : « ? ». Une question suivie d'un exemple, d'une référence ou
d'une note (« … qui représentent-ils ? Par exemple, la vraie vigne = Jésus ») restait donc un simple point de liste,
sans place pour répondre, entre deux questions encadrées. Ici, on les retrouve par leur numéro : le point n, voisin des
questions encadrées n − 1 ou n + 1, qui pose une question (ou commence par une consigne : « Paraphrasez », « Méditez »).
La note qui suit (« Note : », « Remarque : », ou une longue explication) passe après la case, en paragraphe.

    python3 outils/lecture/questions.py            # montre ce qui changerait, sans rien écrire
    python3 outils/lecture/questions.py --ecrire   # corrige les textes déjà convertis (puis empreintes.py)

Les nouvelles cases prennent les numéros libres après les cases existantes : les réponses déjà écrites sur les
téléphones (mission.rep.<document>.q<n>) gardent leur question.
"""
import html
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CONSIGNES = ("Paraphrasez", "Analysez", "Méditez", "Décrivez", "Citez", "Expliquez", "Comparez", "Énumérez", "Résumez", "Listez", "Dressez", "Faites la liste")
RE_NOTE = re.compile(r"\b(?:Notes?|Remarques?|Commentaires?|N\.?B\.?)\s*[\u00a0\u202f ]?:", re.I)
# ce qui peut suivre une question et lui appartient encore : une consigne, un exemple, une référence seule
SUITE = re.compile(r"^\s*(?:\(|Par exemple|Remarquez|Voir\b|Voyez|Lisez|Comparez|Relisez|Vers(?:et)?s?\b|v\.|Donnez|Expliquez|Veuillez|Reformulez|Analysez|Partage|Soyez|Citez|Notez|Pensez|Réfléchissez|Si nécessaire|Texte biblique|Étudiez|Pour le comprendre|(?:[1-3]\s?)?[A-ZÉ][a-zéèï]+\.?\s\d[\d:.,;\s\u00a0\u202f–-]*$)")
CHOIX = re.compile(r"^\s*(?:i\.|a[).]|1[).]|[•–-])\s")       # une liste de choix : elle reste avec la question
REPONSE = re.compile(r"^\s*(?:Oui|Non)\b")                  # la réponse, donnée tout de suite : elle passe après la case
SANS = {"decouvrir"}                                          # ressources de l'animateur : la réponse suit chaque question
LONG = 170


def jetons(h):
    """(texte ou balise) dans l'ordre"""
    return re.findall(r"<[^>]+>|[^<]+", h)


def nu(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def couper(h, n):
    """Coupe le HTML après n signes de texte : les balises ouvertes sont fermées à gauche et rouvertes à droite."""
    gauche, droite, ouvertes, vus, cote = [], [], [], 0, 0
    for j in jetons(h):
        if cote:
            droite.append(j)
            continue
        if j.startswith("<"):
            m = re.match(r"<(/?)([a-z0-9]+)", j)
            if m and not j.endswith("/>") and m.group(2) not in ("br", "input", "img"):
                if m.group(1):
                    if ouvertes:
                        ouvertes.pop()
                else:
                    ouvertes.append((m.group(2), j))
            gauche.append(j)
            continue
        t = html.unescape(j)
        if vus + len(t) < n:
            gauche.append(j)
            vus += len(t)
            continue
        k = n - vus
        gauche.append(html.escape(t[:k], quote=False))
        droite = [b for _, b in ouvertes] + [html.escape(t[k:], quote=False)]
        gauche += [f"</{nom}>" for nom, _ in reversed(ouvertes)]
        cote = 1
    g, d = "".join(gauche), "".join(droite)
    vide = re.compile(r"<(strong|em|span)>\s*</\1>")
    while vide.search(g): g = vide.sub("", g)
    while vide.search(d): d = vide.sub("", d)
    return g.strip(), d.strip()


def partage(h):
    """(question, suite) : la suite est la note ou l'explication qui vient après la question."""
    t = nu(h)
    m = RE_NOTE.search(t)
    if m and m.start() > 8:
        return couper(h, m.start())
    # sans mot « Note » : les phrases qui questionnent d'abord, puis ce qui les accompagne ; une longue explication passe après
    phrases = [(x.start(), x.end()) for x in re.finditer(r"[^.!?…]*[.!?…]+[\s\u00a0\u202f»)”]*|[^.!?…]+$", t)]
    fin, question = 0, False
    for a, b in phrases:
        s = t[a:b]
        if "?" in s:
            fin, question = b, True
        elif not question:
            fin = b
        elif SUITE.match(s) and b - a < LONG:
            fin = b
        else:
            break
    reste = t[fin:]
    if question and not CHOIX.match(reste) and (len(reste) > LONG or REPONSE.match(reste)):
        return couper(h, fin)
    return h.strip(), ""


def question(contenu):
    t = nu(contenu).strip()
    # « … : » annonce la suite (une citation, un exercice) : la case serait mal placée
    return "lec-blanc" not in contenu and not t.endswith((":", ": Psaume")) and ("?" in t or t.startswith(CONSIGNES))


def reprendre(f, h):
    """Rend (html, nombre de questions ajoutées, liste des textes) ; rien si le document n'a pas de cases de réponse."""
    if "<textarea" not in h or f.split("/")[0] in SANS:
        return h, 0, []
    n_max = max(int(x) for x in re.findall(r'data-q="(\d+)"', h))
    motif = re.compile(r'<div class="lec-q"><span class="lec-q-num" aria-hidden="true">(\d+)</span>|<ol class="lec-liste">(.*?)</ol>', re.S)
    suite = []            # ("q", n) ou ("l", n, indice de la liste, indice du point)
    listes = []
    for m in motif.finditer(h):
        if m.group(1):
            suite.append(("q", int(m.group(1))))
            continue
        points = re.findall(r'<li(?: value="(\d+)")?>(.*?)</li>', m.group(2), re.S)
        listes.append((m.start(), m.end(), points))
        for k, (v, _) in enumerate(points):
            suite.append(("l", int(v) if v else -9, len(listes) - 1, k))
    voulus = set()
    # de proche en proche : une question retrouvée aide à reconnaître sa voisine
    encore = True
    est_q = lambda x: x[0] == "q" or (x[0] == "l" and (x[2], x[3]) in voulus)
    while encore:
        encore = False
        for i, x in enumerate(suite):
            if x[0] != "l" or (x[2], x[3]) in voulus or x[1] < 1:
                continue
            a = suite[i - 1] if i else None
            c = suite[i + 1] if i + 1 < len(suite) else None
            if not ((a and est_q(a) and a[1] + 1 == x[1]) or (c and est_q(c) and x[1] + 1 == c[1])):
                continue
            if question(listes[x[2]][2][x[3]][1]):
                voulus.add((x[2], x[3]))
                encore = True
    if not voulus:
        return h, 0, []
    dits, morceaux, pos = [], [], 0
    for i, (a, b, points) in enumerate(listes):
        if not any((i, k) in voulus for k in range(len(points))):
            continue
        sortie, reste = [], []
        def vider():
            if reste:
                sortie.append('<ol class="lec-liste">' + "".join(reste) + "</ol>")
                reste.clear()
        for k, (v, c) in enumerate(points):
            if (i, k) not in voulus:
                reste.append(f'<li value="{v}">{c}</li>' if v else f"<li>{c}</li>")
                continue
            vider()
            q, apres = partage(c)
            n_max += 1
            sortie.append(f'<div class="lec-q"><span class="lec-q-num" aria-hidden="true">{v}</span><div class="lec-q-corps"><p>{q}</p>'
                          f'<label class="lec-cache" for="q{n_max}">Votre réponse</label><textarea id="q{n_max}" data-q="{n_max}" rows="3" placeholder="Votre réponse"></textarea></div></div>')
            if apres:
                sortie.append(f"<p>{apres}</p>")
            dits.append((v, nu(q), nu(apres)))
        vider()
        morceaux.append(h[pos:a] + "\n".join(sortie))
        pos = b
    return "".join(morceaux) + h[pos:], len(dits), dits


def main():
    ecrire = "--ecrire" in sys.argv
    index = RACINE / "donnees" / "lecture.js"
    src = index.read_text(encoding="utf-8")
    donnees = json.loads(src[src.index("{"):src.rindex("}") + 1])
    total = docs = 0
    for f in sorted(donnees):
        chemin = RACINE / "lecture" / f"{f}.html"
        h = chemin.read_text(encoding="utf-8")
        neuf, n, dits = reprendre(f, h)
        if not n:
            continue
        docs += 1
        total += n
        print(f"\n{f} (+{n})")
        for v, q, a in dits:
            print(f"  {v}. {q[:230]}{'…' if len(q) > 230 else ''}" + (f"\n       → après : {a[:90]}…" if a else ""))
        if ecrire:
            chemin.write_text(neuf, encoding="utf-8")
            donnees[f]["q"] += n
    if ecrire:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import empreintes
        empreintes.poser(donnees)
        empreintes.ecrire(donnees)
    print(f"\n{total} questions dans {docs} documents" + (" : corrigées" if ecrire else " (rien d'écrit)"))


if __name__ == "__main__":
    main()
