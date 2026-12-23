# Lisibilité des textes posés sur une photo : la tête des pages (.couv), l'en-tête du site, les livrets, les thèmes,
# la tête du mode lecture. On photographie la page sans ses textes, on regarde les points les plus gênants sous chaque
# texte (les 5 % les plus proches de sa couleur) et on calcule le contraste : 4,5 pour un petit texte, 3 pour un grand.
# Il faut Chrome, Playwright, Pillow, numpy et le site servi en local (serveur.py).
#   python3 outils/essais/lisible.py                    pages, séries et profils, à 390 et 1280 px
#   python3 outils/essais/lisible.py --jours 284        l'étude du jour, sur autant de jours (long : une seconde par jour)
#   python3 outils/essais/lisible.py --lecture 40       la tête de 40 études prises au hasard
import io, os, sys, random, datetime
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
def opt(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
JOURS, LECTURE = int(opt("--jours", 0)), int(opt("--lecture", 0))
LARGEURS = [int(x) for x in opt("--largeurs", "390,1280").split(",")]
TEXTES = r"""() => {
  const zone = '.couv, body.a-couv .entete, .livret-couv, .theme, .lecture-tete.avec-image';
  const r = [], vus = new Set();
  const m = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = m.nextNode(); n; n = m.nextNode()) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement;
    if (!el || vus.has(el) || !el.closest(zone) || el.closest('.bt-or, .bt-verre, .entete-qr, .entete-chercher, .entete-apparence-bouton, .cache, svg')) continue;
    vus.add(el);
    const c = getComputedStyle(el); if (c.visibility === 'hidden' || c.display === 'none' || Number(c.opacity) === 0) continue;
    const plage = document.createRange(); plage.selectNodeContents(el);
    for (const b of plage.getClientRects()) {
      if (b.width < 6 || b.height < 6 || b.top < 0 || b.bottom > innerHeight || b.left < 0 || b.right > innerWidth) continue;
      const dessus = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);   // caché par la barre du bas ?
      if (!dessus || dessus.closest('.onglets')) continue;
      r.push({ x: b.left, y: b.top, w: b.width, h: b.height, c: c.color, t: el.textContent.trim().slice(0, 34), k: String(el.className || el.parentElement.className).split(' ')[0],
        gros: parseFloat(c.fontSize) >= 24 || (parseFloat(c.fontSize) >= 18.5 && Number(c.fontWeight) >= 700) });
    }
  }
  return r;
}"""
CACHER = "*, *::before, *::after { color: transparent !important; text-shadow: none !important; text-decoration-color: transparent !important; transition: none !important; animation: none !important; } svg { opacity: 0 !important; }"
def lum(a):
    a = a / 255.0
    v = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return v @ np.array([0.2126, 0.7152, 0.0722])
def mesurer(pg):
    """[(contraste, seuil, classe, texte)] des textes trop peu lisibles"""
    textes = pg.evaluate(TEXTES)
    st = pg.add_style_tag(content=CACHER)
    im = np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"), dtype=np.float32)
    st.evaluate("(e) => e.remove()")
    pire = {}
    for t in textes:
        z = im[int(t["y"]):int(t["y"] + t["h"]) + 1, int(t["x"]):int(t["x"] + t["w"]) + 1].reshape(-1, 3)
        if not len(z): continue
        n = [float(x) for x in t["c"][t["c"].index("(") + 1:-1].replace(",", " ").replace("/", " ").split()]
        c = lum(np.array(n[:3])); L = lum(z)
        g = np.quantile(L, 0.95) if c > 0.35 else np.quantile(L, 0.05)
        k = (max(c, g) + 0.05) / (min(c, g) + 0.05); seuil = 3 if t["gros"] else 4.5
        if k < seuil:
            cle = (t["k"], t["t"])
            if cle not in pire or k < pire[cle][0]: pire[cle] = (round(float(k), 2), seuil)
    return [(k, s, a, b) for (a, b), (k, s) in pire.items()]
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    total = 0; mauvais = []
    for L in LARGEURS:
        def page(quand=None):
            ctx = nav.new_context(viewport={"width": L, "height": 844 if L < 600 else 860}, locale="fr-FR", timezone_id="Pacific/Tahiti")
            for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
            ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); localStorage.setItem('mission.lecture.fond', 'clair'); } catch (e) {}")
            return ctx, ctx.new_page()
        ctx, pg = page()
        pg.goto(B); pg.wait_for_timeout(700)
        if JOURS:
            d0 = datetime.datetime(2026, 12, 22, 12, 0)
            pg.clock.install(time=d0)
            for j in range(JOURS):
                pg.clock.set_fixed_time(d0 + datetime.timedelta(days=j))
                pg.goto("about:blank"); pg.goto(B)
                try: pg.wait_for_function("(() => { const i = document.querySelector('.couv-jour .couv-photo, .couv-jour .couv-photo img, .couv-jour img'); return i && i.complete && i.naturalWidth > 0; })()", timeout=6000, polling=100)
                except Exception: print("photo absente, jour", j)
                x = mesurer(pg); total += 1
                if x: mauvais.append((L, f"jour {j}", x))
        elif LECTURE:
            docs = pg.evaluate("Object.keys(window.LECTURE)"); random.seed(7); random.shuffle(docs)
            for f in docs[:LECTURE]:
                pg.goto("about:blank"); pg.goto(B + "#/lire/" + f); pg.wait_for_timeout(900)
                x = mesurer(pg); total += 1
                if x: mauvais.append((L, f, x))
        else:
            ids = pg.evaluate("(window.BIBLIO || {series: []}).series.map((s) => s.id)")
            routes = ["#/", "#/niveau/connaitre", "#/niveau/grandir", "#/niveau/murir", "#/niveau/disciple", "#/priere", "#/versets", "#/carnet", "#/bible", "#/bible/jean", "#/bd", "#/groupe", "#/groupe/care",
                      "#/groupe/fast", "#/inviter", "#/application", "#/commencer", "#/chercher", "#/pour"] + ["#/pour/" + x for x in ("decouvrir", "ami", "bapteme", "jeunes", "couple", "parents", "hommes", "victoire", "propheties", "approfondir", "servir", "animer")] + ["#/serie/" + i for i in ids]
            for r in routes:
                pg.goto("about:blank"); pg.goto(B + r); pg.wait_for_timeout(800)
                x = mesurer(pg); total += 1
                if x: mauvais.append((L, r, x))
        ctx.close()
    nav.close()
print(total, "pages mesurées ;", len(mauvais), "avec un texte peu lisible sur sa photo")
for L, r, x in sorted(mauvais, key=lambda m: min(k[0] / k[1] for k in m[2]))[:45]:
    print(f"  {L:4} {r[:34]:34} " + " | ".join(f"{k} (il faut {s}) {a} « {b} »" for k, s, a, b in sorted(x)[:4]))
