"""Dessins des études mises en page à la main (« =dessin nom », « =cartes »), aux couleurs de l’étude, de jour comme de nuit.

Plans du sanctuaire à l’échelle : le parvis fait cent coudées sur cinquante, le tabernacle trente sur dix (Exode 26 et 27)."""

DESSINS = {
    'abime': ('L’homme pécheur et Dieu saint, séparés par le péché', """<svg viewBox="0 0 360 190" role="img" aria-label="{titre}">
<path d="M0 74h128c7 0 9 6 7 12l-6 18c-2 7 5 12 6 20l4 22c1 9-6 14-4 23l5 21H0z" fill="var(--l-accent)"/>
<path d="M360 74H236c-7 0-10 5-8 12l5 16c2 8-6 13-7 21l-3 24c-1 9 5 13 4 22l-4 21h137z" fill="var(--l-accent)" opacity=".32"/>
<g fill="var(--l-accent)"><circle cx="92" cy="19" r="8"/><path d="M83 30h18c4 0 6 3 6 7v14c0 3-5 3-5 0v-9h-1v32h-7V55h-4v19h-7V42h-1v9c0 3-5 3-5 0V37c0-4 2-7 6-7z"/></g>
<g font-family="Atkinson Hyperlegible,sans-serif" font-weight="700" text-anchor="middle"><g fill="var(--l-fond)"><text x="62" y="126" font-size="21">Homme</text><text x="62" y="149" font-size="15">pécheur</text></g>
<g fill="var(--l-texte)"><text x="296" y="126" font-size="21">Dieu</text><text x="296" y="149" font-size="15">saint</text><text x="182" y="60" font-size="16">péché</text></g></g>
<path d="M182 70v84" stroke="var(--l-accent)" stroke-width="2" stroke-dasharray="3 6" stroke-linecap="round"/></svg>"""),
    'escalier': ('D’Éden au ciel : la chute, puis le rétablissement par la croix', """<svg viewBox="0 0 360 190" role="img" aria-label="{titre}">
<path d="M8 62h28v22h24v22h24v22h24v22h144v-22h24v-22h24v-22h24V62h28" fill="none" stroke="var(--l-accent)" stroke-width="3" stroke-linejoin="round"/>
<path d="M36 62h288" stroke="var(--l-accent)" stroke-width="2" stroke-dasharray="3 7" stroke-linecap="round"/>
<path d="M180 24v38M166 36h28" stroke="var(--l-accent)" stroke-width="5" stroke-linecap="round"/><path d="M146 62c8-12 60-12 68 0" fill="none" stroke="var(--l-accent)" stroke-width="2.5"/>
<g fill="none" stroke="var(--l-accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M96 82l30 30M126 100v12h-12"/><path d="M234 112l30-30M252 82h12v12"/></g>
<g font-family="Atkinson Hyperlegible,sans-serif" font-weight="700" font-size="17" fill="var(--l-texte)" text-anchor="middle"><text x="24" y="48">Éden</text><text x="336" y="48">Ciel</text>
<g font-size="15"><text x="136" y="134">la chute</text><text x="222" y="134">rétablir</text></g></g></svg>"""),
    'porte': ('Une porte marquée du sang de l’agneau', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><path d="M0 103c40-9 78-11 118-8 30 2 56 4 82 1v22H0z" fill="var(--l-accent)" opacity=".22"/><path d="M52 20h96v82H52z" fill="var(--l-accent)" opacity=".32"/><path d="M46 14h108v12H46z" fill="var(--l-accent)"/><path d="M74 42h52v60H74z" fill="var(--l-accent)"/><path d="M87 48v48M100 48v48M113 48v48" stroke="var(--l-carte)" stroke-width="1.6" opacity=".45"/><circle cx="119" cy="74" r="2.8" fill="var(--l-carte)"/><g stroke="#a5281f" stroke-width="7" stroke-linecap="round" fill="none"><path d="M83 34h34"/><path d="M63 48v25"/><path d="M137 48v25"/></g></svg>"""),
    'azymes': ('Des pains sans levain', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><ellipse cx="100" cy="80" rx="66" ry="28" fill="var(--l-accent)" opacity=".22"/><ellipse cx="100" cy="71" rx="60" ry="27" fill="var(--l-accent)" opacity=".45"/><ellipse cx="100" cy="62" rx="60" ry="27" fill="var(--l-carte)" stroke="var(--l-accent)" stroke-width="3"/><g fill="var(--l-accent)"><circle cx="70" cy="45" r="1.9"/><circle cx="85" cy="45" r="1.9"/><circle cx="100" cy="45" r="1.9"/><circle cx="115" cy="45" r="1.9"/><circle cx="130" cy="45" r="1.9"/><circle cx="62" cy="53.5" r="1.9"/><circle cx="77" cy="53.5" r="1.9"/><circle cx="92" cy="53.5" r="1.9"/><circle cx="107" cy="53.5" r="1.9"/><circle cx="122" cy="53.5" r="1.9"/><circle cx="137" cy="53.5" r="1.9"/><circle cx="55" cy="62" r="1.9"/><circle cx="70" cy="62" r="1.9"/><circle cx="85" cy="62" r="1.9"/><circle cx="100" cy="62" r="1.9"/><circle cx="115" cy="62" r="1.9"/><circle cx="130" cy="62" r="1.9"/><circle cx="145" cy="62" r="1.9"/><circle cx="62" cy="70.5" r="1.9"/><circle cx="77" cy="70.5" r="1.9"/><circle cx="92" cy="70.5" r="1.9"/><circle cx="107" cy="70.5" r="1.9"/><circle cx="122" cy="70.5" r="1.9"/><circle cx="137" cy="70.5" r="1.9"/><circle cx="70" cy="79" r="1.9"/><circle cx="85" cy="79" r="1.9"/><circle cx="100" cy="79" r="1.9"/><circle cx="115" cy="79" r="1.9"/><circle cx="130" cy="79" r="1.9"/></g></svg>"""),
    'gerbe': ('Une gerbe d’orge', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><path d="M0 103c40-9 78-11 118-8 30 2 56 4 82 1v22H0z" fill="var(--l-accent)" opacity=".22"/><g stroke="var(--l-accent)" stroke-linecap="round" fill="none"><path d="M100 100L65 39.4" stroke-width="2.6"/><path d="M65 39.4l-8.4 -10" stroke-width="1.4"/><path d="M65 39.4l-6.5 -11.3" stroke-width="1.4"/><path d="M65 39.4l-4.4 -12.2" stroke-width="1.4"/><path d="M100 100L79.6 23.7" stroke-width="2.6"/><path d="M79.6 23.7l-5.5 -11.8" stroke-width="1.4"/><path d="M79.6 23.7l-3.4 -12.6" stroke-width="1.4"/><path d="M79.6 23.7l-1.1 -13" stroke-width="1.4"/><path d="M100 100L100 18" stroke-width="2.6"/><path d="M100 18l-2.3 -12.8" stroke-width="1.4"/><path d="M100 18l0 -13" stroke-width="1.4"/><path d="M100 18l2.3 -12.8" stroke-width="1.4"/><path d="M100 100L120.4 23.7" stroke-width="2.6"/><path d="M120.4 23.7l1.1 -13" stroke-width="1.4"/><path d="M120.4 23.7l3.4 -12.6" stroke-width="1.4"/><path d="M120.4 23.7l5.5 -11.8" stroke-width="1.4"/><path d="M100 100L135 39.4" stroke-width="2.6"/><path d="M135 39.4l4.4 -12.2" stroke-width="1.4"/><path d="M135 39.4l6.5 -11.3" stroke-width="1.4"/><path d="M135 39.4l8.4 -10" stroke-width="1.4"/><path d="M100 88l-13 22M100 88l-5 24M100 88l5 24M100 88l13 22" stroke-width="2.6"/></g><g fill="var(--l-accent)"><ellipse cx="85.5" cy="66.8" rx="2.5" ry="4.6" transform="rotate(-48 85.5 66.8)"/><ellipse cx="78.5" cy="70.8" rx="2.5" ry="4.6" transform="rotate(-12 78.5 70.8)"/><ellipse cx="82.3" cy="61.3" rx="2.5" ry="4.6" transform="rotate(-48 82.3 61.3)"/><ellipse cx="75.3" cy="65.3" rx="2.5" ry="4.6" transform="rotate(-12 75.3 65.3)"/><ellipse cx="79.1" cy="55.7" rx="2.5" ry="4.6" transform="rotate(-48 79.1 55.7)"/><ellipse cx="72.1" cy="59.7" rx="2.5" ry="4.6" transform="rotate(-12 72.1 59.7)"/><ellipse cx="75.9" cy="50.2" rx="2.5" ry="4.6" transform="rotate(-48 75.9 50.2)"/><ellipse cx="68.9" cy="54.2" rx="2.5" ry="4.6" transform="rotate(-12 68.9 54.2)"/><ellipse cx="72.7" cy="44.7" rx="2.5" ry="4.6" transform="rotate(-48 72.7 44.7)"/><ellipse cx="65.7" cy="48.7" rx="2.5" ry="4.6" transform="rotate(-12 65.7 48.7)"/><ellipse cx="69.5" cy="39.1" rx="2.5" ry="4.6" transform="rotate(-48 69.5 39.1)"/><ellipse cx="62.5" cy="43.1" rx="2.5" ry="4.6" transform="rotate(-12 62.5 43.1)"/><ellipse cx="92.2" cy="55.5" rx="2.5" ry="4.6" transform="rotate(-33 92.2 55.5)"/><ellipse cx="84.5" cy="57.6" rx="2.5" ry="4.6" transform="rotate(3 84.5 57.6)"/><ellipse cx="90.6" cy="49.3" rx="2.5" ry="4.6" transform="rotate(-33 90.6 49.3)"/><ellipse cx="82.8" cy="51.4" rx="2.5" ry="4.6" transform="rotate(3 82.8 51.4)"/><ellipse cx="88.9" cy="43.1" rx="2.5" ry="4.6" transform="rotate(-33 88.9 43.1)"/><ellipse cx="81.2" cy="45.2" rx="2.5" ry="4.6" transform="rotate(3 81.2 45.2)"/><ellipse cx="87.2" cy="37" rx="2.5" ry="4.6" transform="rotate(-33 87.2 37)"/><ellipse cx="79.5" cy="39" rx="2.5" ry="4.6" transform="rotate(3 79.5 39)"/><ellipse cx="85.6" cy="30.8" rx="2.5" ry="4.6" transform="rotate(-33 85.6 30.8)"/><ellipse cx="77.9" cy="32.8" rx="2.5" ry="4.6" transform="rotate(3 77.9 32.8)"/><ellipse cx="83.9" cy="24.6" rx="2.5" ry="4.6" transform="rotate(-33 83.9 24.6)"/><ellipse cx="76.2" cy="26.7" rx="2.5" ry="4.6" transform="rotate(3 76.2 26.7)"/><ellipse cx="104" cy="52" rx="2.5" ry="4.6" transform="rotate(-18 104 52)"/><ellipse cx="96" cy="52" rx="2.5" ry="4.6" transform="rotate(18 96 52)"/><ellipse cx="104" cy="45.6" rx="2.5" ry="4.6" transform="rotate(-18 104 45.6)"/><ellipse cx="96" cy="45.6" rx="2.5" ry="4.6" transform="rotate(18 96 45.6)"/><ellipse cx="104" cy="39.2" rx="2.5" ry="4.6" transform="rotate(-18 104 39.2)"/><ellipse cx="96" cy="39.2" rx="2.5" ry="4.6" transform="rotate(18 96 39.2)"/><ellipse cx="104" cy="32.8" rx="2.5" ry="4.6" transform="rotate(-18 104 32.8)"/><ellipse cx="96" cy="32.8" rx="2.5" ry="4.6" transform="rotate(18 96 32.8)"/><ellipse cx="104" cy="26.4" rx="2.5" ry="4.6" transform="rotate(-18 104 26.4)"/><ellipse cx="96" cy="26.4" rx="2.5" ry="4.6" transform="rotate(18 96 26.4)"/><ellipse cx="104" cy="20" rx="2.5" ry="4.6" transform="rotate(-18 104 20)"/><ellipse cx="96" cy="20" rx="2.5" ry="4.6" transform="rotate(18 96 20)"/><ellipse cx="115.5" cy="57.6" rx="2.5" ry="4.6" transform="rotate(-3 115.5 57.6)"/><ellipse cx="107.8" cy="55.5" rx="2.5" ry="4.6" transform="rotate(33 107.8 55.5)"/><ellipse cx="117.2" cy="51.4" rx="2.5" ry="4.6" transform="rotate(-3 117.2 51.4)"/><ellipse cx="109.4" cy="49.3" rx="2.5" ry="4.6" transform="rotate(33 109.4 49.3)"/><ellipse cx="118.8" cy="45.2" rx="2.5" ry="4.6" transform="rotate(-3 118.8 45.2)"/><ellipse cx="111.1" cy="43.1" rx="2.5" ry="4.6" transform="rotate(33 111.1 43.1)"/><ellipse cx="120.5" cy="39" rx="2.5" ry="4.6" transform="rotate(-3 120.5 39)"/><ellipse cx="112.8" cy="37" rx="2.5" ry="4.6" transform="rotate(33 112.8 37)"/><ellipse cx="122.1" cy="32.8" rx="2.5" ry="4.6" transform="rotate(-3 122.1 32.8)"/><ellipse cx="114.4" cy="30.8" rx="2.5" ry="4.6" transform="rotate(33 114.4 30.8)"/><ellipse cx="123.8" cy="26.7" rx="2.5" ry="4.6" transform="rotate(-3 123.8 26.7)"/><ellipse cx="116.1" cy="24.6" rx="2.5" ry="4.6" transform="rotate(33 116.1 24.6)"/><ellipse cx="121.5" cy="70.8" rx="2.5" ry="4.6" transform="rotate(12 121.5 70.8)"/><ellipse cx="114.5" cy="66.8" rx="2.5" ry="4.6" transform="rotate(48 114.5 66.8)"/><ellipse cx="124.7" cy="65.3" rx="2.5" ry="4.6" transform="rotate(12 124.7 65.3)"/><ellipse cx="117.7" cy="61.3" rx="2.5" ry="4.6" transform="rotate(48 117.7 61.3)"/><ellipse cx="127.9" cy="59.7" rx="2.5" ry="4.6" transform="rotate(12 127.9 59.7)"/><ellipse cx="120.9" cy="55.7" rx="2.5" ry="4.6" transform="rotate(48 120.9 55.7)"/><ellipse cx="131.1" cy="54.2" rx="2.5" ry="4.6" transform="rotate(12 131.1 54.2)"/><ellipse cx="124.1" cy="50.2" rx="2.5" ry="4.6" transform="rotate(48 124.1 50.2)"/><ellipse cx="134.3" cy="48.7" rx="2.5" ry="4.6" transform="rotate(12 134.3 48.7)"/><ellipse cx="127.3" cy="44.7" rx="2.5" ry="4.6" transform="rotate(48 127.3 44.7)"/><ellipse cx="137.5" cy="43.1" rx="2.5" ry="4.6" transform="rotate(12 137.5 43.1)"/><ellipse cx="130.5" cy="39.1" rx="2.5" ry="4.6" transform="rotate(48 130.5 39.1)"/></g><path d="M90 88h20" stroke="var(--l-carte)" stroke-width="8" stroke-linecap="round"/><path d="M90 88h20" stroke="var(--l-accent)" stroke-width="4" stroke-linecap="round"/></svg>"""),
    'pains': ('Deux pains levés', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><path d="M0 103c40-9 78-11 118-8 30 2 56 4 82 1v22H0z" fill="var(--l-accent)" opacity=".22"/><g fill="var(--l-accent)"><path d="M30 94V66c0-19 13-31 32-31s32 12 32 31v28c0 3-2 5-5 5H35c-3 0-5-2-5-5z"/><path d="M106 94V66c0-19 13-31 32-31s32 12 32 31v28c0 3-2 5-5 5h-54c-3 0-5-2-5-5z"/></g><g stroke="var(--l-carte)" stroke-width="3.4" stroke-linecap="round" fill="none" opacity=".75"><path d="M46 58c6-5 12-7 20-7M44 71c9-6 19-9 31-8M122 58c6-5 12-7 20-7M120 71c9-6 19-9 31-8"/></g></svg>"""),
    'chofar': ('Un chofar, la corne de bélier', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><path d="M27 33c10 44 46 66 92 57 24-5 42-17 55-34l-7-6c-14 13-31 21-50 22-29 2-49-14-55-47z" fill="var(--l-accent)"/><ellipse cx="44.5" cy="29" rx="18.5" ry="8.5" transform="rotate(-14 44.5 29)" fill="var(--l-carte)" stroke="var(--l-accent)" stroke-width="3.5"/><g stroke="var(--l-carte)" stroke-width="2.6" fill="none" opacity=".55" stroke-linecap="round"><path d="M72 62c-4 3-9 6-14 8M92 73c-2 5-5 10-9 14M114 75c1 5 1 10 0 16M136 70c3 4 5 9 6 13"/></g><g stroke="var(--l-accent)" stroke-width="3" stroke-linecap="round" opacity=".55"><path d="M150 22l6-9M166 31l10-6M134 18l1-10"/></g></svg>"""),
    'arche': ('L’arche de l’alliance', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><g stroke="var(--l-accent)" stroke-width="2.6" stroke-linecap="round" opacity=".5"><path d="M100 26V10M84 28l-7-14M116 28l7-14"/></g><g fill="var(--l-accent)"><path d="M52 62h96v36H52z"/><path d="M46 53h108v9H46z"/><path d="M58 53c-3-13 1-22 10-27 3 5 5 8 9 10 7-4 14-5 21-3-9 4-14 11-15 20z"/><path d="M142 53c3-13-1-22-10-27-3 5-5 8-9 10-7-4-14-5-21-3 9 4 14 11 15 20z"/><circle cx="68" cy="24" r="5"/><circle cx="132" cy="24" r="5"/></g><path d="M60 70h80v20H60z" fill="none" stroke="var(--l-carte)" stroke-width="2" opacity=".6"/><path d="M22 90h156" stroke="var(--l-accent)" stroke-width="5" stroke-linecap="round"/></svg>"""),
    'hutte': ('Une hutte de branches', """<svg class="lec-carte-dessin" viewBox="0 0 200 118" role="img" aria-label="{titre}" preserveAspectRatio="xMidYMid slice"><rect width="200" height="118" fill="var(--l-accent-pale)"/><circle cx="160" cy="27" r="11" fill="var(--l-carte)"/><path d="M0 103c40-9 78-11 118-8 30 2 56 4 82 1v22H0z" fill="var(--l-accent)" opacity=".22"/><g stroke="var(--l-accent)" stroke-linecap="round" fill="none"><path d="M58 101V46M142 101V46M78 95V47M122 95V47" stroke-width="4"/><path d="M50 47h100" stroke-width="4.5"/></g><path d="M60 50h16v47c-5 2-11 3-16 4zM124 50h16v51c-5-1-11-2-16-4z" fill="var(--l-accent)" opacity=".3"/><g fill="var(--l-accent)"><path d="M42 47c10-16 26-23 40-22-8 6-13 14-15 22z"/><path d="M66 46c6-18 20-27 36-28-6 8-9 18-9 28z"/><path d="M96 46c0-12 4-22 12-29 13 4 24 13 28 28z"/><path d="M130 47c-1-9-5-16-12-21 16 0 30 8 40 21z"/></g><g fill="var(--l-accent)"><circle cx="90" cy="54" r="3.6"/><circle cx="96" cy="59" r="3.6"/><circle cx="84" cy="59" r="3.6"/><circle cx="90" cy="64" r="3.6"/><path d="M110 50c-5 5-5 11 0 15 5-4 5-10 0-15z"/></g></svg>"""),
}


# ———— Les frises de dates et les encadrés de Daniel (9, 11 et 12), avec les mots des schémas d’origine ————
_POLICE = '<g font-family="Atkinson Hyperlegible,sans-serif">'


def _mots(x, y, lignes, ancre="middle", taille=13.5, gras=1, pas=16):
    """des lignes l’une sous l’autre ; les « gras » premières en gras"""
    return "".join(f'<text x="{x}" y="{y + k * pas}" text-anchor="{ancre}" font-size="{taille}"{" font-weight=\"700\"" if k < gras else ""}'
                   f' fill="var(--l-texte)">{l}</text>' for k, l in enumerate(lignes))


def _accolade(x1, x2, y, mots, ancre="middle", taille=13.5):
    """une durée : son nom, puis une accolade de x1 à x2"""
    x = {"start": x1, "middle": (x1 + x2) / 2, "end": x2}[ancre]
    return (f'<text x="{x:g}" y="{y}" text-anchor="{ancre}" font-size="{taille}" font-weight="700" fill="var(--l-texte)">{mots}</text>'
            f'<path d="M{x1} {y + 14}v-7H{x2}v7" fill="none" stroke="var(--l-accent)" stroke-width="2"/>')


def _axe(x1, x2, y, reperes):
    return (f'<path d="M{x1} {y}H{x2}" stroke="var(--l-accent)" stroke-width="3"/>'
            + "".join(f'<path d="M{x} {y - 6}v12" stroke="var(--l-accent)" stroke-width="2.5"/>' for x in reperes))


def _fil(x, y1, y2):
    return f'<path d="M{x} {y1}V{y2}" stroke="var(--l-accent)" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/>'


def _case(x, y, l, h, lignes, gras=1, taille=13.5, pas=16):
    d = y + (h - pas * (len(lignes) - 1)) / 2 + 5
    return (f'<rect x="{x}" y="{y}" width="{l}" height="{h}" rx="6" fill="var(--l-accent-pale)" stroke="var(--l-accent)" stroke-width="1.5"/>'
            + _mots(x + l / 2, d, lignes, taille=taille, gras=gras, pas=pas))


def _croix(x, y):
    return f'<path d="M{x} {y}v36M{x - 6} {y + 9}h12" stroke="var(--l-accent)" stroke-width="2.5"/>'


def _duree(x1, x2, y, *mots):
    """une durée sous l’axe : un trait de x1 à x2, fermé des deux côtés, et son nom dessous"""
    return (f'<path d="M{x1} {y - 5}v10M{x2} {y - 5}v10M{x1} {y}H{x2}" stroke="var(--l-accent)" stroke-width="1.5"/>'
            + _mots((x1 + x2) / 2, y - 8, mots[:1], taille=13) + (_mots((x1 + x2) / 2, y + 16, mots[1:], taille=13) if len(mots) > 1 else ""))


def _svg(h, *morceaux):
    return f'<svg viewBox="0 0 400 {h}" role="img" aria-label="{{titre}}">{_POLICE}' + "".join(morceaux) + "</g></svg>"


DESSINS.update({
    "daniel9-alliance": (
        "Daniel 9:4-13, l’alliance : miséricorde envers les fidèles et jugement sur les infidèles, l’alliance est confirmée (versets 4, 12 et 13) ; "
        "le péché est confessé, nous avons tous péché (versets 5, 6, 10 et 11) ; la loi de Dieu est expliquée, elle révèle tout péché. "
        "Qui est notre seul espoir ? Le Seigneur : sa justice révèle le péché, sa miséricorde pardonne le péché",
        _svg(370, _mots(200, 20, ["Daniel 9:4-13 — L’alliance"], taille=16),
             _case(8, 36, 186, 50, ["Miséricorde", "envers les fidèles"]), _case(206, 36, 186, 50, ["Jugement", "sur les infidèles"]),
             '<path d="M101 86l99 24 99-24" fill="none" stroke="var(--l-accent)" stroke-width="1.5"/>',
             _case(90, 110, 220, 50, ["L’alliance confirmée", "Versets 4, 12 et 13"]),
             _case(8, 178, 186, 68, ["Le péché confessé", "Nous avons tous péché", "Versets 5, 6, 10 et 11"]),
             _case(206, 178, 186, 68, ["La loi de Dieu expliquée", "Elle révèle tout péché"]),
             _mots(200, 276, ["Qui est notre seul espoir ? Le Seigneur"], taille=15),
             _case(8, 296, 186, 58, ["Sa justice", "révèle le péché"]), _case(206, 296, 186, 58, ["Sa miséricorde", "pardonne le péché"]))),
    "daniel9-69": (
        "69 semaines, jusqu’au Messie, le Prince : de 457 av. J.-C., décret de reconstruction, à 27 apr. J.-C., onction du Christ",
        _svg(130, _accolade(30, 370, 22, "69 semaines — jusqu’au Messie, le Prince", taille=15), _axe(30, 370, 62, (30, 370)),
             _mots(20, 90, ["457 av. J.-C.", "Décret de", "reconstruction"], "start"), _mots(380, 90, ["27 apr. J.-C.", "Onction", "du Christ"], "end"))),
    "daniel9-semaines": (
        "69 semaines, jusqu’au Messie, le Prince : 7 semaines et 62 semaines, de 457 av. J.-C., décret de reconstruction, à 27 apr. J.-C., Christ oint ; "
        "puis 1 semaine ; au milieu, 31 apr. J.-C., Christ crucifié",
        _svg(226, _accolade(30, 262, 20, "69 semaines — jusqu’au Messie, le Prince", "start"), _accolade(30, 108, 58, "7 semaines"),
             _accolade(108, 262, 58, "62 semaines"), _accolade(262, 370, 58, "1 semaine"), _axe(30, 370, 98, (30, 108, 262, 316, 370)),
             _mots(20, 126, ["457 av. J.-C.", "Décret de", "reconstruction"], "start"), _mots(256, 126, ["27 apr. J.-C.", "Christ oint"]),
             _fil(316, 108, 168), _mots(316, 184, ["31 apr. J.-C.", "Christ crucifié"]))),
    "daniel9-70": (
        "70 semaines déterminées pour ton peuple, de 457 av. J.-C., décret de reconstruction, à 34 apr. J.-C., Étienne lapidé : 7 semaines, jusqu’en 408 av. J.-C., "
        "reconstruction achevée ; 62 semaines, jusqu’en 27 apr. J.-C., Christ oint, ce qui fait 69 semaines, jusqu’au Messie, le Prince ; "
        "1 semaine ; au milieu, 31 apr. J.-C., Christ crucifié",
        _svg(264, _accolade(24, 376, 20, "70 semaines déterminées pour ton peuple"), _accolade(24, 228, 58, "69 semaines — jusqu’au Messie, le Prince", "start"),
             _accolade(24, 102, 96, "7 semaines"), _accolade(102, 228, 96, "62 semaines"), _accolade(228, 376, 96, "1 semaine"),
             _axe(24, 376, 136, (24, 102, 228, 296, 376)), _mots(14, 164, ["457 av. J.-C.", "Décret de", "reconstruction"], "start"),
             _mots(224, 164, ["27 apr. J.-C.", "Christ oint"]), _mots(390, 164, ["34 apr. J.-C.", "Étienne", "lapidé"], "end"),
             _mots(124, 222, ["408 av. J.-C.", "Reconstruction", "achevée"]),
             _fil(296, 146, 206), _mots(290, 222, ["31 apr. J.-C.", "Christ crucifié"]))),
    "daniel9-2300": (
        "2300 jours, purification du sanctuaire : de 457 av. J.-C., décret de reconstruction, à 1844, sanctuaire purifié. 70 semaines déterminées pour ton peuple, "
        "jusqu’en 34 apr. J.-C., Étienne lapidé ; 69 semaines, jusqu’au Messie, le Prince : 7 semaines, jusqu’en 408 av. J.-C., reconstruction achevée, "
        "et 62 semaines, jusqu’en 27 apr. J.-C., Christ oint ; 1 semaine ; au milieu, 31 apr. J.-C., Christ crucifié",
        _svg(302, _accolade(24, 376, 20, "2300 jours — purification du sanctuaire"), _accolade(24, 300, 58, "70 semaines déterminées pour ton peuple"),
             _accolade(24, 200, 96, "69 semaines — jusqu’au Messie, le Prince", "start"), _accolade(24, 100, 134, "7 semaines", taille=13),
             _accolade(100, 200, 134, "62 semaines", taille=13), _accolade(200, 300, 134, "1 semaine", taille=13),
             _axe(24, 376, 174, (24, 100, 200, 250, 300, 376)), _mots(14, 202, ["457 av. J.-C.", "Décret de", "reconstruction"], "start"),
             _mots(196, 202, ["27 apr. J.-C.", "Christ oint"]), _mots(312, 202, ["34 apr. J.-C.", "Étienne", "lapidé"]),
             _mots(120, 260, ["408 av. J.-C.", "Reconstruction", "achevée"]), _fil(250, 184, 244), _mots(244, 260, ["31 apr. J.-C.", "Christ crucifié"]),
             _fil(376, 184, 244), _mots(388, 260, ["1844", "Sanctuaire", "purifié"], "end"))),
    "daniel11-prince": (
        "Daniel 11:22 : Jésus, le Prince de l’alliance, est brisé. Daniel 10:21 et 11:1 : Micaël, le Prince, s’est levé ; Israël est libéré de Babylone, "
        "reconstruction et retour à Jérusalem. Daniel 12:1-3 : Micaël, le Prince, se lèvera ; le peuple de Dieu est délivré à la fin, entrée dans la nouvelle Jérusalem",
        _svg(226, _case(80, 8, 240, 68, ["Daniel 11:22", "Jésus, le Prince de l’alliance,", "est brisé"]),
             '<path d="M101 104l99-28 99 28" fill="none" stroke="var(--l-accent)" stroke-width="1.5"/>',
             _case(6, 104, 190, 112, ["Daniel 10:21 ; 11:1", "Micaël, le Prince, s’est levé", "Israël libéré de Babylone :", "reconstruction et retour", "à Jérusalem"]),
             _case(204, 104, 190, 112, ["Daniel 12:1-3", "Micaël, le Prince, se lèvera", "Le peuple de Dieu délivré", "à la fin : entrée dans", "la nouvelle Jérusalem"]))),
    "daniel12-periodes": (
        "Les périodes prophétiques de Daniel. 2300 ans, Daniel 8:14 : de 457 av. J.-C. à 1844 apr. J.-C. 490 ans, Daniel 9 : de 457 av. J.-C. à 34 ; "
        "les 7 dernières années vont de 27 à 34. 1335 ans, 12:12 : de 508 à 1843. 1290 ans, 12:11 : de 508 à 1798. 1260 ans, 12:7 : de 538 à 1798. "
        "27, baptême de Jésus ; 31, mort de Jésus ; 34, Évangile aux nations ; 508, armée de Clovis ; 538, pleine puissance papale ; 1798, blessure papale. "
        "Que s’est-il passé en 1843 ?",
        _svg(416, _mots(200, 18, ["Les périodes prophétiques de Daniel"], taille=15.5), _accolade(20, 384, 44, "2300 ans — Daniel 8:14"),
             _accolade(20, 142, 82, "490 ans — Daniel 9", taille=13), _accolade(76, 142, 120, "7 ans"), _accolade(178, 346, 82, "1335 ans — 12:12"),
             _accolade(178, 270, 120, "1290 ans — 12:11", "start"), _accolade(210, 270, 158, "1260 ans — 12:7", "start"),
             _axe(20, 384, 200, (20, 76, 108, 142, 178, 210, 270, 346, 384)),
             *(f'<text transform="translate({x + 5} 214) rotate(-90)" text-anchor="end" font-size="13.5" fill="var(--l-texte)">{m}</text>' for x, m in (
                 (20, '<tspan font-weight="700">457 av. J.-C.</tspan>'), (76, '<tspan font-weight="700">27</tspan> — Baptême de Jésus'),
                 (108, '<tspan font-weight="700">31</tspan> — Mort de Jésus'), (142, '<tspan font-weight="700">34</tspan> — Évangile aux nations'),
                 (178, '<tspan font-weight="700">508</tspan> — Armée de Clovis'), (210, '<tspan font-weight="700">538</tspan> — Pleine puissance papale'),
                 (270, '<tspan font-weight="700">1798</tspan> — Blessure papale'), (346, '<tspan font-weight="700">1843</tspan>'),
                 (384, '<tspan font-weight="700">1844 apr. J.-C.</tspan>'))),
             _case(290, 356, 104, 50, ["Que s’est-il passé", "en 1843 ?"], gras=0, taille=12.5))),
})


# ———— la prophétie des 2300 jours (le sanctuaire, leçon 10), avec les mots des deux schémas d’origine ————
DESSINS.update({
    "sanctuaire-70": (
        "De 457 av. J.-C. à 27 apr. J.-C. : 69 semaines prophétiques = 483 années littérales ; de 27 à 34 : 1 semaine = 7 ans ; en 31, la croix ; "
        "de 457 av. J.-C. à 34 apr. J.-C. : 70 semaines prophétiques = 490 années littérales",
        _svg(176, _mots(16, 48, ["457 av. J.-C."], "start"), _mots(304, 48, ["27 apr. J.-C."], "end"), _mots(330, 18, ["31"]), _mots(376, 48, ["34"]),
             _croix(330, 26), _axe(24, 376, 62, (24, 280, 376)), _duree(24, 280, 94, "69 semaines prophétiques", "= 483 années littérales"),
             _duree(280, 376, 94, "1 semaine", "= 7 ans"), _duree(24, 376, 144, "70 semaines prophétiques = 490 années littérales"))),
    "sanctuaire-2300": (
        "De 457 av. J.-C. à 27 apr. J.-C. : 483 ans ; de 27 à 34 : 7 ans ; en 31, la croix ; de 457 av. J.-C. à 34 apr. J.-C. : 490 ans ; de 34 à 1844 : 1 810 ans ; "
        "en tout, 2 300 jours prophétiques = 2 300 années littérales",
        _svg(204, _mots(14, 48, ["457 av. J.-C."], "start"), _mots(134, 48, ["27"]), _mots(161, 18, ["31"]), _mots(188, 48, ["34"]), _mots(386, 48, ["1844 apr. J.-C."], "end"),
             _croix(161, 26), _axe(24, 376, 62, (24, 134, 188, 376)), _duree(24, 134, 94, "483 ans"), _duree(134, 188, 94, "7 ans"),
             _duree(24, 188, 134, "490 ans"), _duree(188, 376, 134, "1 810 ans"), _duree(24, 376, 174, "2 300 jours prophétiques = 2 300 années littérales"))),
})


# ———— la Classe Découvreur : les trois schémas de l’original (le plan, celui de la révision, la prophétie des 2300 jours), avec leurs mots ————
def _t(x, y, *lignes, ancre="middle", taille=13, couleur="var(--l-texte)", pas=15):
    return "".join(f'<text x="{x}" y="{y + k * pas}" text-anchor="{ancre}" font-size="{taille}" font-weight="700" fill="{couleur}">{l}</text>' for k, l in enumerate(lignes))


_TRAIT = 'fill="none" stroke="var(--l-accent)"'
DESSINS.update({
    "decouvrir-plan": (
        "Le plan du sanctuaire. Autour, le parvis, fermé par une rangée de poteaux ; à droite, l’autel des holocaustes, puis la cuve ; à gauche, le lieu saint, "
        "avec la table des pains de proposition, le chandelier et l’autel des parfums, puis le lieu très saint, avec l’arche et son propitiatoire",
        _svg(284, f'<rect x="8" y="8" width="384" height="268" {_TRAIT} stroke-width="1.5"/>',
             f'<rect x="13" y="13" width="374" height="258" {_TRAIT} stroke-width="5" stroke-dasharray=".1 21.05" stroke-linecap="round"/>',
             '<path d="M22 66h244v146H22z" fill="var(--l-accent-pale)"/>', f'<path d="M266 66H22v146h244" {_TRAIT} stroke-width="4"/>',
             f'<path d="M118 70v138M266 70v138" {_TRAIT} stroke-width="1.5"/>', f'<path d="M118 78v124M266 78v124" {_TRAIT} stroke-width="6" stroke-dasharray=".1 30.9" stroke-linecap="round"/>',
             _t(69, 86, "Lieu", "très saint"), '<path d="M56 112h26v48H56z" fill="var(--l-accent)"/>', _t(69, 178, "Arche avec le", "propitiatoire", taille=12.5),
             '<path d="M232 74h26v16h-26z" fill="var(--l-accent)"/>', _t(226, 86, "Table des pains", "de proposition", ancre="end", taille=12.5),
             '<path d="M126 128h13v13h-13z" fill="var(--l-accent)"/>', _t(144, 133, "Autel des", "parfums", ancre="start", taille=12.5),
             _t(229, 161, "Lieu saint"), f'<circle cx="192" cy="176" r="5" {_TRAIT} stroke-width="2"/>', _t(192, 199, "Chandelier", taille=12.5),
             '<circle cx="292" cy="139" r="13" fill="var(--l-accent)"/>', _t(292, 172, "Cuve"),
             '<path d="M330 124h30v30h-30z" fill="var(--l-accent-pale)" stroke="var(--l-accent)" stroke-width="2"/>',
             f'<path d="M337.500 124v30M345 124v30M352.500 124v30M330 131.500h30M330 139h30M330 146.500h30" {_TRAIT} stroke-width="1.200"/>',
             _t(340, 100, "Autel des", "holocaustes"), _t(200, 250, "Parvis", taille=14))),
    "decouvrir-revision": (
        "Le plan du sanctuaire, à reconnaître. De gauche à droite : une flèche vers un carré, un cercle et le numéro 6 ; dans la première pièce, un chandelier et une table, "
        "avec le numéro 2, puis un autel, avec les numéros 3 et 5 ; dans la seconde pièce, l’arche, avec le numéro 4",
        _svg(204, f'<rect x="26" y="10" width="366" height="184" {_TRAIT} stroke-width="1.5"/>', f'<path d="M4 102h40M37 97l8 5-8 5" {_TRAIT} stroke-width="2" stroke-linejoin="round"/>',
             f'<rect x="48" y="90" width="24" height="24" {_TRAIT} stroke-width="2"/>', f'<circle cx="94" cy="102" r="10" {_TRAIT} stroke-width="2"/>',
             _t(131, 107, "(6)", taille=14), f'<path d="M119 102h-9M114 98l-5 4 5 4" {_TRAIT} stroke-width="2" stroke-linejoin="round"/>',
             f'<path d="M152 36h230v132H152z" {_TRAIT} stroke-width="6"/>', f'<path d="M292 36v132" {_TRAIT} stroke-width="6"/>',
             # le chandelier
             f'<path d="M208 84V60M190 60c0 18 36 18 36 0M196 60c0 12 24 12 24 0M202 60c0 6 12 6 12 0M200 86h16" {_TRAIT} stroke-width="2.4" stroke-linecap="round"/>',
             '<g fill="var(--l-accent)">' + "".join(f'<circle cx="{x}" cy="55" r="2.2"/>' for x in (190, 196, 202, 208, 214, 220, 226)) + "</g>", _t(208, 107, "(2)", taille=14),
             # la table et ses pains
             f'<path d="M186 134h44v5h-44zM190 139v16M226 139v16" {_TRAIT} stroke-width="2.4"/>', '<path d="M192 126h12v7h-12zM194 119h8v6h-8zM212 126h12v7h-12zM214 119h8v6h-8z" fill="var(--l-accent)"/>',
             _t(240, 97, "(3)", taille=14), _t(240, 121, "(5)", taille=14),
             # l’autel des parfums
             f'<path d="M258 92h22v26h-22zM255 88h28v4h-28zM258 88v-5M280 88v-5" {_TRAIT} stroke-width="2.4"/>', _t(312, 107, "(4)", taille=14),
             # l’arche
             '<g transform="translate(1 0)"><path d="M334 98h34v20h-34z" fill="var(--l-accent)"/><path d="M331 93h40v5h-40z" fill="var(--l-accent)"/><path d="M337 93c0-8 4-12 11-12-2 3-3 7-3 12zM365 93c0-8-4-12-11-12 2 3 3 7 3 12z" fill="var(--l-accent)"/>'
             f'<path d="M329 114h44" {_TRAIT} stroke-width="2.4" stroke-linecap="round"/></g>')),
    "decouvrir-2300": (
        "De 457 av. J.-C. à 1844 apr. J.-C. : 2300 ans ; les 70 semaines partent, elles aussi, de 457 av. J.-C. ; 31 apr. J.-C., la croix ; à partir de 1844, le jugement investigatif ; puis la fin",
        _svg(178, f'<path d="M22 122C22 6 296 6 296 122" {_TRAIT} stroke-width="2.500"/>', f'<path d="M22 122C22 62 134 62 134 122" {_TRAIT} stroke-width="2.500"/>',
             _axe(22, 384, 122, (22, 104, 134, 296, 384)), f'<path d="M118 94v28M112 101h12" {_TRAIT} stroke-width="2.500"/>',
             _t(159, 56, "2300 ans", taille=15), _t(73, 105, "70 semaines", taille=12), _t(306, 88, "Jugement", "investigatif", ancre="start", taille=13.5),
             _t(8, 150, "457 av. J.-C.", ancre="start"), _t(134, 150, "31 apr. J.-C."), _t(290, 150, "1844 apr. J.-C."), _t(392, 150, "Fin", ancre="end"))),
})


# ———— le sanctuaire, leçon 1 (« Floor Plan of the Sanctuary ») ; Historacles 15 et 16 : les schémas de l’original, avec leurs mots ————
DESSINS.update({
    "parvis": (
        "Plan du sanctuaire : deux carrés côte à côte, avec leurs diagonales ; elles se croisent, à droite, à l’autel des holocaustes, et, à gauche, à l’arche de l’alliance",
        _svg(234, _t(200, 20, "Plan du sanctuaire", taille=16, couleur="var(--l-accent)"), f'<path d="M8 34h384v192H8z" {_TRAIT} stroke-width="4"/>',
             '<path d="M86 111h92v36H86z" fill="var(--l-accent-pale)"/>',
             f'<path d="M10 36l188 188M10 224L198 36M202 36l188 188M202 224L390 36" {_TRAIT} stroke-width="1.200" opacity=".6"/>',
             f'<path d="M200 38v184" {_TRAIT} stroke-width="3" stroke-dasharray="11 8"/>',
             f'<path d="M86 111h92v36H86zM118 111v36" {_TRAIT} stroke-width="3"/>',
             '<path d="M100 121h6v18h-6zM121 127h6v6h-6zM143 118h12v7h-12z" fill="var(--l-accent)"/>',
             "".join(f'<circle cx="{141 + 2.8 * k:g}" cy="139" r="1.7" fill="var(--l-accent)"/>' for k in range(7)),
             f'<circle cx="243" cy="130" r="7" {_TRAIT} stroke-width="2.500"/>', '<path d="M286 120h20v20h-20z" fill="var(--l-accent)"/>')),
    "historacles-sanctuaire": (
        "Le sanctuaire, son entrée tournée vers l’est. Dans le parvis : l’autel des sacrifices et la cuve d’airain. Dans le lieu saint : le chandelier à sept branches, "
        "la table des pains de proposition et l’autel des parfums. Dans le lieu très saint : l’arche de l’alliance. 13,5 m sur 4,5 m",
        _svg(250, f'<rect x="2" y="2" width="396" height="246" {_TRAIT} stroke-width="1"/>', _t(200, 26, "LE SANCTUAIRE", taille=15),
             '<path d="M90 46h278v146H90z" fill="var(--l-accent-pale)"/>', f'<path d="M90 96V46h278v146H90v-50" {_TRAIT} stroke-width="5"/>',
             f'<path d="M266 48c-7 9 7 15 0 24s7 15 0 24 7 15 0 24 7 15 0 24 7 15 0 24 4 10 0 22" {_TRAIT} stroke-width="5"/>',
             _t(44, 62, "PARVIS"), _t(63, 88, "Cuve", "d’airain", taille=12.5, pas=14), f'<circle cx="68" cy="121" r="10" {_TRAIT} stroke-width="5"/>',
             '<path d="M12 108h26v26H12z" fill="var(--l-accent-pale)" stroke="var(--l-accent)" stroke-width="2.500"/>', f'<path d="M18.500 108v26M25 108v26M31.500 108v26M12 114.500h26M12 121h26M12 127.500h26" {_TRAIT} stroke-width="1.200"/>',
             _t(38, 156, "Autel des", "sacrifices", taille=12.5),
             f'<path d="M116 92l18-10M134 82c6-8 10-14 14-20M134 82c8-7 12-12 17-18M134 82c9-6 15-11 20-16M134 82c10-4 17-8 23-13M134 82c11-2 19-6 26-10M134 82c12-1 20-3 29-6M134 82c12 1 22 1 32-2" {_TRAIT} stroke-width="1.600" stroke-linecap="round"/>'
             '<circle cx="114" cy="93" r="5" fill="var(--l-accent)"/>',
             _t(216, 66, "Chandelier à", "sept branches", taille=12.5), _t(146, 122, "LIEU SAINT"),
             _t(146, 158, "Table des pains", "de proposition", taille=12.5), '<path d="M200 156h30v15h-30z" fill="var(--l-accent)"/><circle cx="209.500" cy="163.500" r="4.500" fill="var(--l-fond)"/><circle cx="220.500" cy="163.500" r="4.500" fill="var(--l-fond)"/>',
             f'<path d="M224 101h18v16h-18z" {_TRAIT} stroke-width="3"/>', '<path d="M229 105.500h8v7h-8z" fill="var(--l-accent)"/>', _t(230, 132, "Autel des", "parfums", taille=12.5, pas=14),
             _t(318, 68, "Arche de", "l’alliance", taille=12.5), '<path d="M300 96h15v42h-15z" fill="var(--l-accent)"/>',
             f'<path d="M315 104c8 0 10-6 18-8 12-3 14 12 11 21 4 10 0 22-11 20-8-2-10-7-18-7" {_TRAIT} stroke-width="2"/>',
             _t(318, 160, "LIEU", "TRÈS SAINT"), _t(384, 116, "4,5", "m", taille=12.5), _t(229, 212, "13,5 m"),
             f'<path d="M340 230h-26M321 224l-8 6 8 6" {_TRAIT} stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"/>', _t(364, 235, "EST", taille=14))),
    "historacles-70": (
        "De 457 av. J.-C. à 27 ap. J.-C. : 69 semaines prophétiques = 483 années littérales ; de 27 à 34 ap. J.-C. : 1 semaine = 7 années ; en 31 ap. J.-C., la croix ; "
        "de 457 av. J.-C. à 34 ap. J.-C. : 70 semaines prophétiques = 490 années littérales",
        _svg(176, _mots(14, 48, ["457 av. J.-C."], "start"), _mots(302, 48, ["27 ap. J.-C."], "end", taille=13), _mots(330, 18, ["31 ap. J.-C."]), _mots(394, 48, ["34 ap."], "end", taille=13),
             _croix(330, 26), _axe(24, 376, 62, (24, 280, 376)), _duree(24, 280, 94, "69 semaines prophétiques", "= 483 années littérales"),
             _duree(280, 376, 94, "1 semaine", "= 7 années"), _duree(24, 376, 144, "70 semaines prophétiques = 490 années littérales"))),
    "historacles-2300": (
        "De 457 av. J.-C. à 27 ap. J.-C. : 483 années ; de 27 à 34 ap. J.-C. : 7 années ; en 31 ap. J.-C., la croix ; de 457 av. J.-C. à 34 ap. J.-C. : 490 années ; "
        "de 34 à 1844 ap. J.-C. : 1 810 années ; en tout, 2 300 jours prophétiques = 2 300 années littérales",
        _svg(208, _mots(14, 48, ["457 av. J.-C."], "start"), _mots(134, 48, ["27"]), _mots(161, 18, ["31 ap. J.-C."]), _mots(181, 48, ["34 ap. J.-C."], "start"), _mots(388, 48, ["1844 ap. J.-C."], "end"),
             _croix(161, 26), _axe(24, 376, 62, (24, 134, 188, 376)), _duree(24, 134, 94, "483 années"), _duree(134, 188, 94, "7", "années"),
             _duree(24, 188, 140, "490 années"), _duree(188, 376, 140, "1 810 années"), _duree(24, 376, 178, "2 300 jours prophétiques = 2 300 années littérales"))),
})
