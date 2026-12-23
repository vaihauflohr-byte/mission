# Contrôle général : chaque page, à plusieurs largeurs, de jour et de nuit — débordements, erreurs de script,
# images cassées, textes trop peu contrastés, liens internes qui mènent à « page introuvable ».
# Il faut Chrome, Playwright (Python) et le site servi en local : python3 -m http.server 8765 à la racine du dépôt.
#   python3 outils/essais/controle.py            tout
#   python3 outils/essais/controle.py --vite     moins de largeurs
import os, sys, json, collections
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
ROUTES = ["#/", "#/niveau/connaitre", "#/niveau/grandir", "#/niveau/murir", "#/niveau/disciple", "#/serie/historacles", "#/serie/quete-certitude",
          "#/serie/vivre-avec-jesus", "#/serie/secrets-prophetie", "#/serie/fast-kit-de-survie", "#/serie/decouvrir", "#/serie/excellence",
          "#/shorts", "#/chercher", "#/chercher/grâce", "#/chercher/Jean%203%3A16", "#/priere", "#/priere/exaucees", "#/versets", "#/versets/liste",
          "#/versets/etudes", "#/carnet", "#/inviter", "#/groupe", "#/groupe/care", "#/groupe/fast", "#/groupe/care/membres", "#/groupe/care/bilan",
          "#/commencer", "#/pour", "#/pour/ami", "#/pour/bapteme", "#/application", "#/bible", "#/bible/psaumes", "#/bible/jean/3/16", "#/bible/psaumes/119",
          "#/bd", "#/bd/samson/4", "#/bd/samson/15", "#/chercher/samson", "#/bible/juges/14",
          "#/lire/vivre-avec-jesus/01-il-revient", "#/lire/historacles/13-s-incliner-devant-babylone", "#/lire/quete-certitude/17-l-amour-de-dieu-dans-les-feux-de-l-enfer",
          "#/lire/cep-sarment/01-demeurer-en-christ-et-dependre-de-lui-animateur", "#/page-inconnue", "?todo#/journee", "?todo#/etudes"]
LARGEURS = (390, 1280) if "--vite" in sys.argv else (320, 390, 768, 1280)
for a in sys.argv:                      # --largeurs=320,768 : seulement celles-là
    if a.startswith("--largeurs="): LARGEURS = tuple(int(x) for x in a.split("=")[1].split(","))
MESURE = r"""() => {
  const lum = (c) => { const v = c.map((x) => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const lire = (s) => { const m = /rgba?\(([^)]+)\)/.exec(s); if (!m) return null; const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number); return { c: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 }; };
  const sur = (haut, bas) => haut.c.map((x, i) => x * haut.a + bas[i] * (1 - haut.a));
  const fondDe = (el) => {            // couleur de fond réelle ; null si une image ou un dégradé s'en mêle
    const pile = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none') return null;
      if (e.tagName === 'IMG' || e.tagName === 'CANVAS') return null;
      const f = lire(cs.backgroundColor);
      if (f && f.a > 0) { pile.push(f); if (f.a >= 1) break; }
    }
    let c = [255, 255, 255];
    for (let i = pile.length - 1; i >= 0; i--) c = sur(pile[i], c);
    return c;
  };
  const W = innerWidth, faibles = {}, vus = new Set();
  const marche = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = marche.nextNode(); n; n = marche.nextNode()) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement;
    if (!el || vus.has(el) || el.closest('svg, [hidden], script, style, noscript, .cache, [aria-hidden="true"]')) continue;
    vus.add(el);
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0 || r.width <= 1.5) continue;
    if (el.closest('[class*="cache"]') && r.width < 3) continue;
    // une photo derrière le texte (titre posé sur une image, en-tête posé sur la photo) : mesuré à part, par lisible.py
    if (el.closest('.lecture-tete.avec-image, .short, .proj-titre, .etude-vignette, .couv, .livret-couv, .theme, body.a-couv .entete')) continue;
    const fond = fondDe(el), tx = lire(cs.color);
    if (!fond || !tx) continue;
    const coul = sur({ c: tx.c, a: tx.a * Number(cs.opacity || 1) }, fond);
    const a = lum(coul), b = lum(fond), k = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const gros = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.5 && Number(cs.fontWeight) >= 700);
    if (k < (gros ? 3 : 4.5)) {
      const cle = (el.className && typeof el.className === 'string' ? el.tagName.toLowerCase() + '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : (el.parentElement.className && typeof el.parentElement.className === 'string' ? el.parentElement.tagName.toLowerCase() + '.' + el.parentElement.className.trim().split(/\s+/)[0] + ' > ' : '') + el.tagName.toLowerCase());
      if (!faibles[cle] || k < faibles[cle][0]) faibles[cle] = [Math.round(k * 100) / 100, n.nodeValue.trim().slice(0, 28)];
    }
  }
  // ce qui dépasse de l'écran, sauf dans une zone qui défile ou coupe ce qui dépasse (un tableau large dans son cadre)
  const dansDefile = (e) => { for (let x = e.parentElement; x; x = x.parentElement) { const o = getComputedStyle(x).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') return x.getBoundingClientRect().right <= W + 1; } return false; };
  const larges = [...document.querySelectorAll('body *')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > W + 1 && getComputedStyle(e).position !== 'fixed' && !e.closest('[hidden]') && !dansDefile(e); }).slice(0, 3).map((e) => e.tagName.toLowerCase() + '.' + String(e.className).split(' ')[0] + ':' + Math.round(e.getBoundingClientRect().right));
  return {
    deborde: document.documentElement.scrollWidth > W + 1 ? [document.documentElement.scrollWidth, larges] : null,
    images: [...document.images].filter((i) => i.complete && i.naturalWidth === 0 && i.getAttribute('src') && !i.closest('[hidden]')).map((i) => i.getAttribute('src')).slice(0, 4),
    faibles,
    liens: [...new Set([...document.querySelectorAll('a[href^="#/"]')].map((a) => a.getAttribute('href')))],
    introuvable: !!document.querySelector('h1') && /existe pas/.test(document.querySelector('h1').textContent),
  };
}"""
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    soucis = collections.defaultdict(list); contrastes = {}; liens = set(); pages = 0
    for fond in ("clair", "nuit"):
        for larg in LARGEURS:
            ctx = nav.new_context(viewport={"width": larg, "height": 800}, locale="fr-FR", timezone_id="Pacific/Tahiti")
            for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
            ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); localStorage.setItem('mission.lecture.fond', '%s'); } catch (e) {}" % fond)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            for r in ROUTES:
                errs.clear()
                pg.goto(B + r); pg.wait_for_timeout(650 if "/lire/" not in r else 1300); pages += 1
                try: x = pg.evaluate(MESURE)
                except Exception as e: soucis["mesure"].append((r, str(e)[:100])); continue
                if errs: soucis["erreur de script"].append((fond, larg, r, errs[:2]))
                if x["deborde"]: soucis["déborde"].append((fond, larg, r, x["deborde"]))
                if x["images"]: soucis["image cassée"].append((r, x["images"]))
                if x["introuvable"] and "inconnue" not in r: soucis["introuvable"].append(r)
                for cle, (k, t) in x["faibles"].items():
                    c = (fond, cle)
                    if c not in contrastes or k < contrastes[c][0]: contrastes[c] = (k, t, r, larg)
                liens.update(x["liens"])
            ctx.close()
    # les liens internes trouvés mènent tous quelque part
    ctx = nav.new_context(viewport={"width": 390, "height": 800}, locale="fr-FR")
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
    pg = ctx.new_page(); pg.goto(B); pg.wait_for_timeout(500)
    autres = sorted(l for l in liens if not l.startswith(("#/lire/", "#/original/")))
    morts = []
    for l in autres:
        pg.evaluate("(h) => { location.hash = h; }", l); pg.wait_for_timeout(260)
        if pg.evaluate("!!document.querySelector('h1') && /existe pas/.test(document.querySelector('h1').textContent)"): morts.append(l)
    docs = sorted(l for l in liens if l.startswith(("#/lire/", "#/original/")))
    connus = pg.evaluate("""(ls) => { const tous = new Set(); (window.BIBLIO.series || []).forEach((s) => { (s.ressources || []).forEach((d) => d.f && tous.add(d.f)); s.lecons.forEach((l) => { (l.docs || []).forEach((d) => d.f && tous.add(d.f)); (l.jours || []).forEach((j) => (j.docs || []).forEach((d) => d.f && tous.add(d.f))); }); }); return ls.filter((l) => !tous.has(decodeURIComponent(l.replace(/^#\\/(lire|original)\\//, '')))); }""", docs)
    nav.close()
print(f"{pages} pages mesurées ; {len(autres)} liens de pages et {len(docs)} liens de documents suivis")
for nom, liste in soucis.items():
    print(f"\n{nom.upper()} : {len(liste)}")
    for x in liste[:14]: print("  ", x)
print("\nLIENS MORTS :", morts or "aucun", "| documents inconnus :", connus[:6] or "aucun")
print(f"\nTEXTES PEU CONTRASTÉS : {len(contrastes)}")
for (fond, cle), (k, t, r, larg) in sorted(contrastes.items(), key=lambda x: x[1][0])[:60]:
    print(f"   {k:5} {fond:5} {cle[:46]:46} « {t} »  {r[:38]} ({larg})")
