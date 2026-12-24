#!/usr/bin/env python3
"""Mode lecture : chaque document d'étude (PDF) devient une page HTML qui s'adapte à l'écran.

    python3 outils/lecture/convertir.py                 # tous les documents
    python3 outils/lecture/convertir.py vivre-avec-jesus/01-il-revient   # un seul (chemin d.f)
    python3 outils/lecture/convertir.py --plan vivre-avec-jesus/01-il-revient   # plan lisible, sans écrire

Pour chaque document : lecture/<d.f>.html (fragment inséré par le site) et ses images dans
lecture/<d.f>/. L'index donnees/lecture.js liste les documents qui ont une version lecture.
Le PDF reste la version d'origine, à imprimer.

Le texte est lu dans le PDF avec PyMuPDF : colonnes remises dans l'ordre de lecture, en-têtes et
pieds de page retirés, titres, questions, lignes-réponses (traits ou soulignés), listes, tableaux et
images repérés. La page de couverture et les lignes d'éditeur passent en mentions de fin ; les
documents rédigés en plan détaillé (A. › 1. › i. › a.) gardent un point par ligne ; les pages
numérisées sans texte passent par la reconnaissance de caractères (Tesseract, français).
Documents laissés en PDF seulement : EXCLUS_FORMATS et EXCLUS ; logos d'éditeur écartés : LOGOS.
"""
import collections
import difflib
import html
import json
import os
import re
import sys
import unicodedata
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import fitz  # noqa: E402  (PyMuPDF)
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from versets import lier as _lier, corriger as corriger_references, REF as REF_ENTIER, REF_ABREGE  # noqa: E402


def equilibrer(h):
    """Gras et italique bien appariés dans un fragment (fermetures orphelines retirées, oublis refermés)."""
    pile, out, pos = [], [], 0
    for m in re.finditer(r"<(/?)(strong|em)>", h):
        out.append(h[pos:m.start()])
        pos = m.end()
        if not m.group(1):
            pile.append(m.group(2))
            out.append(m.group(0))
        elif m.group(2) in pile:
            while pile:
                t = pile.pop()
                out.append(f"</{t}>")
                if t == m.group(2):
                    break
    out.append(h[pos:])
    out.extend(f"</{t}>" for t in reversed(pile))
    return re.sub(r"<(strong|em)>(\s*)</\1>", r"\2", "".join(out))


def lier(h):
    return _lier(equilibrer(h))

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reprises import reprendre          # noqa: E402
DOCS = RACINE / "documents"
SORTIE = RACINE / "lecture"
INDEX = RACINE / "donnees" / "lecture.js"
VERSION = 1

# Documents laissés en PDF seulement : présentations, tableau, formulaires, scans.
EXCLUS_FORMATS = {"PowerPoint", "Excel"}
EXCLUS = {
    "fiabilite-bible/01-fiabilite-de-la-bible",            # présentation numérisée (images)
    "explorateur/feuille-des-coordonnees-des-participants",  # formulaire à remplir à la main
    "disciple-incroyable/le-livre-complet",                  # les 13 semaines ont chacune leur version lecture
}
# Séries dont les pages de lecture sont la référence (texte comparé à l'original anglais, PDF tirés des pages par
# outils/refonte/disciple.py) : elles ne se convertissent plus.
REFERENCES = ("disciple-incroyable/",)
# Dépliants : chaque page à l'italienne porte n volets côte à côte, lus l'un après l'autre comme des pages.
VOLETS = {"historacles": 3}
# Séries dont seules les questions numérotées sont des questions (le récit en pose d'autres, sans réponse à écrire) ;
# leurs lignes justifiées ne sont pas coupées aux grands espaces, et « ➢ 1) » est un numéro de question.
NUMEROTEES = {"historacles"}
# Séries dont les questions sont marquées par une étiquette (« Réflexion — », « Discussion — ») : seules celles-là
# ont une zone de réponse ; les questions du récit n'en ont pas, et les quiz se remplissent dans leurs cases et blancs.
QUESTIONS_MARQUEES = {"disciple-incroyable": re.compile(r"^\s*(?:Réflexion|Discussion)\s*—")}
RE_CODE_VOLET = re.compile(r"^\s*SP\d{2}\s*$")      # code d'impression en bas d'un volet (Historacles)
# Leçons FAST (pages de fastmissions.com imprimées) : séries « fast-… ».
RE_FIL_FAST = re.compile(r"^.{0,40}?>\s*(?:Semaine\s*\d+|Illustrations)\s*>\s*(\S.*?)\s*$")   # « ++++ > Semaine 1 > Mémo »
RE_CHAMP_FAST = re.compile(r"^\s*(?:Nom|Date|Paraphé par)\s*:\s*$")                      # cases à remplir du livret
RE_LICENCE = re.compile(r"(?i)licensed for personal study|do not distribute")
NBSP, NNBSP = " ", " "
PUCES = "•●▪■◦○◆◇►▶✓✔➢➤→–—-*·"
RE_PUCE = re.compile(r"^\s*([" + re.escape(PUCES) + r"]|o(?= +[A-ZÀ-Ý«\d]))\s+")
RE_NUM = re.compile(r"^\s*(\d{1,2})\s*[.)]\s+(?=[^\s;,:.])")
RE_LETTRE = re.compile(r"^\s*([a-hA-H])\s*[.)]\s+(?=\S)")
RE_QUESTION_MOT = re.compile(r"^\s*(?:Question|Q)\s*(\d{1,2})\s*[:.)–-]?\s*", re.I)
RE_COCHE = re.compile(r"^\s*(?:\[\s?\]|☐|□|❑|❒|\uf06f|\uf0a8|\uf071)\s*")
RE_TRAITS = re.compile(r"^[\s_.…\-–—]{6,}$")
RE_PAGE = re.compile(r"^[\s\-–—]*(?:page\s*)?\d{1,3}(?:\s*(?:/|sur)\s*\d{1,3})?[\s\-–—]*$", re.I)
FIN_PHRASE = tuple(".!?:;»”\"…)]")
COMPOSES = ("être", "il", "ils", "elle", "elles", "on", "je", "tu", "nous", "vous", "ce", "là", "ci", "même",
            "mêmes", "t-il", "t-elle", "t-on", "dessus", "dessous", "unes", "uns", "delà", "à-dire", "moi", "toi",
            "lui", "leur", "y", "en", "le", "la", "les", "Christ", "Esprit", "faire", "midi", "temps")


# ---------------------------------------------------------------- texte

def propre(t):
    t = unicodedata.normalize("NFC", t)
    t = t.replace("\t", " ").replace("\u00a0", " ").replace("\u202f", " ")
    t = re.sub(r"[\u2002-\u200b\u3000]", " ", t)
    t = re.sub(r"[\uf0b7\uf0a7\uf0d8\uf0fc\uf06e\uf076]", "•", t)
    t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\ufffd]", "", t)
    return t


def typo(t):
    """Espaces insécables du français (avant ? ! ; : et dans les guillemets)."""
    t = re.sub(r"[   ]+([?!;])", NNBSP + r"\1", t)
    t = re.sub(r"[   ]+:", NBSP + ":", t)
    t = re.sub(r"«[   ]*", "«" + NBSP, t)
    t = re.sub(r"[   ]*»", NBSP + "»", t)
    return t


def cle_texte(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def est_gras(span):
    f = span["font"].lower()
    return bool(span["flags"] & 16) or any(m in f for m in ("bold", "black", "heavy", "semibold", "demi", "-bd", "extrab"))


def est_italique(span):
    f = span["font"].lower()
    return bool(span["flags"] & 2) or "italic" in f or "oblique" in f or "-it" in f


class Ligne:
    __slots__ = ("page", "x0", "y0", "x1", "y1", "spans", "taille", "gras", "ital", "couleur", "genre", "img", "table",
                 "id")

    def __init__(self, page, bbox, spans=None, genre="texte"):
        self.page = page
        self.x0, self.y0, self.x1, self.y1 = bbox
        self.spans = spans or []   # (texte, gras, italique, taille, couleur)
        self.genre = genre          # texte | trait | image | table
        self.img = None
        self.table = None
        if self.spans:
            n = sum(len(s[0].strip()) for s in self.spans) or 1
            self.taille = sum(s[3] * len(s[0].strip()) for s in self.spans) / n
            self.gras = sum(len(s[0].strip()) for s in self.spans if s[1]) / n
            self.ital = sum(len(s[0].strip()) for s in self.spans if s[2]) / n
            c = collections.Counter()
            for s in self.spans:
                c[s[4]] += len(s[0].strip())
            self.couleur = c.most_common(1)[0][0]
        else:
            self.taille = self.gras = self.ital = 0
            self.couleur = 0

    @property
    def texte(self):
        return "".join(s[0] for s in self.spans).strip()

    @property
    def h(self):
        return self.y1 - self.y0

    @property
    def cy(self):
        return (self.y0 + self.y1) / 2

    def __repr__(self):
        return f"<{self.genre} p{self.page} {self.x0:.0f},{self.y0:.0f}-{self.x1:.0f},{self.y1:.0f} {self.texte[:40]!r}>"


# ---------------------------------------------------------------- lecture d'une page

def lignes_texte(page, num, ocr=False, coupures=(), ecarts=True):
    flags = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
    if ocr:
        # page numérisée : texte reconnu par Tesseract (français)
        import os
        os.environ.setdefault("TESSDATA_PREFIX", "/usr/share/tesseract-ocr/5/tessdata")
        tp = page.get_textpage_ocr(flags=flags, language="fra", dpi=300, full=True)
        d = page.get_text("dict", flags=flags, textpage=tp)
    else:
        d = page.get_text("dict", flags=flags)
    lignes = _lignes_dict(d, num, invisibles=False, coupures=coupures, ecarts=ecarts)
    if not lignes:
        # page numérisée avec une couche de texte invisible (reconnaissance déjà faite) : c'est le texte
        lignes = _lignes_dict(d, num, invisibles=True, coupures=coupures, ecarts=ecarts)
    return lignes


def _lignes_dict(d, num, invisibles, coupures=(), ecarts=True):
    def volet(s):
        c = (s["bbox"][0] + s["bbox"][2]) / 2
        return sum(c >= x for x in coupures)

    lignes = []
    for b in d["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            if abs(ln["dir"][1]) > 0.1:      # texte tourné (bandeau vertical) : ignoré
                continue
            morceaux = []                    # coupe les lignes qui sautent une colonne
            courant = []
            prec = None
            for s in ln["spans"]:
                if (s.get("alpha", 255) == 0 and not invisibles) or not s["text"]:
                    continue
                if prec is not None and s["text"].strip() and (
                        (ecarts and s["bbox"][0] - prec["bbox"][2] > max(18, 2.6 * s["size"])) or volet(s) != volet(prec)):
                    morceaux.append(courant)
                    courant = []
                courant.append(s)
                if s["text"].strip():
                    prec = s
            if courant:
                morceaux.append(courant)
            for m in morceaux:
                vis = [s for s in m if s["text"].strip()]
                if not vis:
                    continue
                x0 = min(s["bbox"][0] for s in vis); x1 = max(s["bbox"][2] for s in vis)
                y0 = min(s["bbox"][1] for s in vis); y1 = max(s["bbox"][3] for s in vis)
                spans = [(propre(s["text"]), est_gras(s), est_italique(s), round(s["size"], 1), s["color"]) for s in m]
                lignes.append(Ligne(num, (x0, y0, x1, y1), spans))
    return lignes


def corps_page(lignes):
    c = collections.Counter()
    for l in lignes:
        for sp in l.spans:
            if sp[0].strip():
                c[round(sp[3])] += len(sp[0].strip())
    return c.most_common(1)[0][0] if c else 11


def schemas(page, lignes, coupures, cadres, corps):
    """Schémas tracés (lignes chronologiques, calculs soulignés) : zone rendue en image, avec ses étiquettes.

    Rend [(zone, lignes de texte absorbées)]. Traits isolés (filet, soulignement) : pas des schémas."""
    def volet(r):
        return sum((r.x0 + r.x1) / 2 >= x for x in coupures)
    traces = []
    for d in page.get_drawings():
        if d.get("type") not in ("s", "fs"):
            continue
        r = fitz.Rect(d["rect"])
        if r.width > 0.5 * page.rect.width and r.height > 0.5 * page.rect.height:
            continue
        if any(fitz.Rect(c.x0 - 6, c.y0 - 6, c.x1 + 6, c.y1 + 6).contains(r) for c in cadres):
            continue
        traces.append((r, len(d["items"])))
    groupes = []
    for r, n in sorted(traces, key=lambda t: (volet(t[0]), t[0].y0)):
        for g in groupes:
            if g[0] == volet(r) and r.y0 <= g[1].y1 + 30 and r.y1 >= g[1].y0 - 30:
                g[1] |= r
                g[2] += n
                break
        else:
            groupes.append([volet(r), fitz.Rect(r), n])
    res = []
    for _, R, n in groupes:
        if n < 3 or R.width < 150:
            continue
        pris, change = set(), True
        while change:
            change = False
            for l in lignes:
                if (id(l) in pris or l.genre != "texte" or l.x1 < R.x0 - 12 or l.x0 > R.x1 + 12
                        or RE_PAGE.match(l.texte)):
                    continue
                court = len(l.texte) <= 25 or l.taille <= corps * 0.92 or (l.gras > 0.6 and len(l.texte) <= 40)
                if court and l.y1 >= R.y0 - 20 and l.y0 <= R.y1 + 20:
                    R |= fitz.Rect(l.x0, l.y0, l.x1, l.y1)
                    pris.add(id(l))
                    change = True
        if sum(len(l.texte) > 45 for l in lignes if id(l) in pris) > 4:
            continue            # schéma surtout fait de phrases (listes encadrées) : mieux lu en texte sur un téléphone
        Z = fitz.Rect(R.x0 - 6, R.y0 - 6, R.x1 + 6, R.y1 + 6)
        for l in lignes:           # le texte voisin, gardé dans le fil, ne doit pas déborder dans l'image
            if id(l) in pris or l.genre != "texte" or l.x1 < Z.x0 or l.x0 > Z.x1:
                continue
            if R.y1 <= l.y0 < Z.y1:
                Z.y1 = l.y0 - 0.5
            elif Z.y0 < l.y1 <= R.y0:
                Z.y0 = l.y1 + 0.5
        res.append((Z, pris))
    return res


def lignes_fast(lt, tr):
    """Leçons FAST : fil d'Ariane de chaque page → intertitre de section ; cases « Nom / Date / Paraphé par »
    retirées avec leurs traits ; numéro de question posé à côté du texte, un peu plus haut : rattaché."""
    res = []
    champs = [l for l in lt if RE_CHAMP_FAST.match(l.texte)]
    tr = [t for t in tr if not any(abs(t.cy - c.y1) < 8 for c in champs)]
    for l in lt:
        t = l.texte
        if l in champs or re.fullmatch(r"Mémo\s*:", t):
            continue
        m = RE_FIL_FAST.match(t)
        if m:
            nom = m.group(1)
            nom = nom[0].upper() + nom[1:].lower()
            l = Ligne(l.page, (l.x0, l.y0, l.x1, l.y1), [(nom, True, False, l.taille * 1.3, l.couleur)])
        elif t.startswith("!!"):          # « !!Le mandat évangélique » : reste de la page web
            sp = list(l.spans)
            sp[0] = (sp[0][0].lstrip().lstrip("!"),) + tuple(sp[0][1:])
            l = Ligne(l.page, (l.x0, l.y0, l.x1, l.y1), sp)
        elif re.match(r"(?:Le Rédacteur|L’Éditeur|Caché en Christ)", t):
            l = Ligne(l.page, (l.x0, l.y0, l.x1, l.y1), [(s[0], False, True) + tuple(s[3:]) for s in l.spans])
        res.append(l)
    fusion = []
    for l in sorted(res, key=lambda l: (l.y0, l.x0)):
        m = next((x for x in fusion if RE_MARQUEUR_SEUL.match(x.texte) and l.x0 > x.x1 and 0 <= l.y0 - x.y0 < 9
                  and not any(y is not x and y.y0 >= x.y0 - 1 and y.x0 > x.x1 and y.x0 < l.x0 and y in fusion for y in fusion)), None)
        if m is not None and l.genre == "texte":
            fusion[fusion.index(m)] = Ligne(l.page, (m.x0, m.y0, l.x1, l.y1), list(m.spans) + [(" ",) + tuple(l.spans[0][1:])] + list(l.spans))
            continue
        fusion.append(l)
    return fusion, tr


def meme_ligne(lignes, coupures):
    """Mots d'une ligne justifiée lus comme des lignes séparées (grands espaces) : remis en une ligne."""
    def volet(l):
        return sum((l.x0 + l.x1) / 2 >= x for x in coupures)
    res = []
    for l in sorted(lignes, key=lambda l: (volet(l), round(l.y1), l.x0)):
        p = res[-1] if res else None
        if (p is not None and volet(p) == volet(l) and abs(p.y1 - l.y1) < 1.5 and abs(p.y0 - l.y0) < 2.5
                and l.x0 >= p.x1 - 1 and abs(p.taille - l.taille) < 1):
            res[-1] = Ligne(p.page, (p.x0, min(p.y0, l.y0), l.x1, max(p.y1, l.y1)),
                            list(p.spans) + [(" ",) + tuple(l.spans[0][1:])] + list(l.spans))
            continue
        res.append(l)
    return res


RE_ELISION_ESPACE = re.compile(r"\b([lLdDjJmMnNsStTcC]|[qQ]u|[jJ]usqu|[lL]orsqu|[pP]uisqu)’ (?=[A-Za-zÀ-ÿ])")


def numero_colle(l):
    """« 1.Pourquoi … » : espace rétabli après le numéro ; « ➢ 1) Comment … » : la puce devant le numéro est retirée.
    « l’ urgence » : l'espace après l'apostrophe est retiré."""
    l.spans = [(RE_ELISION_ESPACE.sub(r"\1’", s[0]),) + tuple(s[1:]) for s in l.spans]
    if l.spans and re.match(r"^[➢►▶➤→•]\s*\d{1,2}\)\s", l.texte):
        retire = False
        for k, s in enumerate(l.spans):
            t = s[0]
            if not retire:
                if not t.strip():
                    l.spans[k] = ("",) + tuple(s[1:])
                    continue
                t = re.sub(r"^\s*[➢►▶➤→•]", "", t, count=1)
                retire = True
            if retire:
                t2 = t.lstrip()
                l.spans[k] = (t2,) + tuple(s[1:])
                if t2:
                    break
    if not l.spans or not re.match(r"^\d{1,2}\.(?=[A-ZÀ-Ý«])", l.texte):
        return l
    s = l.spans[0]
    if re.match(r"^\s*\d{1,2}\.\s*$", s[0]):
        l.spans[0] = (s[0].rstrip() + " ",) + tuple(s[1:])
    else:
        l.spans[0] = (re.sub(r"^(\s*\d{1,2}\.)", r"\1 ", s[0], count=1),) + tuple(s[1:])
    return l


def traits(page, num, lignes):
    """Lignes horizontales tracées (lignes-réponses), hors soulignements du texte."""
    res = []
    W = page.rect.width
    for p in page.get_drawings():
        for it in p["items"]:
            if it[0] == "l":
                a, b = it[1], it[2]
                if abs(a.y - b.y) < 1.2 and abs(a.x - b.x) > 60:
                    res.append((min(a.x, b.x), a.y, max(a.x, b.x)))
            elif it[0] == "re":
                r = it[1]
                if r.height < 2.2 and r.width > 60:
                    res.append((r.x0, (r.y0 + r.y1) / 2, r.x1))
    out = []
    for x0, y, x1 in sorted(res, key=lambda t: (t[1], t[0])):
        if x1 - x0 > 0.92 * W:
            continue
        # soulignement : un texte juste au-dessus, sur la même largeur
        dessus = [l for l in lignes if -3 <= y - l.y1 < 4 and l.x0 < x1 and l.x1 > x0 and (min(l.x1, x1) - max(l.x0, x0)) > 0.5 * (x1 - x0)]
        if dessus:
            continue
        if out and abs(out[-1].y0 - y) < 1.5 and abs(out[-1].x0 - x0) < 2:
            continue
        out.append(Ligne(num, (x0, y - 0.5, x1, y + 0.5), genre="trait"))
    return out


def images(doc, page, num, compteur_xref, dossier, prefixe, nb_pages):
    res = []
    aire_page = page.rect.width * page.rect.height
    for info in page.get_image_info(xrefs=True):
        x = info.get("xref")
        r = fitz.Rect(info["bbox"]) & page.rect
        if not x or r.is_empty:
            continue
        aire = r.width * r.height
        if aire < 2600 or r.width < 40 or r.height < 40:
            continue
        if aire > 0.7 * aire_page:            # fond de page
            continue
        if max(r.width / r.height, r.height / r.width) > 7:   # bandeau décoratif
            continue
        if r.width / r.height > 2.2 and r.height < 90:          # logo en bandeau (en-tête)
            continue
        if nb_pages >= 3 and compteur_xref[x] >= max(3, 0.5 * nb_pages):   # logo répété
            continue
        res.append(Ligne(num, (r.x0, r.y0, r.x1, r.y1), genre="image"))
        res[-1].img = (x, r)
    return res


def texte_cellule(page, bbox):
    """Texte d'une case, mot par mot (les espaces sont gardés), lignes recollées pour suivre la largeur de l'écran."""
    if not bbox:
        return ""
    r = fitz.Rect(bbox)
    mots = [m for m in page.get_text("words", clip=r) if r.contains(fitz.Point((m[0] + m[2]) / 2, (m[1] + m[3]) / 2))]
    lignes = {}
    for m in sorted(mots, key=lambda m: (m[5], m[6], m[7])):
        lignes.setdefault((m[5], m[6]), []).append(m[4])
    texte = ""
    for mots_ligne in lignes.values():
        l = propre(" ".join(mots_ligne)).strip()
        if not l:
            continue
        if not texte:
            texte = l
        elif RE_PUCE.match(l) or RE_NUM.match(l):
            texte += "\n" + l                     # liste dans la case : garder le retour à la ligne
        elif texte.endswith("-") and l[:1].islower():
            texte = texte[:-1] + l                # mot coupé en fin de ligne
        else:
            texte += " " + l
    return texte


def tables(page, num, lignes):
    """Vrais tableaux (au moins 2 lignes et 2 colonnes, bordés) : gardés ensemble, rangée par rangée."""
    res = []
    try:
        trouves = page.find_tables(strategy="lines")
    except Exception:
        return res
    for t in trouves.tables:
        if t.row_count < 2 or t.col_count < 2:
            continue
        r = fitz.Rect(t.bbox)
        if r.width < 120 or r.height < 30:
            continue
        if r.width * r.height > 0.45 * page.rect.width * page.rect.height and t.row_count < 4:
            continue          # cadre de mise en page, pas un tableau (un vrai tableau a des rangées)
        cellules = [[texte_cellule(page, bb) for bb in rang.cells] for rang in t.rows]
        if sum(1 for rang in cellules for c in rang if c) < 3:
            continue
        if max(len(c) for rang in cellules for c in rang) > 400:
            continue          # cases remplies de texte courant : mise en page en colonnes
        L = Ligne(num, (r.x0, r.y0, r.x1, r.y1), genre="table")
        L.table = cellules
        res.append(L)
    return res


# ---------------------------------------------------------------- ordre de lecture

def gouttiere(lignes):
    """Cherche une séparation verticale entre colonnes. Rend (x, lignes qui la traversent) ou None."""
    txt = [l for l in lignes if l.genre != "trait"]
    if len(txt) < 4:
        return None
    xmin = min(l.x0 for l in txt); xmax = max(l.x1 for l in txt)
    largeur = xmax - xmin
    if largeur < 150:
        return None
    pas = 2.0
    n = int(largeur / pas) + 1
    couv = [0] * n
    for l in txt:
        a = int((l.x0 - xmin) / pas); b = int((l.x1 - xmin) / pas)
        for i in range(max(0, a), min(n, b + 1)):
            couv[i] += 1
    tol = max(1, int(0.12 * len(txt)))
    tol = min(tol, 3)
    meilleur = None
    i = 0
    while i < n:
        if couv[i] <= tol:
            j = i
            while j < n and couv[j] <= tol:
                j += 1
            # dans cette zone peu couverte : la plus large bande la moins traversée
            cmin = min(couv[i:j])
            k, best = i, (0, i)
            while k < j:
                if couv[k] == cmin:
                    d = k
                    while d < j and couv[d] == cmin:
                        d += 1
                    if d - k > best[0]:
                        best = (d - k, k)
                    k = d
                else:
                    k += 1
            g0 = xmin + best[1] * pas; g1 = g0 + best[0] * pas
            if (g1 - g0 >= (6 if cmin == 0 else 9) and g0 - xmin > 0.18 * largeur and xmax - g1 > 0.18 * largeur):
                x = (g0 + g1) / 2
                gauche = [l for l in txt if l.x1 <= x]
                droite = [l for l in txt if l.x0 >= x]
                travers = [l for l in txt if l.x0 < x < l.x1]
                if len(gauche) >= 2 and len(droite) >= 2:
                    ga = (min(l.y0 for l in gauche), max(l.y1 for l in gauche))
                    dr = (min(l.y0 for l in droite), max(l.y1 for l in droite))
                    recouv = min(ga[1], dr[1]) - max(ga[0], dr[0])
                    plus_petit = min(ga[1] - ga[0], dr[1] - dr[0]) or 1
                    if recouv > 0.3 * plus_petit:
                        score = (len(travers), -(g1 - g0))
                        travers = [l for l in txt if l.x0 < x < l.x1]
                        if meilleur is None or score < meilleur[0]:
                            meilleur = (score, x, travers)
            i = j
        else:
            i += 1
    if not meilleur:
        return None
    return meilleur[1], meilleur[2]


def ordonner(lignes, profondeur=0):
    if len(lignes) <= 1 or profondeur > 6:
        return sorted(lignes, key=lambda l: (round(l.y0), l.x0))
    g = gouttiere(lignes)
    if not g:
        return sorted(lignes, key=lambda l: (round(l.y0 / 2), l.x0))
    x, travers = g
    reste = [l for l in lignes if l not in travers]
    res = []
    bornes = sorted(travers, key=lambda l: l.y0)
    haut = -1e9
    for b in bornes + [None]:
        bas = b.y0 if b else 1e9
        bande = [l for l in reste if haut <= l.cy < bas]
        gauche = [l for l in bande if l.cy is not None and (l.x0 + l.x1) / 2 < x]
        droite = [l for l in bande if (l.x0 + l.x1) / 2 >= x]
        res += ordonner(gauche, profondeur + 1) + ordonner(droite, profondeur + 1)
        if b:
            res.append(b)
            haut = b.cy
    return res


# ---------------------------------------------------------------- document

def doublon_demi_page(lignes, W):
    """Pages paysage imprimées deux fois côte à côte (Explorateur) : on garde la moitié gauche."""
    g = [l for l in lignes if l.genre == "texte" and l.x1 <= W / 2 + 5]
    d = [l for l in lignes if l.genre == "texte" and l.x0 >= W / 2 - 5]
    if len(g) < 3 or len(d) < 3:
        return lignes
    tg = cle_texte(" ".join(l.texte for l in sorted(g, key=lambda l: (l.y0, l.x0))))
    td = cle_texte(" ".join(l.texte for l in sorted(d, key=lambda l: (l.y0, l.x0))))
    if difflib.SequenceMatcher(None, tg, td).ratio() > 0.85:
        return [l for l in lignes if l.x1 <= W / 2 + 5]
    return lignes


def entetes_pieds(pages_lignes, hauteurs):
    """Textes répétés en haut ou en bas des pages, et numéros de page."""
    compte = collections.Counter()
    nb = len(pages_lignes)
    for i, ls in enumerate(pages_lignes):
        H = hauteurs[i]
        vus = set()
        for l in ls:
            if l.genre == "texte" and (l.y1 < 0.09 * H or l.y0 > 0.91 * H):
                k = re.sub(r"\d+", "#", cle_texte(l.texte))
                if k not in vus:
                    compte[k] += 1
                    vus.add(k)
    a_retirer = {k for k, c in compte.items() if nb >= 2 and c >= max(2, 0.4 * nb)}
    credits = []
    res = []
    for i, ls in enumerate(pages_lignes):
        H = hauteurs[i]
        garde = []
        for l in ls:
            if l.genre == "texte":
                marge = l.y1 < 0.09 * H or l.y0 > 0.91 * H
                k = re.sub(r"\d+", "#", cle_texte(l.texte))
                if RE_PAGE.match(l.texte) and marge:
                    continue
                if re.match(r"^[\s\-–—]*\d+[\s\-–—]+\d+[\s\-–—]+\w{0,6}\s*$", l.texte) and marge:
                    continue
                if marge and k in a_retirer:
                    if ("©" in l.texte or "copyright" in k or "reprodu" in k or "autoris" in k) and l.texte not in credits:
                        credits.append(l.texte)
                    continue
            garde.append(l)
        res.append(garde)
    return res, credits


def encadres_lateraux(lignes, corps):
    """Citation en grands caractères posée à côté du texte courant : sortie du fil, gardée en un bloc."""
    txt = [l for l in lignes if l.genre == "texte"]
    cand = []
    for g in txt:
        if g.taille < 1.2 * corps or g.gras > 0.6 or len(g.texte) > 70:
            continue
        voisins = [b for b in txt if b is not g and b.taille < 1.1 * corps and b.y0 < g.y1 and b.y1 > g.y0]
        if voisins and all(b.x1 <= g.x0 + 3 or b.x0 >= g.x1 - 3 for b in voisins):
            cand.append(g)
    if len(cand) < 2:
        return lignes
    cand.sort(key=lambda l: l.y0)
    groupes = [[cand[0]]]
    for l in cand[1:]:
        d = groupes[-1][-1]
        if l.y0 - d.y1 < 1.6 * max(d.h, 1) and l.x0 < d.x1 and l.x1 > d.x0:
            groupes[-1].append(l)
        else:
            groupes.append([l])
    retires = set()
    nouveaux = []
    for gr in groupes:
        if len(gr) < 2:
            continue
        spans = []
        for k, l in enumerate(gr):
            if k:
                spans.append((" ", False, l.spans[0][2], l.spans[0][3], l.spans[0][4]))
            spans += list(l.spans)
        c = Ligne(gr[0].page, (min(l.x0 for l in gr), gr[0].y0, max(l.x1 for l in gr), gr[-1].y1), spans, genre="citation")
        nouveaux.append(c)
        retires.update(id(l) for l in gr)
    return [l for l in lignes if id(l) not in retires] + nouveaux


RE_CREDIT = re.compile(r"©|copyright|reprodu|autoris|tous droits|courriel|e-?mail|www\.|https?:|\btél|\bfax\b|imprimé|"
                       r"conference|division|union|po box|b\.?p\.? \d", re.I)


def bas_de_page(pages_lignes, hauteurs, corps, credits):
    """Mentions (droits, adresse, autorisation) en bas de la dernière page : rangées dans les crédits."""
    if not pages_lignes:
        return pages_lignes, credits
    H = hauteurs[-1]
    der = pages_lignes[-1]
    bas = [l for l in der if l.genre == "texte" and l.y0 > 0.8 * H]
    if bas and any(RE_CREDIT.search(l.texte) for l in bas):
        zone_y = min(l.y0 for l in bas if RE_CREDIT.search(l.texte)) - 4
        a_retirer = [l for l in bas if l.y0 >= zone_y and (RE_CREDIT.search(l.texte) or l.taille < corps * 0.95)]
        ordre = sorted(a_retirer, key=lambda l: (l.y0, l.x0))
        for x in sorted({l.x1 for l in a_retirer}):
            gauche = [l for l in a_retirer if l.x1 <= x + 1]
            droite = [l for l in a_retirer if l.x0 >= x + 4]
            if gauche and droite and len(gauche) + len(droite) == len(a_retirer):   # deux colonnes côte à côte
                ordre = sorted(gauche, key=lambda l: l.y0) + sorted(droite, key=lambda l: l.y0)
                break
        for l in ordre:
            if l.texte not in credits:
                credits.append(l.texte)
        pages_lignes[-1] = [l for l in der if l not in a_retirer]
    for i, ls in enumerate(pages_lignes):
        garde = []
        for l in ls:
            if l.genre == "texte" and ("©" in l.texte or RE_LICENCE.search(l.texte)) and l.taille <= corps and len(l.texte) < 200:
                if l.texte not in credits:
                    credits.append(l.texte)
                continue
            garde.append(l)
        pages_lignes[i] = garde
    return pages_lignes, credits


class Bloc:
    def __init__(self, genre, lignes=None):
        self.genre = genre       # p, titre, q, puce, num, lettre, traits, image, table
        self.lignes = lignes or []
        self.marque = None       # numéro de question / de liste
        self.nb_traits = 0
        self.niveau = 2
        self.img = None
        self.table = None
        self.etiquette = None
        self.fin_reponse = False
        self.label_apres = None

    @property
    def texte(self):
        return joindre_lignes(self.lignes)

    def __repr__(self):
        return f"[{self.genre}{' ' + str(self.marque) if self.marque else ''}] {self.texte[:70]}"


def joindre_lignes(lignes):
    morceaux = []
    for l in lignes:
        t = l.texte
        if not t:
            continue
        if morceaux:
            prec = morceaux[-1]
            if prec.endswith("­"):
                morceaux[-1] = prec[:-1]
                morceaux.append(t)
                continue
            m = re.search(r"(\w+)-$", prec)
            if m and re.match(r"^[a-zàâäéèêëîïôöùûüç]", t):
                suite = re.match(r"^[\w-]+", t).group(0)
                if suite.split("-")[0] in COMPOSES:
                    morceaux.append(t)          # mot composé : on garde le trait d'union
                else:
                    morceaux[-1] = prec[:-1]
                    morceaux.append(t)
                continue
            morceaux.append(" " + t)
        else:
            morceaux.append(t)
    t = re.sub(r"[ ]{2,}", " ", "".join(morceaux)).strip()
    return re.sub("\u00ad(?=\\S)", "-", t).replace("\u00ad", "")


def html_lignes(lignes):
    """Texte des lignes avec gras et italique, échappé."""
    parts = []
    for i, l in enumerate(lignes):
        for j, (t, g, it, _, _) in enumerate(l.spans):
            parts.append([t, g, it])
        if i < len(lignes) - 1:
            parts.append(["\n", False, False])
    # coupures de mots en fin de ligne
    texte = ""
    styles = []
    for t, g, it in parts:
        styles.append((len(texte), g, it))
        texte += t
    # recoller les lignes (mêmes règles que joindre_lignes) en gardant les styles par caractère
    car = []
    for idx, (debut, g, it) in enumerate(styles):
        fin = styles[idx + 1][0] if idx + 1 < len(styles) else len(texte)
        for c in texte[debut:fin]:
            car.append([c, g, it])
    s = "".join(c[0] for c in car)
    i = 0
    out = []
    while i < len(car):
        c = car[i][0]
        if c == "\n":
            avant = "".join(x[0] for x in out).rstrip()
            apres = s[i + 1:].lstrip()
            # enlever espaces de fin
            while out and out[-1][0] == " ":
                out.pop()
            j = i + 1
            while j < len(car) and car[j][0] == " ":
                j += 1
            if out and out[-1][0] == "­":
                out.pop()
            elif out and out[-1][0] == "-" and re.search(r"\w-$", avant) and re.match(r"^[a-zàâäéèêëîïôöùûüç]", apres):
                suite = re.match(r"^[\w-]+", apres).group(0).split("-")[0]
                if suite not in COMPOSES:
                    out.pop()
            else:
                out.append([" ", car[j][1] if j < len(car) else False, car[j][2] if j < len(car) else False])
            i = j
            continue
        if c == "\u00ad":
            if i + 1 < len(car) and car[i + 1][0] != "\n":
                out.append(["-", car[i][1], car[i][2]])
        else:
            out.append(car[i])
        i += 1
    # nettoyage : espaces multiples
    res = []
    g0 = it0 = False
    tampon = ""

    def vider():
        nonlocal tampon
        if not tampon:
            return
        t = html.escape(typo(tampon), quote=False)
        if g0 and tampon.strip():
            t = f"<strong>{t}</strong>"
        if it0 and tampon.strip():
            t = f"<em>{t}</em>"
        res.append(t)
        tampon = ""

    for c, g, it in out:
        if c == " " and tampon.endswith(" "):
            continue
        if (g, it) != (g0, it0) and c.strip():
            vider()
            g0, it0 = g, it
        tampon += c
    vider()
    h = "".join(res).strip()
    h = re.sub(r"</strong>(\s*)<strong>", r"\1", h)
    h = re.sub(r"</em>(\s*)<em>", r"\1", h)
    return h


RE_MARQUEUR_SEUL = re.compile(r"^\s*(?:\d{1,2}\s*[.)]|[a-hA-H]\s*[.)]|[" + re.escape(PUCES) + r"]|o)\s*$")


def fusionner_marqueurs(ordre):
    """Numéro ou puce seul sur sa ligne : collé au texte de l'élément, à sa droite."""
    res = []
    i = 0
    ordre = list(ordre)
    while i < len(ordre):
        l = ordre[i]
        if l.genre == "texte" and RE_MARQUEUR_SEUL.match(l.texte) and res:
            a = res[-1]
            if a.genre == "texte" and a.page == l.page and abs(a.y0 - l.y0) < 4 and a.x0 > l.x1 - 1 and not RE_MARQUEUR_SEUL.match(a.texte):
                marque = l.texte.strip()
                spans = [(marque + " ", l.spans[0][1], False, a.spans[0][3], l.spans[0][4])] + list(a.spans)
                res[-1] = Ligne(a.page, (l.x0, min(l.y0, a.y0), a.x1, max(l.y1, a.y1)), spans)
                i += 1
                continue
        if l.genre == "texte" and RE_MARQUEUR_SEUL.match(l.texte):
            for j in range(i + 1, min(i + 6, len(ordre))):
                n = ordre[j]
                if n.genre == "texte" and n.page == l.page and abs(n.y0 - l.y0) < 4 and n.x0 > l.x1 - 1:
                    marque = l.texte.strip()
                    spans = [(marque + " ", l.spans[0][1], False, n.spans[0][3], l.spans[0][4])] + list(n.spans)
                    l = Ligne(n.page, (l.x0, min(l.y0, n.y0), n.x1, max(l.y1, n.y1)), spans)
                    del ordre[j]
                    break
        res.append(l)
        i += 1
    return res


def construire_blocs(ordre, corps):
    """Regroupe les lignes en paragraphes, titres, questions, listes, traits, images, tableaux."""
    ordre = fusionner_marqueurs(ordre)
    blocs = []
    cour = None
    prec = None
    en_attente = []
    lettrine = None

    def fermer():
        nonlocal cour
        if cour and (cour.lignes or cour.genre in ("image", "table", "traits")):
            blocs.append(cour)
        cour = None
        while en_attente:
            c = Bloc("citation", [en_attente.pop(0)])
            blocs.append(c)

    for l in ordre:
        if l.genre == "citation":
            en_attente.append(l)
            continue
        if l.genre == "texte" and len(l.texte) == 1 and l.texte.isalpha() and l.taille >= 1.8 * corps:
            lettrine = l.texte
            continue
        if lettrine and l.genre == "texte":
            premier = l.spans[0]
            l = Ligne(l.page, (l.x0, l.y0, l.x1, l.y1), [(lettrine + premier[0].lstrip(),) + tuple(premier[1:])] + list(l.spans[1:]))
            lettrine = None
            fermer()
            prec = None
        if l.genre == "image":
            fermer()
            b = Bloc("image"); b.img = l.img; b.lignes = []
            blocs.append(b); prec = None
            continue
        if l.genre == "table":
            fermer()
            b = Bloc("table"); b.table = l.table
            blocs.append(b); prec = None
            continue
        if l.genre == "trait" or RE_TRAITS.match(l.texte or "x"):
            fermer()
            n = 1 if l.genre == "trait" else max(1, (l.texte.count("_") + l.texte.count(".")) // 60 + 1)
            if blocs and blocs[-1].genre == "traits":
                blocs[-1].nb_traits += n
            else:
                b = Bloc("traits"); b.nb_traits = n
                blocs.append(b)
            prec = None
            continue
        t = l.texte
        # soulignés à la fin d'une ligne de texte : « Qui …? ________ »
        m_tr = re.search(r"[_]{6,}[\s_]*$", t)
        nouveau = False
        if cour is None or prec is None:
            nouveau = True
        else:
            ecart = l.y0 - prec.y1
            haut = max(prec.h, l.h, 1)
            meme_col = l.page == prec.page and abs(l.x0 - prec.x0) < 0.6 * max(1, prec.x1 - prec.x0) and l.y0 >= prec.y0 - 1
            if l.page != prec.page or not meme_col:
                nouveau = True
            elif ecart > 0.65 * haut + 1.5:
                nouveau = True
            elif abs(l.taille - prec.taille) > 1.2:
                nouveau = True
            elif (l.gras > 0.8) != (prec.gras > 0.8) and (len(t) < 90 or len(prec.texte) < 90):
                nouveau = True
            elif RE_PUCE.match(t) or RE_NUM.match(t) or RE_LETTRE.match(t) or RE_QUESTION_MOT.match(t) or RE_COCHE.match(t):
                nouveau = True
            elif l.x0 - prec.x0 > 14 and prec.texte.endswith(FIN_PHRASE):
                nouveau = True       # alinéa
            elif (prec.texte.upper() == prec.texte and sum(c.isalpha() for c in prec.texte) >= 8
                  and t.upper() != t and not prec.texte.rstrip().endswith((",", "-", "–", "'", "’"))):
                nouveau = True       # ligne en capitales (intertitre) suivie du texte
        if nouveau:
            fermer()
            if RE_COCHE.match(t):
                genre = "coche"
            elif RE_QUESTION_MOT.match(t):
                genre = "num"
            elif RE_NUM.match(t):
                genre = "num"
            elif RE_LETTRE.match(t):
                genre = "lettre"
            elif RE_PUCE.match(t):
                genre = "puce"
            else:
                genre = "p"
            cour = Bloc(genre, [l])
        else:
            cour.lignes.append(l)
        prec = l
        if m_tr:
            fermer()
            b = Bloc("traits"); b.nb_traits = 1
            blocs.append(b)
            prec = None
    fermer()
    return blocs


def retirer_debut(ligne, n):
    """Retire les n premiers caractères (hors espaces de tête) du texte d'une ligne, en gardant les styles."""
    spans, reste, tete = [], n, True
    for s in ligne.spans:
        t = s[0]
        if tete:
            t = t.lstrip()
            if not t:
                continue
            tete = False
        if reste > 0:
            k = min(reste, len(t))
            t, reste = t[k:], reste - k
        if t:
            spans.append((t,) + tuple(s[1:]))
    ligne.spans = spans


def titre_connu(texte, titres_connus):
    """Le texte reprend le titre de l'étude ou le nom de la série (déjà affichés par le site)."""
    k = re.sub(r"^\d{1,3} ", "", cle_texte(texte))
    if not k or len(k) > 160:
        return False
    for tc in titres_connus:
        kt = cle_texte(tc)
        if kt and (k == kt or (len(k) > 6 and (k in kt or kt in k) and abs(len(k) - len(kt)) < 25)
                   or (len(k) >= 4 and (kt.startswith(k + " ") or kt.endswith(" " + k)))
                   or difflib.SequenceMatcher(None, k, kt).ratio() > 0.86):
            return True
    return False


def classer(blocs, corps, titres_connus, role, numerotees=False, marquees=None):
    """Titres, questions (numérotées ou finissant par ?), suites de paragraphes coupés par les colonnes."""
    # 1. titres
    for b in blocs:
        if b.genre not in ("p",) or not b.lignes:
            continue
        t = b.texte
        taille = max(l.taille for l in b.lignes)
        gras = sum(l.gras * len(l.texte) for l in b.lignes) / max(1, sum(len(l.texte) for l in b.lignes))
        court = len(t) <= 140 and len(b.lignes) <= 3
        majuscules = t.upper() == t and sum(c.isalpha() for c in t) >= 4
        fin = t.rstrip().endswith((".", ",", ";")) and not t.rstrip().endswith("...")
        if "?" in t and not majuscules and len(t) > 50:
            continue
        if court and not fin and (taille >= corps * 1.18 or (gras > 0.85 and (majuscules or taille >= corps * 1.04))
                                 or (majuscules and gras > 0.5) or (gras > 0.85 and len(t) < 70 and not t.endswith("?"))):
            b.genre = "titre"
            b.niveau = 2 if (taille >= corps * 1.12 or majuscules) else 3
            if t.rstrip().endswith(":") and len(t) <= 45 and taille < corps * 1.3:
                b.genre = "etiquette"
                b.etiquette = t.rstrip().rstrip(":").strip()
    # 2. titres du document déjà affichés par le site (titre de l'étude, nom de la série) : retirés en tête
    debut = [b for b in blocs if b.genre in ("titre", "p", "num") and b.lignes and b.lignes[0].page == 0][:8]
    debut = [b for k, b in enumerate(debut) if k < 3 or max(l.taille for l in b.lignes) >= corps * 1.15]
    for b in debut:
        if titre_connu(b.texte, titres_connus):
            b.genre = "retire"
            continue
        # « ÊTRE UN HOMME DE DIEU – LE BUT DU MARIAGE Trois composantes… » : le titre en capitales est retiré du début
        m = re.match(r"^([A-ZÀ-ÝŒÆ0-9][A-ZÀ-ÝŒÆ0-9 ’'«»:,.–-]{10,}?)\s+(?=[A-ZÀ-Ý][a-zà-ÿ])", b.texte)
        if m and len(m.group(1).split()) >= 3 and titre_connu(m.group(1), titres_connus):
            retirer_debut(b.lignes[0], m.end())
    blocs = [b for b in blocs if b.genre != "retire"]
    nettoyes = []
    for k, b in enumerate(blocs):
        if (b.genre == "traits" and b.nb_traits == 1 and nettoyes and nettoyes[-1].lignes and k + 1 < len(blocs)
                and blocs[k + 1].lignes and not nettoyes[-1].texte.endswith(FIN_PHRASE)
                and re.match(r"^[a-zàâäéèêëîïôöùûüç]", blocs[k + 1].texte)):
            continue
        nettoyes.append(b)
    blocs = nettoyes
    # 3. paragraphes coupés (colonne, page) : la suite commence par une minuscule
    res = []
    for b in blocs:
        suite_ref = (b.genre == "p" and b.lignes and re.match(r"^\d", b.texte) and res and res[-1].lignes
                     and re.search(r"(?:\(|\b(?:cf|voir|v|vv|p)\.?|[,;])\s*$", res[-1].texte))
        if b.genre == "p" and b.lignes and (re.match(r"^[a-zàâäéèêëîïôöùûüç(«]", b.texte) or suite_ref):
            cible = None
            if res and res[-1].genre in ("p", "num", "lettre", "puce") and res[-1].lignes:
                cible = res[-1]
            elif len(res) >= 2 and res[-1].genre in ("citation", "image") and res[-2].genre in ("p", "num", "lettre", "puce") and res[-2].lignes:
                cible = res[-2]
            if cible is not None and (suite_ref or not cible.texte.endswith(FIN_PHRASE)):
                cible.lignes += b.lignes
                continue
        res.append(b)
    blocs = res
    # 4. questions
    participant = role != "animateur"
    a_traits = sum(1 for b in blocs if b.genre == "traits") >= 2
    for i, b in enumerate(blocs):
        if b.genre not in ("p", "num") or not b.lignes:
            continue
        t = b.texte
        suivant = blocs[i + 1] if i + 1 < len(blocs) else None
        interrogatif = est_interrogatif(t)
        traits_apres = suivant is not None and suivant.genre == "traits" and (suivant.nb_traits >= 2 or interrogatif)
        if re.match(r"(?i)^\s*(la\s+)?semaine\s+prochaine", t):
            continue
        if marquees is not None:
            if b.genre == "p" and marquees.match(t):
                b.genre = "q"
                b.nb_traits = 0
            continue
        if b.genre == "num":
            m = RE_QUESTION_MOT.match(t) or RE_NUM.match(t)
            b.marque = m.group(1)
            corps_q = t[m.end():] if m else t
            if (traits_apres or interrogatif or (RE_CONSIGNE.match(corps_q) and len(t) < 400) or RE_QUESTION_MOT.match(t)
                    or (numerotees and "?" in corps_q[:250])):
                b.genre = "q"
            elif not participant and "?" in corps_q[:300]:
                b.genre = "q"        # guide de l'animateur : la réponse suit la question dans le même paragraphe
        elif traits_apres or (interrogatif and len(t) < 400 and not a_traits and not numerotees):
            b.genre = "q"
        if b.genre == "q":
            b.nb_traits = suivant.nb_traits if traits_apres else 0
            m_et = RE_ETIQUETTE_FIN.search(t)
            if m_et:
                b.label_apres = m_et.group(1)
    # 4 ter. « La Bible répond : » suivi de lignes : c'est la zone de réponse de la question au-dessus
    res, k = [], 0
    while k < len(blocs):
        b = blocs[k]
        m_seule = RE_ETIQUETTE_SEULE.fullmatch(b.texte) if (b.genre in ("q", "p") and b.lignes) else None
        if m_seule and (b.genre == "q" or (k + 1 < len(blocs) and blocs[k + 1].genre == "traits")):
            j = len(res) - 1
            while j >= 0 and res[j].genre == "traits":
                j -= 1
            if j >= 0 and res[j].genre == "q" and not res[j].label_apres:
                res[j].label_apres = m_seule.group(1)
                res[j].nb_traits = max(res[j].nb_traits, b.nb_traits,
                                       blocs[k + 1].nb_traits if k + 1 < len(blocs) and blocs[k + 1].genre == "traits" else 0)
                del res[j + 1:]                      # traits entre la question et l'étiquette : absorbés
                k += 1
                if k < len(blocs) and blocs[k].genre == "traits":
                    k += 1                           # les lignes de la réponse
                continue
            b.genre, b.etiquette = "etiquette", m_seule.group(1)
        res.append(b)
        k += 1
    blocs = res
    # 4 quater. glossaire « Agneau = Jésus/sacrifice » (séries NUMEROTEES) : lignes en gras, pas des intertitres
    if numerotees:
        for b in blocs:
            if b.genre == "titre" and b.lignes and " = " in b.texte:
                b.genre = "p"
    # 4 bis. titre courant répété en haut de la page suivante : un seul suffit
    res, dernier = [], None
    for b in blocs:
        if b.genre == "titre" and b.lignes:
            k = cle_texte(b.texte)
            if k and k == dernier:
                continue
            dernier = k
        res.append(b)
    blocs = res
    # 5. lignes de références seules (« Texte biblique – Marc 1:40 ») : rattachées à la question au-dessus
    res = []
    for b in blocs:
        if ((b.genre == "p" or (numerotees and b.genre == "titre" and res and res[-1].genre == "q"))
                and b.lignes and res and res[-1].genre in ("q", "p", "num") and res[-1].lignes):
            t = b.texte
            m = re.search(r"\s*R[ée]ponses?\s*:?\s*$", t)
            coeur = t[:m.start()] if m else t
            if coeur.strip() and refs_seules(coeur):
                res[-1].lignes += b.lignes
                res[-1].fin_reponse = bool(m)
                if m:
                    e = Bloc("etiquette"); e.etiquette = "Réponse"
                    res.append(e)
                continue
        res.append(b)
    return res


RE_EDITEUR = re.compile(r"(?i)©|copyright|www\.|https?://|courriel|e-?mail|@|adapté|actualisé|mise à jour|développé|"
                        r"tradu|éditions?\b|tous droits|version \d|\brue\b")


RE_DROITS = re.compile(r"(?i)©|copyright|www\.|courriel|tous droits|développé par|adapté par|traduit par|"
                       r"mise à jour\s*:|actualisé\s*:|\b\d+,? rue\b")


def couverture(blocs, credits, nb_pages, titres_connus):
    """Première page qui n'est qu'une couverture (titres, éditeur, droits) : son texte rejoint les mentions de fin.
    Puis, en tête de ce qui reste, le nom de la série répété et les lignes de droits sont retirés de même."""
    mentions, ids = [], set()
    p0 = [b for b in blocs if b.lignes and b.lignes[0].page == 0 and b.genre not in ("image", "traits")]
    if (nb_pages >= 3 and p0 and not any(b.genre in ("q", "num", "lettre", "puce", "coche", "table") for b in p0)
            and sum(len(b.texte) for b in p0) <= 700 and all(len(b.texte) <= 220 for b in p0)
            and any(RE_EDITEUR.search(b.texte) for b in p0)):
        ids = {id(b) for b in p0 if not (b.genre == "citation" and REF_TOUT.search(b.texte))}
        mentions = [b.texte for b in p0 if id(b) in ids]
    # en tête du document : nom de la série répété, lignes d'éditeur et de droits
    for b in blocs:
        if id(b) in ids or b.genre in ("image", "traits"):
            continue
        if (not b.lignes or b.lignes[0].page > (1 if ids else 0) or b.genre not in ("titre", "p", "etiquette")
                or len(b.texte) > 160):
            break
        if RE_DROITS.search(b.texte):
            mentions.append(b.texte)
            ids.add(id(b))
        elif ids and titre_connu(b.texte, titres_connus):
            ids.add(id(b))
        elif ids:
            break
    if not ids:
        return blocs, credits
    if os.environ.get("LECTURE_TRACE"):
        print("  couverture →", " | ".join(mentions)[:400])
    return [b for b in blocs if id(b) not in ids], mentions + list(credits)


RE_ETIQUETTE_SEULE = re.compile(r"\s*(La Bible répond|Réponses?|Ma réponse|Votre réponse)\s*:?\s*", re.I)
RE_ETIQUETTE_FIN = re.compile(r"\s*(La Bible répond|Réponses?|Ma réponse|Votre réponse|Notes?)\s*:\s*$")


RE_CONSIGNE = re.compile(r"(?i)^\s*(?:<[^>]+>)?\s*(?:décri|décrivez|expliquez|comparez|notez|citez|énumérez|enumerez|identifiez|"
                         r"trouvez|complétez|completez|résumez|resumez|indiquez|nommez|listez|relevez|lisez|écrivez|ecrivez|"
                         r"définissez|definissez|donnez|précisez|precisez|partagez|discutez|réfléchissez|reflechissez|"
                         r"racontez|soulignez|dites|montrez|cherchez|imaginez|pensez|choisissez)")


class _Refs:
    """Références bibliques, en toutes lettres (Jean 3:16) ou abrégées (Matt 11:27)."""
    @staticmethod
    def sub(repl, t):
        return REF_ABREGE.sub(repl, REF_ENTIER.sub(repl, t))

    @staticmethod
    def search(t):
        return REF_ENTIER.search(t) or REF_ABREGE.search(t)


REF_TOUT = _Refs()


def refs_seules(t):
    reste = re.sub(r"\([^)]*\)", " ", t)
    reste = REF_TOUT.sub(" ", reste)
    reste = re.sub(r"(?i)textes? bibliques?|lire|lisez|voir|cf\.?|\bet\b|versets?|\bv\.|\bp\.\s*\d+", " ", reste)
    return not re.search(r"[A-Za-zÀ-ÿ]{3,}", reste) and bool(REF_TOUT.search(t))


def est_interrogatif(t):
    """La phrase finit par une question (suivie au plus de références ou d'une parenthèse)."""
    if "?" not in t:
        return False
    apres = t[t.rindex("?") + 1:]
    if re.match(r"^\s*[»”\"]", apres):
        return False
    reste = re.sub(r"\([^)]*\)", " ", apres)
    reste = REF_TOUT.sub(" ", reste)
    reste = re.sub(r"(?i)textes? bibliques?|lire|lisez|voir|cf\.?|\bet\b|versets?|\bv\.", " ", reste)
    return len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", reste)) <= 3


RE_BLANC = re.compile(r"_{4,}|\.{8,}|…{3,}")


def rendre_tableau(entete, corps, participant, compteur):
    """Un tableau. Avec un en-tête et du texte dans les cases, ses rangées deviennent des cartes sur téléphone
    (classe « empile », étiquette de colonne en data-titre) ; une colonne « Code » vide se remplit (lec-code)."""
    cellule = lambda c: lier(html.escape(typo(c)).replace(chr(10), "<br>"))
    if not entete:
        return ('<div class="lec-table"><table>' + "".join("<tr>" + "".join(f"<td>{cellule(c)}</td>" for c in rang) + "</tr>"
                                                          for rang in corps) + "</table></div>")
    n = len(entete)
    corps = [(rang + [""] * n)[:n] for rang in corps]
    codes = {j for j, t in enumerate(entete) if t.lower() == "code" and not any(rang[j] for rang in corps)}
    empile = n <= 4 and max((len(c) for rang in corps for c in rang), default=0) >= 30
    h = [f'<div class="lec-table{" empile" if empile else ""}"><table>',
         "<tr>" + "".join(f"<td>{cellule(t)}</td>" for t in entete) + "</tr>"]
    for rang in corps:
        tds = []
        for j, c in enumerate(rang):
            titre = html.escape(typo(entete[j]), quote=True)
            if j in codes and participant:
                compteur[0] += 1
                autre = next((x for k, x in enumerate(rang) if k != j and x), "")
                tds.append(f'<td class="lec-code" data-titre="{titre}"><input class="lec-blanc lec-code-saisie" type="text" data-b="{compteur[0]}" '
                           f'size="2" maxlength="3" aria-label="{titre} : {html.escape(typo(autre)[:90], quote=True)}" autocomplete="off" autocapitalize="characters" '
                           f'spellcheck="false"></td>')
            else:
                tds.append(f'<td data-titre="{titre}">{cellule(c)}</td>')
        h.append("<tr>" + "".join(tds) + "</tr>")
    return "".join(h) + "</table></div>"


RE_BLANC_COURT = re.compile(r"_{2,}|\.{8,}|…{3,}")   # « ___ ________ » : un trait par mot (séries NUMEROTEES)
motif_blanc = [RE_BLANC]


def blancs(h, participant, compteur):
    if not participant:
        return h
    def champ(m):
        compteur[0] += 1
        n = compteur[0]
        largeur = min(14, max(5, len(m.group(0)) // 2))
        return (f'<input class="lec-blanc" type="text" data-b="{n}" size="{largeur}" '
                f'aria-label="Mot à compléter" autocomplete="off" spellcheck="false">')
    parts = re.split(r"(<[^>]+>)", h)
    return "".join(x if x.startswith("<") else motif_blanc[0].sub(champ, x) for x in parts)


RE_ROMAIN_EN_LIGNE = re.compile(r"\s(?:i{1,3}|iv|vi{0,3}|ix|x)\.\s+[«\"“A-ZÀ-Ý]")
ROMAINS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"]
RE_MARQUE = re.compile(r"(?:(?<=\s)|^)(?P<ouv><(?:strong|em)>)?((?:x{0,1}(?:ix|iv|v?i{0,3}))|[a-zA-Z]|\d{1,2})([.)])"
                       r"(?P<ferm></(?:strong|em)>)?\s+(?=(?:<[^>]+>)*[«\"“A-ZÀ-Ý])")


class PlanDetaille:
    """Document rédigé en plan détaillé, où plusieurs points se suivent sur une même ligne :
    chaque point est remis sur sa ligne, en retrait selon son niveau (A. › 1. › i. › a. › 1))."""
    NIVEAUX = {"maj": 1, "chiffre": 2, "romain": 3, "min": 4, "chiffre)": 5}

    def __init__(self):
        self.dernier = {}
        self.niveau = 1

    @staticmethod
    def detecter(blocs):
        n = sum(len(RE_ROMAIN_EN_LIGNE.findall(" " + b.texte)) for b in blocs if b.lignes and b.genre != "q")
        return PlanDetaille() if n >= 12 else None

    @staticmethod
    def genre_marque(m):
        v, sep = m.group(2), m.group(3)
        if v.isdigit():
            return ("chiffre)" if sep == ")" else "chiffre"), int(v)
        if v in ROMAINS:
            return "romain", ROMAINS.index(v) + 1
        if len(v) == 1 and v.isupper():
            return "maj", ord(v) - 64
        if len(v) == 1:
            return "min", ord(v) - 96
        return None, 0

    def accepte(self, genre, rang, debut, avant):
        if genre is None:
            return False
        if debut:
            return True
        if rang == self.dernier.get(genre, 0) + 1:
            return True
        return rang == 1 and bool(re.search(r"[.!?:;)»”]\s*$", avant))

    def noter(self, genre, rang):
        self.dernier[genre] = rang
        niv = self.NIVEAUX[genre]
        for g, n in self.NIVEAUX.items():          # un point de niveau supérieur relance la numérotation au-dessous
            if n > niv:
                self.dernier.pop(g, None)
        self.niveau = niv

    def rendre(self, h, genre_bloc, finir):
        morceaux, pos, courant, prefixe = [], 0, None, ""
        for m in RE_MARQUE.finditer(h):
            g, rang = self.genre_marque(m)
            debut = not re.sub(r"<[^>]+>", "", h[:m.start()]).strip()
            if not self.accepte(g, rang, debut, re.sub(r"<[^>]+>", "", h[pos:m.start()])):
                continue
            avant = prefixe + h[pos:m.start()]
            if m.group("ferm") and not m.group("ouv"):
                avant += m.group("ferm")           # la marque fermait un gras ouvert plus haut
            if avant.strip() or courant:
                morceaux.append((courant, avant))
            self.noter(g, rang)
            courant = (m.group(2) + m.group(3), self.NIVEAUX[g])
            prefixe = m.group("ouv") if (m.group("ouv") and not m.group("ferm")) else ""   # gras qui continue
            pos = m.end()
        morceaux.append((courant, prefixe + h[pos:]))
        res = []
        for marque, texte in morceaux:
            texte = texte.strip()
            if not texte:
                continue
            if marque:
                res.append(f'<p class="lec-plan n{marque[1]}"><b class="lec-marque">{marque[0]}</b> {finir(texte)}</p>')
            elif genre_bloc == "puce":
                texte = re.sub(r"^\s*(?:<(?:strong|em)>)?\s*(?:[" + re.escape(PUCES) + r"]|o(?= ))\s*", "", texte)
                res.append(f'<p class="lec-plan n{min(5, self.niveau + 1)}"><b class="lec-marque">–</b> {finir(texte)}</p>')
            else:
                res.append(f'<p class="lec-plan n{self.niveau}">{finir(texte)}</p>')
        return res


def rendu_html(blocs, f, dossier_img, doc, role, credits):
    plan_detaille = PlanDetaille.detecter(blocs)
    compteur_blancs = [0]
    out = []
    nq = 0
    tableau_prec = None
    sections = 0
    i = 0
    liste = None   # (balise, items)
    participant = role != "animateur"

    def fermer_liste():
        nonlocal liste
        if liste:
            balise, items = liste
            if balise == "coches":
                out.append('<ul class="lec-coches">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            elif balise in ("ol-a", "ol-A"):
                out.append(f'<ol class="lec-liste" type="{balise[-1]}">' + "".join(items) + "</ol>")
            elif balise == "ol":
                out.append('<ol class="lec-liste">' + "".join(items) + "</ol>")
            else:
                out.append(f'<{balise} class="lec-liste">' + "".join(f"<li>{x}</li>" for x in items) + f"</{balise}>")
            liste = None

    n_img = 0
    while i < len(blocs):
        b = blocs[i]
        g = b.genre
        if g == "coche":
            h = html_lignes(b.lignes)
            h = re.sub(r"^\s*(?:<(?:strong|em)>)?\s*(?:\[\s?\]|☐|□|❑|❒|\uf06f|\uf0a8|\uf071)\s*", "", h)
            if liste and liste[0] != "coches":
                fermer_liste()
            if not liste:
                liste = ("coches", [])
            compteur_blancs[0] += 1
            n = compteur_blancs[0]
            liste[1].append(f'<label><input type="checkbox" data-c="{n}"><span>{lier(h)}</span></label>' if participant else lier(h))
            i += 1
            continue
        if g in ("puce", "lettre") or (g == "num" and not b.genre == "q"):
            h = html_lignes(b.lignes)
            if plan_detaille:
                fermer_liste()
                out.extend(plan_detaille.rendre(h, g, lambda x: lier(blancs(x, participant, compteur_blancs))))
                i += 1
                continue
            valeur = None
            if g == "puce":
                h = re.sub(r"^\s*(?:<(?:strong|em)>)?\s*(?:[" + re.escape(PUCES) + r"]|o(?= ))\s*", "", h)
                balise = "ul"
            else:
                m_v = re.match(r"^\s*(?:<(?:strong|em)>)?\s*(\d{1,2}|[a-hA-H])\s*[.)]\s*", h)
                if m_v:
                    v = m_v.group(1)
                    valeur = int(v) if v.isdigit() else ord(v.lower()) - 96
                    h = h[:m_v.start(1)] + h[m_v.end():] if h[:m_v.start(1)].strip() else h[m_v.end():]
                balise = "ol" if g != "lettre" else ("ol-A" if m_v and m_v.group(1).isupper() else "ol-a")
            if liste and liste[0] != balise:
                fermer_liste()
            if not liste:
                liste = (balise, [])
            contenu = lier(blancs(h, participant, compteur_blancs))
            if balise == "ul":
                liste[1].append(contenu)
            else:
                liste[1].append(f'<li value="{valeur}">{contenu}</li>' if valeur else f"<li>{contenu}</li>")
            i += 1
            continue
        fermer_liste()
        if g == "titre":
            sections += 1
            niv = b.niveau
            out.append(f'<h{niv} id="s{sections}">{lier(html_lignes(b.lignes))}</h{niv}>')
        elif g == "p" and plan_detaille:
            out.extend(plan_detaille.rendre(html_lignes(b.lignes), g, lambda x: lier(blancs(x, participant, compteur_blancs))))
        elif g == "p":
            out.append(f"<p>{lier(blancs(html_lignes(b.lignes), participant, compteur_blancs))}</p>")
        elif g == "q":
            nq += 1
            h = html_lignes(b.lignes)
            num = b.marque
            m_lab = re.match(r"^\s*(?:<strong>)?\s*([^<:?]{2,60}?)\s*:\s*(?:</strong>)?\s*(?:<strong>)?\s*(\d{1,2})\s*[.)]\s+", h)
            if not num and m_lab:
                sections += 1
                out.append(f'<h3 id="s{sections}">{m_lab.group(1).strip()}</h3>')
                num = m_lab.group(2)
                h = h[m_lab.end():]
                if h.startswith("</strong>"):
                    h = h[len("</strong>"):]
                elif "</strong>" in h[:200] and "<strong>" not in h[:h.index("</strong>")]:
                    h = "<strong>" + h
            if num:
                # le numéro est dans la pastille : retiré du texte, styles gardés (les balises vides partent ensuite)
                m_n = re.match(r"^\s*((?:<(?:strong|em)>\s*)*)(?:(?:Question|Q)\s*)?\d{1,2}\s*[.):–-]?\s*", h, flags=re.I)
                if m_n:
                    h = m_n.group(1) + h[m_n.end():].lstrip()
            h = re.sub(r"\s*_{4,}[\s_]*$", "", h)
            if b.fin_reponse:
                h = re.sub(r"\s*(?:<strong>)?\s*R[ée]ponses?\s*:?\s*(?:</strong>)?\s*$", "", h)
            if b.label_apres:
                h = re.sub(r"\s*(?:<strong>)?\s*" + re.escape(b.label_apres) + r"\s*:?\s*(?:</strong>)?\s*$", "", h)
            badge = f'<span class="lec-q-num" aria-hidden="true">{html.escape(num)}</span>' if num else '<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>'
            lignes = b.nb_traits
            zone = ""
            # texte à trous : la question se remplit dans ses blancs ou dans ceux du verset qui la suit
            a_trous = f.split("/")[0] in NUMEROTEES and not lignes and (
                RE_BLANC.search(b.texte) or (i + 1 < len(blocs) and blocs[i + 1].genre == "p" and blocs[i + 1].lignes
                                             and RE_BLANC.search(blocs[i + 1].texte)))
            if (participant or lignes) and not a_trous:
                rangs = min(12, max(2, lignes or 3))
                etiq = (f'<label class="lec-rep-titre" for="q{nq}">{html.escape(b.label_apres)}</label>' if b.label_apres
                        else f'<label class="lec-cache" for="q{nq}">Votre réponse</label>')
                zone = etiq + f'<textarea id="q{nq}" data-q="{nq}" rows="{rangs}" placeholder="Votre réponse"></textarea>'
            out.append(f'<div class="lec-q">{badge}<div class="lec-q-corps"><p>{lier(blancs(h, participant, compteur_blancs))}</p>{zone}</div></div>')
            if b.label_apres and not zone:
                out.append(f'<p class="lec-etiquette">{html.escape(b.label_apres)}</p>')
            if i + 1 < len(blocs) and blocs[i + 1].genre == "traits":
                i += 1
        elif g == "citation":
            out.append(f'<blockquote class="lec-citation"><p>{lier(html_lignes(b.lignes))}</p></blockquote>')
        elif g == "etiquette":
            out.append(f'<p class="lec-etiquette">{html.escape(b.etiquette)}</p>')
        elif g == "traits":
            if b.nb_traits >= 2 and participant:
                nq += 1
                rangs = min(12, b.nb_traits)
                out.append(f'<div class="lec-q lec-q-libre"><div class="lec-q-corps"><label class="lec-cache" for="q{nq}">Vos notes</label>'
                           f'<textarea id="q{nq}" data-q="{nq}" rows="{rangs}" placeholder="Vos notes"></textarea></div></div>')
        elif g == "image":
            x, r = b.img
            n_img += 1
            nom = enregistrer_image(doc, x, dossier_img, n_img) if x else enregistrer_zone(doc, *r, dossier_img, n_img)
            if nom:
                w, hh = nom[1]
                classe = "lec-img gravure" if nom[0] == "gravure.webp" else "lec-img"
                out.append(f'<figure class="{classe}"><img src="lecture/{f}/{nom[0]}" alt="" width="{w}" height="{hh}" loading="lazy" decoding="async"></figure>')
        elif g == "table":
            rangs = [[(c or "").strip() for c in rang] for rang in b.table]
            entete = rangs[0] if (len(rangs) >= 3 and all(rangs[0]) and max(len(c) for c in rangs[0]) <= 40) else None
            # la suite d'un tableau sur la page suivante (même en-tête) : réunie au tableau précédent
            if entete and tableau_prec and tableau_prec["pos"] == len(out) - 1 and tableau_prec["entete"] == entete:
                tableau_prec["corps"].extend(rangs[1:])
                out[-1] = rendre_tableau(tableau_prec["entete"], tableau_prec["corps"], participant, compteur_blancs)
            else:
                out.append(rendre_tableau(entete, rangs[1:] if entete else rangs, participant, compteur_blancs))
                tableau_prec = {"pos": len(out) - 1, "entete": entete, "corps": rangs[1:] if entete else rangs}
        i += 1
    fermer_liste()
    # images côte à côte : regroupées en galerie
    texte = "\n".join(out)
    texte = re.sub(r'((?:<figure class="lec-img">.*?</figure>\n){2,})',
                   lambda m: '<div class="lec-galerie">' + m.group(1).replace("\n", "") + "</div>\n", texte)
    if credits:
        texte += "\n" + '<p class="lec-credits">' + "<br>".join(html.escape(typo(c)) for c in credits) + "</p>"
    return texte, nq, sections


# logos d'éditeur, reconnus à leur empreinte visuelle : ce ne sont pas des illustrations
LOGOS = {
    0xe0a0f069e0f070b0: "FAST (lettres en colonne, leçons FAST)",
    0x344c1e963368070f: "Gateway Adventist Centre (carré orange)",
    0x1080a0a8a8929600: "Gateway Adventist Centre (bandeau)",
}


def empreinte(im):
    """Empreinte visuelle sur 64 bits (différences de luminosité sur une vignette 9 × 8)."""
    px = im.convert("L").resize((9, 8), Image.LANCZOS).tobytes()
    h = 0
    for y in range(8):
        for x in range(8):
            h = (h << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
    return h


def est_logo(im):
    h = empreinte(im)
    return any(bin(h ^ l).count("1") <= 6 for l in LOGOS)


# Historacles : le dessin du dépliant n'a que 187 pixels de large ; on prend sa version agrandie (outils/images/historacles.py)
GRAVURES = Path(__file__).resolve().parents[1] / "images" / "historacles"


def recoller(texte):
    """La gravure d'Historacles tombe parfois au milieu d'une phrase : on recolle la phrase, le dessin passe après."""
    return re.sub(r'([^.!?»):;…>])</p>\n(<figure class="lec-img gravure">.*?</figure>)\n<p>(.*?)</p>', r'\1 \3</p>\n\2', texte, flags=re.S)


def enregistrer_image(doc, xref, dossier, n):
    try:
        pix = fitz.Pixmap(doc, xref)
        info = doc.extract_image(xref)
        smask = info.get("smask") if info else 0
        if smask:
            try:
                pix = fitz.Pixmap(pix, fitz.Pixmap(doc, smask))
            except Exception:
                pass
        if pix.colorspace and pix.colorspace.n not in (1, 3):
            pix = fitz.Pixmap(fitz.csRGB, pix)
        mode = "RGBA" if pix.alpha else ("L" if pix.n == 1 else "RGB")
        im = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
    except Exception:
        return None
    if im.width < 60 or im.height < 60:
        return None
    im.thumbnail((900, 900))
    if est_logo(im):
        return None
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"img-{n}.webp"
    grande = GRAVURES / f"{dossier.name[:2]}.webp"
    if n == 1 and dossier.parent.name == "historacles" and grande.exists():
        im, nom = Image.open(grande).convert("L").convert("RGB"), "gravure.webp"
    im.save(dossier / nom, "WEBP", quality=72, method=6)
    return nom, (im.width, im.height)


def enregistrer_zone(doc, page, zone, dossier, n):
    """Schéma tracé : la zone de la page, rendue en image (texte des étiquettes compris)."""
    pix = doc[page].get_pixmap(dpi=200, clip=zone)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.thumbnail((1100, 1100))
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"img-{n}.webp"
    im.save(dossier / nom, "WEBP", quality=80, method=6)
    return nom, (im.width, im.height)


# ---------------------------------------------------------------- un document

def convertir(f, titres_connus, role, ecrire=True, plan=False):
    chemin = DOCS / f"{f}.pdf"
    motif_blanc[0] = RE_BLANC_COURT if f.split("/")[0] in NUMEROTEES else RE_BLANC
    doc = fitz.open(chemin)
    nb = doc.page_count
    # pas de texte dans le PDF (pages numérisées) : reconnaissance des caractères, si les pages sont peu nombreuses
    ocr = sum(len(p.get_text().strip()) for p in doc) < 200 and nb <= 6
    compteur = collections.Counter()
    for p in doc:
        for info in p.get_image_info(xrefs=True):
            if info.get("xref"):
                compteur[info["xref"]] += 1
    dossier_img = SORTIE / f
    pages_lignes, hauteurs, tailles = [], [], collections.Counter()
    for num, page in enumerate(doc):
        W = page.rect.width
        nv = VOLETS.get(f.split("/")[0], 1) if W > page.rect.height else 1
        coupures = [W * k / nv for k in range(1, nv)]
        numerotees = f.split("/")[0] in NUMEROTEES
        lt = lignes_texte(page, num, ocr, coupures, ecarts=not numerotees)
        if nv > 1:
            lt = [l for l in lt if not RE_CODE_VOLET.match(l.texte)]
        if numerotees:
            lt = [numero_colle(l) for l in meme_ligne(lt, coupures)]
        tb = tables(page, num, lt)
        if tb:
            dedans = lambda l: any(t.x0 - 2 <= (l.x0 + l.x1) / 2 <= t.x1 + 2 and t.y0 - 2 <= l.cy <= t.y1 + 2 for t in tb)
            lt = [l for l in lt if not dedans(l)]
        tr = traits(page, num, lt)
        if f.startswith("fast-"):
            lt, tr = lignes_fast(lt, tr)
        if tb:
            tr = [t for t in tr if not any(x.x0 - 2 <= t.x0 and t.x1 <= x.x1 + 2 and x.y0 - 2 <= t.y0 <= x.y1 + 2 for x in tb)]
        im = [] if ocr else images(doc, page, num, compteur, dossier_img, f, nb)
        if nv > 1:      # fonds d'encadrés (texture grise sous le texte) : pas des illustrations
            im = [i for i in im if sum(i.x0 <= (l.x0 + l.x1) / 2 <= i.x1 and i.y0 <= l.cy <= i.y1 for l in lt) < 2]
            # cadre d'une illustration, filet au-dessus des mentions de droits : pas des lignes-réponses
            tr = [t for t in tr
                  if not any(i.x0 - 8 <= t.x0 and t.x1 <= i.x1 + 8 and i.y0 - 6 <= t.y0 <= i.y1 + 6 for i in im)
                  and not any("©" in l.texte and 0 <= l.y0 - t.y1 < 40 and l.x0 < t.x1 and l.x1 > t.x0 for l in lt)]
        if nv > 1:
            for zone, pris in schemas(page, lt, coupures, im, corps_page(lt)):
                for t in [t for t in tb if t.x1 > zone.x0 and t.x0 < zone.x1 and t.y1 >= zone.y0 - 20 and t.y0 <= zone.y1 + 20]:
                    zone |= fitz.Rect(t.x0, t.y0, t.x1, t.y1)      # tableau qui fait partie du schéma (calcul)
                    tb.remove(t)
                lt = [l for l in lt if id(l) not in pris]
                tr = [t for t in tr if not zone.intersects(fitz.Rect(t.x0, t.y0 - 1, t.x1, t.y1 + 1))]
                im = [i for i in im if not zone.intersects(fitz.Rect(i.x0, i.y0, i.x1, i.y1))]
                fig = Ligne(num, (zone.x0, zone.y0, zone.x1, zone.y1), genre="image")
                fig.img = (None, (num, zone))
                im.append(fig)
        tout = lt + tr + im + tb
        if nv > 1:
            for k in range(nv):
                volet = [l for l in tout if sum((l.x0 + l.x1) / 2 >= x for x in coupures) == k]
                for l in volet:
                    l.page = len(pages_lignes)
                pages_lignes.append(volet)
                hauteurs.append(page.rect.height)
        else:
            if page.rect.width > page.rect.height:
                tout = doublon_demi_page(tout, page.rect.width)
            for l in tout:
                l.page = len(pages_lignes)
            pages_lignes.append(tout)
            hauteurs.append(page.rect.height)
        for l in lt:
            for s in l.spans:
                if s[0].strip():
                    tailles[round(s[3])] += len(s[0].strip())
    texte_total = sum(tailles.values())
    if texte_total < 200:
        return None
    corps = tailles.most_common(1)[0][0] if tailles else 11
    pages_lignes = [encadres_lateraux(ls, corps) for ls in pages_lignes]
    pages_lignes, credits = entetes_pieds(pages_lignes, hauteurs)
    pages_lignes, credits = bas_de_page(pages_lignes, hauteurs, corps, credits)
    ordre = []
    for ls in pages_lignes:
        ordre += ordonner(ls)
    blocs = construire_blocs(ordre, corps)
    blocs = classer(blocs, corps, titres_connus, role, numerotees=f.split("/")[0] in NUMEROTEES,
                    marquees=QUESTIONS_MARQUEES.get(f.split("/")[0]))
    blocs, credits = couverture(blocs, credits, nb, titres_connus)
    if plan:
        for b in blocs:
            print(f"{b.genre:6s} {('#' + str(b.marque)) if b.marque else '':4s} {('[' + str(b.nb_traits) + ']') if b.nb_traits else '':4s} {b.texte[:110]!r}" if b.lignes else f"{b.genre:6s} {b.nb_traits or ''}")
        return None
    if ecrire and dossier_img.exists():
        for vieux in dossier_img.glob("img-*.webp"):
            vieux.unlink()
    h, nq, ns = rendu_html(blocs, f, dossier_img, doc, role, credits)
    h = retoucher(f, recoller(corriger_references(h, f)))
    h, traduits = traduire(f, h)
    if traduits:
        print(f"  {traduits} retouche(s) de traduction")
    h, nq, _ = reprendre(f, h)                # intertitres, quiz, cadres des questions… (reprises.py)
    ns = len(re.findall(r"<h[23]\b", h))
    if ecrire:
        sortie = SORTIE / f"{f}.html"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(h + "\n", encoding="utf-8")
    return {"q": nq, "s": ns, "o": len(h.encode())}


def catalogue():
    src = (RACINE / "donnees" / "bibliotheque.js").read_text(encoding="utf-8")
    data = json.loads(src[src.index("{"):src.rindex("}") + 1])
    res = []
    for s in data["series"]:
        for l in s["lecons"]:
            for d in l["docs"]:
                res.append((s, l, d))
            for j in l.get("jours", []):  # leçons du jour : leur titre et « Semaine 4 — Jour 1 » comptent comme titres connus
                tete = f"Semaine {l['num']} — {j['nom']}"
                livre = (j.get("titre") or "").replace(" (1re partie)", ", première partie").replace(" (2e partie)", ", deuxième partie")
                for d in j["docs"]:
                    res.append((s, dict(l, titre=j.get("titre") or j["nom"], autres_titres=[tete] + ([f"{tete} : {livre}"] if livre else [])), d))
        for d in s["ressources"]:
            res.append((s, None, d))
    return res


# retouches du texte rendu, par document : (texte produit, texte voulu)
RETOUCHES = {
    "homme-de-dieu/04-etablir-les-regles-causes-et-consequences": [
        # phrase coupée dans le PDF, et case à cocher absente de sa police (espaces insécables autour des guillemets)
        ("Dans le tableau ci-dessous, quelle «\u00a0cause\u00a0»…</li>",
         "Dans le tableau ci-dessous, notez dans la colonne «\u00a0Code\u00a0» ce que chaque «\u00a0cause\u00a0» est pour vous\u00a0:</li>"),
        ("<li>Nouveau concept pour vous (cochez «\u00a0N\u00a0»)</li><li>Difficultés pour vous (cochez «\u00a0S\u00a0»)</li>"
         "<li>Acceptable pour vous (cochez «\u00a0»)</li>",
         "<li>un concept nouveau\u00a0: notez «\u00a0N\u00a0»\u00a0;</li><li>une difficulté\u00a0: notez «\u00a0S\u00a0»\u00a0;</li>"
         "<li>acceptable, déjà vécu\u00a0: notez «\u00a0✓\u00a0».</li>"),
    ],
}


def retoucher(f, texte):
    for avant, apres in RETOUCHES.get(f, []):
        if avant not in texte:
            print("RETOUCHE NON TROUVÉE", f, avant[:60])
        texte = texte.replace(avant, apres)
    return texte


# Traductions retouchées dans la version lecture (le PDF du Drive reste tel quel) : calques de l’anglais, phrases
# incorrectes, mots qui changent d’un endroit à l’autre. Par série (« excellence/ ») ou par document ; chaque paire
# est cherchée sans tenir compte du type d’apostrophe, des espaces insécables ni de la casse (un titre en capitales
# reste en capitales). Une paire absente d’un document est normale (animateur et participant ne disent pas
# toujours la même phrase) ; `--plan` n’en tient pas compte.
TRADUCTIONS = {
    # étude du pasteur (son propre document Word) : tournure signalée par un lecteur le 21 déc. 2026
    "historacles/a-les-sept-derniers-fleaux-avant-le-retour-de-christ": [
        ("ce trust mauvais qui a employé un boycottage économique", "cette coalition malfaisante qui a eu recours au boycott économique"),
    ],
    "enfants/": [
        ("courons avec patience le défi d'élever des enfants qui nous est proposé", "courons avec persévérance la course qui nous est proposée : élever nos enfants"),
    ],
    "fast-tactiques-d-equipe/couverture-du-livret": [
        ("Team Tactics", "Tactiques d'équipe"),
        ("is the third part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "est la troisième des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("Course Content", "Contenu du cours"),
        ("Please visit us online for extensive supplemental resources including week by week teaching tips, promotional materials, quizzes, exams, certificates, memorization tools, and much more. Just go to WWW.FAST.ST.", "Vous trouverez en ligne de nombreuses ressources complémentaires : conseils d'animation semaine par semaine, supports de promotion, quiz, examens, certificats, outils de mémorisation et bien plus encore. Rendez-vous sur WWW.FAST.ST."),
                ("All rights reserved.", "tous droits réservés."),
        ("For more information, go to WWW.FAST.ST", "Pour plus d'informations, visitez WWW.FAST.ST"),
        ("It focuses in on the skills of discipleship, giving you nuts and bolts suggestions for how to study the Bible, pray, grow in obedience, share your faith, and more.", "Il se concentre sur les savoir-faire du disciple et vous donne des conseils très concrets pour étudier la Bible, prier, grandir dans l'obéissance, partager votre foi, et plus encore."),
        ("It includes weekly objectives, nine Bible searches, assigned memory verses for each study, illustrations, and many helpful practical suggestions.", "Il comprend des objectifs hebdomadaires, neuf recherches bibliques, des versets à mémoriser pour chaque étude, des illustrations et de nombreux conseils pratiques."),
        ("This course consists of nine weeks of instruction.", "Ce cours s'étend sur neuf semaines."),
        ("FAST Team Tactics is the third part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "Tactiques d'équipe FAST est la troisième des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("Plus you will learn the master strategy behind the great commission, and how you can be a part!", "Vous découvrirez aussi la grande stratégie qui se cache derrière le mandat évangélique, et comment y prendre part !"),
        ("The Need of the Hour", "Un urgent besoin"),
        ("House to House", "Une stratégie gagnante"),
        ("Building Blocks", "Des matériaux de construction"),
        ("Highways and Byways", "Le moteur de l'évangélisation"),
        ("The Word of Life", "La Parole de vie"),
        ("The Valley of Decision", "Œuvrer pour les âmes perdues"),
        ("Preserving the Harvest", "Le lancement"),
        ("The Call to Leadership", "L'appel au leadership"),
        ("Finishing the Work", "Vision du monde"),
    ],
    "fast-kit-de-survie/couverture-du-livret": [
        ("The FAST", "Le"),
        ("Survival Kit", "Kit de survie FAST"),
        ("is the first part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "est la première des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("Course Content", "Contenu du cours"),
        ("Please visit us online for extensive supplemental resources including week by week teaching tips, promotional materials, quizzes, exams, certificates, memorization tools, and much more. Just go to WWW.FAST.ST.", "Vous trouverez en ligne de nombreuses ressources complémentaires : conseils d'animation semaine par semaine, supports de promotion, quiz, examens, certificats, outils de mémorisation et bien plus encore. Rendez-vous sur WWW.FAST.ST."),
                ("All rights reserved.", "tous droits réservés."),
        ("For more information, go to WWW.FAST.ST", "Pour plus d'informations, visitez WWW.FAST.ST"),
        ("It focuses in on the skills of discipleship, giving you nuts and bolts suggestions for how to study the Bible, pray, grow in obedience, share your faith, and more.", "Il se concentre sur les savoir-faire du disciple et vous donne des conseils très concrets pour étudier la Bible, prier, grandir dans l'obéissance, partager votre foi, et plus encore."),
        ("It includes weekly objectives, nine Bible searches, assigned memory verses for each study, illustrations, and many helpful practical suggestions.", "Il comprend des objectifs hebdomadaires, neuf recherches bibliques, des versets à mémoriser pour chaque étude, des illustrations et de nombreux conseils pratiques."),
        ("This course consists of nine weeks of instruction.", "Ce cours s'étend sur neuf semaines."),
        ("The FAST Survival Kit is the first part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "Le Kit de survie FAST est la première des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("It gives you all the keys you need to begin memorizing Scripture effectively.", "Il vous donne toutes les clés pour commencer à mémoriser l'Écriture efficacement."),
        ("You will learn how to memorize word-perfect, ensure longterm retention, meditate, apply, remember references and more.", "Vous apprendrez à mémoriser au mot près, à retenir à long terme, à méditer, à mettre en pratique, à vous souvenir des références, et plus encore."),
        ("This course consists of five weeks of instruction.", "Ce cours s'étend sur cinq semaines."),
        ("It includes weekly objectives, five Bible searches, assigned memory verses, and two memory keys for each study.", "Il comprend des objectifs hebdomadaires, cinq recherches bibliques, des versets à mémoriser et deux clés de mémorisation pour chaque étude."),
        ("Amazing Grace", "Grâce sublime"),
        ("Looking to Jesus", "Regarder à Jésus"),
        ("Tackling Temptation", "Tacler la tentation"),
        ("The Road Ahead", "Connaître la volonté de Dieu"),
        ("Fellowship of Faith", "Communion fraternelle"),
    ],
    "fast-formation-de-base/couverture-du-livret": [
        ("Basic Training", "Formation de base"),
        ("is the second part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "est la deuxième des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("Course Content", "Contenu du cours"),
        ("Please visit us online for extensive supplemental resources including week by week teaching tips, promotional materials, quizzes, exams, certificates, memorization tools, and much more. Just go to WWW.FAST.ST.", "Vous trouverez en ligne de nombreuses ressources complémentaires : conseils d'animation semaine par semaine, supports de promotion, quiz, examens, certificats, outils de mémorisation et bien plus encore. Rendez-vous sur WWW.FAST.ST."),
                ("All rights reserved.", "tous droits réservés."),
        ("For more information, go to WWW.FAST.ST", "Pour plus d'informations, visitez WWW.FAST.ST"),
        ("It focuses in on the skills of discipleship, giving you nuts and bolts suggestions for how to study the Bible, pray, grow in obedience, share your faith, and more.", "Il se concentre sur les savoir-faire du disciple et vous donne des conseils très concrets pour étudier la Bible, prier, grandir dans l'obéissance, partager votre foi, et plus encore."),
        ("It includes weekly objectives, nine Bible searches, assigned memory verses for each study, illustrations, and many helpful practical suggestions.", "Il comprend des objectifs hebdomadaires, neuf recherches bibliques, des versets à mémoriser pour chaque étude, des illustrations et de nombreux conseils pratiques."),
        ("This course consists of nine weeks of instruction.", "Ce cours s'étend sur neuf semaines."),
        ("FAST Basic Training is the second part of our three step training process aimed at helping people take in, live out, and then pass on the Word of God.", "La Formation de base FAST est la deuxième des trois étapes de notre parcours, qui aide chacun à recevoir la Parole de Dieu, à la vivre, puis à la transmettre."),
        ("Plus you will learn the master strategy behind the great commission, and how you can get involved!", "Vous découvrirez aussi la grande stratégie qui se cache derrière le mandat évangélique, et comment y prendre part !"),
        ("The Call to Commitment", "L'appel à l'engagement"),
        ("The Morning Watch", "La veille du matin"),
        ("The Promises of God", "Les promesses de Dieu"),
        ("Down to Business", "Le nerf de la guerre"),
        ("The Sword of the Spirit", "L'épée de l'Esprit"),
        ("Personal Evangelism", "Le témoignage personnel"),
        ("Bands of Believers", "Des équipes de croyants"),
        ("The Mystery of Multiplication", "Le mystère de la multiplication"),
        ("The Life of Purpose", "Une vie qui compte"),
    ],
    "homme-de-dieu/": [
        ("Vision du monde sur le but du mariage", "Ce que le monde pense du but du mariage"),
        ("Il n'est pas signe de virilité pour un mari de s'attarder constamment sur sa position de chef de famille.", "Ce n'est pas une marque de virilité, pour un mari, d'insister sans cesse sur sa position de chef de famille."),
        ("Il ne le rend pas plus viril non plus d'exiger", "Il n'est pas plus viril d'exiger"),
        ("« il régnera sur vous »", "« il dominera sur toi »"),
        ("Si vous êtes en couple avec l'enfant ou les enfants", "Si vous avez un ou plusieurs enfants"),
        ("chacun peut partager ce que vous avez appris et lu", "chacun peut dire ce qu'il a appris et lu"),
        ("toutes ces parties compartimentées de leur vie", "toutes ces parties compartimentées de sa vie"),
        ("Comment pouvez-vous vous aider à comprendre le point de vue de l'autre ?", "Comment pouvez-vous vous aider mutuellement à comprendre le point de vue de l'autre ?"),
        ("Sa femme trouve d'autres personnes qui écouteront ses sentiments véritables.", "Sa femme trouve d'autres personnes pour écouter ce qu'elle ressent vraiment."),
        ("Sa femme perd sa créativité pour son mari et son foyer", "Sa femme perd l'envie d'être créative pour son mari et son foyer"),
        ("Pour encourager l'apprentissage, retirez les privilèges de l'enfant par la raison.", "Pour l'aider à apprendre, retirez-lui des privilèges en lui expliquant pourquoi."),
        ("Chantez pour la joie – Chants de louange pour les primaires", "Sing for Joy – chants de louange pour les enfants du primaire (en anglais)"),
        ("Il est notre chant – Recueil de musique pour les jeunes", "He Is Our Song – recueil de chants pour les jeunes (en anglais)"),
        ("L'histoire de la Bible – Coffret de 10 volumes d'Arthur Maxwell", "Les belles histoires de la Bible – 10 volumes d'Arthur Maxwell"),
    ],
    "vers-jesus/": [
        ("Quel est le caractère essentiel ou la nature de Dieu ?", "Quel est le trait essentiel du caractère de Dieu, sa nature même ?"),
        ("Quand Moïse a demandé à être montré la gloire de Dieu", "Quand Moïse a demandé à voir la gloire de Dieu"),
        ("Dans la spire des nombreuses preuves de l'amour de Dieu pour nous que nous pouvons voir dans les choses de la nature et comprendre par la relation terrestre la plus tendre et la plus proche, tout cela ne représente Son amour que imparfaitment.", "Malgré les nombreuses preuves de l'amour de Dieu que nous voyons dans la nature et que nous devinons dans les liens humains les plus tendres et les plus proches, tout cela ne représente son amour qu'imparfaitement."),
        ("Tout ce que nous avons besoin de connaître, ou peut savoir, au sujet de Dieu est vu dans la vie de Son Fils, Jésus Christ.", "Tout ce que nous avons besoin de savoir, tout ce que nous pouvons savoir de Dieu, se voit dans la vie de son Fils, Jésus-Christ."),
        ("l'œuvre qui devait démontrer aux hommes ce que Dieu est ?", "l'œuvre qui devait montrer aux hommes qui est Dieu ?"),
        ("de l'amour de Dieu tel que révélé dans la vie de Jésus", "de l'amour de Dieu révélé dans la vie de Jésus"),
        ("En d'autres termes, Dieu nous aime tellement, qu'Il aime même plus Jésus pour avoir donné sa vie pour nous racheter.", "Autrement dit, Dieu nous aime tellement qu'il aime Jésus plus encore d'avoir donné sa vie pour nous racheter."),
        ("Jésus s'est attaché à son Père à cause de l'amour intense que Dieu a pour les hommes et les femmes déchus.", "Jésus est devenu plus cher encore à son Père, tant Dieu aime les hommes et les femmes déchus."),
        ("Comment savons-nous que la mort de Jésus n'a pas été faite pour « créer » un amour pour nous dans le cœur du Père-pour qu'Il soit prêt à nous sauver ?", "Comment savons-nous que Jésus n'est pas mort pour « créer » dans le cœur du Père un amour pour nous, pour le rendre disposé à nous sauver ?"),
        ("Qu'est-ce que nous devenons en raison de l'amour grand de Dieu pour nous manifesté dans Son Fils ?", "Que devenons-nous grâce au grand amour que Dieu nous a manifesté en son Fils ?"),
        ("Quelque chose peut nous séparer de l'amour de Dieu ?", "Quelque chose peut-il nous séparer de l'amour de Dieu ?"),
        ("C'était la décision de l'homme de désobéir à Dieu un commandement simple qui a mis fin", "C'est la décision de l'homme de désobéir à un simple commandement de Dieu qui a mis fin"),
        ("Mais les gens d'aujourd'hui ne peuvent être blâmés pour ce qu'Adam et Ève ont fait.", "Mais on ne peut pas reprocher aux gens d'aujourd'hui ce qu'Adam et Ève ont fait."),
        ("suivi le péchéexemple de nos premiers parents", "suivi l'exemple de péché de nos premiers parents"),
        ("et décider de vivre avec justice ?", "et décider de vivre dans la justice ?"),
        ("Aliénés de Dieu, sous la condamnation de nos péchés et la sentence de mort, nous sommes complètement impuissants, de nous-mêmes, à échapper à la fosse redoutable dans laquelle nous sommes tombés.", "Séparés de Dieu, condamnés par nos péchés et sous une sentence de mort, nous sommes totalement incapables de sortir par nous-mêmes de la fosse où nous sommes tombés."),
        ("L'apôtre Paul a reconnu intellectuellement la bonté de Dieu et que les revendications qu'il fait sur les hommes sont justes, propres, pour le bien de l'homme.", "L'apôtre Paul reconnaissait par l'intelligence que Dieu est bon et que ce qu'il demande aux hommes est juste, droit, et pour leur bien."),
        ("établissant un conflit redoutable dans sa vie", "ce qui provoquait un conflit redoutable dans sa vie"),
        ("Y a-t-il vraiment rien à faire pour nous sauver du péché ?", "N'y a-t-il vraiment rien que nous puissions faire pour nous sauver du péché ?"),
        ("Il doit y avoir une puissance qui fonctionne de l'extérieur de l'homme avant qu'il ne puisse être changé du péché à la sainteté.", "Il faut qu'une puissance agisse de l'extérieur de l'homme pour qu'il puisse passer du péché à la sainteté."),
        ("Ce changement est une façon de vivre si complètement nouvelle qu'on l'imagine comme étant né de nouveau.", "Ce changement est une manière de vivre si nouvelle qu'on la compare à une nouvelle naissance."),
        ("Qui est le seul qui peut nous donner ceci Une nouvelle vie ?", "Qui est le seul à pouvoir nous donner cette vie nouvelle ?"),
        ("Quand ils ont été reconnus coupables de leurs péchés par la prédication de Pierre, qu'est-ce que la foule a demandé et quelle a été la réponse de Pierre ?", "Quand la prédication de Pierre l'a convaincue de péché, qu'a demandé la foule et qu'a répondu Pierre ?"),
        ("qu'a dit Peter à un groupe semblable", "qu'a dit Pierre à un groupe semblable"),
        ("La repentance comprend une profonde douleur de cœur pour le péché et un détour d'elle comme en témoigne une vie de changement.", "La repentance comprend une profonde douleur pour le péché et le fait de s'en détourner, ce dont témoigne une vie changée."),
        ("Quels sont quelques exemples de repentance infondée ou fausse ?", "Quels exemples avons-nous d'une repentance fausse ou sans valeur ?"),
        ("Cette confession a été arrachée de ses lèvres par", "Cet aveu lui a été arraché par"),
        ("Mais il n'y avait pas de chagrin sincère qu'il ait trahi le Fils sans tache de Dieu.", "Mais il n'éprouvait aucun chagrin sincère d'avoir trahi le Fils de Dieu, lui qui était sans tache."),
        ("La considération principale de David est son péché, pas sa punition.", "Ce qui préoccupe David, c'est son péché, pas sa punition."),
        ("Sa peine est pour le péché lui-même, pas pour ses conséquences pour lui-même.", "Il s'afflige du péché lui-même, et non de ses conséquences pour lui."),
        ("et non la libération de la punition.", "et non d'échapper à la punition."),
        ("dans le cœur qui est spirituellement fier", "dans un cœur spirituellement orgueilleux"),
        ("Nous ne pouvons pas le fabriquer pour nous-mêmes ; nous ne pouvons le recevoir que du Christ comme don de Sa grâce.", "Nous ne pouvons pas la fabriquer nous-mêmes ; nous ne pouvons que la recevoir du Christ, comme un don de sa grâce."),
        ("Devons-nous attendre que nous nous repentions de nos péchés avant de pouvoir venir à Jésus pour le pardon ?", "Devons-nous attendre de nous être repentis de nos péchés avant de venir à Jésus pour recevoir le pardon ?"),
        ("un désir de repentance qu'Il seul peut donner", "ce désir de repentance que lui seul peut donner"),
        ("Il ne sauvera pas même les - Non repentant ?", "ne sauvera-t-il pas même ceux qui ne se repentent pas ?"),
        ("Qu'en est-il de calmer une conscience troublée en prévoyant de changer une vie de mal Plus tard, quand on choisit de le faire ?", "Et que penser de celui qui apaise sa conscience en prévoyant de changer de vie plus tard, quand il le décidera ?"),
        ("aspirent à une La paix des âmes qu'ils n'ont pas", "aspirent à une paix de l'âme qu'ils n'ont pas"),
        ("Dans le vieux rituel sacrificiel testamentaire, que devait faire le pécheur lorsqu'il apporta un sacrifice", "Dans le rituel des sacrifices de l'Ancien Testament, que devait faire le pécheur lorsqu'il apportait un sacrifice"),
        ("La confession ne convainc pas un Dieu réticent de négliger notre péché.", "La confession ne sert pas à persuader un Dieu réticent de fermer les yeux sur notre péché."),
        ("Ce n'est pas une manœuvre manipulatrice que nous pouvons utiliser sur Lui pour gagner la clémence.", "Ce n'est pas un moyen de pression pour obtenir sa clémence."),
        ("C'est notre reconnaissance que nous avons reconnu l'hidosité de notre péché et que nous avons besoin et désirons le pardon que Dieu a déjà offert et désire nous donner.", "Par elle, nous reconnaissons la laideur de notre péché, et nous disons que nous avons besoin du pardon que Dieu offre déjà et qu'il désire nous donner."),
        ("Nous n'avons pas besoin de faire des pèlerinages longs, laborieux ou d'accomplir une pénitence douloureuse.", "Nul besoin de longs et pénibles pèlerinages ni de pénitences douloureuses."),
        ("Nous n'avons besoin que de confesser nos péchés sincèrement à Lui, demandant Sa miséricorde et Sa grâce pour les abandonner.", "Il nous suffit de lui confesser sincèrement nos péchés, en lui demandant sa miséricorde et la grâce de les abandonner."),
        ("Devons-nous confesser à d'autres que Dieu ?", "Devons-nous confesser nos fautes à d'autres qu'à Dieu ?"),
        ("et nous rétablir dans la santé spirituelle", "et nous rendre la santé spirituelle"),
        ("devraient être confessés librement à cet individu aussi bien qu'à Dieu", "devraient être avoués franchement à cette personne aussi bien qu'à Dieu"),
        ("Nous devrions demander pardon aux autres êtres humains que nous avons lésés et demander pardon à Dieu.", "Nous devons demander pardon à ceux que nous avons lésés, et demander pardon à Dieu."),
        ("La vraie confession est toujours d'un caractère spécifique et reconnaît les péchés dont on est coupable", "La vraie confession est toujours précise : elle nomme les péchés dont on est coupable"),
        ("quand les anciens Israélites errèrent loin de Dieu aux jours de Samuel, ils perdirent confiance en la capacité de Dieu de les conduire du ciel comme par le passé.", "quand les Israélites s'éloignèrent de Dieu au temps de Samuel, ils cessèrent de croire que Dieu pouvait les conduire depuis le ciel comme par le passé."),
        ("Plus tard, lorsqu'ils se sont repentis, ils ont tourné le dos à Dieu, quelle confession spécifique ont-ils faite ?", "Plus tard, lorsqu'ils se sont repentis d'avoir tourné le dos à Dieu, quel aveu précis ont-ils fait ?"),
        ("Quelles autres caractéristiques rendront notre confession du péché infondée, et donc inacceptable pour Dieu ?", "Qu'est-ce qui, encore, rend notre confession sans valeur, et donc inacceptable pour Dieu ?"),
        ("Une tentative d'excuser nos péchés, blâmer les circonstances ou notre désobéissance.", "Chercher à excuser nos péchés, rejeter sur les circonstances la faute de notre désobéissance."),
        ("La vraie repentance et la confession amèneront un individu à supporter lui même sa culpabilité et à la reconnaître sans excuse ni tentative de justification.", "La vraie repentance et la vraie confession amènent chacun à porter lui-même sa culpabilité et à la reconnaître sans excuse ni justification."),
        ("Une telle vie sera marquée par un véritable changement dans lequel ces choses offensantes pour Dieu sont mis à l'écart.", "Une telle vie sera marquée par un vrai changement : ce qui offense Dieu en sera écarté."),
        ("à quel point la recherche de Dieu doit-elle être intense ?", "avec quelle ardeur devons-nous chercher Dieu ?"),
        ("Pour vous livrer complètement au Christ, en abandonnant la volonté à Dieu, exige une lutte terrible contre le moi naturel.", "Se livrer entièrement au Christ, remettre sa volonté à Dieu, exige une lutte terrible contre le moi."),
        ("Mais une telle reddition est nécessaire avant que Dieu puisse nous renouveler.", "Mais cet abandon est nécessaire pour que Dieu puisse nous renouveler."),
        ("Un tel abandon est-il une soumission aveugle dans laquelle nous accordons une allégeance injustifiée au contrôle de Dieu ?", "Cet abandon est-il une soumission aveugle, une obéissance sans raison à l'autorité de Dieu ?"),
        ("Dieu n'a pas le désir de forcer la volonté d'aucune de ses créatures.", "Dieu ne veut forcer la volonté d'aucune de ses créatures."),
        ("Il ne peut accepter une allégeance qui n'est pas donnée librement et volontairement.", "Il ne peut accepter une fidélité qui ne serait pas donnée librement et de plein gré."),
        ("Quand nous choisissons de nous livrer à Dieu, le contrôle bienveillant, comment Une telle consécration doit-elle être complète ?", "Quand nous choisissons de nous remettre à la bienveillante autorité de Dieu, jusqu'où cette consécration doit-elle aller ?"),
        ("Quel que soit l'objet qui nous empêche d'être consécration totale, il doit être livré si nous voulons être un disciple de Jésus.", "Quoi que ce soit qui nous empêche de nous consacrer entièrement, il faut y renoncer si nous voulons être disciples de Jésus."),
        ("Le Maître n'acceptera rien d'autre que la consécration complète.", "Le Maître n'acceptera rien de moins qu'une consécration entière."),
        ("plus de sacrifices et de consécration qu'Il ne veut exiger de lui-même ?", "plus de sacrifice et de consécration qu'il n'en a consenti lui-même ?"),
        ("Tous les cieux ont été répandus en faveur de l'homme pécheur par le sacrifice incompréhensible de Jésus.", "Le ciel tout entier a été donné pour l'homme pécheur dans le sacrifice insondable de Jésus."),
        ("nous ne pourrons jamais nous approcher de l'ampleur de Sa consécration", "nous n'approcherons jamais l'ampleur de la sienne"),
        ("de renoncer à tout ce qui est pour notre meilleur intérêt ?", "de renoncer à quoi que ce soit qui serait pour notre bien ?"),
        ("Dieu a toujours quelque chose de beaucoup mieux en réserve pour nous que ce que nous cherchons pour nous-mêmes.", "Dieu nous réserve toujours bien mieux que ce que nous cherchons pour nous-mêmes."),
        ("pour tous ceux qui acceptent son contrôle ?", "pour tous ceux qui acceptent son autorité ?"),
        ("Comment une telle consécration totale au Christ peut-elle être faite ?", "Comment se consacrer ainsi entièrement au Christ ?"),
        ("mais ils sont faibles en puissance morale, pleins de doutes, et asservis par des habitudes de péché de longue date.", "mais ils manquent de force morale, sont pleins de doutes et esclaves de vieilles habitudes de péché."),
        ("Il est vrai que nous ne pouvons pas changer nos propres cœurs et donner l'affection au Christ de nous-mêmes.", "Il est vrai que nous ne pouvons pas changer notre cœur ni, par nous-mêmes, donner notre affection au Christ."),
        ("Nous pouvons Lui donner notre volonté, faible comme de l'eau si elle est.", "Nous pouvons lui donner notre volonté, si faible soit-elle."),
        ("Qu'est-ce que Dieu promet à ceux qui abandonnent la volonté en consécration totale à", "Que promet Dieu à ceux qui lui remettent leur volonté dans une consécration totale à"),
        ("Pouvons-nous avoir l'assurance que Dieu signifie vraiment ce qu'Il dit ?", "Pouvons-nous être sûrs que Dieu pense vraiment ce qu'il dit ?"),
        ("Qu'est-ce qui est nécessaire de notre part si nous voulons recevoir les choses pour lesquelles nous prions ?", "Que faut-il de notre part pour recevoir ce que nous demandons dans la prière ?"),
        ("À quelle plus grande bénédiction Jésus espérait attirer l'attention de ceux qu'Il guérir de la maladie ?", "Vers quelle bénédiction plus grande Jésus voulait-il tourner l'attention de ceux qu'il guérissait ?"),
        ("La guérison physique a été conçue pour attirer l'attention des malades sur", "La guérison physique devait attirer l'attention des malades sur"),
        ("De nous-mêmes, pouvons-nous fabriquer ou produire la foi dans notre cœur ?", "Pouvons-nous, par nous-mêmes, produire la foi dans notre cœur ?"),
        ("La foi et le salut qu'elle apporte, est un don de Dieu.", "La foi, comme le salut qu'elle apporte, est un don de Dieu."),
        ("Chaque individu a reçu", "Chacun a reçu"),
        ("pas un n'est laissé sans une certaine foi", "nul n'en est dépourvu"),
        ("quelle est larésultat ?", "quel est le résultat ?"),
        ("Sauver la foi en Jésus apporte justification, pardon du péché, paix et salut.", "La foi qui sauve, la foi en Jésus, apporte la justification, le pardon du péché, la paix et le salut."),
        ("Doit-on être en probation et prouver au Seigneur que nous avons été réformés dans la vieavant que nous puissions réclamer les bénédictions de la foi ?", "Faut-il passer par une mise à l'épreuve et prouver au Seigneur que notre vie a changé avant de pouvoir recevoir les bénédictions de la foi ?"),
        ("Cet homme avait vécu une vie de péché et de crime.", "Cet homme avait mené une vie de péché et de crime."),
        ("il a appelé le Sauveur à la miséricorde et au pardon.", "il a imploré la miséricorde et le pardon du Sauveur."),
        ("Le fait est que Jésus a immédiatement – aujourd'hui – promis cette vie éternelle de pécheur repentant !", "Jésus a promis aussitôt – « aujourd'hui » – la vie éternelle à ce pécheur repentant !"),
        ("Il est vrai qu'un changement inévitable aura lieu dans nos vies lorsque nous acceptons le Seigneur Jésus-Christ comme notre Sauveur et que nous expérimenterons le salut.", "Il est vrai qu'un changement se produit forcément dans notre vie lorsque nous acceptons le Seigneur Jésus-Christ comme Sauveur et que nous faisons l'expérience du salut."),
        ("Mais nous sommes passés de la mort à la vie au moment où nous exerçons la foi salvatrice.", "Mais nous passons de la mort à la vie à l'instant même où nous plaçons notre foi en lui."),
        ("Il n'y a pas de période d'attente probatoire dans laquelle nous devons démontrer notre foi.", "Il n'y a pas de période d'essai pendant laquelle nous devrions faire la preuve de notre foi."),
        ("Peut-on avoir la même assurance de pardon et de pardon que ce criminel reçu ?", "Pouvons-nous avoir la même assurance du pardon que ce criminel ?"),
        ("C'est là que des milliers de personnes ne connaissent pas la joie du pardon", "C'est ici que des milliers de personnes passent à côté de la joie du pardon"),
        ("elles ne croient pas que Jésus les pardonne personnellement, individuellement", "elles ne croient pas que Jésus leur pardonne à elles, personnellement"),
        ("Jésus attend de vous enlever les vêtements pollués par le péché", "Jésus n'attend que de vous ôter vos vêtements souillés par le péché"),
        ("Jésus aime nous faire venir à Lui comme nous sommes", "Jésus aime que nous venions à lui tels que nous sommes"),
        ("Lorsque nous arrivons dans toute notre faiblesse et pécheresse et que nous tombons à Ses pieds dans la douleur, c'est Sa joie et sa gloire de nous élever dans ses bras d'amour et de nous purifier de toute impureté.", "Quand nous venons avec toute notre faiblesse et notre péché et que nous tombons à ses pieds, repentants, sa joie et sa gloire sont de nous prendre dans ses bras d'amour et de nous purifier de toute souillure."),
        ("Jésus a raconté une histoire d'un fils qui a quitté la maison pour gaspiller sa fortune dans le péché et L'impureté.", "Jésus a raconté l'histoire d'un fils qui avait quitté la maison pour dilapider sa fortune dans le péché et la débauche."),
        ("Qu'est-ce que cela nous dit sur l'acceptation du Père céleste de nous quand nous nous tournons vers Lui ?", "Que nous apprend cela sur l'accueil que nous réserve le Père céleste quand nous revenons à lui ?"),
        ("Aussi belle que cette image soit de l'amour du Père", "Si belle que soit cette image de l'amour du Père"),
        ("Dieu n'attend pas seulement que nous décidions de revenir à Lui pour qu'Il puisse nous redonner son amour.", "Dieu ne se contente pas d'attendre que nous décidions de revenir à lui pour nous rendre son amour."),
        ("Quelle autre déclaration de son amour sans fin Dieu fait-il ?", "Quelle autre déclaration Dieu fait-il de son amour sans fin ?"),
        ("Quel symbole fort ou langage plus tendre Dieu pourrait-il utiliser pour nous convaincre de son amour ?", "Quelle image plus forte, quels mots plus tendres Dieu pourrait-il employer pour nous convaincre de son amour ?"),
        ("Hen un pécheur veut revenir à Dieu et recevoir le pardon pour ses péchés, pouvons-nous croire qu'un tel Dieu d'amour lui interdirait sévèrement et le tenait à distance ?", "Quand un pécheur veut revenir à Dieu et recevoir le pardon de ses péchés, pouvons-nous croire qu'un tel Dieu d'amour le repousserait durement et le tiendrait à distance ?"),
        ("Nous continuons jour après jour dans la vie chrétienne de la même façon que nous faisons le premier pas", "Nous avançons jour après jour dans la vie chrétienne comme nous avons fait le premier pas"),
        ("si nous sommes vraiment un disciple – un disciple de Jésus ?", "si nous sommes vraiment des disciples de Jésus ?"),
        ("Dans quelle mesure la transformation qui se produit dans la vie de la personne qui accepte vraiment Jésus comme son Sauveur est-elle complète ?", "Jusqu'où va la transformation qui se produit dans la vie de celui qui accepte vraiment Jésus comme son Sauveur ?"),
        ("accomplit dans les humains Le cœur ?", "accomplit dans le cœur humain ?"),
        ("son résultat est clairement manifeste", "ses effets sont manifestes"),
        ("Quand le cœur aura été renouvelé par l'Esprit, la vie témoignera du fait.", "Quand l'Esprit a renouvelé le cœur, la vie en témoigne."),
        ("ou de l'amener à l'harmonie avec Dieu", "ni de le mettre en harmonie avec Dieu"),
        ("Un changement sera vu dans les habitudes et les intérêts de la vie.", "Un changement se verra dans les habitudes et les centres d'intérêt."),
        ("Le caractère est déterminé, non pas par la bonne action occasionnelle ou l'erreur, mais par la tendance des mots et actions habituels", "Le caractère se révèle, non par une bonne action ou une faute occasionnelle, mais par la tendance habituelle des paroles et des actes"),
        ("Chaque arbre est connu par son propre fruit", "Chaque arbre se reconnaît à son fruit"),
        ("en considérant soigneusement la tendance de notre vie", "en examinant avec soin l'orientation de notre vie"),
        ("Qui a nos affections les plus chaudes et nos meilleures énergies ?", "À qui vont nos affections les plus vives et le meilleur de nos forces ?"),
        ("nos pensées les plus douces et les plus agréables seront de Lui", "nos pensées les plus douces iront vers lui"),
        ("pousseront dans la vie du véritable disciple", "mûriront dans la vie du vrai disciple"),
        ("Les choses que nous détestions autrefois, nous aimons maintenant, les choses que nous aimions autrefois, nous détestent maintenant.", "Ce que nous détestions autrefois, nous l'aimons maintenant ; ce que nous aimions autrefois, nous le détestons."),
        ("Les fiers deviennent humbles, les vains deviennent humbles.", "Les orgueilleux deviennent humbles, les vaniteux deviennent modestes."),
        ("Jésus exige une reddition totale et une allégeance complète.", "Jésus demande un abandon total et une fidélité entière."),
        ("trouvent que le joug qu'Il leur impose est facile et non un fardeau", "découvrent que son joug est doux et qu'il n'est pas un fardeau"),
        ("Pendant l'incarnation en tant qu'être humain, que dit Jésus de son attitude vers la volonté de son Père ?", "Devenu homme, que dit Jésus de son attitude envers la volonté de son Père ?"),
        ("L'attitude de Jésus, Sa beauté de caractère, sera vue dans ses disciples.", "L'attitude de Jésus, la beauté de son caractère, se verront chez ses disciples."),
        ("C'était son plaisir, comme un homme sur cette terre, de faire sa volonté de Père.", "Homme sur cette terre, il trouvait sa joie à faire la volonté de son Père."),
        ("Contre quelles erreurs jumelles Dieu a-t-il particulièrement besoin de se protéger ?", "De quelles deux erreurs les enfants de Dieu doivent-ils particulièrement se garder ?"),
        ("Y a-t-il une croyance ou une foi qui ne sauve pas la foi ?", "Existe-t-il une croyance, une « foi », qui n'est pas la foi qui sauve ?"),
        ("Quelle est l'étendue de cette obéissance si importante que nous ne pouvons être sauvés", "Jusqu'où va cette obéissance, si importante que nous ne pouvons être sauvés"),
        ("Quelle solution au problème où nos natures sont affaiblies par le péché, Paul donne t-il Nous ?", "Quelle solution Paul nous donne-t-il, à nous dont la nature est affaiblie par le péché ?"),
        ("Nous n'avons pas de droiture à nous-mêmes pour répondre aux revendications de la loi de Dieu.", "Nous n'avons aucune justice qui soit à nous pour satisfaire aux exigences de la loi de Dieu."),
        ("Mais Christ a fait un moyen de s'échapper pour nous.", "Mais le Christ nous a ouvert une issue."),
        ("Le caractère de Christ se tient à la place pour votre caractère et vous êtes accepté devant Dieu comme il n'avait pas péché.", "Le caractère du Christ prend la place du vôtre, et Dieu vous accepte comme si vous n'aviez jamais péché."),
        ("Cette merveilleuse transaction est-elle tout ce qui est impliqué dans le travail de Christ pour nous ?", "Ce merveilleux échange est-il tout ce que le Christ fait pour nous ?"),
        ("Le Christ ne prend pas seulement notre péché et nous donne Sa justice.", "Le Christ ne se borne pas à prendre notre péché et à nous donner sa justice."),
        ("Tant que nous conserverons un lien de foi avec Lui, Il travaillera en nous pour reproduire Son caractère en nous.", "Tant que nous restons unis à lui par la foi, il agit en nous pour y reproduire son caractère."),
        ("est l'épreuve du disciple", "est la marque du vrai disciple"),
        ("quel est le plan supplémentaire de Dieu pour nous ?", "que prévoit encore Dieu pour nous ?"),
        ("Quel autre symbole ou figure de la parole les Écritures utilisent-elles pour décrire ce changement important ?", "Quelle autre image les Écritures emploient-elles pour décrire ce grand changement ?"),
        ("Tout comme une graine est plantée pour pousser, que devrions-nous faire qui a été", "De même qu'une graine est plantée pour pousser, que devons-nous faire, nous qui avons été"),
        ("planté dans le royaume de Dieu", "plantés dans le royaume de Dieu"),
        ("nous devons commencer à grandir dans la vie chrétienne afin que nous soyons de plus en plus comme Jésus", "nous commencions à grandir dans la vie chrétienne pour ressembler de plus en plus à Jésus"),
        ("Qui provoque à la fois notre nouvelle vie spirituelle et sa croissance ultérieure ?", "Qui est à l'origine de notre nouvelle vie spirituelle, et aussi de sa croissance ?"),
        ("C'est donc dans notre cœur ; c'est seulement par Sa grâce que la croissance spirituelle peut avoir lieu.", "Il en va de même dans notre cœur : seule sa grâce permet la croissance spirituelle."),
        ("Nous sommes tout aussi dépendants de Jésus pour vivre une vie sainte que le sarment est sur le tronc de la vigne.", "Pour vivre une vie sainte, nous dépendons de Jésus autant que le sarment dépend du cep."),
        ("En dehors de Lui, nous n'avons pas de vie ; aucune croissance.", "En dehors de lui, nous n'avons ni vie ni croissance."),
        ("Mais en restant connectés à Lui, nous pouvons prospérer et être féconds, développant une vie comme la sienne.", "Mais en restant attachés à lui, nous pouvons nous épanouir, porter du fruit et voir notre vie ressembler à la sienne."),
        ("Dans quelle mesure Jésus fait-il comprendre que nous devons dépendre totalement de Lui ?", "Avec quelle force Jésus affirme-t-il que nous dépendons totalement de lui ?"),
        ("Beaucoup de gens ont l'idée qu'ils doivent faire une partie du travail de grandir par eux-mêmes seuls.", "Beaucoup pensent qu'ils doivent accomplir seuls une partie de cette croissance."),
        ("mais maintenant ils essaient de dépendre de leurs propres efforts pour vivre une vie sainte", "mais à présent ils comptent sur leurs propres efforts pour vivre une vie sainte"),
        ("pour le servir et l'obéir Vous ne pouviez pas expier vos péchés vous-même ou changer votre propre cœur", "pour le servir et lui obéir. Vous ne pouviez ni expier vos péchés ni changer votre cœur"),
        ("Quel est un ingrédient important de notre croissance spirituelle personnelle ?", "Quel est l'un des éléments importants de notre croissance spirituelle ?"),
        ("faites de cela votre première œuvre", "que ce soit votre première tâche"),
        ("votre vie sera façonnée de plus en plus après celle de Jésus Lui-même", "votre vie sera de plus en plus façonnée sur celle de Jésus"),
        ("Quelle est une autre composante vitale de la croissance spirituelle ?", "Quel autre élément est vital pour la croissance spirituelle ?"),
        ("Une vie de confiance reposante en Jésus signifie-t-elle", "Une vie de repos et de confiance en Jésus signifie-t-elle"),
        ("Le reste de Jésus Christ n'est pas le même que l'inactivité.", "Le repos que donne Jésus-Christ n'est pas l'inaction."),
        ("En effet, le Sauveur dit que seuls ceux qui s'en tiennent volontiers à son joug trouveront du repos.", "Le Sauveur dit en effet que seuls ceux qui prennent volontiers son joug trouveront le repos."),
        ("Le cœur qui repose le plus pleinement sur Christ sera le travail le plus sérieux et actif pour lui.", "Le cœur qui se repose le plus entièrement sur le Christ sera aussi le plus ardent et le plus actif à son service."),
        ("C'est un effort constant de Satan pour garder l'attention détournée du Sauveur et ainsi nous empêcher de grandir par une connexion et une communion avec Lui.", "Satan s'efforce sans cesse de détourner notre attention du Sauveur, pour nous empêcher de grandir par l'union et la communion avec lui."),
        ("les soucis et les perplexités de la vie, la faute des autres ou leurs propres imperfections", "les soucis et les embarras de la vie, les fautes des autres ou nos propres imperfections"),
        ("à l'un ou à l'autre de ces Satan tous tentent d'orienter notre attention plutôt que de nous faire attacher l'esprit sur Jésus", "c'est vers l'une ou l'autre de ces choses que Satan cherche à tourner notre attention, pour que notre esprit ne se fixe pas sur Jésus"),
        ("quand nous attachons l'attention à Jésus", "quand nous fixons notre attention sur Jésus"),
        ("C'est pourquoi Satan présentera toujours des attraits", "C'est pourquoi Satan nous présentera toujours des attraits"),
        ("C'est là que nous devons regarder et prier pour que rien ne nous incite à choisir un autre point d'intérêt pour notre attention.", "C'est ici qu'il nous faut veiller et prier pour que rien ne nous amène à fixer notre attention ailleurs."),
        ("Mais regardant vers Jésus, nous sommes en sécurité.", "Mais tant que nous regardons à Jésus, nous sommes en sécurité."),
        ("Les disciples étaient des humains avec les responsabilités communes à tous nos.", "Les disciples étaient des hommes avec les faiblesses qui nous sont communes à tous."),
        ("Même Jean, qui est venu à refléter le plus pleinement la ressemblance du Sauveur", "Même Jean, qui en est venu à refléter le plus fidèlement l'image du Sauveur"),
        ("Il était par nature auto-affirmationnel et ambitieux pour l'honneur, impétueux et le ressentiment des blessures.", "Il était par nature sûr de lui, avide d'honneurs, impétueux et rancunier."),
        ("Mais par l'association quotidienne avec Jésus", "Mais à vivre chaque jour avec Jésus"),
        ("jour après jour son cœur a été attiré après Jésus", "jour après jour, son cœur a été attiré vers lui"),
        ("L'influence régénérante de l'Esprit Saint", "L'action régénératrice de l'Esprit Saint"),
        ("La puissance de l'amour de Jésus a apporté une transformation de son caractère.", "La puissance de l'amour de Jésus a transformé son caractère."),
        ("quelle assurance a-t-Il donnéque leur association avec Lui continuerait ?", "quelle assurance leur a-t-il donnée que leur communion avec lui continuerait ?"),
        ("Un cœur égoïste considérerait comme humiliant de servir ceux qui sont en tous points inférieurs, mais son travail est l'œuvre et la joie des anges sans péché.", "Un cœur égoïste trouverait humiliant de servir des êtres en tout point inférieurs ; c'est pourtant l'œuvre et la joie des anges, qui n'ont jamais péché."),
        ("quel était le seul grand objet de sa vie ?", "quel était le grand but de sa vie ?"),
        ("Quand Phillip apprit la grande vérité", "Quand Philippe apprit cette grande vérité"),
        ("Comment cet effort pour bénir les autres réagira-t-il sur nous-mêmes ?", "Quel effet cet effort pour faire du bien aux autres aura-t-il sur nous-mêmes ?"),
        ("Quels sont quelques - uns des avantages spécifiques que nous procure la collaboration avec Jésus dans le ministère d'autrui ?", "Quels bienfaits précis recevons-nous à travailler avec Jésus au service des autres ?"),
        ("Quelle commission nous a laissé le Sauveur ?", "Quelle mission le Sauveur nous a-t-il confiée ?"),
        ("Comment Jésus nous a-t-Il montré que ce n'est pas seulement le talent et l'influence qu'Ila appelé à travailler pour Lui ?", "Comment Jésus nous a-t-il montré qu'il n'appelle pas seulement les gens de talent et d'influence à travailler pour lui ?"),
        ("Quelle attitude devons-nous apporter à l'œuvre que nous faisons pour Dieu ?", "Dans quel esprit devons-nous accomplir notre travail pour Dieu ?"),
        ("Quelle est une méthode que Dieu utilise pour donner à chacun une certaine connaissance de Lui-même ?", "Par quel moyen Dieu donne-t-il à chacun une certaine connaissance de lui-même ?"),
        ("Dieu nous parle dans les choses qu'Il a faites.", "Dieu nous parle par ses œuvres."),
        ("Justement compris, la nature témoigne", "Bien comprise, la nature témoigne"),
        ("pour les attacher à l'esprit de ses auditeurs", "pour les graver dans l'esprit de ses auditeurs"),
        ("Jésus a souvent lié de précieuses leçons de vérité spirituelle avec des illustrations de la nature.", "Jésus a souvent rattaché de précieuses leçons spirituelles à des images tirées de la nature."),
        ("Que pouvons-nous apprendre de Dieu par Son souci des choses de la nature ?", "Que nous apprend sur Dieu le soin qu'il prend de la nature ?"),
        ("Quand le monde est venu de la main du Créateur, il était beau au-delà de la description.", "Quand le monde est sorti des mains du Créateur, il était d'une beauté indescriptible."),
        ("Après l'élimination du péché, Dieu prévoit de créer", "Quand le péché aura disparu, Dieu a prévu de créer"),
        ("à travers ses œuvres providentiales dans notre vie", "par sa providence dans notre vie"),
        ("dont Dieu nous parle de lui même ?", "dont Dieu nous parle de lui-même ?"),
        ("Dans quelle mesure notre étude de Dieu dans sa Parole devrait-elle être intense ?", "Avec quel sérieux devons-nous chercher Dieu dans sa Parole ?"),
        ("ou pouvons-nous comprendre C'est pour nous ?", "ou pouvons-nous le comprendre par nous-mêmes ?"),
        ("Quels sont quelques - uns des ingrédients importants d'une étude biblique réussie ?", "Que faut-il pour que l'étude de la Bible porte du fruit ?"),
        ("Nous devons avoir une motivation spirituelle et une expérience", "Nous devons avoir des dispositions et une expérience spirituelles"),
        ("comparer l'Écriture avec l'Ecriture", "comparer l'Écriture avec l'Écriture"),
        ("La prière ouvre notre cœur à Dieu comme nous le voulons à un ami.", "Prier, c'est ouvrir son cœur à Dieu comme à un ami."),
        ("Ce n'est pas nécessaire, bien sûr, de faire connaître à Dieu ce que nous sommes, mais une telle communion nous permet de le recevoir.", "Non qu'il faille apprendre à Dieu qui nous sommes : c'est cette communion qui nous rend capables de le recevoir."),
        ("La prière ne nous fait pas descendre Dieu ; elle nous amène à Lui.", "La prière ne fait pas descendre Dieu jusqu'à nous ; elle nous élève jusqu'à lui."),
        ("Qu'en est-il de la formulation que nous utilisons dans nos prières ?", "Et les mots que nous employons dans nos prières ?"),
        ("Dans quelle mesure Dieu est-il impatient de répondre à nos prières avec les choses qui sont bonnes pour nous ?", "À quel point Dieu désire-t-il répondre à nos prières en nous donnant ce qui est bon pour nous ?"),
        ("pour que Dieu entende et réponde à nos prières ?", "pour que Dieu entende nos prières et y réponde ?"),
        ("Nous devons sentir notre grand n", "Nous devons sentir notre grand b"),
        ("pour Son aide", "de son aide"),
        ("à une quelconque s___", "à un quelconque p___"),
        ("Nous devons être diligents en p", "Nous devons être persévérants dans la p"),
        ("Aussi important que soit la prière, si nous nous retirons du monde pour dépenser toute notre C'est le moment de prier ?", "Si importante que soit la prière, devons-nous nous retirer du monde pour passer tout notre temps à prier ?"),
        ("Que devons-nous penser lorsqu'il apparaît que nos prières n'ont PAS été exaucées ?", "Que penser lorsque nos prières semblent ne PAS être exaucées ?"),
        ("Qu'est-ce qui devrait être un ingrédient important dans nos prières en plus des demandes et Tu veux ?", "Que devraient contenir nos prières, en plus de nos demandes et de nos besoins ?"),
        ("Quel problème certains premiers disciples", "Quel problème certains des premiers disciples"),
        ("Dans cette vie, aurons-nous jamais toutes les possibilités de doute éliminé ?", "Dans cette vie, toute possibilité de douter sera-t-elle un jour supprimée ?"),
        ("sans fournir une preuve suffisante sur laquelle fonder notre foi", "sans nous donner des preuves suffisantes pour fonder notre foi"),
        ("Cependant, toute possibilité de doute ne sera jamais éliminée.", "Mais la possibilité de douter ne sera jamais entièrement supprimée."),
        ("Nos esprits finis peuvent-ils toujours comprendre pleinement Dieu ?", "Notre esprit limité peut-il comprendre Dieu pleinement ?"),
        ("Deux parties participent à l'écriture de la Bible", "Deux auteurs ont pris part à la rédaction de la Bible"),
        ("qui sont ces deux parties ?", "qui sont-ils ?"),
        ("pouvons-nous espérer entendre Dieu nous en parler ?", "pouvons-nous espérer comprendre ce que Dieu nous y dit ?"),
        ("Ce qu'il faut d'autre, en plus d'un manque de fierté, pour comprendre la Bible et éviter les doutes ?", "Que faut-il encore, outre l'humilité, pour comprendre la Bible et éviter le doute ?"),
        ("si nous sommes sincères dans notre désir pour comprendre la volonté de Dieu", "si nous désirons sincèrement comprendre la volonté de Dieu"),
        ("Déguisez-le comme ils le peuvent, la plupart des gens doutent de Dieu et de Sa Parole à cause d'un amour pour le péché.", "Ils ont beau le déguiser, la plupart de ceux qui doutent de Dieu et de sa Parole le font par amour du péché."),
        ("Quelle est la seule preuve disponible pour tous qui bannira le doute ?", "Quelle est la preuve, accessible à tous, qui chasse le doute ?"),
        ("Ce qui sera l'expérience de ceux qui laisseront la luminosité de Dieu disparaître l'amour Leurs doutes ?", "Que vivront ceux qui laissent la lumière de l'amour de Dieu dissiper leurs doutes ?"),
        ("Bien qu'il puisse y avoir des perplexités décourageantes ici dans cette vie et les choses que nous ne peut pas expliquer", "Même si cette vie nous réserve des difficultés décourageantes et des choses que nous ne pouvons pas expliquer"),
        ("Qu'est-ce que l'apôtre Paul déclare chaque chrétien ?", "Que dit l'apôtre Paul de chaque chrétien : qu'est-il ?"),
        ("De quelle manière devons-nous reproduire l'œuvre que Jésus est venu sur la terre ?", "Comment devons-nous poursuivre l'œuvre que Jésus est venu accomplir sur la terre ?"),
        ("quelle image devrions-nous donner de la vie en Dieu Le service ?", "quelle image devons-nous donner de la vie au service de Dieu ?"),
        ("Quel avantage pratique est promis par la joie ?", "Quel bienfait concret la joie apporte-t-elle ?"),
        ("Lorsqu'il est tenté par Satan de douter de la bonté de Dieu, quelle devrait être notre défense ?", "Quand Satan nous pousse à douter de la bonté de Dieu, comment nous défendre ?"),
        ("Quelle était la personnalité de Jésus quand il était sur la terre ?", "Comment était Jésus quand il vivait sur la terre ?"),
        ("Si nous sommes comme Jésus, notre vie sera-t-elle semblable à Lui à cet égard ?", "Si nous lui ressemblons, notre vie sera-t-elle comme la sienne sur ce point ?"),
        ("Pouvons-nous donc nous attendre à ce qu'il n'y ait pas de sentiers ou de difficultés dans la vie chrétienne ?", "Faut-il donc s'attendre à une vie chrétienne sans épreuves ni difficultés ?"),
        ("Le chrétien a-t-il des raisons de se réjouir ?", "le chrétien a-t-il d'autres raisons de se réjouir ?"),
    ],
    # faux amis de l’anglais, dans toutes les séries
    "*": [
        ("These resources are licensed for personal study by Olivier. Please do not distribute.", ""),
        ("These resources are licensed for personal study by . Please do not distribute.", ""),
        ("FAST Missions, All rights reserved.", "FAST Missions, tous droits réservés."),
        ("doivententendre", "doivent entendre"),
        ("doiventrecevoir", "doivent recevoir"),
        ("doiventvivre", "doivent vivre"),
        ("doiventpartager", "doivent partager"),
        ("bienaimé", "bien-aimé"),
        ("miparcours", "mi-parcours"),
        ("vingtdix", "vingt-dix"),
        ("aujourd' hui", "aujourd'hui"),
        ("une excitation joyeuse se répandit", "une joyeuse effervescence se répandit"),
        ("L'excitation grandissait de minute en minute", "L'enthousiasme grandissait de minute en minute"),
        ("contenir son excitation", "contenir sa joie"),
        ("rien de plus excitant pour le petit garçon", "rien de plus enthousiasmant pour le petit garçon"),
        ("bourdonnait d'excitation", "bourdonnait d'animation"),
        ("aventure excitante", "aventure passionnante"),
        ("voyage excitant", "voyage passionnant"),
        ("l'avenir est excitant", "l'avenir est enthousiasmant"),
        ("Les jours les plus excitants", "Les jours les plus passionnants"),
        ("sont les plus excitantes", "sont les plus passionnantes"),
        ("visions les plus dramatiques", "visions les plus saisissantes"),
        ("bien trop excités pour écouter", "bien trop exaltés pour écouter"),
        ("Dans une dramatique démonstration", "Dans une démonstration spectaculaire"),
        ("une éventuelle purification du sanctuaire", "une future purification du sanctuaire"),
        ("Qui initie cette relation ?", "Qui prend l'initiative dans cette relation ?"),
        ("Dieu le Père initie et Jésus répond", "Dieu le Père prend l'initiative et Jésus répond"),
        ("le mari initie et la femme suit", "le mari prend l'initiative et la femme suit"),
        ("d'abus sur soi", "de masturbation"),
        ("Les personnes âgées subissent des abus", "Les personnes âgées sont malmenées"),
        ("relations abusives", "relations malsaines"),
        ("sur une base régulière", "régulièrement"),
        ("de faire une différence durable dans leur vie", "de transformer durablement leur vie"),
        ("le potentiel de faire une différence pour Christ", "de quoi compter pour Christ"),
        ("au début de vos dévotions", "au début de votre culte personnel"),
        ("une étude dévotionnelle quotidienne", "un temps quotidien d'étude et de prière"),
        ("de nos propres dévotions personnelles", "de notre culte personnel"),
        ("une vie de dévotion plus régulière", "une vie de prière plus régulière"),
        ("dans le cadre de mes dévotions quotidiennes", "pendant mon culte personnel de chaque jour"),
        ("à travers nos dévotions personnelles et notre étude biblique", "par notre culte personnel et notre étude de la Bible"),
        ("Importance de la dévotion familiale", "Importance du culte de famille"),
        ("leurs propres dévotions personnelles", "chacun son culte personnel"),
        ("Lire un livre de dévotion comme", "Lire un livre de méditations comme"),
        ("des ressources de dévotion pour votre famille", "des ressources pour le culte de famille"),
        ("Dans les grandes congrégations", "Dans les grandes églises"),
        ("de leur ancienne congrégation", "de leur ancienne église"),
        ("de leur congrégation", "de leur église"),
        ("dans toute votre congrégation", "dans toute votre église"),
        ("dans de nombreuses congrégations", "dans de nombreuses églises"),
        ("de sa congrégation", "de son église"),
        ("Combien y avait-il de congrégations en Asie", "Combien y avait-il d'églises en Asie"),
        ("Comme pour les autres congrégations", "Comme pour les autres églises"),
        ("Cette congrégation, en apparence merveilleuse", "Cette église, en apparence merveilleuse"),
        ("À qui appartiennent en dernier ressort les enfants", "À qui appartiennent, en fin de compte, les enfants"),
        ("reste une déception mortelle", "reste une tromperie mortelle"),
        ("Pensez à votre agenda de la journée", "Pensez à votre programme de la journée"),
        ("réclamez-les pour vous-même", "faites-les vôtres"),
        ("des promesses à réclamer", "des promesses à saisir"),
        ("Réclamez la promesse d'", "Appuyez-vous sur la promesse d'"),
        ("réclamez la promesse de", "appuyez-vous sur la promesse de"),
        ("nous réClamer", "nous réclamer"),
        ("Jésus n'en a pas assumé la pénalité", "Jésus n'en a pas subi la peine"),
        ("Notre peine de mort a été assumée par Jésus", "Notre peine de mort, c'est Jésus qui l'a subie"),
        ("Paul a délivré un message plus profond", "Paul a transmis un message plus profond"),
        ("les ministres de l'Évangile aux jeunes", "les pasteurs envers les jeunes"),
        ("Est-ce que vous expérimentez des difficultés", "Est-ce que vous rencontrez des difficultés"),
        ("d'expérimenter le verset", "de vivre le verset"),
        ("destiné à impacter le globe", "destiné à toucher le monde entier"),
        ("partager comment il a impacté votre vie", "raconter ce qu'il a changé dans votre vie"),
        ("une seconde opportunité", "une seconde chance"),
        ("se trouve à balancer cette opportunité avec", "doit mettre cette occasion en balance avec"),
        ("une opportunité", "une occasion"), ("cette opportunité", "cette occasion"), ("l'opportunité", "l'occasion"),
        ("meilleure opportunité", "meilleure occasion"),
        ("quelle opportunité", "quelle occasion"), ("« opportunité »", "« occasion »"),
        ("des opportunités", "des occasions"), ("les opportunités", "les occasions"),
        ("Nous ne tardons pas à réaliser que", "Nous ne tardons pas à comprendre que"),
        ("Nous devons réaliser que", "Nous devons comprendre que"),
        ("il y a définitivement un coût", "il y a assurément un coût"),
        ("le retenir définitivement", "le retenir pour de bon"),
        ("Puisque notre focus cette semaine est sur la prière", "Puisque, cette semaine, notre attention se porte sur la prière"),
        ("Maintiens ton focus de prière sur le réveil.", "Continue de prier avant tout pour le réveil."),
        ("notre focus est Deutéronome", "notre passage est Deutéronome"),
        ("dévier notre attention, notre focus de Christ", "détourner notre attention de Christ"),
        ("l'importance de l'obéissance en termes de réveil", "l'importance de l'obéissance quand il s'agit de réveil"),
        ("coûteux en termes de temps", "coûteux en temps"),
        ("important en termes de mémorisation", "important pour la mémorisation"),
        ("handicapés en termes de mission", "handicapés pour la mission"),
        ("La Bible ne supporte aucunement", "La Bible n'appuie aucunement"),
        ("cesseront de supporter la Babylone", "cesseront de soutenir la Babylone"),
        ("se supporteront les uns les autres", "se soutiendront les uns les autres"),
        ("Globalement, Adam assimilait la leçon", "Dans l'ensemble, Adam apprenait la leçon"),
    ],
    "excellence/": [
        ("La recherche de l'excellence - Leçon", "À la poursuite de l'excellence - Leçon"),
        ("Poursuite de l'excellence - Leçon", "À la poursuite de l'excellence - Leçon"),
        # leçon 1
        ("nous renions la foi en un Dieu excellent", "nous renions notre foi en un Dieu d'excellence"),
        ("Dieu est excellence.", "Dieu est excellent."),
        ("laquelle vous correspond le mieux", "laquelle vous parle le plus"),
        ("Quel est l'un des titres de Dieu ?", "Quel est l'un des titres de Dieu ? (À lire dans la version King James.)"),
        ("le bronze (symbole de médiocrité)", "l'airain, c'est-à-dire le bronze (symbole de médiocrité)"),
        ("Qu'a permis Dieu à Juda ?", "Qu'est-ce que Dieu a laissé arriver à Juda ?"),
        ("Qu'est-ce que Dieu a permis qu'il arrive à Juda ?", "Qu'est-ce que Dieu a laissé arriver à Juda ?"),
        ("Quels sont ces « faux or » (le laiton) ou substituts que nous acceptons",
         "Quel est ce « faux or » (l'airain), quels sont ces substituts que nous acceptons"),
        ("Ne substituez pas le laiton à l'or", "Ne remplacez pas l'or par l'airain"),
        ("Il a substitué le laiton à l'or", "Il a remplacé l'or par l'airain"),
        ("nous succombons à ces faux or, à ces faux laiton", "nous nous contentons de ce faux or, de cet airain"),
        ("nous succombons aux faux trésors, au laiton", "nous nous contentons de faux trésors, de l'airain"),
        ("de fabriquer un bouclier en laiton ; il l'a contrefait et a tenté de dissimuler sa supercherie",
         "de fabriquer des boucliers d'airain : une imitation, pour cacher ce qu'il avait perdu"),
        ("de fabriquer un bouclier en laiton, il l'a contrefait et a essayé de le dissimuler",
         "de fabriquer des boucliers d'airain : une imitation, pour cacher ce qu'il avait perdu"),
        ("a l'apparence de la piété en reniant la véritable puissance", "a l'apparence de la piété, mais renie ce qui en fait la force"),
        ("a l'apparence de la piété en niant la puissance", "a l'apparence de la piété, mais renie ce qui en fait la force"),
        ("comme du laiton", "comme l'airain"),
        ("le laiton", "l'airain"), ("du laiton", "de l'airain"), ("au laiton", "à l'airain"), ("en laiton", "d'airain"),
        ("Le contraire de l'excellence est inférieur, de second ordre, de mauvaise qualité.",
         "Le contraire de l'excellence : ce qui est inférieur, de second ordre, de mauvaise qualité."),
        ("Un bon mot est médiocrité", "Le mot juste est « médiocrité »"),
        ("Une attitude méprisable et désinvolte", "Une attitude désinvolte et négligente"),
        ("formé par un génie mondial", "formé par un génie reconnu dans le monde entier"),
        ("père des plus sages", "fils du plus sage des hommes"),
        ("Dieu permit aux ennemis d'Israël, le roi d'Égypte,", "Dieu permit à un ennemi d'Israël, le roi d'Égypte,"),
        ("le royaume des richesses terrestres", "un royaume aux grandes richesses"),
        ("la lecture d'un livre de dévotion au lieu des dévotions matinales",
         "la lecture d'un livre de méditations au lieu d'un vrai moment personnel avec Dieu le matin"),
        # leçon 2
        ("son Église préférée de Philippes", "l'Église de Philippes, qui lui était très chère"),
        ("dans la vie moderne d'aujourd'hui", "dans la vie d'aujourd'hui"),
        ("le fondement de l'excellence, la connaissance du Christ incomparable.", "le fondement de l'excellence : rien n'égale la connaissance du Christ."),
        ("il ne chemine pas seul", "il ne cheminait pas seul"),
        ("L'excellence est l'art de surpasser les plus hauts.", "L'excellence, c'est viser plus haut que le plus haut."),
        ("Paul faisait référence à la chair humaine, ou à la confiance en ses propres capacités, à sa propre chair.",
         "Paul parlait de « la chair » : la confiance en ses propres capacités."),
        ("pensant que c'était cela, jusqu'à", "croyant l'avoir trouvée, jusqu'à"),
        ("C'est une forme sans puissance.", "C'est une apparence sans puissance."),
        ("J'ai toutes les relations dans les affaires", "J'ai des relations partout dans les affaires"),
        ("Il était passionné par l'idée d'éradiquer les chrétiens de la nation.", "Il mettait toute son ardeur à faire disparaître les chrétiens du pays."),
        ("Nous pouvons fabriquer la bonté, mais", "Nous pouvons fabriquer une bonté de façade, mais"),
        ("Nous devons payer n'importe quel prix pour Celui qui est excellent.", "Celui qui est excellent mérite que nous y mettions le prix, quel qu'il soit."),
        ("Il est en cheminement de foi.", "Il est en chemin, par la foi."),
        # leçon 3
        ("c'est commencer par visualiser la fin", "c'est commencer en ayant la fin en vue"),
        ("En commençant par visualiser la fin, on y voit plus clair", "Quand on commence avec la fin en vue, on y voit plus clair"),
        ("Qu'ont-elles dit de", "Que diraient-elles de"),
        ("Si nous ne créons pas activement nos objectifs mentalement", "Si nous ne formons pas nous-mêmes nos objectifs dans notre esprit"),
        ("Si nous ne créons pas activement nos objectifs", "Si nous ne formons pas nous-mêmes nos objectifs"),
        ("sont des visualisateurs", "savent visualiser"),
        # leçon 4
        ("Discutez en petits groupes des dix domaines dans lesquels j'ai besoin de m'améliorer ou d'aide.",
         "Parmi ces dix étapes, discutez en petits groupes de celles où vous avez besoin de progresser ou d'être aidé."),
        ("Discutez en petits groupes des dix domaines dans lesquels j'ai besoin d'amélioration ou d'aide.",
         "Parmi ces dix étapes, discutez en petits groupes de celles où vous avez besoin de progresser ou d'être aidé."),
        ("Pas 4, mais les", "Pas quatre : sept."),
        ("Trois ont décidé, mais décider ne signifie pas agir.", "Trois ont décidé, mais décider n'est pas agir."),
        ("La voie de l'excellence", "Le chemin de l'excellence"),
        ("Vous avez commencé intentionnellement, mais vous devez aussi persévérer intensément.",
         "Vous avez commencé avec une intention ; il faut maintenant persévérer avec intensité."),
        ("des apparences trompeuses, mais de la fausse qualité, comme", "de belles apparences, mais une qualité trompeuse, comme"),
        ("Sachez où vous allez, quelle est votre récompense éternelle, vous avez une motivation puissante.",
         "Quand vous savez où vous allez et quelle est votre récompense éternelle, vous avez une motivation puissante."),
        ("en ce jour final", "au dernier jour"),
        ("avoir un pied dans deux camps", "avoir un pied dans chaque camp"),
        # leçon 5
        ("voilà la véritable autogestion", "voilà ce qu'est vraiment se gérer soi-même"),
        ("une forme d'autogestion", "une façon de se gérer soi-même"),
        ("Nous pouvons choisir de gérer notre temps, le temps ou les circonstances peuvent nous gérer.",
         "Nous pouvons choisir de gérer notre temps ; sinon, ce sont le temps et les circonstances qui nous dirigent."),
        ("Dans votre/vos réponse(s) à la question 1, à quel quadrant appartient-elle/sont-elle(s) ?",
         "À quel quadrant appartient votre réponse à la question 1 ?"),
        ("Dans la leçon 3, clarifiez tellement votre vision et vos plans personnels que vous pourrez dire",
         "Comme dans la leçon 3, rendez votre vision et vos plans personnels si clairs que vous pourrez dire"),
        ("voir pièce jointe", "voir le document joint"),
        ("mais c'est le management qui les met en œuvre", "mais c'est la gestion qui les met en œuvre"),
        ("Le management est une discipline appliquée.", "La gestion, c'est la discipline mise en pratique."),
        ("nous mettons tout en œuvre pour le mettre en œuvre grâce à", "nous faisons tout pour le réaliser, grâce à"),
        ("réside dans l'organisation et l'exécution autour de priorités équilibrées", "est de s'organiser et d'agir selon des priorités équilibrées"),
        ("Enseignants, vous devez lire", "Animateurs, lisez"),
        # leçon 6
        ("L'excellence est la chose intelligente à faire", "L'excellence, c'est le choix intelligent"),
        ("est un frère destructeur", "est frère de celui qui détruit"),
        ("Suivez-vous les versets précédents ?", "Vous souvenez-vous des versets précédents ?"),
        ("Soyez excellents pour cacher les paroles dans votre cœur", "Excellez à garder ses paroles dans votre cœur"),
        ("Quels sont quelques symptômes de la stupidité ?", "À quoi reconnaît-on la stupidité ?"),
        ("Quelles sont les étapes descendantes du compromis (péché) ?", "Quelles sont les étapes de la descente dans le compromis (le péché) ?"),
        ("offrande de paix", "sacrifice de paix"),
        ("Nous pouvons choisir la distinction ou l'anéantissement.", "Nous pouvons choisir de nous distinguer ou de nous éteindre."),
        ("Nous pouvons choisir l'excellence ou l'anéantissement.", "Nous pouvons choisir de nous distinguer ou de nous éteindre."),
        ("L'excellence est une forme de distinction.", "L'excellence nous distingue."),
        ("La médiocrité est synonyme d'extinction.", "La médiocrité nous éteint."),
        ("La médiocrité est synonyme d'anéantissement.", "La médiocrité nous éteint."),
        ("La relation de l'excellence", "L'excellence dans les relations"),
        ("La relation d'excellence", "L'excellence dans les relations"),
        ("de grands imbéciles ont commis des erreurs stupides", "des hommes pourtant remarquables ont commis des erreurs stupides"),
        ("Rester longtemps tard dans la nuit est une recette pour le désastre.", "Traîner tard dans la nuit, c'est aller au désastre."),
        ("Remarquez la partie inférieure de l'esprit.", "Remarquez : ce sont les penchants les plus bas qui sont visés."),
        ("pour rabaisser les gens", "pour faire tomber les gens"),
        ("la dévotion matinale", "le moment personnel avec Dieu le matin"),
        # leçon 7
        ("Règles de base pour les mauvaises habitudes d'écoute", "Les mauvaises habitudes d'écoute"),
        ("2) raisonner", "2) argumenter"),
        ("les phrases à la première personne", "les phrases en « je »"),
        ("Présentations à la première personne", "Les phrases en « je »"),
        ("L'orateur", "Celui qui parle"), ("L'auditeur", "Celui qui écoute"),
        ("rassurés que vous les comprenez", "rassurés de voir que vous les comprenez"),
        ("se sentent connectés à vous", "se sentent proches de vous"),
        ("3) asseyez-vous attentivement", "3) tenez-vous attentif"),
        ("essayez de ressentir les sentiments de celui/celle-ci", "essayez de ressentir ce qu'il ressent"),
        ("jusqu'à ce qu'il/elle ait fini", "jusqu'à ce que l'autre ait fini"),
        ("Examinez les six méthodes de dépôt", "Regardez les six façons d'alimenter le compte"),
        ("pour réaliser des dépôts positifs", "pour alimenter ce compte"),
    ],
}


# Relecture phrase à phrase (à partir du 21 déc. 2026) : mêmes paires, rangées dans relecture.json (une clé par série ou
# par document) et appliquées après TRADUCTIONS, donc écrites d’après le texte déjà retouché du mode lecture.
RELECTURE = json.loads((Path(__file__).resolve().parent / "relecture.json").read_text(encoding="utf-8"))


def traduire(f, texte):
    """Applique TRADUCTIONS puis RELECTURE au HTML d’un document ; renvoie le texte et le nombre de retouches faites."""
    faites = 0
    for cle, paires in list(TRADUCTIONS.items()) + list(RELECTURE.items()):
        if not (cle == "*" or f == cle or (cle.endswith("/") and f.startswith(cle))):
            continue
        for avant, apres in paires:
            motif = re.escape(html.escape(avant, quote=False))
            motif = motif.replace("'", "(?:'|’|&#x27;|&#39;)").replace("\\ ", " ").replace(" ", r"(?:\s|&nbsp;)+")
            def remplace(m, apres=apres):
                t = html.escape(apres, quote=False).replace("'", "’")
                t = re.sub(r" ([?!:;»])", " \\1", t).replace("« ", "« ")
                return t.upper() if m.group(0).upper() == m.group(0) and any(c.isalpha() for c in m.group(0)) else t
            texte, n = re.subn(motif, remplace, texte, flags=re.I)
            faites += n
    return texte, faites


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    plan = "--plan" in sys.argv
    index = {}
    if INDEX.exists():
        src = INDEX.read_text(encoding="utf-8")
        index = json.loads(src[src.index("{"):src.rindex("}") + 1])
        if not args:
            index = {f: x for f, x in index.items() if f.startswith(REFERENCES)}
    stats = collections.Counter()
    for s, l, d in catalogue():
        f = d.get("f")
        if not f or (args and f not in args):
            continue
        if d.get("format") in EXCLUS_FORMATS or f in EXCLUS:
            stats["exclus"] += 1
            index.pop(f, None)
            continue
        from fiches import fiche
        r = fiche(f)
        if r:                                           # texte remis en page à la main : il remplace la conversion
            if plan:
                print(r["html"])
                continue
            (SORTIE / f"{f}.html").write_text(r["html"] + "\n", encoding="utf-8")
            index[f] = {"q": r["q"], "s": r["s"]}
            stats["à la main"] += 1
            continue
        if f.startswith(REFERENCES):
            stats["pages de référence"] += 1
            continue
        titres = ([s["titre"]] + ([l["titre"]] if l else []) + (l.get("autres_titres", []) if l else [])
                  + ([d.get("titre")] if d.get("titre") else [])
                  + ([d["libelle"]] if d.get("libelle") else []) + ["Fiche du participant", "Guide de l’animateur", "Guide de l'animateur"])
        role = "animateur" if (d.get("role") == "animateur" or "réponses" in (d.get("libelle") or "").lower()) else "participant"
        if f.startswith("fast-leaders/") or (f.startswith("fast-") and l is None):
            role = "animateur"      # manuel, couverture, illustrations FAST : à lire, rien à remplir
        try:
            r = convertir(f, titres, role, plan=plan)
        except Exception as e:  # noqa: BLE001
            print("ÉCHEC", f, e)
            stats["echec"] += 1
            continue
        if plan:
            continue
        if not r:
            stats["sans texte"] += 1
            index.pop(f, None)
            continue
        index[f] = {"q": r["q"], "s": r["s"]}
        stats["ok"] += 1
    if not plan:
        # l’empreinte de chaque texte (champ h) : son adresse la porte, et un texte inchangé n’est pas retéléchargé
        from empreintes import ecrire, poser
        ecrire(poser(index))
    print(dict(stats))


if __name__ == "__main__":
    main()
