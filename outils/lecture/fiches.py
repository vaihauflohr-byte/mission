#!/usr/bin/env python3
"""Études mises en page à la main : un texte balisé (outils/lecture/textes/<document>.txt) → la page du mode lecture.

Les 36 dépliants « En quête de certitude » sont trop découpés pour convertir.py : colonnes autour d'une photo, citation
en marge, filets, schémas dessinés avec des mots. Leur texte est repris ici, une ligne par idée ; quand ce fichier existe,
il remplace la conversion du PDF (convertir.py l'appelle).

    =soustitre Des repères…            le sous-titre de l'étude
    ? 3 | La question ? Jean 17:5      question numérotée (ce qui suit, jusqu'à la prochaine ligne ordinaire, lui appartient) ;
                                       le numéro peut être une lettre (? a | …)
    # 9 | Une question à plusieurs volets   sans case : ce sont ses volets a, b, c qui en ont une
    La Bible répond :                  intitulé de la case de réponse (toute ligne finissant par « : » juste après la question)
    - Jean 4:6                         une ligne à remplir, avec son intitulé (« - » seul : a, b, c…)
    ☐ Oui                              une case à cocher (après une question ou « MA DÉCISION »)
    • un point                         liste simple
    > une phrase                       citation en marge
    ## Un titre                        intertitre
    MA DÉCISION                        l'engagement qui suit reçoit sa case (MA PRIÈRE : une citation)
    =image img-1.webp                  image déjà rangée dans lecture/<document>/
    =tableau … =fin                    tableau, colonnes séparées par « | » (première ligne : les titres)
    =frise Titre … =fin                étapes l'une sous l'autre : intitulé | précision
    =serie Série 1                     groupe de lignes à remplir (les groupes se placent côte à côte)
    =equation Être vivant              … + … = Être vivant, à compléter
    =dessin abime | escalier           schéma redessiné (SVG, aux couleurs de l'étude)
    =numeros a | b | c                 liste numérotée courte
    =mentions © …                      pied de l'étude
    **gras** et _italique_ dans une ligne ; les références bibliques deviennent des liens.

Les cases gardent les numéros qu'elles avaient (« numeros.json » : pour chaque question, dans l'ordre, ses anciens
numéros), pour que les réponses déjà écrites sur les téléphones restent sous leur question.

    python3 outils/lecture/fiches.py            # refait toutes les fiches (puis empreintes.py)
"""
import html
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
TEXTES = ICI / "textes"
sys.path.insert(0, str(ICI))
from reprises import blocs, tableaux, typo  # noqa: E402
from versets import lier as _lier          # noqa: E402

ENGAGEMENTS = {"MA DÉCISION": "Ma décision", "MA PRIÈRE": "Ma prière", "MA RÉPONSE": "Ma réponse", "MON ENGAGEMENT": "Mon engagement"}
DESSINS = {
    # l'homme d'un côté, Dieu de l'autre, le péché entre les deux
    "abime": ("L’homme pécheur et Dieu saint, séparés par le péché", """<svg viewBox="0 0 360 190" role="img" aria-label="{titre}">
<path d="M0 74h128c7 0 9 6 7 12l-6 18c-2 7 5 12 6 20l4 22c1 9-6 14-4 23l5 21H0z" fill="var(--l-accent)"/>
<path d="M360 74H236c-7 0-10 5-8 12l5 16c2 8-6 13-7 21l-3 24c-1 9 5 13 4 22l-4 21h137z" fill="var(--l-accent)" opacity=".32"/>
<g fill="var(--l-accent)"><circle cx="92" cy="19" r="8"/><path d="M83 30h18c4 0 6 3 6 7v14c0 3-5 3-5 0v-9h-1v32h-7V55h-4v19h-7V42h-1v9c0 3-5 3-5 0V37c0-4 2-7 6-7z"/></g>
<g font-family="Atkinson Hyperlegible,sans-serif" font-weight="700" text-anchor="middle"><g fill="var(--l-fond)"><text x="62" y="126" font-size="21">Homme</text><text x="62" y="149" font-size="15">pécheur</text></g>
<g fill="var(--l-texte)"><text x="296" y="126" font-size="21">Dieu</text><text x="296" y="149" font-size="15">saint</text><text x="182" y="60" font-size="16">péché</text></g></g>
<path d="M182 70v84" stroke="var(--l-accent)" stroke-width="2" stroke-dasharray="3 6" stroke-linecap="round"/></svg>"""),
    # d'Éden au ciel : la chute, la croix, le rétablissement
    "escalier": ("D’Éden au ciel : la chute, puis le rétablissement par la croix", """<svg viewBox="0 0 360 190" role="img" aria-label="{titre}">
<path d="M8 62h28v22h24v22h24v22h24v22h144v-22h24v-22h24v-22h24V62h28" fill="none" stroke="var(--l-accent)" stroke-width="3" stroke-linejoin="round"/>
<path d="M36 62h288" stroke="var(--l-accent)" stroke-width="2" stroke-dasharray="3 7" stroke-linecap="round"/>
<path d="M180 24v38M166 36h28" stroke="var(--l-accent)" stroke-width="5" stroke-linecap="round"/><path d="M146 62c8-12 60-12 68 0" fill="none" stroke="var(--l-accent)" stroke-width="2.5"/>
<g fill="none" stroke="var(--l-accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M96 82l30 30M126 100v12h-12"/><path d="M234 112l30-30M252 82h12v12"/></g>
<g font-family="Atkinson Hyperlegible,sans-serif" font-weight="700" font-size="17" fill="var(--l-texte)" text-anchor="middle"><text x="24" y="48">Éden</text><text x="336" y="48">Ciel</text>
<g font-size="15"><text x="136" y="134">la chute</text><text x="222" y="134">rétablir</text></g></g></svg>"""),
}


def texte(t):
    """une ligne : gras, références liées"""
    h = html.escape(t.strip(), quote=False)
    h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h)
    h = re.sub(r"(?<![\w_])_([^_]+)_(?![\w_])", r"<em>\1</em>", h)
    return _lier(h)


class Fiche:
    def __init__(self, doc, numeros):
        self.doc, self.numeros = doc, [list(v) for v in numeros]
        self.suivant = max([n for v in numeros for n in v], default=0)
        self.sortie, self.rang, self.titres, self.coches, self.blancs = [], -1, 0, 0, 0

    def numero(self):
        l = self.numeros[self.rang] if 0 <= self.rang < len(self.numeros) else []
        if l:
            return l.pop(0)
        self.suivant += 1
        return self.suivant

    def case(self, intitule="", lignes=3):
        n = self.numero()
        if intitule:
            return f'<label class="lec-rep-titre" for="q{n}">{texte(intitule)}</label><textarea id="q{n}" data-q="{n}" rows="{lignes}" placeholder="Votre réponse"></textarea>'
        return f'<label class="lec-cache" for="q{n}">Votre réponse</label><textarea id="q{n}" data-q="{n}" rows="{lignes}" placeholder="Votre réponse"></textarea>'

    def cocher(self, items, classe=""):
        l = []
        for t in items:
            self.coches += 1
            l.append(f'<li><label><input type="checkbox" data-c="{self.coches}"><span>{texte(t)}</span></label></li>')
        return f'<ul class="lec-coches{classe}">' + "".join(l) + "</ul>"

    def lignes(self, items):
        l = []
        for k, it in enumerate(items):
            n = self.numero()
            nom = texte(it) if it else f'<span class="lec-lettre">{"abcdefgh"[k]}</span>'
            l.append(f'<li><label for="q{n}">{nom}</label><textarea id="q{n}" data-q="{n}" rows="1"></textarea></li>')
        classe = " lettres" if not any(items) else " longues" if max(len(x) for x in items) > 30 else ""
        return f'<ul class="lec-lignes{classe}">' + "".join(l) + "</ul>"

    def titre(self, t, niveau=3):
        self.titres += 1
        return f'<h{niveau} id="s{self.titres}">{texte(t)}</h{niveau}>'

    def construire(self, source):
        L = [x.rstrip() for x in source.split("\n") if x.strip()]
        i, S = 0, self.sortie
        while i < len(L):
            x = L[i]
            i += 1
            if x.startswith("# "):
                num, _, q = x[2:].partition("|")
                S.append(f'<div class="lec-q lec-q-volets"><span class="lec-q-num" aria-hidden="true">{num.strip()}</span><div class="lec-q-corps"><p><strong>{texte(q)}</strong></p></div></div>')
            elif x.startswith("? "):
                num, _, q = x[2:].partition("|")
                num, corps = num.strip(), [f"<p><strong>{texte(q)}</strong></p>"]
                self.rang += 1
                pose = False
                prise = lambda k, signe: k < len(L) and (L[k].startswith(signe + " ") or L[k] == signe)
                # l'intitulé de la case, puis les lignes à remplir, les séries, l'équation, les cases à cocher
                if i < len(L) and L[i].endswith(":") and L[i][0] not in "=?#>•-☐":
                    intitule = L[i][:-1].strip()
                    i += 1
                    if prise(i, "-"):
                        corps.append(f'<p class="lec-rep-titre">{texte(intitule)}</p>' if len(intitule) < 27 else f'<p class="lec-rep-consigne">{texte(intitule)} :</p>')
                    else:
                        corps.append(self.case(intitule))
                        pose = True
                items = []
                while prise(i, "-"):
                    items.append(L[i][2:].strip())
                    i += 1
                if items:
                    corps.append(self.lignes(items))
                    pose = True
                series = []
                while i < len(L) and L[i].startswith("=serie"):
                    nom = L[i][6:].strip()
                    i += 1
                    items = []
                    while prise(i, "-"):
                        items.append(L[i][2:].strip())
                        i += 1
                    series.append((f'<p class="lec-rep-titre">{texte(nom)}</p>' if nom else "") + self.lignes(items))
                if series:
                    corps.append('<div class="lec-series">' + "".join(f"<div>{s}</div>" for s in series) + "</div>")
                    pose = True
                if i < len(L) and L[i].startswith("=equation"):
                    blancs = []
                    for nom in ("Premier élément", "Second élément"):
                        self.blancs += 1
                        blancs.append(f'<input class="lec-blanc" type="text" data-b="{self.blancs}" size="12" aria-label="{nom}" autocomplete="off" spellcheck="false">')
                    corps.append(f'<p class="lec-equation">{blancs[0]} <span>+</span> {blancs[1]} <span>=</span> <strong>{texte(L[i][9:])}</strong></p>')
                    i += 1
                    pose = True
                items = []
                while prise(i, "☐"):
                    items.append(L[i][2:])
                    i += 1
                if items:
                    corps.append(self.cocher(items))
                    pose = True
                if not pose:
                    corps.append(self.case())
                S.append(f'<div class="lec-q"><span class="lec-q-num" aria-hidden="true">{num}</span><div class="lec-q-corps">{"".join(corps)}</div></div>')
            elif x.startswith("=soustitre "):
                S.append(f'<p class="lec-soustitre">{texte(x[11:])}</p>')
            elif x.startswith("> "):
                S.append(f'<blockquote class="lec-citation"><p>{texte(x[2:])}</p></blockquote>')
            elif x.startswith("## "):
                S.append(self.titre(x[3:]))
            elif x.startswith("• "):
                items = [x[2:]]
                while i < len(L) and L[i].startswith("• "):
                    items.append(L[i][2:])
                    i += 1
                S.append('<ul class="lec-liste">' + "".join(f"<li>{texte(t)}</li>" for t in items) + "</ul>")
            elif x in ENGAGEMENTS:
                S.append(self.titre(ENGAGEMENTS[x]))
                if x == "MA PRIÈRE":
                    S.append(f'<blockquote class="lec-citation"><p>{texte(L[i])}</p></blockquote>')
                    i += 1
                else:
                    items = [L[i].lstrip("☐ ")]
                    i += 1
                    while i < len(L) and L[i].startswith("☐ "):
                        items.append(L[i][2:])
                        i += 1
                    S.append(self.cocher(items, " lec-decision"))
            elif x.startswith("=image "):
                from PIL import Image
                nom = x[7:].split()[0]
                l, h = Image.open(RACINE / "lecture" / self.doc / nom).size
                S.append(f'<figure class="lec-img"><img src="lecture/{self.doc}/{nom}" alt="" width="{l}" height="{h}" loading="lazy" decoding="async"></figure>')
            elif x.startswith("=dessin "):
                titre, svg = DESSINS[x[8:].strip()]
                S.append(f'<figure class="lec-schema">{re.sub(chr(10), "", svg.format(titre=titre))}</figure>')
            elif x.startswith("=numeros "):
                S.append('<ol class="lec-liste lec-courte">' + "".join(f"<li>{texte(t)}</li>" for t in x[9:].split("|")) + "</ol>")
            elif x == "=tableau" or x.startswith("=frise"):
                rangs = []
                while L[i] != "=fin":
                    rangs.append([texte(c) for c in L[i].split("|")])
                    i += 1
                i += 1
                if x.startswith("=frise"):
                    nom = x[6:].strip()
                    S.append((f'<p class="lec-etiquette lec-frise-titre">{texte(nom)}</p>\n' if nom else "") + '<ol class="lec-frise">'
                             + "".join(f"<li><strong>{r[0]}</strong>" + (f" <span>{r[1]}</span>" if len(r) > 1 and r[1].strip() else "") + "</li>" for r in rangs) + "</ol>")
                else:
                    S.append('<div class="lec-table"><table>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rangs) + "</table></div>")
            elif x.startswith("=mentions "):
                S.append('<p class="lec-credits">' + "<br>".join(html.escape(t, quote=False) for t in x[10:].split("\\n")) + "</p>")
            elif x.startswith("="):
                raise ValueError(f"{self.doc} : balise inconnue « {x} »")
            else:
                S.append(f"<p>{texte(x)}</p>")
        return "\n".join(S)


def source(doc):
    f = TEXTES / f"{doc}.txt"
    return f if f.exists() else None


def fiche(doc):
    """Rend {html, q, s} pour un document mis en page à la main, ou None."""
    f = source(doc)
    if not f:
        return None
    numeros = json.loads((TEXTES / "numeros.json").read_text(encoding="utf-8")) if (TEXTES / "numeros.json").exists() else {}
    x = Fiche(doc, numeros.get(doc, []))
    h = x.construire(f.read_text(encoding="utf-8"))
    h = "\n".join(tableaux(doc, blocs(h), None))
    return {"html": typo(h), "q": x.rang + 1, "s": x.titres}


def main():
    index = RACINE / "donnees" / "lecture.js"
    src = index.read_text(encoding="utf-8")
    donnees = json.loads(src[src.index("{"):src.rindex("}") + 1])
    for f in sorted(TEXTES.rglob("*.txt")):
        doc = str(f.relative_to(TEXTES))[:-4]
        r = fiche(doc)
        (RACINE / "lecture" / f"{doc}.html").write_text(r["html"] + "\n", encoding="utf-8")
        donnees.setdefault(doc, {}).update(q=r["q"], s=r["s"])
        print(doc, ":", r["q"], "cases,", r["s"], "titres")
    import empreintes
    empreintes.poser(donnees)
    empreintes.ecrire(donnees)


if __name__ == "__main__":
    main()
