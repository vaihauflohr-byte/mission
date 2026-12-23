# -*- coding: utf-8 -*-
"""Chapitre 4 remonté avec les cinq dessins d'origine (aucune image nouvelle), texte de Juges 14:1-6 mot pour mot."""
import sys, os, hashlib, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '/root/bd'); import bd
from agrandir import agrandir
CLAIR, SOMBRE = (247, 242, 232), (22, 18, 16)
JOURNAL = []; _recit = bd.recit
def _note(im, t, *a, **k): JOURNAL.append(t); return _recit(im, t, *a, **k)
bd.recit = _note
SRC = {n: cv2.imread('src/p04-%d.png' % n)[..., ::-1].copy() for n in range(1, 6)}
DANS = {1: (14, 15, 1362, 753), 2: (25, 28, 1129, 905), 3: (22, 22, 1130, 909), 4: (22, 21, 1132, 904), 5: (36, 30, 1117, 893)}


def boucher(a, x0, y0, x1, y1, poutre=66):
    """Efface la case de texte vide du dessin 3 : la poutre et le mur se prolongent derrière."""
    a = a.astype(np.float32); H, W = y1 - y0, x1 - x0; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dr = cv2.GaussianBlur(a[y0:y1, x1 + 2:x1 + 14].mean(1, keepdims=True), (1, 31), 0); ba = cv2.GaussianBlur(a[y1 + 2:y1 + 7, x0:x1].mean(0, keepdims=True), (61, 1), 0); ba[:, :110 - x0 + 10] = ba[:, 110 - x0 + 10:110 - x0 + 60].mean(1, keepdims=True)
    wd = 1 / (x1 - xx + 4) ** 1.2; wb = 1 / (y1 - yy + 4) ** 1.2; m = (dr * wd[..., None] + ba * wb[..., None]) / (wd + wb)[..., None]
    g = a[180:330, 330:470]; g = g - cv2.GaussianBlur(g, (0, 0), 6); g = np.clip(g, -7, 7); g = np.tile(np.concatenate([np.concatenate([g, g[:, ::-1]], 1), np.concatenate([g[::-1], g[::-1, ::-1]], 1)], 0), (3, 3, 1))[:H, :W]; m = m + g
    n = 840 - x1; p = a[y0:poutre + 14, x1:x1 + n]; p = np.concatenate([p[:, ::-1], p], 1); p = np.concatenate([p, p], 1)[:, -W - 0:] if W <= n else np.concatenate([p, p], 1)[:, 2 * n - W + n * 0:2 * n]
    p = a[y0:poutre + 14, x1:x1 + n][:, ::-1]; p = np.concatenate([a[y0:poutre + 14, x1:x1 + n], p], 1)[:, -W:]
    lim = np.interp(np.arange(W), [0, W], [poutre - 8, poutre - 12]); ha = np.clip((lim[None] + 6 - yy[:p.shape[0]]) / 6, 0, 1)[..., None]; m[:p.shape[0]] = m[:p.shape[0]] * (1 - ha) + p * ha
    a[y0:y1, x0:x1] = m; return np.clip(a, 0, 255).astype(np.uint8)


SRC[3] = boucher(SRC[3], 19, 20, 470, 176)


def morceau(n, boite, L):
    """Une partie du dessin n (coordonnées du dessin d'origine) à la largeur L, agrandie au trait net s'il le faut."""
    x0, y0, x1, y1 = boite; a = SRC[n][y0:y1, x0:x1]; H = int(round((y1 - y0) * L / (x1 - x0))); k = L / (x1 - x0)
    if k <= 1.02: return Image.fromarray(a).resize((L, H), Image.LANCZOS)
    os.makedirs('cache', exist_ok=True); f = 'cache/%s.png' % hashlib.md5(a.tobytes()).hexdigest()[:12]
    if os.path.exists(f): g = cv2.imread(f)[..., ::-1]
    else: g = agrandir(np.ascontiguousarray(a)); cv2.imwrite(f, g[..., ::-1])
    c = cv2.resize(a, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32); g = g.astype(np.float32); g = g + cv2.GaussianBlur(c, (0, 0), 24) - cv2.GaussianBlur(g, (0, 0), 24); g = np.clip(g, c - 70, c + 22); m = np.clip(g * .72 + c * .28, 0, 255).astype(np.uint8)      # couleurs et grain du dessin d'origine
    return Image.fromarray(cv2.resize(m, (L, H), interpolation=cv2.INTER_AREA))


def bulles(img, lobes, vers, corps=33, base=30, retrait=6, trait=5):
    """Bulles soudées posées chacune à sa place : lobes = [(texte, (cx, cy), largeur)]. La pointe part du dernier lobe."""
    S = bd.S; f = bd.police(bd.F_BULLE, corps * S); F = []; JOURNAL.extend(t for t, *_ in lobes)
    for t, (cx, cy), larg in lobes:
        li, w, h, inter = bd.composer(t.upper(), f, larg * S); F.append((cx * S, cy * S, w / 2 + corps * S * 1.05, h / 2 + corps * S * .72, li, inter, h))
    x0 = min([a - r for a, _, r, *_ in F] + [vers[0] * S]) - 40 * S; x1 = max([a + r for a, _, r, *_ in F] + [vers[0] * S]) + 40 * S; y0 = min([b - r for _, b, _, r, *_ in F] + [vers[1] * S]) - 40 * S; y1 = max([b + r for _, b, _, r, *_ in F] + [vers[1] * S]) + 40 * S
    ox, oy = int(x0 // S) * S, int(y0 // S) * S; W, H = int((x1 - ox) // S + 1) * S, int((y1 - oy) // S + 1) * S; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for a, b, rx, ry, *_ in F: d.polygon(bd._superellipse(a - ox, b - oy, rx, ry), fill=255)
    a, b, rx, ry = F[-1][:4]; d.polygon(bd._queue(a - ox, b - oy, rx, ry, vers[0] * S - ox, vers[1] * S - oy, base=base * S, retrait=retrait * S), fill=255)
    e = trait * S; mt = m.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.MaxFilter(2 * ((e - 10) // 2) + 1)); c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); c.paste(Image.new('RGBA', (W, H), bd.ENCRE + (255,)), (0, 0), mt); c.paste(Image.new('RGBA', (W, H), (255, 255, 255, 255)), (0, 0), m); d = ImageDraw.Draw(c)
    for a, b, rx, ry, li, inter, h in F:
        y = b - oy - h / 2 - inter * .06
        for t in li: d.text((a - ox - f.getlength(t) / 2, y), t, font=f, fill=bd.ENCRE + (255,)); y += inter
    p = c.resize((W // S, H // S), Image.LANCZOS); img.paste(p, (ox // S, oy // S), p); return [(int((a - rx) / S), int((b - ry) / S), int((a + rx) / S), int((b + ry) / S)) for a, b, rx, ry, *_ in F]


class Bande:
    def __init__(s): s.im = Image.new('RGB', (1000, 16000), CLAIR); s.y = 0; s.fond = CLAIR; s.cases = []
    def place(s, im, marge=0, apres=44, cadre=True, avant=0):
        s.y += avant; s.im.paste(im, (marge, s.y)); r = (marge, s.y, im.width, im.height)
        if cadre:
            d = ImageDraw.Draw(s.im)
            if marge: d.rectangle([r[0] - 3, r[1] - 3, r[0] + r[2] + 2, r[1] + r[3] + 2], outline=bd.ENCRE, width=4)
            else: d.line([(0, r[1]), (1000, r[1])], fill=bd.ENCRE, width=4); d.line([(0, r[1] + r[3]), (1000, r[1] + r[3])], fill=bd.ENCRE, width=4)
        s.y += im.height + apres; s.cases.append(r); return r
    def texte(s, t, avant=0, apres=40, larg=760, sombre=False, x=500, ancre='hc'):
        s.y += avant; b = bd.recit(s.im, t, (x, s.y), larg=larg, ancre=ancre, sombre=sombre, corps=29); s.y = b[3] + apres; return b
    def nuit(s, h): s.im.paste(bd.degrade(h, CLAIR, SOMBRE), (0, s.y)); s.y += h; s.im.paste(Image.new('RGB', (1000, s.im.height - s.y), SOMBRE), (0, s.y))


def deux_visages(L=1000, H=570):
    """Champ et contrechamp : il la voit. Séparation en biais."""
    g = morceau(1, (438, 138, 644, 382), 540); d = morceau(1, (772, 196, 996, 446), 560); out = Image.new('RGB', (L, H), CLAIR); m = Image.new('L', (L * 3, H * 3), 0); md = m.copy(); a, b, e = 555, 455, 9
    ImageDraw.Draw(m).polygon([(0, 0), ((a - e) * 3, 0), ((b - e) * 3, H * 3), (0, H * 3)], fill=255); ImageDraw.Draw(md).polygon([((a + e) * 3, 0), (L * 3, 0), (L * 3, H * 3), ((b + e) * 3, H * 3)], fill=255); m = m.resize((L, H), Image.LANCZOS); md = md.resize((L, H), Image.LANCZOS)
    G = Image.new('RGB', (L, H)); G.paste(g, (0, -16)); D = Image.new('RGB', (L, H)); D.paste(d, (L - d.width, -20)); out.paste(G, (0, 0), m); out.paste(D, (0, 0), md); t = ImageDraw.Draw(out); t.line([(a - e, 0), (b - e, H)], fill=bd.ENCRE, width=4); t.line([(a + e, 0), (b + e, H)], fill=bd.ENCRE, width=4); return out


def monter():
    B = Bande(); t = bd.titre_chapitre(4, 'Le lion de Thimna', 'Juges 14:1-6'); B.im.paste(t, (0, 0)); B.y = 300 + 26
    r = B.place(morceau(1, DANS[1], 1000), apres=28); bd.recit(B.im, 'Samson descendit à Thimna…', (0, r[1]), larg=470, ancre='hg', corps=29)
    r = B.place(deux_visages(), apres=26); bd.recit(B.im, '…et il y vit une femme parmi les filles des Philistins.', (500, r[1] + r[3] - 74), larg=900, ancre='hc', corps=29)
    B.texte('Lorsqu’il fut remonté, il le déclara à son père et à sa mère, et dit :', avant=8, apres=26, larg=620)
    r = B.place(morceau(2, DANS[2], 1000), apres=34); y = r[1]
    bulles(B.im, [('J’ai vu à Thimna une femme parmi les filles des Philistins.', (770, y + 142), 400), ('Prenez-la maintenant pour ma femme.', (535, y + 282), 330)], (678, y + 392))
    r = B.place(morceau(2, (118, 316, 572, 806), 880), marge=60, apres=58); x, y = r[0], r[1]
    bulles(B.im, [('N’y a-t-il point de femme parmi les filles de tes frères et dans tout notre peuple…', (x + 222, y + 150), 380)], (x + 330, y + 330), corps=30); bulles(B.im, [('…que tu ailles prendre une femme chez les Philistins ?', (x + 652, y + 158), 340)], (x + 616, y + 364), corps=30)
    r = B.place(morceau(3, DANS[3], 1000), apres=0); y = r[1]
    bulles(B.im, [('Prends-la pour moi, car elle me plaît.', (214, y + 62), 460)], (476, y + 190))
    B.texte('Son père et sa mère ne savaient pas que cela venait de l’Éternel : car Samson cherchait une occasion de dispute de la part des Philistins.', avant=34, apres=24)
    B.texte('En ce temps-là, les Philistins dominaient sur Israël.', apres=16)
    B.nuit(128); B.texte('Samson descendit avec son père et sa mère à Thimna.', avant=0, apres=28, sombre=True)
    r = B.place(morceau(4, DANS[4], 1000), apres=30); bd.recit(B.im, 'Lorsqu’ils arrivèrent aux vignes de Thimna, voici, un jeune lion rugissant vint à sa rencontre.', (0, r[1]), larg=486, ancre='hg', corps=29)
    r = B.place(morceau(4, (538, 70, 878, 340), 1000), apres=30, avant=0); bd.bruit(B.im, 'GRRRAAOUH !', (500, r[1] + 92), corps=150, angle=-5)
    r = B.place(morceau(5, (430, 33, 972, 322), 1000), apres=30); bd.recit(B.im, 'L’esprit de l’Éternel saisit Samson ;', (18, r[1] + r[3] - 18), larg=340, ancre='bg', corps=29)
    r = B.place(morceau(5, DANS[5], 1000), apres=0); bd.recit(B.im, 'et, sans avoir rien à la main, Samson déchira le lion comme on déchire un chevreau.', (0, r[1]), larg=478, ancre='hg', corps=29)
    B.texte('Il ne dit point à son père et à sa mère ce qu’il avait fait.', avant=40, apres=30, sombre=True)
    d = ImageDraw.Draw(B.im); f = bd.police(bd.F_TITRE, 22, 450); d.line([(360, B.y), (640, B.y)], fill=(120, 96, 64), width=2); d.text((500, B.y + 30), 'Juges 14:1-6 · La Bible, version Louis Segond 1910', font=f, anchor='mm', fill=(178, 160, 132)); B.y += 64
    return B


if __name__ == '__main__':
    B = monter(); im = B.im.crop((0, 0, 1000, B.y)); os.makedirs('out', exist_ok=True); im.save('out/bande.jpg', quality=92); print(im.size)
    import re
    ref = """Samson descendit à Thimna, et il y vit une femme parmi les filles des Philistins. Lorsqu'il fut remonté, il le déclara à son père et à sa mère, et dit: J'ai vu à Thimna une femme parmi les filles des Philistins; prenez-la maintenant pour ma femme. N'y a-t-il point de femme parmi les filles de tes frères et dans tout notre peuple, que tu ailles prendre une femme chez les Philistins? Prends-la pour moi, car elle me plaît. Son père et sa mère ne savaient pas que cela venait de l'Éternel: car Samson cherchait une occasion de dispute de la part des Philistins. En ce temps-là, les Philistins dominaient sur Israël. Samson descendit avec son père et sa mère à Thimna. Lorsqu'ils arrivèrent aux vignes de Thimna, voici, un jeune lion rugissant vint à sa rencontre. L'esprit de l'Éternel saisit Samson; et, sans avoir rien à la main, Samson déchira le lion comme on déchire un chevreau. Il ne dit point à son père et à sa mère ce qu'il avait fait."""
    mots = lambda t: re.findall(r"[a-zà-ÿœ]+", t.lower().replace('’', "'")); print('texte écrit = Juges 14:1-6 :', mots(' '.join(JOURNAL)) == mots(ref), len(JOURNAL), 'textes')
    for k, y in enumerate(range(0, B.y, 1500)): im.crop((0, y, 1000, min(B.y, y + 1560))).save('out/vue-%d.jpg' % (k + 1), quality=88)
