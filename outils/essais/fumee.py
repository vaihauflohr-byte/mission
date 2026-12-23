# Essai général : chaque page s'ouvre sans erreur, dans Mission et dans la Todolist (écran de téléphone).
# Il faut Chrome, Playwright (Python) et le site servi en local : python3 -m http.server 8765 à la racine du dépôt.
import os
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
ROUTES = ["#/", "#/shorts", "#/chercher", "#/chercher/grâce", "#/priere", "#/priere/exaucees", "#/versets", "#/versets/liste", "#/versets/etudes",
          "#/carnet", "#/inviter", "#/groupe", "#/commencer", "#/serie/sept-eglises", "#/serie/vivre-avec-jesus", "#/lire/vivre-avec-jesus/01-il-revient",
          "#/lire/cep-sarment/01-demeurer-en-christ-et-dependre-de-lui-animateur", "#/bible", "#/bible/jean", "#/bible/jean/3", "#/bible/jude", "#/bible/psaumes/23/1-3",
          "#/bd", "#/bd/samson", "#/bd/samson/4", "#/bd/samson/15", "#/niveau/connaitre", "#/niveau/disciple", "#/pour", "#/pour/ami", "#/pour/parents", "#/serie/vers-jesus", "#/serie/decouvrir", "#/serie/historacles", "#/application", "#/groupe/care", "#/groupe/fast",
          "#/original/historacles/10-villes-de-cendres", "#/lire/secrets-prophetie/02-qui-dominera-le-monde", "#/page-inconnue"]
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    soucis = []; n = 0
    for mode in ("", "?todo"):
        ctx = nav.new_context(viewport={"width": 375, "height": 812}, locale="fr-FR")
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        for r in ROUTES + (["#/journee", "#/etudes"] if mode else []):
            errs.clear()
            pg.goto(B + mode + r); pg.wait_for_timeout(700); n += 1
            vide = pg.evaluate("(document.querySelector('#contenu') || document.body).innerText.trim().length < 20")
            perdue = "inconnue" not in r and pg.evaluate("!!document.querySelector('h1') && /existe pas/.test(document.querySelector('h1').textContent)")
            if errs or vide or perdue: soucis.append((mode + r, errs[:2] or ("page introuvable" if perdue else "page vide")))
        ctx.close()
    nav.close()
print("pages ouvertes :", n, "| ERREURS :", soucis or "aucune")
