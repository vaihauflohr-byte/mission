# Appli installée sur iPhone (simulée) : chaque mise en page doit donner un PDF, remis à la feuille de partage.
import json, sys, base64, subprocess, os, time
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
SORTIE = "/tmp/mission-impression"; os.makedirs(SORTIE, exist_ok=True)
FAUX = """
window.__sansImpression = true; window.__partages = []; window.__refuser = 0; window.__imprime = 0;
window.print = () => { window.__imprime += 1; };
navigator.canShare = (d) => !!(d && d.files && d.files.length);
navigator.share = async (d) => {
  if (window.__refuser > 0) { window.__refuser -= 1; const e = new Error('geste'); e.name = 'NotAllowedError'; throw e; }
  const f = d.files[0]; const o = new Uint8Array(await f.arrayBuffer()); let s = ''; for (let i = 0; i < o.length; i += 8192) s += String.fromCharCode.apply(null, o.subarray(i, i + 8192));
  window.__partages.push({ nom: f.name, type: f.type, octets: f.size, b64: btoa(s) });
};
try { localStorage.setItem('mission.stats.non', '1'); } catch (e) {}
"""
def ecrire(part, nom):
    chemin = f"{SORTIE}/{nom}.pdf"
    open(chemin, "wb").write(base64.b64decode(part["b64"]))
    verif = subprocess.run(["qpdf", "--check", chemin], capture_output=True, text=True)
    pages = subprocess.run(["pdfinfo", chemin], capture_output=True, text=True).stdout
    np = [l for l in pages.split("\n") if l.startswith("Pages")]
    taille = [l for l in pages.split("\n") if l.startswith("Page size")]
    ok = "No syntax or stream encoding errors" in verif.stdout
    print(f"   → {part['nom']} | {part['octets']//1024} ko | {np[0].split()[-1] if np else '?'} pages | {taille[0].split(':')[1].strip() if taille else ''} | qpdf : {'correct' if ok else (verif.stdout + verif.stderr)[:300]}")
    return chemin
if __name__ == "__main__":
    etude = sys.argv[1] if len(sys.argv) > 1 else "vivre-avec-jesus/01-il-revient"
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = nav.new_context(viewport={"width": 375, "height": 812}, locale="fr-FR")
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        ctx.add_init_script(FAUX)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.on("console", lambda m: errs.append("console: " + m.text[:300]) if m.type == "error" and "ERR_FAILED" not in m.text and "net::" not in m.text else None)
        pg.goto(B + "#/lire/" + etude); pg.wait_for_selector('[data-ouvrir="imprimer"]'); pg.wait_for_timeout(1500)
        # quelques réponses écrites, pour « avec mes réponses »
        pg.evaluate("""() => { const t = [...document.querySelectorAll('.lecture-texte textarea')]; t.slice(0, 3).forEach((x, i) => { x.value = ['Il reviendra comme il est parti : visiblement, sur les nuées.', 'Tout œil le verra — même ceux qui l’ont percé.', 'Être prêt, veiller et prier ; « je reviendrai » (Jean 14:3).'][i]; x.dispatchEvent(new Event('input', { bubbles: true })); }); }""")
        pg.click('[data-ouvrir="imprimer"]'); pg.wait_for_timeout(800)
        print("choix :", pg.evaluate("[...document.querySelectorAll('#panneau-imprimer .lecture-action')].filter(b => !b.hidden).map(b => b.querySelector('span').firstChild.textContent.trim())"))
        for quoi, nom in (("lecture", "reponses"), ("livret", "lignes-a4"), ("livret-a5", "livret-a5")):
            avant = pg.evaluate("window.__partages.length"); t = time.time()
            pg.click(f'[data-imprimer="{quoi}"]')
            pg.wait_for_function(f"window.__partages.length > {avant} || /pas pu|ne laisse/.test(document.querySelector('.impression-etat').textContent)", timeout=60000)
            parts = pg.evaluate("window.__partages")
            print(f"{quoi} : {round(time.time() - t, 1)} s | état : {pg.evaluate('(() => { const e = document.querySelector(\".impression-etat\"); return e.hidden ? \"(caché)\" : e.textContent; })()')}")
            if len(parts) > avant: ecrire(parts[-1], etude.replace("/", "_") + "-" + nom)
        print("restes dans la page :", pg.evaluate("({ cadres: document.querySelectorAll('iframe').length, livret: !!document.getElementById('impression-livret'), classes: document.body.className })"), "| window.print :", pg.evaluate("window.__imprime"))
        print("erreurs :", errs or "aucune")
        nav.close()
