# Les barres de défilement de Windows (15 px, toujours là) : aucune page ne doit défiler de côté, et la lecture
# « comme un livre » doit tenir ses pages (deux côte à côte à partir de 1000 px de large).
# Il faut Chrome, Playwright (Python) et le site servi en local (serveur.py) : python3 outils/essais/barres.py
import os
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
R = ["#/", "#/niveau/grandir", "#/serie/historacles", "#/pour", "#/pour/ami", "#/commencer", "#/priere", "#/groupe", "#/groupe/care", "#/bible", "#/bible/jean/3", "#/versets", "#/carnet", "#/inviter", "#/application", "#/chercher", "#/chercher/sabbat", "#/shorts",
     "#/lire/historacles/08-le-glorieux-royaume", "#/lire/vivre-avec-jesus/01-il-revient", "#/lire/daniel/02-daniel-2-1re-partie", "#/lire/homme-de-dieu/04-etablir-les-regles-causes-et-consequences", "?todo#/journee"]
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--disable-features=OverlayScrollbar"], ignore_default_args=["--hide-scrollbars"])
    for L in (900, 1466):
        ctx = nav.new_context(viewport={"width": L, "height": 708}, locale="fr-FR")
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
        pg = ctx.new_page(); mal = []
        for r in R:
            pg.goto("about:blank"); pg.goto(B + r); pg.wait_for_timeout(1100)
            x = pg.evaluate("""() => { const d = document.documentElement, z = document.querySelector('.lecture-defile'); return { barre: innerWidth - d.clientWidth, page: d.scrollWidth - d.clientWidth, lecture: z ? [z.offsetWidth - z.clientWidth, z.scrollWidth - z.clientWidth, z.offsetHeight - z.clientHeight] : null }; }""")
            if x["page"] > 0 or (x["lecture"] and (x["lecture"][1] > 0 or x["lecture"][2] > 0)): mal.append((r, x))
        print(L, "px : pages qui défilent de côté :", mal or "aucune")
        # la lecture page par page : chaque page commence bien à gauche, rien n'est coupé
        pg.evaluate("localStorage.setItem('mission.lecture.mode', 'feuilleter')")
        pg.goto("about:blank"); pg.goto(B + "#/lire/historacles/08-le-glorieux-royaume"); pg.wait_for_timeout(1500)
        for k in range(3): pg.click('.lecture-pages [data-page="1"]'); pg.wait_for_timeout(1300)
        x = pg.evaluate("""() => { const z = document.querySelector('.lecture-defile'), r = z.getBoundingClientRect(), pas = z.clientWidth;
          const coupes = [...z.querySelectorAll('.lecture-texte p')].filter((p) => [...p.getClientRects()].some((c) => c.width > 4 && c.left < r.left + pas && c.right > r.left + pas + 1)).length;
          return { livre: !!document.querySelector('.lecture.livre'), deux: !!document.querySelector('.deux-pages'), page: document.querySelector('.lecture-page-num').textContent, decalage: Math.round(z.scrollLeft % pas), coupes }; }""")
        print("   page par page :", x, "" if x["livre"] and x["decalage"] in (0, 1) and not x["coupes"] else "SOUCI")
        ctx.close()
    nav.close()
