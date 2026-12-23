# Projeter : dans la barre du mode lecture sur téléphone, dans le lecteur PDF sans plein écran (iPhone) et avec (ordinateur).
# Il faut Chrome, Playwright (Python) et le site servi en local : python3 -m http.server 8765 à la racine du dépôt.
from playwright.sync_api import sync_playwright
B = "http://localhost:8765/"
def ctx_de(nav, sans_plein, larg=390, haut=844):
    ctx = nav.new_context(viewport={"width": larg, "height": haut}, locale="fr-FR", timezone_id="Pacific/Tahiti", has_touch=larg < 700)
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); localStorage.setItem('mission.lecture.fond', 'clair'); } catch (e) {}" + ("Object.defineProperty(Document.prototype, 'fullscreenEnabled', { get: () => false });" if sans_plein else ""))
    return ctx
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    # 1. mode lecture sur téléphone : le bouton est dans la barre
    ctx = ctx_de(nav, True); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(B + "#/lire/historacles/10-villes-de-cendres"); pg.wait_for_timeout(1800)
    print("barre lecture 390 :", pg.evaluate("""() => { const v = (e) => e && getComputedStyle(e).display !== 'none' && !e.hidden; const a = [...document.querySelectorAll('.lecteur-actions > *')].filter(v).map((e) => e.getAttribute('aria-label').split(' ')[0]); return { boutons: a, titre: Math.round(document.querySelector('.lecteur-titre').getBoundingClientRect().width), deborde: document.documentElement.scrollWidth > innerWidth }; }"""))
    pg.click(".lecteur-actions [data-projeter]"); pg.wait_for_timeout(500)
    print("  projection du texte :", pg.evaluate("[!!document.querySelector('.projection .proj-diapo'), document.querySelector('.proj-num').textContent].join(' | ')"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.click('[data-ouvrir="affichage"]'); pg.wait_for_timeout(300)
    print("  dans Affichage :", pg.evaluate("[...document.querySelectorAll('#panneau-affichage .lecture-action')].map((e) => e.textContent.trim().slice(0, 22)).join(' / ')"))
    # 2. lecteur PDF sans plein écran (iPhone) : étude ordinaire, étude en PDF seul, présentation
    for route in ("#/original/historacles/10-villes-de-cendres", "#/lire/fiabilite-bible/01-fiabilite-de-la-bible", "#/lire/secrets-prophetie/02-qui-dominera-le-monde"):
        pg.goto(B + route); pg.wait_for_timeout(600)
        try: pg.wait_for_selector(".lecteur-projeter:not([hidden])", timeout=20000)
        except Exception as e: print(route, "→ pas de bouton Projeter", str(e)[:80]); continue
        pg.wait_for_timeout(800)
        pg.click(".lecteur-projeter"); pg.wait_for_timeout(900)
        etat = lambda: pg.evaluate("""() => { const z = document.querySelector('.lecteur-zone'), r = z.getBoundingClientRect(), pgv = [...document.querySelectorAll('.pdfViewer .page')].filter((x) => x.getBoundingClientRect().width > 0 && x.offsetParent); const vis = pgv.filter((x) => { const q = x.getBoundingClientRect(); return q.bottom > 0 && q.top < innerHeight && q.right > 0 && q.left < innerWidth; }); return { classes: z.className.replace('lecteur-zone', '').trim(), plein: r.width === innerWidth && r.height === innerHeight, page: document.querySelector('.lecteur-num').textContent, visibles: vis.length, tient: vis.every((x) => { const q = x.getBoundingClientRect(); return q.width <= innerWidth + 1 && q.height <= innerHeight + 1; }), croix: !document.querySelector('.proj-quitter').hidden, corps: document.body.className }; }""")
        a = etat()
        pg.mouse.click(330, 500); pg.wait_for_timeout(500); b = etat()["page"]
        pg.mouse.click(330, 500); pg.wait_for_timeout(500); c = etat()["page"]
        pg.mouse.click(40, 500); pg.wait_for_timeout(500); d = etat()["page"]

        pg.click(".proj-quitter"); pg.wait_for_timeout(600); f = etat()
        print(route.split("/", 2)[-1][:44], "|", a, "| pages :", a["page"], b, c, d, "| après la croix :", f["classes"] or "(normal)", f["corps"], "croix", f["croix"])
    print("erreurs :", errs or "aucune"); ctx.close()
    # 3. ordinateur, avec le vrai plein écran
    ctx = ctx_de(nav, False, 1280, 800); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(B + "#/original/historacles/10-villes-de-cendres"); pg.wait_for_selector(".lecteur-projeter:not([hidden])", timeout=20000); pg.wait_for_timeout(600)
    pg.click(".lecteur-projeter"); pg.wait_for_timeout(1000)
    print("ordinateur :", pg.evaluate("[document.fullscreenElement ? 'plein écran' : 'pas plein écran', document.querySelector('.lecteur-zone').className, document.querySelector('.lecteur-num').textContent].join(' | ')"))
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(400)
    print("  → :", pg.evaluate("document.querySelector('.lecteur-num').textContent"))
    pg.evaluate("document.exitFullscreen()"); pg.wait_for_timeout(600)
    print("  sorti :", pg.evaluate("[document.querySelector('.lecteur-zone').className, document.body.className].join(' | ')"), "| erreurs :", errs or "aucune")
    ctx.close()
    # 4. aucune diapositive ne déborde ni n'écrit trop petit : longue liste, tableau de 21 versets, questions et longues réponses, quiz
    MESURE = """() => { const z = document.querySelector('.proj-diapo'), n = Number(document.querySelector('.proj-num').textContent.split(' / ')[1]); let trop = 0, petit = 0, texte = '';
      const num = () => document.querySelector('.proj-num').textContent;
      for (let k = 1; k <= n; k += 1) { const ici = num(); let t = '', gros = false, fin = false;
        do {                                             // « suivante » dévoile d'abord les mots à compléter et la réponse attendue
          const q = Number(z.style.getPropertyValue('--k') || 1);
          if (z.scrollHeight - z.clientHeight > 4) gros = true; if (q < (z.classList.contains('proj-question') ? 0.6 : 0.7)) fin = true;
          const c = z.cloneNode(true); c.querySelectorAll('.proj-section, .proj-qr, .lec-q-num, .lec-reponse > .lec-etiquette').forEach((x) => x.remove());
          t = c.textContent; document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
        } while (k < n && num() === ici);
        trop += gros; petit += fin; texte += t; }
      return { n, trop, petit, signes: texte.replace(/\\s+/g, '').length }; }"""
    for larg, haut in ((1280, 720), (844, 390), (390, 844)):
        ctx = ctx_de(nav, True, larg, haut); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); signes = []
        for f in ("frequentations/02-que-rechercher-chez-un-conjoint-notes", "convoitise/06-la-maitrise-de-soi-fruit-de-l-esprit-animateur", "enfants/03-les-premiers-pas-amour-et-confiance-reponses", "disciple-incroyable/07-quiz-de-la-semaine"):
            pg.goto(B + "#/lire/" + f); pg.wait_for_function("(f) => location.hash.includes(f) && document.querySelectorAll('.lecture-texte > *').length > 1", arg=f, timeout=15000); pg.wait_for_timeout(400)
            pg.click(".lecteur-actions [data-projeter]"); pg.wait_for_timeout(500); m = pg.evaluate(MESURE); signes.append(m["signes"])
            print(f"  {'bon ' if not m['trop'] and not m['petit'] else 'SOUCI'} {larg} × {haut} {f[:44]} : {m['n']} diapositives, {m['trop']} débordent, {m['petit']} trop petites, {m['signes']} signes")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        print("  erreurs :", errs or "aucune"); ctx.close()
    nav.close()
