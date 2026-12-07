# Les autres impressions dans l'appli iPhone simulée : série en livret (A4, A5), carnet, cartes d'invitation.
import sys, os, base64, subprocess, glob, time, json
from playwright.sync_api import sync_playwright
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from pdf import FAUX
from verifier import controler
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/"); SORTIE = "/tmp/mission-impression"
def planche(chemin, dpi=42, maxi=8):
    base = chemin[:-4]
    for f in glob.glob(base + "-p-*.png"): os.remove(f)
    subprocess.run(["pdftoppm", "-r", str(dpi), "-l", str(maxi), "-png", chemin, base + "-p"], check=True)
    fs = sorted(glob.glob(base + "-p-*.png")); ims = [Image.open(f) for f in fs]
    l = sum(i.width for i in ims) + 5 * (len(ims) - 1); h = max(i.height for i in ims)
    pl = Image.new("RGB", (l, h), (110, 110, 110)); x = 0
    for i in ims: pl.paste(i, (x, 0)); x += i.width + 5
    pl.save(base + "-planche.png")
    for f in fs: os.remove(f)
def recolter(pg, nom, attente=120000):
    avant = pg.evaluate("window.__partages.length"); t = time.time()
    pg.wait_for_selector("#pret-impression", timeout=attente)
    texte = pg.evaluate("document.querySelector('#pret-impression').innerText.replace(/\\s+/g, ' ')")
    pg.click('#pret-impression [data-pret="imprimer"]'); pg.wait_for_function(f"window.__partages.length > {avant}", timeout=10000)
    part = pg.evaluate("window.__partages")[-1]
    chemin = f"{SORTIE}/{nom}.pdf"; open(chemin, "wb").write(base64.b64decode(part["b64"]))
    ok = "No syntax or stream encoding errors" in subprocess.run(["qpdf", "--check", chemin], capture_output=True, text=True).stdout
    np, nm, soucis = controler(chemin)
    info = subprocess.run(["pdfinfo", chemin], capture_output=True, text=True).stdout
    taille = [l.split(":")[1].strip() for l in info.split("\n") if l.startswith("Page size")][0]
    print(f"{nom} : « {texte[:70]}… » | {part['nom']} | {np} pages, {nm} mots, {part['octets'] // 1024} ko, {taille} | qpdf {'ok' if ok else 'ERREUR'} | {soucis[:3] or 'rien à signaler'} | prêt en {round(time.time() - t, 1)} s")
    planche(chemin); pg.evaluate("window.__partages.forEach((x) => { x.b64 = ''; })")
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = nav.new_context(viewport={"width": 375, "height": 812}, locale="fr-FR")
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script(FAUX)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    serie = sys.argv[1] if len(sys.argv) > 1 else "sept-eglises"
    for fmt in ("A4", "A5"):
        pg.goto(B + "#/serie/" + serie); pg.wait_for_selector(f'[data-livret="{fmt}"]'); pg.wait_for_timeout(800)
        pg.click(f'[data-livret="{fmt}"]'); recolter(pg, f"serie-{serie}-{fmt}")
    # le carnet : quelques réponses et une étude terminée
    pg.goto(B + "#/lire/vivre-avec-jesus/01-il-revient"); pg.wait_for_selector(".lecture-texte textarea"); pg.wait_for_timeout(800)
    pg.evaluate("""() => { [...document.querySelectorAll('.lecture-texte textarea')].slice(0, 3).forEach((x, i) => { x.value = ['Il reviendra comme il est parti.', 'Tout œil le verra.', 'Veiller et prier.'][i]; x.dispatchEvent(new Event('input', { bubbles: true })); }); }""")
    pg.goto(B + "#/carnet"); pg.wait_for_timeout(1500)
    if pg.locator('[data-carnet="imprimer"]').count():
        pg.click('[data-carnet="imprimer"]'); recolter(pg, "carnet")
    else: print("carnet : pas de bouton Imprimer (", pg.evaluate("document.querySelector('#contenu').innerText.slice(0, 120)"), ")")
    pg.goto(B + "#/inviter"); pg.wait_for_selector('[data-inviter="imprimer"]'); pg.wait_for_timeout(800)
    pg.click('[data-inviter="imprimer"]'); recolter(pg, "cartes")
    print("restes :", pg.evaluate("({ cadres: document.querySelectorAll('iframe').length, zones: document.querySelectorAll('#impression-livret, #impression-cartes').length, classes: document.body.className })"), "| window.print :", pg.evaluate("window.__imprime"), "| erreurs :", errs or "aucune")
    nav.close()
