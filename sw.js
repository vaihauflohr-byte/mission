/* Mission — fonctionnement hors ligne : les études se lisent sans réseau.
   La page s'ouvre avec la copie gardée dès que le réseau est coupé ou qu'il rame (plus de 2,5 s sans réponse).
   Le mode lecture (lecture/*.html et ses images), la Bible, la recherche et le lecteur PDF sont rangés à leur premier
   passage dans un cache à part (« mission-contenu ») qui survit aux mises à jour ; l'application les demande tous
   d'avance, quelques secondes après son ouverture (« garde », dans assets/app.js).
   Les documents (documents/*.pdf) viennent du réseau, lus par morceaux (requêtes partielles), sauf ceux que
   l'application a gardés sur l'appareil : les documents courts d'office (« mission-contenu »), une série lourde à la
   demande (bouton « Garder hors ligne » de la série, cache « mission-hors-ligne »). Ceux-là sont servis d'ici. */
const CACHE = "mission-v121";
// ce qu'on a déjà ouvert (études du mode lecture, images, Bible, recherche) : gardé d'une version à l'autre,
// sinon chaque mise à jour du site viderait ce qui se lisait sans réseau
const CONTENU = "mission-contenu";
const EST_CONTENU = (chemin) => /\/(lecture|assets\/images|donnees\/bible|donnees\/bible-kjv|lecteur)\//.test(chemin)
  || /\/donnees\/(recherche|versets|liste)[^/]*\.json$/.test(chemin);
// réseau qui rame (ni coupé ni utilisable) : passé ce délai la page gardée répond, et pendant deux minutes
// on ne refait plus attendre personne — la mise à jour continue derrière
const DELAI_PAGE = 2500;
let lentJusqua = 0;
const COQUILLE = [
  "./",
  "index.html",
  "assets/style.css?v=66",
  "assets/bible.js?v=11",
  "assets/bd.js?v=2",
  "donnees/bd.js?v=1",
  "assets/app.js?v=105",
  "assets/pdf.js?v=4",
  "assets/palette.js?v=2",
  "donnees/palettes.js?v=3",
  "donnees/couvertures.js?v=2",
  "assets/qr.js?v=1",
  "donnees/shorts.json?v=17",
  "donnees/bibliotheque.js?v=29",
  "donnees/lecture.js?v=33",
  "assets/fonts/alegreya-latin-500-normal.woff2",
  "assets/fonts/alegreya-latin-600-normal.woff2",
  "assets/fonts/atkinson-hyperlegible-latin-400-normal.woff2",
  "assets/fonts/atkinson-hyperlegible-latin-700-normal.woff2",
  "assets/fonts/mission-chiffres-400.woff2",
  "assets/fonts/mission-chiffres-700.woff2",
  "assets/fonts/alegreya-sc-latin-700-normal.woff2",
  "assets/icones/favicon.svg",
  "assets/icones/adventiste-blanc.svg",
  "assets/icones/adventiste-noir.svg",
  "assets/icones/icone-192.png",
  "manifest.webmanifest",
  // la Todolist : sa page d'installation, son manifeste et son icône (sans réseau, elle doit s'ouvrir aussi)
  "todo.html",
  "todo.webmanifest",
  "assets/icones/todo-192.png",
];

self.addEventListener("install", (e) => {
  // « no-cache » : chaque fichier est revalidé auprès du serveur — sans cela la page d'accueil peut venir de la mémoire
  // du navigateur (dix minutes chez l'hébergeur) et annoncer encore l'ancienne version
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(COQUILLE.map((u) => new Request(u, { cache: "no-cache" })))).then(() => self.skipWaiting()));
});

// Des images refaites sans changer de nom : l'ancienne copie est oubliée, une seule fois par date, sinon elle resterait
// affichée jusqu'à la deuxième visite. L'application les redemande aussitôt (« garde », assets/app.js).
const REFAITES_LE = "2026-12-23";
const REFAITES = /\/assets\/images\/(p\/)?(shorts\/)?(historacles-\d+|fast-leaders-1|rencontre-avec-jesus-(6|28)|disciple-incroyable-(1|3|7|11)|vivre-avec-jesus-(9|11)|fast-kit-de-survie-2|fast-formation-de-base-3|fast-tactiques-d-equipe-6|secrets-prophetie-7|trinite-[23]|sanctuaire-[23458]|explorateur-[17]|excellence-[27]|convoitise-2|daniel-[189]|enfants-[25]|frequentations-1|prendre-vie-1)\.webp$/;
async function oublierRefaites() {
  const c = await caches.open(CONTENU), marque = new Request(`images-refaites-${REFAITES_LE}`);
  if (await c.match(marque)) return;
  for (const k of await c.keys()) if (REFAITES.test(new URL(k.url).pathname)) await c.delete(k);
  await c.put(marque, new Response(REFAITES_LE));
}

self.addEventListener("activate", (e) => {
  e.waitUntil(
    oublierRefaites().catch(() => {}).then(() => caches.keys())
      // « mission-hors-ligne » : les séries que l’on a choisi de garder (bouton « Garder hors ligne ») ; jamais effacé ici
      // seulement les caches de Mission : ceux de l'appli Dépenses (« depenses-… », /depenses/) ne sont pas à elle
      .then((cles) => Promise.all(cles.filter((k) => k.startsWith("mission-") && k !== CACHE && k !== CONTENU && k !== "mission-hors-ligne").map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Un document (documents/*.pdf) gardé sur l'appareil par l'application (assets/app.js : la garde d'office pour les
// documents courts, « Garder hors ligne » pour une série lourde). Le lecteur PDF demande parfois un morceau du
// fichier (en-tête Range) : il est découpé dans la copie gardée. Sans copie, la requête part au réseau telle quelle.
async function documentGarde(req, url) {
  let garde;
  try { garde = await caches.match(url.origin + url.pathname); } catch (x) { garde = undefined; }
  if (!garde) return fetch(req);
  const plage = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get("range") || "");
  if (!plage || (plage[1] === "" && plage[2] === "")) return garde;
  const corps = await garde.blob();
  const debut = plage[1] === "" ? Math.max(0, corps.size - Number(plage[2])) : Number(plage[1]);
  const fin = plage[1] === "" || plage[2] === "" ? corps.size - 1 : Math.min(Number(plage[2]), corps.size - 1);
  if (debut > fin) return new Response(null, { status: 416, statusText: "Range Not Satisfiable", headers: { "Content-Range": `bytes */${corps.size}` } });
  return new Response(corps.slice(debut, fin + 1), { status: 206, statusText: "Partial Content", headers: {
    "Content-Type": garde.headers.get("content-type") || "application/pdf",
    "Content-Range": `bytes ${debut}-${fin}/${corps.size}`,
    "Content-Length": String(fin - debut + 1),
    "Accept-Ranges": "bytes",
  } });
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  // l'appli Dépenses (/depenses/) a son propre service : rien ici
  if (url.pathname.startsWith("/depenses/")) return;
  // documents : la copie gardée sur l'appareil si elle existe (morceaux compris), sinon le réseau
  if (url.pathname.includes("/documents/")) { e.respondWith(documentGarde(req, url)); return; }
  // les autres requêtes partielles : réseau seulement
  if (req.headers.has("range")) return;
  // pages : réseau d'abord (pour recevoir les mises à jour), cache si hors ligne. Seule la page de l'application
  // (index.html, aussi avec ?todo) est gardée comme « index.html » ; les autres pages (todo.html, strava.html…) gardent leur nom.
  if (req.mode === "navigate") {
    const coquille = url.pathname.endsWith("/") || url.pathname.endsWith("/index.html");
    const cle = coquille ? "index.html" : url.pathname.split("/").pop();
    const reseau = fetch(req).then((rep) => {
      if (rep.ok && rep.status === 200) {
        const copie = rep.clone();
        caches.open(CACHE).then((c) => c.put(cle, copie));
      }
      return rep;
    });
    e.waitUntil(reseau.catch(() => {}));   // la copie se met à jour même si la page gardée a déjà répondu
    e.respondWith((async () => {
      const gardee = (await caches.match(cle)) || (coquille ? undefined : await caches.match("index.html"));
      if (!gardee) return reseau;                                             // jamais ouverte : il faut le réseau
      if (navigator.onLine === false || Date.now() < lentJusqua) return gardee;
      const r = await Promise.race([reseau.catch(() => null), new Promise((ok) => setTimeout(() => ok("lent"), DELAI_PAGE))]);
      if (r === "lent") { lentJusqua = Date.now() + 120000; return gardee; }
      return r || gardee;
    })());
    return;
  }
  // le reste (feuilles de style, scripts, images, lecteur PDF, études) : cache d'abord, mis à jour en arrière-plan
  e.respondWith((async () => {
    const enCache = await caches.match(req);
    let rangement = null;      // la copie en train d'être écrite dans le cache
    const reseau = fetch(req).then((rep) => {
      // la copie se fait tout de suite : faite plus tard, Safari enregistre une image vide ou tronquée
      if (rep.ok && rep.status === 200) {
        const copie = rep.clone(), contenu = EST_CONTENU(url.pathname);
        rangement = caches.open(contenu ? CONTENU : CACHE).then(async (c) => {
          await c.put(req, copie);
          // une étude renumérotée (?v=…) remplace l'ancienne au lieu de s'empiler
          if (contenu && url.search) for (const k of await c.keys(req, { ignoreSearch: true })) if (k.url !== req.url) c.delete(k);
        }).catch(() => {});      // plus de place sur l'appareil : la réponse est rendue quand même
      }
      return rep;
    });
    // le service reste éveillé tant que la réponse n'est pas arrivée et rangée
    const derriere = () => { const p = reseau.then(() => rangement).catch(() => {}); try { e.waitUntil(p); } catch (x) { /* trop tard pour le dire : la copie se fait quand même */ } };
    if (enCache) { derriere(); return enCache; }
    // pas gardée sous ce numéro de version : sans réseau, l'ancienne version de la même étude vaut mieux que rien
    const ancienne = url.search && EST_CONTENU(url.pathname) ? await caches.match(req, { ignoreSearch: true }) : undefined;
    if (!ancienne) { derriere(); return reseau; }
    if (navigator.onLine === false || Date.now() < lentJusqua) { derriere(); return ancienne; }
    const r = await Promise.race([reseau.catch(() => null), new Promise((ok) => setTimeout(() => ok("lent"), DELAI_PAGE))]);
    if (r === "lent") { lentJusqua = Date.now() + 120000; derriere(); return ancienne; }
    return r && r.ok ? r : ancienne;
  })());
});

// notifications de la Todolist (fonction journee) : rappel du soir, bilan du soir, bilan de la semaine
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { corps: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(d.titre || "Todolist", {
    body: d.corps || "",
    tag: d.tag || "journee",
    icon: "assets/icones/todo-192.png",
    badge: "assets/icones/todo-192.png",
    data: { url: d.url || "./?todo#/journee" },
  }));
});
// toucher la notification : la Todolist déjà ouverte va à la bonne page, sinon elle s'ouvre
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const cible = new URL((e.notification.data && e.notification.data.url) || "./?todo#/journee", self.registration.scope);
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((fenetres) => {
    const f = fenetres.find((w) => {
      try { const u = new URL(w.url); return /[?&]todo\b/.test(u.search) || u.pathname.endsWith("/todo.html"); } catch (x) { return false; }
    });
    if (f) { f.postMessage({ sorte: "aller", hash: cible.hash || "#/journee" }); return f.focus(); }
    return self.clients.openWindow(cible.href);
  }));
});
