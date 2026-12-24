#!/usr/bin/env python3
"""Études mises en page à la main : un texte balisé (outils/lecture/textes/<document>.txt) → la page du mode lecture.

Les 36 dépliants « En quête de certitude » sont trop découpés pour convertir.py : colonnes autour d'une photo, citation
en marge, filets, schémas dessinés avec des mots. Leur texte est repris ici, une ligne par idée ; quand ce fichier existe,
il remplace la conversion du PDF (convertir.py l'appelle).

    =soustitre Des repères…            le sous-titre de l'étude
    ? 3 | La question ? Jean 17:5      question numérotée (ce qui suit, jusqu'à la prochaine ligne ordinaire, lui appartient) ;
                                       le numéro peut être une lettre (? a | …)
    # 9 | Une question à plusieurs volets   sans case : ce sont ses volets a, b, c, ou ses cartes, qui en ont
    La Bible répond :                  intitulé de la case de réponse (toute ligne finissant par « : » juste après la question)
    - Jean 4:6                         une ligne à remplir, avec son intitulé (« - » seul : a, b, c…)
    ☐ Oui                              une case à cocher (après une question ou « MA DÉCISION »)
    • un point                         liste simple
    > une phrase                       citation en marge
    ## Un titre                        intertitre
    MA DÉCISION                        l'engagement qui suit reçoit sa case (MA PRIÈRE : une citation)
    =image img-1.webp                  image déjà rangée dans lecture/<document>/
    =galerie img-1.webp | img-2.webp   plusieurs images sur une rangée
    =tableau … =fin                    tableau, colonnes séparées par « | » (première ligne : les titres ; une première colonne
                                       « Code » se remplit : ses rangées sont « | Cause | Effet »)
    =tableau sans titres … =fin        le même, quand la première ligne n'est pas une ligne de titres
    =frise Titre … =fin                étapes l'une sous l'autre : intitulé | précision
    =serie Série 1                     groupe de lignes à remplir (les groupes se placent côte à côte)
    =equation Être vivant              … + … = Être vivant, à compléter
    =dessin abime | escalier           schéma redessiné (SVG, aux couleurs de l'étude)
    =numeros a | b | c                 liste numérotée courte
    =cartes … =fin                     des vignettes : « dessin:porte | [[Pâque]] | 15 nisan / Lévitique 23:5 » (ou une image du
                                       document, ou « assets:sanctuaire-8.webp »)
    =matrice Urgent | Non urgent … =fin   deux lignes « Important | un ; deux | trois ; quatre » : les quadrants I à IV
    =mode I IV | Un titre … =fin       un de ces quadrants (ou deux) et ce qu'il donne : du texte, puis « • … »
    =mentions © …                      pied de l'étude
    **gras** et _italique_ dans une ligne ; les références bibliques deviennent des liens ; [un titre](serie/etude) mène à
    une autre étude.

Une série a parfois deux versions de chaque leçon, « participant » et « réponses » : un seul texte, sans ce suffixe, donne
les deux (textes/enfants/02-….txt → 02-…-participant et 02-…-reponses). Ce qui suit « => » n'est que pour l'animateur
(dans une étude en une seule version, la réponse « => … » est montrée à tous, sous la case) :
    =coches Objectifs de la semaine    intertitre, puis ses cases à cocher (☐ … ; « ☐ {3} … » : la case n° 3, quand l'ordre a changé) ;
                                       « =coches » seul : pas d'intertitre (des cases à part de la question qui précède)
    =verset Jean 3:16 | « … »          le verset à mémoriser, puis l'intertitre « La leçon »
    ? | La question ?                  question sans numéro
    | « Faisons l'homme [[à notre image]] »   dans le cadre de la question : le blanc à remplir, ou la réponse écrite
                                       (« [[b…~besoin]] » : le blanc montre les premières lettres, quand l'original les donne)
    | • Genèse 1:29                    dans le cadre de la question : une liste
    =mots action | expérience          les mots proposés pour ces blancs
    - Genèse 1:29 => La réponse        une ligne à remplir ; l'animateur lit la réponse à la place (« => + La réponse » :
                                       il lit aussi l'intitulé ; « => Ceci => Cela => • Un point » : une réponse en plusieurs paragraphes)
    + Tenez vos promesses… => La réponse      un volet : son texte est montré aux deux, avec sa case ou sa réponse
    ☐ Une affirmation => Erreur        à cocher ; l'animateur lit le corrigé
    => La réponse attendue             un paragraphe de la réponse (=> • … : une liste ; => ◦ … : une liste sous ce point ; => 1. … => 2. … : une liste numérotée)
    =animateur Une remarque            réservé à l'animateur (plusieurs lignes de suite : un seul cadre ; « • … », « 1. … » : des listes)
    ### Un titre                       petit intertitre ;  1. 2. 3. : liste numérotée
    =styles                            le tableau des quatre styles parentaux
    =vf 7 | Une affirmation => Faux    vrai ou faux : deux choix ; l'animateur voit le bon
    =ouinon 7 | Une question           « Oui » ou « Non », de même (le numéro est facultatif)
    =quiz 7 | Une question             puis ses choix (☐ …) : une seule réponse
    =notes                             une case libre, « Mes notes »
    =libre                             une case libre, sans titre (après des cases à cocher)
    =score 25                          « Mon score : … / 25 », à écrire (rien pour l'animateur)
    =poeme … =fin                      un poème : une strophe par ligne, « / » entre deux vers
    =plan … =fin                       un plan : « A. … », puis « 1. … », « i. … », « a. … », « 1) … », chaque niveau en retrait d'une espace de plus
    =classer                           puis « - Tite 2:6 | « … » => 3, 7 » : des versets à classer sous les questions de l'étude
    =source chap. 1, p. 7              d'où le texte est adapté (LIVRE_SOURCE, ou « titre | précision »)
    =abreviations AH CG                les livres cités en abrégé

    =partie Un titre                   grand titre (« Questions », « Pour aller plus loin ») au-dessus des intertitres

Un livre entier (textes/trinite/16-….txt) :
    =chapitre 3 | Un titre             un chapitre : l'étude est lue chapitre par chapitre (app.js, enParties)
    >> « … » — Jésus-Christ, p. 530.   un extrait cité, en retrait, avec sa source ; « >>> … » : son paragraphe suivant
    =note Un mot de service            en petit, comme les sources
    =signature L'éditeur, | caché en Christ   une lettre signée
    =lire Genèse 22:1-19               le récit à lire avant l'étude
    =lexique … =fin                    un glossaire : « Agneau | Jésus / sacrifice | Jean 1:29 » (les textes sont facultatifs)
    =paires … =fin                     deux colonnes de références autour d'un mot : « Luc 18:19 | bon | Romains 7:12 »
    **À noter** — Une remarque         une remarque de l'auteur, tenue à part par un trait (de même dans les textes convertis)

Les cases gardent les numéros qu'elles avaient (« numeros.json » : pour chaque question, dans l'ordre, ses anciens
numéros ; ou bien {"cles": …, "blancs": …, "avant": …} : les numéros des cases et ceux des blancs dans l'ordre de la page,
« b4 » étant une case qui était le blanc n° 4, et, pour un cadre, les anciennes cases qui n'existent plus), pour que les
réponses déjà écrites sur les téléphones restent sous leur question.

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
from dessins import DESSINS                # noqa: E402

ENGAGEMENTS = {"MA DÉCISION": "Ma décision", "MA PRIÈRE": "Ma prière", "MA RÉPONSE": "Ma réponse", "MON ENGAGEMENT": "Mon engagement"}
SUFFIXES = re.compile(r"(?:-fiche-du|-guide-de-l)?-(participant|reponses|animateur)(-\d)?$")
SEULS = {"decouvrir/ressources-pour-l-animateur"}      # une seule version, malgré son nom : ses cases s'écrivent, et la réponse suit
LIVRE_SOURCE = "Comment aider votre enfant à vraiment aimer Jésus"
LIVRES = {
    "AH": "_Le Foyer chrétien_ (The Adventist Home)", "CG": "_Child Guidance_ (« Guide de l’enfant »)", "DA": "_Jésus-Christ_ (The Desire of Ages)",
    "PP": "_Patriarches et prophètes_", "Éd": "_Éducation_", "Te": "_Temperance_ (« Tempérance »)",
    "CSW": "_Counsels on Sabbath School Work_ (« Conseils sur l’école du sabbat »)", "PaM": "_Pastoral Ministry_ (« Le ministère pastoral »)",
    "PCP": "_Peter’s Counsel to Parents_ (« Les conseils de Pierre aux parents »)",
}
LIVRES_AUTRES = {"HH": "_Comment aider votre enfant à vraiment aimer Jésus_, de Donna J. Habenicht"}
STYLES = [("Contrôle élevé", ("Démocratique", "Bienveillant et affectueux", "Fixe des limites", "Éduque en guidant", "Communication ouverte"),
           ("Autoritaire", "Strict et inflexible", "Attentes élevées", "Punit plutôt qu’il n’éduque", "Mère « tigre »")),
          ("Contrôle faible", ("Permissif", "Bienveillant et affectueux", "Limites rares ou incohérentes", "Joue le rôle d’un ami plutôt que celui d’un parent"),
           ("Négligent, désengagé", "Détaché sur le plan affectif", "Centré sur lui-même", "Limites incohérentes ou absentes", "Peu d’échanges"))]


SIGLES = "|".join(sorted(list(LIVRES) + list(LIVRES_AUTRES), key=len, reverse=True))
RENVOI = re.compile(rf"\b({SIGLES}) (chap\. |p\. )?(\d[\d.]*(?:-\d[\d.]*)?(?:, (?:p\. )?\d[\d.]*(?:-\d[\d.]*)?)*)")


QUADRANTS = ("I", "II", "III", "IV")


EXPOSANTS = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")


def texte(t):
    """une ligne : gras, références liées"""
    t = RENVOI.sub(lambda m: m.group(0).replace(m.group(1) + " ", m.group(1) + "\u00a0", 1).replace("chap. ", "chap.\u00a0").replace("p. ", "p.\u00a0"), t)
    h = html.escape(t.strip(), quote=False)
    h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h)
    h = re.sub(r"(?<![\w_])_([^_]+)_(?![\w_])", r"<em>\1</em>", h)
    # ¹ ² ³… après un mot ou des guillemets : un appel de note (pas « m² »)
    h = re.sub(r"(?<!\bm)(?<!\b[ckd]m)([¹²³⁴⁵⁶⁷⁸⁹⁰]+)", lambda m: f"<sup>{m.group(1).translate(EXPOSANTS)}</sup>", h)
    # [un titre](serie/etude) : lien vers une autre étude
    h = re.sub(r"\[([^\]]+)\]\(([a-z-]+/[\w-]+)\)", r'<span class="lec-renvoi"><a href="#/lire/\2">\1</a></span>', h)
    # dans le nom d'une étude (« Daniel 1 »), pas de lien vers la Bible
    return "".join(x if x.startswith('<span class="lec-renvoi">') else _lier(x) for x in re.split(r'(<span class="lec-renvoi">.*?</span>)', h))


class Fiche:
    def __init__(self, doc, numeros, animateur=False, seul=False):
        self.doc, self.animateur, self.seul = doc, animateur, seul
        self.sortie, self.rang, self.titres, self.coches, self.blancs = [], -1, 0, 0, 0
        self.cles = self.anciens_blancs = None
        self.avant = numeros.get("avant", {}) if isinstance(numeros, dict) else {}
        self.vf = numeros.get("vf", {}) if isinstance(numeros, dict) else {}
        self.jugees = 0                                   # affirmations « vrai ou faux »
        if isinstance(numeros, dict):
            self.cles, self.anciens_blancs, self.numeros = list(numeros["cles"]), list(numeros["blancs"]), []
            chiffres = [int(re.sub(r"\D", "", str(n))) for n in self.cles if n is not None and not str(n).startswith("b")]
            self.suivant = max(chiffres + numeros.get("pris", []), default=0)
            self.dernier_blanc = max([n for n in self.anciens_blancs if n] + numeros.get("blancs_pris", []), default=0)
        else:
            self.numeros = [list(v) for v in numeros]
            self.suivant = max([n for v in numeros for n in v], default=0)

    def blanc(self):
        """le numéro du prochain mot à compléter"""
        if self.anciens_blancs is None:
            self.blancs += 1
            return self.blancs
        n = self.anciens_blancs.pop(0) if self.anciens_blancs else None
        if n is None:
            self.dernier_blanc += 1
            n = self.dernier_blanc
        return n

    def numero(self):
        if self.cles is not None:
            n = self.cles.pop(0) if self.cles else None
            if n is None:
                self.suivant += 1
                n = self.suivant
            return n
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
            m = re.match(r"\{(\d+)\} *", t)            # « ☐ {3} … » : la case garde le numéro qu'elle avait, si l'ordre a changé
            l.append(f'<li><label><input type="checkbox" data-c="{m.group(1) if m else self.coches}"><span>{texte(t[m.end():] if m else t)}</span></label></li>')
        return f'<ul class="lec-coches{classe}">' + "".join(l) + "</ul>"

    def choix(self, num, q, l, classe=""):
        """le cadre d'une question à choix"""
        self.jugees += 1
        puce = f'<span class="lec-q-num" aria-hidden="true">{num}</span>' if num else '<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>'
        return (f'<div class="lec-quiz{classe}"><p class="lec-quiz-q">{puce}<span>{texte(q)}</span></p>'
                f'<ul class="lec-coches">{"".join(l)}</ul></div>')

    def vrai_faux(self, num, q, juste, mots=("Vrai", "Faux")):
        """une affirmation à juger ; « vf » garde les blancs qu'avaient « Vrai » et « Faux » avant la remise en page"""
        l = []
        for k, mot in enumerate(mots):
            if self.animateur:
                l.append(f'<li class="lec-juste"><span class="lec-cache">Bonne réponse : </span>{mot}</li>' if mot == juste else f"<li>{mot}</li>")
                continue
            self.coches += 1
            avant = f' data-avant="b{self.vf[num][k]}"' if num in self.vf else ""
            l.append(f'<li><label><input type="checkbox" data-c="{self.coches}"{avant}><span>{mot}</span></label></li>')
        return self.choix(num, q, l, " lec-vf")

    def lignes(self, items):
        l = []
        for k, it in enumerate(items):
            n = self.numero()
            nom = texte(it) if it else f'<span class="lec-lettre">{"abcdefgh"[k]}</span>'
            l.append(f'<li><label for="q{n}">{nom}</label><textarea id="q{n}" data-q="{n}" rows="1"></textarea></li>')
        classe = " lettres" if not any(items) else " longues" if max(len(x) for x in items) > 30 else ""
        return f'<ul class="lec-lignes{classe}">' + "".join(l) + "</ul>"

    def a_completer(self, t):
        """« [[réponse]] » : un mot à écrire pour le participant, la réponse écrite pour l'animateur"""
        def trou(m):
            # « [[b…~besoin]] » : l'original donne les premières lettres du mot (montrées dans la case vide)
            debut, attendue = m.group(1).split("~", 1) if "~" in m.group(1) else ("", m.group(1))
            if self.animateur:
                return f'<strong class="lec-rempli">{attendue}</strong>'
            n = self.blanc()
            # le mot attendu (« data-r ») : app.js le reconnaît quand on l'écrit (✓), le montre à qui le demande et le dévoile à la projection
            mot = re.sub(r"<[^>]+>", "", attendue).replace('"', "&quot;")
            attendu = "" if re.fullmatch(r"[….\s_]*", mot) else f' data-r="{mot}"'
            return (f'<input class="lec-blanc" type="text" data-b="{n}"{attendu} size="{max(8, min(22, len(attendue) + 1))}"{f' placeholder="{debut}"' if debut else ""} aria-label="Mot à compléter"'
                    ' autocomplete="off" spellcheck="false">')
        h = re.sub(r"\[\[(.+?)\]\]", trou, texte(t))
        # « l’____ », « ____. », « ____-vous » : le blanc ne quitte ni son article, ni son point
        return re.sub(r"((?:[\wà-ÿ]{1,2}’)?)(<input class=\"lec-blanc\"[^>]*>)((?:-[\wà-ÿ]+)?[.,…)]*)",
                      lambda m: f'<span class="lec-un">{m.group(0)}</span>' if m.group(1) or m.group(3) else m.group(0), h)

    def avec_intitule(self, intitule, reponse):
        """« => + … » : l'animateur lit aussi l'intitulé de la ligne (une référence, devant ; un mot, au-dessus)"""
        if not reponse.startswith("+ "):
            return texte(reponse)
        a = texte(intitule)
        seule = not re.sub(r'<a class="ref".*?</a>|[\s;,]', "", a)
        court = len(reponse) <= 45 and ":" not in reponse
        return f"{a} {texte(reponse[2:])}" if seule else f"<strong>{a}</strong>{' : ' if court else '<br>'}{texte(reponse[2:])}"

    def volet(self, intitule, reponse):
        """une ligne et sa réponse ; « => Ceci => Cela => • Un point » : des paragraphes, puis une liste"""
        p = [x.strip() for x in reponse.split("=>")]
        h, puces = self.avec_intitule(intitule, p[0]), []
        for x in p[1:] + [""]:
            if x.startswith("• "):
                puces.append(f"<li>{texte(x[2:])}</li>")
                continue
            if puces:
                h, puces = h + '<ul class="lec-liste">' + "".join(puces) + "</ul>", []
            if x:
                h += f"<br>{texte(x)}"
        return h

    def reponse(self, lignes, etiquette="Réponse"):
        """le cadre de la réponse attendue ; « • » : une liste ; « 1. », « 2. »… : une liste numérotée"""
        l, puces, rangs = [f'<p class="lec-etiquette">{etiquette}</p>'], [], []
        sous = lambda p: texte(p[0]) + '<ul class="lec-liste">' + "".join(f"<li>{texte(x)}</li>" for x in p[1:]) + "</ul>"
        def vider():
            for genre, liste in (("ul", puces), ("ol", rangs)):
                if liste:
                    l.append(f'<{genre} class="lec-liste">' + "".join(f"<li>{texte(p) if isinstance(p, str) else sous(p)}</li>" for p in liste) + f"</{genre}>")
                    liste.clear()
        for x in lignes:
            if isinstance(x, str) and x.startswith("• "):
                if rangs:
                    vider()
                puces.append(x[2:])
                continue
            if isinstance(x, str) and x.startswith("◦ ") and (puces or rangs):      # une liste dans la liste
                liste = puces or rangs
                liste[-1] = ([liste[-1]] if isinstance(liste[-1], str) else liste[-1]) + [x[2:]]
                continue
            if isinstance(x, str) and x.startswith(f"{len(rangs) + 1}. ") and (rangs or f"{x[:1]}" == "1" and any(isinstance(y, str) and y.startswith("2. ") for y in lignes)):
                if puces:
                    vider()
                rangs.append(x[len(str(len(rangs) + 1)) + 2:])
                continue
            vider()
            l.append(x[0] if isinstance(x, tuple) else f"<p>{texte(x)}</p>")
        vider()
        return '<div class="lec-reponse">' + "".join(l) + "</div>"

    def cadre(self, num, q, L, i):
        """une question et tout ce qui lui appartient : phrases à compléter, lignes à remplir, volets, réponse attendue"""
        corps = [f"<p><strong>{texte(q)}</strong></p>"] if q.strip() else []      # « ? 5 | » : la phrase à compléter est elle-même la question
        pris = lambda signe: i < len(L) and (L[i].startswith(signe + " ") or L[i] == signe)
        couper = lambda x: tuple(p.strip() for p in (x.split("=>", 1) if "=>" in x else (x, "")))
        pose, reponse, blancs = False, [], False
        while i < len(L):
            if pris("|") and L[i].startswith("| • "):     # une liste, dans le cadre
                items = []
                while i < len(L) and L[i].startswith("| • "):
                    blancs = blancs or "[[" in L[i]
                    items.append(f"<li>{self.a_completer(L[i][4:])}</li>")
                    i += 1
                corps.append('<ul class="lec-liste">' + "".join(items) + "</ul>")
            elif pris("|"):
                phrase = f'<p class="lec-phrase">{self.a_completer(L[i][2:])}</p>'
                if self.animateur and reponse:            # elle suivait les lignes à remplir : elle suit leurs réponses
                    reponse.append((phrase,))
                else:
                    corps.append(phrase)
                blancs = blancs or "[[" in L[i]
                i += 1
            elif L[i].startswith("=mots "):
                if not self.animateur:
                    corps.append('<p class="lec-mots">' + " ".join(f"<span>{texte(m)}</span>" for m in L[i][6:].split("|")) + "</p>")
                i += 1
            elif pris("-") or pris("+") or pris("☐"):
                signe, items = L[i][0], []
                while pris(signe):
                    items.append(couper(L[i][1:].strip()))
                    i += 1
                pose = True
                nommes = [a for a, _ in items if a]
                if signe == "☐" and not self.animateur:
                    corps.append(self.cocher([a for a, _ in items]))
                elif signe == "☐":
                    reponse.append(('<ul class="lec-liste">' + "".join(f"<li>{texte(a)} {texte(b)}</li>" for a, b in items) + "</ul>",))
                elif signe == "-" and self.animateur and not any(b for _, b in items):      # rien à lui dire de plus : les intitulés
                    if nommes:
                        corps.append('<ul class="lec-liste">' + "".join(f"<li>{texte(a)}</li>" for a in nommes) + "</ul>")
                elif signe == "-" and self.animateur:
                    genre = "ul" if nommes else "ol"
                    reponse.append((f'<{genre} class="lec-liste">' + "".join(f"<li>{self.volet(a, b)}</li>" for a, b in items if b) + f"</{genre}>",))
                elif signe == "-":
                    corps.append(self.lignes([a or ("Autre exemple" if nommes else "") for a, _ in items]))
                elif self.animateur:
                    corps.append('<ul class="lec-volets">' + "".join(f"<li><p>{texte(a)}</p>{self.reponse([b]) if b else ''}</li>" for a, b in items) + "</ul>")
                else:
                    v = []
                    for a, b in items:
                        n = self.numero() if b else 0
                        v.append(f'<li><p>{texte(a)}</p>' + (f'<label class="lec-cache" for="q{n}">Votre réponse</label><textarea id="q{n}" data-q="{n}" rows="2" placeholder="Votre réponse"></textarea>' if b else "") + "</li>")
                    corps.append('<ul class="lec-volets">' + "".join(v) + "</ul>")
            elif pris("=>"):
                reponse.append(L[i][3:].strip())
                i += 1
            else:
                break
        cle = ""
        if self.animateur:
            # sa case n'est posée qu'à l'écran (app.js, ajouterZonesReponse) ; une question déjà remplie n'en a pas
            cle = ' data-cle=""' if blancs or any("lec-volets" in c for c in corps) else f' data-cle="{self.numero()}"'
            if reponse:
                corps.append(self.reponse(reponse))
        else:
            if not pose and not blancs:
                corps.append(self.case())
            if self.seul and reponse:                     # une étude en une seule version : la réponse suit la case
                corps.append(self.reponse(reponse))
        if str(self.rang) in self.avant:                  # anciennes cases sans suite : montrées si on y avait écrit
            cle += f' data-avant="{" ".join(map(str, self.avant[str(self.rang)]))}"'
        puce = f'<span class="lec-q-num" aria-hidden="true">{num}</span>' if num else '<span class="lec-q-num lec-q-puce" aria-hidden="true"></span>'
        self.sortie.append(f'<div class="lec-q"{cle}>{puce}<div class="lec-q-corps">{"".join(corps)}</div></div>')
        return i

    def extrait(self, t):
        """une citation : sa source (« … » — Évangélisation, 615.) est écrite plus discrètement"""
        k = t.rfind("» — ")
        k = max(k, t.rfind("»** — "))
        if k < 0:
            return texte(t)
        k = t.index("— ", k)
        ou = texte("—\u00a0" + t[k + 2:])
        court = len(re.sub(r"<[^>]+>", "", ou)) <= 26
        un = " lec-un" if court or re.fullmatch(r'—\u00a0<a class="ref"[^>]*>[^<]{1,34}</a>\.?', ou) else ""      # une source courte tient sur une ligne
        return f'{texte(t[:k])} <span class="lec-prov{un}">{ou}</span>'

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
                num = num.strip()
                anciennes = f' data-avant="{" ".join(map(str, self.avant["#" + num]))}"' if "#" + num in self.avant else ""
                S.append(f'<div class="lec-q lec-q-volets"{anciennes}><span class="lec-q-num" aria-hidden="true">{num}</span><div class="lec-q-corps"><p><strong>{texte(q)}</strong></p></div></div>')
            elif x.startswith("? ") and self.cles is not None:
                num, _, q = x[2:].partition("|")
                self.rang += 1
                i = self.cadre(num.strip(), q, L, i)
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
                        blancs.append(f'<input class="lec-blanc" type="text" data-b="{self.blanc()}" size="12" aria-label="{nom}" autocomplete="off" spellcheck="false">')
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
            elif x.startswith("=coches ") or x == "=coches":
                if x[8:]:
                    S.append(self.titre(x[8:]))
                items = []
                while i < len(L) and L[i].startswith("☐ "):
                    items.append(L[i][2:])
                    i += 1
                S.append(self.cocher(items))
            elif x.startswith("=verset "):
                ref, _, verset = x[8:].partition("|")
                S.append(self.titre("Versets à mémoriser" if re.search(r":\d+-", ref) else "Verset à mémoriser"))
                S.append(f'<blockquote class="lec-citation"><p>{texte(verset)} {texte(ref)}</p></blockquote>')
                if i < len(L) and L[i].startswith("=note "):          # une note sur le verset reste avec lui
                    S.append(f'<p class="lec-source">{texte(L[i][6:])}</p>')
                    i += 1
                if i < len(L) and not L[i].startswith("#"):
                    S.append(self.titre("La leçon"))
            elif x.startswith("=animateur "):
                paras = [x[11:]]
                while i < len(L) and L[i].startswith("=animateur "):
                    paras.append(L[i][11:])
                    i += 1
                if self.animateur:
                    S.append(self.reponse(paras, "Pour l’animateur"))
            elif x.startswith("=source "):
                titre, _, ou = x[8:].partition("|") if "|" in x else (LIVRE_SOURCE, "", x[8:])
                S.append(f'<p class="lec-source">D’après Donna J. Habenicht, <em>{texte(titre)}</em>, {texte(ou)}.</p>')
            elif x.startswith("=note "):
                S.append(f'<p class="lec-source">{texte(x[6:])}</p>')
            elif x.startswith("=abreviations "):
                noms = x[14:].split()
                egw = ", ".join(f"<strong>{n}</strong> : {texte(LIVRES[n])}" for n in noms if n in LIVRES)
                autres = "".join(f" <strong>{n}</strong> : {texte(LIVRES_AUTRES[n])}." for n in noms if n in LIVRES_AUTRES)
                S.append(f'<p class="lec-source">{egw}, d’Ellen G. White. « {[n for n in noms if n in LIVRES][0]}\u00a0160.2 » : page 160, 2<sup>e</sup> paragraphe de l’édition anglaise.{autres}</p>')
            elif x == "=classer":
                S.append('<div class="lec-table empile lec-classer"><table><tr><td>Questions</td><td>Référence</td><td>Verset</td></tr>')
                while i < len(L) and L[i].startswith("- "):
                    ref, _, reste = L[i][2:].partition("|")
                    verset, _, questions = reste.partition("=>")
                    i += 1
                    if self.animateur:
                        case = f'<strong class="lec-rempli">{questions.strip()}</strong>'
                    else:
                        case = (f'<input class="lec-blanc lec-code-saisie" type="text" data-b="{self.blanc()}" size="5" maxlength="14" inputmode="decimal" '
                                f'aria-label="Questions : {html.escape(ref.strip(), quote=True)}" autocomplete="off" spellcheck="false">')
                    S[-1] += f'<tr><td class="lec-code" data-titre="Questions">{case}</td><td class="lec-classer-ref">{texte(ref)}</td><td>{texte(verset)}</td></tr>'
                S[-1] += "</table></div>"
            elif x.startswith("=vf "):
                num, _, q = x[4:].partition("|")
                q, _, juste = q.partition("=>")
                S.append(self.vrai_faux(num.strip(), q, juste.strip()))
            elif x.startswith("=ouinon"):
                num, _, q = x[7:].partition("|")
                S.append(self.vrai_faux(num.strip(), q, "", ("Oui", "Non")))
            elif x.startswith("=quiz "):
                num, _, q = x[6:].partition("|")
                l = []
                while i < len(L) and L[i].startswith("☐ "):
                    self.coches += 1
                    l.append(f'<li><label><input type="checkbox" data-c="{self.coches}"><b class="lec-lettre">{"abcdefgh"[len(l)]}</b><span>{texte(L[i][2:])}</span></label></li>')
                    i += 1
                S.append(self.choix(num.strip(), q, l))
            elif x.startswith("=galerie "):
                from PIL import Image
                vues = []
                for nom in (n.strip() for n in x[9:].split("|")):
                    l, h = Image.open(RACINE / "lecture" / self.doc / nom).size
                    vues.append(f'<figure class="lec-img"><img src="lecture/{self.doc}/{nom}" alt="" width="{l}" height="{h}" loading="lazy" decoding="async"></figure>')
                S.append('<div class="lec-galerie">' + "".join(vues) + "</div>")
            elif x == "=libre":
                n = self.numero()
                avant = f' data-avant="{" ".join(map(str, self.avant["libre"]))}"' if "libre" in self.avant else ""
                S.append(f'<div class="lec-q lec-q-libre"{avant}><div class="lec-q-corps"><label class="lec-cache" for="q{n}">Votre réponse</label><textarea id="q{n}" data-q="{n}" rows="5" placeholder="Votre réponse"></textarea></div></div>')
            elif x == "=notes":
                n = self.numero()
                S.append(self.titre("Mes notes"))
                avant = f' data-avant="{" ".join(map(str, self.avant["notes"]))}"' if "notes" in self.avant else ""
                S.append(f'<div class="lec-q lec-q-libre"{avant}><div class="lec-q-corps"><label class="lec-cache" for="q{n}">Mes notes</label><textarea id="q{n}" data-q="{n}" rows="5" placeholder="Mes notes"></textarea></div></div>')
            elif x.startswith("=partie "):
                S.append(self.titre(x[8:], 2))
            elif x.startswith("=score "):
                sur = x[7:].strip()
                S.append(f"<p>Comptez un point par bonne réponse, sur {sur}.</p>" if self.animateur else
                         f'<p class="lec-phrase">Comptez un point par bonne réponse. Mon score : {self.a_completer("[[……]]")} / {sur}</p>')
            elif x == "=poeme":
                strophes = []
                while L[i] != "=fin":
                    strophes.append("<p>" + "<br>".join(texte(v) for v in L[i].split(" / ")) + "</p>")
                    i += 1
                i += 1
                S.append('<blockquote class="lec-citation lec-poeme">' + "".join(strophes) + "</blockquote>")
            elif x == "=plan":
                while L[i] != "=fin":
                    m = re.match(r"( *)(?:((?:[A-Z]|[a-z]+|\d+)[.)]) +)?(.+)$", L[i])
                    n = len(m.group(1)) + 1
                    marque = f'<b class="lec-marque">{m.group(2)}</b> ' if m.group(2) else ""
                    S.append(f'<p class="lec-plan n{n}">{marque}{texte(m.group(3))}</p>')
                    i += 1
                i += 1
            elif x == "=styles":
                S.append('<div class="lec-table lec-matrice"><table><tr><td></td><td>Soutien élevé</td><td>Soutien faible</td></tr>' + "".join(
                    f"<tr><td>{nom}</td>" + "".join(f"<td><strong>{c[0]}</strong><ul>" + "".join(f"<li>{t}</li>" for t in c[1:]) + "</ul></td>" for c in (a, b)) + "</tr>"
                    for nom, a, b in STYLES) + "</table></div>")
            elif x.startswith("### "):
                S.append(f"<h4>{texte(x[4:])}</h4>")
            elif re.match(r"1\. ", x) and self.cles is not None:
                items = [x[3:]]
                while i < len(L) and L[i].startswith(f"{len(items) + 1}. "):
                    items.append(L[i][len(str(len(items) + 1)) + 2:])
                    i += 1
                S.append('<ol class="lec-liste">' + "".join(f"<li>{texte(t)}</li>" for t in items) + "</ol>")
            elif x.startswith("=lire "):
                S.append(f'<p class="lec-lire"><strong>À lire</strong> {texte(x[6:])}</p>')
            elif x in ("=lexique", "=paires"):
                rangs = []
                while L[i] != "=fin":
                    rangs.append([texte(c) for c in L[i].split("|")])
                    i += 1
                i += 1
                if x == "=lexique":
                    S.append('<dl class="lec-lexique">' + "".join(f"<div><dt>{r[0]}</dt><dd>{r[1]}{f'<span>{r[2]}</span>' if len(r) > 2 else ''}</dd></div>" for r in rangs) + "</dl>")
                else:
                    S.append('<div class="lec-table lec-paires"><table>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in g) + "</tr>" for g in rangs) + "</table></div>")
            elif x.startswith("=signature "):
                S.append('<p class="lec-signature">' + "<br>".join(texte(c) for c in x[11:].split("|")) + "</p>")
            elif x.startswith("=soustitre "):
                S.append(f'<p class="lec-soustitre">{texte(x[11:])}</p>')
            elif x.startswith("=chapitre "):
                num, _, t = x[10:].partition("|")
                S.append(self.titre(f"{num.strip()}. {t.strip()}", 2).replace("<h2 ", '<h2 class="lec-chapitre" ', 1))
            elif x.startswith(">> "):
                paras = [x[3:]]
                while i < len(L) and L[i].startswith(">>> "):
                    paras.append(L[i][4:])
                    i += 1
                S.append('<blockquote class="lec-extrait">' + "".join(f"<p>{self.extrait(p)}</p>" for p in paras) + "</blockquote>")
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
                S.append(f'<figure class="lec-img{" gravure" if nom.startswith("gravure") else ""}"><img src="lecture/{self.doc}/{nom}" alt="" width="{l}" height="{h}" loading="lazy" decoding="async"></figure>')
            elif x.startswith("=dessin "):
                titre, svg = DESSINS[x[8:].strip()]
                S.append(f'<figure class="lec-schema">{re.sub(chr(10), "", svg.format(titre=titre))}</figure>')
            elif x == "=cartes":
                cartes = []
                while L[i] != "=fin":
                    ou, titre, t = (c.strip() for c in L[i].split("|"))
                    i += 1
                    if ou.startswith("dessin:"):
                        nom, svg = DESSINS[ou[7:]]
                        vue = re.sub(r"\n", "", svg.format(titre=nom))
                    else:
                        from PIL import Image
                        chemin = f"assets/images/{ou[7:]}" if ou.startswith("assets:") else f"lecture/{self.doc}/{ou}"
                        l, h = Image.open(RACINE / chemin).size
                        vue = f'<img src="{chemin}" alt="" width="{l}" height="{h}" loading="lazy" decoding="async">'
                    titre = self.a_completer(titre).replace(' class="lec-rempli"', "")
                    cartes.append(f'<div class="lec-carte">{vue}<p class="lec-carte-titre">{titre}</p><p>' + "<br>".join(texte(y) for y in t.split(" / ")) + "</p></div>")
                i += 1
                S.append('<div class="lec-cartes">' + "".join(cartes) + "</div>")
            elif x.startswith("=numeros "):
                S.append('<ol class="lec-liste lec-courte">' + "".join(f"<li>{texte(t)}</li>" for t in x[9:].split("|")) + "</ol>")
            elif x in ("=tableau", "=tableau sans titres") or x.startswith("=frise"):
                rangs = []
                while L[i] != "=fin":
                    rangs.append([texte(c) for c in L[i].split("|")])
                    i += 1
                i += 1
                if x.startswith("=frise"):
                    nom = x[6:].strip()
                    S.append((f'<p class="lec-etiquette lec-frise-titre">{texte(nom)}</p>\n' if nom else "") + '<ol class="lec-frise">'
                             + "".join(f"<li><strong>{r[0]}</strong>" + (f" <span>{r[1]}</span>" if len(r) > 1 and r[1].strip() else "") + "</li>" for r in rangs) + "</ol>")
                elif rangs[0][0] == "Code":        # la première colonne se remplit (« N », « S », « ✓ »…) ; sur téléphone, une carte par rangée
                    T = ["<tr>" + "".join(f"<td>{c}</td>" for c in rangs[0]) + "</tr>"]
                    for r in rangs[1:]:
                        n = self.blanc()
                        T.append(f'<tr><td class="lec-code" data-titre="Code"><input class="lec-blanc lec-code-saisie" type="text" data-b="{n}" size="2" maxlength="3" aria-label="Code : {html.escape(r[1], quote=True)}"'
                                 ' autocomplete="off" autocapitalize="characters" spellcheck="false"></td>' + "".join(f'<td data-titre="{t}">{c}</td>' for t, c in zip(rangs[0][1:], r[1:])) + "</tr>")
                    S.append('<div class="lec-table empile"><table>' + "".join(T) + "</table></div>")
                else:
                    tete = " sans-tete" if x.endswith("sans titres") else ""
                    S.append(f'<div class="lec-table{tete}"><table>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rangs) + "</table></div>")
            elif x.startswith("=matrice "):
                corps, k = "<tr><td></td>" + "".join(f"<td>{texte(c)}</td>" for c in x[9:].split("|")) + "</tr>", 0
                while L[i] != "=fin":
                    cote, *cases = L[i].split("|")
                    corps += f"<tr><td>{texte(cote)}</td>"
                    for c in cases:
                        corps += f"<td><strong>{QUADRANTS[k]}</strong><ul>" + "".join(f"<li>{texte(p)}</li>" for p in c.split(";")) + "</ul></td>"
                        k += 1
                    corps += "</tr>"
                    i += 1
                i += 1
                S.append(f'<div class="lec-table lec-matrice"><table>{corps}</table></div>')
            elif x.startswith("=mode "):
                ici, _, titre = x[6:].partition("|")
                dits, points = [], []
                while L[i] != "=fin":
                    (points if L[i].startswith("• ") else dits).append(L[i])
                    i += 1
                i += 1
                S.append('<div class="lec-mode"><div class="lec-grille" aria-hidden="true">'
                         + "".join(f'<b class="ici">{q}</b>' if q in ici.split() else f"<b>{q}</b>" for q in QUADRANTS)
                         + f'</div><div class="lec-mode-texte"><h4>{texte(titre)}</h4>' + "".join(f"<p>{texte(d)}</p>" for d in dits)
                         + '<ul class="lec-liste">' + "".join(f"<li>{texte(p[2:])}</li>" for p in points) + "</ul></div></div>")
            elif x.startswith("=mentions "):
                S.append('<p class="lec-credits">' + "<br>".join(html.escape(t, quote=False) for t in x[10:].split("\\n")) + "</p>")
            elif x.startswith("="):
                raise ValueError(f"{self.doc} : balise inconnue « {x} »")
            elif re.match(r"\*\*À noter\*\*[\s\u00a0]*[—:]?[\s\u00a0]*", x):
                t = re.sub(r"^\*\*À noter\*\*[\s\u00a0]*[—:]?[\s\u00a0]*", "", x)
                paras = [t] if t else []
                while not t and i < len(L) and L[i].startswith(">>"):         # la remarque est elle-même une citation
                    paras.append(L[i].lstrip(">").strip())
                    i += 1
                S.append('<p class="lec-remarque"><strong>À noter</strong> ' + "<br><br>".join(self.extrait(p) if not t else texte(p) for p in paras) + "</p>")
            else:
                S.append(f"<p>{texte(x)}</p>")
        return "\n".join(S)


def source(doc):
    """le texte d'un document : le sien, ou celui que se partagent « participant » et « réponses »"""
    for nom in (doc, SUFFIXES.sub("", doc)):
        f = TEXTES / f"{nom}.txt"
        if f.exists():
            return f
    return None


def fiche(doc):
    """Rend {html, q, s} pour un document mis en page à la main, ou None."""
    f = source(doc)
    if not f:
        return None
    numeros = json.loads((TEXTES / "numeros.json").read_text(encoding="utf-8")) if (TEXTES / "numeros.json").exists() else {}
    m = None if doc in SEULS else SUFFIXES.search(doc)
    x = Fiche(doc, numeros.get(doc, {"cles": [], "blancs": []} if f.parent.name != "quete-certitude" else []), bool(m) and m.group(1) != "participant", not m)
    h = x.construire(f.read_text(encoding="utf-8"))
    h = "\n".join(tableaux(doc, blocs(h), None))
    B = blocs(h)
    en_cartes = sum(1 for a, b in zip(B, B[1:]) if "lec-q-volets" in a[:60] and b.startswith('<div class="lec-cartes"'))      # une question dont les cartes sont la réponse
    return {"html": typo(h), "q": x.rang + 1 + x.jugees + en_cartes, "s": x.titres}


def main():
    index = RACINE / "donnees" / "lecture.js"
    src = index.read_text(encoding="utf-8")
    donnees = json.loads(src[src.index("{"):src.rindex("}") + 1])
    for doc in sorted(donnees):
        r = fiche(doc)
        if not r:
            continue
        (RACINE / "lecture" / f"{doc}.html").write_text(r["html"] + "\n", encoding="utf-8")
        donnees[doc].update(q=r["q"], s=r["s"])
        print(doc, ":", r["q"], "cases,", r["s"], "titres")
    import empreintes
    empreintes.poser(donnees)
    empreintes.ecrire(donnees)


if __name__ == "__main__":
    main()
