/* Mission — fonctionnement hors ligne : la liste des études reste consultable sans réseau.
   Les documents (documents/*.pdf) passent directement par le réseau : ils sont lus par morceaux
   (requêtes partielles) et le bouton Télécharger permet de les garder sur l’appareil.
   La page s'ouvre avec la copie gardée dès que le réseau est coupé ou qu'il rame (plus de 2,5 s sans réponse).
   Le mode lecture (lecture/*.html et ses images), la Bible et la recherche sont gardés après une première lecture,
   dans un cache à part (« mission-contenu ») qui survit aux mises à jour ;
   une série entière peut être gardée d’avance (cache « mission-hors-ligne », rempli par la page de la série). */
const CACHE = "mission-v93";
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
  "assets/style.css?v=47",
  "assets/bible.js?v=8",
  "assets/app.js?v=77",
  "assets/pdf.js?v=1",
  "assets/palette.js?v=2",
  "donnees/palettes.js?v=1",
  "assets/qr.js?v=1",
  "donnees/shorts.json?v=15",
  "donnees/bibliotheque.js?v=25",
  "donnees/lecture.js?v=8",
  "assets/fonts/alegreya-latin-500-normal.woff2",
  "assets/fonts/alegreya-latin-600-normal.woff2",
  "assets/fonts/atkinson-hyperlegible-latin-400-normal.woff2",
  "assets/fonts/atkinson-hyperlegible-latin-700-normal.woff2",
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

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      // « mission-hors-ligne » : les séries que l’on a choisi de garder (bouton « Garder hors ligne ») ; jamais effacé ici
      // seulement les caches de Mission : ceux de l'appli Dépenses (« depenses-… », /depenses/) ne sont pas à elle
      .then((cles) => Promise.all(cles.filter((k) => k.startsWith("mission-") && k !== CACHE && k !== CONTENU && k !== "mission-hors-ligne").map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  // l'appli Dépenses (/depenses/) a son propre service : rien ici
  if (url.pathname.startsWith("/depenses/")) return;
  // documents et requêtes partielles : réseau seulement
  if (url.pathname.includes("/documents/") || req.headers.has("range")) return;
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
    const reseau = fetch(req).then((rep) => {
      // la copie se fait tout de suite : faite plus tard, Safari enregistre une image vide ou tronquée
      if (rep.ok && rep.status === 200) {
        const copie = rep.clone(), contenu = EST_CONTENU(url.pathname);
        caches.open(contenu ? CONTENU : CACHE).then(async (c) => {
          await c.put(req, copie);
          // une étude renumérotée (?v=…) remplace l'ancienne au lieu de s'empiler
          if (contenu && url.search) for (const k of await c.keys(req, { ignoreSearch: true })) if (k.url !== req.url) c.delete(k);
        });
      }
      return rep;
    });
    const derriere = () => { try { e.waitUntil(reseau.catch(() => {})); } catch (x) { reseau.catch(() => {}); } };
    if (enCache) { derriere(); return enCache; }
    // pas gardée sous ce numéro de version : sans réseau, l'ancienne version de la même étude vaut mieux que rien
    const ancienne = url.search && EST_CONTENU(url.pathname) ? await caches.match(req, { ignoreSearch: true }) : undefined;
    if (!ancienne) return reseau;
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
