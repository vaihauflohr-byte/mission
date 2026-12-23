# -*- coding: utf-8 -*-
"""Les dessins d'origine : cadres, petites retouches de cohérence, recadrages agrandis au trait net."""
import sys, os, json, hashlib, numpy as np, cv2, scipy.sparse as sp, scipy.sparse.linalg as spl
from PIL import Image
sys.path.insert(0, '/root/remonte')
ICI = '/root/samson/'; BROUILLON = os.environ.get('BROUILLON') == '1'
CADRES = {k: tuple(v) for k, v in json.load(open(ICI + 'cadres.json')).items()}
CADRES.update({'p01-4': (31, 26, 1122, 911), 'p05-4': (23, 22, 1130, 911), 'p02-1': (29, 27, 1346, 742), 'p03-1': (46, 48, 851, 1152), 'p04-3': (22, 22, 1130, 909), 'p06-1': (0, 0, 1376, 768),
    'p07-3': (6, 6, 1146, 926), 'p07-4': (13, 20, 1134, 899), 'p07-5': (26, 25, 1127, 902), 'p08-3': (56, 65, 841, 1137), 'p10-1': (16, 14, 1568, 658), 'p11-2': (27, 24, 1126, 898), 'p11-3': (0, 0, 1152, 928),
    'p11-4': (0, 0, 1152, 928), 'p12-2': (0, 0, 1152, 928), 'p12-3': (0, 0, 1152, 928), 'p13-1': (0, 0, 1376, 768), 'p13-2': (0, 0, 1152, 928), 'p13-3': (18, 19, 1133, 911), 'p13-4': (46, 45, 1107, 883), 'p13-5': (36, 30, 1116, 893),
    'p14-1': (0, 0, 1376, 768), 'p14-2': (46, 48, 1105, 877), 'p14-3': (65, 22, 1096, 896), 'p15-3': (43, 50, 1116, 902), 'p15-4': (23, 22, 1129, 901)})


def membrane(a, m):
    """Remplit le masque m par la surface la plus douce qui s'accroche à son bord."""
    H, W = m.shape; n = -np.ones((H, W), int); ys, xs = np.nonzero(m); n[ys, xs] = np.arange(len(ys)); N = len(ys); L, C, V = [], [], []; B = np.zeros((N, 3)); deg = np.zeros(N)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        y2, x2 = ys + dy, xs + dx; ok = (y2 >= 0) & (y2 < H) & (x2 >= 0) & (x2 < W); i = np.arange(N)[ok]; deg[i] += 1; j = n[y2[ok], x2[ok]]; d = j >= 0; L += [i[d]]; C += [j[d]]; V += [-np.ones(d.sum())]; np.add.at(B, i[~d], a[y2[ok][~d], x2[ok][~d]].astype(float))
    A = sp.csc_matrix((np.concatenate(V + [deg]), (np.concatenate(L + [np.arange(N)]), np.concatenate(C + [np.arange(N)]))), shape=(N, N)); s = spl.splu(A); r = a.astype(np.float32).copy(); r[ys, xs] = np.stack([s.solve(B[:, k]) for k in range(3)], 1); return r


def grain(a, boite, forme, graine=0):
    """Grain du papier prélevé dans une zone unie du même dessin."""
    x0, y0, x1, y1 = boite; g = a[y0:y1, x0:x1].astype(np.float32); g = np.clip(g - cv2.GaussianBlur(g, (0, 0), 5), -7, 7); g = np.concatenate([np.concatenate([g, g[:, ::-1]], 1), np.concatenate([g[::-1], g[::-1, ::-1]], 1)], 0); H, W = forme; return np.tile(g, (H // g.shape[0] + 1, W // g.shape[1] + 1, 1))[:H, :W]


def effacer(a, boite, zone_grain, flou=3.0, limites=None, pts=None, doux=1.0):
    """Efface une zone (rectangle, ou polygone pts) : remplissage doux accroché aux couleurs voisines, grain du papier.
    limites : intérieur du cadre ; au-delà, rien ne tire sur la couleur."""
    x0, y0, x1, y1 = boite; b = a.astype(np.float32); m = np.zeros(a.shape[:2], bool)
    if pts is not None: q = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(q, [np.round(np.asarray(pts, float)).astype(np.int32)], 255); m = q > 0
    else: m[y0:y1, x0:x1] = True
    k = 24; lx0, ly0, lx1, ly1 = limites or (0, 0, a.shape[1], a.shape[0]); Y0, Y1, X0, X1 = max(ly0, y0 - k), min(ly1, y1 + k), max(lx0, x0 - k), min(lx1, x1 + k)
    z = m[Y0:Y1, X0:X1]; c = b[Y0:Y1, X0:X1].copy(); p = (~z).astype(np.float32); s = cv2.GaussianBlur(c * p[..., None], (0, 0), flou) / np.maximum(cv2.GaussianBlur(p, (0, 0), flou), 1e-3)[..., None]
    r = membrane(s, z) + grain(a, zone_grain, z.shape); d = cv2.GaussianBlur(z.astype(np.float32), (0, 0), doux)[..., None]; d = np.where(z[..., None], np.maximum(d, .5) * 2 - 1, 0); d = np.clip(d * 1.6 + .4 * z[..., None], 0, 1); b[Y0:Y1, X0:X1] = c * (1 - d) + r * d; return np.clip(b, 0, 255).astype(np.uint8)


def trait(a, pts, ep, col=(28, 22, 20), ss=4):
    """Trait d'encre effilé le long de quelques points."""
    from scipy.interpolate import splprep, splev
    P = np.asarray(pts, float); t, _ = splprep(P.T, s=0, k=min(3, len(P) - 1)); u = np.linspace(0, 1, 80); X, Y = splev(u, t); x0, y0 = int(min(X) - 6), int(min(Y) - 6); w, h = int(max(X) - x0 + 8), int(max(Y) - y0 + 8); m = np.zeros((h * ss, w * ss), np.uint8)
    for x, y, v in zip(X, Y, u): cv2.circle(m, (int((x - x0) * ss * 16), int((y - y0) * ss * 16)), int(max(.35, ep * np.sin(np.pi * (v * .92 + .04)) ** .7) * ss * 16 / 2), 255, -1, cv2.LINE_AA, 4)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)[..., None] / 255.; z = a[y0:y0 + h, x0:x0 + w]; a[y0:y0 + h, x0:x0 + w] = (z * (1 - m) + np.array(col) * m).astype(np.uint8)


def poly(forme, pts, flou=.8, ss=4):
    m = np.zeros((forme[0] * 1, forme[1] * 1), np.uint8); P = np.round(np.asarray(pts, float) * 16).astype(np.int32); cv2.fillPoly(m, [P], 255, cv2.LINE_AA, 4); return cv2.GaussianBlur(m, (0, 0), flou).astype(np.float32) / 255


def r_p05_4(a):        # case de texte vide laissée par le dessin
    b = a.copy(); y, x = np.mgrid[24:141, 24:436].astype(np.float32); Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32); g = a.astype(np.float32).mean(2); g2 = cv2.GaussianBlur(np.abs(cv2.Laplacian(g, cv2.CV_32F)), (0, 0), 2)
    ciel = (g > 178) & (g2 < 7) & (((X > 446) & (X < 700) & (Y > 30) & (Y < 190)) | ((X > 140) & (X < 240) & (Y > 142) & (Y < 230)) | ((X > 330) & (X < 460) & (Y > 142) & (Y < 230))); F = lambda X, Y: np.stack([np.ones_like(X), X, Y, X * Y, Y * Y], -1); xs, ys = X[ciel] / 500, Y[ciel] / 200
    c = np.stack([np.linalg.lstsq(F(xs, ys), a[..., k][ciel].astype(np.float32), rcond=None)[0] for k in range(3)], 1); r = F(x / 500, y / 200) @ c + grain(a, (470, 40, 690, 130), x.shape); d = np.ones(x.shape, np.float32); d[:, -6:] = np.linspace(1, 0, 6); d[-4:, :] *= np.linspace(1, 0, 4)[:, None]; b[24:141, 24:436] = np.clip(b[24:141, 24:436] * (1 - d[..., None]) + r * d[..., None], 0, 255); return b


def r_p13_2(a):        # cordon à pompon qui ressemble à un chapelet
    return effacer(a, (704, 179, 741, 362), (700, 366, 760, 398), flou=5, pts=[(711, 176), (724, 176), (731, 200), (741, 300), (741, 361), (708, 361), (704, 300), (707, 200)])


def r_p14_5(a):        # lacet en forme de croix sur un garde philistin
    return effacer(a, (446, 394, 470, 419), (300, 60, 340, 90), flou=2, pts=[(451, 397), (464, 396), (468, 404), (466, 413), (459, 418), (453, 412), (450, 404)])


def r_p06_5(a):        # la femme de Thimna garde sa robe bleue (violette = Delila)
    b = a.copy(); z = b[600:815, 190:265]; h = cv2.cvtColor(z, cv2.COLOR_RGB2HSV).astype(np.float32); H, S_, V = h[..., 0], h[..., 1], h[..., 2]; m = ((H > 112) & (H < 165) & (S_ > 45) & (V > 45)).astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), .8)[..., None]
    n = h.copy(); n[..., 0] = 103; n[..., 1] = np.clip(S_ * .78, 0, 255); n[..., 2] = np.clip(V * 1.42 + 8, 0, 235); n = cv2.cvtColor(n.astype(np.uint8), cv2.COLOR_HSV2RGB); b[600:815, 190:265] = (z * (1 - m) + n * m).astype(np.uint8); return b


def r_p08_3(a):        # visage trop rouge de l'ancien
    m = poly(a.shape[:2], [(578, 492), (596, 470), (640, 462), (700, 500), (716, 560), (722, 610), (742, 640), (716, 690), (650, 640), (606, 625), (583, 590), (576, 540)], 7)[..., None]; L = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32); A, B = L[..., 1], L[..., 2]
    n = L.copy(); n[..., 1] = np.where(A > 141, 141 + (A - 141) * .22, A); n[..., 2] = np.where(A > 141, np.maximum(B, 158 - (158 - B) * .55), B); n[..., 0] = np.where(A > 141, np.clip(L[..., 0] + 5, 0, 255), L[..., 0]); n = cv2.cvtColor(np.clip(n, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB); return (a * (1 - m) + n * m).astype(np.uint8)


def r_p15_2(a):        # Samson est aveugle (16:21) : bandeau
    b = a.copy(); Q = [(742.4, 581), (757, 586.5), (772, 584), (781, 577.5), (780.3, 586.5), (771, 593.5), (757, 596.5), (744, 591)]; m = poly(b.shape[:2], Q, .45)[..., None]; b = (b * (1 - m) + np.array((233, 224, 200)) * m).astype(np.uint8)
    trait(b, [(742.4, 581), (757, 586.5), (772, 584), (781, 577.5)], 1.5); trait(b, [(744, 591.2), (757, 596.8), (771, 593.7), (780.5, 586.6)], 1.5); trait(b, [(747, 587), (758, 591), (770, 589)], .8, (120, 100, 80))
    for q in ([(781, 578), (789, 583), (791, 591)], [(781, 583), (786, 590), (785, 598)]): trait(b, q, 3.6); trait(b, q, 1.9, (233, 224, 200))
    return b


def r_p15_6(a):        # cheveux rasés puis repoussant à peine (16:22) : pas de longues tresses sur le corps
    b = a.copy(); P = lambda L: [(385 + x / 7., 470 + y / 7.) for x, y in L]; yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]].astype(np.float32)
    m = poly(b.shape[:2], P([(158, 222), (225, 214), (283, 226), (330, 287), (415, 322), (462, 352), (505, 440), (532, 480), (528, 540), (474, 566), (462, 640), (446, 676), (362, 692), (272, 712), (205, 676), (140, 664), (136, 560), (156, 430), (158, 300)]), .7)[..., None]; t = np.clip((xx - 404) / 50 * .7 - (yy - 535) / 60 * .5, 0, 1)[..., None]
    g = grain(a, (470, 535, 486, 551), b.shape[:2]) * .5; b = np.clip(b * (1 - m) + (np.array((186, 156, 129)) * (1 - t) + np.array((206, 176, 144)) * t + g) * m, 0, 255).astype(np.uint8)
    m = poly(b.shape[:2], P([(604, 104), (650, 122), (720, 158), (785, 196), (806, 226), (808, 238), (740, 236), (690, 238), (657, 238), (655, 212), (640, 190), (622, 160)]), .6)[..., None]; b = (b * (1 - m) + np.array((232, 206, 165)) * m).astype(np.uint8)
    for q, e in (([(424, 312), (340, 322), (240, 348), (168, 392)], 2.3), ([(470, 396), (380, 408), (290, 442), (196, 506)], 1.5), ([(505, 477), (410, 492), (320, 530), (222, 604)], 1.8), ([(392, 548), (338, 588), (282, 650), (262, 696)], 1.5), ([(168, 420), (158, 520), (168, 600)], 1.2), ([(612, 118), (668, 158), (730, 196), (800, 232)], 1.5), ([(700, 182), (712, 208), (714, 236)], 1.1)): trait(b, P(q), e)
    return b


def r_p02_1(a):        # case de texte vide
    return effacer(a, (40, 28, 468, 155), (520, 210, 560, 250), flou=5, limites=CADRES['p02-1'])


def nappe(a, polys, zone_grain, r=11):
    """Efface de petits objets posés sur une nappe claire : la couleur vient seulement des pixels de nappe voisins (ni traits, ni ombres)."""
    b = a.astype(np.float32); z = np.zeros(a.shape[:2], np.uint8)
    for q in polys: cv2.fillPoly(z, [np.round(np.asarray(q, float) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    claire = ((b[..., 0] > 238) & (b[..., 1] > 216) & (b[..., 2] > 174) & (z == 0)).astype(np.uint8); claire = cv2.erode(claire, np.ones((3, 3), np.uint8)).astype(np.float32); n = cv2.GaussianBlur(claire, (0, 0), r); c = cv2.GaussianBlur(b * claire[..., None], (0, 0), r) / np.maximum(n, 1e-5)[..., None]
    c = c + grain(a, zone_grain, a.shape[:2]); m = (z.astype(np.float32) / 255)[..., None]; return np.clip(b * (1 - m) + c * m, 0, 255).astype(np.uint8)


def r_p06_2(a):        # fourchettes et couteaux modernes sur la table du festin
    P = lambda ox, oy, dx, dy, L: [(ox + (x - dx) / 6, oy + (y - dy) / 6) for x, y in L]
    return nappe(a, [P(60, 555, 0, 0, [(122, 425), (355, 215), (425, 118), (515, 128), (520, 158), (592, 158), (592, 195), (300, 470), (235, 470), (225, 450), (130, 452)]),
        P(1000, 555, 0, 0, [(113, 116), (188, 104), (200, 116), (262, 205), (262, 222), (466, 428), (462, 452), (440, 464), (395, 462), (300, 370), (205, 272), (168, 256), (146, 222), (128, 182)]),
        P(110, 380, 1340, 0, [(1478, 238), (1556, 205), (1567, 222), (1592, 283), (1618, 318), (1612, 334), (1545, 342), (1512, 290)]),
        P(285, 360, 0, 550, [(108, 640), (135, 640), (262, 708), (360, 764), (354, 782), (318, 780), (270, 770), (266, 796), (238, 800), (174, 768), (166, 744), (80, 692), (80, 674), (118, 678)]),
        P(910, 350, 490, 550, [(590, 748), (598, 722), (722, 636), (744, 646), (742, 664), (662, 738), (642, 752), (604, 760)]), P(910, 350, 490, 550, [(798, 688), (824, 688), (832, 740), (812, 746), (798, 716)])], (124, 621, 150, 640))


def r_p12_3(a):        # lampe à verre moderne : il reste la lampe à huile posée à côté
    P = [(90 + (x - 860) / 6, 255 + (y - 550) / 6) for x, y in [(1078, 664), (1184, 664), (1186, 760), (1204, 830), (1240, 900), (1240, 985), (1208, 1022), (1207, 1062), (1264, 1086), (1290, 1130), (1280, 1172), (1262, 1240), (1010, 1240), (992, 1172), (988, 1130), (1012, 1086), (1064, 1062), (1062, 1022), (1030, 985), (1030, 900), (1068, 830), (1082, 760)]]
    b = effacer(a, (108, 272, 163, 358), (150, 262, 176, 290), flou=3, limites=(0, 0, a.shape[1], 358), pts=P); b = effacer(b, (108, 361, 163, 368), (170, 366, 186, 372), flou=2, limites=(0, 361, a.shape[1], a.shape[0]), pts=[(110, 361), (162, 361), (162, 366), (110, 366)]); b = b.copy(); trait(b, [(106, 359.9), (125, 360), (145, 359.4), (166, 358.9)], 2.3); return b


def r_p14_4(a):        # festin de Dagon : les petites coupes du fond (la case du site et de la BD est recadrée au-dessus des grandes)
    b = a.copy(); P = lambda L: np.asarray(L, float)
    def couche(pts, col):
        nonlocal b
        m = poly(b.shape[:2], P(pts), .45)[..., None]; g = np.random.default_rng(3).normal(0, 1.6, b.shape[:2])[..., None]; b = np.clip(b * (1 - m) + (np.asarray(col, float) + g) * m, 0, 255).astype(np.uint8)
    moy = lambda x0, y0, x1, y1: np.median(a[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    # 1. à gauche : la coupe au-dessus du poing, devant le mur clair
    couche([(537.4, 347.6), (548.4, 347.6), (548.4, 355.4), (539.2, 355.4)], moy(530, 346, 537, 356)); trait(b, P([(539.6, 356.3), (544, 355.6), (549, 356.4)]), 1.5)
    # 2. à droite : la coupe du jeune homme, devant le pilier
    couche([(856.6, 351.2), (867.0, 351.2), (867.0, 359.4), (858.6, 359.4)], moy(848, 350, 856, 360)); couche([(869.0, 351.2), (871.6, 351.2), (871.2, 359.4), (869.0, 359.4)], moy(870, 340, 873, 350)); trait(b, P([(868, 348), (868, 352), (868, 356), (868, 360)]), 1.6); trait(b, P([(858.8, 360.6), (863, 359.2), (869.6, 360.4)]), 1.5)
    # 3. le prince en bleu : la coupe devant la barbe
    couche([(939.6, 379.8), (954.0, 379.8), (953.4, 388.8), (941.4, 388.8)], moy(937, 370, 942, 379))
    for x in (943.6, 947.1): trait(b, P([(x, 376), (x, 381), (x, 385), (x, 389)]), 1.5)
    trait(b, P([(941.6, 389.8), (946, 388.4), (951.6, 389.6)]), 1.5)
    # 4. sa chope, devant la tunique
    couche([(912.6, 396.4), (929.6, 396.4), (929.6, 412.4), (912.6, 412.4)], moy(908, 396, 913, 404)); couche([(911, 406.8), (929.6, 406.8), (929.6, 408.6), (911, 408.6)], moy(907, 407, 912, 409)); trait(b, P([(909, 406), (916, 406.1), (923, 406.2), (930, 406.4)]), 1.3); trait(b, P([(909, 409.4), (916, 409.5), (923, 409.6), (930, 409.8)]), 1.3)
    return b


RETOUCHES = {'p14-4': r_p14_4, 'p06-2': r_p06_2, 'p12-3': r_p12_3, 'p02-1': r_p02_1, 'p05-4': r_p05_4, 'p13-2': r_p13_2, 'p14-5': r_p14_5, 'p06-5': r_p06_5, 'p08-3': r_p08_3, 'p15-2': r_p15_2, 'p15-6': r_p15_6}
_M = {}


def source(k):
    if k not in _M:
        a = cv2.imread(ICI + 'src/%s.png' % k)[..., ::-1].copy(); _M[k] = RETOUCHES[k](a) if k in RETOUCHES else a
    return _M[k]


def morceau(k, boite, L, H=None, miroir=False):
    """La partie « boite » du dessin k, à L pixels de large, agrandie au trait net s'il le faut."""
    x0, y0, x1, y1 = [int(round(v)) for v in boite]; a = source(k)[y0:y1, x0:x1]; H = H or int(round((y1 - y0) * L / (x1 - x0))); f_ = L / (x1 - x0)
    if f_ <= 1.02: r = Image.fromarray(a).resize((L, H), Image.LANCZOS)
    else:
        nom = ICI + 'cache/%s.png' % hashlib.md5(a.tobytes() + str(a.shape).encode()).hexdigest()[:14]
        if os.path.exists(nom): g = cv2.imread(nom)[..., ::-1]
        elif BROUILLON or f_ < 1.28:
            r = Image.fromarray(a).resize((L, H), Image.LANCZOS)
            if f_ > 1.06: v = np.asarray(r).astype(np.float32); r = Image.fromarray(np.clip(v + .45 * (v - cv2.GaussianBlur(v, (0, 0), 1.3)), 0, 255).astype(np.uint8))
            return r.transpose(Image.FLIP_LEFT_RIGHT) if miroir else r
        else:
            from agrandir import agrandir
            g = agrandir(np.ascontiguousarray(a)); cv2.imwrite(nom, g[..., ::-1])
        c = cv2.resize(a, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32); g = g.astype(np.float32); g = g + cv2.GaussianBlur(c, (0, 0), 24) - cv2.GaussianBlur(g, (0, 0), 24); g = np.clip(g, c - 70, c + 22); m = np.clip(g * .72 + c * .28, 0, 255).astype(np.uint8); r = Image.fromarray(cv2.resize(m, (L, H), interpolation=cv2.INTER_AREA))
    return r.transpose(Image.FLIP_LEFT_RIGHT) if miroir else r


if __name__ == '__main__':
    S_ = [('p15-6', (320, 420, 560, 680), 3), ('p15-2', (640, 520, 900, 760), 3), ('p06-5', (170, 580, 360, 820), 3), ('p08-3', (560, 430, 800, 760), 2.4), ('p13-2', (560, 40, 840, 400), 2.2), ('p14-5', (400, 270, 720, 560), 2.4)]; L = []
    for k, b, z in S_: im = Image.fromarray(source(k)).crop(b); L.append(im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS))
    def rang(I):
        v = Image.new('RGB', (sum(i.width + 8 for i in I), max(i.height for i in I)), (255, 0, 255)); x = 0
        for i in I: v.paste(i, (x, 0)); x += i.width + 8
        return v
    p = Image.fromarray(source('p05-4')).crop((0, 0, 1152, 420)); A, B = rang(L[:3]), rang(L[3:]); v = Image.new('RGB', (max(A.width, B.width), A.height + B.height + p.height + 16), (255, 0, 255)); v.paste(A, (0, 0)); v.paste(B, (0, A.height + 8)); v.paste(p, (0, A.height + B.height + 16)); v.save(ICI + 'vues/retouches2.jpg', quality=90); print(v.size)
