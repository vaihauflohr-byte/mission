# L'en-tête à toutes les largeurs : rien ne déborde, rien ne se chevauche, dans Mission et dans la Todolist.
# Il faut Chrome, Playwright (Python) et le site servi en local : python3 -m http.server 8765 à la racine du dépôt.
import os
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
LARGEURS = (320, 360, 375, 390, 430, 600, 768, 831, 832, 900, 1023, 1024, 1090, 1151, 1152, 1280, 1440, 1599, 1600, 1920)
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    soucis = []
    for larg in LARGEURS:
        ctx = nav.new_context(viewport={"width": larg, "height": 800}, locale="fr-FR", timezone_id="Pacific/Tahiti")
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
        pg = ctx.new_page()
        for route in ("#/versets", "?todo#/journee"):
            pg.goto(B + route); pg.wait_for_timeout(450)
            r = pg.evaluate("""() => {
              const e = document.querySelector('.entete-dedans'), cs = getComputedStyle(e);
              const dedans = e.getBoundingClientRect().right - parseFloat(cs.paddingRight);
              const v = [...e.children].filter((x) => getComputedStyle(x).display !== 'none');
              const b = v.map((x) => x.getBoundingClientRect());
              const chev = b.some((a, i) => b.some((c, j) => j > i && a.right > c.left + 1 && c.right > a.left + 1 && a.bottom > c.top + 1 && c.bottom > a.top + 1));
              return { deb: document.documentElement.scrollWidth - innerWidth, hors: Math.round(Math.max(...b.map((x) => x.right)) - dedans), haut: Math.round(e.getBoundingClientRect().height), chev,
                marque: Math.round(document.querySelector('.marque-nom').getBoundingClientRect().width), coupe: document.querySelector('.marque-nom').scrollWidth > document.querySelector('.marque-nom').clientWidth + 1,
                vus: v.map((x) => (x.className.split(' ')[0] || x.tagName).replace('entete-', '')).join(' ') };
            }""")
            if r["deb"] > 0 or r["hors"] > 1 or r["chev"] or r["coupe"] or r["haut"] > 80: soucis.append((larg, route, r))
            if route == "#/versets": print(larg, r["haut"], "px |", r["vus"], "| marge restante", -r["hors"])
        ctx.close()
    nav.close()
print("SOUCIS :", soucis or "aucun")
