# Contrôle d'un PDF maison : mots qui se chevauchent sur une même ligne, mots hors de la page ou dans les marges, page vide.
import re, zlib, sys
# largeurs vraies : les polices Liberation ont les mêmes chasses que Helvetica, Times et Courier ; lettre à lettre, sans crénage
from PIL import ImageFont
D = "/usr/share/fonts/truetype/liberation/Liberation"
FICHIERS = [f"{D}{fam}-{var}.ttf" for fam in ("Sans", "Serif", "Mono") for var in ("Regular", "Bold", "Italic", "BoldItalic")]
POLICES = {}
CHASSES = {}
def largeur(txt, taille, police):
    if police not in POLICES: POLICES[police] = ImageFont.truetype(FICHIERS[police], 1000)
    f = POLICES[police]; w = 0
    for ch in txt:
        c = (police, ch)
        if c not in CHASSES: CHASSES[c] = f.getlength(ch)
        w += CHASSES[c]
    return w * taille / 1000
def decode(s):
    return re.sub(r'\\([0-7]{3}|.)', lambda m: bytes([int(m.group(1), 8)]).decode('cp1252', 'replace') if len(m.group(1)) == 3 else m.group(1), s)
def controler(chemin, verbeux=False):
    d = open(chemin, 'rb').read()
    box = re.search(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', d); L, H = float(box.group(1)), float(box.group(2))
    soucis = []; page = 0; nmots = 0
    for m in re.finditer(rb'<< /Length \d+( /Filter /FlateDecode)? >>\nstream\n(.*?)\nendstream', d, re.S):
        brut = m.group(2)
        try: t = (zlib.decompress(brut) if m.group(1) else brut).decode('latin1')
        except Exception: continue
        if 'BT' not in t: continue
        page += 1
        taille = 12; police = 0; lignes = {}
        for op in re.finditer(r'/F(\d+) ([\d.]+) Tf|1 0 0 1 (-?[\d.]+) (-?[\d.]+) Tm \(((?:[^()\\]|\\.)*)\) Tj', t):
            if op.group(1) is not None: taille = float(op.group(2)); police = int(op.group(1)); continue
            x, y, txt = float(op.group(3)), float(op.group(4)), decode(op.group(5)); nmots += 1
            if x < 8 or x > L - 8 or y < 8 or y > H - 8: soucis.append((page, 'hors page', txt, round(x), round(y)))
            lignes.setdefault(round(y * 2) / 2, []).append((x, x + largeur(txt, taille, police), txt, taille))
        if sum(len(l) for l in lignes.values()) <= 1 and not re.search(r'/I\d+ Do', t): soucis.append((page, 'page vide', '', 0, 0))
        for y, mots in lignes.items():
            mots.sort()
            for a, b in zip(mots, mots[1:]):
                recouvre = min(a[1], b[1]) - b[0]
                if recouvre > 0.8:
                    soucis.append((page, 'chevauchement', a[2] + ' / ' + b[2], round(b[0]), round(y)))
    return page, nmots, soucis
if __name__ == "__main__":
    for f in sys.argv[1:]:
        p, n, s = controler(f)
        print(f.split('/')[-1], '|', p, 'pages,', n, 'mots |', (str(len(s)) + ' soucis : ' + str(s[:6])) if s else 'rien à signaler')
