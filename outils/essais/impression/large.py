# Essai large : pour beaucoup d'études, les PDF « à remplir » et « mes réponses » fabriqués par l'appli (iPhone simulé), puis contrôlés.
import sys, os, base64, subprocess, glob, time, json, random
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from pdf import FAUX
from verifier import controler
RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/"); SORTIE = "/tmp/mission-impression/large"; os.makedirs(SORTIE, exist_ok=True)
tous = sorted(f[len(RACINE + "/lecture/"):-5] for f in glob.glob(RACINE + "/lecture/*/*.html"))
series = {}
for f in tous: series.setdefault(f.split("/")[0], []).append(f)
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
choix = []
for s, l in series.items():
    choix += [l[0]] + random.sample(l[1:], min(len(l) - 1, int(sys.argv[2]) if len(sys.argv) > 2 else 2))
gros = sorted(tous, key=lambda f: -os.path.getsize(f"{RACINE}/lecture/{f}.html"))[:4]
choix = list(dict.fromkeys(choix + gros))
print(len(choix), "études sur", len(tous))
REMPLIR = """() => { [...document.querySelectorAll('.lecture-texte textarea')].slice(0, 2).forEach((x, i) => { x.value = ['Première réponse écrite pour l’essai, assez longue pour passer à la ligne suivante sans difficulté aucune.', 'Deuxième réponse.'][i]; x.dispatchEvent(new Event('input', { bubbles: true })); });
  [...document.querySelectorAll('.lecture-texte input.lec-blanc')].slice(0, 3).forEach((x, i) => { x.value = ['foi', 'grâce', 'amour'][i]; x.dispatchEvent(new Event('input', { bubbles: true })); }); }"""
bilan = {"ok": 0, "soucis": [], "echecs": [], "erreurs": []}; pages = 0; mots = 0; duree = []
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = nav.new_context(viewport={"width": 375, "height": 812}, locale="fr-FR")
    for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script(FAUX)
    for etude in choix:
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        try:
            pg.goto(B + "#/lire/" + etude); pg.wait_for_selector('[data-ouvrir="imprimer"]', timeout=20000); pg.wait_for_timeout(1200)
            pg.evaluate(REMPLIR)
            pg.click('[data-ouvrir="imprimer"]'); pg.wait_for_timeout(300)
            for quoi in ("livret", "lecture"):
                if not pg.locator(f'[data-imprimer="{quoi}"]').count(): continue
                avant = pg.evaluate("window.__partages.length"); t = time.time()
                pg.click(f'[data-imprimer="{quoi}"]')
                pg.wait_for_function(f"window.__partages.length > {avant} || /pas pu|ne laisse/.test(document.querySelector('.impression-etat').textContent)", timeout=120000)
                parts = pg.evaluate("window.__partages")
                if len(parts) <= avant: bilan["echecs"].append((etude, quoi, pg.evaluate("document.querySelector('.impression-etat').textContent"))); continue
                duree.append(time.time() - t)
                chemin = f"{SORTIE}/{etude.replace('/', '_')}-{quoi}.pdf"; open(chemin, "wb").write(base64.b64decode(parts[-1]["b64"]))
                if "No syntax or stream encoding errors" not in subprocess.run(["qpdf", "--check", chemin], capture_output=True, text=True).stdout: bilan["echecs"].append((etude, quoi, "qpdf")); continue
                np, nm, soucis = controler(chemin); pages += np; mots += nm
                if soucis: bilan["soucis"].append((etude, quoi, len(soucis), soucis[:4]))
                else: bilan["ok"] += 1
                pg.evaluate("window.__partages.forEach((x) => { x.b64 = ''; })")
        except Exception as e:
            bilan["echecs"].append((etude, "page", str(e)[:120]))
        if errs: bilan["erreurs"].append((etude, errs[:2]))
        pg.close()
    nav.close()
print("PDF sans souci :", bilan["ok"], "|", pages, "pages,", mots, "mots | durée moyenne", round(sum(duree) / max(1, len(duree)), 2), "s, max", round(max(duree or [0]), 1), "s")
for k in ("echecs", "erreurs", "soucis"):
    print(k.upper(), ":", len(bilan[k]))
    for x in bilan[k][:25]: print("  ", json.dumps(x, ensure_ascii=False)[:420])
