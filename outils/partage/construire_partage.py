"""Pages de partage : un lien qui montre un aperçu (titre, phrase, image) dans WhatsApp, Messenger, Facebook.

Le site s’ouvre par des adresses en « #/… », que les aperçus de liens ne lisent pas. Chaque série et chaque
document reçoit donc une petite page fixe, avec ses balises og: et son image, qui renvoie aussitôt au site :

    p/<série>.html          ->  /#/serie/<série>       image p/img/<série>.jpg
    p/<série>/<doc>.html    ->  /#/lire/<série>/<doc>  image p/img/<série>/<doc>.jpg (celle du short de l’étude),
                                                       sinon celle de la série
    p/bd/<bd>.html          ->  /#/bd/<bd>             image p/img/bd/<bd>.jpg (la Bible en BD, donnees/bd.js)
    p/bd/<bd>/<n>.html      ->  /#/bd/<bd>/<n>         image p/img/bd/<bd>/<n>.jpg (la vignette du chapitre)
    p/inviter.html          ->  /                      image p/img/inviter.jpg

La page renvoie au site par un script (sans « meta refresh » : l’aperçu de Facebook le suivrait jusqu’à
l’accueil et prendrait son titre). Les images (1200 × 630) ont l’allure des têtes de page du site : la photo à droite,
qui se fond dans sa propre couleur sombre (donnees/palettes.js, donnees/couvertures.js), et la phrase de l’étude à gauche.
Lancer après outils/shorts/construire_shorts.py et outils/generer_bibliotheque.py :
    python3 outils/partage/construire_partage.py          (ne refait que les images qui manquent)
    python3 outils/partage/construire_partage.py --tout   (refait toutes les images)
"""
import html
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "outils" / "images"))
from historacles import rvb          # noqa: E402  (OKLCH → sRGB, comme assets/palette.js)
SITE = "https://mission.ka-ilei.com"
SORTIE = RACINE / "p"
L, H = 1200, 630


def lire_js(chemin):
    t = chemin.read_text(encoding="utf-8")
    return json.loads(t[t.index("{"):t.rindex("}") + 1])


def polices():
    """Les polices du site (woff2) converties pour Pillow, dans un dossier temporaire."""
    dossier = Path(tempfile.mkdtemp(prefix="polices-"))
    sortie = {}
    for nom in ["alegreya-latin-600-normal", "atkinson-hyperlegible-latin-400-normal", "atkinson-hyperlegible-latin-700-normal"]:
        t = TTFont(RACINE / "assets/fonts" / f"{nom}.woff2")
        t.flavor = None
        if nom.startswith("atkinson"):      # le zéro sans barre, comme sur le site (outils/polices/construire.py)
            z = TTFont(RACINE / "assets/fonts" / f"mission-chiffres-{nom.split('-')[3]}.woff2")
            t["glyf"]["zero"] = z["glyf"]["zero"]
        t.save(dossier / f"{nom}.ttf")
        sortie[nom] = str(dossier / f"{nom}.ttf")
    return dossier, sortie


def insecables(t):
    for c in ":;?!»":
        t = t.replace(" " + c, " " + c)
    return t.replace("« ", "« ")


def couper(d, texte, police, largeur):
    lignes = []
    for para in texte.split("\n"):
        ligne = ""
        for mot in para.split(" "):
            essai = f"{ligne} {mot}" if ligne else mot
            if ligne and d.textlength(essai, font=police) > largeur:
                lignes.append(ligne)
                ligne = mot
            else:
                ligne = essai
        lignes.append(ligne)
    return lignes


def couleur(L_, C, teinte):
    """Une couleur du site (OKLCH) en (r, v, b) de 0 à 255."""
    return tuple(int(x * 255 + 0.5) for x in rvb(np.array([L_]), np.array([C]), teinte)[0])


def fond(chemin, teinte, x=50, y=40):
    """La photo à droite, qui se fond dans sa couleur sombre : la même tête que sur le site, à l’ordinateur."""
    h, force = teinte
    sombre = np.array(couleur(0.262, 0.07 * force / 100, h), np.float32)
    toile = np.empty((H, L, 3), np.float32)
    toile[:] = sombre
    if chemin and chemin.exists():
        im = Image.open(chemin).convert("RGB")
        l = round(L * 0.64)
        k = max(l / im.width, H / im.height)
        im = im.resize((max(l, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
        g, t = round((im.width - l) * x / 100), round((im.height - H) * y / 100)
        a = np.asarray(im.crop((g, t, g + l, t + H))).astype(np.float32)
        m = np.interp(np.linspace(0, 1, l), [0, 0.36, 0.68, 1], [0, 0.34, 1, 1])[None, :, None]
        toile[:, L - l:] = a * m + toile[:, L - l:] * (1 - m)
    return Image.fromarray(toile.clip(0, 255).astype(np.uint8))


def image_partage(sortie, photo, haut, phrase, ref, P, teinte=(187, 60), cadre=(50, 40)):
    im = fond(photo, teinte, *cadre)
    d = ImageDraw.Draw(im)
    doux = couleur(0.88, 0.04 * teinte[1] / 100, teinte[0])
    x, largeur = 70, 620
    petite = ImageFont.truetype(P["atkinson-hyperlegible-latin-700-normal"], 26)
    marque = ImageFont.truetype(P["atkinson-hyperlegible-latin-400-normal"], 24)
    marque_g = ImageFont.truetype(P["atkinson-hyperlegible-latin-700-normal"], 24)
    refp = ImageFont.truetype(P["atkinson-hyperlegible-latin-700-normal"], 29)
    phrase = insecables(phrase)
    for taille in range(60, 33, -2):
        grande = ImageFont.truetype(P["alegreya-latin-600-normal"], taille)
        lignes = couper(d, phrase, grande, largeur)
        if len(lignes) <= (4 if taille > 44 else 6):
            break
    pas = round(taille * 1.17)
    haut_l = couper(d, insecables(haut), petite, largeur)[:2]
    total = len(haut_l) * 36 + 26 + len(lignes) * pas + (54 if ref else 0)
    y = max(56, (H - 70 - total) // 2)
    for t in haut_l:
        d.text((x, y), t, font=petite, fill=doux)
        y += 36
    y += 26
    for t in lignes:
        d.text((x, y), t, font=grande, fill=(255, 255, 255))
        y += pas
    if ref:
        d.text((x, y + 18), insecables(ref), font=refp, fill=(240, 194, 75))
    d.text((x, H - 62), "Mission", font=marque_g, fill=(255, 255, 255))
    d.text((x + d.textlength("Mission  ", font=marque_g), H - 62), "mission.ka-ilei.com", font=marque, fill=doux)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    im.save(sortie, "JPEG", quality=80, optimize=True, progressive=True)


def page(chemin, titre, description, image, adresse_site, lien_page):
    e = lambda s: html.escape(s, quote=True)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
<meta property="og:site_name" content="Mission">
<meta property="og:type" content="article">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(lien_page)}">
<meta property="og:image" content="{e(image)}">
<meta property="og:image:width" content="{L}">
<meta property="og:image:height" content="{H}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1E3D3A">
<link rel="icon" href="/assets/icones/favicon.svg" type="image/svg+xml">
<script>location.replace({json.dumps(adresse_site)});</script>
</head>
<body>
<p><a href="{e(adresse_site)}">{e(titre)}</a></p>
</body>
</html>
""", encoding="utf-8")


def main():
    tout = "--tout" in sys.argv
    B = lire_js(RACINE / "donnees/bibliotheque.js")
    # comme sur le site : « Psaume 33:9 » (le livre s’appelle « Psaumes », un seul s’appelle « Psaume »)
    shorts = {x["f"]: {**x, "r": x["r"].replace("Psaumes ", "Psaume ")} for x in json.loads((RACINE / "donnees/shorts.json").read_text(encoding="utf-8"))["shorts"]}
    niveaux = {n["id"]: n for n in B["niveaux"]}
    palettes = lire_js(RACINE / "donnees/palettes.js")
    couvertures = lire_js(RACINE / "donnees/couvertures.js")
    dossier, P = polices()
    faites = 0
    pages = 0
    try:
        def img(nom_jpg, *args, **kw):
            nonlocal faites
            sortie = SORTIE / "img" / nom_jpg
            if tout or not sortie.exists():
                image_partage(sortie, *args, P, **kw)
                faites += 1
            return f"{SITE}/p/img/{nom_jpg}"

        for s in B["series"]:
            n = niveaux[s["niveau"]]
            c = couvertures[s["id"]]
            photo_s = c["g"].replace("shorts/", "")
            photo = RACINE / "assets/images" / f"{photo_s}.webp"
            nb = len(s["lecons"])
            compte = f"{nb} études" if nb > 1 else ("Une étude" if nb else "Documents pour l’animateur")
            image_s = img(f"{s['id']}.jpg", photo, f"Étape {n['num']} · {n['verbe']}", s["titre"], compte,
                          teinte=c["t"], cadre=(c.get("gx", 50), c.get("gy", 45)))
            page(SORTIE / f"{s['id']}.html", f"{s['titre']} — Mission", s["texte"], image_s,
                 f"/#/serie/{s['id']}", f"{SITE}/p/{s['id']}.html")
            pages += 1
            docs = []
            for l in s["lecons"]:
                for d in l["docs"]:
                    docs.append((d, l, None))
                for j in l.get("jours") or []:
                    for d in j["docs"]:
                        docs.append((d, l, j))
            for d in s["ressources"]:
                docs.append((d, None, None))
            for d, l, j in docs:
                f = d.get("f")
                if not f:
                    continue
                if j:
                    titre = f"{j['nom']}{' : ' + j['titre'] if j.get('titre') else ''} — semaine {l['num']}, {l['titre']}"
                elif l:
                    titre = (f"Étude {l['num']} · " if l.get("num") else "") + l["titre"]
                    if len(l["docs"]) > 1:
                        titre += f" ({d['libelle'].lower()})"
                else:
                    titre = d.get("titre") or s["titre"]
                x = shorts.get(f)
                if x:
                    nom = (l or {}).get("image") or photo_s
                    haut = s["titre"] + (f" · étude {l['num']}" if l and l.get("num") else "")
                    image_d = img(f"{f}.jpg", RACINE / "assets/images" / f"{nom}.webp", haut, x["i"], x["r"], teinte=palettes.get(nom, c["t"]))
                    description = f"{x['i']} {x['r']}"
                else:
                    image_d = image_s
                    description = s["texte"]
                page(SORTIE / f"{f}.html", f"{titre} — {s['titre']}", description, image_d, f"/#/lire/{f}", f"{SITE}/p/{f}.html")
                pages += 1

        # la Bible en BD : une page par bande dessinée, une par chapitre
        t = (RACINE / "donnees/bd.js").read_text(encoding="utf-8")
        for b in json.loads(t[t.index("["):t.rindex("]") + 1]):
            dessins = RACINE / "assets/images/bd" / b["id"]
            nom, terre = f"{b['titre']}, {b['sous']}", (52, 80)
            image_b = img(f"bd/{b['id']}.jpg", dessins / "tete.webp", "La Bible en BD", nom, f"{b['ref']}, en {len(b['chapitres'])} chapitres", teinte=terre, cadre=(50, 33))
            page(SORTIE / "bd" / f"{b['id']}.html", f"{nom} — La Bible en BD", f"{b['texte']} À lire sur son téléphone, avec le texte de la Bible.", image_b,
                 f"/#/bd/{b['id']}", f"{SITE}/p/bd/{b['id']}.html")
            pages += 1
            for c in b["chapitres"]:
                image_c = img(f"bd/{b['id']}/{c['n']}.jpg", dessins / f"v{c['n']:02d}.webp", f"{b['titre']} en BD · chapitre {c['n']}", c["t"], c["r"], teinte=terre, cadre=(50, 12))
                page(SORTIE / "bd" / b["id"] / f"{c['n']}.html", f"{c['t']} — {b['titre']} en BD, chapitre {c['n']}", f"{c['s']} {c['r']}", image_c,
                     f"/#/bd/{b['id']}/{c['n']}", f"{SITE}/p/bd/{b['id']}/{c['n']}.html")
                pages += 1

        # la page « Inviter un ami » : le site entier
        image_i = img("inviter.jpg", RACINE / "assets/images/niveau-connaitre.webp", "Mission · études bibliques",
                      "Des études bibliques à lire sur son téléphone, seul ou en petit groupe.", "Rencontrer, grandir, mûrir en Jésus-Christ",
                      teinte=(187, 60), cadre=(50, 55))
        page(SORTIE / "inviter.html", "Mission — études bibliques pour les petits groupes",
             "Rencontrer, grandir, mûrir en Jésus-Christ : des études bibliques en français, à lire sur téléphone ou sur ordinateur.",
             image_i, "/", f"{SITE}/p/inviter.html")
        pages += 1
    finally:
        shutil.rmtree(dossier, ignore_errors=True)
    print(f"{pages} pages, {faites} images refaites")


if __name__ == "__main__":
    main()
