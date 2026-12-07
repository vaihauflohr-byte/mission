import os
# Sur ordinateur (fenêtre d'impression présente), rien ne change : chaque bouton appelle window.print(), aucun partage.
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = nav.new_context(viewport={"width": 1280, "height": 800}, locale="fr-FR")
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script("window.__imprime = 0; window.__partages = 0; window.print = () => { window.__imprime += 1; window.dispatchEvent(new Event('afterprint')); }; navigator.share = async () => { window.__partages += 1; }; try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(B + "#/lire/vivre-avec-jesus/01-il-revient"); pg.wait_for_selector('[data-ouvrir="imprimer"]'); pg.wait_for_timeout(1200)
    pg.click('[data-ouvrir="imprimer"]'); pg.wait_for_timeout(300)
    print("choix :", pg.evaluate("[...document.querySelectorAll('#panneau-imprimer .lecture-action')].filter(b => !b.hidden).map(b => b.querySelector('span').firstChild.textContent.trim())"), "| note iPhone :", pg.evaluate("!!document.querySelector('.impression-note')"))
    for quoi, attente in (("lecture", 400), ("livret", 2500), ("livret-a5", 2500), ("original", 9000)):
        avant = pg.evaluate("window.__imprime"); pg.click(f'[data-imprimer="{quoi}"]'); pg.wait_for_timeout(attente)
        print(f"  {quoi} → window.print : +{pg.evaluate('window.__imprime') - avant}")
    pg.goto(B + "#/serie/sept-eglises"); pg.wait_for_selector('[data-livret="A4"]'); pg.wait_for_timeout(600)
    avant = pg.evaluate("window.__imprime"); pg.click('[data-livret="A4"]'); pg.wait_for_timeout(4000)
    print("  série A4 → window.print : +%d" % (pg.evaluate("window.__imprime") - avant))
    pg.goto(B + "#/inviter"); pg.wait_for_selector('[data-inviter="imprimer"]'); pg.wait_for_timeout(600)
    avant = pg.evaluate("window.__imprime"); pg.click('[data-inviter="imprimer"]'); pg.wait_for_timeout(1500)
    print("  cartes → window.print : +%d" % (pg.evaluate("window.__imprime") - avant), "| partages :", pg.evaluate("window.__partages"), "| pdf.js chargé :", pg.evaluate("!!window.MissionPdf"), "| erreurs :", errs or "aucune")
    nav.close()
