# Essai « sans réseau » : l'application garde tout d'avance, puis le serveur est arrêté et tout doit encore s'ouvrir.
# Il faut Chrome et Playwright (Python). L'essai lance lui-même son serveur (outils/essais/serveur.py), puis l'arrête.
#   python3 outils/essais/sans_reseau.py            tout l'essai (une série lourde comprise : 185 Mo lus en local)
#   python3 outils/essais/sans_reseau.py --vite     sans la série lourde
#   MISSION_PANNES=0.02 python3 outils/essais/sans_reseau.py --vite     avec un réseau capricieux (2 % des demandes coupées) :
#       la garde doit quand même aller au bout du premier coup (le point 2, qui compte les demandes, peut alors en voir une de plus)
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("MISSION_PORT", "8767"))
B = f"http://localhost:{PORT}/"
VITE = "--vite" in sys.argv
soucis = []


def note(ok, quoi, detail=""):
    print(("  bon   " if ok else "  SOUCI ") + quoi + (f" — {detail}" if detail else ""))
    if not ok:
        soucis.append(quoi)


class Serveur:
    def __init__(self):
        self.p = None

    def lancer(self, debit=0):
        # debit (Mo par seconde) : frein sur les documents, pour avoir le temps d'arrêter un téléchargement
        self.p = subprocess.Popen([sys.executable, str(RACINE / "outils/essais/serveur.py"), str(PORT)],
                                  env={**os.environ, "MISSION_DEBIT": str(debit)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.8)

    def arreter(self):
        if self.p:
            self.p.terminate()
            self.p.wait()
            self.p = None


def catalogue():
    """Les documents du site, lus dans donnees/ avec Node (les fichiers sont du JavaScript)."""
    code = """
      global.window = {}; require('./donnees/bibliotheque.js'); require('./donnees/lecture.js');
      const B = window.BIBLIO, T = window.LECTURE;
      const docs = (s) => [...s.lecons.flatMap((l) => [...l.docs, ...(l.jours || []).flatMap((j) => j.docs)]), ...s.ressources].filter((d) => d.f);
      console.log(JSON.stringify({ textes: Object.keys(T), series: B.series.map((s) => ({ id: s.id, titre: s.titre,
        sans: [...new Map(docs(s).filter((d) => !(d.f in T)).map((d) => [d.f, { f: d.f, o: d.o, p: d.p }])).values()] })) }));
    """
    return json.loads(subprocess.run(["node", "-e", code], cwd=RACINE, capture_output=True, text=True, check=True).stdout)


ETAT = """async () => {
  const noms = await caches.keys(), n = {};
  for (const nom of noms) {
    const cles = (await (await caches.open(nom)).keys()).map((r) => new URL(r.url).pathname);
    n[nom] = { tout: cles.length, textes: cles.filter((c) => /\\/lecture\\/.*\\.html$/.test(c)).length,
      bible: cles.filter((c) => c.includes('/donnees/bible/')).length, vignettes: cles.filter((c) => c.includes('/assets/images/p/')).length,
      documents: cles.filter((c) => c.includes('/documents/')).length, lecteur: cles.filter((c) => c.includes('/lecteur/')).length };
  }
  return n;
}"""


def ouvrir_etude(pg, f, attente=20000):
    """Ouvre une étude en mode lecture ; rend le nombre de signes affichés (0 : rien)."""
    pg.goto(B + "#/lire/" + f)
    try:
        # le lien vers l'original dit de quelle étude il s'agit : la page change en fondu, l'ancienne reste là un instant
        pg.wait_for_function("(f) => { const a = document.querySelector('.lecture-texte'); return a && document.querySelector(`.lecture a[href=\"#/original/${f}\"]`) && a.innerText.trim().length > 200; }", arg=f, timeout=attente)
    except Exception:  # noqa: BLE001
        pass
    return pg.evaluate("() => { const a = document.querySelector('.lecture article, article.lecture-texte, .lecture-texte'); return a ? a.innerText.trim().length : 0; }"), \
        pg.evaluate("() => /Pas de réseau/.test(document.body.innerText)")


def ouvrir_pdf(pg, f, pages, attente=40000):
    """Ouvre un document dans le lecteur PDF ; rend (pages annoncées, première page dessinée, message d'échec)."""
    pg.goto(B + "#/lire/" + f)
    try:
        pg.wait_for_function("() => document.querySelector('.lecteur-echec') || (document.querySelector('.pdfViewer .page canvas') && document.querySelectorAll('.pdfViewer .page').length > 0)", timeout=attente)
    except Exception:  # noqa: BLE001
        pass
    pg.wait_for_timeout(600)
    return pg.evaluate("""() => ({ pages: document.querySelectorAll('.pdfViewer .page').length,
      dessin: (() => { const c = document.querySelector('.pdfViewer .page canvas'); return !!c && c.width > 50; })(),
      echec: (document.querySelector('.lecteur-echec') || {}).innerText || '' })""")


def main():
    cat = catalogue()
    textes = cat["textes"]
    lourdes = [s for s in cat["series"] if sum(d["o"] for d in s["sans"]) > 12e6]
    petits = [d for s in cat["series"] if s not in lourdes for d in s["sans"]]
    serveur = Serveur()
    serveur.lancer()
    try:
        essai(serveur, textes, lourdes, petits)
    finally:
        serveur.arreter()
    print("SOUCIS :", soucis or "aucun")
    sys.exit(1 if soucis else 0)


def essai(serveur, textes, lourdes, petits):
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--disable-background-networking"])
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, locale="fr-FR", device_scale_factor=3)
        for m in ("**/script.google.com/**", "**/*.supabase.co/**"):
            ctx.route(m, lambda r: r.abort())
        # navigator.standalone : comme l'application installée, où la garde commence dès l'ouverture (45 s dans un navigateur)
        ctx.add_init_script("window.__sw = true; try { localStorage.setItem('mission.stats.non', '1'); Object.defineProperty(navigator, 'standalone', { value: true }); } catch (e) {}")
        pg = ctx.new_page()
        erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
        demandes = []
        pg.on("request", lambda r: demandes.append(r.url))

        print("1. Première visite, avec du réseau : tout se garde")
        pg.goto(B + "#/application")
        pg.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.controller", timeout=30000)
        debut = time.time()
        vus = set()
        # la garde part d'elle-même (6 s après l'ouverture, ou 3 s après l'arrivée du service)
        while time.time() - debut < 240:
            t = pg.evaluate("() => (document.querySelector('[data-garde-detail]') || {}).textContent || ''")
            vus.add(t.split(":")[0][:24])
            if t.startswith("Tout est gardé"):
                break
            pg.wait_for_timeout(250)
        duree = time.time() - debut
        note(t.startswith("Tout est gardé"), "la garde va au bout d'elle-même", f"{duree:.0f} s ; états vus : {sorted(vus)}")
        note(not any(v.startswith("Tout n’a pas pu") for v in vus), "du premier coup, sans passer par « tout n'a pas pu être gardé »")
        note(any(v.startswith("Préparation") for v in vus), "l'avancement s'affiche pendant la garde")
        e = pg.evaluate(ETAT)
        c = e.get("mission-contenu", {})
        note(c.get("textes") == len(textes), "tous les textes sont gardés", f"{c.get('textes')} sur {len(textes)}")
        note(c.get("bible") == 66, "la Bible est gardée", f"{c.get('bible')} livres")
        note(c.get("vignettes", 0) > 300, "les vignettes sont gardées", str(c.get("vignettes")))
        note(c.get("documents") == len(petits), "les documents courts sans mode lecture sont gardés", f"{c.get('documents')} sur {len(petits)}")
        note(c.get("lecteur", 0) >= 20, "le lecteur PDF est gardé", f"{c.get('lecteur')} fichiers")
        note(pg.evaluate("() => localStorage.getItem('mission.lecture.gardee')") not in (None, ""), "la marque « tout est gardé » est posée")
        note(pg.evaluate("() => document.querySelector('[data-garde-lancer]').hidden"), "le bouton « Tout garder maintenant » disparaît une fois fini")
        pg.goto(B + "#/")
        pg.wait_for_timeout(500)
        note("se lisent sans réseau" in pg.evaluate("() => (document.querySelector('[data-garde]') || {}).innerText || ''"), "l'accueil le dit")
        pg.goto(B + "#/serie/vivre-avec-jesus")
        pg.wait_for_timeout(500)
        note("Lisible sans réseau" in pg.evaluate("() => (document.querySelector('.serie-hors-ligne') || {}).innerText || ''"), "une série légère affiche « Lisible sans réseau »")

        print("2. Rien n'est redemandé quand tout est déjà gardé ; un seul texte manquant : lui seul")
        pg.evaluate("""async () => {
          const c = await caches.open('mission-contenu');
          const k = (await c.keys()).find((r) => /\\/lecture\\/daniel\\/.*\\.html/.test(r.url));
          await c.delete(k); localStorage.setItem('mission.lecture.gardee', '2.0');
        }""")
        demandes.clear()
        pg.goto(B + "#/application")
        pg.reload()
        pg.wait_for_function("() => /Tout est gardé/.test((document.querySelector('[data-garde-detail]') || {}).textContent || '')", timeout=120000)
        lus = [u for u in demandes if "/lecture/" in u and ".html" in u]
        # les images de la page elle-même (la photo en tête) ne comptent pas : le service les rend de sa réserve
        page = set(pg.evaluate("() => [...document.images].map((i) => i.currentSrc || i.src)"))
        autres = [u for u in demandes if u not in page and any(x in u for x in ("/donnees/bible/", "/assets/images/", "/documents/", "/lecteur/"))]
        note(len(lus) == 1, "seul le texte manquant est redemandé", f"{len(lus)} texte(s), {len(autres)} autre(s) fichier(s)")
        note(len(autres) == 0, "ni image, ni Bible, ni document redemandés", ", ".join(u.split("/", 3)[-1] for u in autres[:4]))
        # un PDF refait garde son adresse : c'est son poids (donnees/bibliotheque.js) qui dit que la copie gardée est ancienne
        d = petits[-1]
        adresse = f"documents/{d['f']}.pdf"
        POIDS = "async (u) => { const r = await caches.match(u); return r ? (await r.arrayBuffer()).byteLength : 0; }"
        pg.evaluate("""async (u) => {
          const c = await caches.open('mission-contenu');
          await c.put(u, new Response(new Blob([new Uint8Array(1234)], { type: 'application/pdf' }), { headers: { 'Content-Type': 'application/pdf', 'Content-Length': '1234' } }));
          localStorage.setItem('mission.lecture.gardee', '2.0');
        }""", adresse)
        serveur.arreter()
        pg.goto(B + "#/application")
        pg.reload()
        pg.wait_for_function("() => /Tout n’a pas pu/.test((document.querySelector('[data-garde-detail]') || {}).textContent || '')", timeout=120000)
        note(pg.evaluate(POIDS, adresse) == 1234, "un document refait, serveur injoignable : l'ancienne copie reste")
        serveur.lancer()
        demandes.clear()
        pg.reload()
        pg.wait_for_function("() => /Tout est gardé/.test((document.querySelector('[data-garde-detail]') || {}).textContent || '')", timeout=120000)
        poids = pg.evaluate(POIDS, adresse)
        note(poids == d["o"], "avec du réseau, la nouvelle remplace l'ancienne", f"{d['f']} : {poids} octets, {d['o']} attendus")
        note(sum("/documents/" in u for u in demandes) == 1, "et lui seul est redemandé")

        if lourdes:
            # avec du réseau, un document non gardé traverse le service tel quel, morceaux compris (comme chez l'hébergeur)
            d = lourdes[0]["sans"][2]
            morceaux = []
            pg.on("request", lambda r: morceaux.append(r.url) if "/documents/" in r.url and r.headers.get("range") else None)
            x = ouvrir_pdf(pg, d["f"], d.get("p"))
            note(x["dessin"] and x["pages"] == d.get("p"), "avec du réseau, une présentation non gardée s'ouvre à travers le service", f"{x['pages']} pages, {len(morceaux)} morceaux demandés")
            e = pg.evaluate(ETAT)
            note(sum(v.get("documents", 0) for v in e.values()) == len(petits), "elle n'est pas gardée pour autant (trop lourde)")

        print("3. Serveur arrêté (le téléphone se croit encore en ligne) : tout s'ouvre")
        serveur.arreter()
        pg.goto(B + "#/")
        pg.reload()
        pg.wait_for_timeout(1500)
        note(pg.evaluate("() => !!document.querySelector('.couv-jour .jour-idee')"), "l'accueil s'ouvre")
        haut = pg.evaluate("() => document.documentElement.scrollHeight")
        for y in range(0, haut, 500):
            pg.evaluate(f"window.scrollTo(0, {y})")
            pg.wait_for_timeout(150)
        pg.wait_for_timeout(2500)
        # une image pas encore demandée (hors de l'écran, dans l'étagère des shorts) n'est pas un échec : seules comptent celles qui ont manqué
        images = pg.evaluate("""() => [...document.querySelectorAll('#contenu img')].map((i) => i.style.visibility === 'hidden' || (i.complete && i.naturalWidth === 0) ? 'absente'
          : i.complete ? 'affichée' : 'en attente')""")
        note(images.count("affichée") > 15 and "absente" not in images, "aucune image de l'accueil ne manque (études et shorts)",
             f"{images.count('affichée')} affichées, {images.count('en attente')} hors de l'écran, {images.count('absente')} absentes")
        fond = pg.evaluate("""() => { const i = document.querySelector('.couv-jour img');
          return !i ? 'sans photo' : i.complete && i.naturalWidth ? 'affichée : ' + (i.currentSrc || i.src).split('/assets/')[1] + ', ' + i.naturalWidth + ' px' : 'ABSENTE : ' + i.src; }""")
        note(not fond.startswith("ABSENTE"), "l'étude du jour a sa photo", fond[:90])
        pg.goto(B + "#/shorts")
        pg.wait_for_timeout(3000)
        # la grande image si elle a déjà été vue, sinon la vignette : dans les deux cas elle doit s'afficher
        fonds = pg.evaluate("""() => Promise.all([...document.querySelectorAll('.short-fond[data-img]')].map((f) => f.style.backgroundImage.slice(5, -2)).filter(Boolean)
          .map((u) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(true); i.onerror = () => ok(false); i.src = u; })))""")
        note(len(fonds) > 0 and all(fonds), "les shorts montrent leur image ou leur vignette", f"{len(fonds)} fonds posés, {fonds.count(False)} manquants")
        # écran large et très net : le navigateur demande la grande image de chaque vignette, qui n'est pas gardée ; la vignette la remplace
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(B + "#/niveau/grandir")
        pg.reload()
        haut = pg.evaluate("() => document.documentElement.scrollHeight")
        for y in range(0, haut, 600):
            pg.evaluate(f"window.scrollTo(0, {y})")
            pg.wait_for_timeout(150)
        pg.wait_for_timeout(2500)
        images = pg.evaluate("""() => [...document.querySelectorAll('#contenu img')].map((i) => (i.style.visibility === 'hidden' || (i.complete && i.naturalWidth === 0) ? 'absente'
          : i.complete ? 'affichée' : 'en attente') + (i.dataset.essais ? ' (repli)' : ''))""")
        note(len(images) > 3 and not any(i.startswith("absente") for i in images), "sur un écran large, la vignette remplace la grande image qui manque",
             f"{sum(i.startswith('affichée') for i in images)} affichées dont {sum('repli' in i for i in images)} par repli, {sum(i.startswith('absente') for i in images)} absentes")
        pg.set_viewport_size({"width": 390, "height": 844})
        random.seed(7)
        echantillon = sorted(set([t for t in textes if "/01-" in t][:26] + random.sample(textes, 40)))
        rates = []
        for f in echantillon:
            signes, message = ouvrir_etude(pg, f, 8000)
            if signes < 200 or message:
                rates.append(f)
        note(not rates, f"{len(echantillon)} études prises dans toutes les séries s'ouvrent", ", ".join(rates[:5]))
        ouvrir_etude(pg, "vivre-avec-jesus/01-il-revient")
        pg.wait_for_timeout(2000)
        entete = pg.evaluate("() => { const i = document.querySelector('.lecture img'); return i ? (i.complete && i.naturalWidth > 0) : null; }")
        note(entete in (True, None), "la photo de l'étude s'affiche (la vignette remplace la grande image)", str(entete))
        for d in petits:
            x = ouvrir_pdf(pg, d["f"], d.get("p"))
            note(x["dessin"] and (not d.get("p") or x["pages"] == d["p"]), f"document sans mode lecture : {d['f']}", f"{x['pages']} pages{' ; ' + x['echec'][:60] if x['echec'] else ''}")
        pg.goto(B + "#/bible/jean/3/16")
        pg.wait_for_timeout(1200)
        note(pg.evaluate("() => document.querySelectorAll('.bible-v').length") == 36, "la Bible s'ouvre (Jean 3)")
        pg.goto(B + "#/bible/apocalypse/22")
        pg.wait_for_timeout(1200)
        note(pg.evaluate("() => document.querySelectorAll('.bible-v').length") == 21, "la Bible s'ouvre (Apocalypse 22)")
        pg.goto(B + "#/chercher/sanctuaire")
        pg.wait_for_timeout(2500)
        note(pg.evaluate("() => document.querySelectorAll('#contenu a[href^=\"#/lire/\"]').length") > 3, "la recherche dans le texte marche")
        pg.goto(B + "#/shorts")
        pg.wait_for_timeout(1200)
        note(pg.evaluate("() => document.body.innerText.length") > 200, "les shorts s'ouvrent")
        if lourdes:
            d = lourdes[0]["sans"][1]
            x = ouvrir_pdf(pg, d["f"], d.get("p"), 15000)
            note("n’est pas gardé" in x["echec"] and "Voir la série" in x["echec"], "une présentation lourde non gardée le dit clairement", x["echec"][:90].replace("\n", " "))
        f_avec = "vivre-avec-jesus/01-il-revient"
        pg.goto(B + "#/original/" + f_avec)
        try:
            pg.wait_for_selector(".lecteur-echec", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
        t = pg.evaluate("() => (document.querySelector('.lecteur-echec') || {}).innerText || ''")
        note("Lire l’étude" in t, "le PDF d'origine d'une étude renvoie vers son texte", t[:80].replace("\n", " "))

        print("4. Réseau coupé pour de bon (le téléphone le sait)")
        ctx.set_offline(True)
        pg.goto(B + "#/application")
        pg.reload()
        pg.wait_for_timeout(1200)
        note("Tout est gardé" in pg.evaluate("() => (document.querySelector('[data-garde-detail]') || {}).textContent || ''"), "la page L'application le confirme")
        signes, message = ouvrir_etude(pg, "sept-eglises/" + [t for t in textes if t.startswith("sept-eglises/")][0].split("/")[1], 8000)
        note(signes > 200 and not message, "une étude s'ouvre")
        ctx.set_offline(False)

        if lourdes and not VITE:
            s = lourdes[0]
            print(f"5. Une série lourde à la demande : {s['titre']} ({len(s['sans'])} documents, {sum(d['o'] for d in s['sans']) / 1e6:.0f} Mo)")
            serveur.lancer(debit=15)      # 15 Mo par seconde : le temps de voir l'avancement et d'arrêter
            pg.goto(B + "#/serie/" + s["id"])
            pg.wait_for_timeout(800)
            bouton = pg.locator(".serie-hors-ligne [data-hors-ligne]")
            note("Garder hors ligne (" in bouton.inner_text(), "le bouton annonce le poids", bouton.inner_text())
            bouton.click()
            pg.wait_for_function("() => / sur .*Mo · Arrêter/.test((document.querySelector('.serie-hors-ligne') || {}).innerText || '')", timeout=20000)
            pg.wait_for_timeout(3000)
            avance = pg.locator(".serie-hors-ligne").inner_text()
            pg.locator(".serie-hors-ligne [data-hors-ligne]").click()
            pg.wait_for_function("() => /Reprendre/.test((document.querySelector('.serie-hors-ligne') || {}).innerText || '')", timeout=20000)
            repris = pg.locator(".serie-hors-ligne").inner_text()
            note(True, "le téléchargement s'arrête et peut reprendre", f"« {avance} » → « {repris} »")
            # quitter la page pendant le téléchargement : il continue, et la page L'application le montre
            pg.locator(".serie-hors-ligne [data-hors-ligne]").click()
            pg.wait_for_timeout(1500)
            pg.goto(B + "#/application")
            pg.wait_for_timeout(600)
            vu = pg.locator(".appli-lourdes").inner_text().replace("\n", " ")
            note("Arrêter" in vu, "le téléchargement continue quand on change de page, et la page L'application le montre", vu[:120])
            pg.wait_for_function("() => /Hors ligne · .* · Retirer/.test((document.querySelector('.appli-lourdes') || {}).innerText || '')", timeout=120000)
            note(True, "la série lourde est gardée en entier", pg.locator(".appli-lourdes .serie-hors-ligne").inner_text())
            e = pg.evaluate(ETAT)
            note(e.get("mission-hors-ligne", {}).get("documents") == len(s["sans"]), "tous ses documents sont gardés", f"{e.get('mission-hors-ligne', {}).get('documents')} sur {len(s['sans'])}")
            serveur.arreter()
            for d in (s["sans"][0], s["sans"][len(s["sans"]) // 2], s["sans"][-1]):
                x = ouvrir_pdf(pg, d["f"], d.get("p"))
                note(x["dessin"] and (not d.get("p") or x["pages"] == d["p"]), f"sans réseau, la présentation s'ouvre : {d['f']}", f"{x['pages']} pages{' ; ' + x['echec'][:60] if x['echec'] else ''}")
            # un morceau demandé au service (comme le fait le lecteur PDF) est découpé dans la copie gardée
            d = s["sans"][0]
            m = pg.evaluate("""async (u) => { const r = await fetch(u, { headers: { Range: 'bytes=10-109' } });
              return { etat: r.status, plage: r.headers.get('content-range'), n: (await r.arrayBuffer()).byteLength }; }""", "documents/" + d["f"] + ".pdf")
            note(m["etat"] == 206 and m["n"] == 100 and m["plage"] == f"bytes 10-109/{d['o']}", "un morceau du document est servi depuis l'appareil", str(m))
            pg.goto(B + "#/serie/" + s["id"])
            pg.wait_for_timeout(800)
            pg.once("dialog", lambda dlg: dlg.accept())
            pg.locator(".serie-hors-ligne [data-hors-ligne]").click()
            pg.wait_for_function("() => /Garder hors ligne \\(/.test((document.querySelector('.serie-hors-ligne') || {}).innerText || '')", timeout=30000)
            e = pg.evaluate(ETAT)
            note(e.get("mission-hors-ligne", {}).get("documents", 0) == 0, "« Retirer » libère la place", str(e.get("mission-hors-ligne")))
        note(not erreurs, "aucune erreur de script", "; ".join(erreurs[:3]))
        ctx.close()
        nav.close()


if __name__ == "__main__":
    main()
