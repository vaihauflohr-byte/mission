# La NKJV sous la Segond : la fonction Supabase « bible » (sous Node) devant un faux API.Bible, puis le panneau et la page.
# Le faux API.Bible parle comme le vrai (blocs para / verse / char, JSON) mais ne dit que la King James (domaine public) et
# des mots inventés : aucun texte de la NKJV ici. Il faut Chrome, Playwright, Node 22 et le site servi en local (port 8765).
import http.server, json, os, re, subprocess, sys, threading, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[2]
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
P_API, P_FN = 8781, 8782
ok = True
def voir(nom, vrai, detail=""):
    global ok
    if not vrai: ok = False
    print(("  ok  " if vrai else "ECHEC ") + nom + (f" — {detail}" if detail and not vrai else ""))

demandes = []
def mot(t, v, livre="PRO", c=14): return {"text": t, "type": "text", "attrs": {"verseId": f"{livre}.{c}.{v}", "verseOrgIds": [f"{livre}.{c}.{v}"]}}
def num(v, livre="PRO", c=14): return {"name": "verse", "type": "tag", "attrs": {"number": str(v), "style": "v", "sid": f"{livre} {c}:{v}"}, "items": [{"text": str(v), "type": "text"}]}
def char(style, t, v, livre="PRO", c=14): return {"name": "char", "type": "tag", "attrs": {"style": style}, "items": [mot(t, v, livre, c)]}
def para(style, *items): return {"name": "para", "type": "tag", "attrs": {"style": style}, "items": list(items)}
def contenu(livre, c):
    n = ["GEN","EXO","LEV","NUM","DEU","JOS","JDG","RUT","1SA","2SA","1KI","2KI","1CH","2CH","EZR","NEH","EST","JOB","PSA","PRO","ECC","SNG","ISA","JER","LAM","EZK","DAN","HOS","JOL","AMO","OBA","JON","MIC","NAM","HAB","ZEP","HAG","ZEC","MAL","MAT","MRK","LUK","JHN","ACT","ROM","1CO","2CO","GAL","EPH","PHP","COL","1TH","2TH","1TI","2TI","TIT","PHM","HEB","JAS","1PE","2PE","1JN","2JN","3JN","JUD","REV"].index(livre) + 1
    kjv = json.loads((R / f"donnees/bible-kjv/{n:02d}.json").read_text(encoding="utf-8"))["chapitres"][c - 1]
    b = [para("s1", {"text": "Un titre à ne pas montrer", "type": "text"})]
    for v, t in enumerate(kjv, 1):
        if livre == "PRO" and v == 12:       # un poème : deux lignes, un mot ajouté en italique, « LORD » en petites capitales
            b.append(para("q1", num(v, livre, c), mot("Une voie ", v, livre, c), char("add", "qui semble", v, livre, c), mot(" droite au ", v, livre, c), char("nd", "Lord", v, livre, c), mot(",", v, livre, c)))
            b.append(para("q2", mot("Mais sa fin.", v, livre, c)))
        elif v % 3 == 1: b.append(para("p", num(v, livre, c), mot(t + " ", v, livre, c)))
        else: b[-1]["items"] += [num(v, livre, c), mot(t + " ", v, livre, c)]
    return b
class Faux(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        demandes.append(self.path)
        if self.headers.get("api-key") != "cle-d-essai": return self.rendre(401, {"message": "unauthorized"})
        m = re.match(r"/v1/bibles/faux-nkjv-01/chapters/([1-3A-Z]{3})\.(\d+)\?(.*)$", self.path)
        if m:
            if "content-type=json" not in m[3] or "include-titles=false" not in m[3]: return self.rendre(400, {})
            if m[1] == "OBA": return self.rendre(429, {"message": "quota"})
            return self.rendre(200, {"data": {"id": f"{m[1]}.{m[2]}", "bibleId": "faux-nkjv-01", "content": contenu(m[1], int(m[2])), "copyright": "x"}, "meta": {"fumsToken": f"jeton-{m[1]}-{m[2]}"}})
        if self.path.startswith("/v1/bibles?"): return self.rendre(200, {"data": [{"id": "autre", "abbreviation": "engKJV", "name": "King James (Authorised) Version"}, {"id": "faux-nkjv-01", "abbreviation": "NKJV", "abbreviationLocal": "NKJV", "name": "New King James Version"}]})
        self.rendre(404, {})
    def rendre(self, statut, o):
        t = json.dumps(o).encode(); self.send_response(statut); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(t))); self.end_headers(); self.wfile.write(t)

def appel(q, origine="http://localhost:8765", port=P_FN):
    r = urllib.request.Request(f"http://localhost:{port}/bible?{q}", headers={"Origin": origine} if origine else {})
    try:
        with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read()), dict(x.headers)
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}"), dict(e.headers)

api = http.server.ThreadingHTTPServer(("localhost", P_API), Faux); threading.Thread(target=api.serve_forever, daemon=True).start()
def fonction(port, **env):
    p = subprocess.Popen(["node", "--no-warnings", "--experimental-strip-types", str(R / "outils/essais/deno_node.mjs"), str(R / "supabase/functions/bible/index.ts"), str(port)],
        env={**os.environ, "API_BIBLE_URL": f"http://localhost:{P_API}/v1", "BIBLE_ORIGINES": "http://localhost:8765", **env}, stdout=subprocess.PIPE, text=True)
    p.stdout.readline(); return p
f1 = fonction(P_FN, API_BIBLE_CLE="cle-d-essai"); f2 = fonction(P_FN + 1); f3 = fonction(P_FN + 2, API_BIBLE_CLE="mauvaise")
try:
    print("1. La fonction")
    s, j, h = appel("c=PRO.14")
    v = j.get("versets", [])
    voir("un chapitre : 35 versets", s == 200 and len(v) == 35 and all(v), f"{s} {len(v)}")
    voir("verset 12 : deux lignes, italique, LORD", len(v) > 11 and v[11] == "\nUne voie \u0001qui semble\u0002 droite au LORD,\nMais sa fin.", repr(v[11]) if len(v) > 11 else "")
    voir("ni titre ni numéro dans le texte", "titre" not in json.dumps(v, ensure_ascii=False) and v[0].startswith("\nEvery wise woman"), repr(v[0])[:60])
    voir("droits et jeton", j.get("droits", "").startswith("New King James Version®, Copyright © 1982, Thomas Nelson") and j.get("jeton") == "jeton-PRO-14")
    h = {k.lower(): x for k, x in h.items()}
    voir("gardé une semaine par le navigateur, pour ce site seulement", h.get("cache-control") == "private, max-age=604800" and h.get("access-control-allow-origin") == "http://localhost:8765", str(h))
    n = len(demandes); appel("c=PRO.14"); voir("relu sans rappeler API.Bible", len(demandes) == n)
    for q, att in (("c=PRO.32", 400), ("c=XXX.1", 400), ("c=PRO.14.12", 400), ("c=", 400), ("c=PRO.0", 400), ("c=constructor", 400)): voir(f"refusé : {q}", appel(q)[0] == att, str(appel(q)))
    voir("un autre site est refusé", appel("c=PRO.14", "https://exemple.org")[0] == 403 and appel("c=PRO.14", "")[0] == 403)
    voir("quota épuisé : 429", appel("c=OBA.1")[:2] == (429, {"erreur": "QUOTA"}), str(appel("c=OBA.1")[:2]))
    voir("sans clé : 503 CLE", appel("c=PRO.14", port=P_FN + 1)[:2] == (503, {"erreur": "CLE"}))
    voir("mauvaise clé : 503 ACCES", appel("c=PRO.14", port=P_FN + 2)[:2] == (503, {"erreur": "ACCES"}))
    voir("la clé n'est dans aucune réponse", "cle-d-essai" not in json.dumps(appel("c=PRO.14")[1]))

    print("2. Le site")
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = nav.new_context(viewport={"width": 375, "height": 812}, locale="fr-FR", device_scale_factor=2, is_mobile=True, has_touch=True)
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"): ctx.route(m, lambda r: r.abort())
        fums = []
        ctx.route("**/pkg.api.bible/**", lambda r: (fums.append(r.request.url), r.fulfill(status=200, content_type="text/javascript", body="window.fumsVu = true;"))[1])
        code = (R / "assets/bible.js").read_text(encoding="utf-8")
        ctx.route("**/assets/bible.js*", lambda r: r.fulfill(status=200, content_type="text/javascript", body=re.sub(r'const NKJV_FONCTION = "[^"]*";', f'const NKJV_FONCTION = "http://localhost:{P_FN}/bible";', code)))
        ctx.add_init_script("try { localStorage.setItem('mission.stats.non', '1'); if (!localStorage.getItem('mission.lecture.fond')) localStorage.setItem('mission.lecture.fond', 'sombre'); } catch (e) {}")
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); js = pg.evaluate
        pg.goto(B + "#/lire/prendre-vie/01-une-nouvelle-relation-avec-jesus"); pg.wait_for_timeout(1200)
        js("(() => { const a = [...document.querySelectorAll('a.ref')].find((x) => /Proverbs(%20|\\+)14(%3A|:)12/.test(x.href)); a.scrollIntoView({ block: 'center' }); a.click(); })()"); pg.wait_for_timeout(900)
        bloc = "#panneau-bible .bible-nkjv-texte"
        voir("le bouton NKJV est là, la NKJV n'est pas ouverte d'office", js("(() => { const b = document.querySelector('#panneau-bible .bible-nkjv'); return b.tagName + b.getAttribute('aria-pressed') + b.hidden; })()") == "BUTTONfalsefalse" and not js(f"!!document.querySelector('{bloc}')") and not fums)
        pg.click("#panneau-bible .bible-nkjv"); pg.wait_for_timeout(900)
        t = js(f"(document.querySelector('{bloc}') || {{}}).innerText || ''")
        voir("le verset en NKJV sous la Segond", "Une voie qui semble droite au LORD,\nMais sa fin." in t, t[:200])
        voir("le mot ajouté est en italique", js(f"(document.querySelector('{bloc} i') || {{}}).textContent") == "qui semble")
        voir("la mention de l'éditeur et les liens", "Copyright © 1982, Thomas Nelson" in t and js(f"[...document.querySelectorAll('{bloc} .bible-droits a')].map((a) => a.getAttribute('href')).join()") == "droits.html,https://api.bible")
        voir("le passage est déclaré (FUMS)", len(fums) == 1 and js("JSON.stringify([...window.fumsData].map((x) => [...x]))") == '[["trackView",["jeton-PRO-14"]]]', js("JSON.stringify([...(window.fumsData || [])].map((x) => [...x]))"))
        pg.click("#panneau-bible .bible-kjv"); pg.wait_for_timeout(700)
        voir("King James et NKJV ensemble", js("[...document.querySelectorAll('#panneau-bible .bible-version-en')].map((x) => x.textContent).join('|')") == "King James Version (anglais)|New King James Version (anglais)")
        js("document.querySelector('#panneau-bible .bible-corps').scrollTop = 0"); pg.screenshot(path="/tmp/nkjv-panneau.png")
        pg.click("#panneau-bible .bible-kjv"); pg.wait_for_timeout(300)
        voir("rien ne déborde", not js("document.documentElement.scrollWidth > innerWidth"))
        pg.goto(B + "#/bible/jean/3/16-18"); pg.wait_for_timeout(1200)
        voir("page La Bible : le chapitre en NKJV (le choix est retenu)", js("document.querySelectorAll('.bible-chapitre .bible-nkjv-texte .bible-v-en').length") == 36 and js("document.querySelectorAll('.bible-chapitre .bible-v').length") == 36, js("document.querySelectorAll('.bible-chapitre .bible-nkjv-texte .bible-v-en').length"))
        pg.click(".bible-reglages .bible-nkjv"); pg.wait_for_timeout(300)
        voir("un toucher la retire", js("!document.querySelector('.bible-nkjv-texte')"))
        pg.click(".bible-reglages .bible-nkjv"); pg.wait_for_timeout(500)
        pg.goto(B + "#/bible/abdias/1"); pg.wait_for_timeout(1200)
        voir("quota épuisé : le lien vers BibleGateway à la place", js("(document.querySelector('.bible-nkjv-texte a') || {}).href || ''").startswith("https://www.biblegateway.com/passage/?search=Obadiah%201&version=NKJV"), js("(document.querySelector('.bible-nkjv-texte') || {}).innerText"))
        pg.goto(B + "#/bible/jean/15"); pg.wait_for_timeout(900)
        voir("listes et passages d'un chapitre à l'autre", js("""(async () => { const d = document.createElement('div'); document.body.append(d); const r = [];
            for (const p of ['John 15:1-3,7', 'Exodus 4:29-5,2', 'Genesis 1']) { const s = Bible.analyser(p); await Bible.montrerNkjv(d, s); r.push(d.querySelectorAll('.bible-v-en').length); } d.remove(); return r.join(); })()""") == "4,5,31")
        voir("aucune erreur de script", not errs, str(errs[:2]))
        nav.close()
finally:
    for f in (f1, f2, f3): f.terminate()
    api.shutdown()
print("TOUT EST BON" if ok else "IL Y A DES ECHECS")
sys.exit(0 if ok else 1)
