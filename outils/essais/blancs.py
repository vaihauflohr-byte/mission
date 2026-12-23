# Mots à compléter : ✓ quand le mot est trouvé, « Voir le mot » sous la case, Entrée pour la suivante ; à la projection, « suivante »
# dévoile les mots, puis la réponse attendue. Il faut Chrome, Playwright (Python) et le site servi en local (port 8765).
from playwright.sync_api import sync_playwright
B = "http://localhost:8765/"
D = "historacles/06-la-loi-du-roi"


def ok(c, t):
    print("bon   " if c else "SOUCI ", t)


def contexte(nav, larg, haut, **k):
    c = nav.new_context(viewport={"width": larg, "height": haut}, locale="fr-FR", timezone_id="Pacific/Tahiti", **k)
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"):
        c.route(m, lambda r: r.abort())
    c.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
    return c


with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    err = []
    # 1. sur téléphone
    c = contexte(nav, 390, 780, has_touch=True, is_mobile=True)
    g = c.new_page()
    g.on("pageerror", lambda e: err.append(str(e)))
    g.goto(B + "#/lire/" + D)
    g.wait_for_selector("input.lec-blanc[data-b='1']")
    b = lambda k: g.locator(f"input.lec-blanc[data-b='{k}']")
    juste = lambda k: b(k).evaluate("t => t.classList.contains('juste')")
    b(1).scroll_into_view_if_needed()
    b(1).tap()
    g.wait_for_selector(".lec-voir-mot")
    g.wait_for_timeout(200)
    r1, r2 = b(1).bounding_box(), g.locator(".lec-voir-mot").bounding_box()
    ok(0 <= r2["y"] - (r1["y"] + r1["height"]) < 12 and r2["x"] >= 0 and r2["x"] + r2["width"] <= 390, "« Voir le mot » est sous la case")
    b(1).press_sequentially("passé")
    ok(not juste(1) and g.locator(".lec-voir-mot").count() == 1, "un autre mot : pas de coche, « Voir le mot » reste")
    b(1).fill("PASSENT")
    g.wait_for_timeout(50)
    ok(juste(1) and g.locator(".lec-voir-mot").count() == 0, "le mot juste, en capitales : une coche")
    b(1).press("Enter")
    ok(g.evaluate("document.activeElement.dataset.b") == "2", "Entrée : la case suivante")
    g.wait_for_timeout(250)
    g.locator(".lec-voir-mot").tap()
    g.wait_for_timeout(100)
    ok(b(2).input_value() == "transgression" and juste(2), "« Voir le mot » écrit le mot")
    ok(g.evaluate(f"localStorage.getItem('mission.rep.{D}.b2')") == "transgression", "gardé sur l'appareil")
    g.locator("h2").first.tap()
    g.wait_for_timeout(400)
    ok(g.locator(".lec-voir-mot").count() == 0, "hors de la case : rien ne reste")
    g.reload()
    g.wait_for_selector("input.lec-blanc[data-b='1']")
    ok(juste(1), "au retour, la coche est là")
    # 2. chaque mot attendu est reconnu, dans toutes les études à compléter
    n, rates = 0, []
    for f in g.evaluate("() => Object.keys(window.LECTURE)"):
        h = g.request.get(f"{B}lecture/{f}.html")
        if not h.ok or "data-r=" not in h.text():
            continue
        g.goto(B + "#/lire/" + f)
        g.wait_for_function("(f) => location.hash.includes(f) && document.querySelector('.lecture-texte input.lec-blanc[data-r]')", arg=f, timeout=15000)
        g.wait_for_timeout(120)
        k, faux = g.evaluate("""() => { let n = 0; const faux = []; document.querySelectorAll('input.lec-blanc[data-r]').forEach((t) => {
          const avant = t.value; t.value = t.dataset.r.toUpperCase(); t.dispatchEvent(new Event('input')); n += 1; if (!t.classList.contains('juste')) faux.push(t.dataset.r);
          t.value = avant; t.dispatchEvent(new Event('input')); }); return [n, faux]; }""")
        n += k
        rates += faux
    ok(n > 600 and not rates, f"{n} mots attendus, tous reconnus {rates or ''}")
    c.close()
    # 3. à la projection
    c = contexte(nav, 1280, 720)
    g = c.new_page()
    g.on("pageerror", lambda e: err.append(str(e)))
    num = lambda: g.locator(".proj-num").inner_text()

    def avancer(quoi):
        for _ in range(200):
            if g.locator(quoi).count():
                return
            g.keyboard.press("ArrowRight")
            g.wait_for_timeout(25)

    def projeter(f):
        g.goto(B + "#/lire/" + f)
        g.wait_for_function("(f) => location.hash.includes(f) && document.querySelector('.lecture-texte input.lec-blanc')", arg=f, timeout=15000)
        g.wait_for_timeout(200)
        g.locator("[data-projeter]").first.click()
        g.wait_for_selector(".projection")
    projeter(D)
    avancer(".proj-blanc[data-r]:not(.vu)")
    a = num()
    g.keyboard.press("ArrowRight")
    g.wait_for_timeout(80)
    ok(num() == a and g.locator(".proj-blanc.vu").count() > 0, f"« suivante » dévoile d'abord les mots ({a}) : " + " / ".join(g.locator(".proj-blanc.vu").all_inner_texts()))
    g.keyboard.press("ArrowRight")
    g.wait_for_timeout(80)
    ok(num() != a, f"puis passe à la diapositive suivante ({num()})")
    avancer(".proj-blanc[data-r]:not(.vu)")
    a = num()
    g.locator(".proj-blanc[data-r]").first.click()
    ok(num() == a and g.locator(".proj-blanc.vu").count() == 1, "toucher un blanc ne dévoile que lui")
    g.keyboard.press("Escape")
    g.wait_for_timeout(200)
    projeter("historacles/20-dix-fois-plus-sage")
    avancer(".lec-reponse.cachee")
    a = num()
    ok(g.locator(".lec-reponse.cachee").count() == 1, f"la réponse attendue est cachée ({a})")
    g.keyboard.press("ArrowRight")
    g.wait_for_timeout(60)
    ok(num() == a and g.locator(".lec-reponse.cachee").count() == 0, "« suivante » la dévoile")
    ok(not err, f"aucune erreur {err or ''}")
    nav.close()
