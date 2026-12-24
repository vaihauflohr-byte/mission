"""« Devenir un disciple incroyable » : les PDF de la série, tirés des pages de lecture.

    python3 outils/refonte/disciple.py                    # tout refaire (144 PDF, dans outils/refonte/sortie/disciple/)
    python3 outils/refonte/disciple.py 13- plan           # seulement les documents dont le nom contient « 13- » ou « plan »
    python3 outils/refonte/disciple.py --publier          # refaire, puis mettre à la place des PDF du site

La référence est lecture/disciple-incroyable/ (le texte, comparé phrase par phrase avec l'original anglais) : une correction
se fait là, puis ce programme refait les PDF, sous les mêmes noms. --publier met aussi à jour les tailles et les nombres de
pages (donnees/bibliotheque.js, outils/documents/resultat.json) ; la source « refonte » dit à importer.py de ne plus aller
chercher ces documents sur le Drive.

Mise en page : une étiquette à la couleur de la semaine (comme dans le livre anglais), « Lecture », « Réflexion » et ses lignes
pour écrire, « Discussion » ; dans le guide de l'animateur, pas de lignes. Police : Caladea (paquet fonts-crosextra-caladea).
Il faut playwright (Chromium) et pikepdf.
"""
import html
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
MISSION = ICI.parents[1]
LECTURE = MISSION / "lecture" / "disciple-incroyable"
SORTIE = ICI / "sortie" / "disciple"
SERIE, COURS = "disciple-incroyable", "Devenir un disciple incroyable"
SUJET = f"{COURS} — Mission, études bibliques pour les petits groupes"
AUTEUR = "Amazing Facts — traduction française"
# une couleur par semaine, assez foncée pour porter du texte blanc
COULEURS = ["#3d5a80", "#2a5fa6", "#7a4a12", "#ae1c74", "#0f733d", "#146f95", "#b4560f", "#cf2060", "#147a3b", "#0e759e", "#b5462a", "#c41e2d", "#1b7a37", "#7a4396"]

STYLE = """
@page { size: A4; margin: 17mm 20mm 20mm; @bottom-left { content: "PIED"; font: 8.5pt Caladea, serif; color: #666; } @bottom-right { content: counter(page) " / " counter(pages); font: 8.5pt Caladea, serif; color: #666; } }
* { box-sizing: border-box; }
html { font: 11.5pt/1.47 Caladea, Cambria, serif; color: #1a1a1a; }
body { margin: 0; --c: #3d5a80; }
p, li, td { orphans: 3; widows: 3; text-wrap: pretty; }
p { margin: 0 0 2.6mm; }
a { color: inherit; text-decoration: none; }
sup { font-size: .68em; line-height: 0; }
.ref { white-space: nowrap; }
.tete { margin: 0 0 6mm; }
.etiq { display: inline-block; margin: 0 0 3.5mm; padding: 1.3mm 5mm 1.3mm 3.5mm; border-radius: 0 5mm 5mm 0; background: var(--c); color: #fff; font-weight: 700; font-size: 11.5pt; line-height: 1.3; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
.tete .cours { float: right; padding-top: 1.4mm; color: #666; font-size: 9.5pt; }
h1 { margin: 0; font-size: 21pt; line-height: 1.2; font-style: italic; text-wrap: balance; break-after: avoid; }
.role { margin: 1mm 0 0; color: var(--c); font-size: 12.5pt; font-weight: 700; }
h2, h3 { break-after: avoid; text-wrap: balance; }
h2 { margin: 6mm 0 2mm; color: var(--c); font-size: 13.5pt; line-height: 1.25; }
h3 { margin: 4.5mm 0 1.6mm; font-size: 12pt; line-height: 1.3; }
h2.jour { margin: 9mm 0 3mm; color: #1a1a1a; font-size: 16.5pt; font-style: italic; }
h2.jour small { display: table; margin: 0 0 2mm; padding: .9mm 4mm .9mm 3mm; border-radius: 0 4mm 4mm 0; background: var(--c); color: #fff; font-size: 10pt; font-style: normal; font-weight: 700; line-height: 1.3; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
h2.partie { margin: 0 0 4mm; padding: 0 0 1.5mm; border-bottom: .8pt solid var(--c); color: var(--c); font-size: 17pt; font-style: italic; break-before: page; }
.source { color: #555; font-size: 10pt; font-style: italic; }
h2 + .source, h3 + .source, .jour + .source { break-after: avoid; }
.lire { margin: 3.5mm 0 2.6mm; break-after: avoid; }
.q { margin: 3.5mm 0 4mm; }
.q p { margin: 0; break-inside: avoid; }
.q p + p { margin-top: 1.5mm; }
.q.reflexion > p { color: var(--c); }
.ligne { height: 7.6mm; border-bottom: .5pt solid #8a8a8a; }
.numero { display: flex; gap: 2.5mm; align-items: flex-start; }
.numero > span { padding-top: 2.4mm; line-height: 1.3; }
.numero > div { flex: 1; }
.lignes { break-inside: avoid; margin-top: .5mm; }
blockquote { margin: 0 0 3.2mm; padding: 0 6mm 0 8mm; }
blockquote p { margin: 0 0 1mm; }
.prov { color: #444; font-size: 10.3pt; }
blockquote.parole { margin: 0 0 5mm; padding: 0 0 0 5mm; border-left: 1.6pt solid var(--c); break-inside: avoid; }
blockquote.parole .prov { margin-top: .6mm; }
.citation { padding: 0; font-size: 12.5pt; font-style: italic; }
.citation .ref { font-style: normal; font-weight: 700; font-size: 11pt; }
ul, ol { margin: 0 0 3mm; padding: 0 0 0 7mm; }
li { margin: 0 0 1.4mm; padding-left: 1mm; }
li::marker { color: var(--c); }
ol > li::marker { font-weight: 700; }
li p { margin: 0 0 1mm; }
ul.refs { columns: 2; margin-bottom: 4mm; }
ul.refs li { break-inside: avoid; }
.consigne { font-style: italic; }
.note { margin: 0 0 3mm; padding: 0 0 0 8mm; font-style: italic; }
.credits { color: #444; font-size: 9pt; }
.quiz { margin: 0 0 5mm; break-inside: avoid; }
.quiz > p { display: flex; gap: 2.2mm; margin: 0 0 1.6mm; font-weight: 700; }
.quiz .nb { font-weight: 400; font-style: italic; }
.quiz ul { margin: 0; padding: 0 0 0 5.5mm; list-style: none; }
.quiz li { display: flex; gap: 2mm; align-items: baseline; margin: 0 0 .9mm; padding: 0; }
.quiz li i { flex: none; width: 3.1mm; height: 3.1mm; border: .7pt solid #333; border-radius: .6mm; transform: translateY(.35mm); }
.quiz li b { flex: none; width: 3.6mm; font-weight: 400; }
.trou { display: inline-block; width: 26mm; border-bottom: .6pt solid #333; }
.reponse { margin: 6mm 0 0; padding: 3mm 4mm; border: .8pt solid var(--c); border-radius: 2mm; break-inside: avoid; }
.reponse p { margin: 0; }
.reponse .titre { margin-bottom: 1mm; color: var(--c); font-weight: 700; }
table { margin: 1mm 0 4mm; border-collapse: collapse; width: 100%; break-inside: avoid; }
td { padding: 1.3mm 2.5mm; border: .5pt solid #888; vertical-align: top; }
table.nombres td { text-align: center; }
tr:first-child td { font-weight: 700; }
.suite { color: #555; font-style: italic; }
.sommaire { margin: 0; padding: 0; list-style: none; }
.sommaire li { margin: 0 0 2.4mm; padding: 0; break-inside: avoid; }
.sommaire .titre { display: flex; gap: 2mm; align-items: baseline; font-weight: 700; }
.sommaire .titre::after { content: attr(data-page); order: 3; font-weight: 400; }
.sommaire .titre span { order: 1; }
.sommaire .titre i { order: 2; flex: 1; border-bottom: .6pt dotted #777; }
.sommaire p { margin: .4mm 12mm 0 0; font-size: 10.6pt; }
section.semaine { break-before: page; }
"""


# ------------------------------------------------------------------ le texte d'une page de lecture → la feuille à imprimer
def convertir(h, lignes=True, partie=True):
    """partie : les parties d'un guide (la leçon, le plan, le quiz) commencent une page"""
    r = lambda motif, par, t=None, n=0: re.sub(motif, par, t if t is not None else h, count=n, flags=re.S)
    h = r(r"<!--.*?-->", "")
    h = r(r'<label class="lec-cache".*?</label>', "")
    h = r(r'<a class="ref"[^>]*>(.*?)</a>', r'<span class="ref">\1</span>')
    h = r(r'<span class="lec-renvoi"><a [^>]*>(.*?)</a></span>', r"<strong>\1</strong>")
    # Réflexion, Discussion : l'étiquette et sa question
    def question(m):
        nom, corps = m[1], m[2]
        corps = r(r'<p(?: class="lec-(?:phrase|suite|prepare)")?>', "<p>", corps)
        corps = corps.replace("<p>", f"<p><strong>{nom} — </strong>", 1)
        return f'<div class="q {"reflexion" if nom == "Réflexion" else "discussion"}">{corps}</div>'
    h = r(r'<div class="lec-q"[^>]*><div class="lec-q-corps"><p class="lec-etiquette">(.*?)</p>(.*?)</div></div>(?=\s*(?:<|$))', question)
    # les lignes pour écrire
    trait = lambda n: '<div class="lignes">' + '<div class="ligne"></div>' * n + "</div>"
    numero = lambda n, k: f'<div class="numero"><span>{n}.</span><div>' + '<div class="ligne"></div>' * k + "</div></div>"
    h = r(r'<ul class="lec-lignes lettres">(.*?)</ul>', lambda m: '<div class="lignes">' + "".join(
        numero(x, 2) for x in re.findall(r'<span class="lec-lettre">(\w+)</span>', m[1])) + "</div>" if lignes else "")
    h = r(r'<textarea[^>]*?(?:rows="(\d)")?[^>]*></textarea>', lambda m: trait(4) if lignes else "")
    h = r(r'<p class="lec-lire"><strong>Lecture</strong>\s*(.*?)</p>', lambda m: f'<p class="lire"><strong>Lecture —</strong> {m[1]}</p>' if m[1] else '<p class="lire"><strong>Lecture</strong></p>')
    # quiz
    def quiz(m):
        x = m[1]
        x = r(r'<span class="lec-q-num"[^>]*>(\d+)</span>', r"<span>\1.</span>", x)
        x = r(r'<span class="lec-quiz-nb">(.*?)</span>', r' <span class="nb">(\1)</span>', x)
        x = r(r'<p class="lec-quiz-q">', "<p>", x)
        x = r(r'<li>(?:<label>)?(?:<input[^>]*>)?<b class="lec-lettre">(.)</b><span>(.*?)</span>(?:</label>)?</li>', r"<li><i></i><b>\1)</b><span>\2</span></li>", x)
        return '<div class="quiz">' + r(r'<ul class="lec-coches">', "<ul>", x) + "</div>"
    h = r(r'<div class="lec-quiz">(.*?</ul>)</div>', quiz)
    h = r(r'<input class="lec-blanc"[^>]*>|<span class="lec-trou"></span>', '<span class="trou">&nbsp;</span>')
    h = h.replace("(Choisissez", "(choisissez").replace("réponses.)</span>", "réponses)</span>")
    # le reste
    h = r(r'<div class="lec-reponse"><p class="lec-etiquette">(.*?)</p>', r'<div class="reponse"><p class="titre">\1</p>')
    h = r(r'<blockquote class="lec-extrait lec-parole">', '<blockquote class="parole">')
    h = r(r'<blockquote class="lec-extrait">', "<blockquote>")
    h = r(r'<blockquote class="lec-citation">', '<blockquote class="citation">')
    h = r(r'<(p|span) class="lec-prov">', r'<\1 class="prov">')
    h = r(r'<p class="lec-remarque"><strong>À noter</strong>\s*', '<p class="note"><strong>À noter :</strong> ')
    h = r(r'<div class="lec-table( lec-nombres)?"><table>', lambda m: f'<div><table class="{"nombres" if m[1] else ""}">')
    h = r(r'<h2([^>]*)>Jour (\d)[\s\u00a0]*(?::|—)\s*(.*?)</h2>', r'<h2 class="jour"><small>Jour \2</small>\3</h2>')
    h = r(r'<h2 class="lec-partie"([^>]*)>', '<h2 class="partie">' if partie else "<h2>")
    for a, b in (("lec-source", "source"), ("lec-credits", "credits"), ("lec-consigne", "consigne"), ("lec-renvoi", "suite"), ("lec-refs", "refs")):
        h = h.replace(f'class="{a}"', f'class="{b}"')
    h = r(r' class="lec-[\w -]+"', "")
    reste = re.findall(r'<(?:textarea|input|label)[^>]*>|class="lec-[^"]*"', h)
    assert not reste, reste[:3]
    return h


def page(corps, couleur, pied, extra=""):
    style = STYLE.replace("PIED", pied.replace('"', "”")) + extra
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{html.escape(pied)}</title><style>{style}</style></head>'
            f'<body style="--c:{couleur}">{corps}</body></html>')


def tete(etiquette, titre, role=""):
    return (f'<div class="tete"><span class="cours">{COURS}</span><div class="etiq">{etiquette}</div><h1>{html.escape(titre, quote=False)}</h1>'
            + (f'<p class="role">{role}</p>' if role else "") + "</div>")


# ------------------------------------------------------------------ les documents
def catalogue():
    s = (MISSION / "donnees" / "bibliotheque.js").read_text(encoding="utf-8")
    donnees = json.loads(s.split("window.BIBLIO = ", 1)[1].rstrip().rstrip(";"))
    return donnees, next(x for x in donnees["series"] if x["id"] == SERIE)


def lire(f):
    return (LECTURE / f"{f.split('/')[-1]}.html").read_text(encoding="utf-8")


def documents():
    """(chemin, titre du PDF, html)"""
    _, serie = catalogue()
    for le in serie["lecons"]:
        n, t = int(le["num"]), le["titre"]
        for d in le["docs"]:
            role = "Guide de l’animateur" if d["role"] == "animateur" else "Fiche du participant"
            yield d["f"], f"{t} — {role}", page(tete(f"Semaine {n}", t, role) + convertir(lire(d["f"]), lignes=d["role"] != "animateur"), COULEURS[n], f"{COURS} — semaine {n} : {t}")
        for j in le["jours"]:
            (d,) = j["docs"]
            titre = j.get("titre") or (t if j["nom"] == "Introduction" else j["nom"])
            etiq = f"Semaine {n}" + ("" if j["nom"] == "Quiz de la semaine" else f" — {j['nom']}")
            yield d["f"], f"{t} — {j['nom']}" + (f" : {j['titre']}" if j.get("titre") else ""), page(tete(etiq, titre) + convertir(lire(d["f"])), COULEURS[n], f"{COURS} — semaine {n} : {t}")
    for d in serie["ressources"]:
        yield d["f"], d["titre"], (plan(serie) if d["f"].endswith("plan-du-cours") else None)


def table(numeros=None):
    """la table des matières et l'avant-propos, d'après lecture/…/plan-du-cours.html"""
    h = lire("plan-du-cours")
    ol = re.search(r"<ol[^>]*>(.*?)</ol>", h, re.S)
    points = re.findall(r'<li[^>]*>\s*<span class="lec-renvoi"><a [^>]*>(.*?)</a></span> — (.*?)</li>', ol[1], re.S)
    assert len(points) == 13, len(points)
    l = "".join(f'<li><div class="titre" data-page="{(numeros or {}).get(i, "")}"><span>Semaine {i} — {t}</span>{"<i></i>" if numeros is not None else ""}</div><p>{x}</p></li>' for i, (t, x) in enumerate(points, 1))
    suite = re.sub(r"(</?)h3\b", r"\1h2", convertir(h[ol.end():]))
    titre = re.search(r"<h[23][^>]*>(.*?)</h[23]>", h, re.S)[1]
    return titre, f'<ul class="sommaire">{l}</ul>', suite


def plan(serie):
    titre, l, suite = table()
    return page(tete("Plan du cours", COURS).replace(f'<span class="cours">{COURS}</span>', "") + f"<h2>{titre}</h2>{l}{suite}", COULEURS[0], f"{COURS} — plan du cours", "html { font-size: 11pt; line-height: 1.42; }")


def livre(numeros=None):
    """tout le livre, dans l'ordre de l'original : la table, l'avant-propos, les treize semaines (notes de l'animateur, leçon,
    plan de leçon), puis les quiz et leurs corrigés"""
    _, serie = catalogue()
    titre, l, suite = table(numeros or {})
    l = l.replace("</ul>", f'<li><div class="titre" data-page="{(numeros or {}).get("quiz", "")}"><span>Quiz et corrigés</span><i></i></div></li></ul>')
    corps, extra, quiz = [], [], []
    for le in serie["lecons"]:
        n, t = int(le["num"]), le["titre"]
        h = lire(next(d["f"] for d in le["docs"] if d["role"] == "animateur")).replace("à la fin de ce guide", "à la fin de cette semaine")
        k = h.find('<h2 class="lec-partie"', h.find("Exemple de plan de leçon</h2>") + 1)
        if k > 0 and "Quiz de la semaine" in h[k:k + 120]:
            quiz.append((n, t, re.sub(r'^<h2 class="lec-partie"[^>]*>.*?</h2>', "", h[k:], flags=re.S)))
            h = h[:k]
        # la leçon elle-même est celle de l'élève : ses lignes pour écrire viennent de la fiche du participant
        eleve = lire(next(d["f"] for d in le["docs"] if d["role"] == "participant"))
        i, j = h.index('<h2 class="lec-partie"'), h.rindex('<h2 class="lec-partie"')
        lecon = re.search(r'<h2 class="lec-partie"[^>]*>.*?</h2>', h[i:], re.S)[0]
        fin = re.search(r'<h2[^>]*>\s*Quiz de la semaine', eleve)
        corps.append(f'<section class="semaine" style="page: s{n}; --c: {COULEURS[n]}">{tete(f"Semaine {n}", t).replace(f"""<span class="cours">{COURS}</span>""", "")}'
                     f'{convertir(h[:i])}{convertir(lecon + eleve[:fin.start() if fin else len(eleve)])}{convertir(h[j:])}</section>')
        extra.append(f'@page s{n} {{ @bottom-left {{ content: "{COURS} — semaine {n} : {t}"; }} }}')
    q = "".join(f'<div style="--c: {COULEURS[n]}"><h2 class="partie">Quiz de la semaine {n} — {t}</h2>{convertir(h)}</div>' for n, t, h in quiz)
    extra.append(f'@page quiz {{ @bottom-left {{ content: "{COURS} — quiz et corrigés"; }} }}')
    ouvre = (f'<div class="tete ouvre"><div class="etiq">Amazing Disciples — édition de l’enseignant</div><h1 style="font-size:25pt">{COURS}</h1>'
             '<p class="role">Amazing Facts — traduction française</p></div>')
    return page(f'{ouvre}<h2>{titre}</h2>{l}<div style="break-before: page"></div>{suite}{"".join(corps)}<section style="page: quiz">{q}</section>', COULEURS[0], COURS,
                "\n".join(extra) + "\n.ouvre { margin: 0 0 3mm; }\n.ouvre + h2 { margin: 0 0 1.5mm; }\n.sommaire li { margin: 0 0 1mm; }\n.sommaire p { font-size: 10pt; line-height: 1.32; }")


# ------------------------------------------------------------------ le PDF
def finaliser(brut, dest, titre, h=""):
    import pikepdf
    # Chromium colle les mots d'un titre qui passe à la ligne : les signets reprennent les titres de la page
    sans = lambda t: re.sub(r"\s", "", t)
    titres = {sans(t): re.sub(r"\s+", " ", t).strip() for t in (html.unescape(re.sub(r"<small>(.*?)</small>", r"\1 : ", x)) for x in re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>", h, re.S)) for t in [re.sub(r"<[^>]+>", "", t)]}
    with pikepdf.open(brut) as pdf:
        with pdf.open_outline() as signets:
            def suivre(l):
                for x in l:
                    x.title = titres.get(sans(x.title)) or next((t for k, t in titres.items() if re.sub(r"^(Jour\d):", r"\1", k) == sans(x.title)), x.title)
                    suivre(x.children)
            suivre(signets.root)
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta["dc:title"], meta["dc:description"], meta["dc:creator"] = titre, SUJET, [AUTEUR]
        for k in list(pdf.docinfo.keys()):
            del pdf.docinfo[k]
        pdf.docinfo["/Title"], pdf.docinfo["/Subject"], pdf.docinfo["/Author"] = titre, SUJET, AUTEUR
        pdf.Root.Lang = pikepdf.String("fr-FR")
        pdf.Root.ViewerPreferences = pikepdf.Dictionary(DisplayDocTitle=True)
        pdf.save(dest, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate, recompress_flate=True)
        return len(pdf.pages)


def fabriquer(motifs):
    from playwright.sync_api import sync_playwright
    SORTIE.mkdir(parents=True, exist_ok=True)
    faits = {}
    with sync_playwright() as p:
        nav = p.chromium.launch()
        onglet = nav.new_page()

        def imprimer(h, chemin, signets=False):
            onglet.set_content(h, wait_until="load")
            onglet.evaluate("document.fonts.ready.then(() => 1)")
            onglet.pdf(path=str(chemin), prefer_css_page_size=True, print_background=True, tagged=True, outline=signets)
        for f, titre, h in documents():
            nom = f.split("/")[-1]
            if motifs and not any(m in nom for m in motifs):
                continue
            brut, dest = SORTIE / f"{nom}.brut.pdf", SORTIE / f"{nom}.pdf"
            if h is None:                                          # le livre : une première fois pour connaître les pages
                import pikepdf
                import pymupdf
                imprimer(livre({i: "000" for i in (*range(1, 14), "quiz")}), brut)
                with pymupdf.open(brut) as d:                      # le grand titre de chaque semaine
                    pages = [i for i, pg in enumerate(d, 1) if any(
                        18 < x["size"] < 24 for b in pg.get_text("dict")["blocks"] for l in b.get("lines", []) for x in l["spans"])]
                    quiz = next(i for i, pg in enumerate(d, 1) if "quiz et corrigés" in pg.get_text() and i > 20)
                assert len(pages) == 13, pages
                pages = {**dict(enumerate(pages, 1)), "quiz": quiz}
                h = livre(pages)
                imprimer(h, brut, True)
            else:
                imprimer(h, brut, nom.endswith(("participant", "animateur", "plan-du-cours")))
            n = finaliser(brut, dest, titre, h)
            brut.unlink()
            faits[f] = (titre, n, dest)
            print(f"{n:4d} p. {dest.stat().st_size / 1e3:6.0f} ko  {nom}")
        nav.close()
    return faits


def publier(faits):
    from publier import charger_js, ecrire_js, json_site
    js, res, lis = MISSION / "donnees" / "bibliotheque.js", MISSION / "outils" / "documents" / "resultat.json", MISSION / "outils" / "documents" / "liste.json"
    entete, donnees = charger_js(js)
    serie = next(s for s in donnees["series"] if s["id"] == SERIE)
    docs = {d["f"]: d for le in serie["lecons"] for d in le["docs"] + [x for j in le["jours"] for x in j["docs"]]}
    docs.update({d["f"]: d for d in serie["ressources"]})
    resultat, liste = json.loads(res.read_text(encoding="utf-8")), json.loads(lis.read_text(encoding="utf-8"))
    par_chemin = {e["chemin"]: e for e in liste}
    for f, (titre, n, src) in faits.items():
        dest = MISSION / "documents" / f"{f}.pdf"
        dest.write_bytes(src.read_bytes())
        o = dest.stat().st_size
        docs[f]["o"], docs[f]["p"] = o, n
        resultat[f] = {"source": "refonte", "pages": n, "octets": o}
        par_chemin[f]["titre"] = titre
    js.write_text(ecrire_js(entete, donnees), encoding="utf-8")
    res.write_text(json_site(dict(sorted(resultat.items()))), encoding="utf-8")
    lis.write_text(json_site(liste), encoding="utf-8")
    print(len(faits), "PDF en place")


if __name__ == "__main__":
    sys.path.insert(0, str(ICI))
    f = fabriquer([a for a in sys.argv[1:] if not a.startswith("--")])
    if "--publier" in sys.argv:
        publier(f)
