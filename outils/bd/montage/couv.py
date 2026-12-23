# -*- coding: utf-8 -*-
"""Couverture et page de fin."""
from bande import *


def ecrire(im, texte, centre, police_, taille, graisse, fond, bord, ep, inter=0, ss=3, ombre=0):
    f = bd.police(police_, taille * ss, graisse); W, H = im.size; c = Image.new('RGBA', (W * ss, int(taille * 2.2 * ss)), (0, 0, 0, 0)); d = ImageDraw.Draw(c); L = sum(f.getlength(x) + inter * ss for x in texte) - inter * ss if inter else f.getlength(texte); x, y = (W * ss - L) / 2, c.height / 2
    x += (centre[0] - W / 2) * ss
    if inter:
        for passe in (0, 1):
            q = x
            for l in texte: d.text((q, y), l, font=f, anchor='lm', fill=fond if passe else bord, stroke_width=0 if passe else ep * ss, stroke_fill=bord); q += f.getlength(l) + inter * ss
    else: d.text((x, y), texte, font=f, anchor='lm', fill=fond, stroke_width=ep * ss, stroke_fill=bord)
    c = c.resize((W, c.height // ss), Image.LANCZOS); y0 = int(centre[1] - c.height / 2)
    if ombre: a = c.split()[3].filter(ImageFilter.GaussianBlur(ombre)).point(lambda v: int(v * .55)); im.paste(Image.new('RGB', c.size, (40, 24, 10)), (0, y0 + ombre // 2), a)
    im.paste(c, (0, y0), c); return L / ss


def couverture():
    im = morceau('p00-1', (0, 0, 1792, 2400), 1000); B = (58, 30, 12)
    ecrire(im, 'SAMSON', (500, 122), bd.F_TITRE, 178, 900, (255, 232, 170), B, 7, inter=5, ombre=8)
    ecrire(im, 'consacré à Dieu', (500, 242), bd.F_TITRE, 56, 700, (255, 250, 236), B, 4, ombre=5)
    l = ecrire(im, 'L’histoire de Samson d’après Juges 13 à 16 — Bible Louis Segond 1910', (500, 306), bd.F_TITRE, 24, 650, B, (255, 246, 224), 2)
    ecrire(im, 'Olivier FLOHR', (500, 1290), bd.F_TITRE, 46, 750, (255, 250, 236), B, 4, ombre=5); im.save(ICI + 'out/samson-00.jpg', quality=93, subsampling=0); print('couverture', im.size, 'ligne', round(l))


def fin():
    T = 'Et que dirai-je encore ? Car le temps me manquerait pour parler de Gédéon, de Barak, de Samson, de Jephthé, de David, de Samuel, et des prophètes, qui, par la foi, vainquirent des royaumes, exercèrent la justice, obtinrent des promesses, fermèrent la gueule des lions…'
    e, b = mots(T), mots(JUGES['H11:32'] + ' ' + JUGES['H11:33']); assert e == b, [x for x in zip(e, b) if x[0] != x[1]][:3]
    p = morceau('p16-1', (0, 0, 1792, 2400), 1000); f = bd.police(bd.F_RECIT, 38 * S, 560); M = bd.typo(T).split(' '); L, l = [], ''
    for m in M:
        if l and f.getlength(l + ' ' + m) > 800 * S: L.append(l); l = m
        else: l = (l + ' ' + m).strip()
    L.append(l); inter = 56; h = 70 + inter * len(L) + 190; im = Image.new('RGB', (1000, p.height + h), CLAIR); im.paste(p, (0, 0)); z = Image.new('RGB', (1000 * S, h * S), bd.PARCH); d = ImageDraw.Draw(z); y = 62 * S
    d.line([(0, 0), (1000 * S, 0)], fill=bd.ENCRE, width=8 * S)
    for x in L: d.text((500 * S, y + inter * S / 2), x, font=f, anchor='mm', fill=bd.BRUN); y += inter * S
    d.text((500 * S, y + 44 * S), 'Hébreux 11:32-33', font=bd.police(bd.F_TITRE, 32 * S, 750), anchor='mm', fill=(122, 58, 18)); d.line([(360 * S, y + 86 * S), (640 * S, y + 86 * S)], fill=(190, 150, 90), width=2 * S)
    d.text((500 * S, y + 122 * S), 'Textes bibliques : Louis Segond 1910. Illustrations créées par IA.', font=bd.police(bd.F_TITRE, 22 * S, 450), anchor='mm', fill=(110, 80, 50)); im.paste(z.resize((1000, h), Image.LANCZOS), (0, p.height)); im.save(ICI + 'out/samson-16.jpg', quality=93, subsampling=0); print('fin', im.size, len(L), 'lignes')


if __name__ == '__main__': couverture(); fin()
