"""« Devenir un disciple incroyable » : la mise en page de la série.

Treize semaines ; pour chacune, la fiche du participant, le guide de l'animateur et une page par jour. Les pages venaient des
PDF de novembre ; leur texte a été comparé phrase par phrase, le 24 décembre 2026, avec l'original anglais (« Amazing
Disciples », édition de l'enseignant). Depuis, lecture/disciple-incroyable/ est la référence : convertir.py n'y touche plus et
les PDF en sont tirés (outils/refonte/disciple.py). Une correction se fait donc dans chaque page où la phrase se trouve (guide,
fiche, jour, quiz). reprises.py appelle disciple() après ses propres étapes ; relancer ne change plus rien.

- textes         les coquilles des PDF, les titres de livres en italique, les « ____ » d'une phrase à dire (ce n'est pas un exercice)
- jours          « Semaine 4 — jour 1 », « Phase un », « Se lier d'amitié… » : trois intertitres → un seul, celui de la bibliothèque
- guide          l'en-tête, l'auteur, « Voir aussi… » en petit ; le plan de leçon nomme chaque jour et y mène
- point_central  le verset de la semaine en citation, les lectures de la semaine en pastilles
- questions      « Réflexion — », « Discussion — » : une étiquette au-dessus de la question ; la citation qui la précède n'est plus en
                 gras ; la vraie question, restée sous le cadre, y revient ; « 1. », « 2. », « 3. » deviennent des lignes à remplir
- lectures       « Lecture — » ouvre une partie de la leçon ; le passage d'un livre est donné en citation
- citations      un paragraphe pris dans un livre, sa source plus discrète ; « Des paroles pour vivre » ; et, dans les guides, les
                 citations rendues à leur source (« — Titre, p. 9 », pris pour une puce, passait devant la citation suivante)
- listes         un point, ce qui l'explique, le point suivant… → une seule liste
- appels         « Application — », « Pratique — », « Défi de la semaine ! » → des intertitres
- combien        « (Choisissez les 2 meilleures réponses.) » après un blanc : la page en laisse alors cocher deux
"""
import html
import json
import re
import unicodedata
from pathlib import Path

SERIE = "disciple-incroyable/"
RACINE = Path(__file__).resolve().parents[2]
E = r"[\s\u00a0\u202f]*"
TIRET = E + "—" + E
NOMBRES = ["un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize"]

# ---------- les coquilles, pour toutes les pages de la série (dans le HTML) ----------
TEXTES = [
    ("porte-àporte", "porte-à-porte"), ("Qu’arrivet-il", "Qu’arrive-t-il"),
    ("Service <em>Chrétien, </em>p.", "<em>Service chrétien</em>, p."), ("<em>Service Chrétien</em>", "<em>Service chrétien</em>"),
    ("Christian <em>Experience and Teachings of Ellen G. White</em>", "<em>Christian Experience and Teachings of Ellen G. White</em>"),
    ("Élevez-le <em>haut</em>", "<em>Lift Him Up</em>"), ("Vers <em>Jésus</em>", "<em>Vers Jésus</em>"),
    ("Sermons 2864-2915)._</em>", "Sermons 2864-2915</em>)."), ("Sermons 2864-2915).</em>", "Sermons 2864-2915</em>)."),
    ("Réfléchissez — Quelques choses À FAIRE", "Quelques choses à faire"), ("Réfléchissez — quelques choses à ne PAS FAIRE", "Quelques choses à ne pas faire"),
    ("Réfléchissez — Quelques choses à ne PAS FAIRE", "Quelques choses à ne pas faire"),
    ("Votre Passé", "Votre passé"), ("Comment Vous Avez Trouvé Jésus", "Comment vous avez trouvé Jésus"), ("Votre Vie Maintenant en Christ", "Votre vie maintenant en Christ"),
    ("Appel et Décision", "Appel et décision"), ("Feel (Ressentir) —", "<strong>Feel</strong> (ressentir) :"), ("Felt (Ressenti) —", "<strong>Felt</strong> (ressenti) :"),
    ("Found (Trouvé) —", "<strong>Found</strong> (trouvé) :"),
    ("<strong>Feel </strong>(Ressentir) —", "<strong>Feel</strong> (ressentir) :"), ("<strong>Felt </strong>(Ressenti) —", "<strong>Felt</strong> (ressenti) :"),
    ("<strong>Found </strong>(Trouvé) —", "<strong>Found</strong> (trouvé) :"),
    ("<li value=\"1\">CHRIST — ", "<li value=\"1\"><strong>Christ.</strong> "), ("<li value=\"2\">CROIX — ", "<li value=\"2\"><strong>Croix.</strong> "),
    ("<li value=\"3\">COMMANDEMENTS — ", "<li value=\"3\"><strong>Commandements.</strong> "), ("<li value=\"4\">COMING AGAIN (RETOUR) — ", "<li value=\"4\"><strong>Coming again</strong> (le retour). "),
    ("can-alleviatedepression", "can-alleviate-depression"), ("caring-cure-canhelping", "caring-cure-can-helping"),
    ("Il y a trois étapes de base pour ramener", "Trois étapes de base pour ramener"),
    ("<strong>OBSTACLE N°\u00a0", "<strong>Obstacle n°\u00a0"), ("<strong>OBSTACLE N° ", "<strong>Obstacle n°\u00a0"),
]
# la fin d'un point, prise pour un paragraphe : elle retourne à son point (et la liste, coupée là, se recolle)
SUITES = ("Comment ce passage illustre-t-il la méthode", "Comment cela peut-il être changé", "Dans notre propre marche avec le Seigneur", "Invitez chaque participant à dire en quoi",
          "Vous êtes maintenant de leur côté", "Expliquez ce que vous faites et résumez", "Incluez d’autres membres qui pourraient", "« Voudriez-vous continuer l’étude maintenant")
# les phrases à dire, dont le blanc est à remplacer de vive voix : ce ne sont pas des cases
A_DIRE = [("Je m’appelle", "[prénom]"), ("et voici", "[prénom]"), ("vous présenter", "[son nom]"), ("de la part de votre", "…"), ("réellement, c’est", "…"), ("seriez-vous alors prêt à", "…")]
OUVRAGES = ["Jésus-Christ", "Les Paraboles de Jésus", "Le Ministère de la Guérison", "Le Ministère Évangélique", "Évangéliser", "Conquérants pacifiques", "Vers Jésus", "Conseils à l’Église",
            "Messages choisis", "Lift Him Up", "La Tragédie des siècles", "Éducation", "Témoignages pour l’Église", "Foi et Œuvres", "Service chrétien", "Child Guidance"]
OUVRAGE = "|".join(re.escape(x) for x in sorted(OUVRAGES, key=len, reverse=True))


def lettres(t):
    t = unicodedata.normalize("NFD", html.unescape(re.sub(r"<[^>]+>", "", t)).lower())
    t = re.sub(r"\bpremiere\b", "1re", "".join(c for c in t if not unicodedata.combining(c)))
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\bdeuxieme\b", "2e", t))


def bibliotheque():
    """{numéro de la semaine: {"titre", "jours": {n: (titre, document)}}}, d'après donnees/bibliotheque.js"""
    s = (RACINE / "donnees" / "bibliotheque.js").read_text(encoding="utf-8")
    i = s.index('"id": "disciple-incroyable"')
    s = s[s.rindex("{", 0, i):]
    serie, semaines = json.JSONDecoder().raw_decode(s)[0], {}
    for l in serie["lecons"]:
        if str(l.get("num", "")).isdigit():
            jours = {int(j["nom"].split()[1]): (j["titre"], j["docs"][0]["f"]) for j in l.get("jours", []) if re.fullmatch(r"Jour \d", j["nom"])}
            semaines[int(l["num"])] = {"titre": l["titre"], "jours": jours}
    return semaines


SEMAINES = {}


def disciple(f, B, n):
    if not f.startswith(SERIE) or f.endswith("/plan-du-cours"):
        return B
    if not SEMAINES:
        SEMAINES.update(bibliotheque())
    m = re.match(r"(\d\d)-", f[len(SERIE):])
    c = Page(f, int(m.group(1)) if m else 0, n)
    for etape in (c.textes, c.jours, c.guide, c.tableau, c.questions, c.point_central, c.appels, c.listes, c.citations, c.pensees, c.combien):
        B = etape(B)
    return B


class Page:
    def __init__(self, f, semaine, n):
        self.f, self.semaine, self.n = f, semaine, n
        self.animateur = f.endswith("-animateur")

    # ---------- la typographie et les coquilles ----------
    def textes(self, B):
        out = []
        for b in B:
            for a, x in TEXTES:
                b = b.replace(a, x)
            b = re.sub(r"<em>([^<]*?),?(?:\s|\u00a0)*</em>(?:,\s*)?(?=(?:vol|Vol|pp?)\.)", lambda m: f"<em>{m.group(1).rstrip(', ')}</em>, ", b)     # _Titre, _p. 9
            b = re.sub(r"<em>([^<]*\S)\s+</em>(?=[\wà-ÿ«(—:])", r"<em>\1</em> ", b)
            b = re.sub(r"<strong>([^<]*\S)[\s\u00a0]+</strong>(?=[\wà-ÿ«(—:A-ZÀ-Ý<])", r"<strong>\1</strong> ", b)
            b = re.sub(rf"(?<!<em>)\b({OUVRAGE})(?!</em>)(?=,(?:{E}[Vv]ol\.{E}\d+,)?{E}pp?\.)", r"<em>\1</em>", b)
            b = re.sub(r"<em>([^<]*?)(,[\s\u00a0][Vv]ol\.[\s\u00a0]?\d+)?((?:,[\s\u00a0](?:pp?\.[\s\u00a0]?[\d, -]+|Sermons \d[\d-]*))?)</em>",
                       lambda m: f"<em>{m.group(1)}</em>{m.group(2) or ''}{m.group(3).replace('Sermons', 'sermons')}" if m.group(2) or m.group(3) else m.group(0), b)
            b = re.sub(r"<em>(Lettre \d+),?((?:[\s\u00a0]\d{4})?)</em>", r"\1,\2", b).replace("Lettre 95,, 1896", "Lettre 95, 1896")
            b = re.sub(r"\bVol\.(?=[\s\u00a0]?\d)", "vol.", b)
            b = re.sub(r"\bpp?\.([\s\u00a0])(\d+(?:, \d+)+(?![\d%])|\d+-\d+)", r"pp.\1\2", b)
            b = re.sub(r"‘([^‘]*?[.!?…a-zà-ÿ])’(?![\wà-ÿ])", r"“\1”", b)                          # guillemets dans une citation
            for avant, mot in A_DIRE:
                b = re.sub(rf'({re.escape(avant)}{E})(?:<span class="lec-un">)?<input class="lec-blanc"[^>]*>([^<]*)(?:</span>)?', rf"\1{mot}\2", b)
            out.append(b)
        return out

    # ---------- le nombre de réponses demandé par un quiz ----------
    @staticmethod
    def combien(B):
        """resté dans la phrase, il n'était pas vu : la page ne laissait cocher qu'une réponse là où deux ou trois sont demandées"""
        return [re.sub(r"[\s\u00a0]*\((Choisissez les \d meilleures réponses\.)\)</span></p>", r'<span class="lec-quiz-nb">\1</span></span></p>', b) if "lec-quiz-q" in b else b for b in B]

    # ---------- les jours de la semaine ----------
    @staticmethod
    def nom(n, titre):
        """« Jour 2 : Nourrir la foi » ; « Jour 1 — Phase un : se lier d'amitié… »"""
        return f"Jour {n} {'—' if ' : ' in titre else ':'} {html.escape(titre, quote=False)}"

    def jours(self, B):
        from reprises import genre, plat
        out, k = [], 0
        while k < len(B):
            b, t = B[k], plat(B[k])
            m = re.match(r"Semaine (\d+) — jour (\d)\b(?: : )?(.*)$", t, re.I) if genre(b)[0] in ("h2", "h3") else None
            if m:
                titre = SEMAINES[int(m.group(1))]["jours"][int(m.group(2))][0]
                vu, j = lettres(m.group(3)), k + 1
                while j < len(B) and vu != lettres(titre) and (genre(B[j])[0] in ("h2", "h3") or re.fullmatch(r"<p><strong>[^<]*</strong></p>", B[j])) and lettres(titre).startswith(vu + lettres(plat(B[j]))):
                    vu += lettres(plat(B[j]))
                    j += 1
                ident = re.search(r'id="([^"]+)"', b)
                out.append(f'<h2 id="{ident.group(1)}">{self.nom(m.group(2), titre)}</h2>' if ident else f"<h2>{self.nom(m.group(2), titre)}</h2>")
                k = j
                continue
            m = re.fullmatch(r"Jour (\d) (?::|—) (.+)", t) if genre(b)[0] == "h2" and self.semaine else None
            if m and lettres(m.group(2)) == lettres(SEMAINES[self.semaine]["jours"][int(m.group(1))][0]):          # (la règle des titres « à l'anglaise » est passée par là)
                b = self.niveau(b, 2, self.nom(m.group(1), SEMAINES[self.semaine]["jours"][int(m.group(1))][0]))
            out.append(b)
            k += 1
        return out

    # ---------- l'en-tête, le guide de l'animateur ----------
    def niveau(self, b, n, t=None, classe=""):
        from reprises import interieur
        ident = re.search(r'^<h\d[^>]*id="([^"]+)"', b)
        return f'<h{n}{f" class={chr(34)}{classe}{chr(34)}" if classe else ""}{f" id={chr(34)}{ident.group(1)}{chr(34)}" if ident else ""}>{t if t is not None else re.sub("</?strong>", "", interieur(b)).strip()}</h{n}>'

    def guide(self, B):
        from reprises import genre, interieur, plat
        s = SEMAINES.get(self.semaine)
        out, suite = [], SEMAINES.get(self.semaine + 1)
        for b in B:
            g, t = genre(b)[0], plat(b)
            titre = g in ("h2", "h3")
            if titre and re.match(r"Amazing Disciples : édition pour", t):
                continue
            if titre and s and re.match(r"Semaine (?:" + "|".join(NOMBRES) + r") : ", t, re.I):
                if self.animateur:
                    out.append(self.niveau(b, 2, "La leçon de la semaine", "lec-partie"))
                continue
            if self.animateur:
                m = re.fullmatch(r"Correspond aux (pages \d+ à \d+) du manuel de leçons « Amazing Disciples »\.", t)
                if m:
                    out.append(f'<p class="lec-source">Correspond aux {m.group(1)} du manuel <em>Amazing Disciples</em>.</p>')
                    continue
                if re.match(r"Voir aussi l’Exemple de Plan de Leçon", t):
                    out.append('<p class="lec-source">Voir aussi l’exemple de plan de leçon, à la fin de ce guide.</p>')
                    continue
                m = re.match(r"<p><em>(Par [^<]{3,40}?)\s*</em>\s*(.*)</p>$", b, re.S)
                if m:
                    out.append(f'<p class="lec-source">{m.group(1)}</p>')
                    if m.group(2).strip():
                        out.append(f"<p>{m.group(2).strip()}</p>")
                    continue
                if re.fullmatch(r"<p><em>.{90,}</em></p>", b, re.S) and "</em>" not in b[7:-9] and re.search(r"\b(?:est|a|sert|voyage|passion|directrice|directeur)\b", t) and not t.startswith("«"):
                    out.append(f'<p class="lec-source">{interieur(b)[4:-5].strip()}</p>')
                    continue
                if titre and re.match(r"(?:Objectif de la leçon|Concept fondamental|Idées de discussion|Parole d’experte?|D’autres pensées à partager)", t):
                    out.append(self.niveau(b, 2, "D’autres pensées à partager et à discuter avec votre classe" if t.startswith("D’autres") else None))
                    continue
                if titre and re.match(r"Exemple de plan de leçon|Quiz de la semaine", t):
                    out.append(self.niveau(b, 2, "Exemple de plan de leçon" if t[0] == "E" else None, "lec-partie"))
                    continue
                m = re.match(r"Discussion sur Amazing Disciples — Semaine (\d+), page (\d+)\.", t)
                if m:
                    out.append(f"<p>Discussion d’<em>Amazing Disciples</em> — semaine {m.group(1)}, page {m.group(2)}.</p>")
                    continue
                b = self.plan(b)
            if titre and re.search(r"[(]\d+ minutes[)]$", t):
                b = self.niveau(b, 3)
            if titre:
                b = re.sub(r"^(<h\d[^>]*>)<strong>([^<]*(?:<(?!/?strong)[^>]*>[^<]*)*)</strong>(</h\d>)$", r"\1\2\3", b)
            m = re.fullmatch(r"(?:<h\d[^>]*>|<p>)(?:</?(?:em|strong)>)*(Une histoire (?:du pasteur|de) [^«<]+)(?:</?(?:em|strong)>)*(.*)</\w+>", b, re.S)
            if m:
                b = f'<p class="lec-source">{m.group(1).strip()}</p>' + (f"\n<p>{m.group(2).strip()}</p>" if m.group(2).strip() else "")
            if re.fullmatch(r"\*" + E + r"Le nom a été changé\.", t):
                b = '<p class="lec-source">* Le nom a été changé.</p>'
            if re.fullmatch(r"À suivre la semaine prochaine…", t) and suite and 7 in suite["jours"]:
                b = f'<p class="lec-renvoi">À suivre la semaine prochaine : <a href="#/lire/{suite["jours"][7][1]}">{html.escape(suite["jours"][7][0], quote=False)}</a></p>'
            out.append(b)
        return out

    def plan(self, b):
        """« Jour Un — Le Dernier Message (p. 9). » → le jour, avec son lien ; « la leçon de la semaine trois, « Notre Plus Grand Besoin » »"""
        if not re.match(r"<(?:ul|ol)", b):
            return b
        jours = SEMAINES[self.semaine]["jours"]

        def jour(m):
            mot = m.group(1).lower()
            k = int(mot) if mot.isdigit() else NOMBRES.index(mot) + 1
            titre, doc = jours[k]
            lien = f'<span class="lec-renvoi"><a href="#/lire/{doc}">Jour {k}'
            if m.group(2) and lettres(m.group(2)) in (lettres(titre), lettres(titre.split(" : ")[-1])):
                return f'<li>{lien[:-6]}{self.nom(k, titre)}</a></span>{" " + m.group(3) if m.group(3) else ""}. '
            return f'<li>{lien}</a></span> : {(m.group(2) or "") + (" " + m.group(3) + ". " if m.group(3) else "")}'
        b = re.sub(r"<li>(?:<strong>)?Jour (\w+) —" + E + r"(?:</strong>" + E + r")?(?:([^<]{3,110}?)" + E + r"(\(p\.[\s\u00a0]\d+\))\." + E + r"(?:</strong>" + E + r")?)?", jour, b)
        b = b.replace("</span> : Passez en revue", "</span> : passez en revue")
        for nom in [s["titre"] for s in SEMAINES.values()] + ["Des outils à votre disposition\u202f!"]:
            b = re.sub(r"«[\s\u00a0]([^«»]{6,70}?)[\s\u00a0]»", lambda m: f"«\u00a0{html.escape(nom, quote=False)}\u00a0»" if lettres(m.group(1)) == lettres(nom) else m.group(0), b)
        return re.sub(r"<li><strong>Devoir :" + E + "</strong>" + E, "<li><strong>Devoir</strong> : ", b)

    # ---------- le tableau de Gary Gibbs, coupé en deux par un cadre vide ----------
    def tableau(self, B):
        from reprises import genre
        for k in range(len(B) - 3):
            if genre(B[k]) == ("div", ["lec-table"]) and "Un évangéliste doué" in B[k] and "lec-q-libre" in B[k + 1] and genre(B[k + 2])[1] == ["lec-table"]:
                cases = re.findall(r'data-q="(\d+)"', B[k + 1]) + (re.findall(r'data-q="(\d+)"', B[k + 3]) if "lec-q-libre" in B[k + 3] else [])
                entier = B[k].replace("</table></div>", "").replace("Après …", "Après…").replace('class="lec-table"', 'class="lec-table lec-nombres"') + re.sub(r"^<div[^>]*><table>", "", B[k + 2])
                B = B[:k] + [re.sub(r"(\d) (ans?)<", "\\1\u00a0\\2<", entier)] + B[k + (4 if "lec-q-libre" in B[k + 3] else 3):]
                for j in range(k + 1, len(B)):          # une note déjà écrite dans ces cadres reste visible sous la question suivante
                    if genre(B[j])[1][:1] == ["lec-q"]:
                        B[j] = B[j].replace('<div class="lec-q">', f'<div class="lec-q" data-avant="{" ".join(cases)}">', 1)
                        break
                break
        return B

    # ---------- les questions ----------
    def questions(self, B):
        from reprises import genre, interieur, plat
        out, k = [], 0
        while k < len(B):
            b = B[k]
            m = re.match(r'(<div class="lec-q"[^>]*>)<span class="lec-q-num lec-q-puce"[^>]*></span><div class="lec-q-corps"><p>(?:<strong>)?(Réflexion|Discussion)' + E + "(?:</strong>)?" + TIRET + r"(.*?)</p>(.*)$", b, re.S)
            if not m:
                out.append(b)
                k += 1
                continue
            cadre, nom, q, reste = m.groups()
            k += 1
            morceaux = self.separer(q.strip())
            if not morceaux[1] and k < len(B) and genre(B[k]) == ("p", []) and plat(B[k]).endswith("?") and len(plat(B[k])) < 240:
                morceaux[1] = interieur(B[k]).strip()             # la question était restée sous le cadre
                k += 1
            corps = f'<p class="lec-etiquette">{nom}</p>' + (f'<p class="lec-phrase">{morceaux[0]}</p>' if morceaux[0] else "") + (f"<p>{morceaux[1]}</p>" if morceaux[1] else "") \
                + (f'<p class="lec-phrase">{morceaux[2]}</p>' if morceaux[2] else "")
            lignes = 0
            while k + lignes < len(B) and re.fullmatch(rf"<p>{lignes + 1}\.</p>", B[k + lignes]):
                lignes += 1
            if lignes > 1:                                         # « 1. », « 2. », « 3. » : une ligne à remplir pour chacun, la première garde la case de la question
                k += lignes
                premiere = re.search(r'data-q="(\d+)"', reste)    # (dans un guide, la case n'est posée qu'à l'écran)
                cases = [premiere.group(1) if premiere else self.n.case()] + [self.n.case() for _ in range(lignes - 1)]
                reste = '<ul class="lec-lignes lettres">' + "".join(
                    f'<li><label for="q{x}"><span class="lec-lettre">{i + 1}</span></label><textarea id="q{x}" data-q="{x}" rows="2"></textarea></li>' for i, x in enumerate(cases)) + "</ul></div></div>"
            out.append(f'{cadre}<div class="lec-q-corps">{corps}{reste}')
        return out

    @staticmethod
    def separer(q):
        """[citation qui précède, question, citation qui suit] : seule la question reste en gras"""
        nu = lambda h: re.sub(r"<[^>]+>", "", h)
        for m in re.finditer(r"«(?:[^«»]|«[^«»]*»)*»(?:" + E + r"\((?:[^()]|\([^()]*\))*\))?" + E + r"\.?", q):
            if len(nu(m.group(0))) < 90:
                continue
            avant, apres = q[:m.start()].strip(), q[m.end():].strip()
            if nu(avant).endswith("?") or nu(avant).endswith("? ") or "?" in nu(avant):          # la question, puis le texte
                return ["", avant, m.group(0).strip()]
            return [(avant + " " + m.group(0)).strip(), apres, ""]
        return ["", q, ""]

    # ---------- le verset et les lectures de la semaine ----------
    def point_central(self, B):
        from reprises import genre, interieur, plat
        from versets import lier
        out, partie = [], ""
        for b in B:
            g, t = genre(b), plat(b)
            if g[0] in ("h2", "h3"):
                partie = t
            if partie == "Point central" and g == ("p", []):
                m = re.fullmatch(r"(.*»)" + E + r"\((<a class=\"ref\".*?</a>)\)\.?", interieur(b).strip(), re.S)
                if m:
                    b = f'<blockquote class="lec-citation"><p>{m.group(1)} {m.group(2)}</p></blockquote>'
            if partie == "Lectures bibliques de la semaine":
                if g == ("p", []) and t.startswith("Lisez ces passages"):
                    b = f'<p class="lec-consigne">{re.sub("</?em>", "", interieur(b)).strip()}</p>'
                elif g == ("ul", ["lec-liste"]):
                    b = re.sub(r'<a class="ref"[^>]*>Matthieu 9:1-8</a>[^<]*18[–-]22', lambda m: lier("Matthieu 9:1-8, 18-22"), b)
                    li = [y for x in re.findall(r"<li>(.*?)</li>", b, re.S) for y in re.split(r"\s*•\s*", x)]
                    b = '<ul class="lec-refs">' + "".join(f"<li>{x.strip()}</li>" for x in li) + "</ul>"
            out.append(b)
        return out

    # ---------- « Lecture — », « Application — », « Défi de la semaine ! » ----------
    def appels(self, B):
        from reprises import genre, interieur, plat
        from versets import lier
        out, k = [], 0
        while k < len(B):
            b = B[k]
            g, t = genre(b), plat(b)
            k += 1
            if g[0] in ("h2", "h3") and re.fullmatch(r"(?:Le )?Défi de la semaine\W*", t, re.I):
                out.append(self.niveau(b, 3, "Le défi de la semaine"))
                continue
            m = re.match(r"<p>(?:<strong>)?Lecture" + E + "(?:</strong>)?" + TIRET + r"(.*)</p>$", b, re.S) if g == ("p", []) else None
            if m:
                x = re.sub(r"</a>( et |[–-]| ; )(\d+(?::\d+)?(?:-\d+)?)(?![\d:])", lambda r: "</a>" + r.group(0)[4:], m.group(1).strip())
                x = re.sub(r'<a class="ref"[^>]*>(Luc 24:13-16)</a> et 27-29', lambda r: lier("Luc 24:13-16, 27-29"), x)
                nu = plat(re.sub(r"<a\b.*?</a>", "", x))
                passage = re.search(r"(?: et le passage suivant de |^De )(.*?)" + E + ":$", x)
                if passage:                                        # « … et le passage suivant de Les Paraboles de Jésus, p. 69 : »
                    x = x[:passage.start()] + (" ; " if passage.start() else "") + passage.group(1).strip()
                    out.append(self.lire(x))
                    while k < len(B) and genre(B[k]) == ("p", []) and "lec-q" not in B[k]:
                        out.append(f'<blockquote class="lec-extrait">{B[k]}</blockquote>')
                        k += 1
                        break
                elif len(nu) > 60:                                 # le texte lui-même
                    out.append(self.lire(""))
                    out.append(self.extrait(x))
                else:
                    out.append(self.lire(x))
                continue
            m = re.match(r"<p>(?:<strong>)?(Application|Pratique|Partagez|Défi de la Semaine|Réfléchissez)" + E + "!?" + E + "(?:</strong>)?(?:" + TIRET + r"|" + E + r")(?:</strong>)?(.*)</p>$", b, re.S | re.I) if g == ("p", []) else None
            if m and (m.group(1).lower() != "réfléchissez" or "—" in t[:16]):
                nom, reste = m.group(1), re.sub(r"^</strong>|<strong>$", "", m.group(2)).strip()
                reste = reste[:-9] if reste.endswith("</strong>") and "<strong>" not in reste else reste
                if nom.lower().startswith("défi"):
                    nom = "Le défi de la semaine"
                if nom.lower() == "réfléchissez" and (k < len(B) and genre(B[k])[0] in ("ul", "ol")):
                    out.append(self.n.titre(re.sub(r"</?strong>", "", reste).rstrip("… :").strip() if len(plat(reste)) < 90 else "Réfléchissez"))
                    if len(plat(reste)) >= 90:
                        out.append(f"<p>{reste}</p>")
                else:
                    out += [self.n.titre(nom[0].upper() + nom[1:].lower() if nom.isupper() else nom), f"<p>{reste}</p>"]
                continue
            if g == ("p", ["lec-etiquette"]) and "—" not in t and len(t) < 60 and t != "La Bible répond":
                out.append(self.n.titre(interieur(b).strip()))
                continue
            if g == ("p", []) and re.fullmatch(r"<p>(?:<strong>)?(Incluez-vous|Orientez vers Jésus|Et s’ils disent «[\s\u00a0]non[\s\u00a0]»[\s\u202f]\?|Comment retrouver les membres qui ne fréquentent plus l’église[\s\u202f]\?)(?:</strong>)?</p>", b):
                out.append(self.n.titre(re.sub("</?strong>", "", interieur(b)).strip()))
                continue
            out.append(b)
        return out

    @staticmethod
    def lire(x):
        return f'<p class="lec-lire"><strong>Lecture</strong>{" " + x if x else ""}</p>'

    # ---------- les listes coupées par ce qui les explique ----------
    def listes(self, B):
        from reprises import genre, interieur, plat
        # « Famille : … », « Occupation : … » ; « Étape 1 : … » ; les trois F et leur commentaire
        out, k = [], 0
        while k < len(B):
            if genre(B[k]) == ("p", []) and plat(B[k]).startswith(SUITES) and out and genre(out[-1]) in (("ul", ["lec-liste"]), ("ol", ["lec-liste"])):
                out[-1] = re.sub(r"</li></(\w+)>$", lambda m: f" {interieur(B[k]).strip()}</li></{m.group(1)}>", out[-1])
                k += 1
                if k < len(B) and genre(B[k]) == genre(out[-1]):
                    out[-1] = re.sub(r"</\w+>$", "", out[-1]) + re.sub(r"^<[^>]+>", "", B[k])
                    k += 1
                continue
            if genre(B[k]) == ("ul", ["lec-liste"]) and out and genre(out[-1]) == ("ul", ["lec-liste"]):
                out[-1] = out[-1][:-5] + re.sub(r"^<ul[^>]*>", "", B[k])
                k += 1
                continue
            j = k
            while j < len(B) and genre(B[j]) == ("p", []) and re.match(r"<p><strong>[^<]{3,30}</strong>[\s\u00a0]:", B[j]):
                j += 1
            if j - k >= 3:
                out.append('<ul class="lec-liste">' + "".join(f"<li>{interieur(x).strip()}</li>" for x in B[k:j]) + "</ul>")
                k = j
                continue
            j, points = k, []
            while j + 1 < len(B) and re.match(r"<p><strong>(?:Feel|Felt|Found)</strong>", B[j]) and genre(B[j + 1]) == ("p", []):
                points.append(f"<li>{B[j]}{B[j + 1]}</li>")
                j += 2
            if len(points) == 3:
                out.append('<ul class="lec-liste lec-points">' + "".join(points) + "</ul>")
                k = j
                continue
            j = k
            while j < len(B) and genre(B[j]) == ("p", []) and re.match(rf"<p>(?:<strong>)?Étape {j - k + 1}[\s\u00a0]:", B[j]):
                j += 1
            if j - k >= 3:
                out.append('<ol class="lec-liste">' + "".join(f'<li value="{i + 1}">{re.sub(r"^(?:<strong>)?Étape .[^:]*:[ ]*(?:</strong>)?", "", interieur(x).replace(chr(160), " ")).strip()}</li>' for i, x in enumerate(B[k:j])) + "</ol>")
                k = j
                continue
            j = k
            while j < len(B) and genre(B[j]) == ("p", []) and 8 < len(plat(B[j])) < 80 and plat(B[j]).endswith("?") and not re.match(r"[«]", plat(B[j])):
                j += 1
            if j - k >= 3 and self.f.endswith(("introduction", "participant", "animateur")):
                out.append('<ul class="lec-liste">' + "".join(f"<li>{interieur(x).strip()}</li>" for x in B[k:j]) + "</ul>")
                k = j
                continue
            out.append(B[k])
            k += 1
        for k in range(len(out) - 1, 0, -1):                       # « i., ii. » sous « a. »
            if out[k].startswith('<ol class="lec-liste" type="i"') and out[k - 1].startswith('<ol class="lec-liste" type="a"'):
                out[k - 1] = re.sub(r"</li></ol>$", lambda m: out[k] + m.group(0), out[k - 1])
                del out[k]
        return self.reunir(out)

    POINT = re.compile(r'<li value="(\d+)">(.*?)</li>', re.S)

    def reunir(self, B):
        """« 1. … » ¦ ce qui l'explique ¦ « 2. … » : le numéro suivant continue la liste ; ce qu'il y a entre les deux appartient au point"""
        from reprises import genre, plat
        out, k = [], 0
        genre_de = lambda b: (re.search(r'^<ol[^>]*type="(\w)"', b) or re.match(r"()", "")).group(1) if b.startswith("<ol") else None
        while k < len(B):
            b = B[k]
            if not b.startswith('<ol class="lec-liste"') or not self.POINT.search(b) or "<p>" in b or int(self.POINT.search(b).group(1)) != 1:
                out.append(b)
                k += 1
                continue
            marque, points, dedans, j = genre_de(b), [[int(v), x, []] for v, x in self.POINT.findall(b)], 0, k + 1
            while j < len(B):
                # le prochain morceau de la même liste, sans traverser un titre, une question, une lecture
                s = j
                while s < len(B) and not (genre(B[s])[0] in ("h2", "h3", "div") or genre(B[s])[1][:1] in (["lec-lire"], ["lec-credits"])
                                          or genre_de(B[s]) == marque and B[s].startswith("<ol")):
                    s += 1
                if s >= len(B) or not (B[s].startswith("<ol") and genre_de(B[s]) == marque) or int(self.POINT.search(B[s]).group(1)) != points[-1][0] + 1:
                    break
                points[-1][2] += B[j:s]
                points += [[int(v), x, []] for v, x in self.POINT.findall(B[s])]
                dedans += 1
                j = s + 1
            if dedans or j < len(B) and genre(B[j])[0] in ("ul", "ol") and genre_de(B[j]) != marque and len(points) == 1:
                # le dernier point : une sous-liste, ou autant de paragraphes que les autres en ont
                avant = [len(p[2]) for p in points[:-1] if p[2]]
                formes = {genre(p[2][0])[0] for p in points[:-1] if p[2]}
                if j < len(B) and genre(B[j])[0] in ("ul", "ol") and formes <= {"ul", "ol"}:
                    points[-1][2].append(B[j])
                    j += 1
                elif formes == {"p"} and len(avant) == len(points) - 1:
                    combien = avant[0] if len(set(avant)) == 1 else 99          # autant que les autres ; sinon, jusqu'au prochain titre
                    while combien and j < len(B) and genre(B[j]) == ("p", []):
                        points[-1][2].append(B[j])
                        j, combien = j + 1, combien - 1
            if any(p[2] for p in points):
                for p in points:                                       # « Personne n'est exempt — Romains 3:23 » : la pastille se suffit
                    p[1] = re.sub(r'[\s\u00a0]—[\s\u00a0]*(?=<a class="ref"[^>]*>[^<]*</a>$)', " ", p[1])
                explique = any(x.startswith(("<p", "<blockquote")) for p in points for x in p[2])
                li = "".join(f'<li value="{v}">' + (f"<p>{x if '<strong>' in x else f'<strong>{x}</strong>'}</p>" if explique or p else x) + "".join(p) + "</li>" for v, x, p in points)
                out.append(f'<ol class="lec-liste lec-points"{f" type={chr(34)}{marque}{chr(34)}" if marque else ""}>{li}</ol>')
            else:
                out.append(b)
                j = k + 1
            k = j
        return out

    # ---------- les citations ----------
    SOURCE = re.compile(r"[\s\u00a0]*\(((?:[^()]|\([^()]*\))*)\)[\s\u00a0]*\.?$", re.S)
    LIVRE = re.compile(r"\bp\.|\bpp\.|\bvol\.|\b1[89]\d\d\b|Luther|Spurgeon|Graham|Livingstone|Grooms")

    def extrait(self, x, classe=""):
        """un passage de livre et sa source"""
        m = self.SOURCE.search(x)
        if m and self.LIVRE.search(m.group(1)):
            texte = x[:m.start()].strip()
            texte += "" if re.search(r"[.!?…»”](?:</\w+>)*$", texte) else "."
            source = re.sub(r"^sermon", "Sermon", m.group(1).strip())
            x = f'{texte} <span class="lec-prov">—\u00a0{source}</span>'
        return f'<blockquote class="lec-extrait{classe}"><p>{x.strip()}</p></blockquote>'

    def citations(self, B):
        from reprises import genre, interieur, plat
        out, paroles, tas = [], self.f.split("/")[1][2:8] == "-jour-" and self.f.split("/")[1][8] == "6", []
        for k, b in enumerate(B):
            g, t = genre(b), plat(b)
            if g[0] in ("h2", "h3"):
                paroles = re.match(r"Jour 6", t) is not None
                out += tas
                tas = []
            if paroles and g == ("p", []):                        # « Des paroles pour vivre » : que des citations, d'un ou de plusieurs paragraphes
                tas.append(b)
                m = self.SOURCE.search(interieur(b))
                if m and self.LIVRE.search(m.group(1)):
                    source = re.sub(r"^sermon", "Sermon", m.group(1).strip())
                    fin = interieur(b)[:m.start()].strip()
                    paras = tas[:-1] + [f'<p>{fin}{"" if re.search(r"[.!?…»”](?:</[a-z]+>)*$", fin) else "."}</p>']
                    out.append(f'<blockquote class="lec-extrait lec-parole">{"".join(paras)}<p class="lec-prov">{source}</p></blockquote>')
                    tas = []
                continue
            out += tas
            tas = []
            if g == ("p", []):
                x, m = interieur(b).strip(), self.SOURCE.search(interieur(b).strip())
                livre = m and self.LIVRE.search(m.group(1)) or m and re.fullmatch(r"p[.]?[\s\u00a0]?[\d, ]+", plat(m.group(1)))
                avant = plat(B[k - 1]) if k else ""
                entiere = re.fullmatch(r"«[^«»]*(?:«[^«»]*»[^«»]*)*»", plat(x[:m.start()])) if m else None
                if livre and (not plat(x[:m.start()]).endswith("»") and not plat(x).startswith("«") or entiere and len(t) > 150):
                    out.append(self.extrait(x))
                    continue
                if livre and avant.endswith(":") and not t.startswith("«"):          # (la citation finit elle-même par des guillemets)
                    out.append(self.extrait(x))
                    continue
                if not livre and re.search(r":$", avant) and re.search(r"p\. ?\d+, l’exprime|a écrit avec justesse", avant) and not t.startswith("«"):
                    out.append(f'<blockquote class="lec-extrait"><p>{x}</p></blockquote>')
                    continue
            out.append(b)
        return out + tas

    def pensees(self, B):
        """dans les guides, « D'autres pensées » : chaque citation retrouve sa source"""
        from reprises import genre, plat
        if not self.animateur:
            return B
        k = next((i for i, b in enumerate(B) if genre(b)[0] == "h2" and plat(b) == "D’autres pensées à partager"), None)
        if k is None:
            return B
        j = next((i for i in range(k + 1, len(B)) if genre(B[i])[0] in ("h2", "h3")), len(B))
        if not any(genre(b)[0] in ("ul", "ol") for b in B[k + 1:j]):
            return B
        # le texte d'un seul tenant, sans les puces : « citation » source « citation » source…
        t = "\n".join(re.sub(r"</?(?:ul|ol|li|p)\b[^>]*>", "\n", b) for b in B[k + 1:j])
        t = re.sub(r"\s*\n\s*", "\n", t).strip()
        sortie, reste = [], t
        while reste:
            m = re.match(r"((?:«[^«»]*(?:«[^«»]*»[^«»]*)*\n)*«[^«»]*(?:«[^«»]*»[^«»]*)*»)\s*(?:—\s*)?((?:(?!«)[^\n])*)\n?", reste)
            if not m or not m.group(2).strip():
                raise ValueError(f"{self.f} : citation sans source : {reste[:120]}")
            paras = m.group(1).split("\n")
            source = re.sub(r"\.$", "", m.group(2).strip().rstrip("—").strip())
            source = re.sub(r"^<em>(Charles Spurgeon|Andrew Murray)</em>$", r"\1", source)
            sortie.append('<blockquote class="lec-extrait">' + "".join(f"<p>{p}</p>" for p in paras[:-1]) + f'<p>{paras[-1]} <span class="lec-prov">—\u00a0{source}</span></p></blockquote>')
            reste = reste[m.end():].strip()
        return B[:k + 1] + sortie + B[j:]
