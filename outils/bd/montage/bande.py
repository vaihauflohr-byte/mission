# -*- coding: utf-8 -*-
"""Montage d'un chapitre en bande verticale de 1000 px : cases, gros plans, récitatifs, bulles, contrôles automatiques."""
import sys, os, re, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '/root/bd'); import bd
from dessins import CADRES, morceau, ICI
CLAIR, SOMBRE = (247, 242, 232), (22, 18, 16); S = 3
JUGES = json.load(open(ICI + 'juges.json', encoding='utf-8')); JUGES = {k: v.replace('A cette vue', 'À cette vue').replace('Etam', 'Étam') for k, v in JUGES.items()}
# visages à ne jamais couvrir : (centre x, centre y, demi-largeur, demi-hauteur) dans le dessin d'origine
VISAGES = {'p01-1': [(241, 300, 48, 58), (550, 250, 34, 42), (700, 222, 38, 48), (830, 262, 34, 42), (1190, 395, 44, 56)], 'p01-2': [(737, 425, 38, 50), (922, 402, 42, 58)], 'p01-3': [(476, 285, 32, 42), (783, 160, 38, 50)],
 'p01-4': [(766, 265, 88, 125)], 'p01-5': [(464, 295, 32, 42), (815, 280, 42, 58)], 'p02-1': [(805, 210, 48, 62), (991, 262, 42, 56)], 'p02-2': [(290, 262, 38, 48), (518, 272, 32, 42), (910, 205, 38, 50)],
 'p02-3': [(485, 275, 40, 52), (762, 165, 42, 58)], 'p02-4': [(743, 162, 24, 32), (345, 680, 40, 30), (520, 725, 40, 30)], 'p02-5': [(651, 430, 44, 58), (904, 380, 40, 52)], 'p03-1': [(405, 420, 48, 62), (595, 430, 52, 66), (480, 605, 34, 34)],
 'p03-2': [(370, 556, 40, 50), (575, 398, 42, 56)], 'p03-4': [(472, 275, 42, 56)], 'p04-1': [(545, 215, 40, 52), (880, 285, 36, 48)], 'p05-1': [(943, 145, 40, 54)], 'p05-2': [(353, 262, 36, 48), (486, 290, 32, 42), (820, 265, 62, 84)],
 'p05-3': [(697, 415, 40, 54), (500, 420, 34, 44), (945, 290, 28, 38), (845, 280, 26, 36), (760, 290, 26, 36), (1055, 300, 26, 36)], 'p05-4': [(312, 258, 48, 64), (674, 425, 34, 44), (795, 395, 40, 54), (935, 318, 38, 50)],
 'p05-5': [(690, 340, 100, 135), (184, 365, 38, 50), (317, 365, 34, 46), (409, 372, 32, 44), (887, 362, 34, 46), (1025, 375, 38, 50)], 'p06-1': [(550, 228, 36, 48), (330, 205, 40, 52), (815, 210, 38, 50), (1070, 210, 38, 52)],
 'p06-2': [(565, 478, 52, 68), (662, 385, 58, 78), (539, 205, 30, 40), (875, 200, 30, 40), (1043, 225, 34, 44), (691, 172, 32, 36)], 'p06-3': [(432, 295, 48, 62), (213, 290, 38, 50), (610, 295, 34, 46), (840, 275, 62, 90), (752, 345, 26, 36)],
 'p06-4': [(789, 178, 40, 54)], 'p06-5': [(893, 292, 40, 54), (230, 632, 14, 18), (265, 632, 14, 18), (302, 625, 14, 18)], 'p07-1': [(530, 165, 38, 52), (905, 180, 40, 54), (1087, 226, 24, 34)], 'p07-2': [(516, 245, 42, 58)],
 'p07-3': [(566, 258, 50, 66)], 'p07-5': [(778, 286, 40, 54)], 'p08-1': [(578, 590, 40, 52), (784, 660, 40, 54), (735, 880, 40, 50), (157, 845, 36, 46)], 'p08-2': [(324, 268, 28, 36), (492, 872, 40, 52), (627, 930, 40, 52), (195, 985, 40, 52)],
 'p08-3': [(385, 345, 62, 100), (645, 600, 64, 88), (460, 388, 38, 50), (565, 408, 38, 50), (680, 380, 34, 46), (772, 398, 42, 54)], 'p08-4': [(460, 325, 46, 62), (240, 428, 40, 54), (705, 430, 40, 54)],
 'p09-1': [(530, 182, 50, 68), (1042, 155, 38, 50), (1245, 185, 40, 54), (880, 145, 32, 42)], 'p09-2': [(550, 258, 52, 66), (230, 312, 34, 44), (1025, 212, 34, 46)], 'p09-3': [(584, 296, 38, 50)], 'p09-4': [(580, 250, 52, 70)], 'p09-5': [(738, 308, 52, 68)],
 'p10-1': [(385, 340, 32, 42), (562, 335, 34, 42), (695, 462, 28, 34), (242, 345, 28, 38), (100, 372, 28, 36)], 'p10-2': [(683, 215, 34, 44), (143, 415, 32, 42), (1457, 405, 32, 42)], 'p11-1': [(580, 235, 36, 48), (688, 182, 36, 50)],
 'p11-2': [(800, 398, 46, 60), (230, 415, 40, 54), (473, 275, 40, 54), (450, 555, 52, 72)], 'p11-3': [(425, 255, 48, 64), (728, 225, 52, 72)], 'p11-4': [(435, 245, 36, 50), (292, 430, 40, 54), (870, 230, 26, 36), (958, 232, 26, 36)],
 'p11-5': [(876, 330, 44, 60), (190, 292, 36, 48), (426, 315, 30, 40), (1042, 275, 32, 42)], 'p12-1': [(550, 335, 40, 54), (788, 135, 36, 50)], 'p12-2': [(712, 205, 42, 58), (428, 365, 32, 44)], 'p12-3': [(500, 262, 58, 82), (752, 300, 50, 68)],
 'p12-4': [(285, 650, 46, 44), (775, 252, 34, 46)], 'p12-5': [(532, 312, 42, 56), (122, 432, 32, 42), (268, 408, 26, 36), (190, 415, 26, 34)], 'p13-1': [(540, 195, 40, 54), (850, 180, 50, 60)], 'p13-2': [(507, 230, 48, 66), (815, 318, 42, 58)],
 'p13-3': [(403, 395, 34, 46), (683, 385, 34, 46), (922, 370, 36, 48)], 'p13-4': [(685, 245, 38, 52), (490, 345, 40, 46), (650, 492, 44, 44)], 'p13-5': [(348, 236, 40, 56), (691, 312, 34, 46), (945, 432, 36, 48)],
 'p14-1': [(312, 262, 34, 46), (557, 225, 50, 62), (777, 258, 34, 46), (902, 325, 24, 32)], 'p14-2': [(660, 215, 54, 70)], 'p14-3': [(737, 440, 175, 300)], 'p14-4': [(480, 475, 24, 32), (785, 475, 24, 32)], 'p14-5': [(577, 352, 34, 48), (695, 498, 28, 36), (443, 352, 32, 44), (672, 348, 32, 44)],
 'p15-1': [(500, 340, 48, 68), (222, 580, 42, 52)], 'p15-2': [(760, 588, 20, 26)], 'p15-3': [(580, 245, 50, 62)], 'p15-4': [(577, 415, 34, 46)], 'p15-6': [(338, 385, 32, 42), (515, 385, 30, 40), (651, 445, 34, 46), (783, 432, 34, 44), (443, 472, 34, 34)]}


class Case:
    def __init__(s, k, b, x, y, w, h, miroir=False): s.k, s.b, s.x, s.y, s.w, s.h, s.miroir = k, b, x, y, w, h, miroir
    def p(s, sx, sy):
        u = (sx - s.b[0]) / (s.b[2] - s.b[0]); u = 1 - u if s.miroir else u; return s.x + u * s.w, s.y + (sy - s.b[1]) / (s.b[3] - s.b[1]) * s.h
    @property
    def ech(s): return s.w / (s.b[2] - s.b[0])


def composer(texte, f, larg, forme=1.55):
    """Texte en ovale : choisit le nombre de lignes le plus harmonieux, sans mot isolé à la fin."""
    inter = int(f.size * 1.16); mieux = None
    if '|' in texte: L = [bd.typo(x.strip()) for x in texte.split('|')]; return L, max(f.getlength(x) for x in L), inter * len(L), inter      # lignes choisies à la main
    M = bd.typo(texte).split(' ')
    for n in range(1, 10):
        prof = [math.sqrt(max(0.0, 1 - ((2 * k + 1 - n) / (n + .9)) ** 2)) if n > 2 else 1.0 for k in range(n)]; lo, hi = 40, larg
        if bd._remplir(M, f, [hi * p for p in prof]) is None: continue
        while hi - lo > 6:
            mi = (lo + hi) / 2
            if bd._remplir(M, f, [mi * p for p in prof]) is None: lo = mi
            else: hi = mi
        for ex in (0, .06, .12, .2):       # un peu plus large : parfois les lignes tombent mieux
            L = bd._remplir(M, f, [min(larg, hi * (1 + ex)) * p for p in prof])
            if not L or len(L) != n: continue
            W = [f.getlength(x) for x in L]; w, h = max(W), inter * n; c = abs(math.log((w / h) / forme)) + ex * .5
            if n > 3: c += 1.1 * max(0, .42 - min(W[1:-1]) / w)      # pas de ligne presque vide au milieu
            if n > 1: c += .55 * max(0, .50 - W[-1] / w) + 1.6 * max(0, .36 - W[-1] / w) + .30 * max(0, .45 - W[0] / w) + (.25 if len(L[-1]) <= 3 else 0) + (.12 if len(L[0]) <= 3 else 0)
            if mieux is None or c < mieux[0]: mieux = (c, L, w, h)
    if mieux is None: return composer(texte, f, larg * 1.06, forme)      # un mot trop long pour cet ovale : on élargit un peu
    return mieux[1], mieux[2], mieux[3], inter


def mots(t): return re.findall(r"[a-zà-ÿœ]+", t.lower().replace('’', "'").replace('oeu', 'œu'))


class Bande:
    def __init__(s, num, titre, ref):
        s.num, s.titre, s.ref = num, titre, ref; s.im = Image.new('RGB', (1000, 24000), CLAIR); s.im.paste(bd.titre_chapitre(num, titre, ref), (0, 0)); s.y = 326; s.sombre = False; s.journal, s.cases, s.formes, s.queues, s.alertes = [], [], [], [], []; s.blocs = []

    # ---------- fonds ----------
    def nuit(s, h=120): s.im.paste(bd.degrade(h, CLAIR, SOMBRE), (0, s.y)); s.y += h; s.im.paste(Image.new('RGB', (1000, s.im.height - s.y), SOMBRE), (0, s.y)); s.sombre = True
    def jour(s, h=120): s.im.paste(bd.degrade(h, SOMBRE, CLAIR), (0, s.y)); s.y += h; s.im.paste(Image.new('RGB', (1000, s.im.height - s.y), CLAIR), (0, s.y)); s.sombre = False

    # ---------- cases ----------
    def _cadre(s, c):
        d = ImageDraw.Draw(s.im)
        if c.x <= 0 and c.x + c.w >= 1000: d.line([(0, c.y), (1000, c.y)], fill=bd.ENCRE, width=4); d.line([(0, c.y + c.h), (1000, c.y + c.h)], fill=bd.ENCRE, width=4)
        else: d.rectangle([c.x - 3, c.y - 3, c.x + c.w + 2, c.y + c.h + 2], outline=bd.ENCRE if not s.sombre else (96, 78, 54), width=4)
    def case(s, k, boite=None, x=0, w=1000, avant=0, apres=34, avance=True, miroir=False):
        b = boite or CADRES[k]; s.y += avant; im = morceau(k, b, w, None, miroir); s.im.paste(im, (x, s.y)); c = Case(k, b, x, s.y, im.width, im.height, miroir); s._cadre(c); s.cases.append(c)
        if avance: s.y += c.h + apres
        return c
    def rang(s, L, marge=0, ecart=16, avant=0, apres=34):
        s.y += avant; A = [(b[2] - b[0]) / (b[3] - b[1]) for k, b, *_ in L]; W = 1000 - 2 * marge - ecart * (len(L) - 1); H = int(round(W / sum(A))); x = marge; R = []
        for i, (k, b, *m) in enumerate(L):
            w = int(round(A[i] * H)) if i < len(L) - 1 else 1000 - marge - x; im = morceau(k, b, w, H, bool(m and m[0])); s.im.paste(im, (x, s.y)); c = Case(k, b, x, s.y, w, H, bool(m and m[0])); s._cadre(c); s.cases.append(c); R.append(c); x += w + ecart
        s.y += H + apres; return R
    def duo(s, g, d, H, coupe=(555, 455), avant=0, apres=34, e=9):
        """Deux gros plans séparés par une coupe en biais. g, d = (dessin, boîte, largeur, décalage vertical[, miroir])."""
        s.y += avant; R = []; a, b = coupe
        for i, q in enumerate((g, d)):
            k, bo, w, dy = q[:4]; mi = bool(len(q) > 4 and q[4]); im = morceau(k, bo, w, None, mi); x = 0 if i == 0 else 1000 - w; F = Image.new('RGB', (1000, H), bd.ENCRE); F.paste(im, (x, dy)); m = Image.new('L', (3000, H * 3), 0)
            if dy > 0 or dy + im.height < H: s.alertes.append('duo %s : image trop courte (%d à %d pour %d)' % (k, dy, dy + im.height, H))
            ImageDraw.Draw(m).polygon([(0, 0), ((a - e) * 3, 0), ((b - e) * 3, H * 3), (0, H * 3)] if i == 0 else [((a + e) * 3, 0), (3000, 0), (3000, H * 3), ((b + e) * 3, H * 3)], fill=255); s.im.paste(F, (0, s.y), m.resize((1000, H), Image.LANCZOS)); c = Case(k, bo, x, s.y + dy, w, im.height, mi); s.cases.append(c); R.append(c)
        t = ImageDraw.Draw(s.im)
        for v in (-e, e): t.line([(a + v, s.y), (b + v, s.y + H)], fill=bd.ENCRE, width=4)
        t.line([(0, s.y), (1000, s.y)], fill=bd.ENCRE, width=4); t.line([(0, s.y + H), (1000, s.y + H)], fill=bd.ENCRE, width=4); s.y += H + apres; return R

    # ---------- textes ----------
    def _boite(s, t, larg, corps, sombre, mini):
        f = bd.police(bd.F_RECIT, corps * S, 560); M = bd.typo(t).split(' ')
        def ranger(W):
            L, l = [], ''
            for m in M:
                e = (l + ' ' + m).strip()
                if f.getlength(e) <= W or not l: l = e
                else: L.append(l); l = m
            return L + [l]
        W = (larg - 44) * S; L = ranger(W); n = len(L); lo, hi = W * .45, W
        while hi - lo > 6:      # lignes équilibrées : la largeur la plus petite qui garde le même nombre de lignes
            mi = (lo + hi) / 2
            if len(ranger(mi)) <= n and max(f.getlength(x) for x in ranger(mi)) <= mi: hi = mi
            else: lo = mi
        L = ranger(hi); inter = int(corps * S * 1.34); w = int(max(f.getlength(x) for x in L)) + 44 * S; h = inter * len(L) + 30 * S; w0, h0 = w, h
        if mini: w, h = (max(w, mini[0] * S) if w < (mini[0] - 0) * S else w), max(h, mini[1] * S)
        fond, encre = ((24, 20, 18), (244, 232, 204)) if sombre else (bd.PARCH, bd.BRUN); pad = 14 * S; c = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); o = Image.new('L', c.size, 0); ImageDraw.Draw(o).rectangle([pad + 5 * S, pad + 6 * S, pad + w + 5 * S, pad + h + 6 * S], fill=120)
        c.paste(Image.new('RGBA', c.size, (0, 0, 0, 255)), (0, 0), o.filter(ImageFilter.GaussianBlur(4 * S))); d = ImageDraw.Draw(c); d.rectangle([pad, pad, pad + w, pad + h], fill=fond + (255,), outline=(encre if not sombre else (150, 120, 80)) + (255,), width=3 * S); y = pad + 15 * S - int(corps * S * .08) + (h - h0) // 2
        for x in L: d.text((pad + (22 * S if w == w0 else (w - f.getlength(x)) / 2), y), x, font=f, fill=encre + (255,)); y += inter
        return c.resize((c.width // S, c.height // S), Image.LANCZOS), w // S, h // S, pad // S
    def _pose(s, t, x, y, ancre, larg, corps, sombre, mini, bords=False):
        im, w, h, pad = s._boite(t, larg, corps, sombre, mini)
        if ancre[1] == 'd': x -= w
        elif ancre[1] == 'c': x -= w // 2
        if ancre[0] == 'b': y -= h
        elif ancre[0] == 'c': y -= h // 2
        x, y = int(x), int(y); s.im.paste(im, (x - pad, y - pad), im); s.formes.append(('rect', x, y, x + w, y + h, len(s.formes), t)); s.journal.append(t); s.blocs.append((x, y, x + w, y + h, t)); return (x, y, x + w, y + h)
    def recit(s, t, c, ancre='hg', larg=440, dx=0, dy=0, corps=29, sombre=False, mini=None):
        """Récitatif calé dans un coin (ou au milieu d'un bord) de la case c."""
        x = {'g': c.x, 'd': c.x + c.w, 'c': c.x + c.w / 2}[ancre[1]] + dx; y = {'h': c.y, 'b': c.y + c.h, 'c': c.y + c.h / 2}[ancre[0]] + dy; return s._pose(t, x, y, ancre, larg, corps, sombre, mini)
    def texte(s, t, avant=0, apres=28, larg=760, x=500, corps=29, ancre='hc'):
        """Récitatif posé entre deux cases."""
        s.y += avant; b = s._pose(t, x, s.y, ancre, larg, corps, s.sombre, None); s.y = b[3] + apres; return b

    STYLES = {'': (bd.ENCRE, bd.ENCRE, (255, 255, 255), None), 'ange': ((92, 58, 6), (168, 122, 24), (255, 250, 228), (255, 214, 96)), 'priere': (bd.ENCRE, bd.ENCRE, (255, 255, 255), (255, 210, 96)), 'cri': (bd.ENCRE, bd.ENCRE, (255, 255, 255), None)}
    def dit(s, c, lobes, vers=None, style='', corps=32, base=30, retrait=6, trait=5, de=-1):
        """Bulle(s) soudée(s) : lobes = [(texte, (x dans la bande, y depuis le haut de la case), largeur)].
        vers : point du dessin d'origine près de la bouche, ou ('px', x, y depuis le haut de la case)."""
        encre, bord, fond, lueur = s.STYLES[style]; cri = style == 'cri'; f = bd.police(bd.F_BULLE, corps * S); F = []; y0_ = c.y if c is not None else 0
        for t, (cx, cy), larg, *fo in lobes:
            li, w, h, inter = composer(t.upper(), f, larg * S, forme=fo[0] if fo else 1.55); ry = h / 2 + corps * S * (1.15 if cri else .72)
            rx = w / 2 + corps * S * (1.45 if cri else 1.05)
            while any((f.getlength(l) / 2 / rx) ** 2.35 + (max(abs(-h / 2 + inter * (i + .14)), abs(-h / 2 + inter * (i + .86))) / ry) ** 2.35 > (.80 if not cri else .74) for i, l in enumerate(li)): rx *= 1.015; ry *= 1.008      # aucune ligne ne frôle le bord
            yc = (y0_ + cy) * S if cy is not None else F[-1][1] + F[-1][3] + ry - 15 * S      # None : soudée sous la précédente
            F.append((cx * S, yc, rx, ry, li, inter, h)); s.journal.append(t)
        v = None if vers is None else ((vers[1], y0_ + vers[2]) if vers[0] == 'px' else c.p(*vers)); g_ = 1.22 if cri else 1.0
        X = [a - r * g_ for a, _, r, *_ in F] + [a + r * g_ for a, _, r, *_ in F] + ([v[0] * S] if v else []); Y = [b - r * g_ for _, b, _, r, *_ in F] + [b + r * g_ for _, b, _, r, *_ in F] + ([v[1] * S] if v else []); pad = 44 * S
        ox, oy = int((min(X) - pad) // S) * S, int((min(Y) - pad) // S) * S; W, H = int((max(X) + pad - ox) // S + 1) * S, int((max(Y) + pad - oy) // S + 1) * S; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
        for a, b, rx, ry, *_ in F: d.polygon(bd._eclats(a - ox, b - oy, rx, ry) if cri else bd._superellipse(a - ox, b - oy, rx, ry), fill=255)
        if v:
            a, b, rx, ry = F[de][:4]; q = bd._queue(a - ox, b - oy, rx * (.86 if cri else 1), ry * (.86 if cri else 1), v[0] * S - ox, v[1] * S - oy, base=base * S, retrait=retrait * S); d.polygon(q, fill=255); s.queues.append(([((x + ox) / S, (y + oy) / S) for x, y in q], lobes[de][0]))
        e = trait * S; mt = m.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.MaxFilter(2 * ((e - 10) // 2) + 1)); k = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if lueur: ha = mt.resize((W // S, H // S), Image.BILINEAR).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(11)).resize((W, H), Image.BILINEAR); k.paste(Image.new('RGBA', (W, H), lueur + (255,)), (0, 0), ha.point(lambda x: int(x * .85)))
        k.paste(Image.new('RGBA', (W, H), bord + (255,)), (0, 0), mt); k.paste(Image.new('RGBA', (W, H), fond + (255,)), (0, 0), m); d = ImageDraw.Draw(k); n = len(s.formes)
        for (a, b, rx, ry, li, inter, h), (t, *_) in zip(F, lobes):
            y = b - oy - h / 2 - inter * .06; wt = max(f.getlength(l) for l in li); s.blocs.append(((a - wt / 2) / S, (b - h / 2) / S, (a + wt / 2) / S, (b + h / 2) / S, t))
            for l in li: d.text((a - ox - f.getlength(l) / 2, y), l, font=f, fill=encre + (255,)); y += inter
            s.formes.append(('ovale', (a - rx * g_) / S, (b - ry * g_) / S, (a + rx * g_) / S, (b + ry * g_) / S, n, t))
        p = k.resize((W // S, H // S), Image.LANCZOS); s.im.paste(p, (ox // S, oy // S), p); return s.formes[-len(F):]
    def bruit(s, t, c, x, dy, corps=130, angle=-6, fond=(255, 206, 48)): bd.bruit(s.im, t, (x, c.y + dy), corps=corps, angle=angle, fond=fond)
    def fin(s, avant=16):
        s.y += avant; d = ImageDraw.Draw(s.im); f = bd.police(bd.F_TITRE, 22, 450); d.line([(360, s.y), (640, s.y)], fill=(120, 96, 64) if s.sombre else (190, 150, 90), width=2); d.text((500, s.y + 30), '%s · La Bible, version Louis Segond 1910' % s.ref, font=f, anchor='mm', fill=(178, 160, 132) if s.sombre else (120, 96, 64)); s.y += 64

    # ---------- contrôles ----------
    def controle(s, reference, sauts):
        """reference : liste de « ch:v » ; sauts : [(« ch:v », morceau non écrit)]. Compare mot à mot le texte écrit et la Bible."""
        A = list(s.alertes); V = {r: JUGES[r] for r in reference}
        for r, t in sauts:
            t = t.replace("'", '’')
            if t not in V[r]: A.append('saut introuvable en %s : %s' % (r, t)); continue
            V[r] = V[r].replace(t, ' ', 1)
        e, b = mots(' '.join(s.journal)), mots(' '.join(V[r] for r in reference))
        if e != b:
            i = next((i for i, (x, y) in enumerate(zip(e, b)) if x != y), min(len(e), len(b))); A.append('TEXTE différent au mot %d : écrit « %s » / Bible « %s »' % (i, ' '.join(e[max(0, i - 5):i + 6]), ' '.join(b[max(0, i - 5):i + 6])))
        def dans(F, x, y):
            _, x0, y0, x1, y1, *_ = F
            if F[0] == 'rect': return x0 <= x <= x1 and y0 <= y <= y1
            return abs((2 * x - x0 - x1) / (x1 - x0)) ** 2.35 + abs((2 * y - y0 - y1) / (y1 - y0)) ** 2.35 <= 1
        for F in s.formes:
            if F[1] < 0 or F[3] > 1000: A.append('hors bande (%d à %d) : %s' % (F[1], F[3], F[6][:40]))
        for i, F in enumerate(s.formes):
            for G in s.formes[i + 1:]:
                if F[5] != G[5] and min(F[3], G[3]) - max(F[1], G[1]) > 3 and min(F[4], G[4]) - max(F[2], G[2]) > 3:
                    x0, x1, y0, y1 = max(F[1], G[1]), min(F[3], G[3]), max(F[2], G[2]), min(F[4], G[4]); n = sum(dans(F, x, y) and dans(G, x, y) for x in np.linspace(x0, x1, 12) for y in np.linspace(y0, y1, 12))
                    if n > 2: A.append('textes qui se touchent : « %s » / « %s »' % (F[6][:30], G[6][:30]))
        for i, F in enumerate(s.blocs):
            for G in s.blocs[i + 1:]:
                if min(F[2], G[2]) - max(F[0], G[0]) > 0 and min(F[3], G[3]) - max(F[1], G[1]) > -4: A.append('lignes superposées : « %s » / « %s »' % (F[4][:30], G[4][:30]))
        for c in s.cases:
            for j, (cx, cy, rx, ry) in enumerate(VISAGES.get(c.k, [])):
                if not (c.b[0] < cx < c.b[2] and c.b[1] < cy < c.b[3]): continue
                P = [c.p(cx + rx * u * math.cos(t), cy + ry * u * math.sin(t)) for u in (.35, .7, .97) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
                for F in s.formes:
                    n = sum(dans(F, *q) for q in P) / len(P)
                    if n > .04: A.append('visage %d de %s couvert à %d %% par « %s »' % (j + 1, c.k, n * 100, F[6][:36]))
                for Q, t in s.queues:
                    n = sum(any(math.hypot(q[0] - x, q[1] - y) < 9 for x, y in Q) for q in P[:32]) / 32
                    if n > .12: A.append('pointe sur le visage %d de %s : « %s »' % (j + 1, c.k, t[:36]))
        return A
    def sauver(s, nom=None):
        nom = nom or 'samson-%02d' % s.num; im = s.im.crop((0, 0, 1000, s.y)); im.save(ICI + 'out/%s.jpg' % nom, quality=93, subsampling=0); n = 3 if s.y < 9300 else 4; h = math.ceil(s.y / n) + 40; v = Image.new('RGB', (n * 520 - 20, h // 2 + 1), (255, 0, 255))
        for i in range(n): z = im.crop((0, max(0, i * (h - 40) - 0), 1000, min(s.y, i * (h - 40) + h))); v.paste(z.resize((500, z.height // 2), Image.LANCZOS), (i * 520, 0))
        json.dump([[*map(float, b[:4]), b[4]] for b in s.blocs], open(ICI + 'vues/blocs-%02d.json' % s.num, 'w'), ensure_ascii=False); v.save(ICI + 'vues/n%02d.jpg' % s.num, quality=90); return im.size
