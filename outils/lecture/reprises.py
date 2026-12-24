#!/usr/bin/env python3
"""Reprises après conversion : ce que convertir.py laisse mal rangé dans un texte du mode lecture.

convertir.py lit un PDF ligne à ligne ; certaines choses ne se voient qu'une fois l'étude entière devant soi. Chaque
fonction ci-dessous en règle une, sans changer les mots de l'étude :

- en_tete        l'emblème et le nom du cours, répétés en tête de chaque leçon, passent aux mentions du pied ; les lignes
                 d'éditeur, le bulletin « NOM, ADRESSE », « Prochaine leçon » (l'étude suivante est proposée à la fin),
                 les numéros de page s'en vont
- intertitres    « Objectifs de la semaine : », « Étude biblique : », seuls ou collés à la fin d'un point → titres
- questions      une question suivie d'un exemple, d'une référence ou d'une note (« … qui représentent-ils ? Par exemple,
                 la vraie vigne = Jésus ») était restée un point de liste : elle reçoit son cadre et sa case
- numeros        le numéro perdu d'une question se déduit de ses voisines
- bible_repond   « La Bible répond » devient l'intitulé de la case, dans le cadre de la question (ses lignes à écrire sont
                 au-dessus de l'explication, dans le dépliant)
- decision       « Ma décision » et sa case à cocher
- quiz           une question et ses choix a), b), c)… dans un même cadre
- lignes         « 1. », « 2. », « (i) »… chacun avec sa petite case → un seul cadre, une ligne par réponse
- references     des références à lire et à noter, chacune dans son cadre → une question, une ligne par référence
- blancs         une liste a, b, c qui n'a que des blancs → des lignes à remplir
- titres_courants  le titre du chapitre répété en haut de chaque page d'un livre
- fast           leçons FAST : objectifs à cocher, signature et devise, lignes numérotées, surtitres
- titres         les titres écrits en capitales, ou à l'anglaise (une majuscule à chaque mot)
- enumerations   « a) … ; b) … ; c) … » dans une longue phrase → une liste
- trous          les « ____ » restés dans le texte
- tableaux       un tableau trop large pour un téléphone y devient une carte par rangée
- plans          Les sept Églises : chaque marque (A., 1., i., a.) sur sa ligne, le retrait selon l'emboîtement
- versets        le verset à mémoriser n'est pas une question
- phrases        une phrase coupée en deux paragraphes (saut de page) est recollée
- coupures       « … la chronologie de Daniel » ¦ « 7. Ce jugement… » : le nombre pris pour un numéro de liste, et les phrases
                 coupées après une virgule, retrouvent leur place
- puces          un tiret au milieu d'une phrase, pris pour une puce
- appels         le numéro d'une note, collé à la phrase, se met en exposant
- alineas        un paragraphe que le PDF ne marque que par un retrait est séparé du précédent (alineas.py)
- typo           espaces insécables devant ? ! ; : et dans les guillemets

Les corrections propres à un document (phrase coupée par un schéma, lettres de réponses égarées…) sont dans retouches.json.

    python3 outils/lecture/reprises.py                  # montre ce qui changerait, sans rien écrire
    python3 outils/lecture/reprises.py --ecrire         # corrige les textes déjà convertis (et leurs empreintes)
    python3 outils/lecture/reprises.py daniel/ enfants/ # seulement ces séries ou ces documents

convertir.py appelle reprendre() à la fin de chaque conversion ; relancer ne change plus rien. Une nouvelle case prend un
numéro libre après les cases existantes : une réponse déjà écrite sur un téléphone (mission.rep.<document>.q<n>) garde sa
question.
"""
import collections
import difflib
import hashlib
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


def cadres(f, h):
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


# ---------- blocs de premier niveau ----------
VIDES = {"br", "img", "input", "hr", "source", "col", "path", "circle"}


def blocs(h):
    """Découpe la page en blocs de premier niveau (les blancs entre deux blocs restent avec le suivant)."""
    out, prof, deb = [], 0, 0
    for m in re.finditer(r"<(/?)([a-zA-Z0-9]+)([^>]*)>", h):
        if m.group(2).lower() in VIDES or m.group(3).endswith("/"):
            if prof == 0:
                out.append(h[deb:m.end()])
                deb = m.end()
            continue
        prof += -1 if m.group(1) else 1
        if prof == 0:
            out.append(h[deb:m.end()])
            deb = m.end()
    if h[deb:].strip():
        out.append(h[deb:])
    return [b.strip() for b in out if b.strip()]


def plat(h):
    """Le texte d'un bloc, sans numéro de question ni étiquette cachée, espaces réunis."""
    h = re.sub(r'<span class="lec-q-num.*?</span>|<label class="lec-cache".*?</label>|<textarea.*?</textarea>', "", h, flags=re.S)
    return re.sub(r"[\s\u00a0\u202f]+", " ", nu(h)).strip()


def genre(b):
    """(balise, classes) d'un bloc"""
    m = re.match(r'<(\w+)([^>]*)>', b)
    c = re.search(r'class="([^"]*)"', m.group(2)) if m else None
    return (m.group(1) if m else "", c.group(1).split() if c else [])


def est(b, balise, classe=None):
    t, c = genre(b)
    return t == balise and (classe is None or classe in c)


def interieur(b):
    """Le contenu d'un bloc, sans sa balise."""
    return re.sub(r"^<[^>]+>|</\w+>$", "", b, flags=re.S)


def numero_de(b):
    m = re.search(r'^<div class="lec-q"><span class="lec-q-num" aria-hidden="true">(\d+)</span>', b)
    return int(m.group(1)) if m else None


class Libres:
    """Les numéros libres d'une page : cases (data-q), coches (data-c), intertitres (id="i…")."""

    def __init__(self, h):
        fin = lambda motif: max([int(x) for x in re.findall(motif, h)], default=0)
        self.q, self.c, self.i, self.b = (fin(m) for m in (r'data-q="(\d+)"', r'data-c="(\d+)"', r'id="i(\d+)"', r'data-b="(\d+)"'))

    def case(self):
        self.q += 1
        return self.q

    def coche(self):
        self.c += 1
        return self.c

    def titre(self, t, niveau=3):
        self.i += 1
        return f'<h{niveau} id="i{self.i}">{t}</h{niveau}>'


def zone(n, intitule="Votre réponse", visible=False, lignes=3):
    return (f'<label class="{"lec-rep-titre" if visible else "lec-cache"}" for="q{n}">{intitule}</label>'
            f'<textarea id="q{n}" data-q="{n}" rows="{lignes}" placeholder="Votre réponse"></textarea>')


# ---------- en-tête du cours, mentions ----------
# l'emblème du cours, en tête de chaque leçon (même image partout) ; le nom du cours et le numéro de la leçon le suivent
EMBLEMES = {"cep-sarment": {"e88130f9"}, "convoitise": {"1cf41455"}, "excellence": {"0ed79a89"},
            "frequentations": {"3296303d"}, "sanctuaire": {"a80cd35b", "e1a4bb98"}}
COURS = re.compile(r"^(?:Plus haut que le plus haut|Relations positives|Rançon et réconciliation(?: À TRAVERS LE SANCTUAIRE)?(?: ?[-–—] ?LEÇON \d+)?"
                   r"|(?:À LA )*POURSUITE DE L.EXCELLENCE ?[-–—] ?LEÇON \d+|AIMER SELON DIEU ?[-–—] ?(?:LEÇON \d+|RÉVISION))$", re.I)
# noms de cours posés en titre au début de chaque étude : ils sont déjà au-dessus du titre, dans l'application
ENTETES = {"daniel": re.compile(r"^GUIDES D.ÉTUDE (?:DES|SUR LES) CLÉS DU ROYAUME$"),
           "sept-eglises": re.compile(r"^(?:Explorer la lettre d.amour de Jésus à son (?:peuple|épouse)|Un séminaire sur les prophéties bibliques)$"),
           "vivre-avec-jesus": re.compile(r"^Leçon \d+ ?:?$"), "enfants": re.compile(r"^Leçon \d+ [–-] ")}
EDITEUR = re.compile(r"^Église adventiste du septième jour de Papatoetoe$")
SUITE_COURS = re.compile(r"^(?:Prochaine leçon|Leçon suivante|La semaine prochaine) ?:")
BULLETIN = {"NOM", "ADRESSE", "TÉLÉPHONE", "NOTES", "NOM ADRESSE", "ADRESSE TÉLÉPHONE", "COURRIEL", "TÉL."}
EMISSION = "IT IS WRITTEN TÉLÉVISION PRÉSENTE"


def empreinte_image(b):
    m = re.search(r'<img src="([^"?]+)', b)
    f = RACINE / m.group(1) if m else None
    return hashlib.md5(f.read_bytes()).hexdigest()[:8] if f and f.exists() else ""


def en_tete(f, B, n):
    serie, sortie, mentions = f.split("/")[0], [], []
    for k, b in enumerate(B):
        t = plat(b)
        if est(b, "figure") and "<figcaption" not in b and empreinte_image(b) in EMBLEMES.get(serie, ()):
            continue
        if k < 9 and serie in EMBLEMES and genre(b)[0] in ("p", "h2", "h3") and COURS.match(t):
            t = re.sub(r"^(?:À LA )*(?=POURSUITE)", "À LA ", t)
            mentions.append(t if t != t.upper() else t.capitalize().replace("dieu", "Dieu"))
            continue
        if t.rstrip(" :") == EMISSION or (serie == "quete-certitude" and genre(b)[0] in ("p", "h2", "h3") and t.rstrip(" :").upper() in BULLETIN):
            continue
        if serie == "quete-certitude" and genre(b)[0] == "p" and t.startswith("Pour en savoir plus sur ces études") and "lec-credits" not in b:
            continue
        if genre(b)[0] == "p" and SUITE_COURS.match(t) and len(t) < 160:
            continue
        if k < 6 and serie in ENTETES and genre(b)[0] in ("h2", "h3") and ENTETES[serie].match(t):
            if serie not in ("vivre-avec-jesus", "enfants"):
                mentions.append(t.capitalize().replace("jésus", "Jésus") if t == t.upper() else t)
            continue
        if genre(b)[0] in ("h2", "h3") and EDITEUR.match(t):
            mentions.append(t)
            continue
        if serie == "sept-eglises" and k < 6 and re.match(r"\w+ (?:séance|session) : ", t):
            sortie.append(f'<p class="lec-soustitre">{re.sub("</?strong>", "", interieur(b))}</p>')
            continue
        m = re.match(r"Leçon \d+ (?=[A-ZÀ-Ý])", t) if serie == "prendre-vie" and k < 4 and genre(b)[0] == "h2" else None
        if m:
            sortie.append(f'<p class="lec-soustitre">{html.escape(t[m.end():], quote=False)}</p>')
            continue
        if re.fullmatch(r"Page ?\| ?\d{1,3}|.{0,3}Page \| \d{1,3}", t):
            continue
        sortie.append(b)
    pied = next((k for k in range(len(sortie) - 1, -1, -1) if est(sortie[k], "p", "lec-credits")), None)
    if serie == "quete-certitude" and pied is not None:
        l = [x for x in interieur(sortie[pied]).split("<br>") if nu(x).strip().upper() not in BULLETIN and not nu(x).startswith("Pour en savoir plus") and len(nu(x).strip()) > 1]
        sortie[pied] = f'<p class="lec-credits">{"<br>".join(l)}</p>' if l else ""
    if mentions:
        ligne = html.escape(", ".join(dict.fromkeys(re.sub(r"\s*[-–—]\s*(leçon|révision)", r", \1", m, flags=re.I) for m in mentions)), quote=False)
        ligne = re.sub(r"\bLEÇON\b", "leçon", ligne.replace("À TRAVERS LE SANCTUAIRE", "à travers le sanctuaire"))
        if pied is not None and sortie[pied]:
            sortie[pied] = sortie[pied].replace('<p class="lec-credits">', f'<p class="lec-credits">{ligne}<br>', 1)
        else:
            sortie.append(f'<p class="lec-credits">{ligne}</p>')
    return [b for b in sortie if b]


# ---------- intertitres ----------
TITRES = {"objectifs de la semaine": "Objectifs de la semaine", "objectifs de cette semaine": "Objectifs de la semaine", "étude biblique": "Étude biblique",
          "application pratique de l'étude biblique": "Étude biblique", "étude biblique pratique": "Étude biblique",
          "étude biblique appliquée à la vie": "Étude biblique", "méditation biblique": "Méditation biblique", "application": "Mise en pratique",
          "mise en pratique": "Mise en pratique", "résultats": "Résultats", "les objectifs": "Les objectifs", "réconciliation": "Réconciliation",
          "dans le tabernacle": "Dans le Tabernacle", "ma réponse": "Ma réponse", "quiz de révision": "Quiz de révision",
          "réponses supplémentaires": "Réponses supplémentaires", "actions concrètes que je peux entreprendre": "Ce que je peux faire concrètement"}
COLLES = "|".join(sorted((re.escape(k).replace("'", ".") for k in TITRES if k not in ("les objectifs", "résultats", "ma réponse")), key=len, reverse=True))
RE_COLLE = re.compile(r"(?:^|(?<=[.!?…»)\]\d])) ?(" + COLLES + r") ?:$", re.I)
SUIVI = re.compile(r"^(Actions concrètes que je peux entreprendre) ?: (?=\S)", re.I)


def titre_de(t):
    return TITRES.get(t.rstrip(" :").replace("’", "'").lower()) if t.endswith(":") else None


def intertitres(f, B, n):
    sortie = []
    for b in B:
        t = plat(b)
        if est(b, "p") and titre_de(t) and not genre(b)[1]:
            sortie.append(n.titre(titre_de(t)))
            continue
        m = SUIVI.match(t) if genre(b) == ("p", []) else None
        if m:
            reste = couper(interieur(b), nu(interieur(b)).index(":") + 1)[1]
            sortie += [n.titre(titre_de(m.group(1) + " :")), "<p>" + re.sub(r"^((?:<\w+>)*)[\s\u00a0\u202f]+", r"\1", reste) + "</p>"]
            continue
        c = re.match(r'(<div class="lec-q"(?: data-rang="\d+")?>.*?<div class="lec-q-corps">)(<p>.*?</p>)(.*)$', b, re.S) if est(b, "div", "lec-q") else None
        m = RE_COLLE.search(plat(c.group(2))) if c else None
        if m and m.start(1) > 0:                        # « … question 1 ? Mise en pratique : » : l'intitulé annonce la suite
            mot = re.escape(m.group(1)).replace("\\ ", r"[\s\u00a0\u202f]+")
            sortie += [c.group(1) + re.sub(mot + r"[\s\u00a0\u202f]*:[\s\u00a0]*(?=(?:</(?:strong|em)>)*</p>$)", "", c.group(2)).replace(" </strong>", "</strong>").replace(" </em>", "</em>").replace(" </p>", "</p>") + c.group(3), n.titre(titre_de(m.group(1) + " :"))]
            continue
        m = RE_COLLE.search(t) if genre(b)[0] in ("p", "ul", "ol") and not genre(b)[1][:1] == ["lec-credits"] else None
        if m and m.start(1) > 0:
            # l'intitulé collé à la fin du dernier point : on l'enlève du texte, balises comprises
            mot = r"[\s\u00a0\u202f]+".join(re.escape(html.escape(x, quote=False)).replace("'", "(?:'|’|&#x27;)").replace("’", "(?:'|’|&#x27;)") for x in m.group(1).split(" "))
            c = re.sub(mot + r"(?:</?(?:strong|em)>|[\s\u00a0\u202f])*:(?=(?:[\s\u00a0\u202f]|</[^>]+>)*$)", "", b)
            if c != b:
                sortie += [re.sub(r"<(strong|em)>\s*</\1>", "", c), n.titre(titre_de(m.group(1) + " :"))]
                continue
        sortie.append(b)
    return sortie


# ---------- « La Bible répond », décision ----------
def bible_repond(f, B, n):
    """question (avec sa case) + référence restée en titre + « La Bible répond » → un seul cadre"""
    sortie, k = [], 0
    while k < len(B):
        b = B[k]
        if est(b, "div", "lec-q") and "lec-q-libre" not in genre(b)[1] and "lec-rep-titre" not in b and "lec-coches" not in b:
            j, ajout = k + 1, ""
            if j + 1 < len(B) and genre(B[j])[0] in ("h2", "h3") and (est(B[j + 1], "p", "lec-etiquette") or plat(B[j]).endswith("La Bible répond :")) and len(plat(B[j])) < 100 and re.search(r"\d", plat(B[j])):
                ajout = re.sub(r"(?:<strong>)?\s*La Bible répond[\s\u00a0]*:?(?:</strong>)?", "", interieur(B[j]))
                if plat(B[j]).endswith("La Bible répond :"):
                    B.insert(j + 1, '<p class="lec-etiquette">La Bible répond</p>')
                j += 1
            if j < len(B) and est(B[j], "p", "lec-etiquette") and plat(B[j]).endswith("La Bible répond"):
                ref = re.sub(r"[\s\u00a0]*La Bible répond.*$", "", interieur(B[j]), flags=re.S).strip()
                ajout = " ".join(x for x in (ajout, ref) if nu(x).strip())
                if ajout:
                    ajout = re.sub(r"</?strong>", "", ajout)
                    b = re.sub(r"</p>", lambda m: f" {ajout}</p>" if not b[:m.start()].endswith("</strong>") else m.group(0), b, count=1)
                    if ajout not in b:
                        b = b.replace("</strong></p>", f" {ajout}</strong></p>", 1)
                j += 1
                if "<textarea" not in b and j < len(B) and est(B[j], "div", "lec-q-libre"):
                    q = re.search(r'data-q="(\d+)"', B[j]).group(1)
                    b = re.sub(r"</div></div>$", zone(q, "La Bible répond", True) + "</div></div>", b)
                    j += 1
                elif "<textarea" in b:
                    b = re.sub(r'<label class="lec-cache" for="(q\d+)">Votre réponse</label>', r'<label class="lec-rep-titre" for="\1">La Bible répond</label>', b)
                    # une seconde case, posée après l'intitulé dans le PDF, ferait double emploi
                    if j < len(B) and est(B[j], "div", "lec-q-libre"):
                        j += 1
                else:
                    b = re.sub(r"</div></div>$", '<p class="lec-rep-titre">La Bible répond</p></div></div>', b)
                sortie.append(b)
                k = j
                continue
        sortie.append(b)
        k += 1
    return sortie


DECISION = {"MA DÉCISION": "Ma décision", "MA RÉPONSE": "Ma réponse", "MON ENGAGEMENT": "Mon engagement", "MA PRIÈRE": "Ma prière"}


def decision(f, B, n):
    if not f.startswith("quete-certitude/"):
        return B
    sortie, k = [], 0
    while k < len(B):
        t = plat(B[k]).rstrip(" :").upper()
        if t in DECISION and genre(B[k])[0] in ("p", "h2", "h3") and k + 1 < len(B) and (est(B[k + 1], "p") or est(B[k + 1], "div", "lec-q")):
            c = B[k + 1]
            if est(c, "div"):
                c = re.search(r"<p>(.*?)</p>", c, re.S).group(1)
            else:
                c = interieur(c)
            sortie.append(n.titre(DECISION[t]))
            if t == "MA PRIÈRE":
                sortie.append(f'<blockquote class="lec-citation"><p>{c}</p></blockquote>')
            else:
                sortie.append(f'<ul class="lec-coches lec-decision"><li><label><input type="checkbox" data-c="{n.coche()}"><span>{c}</span></label></li></ul>')
            k += 2
            continue
        sortie.append(B[k])
        k += 1
    return sortie


# ---------- quiz ----------
RE_NB = re.compile(r"\s*\((Choisissez (?:les|la) [^)]{3,40})\.?\)\s*\.?\s*$")
CONSIGNE = re.compile(r"POUR CHAQUE ÉNONCÉ CI-DESSOUS, CHOISISSEZ")


def quiz(f, B, n):
    """un point numéroté suivi de choix a), b), c)… → la question et ses choix dans le même cadre"""
    sortie, k = [], 0
    while k < len(B):
        b = B[k]
        if CONSIGNE.search(plat(b)):
            sortie.append('<p class="lec-consigne">Pour chaque énoncé ci-dessous, choisissez l’expression ou les expressions qui conviennent le mieux à chaque blanc. Certains énoncés ont plusieurs réponses ; c’est indiqué après chaque énoncé.</p>')
            k += 1
            continue
        points = re.findall(r'<li(?: value="(\d+)")?>(.*?)</li>', b, re.S) if est(b, "ol", "lec-liste") else []
        suite = B[k + 1] if k + 1 < len(B) else ""
        choix = re.findall(r"<li>(.*?)</li>", suite, re.S) if est(suite, "ul", "lec-coches") else []
        if len(points) == 1 and points[0][0] and len(choix) > 1 and all(re.match(r"\s*[a-h]\)", nu(c)) for c in choix):
            v, q = points[0]
            m = RE_NB.search(nu(q))
            combien = ""
            if m and "<" not in q:
                q = html.escape(nu(q)[:m.start()].rstrip(), quote=False)
                combien = f'<span class="lec-quiz-nb">{html.escape(m.group(1), quote=False)}</span>'
            l = []
            for c in choix:
                x = re.sub(r"(<span>|^)\s*([a-h])\)\s*", lambda m: f'<b class="lec-lettre">{m.group(2)}</b><span>', c, count=1)
                if "<span>" in c:
                    x = re.sub(r"</span></label>$", "</span></label>", x)
                else:
                    x += "</span>"
                l.append(f"<li>{x}</li>")
            sortie.append(f'<div class="lec-quiz"><p class="lec-quiz-q"><span class="lec-q-num" aria-hidden="true">{v}</span><span>{q}{combien}</span></p><ul class="lec-coches">{"".join(l)}</ul></div>')
            k += 2
            continue
        sortie.append(b)
        k += 1
    return sortie


# ---------- petites réponses numérotées ----------
PETIT = re.compile(r"^\(?(\d{1,2}|[ivx]{1,5}|[a-h])[.)]?\)?\.?$")


def lignes(f, B, n):
    """des cadres qui ne contiennent que « 1. », « (ii) »… et une case → un seul cadre, une ligne par réponse"""
    def petit(b):
        if not est(b, "div", "lec-q") or "lec-q-libre" in genre(b)[1] or b.count("<textarea") != 1:
            return None
        m = PETIT.match(plat(b))
        return m.group(1) if m else None
    sortie, k = [], 0
    while k < len(B):
        j = k
        while j < len(B) and petit(B[j]):
            j += 1
        if j - k >= 2:
            l = []
            for b in B[k:j]:
                q = re.search(r'data-q="(\d+)"', b).group(1)
                l.append(f'<li><label for="q{q}"><span class="lec-lettre">{petit(b)}</span></label><textarea id="q{q}" data-q="{q}" rows="1"></textarea></li>')
            sortie.append(f'<div class="lec-q"><div class="lec-q-corps"><ul class="lec-lignes lettres">{"".join(l)}</ul></div></div>')
            k = j
            continue
        sortie.append(B[k])
        k += 1
    return sortie


# ---------- énumérations noyées dans une phrase ----------
ROMAINS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"]
LETTRES = list("abcdefghijklmnopqrstuvwxyz")
CHIFFRES = [str(i) for i in range(1, 31)]
SEULE = r"(?<![\w’'(.,:/-])"                                  # la marque commence un mot
SUIT = r"(?=[\s\u00a0]*[^\s\u00a0.,;:)?!])"                     # … et quelque chose la suit
FORMES = [("a", LETTRES, SEULE + r"{}\)" + SUIT), ("a", LETTRES, r"\({}\)" + SUIT), ("a", LETTRES, SEULE + r"{}\." + SUIT),
          ("1", CHIFFRES, SEULE + r"{}\)" + SUIT), ("1", CHIFFRES, r"\({}\)" + SUIT),
          ("i", ROMAINS, r"\({}\)" + SUIT), ("i", ROMAINS, SEULE + r"{}\." + SUIT), ("i", ROMAINS, SEULE + r"{}\)" + SUIT)]


def marques(t, styles="a1i", rang=0):
    """La plus longue suite de marques a) b) c)… du texte, à partir du rang donné : (style, [(début, fin)])."""
    mieux = ("", [])
    for style, valeurs, forme in FORMES:
        if style not in styles:
            continue
        l, pos = [], 0
        for v in valeurs[rang:]:
            m = re.compile(forme.format(v)).search(t, pos)
            if not m:
                break
            l.append((m.start(), m.end()))
            pos = m.end()
        if len(l) > len(mieux[1]):
            mieux = (style, l)
    return mieux


def eclater(h, l):
    """Coupe le HTML à chaque marque (et l'ôte) : [ce qui précède, point 1, point 2…]"""
    out = []
    net = lambda x: re.sub(r"^((?:<[a-z][^>]*>)*)[\s\u00a0\u202f]+", r"\1", re.sub(r"[\s\u00a0\u202f]+((?:</[a-z]+>)*)$", r"\1", x))
    for d, fin in reversed(l):
        h, droite = couper(h, d)
        out.append(net(couper(droite, fin - d)[1]))
    return [net(h)] + out[::-1]


def fin_de_phrase(t):
    m = re.search(r"[.!?…][\s\u00a0»”)]*[\s\u00a0](?=[A-ZÀ-Ý«])", t)
    return m.end() if m else None


def liste(style, points, rang=0):
    t = {"a": ' type="a"', "i": ' type="i"'}.get(style, "")
    return f'<ol class="lec-liste"{t}>' + "".join(f'<li value="{rang + k + 1}">{x}</li>' for k, x in enumerate(points)) + "</ol>"


def detacher_fin(points):
    """la phrase qui suit le dernier point, quand les autres n'ont qu'une phrase, revient au paragraphe"""
    if len(points) < 3 or max(len(nu(x)) for x in points[:-1]) > 220 or any(fin_de_phrase(nu(x)) for x in points[:-1]):
        return points, ""
    n = fin_de_phrase(nu(points[-1]))
    if not n:
        return points, ""
    dernier, reste = couper(points[-1], n)
    return points[:-1] + [dernier], reste


def enumerations(f, B, n):
    """« … : a) … ; b) … ; c) … » dans un long paragraphe → une vraie liste ; et la suite d'une liste, restée dans un point"""
    if f.startswith("sept-eglises/"):
        return B                                        # plans : voir plans()
    C, k = [], 0
    while k < len(B):                                   # « i. … » « ii. … » « iii. … », un paragraphe chacun → une liste
        for style, valeurs in (("i", ROMAINS), ("a", LETTRES)):
            j = k
            while j < len(B) and genre(B[j]) == ("p", []) and j - k < len(valeurs) and re.match(re.escape(valeurs[j - k]) + r"[.)][\s\u00a0]+\S", plat(B[j])):
                j += 1
            if j - k >= 3:
                points = [couper(interieur(x), re.match(r"[a-z]+[.)][\s\u00a0]+", nu(interieur(x))).end())[1] for x in B[k:j]]
                C.append(liste(style, points))
                k = j
                break
        else:
            C.append(B[k])
            k += 1
    B, sortie = C, []
    for k in range(len(B)):
        b = B[k]
        if not b:
            continue
        g, classes = genre(b)
        if g == "p" and not classes or est(b, "div", "lec-q") and "lec-q-libre" not in classes:
            m = re.search(r'<div class="lec-q-corps"><p>(.*?)</p>', b, re.S) if g == "div" else re.match(r"<p>(.*)</p>$", b, re.S)
            contenu = m.group(1) if m else ""
            t = nu(contenu)
            style, l = marques(t)
            tete = t[:l[0][0]].rstrip("\u00a0\u202f ") if l else ""
            suivant = B[k + 1] if k + 1 < len(B) else ""
            s2 = {"a": "a", "i": "i"}.get((re.search(r"^<ol[^>]* type=\"(\w)\"", suivant) or [0, "1"])[1], "1")
            if len(l) == 1 and s2 == style and re.match(r'<ol class="lec-liste"[^>]*><li value="2">', suivant) and "<br" not in contenu:
                # « … : 1) préparer… » puis une liste qui commence à 2
                avant, premier = eclater(contenu, l)
                B[k + 1] = suivant.replace('<li value="2">', f'<li value="1">{premier}</li><li value="2">', 1)
                if g == "div":
                    m2 = re.match(r"<ol.*?</ol>", B[k + 1], re.S)
                    ol = enumerations(f, [m2.group(0)], n)[0]
                    b = b[:m.start(1)] + avant + "</p>" + ol + b[m.end():]
                    B[k + 1] = B[k + 1][m2.end():]
                else:
                    b = f"<p>{avant}</p>"
                sortie.append(b)
                continue
            if len(l) >= 3 and (not tete or tete[-1] in ":?….") and (len(l) >= 5 or l[-1][1] - l[0][0] > 150) and "<br" not in contenu:
                avant, *points = eclater(contenu, l)
                points, reste = detacher_fin(points)
                ol = liste(style, points)
                reste = enumerations(f, [f"<p>{reste}</p>"], n) if reste else []      # une seconde énumération peut suivre
                if g == "div":
                    b = b[:m.start(1)] + avant + "</p>" + ol + "".join(reste) + b[m.end():]
                    sortie.append(b)
                else:
                    sortie += ([f"<p>{avant}</p>"] if avant else []) + [ol] + reste
                continue
        elif g == "ol" and classes == ["lec-liste"]:
            style = {"a": "a", "i": "i"}.get((re.search(r' type="(\w)"', b) or [0, "1"])[1], "1")
            points, change = [], False
            for v, x in re.findall(r'<li(?: value="(\d+)")?>(.*?)</li>', b, re.S):
                v = int(v) if v else (points[-1][0] + 1 if points else 1)
                st, l = marques(nu(x), style, v)
                if l and len(l) >= (1 if style != "1" else 2) and "<li" not in x:
                    premier, *suite = eclater(x, l)
                    points += [(v + k, y) for k, y in enumerate([premier] + suite)]
                    change = True
                    continue
                st, l = marques(nu(x))
                if len(l) >= 3 and st != style and l[-1][1] - l[0][0] > 150:
                    avant, *suite = eclater(x, l)
                    points.append((v, avant + liste(st, suite)))
                    change = True
                    continue
                points.append((v, x))
            if change:
                b = re.match(r"<ol[^>]*>", b).group(0) + "".join(f'<li value="{v}">{x}</li>' for v, x in points) + "</ol>"
        sortie.append(b)
    return sortie


# ---------- plans numérotés (Les sept Églises) ----------
RE_PLAN = re.compile(r'<p class="lec-plan n(\d)">(?:<b class="lec-marque">([^<]*)</b> ?)?(.*)</p>$', re.S)
STYLES_PLAN = [("I", [x.upper() for x in ROMAINS], "."), ("A", [x.upper() for x in LETTRES], "."), ("1", CHIFFRES, "."),
               ("i", ROMAINS, "."), ("a", LETTRES, "."), ("1)", CHIFFRES, ")")]


def capitales(t, fin=False):
    """nombre de signes du titre en capitales au début (ou à la fin) d'un texte ; 0 s'il n'y en a pas"""
    mots = [(m.start(), m.end(), m.group()) for m in re.finditer(r"[^\s\u00a0\u202f]+", t)]
    haut = lambda m: m == m.upper() and not re.fullmatch(r"[A-H]\.", m)
    pris = []
    for m in (reversed(mots) if fin else mots):
        if not haut(m[2]):
            break
        pris.append(m)
    while fin and pris and not re.search(r"[A-ZÀ-Ý]", pris[-1][2]):
        pris.pop()                                      # « (Apocalypse 2:7 ; cf. 22:2) QUESTIONS… » : la référence n'est pas du titre
    lettres = [m for m in pris if re.search(r"[A-ZÀ-Ý]{3}", m[2])]
    if len(lettres) < 2 or fin and not re.search(r"[.?!)][\s\u00a0\u202f]*$", t[:pris[-1][0]]):
        return 0
    return len(t) - pris[-1][0] if fin else pris[-1][1]


def plans(f, B, n):
    """I. → A. → 1. → i. → a. → 1) : une marque restée dans une phrase ouvre sa propre ligne, et le retrait suit l'emboîtement"""
    if not f.startswith("sept-eglises/"):
        return B
    suite, garde, C = [], "", []
    for b in B:                                         # titres en capitales restés au début d'un paragraphe ou au bout d'une question
        m = RE_PLAN.match(b)
        if m and re.fullmatch(r"(?:[IVX]+\.)?", m.group(2) or "") and capitales(nu(m.group(3))):
            titre, reste = couper(m.group(3), capitales(nu(m.group(3))))
            C.append(n.titre(((m.group(2) or "") + " " + re.sub(r"</?(?:strong|em)>", "", titre)).strip(), 2))
            if reste:
                a = re.match(r"([A-H]\.)[\s\u00a0]+", nu(reste))
                C.append(f'<p class="lec-plan n1"><b class="lec-marque">{a.group(1)}</b> {couper(reste, a.end())[1]}</p>' if a else f'<p class="lec-plan n1">{reste}</p>')
            continue
        q = re.search(r'<div class="lec-q-corps"><p>(.*?)</p>', b, re.S) if est(b, "div", "lec-q") else None
        k = capitales(nu(q.group(1)), True) if q else 0
        if k:
            question, titre = couper(q.group(1), len(nu(q.group(1))) - k)
            C += [b[:q.start(1)] + question + b[q.end(1):], n.titre(re.sub(r"</?(?:strong|em)>", "", titre), 2)]
            continue
        C.append(b)
    B = []
    for b in C:                                         # un bout de ligne passé dessous
        m, a = RE_PLAN.match(b), RE_PLAN.match(B[-1]) if B else None
        if m and a and not m.group(2):
            ta, tb = nu(a.group(3)).strip(), nu(m.group(3)).strip()
            if re.match(r"[a-zà-ÿ(]", tb) or ta.count("(") > ta.count(")") or re.search(r"[,;–-]$", ta) or len(tb) < 60 and not re.search(r"[.:?]$", ta):
                B[-1] = B[-1][:-4].rstrip() + " " + m.group(3) + "</p>"
                continue
        B.append(b)
    for b in B:
        m = RE_PLAN.match(b)
        if not m:
            suite.append(b)
            garde = ""
            continue
        marque, contenu = (m.group(2) or "").strip(), m.group(3)
        chiffre = re.match(r"(\d{1,2}\.)[\s\u00a0]+", nu(contenu)) if not marque else None
        if chiffre and suite and isinstance(suite[-1], list) and suite[-1][1] == f"{int(chiffre.group(1)[:-1]) - 1}.":
            marque, contenu = chiffre.group(1), couper(contenu, chiffre.end())[1]      # « 5. ___ a écrit son Évangile »
        if garde and not marque:
            marque, garde = garde, ""
        # une marque seule en fin de ligne appartient à la suivante
        t = nu(contenu)
        fin = re.search(r"[\s\u00a0]([A-Z]|[ivx]{1,4}|[a-h])\.[\s\u00a0]*$", t)
        if fin and re.search(r"[.):!?»”\d][\s\u00a0]*$", t[:fin.start()]):
            garde = fin.group(1) + "."
            contenu = couper(contenu, fin.start())[0]
        else:
            garde = ""
        suite.append(["plan", marque, contenu])
    # « NOTES » : la place laissée pour écrire ; les notes de bas de page, restées entre deux paragraphes, vont à la fin
    propre, bas, apres_notes = [], [], False
    for k, x in enumerate(suite):
        if not isinstance(x, list):
            if genre(x)[0] == "h2" and plat(x) == "NOTES":
                apres_notes = True
                propre += [n.titre("Mes notes", 2), f'<div class="lec-q lec-q-libre"><div class="lec-q-corps">{zone(n.case(), "Mes notes", lignes=5)}</div></div>']
                continue
        elif apres_notes and not x[1]:
            t = nu(x[2]).strip()
            m = re.match(r"(\d{1,2})\.?[\s\u00a0]+(?=[A-ZÀ-Ý])", t)
            if m and len(t) < 700:
                bas.append(f"<sup>{m.group(1)}</sup> " + couper(x[2], m.end())[1])
                continue
        propre.append(x)
    suite = propre
    if bas:
        k = next((k for k, x in enumerate(suite) if not isinstance(x, list) and "lec-credits" in genre(x)[1]), len(suite))
        suite.insert(k, '<p class="lec-credits">' + "<br>".join(bas) + "</p>")
    # les marques attendues, d'après ce qui est ouvert
    sortie, pile = [], []                               # pile : [(style, rang)]

    def poser(marque, contenu):
        """ligne du plan, à son niveau"""
        if marque in ("–", ""):
            niveau = min(5, len(pile) + (marque == "–"))
        else:
            lus = [(st, valeurs.index(marque[:-1])) for st, valeurs, sep in STYLES_PLAN if marque[-1:] == sep and marque[:-1] in valeurs]
            if not lus:
                niveau = min(5, len(pile) + 1)
            else:
                ouverts = [st for st, _ in pile]
                # la lecture qui continue une suite ouverte d'abord (« i. » après « h. »), puis un premier point, puis un style déjà ouvert
                note = lambda x: (3 if (x[0], x[1] - 1) in pile else 2 if x[1] == 0 and x[0] not in ouverts else 1 if x[0] in ouverts else 0)
                st, rang = max(lus, key=note)
                if st in ouverts:
                    del pile[ouverts.index(st) + 1:]
                    pile[-1] = (st, rang)
                else:
                    if st == "I":
                        pile.clear()
                    elif st == "A":
                        pile[:] = [x for x in pile if x[0] == "I"]
                    pile.append((st, rang))
                niveau = min(5, len([x for x in pile if x[0] != "I"]) or 1)
        if not marque and (not pile or len(nu(contenu)) > 170):
            sortie.append(f"<p>{contenu}</p>")          # un paragraphe ordinaire, pas une ligne du plan
            return
        if re.fullmatch(r"[A-H]\.", marque) and len(nu(contenu)) < 130 and "<strong>" not in contenu:
            contenu = f"<strong>{contenu}</strong>"                     # les grandes parties du plan
        m = f'<b class="lec-marque">{marque}</b> ' if marque else ""
        sortie.append(f'<p class="lec-plan n{max(1, niveau)}">{m}{contenu}</p>')

    for x in suite:
        if not isinstance(x, list):
            if genre(x)[0] == "h2":
                pile.clear()
            sortie.append(x)
            continue
        _, marque, contenu = x
        t, coupes, vues = nu(contenu), [], []
        # simulation de la pile pendant la lecture de la ligne
        ouvert = list(pile)
        if marque[:-1]:
            for st, valeurs, sep in STYLES_PLAN:
                if marque[-1:] == sep and marque[:-1] in valeurs:
                    rang = valeurs.index(marque[:-1])
                    noms = [a for a, _ in ouvert]
                    if (st, rang - 1) in ouvert or (rang == 0 and st not in noms) or st in noms:
                        if st in noms:
                            del ouvert[noms.index(st):]
                        ouvert.append((st, rang))
                        break
        candidats = [(m.start(1), m.end(2), m.group(1), m.group(2)) for m in
                     re.finditer(r"(?:^|(?<=[\s\u00a0]))([A-Z]|[ivx]{1,5}|[a-z]|\d{1,2})([.)])(?=[\s\u00a0]*[A-ZÀ-Ý«“\d(])", t)]
        for k, (d, fin, v, sep) in enumerate(candidats):
            for st, valeurs, sp in STYLES_PLAN:
                if sp != sep or v not in valeurs or st in ("I", "1"):
                    continue
                rang, noms = valeurs.index(v), [a for a, _ in ouvert]
                suivant = rang + 1 < len(valeurs) and any(c[2] == valeurs[rang + 1] and c[3] == sep for c in candidats[k + 1:])
                continue_ = (st, rang - 1) in ouvert and rang > 0 or st == "A" and (st, rang - 2) in ouvert
                ouvre = rang == 0 and st not in noms and st not in ("A",) and (suivant or not t[:d].strip())
                # une initiale (« J. L. Dybdahl », « C. S. Lewis ») n'est pas une marque : elle doit suivre une fin de phrase
                if st == "A" and not (re.search(r"(?:^|[.):!?»”\d])[\s\u00a0]*$", t[:d]) and re.match(r"[\s\u00a0]*[A-ZÀ-Ý][a-zà-ÿ’']", t[fin:])):
                    continue_ = False
                if continue_ or ouvre:
                    if st in noms:
                        del ouvert[noms.index(st):]
                    ouvert.append((st, rang))
                    coupes.append((d, fin))
                    vues.append(v + sep)
                    break
        if not coupes:
            poser(marque, contenu)
            continue
        avant, *points = eclater(contenu, coupes)
        if avant or marque:
            poser(marque, avant)
        for v, x2 in zip(vues, points):
            poser(v, x2)
    return sortie


# ---------- références à lire, l'une après l'autre ----------
def seule_reference(b):
    """le cadre ne contient qu'une ou deux références et une case"""
    if not est(b, "div", "lec-q") or "lec-q-libre" in genre(b)[1] or b.count("<textarea") != 1 or numero_de(b) is not None:
        return None
    c = re.search(r"<p>(.*?)</p>", b, re.S)
    if not c or '<a class="ref"' not in c.group(1):
        return None
    reste = re.sub(r'<a class="ref".*?</a>|<[^>]+>|[\s\u00a0\u202f;,.:()–-]|\bet\b|\bvoir\b', "", c.group(1))
    return re.sub(r"</?strong>", "", c.group(1)).strip() if not reste else None


def references(f, B, n):
    """« Que promet le Seigneur…? » puis quatre cadres d'une référence chacun → une question, une ligne par référence"""
    sortie, k = [], 0
    while k < len(B):
        j = k
        while j < len(B) and seule_reference(B[j]):
            j += 1
        if j == k:
            sortie.append(B[k])
            k += 1
            continue
        l = "".join(f'<li><label for="q{q}">{seule_reference(b)}</label><textarea id="q{q}" data-q="{q}" rows="1"></textarea></li>'
                    for b in B[k:j] for q in [re.search(r'data-q="(\d+)"', b).group(1)])
        l = f'<ul class="lec-lignes">{l}</ul>'
        avant = sortie[-1] if sortie else ""
        if est(avant, "div", "lec-q") and "lec-q-libre" not in genre(avant)[1] and "lec-lignes" not in avant:
            sortie[-1] = re.sub(r"</div></div>$", l + "</div></div>", avant)
        else:
            tete = ""
            if est(avant, "p") and not genre(avant)[1] and re.search(r"[?:]$", plat(avant)):
                # la dernière phrase du paragraphe est la question ; ce qui la précède reste un paragraphe
                t = nu(interieur(avant))
                fins = [m.end() for m in re.finditer(r"[.!?…][\s\u00a0\u202f»”)]+(?=[A-ZÀ-Ý«])", t)]
                if fins and len(t) > 120:
                    reste, tete = couper(interieur(avant), fins[-1])
                    sortie[-1] = f"<p>{reste}</p>"
                else:
                    tete = interieur(avant)
                    sortie.pop()
            sortie.append('<div class="lec-q"><span class="lec-q-num lec-q-puce" aria-hidden="true"></span><div class="lec-q-corps">'
                          + (f"<p>{tete}</p>" if tete else "") + l + "</div></div>" if tete else f'<div class="lec-q"><div class="lec-q-corps">{l}</div></div>')
        k = j
    return sortie


def blancs(f, B, n):
    """une liste a, b, c qui n'a que des blancs → des lignes à remplir, dans le cadre de la question"""
    sortie = []
    for b in B:
        items = re.findall(r"<li(?: value=\"\d+\")?>(.*?)</li>", b, re.S) if est(b, "ol", "lec-liste") else []
        if len(items) > 1 and all(re.fullmatch(r'\s*(<input class="lec-blanc"[^>]*>)\s*', i) for i in items):
            l = "".join(f'<li><label><span class="lec-lettre">{"abcdefgh"[k]}</span></label>{i.strip()}</li>' for k, i in enumerate(items))
            l = f'<ul class="lec-lignes lettres">{l}</ul>'
            avant = sortie[-1] if sortie else ""
            if est(avant, "div", "lec-q") and "lec-q-libre" not in genre(avant)[1]:
                sortie[-1] = re.sub(r"</div></div>$", l + "</div></div>", avant)
            elif est(avant, "p") and "?" in plat(avant):
                sortie[-1] = f'<div class="lec-q"><span class="lec-q-num lec-q-puce" aria-hidden="true"></span><div class="lec-q-corps"><p>{interieur(avant)}</p>{l}</div></div>'
            else:
                sortie.append(f'<div class="lec-q"><div class="lec-q-corps">{l}</div></div>')
            continue
        sortie.append(b)
    return sortie


# ---------- titres courants ----------
def titres_courants(f, B, n):
    """le titre du chapitre, répété en haut de chaque page d'un livre, s'était glissé dans le texte : seul le premier reste"""
    if f != "trinite/16-defendre-la-divinite-vance-ferrell":
        return B
    courant = re.compile(r"^\d{1,3}\.? (?:(?:Défense de|Défendre) la Divinité|L.Esprit de Prophétie ?: La Divinité du Saint-Esprit)(?:$|\s)", re.I)
    propre = []
    for b in B:
        t = plat(b)
        if courant.match(t):
            if genre(b)[0] in ("h2", "h3") and courant.fullmatch(t) or courant.fullmatch(t):
                continue
            if genre(b)[0] == "p":
                b = f"<p>{couper(interieur(b), courant.match(nu(interieur(b)).replace(chr(160), ' ').replace(chr(8239), ' ')).end())[1]}</p>" if courant.match(nu(interieur(b)).replace(chr(160), ' ').replace(chr(8239), ' ')) else b
        propre.append(b)
        a = propre[-2] if len(propre) > 1 else ""       # (b vient d'être ajouté)
        if genre(a)[0] in ("h2", "h3") and re.search(r"ESPRIT DE$", plat(a)) and genre(b)[0] == "p" and plat(b).startswith("PROPHÉTIE "):
            propre[-2] = re.sub(r"((?:</strong>)?</h\d>)$", r" PROPHÉTIE\1", a)       # le dernier mot du titre était passé dans le texte
            propre[-1] = f"<p>{couper(interieur(b), len('PROPHÉTIE '))[1]}</p>"
    B = propre
    cle = lambda b: re.sub(r"[^a-zà-ÿ0-9]+", " ", plat(b).lower())
    vus, sortie = collections.Counter(cle(b) for b in B if genre(b)[0] in ("h2", "h3")), []
    deja = set()
    for b in B:
        t = cle(b)
        if genre(b)[0] in ("h2", "h3") and vus[t] > 1:
            if t in deja:
                continue
            deja.add(t)
        sortie.append(b)
    return sortie


# ---------- leçons FAST ----------
LECON_FAST = re.compile(r"^fast-(?:cles-de-reveil|formation-de-base|kit-de-survie|tactiques-d-equipe)/\d\d-")
SURTITRES = re.compile(r"^(?:Suggestions pratiques|Illustration|Ressources? (?:supplémentaires?|complémentaires?))$", re.I)
SIGNATURE = re.compile(r"^(L.Éditeur|Le Rédacteur),?(?: Caché en Christ)?$", re.I)


def fast(f, B, n):
    """mémo signé, objectifs de la semaine à cocher, devise, lignes numérotées, « Suggestions pratiques » au-dessus de son titre"""
    if not f.startswith("fast-"):
        return B
    from versets import lier
    romain = re.compile(r"\b(I{1,3}) (Rois|Samuel|Chroniques|Corinthiens|Thessaloniciens|Timothée|Pierre|Jean) (\d+(?::\d+(?:-\d+)?)?)")
    B = ["".join(x if x.startswith("<") else romain.sub(lambda m: lier(f"{len(m.group(1))} {m.group(2)} {m.group(3)}"), x) for x in re.split(r'(<a class="ref".*?</a>|<[^>]+>)', b)) if romain.search(b) else b for b in B]
    sortie, partie, k = [], "", 0
    while k < len(B):
        b = B[k]
        g, classes = genre(b)
        t = plat(b)
        if g in ("h2", "h3"):
            partie = t
            suivant = B[k + 1] if k + 1 < len(B) else ""
            if SURTITRES.match(t) and genre(suivant)[0] in ("h2", "h3") and "lec-surtitre" not in b:
                m = re.match(r"(<h\d[^>]*>)(.*)(</h\d>)$", suivant, re.S)
                titre = html.escape(en_minuscules(nu(m.group(2)).strip()) if a_l_anglaise(nu(m.group(2))) else nu(m.group(2)).strip(), quote=False)
                sortie.append(f'{m.group(1)}<span class="lec-surtitre">{t}<span class="lec-cache"> : </span></span>{titre}{m.group(3)}')
                k += 2
                # l'illustration se recopie à la main pendant la réunion : la page du livret est vide, le dessin est dans un autre document
                if t == "Illustration" and LECON_FAST.match(f) and (k >= len(B) or "lec-credits" in genre(B[k])[1]):
                    sortie.append(f'<p class="lec-renvoi">À recopier à la main pendant la réunion. <a href="#/lire/{f.split("/")[0]}/les-illustrations-du-cours">Voir le dessin et ses explications</a></p>')
                continue
        m = SIGNATURE.match(t) if g == "p" else None
        if m and (k + 1 < len(B) and plat(B[k + 1]).lower() == "caché en christ" or "caché" in t.lower()):
            k += 1 if "caché" in t.lower() else 2
            sortie.append(f'<p class="lec-signature">{"L’éditeur" if "diteur" in m.group(1) else "Le rédacteur"},<br>caché en Christ</p>')
            continue
        if partie == "Objectifs" and g in ("h2", "h3") and LECON_FAST.match(f):
            j = next((j for j in range(k + 1, len(B)) if genre(B[j])[0] in ("h2", "h3")), len(B))
            corps = [x for x in B[k + 1:j] if not re.fullmatch(r"Nom : (?:Paraphé par|Initiales) :", plat(x)) and (plat(x) or "<img" in x)]
            devise = []
            while corps and re.fullmatch(r"<p><em>.*</em></p>", corps[-1], re.S):
                devise.insert(0, corps.pop())
            if corps and all(genre(x) in (("p", []), ("div", ["lec-q"])) for x in corps):
                sortie.append(b)
                points = []
                for x in corps:
                    c = interieur(x) if genre(x)[0] == "p" else re.search(r'<div class="lec-q-corps"><p>(.*?)</p>', x, re.S).group(1)
                    points.append(f'<li><label><input type="checkbox" data-c="{n.coche()}"><span>{c}</span></label></li>')
                sortie.append(f'<ul class="lec-coches">{"".join(points)}</ul>')
                if devise:
                    c = " ".join(re.sub(r"</?em>", "", interieur(x)).strip() for x in devise)
                    if '<a class="ref"' in c:
                        sortie.append(f'<blockquote class="lec-citation"><p>{c}</p></blockquote>')
                    else:
                        c = re.sub(r"^FAST ", "<strong>FAST</strong><br>", c)
                        c = re.sub(r"([a-zà-ÿ,])\s(?=(?:Ensuite|Quand|Qui|Que|En|Mais|Ce|Au|D’|D'|Et|Le lancement|Déterminera|Tous)\b)", r"\1<br>", c) if "FAST" not in c else c
                        sortie.append(f'<p class="lec-devise">{c}</p>')
                k = j
                continue
        if partie == "Recherche biblique" and sortie and genre(sortie[-1])[0] in ("h2", "h3", "p") and re.fullmatch(r'<p><em>[^<]*<a class="ref"[^>]*>[^<]*</a>\s*</em></p>', b) and len(sortie) > 1 \
                and not any(est(x, "div", "lec-q") for x in sortie[-2:]):
            sortie.append(f'<blockquote class="lec-citation"><p>{re.sub("</?em>", "", interieur(b))}</p></blockquote>')
            k += 1
            continue
        # « 1. » « 2. » « 3. », chacun dans son cadre → des lignes numérotées dans un seul
        j = k
        while j < len(B) and est(B[j], "div", "lec-q") and re.fullmatch(r"\d\.", plat(B[j])) and "<textarea" in B[j]:
            j += 1
        if j - k > 1:
            l = "".join(f'<li><label for="q{q}"><span class="lec-lettre">{plat(x)[:-1]}</span></label><textarea id="q{q}" data-q="{q}" rows="2"></textarea></li>'
                        for x in B[k:j] for q in [re.search(r'data-q="(\d+)"', x).group(1)])
            sortie.append(f'<div class="lec-q"><div class="lec-q-corps"><ul class="lec-lignes lettres">{l}</ul></div></div>')
            k = j
            continue
        m = re.fullmatch(r"Clé #(\d+)\. (.+?)\.?", t) if g == "p" else None
        if m and re.fullmatch(r"<p><strong>.*</strong></p>", b, re.S):
            sortie.append(n.titre(f"Clé n° {m.group(1)}. {html.escape(m.group(2), quote=False)}"))
            suivant = B[k + 1] if k + 1 < len(B) else ""
            if re.fullmatch(r'<p><em>.*<a class="ref"[^>]*>[^<]*</a>[^<]*</em></p>', suivant, re.S):
                sortie.append(f'<blockquote class="lec-citation"><p>{re.sub("</?em>", "", interieur(suivant)).strip()}</p></blockquote>')
                k += 1
            k += 1
            continue
        if t == "Yes" and k + 1 < len(B) and plat(B[k + 1]) == "No":
            sortie.append('<ul class="lec-coches lec-decision">' + "".join(f'<li><label><input type="checkbox" data-c="{n.coche()}"><span>{x}</span></label></li>' for x in ("Oui", "Non")) + "</ul>")
            k += 2
            continue
        sortie.append(b)
        k += 1
    return sortie


# ---------- places à remplir ----------
def trous(f, B, n):
    """« ____ » : un champ où écrire dans une fiche de participant ; un blanc dessiné, sans signes, dans un guide"""
    def blanc(m):
        if not f.endswith("-participant"):
            return '<span class="lec-trou"></span>'
        n.b += 1
        return f'<input class="lec-blanc" type="text" data-b="{n.b}" size="14" aria-label="Mot à compléter" autocomplete="off" spellcheck="false">'

    def texte(m):
        t = re.sub(r"(?<=\b[A-Z])_{3,}", "…", m.group(1))             # « la famille de frère G_____ » : un nom tu
        t = re.sub(r"_+([A-Za-zà-ÿ][a-zà-ÿ’]+)_+", r"<strong>\1</strong>", t)      # « Pour _marcher__ » : la réponse, sur sa ligne
        return ">" + re.sub(r"_{2,}(?:[ \u00a0]_{2,})*", blanc, t)
    return [re.sub(r">([^<]+)", texte, b) if "__" in b else b for b in B]


# ---------- tableaux trop larges pour un téléphone ----------
def largeur(c):
    """largeur, en pixels, de ce qui ne se coupe pas dans une case : un mot, ou une référence entière"""
    lien = r'<a class="ref"[^>]*>(.*?)</a>'
    mots = re.split(r"[\s\u00a0\u202f/-]+", nu(re.sub(lien, " ", c, flags=re.S)))
    return max([len(nu(x)) * 7.6 + 14 for x in re.findall(lien, c, re.S)] + [len(x) * 7.8 for x in mots])


def tableaux(f, B, n):
    """un tableau à en-tête, trop large pour un téléphone, y devient une carte par rangée (classes « empile tete ») :
    la première case en titre, puis chaque case sous l'intitulé de sa colonne (data-titre)"""
    for k, b in enumerate(B):
        m = re.fullmatch(r'<div class="lec-table"><table>(.*)</table></div>', b, re.S)
        if not m or "<input" in b:
            continue
        rangs = [re.findall(r"<td[^>]*>(.*?)</td>", l, re.S) for l in re.findall(r"<tr>(.*?)</tr>", m.group(1), re.S)]
        if len(rangs) < 3 or len({len(r) for r in rangs}) > 1 or not 3 <= len(rangs[0]) <= 6 or any(not nu(r[0]).strip() for r in rangs[1:]):
            continue
        long_ = max(len(nu(c)) for r in rangs[1:] for c in r) >= 70           # des phrases, en colonnes de trois mots
        # une première rangée qui porte des références n'est pas une ligne d'intitulés (sauf si sa première case est vide)
        if any('class="ref"' in c for c in rangs[0]) and nu(rangs[0][0]).strip() or not long_ and sum(max(largeur(r[j]) for r in rangs) + 19 for j in range(len(rangs[0]))) <= 340:
            continue
        titres_ = [html.escape(plat(c), quote=True) for c in rangs[0]]
        corps = "".join(f"<tr><td>{r[0]}</td>" + "".join(f'<td data-titre="{titres_[j]}">{c}</td>' if nu(c).strip() else "<td></td>" for j, c in enumerate(r[1:], 1)) + "</tr>" for r in rangs[1:])
        court = " court" if max(len(nu(c)) for r in rangs[1:] for c in r[1:]) <= 34 and max(len(t) for t in titres_[1:]) <= 24 else ""
        B[k] = f'<div class="lec-table empile tete{court}"><table><tr>' + "".join(f"<td>{c}</td>" for c in rangs[0]) + f"</tr>{corps}</table></div>"
    return B


# ---------- titres en capitales ----------
# « POUR VOTRE RÉFLEXION » → « Pour votre réflexion » : plus calme à lire ; les noms propres reprennent leur majuscule
NOMS = """Dieu Jésus Jésus-Christ Christ Seigneur Saint-Esprit Bible Trinité Créateur Sauveur Babylone Harmaguedon Apocalypse Mahomet Jéhovah Armstrong Agneau
Avocat Ellen White Judas Marie Simon Daniel Smyrne Pergame Thyatire Philadelphie Laodicée Éphèse Sardes Romains Jean Deutéronome Église Satan Israël Jérusalem Écritures
Marthe Pierre Paul Moïse Abraham David Adam Ève Noël Pâques Tahiti Nicodème Pilate Harvestime Altamont Hérode Lazare Thomas Doug Batchelor Pentecôte Écriture""".split()
PROPRES = [(r"\b" + x.lower() + r"\b", x) for x in NOMS] + [
    (r"\bsaint esprit\b", "Saint-Esprit"), (r"\besprit saint\b", "Esprit saint"), (r"\besprit de prophétie\b", "Esprit de prophétie"), (r"\bnouveau testament\b", "Nouveau Testament"),
    (r"\bancien testament\b", "Ancien Testament"), (r"\btémoins de Jéhovah\b", "Témoins de Jéhovah"), (r"\bamazing disciples\b", "Amazing Disciples"),
    (r"\bgrand prêtre\b", "Grand Prêtre"), (r"\breview & herald\b", "Review & Herald"), (r"\bharvestime books\b|\bHarvestime books\b", "Harvestime Books"), (r"\btn (?=\d{5})", "TN "),
    (r"\bdu père, du fils\b", "du Père, du Fils"), (r"\bpersonnes de la divinité\b", "personnes de la Divinité"), (r"^la divinité partagera", "La Divinité partagera"),
    (r"« he »", "« He »"), (r"\bj\.-c\.", "J.-C."), (r"\bcolere\b", "colère"), (r"\bconsecration\b", "consécration"), (r"\béglise mondiale de Dieu\b|\bÉglise mondiale de Dieu\b", ": Église mondiale de Dieu"),
    (r"\bsupplémentaire ?:?$", "Supplément"), (r"\bcharte\b", "charte"), (r"\bla parole(?=$| de Dieu)", "la Parole")]


def en_minuscules(t):
    m = re.match(r"^((?:[IVX]+\.|\d+ ?[-–.])[\s\u00a0]*)?(.*)$", t, re.S)
    n = m.group(2).replace("Ecriture", "Écriture")
    # un titre écrit à l'anglaise garde ses sigles (FAST, ABC) ; dans un titre en capitales, on ne peut pas les reconnaître
    sigles = set(re.findall(r"\b[A-Z]{3,5}\b", n)) - {"PLUS"} if n != n.upper() else set()
    n = n.lower()
    for x in sigles:
        n = re.sub(rf"\b{x.lower()}\b", x, n)
    for motif, juste in PROPRES:
        n = re.sub(motif, juste, n)
    n = re.sub(r"(?<!\béd)([.?!][\s\u00a0\u202f]+)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), n)
    k = re.search(r"[a-zà-ÿ]", n, re.I)
    if k and re.fullmatch(r"[\W\d]*", n[:k.start()]):
        n = n[:k.start()] + n[k.start()].upper() + n[k.start() + 1:]
    return (m.group(1) or "") + n


ANGLAIS = re.compile(r"^(?:disciple-incroyable|fast-[a-z-]+|enfants)/")


def a_l_anglaise(t):
    """« Se Lier d'Amitié avec les Membres de la Communauté » : une majuscule à chaque mot"""
    mots = re.findall(r"[A-Za-zÀ-ÿ]{4,}", t)[1 if re.match(r"[«“\s]*[A-Za-zÀ-ÿ]{4}", t) else 0:]
    mots = [x for x in mots if x.lower() not in {y.lower() for y in NOMS} and x != x.upper()]
    return bool(mots) and sum(x[0].isupper() for x in mots) * 2 >= len(mots) and not re.search(r"\b(?:Manual|The|Survival|Kit)\b", t)


def titres(f, B, n):
    sortie = []
    for b in B:
        avant = plat(sortie[-1]) if sortie else ""
        if f.startswith("historacles/") and genre(b)[0] in ("h2", "h3") and re.match(r"L.histoire", avant) and re.fullmatch(r'<h\d[^>]*>(?:<strong>)?<a class="ref"[^>]*>[^<]*</a>(?:</strong>)?</h\d>', b):
            sortie.append(f'<p>{re.sub("</?strong>", "", interieur(b))}</p>')      # la référence du récit n'est pas un second titre
            continue
        if genre(b)[0] in ("h2", "h3", "h4") and len(plat(b)) > 100 and re.search(r"[.:]$", plat(b)):
            sortie.append(f'<p>{re.sub("</?strong>", "", interieur(b))}</p>')      # une phrase entière n'est pas un titre
            continue
        if genre(b)[0] == "p" and not genre(b)[1] and len(plat(b)) < 260 and re.match(r"[¹²³⁴⁵⁶⁷⁸⁹]+\s*(?:https?:|www\.)", plat(b)):
            sortie.append(f'<p class="lec-credits">{interieur(b)}</p>')            # une adresse en note
            continue
        m = re.match(r"<p><(em|strong)>([^<]{8,80}?)[\s\u00a0]*</\1>(?: |\u00a0)?([A-ZÀ-Ý].*)$", b, re.S) if f.startswith("fast-") and genre(b) == ("p", []) else None
        if m and not re.search(r"[.!?:»]$", html.unescape(m.group(2))) and a_l_anglaise(html.unescape(m.group(2))):
            # « Cela N'Arrivera Pas Par Hasard Plutôt que… » : un intertitre au début du paragraphe
            sortie.append(f"<p><strong>{html.escape(en_minuscules(html.unescape(m.group(2))), quote=False)}.</strong> {m.group(3)}")
            continue
        m = re.match(r"<p>((?:<em>|<strong>)*)(Note|Remarque)[\s\u00a0]+(?=[A-ZÀ-Ý«])", b)
        if m:                                           # « Note Seule une rencontre… »
            sortie.append(f"<p><strong>{m.group(2)}\u00a0:</strong> {m.group(1)}{b[m.end():]}")
            continue
        m = re.fullmatch(r"<p><strong>([^<]{8,90})</strong></p>", b) if ANGLAIS.match(f) else None
        if m and genre(sortie[-1] if sortie else "")[0] in ("h2", "h3", "p") and not re.match(r"Par |Semaine \d+ — ", plat(b)) and not re.search(r"[.:,;»]$", plat(b)) and a_l_anglaise(plat(b)):
            b = n.titre(interieur(interieur(b))) if n else b                          # une ligne en gras, à l'anglaise : un intertitre
        m = re.fullmatch(r"<p><strong>(Semaine \d+ — Jour \d+[\s\u00a0\u202f]*: [^<]+)</strong></p>", b) if n else None
        if m:
            b = n.titre(m.group(1))
        if genre(b)[0] in ("h2", "h3", "h4") and re.search(r"[^:] ?:$", plat(b)):
            b = re.sub(r"[\s\u00a0\u202f]*:[\s\u00a0]*((?:</(?:strong|em)>)*</h\d>)$", r"\1", b)      # « L'histoire : » → « L'histoire »
        t = plat(b)
        if ANGLAIS.match(f) and genre(b)[0] in ("h2", "h3", "h4") and t != t.upper() and "lec-surtitre" not in b and " = " not in t and a_l_anglaise(t):
            j = en_minuscules(nu(interieur(b)).strip())
            j = re.sub(r"^(Semaine .*?[\u00a0 ]: )(\S)", lambda m: m.group(1) + m.group(2).upper(), j)       # « Semaine deux : La méthode du Christ »
            j = re.sub(r"(« ?[\u00a0]?)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), j)
            j = j.replace("quatre c de", "quatre C de").replace("Obstacle n°4", "Obstacle n° 4").replace("Obstacle n°", "Obstacle n°")
            b = re.sub(r"^(<h\d[^>]*>).*(</h\d>)$", lambda m: m.group(1) + html.escape(j, quote=False) + m.group(2), b, flags=re.S)
            sortie.append(b)
            continue
        if genre(b)[0] in ("h2", "h3", "h4") and t == t.upper() and len(re.findall(r"[A-ZÀ-Ý]", t)) > 4:
            b = re.sub(r"^(<h\d[^>]*>).*(</h\d>)$", lambda m: m.group(1) + html.escape(en_minuscules(nu(interieur(b)).strip()), quote=False) + m.group(2), b, flags=re.S)
        sortie.append(b)
    return sortie


# ---------- numéros perdus ----------
def numeros(f, B, n):
    """• entre les questions 1 et 3 : c'est la 2 ; • juste avant la 2, en début d'étude : c'est la 1"""
    C = []
    for b in B:                                         # « 9. » resté seul au-dessus de sa question
        m = re.fullmatch(r"<? ?(\d{1,2})\.", plat(C[-1])) if C and genre(C[-1]) == ("p", []) else None
        if m and b.startswith('<div class="lec-q"><span class="lec-q-num lec-q-puce"'):
            C.pop()
            b = b.replace('<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>', f'<span class="lec-q-num" aria-hidden="true">{m.group(1)}</span>', 1)
        C.append(b)
    B = C
    for k, b in enumerate(B):                           # « 1. 4. Jésus était… » : c'est le point 4
        m = re.match(r'<ol class="lec-liste"><li>((?:<(?:em|strong)>)*)[\s\u00a0]*(\d{1,2})\.[\s\u00a0\u202f]+', b)
        if m and int(m.group(2)) > 1:
            B[k] = f'<ol class="lec-liste"><li value="{m.group(2)}">{m.group(1)}' + b[m.end():]
    avant = None
    for k, b in enumerate(B):
        if numero_de(b) is not None:
            avant = numero_de(b)
            continue
        if not (b.startswith('<div class="lec-q"><span class="lec-q-num lec-q-puce"') and "?" in plat(b)):
            continue
        # la prochaine question numérotée, sans autre question à puce entre les deux
        for c in B[k + 1:]:
            if numero_de(c) is not None or est(c, "div", "lec-q") and "lec-q-libre" not in genre(c)[1] or est(c, "ol", "lec-liste") and re.search(r'<li value="\d+">', c):
                break
        else:
            continue
        suivant = numero_de(c)
        if suivant and suivant >= 2 and (avant or 0) == suivant - 2:
            B[k] = b.replace('<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>', f'<span class="lec-q-num" aria-hidden="true">{suivant - 1}</span>', 1)
            avant = suivant - 1
    return B


# ---------- versets à mémoriser ----------
def versets(f, B, n):
    """sous « Mémorisation des Écritures », le verset est à apprendre : une citation, pas une question"""
    for k, b in enumerate(B[1:], 1):
        if est(b, "div", "lec-q") and re.match(r"h[23]$", genre(B[k - 1])[0]) and re.search("mémoris", plat(B[k - 1]), re.I) and "?" not in plat(b).split("«")[0]:
            c = re.search(r"<p>(.*?)</p>", b, re.S).group(1)
            B[k] = f'<blockquote class="lec-citation"><p>{re.sub("</?strong>", "", c)}</p></blockquote>'
    return B


# ---------- phrases coupées par une fausse liste ----------
# « … comme l'indique la chronologie de Daniel » ¦ « 7. Ce jugement… » : le nombre en tête de ligne n'est pas un numéro de liste
from versets import LIVRES as LIVRES_BIBLE  # noqa: E402
NOMS_LIVRES = "|".join(sorted({re.sub(r"^\d ", "", x) for x in LIVRES_BIBLE}, key=len, reverse=True))
ATTEND = re.compile(r"(?:(?:^|[\s(«])(?:" + NOMS_LIVRES + r"|[Vv]ersets?|[Pp]ages?|pp?\.|chapitre|et|ou|Ibid\.,)|\d,)$")


def recoller(a, contenu, lien=" ", dedans=False):
    """met la suite d'une phrase au bout du dernier paragraphe (ou point de liste, ou question) d'un bloc ; dedans : avant la fin du gras"""
    if genre(a)[0] in ("ul", "ol"):
        k = [m.start() for m in re.finditer(r"(?:</span></label>)?</li>", a)][-1]
    elif est(a, "div", "lec-q"):
        k = re.search(r"</p>", a).start()
    else:
        k = re.search(r"</\w+>$", a).start()
    if dedans:
        k = re.search(r"(?:</(?:strong|em)>\s*)*$", a[:k]).start()
    return a[:k].rstrip() + lien + contenu.strip() + a[k:]


def texte_nu(b):
    """le texte d'un bloc, un blanc à remplir compté pour un signe"""
    return plat(re.sub(r"<input[^>]*lec-blanc[^>]*>", "▢", b))


def courant(b):
    """un bloc de texte ordinaire, que la suite d'une phrase peut finir"""
    g, c = genre(b)
    return g == "p" and not c or g in ("ul", "ol") and bool(c) and c[0] in ("lec-liste", "lec-coches") or g == "div" and c == ["lec-q"] and "<p>" in b


def coupures(f, B, n):
    sortie = []
    for b in B:
        a = sortie[-1] if sortie else ""
        if not a or not courant(a):
            sortie.append(b)
            continue
        ta, tb = texte_nu(a), texte_nu(b)
        m = re.match(r'<ol class="lec-liste"( type="A")?><li value="(\d+)">(.*?)</li>(.*)</ol>$', b, re.S)
        p = genre(b) == ("p", [])
        if m and m.group(1) and m.group(2) == "3" and ta.endswith("J.-"):          # « 534 ap. J.- » ¦ « C. Le dernier… »
            a = recoller(a, "C. " + m.group(3), "")
        elif ATTEND.search(ta) and len(ta) > 30 and (m and not m.group(1) and "<li" not in m.group(3) or p and re.fullmatch(r"\d+\.", tb)):
            nombre = m.group(2) if m else tb[:-1]
            question = est(a, "div")
            a = recoller(a, nombre + (")" if ta.count("(") > ta.count(")") else "") + ("" if question else "."), dedans=question)
            if m and (question or m.group(3).startswith("<strong>")):
                sortie[-1] = a
                sortie.append(f"<p>{m.group(3)}</p>")                              # la réponse, ou une phrase en gras : son propre paragraphe
                a = None
            elif m:
                a = recoller(a, m.group(3))
        elif p and re.match(r"(?:▢ ?)*[,;?!»)]", tb) and not re.search(r"[.!…]$", ta):       # « … de répondre » ¦ « ? Lorsqu'on… »
            m = None
            a = recoller(a, interieur(b), " " if re.search(r"^[^>]*(?:<[^>]*>)*<input", interieur(b)) or re.match(r"[?!;»]", tb) else "")
        elif p and len(ta) > 30 and re.search(r"[,(«“]$", ta):                    # une virgule ne finit pas un paragraphe
            m = None
            a = recoller(a, interieur(b))
        elif p and genre(a)[0] in ("ul", "ol", "div") and len(ta) > 40 and re.match(r"[a-zà-ÿ][a-zà-ÿ’']+ ", tb) and not re.search(r"[.!?…»”:;)\]]$", ta):
            m = None
            a = recoller(a, interieur(b))
        else:
            sortie.append(b)
            continue
        if a:
            sortie[-1] = a
        if m and m.group(4):
            sortie.append(f'<ol class="lec-liste">{m.group(4)}</ol>')
    return sortie


def puces(f, B, n):
    """un tiret au milieu d'une phrase, pris pour une puce : la phrase se referme"""
    sortie = []
    for b in B:
        a = sortie[-1] if sortie else ""
        m = re.match(r'<ul class="lec-liste"><li>(.*?)</li></ul>$', b, re.S)
        if m and "<li" not in m.group(1) and genre(a) == ("p", []) and re.match(r"(?:« ?)?[a-zà-ÿ]", plat(m.group(1))) and re.search(r"[a-zà-ÿ]$", plat(a)):
            tiret = "—" if (a + b).count("—") > (a + b).count("–") else "–"
            sortie[-1] = recoller(a, f"{tiret} {m.group(1).lstrip()}")
            continue
        sortie.append(b)
    return sortie


# ---------- appels de note ----------
APPEL = re.compile(r"(?<=[a-zà-ÿ»”)\u00a0][.!?…»”])[ \u00a0]?(\d{1,2})(?=[\s\u00a0]+[A-ZÀ-Ý«“[(]|[\s\u00a0]*$)|(?<=[a-zà-ÿ]{4})(\d{1,2})(?=[ ,])")
EXPOSANTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def appels(f, B, n):
    """« … du Père.7 » : le numéro d'une note, collé à la phrase, se met en exposant"""
    # collé à un guillemet fermant (« … pour ses amis »12. »), un nombre est toujours un appel de note
    B = [re.sub(r">([^<]*»\d[^<]*)", lambda m: ">" + re.sub(r"(?<=»)(\d{1,3})(?=[\s\u00a0.,;:()]|$)", r"<sup>\1</sup>", m.group(1)), b) if "»" in b else b for b in B]
    if not re.match(r"(?:trinite/(?:04|13)-|historacles/)", f):
        return B
    notes = {int(x) for b in B if "lec-notes" in b[:60] or genre(b)[0] == "p" for x in re.findall(r"(?:^<p[^>]*>|<br>)<sup>(\d+)</sup>", b)}

    def texte(m):
        def un(x):
            v = x.group(1) or x.group(2)
            avant = m.group(1)[:x.start()]
            if int(v) not in notes or re.search(r"(?:^|[^a-zà-ÿ])(?:pp?|vv?|vol|chap|ch|n|no|t|cf|J|av|ap|apr)\.$", avant):
                return x.group(0)
            return f"<sup>{v}</sup>"
        return ">" + re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda x: f"<sup>{x.group(0).translate(EXPOSANTS)}</sup>" if notes else x.group(0), APPEL.sub(un, m.group(1)))
    return [b if "lec-credits" in b[:40] or genre(b)[0] not in ("p", "ul", "ol", "blockquote") else re.sub(r">([^<]+)", texte, b) for b in B]


# ---------- phrases coupées ----------
LIAISON = re.compile(r"(?:^|[\s’'])(?:de|du|des|d|le|la|les|l|au|aux|à|et|ou|en|dans|avec|par|pour|vers|que|qui|sur|sans|ce|cette|ces|un|une|son|sa|ses|leur|leurs|notre|votre|nos|vos|se|ne|est|sont|a|ont|comme|entre|chez|sous|mais|plus|tout|toute|très|si),?$")


def phrases(f, B, n):
    """un paragraphe (ou un point de liste) qui s'arrête en pleine phrase, le suivant qui la continue"""
    sortie = []
    for b in B:
        a = sortie[-1] if sortie else ""
        ta, tb = plat(a) if a else "", plat(b)
        # « Veux-tu être guéri ? » ¦ demanda-t-il. ; et la référence d'un point, passée à la ligne : (Genèse 3:1-6)
        continue_ = re.match(r"[a-zà-ÿ][a-zà-ÿ’']", tb) and re.search(r"[»”]$", ta) and len(tb) > 40
        if a and genre(a)[0] in ("ul", "ol") and est(b, "p") and not genre(b)[1] and "lec-coches" not in genre(a)[1] and "<input" not in b and "<textarea" not in a:
            if continue_ or re.match(r"\([1-3]? ?[A-ZÉ][a-zéèï]+\.? \d[\d:., ;–-]*\)", tb):
                m = re.search(r"</li></[uo]l>$", a)
                sortie[-1] = a[:m.start()] + " " + interieur(b) + a[m.start():]
                continue
        if a and est(a, "ul", "lec-liste") and est(b, "ul", "lec-liste") and genre(a)[1] == genre(b)[1] == ["lec-liste"] and f.startswith("vivre-avec-jesus/"):
            sortie[-1] = re.sub(r"</ul>$", "", a) + interieur(b) + "</ul>"
            continue
        if a and est(a, "p") and est(b, "p") and not genre(a)[1] and not genre(b)[1] and "<input" not in a + b:
            if continue_ or len(ta) > 45 and tb and not re.search(r"[.!?…»”:;)\]}]$", ta) and not PETIT.match(tb.split(" ")[0]):
                if continue_ or re.match(r"[a-zà-ÿ]", tb) or (LIAISON.search(ta) and re.match(r"[A-ZÉÀÈÊÎÔ«“(]", tb)):
                    sortie[-1] = re.sub(r"</p>$", "", a) + " " + re.sub(r"^<p>", "", b)
                    continue
        sortie.append(b)
    return sortie


# ---------- alinéas ----------
ALINEAS = {}


def alineas(f, B, n):
    """un paragraphe que le PDF ne marque que par un retrait (relevé dans alineas.json par alineas.py)"""
    if not ALINEAS:
        g = Path(__file__).resolve().parent / "alineas.json"
        ALINEAS.update(json.loads(g.read_text(encoding="utf-8")) if g.exists() else {"": []})
    serre = lambda t: re.sub(r"[\s\u00a0\u202f\u00ad-]+", "", t).replace("'", "’")
    for fin, debut in ALINEAS.get(f, []):
        motif = serre(fin)[-22:] + serre(debut)[:22]
        for k, b in enumerate(B):
            if not est(b, "p") or genre(b)[1]:
                continue
            t = nu(interieur(b))
            # rang de chaque lettre gardée dans le texte complet
            rangs = [i for i, c in enumerate(t) if serre(c)]
            i = "".join(serre(t[x]) for x in rangs).find(motif)
            if i < 0:
                continue
            coupe = rangs[i + len(serre(fin)[-22:])]
            a, z = couper(interieur(b), coupe)
            if nu(a).strip() and nu(z).strip():
                B[k:k + 1] = [f"<p>{a}</p>", f"<p>{z}</p>"]
            break
    return B


# ---------- typographie ----------
def guillemets(b):
    """les guillemets droits d'un bloc, s'ils s'ouvrent et se ferment bien l'un après l'autre, deviennent « … » (ou “ … ” à l'intérieur d'une citation)"""
    if '"' not in nu(b) or "<table" in b:
        return b
    morceaux = re.split(r"(<[^>]+>)", b)
    texte = [html.unescape(x) if not x.startswith("<") else "" for x in morceaux]
    tout = "".join(texte)
    rangs = [m.start() for m in re.finditer('"', tout)]
    sens = []
    for k in rangs:
        a, z = tout[k - 1:k], tout[k + 1:k + 2]
        ouvre = (not a or re.match(r"[\s\u00a0\u202f(\[«“—–’'/]", a)) and z and not z.isspace()
        ferme = a and not a.isspace() and (not z or re.match(r"[\s\u00a0\u202f.,;:!?)\]»”—–/]", z))
        sens.append("o" if ouvre and not ferme else "f" if ferme and not ouvre else "?")
    if "".join(sens) != "of" * (len(sens) // 2) or not sens:
        return b
    neuf = {}
    for k, x in zip(rangs, sens):
        dedans = tout[:k].count("«") > tout[:k].count("»")
        neuf[k] = ("“" if dedans else "«\u00a0") if x == "o" else ("”" if neuf.get("dernier") == "“" else "\u00a0»")
        if x == "o":
            neuf["dernier"] = neuf[k][0]
    pos, out = 0, []
    for brut, t in zip(morceaux, texte):
        if brut.startswith("<"):
            out.append(brut)
            continue
        out.append(html.escape("".join(neuf.get(pos + i, c) if c == '"' else c for i, c in enumerate(t)), quote=False) if '"' in t else brut)
        pos += len(t)
    return "".join(out)


def typo(h):
    """espaces insécables, guillemets, apostrophes, tirets et points de suspension, dans le texte seulement (un dessin reste tel quel)"""
    dessins = []
    h = re.sub(r"<svg\b.*?</svg>", lambda m: f"<svg>{dessins.append(m.group(0)) or len(dessins) - 1}</svg>", h, flags=re.S)
    return re.sub(r"<svg>(\d+)</svg>", lambda m: dessins[int(m.group(1))], typographie(h))


def romain(n):
    r = ""
    for v, l in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        r, n = r + l * (n // v), n % v
    return r


def typographie(h):
    h = "\n".join(guillemets(b) for b in blocs(h))
    h = re.sub(r"(?<=[\d>])\u00ad(?=\d)", "-", h)                                  # un tiret que certains PDF cachent
    h = h.replace("\u037e", ";").replace("\uf0e3", "©\u00a0")                         # point d'interrogation grec, © de la police Symbol
    h = re.sub(r"(</(?:a|strong|em|b|i|sup)>) (?=[;?!](?:\s|<|$))", "\\1\u202f", h)        # un lien, un mot en gras suivis de « ; » : ils restent ensemble
    h = re.sub(r"(</(?:a|strong|em|b|i|sup)>) (?=:(?:\s|<|$))", "\\1\u00a0", h)

    def f(t):
        t = html.unescape(t)
        t = re.sub(r"(?<=[\wà-ÿ])'(?=[\wà-ÿ«“])|(?<=\b[LDJMNSTCldjmnstc])'$|(?<=\b[Qq]u)'$", "’", t)      # (« d' » juste avant un lien)
        t = re.sub(r"(?<!\.)\.\.\.(?!\.)|(?<![.\w])(?<!\. )\. \. \.(?! ?\.)", "…", t)
        t = re.sub(r"\b(Saint|Jésus|Jean|Esprit)- (?=(?:Esprit|Christ|Baptiste|Saint|Denis)\b)", r"\1-", t)
        t = re.sub(r"\b([a-zà-ÿ]{2,}(?:ez|ons))- (?=(?:leur|lui|vous|nous|moi|le|la|les|en|y)\b)", r"\1-", t, flags=re.I)
        t = re.sub(r"(?<=\d) \.(?=\d)", ".", t)                                    # « Néhémie 9 .6 »
        t = re.sub(r"\b([Nn])°(?=\d)", "\\1°\u00a0", t)
        t = re.sub(r"(?<=[\wà-ÿ!?.,;…»”)])—(?=[\wà-ÿ«“(])", "\u00a0— ", t)
        t = re.sub(r"(?<=[\wà-ÿ!?.,;…»”)])—(?=\s)", "\u00a0—", t)
        t = re.sub(r"(?<=[\wà-ÿ»”)\]’'%°*!?.…])[ \u00a0\u202f]*([?!;])(?=[\s»”)\]\u00a0]|$)", "\u202f\\1", t) if re.search(r"[?!;]", t) else t
        t = re.sub(r"\u202f(?=[?!;])(?<=[?!]\u202f)", "", t)                      # « ?! » reste d'un seul tenant
        t = re.sub(r"(?<=[\wà-ÿ»”)\]])[ \u202f]*:(?=[\s\u00a0]|$)", "\u00a0:", t)
        t = re.sub(r"«[ \u00a0\u202f]*", "«\u00a0", t)
        t = re.sub(r"(?<=\bp\.) (?=\d)|(?<=\bpp\.) (?=\d)|(?<=\bvol\.) (?=\d)|(?<=\bchap\.) (?=\d)", "\u00a0", t)
        t = re.sub(r"\b([Vv]ersets?|[Cc]hapitres?|[Pp]ages?|[Ll]eçons?|[Vv]olumes?|[Tt]omes?|[Éé]tudes?) (?=\d)", "\\1\u00a0", t)      # « verset 6 »
        t = re.sub(r"[ \u00a0\u202f]*»", "\u00a0»", t)
        t = re.sub(r"(?<![\d:,.–-])(\d{1,3})((?:[ \u202f]\d{3})+)(?![\d:])", lambda m: m.group(1) + m.group(2).replace(" ", "\u202f"), t)       # 2 300 ne se coupe pas
        return html.escape(t, quote=False)
    h = re.sub(r">([^<]+)", lambda m: ">" + f(m.group(1)), h)
    h = re.sub(r'(?<!lec-un">)\bJ\.-C\.(?=[^<>]*(?:<|$))', '<span class="lec-un">J.-C.</span>', h)           # ne se coupe pas en fin de ligne
    h = re.sub(r"\b(\d\d?)(er|e|i?[èe]me) (siècles?)\b(?=[^<>]*(?:<|$))", lambda m: f"{romain(int(m.group(1)))}{m.group(2)[:2] if m.group(2) == 'er' else 'e'} {m.group(3)}", h)      # 20ème siècle
    h = re.sub(r"(?<![\w-])([IVX]{1,6})(er|e)(?![\wà-ÿ])(?=[^<>]*(?:<|$))", r"\1<sup>\2</sup>", h)      # XVIe siècle, Ptolémée Ier
    h = re.sub(r"(?<![\w:.,/§-])(\d{1,3})(er|[èe]?re|i?[èe]me|e)(?![\wà-ÿ’'])(?=[^<>]*(?:<|$))",               # 1er mars, 2e partie, 6ème verset
               lambda m: f"{m.group(1)}<sup>{ {'er': 'er'}.get(m.group(2), 're' if m.group(2).endswith('re') else 'e') }</sup>", h)
    h = re.sub(r"(?<=[\dIVXL])<sup>(er|re|e)</sup>", r'<sup class="lec-ord">\1</sup>', h)                    # la couleur du texte, pas celle d'un appel de note
    # un mot à compléter ne se sépare ni de son article élidé ni de la ponctuation qui le suit
    h = re.sub(r'<span class="lec-un">([^<]*<input [^>]*>[^<]*)</span>', r"\1", h)
    h = re.sub(r"""((?:\b(?:[ldnsjmtcLDNSJMTC]|[Qq]u|[Jj]usqu|[Ll]orsqu|[Pp]uisqu)’)|[«(]\u00a0?)?(<input class="lec-blanc" [^>]*>)((?:\u00a0»)?[.,)…]|\u00a0»|\u202f[;?!]|\u00a0:)?""",
               lambda m: f'<span class="lec-un">{m.group(0)}</span>' if m.group(1) or m.group(3) else m.group(0), h)

    def suite(m):                                       # « Jean 16:7 » lié, « ,8 » resté dehors : le lien prend tous les versets
        v = re.sub(r"[\s\u00a0]", "", m.group(4))
        return f"{m.group(1)}{v.replace(',', '%2C')}{m.group(2)}{m.group(3)}{m.group(4)}</a>"
    return re.sub(r'(<a class="ref" href="[^"]*?%3A[^"&]*)(&amp;[^>]*>)([^<]*)</a>((?:-\d{1,3}(?:, ?\d{1,3}(?:-\d{1,3})?)*)|(?:, ?\d{1,3}(?:-\d{1,3})?)+)(?![\d:.%])(?! ?[a-zà-ÿ])', suite, h)


# ---------- une seule allure pour les références, les notes, les réponses ----------
LIEN = re.compile(r'(<a class="ref" href="[^"]*?search=([^"&]*)[^"]*"[^>]*>)([^<]*)</a>(?=(.{0,4}))', re.S)


def pastilles(h):
    """« Jean 5.39 », « 1 Jean 1 : 9 », « Héb. 4.16 » : les références liées s'écrivent toutes « Jean 5:39 » (versets.ecrire)"""
    from urllib.parse import unquote
    from versets import ecrire

    def f(m):
        t, passage = html.unescape(m.group(3)), unquote(m.group(2))
        en = re.match(r"((?:[123] )?[A-Za-z][A-Za-z ]*?) \d", passage)
        livre = en and re.match(r"(?:[123](?:er|re|e)?[\s\u00a0\u202f]?)?[^\W\d]", t.strip())
        neuf = ecrire(t, en.group(1) if livre else None)
        # « Jean 18, 15-18 » : chapitre, versets (mais « Daniel 7, 8 et 9 » : trois chapitres)
        if ":" in passage and ":" not in neuf and not re.match(r"[\s\u00a0]et", html.unescape(m.group(4))) and not re.match(r"Jude ", neuf):
            neuf = re.sub(r"(\d), (?=\d)", r"\1:", neuf, count=1).replace(".", ", ")
        return f"{m.group(1)}{html.escape(neuf, quote=False)}</a>"
    h = LIEN.sub(f, h)
    # deux références qui se suivent sans rien entre elles
    return re.sub(r'(<a class="ref"[^>]*>[^<]*</a>)[\s\u00a0\u202f]+(?=<a class="ref")', "\\1\u202f; ", h)


REMARQUE = re.compile(r"^((?:<(?:em|strong)>|\s)*)(?:Notes?|NOTES?|Remarques?|REMARQUES?)[\s\u00a0\u202f]*((?:</(?:em|strong)>|\s)*)[\u00a0\u202f ]*:[\s\u00a0]*((?:</(?:em|strong)>|\s)*)(?=\S)", re.S)


def sans_italique(h):
    """une remarque entière en italique (ou en gras) se lit mieux en romain ; un titre de livre garde le sien"""
    for balise in ("em", "strong"):
        dedans = sum(len(plat(x)) for x in re.findall(rf"<{balise}>(.*?)</{balise}>", h, re.S))
        if dedans > 0.55 * max(1, len(plat(h))):
            h = re.sub(rf"</?{balise}>", "", h)
    return h


def remarques(f, B, n):
    """« Note : … », « Remarque : … » : l'intitulé est le même partout, « À noter », et le texte n'est plus en italique"""
    sortie = []
    for b in B:
        m = REMARQUE.match(interieur(b)) if est(b, "p") and not genre(b)[1] else None
        if not m or "<input" in b:
            sortie.append(b)
            continue
        reste = interieur(b)[m.end():]
        # les balises ouvertes avec l'intitulé se ferment plus loin : elles s'en vont ensemble
        for balise in ("em", "strong"):
            ouvertes = m.group(1).count(f"<{balise}>") - (m.group(2) + m.group(3)).count(f"</{balise}>")
            if ouvertes > 0:
                reste = re.sub(rf"</{balise}>", "", reste, count=ouvertes)
        reste = sans_italique(reste).strip()
        sortie.append(f'<p class="lec-remarque"><strong>À noter</strong> {reste[:1].upper() + reste[1:]}</p>')
    return sortie


def textes_bibliques(f, B, n):
    """« … ? Texte biblique – Jean 4:7 » : la pastille de la référence se suffit"""
    if not f.startswith("rencontre-avec-jesus/"):
        return B
    B = [re.sub(r'[\s\u00a0]*Textes?[\s\u00a0]+bibliques?[\s\u00a0]*(</strong>)?[\s\u00a0]*[–—:-]?[\s\u00a0]*(?=<a class="ref")', lambda m: (m.group(1) or "") + " ", b) if "biblique" in b else b for b in B]
    return [b.replace("<strong></strong> ", "") for b in B]


ATTENDUE = re.compile(r"[\s.]*(?:Réponses?|REPONSE|RÉPONSE)[ ]?:?$")


def renvoi_seul(c):
    """« A. Luc 17:11 Réponse : » : rien qu'une référence, sur sa ligne, avant la réponse → la référence (ou « » si la ligne est vide)"""
    t = plat(c)
    if not ATTENDUE.search(t) and not re.fullmatch(r'(?:\s*<a class="ref"[^>]*>[^<]*</a>[\s\u00a0\u202f;,.]*)+', c):
        return None
    reste = re.sub(r'<a class="ref".*?</a>', "", c, flags=re.S)
    if re.sub(r"[\W\d_]|Réponses?|RÉPONSE", "", plat(reste)):
        return None
    return re.sub(r"[\s\u00a0.]*Réponses?[\s\u00a0]*:?[\s\u00a0]*$", "", re.sub(r"</?(?:strong|em)>", "", c)).strip()


def attendues(f, B, n):
    """guide de l'animateur : la réponse attendue (« Réponse : » et ce qui suit) va dans le cadre de sa question"""
    if not re.match(r"rencontre-avec-jesus/.*-animateur$", f):
        return B
    sortie, k = [], 0
    sans_numero = lambda b: est(b, "div", "lec-q") and "lec-q-puce" in b[:160] and "<textarea" not in b
    dedans = lambda b: re.search(r'<div class="lec-q-corps">(.*)</div></div>$', b, re.S).group(1)
    while k < len(B):
        b, k = B[k], k + 1
        if est(b, "div", "lec-q") and not {"lec-q-libre", "lec-q-volets"} & set(genre(b)[1]) and "lec-reponse" not in b and not sans_numero(b):
            corps, renvois = [], []
            while k < len(B):
                x, (t, c) = B[k], genre(B[k])
                if sans_numero(x):                       # la suite de la question, ou un point de la réponse, pris pour une question
                    x = dedans(x)
                    if not corps and not renvois:
                        b = re.sub(r"</p>(?=</div></div>$)", lambda m: " " + re.sub(r"^<p>|</p>$", "", x) + "</p>", b)
                    else:
                        corps.append('<ul class="lec-liste"><li>' + re.sub(r"^<p>|</p>$", "", x) + "</li></ul>")
                elif t in ("p", "ul", "ol") and not set(c) & {"lec-credits", "lec-source"} and not re.match(r"Résumé|RENCONTRE \d", plat(x)):
                    if t == "p":
                        r = renvoi_seul(interieur(x))
                        if r is None:
                            corps.append(x)
                        elif r:
                            renvois.append(r)
                    else:
                        points = re.findall(r"<li\b[^>]*>.*?</li>", x, re.S) if x.count("<li") == x.count("</li>") and "<ul" not in x[4:] and "<ol" not in x[4:] else []
                        gardes = []
                        for y in points:
                            r = renvoi_seul(interieur(y)) if not corps else None
                            if r is None:
                                gardes.append(y)
                            elif r:
                                renvois.append(r)
                        if points and len(gardes) < len(points):
                            if gardes:
                                corps.append(('<ul class="lec-liste">' if t == "ol" and len(gardes) == 1 else re.match(r"<[^>]+>", x).group(0)) + "".join(re.sub(r'<li value="\d+">', "<li>", y) for y in gardes) + ("</ul>" if len(gardes) == 1 or t == "ul" else "</ol>"))
                        else:
                            corps.append(x)
                else:
                    break
                k += 1
            question = re.search(r'<div class="lec-q-corps"><p>(.*?)</p>', b, re.S)
            for r in renvois:
                if question and plat(r) not in plat(question.group(1)):
                    b = re.sub(r"</p>(?=</div></div>$)", lambda m: " " + r + "</p>", b)
            if corps:
                b = re.sub(r"</div></div>$", '<div class="lec-reponse"><p class="lec-etiquette">Réponse</p>' + "".join(corps) + "</div></div></div>", b)
        sortie.append(b)
    return sortie


# ---------- retouches à la main ----------
# document → [(texte HTML à remplacer, texte juste)] ; appliquées avant tout le reste, les liens de versets écrits [Jean 3:16]
#   {"avant": …, "apres": …}                 un texte pour un autre
#   {"points": "a", "de": …, "a": …}         les blocs de … à … forment une seule liste (a, i ou 1), coupée à ses marques
#   {"cadre": …, "n": 3, "case": 1}          ce bloc est une question (son numéro ; avec une case à remplir, ou non)
#   {"dans": …, "suite": 2, "sans": 1}       les blocs suivants vont dans le cadre de la question (dont la case devient inutile)
#   {"joindre": …}                           ce bloc et le suivant font un seul paragraphe
#   {"fondre": …}                            ce bloc finit le dernier point de la liste qui précède
#   {"titre": …, "niveau": 4}                ce bloc est un intertitre (de niveau 3, sauf mention)
#   {"extrait": …}                           ce bloc est une citation, en retrait
#   {"detacher": …, "en": …}                 ces mots, dans un paragraphe, sont un intertitre (écrit comme dans « en »)
#   {"remplacer": …, "a": …, "par": …}       les blocs de … à … sont remis en page à la main
#   {"recoller": …, "marque": "F."}          ce bloc continue la phrase du précédent (avec la marque que la liste avait mangée)
#   {"bloc": [7, 19], "par": …}              les blocs 7 à 19 de la page en ligne (comptés de 0) sont remis en page à la main
#   {"retirer": …}                           ce bloc (numéro de page, titre courant) n'est pas du texte
#   Une page retouchée le dit en tête (<!-- repris 5 --> : ses cinq premières retouches sont faites) ; une nouvelle retouche
#   s'ajoute à la fin de la liste du document, écrite d'après la page telle qu'elle est en ligne.
REPRIS = re.compile(r"^<!-- repris (\d+) -->\n?")


def retoucher(f, h, depuis=0):
    from versets import lier
    g = Path(__file__).resolve().parent / "retouches.json"
    if not RETOUCHES and g.exists():
        RETOUCHES.update(json.loads(g.read_text(encoding="utf-8")))
    ops = RETOUCHES.get(f, [])[depuis:]
    for avant, apres in ((o["avant"], o["apres"]) for o in ops if "avant" in o):
        # « [Jean 3:16] » vaut pour le lien entier ; les espaces insécables sont acceptées
        motif = "".join(re.escape(x) if not x.startswith("[") else r'<a class="ref"[^>]*>' + re.escape(x[1:-1]) + "</a>" for x in re.split(r"(\[[^\]<>]*\d[^\]<>]*\])", avant))
        motif = re.sub(r"\\? ", lambda m: r"[\s\u00a0\u202f]+", motif)
        neuf = re.sub(r"\[([^\]<>]*\d[^\]<>]*)\]", lambda m: lier(m.group(1)), apres)
        h2, k = re.subn(motif, lambda m: neuf, h, count=1)
        if not k and neuf[:60] not in h:
            print("  retouche sans effet :", f, "|", avant[:80])
        h = h2
    ops = [o for o in ops if "avant" not in o]
    if not ops:
        return h
    B, n = blocs(h), Libres(h)
    simple = lambda t: re.sub(r"[\s\u00a0\u202f]+", " ", t).replace("’", "'")

    def place(t, depuis=0):
        k = next((k for k in range(depuis, len(B)) if simple(plat(B[k])).startswith(simple(t))), None)
        return k if k is not None else next((k for k in range(depuis, len(B)) if simple(t) in simple(plat(B[k]))), None)
    # d'abord les rangs de la page telle qu'elle est en ligne, du dernier au premier : ils ne bougent pas en route
    for o in sorted((o for o in ops if "bloc" in o), key=lambda o: -o["bloc"][0]):
        i, j = o["bloc"]
        B[i:j + 1] = blocs(re.sub(r"\[([^\]<>]*\d[^\]<>]*)\]", lambda m: lier(m.group(1)), o["par"]))
    for o in ops:
        if "bloc" in o:
            continue
        quoi = next(x for x in ("points", "cadre", "dans", "joindre", "fondre", "titre", "retirer", "detacher", "remplacer", "recoller", "extrait") if x in o)
        i = place(o["de"] if quoi == "points" else o[quoi])
        if i is None:
            print("  retouche sans effet :", f, "|", quoi, "|", str(o)[:90])
            continue
        if quoi == "remplacer":
            j = place(o["a"], i) if "a" in o else i
            par = re.sub(r'data-c="COCHE"', lambda m: f'data-c="{n.coche()}"', o["par"])
            B[i:j + 1] = blocs(re.sub(r"\[([^\]<>]*\d[^\]<>]*)\]", lambda m: lier(m.group(1)), par))
        elif quoi == "retirer":
            del B[i]
        elif quoi == "recoller":
            suite_ = o.get("marque", "") + " " + (interieur(B[i]) if genre(B[i])[0] == "p" else re.search(r"<li[^>]*>(.*?)</li>", B[i], re.S).group(1))
            B[i - 1] = recoller(B[i - 1], suite_.strip())
            reste = "" if genre(B[i])[0] == "p" else re.sub(r"<li[^>]*>.*?</li>", "", B[i], count=1, flags=re.S)
            B[i:i + 1] = [reste] if "<li" in reste else []
        elif quoi == "detacher":
            t, dit = nu(B[i]), o["detacher"]
            d = simple(t).index(simple(dit)) if simple(dit) in simple(t) else 0
            avant_, reste = couper(interieur(B[i]), d) if d else ("", interieur(B[i]))
            reste = couper(reste, len(dit))[1]
            ouvre = re.match(r"<[^>]+>", B[i]).group(0)
            B[i:i + 1] = ([ouvre + avant_ + "</p>"] if avant_ else []) + [n.titre(o.get("en", html.escape(dit, quote=False)), o.get("niveau", 3))] + ([ouvre + reste + "</p>"] if reste else [])
        elif quoi == "titre":
            B[i] = n.titre(re.sub(r"</?(?:strong|em)>", "", interieur(B[i])).strip(), o.get("niveau", 3))
        elif quoi == "extrait":
            B[i] = f'<blockquote class="lec-extrait"><p>{interieur(B[i])}</p></blockquote>'
        elif quoi == "joindre":
            B[i] = re.sub(r"</p>$", "", B[i]).rstrip() + " " + interieur(B[i + 1]) + "</p>"
            del B[i + 1]
        elif quoi == "fondre":
            m = re.search(r"</li></[uo]l>$", B[i - 1])
            B[i - 1] = B[i - 1][:m.start()] + " " + interieur(B[i]) + B[i - 1][m.start():]
            del B[i]
        elif quoi == "cadre":
            t = interieur(B[i]) if genre(B[i])[0] == "p" else re.search(r"<li[^>]*>(.*)</li>", B[i], re.S).group(1)
            m = re.match(r"[\s\u00a0]*\d+\.[\s\u00a0]*", nu(t))
            t = couper(t, m.end())[1] if m else t
            num = f'<span class="lec-q-num" aria-hidden="true">{o["n"]}</span>' if o.get("n") else '<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>'
            B[i] = f'<div class="lec-q">{num}<div class="lec-q-corps"><p>{t}</p>{zone(n.case()) if o.get("case") else ""}</div></div>'
        elif quoi == "dans":
            k = o.get("suite", 1)
            dedans = "".join(B[i + 1:i + 1 + k])
            corps = re.sub(r"</div></div>$", "", B[i])
            if o.get("sans"):
                corps = re.sub(r"<label class=\"lec-cache\".*?</textarea>", "", corps, flags=re.S)
            m = re.search(r"<label class=\"lec-cache\"", corps)
            B[i] = (corps[:m.start()] + dedans + corps[m.start():] if m else corps + dedans) + "</div></div>"
            del B[i + 1:i + 1 + k]
        elif quoi == "points":
            j = place(o["a"], i)
            style, cadre = o["points"], None
            tete, points, bruts = "", [], []            # bruts : [point de liste ?, HTML] ; un paragraphe continue ce qui précède
            for x in B[i:j + 1]:
                if genre(x)[0] in ("ol", "ul"):
                    bruts += [[True, y] for y in re.findall(r"<li[^>]*>(.*?)</li>", x, re.S)]
                    continue
                if est(x, "div", "lec-q"):
                    if x is B[i] and "?" in plat(x):
                        cadre = x
                    point = x is not B[i] and numero_de(x)
                    x = re.search(r'<div class="lec-q-corps">(<p>.*?</p>)', x, re.S).group(1)
                    if point:                           # « 2) choisissez… » pris pour la question 2
                        bruts.append([True, interieur(x)])
                        continue
                if bruts:
                    bruts[-1][1] += " " + interieur(x)
                else:
                    bruts.append([False, interieur(x)])
            for point, x in bruts:
                _, l = marques(nu(x), style, o.get("rang", 0) + len(points) + point)
                premier, *suite_ = eclater(x, l)
                if point:
                    points.append(premier)
                else:
                    tete = premier
                points += suite_
            ol = liste("1" if o.get("chiffres") else style, [x for x in points if x.strip()])
            if cadre:
                m = re.search(r'(<div class="lec-q-corps"><p>).*?</p>', cadre, re.S)
                B[i:j + 1] = [cadre[:m.end(1)] + tete + "</p>" + ol + cadre[m.end():]]
            else:
                B[i:j + 1] = ([f"<p>{tete}</p>"] if tete else []) + [ol]
    return "\n".join(B)


RETOUCHES = {}


# ---------- rang des questions sans case ----------
def cadres_de(h):
    """tous les cadres de question, dans l'ordre : [début, fin de la balise ouvrante, fin, rang gardé ou None]"""
    pile, out = [], []
    for m in re.finditer(r"<(/?)div\b([^>]*)>", h):
        if m.group(1):
            if pile:
                c = pile.pop()
                if c is not None:
                    out[c][2] = m.end()
            continue
        c = re.search(r'class="([^"]*)"', m.group(2))
        if c and "lec-q" in c.group(1).split():
            rang = re.search(r'data-rang="(\d+)"', m.group(2))
            pile.append(len(out))
            out.append([m.start(), m.end(), len(h), int(rang.group(1)) if rang else None])
        else:
            pile.append(None)
    return out


def rangs(avant, apres):
    """Une question sans case en reçoit une à l'affichage, numérotée par le rang du cadre dans la page (app.js,
    ajouterZonesReponse). Quand une reprise change ces rangs, la question garde l'ancien dans data-rang : sinon une
    réponse déjà écrite passerait sous la question voisine."""
    # la question seule : ni la réponse attendue, ni « Texte biblique – », ni ses références
    seule = lambda h: re.sub(r'<div class="lec-reponse">.*|<a class="ref".*?</a>', " ", h, flags=re.S)
    cle = lambda h: re.sub(r"[^a-z0-9à-ÿ]", "", re.sub(r"\d+$|Textes? bibliques?(?= ?[–:-]? ?[;,. ]*$)", "", plat(seule(h))).lower())[:70]
    libre = lambda h: "?" in plat(h) and not re.search(r"<textarea|<input", h) and "lec-q-volets" not in genre(h)[1]
    A = [(i + 1 if r is None else r, avant[d:f]) for i, (d, _, f, r) in enumerate(cadres_de(avant))]
    N = cadres_de(apres)
    Z = [(i, apres[d:f]) for i, (d, _, f, _r) in enumerate(N) if libre(apres[d:f])]
    if not Z:
        return re.sub(r' data-rang="\d+"', "", apres)
    anciens = [(r, cle(h)) for r, h in A if libre(h)]
    trouve, pris = {}, set()
    for i, h in Z:                                      # d'abord la même question, mot pour mot
        for r, c in anciens:
            if r not in pris and c == cle(h):
                trouve[i] = r
                pris.add(r)
                break
    for i, h in Z:                                      # puis la plus proche
        if i not in trouve:
            c = cle(h)
            # à ressemblance proche, celle qui a gardé sa place : « Messieurs, comment… » et « Mesdames, comment… » se suivent
            notes = [(difflib.SequenceMatcher(None, c, c2).ratio() + 0.2 * (r == i + 1), r) for r, c2 in anciens if r not in pris]
            if notes and max(notes)[0] > 0.75:
                trouve[i] = max(notes)[1]
                pris.add(trouve[i])
    # une question réécrite : restée seule entre les deux mêmes voisines, elle garde le numéro de l'ancienne
    restes = lambda bas, haut: [r for r, _ in anciens if r not in pris and bas < r < haut]
    k = 0
    while k < len(Z):
        if Z[k][0] in trouve:
            k += 1
            continue
        fin = k
        while fin < len(Z) and Z[fin][0] not in trouve:
            fin += 1
        bas = trouve[Z[k - 1][0]] if k else 0
        haut = trouve[Z[fin][0]] if fin < len(Z) else float("inf")
        libres_ = restes(bas, haut)
        if len(libres_) == fin - k:
            for (i, _), r in zip(Z[k:fin], libres_):
                trouve[i] = r
                pris.add(r)
        k = fin
    avant_de = {}
    for r, _c in anciens:                               # un cadre fondu dans un autre : l'ancienne case se montre sous celui qui le précède
        if r not in pris and [x for x in trouve.values() if x < r]:
            i = max((x, i) for i, x in trouve.items() if x < r)[1]
            avant_de.setdefault(i, []).append(f"l{r}")
    if not avant_de and all(trouve.get(i) == i + 1 for i, _ in Z):
        return re.sub(r' data-rang="\d+"', "", apres)
    neuf = max([r for r, _ in A] + [len(N)])
    for i, _ in Z:
        if i not in trouve:
            neuf += 1
            trouve[i] = neuf
    for i, (d, f, _, _r) in reversed(list(enumerate(N))):
        balise = re.sub(r' data-rang="\d+"', "", apres[d:f])
        if i in trouve:
            balise = balise[:-1] + f' data-rang="{trouve[i]}">'
        if i in avant_de:
            deja = re.search(r' data-avant="([^"]*)"', balise)
            balise = re.sub(r' data-avant="[^"]*"', "", balise)[:-1] + f' data-avant="{" ".join((deja.group(1).split() if deja else []) + avant_de[i])}">'
        balise = re.sub(r'( data-avant="[^"]*")( data-rang="\d+")', r"\2\1", balise)
        apres = apres[:d] + balise + apres[f:]
    return apres


# ---------- l'ensemble ----------
def disciple(f, B, n):
    """« Devenir un disciple incroyable » : la mise en page de la série (disciple.py)"""
    from disciple import disciple as regles
    return regles(f, B, n)


def questions(f, B, n):
    h, _, dits = cadres(f, "\n".join(B))
    n.q = max(n.q, max((int(x) for x in re.findall(r'data-q="(\d+)"', h)), default=0))
    return blocs(h)


ETAPES = [fast, en_tete, titres_courants, coupures, puces, intertitres, questions, bible_repond, decision, quiz, lignes, references, blancs, numeros, versets, phrases, appels, alineas,
          enumerations, plans, phrases, titres, tableaux, trous, remarques, textes_bibliques, attendues, disciple]


# --- un énoncé trop long pour être tout en gras : ce qui le prépare et ce qui le suit passent en maigre (.lec-prepare, .lec-suite)
ENONCE_LONG = 190                                        # signes
_ABREV = re.compile(r"(?:^|[\s(«])(?:[A-Z]|[Cc]f|[Vv]oir|pp?|vs?|ch|chap|vol|éd|apr|av|ap|M|MM|Mme|Dr|St|J\.-C|etc|n°|no|Gn|Ex|Mt|Mc|Lc|Jn|Ac|Rm)\.$")
_CONSIGNE = re.compile(r"(?:Notez|Écrivez|Faites|Lisez|Relisez|Discutez|Décrivez|Expliquez|Comparez|Dites|Citez|Donnez|Énumérez|Méditez|Réfléchissez|Partagez)\b")


def decouper_phrases(t):
    """les phrases d'un texte [(début, fin)], sans couper dans les guillemets ni les parenthèses"""
    sortie, debut, prof, i = [], 0, 0, 0
    while i < len(t):
        c = t[i]
        if c in "«“(":
            prof += 1
        elif c in "»”)":
            prof = max(0, prof - 1)
        if c in ".!?…»)" and prof == 0:
            m = re.match(r"[ \u00a0\u202f]+(?=[A-ZÀ-Ý«“\d(])", t[i + 1:])
            fin = (c in "!?…" or (c == "." and not _ABREV.search(t[max(0, i - 8):i + 1]))
                   or (c in "»)" and re.search(r"[.!?…][\s\u00a0\u202f]*[»)]$", t[max(0, i - 4):i + 1])))
            if m and fin:
                sortie.append((debut, i + 1))
                debut = i = i + 1 + m.end()
                continue
        i += 1
    if debut < len(t):
        sortie.append((debut, len(t)))
    return sortie


def couper_enonce(h):
    """L'énoncé d'une question, trop long pour être tout en gras → [(rôle, html)…] : « prepare » (la mise en route), « question »,
    « suite » (la réponse, dans un guide de l'animateur ; un conseil) ; None s'il reste entier."""
    h = h.strip()
    if re.search(r"<(?:input|br|textarea)", h):
        return None
    tout = re.fullmatch(r"<(strong|em)>(.*)</\1>", h, re.S)
    if tout and "<" + tout[1] not in tout[2]:            # tout en gras (fiches.py) ou tout en italique
        r = couper_enonce(tout[2])
        return r and [(k, f"<strong>{x}</strong>" if k == "question" and tout[1] == "strong" else x) for k, x in r]
    tete = re.fullmatch(r"(<strong>(?:(?!</?strong).)*</strong>)(\s*[^<\s].*)", h, re.S)
    if tete and "<strong" not in tete[2] and len(nu(tete[2])) > 60:
        if re.match(r"\s*[.,:;—–-]", tete[2]):           # « Projets. Commencez par… » : un titre et son texte
            return [("suite", h)]
        return [("question", tete[1]), ("suite", tete[2].strip(" \u00a0\u202f\n"))]
    t, pos = "", []                                       # le texte, et la place de chaque signe dans le code
    for m in re.finditer(r"<[^>]+>|([^<]+)", h):
        if m[1]:
            t += m[1]
            pos.extend(range(m.start(), m.end()))
    if len(t) < ENONCE_LONG:
        return None
    ph = decouper_phrases(t)
    n = len(ph)
    long = lambda a, b: ph[b][1] - ph[a][0]
    q = [t[a:b].rstrip(" \u00a0\u202f").endswith("?") for a, b in ph]
    if True in q:
        z = n - 1 - q[::-1].index(True)
        court = len(t) - ph[z][1] <= 95                   # après la dernière question : une référence, un mot de conclusion
        if all(q[:z + 1]) and court:                      # rien que des questions : la première porte les autres
            if n < 2 or ph[0][1] < 90:
                return None
            g, fin = 0, 1
        elif q[0] and not court:                          # la question d'abord, puis sa réponse
            g, fin = 0, 1
            while fin < n and q[fin] and ph[fin][1] < ENONCE_LONG:
                fin += 1
        else:                                             # une mise en route, puis la ou les questions
            g, fin = z, n if court else z + 1
            while g and q[g - 1] and long(g - 1, z) < ENONCE_LONG:
                g -= 1
            if g and (q[g - 1] or ph[g][0] < 100 or long(g, z) > 330):
                g = 0
    else:                                                 # pas de question : la phrase qui dit quoi faire
        ordres = [i for i, (a, b) in enumerate(ph) if _CONSIGNE.match(t[a:b])]
        if n < 2 or not ordres:
            return None
        g, fin = (0, 1) if ordres[0] == 0 else (ordres[-1], n)
        if (g and ph[g][0] < 60) or long(g, g) > 200:
            return None

    def ou(i):                                            # où couper avant la phrase i : devant la balise qui l'ouvre, s'il y en a une
        if i == n:
            return len(h)
        k = pos[ph[i][0]]
        m = re.search(r"(?:<(?!/)[^>]+>)+$", h[:k])
        return m.start() if m else k
    if fin < n and len(re.sub(r'<a class="ref".*?</a>|<[^>]+>|[\W\d_]', "", h[ou(fin):])) < 12:
        fin = n                                           # rien que des références : elles restent avec la question
    if g == 0 and fin == n:
        return None
    morceaux = [("prepare", 0, ou(g))] * (g > 0) + [("question", ou(g), ou(fin))] + [("suite", ou(fin), len(h))] * (fin < n)
    r = [(k, h[a:b].strip(" \u00a0\u202f\n")) for k, a, b in morceaux]
    return None if any(len(re.findall(r"<(?!/)", x)) != len(re.findall(r"</", x)) for _, x in r) else r


def enonces(f, h):
    """« Une longue mise en route. La question ? » : seule la question reste en gras. Relancer ne change rien."""
    if f in SANS_ENONCES:
        return h

    def f_(m):
        r = couper_enonce(m[2])
        if not r:
            return m[0]
        return m[1] + "\n".join(f"<p>{x}</p>" if k == "question" else f'<p class="lec-{k}">{x}</p>' for k, x in r)
    if f.startswith("fast-"):                             # le « Mémo » est une lettre : ses questions n'attendent pas de réponse
        h = re.sub(r"(<h2[^>]*>(?:<strong>)?Mémo(?:</strong>)?</h2>)(.*?)(?=<h2|\Z)", lambda m: m[1] + re.sub(
            r'<div class="lec-q"[^>]*>.*?<div class="lec-q-corps">\s*(<p.*?</p>)\s*(?:<label.*?</label>)?\s*(?:<textarea.*?</textarea>)?\s*</div>\s*</div>',
            lambda q: re.sub(r"</p>\s*<p[^>]*>", " ", re.sub(r"</?strong>", "", q[1])).replace('<p class="lec-prepare">', "<p>"), m[2], flags=re.S), h, count=1, flags=re.S)
    # des références seules, juste sous la question : elles la rejoignent
    seules = re.compile(r'<p>((?:<a class="ref"(?:(?!</a>).)*</a>[\s\u00a0\u202f;,.]*)+)</p>', re.S)
    B = blocs(h)
    i = 1
    while i < len(B):
        m = seules.fullmatch(B[i].strip())
        q = m and est(B[i - 1], "div", "lec-q") and re.search(r"\?[^<?]{0,3}(?:<a class=\"ref\"(?:(?!</a>).)*</a>[^<]{0,3})+((?:</strong>)?</p>)", B[i - 1], re.S)
        if q:
            k = q.start(1)
            B[i - 1:i + 1] = [B[i - 1][:k].rstrip(" .;") + "\u202f; " + m[1].strip(" .;\u00a0\u202f\n") + B[i - 1][k:]]
        else:
            i += 1
    h = re.sub(r'(<div class="lec-q-corps">\s*)<p>((?:(?!</?p[ >]).)*)</p>', f_, "\n".join(B), flags=re.S)
    # pas de point après la référence qui termine une question
    return re.sub(r'(\?[^<?]{0,3}(?:<a class="ref"(?:(?!</a>).)*</a>[\s\u00a0\u202f;,]*)+)\.((?:</strong>)?</p>)', r"\1\2", h, flags=re.S)


SANS_ENONCES = {"decouvrir/ressources-pour-l-animateur"}


def compter(h):
    """le nombre de questions annoncé en tête de l'étude : les cadres où l'on écrit (dans un guide de l'animateur, la case
    n'est posée qu'à l'écran) et les quiz ; -1 pour une feuille qui n'a que des cases « Vos notes »"""
    T = blocs(h)
    B = [b for b in T if est(b, "div", "lec-q") and "lec-q-volets" not in genre(b)[1]]
    libres = [b for b in B if "lec-q-libre" in genre(b)[1]]
    n = sum(1 for b in B if b not in libres and ("<textarea" in b or "lec-blanc" in b or 'type="checkbox"' in b or "?" in plat(b)))
    n += len(re.findall(r'<div class="lec-quiz[" ]', h))
    n += sum(1 for a, b in zip(T, T[1:]) if "lec-q-volets" in genre(a)[1] and est(b, "div", "lec-cartes"))      # des cartes à compléter
    return -1 if len(libres) > 1 and n < 2 else n


def reprendre(f, h):
    """Rend (page reprise, nombre de questions, étapes qui ont changé quelque chose)."""
    if f.split("/")[0] in SANS:
        h2 = enonces(f, pastilles(typo("\n".join(trous(f, tableaux(f, titres(f, blocs(h), None), None), None)))))
        return h2, compter(h2), ["titres"] if h2 != h else []
    fait = REPRIS.match(h)
    publie = REPRIS.sub("", h)
    h = retoucher(f, re.sub(r' data-rang="\d+"', "", publie), int(fait.group(1)) if fait else 0)
    B, n, dits = blocs(h), Libres(h), []
    for tour in range(3):                               # une étape peut en préparer une autre (une phrase recollée devient une question)
        debut = "\n".join(B)
        for etape in ETAPES:
            a = "\n".join(B)
            B = etape(f, blocs(a), n)
            if "\n".join(B) != a and etape.__name__ not in dits:
                dits.append(etape.__name__)
        if "\n".join(B) == debut:
            break
    h2 = pastilles(typo("\n".join(B)))
    if h2 != "\n".join(B):
        dits.append("typo")
    avant = h2
    h2 = enonces(f, h2)
    if h2 != avant:
        dits.append("énoncés")
    h2 = rangs(publie, h2)
    if RETOUCHES.get(f):
        h2 = f"<!-- repris {len(RETOUCHES[f])} -->\n{h2}"
    return h2, compter(h2), dits


def main():
    ecrire = "--ecrire" in sys.argv
    voulus = [a for a in sys.argv[1:] if not a.startswith("--")]
    index = RACINE / "donnees" / "lecture.js"
    src = index.read_text(encoding="utf-8")
    donnees = json.loads(src[src.index("{"):src.rindex("}") + 1])
    faits = collections.Counter()
    from fiches import source
    for f in sorted(donnees):
        if voulus and not any(f.startswith(v) for v in voulus):
            continue
        if source(f):
            continue                                    # mise en page à la main (fiches.py)
        chemin = RACINE / "lecture" / f"{f}.html"
        h = chemin.read_text(encoding="utf-8")
        neuf, q, dits = reprendre(f, h)
        if donnees[f].get("q", 0) != q:
            donnees[f]["q"] = q
            faits["comptes"] += 1
        if neuf.strip() == h.strip():
            continue
        faits["documents"] += 1
        faits.update(dits)
        if voulus:
            print(f, ":", ", ".join(dits))
        if ecrire:
            chemin.write_text(neuf.strip() + "\n", encoding="utf-8")
            donnees[f]["s"] = len(re.findall(r"<h[23]\b", neuf))
    if ecrire:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import empreintes
        empreintes.poser(donnees)
        empreintes.ecrire(donnees)
    print(dict(faits), "" if ecrire else "(rien d'écrit)")


if __name__ == "__main__":
    main()
