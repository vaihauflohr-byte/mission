# La Bible en BD : la page de la bande dessinée, le lecteur (barre, reprise, chapitre lu, suivant, retour), la recherche, le lien
# depuis la Bible, la garde hors ligne puis la lecture sans réseau, et une image qui manque. Lance son propre serveur.
import os, re, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
RACINE = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("MISSION_PORT", "8791")); B = f"http://localhost:{PORT}/"
soucis = []
def verifier(nom, vrai, detail=""):
    print(("  ok   " if vrai else "  NON  ") + nom + (f" ({detail})" if detail and not vrai else ""))
    if not vrai: soucis.append(nom)
serveur = subprocess.Popen([sys.executable, str(RACINE / "outils/essais/serveur.py"), str(PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, locale="fr-FR", timezone_id="Pacific/Tahiti", has_touch=True, is_mobile=True, device_scale_factor=2)
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        ctx.add_init_script("window.__sw = true; try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}")
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        aller = lambda h, t=500: (pg.evaluate("h => { location.hash = h; }", h), pg.wait_for_timeout(t))
        descendre = lambda y, pas=500: pg.evaluate("""([y, pas]) => new Promise((ok) => { const f = () => { const v = Math.min(y, window.scrollY + pas); window.scrollTo(0, v);
            if (v >= y || window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) ok(); else setTimeout(f, 40); }; f(); })""", [y, pas])
        suivi = lambda: pg.evaluate("JSON.parse(localStorage.getItem('mission.bd') || '{}').samson || {}")
        pg.goto(B); pg.wait_for_timeout(1200)
        verifier("l'accueil montre la BD (rond et étagère)", pg.locator('.pour-liste a[href="#/bd"]').count() == 1 and pg.locator(".bd-etagere .livret").count() == 16)
        aller("#/bd")
        n = pg.locator(".bd-chapitres li").count()
        verifier("la page montre 15 chapitres", n == 15, str(n))
        verifier("le bouton propose le chapitre 1", "Commencer" in pg.inner_text(".bt-or") and pg.get_attribute(".bt-or", "href") == "#/bd/samson/1")
        pg.click(".bt-or"); pg.wait_for_timeout(900)
        verifier("le chapitre 1 s'ouvre, en-tête et onglets rangés", pg.evaluate("document.body.classList.contains('en-bd') && getComputedStyle(document.querySelector('.entete')).display === 'none' && getComputedStyle(document.querySelector('.onglets')).display === 'none'"))
        verifier("la bande prend toute la largeur", pg.evaluate("Math.round(document.querySelector('.bd-bande img').getBoundingClientRect().width)") == 390)
        descendre(900); pg.wait_for_timeout(500)
        verifier("en descendant, la barre se range", pg.evaluate("document.querySelector('.bd-barre').classList.contains('cachee')"))
        pg.evaluate("window.scrollBy(0, -160)"); pg.wait_for_timeout(400)
        verifier("en remontant, elle revient", not pg.evaluate("document.querySelector('.bd-barre').classList.contains('cachee')"))
        descendre(1500); pg.wait_for_timeout(900); y1 = pg.evaluate("window.scrollY"); s = suivi()
        verifier("l'endroit est retenu", s.get("ch") == 1 and 0.3 < s.get("pos", 0) < 0.6, str(s))
        aller("#/bd"); verifier("la page propose de continuer", "Continuer" in pg.inner_text(".bt-or"))
        pg.click(".bt-or"); pg.wait_for_timeout(900); y2 = pg.evaluate("window.scrollY")
        verifier("le chapitre reprend au même endroit", abs(y2 - y1) < 40, f"{y1} puis {y2}")
        verifier("et le dit", pg.locator(".bd-note:visible").count() == 1)
        pg.click("[data-bd-debut]"); pg.wait_for_timeout(300); verifier("« Revenir au début »", pg.evaluate("window.scrollY") < 5)
        # toutes les tranches arrivent, à la bonne taille, bord à bord
        descendre(99999); pg.wait_for_timeout(1200)
        d = pg.evaluate("""[...document.querySelectorAll('.bd-bande img')].map((i) => ({ ok: i.complete && i.naturalWidth === 1000 && i.naturalHeight === Number(i.getAttribute('height')), r: i.getBoundingClientRect().toJSON() }))""")
        verifier("toutes les tranches sont là, à la taille annoncée", all(x["ok"] for x in d))
        verifier("bord à bord (aucun blanc entre deux)", all(b["r"]["top"] <= a["r"]["bottom"] for a, b in zip(d, d[1:])))
        verifier("le chapitre 1 est marqué lu", 1 in suivi().get("lus", []), str(suivi()))
        pg.click(".bd-suite"); pg.wait_for_timeout(900)
        verifier("le suivant s'ouvre en haut", pg.evaluate("location.hash") == "#/bd/samson/2" and pg.evaluate("window.scrollY") < 5)
        pg.go_back(); pg.wait_for_timeout(900)
        verifier("le retour ramène au bas du chapitre 1", pg.evaluate("location.hash") == "#/bd/samson/1" and pg.evaluate("window.scrollY") > 1500, str(pg.evaluate("window.scrollY")))
        aller("#/bd"); verifier("la page dit 1 chapitre lu sur 15 et propose le chapitre 2", "1 chapitre lu sur 15" in pg.inner_text(".serie-progression").replace("\u00a0", " ") and pg.get_attribute(".bt-or", "href") == "#/bd/samson/2", pg.inner_text(".serie-progression"))
        aller("#/bd/samson/15"); verifier("le dernier chapitre finit par Hébreux 11", pg.locator('.bd-bande img[src*="/16-"]').count() >= 1 and pg.locator(".bd-suite").count() == 0)
        verifier("chaque tranche porte son texte", "Seigneur Éternel" in pg.evaluate("[...document.querySelectorAll('.bd-bande img')].map((i) => i.alt).join(' ')"))
        for mot, attendu in (("samson", "Samson, consacré à Dieu"), ("lion", "Le lion de Thimna"), ("delila", "Delila")):
            aller("#/chercher/" + mot, 700); t = pg.inner_text("#resultats"); verifier(f"la recherche « {mot} » trouve la BD", attendu in t)
        aller("#/bible/juges/14", 900); verifier("Juges 14 mène à la BD", pg.get_attribute(".bd-lien", "href") == "#/bd/samson/4" and "4 à 6" in pg.inner_text(".bd-lien"))
        aller("#/bible/juges/12", 700); verifier("Juges 12 n'en parle pas", pg.locator(".bd-lien").count() == 0)
        aller("#/bd/samson/99", 400); verifier("un chapitre inconnu est annoncé", "existe pas" in pg.inner_text("h1"))
        aller("#/bd/moise", 400); verifier("une BD inconnue aussi", "existe pas" in pg.inner_text("h1"))
        # hors ligne
        aller("#/bd", 1200); verifier("le bouton annonce le poids", bool(re.search(r"Garder hors ligne \(\d+\s?Mo\)", pg.inner_text(".bd-hors-ligne"))), pg.inner_text(".bd-hors-ligne"))
        pg.evaluate("document.querySelector('[data-bd-garder]').click()")
        try: pg.wait_for_selector("[data-bd-retirer]", timeout=60000); garde = True
        except Exception: garde = False
        verifier("tout est gardé", garde, pg.inner_text(".bd-hors-ligne"))
        pg.wait_for_timeout(2500); ctx.set_offline(True); serveur.terminate(); serveur.wait()
        pg.goto(B + "#/bd/samson/14"); pg.wait_for_timeout(1500); descendre(99999); pg.wait_for_timeout(1200)
        d = pg.evaluate("[...document.querySelectorAll('.bd-bande img')].map((i) => i.complete && i.naturalWidth > 0)")
        verifier("sans réseau, le chapitre 14 se lit en entier", len(d) > 4 and all(d), str(d))
        aller("#/bd", 900); pg.evaluate("document.querySelector('[data-bd-retirer]').click()"); pg.wait_for_timeout(1500)
        verifier("« Retirer » libère la place", pg.locator("[data-bd-garder]").count() == 1)
        aller("#/bd/samson/9", 5500); m = pg.locator(".bd-manque").count()
        verifier("une partie qui manque garde son texte, avec « Réessayer »", m >= 1 and "Léchi" in pg.inner_text(".bd-bande") and pg.locator("[data-bd-encore]").count() >= 1, str(m))
        verifier("aucune erreur de script", not errs, str(errs[:2]))
        nav.close()
finally:
    if serveur.poll() is None: serveur.terminate()
print("SOUCIS :", soucis or "aucun")
sys.exit(1 if soucis else 0)
