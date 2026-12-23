# Essai du mode lecture : quiz, cases qui grandissent, surlignages d'une étude reprise, carnet, mise en page sans mots perdus.
# Il faut Chrome, Playwright (Python) et le site servi en local : python3 -m http.server 8765 à la racine du dépôt.
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
B = os.environ.get("MISSION_ESSAI", "http://localhost:8765/")
RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
soucis = []
def verifier(quoi, ok, detail=""):
    print(("  ok  " if ok else "ÉCHEC ") + quoi + (f" : {detail}" if detail != "" else ""))
    if not ok: soucis.append(quoi)
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = nav.new_context(viewport={"width": 390, "height": 844}, locale="fr-FR", timezone_id="Pacific/Tahiti", has_touch=True, is_mobile=True)
    for m in ("**/script.google.com/**", "**/*.supabase.co/**", "**/accounts.google.com/**"): ctx.route(m, lambda r: r.abort())
    ctx.add_init_script("try { localStorage.setItem('mission.stats.non','1'); localStorage.setItem('mission.lecture.parties','non'); } catch(e){}")
    pg = ctx.new_page(); erreurs = []; pg.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
    def lire(d):
        pg.goto("about:blank"); pg.goto(B + "#/lire/" + d); pg.wait_for_selector(".lecture-texte > *:nth-child(4)"); pg.wait_for_timeout(500)

    print("Quiz"); q = "disciple-incroyable/02-quiz-de-la-semaine"; lire(q)
    coches = lambda k: pg.evaluate("(k) => [...document.querySelectorAll('.lec-quiz')[k].querySelectorAll('input')].map((x, i) => x.checked ? 'abcdefgh'[i] : '').join('')", k)
    choisir = lambda k, i: pg.locator(".lec-quiz").nth(k).locator("label").nth(i).tap()
    choisir(0, 0); choisir(0, 1); verifier("une seule réponse : la seconde remplace la première", coches(0) == "b", coches(0))
    choisir(1, 0); choisir(1, 2); choisir(1, 3); verifier("deux réponses demandées : la troisième remplace la plus ancienne", coches(1) == "cd", coches(1))
    choisir(0, 1); verifier("un second appui retire le choix", coches(0) == "", coches(0))
    lire(q); verifier("les choix sont gardés", coches(1) == "cd", coches(1))

    print("Cases de réponse"); d = "quete-certitude/a-qui-est-jesus"; lire(d)
    t = pg.locator(".lec-lignes textarea").first; h0 = t.evaluate("(x) => x.offsetHeight")
    t.fill("Jésus était fatigué du chemin, il s'est assis au bord du puits, comme n'importe quel homme après une longue marche sous le soleil."); h1 = t.evaluate("(x) => x.offsetHeight")
    verifier("la case grandit avec le texte", h1 > h0 + 20 and t.evaluate("(x) => x.scrollHeight <= x.clientHeight + 2"), f"{h0} → {h1}")
    lire(d); verifier("elle est à la bonne taille au retour", abs(pg.locator(".lec-lignes textarea").first.evaluate("(x) => x.offsetHeight") - h1) <= 4)
    pg.evaluate("(d) => localStorage.setItem(`mission.rep.${d}.q99`, 'Une réponse dont la question a été reprise.')", d)

    print("Leçon refaite : les anciennes réponses restent sous leur question")
    # un blanc devenu une case (b4, b5), la case d'un guide de l'animateur numérotée par son rang (ql5), une ancienne case sans équivalent
    e1, e2 = "enfants/12-l-education-de-l-enfant-participant", "enfants/03-les-premiers-pas-amour-et-confiance-reponses"
    pg.evaluate("""([a, b]) => { localStorage.setItem(`mission.rep.${a}.b4`, 'mentales'); localStorage.setItem(`mission.rep.${a}.b5`, 'spirituelles'); localStorage.setItem(`mission.rep.${b}.ql5`, 'en les écoutant'); }""", [e1, e2])
    sous = lambda t: pg.evaluate("(t) => { const z = [...document.querySelectorAll('.lec-q textarea')].find((x) => x.value === t); return z ? z.closest('.lec-q').textContent.replace(/\\s+/g, ' ') : ''; }", t)
    lire(e1); verifier("deux blancs devenus des cases", "deux composantes" in sous("mentales") and "deux composantes" in sous("spirituelles"))
    verifier("la réponse a pris son nouveau numéro", pg.evaluate("(d) => localStorage.getItem(`mission.rep.${d}.qb4`) === 'mentales' && localStorage.getItem(`mission.rep.${d}.b4`) === null", e1))
    lire(e2); verifier("la case du guide de l'animateur", "témoigner notre AMOUR" in sous("en les écoutant"))
    sans = pg.evaluate("document.querySelectorAll('.lecture-texte [data-avant]').length"); vus = pg.evaluate("document.querySelectorAll('.lecture-texte [data-avant] textarea').length")
    verifier("les anciennes cases vides ne se montrent pas", sans == 0 or vus <= sans, f"{sans} questions, {vus} cases")

    print("Surlignages")
    # un passage surligné dans la version précédente de l'étude : son bloc n'a plus le même numéro
    d2 = "daniel/02-daniel-2-1re-partie"; lire(d2)
    mot = "Vous souvenez-vous" if False else pg.evaluate("""() => { const l = [...document.querySelectorAll('.lecture-texte p')].filter((x) => x.textContent.length > 120 && !x.querySelector('*')); return l[Math.floor(l.length / 2)].textContent.trim().split(/\\s+/).slice(3, 9).join(' ').replace(/[\\s:;?!.,«»]+$/, ''); }""")
    pg.evaluate("([d, t]) => localStorage.setItem(`mission.surl.${d}`, JSON.stringify([{ id: 'x', g: 'g1', b: 3, d: 5, f: 5 + t.length, t, c: 'vert', n: 'ma note', date: '2026-12-01' }]))", [d2, mot])
    lire(d2); r = pg.evaluate("[...document.querySelectorAll('mark.surl')].map((m) => m.textContent).join('')")
    verifier("un passage dont le bloc a bougé est retrouvé", re.sub(r"\s", "", r) == re.sub(r"\s", "", mot), r)
    s = json.loads(pg.evaluate("(d) => localStorage.getItem(`mission.surl.${d}`)", d2)); verifier("sa nouvelle place est notée", s[0]["b"] != 3 and s[0]["n"] == "ma note", s[0]["b"])

    print("Carnet"); pg.goto(B + "#/carnet"); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelectorAll('.page-carnet details').forEach((x) => { x.open = true; })"); pg.wait_for_timeout(900)
    c = pg.evaluate("document.querySelector('.page-carnet').innerText")
    verifier("la ligne remplie donne sa question et son intitulé", "Comment savons-nous que Jésus était vraiment homme" in c and "Jean 4:6" in c)
    verifier("une réponse dont la question a changé reste lisible", "Une réponse dont la question a été reprise." in c)

    print("Un livre lu en parties")
    ctx2 = nav.new_context(viewport={"width": 390, "height": 844}, locale="fr-FR", timezone_id="Pacific/Tahiti")
    for m in ("**/script.google.com/**", "**/*.supabase.co/**", "**/accounts.google.com/**"): ctx2.route(m, lambda r: r.abort())
    ctx2.add_init_script("try { localStorage.setItem('mission.stats.non','1'); } catch(e){}")
    p2 = ctx2.new_page(); p2.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
    p2.goto(B + "#/lire/trinite/16-defendre-la-divinite-vance-ferrell"); p2.wait_for_selector(".parties-bas [data-parties=suite]"); p2.wait_for_timeout(400)
    p2.click(".parties-bas [data-parties=suite]"); p2.wait_for_timeout(400)
    haut = p2.evaluate("document.querySelector('.parties-haut').getBoundingClientRect().top - document.querySelector('.lecture-defile').getBoundingClientRect().top")
    verifier("la suite s'ouvre sur « Partie 2 », sans repasser par l'image", 0 <= haut <= 40, round(haut))
    verifier("elle rappelle le chapitre en cours", p2.evaluate("(document.querySelector('.parties-chapitre') || {}).textContent") == "1. Au commencement")
    p2.click('[data-ouvrir="sommaire"]'); p2.wait_for_timeout(300); p2.click('.sommaire-lecture li:nth-child(8) button'); p2.wait_for_timeout(500)
    verifier("un chapitre du sommaire ouvre sa partie", p2.evaluate("(() => { const h = [...document.querySelectorAll('.lecture-texte > :not(.hors-partie)')][0]; return h.matches('h2.lec-chapitre') && h.textContent.startsWith('8.'); })()"))
    ctx2.close()

    print("Mise en page : aucun signe ajouté ni perdu")
    ecarts = airs = colles = 0
    docs = json.loads(re.search(r"\{.*\}", open(os.path.join(RACINE, "donnees", "lecture.js"), encoding="utf-8").read(), re.S).group(0))
    for f in list(docs)[::23]:
        lire(f)
        a = pg.evaluate("""async (f) => { const z = document.querySelector('.lecture-texte'); const c = z.cloneNode(true); c.querySelectorAll('textarea, .parties, .lec-ajout').forEach((x) => x.remove());
          const e = document.createElement('div'); e.innerHTML = await (await fetch('lecture/' + f + '.html')).text(); e.querySelectorAll('textarea').forEach((x) => x.remove());
          const n = (x) => x.textContent.replace(/\\s+/g, ' ').trim(); return [n(c) === n(e), z.querySelectorAll('.lec-souffle').length, z.querySelectorAll('.insecable .ref').length]; }""", f)
        ecarts += not a[0]; airs += a[1]; colles += a[2]
    verifier("texte affiché = texte du fichier", ecarts == 0, f"{len(list(docs)[::23])} études, {airs} respirations, {colles} références attachées à leur parenthèse")
    verifier("aucune erreur de script", not erreurs, erreurs[:2])
    nav.close()
print("ERREURS :", soucis or "aucune")
