"""reprendre.py pv-01 [vj-02 …] [--ecrire] : remet dans textes/<nom>.json le texte du mode lecture
(outils/lecture/textes/<série>/<leçon>.txt, traduit phrase par phrase de l'original anglais), en gardant tous les réglages
de mise en page. Les mots du texte français déjà en place servent de repère : chaque paragraphe retrouve son unité, même
partagé entre deux colonnes ou deux pages (la coupe se cale sur une fin de phrase voisine). Ce qui ne se devine pas est
dans corrections.py. Affiche chaque unité (anglais, puis français) et signale ce qui n'a pas trouvé sa place (« !! »).
Ensuite : natif.py pour refaire le PDF, publier.py pour le mettre sur le site."""
import sys, json, re, difflib, html as H
from pathlib import Path
import natif, aligner
R = Path(__file__).resolve().parent
LECTURE = R.parent / 'lecture' / 'textes'


def mots(t):
    return [m.group(0).lower().replace('’', "'") for m in re.finditer(r"[\wÀ-ÿœŒ]+", t)]


def sans(t):
    return H.unescape(re.sub(r'<[^>]+>', '', t or '')).replace('\u00a0', ' ')


def en_html(t):
    t = t.replace('&', '&amp;') if '&' in t and not re.search(r'&\w+;', t) else t
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w/])_(?!_)(.+?)(?<!_)_(?!\w)', r'<i>\1</i>', t)
    t = re.sub(r'\[\[(.+?)\]\]', lambda m: '_' * max(8, min(24, len(m.group(1).split('~')[0]) + 6)), t)
    return t


def strict(chemin):
    """[(sorte, texte html)] du texte strict."""
    res = []
    for l in (LECTURE / f'{chemin}.txt').read_text(encoding='utf-8').splitlines():
        l = l.rstrip()
        if not l.strip() or l.strip() in ('-', '•'):
            continue
        l = re.sub(r'^>{1,3} ?', '', l)
        if l.startswith('=soustitre '):
            res.append(('soustitre', en_html(l[11:]))); continue
        if l.startswith('=mentions') or l.startswith('=galerie') or l.startswith('=image') or l.startswith('=libre') or l in ('=fin', '=plan', '=coches', '=liste'):
            continue
        if l.startswith('='):
            m = re.match(r'=(\w+)\s*(.*)', l)
            if m.group(2):
                res.append(('balise ' + m.group(1), en_html(m.group(2))))
            continue
        m = re.match(r'(#{2,4}) (.*)', l)
        if m:
            res.append(('titre', en_html(m.group(2)))); continue
        m = re.match(r'\? ?([\w.]*) ?\| ?(.*)', l)
        if m:
            t = m.group(2).split(' => ')[0]
            if t.strip():
                res.append((f'question {m.group(1)}'.strip(), en_html(t)))
            continue
        m = re.match(r'# (\w+) \| (.*)', l)
        if m:
            res.append((f'question {m.group(1)}', en_html(m.group(2)))); continue
        m = re.match(r'\| (.*)', l)
        if m:
            res.append(('blanc', en_html(m.group(1)))); continue
        m = re.match(r'(•|◦|-|~) (.*)', l)
        if m:
            res.append(('puce', en_html(m.group(2)))); continue
        m = re.match(r'(\d+|[a-z])[.)] (.*)', l)
        if m:
            res.append((f'num {m.group(1)}', en_html(m.group(2)))); continue
        res.append(('para', en_html(l)))
    return res


def rangees(html):
    """Lignes d'un tableau à puces : [(marque, texte)] ou None."""
    if '<table>' not in html:
        return None
    return re.findall(r'<tr><td class="m">(.*?)</td><td><div>(.*?)</div></td></tr>', html, re.S)


def charger(nom):
    T = json.load(open(R / 'textes' / f'{nom}.json', encoding='utf-8'))
    doc = natif.pages_source(f"{natif.ORIG_RACINE}/{T['source']}", T.get('livret', False))
    ordre, anglais = [], {}
    for i, page in enumerate(doc):
        U = natif.unites(page)
        for k in aligner.ordre_lecture(page, U):
            cle = f'{i + 1}.{k:02d}'
            anglais[cle] = natif.texte_unite(U[k])
            ordre.append(cle)
    return T, ordre, anglais


def anciennes(T, ordre):
    """[(cle, indice de morceau ou None, texte)] dans l'ordre de lecture."""
    out = []
    for cle in ordre:
        v = T['u'].get(cle)
        if v is None or v == '=':
            continue
        if isinstance(v, dict) and 'decoupe' in v:
            for j, p in enumerate(v['decoupe']):
                if p.get('html'):
                    out.append((cle, j, p['html']))
            continue
        h = v['html'] if isinstance(v, dict) else v
        if h:
            out.append((cle, None, h))
    return out


def couper(html, k):
    """Coupe le html avant le k-ième mot."""
    n = 0
    pos = 0
    for m in re.finditer(r'<[^>]+>|&\w+;|[\wÀ-ÿœŒ]+', html):
        if m.group(0).startswith('<') or m.group(0).startswith('&'):
            continue
        if n == k:
            pos = m.start(); break
        n += 1
    else:
        pos = len(html)
    # la ponctuation ouvrante reste avec le mot qui suit
    while pos > 0 and html[pos - 1] in '«(\u00a0“‘' or html[max(0, pos - 2):pos] == '« ':
        pos -= 1
    a, b = html[:pos].rstrip(), html[pos:].lstrip()
    for t in ('b', 'i'):
        if a.count(f'<{t}>') > a.count(f'</{t}>'):
            a += f'</{t}>'; b = f'<{t}>' + b
    return a, b


def principal(nom, ecrire=False, voir=True, corrections=None):
    from corrections import CORR
    corrections = corrections or CORR.get(nom, {})
    T, ordre, anglais = charger(nom)
    A = anciennes(T, ordre)
    N = strict(T['chemin'])
    wa, ia = [], []
    for i, (c, j, h) in enumerate(A):
        for w in mots(sans(h)):
            wa.append(w); ia.append(i)
    wn, jn, kn = [], [], []
    for j, (s, h) in enumerate(N):
        for k, w in enumerate(mots(sans(h))):
            wn.append(w); jn.append(j); kn.append(k)
    sm = difflib.SequenceMatcher(None, wa, wn, autojunk=False)
    corr = {}
    for a, b, n in sm.get_matching_blocks():
        for t in range(n):
            corr[b + t] = ia[a + t]
    place = {i: [] for i in range(len(A))}
    sans_place = []
    debut = 0
    for j, (s, h) in enumerate(N):
        idx = [x for x in range(len(wn)) if jn[x] == j]
        compte = {}
        for x in idx:
            if x in corr:
                compte.setdefault(corr[x], []).append(kn[x])
        if not compte:
            sans_place.append((j, s, h)); continue
        nb = sum(len(v) for v in compte.values())
        gros = sorted(i for i, v in compte.items() if len(v) >= max(3, 0.15 * nb) or len(v) == max(len(z) for z in compte.values()) )
        if len(gros) == 1:
            place[gros[0]].append((s, h)); continue
        # paragraphe partagé entre plusieurs unités : coupé entre le dernier mot de l'une et le premier de la suivante
        reste, fait = h, 0
        for u1, u2 in zip(gros, gros[1:]):
            fin, deb = max(compte[u1]), min(x for x in compte[u2])
            c = deb if deb > fin else fin + 1
            tot = mots(sans(h))
            bornes = [len(mots(sans(h)[:m.end()])) for m in re.finditer(r'[.!?…»](?= |$)', sans(h))]
            pres = [b for b in bornes if abs(b - c) <= 4 and fait < b < len(tot)]
            if pres:
                c = min(pres, key=lambda b: abs(b - c))
            a, reste = couper(reste, c - fait)
            fait = c
            place[u1].append((s + ' ✂', a))
        place[gros[-1]].append((s + ' ✂', reste))
    nouv = {}
    drapeaux = []
    for i, (cle, j, h) in enumerate(A):
        P = place[i]
        cn = cle if j is None else f'{cle}/{j}'
        t0 = sans(h)
        r = rangees(h)
        if not P:
            if cle.startswith('1.0') and t0.startswith('Leçon'):
                continue
            if t0 == 'POUR VOTRE RÉFLEXION' and any(sans(x[1]) == 'Posez-vous la question' for x in N):
                nouv[cn] = 'POSEZ-VOUS LA QUESTION'
                sans_place = [x for x in sans_place if sans(x[2]) != 'Posez-vous la question']
                continue
            nouv[cn] = h
            if not re.search(r'papsda|Papatoetoe|autorisation|Tél\.|PO Box', t0):
                drapeaux.append(f'SANS TEXTE NEUF {cn} : {t0[:90]}')
            continue
        if r:
            items = [x for x in P]
            if len(items) == len(r):
                k = iter(items)
                sans_marque = lambda t: re.sub(r'^[a-h1-9][.)] ', '', t)
                neuf = re.sub(r'(<tr><td class="m">.*?</td><td><div>)(.*?)(</div></td></tr>)', lambda m: m.group(1) + sans_marque(next(k)[1]) + m.group(3), h, flags=re.S)
            else:
                drapeaux.append(f'TABLEAU {cn} : {len(r)} lignes → {len(items)} morceaux')
                neuf = h
        else:
            P = [(x[0], f"{x[0].split()[1]}. {x[1]}") if x[0].startswith('num ') and re.search(r'(?<!\d)' + re.escape(x[0].split()[1]) + r'[.)]', t0) else x for x in P]
            neuf = ('<br>' if len(P) > 1 and all(len(sans(x[1])) < 40 for x in P) else ' ').join(x[1] for x in P)
            neuf = re.sub(r'^☐ ', '', neuf)
            n1 = re.match(r'<span class="n">.*?</span> ', h)
            if n1 and not neuf.startswith('<span class="n">'):
                neuf = n1.group(0) + re.sub(r'^\s*(\d+|[a-h])[.)] ', '', neuf)
            m = re.match(r'(\d{1,2}\.|[a-h][.)]) ', t0)
            if m and anglais[cle].startswith(m.group(1)) and not sans(neuf).startswith(m.group(1)):
                neuf = m.group(0) + neuf
            if m and re.match(re.escape(m.group(0)) + '<b>', neuf) and '<b>' not in h:
                neuf = re.sub(r'</?b>', '', neuf).rstrip('.')
            m = re.match(r'([a-h1-9][.)]) ', neuf)
            if m and not anglais[cle].startswith(m.group(1)[0]) and not t0.startswith(m.group(1)):
                neuf = neuf[m.end():]
            if t0.isupper() or (t0.upper() == t0 and re.search('[A-ZÀ-Ý]{3}', t0)):
                neuf = re.sub(r'(<[^>]+>)|([^<]+)', lambda m: m.group(1) or m.group(2).upper(), neuf)
            if re.search(r'<b>[A-ZÀ-Ý]{3,}</b>', h):
                neuf = re.sub(r'<b>(.*?)</b>', lambda m: f'<b>{m.group(1).upper()}</b>', neuf)
            if len(P) > 1:
                drapeaux.append(f'{len(P)} morceaux dans {cn} : ' + ' ¦ '.join(f'[{x[0]}] {sans(x[1])[:40]}' for x in P))
        bal = lambda t: sorted(set(re.findall(r'<(b|i|br|span|div|p)\b', t))) if '<table>' not in t else []
        if bal(h) != bal(neuf):
            drapeaux.append(f'STYLE {cn} : ancien {h[:260]} ¦¦ neuf {neuf[:260]}')
        if h.endswith('<br>___') and not neuf.endswith('___'):
            neuf += '<br>___'
        nouv[cn] = neuf
    if corrections:
        for k, v in corrections.items():
            if k == 'zones':
                for (pg, i), (a, b) in v.items():
                    if a is None:
                        T['zones'][pg][i]['html'] = b
                    else:
                        assert T['zones'][pg][i]['html'].count(a) == 1, a
                        T['zones'][pg][i]['html'] = T['zones'][pg][i]['html'].replace(a, b)
            elif k == 'autres':
                T.update(v)
            else:
                nouv[k] = v
    if voir:
        for cle in ordre:
            for cn in [cle] + [f'{cle}/{j}' for j in range(9)]:
                if cn in nouv:
                    v = nouv[cn]
                    print(f'{cn} EN {anglais[cle]}\n      FR {v if not isinstance(v, str) else re.sub("<tr>.*?<div>", chr(10)+"         • ", v).replace("</div></td></tr>","")}')
    for d in drapeaux:
        print('!!', d)
    for j, s, h in sans_place:
        print('!! SANS PLACE', s, ':', sans(h)[:200])
    if ecrire:
        for cn, v in nouv.items():
            cle, _, j = cn.partition('/')
            o = T['u'][cle] if cle in T['u'] else None
            if j:
                o['decoupe'][int(j)]['html'] = v
            elif isinstance(o, dict) and isinstance(v, str):
                o['html'] = v
            elif isinstance(o, dict) and isinstance(v, dict):
                o.update(v)
            else:
                T['u'][cle] = v
        (R / 'textes' / f'{nom}.json').write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding='utf-8')
    return T, nouv


if __name__ == '__main__':
    for nom in [a for a in sys.argv[1:] if not a.startswith('--')]:
        print('==', nom)
        principal(nom, ecrire='--ecrire' in sys.argv)
