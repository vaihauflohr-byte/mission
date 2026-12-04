/* Dépenses — hors ligne : l'appli s'ouvre sans réseau ; les dépenses restent sur le téléphone et partent au retour
   du réseau (app.js). Les appels à la fonction Supabase ne passent jamais par ce cache. Ce service ne touche qu'à ses
   propres caches (« depenses-… ») : ceux de Mission restent à Mission. */
const CACHE = "depenses-v8";
// réseau qui rame (ni coupé ni utilisable) : passé ce délai la page gardée répond, et pendant deux minutes on ne
// refait plus attendre — la mise à jour continue derrière
const DELAI_PAGE = 2500;
let lentJusqua = 0;
const COQUILLE = [
  "./",
  "style.css?v=5",
  "app.js?v=4",
  "manifest.webmanifest",
  "icones/icone-192.png",
  "icones/favicon.svg",
  "../assets/qr.js?v=1",
  "../assets/fonts/atkinson-hyperlegible-latin-400-normal.woff2",
  "../assets/fonts/atkinson-hyperlegible-latin-700-normal.woff2",
];

self.addEventListener("install", (e) => {
  // « reload » : la copie vient du site, jamais d'un ancien cache du navigateur
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(COQUILLE.map((u) => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((cles) => Promise.all(cles.filter((k) => k.startsWith("depenses-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  // la page : réseau d'abord, en revérifiant auprès du site (sinon le navigateur peut resservir l'ancienne pendant
  // 10 minutes après une mise à jour) ; la copie gardée si pas de réseau
  if (req.mode === "navigate") {
    const reseau = fetch(url.origin + url.pathname + url.search, { cache: "no-cache", credentials: "same-origin" }).then((rep) => {
      if (rep.ok && rep.status === 200) { const copie = rep.clone(); caches.open(CACHE).then((c) => c.put("./", copie)); }
      return rep;
    });
    e.waitUntil(reseau.catch(() => {}));
    e.respondWith((async () => {
      const gardee = await caches.open(CACHE).then((c) => c.match("./"));
      if (!gardee) return reseau;
      if (navigator.onLine === false || Date.now() < lentJusqua) return gardee;
      const r = await Promise.race([reseau.catch(() => null), new Promise((ok) => setTimeout(() => ok("lent"), DELAI_PAGE))]);
      if (r === "lent") { lentJusqua = Date.now() + 120000; return gardee; }
      return r || gardee;
    })());
    return;
  }
  // le reste : cache d'abord, mis à jour en arrière-plan
  e.respondWith(
    caches.open(CACHE).then((c) => c.match(req).then((enCache) => {
      const reseau = fetch(req)
        .then((rep) => { if (rep.ok && rep.status === 200) c.put(req, rep.clone()); return rep; })
        .catch(() => enCache);
      return enCache || reseau;
    }))
  );
});
