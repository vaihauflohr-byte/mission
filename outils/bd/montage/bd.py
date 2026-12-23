# -*- coding: utf-8 -*-
"""Lettrage et montage d'un chapitre de BD au format webtoon (bande verticale de 1000 px de large).

Les bulles sont posées DANS le dessin, à des places choisies case par case (coordonnées en fractions de la case),
avec une pointe courbe qui s'arrête près de la bouche de celui qui parle. Tout est dessiné trois fois plus grand
puis réduit, pour des contours nets.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__))
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"


def _police(*chemins):
    """Le premier fichier de police qui existe (d'abord le dossier « polices » livré avec ce fichier)."""
    for c in chemins:
        if os.path.isfile(c):
            return c
    raise FileNotFoundError("police introuvable : " + chemins[0])


F_BULLE = _police(os.path.join(ICI, "polices/comic-neue-700.woff"),
                  os.path.join(ICI, "node_modules/@fontsource/comic-neue/files/comic-neue-latin-700-normal.woff"))
F_SFX = _police(os.path.join(ICI, "polices/bangers-400.woff"),
                os.path.join(ICI, "node_modules/@fontsource/bangers/files/bangers-latin-400-normal.woff"))
F_RECIT = _police(os.path.join(ICI, "polices/Bitter-Italic.ttf"), GF + "bitter/Bitter-Italic[wght].ttf")
F_TITRE = _police(os.path.join(ICI, "polices/Bitter.ttf"), GF + "bitter/Bitter[wght].ttf")

LW = 1000                 # largeur de la bande
S = 3                     # suréchantillonnage des bulles
ENCRE = (26, 22, 20)
BLANC = (255, 255, 255)
PARCH = (248, 236, 204)
BRUN = (74, 44, 20)


def police(chemin, px, graisse=None):
    f = ImageFont.truetype(chemin, int(round(px)))
    if graisse:
        try:
            f.set_variation_by_axes([graisse])
        except Exception:  # police sans axe de graisse
            pass
    return f


def typo(t):
    """Espaces insécables de la typographie française (avant ; : ! ? et dans les guillemets)."""
    for a in (" ;", " :", " !", " ?", " »"):
        t = t.replace(a, "\u00a0" + a[1])
    return t.replace("« ", "«\u00a0")


# ---------- texte en forme d'ovale : des lignes plus courtes en haut et en bas ----------
def _remplir(mots, f, largeurs):
    """Range les mots sur len(largeurs) lignes au plus ; None si tout ne tient pas."""
    lignes, i = [], 0
    for w in largeurs:
        if i >= len(mots):
            break
        ligne = mots[i]; i += 1
        if f.getlength(ligne) > w and len(largeurs) > 1:
            return None
        while i < len(mots) and f.getlength(ligne + " " + mots[i]) <= w:
            ligne += " " + mots[i]; i += 1
        lignes.append(ligne)
    return lignes if i >= len(mots) else None


def composer(texte, f, larg_max, forme=1.55, ovale=True):
    """Découpe le texte en lignes centrées. Rend (lignes, largeur, hauteur, interligne)."""
    mots = typo(texte).split(" ")
    inter = int(f.size * 1.16)
    mieux = None
    for n in range(1, 9):
        # profil d'ovale : la ligne du milieu est la plus longue
        prof = [math.sqrt(max(0.0, 1 - ((2 * k + 1 - n) / (n + 0.9)) ** 2)) if (ovale and n > 2) else 1.0 for k in range(n)]
        lo, hi, ok = 40, larg_max, None
        if _remplir(mots, f, [hi * p for p in prof]) is None:
            continue
        while hi - lo > 6:
            mid = (lo + hi) / 2
            if _remplir(mots, f, [mid * p for p in prof]) is None:
                lo = mid
            else:
                hi = mid
        lignes = _remplir(mots, f, [hi * p for p in prof])
        if len(lignes) != n:
            continue
        w = max(f.getlength(x) for x in lignes); h = inter * n
        ecart = abs(math.log((w / max(h, 1)) / forme))
        # une ligne orpheline d'un seul petit mot est laide
        if n > 1 and (len(lignes[-1]) <= 3 or len(lignes[0]) <= 2):
            ecart += 0.5
        if mieux is None or ecart < mieux[0]:
            mieux = (ecart, lignes, w, h)
    if mieux is None:     # texte d'un seul mot trop long : tel quel
        return [typo(texte)], f.getlength(typo(texte)), inter, inter
    return mieux[1], mieux[2], mieux[3], inter


def _superellipse(cx, cy, rx, ry, n=2.35, pas=96):
    pts = []
    for k in range(pas):
        a = 2 * math.pi * k / pas
        c, s = math.cos(a), math.sin(a)
        pts.append((cx + rx * math.copysign(abs(c) ** (2 / n), c), cy + ry * math.copysign(abs(s) ** (2 / n), s)))
    return pts


def _eclats(cx, cy, rx, ry, pointes=18):
    """Contour en étoile, pour les cris."""
    pts = []
    for k in range(pointes * 2):
        a = 2 * math.pi * k / (pointes * 2) - math.pi / 2
        r = 1.0 if k % 2 == 0 else 0.80
        r *= 1 + 0.05 * math.sin(k * 2.7)
        pts.append((cx + rx * 1.12 * r * math.cos(a), cy + ry * 1.2 * r * math.sin(a)))
    return pts


def _queue(cx, cy, rx, ry, tx, ty, base=30, retrait=0.0):
    """Pointe courbe : part du bord de la bulle, s'effile vers (tx, ty)."""
    dx, dy = tx - cx, ty - cy
    d = math.hypot(dx, dy) or 1
    ux, uy = dx / d, dy / d
    # point de départ : un peu à l'intérieur du bord, dans la direction de la cible
    t = 1 / math.sqrt((ux / rx) ** 2 + (uy / ry) ** 2)
    bx, by = cx + ux * t * 0.86, cy + uy * t * 0.86
    px, py = -uy, ux
    ex, ey = tx - ux * retrait, ty - uy * retrait
    # léger galbe : le milieu de la pointe est déporté
    L = math.hypot(ex - bx, ey - by)
    g = min(0.16 * L, 26) * (1 if dx >= 0 else -1)
    mx, my = (bx + ex) / 2 + px * g, (by + ey) / 2 + py * g
    a = (bx + px * base / 2, by + py * base / 2)
    b = (bx - px * base / 2, by - py * base / 2)
    pts = []
    for k in range(13):       # bord 1 : de a vers la pointe
        u = k / 12
        x = (1 - u) ** 2 * a[0] + 2 * (1 - u) * u * (mx + px * base * 0.22) + u * u * ex
        y = (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * (my + py * base * 0.22) + u * u * ey
        pts.append((x, y))
    for k in range(13):       # bord 2 : de la pointe vers b
        u = 1 - k / 12
        x = (1 - u) ** 2 * b[0] + 2 * (1 - u) * u * (mx - px * base * 0.22) + u * u * ex
        y = (1 - u) ** 2 * b[1] + 2 * (1 - u) * u * (my - py * base * 0.22) + u * u * ey
        pts.append((x, y))
    return pts


def bulle(img, textes, centre, vers=None, larg=420, corps=33, cri=False, pensee=False, lueur=None, base=30,
          retrait=14, couleur=ENCRE, fond=BLANC, trait=5):
    """Pose une bulle (ou plusieurs bulles soudées : textes = liste) sur img.
    centre : (x, y) du centre de la première bulle, en pixels de img ; vers : (x, y) près de la bouche.
    Rend la boîte englobante (x0, y0, x1, y1)."""
    if isinstance(textes, str):
        textes = [textes]
    f = police(F_BULLE, corps * S)
    formes, y = [], centre[1] * S
    cx = centre[0] * S
    for k, t in enumerate(textes):
        lignes, w, h, inter = composer(t.upper(), f, larg * S)
        rx = w / 2 + corps * S * (1.05 if not cri else 1.25)
        ry = h / 2 + corps * S * (0.72 if not cri else 1.0)
        if k:       # bulle soudée : décalée sous la précédente, elles se chevauchent un peu
            prx, pry, pcx, pcy = formes[-1][2], formes[-1][3], formes[-1][0], formes[-1][1]
            y = pcy + pry * 0.80 + ry * 0.80
            cx = pcx + (prx * 0.34 if k % 2 else -prx * 0.34)
        formes.append((cx, y, rx, ry, lignes, inter, h))
    x0 = min(c - rx for c, _, rx, _, _, _, _ in formes); x1 = max(c + rx for c, _, rx, _, _, _, _ in formes)
    y0 = min(c - ry for _, c, _, ry, _, _, _ in formes); y1 = max(c + ry for _, c, _, ry, _, _, _ in formes)
    pad = 60 * S
    if vers:
        x0, x1 = min(x0, vers[0] * S), max(x1, vers[0] * S); y0, y1 = min(y0, vers[1] * S), max(y1, vers[1] * S)
    ox, oy = int(x0 - pad), int(y0 - pad)
    W, H = int(x1 - x0 + 2 * pad), int(y1 - y0 + 2 * pad)
    masque_trait = Image.new("L", (W, H), 0); masque_fond = Image.new("L", (W, H), 0)
    dt, df = ImageDraw.Draw(masque_trait), ImageDraw.Draw(masque_fond)
    e = trait * S
    polys = []
    for (c, cy, rx, ry, _, _, _) in formes:
        polys.append(_eclats(c - ox, cy - oy, rx, ry) if cri else _superellipse(c - ox, cy - oy, rx, ry))
    if vers:
        c, cy, rx, ry = formes[-1][0] if len(formes) > 1 and vers[1] * S > formes[-1][1] else formes[0][0], None, None, None
        # la pointe part de la bulle la plus proche de la cible
        proche = min(formes, key=lambda q: math.hypot(vers[0] * S - q[0], vers[1] * S - q[1]))
        polys.append(_queue(proche[0] - ox, proche[1] - oy, proche[2], proche[3], vers[0] * S - ox, vers[1] * S - oy,
                            base=base * S, retrait=retrait * S))
    for p in polys:
        df.polygon(p, fill=255)
    # le trait : le fond épaissi de l'épaisseur du trait
    masque_trait = masque_fond.filter(ImageFilter.MaxFilter(2 * (e // 2) + 1)) if e < 12 else masque_fond.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.MaxFilter(2 * ((e - 10) // 2) + 1))
    calque = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if lueur:       # halo doux autour de la bulle (paroles de l'ange, prières)
        halo = masque_trait.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(10 * S))
        calque.paste(Image.new("RGBA", (W, H), lueur + (255,)), (0, 0), halo.point(lambda v: int(v * 0.75)))
    calque.paste(Image.new("RGBA", (W, H), couleur + (255,)), (0, 0), masque_trait)
    calque.paste(Image.new("RGBA", (W, H), fond + (255,)), (0, 0), masque_fond)
    d = ImageDraw.Draw(calque)
    for (c, cy, rx, ry, lignes, inter, h) in formes:
        yy = cy - oy - h / 2 - inter * 0.06
        for ligne in lignes:
            wl = f.getlength(ligne)
            d.text((c - ox - wl / 2, yy), ligne, font=f, fill=couleur + (255,))
            yy += inter
    petit = calque.resize((W // S, H // S), Image.LANCZOS)
    img.paste(petit, (ox // S, oy // S), petit)
    return (int(x0 / S), int(y0 / S), int(x1 / S), int(y1 / S))


def recit(img, texte, xy, larg=560, corps=29, ancre="hg", fond=PARCH, encre=BRUN, sombre=False):
    """Cartouche du narrateur. xy : coin (ancre « hg », « hd », « bg », « bd ») ou centre haut (« hc »). Rend sa boîte."""
    f = police(F_RECIT, corps * S, 560)
    mots = typo(texte).split(" ")
    lignes, ligne = [], ""
    for m in mots:
        essai = (ligne + " " + m).strip()
        if f.getlength(essai) <= (larg - 2 * 22) * S or not ligne:
            ligne = essai
        else:
            lignes.append(ligne); ligne = m
    lignes.append(ligne)
    # dernière ligne d'un seul mot : on équilibre en resserrant un peu
    inter = int(corps * S * 1.34)
    w = int(max(f.getlength(x) for x in lignes)) + 2 * 22 * S
    h = inter * len(lignes) + 2 * 15 * S
    if sombre:
        fond, encre = (24, 20, 18), (244, 232, 204)
    pad = 14 * S
    calque = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ombre = Image.new("L", calque.size, 0)
    ImageDraw.Draw(ombre).rectangle([pad + 5 * S, pad + 6 * S, pad + w + 5 * S, pad + h + 6 * S], fill=120)
    calque.paste(Image.new("RGBA", calque.size, (0, 0, 0, 255)), (0, 0), ombre.filter(ImageFilter.GaussianBlur(4 * S)))
    d = ImageDraw.Draw(calque)
    d.rectangle([pad, pad, pad + w, pad + h], fill=fond + (255,), outline=(encre if not sombre else (150, 120, 80)) + (255,), width=3 * S)
    yy = pad + 15 * S - int(corps * S * 0.08)
    for ligne in lignes:
        d.text((pad + 22 * S, yy), ligne, font=f, fill=encre + (255,))
        yy += inter
    petit = calque.resize((calque.width // S, calque.height // S), Image.LANCZOS)
    W, H = w // S, h // S
    x, y = xy
    if ancre == "hd":
        x -= W
    elif ancre == "bg":
        y -= H
    elif ancre == "bd":
        x -= W; y -= H
    elif ancre == "hc":
        x -= W // 2
    img.paste(petit, (int(x - pad // S), int(y - pad // S)), petit)
    return (int(x), int(y), int(x) + W, int(y) + H)


def bruit(img, texte, centre, corps=150, angle=-8, fond=(255, 206, 48), bord=ENCRE, liseré=(255, 255, 255), penche=0.0):
    """Bruitage dessiné : grosses lettres, contour épais, liseré clair, incliné."""
    f = police(F_SFX, corps * 2)
    e = max(6, int(corps * 2 * 0.07))
    w = int(f.getlength(texte)) + 8 * e + 80; h = int(corps * 2 * 1.5) + 8 * e
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.text((w // 2, h // 2), texte, font=f, anchor="mm", fill=liseré + (255,), stroke_width=int(e * 2.1), stroke_fill=liseré + (255,))
    d.text((w // 2 + e // 2, h // 2 + e // 2), texte, font=f, anchor="mm", fill=bord + (255,), stroke_width=int(e * 1.25), stroke_fill=bord + (255,))
    d.text((w // 2, h // 2), texte, font=f, anchor="mm", fill=fond + (255,), stroke_width=e, stroke_fill=bord + (255,))
    # reflet : la moitié haute un peu plus claire
    haut = Image.new("RGBA", (w, h), (255, 255, 255, 0)); dh = ImageDraw.Draw(haut)
    dh.text((w // 2, h // 2), texte, font=f, anchor="mm", fill=(255, 255, 255, 70))
    masque = Image.new("L", (w, h), 0); ImageDraw.Draw(masque).rectangle([0, 0, w, int(h * 0.47)], fill=255)
    c.paste(haut, (0, 0), Image.composite(haut.split()[3], Image.new("L", (w, h), 0), masque))
    if penche:
        c = c.transform(c.size, Image.AFFINE, (1, penche, -penche * h / 2, 0, 1, 0), Image.BICUBIC)
    c = c.rotate(angle, expand=True, resample=Image.BICUBIC)
    c = c.resize((c.width // 2, c.height // 2), Image.LANCZOS)
    img.paste(c, (int(centre[0] - c.width / 2), int(centre[1] - c.height / 2)), c)


# ---------- montage de la bande ----------
def titre_chapitre(num, titre, ref, sombre=False):
    im = Image.new("RGB", (LW, 300), PARCH); d = ImageDraw.Draw(im)
    f0 = police(F_TITRE, 30, 500); f1 = police(F_TITRE, 62, 800); f2 = police(F_TITRE, 28, 500)
    t0 = f"CHAPITRE {num}"
    d.text((LW / 2, 62), t0, font=f0, anchor="mm", fill=(140, 100, 60))
    while f1.getlength(titre) > LW - 90:
        f1 = police(F_TITRE, f1.size - 3, 800)
    d.text((LW / 2, 138), titre, font=f1, anchor="mm", fill=BRUN)
    d.text((LW / 2, 222), ref, font=f2, anchor="mm", fill=(110, 80, 50))
    for yy in (24, 274):
        d.line([(LW * 0.3, yy), (LW * 0.7, yy)], fill=(190, 150, 90), width=3)
    return im


def degrade(h, c0, c1):
    """Bande verticale qui passe de c0 à c1."""
    col = Image.new("RGB", (1, h))
    for y in range(h):
        u = y / max(1, h - 1); u = u * u * (3 - 2 * u)
        col.putpixel((0, y), tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3)))
    return col.resize((LW, h))


def poser_case(bande, im, y, marge=0, cadre=3, larg=None):
    """Colle une case à la largeur de la bande (moins les marges). Rend son rectangle (x, y, w, h)."""
    w = (larg or LW) - 2 * marge
    h = int(round(im.height * w / im.width))
    case = im.convert("RGB").resize((w, h), Image.LANCZOS)
    x = marge + ((LW - (larg or LW)) // 2)
    bande.paste(case, (x, y))
    if cadre:
        ImageDraw.Draw(bande).rectangle([x, y, x + w - 1, y + h - 1], outline=ENCRE, width=cadre)
    return (x, y, w, h)


def pt(rect, fx, fy):
    """Point d'une case, en fractions de sa largeur et de sa hauteur (peut sortir de la case)."""
    x, y, w, h = rect
    return (x + fx * w, y + fy * h)


def reference(bande, rect, texte, clair=False):
    d = ImageDraw.Draw(bande); f = police(F_TITRE, 21, 450)
    x, y, w, h = rect
    d.text((x + w - 6, y + h + 9), texte, font=f, anchor="ra", fill=(170, 160, 150) if clair else (140, 140, 140))
