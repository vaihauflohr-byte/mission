/* Mission — affichage de la bibliothèque (données : donnees/bibliotheque.js)
   et lecteur de documents intégré (PDF.js, chargé à la première ouverture d’un document). */
(function () {
  "use strict";

  const B = window.BIBLIO;
  const app = document.getElementById("contenu");
  const corps = document.body;
  const MODE_TODO = /[?&]todo\b/.test(location.search) || /\/todo\.html$/.test(location.pathname); // la Todolist d’Olivier : même site, autre application (todo.webmanifest)
  const PICTOS = { connaitre: "pousse", grandir: "rameau", murir: "grappe", disciple: "epi" };
  const niveaux = Object.fromEntries(B.niveaux.map((n) => [n.id, n]));
  const series = Object.fromEntries(B.series.map((s) => [s.id, s]));
  const VERSION_PDFJS = "6.5.438";

  // ---------- outils ----------
  const esc = (s) =>
    String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // typographie française : espace insécable avant : ? ! ; et dans les guillemets
  // (les versets de 1910 collent « ; ! ? : » au mot : la même espace y est ajoutée ; « &amp; » n’est pas un point-virgule)
  const fr = (s) => esc(s).replace(/ ([:?!;»])/g, "\u00a0$1").replace(/« /g, "«\u00a0")
    .replace(/(&#?\w+;)|([^\s\u00a0\u202f?!;:(&])([;!?])(?=[\s\u00a0\u202f»”)<]|$)/g, (m, entite, a, b) => entite || `${a}\u202f${b}`)
    .replace(/([^\s\u00a0\u202f(]):(?=\s|$)/g, "$1\u00a0:")
    .replace(/\bPsaumes (?=\d+:\d)/g, "Psaume ")
    .replace(/Jésus-Christ/g, '<span class="insecable">Jésus-Christ</span>')
    .replace(/\b(\d{1,2})(re|e) partie\b/g, '$1<sup class="ord">$2</sup>\u00a0partie');
  const norm = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[’']/g, " ").toLowerCase();
  const pluriel = (n, un, plusieurs) => `${n} ${n > 1 ? plusieurs : un}`;
  // « vendredi 1er janvier » : le navigateur écrit « 1 janvier »
  const premier = (t) => String(t).replace(/\b1(?=\s[a-zéû])/, "1er");
  const taille = (o) =>
    o >= 1e6
      ? `${(o / 1e6).toLocaleString("fr-FR", { maximumFractionDigits: o >= 1e7 ? 0 : 1 })} Mo`
      : `${Math.max(1, Math.round(o / 1e3))} ko`;
  const picto = (id, classe) =>
    `<svg class="${classe || ""}" viewBox="0 0 48 48" aria-hidden="true"><use href="#${PICTOS[id]}"/></svg>`;
  const chevron = '<svg class="chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg>';
  const loupe = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>';
  const icone = {
    telecharger: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14"/></svg>',
    projeter: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4.5" width="18" height="12" rx="1.5"/><path d="M12 16.5v3M8 20h8"/></svg>',
    moins: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12h12"/></svg>',
    plus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12h12M12 6v12"/></svg>',
    ajuster: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>',
    appli: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M12 7v7m0 0-3-3m3 3 3-3M10 18.5h4"/></svg>',
    partager: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3m0 0L8 7m4-4 4 4M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1"/></svg>',
    imprimer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 8V3.5h10V8M7 17H4.5A1.5 1.5 0 0 1 3 15.5v-6A1.5 1.5 0 0 1 4.5 8h15A1.5 1.5 0 0 1 21 9.5v6a1.5 1.5 0 0 1-1.5 1.5H17"/><path d="M7 13.5h10V21H7z"/><path d="M17.5 11h.01"/></svg>',
    micro: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/></svg>',
    ecouter: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18.2 6.3a7.8 7.8 0 0 1 0 11.4"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 5.5v13M15.5 5.5v13"/></svg>',
    jouer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z"/></svg>',
    arreter: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/></svg>',
    sommaire: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/></svg>',
    affichage: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 19 8.5 5h1L15 19M5 14.5h8M15.5 19l3-8h.5l3 8M16.4 16.6h5.2"/></svg>',
    original: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3v5h5M8.5 13h7M8.5 16.5h5"/></svg>',
    lecture: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5V19.5"/></svg>',
    priere: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5c-1.6 1.1-2.7 3.4-3.2 5.9l-.9 4.2c-.3 1.4-1 2.6-2 3.6L4 19.1l2.9 1.4 2.4-2.2c1.7-1.6 2.7-3.8 2.7-6.1"/><path d="M12 3.5c1.6 1.1 2.7 3.4 3.2 5.9l.9 4.2c.3 1.4 1 2.6 2 3.6l1.9 1.9-2.9 1.4-2.4-2.2c-1.7-1.6-2.7-3.8-2.7-6.1"/><path d="M12 3.5v8.6"/></svg>',
    coeur: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.3s-7.6-4.6-9.3-9.5C1.5 7.3 3.8 4.2 7.1 4.2c2.1 0 3.7 1.1 4.9 2.9 1.2-1.8 2.8-2.9 4.9-2.9 3.3 0 5.6 3.1 4.4 6.6-1.7 4.9-9.3 9.5-9.3 9.5z"/></svg>',
    shorts: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5.5" y="2.5" width="13" height="19" rx="3.5"/><path d="M10.3 8.9v6.2l5-3.1z"/></svg>',
    maison: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 11.2 12 4.2l8.5 7M6 9.5V20h4.5v-5.5h3V20H18V9.5"/></svg>',
    serie: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="7.5" width="13" height="13" rx="2"/><path d="M7.5 4.5h10a2 2 0 0 1 2 2v10"/></svg>',
    haut: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5m0 0-5.5 5.5M12 5l5.5 5.5"/></svg>',
    coche: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5 10 17.5 19 7"/></svg>',
    groupe: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3.2"/><path d="M3 19.5c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5"/><circle cx="17" cy="9" r="2.6"/><path d="M15.8 14.2c2.8-.4 5.2 1.4 5.2 4.6"/></svg>',
    horloge: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="13" r="8"/><path d="M12 9v4.5l2.8 1.8M9.5 2.5h5"/></svg>',
    envoyer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 3 10.5 13.5M21 3l-6.5 18-4-7.5L3 9.5z"/></svg>',
    copier: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8.5" y="8.5" width="12" height="12" rx="2"/><path d="M15.5 8.5V5a1.5 1.5 0 0 0-1.5-1.5H5A1.5 1.5 0 0 0 3.5 5v9A1.5 1.5 0 0 0 5 15.5h3.5"/></svg>',
    story: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><circle cx="12" cy="10" r="2.3"/><path d="M9.3 16.5h5.4"/></svg>',
    image: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.7"/><path d="m4.5 17.5 5-4.5 3.5 3 2.5-2 4 3.5"/></svg>',
    lien: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.2 1.2M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.2-1.2"/></svg>',
    qr: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="14" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="3.5" y="14" width="6.5" height="6.5" rx="1"/><path d="M14 14h2.5v2.5H14zM18 18h2.5v2.5H18zM14 19v1.5M19 14h1.5"/></svg>',
    inviter: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="8" r="3.5"/><path d="M3.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6M19 7.5v6M16 10.5h6"/></svg>',
    boussole: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="m15.5 8.5-2 5-5 2 2-5z"/></svg>',
    carnet: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 3.5h11a1.5 1.5 0 0 1 1.5 1.5v14a1.5 1.5 0 0 1-1.5 1.5h-11z"/><path d="M6.5 3.5v17M4.5 7.5h4M4.5 12h4M4.5 16.5h4M10.5 8h5.5M10.5 11.5h5.5"/></svg>',
    surligner: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14.5 4.5 5 5-8 8H6.5v-5z"/><path d="M4 20.5h16"/></svg>',
    note: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4.5h14v10.5l-4.5 4.5H5z"/><path d="M14.5 19.5V15H19M8.5 9h7M8.5 12h4"/></svg>',
    effacer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13M10.5 11v5.5M13.5 11v5.5"/></svg>',
    cartes: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="7" width="12.5" height="13" rx="2"/><path d="M8 7V5.5A1.5 1.5 0 0 1 9.5 4h9.5a1.5 1.5 0 0 1 1.5 1.5V16a1.5 1.5 0 0 1-1.5 1.5H16"/><path d="M7 12h5.5M7 15.5h3.5"/></svg>',
    livre: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5C6.5 4.5 9.5 4.5 12 6c2.5-1.5 5.5-1.5 8-.5v13c-2.5-1-5.5-1-8 .5-2.5-1.5-5.5-1.5-8-.5z"/><path d="M12 6v13"/></svg>',
    horsLigne: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 18.5a4.5 4.5 0 0 1-.6-9 6 6 0 0 1 11.5 1.6A3.8 3.8 0 0 1 17.5 18.5z"/><path d="M12 10v6m0 0-2.5-2.5M12 16l2.5-2.5"/></svg>',
    fermer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
    bible: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 3.5H18a1 1 0 0 1 1 1v16H7.5a2 2 0 0 1-2-2v-14a1 1 0 0 1 1-1z"/><path d="M5.5 18.5a2 2 0 0 1 2-2H19"/><path d="M12.25 6.5v6.25M9.9 8.9h4.7"/></svg>',
    retourner: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 12a7.5 7.5 0 0 1 13-5.1M19.5 12a7.5 7.5 0 0 1-13 5.1"/><path d="M17.5 3.5v3.4h-3.4M6.5 20.5v-3.4h3.4"/></svg>',
  };
  const chevronDroit = '<svg class="chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m6 3 5 5-5 5"/></svg>';
  // images (assets/images/<nom>.webp, 4:3) : décoratives, le titre est juste à côté
  // petite : vignette de liste (72 à 84 px de large sur un téléphone) → la version de 288 px (assets/images/p/, faite
  // par outils/photos/petites.py) ; les grands écrans très nets reçoivent l’image entière
  const image = (nom, classe, prioritaire, petite) => {
    if (!nom) return "";
    const n = encodeURIComponent(nom);
    const source = petite
      ? `src="assets/images/p/${n}.webp" srcset="assets/images/p/${n}.webp 288w, assets/images/${n}.webp 800w" sizes="(min-width: 720px) 200px, 90px"`
      : `src="assets/images/${n}.webp"`;
    return `<img class="${classe}" ${source} alt="" width="800" height="600" ${
      prioritaire ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async" onerror="reessayer(this)">`;
  };

  // image en échec. Sans réseau, c’est souvent la grande image qui manque (jamais ouverte) alors que la vignette est
  // gardée d’avance sur l’appareil : l’une remplace l’autre. Sinon nouvel essai par le réseau, puis l’image est masquée.
  window.reessayer = (img) => {
    const adresse = (img.getAttribute("src") || "").split("?")[0];
    const vignette = adresse.includes("assets/images/p/");
    const faits = (img.dataset.essais || "").split(" ");
    const essai = (nom, src) => { if (img.parentElement && img.parentElement.tagName === "PICTURE") img.parentElement.querySelectorAll("source").forEach((x) => x.remove()); img.dataset.essais = `${img.dataset.essais || ""} ${nom}`.trim(); img.removeAttribute("srcset"); img.src = src; };
    // dans une liste, le navigateur a peut-être choisi la grande image (écran très net) : la vignette seule
    if (vignette && img.hasAttribute("srcset")) return essai("vignette", adresse);
    // vignette absente (image ajoutée sans relancer petites.py) : l’image entière prend sa place
    if (vignette && !faits.includes("grande")) return essai("grande", adresse.replace("assets/images/p/", "assets/images/"));
    // nouvel essai par le réseau (adresse différente, donc hors cache)
    if (!faits.includes("reseau")) return essai("reseau", `${adresse}?r=${Date.now()}`);
    // grande image introuvable : la vignette vaut mieux que rien
    if (!vignette && !faits.includes("vignette") && adresse.includes("assets/images/")) return essai("vignette grande", adresse.replace("assets/images/", "assets/images/p/"));
    img.style.visibility = "hidden";
    return undefined;
  };

  const seriesDe = (niveauId) => B.series.filter((s) => s.niveau === niveauId);
  const nbEtudes = (liste) => liste.reduce((t, s) => t + s.lecons.length, 0);
  const toutesPresentations = (s) => s.lecons.length && s.lecons.every((l) => l.docs.every((d) => d.format === "PowerPoint"));
  const compteSerie = (s) =>
    s.lecons.length
      ? pluriel(s.lecons.length, toutesPresentations(s) ? "présentation" : "étude", toutesPresentations(s) ? "présentations" : "études")
      : pluriel(s.ressources.length, "document", "documents");

  const COURTS = {
    "Fiche du participant": "Participant",
    "Guide de l’animateur": "Animateur",
    "Avec les réponses (version 2)": "Réponses, version 2",
  };
  const AIDE = {
    "Leçons du jour": "« Leçons du jour » déplie la leçon de chaque jour, puis toute la semaine en un document",
    "Participant": "« Participant » ouvre la fiche du participant",
    "Animateur": "« Animateur » ouvre le guide de l’animateur",
    "Avec les réponses": "« Avec les réponses » ouvre la fiche déjà remplie, pour l’animateur",
    "Notes de présentation": "« Notes de présentation » donne ce que l’animateur peut dire",
  };

  // ---------- la couverture d’une page : une photo qui se fond dans sa propre couleur ----------
  // La teinte vient de la photo (donnees/palettes.js pour les études, donnees/couvertures.js pour les séries) ; la clarté
  // est fixée par assets/palette.js, si bien que le texte blanc posé dessus garde toujours le même contraste.
  const COUVERTURES = window.COUVERTURES || {};
  const LAGON = [187, 60];      // la teinte du site, pour une page sans photo
  const styleCouv = (t) => {
    const M = window.MissionPalette;
    if (!M) return "";
    const [h, f] = t || LAGON, k = Math.min(100, Math.max(0, f)) / 100;
    const fond = M.hex(0.262, 0.07 * k, h);
    return `--cv-fond:${fond};--cv-rvb:${[1, 3, 5].map((i) => parseInt(fond.slice(i, i + 2), 16)).join(" ")};`
      + `--cv-doux:${M.hex(0.885, 0.042 * k, h)};--cv-vif:${M.hex(0.84, 0.11 * k, h)}`;
  };
  const teinteDe = (nom) => (window.PALETTES && window.PALETTES[nom]) || null;
  // photo : la photo (verticale de préférence), avec son cadrage ; large : celle des grands écrans, si elle diffère
  const photoCouv = ({ photo, large, x = 50, y = 40, gx = 50, gy = 45 }) => (photo
    ? `<picture>${large && large !== photo ? `<source media="(min-width: 52rem)" srcset="${imgShort(large)}">` : ""}<img class="couv-photo" src="${imgShort(photo)}" alt=""
        style="--x:${x}%;--y:${y}%;--gx:${gx}%;--gy:${gy}%" fetchpriority="high" decoding="async" onerror="reessayer(this)"></picture>` : "");
  // la tête d’une page : le fil et le titre posés sur la photo ; « mince » pour les outils (prière, Bible, versets…)
  const tete = ({ photo, large, x, y, gx, gy, teinte, classe = "mince", etapes, titre, chapeau = "", suite = "" }) => `
      <header class="couv ${classe}" style="${styleCouv(teinte || teinteDe(photo) || LAGON)}">
        ${photoCouv({ photo, large, x, y, gx, gy })}
        <div class="couv-dedans">
          ${etapes ? fil(etapes) : ""}
          <div class="couv-texte">
            <h1 class="couv-titre" tabindex="-1">${titre}</h1>
            ${chapeau ? `<p class="couv-chapeau">${chapeau}</p>` : ""}${suite}
          </div>
        </div>
      </header>`;
  // la couverture d’une série : sa teinte, sa grande photo et son cadrage
  // la photo 4:3 de la couverture d’une série (tête d’un document sans image à lui, livret imprimé, étude suivante)
  const photoSerie = (s) => couvSerie(s).g.replace("shorts/", "");
  const couvSerie = (s) => COUVERTURES[s.id] || { t: teinteDe(s.image) || LAGON, g: s.image, x: 50, y: 40 };

  // un livret : la couverture d’une série, sur une étagère
  function livret(s, prioritaire) {
    const c = couvSerie(s);
    const titre = c.titre || s.titre;
    const total = s.lecons.length;
    const fait = total > 1 ? faites.nombre(s) : 0;
    return `<a class="livret" href="#/serie/${s.id}">
        <span class="livret-couv" style="${styleCouv(c.t)}">
          <img src="assets/images/livrets/${s.id}.webp" alt="" width="480" height="640" ${prioritaire ? "" : 'loading="lazy" '}decoding="async" onerror="reessayer(this)">
          ${fait && fait === total ? `<span class="livret-fini" aria-hidden="true">${icone.coche}</span>` : ""}
          <span class="livret-titre${titre.length > 24 ? " long" : ""}">${c.marque ? `<span class="livret-label">${esc(c.marque)}</span>` : ""}${fr(titre)}</span>
          ${fait && fait < total ? `<span class="livret-avance" aria-hidden="true"><span style="width:${Math.round((fait / total) * 100)}%"></span></span>` : ""}
        </span>
        ${s.resume ? `<span class="livret-resume">${fr(s.resume)}${s.note ? ` ${fr(s.note.charAt(0).toUpperCase() + s.note.slice(1))}.` : ""}</span>` : ""}
        <span class="livret-compte">${compteSerie(s)}${fait ? ` · ${fait === total ? "terminée" : `${fait} faite${fait > 1 ? "s" : ""}`}` : ""}</span>
      </a>`;
  }

  // ---------- documents ----------
  // chaque document importé a un chemin (d.f) : documents/<d.f>.pdf, lu dans #/lire/<d.f>
  const documents = new Map();
  // leçon du jour (j) d’une étude découpée jour par jour (l.jours) : { d, s, l, j }
  B.series.forEach((s) => {
    s.lecons.forEach((l) => {
      l.docs.forEach((d) => d.f && documents.set(d.f, { d, s, l }));
      (l.jours || []).forEach((j) => j.docs.forEach((d) => d.f && documents.set(d.f, { d, s, l, j })));
    });
    s.ressources.forEach((d) => {
      if (/guide de l[’']animateur/i.test(d.titre || "")) d.role = "animateur";      // ses réponses sont écrites : pas de lignes à remplir sur le papier
      if (d.f) documents.set(d.f, { d, s, l: null });
    });
  });
  const titreJour = (j) => (j.titre ? `${j.nom}${/ : /.test(j.titre) ? " —" : " :"} ${j.titre}` : j.nom);      // « Jour 1 — Phase un : se lier d’amitié… »
  const fichierPdf = (d) => `documents/${d.f}.pdf`;
  // document pas encore importé : lien de secours vers le Drive
  const cible = (d) =>
    d.f ? `href="#/lire/${esc(d.f)}"` : `href="https://drive.google.com/file/d/${encodeURIComponent(d.id)}/view" target="_blank" rel="noopener"`;
  const estPresentation = (d) => d.format === "PowerPoint";
  const titreDoc = ({ d, l, j }) => (j ? titreJour(j) : l ? l.titre : d.titre);
  const detailDoc = ({ d, l, j }) => {
    const parties = [];
    if (j) parties.push(`Semaine ${l.num} : ${l.titre}`);
    else if (l && l.docs.length > 1) parties.push(d.libelle);
    else if (estPresentation(d)) parties.push("Présentation");
    if (d.p) parties.push(estPresentation(d) ? pluriel(d.p, "diapositive", "diapositives") : pluriel(d.p, "page", "pages"));
    return parties.join(", ");
  };
  const nomFichier = ({ d, l, j }) =>
    ((j ? `Semaine ${l.num} – ${j.nom}${j.titre ? `, ${j.titre}` : ""}`
      : l ? (l.num ? `Étude ${l.num} – ` : "") + l.titre + (l.docs.length > 1 ? ` (${d.libelle})` : "") : d.titre)
      .replace(/[\\/:*?"<>|]+/g, "").replace(/\s+/g, " ").trim() + ".pdf");

  function bouton(d, libelle, principal, aria) {
    return `<a class="doc${principal ? " principal" : ""}" ${cible(d)}${aria ? ` aria-label="${esc(aria)}"` : ""}>${fr(libelle)}</a>`;
  }

  // sous le titre d’une étude : son résumé d’une ligne (sinon son sujet, pour les titres tirés d’une histoire)
  const sousTitre = (l) => (l.resume ? `<span class="cache"> — </span><span class="etude-resume">${fr(l.resume)}</span>`
    : l.sujet ? `<span class="cache"> — sujet : </span><span class="etude-sujet">${fr(l.sujet)}</span>` : "");
  // une étude : toucher la ligne l’ouvre (la fiche du participant) ou déplie ses leçons du jour ; quand elle a plusieurs
  // documents (animateur, réponses…), chacun a son bouton ; à droite, la coche « terminée »
  function etude(l, s) {
    const nomComplet = (l.num ? `Étude ${l.num} : ` : "") + l.titre;
    const num = l.num ? `<span class="etude-num" aria-hidden="true">${esc(l.num)}</span>` : "";
    const premier = l.docs.find((d) => d.role !== "animateur") || l.docs[0];
    let titre = `<a class="etude-lien" ${cible(premier)}>${fr(l.titre)}</a>`;
    let boutons = l.docs.length < 2 ? ""
      : l.docs.map((d) => bouton(d, COURTS[d.libelle] || d.libelle, d === premier, `${d.libelle} : ${nomComplet}`)).join("");
    // étude découpée jour par jour : la ligne déplie la liste des jours, la fiche de toute la semaine en dernier
    let jours = "";
    if (aDesJours(l)) {
      const id = `jours-${s.id}-${l.num}`;
      const ouvert = joursOuverts.has(id);
      const semaine = l.docs.find((d) => d.role === "participant");
      titre = `<button type="button" class="etude-lien jours-bouton" aria-expanded="${ouvert}" aria-controls="${id}">${fr(l.titre)}</button>`;
      boutons = `<span class="doc principal etude-deplier" aria-hidden="true">Leçons du jour${chevronBas}</span>`
        + l.docs.filter((d) => d !== semaine).map((d) => bouton(d, COURTS[d.libelle] || d.libelle, false, `${d.libelle} : ${nomComplet}`)).join("");
      const ligne = (d, nom, t, classe) => `<li><a class="jour${classe || ""}" ${cible(d)}>
          <span class="jour-nom">${fr(nom)}</span>${t ? `<span class="jour-titre">${fr(t)}</span>` : ""}</a></li>`;
      jours = `<ol class="jours" id="${id}" aria-label="Leçons du jour : ${esc(l.titre)}"${ouvert ? "" : " hidden"}>
          ${l.jours.map((j) => ligne(j.docs[0], j.nom, j.titre)).join("")}
          ${semaine ? ligne(semaine, "Toute la semaine", "la fiche du participant en un seul document", " jour-semaine") : ""}
        </ol>`;
    }
    const cle = s.lecons.length > 1 && cleLecon(l);
    const fait = cle && faites.a(l);
    const coche = cle ? `<button type="button" class="etude-faite" data-faite="${esc(cle)}" aria-pressed="${!!fait}"
        aria-label="Étude terminée : ${esc(nomComplet)}">${icone.coche}</button>` : "";
    const vignette = l.image
      ? `<span class="etude-vignette">${image(l.image, "", false, true)}${num}</span>`
      : `<span class="etude-vignette sans-image">${picto(s.niveau, "fond-picto")}${num}</span>`;
    return `<li class="etude${jours ? " avec-jours" : ""}${fait ? " faite" : ""}">
      ${vignette}
      <div class="etude-corps">
        <p class="etude-titre">${titre}${sousTitre(l)}</p>
        ${boutons ? `<div class="etude-docs">${boutons}</div>` : ""}
      </div>
      ${coche}
      ${jours}
    </li>`;
  }
  const aDesJours = (l) => !!(l.jours && l.jours.length);
  const joursOuverts = new Set(); // listes « Leçons du jour » dépliées, gardées d’un affichage de la série à l’autre
  const chevronBas = '<svg class="chevron chevron-bas" viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 6 4.5 4.5L12.5 6"/></svg>';
  function basculerJours(bouton, ouvrir) {
    const liste = document.getElementById(bouton.getAttribute("aria-controls"));
    if (!liste) return;
    const ouvert = ouvrir === undefined ? bouton.getAttribute("aria-expanded") !== "true" : ouvrir;
    bouton.setAttribute("aria-expanded", String(ouvert));
    liste.hidden = !ouvert;
    if (ouvert) joursOuverts.add(liste.id);
    else joursOuverts.delete(liste.id);
  }
  app.addEventListener("click", (ev) => {
    const b = ev.target.closest(".jours-bouton");
    if (b) basculerJours(b);
  });

  function fil(etapes) {
    if (MODE_TODO) etapes = etapes.map(([texte, lien]) => (lien === "#/" ? ["Ma journée", lien] : [texte, lien]));
    return `<nav class="fil" aria-label="Vous êtes ici"><ol>${etapes
      .map(([texte, lien], i) =>
        i === etapes.length - 1
          ? `<li><span aria-current="page">${fr(texte)}</span></li>`
          : `<li><a href="${lien}">${fr(texte)}</a>${chevron}</li>`)
      .join("")}</ol></nav>`;
  }

  function marquerNav(niveauId) {
    document.querySelectorAll(".entete-nav a").forEach((a) => {
      if (a.dataset.niveau === niveauId) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  }

  // ---------- application installable (PWA) ----------
  const appareil = (() => {
    const ua = navigator.userAgent;
    if (/iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)) return "ios";
    return /Android/.test(ua) ? "android" : "ordinateur";
  })();
  const installee = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  // L’application installée sur iPhone ou iPad n’a pas de fenêtre d’impression : window.print() n’y fait rien, sans
  // erreur (signalé le 7 déc. 2026 ; c’est une limite connue d’iOS). On y passe par la feuille de partage avec un fichier
  // PDF : elle propose « Imprimer » et « Enregistrer dans Fichiers ». window.__sansImpression sert aux essais.
  const SANS_IMPRESSION = navigator.standalone === true || window.__sansImpression === true;
  const PAS_DE_PARTAGE = "Cet appareil ne laisse pas l’application partager le PDF : ouvrez mission.ka-ilei.com dans Safari pour imprimer.";
  // Les autres mises en page (texte de l’étude, lignes pour écrire, carnet, cartes) n’existent qu’à l’impression :
  // assets/pdf.js en fabrique un vrai PDF, à partir des mêmes règles « @media print », et c’est ce fichier qu’on partage.
  let pdfMaison = null;
  const chargerPdfMaison = () => pdfMaison || (pdfMaison = new Promise((ok, non) => {
    const sc = document.createElement("script");
    sc.src = "assets/pdf.js?v=4";
    sc.onload = () => (window.MissionPdf ? ok(window.MissionPdf) : non(new Error("pdf")));
    sc.onerror = () => { pdfMaison = null; sc.remove(); non(new Error("pdf")); };
    document.head.append(sc);
  }));
  // le PDF de ce que l’impression montrerait à cet instant : les classes d’impression sont posées, la zone à imprimer est prête
  async function pdfDeLImpression(titre) {
    const { depuisImpression } = await chargerPdfMaison();
    const blob = await depuisImpression({ titre });
    const nom = String(titre).replace(/[\\/:*?"<>|]+/g, "").replace(/\s+/g, " ").trim().slice(0, 80) || "Mission";
    return new File([blob], `${nom}.pdf`, { type: "application/pdf" });
  }
  // dans un toucher : la feuille de partage s’ouvre avec le fichier prêt
  const partagerPret = (fichier, titre) => partagerFichier(fichier, titre).then((r) => { if (r === "impossible") bulle(PAS_DE_PARTAGE); return r; });
  // → "ok", "annule" (feuille refermée), "refus" (il faut un toucher juste avant) ou "impossible"
  async function partagerFichier(fichier, titre) {
    try {
      if (!navigator.share || !navigator.canShare || !navigator.canShare({ files: [fichier] })) return "impossible";
      await navigator.share({ files: [fichier], title: titre });
      return "ok";
    } catch (err) {
      return err && err.name === "AbortError" ? "annule" : err && err.name === "NotAllowedError" ? "refus" : "impossible";
    }
  }
  let invitation = null; // proposition d’installation du navigateur (Android, ordinateur)
  function majInstallation() {
    document.querySelectorAll("[data-installer]").forEach((e) => { e.hidden = installee(); });
    document.querySelectorAll("[data-invitation]").forEach((e) => { e.hidden = !invitation || installee(); });
  }
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); invitation = e; majInstallation(); });
  window.addEventListener("appinstalled", () => { invitation = null; majInstallation(); });
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-action-installer]");
    if (b && invitation) {
      e.preventDefault();
      const proposition = invitation;
      invitation = null;
      proposition.prompt();
      await proposition.userChoice.catch(() => null);
      majInstallation();
      return;
    }
    const p = e.target.closest("[data-partager]");
    if (p) {
      const lien = "https://mission.ka-ilei.com/";
      if (navigator.share) {
        navigator.share({ title: "Mission", text: "Études bibliques pour les petits groupes", url: lien }).catch(() => {});
      } else {
        try { await navigator.clipboard.writeText(lien); p.textContent = "Lien copié"; } catch (err) { prompt("Lien à copier :", lien); }
      }
    }
  });

  function application() {
    document.title = "L’application — Mission";
    const cas = {
      ios: `<section class="appli-cas"><h2>iPhone et iPad</h2><ol>
          <li>Ouvrez <strong>mission.ka-ilei.com</strong> avec <strong>Safari</strong>.</li>
          <li>Touchez le bouton <strong>Partager</strong> <span class="appli-icone">${icone.partager}</span>, en bas de l’écran (en haut sur iPad).</li>
          <li>Choisissez <strong>Sur l’écran d’accueil</strong>, puis <strong>Ajouter</strong>.</li></ol></section>`,
      android: `<section class="appli-cas"><h2>Téléphone Android</h2><ol>
          <li>Ouvrez <strong>mission.ka-ilei.com</strong> avec <strong>Chrome</strong>.</li>
          <li>Touchez le menu <strong>⋮</strong> en haut à droite, puis <strong>Installer l’application</strong> (parfois <strong>Ajouter à l’écran d’accueil</strong>).</li>
          <li>Confirmez : l’icône Mission apparaît avec les autres applications.</li></ol></section>`,
      ordinateur: `<section class="appli-cas"><h2>Ordinateur</h2><ol>
          <li>Ouvrez le site avec <strong>Chrome</strong> ou <strong>Edge</strong>.</li>
          <li>Cliquez sur l’icône d’installation, à droite de la barre d’adresse, puis sur <strong>Installer</strong>.</li></ol></section>`,
    };
    const ordre = [appareil, ...["ios", "android", "ordinateur"].filter((a) => a !== appareil)];
    const lourdes = "caches" in window ? B.series.filter(serieLourde) : [];
    app.innerHTML = `
      ${tete({ photo: "quete-certitude-8", x: 60, y: 40, gx: 60, gy: 45, etapes: [["Accueil", "#/"], ["L’application"]], titre: "L’application Mission",
        chapeau: "Elle s’ouvre depuis son icône, en plein écran, se met à jour toute seule, et les études s’y lisent sans réseau." })}
      <div class="page page-appli">
        <div class="appli-mise">
          <div class="appli-texte">
            ${installee()
              ? '<p class="appli-ok">L’application est installée sur cet appareil.</p>'
              : `<p class="appli-installer" data-invitation hidden><button type="button" class="doc principal" data-action-installer>${icone.appli}Installer l’application</button></p>`}
            ${ordre.map((a) => cas[a]).join("")}
            <section class="appli-garde" id="sans-reseau" aria-labelledby="garde-titre">
              <h2 id="garde-titre">Sans réseau</h2>
              <p class="appli-garde-etat" data-garde-detail></p>
              <div class="garde-barre" aria-hidden="true" hidden><span></span></div>
              <p class="appli-garde-action"><button type="button" class="doc principal" data-garde-lancer hidden>${icone.horsLigne}Tout garder maintenant</button></p>
              ${lourdes.length ? `<h3>À garder vous-même, avec une bonne connexion</h3>
              <ul class="appli-lourdes">${lourdes.map((x) => `<li>
                <span class="appli-lourde-nom"><a href="#/serie/${x.id}">${fr(x.titre)}</a>
                  <small>${compteSerie(x)}, ${taille(poidsDe(docsSansTexte(x)))} : trop lourd pour être pris d’office</small></span>
                <span class="serie-hors-ligne" data-serie="${x.id}">${boutonHorsLigne(x)}</span></li>`).join("")}</ul>` : ""}
              <p class="appli-note">Dans un document, « Télécharger » en met une copie dans les fichiers du téléphone.</p>
            </section>
          </div>
          <aside class="appli-partage" aria-labelledby="partage-titre">
            <h2 id="partage-titre">Faire connaître l’application</h2>
            <img src="assets/icones/qr-mission.svg" alt="Code QR qui ouvre mission.ka-ilei.com" width="200" height="200">
            <p>À scanner avec l’appareil photo du téléphone : il ouvre <strong>mission.ka-ilei.com</strong>, d’où l’on installe l’application.</p>
            <button type="button" class="doc" data-partager>${icone.partager}Partager le lien</button>
          </aside>
        </div>
      </div>`;
    majInstallation();
    return true;
  }

  // ---------- pages ----------
  function accueil() {
    document.title = "Mission — études bibliques pour les petits groupes";
    const etapes = B.niveaux.map((n, rang) => {
      const ss = seriesDe(n.id);
      return `<section class="etape etape-${n.id}${n.parallele ? " etape-parallele" : ""}" aria-labelledby="etape-${n.id}">
          <header class="etape-tete">
            <span class="etape-picto" aria-hidden="true">${picto(n.id)}</span>
            <div>
              <h2 class="etape-titre" id="etape-${n.id}"><a href="#/niveau/${n.id}">${n.num}. ${fr(n.titre)}</a></h2>
              <p class="etape-texte">${n.parallele ? `<strong>${fr(n.parallele)}.</strong> ` : ""}${fr(n.texte)}${n.invite ? ` <strong>${fr(n.invite)}</strong>` : ""}</p>
              <a class="etape-tout" href="#/niveau/${n.id}">${pluriel(ss.length, "série", "séries")}, ${pluriel(nbEtudes(ss), "étude", "études")}${chevronDroit}</a>
            </div>
          </header>
          <ul class="rayon-livrets" aria-label="Séries de l’étape ${n.num}">${ss.map((s, k) => `<li>${livret(s, rang === 0 && k < 3)}</li>`).join("")}
            <li class="rayon-fin"><a class="rayon-tout" href="#/niveau/${n.id}">${picto(n.id)}<span>Toute l’étape<small>${pluriel(ss.length, "série", "séries")}, ${pluriel(nbEtudes(ss), "étude", "études")}</small></span></a></li></ul>
        </section>`;
    }).join("");
    app.innerHTML = `
      <div class="accueil">
        <h1 class="cache" tabindex="-1">Les études</h1>
        <section class="couv couv-jour" data-du-jour aria-label="L’étude du jour" style="${styleCouv(LAGON)}">
          <div class="couv-dedans"><div class="couv-texte" aria-hidden="true"><span class="jour-attente"></span><span class="jour-attente"></span></div></div>
        </section>
        <div class="dedans accueil-chercher">
          <form class="recherche" role="search" action="#/chercher">
            <label class="cache" for="q-accueil">Chercher une étude par sujet, titre ou personnage</label>
            <div class="champ">${loupe}<input id="q-accueil" name="q" type="search" autocomplete="off"
              placeholder="prière, sabbat, Jean 3:16…" enterkeyhint="search"><button type="submit">Chercher</button></div>
          </form>
        </div>
        ${reprise()}
        ${rangeePourQui()}
        <div class="dedans etapes" id="etudes">${etapes}</div>
        ${bd.etagere()}
        ${etagereShorts()}
        ${outilsAccueil()}
        ${aideAccueil()}
      </div>`;
    app.querySelector(".recherche").addEventListener("submit", (e) => {
      e.preventDefault();
      location.hash = "#/chercher/" + encodeURIComponent(e.target.q.value.trim());
    });
    remplirEtagere();
    majInstallation();
    return true;
  }

  // les outils, en tuiles ; ce qui attend aujourd’hui est dit sur la tuile
  function outilsAccueil() {
    const enCours = enPriere(journal.lire()).length;
    const dus = aRevoir(versets.lire()).length;
    const seance = (p) => { const r = rencontre.lire(p); return r && !r.fin ? '<span class="signal">Rencontre en cours</span>' : ""; };
    const tuiles = [
      ["#/priere", icone.priere, "Journal de prière", enCours ? `<span class="signal">${pluriel(enCours, "requête", "requêtes")} en prière</span>` : "Vos requêtes, et les réponses de Dieu"],
      ["#/versets", icone.cartes, "Mémoriser les versets", dus ? `<span class="signal">${pluriel(dus, "verset", "versets")} à revoir</span>` : "Par cœur, un peu chaque jour"],
      ["#/bible", icone.bible, "La Bible", "Louis Segond 1910, et la King James"],
      ["#/carnet", icone.carnet, "Mon carnet", "Vos réponses, vos notes, vos passages surlignés"],
      ["#/groupe/care", icone.coeur, "Animer un Care group", seance(PROFILS.care) || "Avec des invités : le déroulé, le minuteur, le bilan"],
      ["#/groupe/fast", icone.groupe, "Animer un groupe FAST", seance(PROFILS.fast) || "Les binômes, le minuteur, le bilan"],
      ["#/inviter", icone.inviter, "Inviter un ami", "Un message, un code QR, des cartes à imprimer"],
      ["#/application", icone.appli, "L’application", installee() ? "Installée sur cet appareil" : "À installer : elle marche sans réseau"],
    ];
    return `<section class="dedans outils" aria-labelledby="outils-titre">
        <h2 class="bloc-titre" id="outils-titre">Prier, apprendre, partager</h2>
        <ul class="outils-grille">${tuiles.map(([lien, ic, nom, texte]) => `<li><a class="outil-tuile" href="${lien}">${ic}<strong>${fr(nom)}</strong><span>${texte.startsWith("<") ? texte : fr(texte)}</span></a></li>`).join("")}</ul>
        <div class="accueil-pied">
          <a class="lien-appli" href="#/application" data-installer data-action-installer>${icone.appli}Installer l’application ${appareil === "ordinateur" ? "sur cet ordinateur" : "sur ce téléphone"}</a>
          <a class="accueil-garde" href="#/application" data-garde hidden></a>
        </div>
      </section>`;
  }

  const AIDE_ACCUEIL = [
    ["Une série, dans l’ordre", "Chaque étape regroupe plusieurs séries. On suit une série dans l’ordre, une étude par rencontre."],
    ["Fiche du participant, guide de l’animateur", "La fiche du participant a le texte de l’étude, les versets à lire et les questions. Le guide de l’animateur ajoute les réponses, les questions à poser et le déroulement."],
    ["Lire, écrire, surligner", "Le texte s’adapte à l’écran : on choisit la taille, le fond (clair, sépia, nuit), on fait défiler ou on tourne les pages. On écrit ses réponses sous les questions, on surligne, on note. Toucher une référence affiche le verset."],
    ["Imprimer, télécharger", "Le bouton Imprimer est sur chaque étude : le document d’origine, ou ce qu’on lit avec ses réponses. L’original reste disponible en PDF."],
    ["Partager", "Chaque série et chaque étude ont leur propre lien : envoyez-le pour inviter quelqu’un."],
  ];
  const aideAccueil = () => `<section class="dedans aide-bloc" aria-labelledby="aide-titre">
        <h2 class="bloc-titre" id="aide-titre" style="margin-bottom:.7rem">Comment s’en servir</h2>
        ${AIDE_ACCUEIL.map(([q, r]) => `<details><summary>${fr(q)}${chevronBas}</summary><p>${fr(r)}</p></details>`).join("")}
      </section>`;

  // dernière étude lue en mode lecture : la reprendre où on s’était arrêté, ou passer à la suivante
  function cibleReprise() {
    const f = memoire.lire("mission.derniere", "");
    const e = f && aTexte(f) && documents.get(f);
    if (!e) return null;
    const pos = Math.min(1, Math.max(0, Number(memoire.lire(`mission.pos.${f}`, "0")) || 0));
    if (pos < 0.98) return { f, e, pos, etiquette: "Reprendre votre lecture" };
    const apres = suivant(e);
    if (!apres || !apres.d.f || !aTexte(apres.d.f)) return null;
    return { f: apres.d.f, e: documents.get(apres.d.f), pos: 0, etiquette: "Étude suivante" };
  }
  function reprise() {
    const cible = cibleReprise();
    if (!cible) return "";
    const { s, l, j } = cible.e;
    const ou = j ? `Semaine ${l.num} · ` : l && l.num ? `Étude ${l.num} · ` : "";
    const pct = Math.round(cible.pos * 100);
    return `<div class="dedans reprise">
      <a class="reprise-lien" href="#/lire/${esc(cible.f)}">
        ${image((l && l.image) || photoSerie(s), "", false, true)}
        <span class="reprise-etiquette">${cible.etiquette}${pct ? ` · ${pct} % lu` : ""}</span>
        <span class="reprise-titre">${fr(titreDoc(cible.e))}</span>
        <span class="reprise-ou">${esc(ou)}${fr(s.titre)}</span>
        <span class="anneau" style="--pct:${pct}" aria-hidden="true">${chevronDroit}</span>
      </a>
    </div>`;
  }

  // ---------- études terminées (gardées sur l’appareil, clé mission.faites) ----------
  // une étude = une leçon d’une série ; sa clé : le chemin de sa fiche du participant
  const cleLecon = (l) => {
    const d = l.docs.find((x) => x.f && x.role !== "animateur") || l.docs.find((x) => x.f);
    return d ? d.f : null;
  };
  // document qui ouvre une étude : sa première leçon du jour, sinon la fiche du participant
  const docLecon = (l) => (aDesJours(l) && l.jours[0].docs[0].f ? l.jours[0].docs[0]
    : l.docs.find((x) => x.f && x.role !== "animateur") || l.docs.find((x) => x.f) || null);
  const faites = {
    lire() {
      try {
        const o = JSON.parse(memoire.lire("mission.faites", "{}"));
        return o && typeof o === "object" && !Array.isArray(o) ? o : {};
      } catch (e) { return {}; }
    },
    a(l) { const k = cleLecon(l); return !!(k && this.lire()[k]); },
    mettre(l, oui) {
      const k = cleLecon(l);
      if (!k) return;
      const o = this.lire();
      if (oui) o[k] = o[k] || new Date().toISOString().slice(0, 10);
      else delete o[k];
      memoire.ecrire("mission.faites", JSON.stringify(o));
    },
    nombre(s) { const o = this.lire(); return s.lecons.filter((l) => { const k = cleLecon(l); return k && o[k]; }).length; },
  };
  // avancement d’une série (au moins deux études) : combien sont terminées, et l’étude à suivre
  function progressionSerie(s) {
    const total = s.lecons.length;
    if (total < 2) return "";
    const n = faites.nombre(s);
    const prochaine = s.lecons.find((l) => !faites.a(l) && docLecon(l));
    const d = prochaine && docLecon(prochaine);
    const nom = prochaine ? (prochaine.num ? `Étude ${prochaine.num} · ` : "") + prochaine.titre : "";
    const etat = n === total
      ? `<p class="progression-texte progression-fini">${icone.coche}Série terminée : les ${total} études</p>`
      : n ? `<p class="progression-texte"><strong>${n}</strong> ${n > 1 ? "études terminées" : "étude terminée"} sur ${total}</p>
          <span class="progression-barre" aria-hidden="true"><span style="width:${Math.round((n / total) * 100)}%"></span></span>` : "";
    return `${etat}${d ? `<p class="progression-suite"><a class="bt-or" ${cible(d)} aria-label="${n ? "Continuer" : "Commencer"} : ${esc(nom)}">${n ? "Continuer" : "Commencer"}${chevronDroit}</a>
        <span class="progression-nom" aria-hidden="true">${fr(nom)}</span></p>` : ""}`;
  }

  function avanceSerie(s) {
    const n = s.lecons.length > 1 ? faites.nombre(s) : 0;
    if (!n) return "";
    const total = s.lecons.length;
    return `<span class="serie-avance"><span class="progression-barre" aria-hidden="true"><span style="width:${Math.round((n / total) * 100)}%"></span></span>
      ${n === total ? "Série terminée" : `${n} sur ${total} terminée${n > 1 ? "s" : ""}`}</span>`;
  }

  // liens vers les deux sortes de petits groupes (accueil, étapes, « Par où commencer ? », #/groupe)
  const carteGroupe = (sorte, etat) => {
    const p = PROFILS[sorte];
    const r = etat && rencontre.lire(p);
    return `<a class="carte-groupe carte-${p.id}" href="#/groupe/${p.id}">
      <span class="carte-groupe-icone">${p.icone}</span>
      <span class="carte-groupe-texte"><span class="carte-groupe-titre">${fr(p.question)}</span>
        <span>${fr(p.carte)}</span>${r && !r.fin ? `<span class="carte-groupe-etat">${icone.horloge}Rencontre en cours</span>` : ""}</span>
      ${chevronDroit}
    </a>`;
  };

  const carteInviter = () => `<a class="carte-groupe" href="#/inviter">
      <span class="carte-groupe-icone">${icone.inviter}</span>
      <span class="carte-groupe-texte"><span class="carte-groupe-titre">Inviter un ami</span>
        <span>Un message avec le lien, un code QR à scanner, des cartes d’invitation à imprimer.</span></span>
      ${chevronDroit}
    </a>`;
  // partager un lien : la feuille de partage du téléphone, sinon le texte copié
  async function partagerLien(titre, texte, lien) {
    if (navigator.share) {
      try { await navigator.share({ title: titre, text: texte, url: lien }); return; } catch (e) { if (e && e.name === "AbortError") return; }
    }
    await copierTexte(`${texte}\n${lien}`);
  }

  // photo de chaque étape, avec son cadrage sur téléphone (x, y) et sur grand écran (gx, gy)
  const PHOTO_ETAPE = {
    connaitre: { photo: "niveau-connaitre", x: 50, y: 60, gx: 50, gy: 62 },
    grandir: { photo: "niveau-grandir", x: 52, y: 50, gx: 50, gy: 55 },
    murir: { photo: "niveau-murir", x: 78, y: 40, gx: 50, gy: 40 },
    disciple: { photo: "serie-disciple-incroyable", x: 92, y: 55, gx: 60, gy: 60 },
  };
  // une série en ligne : son livret à gauche, ce qu’elle contient à droite (« pourquoi » : dans un parcours, #/pour)
  function ligneSerie(s, pourquoi, rang) {
    const c = couvSerie(s);
    return `<li><a class="serie-ligne" href="#/serie/${s.id}">
        <span class="livret-couv" style="${styleCouv(c.t)}" aria-hidden="true"><img src="assets/images/livrets/${s.id}.webp" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)"></span>
        <span class="serie-corps">
          <span class="serie-titre">${rang ? `<span class="serie-rang" aria-hidden="true">${rang}</span>` : ""}${fr(s.titre)}</span>
          <span class="serie-texte">${fr(pourquoi || s.texte)}</span>
          <span class="serie-compte">${compteSerie(s)}${s.note && !pourquoi ? ` · ${fr(s.note)}` : ""}</span>
          ${avanceSerie(s)}
        </span>
      </a></li>`;
  }

  function niveau(id) {
    const n = niveaux[id];
    if (!n) return introuvable();
    const ss = seriesDe(id);
    document.title = `${n.titre} — Mission`;
    marquerNav(id);
    const commencees = ss.filter((s) => s.lecons.length > 1 && faites.nombre(s) > 0 && faites.nombre(s) < s.lecons.length);
    app.innerHTML = `
      ${tete({ ...PHOTO_ETAPE[id], classe: "", etapes: [["Accueil", "#/"], [n.verbe]], titre: `${n.num}. ${fr(n.titre)}`,
        chapeau: `${fr(n.texte)}${n.invite ? ` <strong>${fr(n.invite)}</strong>` : ""}${n.parallele ? ` <strong>${fr(n.parallele)}, <a href="#/niveau/murir">Mûrir en Jésus-Christ</a>.</strong>` : ""}`,
        suite: `<p class="couv-compte">${pluriel(ss.length, "série", "séries")}, ${pluriel(nbEtudes(ss), "étude", "études")}</p>` })}
      <div class="page page-niveau">
        ${commencees.length ? `<h2 class="section-titre">En cours</h2><ul class="series-lignes">${commencees.map((s) => ligneSerie(s)).join("")}</ul>
          <h2 class="section-titre">Toutes les séries</h2>` : '<h2 class="cache">Les séries</h2>'}
        <ul class="series-lignes">${ss.filter((s) => !commencees.includes(s)).map((s) => ligneSerie(s)).join("")}</ul>
        ${id === "disciple" || id === "connaitre" ? `<div class="niveau-groupe">${carteGroupe(id === "disciple" ? "fast" : "care")}</div>` : ""}
        ${autresEtapes(id)}
      </div>`;
    return true;
  }
  // en bas d’une étape : les trois autres
  const autresEtapes = (id) => `<nav class="autres-etapes" aria-label="Les autres étapes">${B.niveaux.filter((n) => n.id !== id).map((n) =>
    `<a class="etape-${n.id}" href="#/niveau/${n.id}"><span class="etape-picto" aria-hidden="true">${picto(n.id)}</span><span>${n.num}. ${fr(n.titre)}</span>${chevronDroit}</a>`).join("")}</nav>`;

  function serie(id) {
    const s = series[id];
    if (!s) return introuvable();
    const n = niveaux[s.niveau];
    document.title = `${s.titre} — Mission`;
    marquerNav(n.id);
    const c = couvSerie(s);
    // un seul document dans la série : il s’ouvre depuis la photo
    const seul = s.lecons.length === 1 && s.lecons[0].docs.length === 1 ? s.lecons[0].docs[0]
      : !s.lecons.length && s.ressources.length === 1 ? s.ressources[0] : null;
    const ressources = s.ressources.length && !(seul && !s.lecons.length)
      ? `<section class="ressources" aria-labelledby="ressources-titre">
          <h2 id="ressources-titre">${s.lecons.length ? "Pour bien commencer" : "Les documents"}</h2>
          <ul>${s.ressources.map((d) => `<li>${bouton(d, d.titre, false)}</li>`).join("")}</ul>
        </section>`
      : "";
    let liste = "";
    if (s.lecons.length && !seul) {
      let legende = "";
      if (s.lecons.some((l) => l.docs.length > 1)) {
        // les boutons affichés : une étude découpée jour par jour montre « Leçons du jour » à la place de « Participant »
        const vusIci = new Set(s.lecons.flatMap((l) => (aDesJours(l) ? ["Leçons du jour"] : [])
          .concat(l.docs.filter((d) => !(aDesJours(l) && d.role === "participant")).map((d) => COURTS[d.libelle] || d.libelle))));
        const phrases = Object.keys(AIDE).filter((k) => vusIci.has(k)).map((k) => AIDE[k]);
        if (phrases.length) legende = `<p class="legende">${fr(phrases.join(" ; "))}.</p>`;
      }
      let groupe = null;
      let ouvert = false;
      s.lecons.forEach((l) => {
        if ((l.groupe || null) !== groupe) {
          if (ouvert) liste += "</ol>";
          groupe = l.groupe || null;
          if (groupe) liste += `<h3 class="groupe-titre">${fr(groupe)}</h3>`;
          liste += '<ol class="etudes">';
          ouvert = true;
        }
        liste += etude(l, s);
      });
      if (ouvert) liste += "</ol>";
      liste = `<section class="serie-etudes" aria-labelledby="etudes-titre">
            <h2 id="etudes-titre" class="section-titre">${toutesPresentations(s) ? "Les présentations" : "Les études"}</h2>
            ${legende}${liste}
          </section>`;
    }
    const voisines = seriesDe(n.id).filter((x) => x.id !== s.id);
    app.innerHTML = `
      ${tete({ photo: c.g, large: c.g.replace("shorts/", ""), x: c.x, y: c.y, gx: c.gx, gy: c.gy, teinte: c.t, classe: "couv-serie",
        etapes: [["Accueil", "#/"], [n.verbe, `#/niveau/${n.id}`], [s.titre]], titre: fr(s.titre),
        suite: `<p class="couv-compte">${compteSerie(s)}${s.note ? ` · ${fr(s.note)}` : ""}</p>
            ${seul ? `<div class="couv-actions"><a class="bt-or" ${cible(seul)}>${s.lecons.length ? "Lire l’étude" : "Ouvrir le document"}${chevronDroit}</a></div>` : ""}
            <div class="serie-progression">${progressionSerie(s)}</div>` })}
      <div class="page page-serie${poserPalettePage(c.t) ? " palette" : ""}">
        <div class="serie-mise">
          <p class="chapeau serie-presentation">${fr(s.texte)}</p>
          <div class="serie-cote">
            <div class="serie-outils">
              <button type="button" class="serie-outil" data-partager-serie>${icone.partager}<span>Partager</span></button>
              <a class="serie-outil" href="#/inviter/${s.id}">${icone.qr}<span>Inviter, code QR</span></a>
              ${docsLivret(s).length > 1 ? `<button type="button" class="serie-outil" data-livret="A4">${icone.imprimer}<span>Imprimer (A4)</span></button>
                <button type="button" class="serie-outil" data-livret="A5">${icone.livre}<span>Livret A5 à plier</span></button>` : ""}
              <span class="serie-hors-ligne" data-serie="${s.id}">${boutonHorsLigne(s)}</span>
            </div>
            ${ressources}
          </div>
          ${liste}
        </div>
        ${voisines.length ? `<section class="serie-voisines" aria-labelledby="voisines-titre">
          <h2 class="section-titre" id="voisines-titre">Dans la même étape</h2>
          <ul class="rayon-livrets">${voisines.map((x) => `<li>${livret(x)}</li>`).join("")}</ul>
        </section>` : ""}
      </div>`;
    app.querySelector(".page-serie").addEventListener("click", (ev) => {
      if (ev.target.closest("[data-partager-serie]")) { partagerLien(s.titre, `${s.titre} : ${s.texte}`, lienPartage(s.id)); return; }
      const lv = ev.target.closest("[data-livret]");
      if (lv) {
        if (lv.getAttribute("aria-busy")) return;
        imprimerLivret({ titre: s.titre, sousTitre: compteSerie(s), texte: s.texte, image: photoSerie(s), lien: `${SITE}#/serie/${s.id}`, docs: docsLivret(s),
          format: lv.dataset.livret === "A5" ? "A5" : "A4" }, lv);
        return;
      }
      const b = ev.target.closest("[data-faite]");
      if (!b) return;
      const l = s.lecons.find((x) => cleLecon(x) === b.dataset.faite);
      if (!l) return;
      const oui = b.getAttribute("aria-pressed") !== "true";
      faites.mettre(l, oui);
      b.setAttribute("aria-pressed", String(oui));
      b.closest(".etude").classList.toggle("faite", oui);
      app.querySelector(".serie-progression").innerHTML = progressionSerie(s);
      bulle(oui ? "Étude marquée comme terminée" : "Étude remise à faire");
    });
    return true;
  }

  // ---------- recherche dans le texte des études (donnees/recherche.json, outils/recherche/) ----------
  const VERSION_RECHERCHE = "25";
  // mots trop courants pour aider (les mêmes que l’index, sans accents)
  const VIDES = new Set(("les des une aux mais donc car que qui quoi dont cet cette ces son ses sur sous leur leurs mon mes "
    + "ton tes notre nos votre vos ils elles nous vous lui pas plus moins tres bien tout tous toute toutes est sont etait "
    + "etaient ete etre avoir ont avait avaient sera seront fait faire peut doit dans par pour avec sans entre vers chez "
    + "comme quand comment pourquoi alors aussi ainsi meme encore deja ici cela ceci celui celle ceux celles quel quelle "
    + "quels quelles autre autres elle non oui apres avant puis etc lorsque parce selon chaque peu fois faits dit dire").split(" "));
  // texte en minuscules sans accents ; carte[i] : place, dans le texte d’origine, du i-ème caractère
  function aplatir(t) {
    let n = "";
    const carte = [];
    for (let i = 0; i < t.length; i++) {
      const c = t[i];
      const d = c === "œ" || c === "Œ" ? "oe" : c === "æ" || c === "Æ" ? "ae" : c.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      for (const x of d) { n += x; carte.push(i); }
    }
    return { n, carte };
  }
  // mots cherchés ; « sabbats », « prières » : on cherche le début du mot (sabbat…, prier…)
  function motsCherches(q) {
    return [...new Set(aplatir(q).n.split(/[^a-z0-9]+/))]
      .filter((m) => (/^\d+$/.test(m) ? m.length >= 3 : m.length >= 3 && !VIDES.has(m)))
      .map((m) => ({ m, debut: /^\d+$/.test(m) || m.length < 4 ? null : m.length >= 5 ? m.replace(/(es|s|x|e)$/, "") : m }));
  }
  // trouve ces mots dans un texte aplati : le mot est dans le groupe 2
  const motif = (mots) => new RegExp(`(^|[^a-z0-9])(${mots.map(({ m, debut }) => (debut ? `${debut}[a-z0-9]*` : `${m}(?![a-z0-9])`)).join("|")})`, "g");
  function* trouvailles(a, re) {
    re.lastIndex = 0;
    let m;
    while ((m = re.exec(a.n))) {
      const debut = m.index + m[1].length;
      yield [a.carte[debut], a.carte[m.index + m[0].length - 1] + 1];
    }
  }
  // un texte, ses mots trouvés dans <mark>
  function marquer(t, re) {
    let h = "";
    let i = 0;
    for (const [d, f] of trouvailles(aplatir(t), re)) {
      h += esc(t.slice(i, d)) + `<mark>${esc(t.slice(d, f))}</mark>`;
      i = f;
    }
    return h + esc(t.slice(i));
  }
  let indexTexte = null;
  function chargerIndexTexte() {
    if (!indexTexte) {
      indexTexte = fetch(`donnees/recherche.json?v=${VERSION_RECHERCHE}`)
        .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
        .then((d) => ({ docs: d.docs, mots: d.mots, cles: Object.keys(d.mots) }));
      indexTexte.catch(() => { indexTexte = null; });
    }
    return indexTexte;
  }
  // documents qui contiennent tous les mots, les plus riches d’abord
  function chercherTexte(ix, mots) {
    const parMot = mots.map(({ m, debut }) => {
      const compte = new Map();
      const cles = debut ? ix.cles.filter((k) => k.startsWith(debut)) : ix.mots[m] ? [m] : [];
      cles.forEach((k) => {
        const p = ix.mots[k];
        for (let i = 0; i < p.length; i += 2) compte.set(p[i], (compte.get(p[i]) || 0) + p[i + 1]);
      });
      return compte;
    });
    const [premier, ...autres] = parMot;
    const res = [];
    premier.forEach((n, doc) => {
      if (autres.every((c) => c.has(doc))) res.push({ f: ix.docs[doc], n: autres.reduce((t, c) => t + c.get(doc), n) });
    });
    return res.sort((x, y) => y.n - x.n);
  }
  // texte d’un document de lecture, pour l’extrait montré sous le résultat
  const textesDocs = new Map();
  function texteDoc(f) {
    if (!textesDocs.has(f)) {
      const p = fetch(adresseLecture(f))
        .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.text(); })
        .then((h) => {
          const doc = new DOMParser().parseFromString(`<div>${h}</div>`, "text/html");
          doc.querySelectorAll(".lec-credits, .lec-cache, textarea, script, style").forEach((x) => x.remove());
          doc.querySelectorAll("p, li, h2, h3, h4, td, th, dt, dd, figcaption, blockquote, div, .lec-q-num").forEach((x) => x.append(" "));
          const brut = doc.body.textContent.replace(/\s+/g, " ").trim();
          return { brut, a: aplatir(brut) };
        });
      p.catch(() => textesDocs.delete(f));
      textesDocs.set(f, p);
    }
    return textesDocs.get(f);
  }
  function extrait({ brut, a }, re) {
    const t = trouvailles(a, re).next().value;
    if (!t) return "";
    let g = Math.max(0, t[0] - 80);
    let d = Math.min(brut.length, t[1] + 120);
    if (g > 0) g = brut.indexOf(" ", g) + 1;
    if (d < brut.length) { const k = brut.lastIndexOf(" ", d); if (k > t[1]) d = k; }
    return `${g > 0 ? "… " : ""}${marquer(brut.slice(g, d), re)}${d < brut.length ? " …" : ""}`;
  }

  // ---------- pour qui ? quelle série proposer, selon la personne (#/pour, #/pour/<profil>) ----------
  // Pour chaque profil, un parcours : les séries dans l’ordre où les suivre, et pourquoi celle-là. « groupe » montre la
  // carte du Care group ou du groupe FAST ; « inviter », le lien pour envoyer l’invitation.
  const POUR_QUI = [
    { id: "decouvrir", court: "Je découvre", titre: "Je découvre la Bible", photo: "niveau-connaitre", y: 60,
      texte: "Vous ouvrez la Bible pour la première fois, ou vous y revenez. Commencez par Jésus, une étude à la fois.",
      series: [["prendre-vie", "Sept études simples pour les premiers pas : la prière, la Bible, la tentation."],
        ["vers-jesus", "Un livre court et chaleureux, à lire avec ses fiches."],
        ["fiabilite-bible", "Si vous vous demandez d’abord pourquoi faire confiance à ce livre."],
        ["quete-certitude", "Ensuite, des réponses aux grandes questions : la mort, le mal, l’avenir."]] },
    { id: "ami", court: "Avec un ami", titre: "J’étudie avec un ami", photo: "fast-formation-de-base-6", x: 60, y: 30, inviter: true, groupe: "care",
      texte: "Un voisin, un collègue, quelqu’un de la famille : des séries qui conviennent à des invités.",
      series: [["quete-certitude", "Trente études sur les grandes questions, une par rencontre."],
        ["historacles", "Chaque leçon part d’une histoire de la Bible : c’est facile à raconter."],
        ["rencontre-avec-jesus", "Nicodème, la femme au puits, Zachée : ceux que Jésus a rencontrés."],
        ["vivre-avec-jesus", "Le retour de Jésus, la mort, le baptême, le sabbat."]] },
    { id: "bapteme", court: "Le baptême", titre: "Je me prépare au baptême", photo: "explorateur-16", y: 40,
      texte: "Les vérités essentielles, puis ce qui aide à tenir dans une vie nouvelle.",
      series: [["explorateur", "Les bases de la foi en 18 études, de la Bible jusqu’au baptême."],
        ["vivre-avec-jesus", "Une vie confiée au Seigneur : son temps, ses biens, son corps."],
        ["cep-sarment", "Après le baptême : demeurer en Christ, jour après jour."]] },
    { id: "jeunes", court: "Les jeunes", titre: "Jeunes et jeunes adultes", photo: "secrets-prophetie-23", y: 40,
      texte: "Le moment des choix : ses objectifs, ses amitiés, celui ou celle avec qui l’on fera sa vie.",
      series: [["excellence", "Ses objectifs, ses étapes, ses relations : une série surtout pour les jeunes adultes."],
        ["frequentations", "Bien choisir son conjoint, et rester pur."],
        ["fast-kit-de-survie", "Cinq études, et un verset à apprendre par cœur chaque semaine."]] },
    { id: "couple", court: "Le couple", titre: "Fiancés et couples", photo: "serie-frequentations", y: 55,
      texte: "Avant de s’engager, puis au fil des années.",
      series: [["frequentations", "Trouver l’âme sœur, que rechercher chez un conjoint, pourquoi les relations se dégradent."],
        ["homme-de-dieu", "Pour le mari : le but du mariage, la responsabilité, le prêtre du foyer."],
        ["enfants", "Quand la famille s’agrandit."]] },
    { id: "parents", court: "Les parents", titre: "Pour les parents", photo: "shorts/enfants-4", large: "enfants-4", y: 30, gy: 30,
      texte: "Élever ses enfants dans la foi, du premier âge à l’école.",
      series: [["enfants", "Douze études : l’amour et la confiance, la discipline, le culte de famille, le sabbat."],
        ["homme-de-dieu", "Pour les pères : le prêtre du foyer."]] },
    { id: "hommes", court: "Les hommes", titre: "Entre hommes", photo: "serie-homme-de-dieu", x: 62, y: 45, gx: 60,
      texte: "Le mari, le père, le frère : devenir un homme de Dieu.",
      series: [["homme-de-dieu", "Cinq études : le but du mariage, l’autorité, le prêtre du foyer."],
        ["excellence", "Viser l’excellence avec Dieu, étape par étape."],
        ["convoitise", "Du sanctuaire à la maîtrise de soi. À suivre avec un frère de confiance."]] },
    { id: "victoire", court: "Un combat", titre: "Un combat à gagner", photo: "shorts/convoitise-6", large: "convoitise-6", y: 45,
      texte: "Une habitude, une tentation qui revient : Jésus libère. Avancez avec quelqu’un de confiance, jamais seul.",
      series: [["convoitise", "Sept études, du sanctuaire à la maîtrise de soi."],
        ["fast-kit-de-survie", "« Tacler la tentation », et un verset à apprendre chaque semaine."],
        ["cep-sarment", "Demeurer en Christ : c’est de là que vient le fruit."]] },
    { id: "propheties", court: "Les prophéties", titre: "Les prophéties", photo: "daniel-9", x: 20, y: 50, gx: 40,
      texte: "Daniel, l’Apocalypse, le sanctuaire : lire l’histoire à la lumière de la Bible.",
      series: [["historacles", "Pour commencer : une histoire de la Bible ouvre chaque vérité, de Daniel 2 au retour de Jésus."],
        ["daniel", "Le livre de Daniel, chapitre après chapitre."],
        ["sept-eglises", "Apocalypse 1 à 3 : les lettres aux sept Églises."],
        ["sanctuaire", "Le plan céleste, et la prophétie des 2300 jours."],
        ["secrets-prophetie", "Des présentations à projeter, pour une série de soirées."]] },
    { id: "approfondir", court: "J’approfondis", titre: "Membre depuis longtemps", photo: "quete-certitude-1", y: 40,
      texte: "Vous connaissez les bases : creusez plus loin.",
      series: [["sanctuaire", "Douze études, de l’autel des holocaustes à Jésus, notre souverain sacrificateur."],
        ["cep-sarment", "Jean 15, en dix études : demeurer en Christ et porter du fruit."],
        ["trinite", "Le Père, le Fils et le Saint-Esprit : études bibliques et articles."],
        ["daniel", "Le livre de Daniel, verset par verset."]] },
    { id: "servir", court: "Je veux servir", titre: "Former des disciples", photo: "serie-disciple-incroyable", x: 88, y: 60, gx: 60, gy: 60, groupe: "fast",
      texte: "Gagner des âmes, accompagner les nouveaux croyants, former d’autres disciples.",
      series: [["fast-kit-de-survie", "Le début du parcours FAST : cinq études."],
        ["fast-formation-de-base", "La suite : la veille du matin, l’épée de l’Esprit, le témoignage."],
        ["disciple-incroyable", "Treize semaines, une leçon par jour, avec le guide de l’animateur."],
        ["fast-tactiques-d-equipe", "Lancer un groupe qui forme des disciples."]] },
    { id: "animer", court: "J’anime", titre: "J’anime un petit groupe", photo: "fast-kit-de-survie-5", y: 60, groupe: "care", inviter: true,
      texte: "Des séries qui ont un guide de l’animateur : les réponses, les questions à poser, le déroulement.",
      series: [] },
  ];
  // « J’anime » : toutes les séries qui ont un guide de l’animateur, d’après le catalogue
  const avecGuide = () => B.series.filter((s) => s.lecons.length && s.lecons.filter((l) => l.docs.some((d) => d.role === "animateur")).length > s.lecons.length / 2)
    .map((s) => [s.id, s.resume || s.texte]);
  const photoPour = (p) => { const nom = p.photo.replace("shorts/", ""); return `assets/images/p/${encodeURIComponent(nom)}.webp`; };
  // sur l’accueil : les profils en photos rondes, à faire défiler
  const rangeePourQui = () => `<nav class="dedans pour" aria-labelledby="pour-titre">
        <h2 class="pour-titre" id="pour-titre">Une série pour chacun</h2>
        <ul class="pour-liste">
          <li class="pour-chercher"><a class="pour-lien outil-rond" href="#/chercher"><span class="pour-rond">${loupe}</span>Chercher</a></li>
          <li><a class="pour-lien guide" href="#/commencer"><span class="pour-rond">${icone.boussole}</span>Par où commencer ?</a></li>
          ${bd.rond()}
          ${POUR_QUI.map((p) => `<li><a class="pour-lien" href="#/pour/${p.id}"><span class="pour-rond"><img src="${photoPour(p)}" alt="" width="288" height="216" loading="lazy" decoding="async"
            style="object-position:${p.x ?? 50}% ${p.y ?? 50}%" onerror="reessayer(this)"></span>${fr(p.court)}</a></li>`).join("")}
        </ul>
      </nav>`;
  function pourPage(arg) {
    const p = POUR_QUI.find((x) => x.id === arg);
    if (arg && !p) return introuvable();
    if (!p) {
      document.title = "Une série pour chacun — Mission";
      app.innerHTML = `
      ${tete({ photo: "disciple-incroyable-5", y: 50, etapes: [["Accueil", "#/"], ["Une série pour chacun"]], titre: "Une série pour chacun",
        chapeau: "Pour vous, ou pour la personne que vous accompagnez : quelle série suivre, et dans quel ordre." })}
      <div class="page page-pour">
        <ul class="profils">${POUR_QUI.map((x) => `<li><a class="profil" href="#/pour/${x.id}"><img src="${photoPour(x)}" alt="" width="288" height="216" loading="lazy" decoding="async"
            style="object-position:${x.x ?? 50}% ${x.y ?? 50}%" onerror="reessayer(this)"><span><strong>${fr(x.titre)}</strong><span>${fr(x.texte)}</span></span></a></li>`).join("")}</ul>
        <p class="profils-guide"><a class="doc" href="#/commencer">${icone.boussole}Trouver avec trois questions</a></p>
      </div>`;
      return true;
    }
    document.title = `${p.titre} — Mission`;
    const parcours = (p.series.length ? p.series : avecGuide()).map(([sid, pourquoi]) => [series[sid], pourquoi]).filter(([s]) => s);
    const [premiere] = parcours[0];
    const lecon = premiere.lecons.find((l) => !faites.a(l) && docLecon(l)) || premiere.lecons[0];
    const d = lecon && docLecon(lecon);
    const ordre = p.series.length > 1;
    app.innerHTML = `
      ${tete({ photo: p.photo, large: p.large, x: p.x, y: p.y, gx: p.gx, gy: p.gy, classe: "", teinte: teinteDe(p.large || p.photo),
        etapes: [["Accueil", "#/"], ["Pour chacun", "#/pour"], [p.titre]], titre: fr(p.titre), chapeau: fr(p.texte),
        suite: d && ordre ? `<div class="couv-actions"><a class="bt-or" ${cible(d)}>Commencer${chevronDroit}</a>
            <span class="progression-nom">${fr(premiere.titre)}${lecon.num ? `, étude ${esc(lecon.num)}` : ""}</span></div>` : "" })}
      <div class="page page-pour">
        <h2 class="section-titre">${ordre ? "Dans cet ordre" : "Avec un guide de l’animateur"}</h2>
        <ol class="series-lignes">${parcours.map(([s, pourquoi], i) => ligneSerie(s, pourquoi, ordre ? i + 1 : 0)).join("")}</ol>
        <div class="pour-suite">${p.groupe ? carteGroupe(p.groupe) : ""}${p.inviter ? carteInviter() : ""}</div>
        <h2 class="section-titre">Pour quelqu’un d’autre</h2>
        <ul class="pour-liste">${POUR_QUI.filter((x) => x !== p).map((x) => `<li><a class="pour-lien" href="#/pour/${x.id}"><span class="pour-rond"><img src="${photoPour(x)}" alt="" width="288" height="216" loading="lazy" decoding="async"
            style="object-position:${x.x ?? 50}% ${x.y ?? 50}%" onerror="reessayer(this)"></span>${fr(x.court)}</a></li>`).join("")}</ul>
      </div>`;
    return true;
  }

  // ---------- recherche ----------
  // sans rien de tapé : des thèmes à toucher, en photo ; chacun lance la recherche
  const THEMES = [
    ["le retour de Jésus", "retour de Jésus", "vivre-avec-jesus-1"], ["la prière", "prière", "fast-formation-de-base-2"], ["le sabbat", "sabbat", "vivre-avec-jesus-4"],
    ["le baptême", "baptême", "explorateur-16"], ["la mort", "mort", "quete-certitude-16"], ["le pardon", "pardon", "explorateur-14"],
    ["le sanctuaire", "sanctuaire", "sanctuaire-4"], ["la famille", "famille", "enfants-4"], ["le Saint-Esprit", "Saint-Esprit", "quete-certitude-24"],
    ["la tentation", "tentation", "prendre-vie-2"], ["les prophéties", "prophétie", "daniel-9"], ["la santé", "santé", "quete-certitude-15"],
  ];
  const themesRecherche = () => `<section class="themes" aria-labelledby="themes-titre">
      <h2 class="section-titre" id="themes-titre">Chercher par thème</h2>
      <ul class="themes-grille">${THEMES.map(([nom, q, img]) => `<li><a class="theme" href="#/chercher/${encodeURIComponent(q)}" style="${styleCouv(teinteDe(img))}"><picture><source media="(min-width: 52rem)" srcset="assets/images/${img}.webp"><img src="assets/images/p/${img}.webp" alt="" width="288" height="216" loading="lazy" decoding="async" onerror="reessayer(this)"></picture><span>${fr(nom.charAt(0).toUpperCase() + nom.slice(1))}</span></a></li>`).join("")}</ul>
      <p class="recherche-aide">Ou tapez un personnage (<em>Nicodème</em>), un mot, une référence : <em>Jean 3:16</em>.</p>
    </section>`;
  let index = null;
  function construireIndex() {
    index = [];
    B.series.forEach((s) => {
      index.push({ type: "serie", s, cle: norm(s.titre + " " + s.texte) });
      s.lecons.forEach((l) => {
        index.push({ type: "etude", s, l, cle: norm(l.titre + " " + (l.sujet || "") + " " + (l.resume || "") + " " + s.titre) });
        // leçons du jour : retrouvées par leur titre seul (le nom de la série ramènerait toutes les leçons)
        (l.jours || []).forEach((j) => j.titre && index.push({ type: "jour", s, l, j, cle: norm(j.titre) }));
      });
    });
  }

  let titresTrouves = new Set(); // études déjà trouvées par leur titre
  let observateur = null;
  function chercher(q) {
    document.title = "Chercher une étude — Mission";
    app.innerHTML = `
      <div class="page page-recherche">
        ${fil([["Accueil", "#/"], ["Chercher une étude"]])}
        <h1 class="titre-page" tabindex="-1">Chercher une étude</h1>
        <form class="recherche-page" role="search">
          <div class="champ">${loupe}<input id="q" type="search" autocomplete="off" aria-label="Chercher une étude ou un verset"
            placeholder="sabbat, prière, Jean 3:16…" enterkeyhint="search" value="${esc(q)}"></div>
        </form>
        <div id="resultats"></div>
      </div>`;
    const champ = app.querySelector("#q");
    const zone = app.querySelector("#resultats");
    let minuterie = 0;
    const afficher = (texte) => {
      zone.innerHTML = resultats(texte);
      // une référence (« Jean 3:16 ») : le passage s’affiche en tête
      const carte = zone.querySelector(".bible-carte");
      if (carte) {
        brancherBiblePlus(carte, null);
        Bible.montrerPassage(carte, Bible.lireReference(texte));
      }
      clearTimeout(minuterie);
      minuterie = setTimeout(() => rechercheTexte(texte, zone), 220);
    };
    champ.addEventListener("input", () => {
      const texte = champ.value.trim();
      history.replaceState(history.state, "", "#/chercher/" + encodeURIComponent(texte));
      afficher(texte);
    });
    app.querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); champ.blur(); });
    // ouvrir un document trouvé dans le texte : ses passages y seront surlignés
    zone.addEventListener("click", (ev) => {
      const a = ev.target.closest("a[data-surligner]");
      if (a) { try { sessionStorage.setItem("mission.surligner", JSON.stringify({ f: a.dataset.surligner, q: champ.value.trim() })); } catch (e) { /* navigation privée */ } }
      const plus = ev.target.closest("[data-plus]");
      if (plus) afficherTexte(zone, Number(plus.dataset.plus));
    });
    afficher(q);
    return champ;
  }

  // la photo de l’étude à gauche de chaque résultat (à défaut, la couverture de sa série)
  const vignetteResultat = (s, l) => `<img class="resultat-img" src="${l && l.image ? imgPetit(l.image) : `assets/images/livrets/${s.id}.webp`}" alt="" width="288" height="216" loading="lazy" decoding="async" onerror="reessayer(this)">`;

  function resultats(q) {
    titresTrouves = new Set();
    if (!q) return themesRecherche();
    if (!index) construireIndex();
    // les petits mots (« le », « dans ») trouveraient tout
    const mots = norm(q).split(/\s+/).filter((m) => /\d/.test(m) || (m.length > 2 && !VIDES.has(m)));
    const trouves = mots.length ? index.filter((e) => mots.every((m) => e.cle.includes(m))) : [];
    trouves.forEach((e) => e.type === "etude" && titresTrouves.add(e.l));
    const lignes = trouves.slice(0, 60).map((e) => {
      const n = niveaux[e.s.niveau];
      if (e.type === "serie") {
        return `<li class="resultat">${vignetteResultat(e.s)}<a class="resultat-titre" href="#/serie/${e.s.id}">${fr(e.s.titre)}</a>
          <span class="resultat-ou">Série de ${compteSerie(e.s)}, étape ${esc(n.verbe)}</span></li>`;
      }
      if (e.type === "jour") {
        const t = titreJour(e.j);
        return `<li class="resultat">${vignetteResultat(e.s, e.l)}<a class="resultat-titre" ${cible(e.j.docs[0])}>${fr(t)}</a>
          <span class="resultat-ou">Semaine ${esc(e.l.num)}, ${fr(e.l.titre)}, de <a href="#/serie/${e.s.id}">${fr(e.s.titre)}</a>, étape ${esc(n.verbe)}</span></li>`;
      }
      const l = e.l;
      const nomComplet = (l.num ? `Étude ${l.num} : ` : "") + l.titre;
      // toute la ligne ouvre l’étude ; les boutons ne restent que s’il y a plusieurs documents (participant, animateur…)
      const boutons = l.docs.length === 1 ? ""
        : `<div class="etude-docs">${l.docs.map((d, i) => bouton(d, COURTS[d.libelle] || d.libelle, i === 0 && d.role !== "animateur", `${d.libelle} : ${nomComplet}`)).join("")}</div>`;
      return `<li class="resultat">${vignetteResultat(e.s, l)}<a class="resultat-titre" ${cible(docLecon(l) || l.docs[0])}>${fr(l.titre)}${sousTitre(l)}</a>
        <span class="resultat-ou">${l.num ? `Étude ${esc(l.num)} de ` : ""}<a href="#/serie/${e.s.id}">${fr(e.s.titre)}</a>, étape ${esc(n.verbe)}</span>
        ${boutons}</li>`;
    });
    const plus = trouves.length > 60 ? `<p class="recherche-aide">Les 60 premiers résultats sur ${trouves.length}. Ajoutez un mot pour préciser.</p>` : "";
    const titres = trouves.length
      ? `<h2 class="resultats-titre">Dans les titres <span class="compte">${pluriel(trouves.length, "résultat", "résultats")}</span></h2><ul class="resultats">${lignes.join("")}</ul>${plus}`
      : "";
    const verset = window.Bible && Bible.lireReference(q)
      ? `<section class="bible-carte" aria-labelledby="titre-verset">
          <div class="bible-carte-tete"><h2 id="titre-verset" class="bible-titre"></h2><p class="bible-version">Louis Segond 1910</p></div>
          <div class="bible-outils"><button type="button" class="bible-tout" aria-pressed="false" hidden>Voir tout le chapitre</button><a class="bible-ouvrir" href="#/bible" hidden>Ouvrir dans la Bible</a><a class="bible-strong" href="https://www.lueur.org/bible/" target="_blank" rel="noopener" aria-label="Bible Strong : ce passage avec les mots hébreux et grecs, sur Lueur.org" hidden><span>Bible Strong</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3h7v7M13 3 4 12"/></svg></a></div>
          <div class="bible-corps"><div class="bible-texte" aria-live="polite"></div><div class="bible-plus" hidden></div></div>
        </section>`
      : "";
    return `${verset}${titres}${bd.chercher(q)}<section class="recherche-texte" data-titres="${trouves.length}" aria-live="polite"></section>`;
  }

  // documents dont le texte contient les mots cherchés, avec un extrait chargé quand il devient visible
  let derniereRecherche = null;
  function rechercheTexte(q, zone) {
    const section = zone.querySelector(".recherche-texte");
    if (!section) return;
    const mots = motsCherches(q);
    const aucun = `<p class="vide">Aucune étude ne contient « ${esc(q)} ». Essayez un autre mot, ou parcourez les trois étapes depuis l’accueil.</p>`;
    const sansTitre = section.dataset.titres === "0";
    if (!q || zone.querySelector(".bible-carte")) return; // une référence : le passage suffit
    if (!mots.length) {
      if (sansTitre) section.innerHTML = '<p class="recherche-aide">Tapez un mot plus précis : <em>baptême</em>, <em>prière</em>, <em>sabbat</em>…</p>';
      return;
    }
    section.innerHTML = '<p class="recherche-aide">Recherche dans le texte des études…</p>';
    chargerIndexTexte().then((ix) => {
      if (!section.isConnected) return;
      const res = chercherTexte(ix, mots).filter((r) => {
        const e = documents.get(r.f);
        return e && !(e.l && !e.j && titresTrouves.has(e.l));
      });
      derniereRecherche = { res, re: motif(mots), vus: 0 };
      if (!res.length) { section.innerHTML = sansTitre ? aucun : ""; return; }
      section.innerHTML = `<h2 class="resultats-titre">Dans le texte des études <span class="compte">${pluriel(res.length, "document", "documents")}</span></h2>
        <ul class="resultats resultats-texte"></ul>`;
      afficherTexte(zone, 0);
    }).catch(() => {
      if (section.isConnected) section.innerHTML = '<p class="recherche-aide">La recherche dans le texte des études a besoin d’une connexion la première fois.</p>';
    });
  }

  function afficherTexte(zone, depuis) {
    const r = derniereRecherche;
    const liste = zone.querySelector(".resultats-texte");
    if (!r || !liste) return;
    const PAR = 30;
    const tranche = r.res.slice(depuis, depuis + PAR);
    const bout = zone.querySelector("[data-plus]");
    if (bout) bout.remove();
    liste.insertAdjacentHTML("beforeend", tranche.map(({ f, n }) => {
      const e = documents.get(f);
      const { d, s, l, j } = e;
      const ou = j ? `Semaine ${esc(l.num)}, ${fr(l.titre)}, de ` : l && l.num ? `Étude ${esc(l.num)} de ` : "";
      const genre = !j && l && l.docs.length > 1 ? ` · ${fr(d.libelle)}` : "";
      return `<li class="resultat" data-f="${esc(f)}">${vignetteResultat(s, l)}
        <a class="resultat-titre" href="#/lire/${esc(f)}" data-surligner="${esc(f)}">${fr(titreDoc(e))}</a>
        <span class="resultat-ou">${ou}<a href="#/serie/${s.id}">${fr(s.titre)}</a>${genre} · ${pluriel(n, "passage", "passages")}</span>
        <p class="resultat-extrait"></p></li>`;
    }).join(""));
    if (depuis + PAR < r.res.length) {
      liste.insertAdjacentHTML("afterend", `<button type="button" class="plus-resultats" data-plus="${depuis + PAR}">Voir ${pluriel(Math.min(PAR, r.res.length - depuis - PAR), "document", "documents")} de plus</button>`);
    }
    if (observateur) observateur.disconnect();
    observateur = new IntersectionObserver((entrees) => entrees.forEach((en) => {
      if (!en.isIntersecting) return;
      observateur.unobserve(en.target);
      const li = en.target;
      const re = r.re;
      texteDoc(li.dataset.f).then((t) => {
        const x = li.querySelector(".resultat-extrait");
        if (x && derniereRecherche === r) x.innerHTML = extrait(t, re);
      }).catch(() => {});
    }), { rootMargin: "250px" });
    liste.querySelectorAll("li[data-f]").forEach((li) => { if (!li.querySelector(".resultat-extrait").innerHTML) observateur.observe(li); });
  }

  function introuvable() {
    document.title = "Page introuvable — Mission";
    app.innerHTML = `${tete({ photo: "serie-excellence", x: 60, y: 45, gx: 60, gy: 40, etapes: [["Accueil", "#/"], ["Page introuvable"]], titre: "Cette page n’existe pas",
        chapeau: "Le lien est peut-être ancien. Toutes les études sont rangées dans les étapes de l’accueil." })}
      <div class="page page-perdue">
        <p class="grp-boutons"><a class="doc principal" href="#/">Revenir à l’accueil</a><a class="doc" href="#/chercher">Chercher une étude</a></p></div>`;
    return true;
  }

  // ---------- lecteur de documents ----------
  let pdfjs = null; // promesse : { lib, vue }
  function chargerPdfjs() {
    if (!pdfjs) {
      const url = (f) => new URL(`lecteur/${f}?v=${VERSION_PDFJS}`, document.baseURI).href;
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = url("pdf_viewer.min.css");
      document.head.append(css);
      pdfjs = (async () => {
        const lib = await import(url("pdf.min.js"));
        lib.GlobalWorkerOptions.workerSrc = url("pdf.worker.min.js");
        await import(url("pdf_viewer.min.js"));
        return { lib, vue: globalThis.pdfjsViewer };
      })();
      pdfjs.catch(() => { pdfjs = null; css.remove(); });
      // une page encore en train d'être dessinée quand on quitte le PDF : pdf.js le signale comme une erreur, sans conséquence
      window.addEventListener("unhandledrejection", (ev) => { if (/Worker was (terminated|destroyed)/.test(String(ev.reason && ev.reason.message))) ev.preventDefault(); });
    }
    return pdfjs;
  }

  let lecture = null; // document ouvert : { ac, tache, viewer }
  function fermerLecteur() {
    viderImpression();
    if (!lecture) return;
    lecture.ac.abort();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    try { lecture.viewer && lecture.viewer.setDocument(null); } catch (e) { /* déjà fermé */ }
    if (lecture.tache) lecture.tache.destroy().catch(() => {});
    lecture = null;
  }

  function lire(f) {
    const e = documents.get(f);
    if (!e) return introuvable();
    const { d, s } = e;
    const titre = titreDoc(e);
    const detail = detailDoc(e);
    const pdf = fichierPdf(d);
    document.title = `${titre}${!e.j && e.l && e.l.docs.length > 1 ? ` — ${d.libelle}` : ""} — Mission`;
    const telecharger = d.original
      ? `<details class="menu-telecharger">
          <summary class="lecteur-bouton" aria-label="Télécharger">${icone.telecharger}<span>Télécharger</span></summary>
          <div class="menu">
            <a href="${pdf}" download="${esc(nomFichier(e))}">PDF<span>${taille(d.o)}</span></a>
            <a href="${esc(d.original.url)}" ${d.format === "Excel" ? "download" : ""}>${
              d.format === "Excel" ? "Tableau Excel d’origine" : "PowerPoint d’origine, avec les animations"}<span>${taille(d.original.o)}</span></a>
          </div>
        </details>`
      : `<a class="lecteur-bouton" href="${pdf}" download="${esc(nomFichier(e))}" aria-label="Télécharger le PDF, ${taille(d.o)}">${icone.telecharger}<span>Télécharger</span></a>`;
    app.innerHTML = `
      <div class="lecteur">
        <div class="lecteur-barre">
          ${lienRetour(s, f)}
          <div class="lecteur-titres">
            <h1 class="lecteur-titre" tabindex="-1">${fr(titre)}</h1>
            ${detail ? `<p class="lecteur-detail">${fr(detail)}</p>` : ""}
          </div>
          <div class="lecteur-actions">
            ${aTexte(f) ? `<a class="lecteur-bouton" href="#/lire/${esc(f)}" aria-label="Mode lecture : le texte adapté à l’écran">${icone.lecture}<span>Mode lecture</span></a>` : ""}
            <button type="button" class="lecteur-bouton lecteur-projeter" aria-label="Projeter en plein écran, une ${estPresentation(d) ? "diapositive" : "page"} à la fois" hidden>${icone.projeter}<span>Projeter</span></button>
            <button type="button" class="lecteur-bouton" data-ouvrir="imprimer" aria-label="Imprimer">${icone.imprimer}<span>Imprimer</span></button>
            ${telecharger}
          </div>
        </div>
        <div class="lecteur-zone">
          <div class="lecteur-chargement" hidden><span></span></div>
          <div class="lecteur-defile" tabindex="0" aria-label="${esc(titre)}">
            <div class="pdfViewer"></div>
          </div>
          <p class="lecteur-etat" role="status">Ouverture du document…</p>
          <div class="lecteur-outils" hidden>
            <button type="button" class="outil" data-action="moins" aria-label="Réduire">${icone.moins}</button>
            <span class="lecteur-page" aria-hidden="true"><span class="lecteur-num">1</span> / <span class="lecteur-total">${d.p || ""}</span></span>
            <button type="button" class="outil" data-action="plus" aria-label="Agrandir">${icone.plus}</button>
            <button type="button" class="outil" data-action="ajuster" aria-label="Ajuster à la largeur">${icone.ajuster}</button>
          </div>
        </div>
        <div class="voile-lecture" hidden></div>
        ${panneauImpression(e, false)}
      </div>`;
    const session = (lecture = { ac: new AbortController(), tache: null, viewer: null });
    brancherPanneaux(app.querySelector(".lecteur"), session.ac.signal);
    brancherImpression(app.querySelector(".lecteur"), e, session.ac.signal);
    const menu = app.querySelector(".menu-telecharger");
    if (menu) {
      const { signal } = session.ac;
      document.addEventListener("click", (ev) => { if (!menu.contains(ev.target)) menu.open = false; }, { signal });
      menu.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape") { menu.open = false; menu.querySelector("summary").focus(); }
      }, { signal });
    }
    ouvrir(e, session);
    return true;
  }

  async function ouvrir(e, session) {
    const { d } = e;
    const zone = app.querySelector(".lecteur-zone");
    const defile = zone.querySelector(".lecteur-defile");
    const etat = zone.querySelector(".lecteur-etat");
    const barre = zone.querySelector(".lecteur-chargement");
    const outils = zone.querySelector(".lecteur-outils");
    const numero = zone.querySelector(".lecteur-num");
    const total = zone.querySelector(".lecteur-total");
    const projeter = app.querySelector(".lecteur-projeter");
    const { signal } = session.ac;
    const pdf = new URL(fichierPdf(d), document.baseURI).href;
    let minuterie = 0; // la barre de chargement n’apparaît que si l’ouverture dure

    // le réseau a manqué : la page ou le document n’a pas répondu (PDF.js rend alors un état 0 ou « Failed to fetch »)
    const reseauManque = (err) => navigator.onLine === false || !!(err && (err.status === 0 || /fetch|network|import|load/i.test(String(err.message || err))));
    const echec = (err) => {
      clearTimeout(minuterie);
      barre.hidden = true;
      etat.className = "lecteur-etat lecteur-echec";
      if (reseauManque(err)) {
        etat.innerHTML = aTexte(d.f)
          ? `<strong>Pas de réseau : le PDF d’origine n’est pas gardé sur cet appareil.</strong>
            Le texte de l’étude, lui, se lit sans réseau.
            <span class="lecteur-echec-actions"><a class="doc principal" href="#/lire/${esc(d.f)}">Lire l’étude</a></span>`
          : `<strong>Pas de réseau : ce document n’est pas gardé sur cet appareil.</strong>
            Avec une connexion, ouvrez sa série et touchez « Garder hors ligne » : il s’ouvrira ensuite sans réseau.
            <span class="lecteur-echec-actions">${e.s ? `<a class="doc principal" href="#/serie/${esc(e.s.id)}">Voir la série</a>` : ""}
            <button type="button" class="doc" data-reessayer>Réessayer</button></span>`;
        const encore = etat.querySelector("[data-reessayer]");
        if (encore) encore.addEventListener("click", () => location.reload());
        return;
      }
      etat.innerHTML = `<strong>Le document ne s’affiche pas ici.</strong>
        Ouvrez-le avec le lecteur PDF de l’appareil, ou téléchargez-le.
        <span class="lecteur-echec-actions"><a class="doc principal" href="${fichierPdf(d)}" target="_blank" rel="noopener">Ouvrir le PDF</a>
        <a class="doc" href="${fichierPdf(d)}" download="${esc(nomFichier(e))}">Télécharger</a></span>`;
    };

    let outilsPdf;
    try {
      outilsPdf = await chargerPdfjs();
    } catch (err) {
      if (!signal.aborted) echec(err);
      return;
    }
    if (signal.aborted) return;
    const { lib, vue } = outilsPdf;
    const mobile = /Android|iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const eventBus = new vue.EventBus();
    const liens = new vue.PDFLinkService({ eventBus, externalLinkTarget: vue.LinkTarget.BLANK, externalLinkRel: "noopener noreferrer" });
    let viewer;
    try {
      viewer = new vue.PDFViewer({
        container: defile,
        eventBus,
        linkService: liens,
        l10n: new vue.GenericL10n("fr"),
        removePageBorders: true,
        maxCanvasPixels: mobile ? 5242880 : 2 ** 25,
        annotationMode: lib.AnnotationMode.ENABLE,
      });
    } catch (err) {
      echec();
      return;
    }
    liens.setViewer(viewer);
    session.viewer = viewer;

    // taille d’affichage : toute la largeur sur téléphone, une page lisible sur grand écran
    let auto = true;
    const ajuster = () => {
      if (!viewer.pdfDocument || !viewer.pagesCount) return;
      if (zone.classList.contains("projection")) { viewer.currentScaleValue = "page-fit"; return; }
      const vuePage = viewer.getPageView(Math.max(0, viewer.currentPageNumber - 1));
      if (!vuePage || !vuePage.viewport) return;
      const largeur = vuePage.viewport.width / vuePage.scale;
      const paysage = vuePage.viewport.width > vuePage.viewport.height;
      const marge = defile.clientWidth < 600 ? 16 : 64;
      const voulu = Math.min(defile.clientWidth - marge, paysage ? 1180 : 900);
      viewer.currentScale = Math.max(0.2, voulu / largeur);
    };
    let reliquat = 1;
    const zoomer = (facteur, origine, deplacement) => {
      auto = false;
      const avant = viewer.currentScale;
      const visee = Math.min(25, Math.max(0.2, avant * facteur * reliquat));
      const arrondi = Math.round(visee * 100) / 100;
      reliquat = visee / arrondi;
      viewer.updateScale({ drawingDelay: 400, scaleFactor: arrondi / avant, origin: origine, pan: deplacement || null });
    };

    eventBus.on("pagesinit", () => {
      clearTimeout(minuterie);
      ajuster();
      etat.hidden = true;
      barre.hidden = true;
      outils.hidden = false;
      total.textContent = viewer.pagesCount;
      if (viewer.pagesCount < 2) outils.classList.add("une-page");
      if (projeter) projeter.hidden = false;
    });
    eventBus.on("pagechanging", ({ pageNumber }) => { numero.textContent = pageNumber; });

    outils.addEventListener("click", (ev) => {
      const b = ev.target.closest("button");
      if (!b) return;
      if (b.dataset.action === "plus") { auto = false; viewer.increaseScale({ drawingDelay: 200 }); }
      else if (b.dataset.action === "moins") { auto = false; viewer.decreaseScale({ drawingDelay: 200 }); }
      else { auto = true; ajuster(); }
    }, { signal });

    // pincer pour zoomer (téléphone), Ctrl + molette ou pincement du pavé tactile (ordinateur)
    new lib.TouchManager({
      container: defile,
      isPinchingDisabled: () => zone.classList.contains("projection"),
      isPinchingStopped: () => false,
      onPinching: (origine, avant, apres, dx, dy) => zoomer(apres / avant, origine, [dx, dy]),
      onPinchEnd: () => { reliquat = 1; },
      onPanning: (dx, dy) => viewer.panBy(dx, dy),
      signal,
    });
    defile.addEventListener("wheel", (ev) => {
      if (!ev.ctrlKey && !ev.metaKey) return;
      ev.preventDefault();
      zoomer(Math.exp(-ev.deltaY / (ev.deltaMode ? 3 : 100)), [ev.clientX, ev.clientY]);
    }, { passive: false, signal });

    const surveillance = new ResizeObserver(() => { if (auto || zone.classList.contains("projection")) ajuster(); });
    surveillance.observe(defile);
    signal.addEventListener("abort", () => surveillance.disconnect());

    // projeter : une page (ou une diapositive) à la fois, en grand. Plein écran quand le navigateur le permet ;
    // sinon (iPhone) la zone couvre toute la fenêtre. Toucher la droite ou → : page suivante ; la gauche ou ← :
    // précédente ; glisser aussi ; Échap ou la croix : quitter.
    if (projeter) {
      let faux = false;              // sans plein écran : la zone couvre la fenêtre
      const quitter = document.createElement("button");
      quitter.type = "button";
      quitter.className = "proj-quitter";
      quitter.setAttribute("aria-label", "Quitter la projection");
      quitter.innerHTML = icone.fermer;
      quitter.hidden = true;
      zone.append(quitter);
      zone.tabIndex = -1;
      const basculer = (actif) => {
        zone.classList.toggle("projection", actif);
        zone.classList.toggle("plein-fenetre", actif && faux);
        corps.classList.toggle("en-projection", actif);
        quitter.hidden = !actif;
        viewer.scrollMode = actif ? vue.ScrollMode.PAGE : vue.ScrollMode.VERTICAL;
        garderEcran(actif);
        if (!actif) { auto = true; zone.classList.remove("souris"); }
        requestAnimationFrame(() => requestAnimationFrame(ajuster));
        if (actif) zone.focus({ preventScroll: true }); else projeter.focus({ preventScroll: true });
      };
      const sortir = () => {
        if (document.fullscreenElement === zone) document.exitFullscreen().catch(() => {});
        else if (faux) { faux = false; basculer(false); }
      };
      const sansPleinEcran = () => { faux = true; basculer(true); };
      projeter.addEventListener("click", () => {
        if (document.fullscreenEnabled && zone.requestFullscreen) zone.requestFullscreen().then(() => zone.focus()).catch(sansPleinEcran);
        else sansPleinEcran();
      }, { signal });
      quitter.addEventListener("click", (ev) => { ev.stopPropagation(); sortir(); }, { signal });
      document.addEventListener("fullscreenchange", () => { if (!faux) basculer(document.fullscreenElement === zone); }, { signal });
      signal.addEventListener("abort", () => { if (zone.classList.contains("projection")) { corps.classList.remove("en-projection"); garderEcran(false); } });
      zone.addEventListener("keydown", (ev) => {
        if (!zone.classList.contains("projection")) return;
        if (ev.key === "Escape" && faux) { ev.preventDefault(); sortir(); }
        else if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(ev.key)) { ev.preventDefault(); viewer.nextPage(); }
        else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(ev.key)) { ev.preventDefault(); viewer.previousPage(); }
      }, { signal });
      let depart = null, glisse = false;
      zone.addEventListener("pointerdown", (ev) => { depart = { x: ev.clientX, y: ev.clientY }; glisse = false; }, { signal });
      zone.addEventListener("pointerup", (ev) => {
        if (!depart || !zone.classList.contains("projection")) return;
        const dx = ev.clientX - depart.x;
        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(ev.clientY - depart.y)) { glisse = true; if (dx < 0) viewer.nextPage(); else viewer.previousPage(); }
        depart = null;
      }, { signal });
      zone.addEventListener("click", (ev) => {
        if (!zone.classList.contains("projection") || ev.target.closest("a, button")) return;
        if (glisse) { glisse = false; return; }
        if (ev.clientX < window.innerWidth / 3) viewer.previousPage(); else viewer.nextPage();
      }, { signal });
      let repos = 0;
      zone.addEventListener("pointermove", () => {
        if (!zone.classList.contains("projection")) return;
        zone.classList.add("souris");
        clearTimeout(repos);
        repos = setTimeout(() => zone.classList.remove("souris"), 2500);
      }, { signal });
    }

    minuterie = setTimeout(() => { barre.hidden = false; }, 400);
    signal.addEventListener("abort", () => clearTimeout(minuterie));
    const base = new URL("lecteur/", document.baseURI).href;
    // document gardé sur l’appareil : lu d’un bloc (le service le sert tel quel), au lieu de morceaux demandés un à un
    const surPlace = "caches" in window ? !!(await caches.match(pdf).catch(() => null)) : false;
    if (signal.aborted) return;
    const tache = (session.tache = lib.getDocument({
      url: pdf,
      ...(surPlace ? { disableRange: true } : {}),
      cMapUrl: base + "cmaps/",
      cMapPacked: true,
      standardFontDataUrl: base + "standard_fonts/",
      wasmUrl: base + "wasm/",
      iccUrl: base + "iccs/",
      useSystemFonts: !/Android/.test(navigator.userAgent),
      enableXfa: false,
    }));
    tache.onProgress = ({ loaded, total: tout }) => {
      if (tout) barre.firstElementChild.style.width = `${Math.min(100, (100 * loaded) / tout)}%`;
    };
    try {
      const doc = await tache.promise;
      if (signal.aborted) return;
      viewer.setDocument(doc);
      liens.setDocument(doc, null);
    } catch (err) {
      if (!signal.aborted) echec(err);
    }
  }


  // ---------- mode lecture : le texte de l’étude adapté à l’écran ----------
  // lecture/<d.f>.html est produit par outils/lecture/convertir.py ; donnees/lecture.js liste ces documents.
  const TEXTES = window.LECTURE || {};
  const VERSION_LECTURE = "36";
  const aTexte = (f) => Object.prototype.hasOwnProperty.call(TEXTES, f);
  // L’adresse d’un texte porte son empreinte (champ h de donnees/lecture.js, outils/lecture/empreintes.py) : un texte
  // inchangé garde la même adresse d’une mise en ligne à l’autre, et l’appareil qui le garde ne le retélécharge pas.
  const adresseLecture = (f) => `lecture/${f.split("/").map(encodeURIComponent).join("/")}.html?v=${(TEXTES[f] && TEXTES[f].h) || VERSION_LECTURE}`;
  const memoire = {
    lire(cle, defaut) { try { const v = localStorage.getItem(cle); return v === null ? defaut : v; } catch (e) { return defaut; } },
    ecrire(cle, v) { try { localStorage.setItem(cle, v); } catch (e) { /* stockage plein ou interdit : on continue sans */ } },
  };
  const TAILLES = [15, 16, 17, 18, 20, 22, 25, 28];
  const reglages = {
    taille: Number(memoire.lire("mission.lecture.taille", "18")),
    fond: memoire.lire("mission.lecture.fond", "auto"),
    mode: memoire.lire("mission.lecture.mode", "defiler"),
    police: memoire.lire("mission.lecture.police", "lisible"),
  };
  if (!TAILLES.includes(reglages.taille)) reglages.taille = 18;
  if (!["auto", "clair", "sepia", "nuit"].includes(reglages.fond)) reglages.fond = "auto";
  // nuit et jour : « auto » suit le soleil, sombre du coucher au lever (window.__nuit, dans index.html : les heures
  // du soleil à Tahiti, calculées ; ailleurs, de 18 h à 6 h), même si le téléphone est réglé autrement ;
  // tout le site suit (html.sombre, voir la fin de style.css ; le script de index.html le pose déjà avant l'affichage)
  const fondEffectif = () => {
    if (reglages.fond !== "auto") return reglages.fond;
    const h = new Date().getHours();
    return (typeof window.__nuit === "function" ? window.__nuit() : h >= 18 || h < 6) ? "nuit" : "clair";
  };
  const surTheme = new Set();      // le mode lecture ouvert y met de quoi changer son fond
  // la couleur de la barre du navigateur : celle de la palette de l'étude ouverte ou de la photo en tête, sinon le lagon
  let barrePalette = null;         // { clair, nuit } pendant qu'une étude à palette est ouverte
  const majCouleurBarre = () => {
    const m = document.querySelector('meta[name="theme-color"]');
    if (!m) return;
    const f = fondEffectif(), sombre = f === "nuit";
    const couv = document.querySelector("#contenu .couv");
    m.content = barrePalette && f !== "sepia" ? barrePalette[sombre ? "nuit" : "clair"]
      : couv ? getComputedStyle(couv).getPropertyValue("--cv-fond").trim() || "#1E3D3A" : sombre ? "#143531" : "#1E3D3A";
  };
  const majApparence = () => {     // le bouton « Apparence » de l'en-tête et ses trois choix
    document.querySelectorAll("[data-apparence]").forEach((x) => {
      const v = x.dataset.apparence;
      x.setAttribute("aria-pressed", String(v === reglages.fond || (v === "clair" && reglages.fond === "sepia")));
    });
    const b = document.querySelector("[data-apparence-menu]");
    if (b) b.setAttribute("aria-label", `Apparence : ${reglages.fond === "auto" ? "auto, sombre la nuit" : reglages.fond === "nuit" ? "sombre" : "clair"}. Changer`);
  };
  const menuApparence = (ouvert) => {
    const m = document.getElementById("menu-apparence"), b = document.querySelector("[data-apparence-menu]");
    if (!m || !b || m.hidden === !ouvert) return;
    m.hidden = !ouvert;
    b.setAttribute("aria-expanded", String(ouvert));
  };
  const appliquerTheme = () => {
    const sombre = fondEffectif() === "nuit";
    document.documentElement.classList.toggle("sombre", sombre);
    majCouleurBarre();
    majApparence();
    surTheme.forEach((f) => f());
  };
  document.addEventListener("click", (ev) => {
    if (ev.target.closest("[data-apparence-menu]")) { menuApparence(document.getElementById("menu-apparence").hidden); return; }
    const x = ev.target.closest("[data-apparence]");
    if (x) {
      reglages.fond = x.dataset.apparence;
      memoire.ecrire("mission.lecture.fond", reglages.fond);
      appliquerTheme();
    }
    menuApparence(false);          // un choix fait, ou un clic ailleurs : le menu se referme
    if (x) { const b = document.querySelector("[data-apparence-menu]"); if (b) b.focus({ preventScroll: true }); }
  });
  document.addEventListener("keydown", (ev) => {
    const m = document.getElementById("menu-apparence");
    if (ev.key !== "Escape" || !m || m.hidden) return;
    menuApparence(false);
    document.querySelector("[data-apparence-menu]").focus({ preventScroll: true });
  });
  window.addEventListener("hashchange", () => menuApparence(false));

  // palette de l'étude (assets/palette.js, donnees/palettes.js) : les couleurs du mode lecture suivent la photo de
  // l'étude — une forêt donne des verts, le désert des ocres. Une feuille de style posée le temps de la lecture.
  const PALETTES = window.PALETTES || {};
  let stylePalette = null;
  const poserPalette = (nom) => {
    const p = nom && window.MissionPalette ? PALETTES[nom] : null;
    if (!p) {
      if (stylePalette) { stylePalette.remove(); stylePalette = null; }
      barrePalette = null;
      majCouleurBarre();
      return false;
    }
    if (!stylePalette) { stylePalette = document.createElement("style"); stylePalette.id = "palette-etude"; document.head.append(stylePalette); }
    stylePalette.textContent = window.MissionPalette.css(p[0], p[1]);
    const c = window.MissionPalette.couleurs(p[0], p[1]);
    barrePalette = { clair: c.clair.barre, nuit: c.nuit.barre };
    majCouleurBarre();
    return true;
  };
  // la page d'une série prend aussi les couleurs de sa photo (son contenu seulement : la classe « palette » sur .page)
  let stylePage = null;
  const poserPalettePage = (nom) => {
    const p = nom && window.MissionPalette && window.MissionPalette.cssPage ? (Array.isArray(nom) ? nom : PALETTES[nom]) : null;
    if (!p) { if (stylePage) { stylePage.remove(); stylePage = null; } return false; }
    if (!stylePage) { stylePage = document.createElement("style"); stylePage.id = "palette-page"; document.head.append(stylePage); }
    stylePage.textContent = window.MissionPalette.cssPage(p[0], p[1]);
    return true;
  };
  appliquerTheme();
  setInterval(appliquerTheme, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) appliquerTheme(); });

  const mouvementReduit = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  // voix : synthèse vocale du navigateur, voix française (mode lecture, shorts, versets)
  const synthese = "speechSynthesis" in window && typeof SpeechSynthesisUtterance === "function" ? window.speechSynthesis : null;
  // Toutes les voix françaises ne se valent pas : l’iPhone en liste de très synthétiques (Eddy, Flo, Jacques, Grandma…)
  // avant les bonnes. On note chaque voix : « premium » puis « améliorée » d’abord (à télécharger dans les réglages du
  // téléphone), les voix naturelles ensuite, les voix de robot en dernier. Le choix fait à la main (bouton « Voix ») gagne.
  const noteVoix = (x) => {
    const n = `${x.name} ${x.voiceURI || ""}`;
    let note = /fr[-_]FR/i.test(x.lang) ? 30 : 10;
    if (/premium/i.test(n)) note += 100;
    else if (/enhanced|am[ée]lior|natural|neural|online/i.test(n)) note += 80;
    else if (/^Google/i.test(x.name)) note += 40;
    if (/eloquence|super-compact|\b(Eddy|Flo|Grandma|Grandpa|Grand-m[èe]re|Grand-p[èe]re|Reed|Rocko|Sandy|Shelley|Jacques)\b/i.test(n)) note -= 100;
    if (/\b(Audrey|Aur[ée]lie|Thomas|Marie|Am[ée]lie|Chantal|Aude|Denise|Henri|Hortense|Julie|Paul)\b/i.test(x.name)) note += 15;
    if (x.default) note += 5;
    if (x.localService) note += 3;
    return note;
  };
  // les voix françaises utilisables, la meilleure d’abord (sans réseau, seulement celles du téléphone)
  const voixFrancaises = () => (synthese ? synthese.getVoices() : [])
    .filter((x) => /^fr([-_]|$)/i.test(x.lang) && (x.localService || navigator.onLine !== false))
    .sort((a, b) => noteVoix(b) - noteVoix(a));
  const voixFr = () => {
    const v = voixFrancaises();
    const voulue = memoire.lire("mission.voix.nom", "");
    return (voulue && v.find((x) => x.name === voulue)) || v[0] || null;
  };
  const voixSoignee = (x) => !!x && /premium|enhanced|am[ée]lior|natural|neural|online/i.test(`${x.name} ${x.voiceURI || ""}`);
  // « Jean 3:16-18 » se dit « Jean chapitre 3, versets 16 à 18 »
  const pourOreille = (t) => t
    .replace(/(\d+):(\d+) – (\d+):(\d+)/g, "chapitre $1, verset $2, au chapitre $3, verset $4")
    .replace(/(\d+):(\d+)-(\d+)/g, "chapitre $1, versets $2 à $3")
    .replace(/(\d+):(\d+)/g, "chapitre $1, verset $2");
  // ce qui s’écrit mais ne se dit pas : renvois entre accolades, sigles de versions, abréviations, titres en capitales
  const SIGLES = /^(FAST|LSG|KJV|NKJV|NIV|NLT|ESV|EGW|USA|ONU|PDF|ADN|[IVXLCDM]+)$/;
  const pourVoix = (t) => pourOreille(t)
    .replace(/\{[A-Za-z0-9]{1,6}\s+\d[\d.,:\s-]*\}/g, " ")
    .replace(/\((?:LSG|KJV|NKJV|NIV|NLT|ESV|NASB|RSV|CEV|TLB|MSG|AMP|GEB|S21|NEG|BDS|PDV|TOB|Darby|Segond(?: 1910| 21)?)\)/gi, " ")
    .replace(/_{3,}/g, " … ")
    .replace(/\bN\.?\s?B\.?\s?:/g, "Nota bene :")
    .replace(/\bcf\.\s*/gi, "voir ")
    .replace(/\bvv\.\s*(?=\d)/g, "versets ")
    .replace(/\bv\.\s*(?=\d)/g, "verset ")
    .replace(/\bchap\.\s*(?=\d)/gi, "chapitre ")
    .replace(/\bp\.\s*(?=\d)/g, "page ")
    .replace(/\bn°\s*(?=\d)/gi, "numéro ")
    .replace(/\bet\/ou\b/gi, "et ou")
    .replace(/\s&\s/g, " et ")
    .replace(/(\p{L})\/(\p{L})/gu, "$1 ou $2")
    .replace(/\s[→➜]\s/g, ", ")
    .replace(/\p{Lu}[\p{Lu}’'-]+/gu, (m) => (SIGLES.test(m) ? m : m.toLowerCase()))
    .replace(/\s+([.,])/g, "$1")
    .replace(/\s+/g, " ").trim();
  // des morceaux courts : certaines voix s’arrêtent sur une phrase trop longue
  const decouper = (brut) => {
    const sortie = [], t = pourVoix(brut);
    (t.match(/(?:[^.!?;:]|[.:](?=\d))+(?:[.!?;:]+(?:\s*[»”)])*|$)/g) || [t]).forEach((phrase) => {
      let x = phrase.trim();
      while (x.length > 200) {
        const k = Math.max(x.lastIndexOf(", ", 200), x.lastIndexOf(" ", 200));
        sortie.push(x.slice(0, k > 60 ? k + 1 : 200).trim());
        x = x.slice(k > 60 ? k + 1 : 200).trim();
      }
      if (x) sortie.push(x);
    });
    return sortie;
  };
  // Safari (iPhone, iPad, Mac) perd souvent un énoncé lancé juste après cancel() : rien n’est dit, et sa fin n’arrive
  // jamais (bogues WebKit 191745 et 238189). On n’arrête donc la voix que si elle parle, et on attend un peu avant de
  // reparler. Le premier énoncé, lui, part tout de suite, dans le toucher : l’iPhone l’exige.
  const voixOccupee = () => !!(synthese && (synthese.speaking || synthese.pending));
  function apresAnnulation(fn) {
    if (voixOccupee()) {
      synthese.cancel();
      setTimeout(fn, 300);
    } else {
      if (synthese && synthese.paused) synthese.resume();
      fn();
    }
  }
  // sur iPhone, le bouton du mode silencieux coupe aussi la voix : on le dit une fois
  const appareilApple = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  function conseilSilencieux() {
    if (!appareilApple || memoire.lire("mission.voix.conseil", "") === "1") return;
    memoire.ecrire("mission.voix.conseil", "1");
    setTimeout(() => bulle("Pas de son ? Le mode silencieux de l’iPhone coupe aussi la voix."), 1200);
  }
  // dire un texte court (short, verset) ; fin(true) quand tout est dit, fin(false) s’il est interrompu
  let parole = null;
  function arreterParole() {
    if (!parole) return;
    const p = parole;
    parole = null;
    clearTimeout(p.garde);
    if (voixOccupee()) synthese.cancel();
    if (p.fin) p.fin(false);
  }
  function parler(texte, fin) {
    arreterParole();
    if (!synthese) return false;
    const morceaux = decouper(texte);
    const p = (parole = { fin });
    let i = 0;
    const echec = () => {
      if (parole !== p) return;
      parole = null;
      if (voixOccupee()) synthese.cancel();
      if (fin) fin(false);
    };
    const suite = () => {
      if (parole !== p) return;
      clearTimeout(p.garde);
      if (i >= morceaux.length) { parole = null; if (fin) fin(true); return; }
      const u = new SpeechSynthesisUtterance(morceaux[i]);
      i += 1;
      u.lang = "fr-FR";
      const v = voixFr();
      if (v) u.voice = v;
      u.rate = Number(memoire.lire("mission.lecture.vitesse", "1")) || 1;
      u.onstart = () => { clearTimeout(p.garde); };
      u.onend = suite;
      u.onerror = (ev) => { if (!/interrupted|canceled/.test(ev.error || "")) echec(); };
      p.u = u; // gardé : sans référence, certains navigateurs oublient l’énoncé et ne signalent jamais sa fin
      // garde-fou : une voix qui ne démarre pas en 5 secondes libère le bouton (sinon il resterait allumé)
      p.garde = setTimeout(() => { if (!synthese.speaking) echec(); }, 5000);
      synthese.speak(u);
    };
    apresAnnulation(suite);
    conseilSilencieux();
    return true;
  }
  if (synthese) synthese.getVoices(); // certaines voix se chargent au premier appel

  // document suivant de la série, du même genre (participant, animateur…) ;
  // après une leçon du jour : le jour suivant, puis l’introduction de la semaine suivante
  function suivant(e) {
    const { d, s, l, j } = e;
    if (!l) return null;
    if (j) {
      const apres = [];
      s.lecons.slice(s.lecons.indexOf(l)).forEach((n) => (n.jours || []).forEach((x) => apres.push({ l: n, j: x })));
      const k = apres.findIndex((x) => x.j === j);
      const n = apres.slice(k + 1).find((x) => x.j.docs[0].f);
      return n ? { d: n.j.docs[0], l: n.l, j: n.j } : null;
    }
    const i = s.lecons.indexOf(l);
    for (let k = i + 1; k < s.lecons.length; k++) {
      const n = s.lecons[k];
      const meme = n.docs.find((x) => x.f && x.libelle === d.libelle) || (n.docs.length === 1 && n.docs[0].f ? n.docs[0] : null);
      if (meme) return { d: meme, l: n };
    }
    return null;
  }

  function panneauAffichage(f) {
    return `<div class="panneau-lecture" id="panneau-affichage" role="dialog" aria-modal="true" aria-labelledby="titre-affichage" hidden>
      <div class="panneau-tete"><h2 id="titre-affichage">Affichage</h2><button type="button" class="panneau-fermer" data-fermer>Fermer</button></div>
      <div class="reglage"><span class="reglage-titre">Taille du texte</span>
        <div class="taille"><button type="button" data-taille="-1" aria-label="Texte plus petit">A−</button><output aria-live="polite"></output><button type="button" data-taille="1" aria-label="Texte plus grand">A+</button></div></div>
      <div class="reglage"><span class="reglage-titre">Fond</span>
        <div class="choix"><button type="button" class="ech-auto" data-choix="fond:auto">Auto<span class="aide">selon le soleil</span></button><button type="button" class="ech-clair" data-choix="fond:clair">Clair</button><button type="button" class="ech-sepia" data-choix="fond:sepia">Sépia</button><button type="button" class="ech-nuit" data-choix="fond:nuit">Nuit</button></div></div>
      <div class="reglage"><span class="reglage-titre">Lecture</span>
        <div class="choix"><button type="button" data-choix="mode:defiler">Défiler<span class="aide">comme l’appli</span></button><button type="button" data-choix="mode:feuilleter">Feuilleter<span class="aide">comme un livre</span></button></div></div>
      <div class="reglage"><span class="reglage-titre">Caractères</span>
        <div class="choix"><button type="button" data-choix="police:lisible">Très lisibles</button><button type="button" data-choix="police:livre" style="font-family: var(--serif)">De livre</button></div></div>
      <button type="button" class="lecture-action panneau-projeter" data-projeter><span>Projeter sur un écran<small>En grand, une idée ou une question à la fois : pour le groupe, sur une télé ou un vidéoprojecteur</small></span>${icone.projeter}</button>
      ${f ? `<a class="lecture-action panneau-original" href="#/original/${esc(f)}"><span>Voir l’original (PDF)</span>${icone.original}</a>` : ""}
    </div>`;
  }

  function panneauImpression(e, avecLecture) {
    const { d } = e;
    return `<div class="panneau-lecture" id="panneau-imprimer" role="dialog" aria-modal="true" aria-labelledby="titre-imprimer" hidden>
      <div class="panneau-tete"><h2 id="titre-imprimer">Imprimer</h2><button type="button" class="panneau-fermer" data-fermer>Fermer</button></div>
      ${SANS_IMPRESSION ? '<p class="impression-note">Sur l’iPhone, l’impression passe par la feuille de partage : choisissez-y « Imprimer ».</p>' : ""}
      <div class="impression-choix">
        <button type="button" class="lecture-action" data-imprimer="original"><span>Le document d’origine<small>La mise en page du PDF, avec ses images et ses lignes pour écrire</small></span>${icone.imprimer}</button>
        ${avecLecture ? `<button type="button" class="lecture-action" data-imprimer="lecture"><span>Ce que je lis, avec mes réponses<small>Le texte de cette page et ce que vous avez écrit</small></span>${icone.imprimer}</button>
          <button type="button" class="lecture-action" data-imprimer="livret"><span>Avec des lignes pour écrire<small>Feuilles A4, avec de la place pour les réponses</small></span>${icone.imprimer}</button>
          <button type="button" class="lecture-action" data-imprimer="livret-a5"><span>${SANS_IMPRESSION ? "Petit format A5" : "Livret A5 à plier"}<small>${SANS_IMPRESSION ? "Les mêmes feuilles à lignes, en pages A5" : "Petit format : sur ordinateur, choisissez « Livret » dans la fenêtre d’impression"}</small></span>${icone.livre}</button>` : ""}
        ${SANS_IMPRESSION ? `<button type="button" class="lecture-action" data-imprimer="enregistrer"><span>Enregistrer ou envoyer le PDF<small>Fichiers, AirDrop, Mail… (${taille(d.o)})</small></span>${icone.telecharger}</button>`
          : `<a class="lecture-action" href="${fichierPdf(d)}" download="${esc(nomFichier(e))}"><span>Télécharger le PDF<small>Pour l’imprimer plus tard (${taille(d.o)})</small></span>${icone.telecharger}</a>`}
      </div>
      <p class="impression-etat" role="status" hidden></p>
      <button type="button" class="lecture-action principale" data-imprimer="maintenant" hidden><span>Imprimer maintenant</span>${icone.imprimer}</button>
    </div>`;
  }

  // panneaux du bas : ouverts par [data-ouvrir], fermés par [data-fermer], le voile ou Échap
  function brancherPanneaux(racine, signal) {
    const voile = racine.querySelector(".voile-lecture");
    let retour = null;
    const fermer = () => {
      voile.hidden = true;
      racine.querySelectorAll(".panneau-lecture").forEach((x) => { x.hidden = true; });
      if (retour) retour.focus({ preventScroll: true });
    };
    racine.addEventListener("click", (ev) => {
      const o = ev.target.closest("[data-ouvrir]");
      if (o) {
        if (o.tagName === "A" && (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey)) return;
        const panneau = racine.querySelector(`#panneau-${o.dataset.ouvrir}`);
        if (!panneau) return;
        retour = o;
        voile.hidden = false;
        panneau.hidden = false;
        const premier = panneau.querySelector("button");
        if (premier) premier.focus();
        return;
      }
      if (ev.target.closest("[data-fermer]") || ev.target === voile) fermer();
    }, { signal });
    document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !voile.hidden) fermer(); }, { signal });
    return fermer;
  }

  // impression : l’original (pages du PDF rendues en images, partout où window.print existe) ou la version lecture
  let impression = null; // { f, pret: bool }
  function viderImpression() {
    const zone = document.getElementById("impression");
    if (zone) {
      zone.querySelectorAll("img").forEach((i) => URL.revokeObjectURL(i.src));
      zone.remove();
    }
    impression = null;
    corps.classList.remove("impression-pdf", "impression-lecture");
  }

  function brancherImpression(racine, e, signal) {
    const etat = racine.querySelector(".impression-etat");
    const maintenant = racine.querySelector('[data-imprimer="maintenant"]');
    const montrer = (t) => { etat.hidden = false; etat.textContent = t; };
    const imprimerPdf = () => {
      nettoyerLivret();
      corps.classList.remove("impression-lecture");
      corps.classList.add("impression-pdf");
      window.print();
    };
    window.addEventListener("afterprint", () => corps.classList.remove("impression-pdf", "impression-lecture"), { signal });
    // application installée sur iPhone : le PDF d’origine part dans la feuille de partage (« Imprimer », « Fichiers »…).
    // iOS n’ouvre cette feuille que juste après un toucher : le fichier est donc demandé dès que le panneau s’ouvre.
    let origine = null;       // Promise<File> : le PDF d’origine
    let fichierOrigine = null;
    let dernier = null;       // { fichier, titre } : ce que « Imprimer maintenant » partage
    const chargerOrigine = () => origine || (origine = fetch(fichierPdf(e.d))
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.blob(); })
      .then((blob) => (fichierOrigine = new File([blob], nomFichier(e), { type: "application/pdf" })))
      .catch((err) => { origine = null; throw err; }));
    const partager = async (fichier) => {
      dernier = fichier;
      montrer("Dans la feuille qui s’ouvre, choisissez « Imprimer » (ou « Enregistrer dans Fichiers »).");
      const r = await partagerFichier(fichier, titreDoc(e));
      if (signal.aborted) return;
      if (r === "refus") { montrer("Le PDF est prêt. Touchez « Imprimer maintenant »."); maintenant.hidden = false; }
      else if (r === "impossible") montrer(PAS_DE_PARTAGE);
      else { etat.hidden = true; maintenant.hidden = true; }
    };
    // les mises en page du site, en PDF : le texte avec les réponses écrites, ou les feuilles à lignes (A4, A5)
    const pdfMiseEnPage = async (quoi) => {
      const nom = `${nomFichier(e).replace(/\.pdf$/, "")} – ${quoi === "lecture" ? "mes réponses" : quoi === "livret-a5" ? "livret A5" : "à remplir"}`;
      nettoyerLivret();
      if (quoi === "lecture") {
        racine.querySelectorAll(".reponse-imprimee").forEach((x) => x.remove());
        racine.querySelectorAll(".lecture-texte textarea").forEach((t) => {
          const copie = document.createElement("div");
          copie.className = "reponse-imprimee";
          copie.textContent = t.value;
          t.after(copie);
        });
        corps.classList.remove("impression-pdf");
        corps.classList.add("impression-lecture");
        try { return await pdfDeLImpression(nom); } finally { corps.classList.remove("impression-lecture"); }
      }
      await preparerLivret({ titre: titreDoc(e), lien: `${SITE}#/lire/${e.d.f}`, docs: [e.d.f], format: quoi === "livret-a5" ? "A5" : "A4" });
      try { return await pdfDeLImpression(nom); } finally { nettoyerLivret(); }
    };
    if (SANS_IMPRESSION) {
      racine.addEventListener("click", (ev) => { if (ev.target.closest('[data-ouvrir="imprimer"]')) chargerOrigine().catch(() => {}); }, { signal });
    }
    let occupe = false;
    racine.addEventListener("click", async (ev) => {
      const b = ev.target.closest("[data-imprimer]");
      if (!b) return;
      const quoi = b.dataset.imprimer;
      if (SANS_IMPRESSION) {
        if (quoi === "maintenant") { if (dernier) partager(dernier); return; }   // dans le toucher : la feuille s’ouvre
        if ((quoi === "original" || quoi === "enregistrer") && fichierOrigine) { partager(fichierOrigine); return; }
        if (occupe) return;
        occupe = true;
        maintenant.hidden = true;
        montrer("Préparation du PDF…");
        b.setAttribute("aria-busy", "true");
        try {
          const fichier = quoi === "original" || quoi === "enregistrer" ? await chargerOrigine() : await pdfMiseEnPage(quoi);
          // iOS n’ouvre la feuille que juste après un toucher : s’il refuse, « Imprimer maintenant » prend le relais
          if (!signal.aborted) partager(fichier);
        } catch (err) {
          console.error("pdf", err);
          if (!signal.aborted) montrer(quoi === "original" || quoi === "enregistrer" ? "Le PDF ne se charge pas : vérifiez la connexion." : "Le PDF n’a pas pu être préparé. Essayez « Le document d’origine ».");
        } finally { occupe = false; b.removeAttribute("aria-busy"); }
        return;
      }
      if (quoi === "maintenant") { imprimerPdf(); return; }
      if (quoi === "livret" || quoi === "livret-a5") {
        imprimerLivret({ titre: titreDoc(e), lien: `${SITE}#/lire/${e.d.f}`, docs: [e.d.f], format: quoi === "livret-a5" ? "A5" : "A4" }, b);
        return;
      }
      nettoyerLivret();
      if (quoi === "lecture") {
        racine.querySelectorAll(".reponse-imprimee").forEach((x) => x.remove());
        racine.querySelectorAll(".lecture-texte textarea").forEach((t) => {
          const copie = document.createElement("div");
          copie.className = "reponse-imprimee";
          copie.textContent = t.value;
          t.after(copie);
        });
        corps.classList.remove("impression-pdf");
        corps.classList.add("impression-lecture");
        window.print();
        return;
      }
      // l’original
      if (impression && impression.f === e.d.f && impression.pret) { imprimerPdf(); return; }
      if (impression && impression.f === e.d.f) return; // déjà en préparation
      viderImpression();
      const tache = (impression = { f: e.d.f, pret: false });
      montrer("Préparation de l’impression…");
      try {
        const { lib } = await chargerPdfjs();
        const base = new URL("lecteur/", document.baseURI).href;
        const chargement = lib.getDocument({
          url: new URL(fichierPdf(e.d), document.baseURI).href,
          cMapUrl: base + "cmaps/", cMapPacked: true, standardFontDataUrl: base + "standard_fonts/",
          wasmUrl: base + "wasm/", iccUrl: base + "iccs/", enableXfa: false,
        });
        const pdf = await chargement.promise;
        const zone = document.createElement("div");
        zone.id = "impression";
        const echelle = pdf.numPages > 40 ? 1.25 : pdf.numPages > 12 ? 1.6 : 2;
        for (let n = 1; n <= pdf.numPages; n++) {
          if (signal.aborted || impression !== tache) { chargement.destroy().catch(() => {}); return; }
          montrer(`Préparation de l’impression : page ${n} sur ${pdf.numPages}…`);
          const page = await pdf.getPage(n);
          const vue = page.getViewport({ scale: echelle });
          const toile = document.createElement("canvas");
          toile.width = Math.floor(vue.width);
          toile.height = Math.floor(vue.height);
          const ctx = toile.getContext("2d");
          ctx.fillStyle = "#fff";
          ctx.fillRect(0, 0, toile.width, toile.height);
          await page.render({ canvasContext: ctx, viewport: vue }).promise;
          const blob = await new Promise((ok) => toile.toBlob(ok, "image/jpeg", 0.9));
          const img = new Image();
          img.alt = "";
          img.src = URL.createObjectURL(blob);
          zone.append(img);
          page.cleanup();
        }
        chargement.destroy();
        if (signal.aborted || impression !== tache) { zone.querySelectorAll("img").forEach((i) => URL.revokeObjectURL(i.src)); return; }
        document.body.append(zone);
        await Promise.all([...zone.querySelectorAll("img")].map((i) => i.decode().catch(() => {})));
        tache.pret = true;
        montrer("Prêt. Si la fenêtre d’impression ne s’ouvre pas, touchez « Imprimer maintenant ».");
        maintenant.hidden = false;
        imprimerPdf();
      } catch (err) {
        console.error("impression", err);
        if (impression === tache) impression = null;
        montrer("L’impression n’a pas pu être préparée. Téléchargez le PDF, puis imprimez-le depuis l’appareil.");
      }
    }, { signal });
  }

  let texte = null; // document ouvert en mode lecture : { ac, page, pages, pas }
  function fermerTexte() {
    viderImpression();
    poserPalette(null);
    if (!texte) return;
    texte.ac.abort();
    texte = null;
  }

  function lireTexte(f) {
    const e = documents.get(f);
    if (!e) return introuvable();
    const { d, s, l, j } = e;
    const titre = titreDoc(e);
    const sous = j ? `Semaine ${l.num} : ${l.titre}` : l && l.docs.length > 1 ? d.libelle : "";
    document.title = `${titre}${sous ? ` — ${sous}` : ""} — Mission`;
    const info = TEXTES[f] || {};
    const apres = suivant(e);
    const num = !j && l && l.num ? `Étude ${l.num}` : "";
    // leçon suivante : « Semaine 2 — Introduction » quand elle ouvre une autre semaine
    const titreApres = !apres ? "" : !apres.j ? apres.l.titre
      : apres.l === l ? titreJour(apres.j) : `Semaine ${apres.l.num} — ${titreJour(apres.j)}`;
    const img = (l && l.image) || photoSerie(s);
    const palette = poserPalette(img);
    // « J’ai terminé » : à la fin d’une étude, ou de la dernière leçon du jour d’une semaine
    const peutCocher = !!(l && cleLecon(l) && (!j || l.jours[l.jours.length - 1] === j));
    const quoi = j ? "la semaine" : "cette étude";
    app.innerHTML = `
      <div class="lecture en-tete${palette ? " palette" : ""}">
        <div class="lecteur-barre">
          ${lienRetour(s, f)}
          <div class="lecteur-titres${titre.length > 18 ? " long" : ""}">
            <h1 class="lecteur-titre" tabindex="-1">${fr(titre)}</h1>
            ${sous ? `<p class="lecteur-detail">${fr(sous)}</p>` : ""}
          </div>
          <div class="lecteur-actions">
            <button type="button" class="lecteur-bouton" data-ouvrir="sommaire" aria-label="Sommaire" hidden>${icone.sommaire}<span>Sommaire</span></button>
            <button type="button" class="lecteur-bouton" data-ecouter aria-label="Écouter l’étude à voix haute" hidden>${icone.ecouter}<span>Écouter</span></button>
            <button type="button" class="lecteur-bouton" data-ouvrir="affichage" aria-label="Affichage : taille du texte, fond, façon de lire">${icone.affichage}<span>Affichage</span></button>
            <button type="button" class="lecteur-bouton" data-projeter aria-label="Projeter sur un écran">${icone.projeter}<span>Projeter</span></button>
            <button type="button" class="lecteur-bouton" data-ouvrir="imprimer" aria-label="Imprimer">${icone.imprimer}<span>Imprimer</span></button>
            <a class="lecteur-bouton pas-etroit" href="#/original/${esc(f)}" aria-label="Voir l’original en PDF">${icone.original}<span>Original</span></a>
          </div>
        </div>
        <div class="lecture-progression" aria-hidden="true"><span></span></div>
        <div class="lecture-zone">
          <div class="lecture-defile" tabindex="0" aria-label="${esc(titre)}">
            <div class="lecture-contenu">
              <header class="lecture-tete${img ? " avec-image" : ""}">
                ${img ? image(img, "", true) : ""}
                <div class="lecture-tete-texte">
                  <p class="lecture-serie">${fr(s.titre)}${num ? ` · ${esc(num)}` : ""}</p>
                  <p class="lecture-titre">${fr(titre)}</p>
                  ${sous ? `<p class="lecture-sous">${fr(sous)}</p>` : ""}
                </div>
              </header>
              ${info.q > 0 ? `<p class="lecture-meta">${pluriel(info.q, "question", "questions")}. Vos réponses restent sur cet appareil.</p>`
                : info.q ? `<p class="lecture-meta">Vos notes restent sur cet appareil.</p>` : ""}
              <article class="lecture-texte"><p class="lecture-attente">Ouverture de l’étude…</p></article>
              <footer class="lecture-fin">
                <p class="lecture-fin-titre">Fin ${j ? "de la leçon" : l ? "de l’étude" : "du document"}</p>
                ${peutCocher ? `<button type="button" class="lecture-action lecture-faite" data-faite-lecture aria-pressed="${faites.a(l)}">
                    <span class="si-non">J’ai terminé ${quoi}</span><span class="si-oui">${j ? "Semaine terminée" : "Étude terminée"}</span>${icone.coche}</button>` : ""}
                ${apres
                  ? `<a class="lecture-suite" href="#/lire/${esc(apres.d.f)}"${peutCocher && apres.l !== l ? " data-terminer" : ""}>
                      ${image((apres.l && apres.l.image) || photoSerie(s), "", false, true)}
                      <span><small>${apres.j ? "Leçon suivante" : "Étude suivante"}</small><strong>${fr(titreApres)}</strong></span>${chevronDroit}</a>`
                  : `<a class="lecture-suite" href="#/serie/${s.id}">
                      <img src="assets/images/livrets/${s.id}.webp" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)">
                      <span><small>${fr(s.titre)}</small><strong>Retour à la série</strong></span>${chevronDroit}</a>`}
                <div class="lecture-fin-outils">
                  <button type="button" data-partager-etude>${icone.partager}<span>Partager</span></button>
                  <button type="button" data-ouvrir="imprimer">${icone.imprimer}<span>Imprimer</span></button>
                  <a href="#/original/${esc(f)}">${icone.original}<span>Original (PDF)</span></a>
                  <button type="button" data-signaler>${icone.note || ""}<span>Signaler un problème</span></button>
                </div>
              </footer>
              <span class="lecture-sentinelle" aria-hidden="true"></span>
            </div>
          </div>
          <nav class="lecture-pages" aria-label="Pages" hidden>
            <button type="button" data-page="-1" aria-label="Page précédente">‹</button>
            <span class="lecture-page-num" aria-live="polite"></span>
            <button type="button" data-page="1" aria-label="Page suivante">›</button>
          </nav>
          <div class="lecture-bas">
            <div class="lecture-note reprise-note" role="status" hidden><span>Vous reprenez où vous vous étiez arrêté.</span><button type="button" data-debut>Revenir au début</button></div>
            <div class="lecture-note ecoute-barre" role="group" aria-label="Lecture à voix haute" hidden>
              <span class="ecoute-etat" aria-live="polite">Lecture à voix haute</span>
              <button type="button" data-ecoute="pause" aria-label="Pause">${icone.pause}</button>
              <button type="button" class="ecoute-voix" data-ecoute="voix" aria-label="Changer de voix">Voix</button>
              <button type="button" data-ecoute="vitesse" aria-label="Vitesse normale">1×</button>
              <button type="button" data-ecoute="stop" aria-label="Arrêter la lecture">${icone.arreter}</button>
            </div>
            <div class="lecture-note surl-barre" role="toolbar" aria-label="Surligner le passage choisi" hidden>
              <span class="surl-couleurs">${COULEURS_SURL.map(([c, nom]) =>
                `<button type="button" class="surl-pastille c-${c}" data-couleur="${c}" aria-label="Surligner en ${nom}" aria-pressed="false"></button>`).join("")}</span>
              <button type="button" class="surl-action" data-surl="note">${icone.note}<span>Note</span></button>
              <button type="button" class="surl-action" data-surl="effacer" hidden>${icone.effacer}<span>Effacer</span></button>
              <button type="button" class="surl-action" data-surl="fermer" aria-label="Fermer">${icone.fermer}</button>
            </div>
            <div class="lecture-note trouve-barre" role="group" aria-label="Passages trouvés" hidden>
              <span class="trouve-mot"></span><span class="trouve-compte" aria-live="polite"></span>
              <button type="button" data-trouve="-1" aria-label="Passage précédent">‹</button>
              <button type="button" data-trouve="1" aria-label="Passage suivant">›</button>
              <button type="button" data-trouve="0" aria-label="Effacer le surlignage">✕</button>
            </div>
          </div>
        </div>
        <div class="voile-lecture" hidden></div>
        ${panneauAffichage(f)}
        <div class="panneau-lecture" id="panneau-sommaire" role="dialog" aria-modal="true" aria-labelledby="titre-sommaire" hidden>
          <div class="panneau-tete"><h2 id="titre-sommaire">Sommaire</h2><button type="button" class="panneau-fermer" data-fermer>Fermer</button></div>
          <ol class="sommaire-lecture"></ol>
        </div>
        <div class="panneau-lecture panneau-bible" id="panneau-bible" role="dialog" aria-modal="true" aria-labelledby="titre-bible" hidden>
          <div class="panneau-tete"><div><h2 id="titre-bible" class="bible-titre">Bible</h2><p class="bible-version">Louis Segond 1910</p></div><button type="button" class="panneau-fermer" data-fermer>Fermer</button></div>
          <div class="bible-outils"><button type="button" class="bible-tout" aria-pressed="false" hidden>Voir tout le chapitre</button><a class="bible-ouvrir" href="#/bible" hidden>Ouvrir dans la Bible</a><a class="bible-strong" href="https://www.lueur.org/bible/" target="_blank" rel="noopener" aria-label="Bible Strong : ce passage avec les mots hébreux et grecs, sur Lueur.org" hidden><span>Bible Strong</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3h7v7M13 3 4 12"/></svg></a></div>
          <div class="bible-corps"><div class="bible-texte" aria-live="polite"></div><div class="bible-plus" hidden></div></div>
        </div>
        ${panneauImpression(e, true)}
        <div class="panneau-lecture" id="panneau-note" role="dialog" aria-modal="true" aria-labelledby="titre-note" hidden>
          <div class="panneau-tete"><h2 id="titre-note">Ma note</h2><button type="button" class="panneau-fermer" data-fermer>Fermer</button></div>
          <blockquote class="note-passage"></blockquote>
          <textarea class="note-texte" rows="5" maxlength="2000" aria-labelledby="titre-note" placeholder="Ce que ce passage me dit, une question à poser au groupe…"></textarea>
          <div class="note-boutons">
            <button type="button" class="lecture-action principale" data-note="garder"><span>Enregistrer</span>${icone.coche}</button>
            <button type="button" class="lecture-action" data-note="effacer"><span>Effacer la note</span>${icone.effacer}</button>
          </div>
        </div>
      </div>`;

    const racine = app.querySelector(".lecture");
    const defile = racine.querySelector(".lecture-defile");
    const contenu = racine.querySelector(".lecture-contenu");
    const article = racine.querySelector(".lecture-texte");
    const barre = racine.querySelector(".lecture-progression span");
    const nav = racine.querySelector(".lecture-pages");
    const numero = racine.querySelector(".lecture-page-num");
    const session = (texte = { ac: new AbortController(), page: 0, pages: 1, pas: 1 });
    const { signal } = session.ac;
    const fermerPanneaux = brancherPanneaux(racine, signal);
    brancherImpression(racine, e, signal);
    // téléphone : le titre de la barre s’efface tant que le grand titre est à l’écran
    const grandTitre = new IntersectionObserver((es) => racine.classList.toggle("en-tete", es[es.length - 1].isIntersecting), { root: defile });
    grandTitre.observe(racine.querySelector(".lecture-titre"));
    signal.addEventListener("abort", () => grandTitre.disconnect());
    // fin de l’étude : la cocher, ou passer à la suivante (ce qui la coche aussi)
    racine.querySelector(".lecture-fin").addEventListener("click", (ev) => {
      if (ev.target.closest("[data-partager-etude]")) {
        partagerLien(titre, `${titre}${num ? ` (${num})` : ""}, ${s.titre}`, lienPartage(f));
        return;
      }
      const b = ev.target.closest("[data-faite-lecture]");
      if (b) {
        const oui = b.getAttribute("aria-pressed") !== "true";
        faites.mettre(l, oui);
        b.setAttribute("aria-pressed", String(oui));
        bulle(oui ? `${j ? "Semaine" : "Étude"} marquée comme terminée` : `${j ? "Semaine" : "Étude"} remise à faire`);
      } else if (ev.target.closest("[data-terminer]") && !faites.a(l)) {
        faites.mettre(l, true);
        bulle(`${l.num ? `${j ? "Semaine" : "Étude"} ${l.num}` : j ? "Semaine" : "Étude"} terminée`);
      }
    }, { signal });
    // toucher une référence biblique : le passage s’affiche dans le panneau (assets/bible.js)
    racine.addEventListener("click", (ev) => {
      const a = ev.target.closest('a.ref[data-ouvrir="bible"]');
      if (!a || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      racine.querySelector("#panneau-bible .bible-plus").hidden = true;
      Bible.montrer(racine.querySelector("#panneau-bible"), a.getAttribute("href"));
    }, { signal });
    brancherBiblePlus(racine.querySelector("#panneau-bible"), f, signal);
    racine.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-projeter]");
      if (!b) return;
      if (!article.querySelector("p, li, .lec-q")) { bulle("Le texte de l’étude n’est pas encore là"); return; }
      fermerPanneaux();
      projeter(article, e, b);
    }, { signal });
    signal.addEventListener("abort", fermerProjection);
    const livre = () => racine.classList.contains("livre");

    const position = () => {
      if (livre()) return session.pages > 1 ? session.page / (session.pages - 1) : 0;
      const max = defile.scrollHeight - defile.clientHeight;
      return max > 0 ? defile.scrollTop / max : 0;
    };
    const progression = () => {
      if (livre()) {
        barre.style.width = `${((session.page + 1) / session.pages) * 100}%`;
        return;
      }
      const max = defile.scrollHeight - defile.clientHeight;
      barre.style.width = `${max > 0 ? Math.min(100, (defile.scrollTop / max) * 100) : 100}%`;
    };
    const allerPage = (n, anime) => {
      session.page = Math.max(0, Math.min(session.pages - 1, n));
      defile.scrollTo({ left: session.page * session.pas, top: 0, behavior: anime && !mouvementReduit() ? "smooth" : "auto" });
      numero.textContent = `Page ${session.page + 1} sur ${session.pages}`;
      nav.querySelector('[data-page="-1"]').disabled = session.page === 0;
      nav.querySelector('[data-page="1"]').disabled = session.page === session.pages - 1;
      progression();
    };
    // une question ne termine jamais une page : le verset à compléter ou la zone de réponse qui la suit
    // passerait seul à la page suivante, et la question semblerait sans place pour répondre
    const garderQuestions = () => {
      contenu.querySelectorAll(".lec-q[style]").forEach((q) => {
        q.style.removeProperty("break-before");
        q.style.removeProperty("-webkit-column-break-before");
      });
      const base = contenu.getBoundingClientRect();
      const colonne = (r) => Math.floor((r.left - base.left + 1) / session.pasColonne);
      contenu.querySelectorAll(".lec-q").forEach((q) => {
        const suite = q.nextElementSibling;
        if (!suite || suite.classList.contains("lec-q")) return;
        const rq = q.getBoundingClientRect();
        const rs = suite.getClientRects()[0];
        if (!rs || colonne(rs) <= colonne(rq) || rq.top - base.top < 8) return;
        q.style.setProperty("break-before", "column");
        q.style.setProperty("-webkit-column-break-before", "always");
      });
    };
    const paginer = (ratio) => {
      const m = parseFloat(getComputedStyle(defile).paddingLeft) || 16;
      const largeur = defile.clientWidth - 2 * m;
      if (largeur <= 0) return;
      // sur un écran large, deux pages côte à côte, comme un livre ouvert (la marge du milieu vaut les deux du bord)
      const colonnes = defile.clientWidth >= 1000 ? 2 : 1;
      racine.classList.toggle("deux-pages", colonnes === 2);
      contenu.style.width = `${largeur}px`;
      contenu.style.columnWidth = `${(largeur - 2 * m * (colonnes - 1)) / colonnes}px`;
      contenu.style.columnGap = `${2 * m}px`;
      session.pas = largeur + 2 * m;
      session.pasColonne = session.pas / colonnes;
      defile.scrollLeft = 0;
      garderQuestions();
      const fin = contenu.querySelector(".lecture-sentinelle");
      const x = fin.getBoundingClientRect().left - contenu.getBoundingClientRect().left;
      session.pages = Math.max(1, Math.floor((x + 1) / session.pas) + 1);
      allerPage(Math.round((ratio || 0) * (session.pages - 1)), false);
    };
    const changerFond = () => {
      const f = fondEffectif();
      if (racine.classList.contains(`fond-${f}`)) return;
      racine.classList.remove("fond-clair", "fond-sepia", "fond-nuit");
      racine.classList.add(`fond-${f}`);
    };
    surTheme.add(changerFond);              // à 18 h ou à 6 h, le fond « auto » change pendant la lecture
    signal.addEventListener("abort", () => surTheme.delete(changerFond));
    const appliquer = (garder) => {
      const ratio = garder ? position() : 0;
      racine.style.setProperty("--l-taille", `${reglages.taille}px`);
      changerFond();
      racine.classList.toggle("police-livre", reglages.police === "livre");
      const enLivre = reglages.mode === "feuilleter";
      racine.classList.toggle("livre", enLivre);
      nav.hidden = !enLivre;
      racine.querySelector(".taille output").textContent = reglages.taille;
      racine.querySelectorAll("[data-choix]").forEach((b) => {
        const [cle, val] = b.dataset.choix.split(":");
        b.setAttribute("aria-pressed", String(reglages[cle] === val));
      });
      if (enLivre) {
        paginer(ratio);
      } else {
        contenu.style.width = contenu.style.columnWidth = contenu.style.columnGap = "";
        defile.scrollLeft = 0;
        if (garder) defile.scrollTop = ratio * (defile.scrollHeight - defile.clientHeight);
        progression();
      }
    };
    // montrer un élément du texte : sa page (livre), ou le faire défiler en haut (au tiers si « milieu »)
    let versPartie = () => {};   // études longues : montrer la partie où se trouve un élément (défini après le chargement)
    const allerA = (cible, anime, milieu) => {
      versPartie(cible);
      if (livre()) {
        const m = parseFloat(getComputedStyle(defile).paddingLeft) || 16;
        const x = cible.getBoundingClientRect().left - defile.getBoundingClientRect().left - m + defile.scrollLeft;
        allerPage(Math.floor((x + 2) / session.pas), anime);
      } else {
        const haut = cible.getBoundingClientRect().top - defile.getBoundingClientRect().top + defile.scrollTop;
        defile.scrollTo({ top: Math.max(0, haut - (milieu ? defile.clientHeight / 3 : 12)), behavior: anime && milieu && !mouvementReduit() ? "smooth" : "auto" });
      }
    };

    // où on en est : gardé sur l’appareil, pour reprendre la lecture (accueil, réouverture)
    let pret = false;
    let minuteur = 0;
    const retenir = () => {
      if (!pret) return;
      clearTimeout(minuteur);
      minuteur = setTimeout(() => memoire.ecrire(`mission.pos.${f}`, position().toFixed(4)), 400);
    };
    memoire.ecrire("mission.derniere", f);
    memoire.ecrire("mission.lu", aujourdhui()); // pour « Ma journée » : une étude lue aujourd’hui
    noterLecture(f, titre, s && s.titre);
    signal.addEventListener("abort", () => {
      clearTimeout(minuteur);
      if (pret) memoire.ecrire(`mission.pos.${f}`, position().toFixed(4));
    });
    const noteReprise = racine.querySelector(".reprise-note");
    let minuteurNote = 0;
    noteReprise.querySelector("[data-debut]").addEventListener("click", () => {
      noteReprise.hidden = true;
      if (livre()) allerPage(0, true); else defile.scrollTo({ top: 0 });
    }, { signal });

    // passages trouvés par la recherche : surlignés, et une barre pour aller de l’un à l’autre
    const barreTrouve = racine.querySelector(".trouve-barre");
    let marques = [];
    let actuelle = -1;
    const montrerMarque = (i) => {
      if (!marques.length) return;
      actuelle = (i + marques.length) % marques.length;
      marques.forEach((m, k) => m.classList.toggle("trouve-actuel", k === actuelle));
      barreTrouve.querySelector(".trouve-compte").textContent = `${actuelle + 1} sur ${marques.length}`;
      allerA(marques[actuelle], true, true);
    };
    barreTrouve.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-trouve]");
      if (!b) return;
      const n = Number(b.dataset.trouve);
      if (n) { montrerMarque(actuelle + n); return; }
      marques.forEach((m) => m.replaceWith(...m.childNodes));
      article.normalize();
      marques = [];
      barreTrouve.hidden = true;
    }, { signal });
    const surligner = (q) => {
      const mots = motsCherches(q);
      if (!mots.length) return;
      const re = motif(mots);
      const noeuds = [];
      const w = document.createTreeWalker(article, NodeFilter.SHOW_TEXT, {
        acceptNode: (n) => (n.parentElement.closest("textarea, .lec-cache, .lec-credits") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
      });
      while (w.nextNode()) noeuds.push(w.currentNode);
      noeuds.forEach((t) => {
        const coupes = [...trouvailles(aplatir(t.data), re)];
        if (!coupes.length) return;
        const morceaux = document.createDocumentFragment();
        let i = 0;
        coupes.forEach(([d, fin]) => {
          morceaux.append(t.data.slice(i, d));
          const m = document.createElement("mark");
          m.className = "trouve";
          m.textContent = t.data.slice(d, fin);
          morceaux.append(m);
          marques.push(m);
          i = fin;
        });
        morceaux.append(t.data.slice(i));
        t.replaceWith(morceaux);
      });
      if (!marques.length) return;
      barreTrouve.querySelector(".trouve-mot").textContent = `« ${q} »`;
      barreTrouve.hidden = false;
    };

    // écouter : le téléphone lit l’étude à voix haute (synthèse vocale du navigateur, voix française)
    const boutonEcouter = racine.querySelector("[data-ecouter]");
    const barreEcoute = racine.querySelector(".ecoute-barre");
    const VITESSES = [[1, "1×", "Vitesse normale"], [1.25, "1,25×", "Plus rapide"], [0.8, "0,8×", "Plus lent"]];
    let ecoute = null; // { blocs, i, morceaux, j, vitesse, pause, u }
    const texteADire = (el) => {
      const c = el.cloneNode(true);
      c.querySelectorAll(".lec-cache, textarea, .lec-credits, sup:not(.lec-ord, .ord)").forEach((x) => x.remove());
      c.querySelectorAll("input.lec-blanc").forEach((x) => x.replaceWith(x.value.trim() || "…"));
      c.querySelectorAll("a.ref").forEach((a) => {
        const seg = Bible.analyser(Bible.passageDuLien(a.getAttribute("href")));
        a.replaceWith(seg && seg.length ? pourOreille(Bible.titre(seg)) : a.textContent);
      });
      let t = c.textContent.replace(/\s+/g, " ").trim();
      const q = el.closest(".lec-q");
      if (q && t && q.querySelector(".lec-q-corps p, .lec-q-corps li") === el) {
        const num = q.querySelector(".lec-q-num");
        if (num && /\d/.test(num.textContent)) t = `Question ${num.textContent.trim()}. ${t}`;
      }
      return t;
    };
    const blocsADire = () => [...article.querySelectorAll("h2, h3, h4, p, li, blockquote, figcaption, td, th, dt, dd")]
      .filter((el) => !el.closest(".lec-credits, .lec-source, .lec-cache, .hors-partie, .lec-lignes.lettres") && !el.querySelector("p, li, h2, h3, h4, blockquote, td, th"))
      .filter((el) => texteADire(el));
    const visible = (el) => {
      const r = el.getBoundingClientRect();
      const d = defile.getBoundingClientRect();
      return livre() ? r.left >= d.left - 2 && r.left < d.right - 2 : r.bottom > d.top + 8 && r.top < d.bottom - 8;
    };
    const finEcoute = () => {
      if (!ecoute) return;
      ecoute.u = null;
      ecoute = null;
      if (voixOccupee()) synthese.cancel();
      article.querySelectorAll(".lu-en-cours").forEach((x) => x.classList.remove("lu-en-cours"));
      barreEcoute.hidden = true;
      boutonEcouter.setAttribute("aria-pressed", "false");
    };
    const dire = () => {
      if (!ecoute || ecoute.pause) return;
      const bloc = ecoute.blocs[ecoute.i];
      if (!bloc) { finEcoute(); return; }
      if (!ecoute.morceaux) {
        ecoute.morceaux = decouper(texteADire(bloc));
        ecoute.j = 0;
        article.querySelectorAll(".lu-en-cours").forEach((x) => x.classList.remove("lu-en-cours"));
        bloc.classList.add("lu-en-cours");
        if (!visible(bloc)) allerA(bloc, true, true);
      }
      const u = new SpeechSynthesisUtterance(ecoute.morceaux[ecoute.j]);
      u.lang = "fr-FR";
      const v = voixFr();
      if (v) u.voice = v;
      u.rate = ecoute.vitesse;
      u.onend = () => {
        if (!ecoute || ecoute.u !== u) return;
        ecoute.j += 1;
        if (ecoute.j >= ecoute.morceaux.length) { ecoute.i += 1; ecoute.morceaux = null; }
        dire();
      };
      u.onerror = (ev) => { if (ecoute && ecoute.u === u && !/interrupted|canceled/.test(ev.error || "")) finEcoute(); };
      ecoute.u = u;
      synthese.speak(u);
    };
    const majBarre = () => {
      if (!ecoute) return;
      const b = barreEcoute.querySelector('[data-ecoute="pause"]');
      b.innerHTML = ecoute.pause ? icone.jouer : icone.pause;
      b.setAttribute("aria-label", ecoute.pause ? "Reprendre la lecture" : "Pause");
      barreEcoute.querySelector(".ecoute-etat").textContent = ecoute.pause ? "En pause" : "Lecture à voix haute";
      const [, court, long] = VITESSES.find(([x]) => x === ecoute.vitesse);
      const bv = barreEcoute.querySelector('[data-ecoute="vitesse"]');
      bv.textContent = court;
      bv.setAttribute("aria-label", `${long} (changer la vitesse)`);
    };
    if (synthese) {
      boutonEcouter.hidden = false;
      boutonEcouter.setAttribute("aria-pressed", "false");
      synthese.getVoices(); // certaines voix se chargent au premier appel
      boutonEcouter.addEventListener("click", () => {
        if (ecoute) { finEcoute(); return; }
        const blocs = blocsADire();
        if (!blocs.length) return;
        const depart = Math.max(0, blocs.findIndex(visible));
        ecoute = { blocs, i: depart, morceaux: null, j: 0, vitesse: Number(memoire.lire("mission.lecture.vitesse", "1")) || 1, pause: false, u: null };
        if (!VITESSES.some(([x]) => x === ecoute.vitesse)) ecoute.vitesse = 1;
        arreterParole();
        barreEcoute.hidden = false;
        boutonEcouter.setAttribute("aria-pressed", "true");
        majBarre();
        apresAnnulation(dire);
        conseilSilencieux();
      }, { signal });
      barreEcoute.addEventListener("click", (ev) => {
        const b = ev.target.closest("[data-ecoute]");
        if (!b || !ecoute) return;
        const quoi = b.dataset.ecoute;
        if (quoi === "stop") { finEcoute(); return; }
        if (quoi === "pause") {
          ecoute.pause = !ecoute.pause;
          ecoute.u = null;
          if (ecoute.pause) { if (voixOccupee()) synthese.cancel(); } else apresAnnulation(dire);
        } else if (quoi === "voix") {
          const v = voixFrancaises();
          if (v.length < 2) {
            bulle(v.length ? `Une seule voix française sur cet appareil : ${v[0].name}.` : "Pas de voix française sur cet appareil.");
          } else {
            const actuelle = voixFr();
            const suivante = v[(v.findIndex((x) => x === actuelle) + 1) % v.length];
            memoire.ecrire("mission.voix.nom", suivante.name);
            // sur iPhone et iPad, les voix naturelles se téléchargent dans les réglages : on le dit tant qu’il n’y en a pas
            bulle(appareilApple && !v.some(voixSoignee)
              ? `Voix : ${suivante.name}. Plus naturelle : Réglages › Accessibilité › Contenu énoncé › Voix › Français, puis téléchargez une voix « améliorée ».`
              : `Voix : ${suivante.name}`);
            if (!ecoute.pause) { ecoute.u = null; apresAnnulation(dire); }
          }
        } else if (quoi === "vitesse") {
          const k = VITESSES.findIndex(([x]) => x === ecoute.vitesse);
          ecoute.vitesse = VITESSES[(k + 1) % VITESSES.length][0];
          memoire.ecrire("mission.lecture.vitesse", String(ecoute.vitesse));
          if (!ecoute.pause) { ecoute.u = null; apresAnnulation(dire); }
        }
        majBarre();
      }, { signal });
      signal.addEventListener("abort", finEcoute);
    }

    const regler = (cle, val) => {
      reglages[cle] = val;
      memoire.ecrire(`mission.lecture.${cle}`, String(val));
      appliquer(true);
      if (cle === "fond") appliquerTheme();
    };
    racine.addEventListener("click", (ev) => {
      const c = ev.target.closest("[data-choix]");
      if (c) { const [cle, val] = c.dataset.choix.split(":"); regler(cle, val); return; }
      const t = ev.target.closest("[data-taille]");
      if (t) {
        const i = TAILLES.indexOf(reglages.taille) + Number(t.dataset.taille);
        if (i >= 0 && i < TAILLES.length) regler("taille", TAILLES[i]);
        return;
      }
      const pg = ev.target.closest("[data-page]");
      if (pg) { allerPage(session.page + Number(pg.dataset.page), true); return; }
      const aller = ev.target.closest("[data-aller]");
      if (aller) {
        const cible = article.querySelector(`#${CSS.escape(aller.dataset.aller)}`);
        fermerPanneaux();
        if (cible) allerA(cible, true);
      }
    }, { signal });

    // tourner les pages : glisser, toucher un bord, flèches du clavier
    let depart = null;
    defile.addEventListener("pointerdown", (ev) => {
      if (!livre() || ev.target.closest("textarea, input, a, button, label, select, mark.surl")) return;
      depart = { x: ev.clientX, y: ev.clientY };
    }, { signal });
    defile.addEventListener("pointerup", (ev) => {
      if (!depart) return;
      const dx = ev.clientX - depart.x;
      const dy = ev.clientY - depart.y;
      depart = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) allerPage(session.page + (dx < 0 ? 1 : -1), true);
      else if (Math.abs(dx) < 8 && Math.abs(dy) < 8) {
        const r = defile.getBoundingClientRect();
        const pos = (ev.clientX - r.left) / r.width;
        if (pos > 0.75) allerPage(session.page + 1, true);
        else if (pos < 0.25) allerPage(session.page - 1, true);
      }
    }, { signal });
    defile.addEventListener("pointercancel", () => { depart = null; }, { signal });
    defile.addEventListener("keydown", (ev) => {
      if (!livre() || ev.target.closest("textarea, input")) return;
      if (["ArrowRight", "PageDown"].includes(ev.key)) { ev.preventDefault(); allerPage(session.page + 1, true); }
      else if (["ArrowLeft", "PageUp"].includes(ev.key)) { ev.preventDefault(); allerPage(session.page - 1, true); }
    }, { signal });
    defile.addEventListener("scroll", () => {
      if (livre()) {
        // un champ qui prend le focus fait défiler jusqu’à sa page : on suit
        const n = Math.round(defile.scrollLeft / session.pas);
        if (n !== session.page && Math.abs(defile.scrollLeft - n * session.pas) < 2) {
          session.page = n;
          numero.textContent = `Page ${n + 1} sur ${session.pages}`;
          progression();
        }
        retenir();
        return;
      }
      progression();
      retenir();
    }, { passive: true, signal });
    let attente = 0;
    const surveillance = new ResizeObserver(() => {
      clearTimeout(attente);
      attente = setTimeout(() => { if (livre()) paginer(position()); else progression(); }, 120);
    });
    surveillance.observe(defile);
    signal.addEventListener("abort", () => { surveillance.disconnect(); clearTimeout(attente); });

    appliquer(false);
    const adresse = adresseLecture(f);
    // réseau qui rame : au bout de 12 s, on le dit au lieu de laisser attendre sans fin
    const limite = new AbortController(), tropLong = setTimeout(() => limite.abort(), 12000);
    signal.addEventListener("abort", () => { clearTimeout(tropLong); limite.abort(); });
    fetch(adresse, { signal: limite.signal })
      .then((r) => { clearTimeout(tropLong); if (!r.ok) throw new Error(String(r.status)); return r.text(); })
      .then((h) => {
        if (signal.aborted) return;
        article.innerHTML = h;
        if (window.Bible) {
          article.querySelectorAll("a.ref").forEach((a) => {
            if (Bible.analyser(Bible.passageDuLien(a.getAttribute("href")))) a.dataset.ouvrir = "bible";
          });
        }
        finirMiseEnPage(article);
        reponses(article, f, signal);
        brancherSurlignage(racine, article, f, signal);
        let demande = null;
        try {
          demande = JSON.parse(sessionStorage.getItem("mission.surligner") || "null");
          sessionStorage.removeItem("mission.surligner");
        } catch (er) { demande = null; }
        if (demande && demande.f === f && demande.q) surligner(demande.q);
        const titres = [...article.querySelectorAll("h2")];
        const liste = titres.length >= 2 ? titres : [...article.querySelectorAll("h2, h3")];
        if (liste.length >= 2) {
          racine.querySelector(".sommaire-lecture").innerHTML = liste
            .map((t) => `<li class="${t.tagName === "H3" && titres.length >= 2 ? "sous" : ""}"><button type="button" data-aller="${esc(t.id)}">${esc(t.textContent)}</button></li>`)
            .join("");
          racine.querySelector('[data-ouvrir="sommaire"]').hidden = false;
        }
        versPartie = enParties(racine, article, f, signal, { defile, livre, paginer: (x) => paginer(x), progression: () => progression(), retenir });
        appliquer(false);
        const garde = Number(memoire.lire(`mission.pos.${f}`, "0")) || 0;
        if (marques.length) {
          montrerMarque(0);
        } else if (garde > 0.02 && garde < 0.98) {
          if (livre()) paginer(garde);
          else { defile.scrollTop = garde * (defile.scrollHeight - defile.clientHeight); progression(); }
          noteReprise.hidden = false;
          minuteurNote = setTimeout(() => { noteReprise.hidden = true; }, 7000);
          signal.addEventListener("abort", () => clearTimeout(minuteurNote));
        }
        pret = true;
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (!signal.aborted && livre()) paginer(position()); });
      })
      .catch(() => {
        if (signal.aborted) return;
        clearTimeout(tropLong);
        article.innerHTML = `<p class="lecture-attente">Pas de réseau, ou réseau trop lent : cette étude n’est pas encore gardée sur cet appareil.
          Avec une connexion, l’application garde toutes les études d’elle-même, en une minute ou deux : laissez-la ouverte un instant.</p>
          <p class="lecture-attente"><button type="button" class="bouton" data-reessayer>Réessayer</button>
          <a href="#/original/${esc(f)}">Ouvrir l’original</a></p>`;
        const encore = article.querySelector("[data-reessayer]");
        if (encore) encore.addEventListener("click", () => location.reload());
      });
    return true;
  }

  // ---------- études longues : lues en parties ----------
  // Au-delà de 2 500 mots, le texte est montré une partie à la fois (coupé de préférence aux intertitres, vers
  // 1 000 mots) : « Partie 2 sur 6 », un bouton pour continuer, la partie en cours retenue sur l’appareil
  // (mission.partie.<document>). Rien n’est retiré de la page : les autres parties sont seulement cachées, si bien que
  // réponses, surlignages, sommaire, recherche et impression gardent leurs repères. « Tout afficher » revient au texte
  // entier (mission.lecture.parties = "non"). Renvoie la fonction qui montre la partie d’un élément.
  const MOTS_PARTIE = 1000;
  function enParties(racine, article, f, signal, o) {
    const mots = (el) => (el.textContent.match(/\S+/g) || []).length;
    const enfants = [...article.children].filter((el) => !el.classList.contains("lec-credits"));
    const comptes = enfants.map(mots);
    const total = comptes.reduce((n, x) => n + x, 0);
    if (total < 2500 || enfants.length < 6) return () => {};
    const titre = (el) => /^H[2-4]$/.test(el.tagName);
    const chapitre = (el) => el.classList.contains("lec-chapitre");   // un livre : un chapitre commence toujours une partie
    const parties = [[]];
    let n = 0;
    let reste = total;
    enfants.forEach((el, i) => {
      const coupe = parties[parties.length - 1].length && reste > 350
        && ((n >= MOTS_PARTIE * 0.6 && titre(el) && !titre(enfants[i - 1])) || (n >= MOTS_PARTIE * 1.3 && !titre(enfants[i - 1])) || (chapitre(el) && n >= MOTS_PARTIE * 0.15));
      if (coupe) {
        // le titre d'une série, juste au-dessus d'un chapitre, passe avec lui dans la partie suivante
        const avant = parties[parties.length - 1];
        const tete = [];
        while (avant.length > 1 && titre(avant[avant.length - 1])) tete.unshift(avant.pop());
        parties.push(tete); n = 0;
      }
      parties[parties.length - 1].push(el);
      n += comptes[i];
      reste -= comptes[i];
    });
    if (parties.length < 2) return () => {};
    [...article.children].forEach((el) => { if (el.classList.contains("lec-credits")) parties[parties.length - 1].push(el); });
    const rang = new Map();
    parties.forEach((l, i) => l.forEach((el) => rang.set(el, i)));
    const nom = (i) => { const h = parties[i].find(titre); return h ? h.textContent.trim().replace(/\s+/g, " ").slice(0, 70) : ""; };
    const minutes = (i) => Math.max(1, Math.round(parties[i].reduce((x, el) => x + mots(el), 0) / 180));
    // dans un livre, le chapitre où l'on est quand la partie ne s'ouvre pas sur son titre
    let dernier = "";
    const enCours = parties.map((l) => {
      const avant = chapitre(l[0]) ? "" : dernier;
      l.filter(chapitre).forEach((h) => { dernier = h.textContent.trim(); });
      return avant;
    });
    const haut = document.createElement("nav");
    haut.className = "parties parties-haut"; haut.setAttribute("aria-label", "Parties de l’étude");
    const bas = document.createElement("nav");
    bas.className = "parties parties-bas"; bas.setAttribute("aria-label", "Suite de l’étude");
    article.before(haut); article.after(bas);
    const fin = racine.querySelector(".lecture-fin");
    let actuelle = -1;
    let entier = memoire.lire("mission.lecture.parties", "oui") === "non";
    const montrer = (i, remonter) => {
      i = Math.max(0, Math.min(parties.length - 1, i));
      actuelle = i;
      rang.forEach((p, el) => el.classList.toggle("hors-partie", !entier && p !== i));
      if (fin) fin.hidden = !entier && i < parties.length - 1;
      if (entier) {
        haut.innerHTML = `<button type="button" class="parties-lien" data-parties="decouper">Lire en ${parties.length} parties</button>`;
        bas.innerHTML = "";
      } else {
        haut.innerHTML = `<p class="parties-ou"><strong>Partie ${i + 1} sur ${parties.length}</strong><span>environ ${minutes(i)} min</span></p>
          ${enCours[i] ? `<p class="parties-chapitre">${esc(enCours[i])}</p>` : ""}
          <ol class="parties-points${parties.length > 24 ? " serres" : ""}" aria-hidden="true">${parties.map((x, k) => `<li class="${k < i ? "lue" : k === i ? "ici" : ""}"></li>`).join("")}</ol>`;
        bas.innerHTML = `${i < parties.length - 1 ? `<button type="button" class="lecture-action principale" data-parties="suite">
            <span>Continuer : partie ${i + 2} sur ${parties.length}${nom(i + 1) ? `<small>${esc(nom(i + 1))}</small>` : ""}</span>${chevronDroit}</button>` : ""}
          <div class="parties-autres">
            ${i > 0 ? '<button type="button" class="parties-lien" data-parties="avant">Partie précédente</button>' : ""}
            <button type="button" class="parties-lien" data-parties="entier">Tout afficher</button>
          </div>`;
        memoire.ecrire(`mission.partie.${f}`, String(i));
      }
      if (remonter) {
        // la suite s'ouvre sur « Partie 2 sur 6 », sans repasser par l'image de couverture
        if (o.livre()) o.paginer(0);
        else {
          o.defile.scrollTop = i ? o.defile.scrollTop + haut.getBoundingClientRect().top - o.defile.getBoundingClientRect().top - 14 : 0;
          o.progression();
        }
        o.retenir();
      } else if (o.livre()) o.paginer(0);
    };
    const clic = (ev) => {
      const b = ev.target.closest("[data-parties]");
      if (!b) return;
      const quoi = b.dataset.parties;
      if (quoi === "entier" || quoi === "decouper") {
        entier = quoi === "entier";
        memoire.ecrire("mission.lecture.parties", entier ? "non" : "oui");
        montrer(actuelle, quoi === "decouper");
        return;
      }
      montrer(actuelle + (quoi === "suite" ? 1 : -1), true);
    };
    haut.addEventListener("click", clic, { signal });
    bas.addEventListener("click", clic, { signal });
    signal.addEventListener("abort", () => { haut.remove(); bas.remove(); });
    montrer(Number(memoire.lire(`mission.partie.${f}`, "0")) || 0, false);
    return (cible) => {
      if (entier || !cible) return;
      let el = cible;
      while (el && el.parentElement !== article) el = el.parentElement;
      const p = el ? rang.get(el) : undefined;
      if (p !== undefined && p !== actuelle) montrer(p, false);
    };
  }

  // un nombre ne quitte pas son unité au bout d’une ligne : « 8 ans », « 10 minutes », « 457 av. J.-C. »
  const RE_UNITE = /(\d) (?=(?:ans?|jours?|semaines?|mois|années?|siècles?|heures?|minutes?|min|secondes?|fois|versets?|chapitres?|personnes?|volumes?|pages?|étapes?|leçons?|études?|points?|kg|km|cm|m|%|€|a[vp]\.|apr\.)(?![\wÀ-ÿ]))/g;

  // Trois retouches d’affichage, qui n’ajoutent ni n’enlèvent un seul signe (surlignages et recherche gardent leurs repères) :
  // « ( » et « ) » restent collés à la référence qu’ils entourent ; un paragraphe de plus de 700 signes reçoit, sur
  // téléphone, un peu d’air entre deux phrases, tous les 350 signes environ (.lec-souffle, sans effet sur grand écran).
  function finirMiseEnPage(article) {
    article.querySelectorAll("a.ref").forEach((a) => {
      if (a.textContent.length > 26) a.classList.add("long");
      if (a.parentElement.closest(".insecable")) return;
      const av = a.previousSibling, ap = a.nextSibling;
      const g = av && av.nodeType === 3 && /(?:[\wÀ-ÿ]{1,2}[’'])?[(«“’'][\u00a0\u202f]?$/.exec(av.data);
      const d = ap && ap.nodeType === 3 && /^[\u00a0\u202f]?[).,;:?!…»”*]+/.exec(ap.data);
      if (!g && !d) return;
      const s = document.createElement("span");
      s.className = "insecable";
      a.before(s);
      if (g) { av.data = av.data.slice(0, g.index); s.append(g[0]); }
      s.append(a);
      if (d) { s.append(d[0]); ap.data = ap.data.slice(d[0].length); }
    });
    const mots = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
    while (mots.nextNode()) {
      const t = mots.currentNode;
      // (pas dans un tableau : ses colonnes sont étroites, mieux vaut y couper)
      if (/\d/.test(t.data) && !t.parentElement.closest("td, th")) { const x = t.data.replace(RE_UNITE, "$1\u00a0").replace(/\b(av|ap|apr)\. (?=J\.)/g, "$1.\u00a0").replace(/(^|[\s(«])(n°|pp?\.|vol\.|chap\.|v\.) (?=\d)/g, "$1$2\u00a0"); if (x !== t.data) t.data = x; }
    }
    article.querySelectorAll("p, li").forEach((bloc) => {
      if (bloc.textContent.length < 700 || bloc.querySelector("p, li, input, textarea") || bloc.closest(".lec-credits, .lec-q")) return;
      let depuis = 0;
      const reste = () => bloc.textContent.length;
      const total = reste();
      let vu = 0, ouverts = 0;
      const textes = [];
      const w = document.createTreeWalker(bloc, NodeFilter.SHOW_TEXT);
      while (w.nextNode()) textes.push(w.currentNode);
      textes.forEach((noeud) => {
        let n = noeud;
        const direct = n.parentElement === bloc;
        let k = 0;
        while (k < n.data.length) {
          const c = n.data[k];
          if ("«“([".includes(c)) ouverts += 1;
          else if ("»”)]".includes(c)) ouverts = Math.max(0, ouverts - 1);
          vu += 1;
          k += 1;
          // une fin de phrase, hors guillemets et parenthèses, suivie d’une majuscule
          if (direct && c === " " && ouverts === 0 && vu - depuis > 330 && total - vu > 200
            && /[.!?…][»”)\u00a0\u202f]*$/.test(n.data.slice(Math.max(0, k - 5), k - 1)) && /^[A-ZÀ-Ý«“]/.test(n.data.slice(k))
            && !/(?:^|\s)(?:[A-Z]|[Cc]f|[Vv]oir|p|pp|v|vs|ch|chap|vol|apr|av|M|Dr|St|J\.-C)\.$/.test(n.data.slice(0, k - 1))) {
            const suite = n.splitText(k);
            const air = document.createElement("span");
            air.className = "lec-souffle";
            suite.before(air);
            n = suite;
            k = 0;
            depuis = vu;
          }
        }
      });
    });
  }
  // réponses, mots à compléter et cases cochées : gardés sur l’appareil, par document
  // une question sans zone de réponse (études à compléter, comme Historacles) en reçoit une, comme dans
  // les autres études ; pas dans les fiches de l’animateur, qui donnent déjà les réponses.
  // (aussi utilisé par « Mon carnet » pour retrouver la question de chaque réponse)
  // Un cadre pour écrire sous chaque question. Le guide de l’animateur en a aussi à l’écran (demandé le 7 déc. 2026 :
  // « il n’y a pas de cadre pour répondre ») ; à l’impression il n’a pas de lignes, puisque les réponses y sont imprimées.
  function ajouterZonesReponse(article, f, impression) {
    const e = documents.get(f);
    const garde = (k) => memoire.lire(`mission.rep.${f}.${k}`, "");
    if (!(impression && e && e.d && e.d.role === "animateur")) {
      article.querySelectorAll(".lec-q").forEach((q, i) => {
        const corps = q.querySelector(".lec-q-corps");
        // une question à volets a ses cases dans les volets ; « data-rang » garde le numéro d’une question qui a changé de rang ;
        // « data-cle » le donne en entier (vide : pas de zone, la question est déjà remplie pour l’animateur)
        const cle = q.dataset.cle;
        if (!corps || q.matches(".lec-q-volets") || q.querySelector("textarea, input") || cle === "" || (!cle && !corps.textContent.includes("?"))) return;
        const num = (q.querySelector(".lec-q-num") || {}).textContent || String(i + 1);
        const zone = `<textarea data-q="${cle || `l${q.dataset.rang || i + 1}`}" rows="2" placeholder="Votre réponse"
          aria-label="Votre réponse à la question ${esc(num.trim())}"></textarea>`;
        const attendue = corps.querySelector(":scope > .lec-reponse");      // la réponse attendue vient après la sienne
        if (attendue) attendue.insertAdjacentHTML("beforebegin", zone);
        else corps.insertAdjacentHTML("beforeend", zone);
      });
      // une étude remise en page n’a plus toutes ses anciennes cases : celles où l’on avait écrit restent sous leur question
      if (!impression) article.querySelectorAll(".lec-q[data-avant]").forEach((q) => {
        q.dataset.avant.split(" ").forEach((n) => {
          if (!garde(`q${n}`).trim() && !(/^b/.test(n) && garde(n).trim())) return;
          q.querySelector(".lec-q-corps").insertAdjacentHTML("beforeend", `<textarea data-q="${esc(n)}" rows="2" aria-label="Ce que vous aviez écrit"></textarea>`);
        });
      });
      // une ligne qui était un blanc (« b4 ») est devenue une case : ce qu’on y avait écrit la suit
      article.querySelectorAll('textarea[data-q^="b"]').forEach((t) => {
        const [avant, apres] = [`mission.rep.${f}.${t.dataset.q}`, `mission.rep.${f}.q${t.dataset.q}`];
        if (!garde(t.dataset.q) || memoire.lire(apres, null) !== null) return;
        memoire.ecrire(apres, garde(t.dataset.q));
        if (memoire.lire(apres, null) !== null) try { localStorage.removeItem(avant); } catch (err) { /* rien */ }
      });
      // section « Votre réponse » en fin d’étude (Historacles) : sa question personnelle reçoit aussi une zone
      article.querySelectorAll("h2, h3").forEach((h, k) => {
        if (!/votre réponse|votre réflexion/i.test(h.textContent)) return;
        for (let el = h.nextElementSibling, m = 0; el && !/^H[1-3]$/.test(el.tagName); el = el.nextElementSibling) {
          const apres = el.nextElementSibling;
          if (el.tagName !== "P" || !el.textContent.trim().endsWith("?")
            || (apres && (apres.matches("textarea") || apres.querySelector("textarea, input")))) continue;
          m += 1;
          el.insertAdjacentHTML("afterend", `<textarea data-q="r${k + 1}-${m}" rows="3" placeholder="Votre réponse"
            aria-label="Votre réponse : ${esc(el.textContent.trim().slice(0, 90))}"></textarea>`);
          el = el.nextElementSibling;
        }
      });
    }
  }
  // le mot attendu dans un blanc (« data-r », écrit par outils/lecture/fiches.py), sans regarder les accents, l’article ni le pluriel,
  // en lettres ou en chiffres
  const NOMBRES = { un: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, onze: 11, douze: 12, quarantedeux: 42 };
  const motNu = (t) => {
    const m = String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/œ/g, "oe").replace(/æ/g, "ae")
      .replace(/[^a-z0-9]+/g, " ").trim().replace(/^(?:l|les?|la|d|du|des?|un|une|aux?) (?=.)/, "").replace(/ /g, "");
    return String(NOMBRES[m] || m.replace(/(..)[sx]$/, "$1"));
  };
  const motJuste = (saisi, attendu) => !!attendu && !!motNu(saisi) && motNu(saisi) === motNu(attendu);
  function reponses(article, f, signal) {
    const cle = (k) => `mission.rep.${f}.${k}`;
    ajouterZonesReponse(article, f);
    // une case s’agrandit avec le texte : sur un téléphone, rien ne permet de l’étirer à la main
    const grandir = (t) => {
      if (!t.offsetParent) return;                                   // partie cachée : mesurée quand on y touche
      if (!t.dataset.base) t.dataset.base = t.offsetHeight;
      t.style.height = "auto";
      t.style.height = `${Math.max(Number(t.dataset.base), t.scrollHeight + 3)}px`;
    };
    article.querySelectorAll("textarea[data-q]").forEach((t) => {
      t.value = memoire.lire(cle(`q${t.dataset.q}`), "");
      if (t.value) requestAnimationFrame(() => grandir(t));
      t.addEventListener("focus", () => { if (t.value) grandir(t); }, { signal });
      t.addEventListener("input", () => { memoire.ecrire(cle(`q${t.dataset.q}`), t.value); grandir(t); }, { signal });
    });
    // un mot à compléter s’élargit à mesure qu’on écrit : la réponse reste lisible en entier ; trouvé, il reçoit un ✓
    // (un autre mot n’est jamais marqué faux : une autre traduction peut le dire autrement)
    const elargir = (t) => {
      const juste = motJuste(t.value, t.dataset.r);
      if (juste !== t.classList.contains("juste")) {
        t.classList.toggle("juste", juste);
        t.setAttribute("aria-label", juste ? "Mot à compléter : trouvé" : "Mot à compléter");
      }
      t.size = Math.min(30, Math.max(Number(t.dataset.taille), t.value.length + (juste ? 3 : 1)));
    };
    // tant qu’on est dans une case dont le mot manque : « Voir le mot », juste au-dessous
    let aide = null;
    const retirerAide = () => { if (aide) { aide.remove(); aide = null; } };
    const proposer = (t) => {
      retirerAide();
      if (!t.dataset.r || t.classList.contains("juste")) return;
      aide = document.createElement("button");
      aide.type = "button";
      aide.className = "lec-voir-mot";
      aide.tabIndex = -1;
      aide.textContent = "Voir le mot";
      aide.addEventListener("pointerdown", (ev) => ev.preventDefault(), { signal });      // la case garde la main, et le clavier reste ouvert
      aide.addEventListener("click", () => { t.value = t.dataset.r; t.dispatchEvent(new Event("input", { bubbles: true })); }, { signal });
      article.append(aide);
      const c = t.getBoundingClientRect(), a = article.getBoundingClientRect();
      aide.style.top = `${c.bottom - a.top + 5}px`;
      aide.style.left = `${Math.max(0, Math.min(c.left - a.left, a.width - aide.offsetWidth))}px`;
    };
    const blancs = [...article.querySelectorAll("input.lec-blanc[data-b]")];
    blancs.forEach((t) => {
      t.dataset.taille = t.size;
      t.value = memoire.lire(cle(`b${t.dataset.b}`), "");
      elargir(t);
      t.enterKeyHint = "next";
      t.addEventListener("input", () => {
        if (t.classList.contains("lec-code-saisie")) t.value = /^(v|ok|✔)$/i.test(t.value.trim()) ? "✓" : t.value.toUpperCase();
        memoire.ecrire(cle(`b${t.dataset.b}`), t.value); elargir(t); proposer(t);
      }, { signal });
      t.addEventListener("focus", () => proposer(t), { signal });
      t.addEventListener("blur", () => setTimeout(() => { if (document.activeElement !== t && (!aide || !blancs.includes(document.activeElement))) retirerAide(); }, 180), { signal });
      t.addEventListener("keydown", (ev) => {                       // Entrée (« Suivant » au clavier du téléphone) : le blanc suivant
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        const l = blancs.filter((x) => x.offsetParent), n = l[l.indexOf(t) + 1];
        if (n) n.focus(); else t.blur();
      }, { signal });
    });
    article.querySelectorAll('input[type="checkbox"][data-c]').forEach((t) => {
      // « Vrai » et « Faux » étaient deux blancs à cocher à la main (« data-avant ») : ce qui y était écrit compte encore
      t.checked = memoire.lire(cle(`c${t.dataset.c}`), t.dataset.avant && memoire.lire(cle(t.dataset.avant), "").trim() ? "1" : "") === "1";
      t.addEventListener("change", () => memoire.ecrire(cle(`c${t.dataset.c}`), t.checked ? "1" : ""), { signal });
    });
    // quiz : une seule réponse, ou autant que l’énoncé en demande (« Choisissez les 2 meilleures réponses ») ;
    // un choix de trop remplace le plus ancien
    article.querySelectorAll(".lec-quiz").forEach((z) => {
      const voulu = z.querySelector(".lec-quiz-nb");
      const max = Number(((voulu && voulu.textContent.match(/\d+/)) || [1])[0]) || 1;
      const pris = [...z.querySelectorAll("input[data-c]:checked")];
      z.addEventListener("change", (ev) => {
        const t = ev.target.closest("input[data-c]");
        if (!t) return;
        const i = pris.indexOf(t);
        if (i >= 0) pris.splice(i, 1);
        if (!t.checked) return;
        pris.push(t);
        while (pris.length > max) {
          const vieux = pris.shift();
          vieux.checked = false;
          memoire.ecrire(cle(`c${vieux.dataset.c}`), "");
        }
      }, { signal });
    });
  }

  // ---------- passages surlignés et notes (mode lecture), gardés sur l’appareil : mission.surl.<document> ----------
  // un passage = un morceau de texte d’un bloc (paragraphe, élément de liste, titre…) : { id, g (groupe), b (n° du bloc),
  // d, f (début et fin dans le texte du bloc), t (le texte), c (couleur), n (note, sur le premier morceau du groupe), date }
  const COULEURS_SURL = [["jaune", "jaune"], ["vert", "vert"], ["rose", "rose"], ["bleu", "bleu"]];
  const BLOCS_SURL = "p, li, h2, h3, h4, blockquote, figcaption, td, th, dt, dd";
  const surl = {
    lire: (f) => lireJson(`mission.surl.${f}`, [], (l) => Array.isArray(l)),
    ecrire(f, l) {
      if (l.length) memoire.ecrire(`mission.surl.${f}`, JSON.stringify(l));
      else try { localStorage.removeItem(`mission.surl.${f}`); } catch (e) { /* rien */ }
    },
  };
  const blocsSurl = (article) => [...article.querySelectorAll(BLOCS_SURL)]
    .filter((el) => !el.closest(".lec-credits") && !el.querySelector(BLOCS_SURL));
  // le texte d’un bloc, sans les zones de réponse ni les étiquettes cachées
  const textesDe = (bloc) => {
    const l = [];
    const w = document.createTreeWalker(bloc, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement && n.parentElement.closest("textarea, .lec-cache, select") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    while (w.nextNode()) l.push(w.currentNode);
    return l;
  };
  const texteBloc = (bloc) => textesDe(bloc).map((t) => t.data).join("");
  // Une étude reprise (intertitres, paragraphes recoupés, espaces insécables) déplace ses blocs : un passage se retrouve par
  // son texte, espaces mis à part, dans le bloc le plus proche de l’ancien. Rend { b, d, f } ou null.
  function retrouverPassage(blocs, h) {
    const exact = blocs[h.b] && texteBloc(blocs[h.b]);
    if (exact && exact.slice(h.d, h.f) === h.t) return { b: h.b, d: h.d, f: h.f };
    // ni les espaces, ni la ponctuation, ni les capitales ne comptent : la typographie d’une étude peut être reprise
    const blanc = /[^\p{L}\p{N}]/u;
    const serre = (x) => [...x].filter((c) => !blanc.test(c)).map((c) => (c.toLowerCase().length === 1 ? c.toLowerCase() : c)).join("");
    const cherche = serre(h.t);
    if (!cherche) return null;
    const ordre = blocs.map((_, i) => i).sort((a, b) => Math.abs(a - h.b) - Math.abs(b - h.b));
    for (const b of ordre) {
      const t = texteBloc(blocs[b]);
      if (t.length < cherche.length) continue;
      const i = serre(t).indexOf(cherche);
      if (i < 0) continue;
      const rangs = [];
      for (let k = 0; k < t.length; k += 1) if (!blanc.test(t[k])) rangs.push(k);
      return { b, d: rangs[i], f: rangs[i + cherche.length - 1] + 1 };
    }
    return null;
  }
  // une position (nœud, décalage) dans un bloc → nombre de caractères du texte du bloc qui la précèdent
  function decalage(bloc, noeud, off) {
    const r = document.createRange();
    r.setStart(bloc, 0);
    try { r.setEnd(noeud, off); } catch (e) { return 0; }
    let n = 0;
    for (const t of textesDe(bloc)) {
      if (!r.intersectsNode(t)) continue;
      const debut = t === r.startContainer ? r.startOffset : 0;
      const fin = t === r.endContainer ? r.endOffset : t.length;
      n += Math.max(0, fin - debut);
    }
    return n;
  }
  function envelopper(bloc, d, f, classe, h) {
    const marques = [];
    let pos = 0;
    for (const t of textesDe(bloc)) {
      const a = pos;
      const z = pos + t.length;
      pos = z;
      if (z <= d || a >= f) continue;
      let n = t;
      const i = Math.max(0, d - a);
      const j = Math.min(t.length, f - a);
      if (j < n.length) n.splitText(j);
      if (i > 0) n = n.splitText(i);
      const m = document.createElement("mark");
      m.className = classe;
      m.dataset.h = h;
      n.replaceWith(m);
      m.append(n);
      marques.push(m);
    }
    return marques;
  }
  function brancherSurlignage(racine, article, f, signal) {
    const barre = racine.querySelector(".surl-barre");
    const panneauNote = racine.querySelector("#panneau-note");
    const voile = racine.querySelector(".voile-lecture");
    let choix = null; // passage choisi, pas encore surligné : [{ b, d, f, t }]
    let groupe = null; // passage surligné touché
    let noteDe = null; // groupe dont la note est ouverte
    const appliquer = () => {
      article.querySelectorAll("mark.surl").forEach((m) => m.replaceWith(...m.childNodes));
      article.normalize();
      const blocs = blocsSurl(article);
      const liste = surl.lire(f);
      const parGroupe = new Map();
      let deplace = false;
      liste.forEach((h) => {
        const ou = retrouverPassage(blocs, h);
        if (!ou) return;
        if (ou.b !== h.b || ou.d !== h.d || ou.f !== h.f) {
          Object.assign(h, ou, { t: texteBloc(blocs[ou.b]).slice(ou.d, ou.f) });
          deplace = true;
        }
        const marques = envelopper(blocs[ou.b], ou.d, ou.f, `surl c-${h.c}`, h.g);
        if (!parGroupe.has(h.g)) parGroupe.set(h.g, { note: "", marques: [] });
        const x = parGroupe.get(h.g);
        x.marques.push(...marques);
        if (h.n) x.note = h.n;
      });
      parGroupe.forEach(({ note, marques }) => {
        const der = marques[marques.length - 1];
        if (note && der) { der.classList.add("a-note"); der.dataset.note = note; }
      });
      if (deplace) surl.ecrire(f, liste);
    };
    const cacher = () => {
      barre.hidden = true;
      choix = null;
      groupe = null;
    };
    const montrer = (mode) => {
      barre.hidden = false;
      barre.querySelector('[data-surl="effacer"]').hidden = mode !== "edition";
      const c = mode === "edition" ? (surl.lire(f).find((h) => h.g === groupe) || {}).c : "";
      barre.querySelectorAll("[data-couleur]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.couleur === c)));
    };
    const lireChoix = () => {
      const sel = document.getSelection();
      if (!sel || sel.isCollapsed || !sel.rangeCount) { if (choix) cacher(); return; }
      const r = sel.getRangeAt(0);
      if (!article.contains(r.commonAncestorContainer) && !r.commonAncestorContainer.contains(article)) return;
      const depart = r.startContainer.nodeType === 1 ? r.startContainer : r.startContainer.parentElement;
      if (depart && depart.closest("textarea, input, select")) return;
      const morceaux = [];
      blocsSurl(article).forEach((bloc, b) => {
        if (!r.intersectsNode(bloc)) return;
        const texte = texteBloc(bloc);
        let d = bloc.contains(r.startContainer) ? decalage(bloc, r.startContainer, r.startOffset) : 0;
        let fin = bloc.contains(r.endContainer) ? decalage(bloc, r.endContainer, r.endOffset) : texte.length;
        const brut = texte.slice(d, fin);
        d += brut.length - brut.trimStart().length;
        fin -= brut.length - brut.trimEnd().length;
        // un mot coupé par la sélection est pris en entier
        const lettre = /[\p{L}\p{N}’'-]/u;
        while (d > 0 && d < fin && lettre.test(texte[d - 1]) && lettre.test(texte[d])) d -= 1;
        while (fin < texte.length && fin > d && lettre.test(texte[fin]) && lettre.test(texte[fin - 1])) fin += 1;
        if (fin > d) morceaux.push({ b, d, f: fin, t: texte.slice(d, fin) });
      });
      if (!morceaux.length) return;
      choix = morceaux;
      groupe = null;
      montrer("nouveau");
    };
    let attente = 0;
    document.addEventListener("selectionchange", () => { clearTimeout(attente); attente = setTimeout(lireChoix, 250); }, { signal });
    signal.addEventListener("abort", () => clearTimeout(attente));
    // toucher un passage surligné : changer sa couleur, sa note, ou l’effacer
    article.addEventListener("click", (ev) => {
      const m = ev.target.closest("mark.surl");
      if (!m || ev.target.closest("a, textarea, input")) return;
      const sel = document.getSelection();
      if (sel && !sel.isCollapsed) return;
      groupe = m.dataset.h;
      choix = null;
      montrer("edition");
    }, { signal });
    const creer = (couleur) => {
      const g = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
      const date = dateIso(new Date());
      surl.ecrire(f, [...surl.lire(f), ...choix.map((m, k) => ({ id: `${g}-${k}`, g, b: m.b, d: m.d, f: m.f, t: m.t, c: couleur, n: "", date }))]);
      const sel = document.getSelection();
      if (sel) sel.removeAllRanges();
      appliquer();
      return g;
    };
    const ouvrirNote = (g) => {
      const liste = surl.lire(f).filter((h) => h.g === g);
      if (!liste.length) return;
      noteDe = g;
      panneauNote.querySelector(".note-passage").textContent = liste.map((h) => h.t).join(" … ");
      panneauNote.querySelector(".note-texte").value = liste[0].n || "";
      voile.hidden = false;
      panneauNote.hidden = false;
      panneauNote.querySelector(".note-texte").focus();
    };
    // les boutons de la barre gardent le texte choisi (sinon le toucher le désélectionne avant le clic)
    barre.addEventListener("pointerdown", (ev) => { if (ev.target.closest("button")) ev.preventDefault(); }, { signal });
    barre.addEventListener("click", (ev) => {
      const coul = ev.target.closest("[data-couleur]");
      const act = ev.target.closest("[data-surl]");
      if (coul) {
        if (choix) { creer(coul.dataset.couleur); bulle("Passage surligné : il est aussi dans Mon carnet"); }
        else if (groupe) {
          surl.ecrire(f, surl.lire(f).map((h) => (h.g === groupe ? { ...h, c: coul.dataset.couleur } : h)));
          appliquer();
        }
        cacher();
        return;
      }
      if (!act) return;
      const quoi = act.dataset.surl;
      if (quoi === "fermer") { const sel = document.getSelection(); if (sel && choix) sel.removeAllRanges(); cacher(); return; }
      if (quoi === "note") {
        const g = choix ? creer("jaune") : groupe;
        cacher();
        if (g) ouvrirNote(g);
        return;
      }
      if (quoi === "effacer" && groupe) {
        surl.ecrire(f, surl.lire(f).filter((h) => h.g !== groupe));
        appliquer();
        cacher();
        bulle("Surlignage effacé");
      }
    }, { signal });
    panneauNote.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-note]");
      if (!b || !noteDe) return;
      const texte = b.dataset.note === "garder" ? panneauNote.querySelector(".note-texte").value.trim() : "";
      let premier = true;
      surl.ecrire(f, surl.lire(f).map((h) => {
        if (h.g !== noteDe) return h;
        const n = premier ? texte : "";
        premier = false;
        return { ...h, n };
      }));
      appliquer();
      voile.hidden = true;
      panneauNote.hidden = true;
      bulle(texte ? "Note enregistrée" : "Note effacée");
      noteDe = null;
    }, { signal });
    appliquer();
  }

  // ---------- shorts des études : une idée clé et un verset clé par étude (donnees/shorts.json, outils/shorts/) ----------
  const VERSION_SHORTS = "22";
  let shortsCharges = null;
  let shortsPrets = null;   // la liste, une fois lue : l’accueil se dessine alors d’un seul coup
  function chargerShorts() {
    if (!shortsCharges) {
      shortsCharges = fetch(`donnees/shorts.json?v=${VERSION_SHORTS}`)
        .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
        .then((d) => (shortsPrets = d.shorts.map((x) => {
          const s = series[x.s];
          const l = s && s.lecons[x.n];
          // l’image haute du short ; sinon celle de l’étude, ou la photo de couverture de la série
          const img = x.p ? `shorts/${x.p}` : l.image || photoSerie(s);
          return s && l && aTexte(x.f) ? { ...x, id: x.f, serie: s, lecon: l, niveau: s.niveau, img } : null;
        }).filter(Boolean)));
      shortsCharges.catch(() => { shortsCharges = null; });
    }
    return shortsCharges;
  }
  // shorts déjà regardés sur cet appareil (plus d’une seconde et demie à l’écran)
  const vus = {
    liste() { try { const l = JSON.parse(memoire.lire("mission.shorts.vus", "[]")); return Array.isArray(l) ? l : []; } catch (e) { return []; } },
    noter(id) {
      const l = this.liste().filter((x) => x !== id);
      l.push(id);
      memoire.ecrire("mission.shorts.vus", JSON.stringify(l.slice(-600)));
    },
  };
  // l’ordre des shorts change toutes les heures (le même pour tous à la même heure), sans deux shorts
  // de la même série à la suite ; puis ceux déjà vus passent après les autres : chaque visite montre du neuf.
  // Quand tout a été vu, on repart pour un tour.
  function ordreDuJour(tous) {
    const j = new Date();
    let a = (((j.getFullYear() * 13 + j.getMonth()) * 32 + j.getDate()) * 24 + j.getHours()) >>> 0;
    const hasard = () => {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    const l = tous.slice();
    for (let i = l.length - 1; i > 0; i--) {
      const k = Math.floor(hasard() * (i + 1));
      [l[i], l[k]] = [l[k], l[i]];
    }
    for (let i = 1; i < l.length; i++) {
      if (l[i].s !== l[i - 1].s) continue;
      const k = l.findIndex((x, m) => m > i && x.s !== l[i - 1].s && (!l[m + 1] || l[m + 1].s !== l[i].s));
      if (k > 0) [l[i], l[k]] = [l[k], l[i]];
    }
    const deja = new Set(vus.liste());
    const neufs = l.filter((x) => !deja.has(x.id));
    if (!neufs.length) {
      memoire.ecrire("mission.shorts.vus", "[]");
      return l;
    }
    return [...neufs, ...l.filter((x) => deja.has(x.id))];
  }
  // shorts aimés, gardés sur l’appareil, les derniers en premier
  const aimes = {
    liste() { try { const l = JSON.parse(memoire.lire("mission.shorts.aimes", "[]")); return Array.isArray(l) ? l : []; } catch (e) { return []; } },
    a(id) { return this.liste().includes(id); },
    basculer(id) {
      const avant = this.liste();
      const oui = !avant.includes(id);
      memoire.ecrire("mission.shorts.aimes", JSON.stringify(oui ? [id, ...avant] : avant.filter((x) => x !== id)));
      return oui;
    },
  };
  const imgShort = (nom) => `assets/images/${nom.split("/").map(encodeURIComponent).join("/")}.webp`;
  const imgPetit = (nom) => `assets/images/p/${nom.split("/").map(encodeURIComponent).join("/")}.webp`;   // vignette (petites.py)
  // une photo posée en fond : la grande ; sans réseau, si elle n’a jamais été ouverte, la vignette gardée d’avance la remplace
  function poserFond(el, nom) {
    el.style.backgroundImage = `url("${imgShort(nom)}")`;
    const essai = new Image();
    essai.onerror = () => { el.style.backgroundImage = `url("${imgPetit(nom)}")`; };
    essai.src = imgShort(nom);
  }
  const ouShort = (l) => (l.num ? `Étude ${l.num} · ${l.titre}` : l.titre);
  // ce que dit la voix : l’idée, puis le verset et sa référence
  const texteAOreille = (x) => `${x.i} ${pourOreille(x.r)} : ${x.t.replace(/\n/g, " ")}`;
  const hasardDe = (graine) => {
    let a = graine >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };
  // le short du jour : le même pour tous ce jour-là, un autre le lendemain (ordre mélangé une fois pour toutes)
  function shortDuJour(tous, j = new Date()) {
    if (!tous.length) return null;
    const ordre = tous.slice().sort((a, b) => (a.id < b.id ? -1 : 1));
    const h = hasardDe(1984);
    for (let i = ordre.length - 1; i > 0; i--) {
      const k = Math.floor(h() * (i + 1));
      [ordre[i], ordre[k]] = [ordre[k], ordre[i]];
    }
    return ordre[Math.floor(Date.UTC(j.getFullYear(), j.getMonth(), j.getDate()) / 86400000) % ordre.length];
  }
  // la grande photo des études des huit prochains jours est prise d’avance (une centaine de Ko chacune) : l’accueil garde
  // sa photo nette même sans réseau. Le service worker les range ; ici, on ne demande que celles qui manquent.
  let photosPrises = "";
  async function prendrePhotosDesJours() {
    const jour = new Date().toDateString();
    if (photosPrises === jour || !("caches" in window) || !(navigator.serviceWorker && navigator.serviceWorker.controller)
      || navigator.onLine === false || (navigator.connection && navigator.connection.saveData)) return;
    photosPrises = jour;
    try {
      const tous = await chargerShorts();
      for (let k = 0; k < 8; k++) {
        const x = shortDuJour(tous, new Date(Date.now() + k * 86400000));
        const u = x && x.img && `assets/images/${x.img}.webp`;
        if (u && !(await caches.match(u))) await fetch(u);
      }
    } catch (e) { photosPrises = ""; }
  }
  setTimeout(prendrePhotosDesJours, 9000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) setTimeout(prendrePhotosDesJours, 4000); });
  // le sabbat, du coucher du soleil du vendredi à celui du samedi (heures du soleil de __nuit, index.html)
  const cestSabbat = (d = new Date()) => {
    const soir = d.getHours() >= 12 && !!(window.__nuit && window.__nuit(d));
    return d.getDay() === 5 ? soir : d.getDay() === 6 && !soir;
  };
  // en tête de l’accueil : l’étude du jour, par sa phrase la plus forte ; toute la photo mène à l’étude
  function carteDuJour(x) {
    const { serie: s, lecon: l } = x;
    const jour = premier(new Date().toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }));
    const taille = x.i.length <= 64 ? " courte" : x.i.length > 118 ? " longue" : "";
    return `${x.img ? photoCouv({ photo: x.img, large: l.image, x: 50, y: 22, gy: 40 }) : ""}
      <div class="couv-dedans"><div class="couv-texte">
        <p class="jour-quand">${cestSabbat() ? "Bon sabbat · " : ""}L’étude du jour, ${esc(jour)}</p>
        <h2 class="jour-idee${taille}">${fr(x.i)}</h2>
        <p class="jour-verset">${x.t.split("\n").map(fr).join("<br>")}<cite>${fr(x.r)}</cite></p>
        <p class="jour-ou"><strong>${fr(l.titre)}</strong><br>${fr(s.titre)}${l.num ? `, étude ${esc(l.num)}` : ""}</p>
        <div class="couv-actions">
          <a class="bt-or jour-lien" href="#/lire/${esc(x.f)}" aria-label="Lire l’étude : ${esc(l.titre)}">Lire l’étude</a>
          ${synthese ? `<button type="button" class="bt-verre rond" data-ecouter-jour aria-pressed="false" aria-label="Écouter la phrase et son verset">${icone.ecouter}</button>` : ""}
          <button type="button" class="bt-verre rond" data-partager-jour aria-label="Partager">${icone.partager}</button>
        </div>
      </div></div>`;
  }

  // sur l’accueil : une étagère des shorts du jour, comme sur les applications de vidéos
  function etagereShorts() {
    return `<section class="dedans etagere" aria-labelledby="etagere-titre">
      <div class="etagere-tete">
        <h2 id="etagere-titre" class="etagere-titre">${icone.shorts}Shorts</h2>
        <p class="etagere-sous">Une idée clé et un verset clé par étude.</p>
        <a class="etagere-tout" href="#/shorts">Tout voir${chevronDroit}</a>
      </div>
      <ol class="etagere-liste" data-etagere aria-label="Shorts du jour">${'<li class="etagere-attente" aria-hidden="true"></li>'.repeat(6)}</ol>
    </section>`;
  }
  function remplirEtagere() {
    const remplir = (tous) => {
      const ol = app.querySelector("[data-etagere]");
      if (!ol) return;
      const x = shortDuJour(tous);
      const zone = app.querySelector("[data-du-jour]");
      if (zone && x) {
        zone.setAttribute("style", styleCouv(teinteDe(x.lecon.image) || couvSerie(x.serie).t));
        zone.innerHTML = carteDuJour(x);
        majCouleurBarre();
        zone.addEventListener("click", (ev) => {
          const ec = ev.target.closest("[data-ecouter-jour]");
          if (ec) {
            if (ec.getAttribute("aria-pressed") === "true") { arreterParole(); return; }
            ec.setAttribute("aria-pressed", "true");
            parler(texteAOreille(x), () => ec.setAttribute("aria-pressed", "false"));
            return;
          }
          const p = ev.target.closest("[data-partager-jour]");
          if (p) feuillePartage(x, p);
        });
      }
      ol.innerHTML = ordreDuJour(tous).filter((y) => !x || y.id !== x.id).slice(0, 12).map((x) => `<li><a class="etagere-short" href="#/shorts/${esc(x.id)}">
          ${x.img ? `<img src="${imgPetit(x.img)}" alt="" ${x.p ? 'width="720" height="1280"' : 'width="800" height="600"'} loading="lazy" decoding="async" onerror="reessayer(this)">`
            : `<span class="sans-photo" data-niveau="${x.niveau}">${picto(x.niveau, "fond-picto")}</span>`}
          <span class="etagere-texte">${fr(x.i)}</span>
          <span class="etagere-ref">${fr(x.r)}</span>
        </a></li>`).join("");
    };
    if (shortsPrets) { remplir(shortsPrets); return; }
    chargerShorts().then(remplir).catch(() => {
      const s = app.querySelector(".etagere");
      if (s) s.hidden = true;
    });
  }

  function carteShort(x, rang, total) {
    const { serie: s, lecon: l } = x;
    const aime = aimes.a(x.id);
    // une idée courte s’affiche en plus grand : c’est une phrase-choc
    return `<article class="short${x.i.length <= 64 ? " court" : ""}" data-id="${esc(x.id)}" aria-posinset="${rang + 1}" aria-setsize="${total}" aria-labelledby="short-${rang}">
      <a class="short-lien" href="#/lire/${esc(x.f)}">
        ${x.img ? `<span class="short-fond" data-img="${esc(x.img)}" aria-hidden="true"></span>`
          : `<span class="short-fond sans-photo" data-niveau="${x.niveau}" aria-hidden="true">${picto(x.niveau, "fond-picto")}</span>`}
        <span class="short-contenu">
          <span class="short-auteur">
            <span class="short-avatar" aria-hidden="true" style="background-image:url('assets/images/livrets/${s.id}.webp')"></span>
            <span class="short-qui"><strong>${fr(s.titre)}</strong><span>${fr(ouShort(l))}</span></span>
          </span>
          <span class="short-idee" id="short-${rang}">${fr(x.i)}</span>
          <span class="short-verset"><span class="short-verset-texte">${x.t.split("\n").map(fr).join("<br>")}</span><span class="short-ref">${fr(x.r)}</span></span>
          <span class="short-ouvrir">Lire l’étude${chevronDroit}</span>
        </span>
      </a>
      <div class="short-actions">
        ${synthese ? `<button type="button" class="short-action" data-ecouter-short aria-pressed="false">${icone.ecouter}<span>Écouter</span></button>` : ""}
        <button type="button" class="short-action" data-aimer aria-pressed="${aime}">${icone.coeur}<span>J’aime</span></button>
        <button type="button" class="short-action" data-partager-short>${icone.partager}<span>Partager</span></button>
        <a class="short-action" href="#/serie/${s.id}" aria-label="La série : ${esc(s.titre)}">${icone.serie}<span>Série</span></a>
      </div>
    </article>`;
  }

  const FILTRES_SHORTS = [["tout", "Pour vous"], ["connaitre", "Rencontrer"], ["grandir", "Grandir"], ["murir", "Mûrir"],
    ["disciple", "Disciple"], ["aimes", "J’aime"]];
  let filtreShorts = "tout";
  try { filtreShorts = sessionStorage.getItem("mission.shorts.filtre") || "tout"; } catch (e) { /* navigation privée */ }
  let shortsFin = null;
  function fermerShorts() {
    if (shortsFin) { shortsFin.abort(); shortsFin = null; }
  }
  // #/shorts, #/shorts/<f> : les shorts en plein écran, un par écran ; on les fait défiler du doigt
  function shortsPage(cible) {
    fermerShorts();
    const fin = (shortsFin = new AbortController());
    const { signal } = fin;
    document.title = "Shorts : une idée clé, un verset clé — Mission";
    app.innerHTML = `
      <div class="shorts-page">
        <div class="shorts-tete">
          <a class="shorts-retour" href="#/" aria-label="Retour à l’accueil">${chevron}</a>
          <h1 class="cache" tabindex="-1">Shorts : une idée clé et un verset clé par étude</h1>
          <div class="shorts-filtres" role="group" aria-label="Quels shorts">${FILTRES_SHORTS.map(([id, nom]) =>
            `<button type="button" data-filtre="${id}" aria-pressed="${id === filtreShorts}">${id === "aimes" ? icone.coeur : ""}${nom}</button>`).join("")}</div>
          <button type="button" class="shorts-auto" data-auto aria-pressed="false"
            aria-label="${synthese ? "Lecture automatique : chaque short est lu à voix haute, puis le suivant arrive" : "Défilement automatique"}">${icone.jouer}<span>Auto</span></button>
        </div>
        <div class="shorts" role="feed" aria-busy="true" aria-label="Shorts des études"></div>
      </div>`;
    const flux = app.querySelector(".shorts");
    const tete = app.querySelector(".shorts-tete");
    let SH = [];
    let liste = [];
    let rendus = 0;
    const PAQUET = 8;
    const voirImage = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      voirImage.unobserve(e.target);
      poserFond(e.target, e.target.dataset.img);
    }), { root: flux, rootMargin: "150% 0px" });
    const voirFin = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) ajouter(); },
      { root: flux, rootMargin: "300% 0px" });
    // le short à l’écran devient l’adresse : un retour depuis l’étude y ramène
    let minuterieVu = 0;
    const voirCourant = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      const id = e.target.dataset.id;
      if (location.hash !== `#/shorts/${id}`) history.replaceState(history.state, "", `#/shorts/${id}`);
      if (e.target !== flux.firstElementChild) cacherAstuce();
      // le short à l’écran : sa photo bouge doucement ; en lecture auto, il est lu
      flux.querySelectorAll(".short.actif").forEach((a) => { if (a !== e.target) a.classList.remove("actif"); });
      e.target.classList.add("actif");
      if (auto) {
        clearTimeout(minuterieAuto);
        minuterieAuto = setTimeout(() => lireAuto(e.target), 500);
      }
      clearTimeout(minuterieVu);
      minuterieVu = setTimeout(() => { if (!signal.aborted && location.hash === `#/shorts/${id}`) vus.noter(id); }, 1500);
    }), { root: flux, threshold: 0.6 });
    signal.addEventListener("abort", () => clearTimeout(minuterieVu));

    // écouter un short ; lecture auto : chaque short est lu, puis le suivant arrive tout seul
    // (sans voix sur l’appareil : le temps de lire, puis le suivant)
    let auto = false;
    let minuterieAuto = 0;
    const boutonAuto = tete.querySelector("[data-auto]");
    const marquerEcoute = (carte, oui) => {
      carte.classList.toggle("en-ecoute", oui);
      const b = carte.querySelector("[data-ecouter-short]");
      if (b) b.setAttribute("aria-pressed", String(oui));
    };
    const avancer = (carte) => {
      const n = carte.nextElementSibling;
      if (!n || !n.classList.contains("short")) { arreterAuto(); bulle("C’était le dernier short"); return; }
      n.scrollIntoView({ behavior: mouvementReduit() ? "auto" : "smooth", block: "start" });
    };
    function lireAuto(carte) {
      if (!auto || signal.aborted || !carte.isConnected) return;
      const x = SH.find((y) => y.id === carte.dataset.id);
      if (!x) return;
      clearTimeout(minuterieAuto);
      marquerEcoute(carte, true);
      const apres = (fini) => {
        marquerEcoute(carte, false);
        if (fini && auto && !signal.aborted) minuterieAuto = setTimeout(() => avancer(carte), 1000);
      };
      if (!parler(texteAOreille(x), apres)) minuterieAuto = setTimeout(() => apres(true), 3500 + 55 * (x.i.length + x.t.length));
    }
    function demarrerAuto() {
      auto = true;
      boutonAuto.setAttribute("aria-pressed", "true");
      garderEcran(true);
      const c = flux.querySelector(".short.actif") || flux.querySelector(".short");
      if (c) lireAuto(c);
    }
    function arreterAuto() {
      if (!auto) return;
      auto = false;
      clearTimeout(minuterieAuto);
      arreterParole();
      boutonAuto.setAttribute("aria-pressed", "false");
      garderEcran(false);
    }
    signal.addEventListener("abort", () => { arreterAuto(); arreterParole(); });
    signal.addEventListener("abort", () => { voirImage.disconnect(); voirFin.disconnect(); voirCourant.disconnect(); });

    // texte trop long pour l’écran : on le resserre d’un cran, puis d’un autre
    const ajuster = (a) => {
      const c = a.querySelector(".short-contenu");
      const libre = tete.offsetHeight + 4;
      a.classList.remove("serre", "tres-serre");
      if (c.offsetTop < libre) a.classList.add("serre");
      if (c.offsetTop < libre) a.classList.add("tres-serre");
    };
    function ajouter() {
      if (rendus >= liste.length) return;
      const morceau = liste.slice(rendus, rendus + PAQUET);
      flux.insertAdjacentHTML("beforeend", morceau.map((x, k) => carteShort(x, rendus + k, liste.length)).join(""));
      rendus += morceau.length;
      flux.querySelectorAll(".short:not([data-suivi])").forEach((a) => {
        a.dataset.suivi = "1";
        ajuster(a);
        const fond = a.querySelector(".short-fond[data-img]");
        if (fond) voirImage.observe(fond);
        voirCourant.observe(a);
      });
      voirFin.disconnect();
      if (rendus < liste.length) voirFin.observe(flux.lastElementChild);
    }
    function remplir(cibleId) {
      liste = filtreShorts === "aimes"
        ? aimes.liste().map((id) => SH.find((x) => x.id === id)).filter(Boolean)
        : ordreDuJour(SH).filter((x) => filtreShorts === "tout" || x.niveau === filtreShorts);
      flux.innerHTML = "";
      rendus = 0;
      flux.setAttribute("aria-busy", "false");
      if (!liste.length) {
        flux.innerHTML = `<div class="shorts-vide">${icone.coeur}<p>Touchez « J’aime » sur un short pour le retrouver ici.</p>
          <button type="button" class="shorts-bouton" data-filtre="tout">Voir tous les shorts</button></div>`;
        return;
      }
      // le short demandé (depuis l’accueil, ou au retour d’une étude) passe en tête ; la suite reste neuve
      const k = cibleId ? liste.findIndex((x) => x.id === cibleId) : -1;
      if (k > 0) liste = [liste[k], ...liste.slice(0, k), ...liste.slice(k + 1)];
      ajouter();
      flux.scrollTop = 0;
    }
    function choisir(id) {
      filtreShorts = id;
      try { sessionStorage.setItem("mission.shorts.filtre", id); } catch (e) { /* navigation privée */ }
      tete.querySelectorAll("[data-filtre]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filtre === id)));
    }
    function montrerAstuce() {
      const a = flux.firstElementChild;
      if (a && a.classList.contains("short") && liste.length > 1)
        a.insertAdjacentHTML("beforeend", `<div class="shorts-astuce" aria-hidden="true">${icone.haut}<span>${
          matchMedia("(pointer: coarse)").matches ? "Glissez vers le haut" : "Faites défiler, ou touche ↓"}</span></div>`);
    }
    function cacherAstuce() {
      const a = flux.querySelector(".shorts-astuce");
      if (a) { a.remove(); memoire.ecrire("mission.shorts.astuce", "1"); }
    }

    chargerShorts().then((tous) => {
      if (signal.aborted) return;
      SH = tous;
      const x = cible && SH.find((y) => y.id === cible);
      // short demandé hors du filtre choisi : on revient à « Pour vous »
      if (x && filtreShorts !== "tout" && !(filtreShorts === "aimes" ? aimes.a(x.id) : x.niveau === filtreShorts)) choisir("tout");
      remplir(x ? x.id : "");
      if (!memoire.lire("mission.shorts.astuce", "")) montrerAstuce();
      if (document.fonts) document.fonts.ready.then(() => { if (!signal.aborted) flux.querySelectorAll(".short").forEach(ajuster); });
    }).catch(() => {
      if (signal.aborted) return;
      flux.setAttribute("aria-busy", "false");
      flux.innerHTML = `<div class="shorts-vide"><p>Les shorts n’ont pas pu être chargés. Vérifiez la connexion, puis réessayez.</p>
        <button type="button" class="shorts-bouton" data-recharger>Réessayer</button></div>`;
    });

    app.addEventListener("click", (ev) => {
      const f = ev.target.closest("[data-filtre]");
      if (f) {
        choisir(f.dataset.filtre);
        remplir("");
        history.replaceState(history.state, "", "#/shorts");
        return;
      }
      if (ev.target.closest("[data-recharger]")) { shortsPage(cible); return; }
      if (ev.target.closest("[data-auto]")) { if (auto) arreterAuto(); else demarrerAuto(); return; }
      const carte = ev.target.closest(".short");
      const x = carte && SH.find((y) => y.id === carte.dataset.id);
      if (!x) return;
      const ec = ev.target.closest("[data-ecouter-short]");
      if (ec) {
        if (ec.getAttribute("aria-pressed") === "true") { arreterAuto(); arreterParole(); return; }
        arreterAuto();
        marquerEcoute(carte, true);
        parler(texteAOreille(x), () => marquerEcoute(carte, false));
        return;
      }
      const aimer = ev.target.closest("[data-aimer]");
      if (aimer) {
        const oui = aimes.basculer(x.id);
        aimer.setAttribute("aria-pressed", String(oui));
        aimer.classList.remove("bat");
        if (oui) { void aimer.offsetWidth; aimer.classList.add("bat"); }
        return;
      }
      const p = ev.target.closest("[data-partager-short]");
      if (p) { arreterAuto(); feuillePartage(x, p); }
    }, { signal });
    // les images à partager se préparent dès que le doigt touche le bouton
    app.addEventListener("pointerdown", (ev) => {
      const p = ev.target.closest("[data-partager-short]");
      const carte = p && p.closest(".short");
      const x = carte && SH.find((y) => y.id === carte.dataset.id);
      if (x) { fichierShort(x, "story").catch(() => {}); fichierShort(x, "carre").catch(() => {}); }
    }, { signal });
    signal.addEventListener("abort", fermerFeuille);
    // au clavier : flèches, Page suivante, j et k
    document.addEventListener("keydown", (ev) => {
      if (ev.altKey || ev.ctrlKey || ev.metaKey || (ev.target.closest && ev.target.closest("input, textarea, select"))) return;
      const sens = { ArrowDown: 1, PageDown: 1, j: 1, ArrowUp: -1, PageUp: -1, k: -1 }[ev.key];
      if (!sens) return;
      ev.preventDefault();
      flux.scrollBy({ top: sens * flux.clientHeight, behavior: mouvementReduit() ? "auto" : "smooth" });
    }, { signal });
    let attente = 0;
    window.addEventListener("resize", () => {
      clearTimeout(attente);
      attente = setTimeout(() => flux.querySelectorAll(".short").forEach(ajuster), 150);
    }, { signal });
    return true;
  }

  // partager un short : une image (comme une carte de verset) avec le lien de l’étude
  const imagesShorts = new Map();
  const chargerImage = (src) => new Promise((ok, ko) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = ko;
    i.src = src;
  });
  const insecables = (t) => t.replace(/ ([:?!;»])/g, " $1").replace(/« /g, "« ")
    .replace(/\bPsaumes (?=\d+:\d)/g, "Psaume ");
  function couper(g, texte, largeur) {
    const lignes = [];
    for (const para of insecables(texte).split("\n")) {
      let ligne = "";
      for (const mot of para.split(" ")) {
        const essai = ligne ? `${ligne} ${mot}` : mot;
        if (ligne && g.measureText(essai).width > largeur) { lignes.push(ligne); ligne = mot; } else ligne = essai;
      }
      lignes.push(ligne);
    }
    return lignes;
  }
  function arrondi(g, x, y, l, h, r) {
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + l, y, x + l, y + h, r);
    g.arcTo(x + l, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + l, y, r);
    g.closePath();
  }
  // l’image d’un short : « carre » (1080 × 1350, pour une publication ou un message)
  // ou « story » (1080 × 1920 ; en haut et en bas, l’application met son nom et le champ de réponse : on y laisse de la place)
  async function imageShort(x, format) {
    const story = format === "story";
    const L = 1080, H = story ? 1920 : 1350, M = 84;
    const HAUT = story ? 200 : M, BAS = story ? 240 : M;
    const c = document.createElement("canvas");
    c.width = L;
    c.height = H;
    const g = c.getContext("2d");
    if (document.fonts) {
      await Promise.all(['600 60px "Alegreya"', '400 36px "Atkinson Hyperlegible"', '700 30px "Atkinson Hyperlegible"']
        .map((f) => document.fonts.load(f))).catch(() => {});
    }
    const [photo, symbole] = await Promise.all([x.img ? chargerImage(imgShort(x.img)).catch(() => chargerImage(imgPetit(x.img))).catch(() => null) : null,
      chargerImage("assets/icones/adventiste-blanc.svg").catch(() => null)]);
    g.fillStyle = "#0f2321";
    g.fillRect(0, 0, L, H);
    if (photo) {
      if (story && photo.height > photo.width) {
        // peinture verticale : elle remplit toute la story
        const k = Math.max(L / photo.width, H / photo.height);
        g.drawImage(photo, (L - photo.width * k) / 2, (H - photo.height * k) * 0.3, photo.width * k, photo.height * k);
      } else g.drawImage(photo, 0, 0, L, (L * photo.height) / photo.width);
    } else {
      // sans photo : le dégradé et le pictogramme de l’étape, comme à l’écran
      const fond = g.createLinearGradient(0, 0, L, H);
      fond.addColorStop(0, "#2f6b5e");
      fond.addColorStop(1, "#0f2321");
      g.fillStyle = fond;
      g.fillRect(0, 0, L, H);
      const motif = document.getElementById(PICTOS[x.niveau]);
      const svg = motif && `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${motif.getAttribute("viewBox")}" color="#8fc9b6">${motif.innerHTML}</svg>`;
      const dessin = svg && await chargerImage(`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`).catch(() => null);
      if (dessin) {
        g.globalAlpha = 0.16;
        g.drawImage(dessin, L - 620, HAUT - 24, 680, 680);
        g.globalAlpha = 1;
      }
    }
    const voile = g.createLinearGradient(0, 0, 0, H);
    voile.addColorStop(0, "rgba(15,35,33,0.5)");
    voile.addColorStop(story ? 0.32 : 0.28, "rgba(15,35,33,0.38)");
    voile.addColorStop(story ? 0.6 : 0.58, "rgba(15,35,33,0.94)");
    voile.addColorStop(1, "#0f2321");
    g.fillStyle = voile;
    g.fillRect(0, 0, L, H);
    g.textBaseline = "alphabetic";
    g.fillStyle = "#fff";
    // en haut : la série et l’étude
    g.font = '700 32px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif';
    g.fillText(couper(g, x.serie.titre, L - 2 * M)[0], M, HAUT + 28);
    g.font = '400 29px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif';
    g.globalAlpha = 0.82;
    g.fillText(couper(g, ouShort(x.lecon), L - 2 * M)[0], M, HAUT + 72);
    g.globalAlpha = 1;
    // en bas : la signature
    const bas = H - BAS;
    if (symbole) g.drawImage(symbole, M, bas - 38, 44, 40);
    g.font = '700 30px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif';
    g.fillText("Mission", M + 60, bas - 8);
    const lm = g.measureText("Mission  ").width;
    g.font = '400 28px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif';
    g.globalAlpha = 0.82;
    g.fillText("mission.ka-ilei.com", M + 60 + lm, bas - 8);
    g.globalAlpha = 1;
    // au milieu, posés sur la signature : l’idée, puis le verset ; plus petits s’ils ne tiennent pas
    const large = L - 2 * M;
    let k = story ? 1.12 : 1, idee, vers, hIdee, hVers, total;
    for (let essai = 0; essai < 9; essai++, k *= 0.93) {
      g.font = `600 ${Math.round(62 * k)}px "Alegreya", serif`;
      idee = couper(g, x.i, large);
      g.font = `400 ${Math.round(36 * k)}px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif`;
      vers = couper(g, x.t, large - 80);
      hIdee = idee.length * 72 * k;
      hVers = vers.length * 51 * k + 30 * k + 22 + 80;
      total = hIdee + 48 + hVers;
      if (bas - 90 - total >= HAUT + 140) break;
    }
    let y = bas - 90 - total;
    g.font = `600 ${Math.round(62 * k)}px "Alegreya", serif`;
    idee.forEach((t, i) => g.fillText(t, M, y + (i + 0.78) * 72 * k));
    y += hIdee + 48;
    g.fillStyle = "rgba(255,255,255,0.11)";
    arrondi(g, M, y, large, hVers, 28);
    g.fill();
    g.strokeStyle = "rgba(255,255,255,0.16)";
    g.lineWidth = 2;
    g.stroke();
    g.fillStyle = "rgba(255,255,255,0.94)";
    g.font = `400 ${Math.round(36 * k)}px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif`;
    vers.forEach((t, i) => g.fillText(t, M + 40, y + 40 + (i + 0.78) * 51 * k));
    g.fillStyle = "#f0c24b";
    g.font = `700 ${Math.round(31 * k)}px "Mission Chiffres", "Atkinson Hyperlegible", sans-serif`;
    g.fillText(insecables(x.r), M + 40, y + 40 + vers.length * 51 * k + 22 + 26 * k);
    return new Promise((ok, ko) => c.toBlob((b) => (b ? ok(b) : ko(new Error("image"))), "image/jpeg", 0.9));
  }
  function fichierShort(x, format) {
    const cle = `${x.id}|${format}`;
    if (!imagesShorts.has(cle)) {
      const nom = `mission-${x.s}-${x.n + 1}${format === "story" ? "-story" : ""}.jpg`;
      const p = imageShort(x, format).then((b) => new File([b], nom, { type: "image/jpeg" }));
      p.catch(() => imagesShorts.delete(cle));
      imagesShorts.set(cle, p);
    }
    return imagesShorts.get(cle);
  }
  // lien à partager : une petite page avec son aperçu (titre, phrase, image), qui ouvre le site (p/, outils/partage/)
  const lienPartage = (chemin) => new URL(`p/${chemin.split("/").map(encodeURIComponent).join("/")}.html`, document.baseURI).href;
  const peutPartagerFichier = () => {
    if (!navigator.canShare) return false;
    try { return navigator.canShare({ files: [new File(["x"], "x.jpg", { type: "image/jpeg" })] }); } catch (e) { return false; }
  };
  async function partagerShort(x, format, bouton) {
    const lien = lienPartage(x.f);
    const texte = `${x.i}\n${insecables(x.r)}`;
    bouton.setAttribute("aria-busy", "true");
    try {
      if (format === "lien") {
        if (navigator.share) await navigator.share({ title: x.lecon.titre, text: texte, url: lien });
        else await copierTexte(`${texte}\n${lien}`);
        return true;
      }
      const fichier = await fichierShort(x, format);
      if (peutPartagerFichier() && navigator.canShare({ files: [fichier] })) {
        await navigator.share({ files: [fichier], title: x.lecon.titre, text: `${texte}\n${lien}` });
      } else {
        // pas de partage de fichiers (ordinateur) : l’image est enregistrée
        const a = document.createElement("a");
        a.href = URL.createObjectURL(fichier);
        a.download = fichier.name;
        document.body.append(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        bulle("Image enregistrée dans vos téléchargements");
      }
      return true;
    } catch (e) {
      if (e && e.name === "AbortError") return true;
      // le partage demande un toucher tout frais : l’image est prête, un second toucher suffit
      if (e && e.name === "NotAllowedError") { bulle("L’image est prête : touchez encore."); return false; }
      bulle("Le partage n’a pas abouti.");
      return false;
    } finally {
      bouton.removeAttribute("aria-busy");
    }
  }
  // le choix du partage, en bas de l’écran : story, image ou lien
  let feuille = null;
  function fermerFeuille() {
    if (!feuille) return;
    const { voile, boite, retour } = feuille;
    feuille = null;
    voile.remove();
    boite.remove();
    if (retour && retour.isConnected) retour.focus({ preventScroll: true });
  }
  function feuillePartage(x, retour) {
    fermerFeuille();
    fichierShort(x, "story").catch(() => {});
    fichierShort(x, "carre").catch(() => {});
    const fichiers = peutPartagerFichier();
    const voile = document.createElement("div");
    voile.className = "feuille-voile";
    const boite = document.createElement("div");
    boite.className = "feuille";
    boite.setAttribute("role", "dialog");
    boite.setAttribute("aria-modal", "true");
    boite.setAttribute("aria-labelledby", "feuille-titre");
    boite.innerHTML = `<p class="feuille-titre" id="feuille-titre">Partager ce short</p>
      <button type="button" class="feuille-choix" data-format="story">${icone.story}<span>${fichiers ? "En story" : "Enregistrer la story"}<small>Image verticale : statut WhatsApp, story Facebook ou Instagram</small></span></button>
      <button type="button" class="feuille-choix" data-format="carre">${icone.image}<span>${fichiers ? "En image" : "Enregistrer l’image"}<small>Pour un message ou une publication</small></span></button>
      <button type="button" class="feuille-choix" data-format="lien">${icone.lien}<span>${navigator.share ? "Le lien seulement" : "Copier le lien"}<small>Il ouvre l’étude, avec un aperçu</small></span></button>
      <button type="button" class="feuille-annuler" data-fermer-feuille>Annuler</button>`;
    document.body.append(voile, boite);
    feuille = { voile, boite, retour };
    voile.addEventListener("click", fermerFeuille);
    boite.addEventListener("keydown", (ev) => { if (ev.key === "Escape") fermerFeuille(); });
    boite.addEventListener("click", async (ev) => {
      if (ev.target.closest("[data-fermer-feuille]")) { fermerFeuille(); return; }
      const b = ev.target.closest("[data-format]");
      if (!b || b.getAttribute("aria-busy")) return;
      if (await partagerShort(x, b.dataset.format, b)) fermerFeuille();
    });
    boite.querySelector("[data-format]").focus();
  }
  function bulle(texte) {
    let b = document.querySelector(".bulle");
    if (!b) {
      b = document.createElement("div");
      b.className = "bulle";
      b.setAttribute("role", "status");
      document.body.append(b);
    }
    b.textContent = texte;
    b.classList.add("visible");
    clearTimeout(bulle.minuterie);
    bulle.minuterie = setTimeout(() => b.classList.remove("visible"), Math.max(3500, texte.length * 60));   // un message long reste le temps d’être lu
  }

  // barre d’onglets, en bas sur téléphone
  // Pendant qu’on écrit sur un téléphone, la barre d’onglets se range : sur iPhone elle venait se poser juste au-dessus
  // du clavier, par-dessus le formulaire (capture du 21 déc. 2026). Le clavier est « ouvert » quand la partie visible de
  // l’écran a perdu plus de 150 px alors qu’un champ de texte a la main ; un champ qui a la main sans clavier ne cache rien.
  if (window.visualViewport) {
    const champTexte = (el) => !!el && (el.tagName === "TEXTAREA" || el.isContentEditable
      || (el.tagName === "INPUT" && !/^(checkbox|radio|button|submit|reset|range|file|color|image)$/.test(el.type)));
    const vue = window.visualViewport;
    let pleine = vue.height * vue.scale;
    let largeurVue = vue.width * vue.scale;
    const voirClavier = () => {
      const h = vue.height * vue.scale, l = vue.width * vue.scale;
      if (Math.abs(l - largeurVue) > 40) { largeurVue = l; pleine = h; }      // l’écran a tourné
      if (h > pleine) pleine = h;
      document.body.classList.toggle("clavier-ouvert", pleine - h > 150 && champTexte(document.activeElement));
    };
    vue.addEventListener("resize", voirClavier);
    document.addEventListener("focusin", voirClavier);
    document.addEventListener("focusout", () => setTimeout(voirClavier, 250));
  }
  function majOnglets(page) {
    const actif = !page ? (MODE_TODO ? "journee" : "accueil") : ["shorts", "chercher", "priere", "versets", "etudes", "journee", "bible"].includes(page) ? page : "";
    document.querySelectorAll(".onglets a").forEach((a) => {
      if (a.dataset.onglet === actif) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    const lecture = document.querySelector('.onglets [data-onglet="lecture"]');
    const c = lecture && cibleReprise();
    if (lecture) {
      lecture.hidden = !c;
      if (c) lecture.setAttribute("href", `#/lire/${c.f}`);
    }
  }
  // document ouvert depuis les shorts : son bouton retour y ramène
  let retourShorts = null;
  const lienRetour = (s, f) => (retourShorts === f
    ? `<a class="lecteur-retour" href="#/shorts/${esc(f)}" aria-label="Retour aux shorts">${chevron}<span>Shorts</span></a>`
    : `<a class="lecteur-retour" href="#/serie/${s.id}" aria-label="Retour à la série ${esc(s.titre)}">${chevron}<span>${fr(s.titre)}</span></a>`);

  // ---------- petits groupes : le Care group et le groupe FAST (#/groupe/care, #/groupe/fast) ----------
  // deux sortes de groupes à ne pas confondre : chacune a son déroulé, ses membres et ses bilans, gardés à part
  // sur l’appareil du leader (mission.care…, et mission.groupe… pour FAST) : rien ne part tant qu’il ne partage pas
  const ETAPES_FAST = [
    { id: "accueil", nom: "Accueil", min: 5, aide: "On s’installe et on prend des nouvelles les uns des autres." },
    { id: "priere", nom: "Prière", min: 3, aide: "Une prière pour ouvrir la rencontre." },
    { id: "versets", nom: "Vérification des versets par binômes", min: 7,
      aide: "Chaque binôme vérifie le verset de la semaine : l’un le récite, l’autre suit sur la carte." },
    { id: "partage", nom: "Retour en groupe pour le partage", min: 20,
      aide: "Un simple retour sur la semaine avec le fascicule. Pas d’étude biblique : la lecture et les questions se font à la maison." },
    { id: "priere-partage", nom: "Prière pour clore le partage", min: 5, aide: "On prie pour ce qui a été partagé." },
    { id: "carte", nom: "Le nouveau verset sur les cartes", min: 5,
      aide: "Chacun écrit sur sa carte le verset de l’étude suivante, pris dans son fascicule, puis la plastifie et la met sur l’anneau." },
    { id: "binomes", nom: "Les nouveaux binômes", min: 2,
      aide: "Toujours un frère avec un frère, une sœur avec une sœur. Ils s’appellent dans la semaine pour prendre des nouvelles et prier ; le leader appelle aussi chacun." },
    { id: "separation", nom: "Prière de séparation", min: 3, aide: "On se quitte dans la prière." },
  ];
  const ETAPES_CARE = [
    { id: "accueil", nom: "Accueil et collation", min: 10,
      aide: "On accueille chacun, surtout les invités, autour d’une collation. On prend le temps de faire connaissance." },
    { id: "chants", nom: "Chants", min: 10, aide: "Quelques chants simples, que les invités peuvent suivre." },
    { id: "priere", nom: "Prière", min: 5, aide: "Une courte prière pour ouvrir la rencontre." },
    { id: "etude", nom: "L’étude biblique ensemble", min: 30,
      aide: "On lit l’étude ensemble et on cherche les versets. Chacun peut lire et répondre, sans jamais être mis en difficulté." },
    { id: "partage", nom: "Questions et partage", min: 10, aide: "Chacun pose ses questions et dit ce qu’il retient. On écoute, sans débat." },
    { id: "priere-besoins", nom: "Prière pour les besoins", min: 5, aide: "On prie pour les besoins confiés par chacun, avec discrétion." },
    { id: "invitation", nom: "L’invitation", min: 5,
      aide: "On donne rendez-vous pour la prochaine rencontre et l’étude suivante ; chacun peut venir avec un ami." },
  ];
  const PROFILS = {
    care: {
      id: "care", nom: "Care group", du: "du Care group", cle: "mission.care", icone: icone.coeur,
      question: "Vous animez un Care group ?",
      carte: "Le groupe d’évangélisation, avec des invités : le déroulé avec un minuteur, les invités présents et le bilan en une minute.",
      court: "Le groupe d’évangélisation, avec des invités.", photo: "niveau-grandir",
      chapeau: "Le groupe d’évangélisation, avec des invités : le déroulé de la rencontre avec un minuteur, les présents et les invités, le bilan à envoyer en une minute.",
      intro: "Une rencontre ouverte aux invités : on chante, on prie et on étudie la Bible ensemble. Réglez les durées si besoin, puis lancez le minuteur au début de la rencontre : l’écran reste allumé.",
      etapes: ETAPES_CARE,
      onglets: [["rencontre", "Rencontre"], ["bilan", "Bilan"], ["membres", "Le groupe"]],
      statuts: [["m", "Membre"], ["i", "Invité"]],
      niveaux: ["connaitre", "grandir", "murir"], // les séries proposées au bilan
    },
    fast: {
      id: "fast", nom: "Groupe FAST", du: "du groupe FAST", cle: "mission.groupe", icone: icone.groupe,
      question: "Vous animez un groupe FAST ?",
      carte: "Pour se former et s’encourager à devenir disciples : le déroulé avec un minuteur, les binômes de la semaine et le bilan en une minute.",
      court: "Pour se former et s’encourager à devenir disciples.", photo: "fast-kit-de-survie-5",
      chapeau: "Pour se former et s’encourager à devenir disciples : le déroulé de la rencontre avec un minuteur, les binômes de la semaine et le bilan à envoyer en une minute.",
      intro: "Le cadre : **45 min à 1 h**, un simple retour sur la semaine avec le fascicule. Réglez les durées si besoin, puis lancez le minuteur au début de la rencontre : l’écran reste allumé.",
      cadre: [45, 60],
      etapes: ETAPES_FAST,
      onglets: [["rencontre", "Rencontre"], ["binomes", "Binômes"], ["bilan", "Bilan"], ["membres", "Le groupe"]],
      statuts: [["f", "Frère"], ["s", "Sœur"]],
      niveaux: ["disciple", "connaitre", "grandir", "murir"],
    },
  };
  let P = PROFILS.fast; // le groupe affiché
  const lienGroupe = (onglet) => `#/groupe/${P.id}${onglet ? `/${onglet}` : ""}`;
  const CLASSE_STATUT = { f: "frere", s: "soeur", m: "eglise", i: "invite" }; // pas « membre » : c’est déjà la classe de la ligne
  const nomStatut = (s) => (P.statuts.find(([k]) => k === s) || [s, ""])[1];
  const lireJson = (cle, defaut, ok) => {
    try { const v = JSON.parse(memoire.lire(cle, "null")); return v !== null && ok(v) ? v : defaut; } catch (e) { return defaut; }
  };
  const groupe = {
    lire: () => lireJson(P.cle, {}, (g) => typeof g === "object" && !Array.isArray(g)),
    maj(f) { const g = this.lire(); f(g); memoire.ecrire(P.cle, JSON.stringify(g)); return g; },
  };
  const membresDe = (g) => (Array.isArray(g.membres) ? g.membres.filter((m) => m && m.nom && P.statuts.some(([k]) => k === m.s)) : []);
  const dureesDe = (g) => P.etapes.map((e) => {
    const v = g.durees && Number(g.durees[e.id]);
    return v >= 1 && v <= 90 ? Math.round(v) : e.min;
  });
  // la rencontre en cours : { debut, etape, ecoule: [ms par étape], depuis: ms|null (null = en pause), fin }
  const rencontre = {
    // une rencontre restée ouverte plus de 12 h (minuteur oublié) est laissée de côté
    lire: (p = P) => lireJson(`${p.cle}.rencontre`, null, (r) => Array.isArray(r.ecoule) && r.ecoule.length === p.etapes.length
      && (r.fin || Date.now() - r.debut < 12 * 3600000)),
    ecrire: (r) => memoire.ecrire(`${P.cle}.rencontre`, JSON.stringify(r)),
  };
  const ecouleEtape = (r, i, t) => r.ecoule[i] + (r.depuis && r.etape === i ? t - r.depuis : 0);
  const ecouleTotal = (r, t) => r.ecoule.reduce((a, b) => a + b, 0) + (r.depuis ? t - r.depuis : 0);
  const bilans = {
    lire: () => lireJson(`${P.cle}.bilans`, [], (b) => Array.isArray(b)),
    ajouter(b) {
      const liste = this.lire().filter((x) => x.date !== b.date);
      memoire.ecrire(`${P.cle}.bilans`, JSON.stringify([b, ...liste].slice(0, 40)));
    },
  };
  const dateIso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const dateLongue = (iso) => {
    const [a, m, j] = String(iso).split("-").map(Number);
    if (!a || !m || !j) return "";
    const t = premier(new Date(a, m - 1, j).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }));
    return t.charAt(0).toUpperCase() + t.slice(1);
  };
  const heureFr = (t) => { const d = new Date(t); return `${d.getHours()} h ${String(d.getMinutes()).padStart(2, "0")}`; };
  const minSec = (ms, versLeHaut) => {
    const s = Math.max(0, versLeHaut ? Math.ceil(ms / 1000) : Math.floor(ms / 1000));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  const listeNoms = (noms) => (noms.length < 2 ? noms.join("") : `${noms.slice(0, -1).join(", ")} et ${noms[noms.length - 1]}`);
  const numeroWhatsApp = (tel) => {
    let n = String(tel || "").replace(/\D/g, "");
    if (/^[48]\d{7}$/.test(n)) n = "689" + n; // numéro de Polynésie écrit sans l’indicatif
    return n.length >= 8 ? n : "";
  };
  const lienWhatsApp = (texte, tel) => `https://wa.me/${numeroWhatsApp(tel)}?text=${encodeURIComponent(texte)}`;
  async function copierTexte(texte) {
    try {
      await navigator.clipboard.writeText(texte);
    } catch (e) {
      const t = document.createElement("textarea");
      t.value = texte;
      t.setAttribute("readonly", "");
      t.style.cssText = "position:fixed;top:0;opacity:0";
      document.body.append(t);
      t.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (e2) { /* rien */ }
      t.remove();
      if (!ok) { bulle("Copie impossible sur ce navigateur"); return false; }
    }
    bulle("Texte copié : collez-le dans WhatsApp ou Messenger");
    return true;
  }
  async function partagerTexte(texte) {
    if (navigator.share) {
      try { await navigator.share({ text: texte }); return true; } catch (e) { if (e && e.name === "AbortError") return false; }
    }
    return copierTexte(texte);
  }

  // binômes : à tour de rôle (méthode du cercle), séparément entre frères et entre sœurs ;
  // nombre impair : le dernier rejoint un binôme (trio), un autre chaque semaine
  function tournoi(n) {
    const ids = [...Array(n).keys()];
    if (n % 2) ids.push(-1);
    const m = ids.length;
    const tours = [];
    for (let t = 0; t < m - 1; t++) {
      const paires = [];
      for (let i = 0; i < m / 2; i++) paires.push([ids[i], ids[m - 1 - i]]);
      tours.push(paires);
      ids.splice(1, 0, ids.pop());
    }
    return tours;
  }
  function binomesDe(membres, tour) {
    const sortie = [];
    ["f", "s"].forEach((genre) => {
      const liste = membres.filter((m) => m.s === genre);
      if (!liste.length) return;
      if (liste.length === 1) { sortie.push({ genre, noms: [liste[0].nom], seul: true }); return; }
      const tours = tournoi(liste.length);
      const groupes = [];
      let reste = null;
      tours[tour % tours.length].forEach(([a, b]) => {
        if (a < 0 || b < 0) reste = liste[a < 0 ? b : a];
        else groupes.push([liste[a], liste[b]]);
      });
      if (reste) groupes[tour % groupes.length].push(reste);
      groupes.forEach((g) => sortie.push({ genre, noms: g.sort((x, y) => liste.indexOf(x) - liste.indexOf(y)).map((m) => m.nom) }));
    });
    return sortie;
  }
  const tourDe = (g) => Math.max(0, Math.floor(Number(g.tour) || 0));
  function texteBinomes(g) {
    const liste = binomesDe(membresDe(g), tourDe(g));
    return [`*Binômes de la semaine${g.nom ? ` — ${g.nom}` : ""}*`,
      ...liste.map((b) => `• ${listeNoms(b.noms)}${b.seul ? " (le leader l’appelle)" : ""}`),
      "", "Appelez-vous dans la semaine pour prendre des nouvelles et prier ensemble."].join("\n");
  }
  function blocBinomes(g, dansRencontre) {
    const membres = membresDe(g);
    if (membres.length < 2) {
      return `<p class="grp-vide">Ajoutez d’abord les membres du groupe, frère ou sœur : les binômes se font tout seuls.
        <a href="${lienGroupe("membres")}">Ajouter les membres ›</a></p>`;
    }
    const tour = tourDe(g);
    const liste = binomesDe(membres, tour);
    return `<div class="binomes-bloc">
      <p class="binomes-semaine">Semaine ${tour + 1}</p>
      <ul class="binomes">${liste.map((b) => `<li class="binome ${b.genre === "f" ? "freres" : "soeurs"}${b.seul ? " seul" : ""}">
          <span class="binome-genre">${b.genre === "f" ? "Frères" : "Sœurs"}</span>
          <span class="binome-noms">${esc(listeNoms(b.noms))}</span>
          ${b.seul ? `<span class="binome-note">${b.genre === "f" ? "Seul frère" : "Seule sœur"} du groupe : le leader l’appelle dans la semaine.</span>` : ""}
        </li>`).join("")}</ul>
      <div class="grp-boutons">
        <button type="button" class="doc principal" data-binomes="+1">${icone.groupe}Faire les nouveaux binômes</button>
        ${dansRencontre ? "" : `<button type="button" class="doc" data-binomes="partager">${icone.partager}Envoyer au groupe</button>`}
        ${tour > 0 ? '<button type="button" class="grp-lien" data-binomes="-1">Revenir aux précédents</button>' : ""}
      </div>
    </div>`;
  }
  function actionBinomes(quoi) {
    if (quoi === "partager") { partagerTexte(texteBinomes(groupe.lire())); return false; }
    groupe.maj((g) => { g.tour = Math.max(0, tourDe(g) + (quoi === "+1" ? 1 : -1)); });
    bulle(quoi === "+1" ? "Voici les binômes de la semaine" : "Binômes précédents");
    return true;
  }

  // Care group : l’étude se fait ensemble pendant la rencontre ; on l’ouvre d’ici (celle qui suit le dernier bilan)
  function blocEtude() {
    const c = etudeProposee();
    const s = series[c.s];
    const l = s && s.lecons[c.i];
    const d = l && (l.docs.find((x) => x.role !== "animateur") || l.docs[0]);
    if (!d) {
      return `<p class="rv-etude"><a class="doc" href="#/niveau/connaitre">${icone.lecture}Choisir l’étude</a>
        <span class="grp-note">Après le premier bilan, l’étude suivante s’ouvre d’ici.</span></p>`;
    }
    const guide = l.docs.find((x) => x.role === "animateur");
    return `<div class="rv-etude">
      <p class="grp-note">${fr(serieEtEtude(s, l, c.i))}</p>
      <div class="grp-boutons">
        <a class="doc principal" ${cible(d)}>${icone.lecture}Ouvrir l’étude</a>
        ${guide ? `<a class="doc" ${cible(guide)}>Le guide de l’animateur</a>` : ""}
      </div>
    </div>`;
  }

  // garder l’écran allumé pendant la rencontre
  let verrouEcran = null;
  async function garderEcran(oui) {
    try {
      if (oui && !verrouEcran && "wakeLock" in navigator && document.visibilityState === "visible") {
        verrouEcran = await navigator.wakeLock.request("screen");
        verrouEcran.addEventListener("release", () => { verrouEcran = null; });
      } else if (!oui && verrouEcran) {
        const v = verrouEcran;
        verrouEcran = null;
        await v.release();
      }
    } catch (e) { verrouEcran = null; }
  }

  function actionRencontre(quoi) {
    const t = Date.now();
    let r = rencontre.lire();
    const arreter = () => { if (r.depuis) { r.ecoule[r.etape] += t - r.depuis; r.depuis = null; } };
    if (quoi === "commencer") r = { debut: t, etape: 0, ecoule: P.etapes.map(() => 0), depuis: t, fin: null };
    else if (!r) return;
    else if (quoi === "pause") arreter();
    else if (quoi === "reprendre") { if (!r.fin && !r.depuis) r.depuis = t; }
    else if (quoi === "suivante" || quoi === "precedente") {
      const enMarche = !!r.depuis;
      arreter();
      r.etape = Math.max(0, Math.min(P.etapes.length - 1, r.etape + (quoi === "suivante" ? 1 : -1)));
      if (enMarche) r.depuis = t;
    } else if (quoi === "terminer") { arreter(); r.fin = t; }
    else if (quoi === "effacer") r = null;
    rencontre.ecrire(r);
  }

  const CIRCONFERENCE = 2 * Math.PI * 52;
  const signales = new Set(); // étapes déjà signalées (vibration) quand leur temps est écoulé
  function ongletRencontre(zone, signal) {
    const dessiner = () => {
      const g = groupe.lire();
      const r = rencontre.lire();
      const durees = dureesDe(g);
      const prevu = durees.reduce((a, b) => a + b, 0);
      if (!r) {
        zone.innerHTML = `
          <p class="grp-intro">${fr(P.intro).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")}</p>
          <ol class="rv-etapes">${P.etapes.map((e, i) => `
            <li class="rv-etape">
              <span class="rv-num" aria-hidden="true">${i + 1}</span>
              <span class="rv-nom">${fr(e.nom)}</span>
              <span class="rv-duree" role="group" aria-label="Durée de l’étape ${i + 1}">
                <button type="button" data-duree="${i}" data-pas="-1" aria-label="Une minute de moins"${durees[i] <= 1 ? " disabled" : ""}>${icone.moins}</button>
                <span class="rv-min"><strong>${durees[i]}</strong> min</span>
                <button type="button" data-duree="${i}" data-pas="1" aria-label="Une minute de plus"${durees[i] >= 90 ? " disabled" : ""}>${icone.plus}</button>
              </span>
            </li>`).join("")}</ol>
          <p class="rv-prevu${P.cadre && (prevu > P.cadre[1] || prevu < P.cadre[0]) ? " hors-cadre" : ""}">Durée prévue : <strong>${prevu} min</strong>${
            !P.cadre ? "" : prevu > P.cadre[1] ? " : plus d’une heure" : prevu < P.cadre[0] ? ` : moins de ${P.cadre[0]} min` : ""}</p>
          <div class="grp-boutons">
            <button type="button" class="doc principal grp-grand" data-rv="commencer">${icone.jouer}Commencer la rencontre</button>
            ${g.durees ? '<button type="button" class="grp-lien" data-rv="defaut">Remettre les durées de départ</button>' : ""}
          </div>`;
        return;
      }
      if (r.fin) {
        const total = Math.round(ecouleTotal(r, r.fin) / 60000);
        zone.innerHTML = `
          <div class="rv-finie">
            <p class="rv-finie-titre">${icone.coche}Rencontre terminée</p>
            <p class="rv-finie-texte"><strong>${total} min</strong> pour ${prevu} min prévues${r.debut ? `, de ${heureFr(r.debut)} à ${heureFr(r.fin)}` : ""}.</p>
            <ol class="rv-bilan-etapes">${P.etapes.map((e, i) => {
              const m = Math.round(r.ecoule[i] / 60000);
              return `<li><span>${fr(e.nom)}</span><span class="${m > durees[i] ? "en-plus" : ""}">${m} min</span></li>`;
            }).join("")}</ol>
            <div class="grp-boutons">
              <a class="doc principal grp-grand" href="${lienGroupe("bilan")}">${icone.envoyer}Faire le bilan</a>
              <button type="button" class="doc" data-rv="effacer">Nouvelle rencontre</button>
            </div>
          </div>`;
        return;
      }
      const i = r.etape;
      const e = P.etapes[i];
      const dernier = i === P.etapes.length - 1;
      const pause = !r.depuis;
      zone.innerHTML = `
        <div class="rv-encours${pause ? " en-pause" : ""}">
          <p class="rv-haut"><span>Étape ${i + 1} sur ${P.etapes.length}</span><span class="rv-fin-prevue"></span></p>
          <div class="rv-cadran">
            <svg class="rv-anneau" viewBox="0 0 120 120" aria-hidden="true">
              <circle class="rv-anneau-fond" cx="60" cy="60" r="52"/>
              <circle class="rv-anneau-avance" cx="60" cy="60" r="52" stroke-dasharray="${CIRCONFERENCE.toFixed(1)}"/>
            </svg>
            <p class="rv-temps"><span class="rv-reste" role="timer" aria-live="off"></span><span class="rv-sur">${pause ? "En pause" : `sur ${durees[i]} min`}</span></p>
          </div>
          <h2 class="rv-titre">${fr(e.nom)}</h2>
          <p class="rv-aide">${fr(e.aide)}</p>
          ${e.id === "binomes" ? blocBinomes(g, true) : ""}
          ${e.id === "etude" ? blocEtude() : ""}
          <div class="rv-commandes">
            <button type="button" class="rv-rond" data-rv="precedente" aria-label="Étape précédente"${i === 0 ? " disabled" : ""}>${chevron}</button>
            <button type="button" class="rv-rond" data-rv="${pause ? "reprendre" : "pause"}" aria-label="${pause ? "Reprendre" : "Pause"}">${pause ? icone.jouer : icone.pause}</button>
            <button type="button" class="doc principal rv-suivante" data-rv="${dernier ? "terminer" : "suivante"}">${dernier ? "Terminer la rencontre" : "Étape suivante"}${chevronDroit}</button>
          </div>
          <ol class="rv-fil" aria-label="Les étapes">${P.etapes.map((x, k) => `<li class="${k < i ? "passee" : k === i ? "courante" : ""}"${k === i ? ' aria-current="step"' : ""}>
              <span class="rv-fil-nom">${fr(x.nom)}</span><span class="rv-fil-min">${k < i ? `${Math.round(r.ecoule[k] / 60000)} min` : `${durees[k]} min`}</span></li>`).join("")}</ol>
          <p class="rv-total"></p>
          ${dernier ? "" : '<button type="button" class="grp-lien rv-arreter" data-rv="arreter">Terminer la rencontre maintenant</button>'}
        </div>`;
      majRencontre(zone);
    };
    dessiner();
    zone.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-rv], [data-duree], [data-binomes]");
      if (!b || b.disabled) return;
      if (b.dataset.binomes) { if (actionBinomes(b.dataset.binomes)) dessiner(); return; }
      if (b.dataset.duree) {
        const i = Number(b.dataset.duree);
        groupe.maj((g) => {
          const d = dureesDe(g);
          g.durees = Object.fromEntries(P.etapes.map((x, k) => [x.id, k === i ? Math.max(1, Math.min(90, d[k] + Number(b.dataset.pas))) : d[k]]));
        });
        dessiner();
        return;
      }
      let quoi = b.dataset.rv;
      if (quoi === "defaut") { groupe.maj((g) => { delete g.durees; }); dessiner(); return; }
      if (quoi === "arreter") {
        // terminer avant la dernière étape : on demande de toucher une seconde fois
        if (!b.dataset.confirme) {
          b.dataset.confirme = "1";
          b.textContent = "Toucher encore pour terminer la rencontre";
          setTimeout(() => { if (b.isConnected) { delete b.dataset.confirme; b.textContent = "Terminer la rencontre maintenant"; } }, 4000);
          return;
        }
        quoi = "terminer";
      }
      actionRencontre(quoi);
      const r = rencontre.lire();
      garderEcran(!!(r && !r.fin));
      dessiner();
      if (quoi !== "pause" && quoi !== "reprendre") zone.scrollIntoView({ block: "start", behavior: mouvementReduit() ? "auto" : "smooth" });
    }, { signal });
    const minuterie = setInterval(() => majRencontre(zone), 500);
    signal.addEventListener("abort", () => clearInterval(minuterie));
  }
  function majRencontre(zone) {
    const r = rencontre.lire();
    const reste = zone.querySelector(".rv-reste");
    if (!r || r.fin || !reste) return;
    const t = Date.now();
    const durees = dureesDe(groupe.lire());
    const i = r.etape;
    const prevu = durees[i] * 60000;
    const passe = ecouleEtape(r, i, t);
    const restant = prevu - passe;
    reste.textContent = restant >= 0 ? minSec(restant, true) : `+${minSec(-restant)}`;
    zone.querySelector(".rv-encours").classList.toggle("depasse", restant < 0);
    const anneau = zone.querySelector(".rv-anneau-avance");
    anneau.style.strokeDashoffset = String(CIRCONFERENCE * (1 - Math.min(1, passe / prevu)));
    anneau.style.opacity = passe > 1000 ? "1" : "0"; // pas de point rond au départ
    const total = ecouleTotal(r, t);
    const prevuTotal = durees.reduce((a, b) => a + b, 0);
    zone.querySelector(".rv-total").textContent = `Rencontre : ${Math.floor(total / 60000)} min sur ${prevuTotal} prévues`;
    const fin = t + Math.max(0, restant) + durees.slice(i + 1).reduce((a, b) => a + b, 0) * 60000;
    zone.querySelector(".rv-fin-prevue").textContent = r.depuis ? `Fin vers ${heureFr(fin)}` : "";
    const cle = `${r.debut}-${i}`;
    if (restant < 0 && r.depuis && !signales.has(cle)) {
      signales.add(cle);
      if (navigator.vibrate) navigator.vibrate([180, 120, 180]);
    }
  }

  function ongletBinomes(zone, signal) {
    const dessiner = () => {
      zone.innerHTML = `
        <p class="grp-intro">Toujours un frère avec un frère, une sœur avec une sœur. Les binômes changent chaque semaine et s’appellent pour prendre des nouvelles et prier ; le leader appelle aussi chacun.</p>
        ${blocBinomes(groupe.lire(), false)}`;
    };
    dessiner();
    zone.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-binomes]");
      if (b && actionBinomes(b.dataset.binomes)) dessiner();
    }, { signal });
  }

  function ongletMembres(zone, signal) {
    const care = P.id === "care";
    const dessiner = () => {
      const g = groupe.lire();
      const membres = membresDe(g);
      zone.innerHTML = `
        <form class="grp-form" data-reglages autocomplete="off">
          <label class="grp-champ"><span>Nom du groupe</span><input name="nom" value="${esc(g.nom || "")}" maxlength="60" placeholder="Par exemple : groupe de Mataiea"></label>
          <label class="grp-champ"><span>Leader</span><input name="leader" value="${esc(g.leader || "")}" maxlength="40" placeholder="Votre prénom" autocomplete="given-name"></label>
          <label class="grp-champ"><span>WhatsApp du responsable <small>pour envoyer le bilan, facultatif</small></span>
            <input name="tel" type="tel" inputmode="tel" value="${esc(g.tel || "")}" maxlength="22" placeholder="+689 87 12 34 56"></label>
        </form>
        <h2 class="grp-titre">${care ? "Les participants" : "Les membres"} <span class="grp-compte">${membres.length}</span></h2>
        <p class="grp-note">${care ? "Notez les membres de l’église et les invités : le bilan compte les invités présents."
          : "Ajoutez-vous aussi si vous faites partie des binômes."} Les noms restent sur cet appareil.</p>
        ${membres.length ? `<ul class="membres">${membres.map((m, k) => `<li class="membre">
            <span class="membre-nom">${esc(m.nom)}</span><span class="membre-genre ${CLASSE_STATUT[m.s]}">${nomStatut(m.s)}</span>
            <button type="button" class="membre-retirer" data-retirer="${k}" aria-label="Retirer ${esc(m.nom)} du groupe">${icone.moins}</button>
          </li>`).join("")}</ul>` : ""}
        <form class="membre-ajout" data-ajout autocomplete="off">
          <label class="cache" for="membre-nom">${care ? "Prénom du participant" : "Prénom du nouveau membre"}</label>
          <input id="membre-nom" name="nom" maxlength="40" placeholder="Prénom" required autocomplete="off">
          <fieldset class="membre-choix"><legend class="cache">${care ? "Membre ou invité" : "Frère ou sœur"}</legend>
            ${P.statuts.map(([k, nom], n) => `<label><input type="radio" name="s" value="${k}"${n ? "" : " required"}><span>${nom}</span></label>`).join("")}
          </fieldset>
          <button type="submit" class="doc principal">${icone.plus}Ajouter</button>
        </form>`;
    };
    dessiner();
    zone.addEventListener("input", (ev) => {
      const f = ev.target.form;
      if (!f || !f.hasAttribute("data-reglages")) return;
      groupe.maj((g) => { g.nom = f.nom.value.trim(); g.leader = f.leader.value.trim(); g.tel = f.tel.value.trim(); });
      const h1 = app.querySelector(".page-groupe h1");
      if (h1) h1.textContent = f.nom.value.trim() || P.nom;
    }, { signal });
    zone.addEventListener("submit", (ev) => {
      const f = ev.target;
      if (!f.hasAttribute("data-ajout")) return;
      ev.preventDefault();
      const nom = f.nom.value.trim().replace(/\s+/g, " ");
      const s = f.s.value;
      if (!nom || !s) return;
      groupe.maj((g) => { g.membres = [...membresDe(g), { nom, s }]; });
      dessiner();
      bulle(care ? `Dans la liste : ${nom}` : `${nom} ajouté${s === "s" ? "e" : ""} au groupe`);
      const champ = zone.querySelector("#membre-nom");
      if (champ) champ.focus();
    }, { signal });
    zone.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-retirer]");
      if (!b) return;
      const k = Number(b.dataset.retirer);
      let nom = "";
      let s = "";
      groupe.maj((g) => { const l = membresDe(g); ({ nom = "", s = "" } = l[k] || {}); l.splice(k, 1); g.membres = l; });
      dessiner();
      if (nom) bulle(care ? `${nom} n’est plus dans la liste` : `${nom} retiré${s === "s" ? "e" : ""} du groupe`);
    }, { signal });
  }

  // bilan : l’étude proposée est celle qui suit le dernier bilan
  function etudeProposee() {
    const h = bilans.lire()[0];
    if (h && series[h.s] && series[h.s].lecons.length) {
      const s = series[h.s];
      return { s: h.s, i: Math.min(s.lecons.length - 1, (Number(h.i) || 0) + (h.date === dateIso(new Date()) ? 0 : 1)) };
    }
    return { s: "", i: 0 };
  }
  const nomEtude = (l, k) => (l.num ? `Étude ${l.num} · ` : `${k + 1}. `) + l.titre;
  // « Série — Étude 3 · titre », sans répéter le titre d’une série d’une seule étude
  const serieEtEtude = (s, l, k) => (s.lecons.length < 2 && l.titre === s.titre ? s.titre : `${s.titre} — ${nomEtude(l, k)}`);
  function optionsEtudes(sid, i) {
    const s = series[sid];
    return s ? s.lecons.map((l, k) => `<option value="${k}"${k === i ? " selected" : ""}>${esc(nomEtude(l, k))}</option>`).join("") : "";
  }
  function valeursBilan(f, membres) {
    const presents = [...f.querySelectorAll('input[name="present"]:checked')].map((x) => Number(x.value));
    return {
      invites: membres.filter((m, k) => presents.includes(k) && m.s === "i").map((m) => m.nom),
      date: f.date.value || dateIso(new Date()),
      duree: f.duree.value.trim(),
      s: f.serie.value,
      i: Number(f.etude.value) || 0,
      presents: membres.filter((m, k) => presents.includes(k)).map((m) => m.nom),
      absents: membres.filter((m, k) => !presents.includes(k)).map((m) => m.nom),
      nombre: f.nombre ? Math.max(0, Number(f.nombre.value) || 0) : null,
      visiteurs: Math.max(0, Number(f.visiteurs.value) || 0),
      versets: !f.versets || f.versets.value === "" ? null : Math.max(0, Number(f.versets.value) || 0),
      partage: f.partage.value.trim(),
      priere: f.priere.value.trim(),
    };
  }
  function texteBilan(g, v) {
    const s = series[v.s];
    const l = s && s.lecons[v.i];
    const lignes = [`*Bilan ${P.du}${g.nom ? ` — ${g.nom}` : ""}*`, `${dateLongue(v.date)}${v.duree ? ` · ${v.duree}` : ""}`];
    if (g.leader) lignes.push(`Leader : ${g.leader}`);
    if (l) lignes.push(`Étude : ${s.lecons.length < 2 && l.titre === s.titre ? s.titre : `${s.titre} — ${l.num ? `étude ${l.num}, ` : ""}${l.titre}`}`);
    const nbPresents = v.nombre !== null ? v.nombre : v.presents.length;
    if (P.id === "care") {
      // Care group : les invités comptent, ceux de la liste et les nouveaux venus
      if (v.nombre === null) {
        const invites = v.invites.length + v.visiteurs;
        lignes.push(`Présents : ${v.presents.length + v.visiteurs}${invites ? `, dont ${pluriel(invites, "invité", "invités")}` : ""}`);
        if (invites) lignes.push(`Invités : ${listeNoms([...v.invites, ...(v.visiteurs ? [pluriel(v.visiteurs, "nouveau", "nouveaux")] : [])])}`);
        if (v.absents.length) lignes.push(`Absents : ${v.absents.join(", ")}`);
      } else lignes.push(`Présents : ${v.nombre}${v.visiteurs ? `, dont ${pluriel(v.visiteurs, "invité", "invités")}` : ""}`);
    } else if (v.nombre === null) {
      const total = v.presents.length + v.absents.length;
      lignes.push(`Présents : ${v.presents.length} sur ${total}${v.presents.length ? ` (${v.presents.join(", ")})` : ""}`);
      if (v.absents.length) lignes.push(`Absents : ${v.absents.join(", ")}`);
    } else lignes.push(`Présents : ${v.nombre}`);
    if (P.id !== "care" && v.visiteurs) lignes.push(`Visiteurs : ${v.visiteurs}`);
    if (v.versets !== null) lignes.push(`Versets récités : ${v.versets}${nbPresents ? ` sur ${nbPresents}` : ""}`);
    if (v.partage) lignes.push("", `Partage : ${v.partage}`);
    if (v.priere) lignes.push("", `Prière et besoins : ${v.priere}`);
    return lignes.join("\n");
  }
  function ongletBilan(zone, signal) {
    const g = groupe.lire();
    const membres = membresDe(g);
    const r = rencontre.lire();
    const aujourdhui = dateIso(new Date());
    const minutes = r && r.fin && dateIso(new Date(r.fin)) === aujourdhui ? Math.round(ecouleTotal(r, r.fin) / 60000) : 0;
    const duree = minutes ? `${minutes} min` : "";
    const choix = etudeProposee();
    const anciens = bilans.lire();
    const care = P.id === "care";
    const optionsSeries = P.niveaux.map((id) => B.niveaux.find((n) => n.id === id)).filter(Boolean).map((n) => {
      const ss = seriesDe(n.id).filter((s) => s.lecons.length);
      return ss.length ? `<optgroup label="${esc(`${n.num}. ${n.verbe}`)}">${ss.map((s) =>
        `<option value="${s.id}"${s.id === choix.s ? " selected" : ""}>${esc(s.titre)}</option>`).join("")}</optgroup>` : "";
    }).join("");
    zone.innerHTML = `
      <form class="grp-form bilan-form" autocomplete="off">
        <div class="grp-deux">
          <label class="grp-champ"><span>Date</span><input type="date" name="date" value="${aujourdhui}" required></label>
          <label class="grp-champ"><span>Durée</span><input name="duree" value="${esc(duree)}" maxlength="20" placeholder="50 min"></label>
        </div>
        <label class="grp-champ"><span>Série</span><select name="serie"><option value="">Choisir la série…</option>${optionsSeries}</select></label>
        <label class="grp-champ"><span>Étude de la semaine</span><select name="etude"${choix.s ? "" : " disabled"}>${optionsEtudes(choix.s, choix.i)}</select></label>
        <fieldset class="grp-champ bilan-presents"><legend>Présents</legend>
          ${membres.length
            ? `<div class="presents">${membres.map((m, k) => `<label class="present${m.s === "i" ? " invite" : ""}"><input type="checkbox" name="present" value="${k}" checked><span>${esc(m.nom)}${
                m.s === "i" ? '<small class="present-invite">invité</small>' : ""}</span></label>`).join("")}</div>`
            : `<label class="grp-ligne"><span>Nombre de présents</span><input type="number" name="nombre" min="0" max="99" inputmode="numeric" value=""></label>
               <p class="grp-note">Pour cocher les présents par leur nom, ajoutez ${care ? "les participants" : "les membres"} dans <a href="${lienGroupe("membres")}">Le groupe</a>.</p>`}
          <label class="grp-ligne"><span>${!care ? "Visiteurs" : membres.length ? "Nouveaux invités <small>pas dans la liste</small>" : "Dont invités"}</span><input type="number" name="visiteurs" min="0" max="99" inputmode="numeric" value="0"></label>
        </fieldset>
        ${care ? "" : '<label class="grp-ligne"><span>Ont récité leur verset</span><input type="number" name="versets" min="0" max="99" inputmode="numeric" placeholder="nombre"></label>'}
        <label class="grp-champ"><span>Le partage <small>facultatif</small></span><textarea name="partage" rows="3" maxlength="800" placeholder="${care ? "Ce qui a touché le groupe, une question d’un invité…" : "Ce qui a touché le groupe, une victoire, une question…"}"></textarea></label>
        <label class="grp-champ"><span>Prière et besoins <small>facultatif, à partager avec discrétion</small></span><textarea name="priere" rows="3" maxlength="800" placeholder="Sujets de prière, une personne à visiter ou à aider…"></textarea></label>
        <p class="bilan-journal"><button type="button" class="doc jp-discret" data-vers-journal>${icone.priere}Ajouter à mon journal de prière</button></p>
      </form>
      <div class="bilan-apercu">
        <p class="grp-sous-titre">Le message</p>
        <pre class="bilan-texte"></pre>
      </div>
      ${SCRIPT_MISSION ? `<label class="bilan-tableau"><input type="checkbox" name="tableau"${memoire.lire("mission.groupe.tableau", "1") === "1" ? " checked" : ""}>
          <span>Ranger aussi ce bilan dans le tableau du responsable<small>Il le reçoit dans son Google Sheet ; un bilan corrigé puis renvoyé remplace le précédent.</small></span></label>
        <p class="grp-note bilan-tableau-etat" role="status" hidden></p>` : ""}
      <div class="grp-boutons bilan-envoi">
        <a class="doc principal grp-grand" data-envoi="whatsapp" href="#" target="_blank" rel="noopener">${icone.envoyer}${g.tel && numeroWhatsApp(g.tel) ? "Envoyer au responsable sur WhatsApp" : "Envoyer sur WhatsApp"}</a>
        ${navigator.share ? `<button type="button" class="doc" data-envoi="partager">${icone.partager}Autre application</button>` : ""}
        <button type="button" class="doc" data-envoi="copier">${icone.copier}Copier le texte</button>
      </div>
      ${anciens.length ? `<details class="bilans-anciens"><summary>Bilans déjà faits (${anciens.length})</summary>
        <ul>${anciens.map((b, k) => `<li><span class="bilan-date">${esc(dateLongue(b.date))}</span>
          <span class="bilan-etude">${esc(series[b.s] && series[b.s].lecons[b.i] ? serieEtEtude(series[b.s], series[b.s].lecons[b.i], b.i) : "")}</span>
          <button type="button" class="grp-lien" data-ancien="${k}">Copier</button></li>`).join("")}</ul></details>` : ""}`;
    const f = zone.querySelector(".bilan-form");
    const sortie = zone.querySelector(".bilan-texte");
    const whatsapp = zone.querySelector('[data-envoi="whatsapp"]');
    const maj = () => {
      const texte = texteBilan(groupe.lire(), valeursBilan(f, membres));
      sortie.textContent = texte;
      whatsapp.href = lienWhatsApp(texte, groupe.lire().tel);
      return texte;
    };
    maj();
    zone.addEventListener("input", maj, { signal });
    zone.addEventListener("change", (ev) => {
      if (ev.target.name === "serie") {
        f.etude.innerHTML = optionsEtudes(f.serie.value, 0);
        f.etude.disabled = !f.serie.value;
      }
      maj();
    }, { signal });
    const coche = zone.querySelector('input[name="tableau"]');
    const etatTableau = zone.querySelector(".bilan-tableau-etat");
    let dernierEnvoi = "";
    const montrerEtat = (enCours) => {
      if (!etatTableau || !dernierEnvoi) return;
      etatTableau.hidden = false;
      etatTableau.textContent = !enAttente(dernierEnvoi) ? "Rangé dans le tableau du responsable."
        : enCours === true ? "Envoi au tableau du responsable…"
          : "Pas encore arrivé dans le tableau : il partira tout seul dès que la connexion revient.";
    };
    document.addEventListener("mission-envoye", () => montrerEtat(), { signal });
    const garder = () => {
      const v = valeursBilan(f, membres);
      bilans.ajouter({ date: v.date, s: v.s, i: v.i, texte: maj() });
      if (SCRIPT_MISSION && coche && coche.checked) {
        const x = bilanPourTableau(groupe.lire(), v);
        dernierEnvoi = x.id;
        montrerEtat(true);
        envoyerAuTableau(x).then(() => montrerEtat());
      }
    };
    if (coche) coche.addEventListener("change", () => memoire.ecrire("mission.groupe.tableau", coche.checked ? "1" : "0"), { signal });
    zone.addEventListener("click", (ev) => {
      const j = ev.target.closest("[data-vers-journal]");
      if (j) { versJournal(zone.querySelector('[name="priere"]').value, g.nom || P.nom); return; }
      const b = ev.target.closest("[data-envoi], [data-ancien]");
      if (!b) return;
      if (b.dataset.ancien) { const a = bilans.lire()[Number(b.dataset.ancien)]; if (a) copierTexte(a.texte); return; }
      garder();
      if (b.dataset.envoi === "partager") { ev.preventDefault(); partagerTexte(maj()); }
      else if (b.dataset.envoi === "copier") { ev.preventDefault(); copierTexte(maj()); }
      // WhatsApp : le lien s’ouvre de lui-même
    }, { signal });
  }

  let groupeAc = null;
  function fermerGroupe() {
    if (groupeAc) { groupeAc.abort(); groupeAc = null; }
    garderEcran(false);
  }
  // #/groupe : choisir son groupe ; le Care group et le groupe FAST ont chacun leur page
  function choixGroupe() {
    document.title = "Animer un petit groupe — Mission";
    app.innerHTML = `
      ${tete({ photo: "niveau-grandir", y: 45, gy: 45, etapes: [["Accueil", "#/"], ["Petit groupe"]], titre: "Animer un petit groupe",
        chapeau: "Le déroulé de la rencontre avec un minuteur, les présents, et le bilan en une minute." })}
      <div class="page page-groupe">
        <ul class="tuiles-larges">${Object.values(PROFILS).map((x) => {
          const r = rencontre.lire(x);
          return `<li><a class="tuile-photo" href="#/groupe/${x.id}">${image(x.photo, "")}
              <span><strong>${fr(x.question)}</strong><small>${fr(x.carte)}</small>${r && !r.fin ? `<span class="carte-groupe-etat">${icone.horloge}Rencontre en cours</span>` : ""}</span></a></li>`;
        }).join("")}</ul>
      </div>`;
    return true;
  }
  function groupePage(arg) {
    if (groupeAc) groupeAc.abort();
    const [sorte, demande] = String(arg || "").split("/");
    if (!sorte) return choixGroupe();
    P = PROFILS[sorte] || PROFILS.fast; // anciennes adresses (#/groupe/bilan…) : le groupe FAST
    const voulu = PROFILS[sorte] ? demande : sorte;
    const onglet = P.onglets.some(([id]) => id === voulu) ? voulu : "rencontre";
    const g = groupe.lire();
    const r = rencontre.lire();
    const enCours = r && !r.fin;
    document.title = `${P.nom} — Mission`;
    app.innerHTML = `
      ${tete({ ...(P.id === "fast" ? { photo: "fast-kit-de-survie-5", y: 60, gy: 60 } : { photo: "niveau-grandir", y: 45, gy: 45 }),
        etapes: [["Accueil", "#/"], ["Petit groupe", "#/groupe"], [P.nom]], titre: g.nom ? esc(g.nom) : P.nom, chapeau: enCours ? "" : fr(P.court) })}
      <div class="page page-groupe groupe-${P.id}">
        <nav class="grp-onglets" aria-label="${P.nom}">${P.onglets.map(([id, nom]) =>
          `<a href="${lienGroupe(id)}"${id === onglet ? ' aria-current="page"' : ""}>${nom}</a>`).join("")}</nav>
        ${enCours && onglet !== "rencontre" ? `<a class="grp-en-cours" href="${lienGroupe("rencontre")}">${icone.horloge}<span>Rencontre en cours : étape ${r.etape + 1}, ${fr(P.etapes[r.etape].nom)}</span>${chevronDroit}</a>` : ""}
        <section class="grp-zone" aria-label="${esc(P.onglets.find(([id]) => id === onglet)[1])}"></section>
      </div>`;
    groupeAc = new AbortController();
    const { signal } = groupeAc;
    const zone = app.querySelector(".grp-zone");
    ({ rencontre: ongletRencontre, binomes: ongletBinomes, bilan: ongletBilan, membres: ongletMembres })[onglet](zone, signal);
    garderEcran(!!enCours);
    // rencontre en cours : le minuteur s’affiche tout de suite, sans avoir à descendre
    if (enCours && onglet === "rencontre") setTimeout(() => { if (!signal.aborted) zone.scrollIntoView({ block: "start" }); }, 0);
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState !== "visible") return;
      const rr = rencontre.lire();
      garderEcran(!!(rr && !rr.fin));
      majRencontre(zone);
    }, { signal });
    return true;
  }

  // ---------- par où commencer ? trois questions pour trouver sa série (#/commencer) ----------
  // chaque réponse : [identifiant, texte, précision, photo]
  const QUESTIONS_DEBUT = [
    { id: "bible", titre: "Où en êtes-vous avec la Bible ?", choix: [
      ["decouvre", "Je la découvre", "", "niveau-connaitre"], ["un-peu", "Je la connais un peu", "", "prendre-vie-3"],
      ["souvent", "Je la lis depuis longtemps", "", "quete-certitude-1"]] },
    { id: "envie", titre: "Qu’est-ce qui vous attire le plus ?", choix: [
      ["jesus", "Mieux connaître Jésus", "", "rencontre-avec-jesus-3"],
      ["questions", "Des réponses aux grandes questions", "La Bible, la mort, le mal, l’avenir", "quete-certitude-D"],
      ["propheties", "Les prophéties", "Daniel, l’Apocalypse", "daniel-9"],
      ["vie", "La vie de tous les jours", "Le couple, les enfants, les victoires", "enfants-4"],
      ["disciple", "Servir et former des disciples", "", "serie-disciple-incroyable"]] },
    { id: "comment", titre: "Vous allez étudier…", choix: [
      ["seul", "Seul, à mon rythme", "", "explorateur-4"], ["deux", "À deux", "Avec quelqu’un qui m’accompagne", "fast-formation-de-base-6"],
      ["groupe", "En petit groupe", "Je l’anime, ou j’y participe", "fast-kit-de-survie-5"]] },
  ];
  // la série conseillée, puis une autre ; selon ce qu’on connaît de la Bible et ce qui attire
  const PARCOURS = {
    decouvre: { jesus: ["prendre-vie", "vers-jesus"], questions: ["quete-certitude", "fiabilite-bible"], propheties: ["quete-certitude", "historacles"],
      vie: ["prendre-vie", "vivre-avec-jesus"], disciple: ["prendre-vie", "fast-kit-de-survie"] },
    "un-peu": { jesus: ["rencontre-avec-jesus", "cep-sarment"], questions: ["explorateur", "vivre-avec-jesus"], propheties: ["historacles", "daniel"],
      vie: ["vivre-avec-jesus", "excellence"], disciple: ["fast-kit-de-survie", "fast-formation-de-base"] },
    souvent: { jesus: ["cep-sarment", "rencontre-avec-jesus"], questions: ["sanctuaire", "trinite"], propheties: ["daniel", "sanctuaire"],
      vie: ["excellence", "enfants"], disciple: ["disciple-incroyable", "fast-tactiques-d-equipe"] },
  };
  const SELON_SITUATION = ["frequentations", "enfants", "homme-de-dieu", "convoitise", "excellence"];
  function commencerPage() {
    document.title = "Par où commencer ? — Mission";
    const garde = lireJson("mission.commencer", null, (o) => typeof o === "object" && PARCOURS[o.bible] && PARCOURS[o.bible][o.envie]);
    const rep = garde ? { ...garde } : {};
    let etape = garde ? QUESTIONS_DEBUT.length : 0;
    app.innerHTML = `
      ${tete({ photo: "serie-excellence", x: 60, y: 45, gx: 60, gy: 40, etapes: [["Accueil", "#/"], ["Par où commencer ?"]], titre: "Par où commencer ?",
        chapeau: "Trois questions, et une série pour vous." })}
      <div class="page page-commencer">
        <div class="debut" aria-live="polite"></div>
      </div>`;
    const zone = app.querySelector(".debut");
    const montrer = () => {
      if (etape < QUESTIONS_DEBUT.length) {
        const q = QUESTIONS_DEBUT[etape];
        zone.innerHTML = `<p class="debut-etape">Question ${etape + 1} sur ${QUESTIONS_DEBUT.length}</p>
          <span class="progression-barre" aria-hidden="true"><span style="width:${Math.round(((etape + 1) / QUESTIONS_DEBUT.length) * 100)}%"></span></span>
          <h2 class="debut-question" tabindex="-1">${fr(q.titre)}</h2>
          <div class="debut-choix">${q.choix.map(([id, nom, aide, photo]) => `<button type="button" class="tuile-photo" data-rep="${id}"${rep[q.id] === id ? ' aria-pressed="true"' : ""}>
              <img src="assets/images/p/${photo}.webp" alt="" width="288" height="216" decoding="async" onerror="reessayer(this)">
              <span><strong>${fr(nom)}</strong>${aide ? `<small>${fr(aide)}</small>` : ""}</span></button>`).join("")}</div>
          ${etape ? '<button type="button" class="grp-lien debut-retour" data-debut="retour">Question précédente</button>' : ""}`;
        const h = zone.querySelector(".debut-question");
        if (h && etape) h.focus({ preventScroll: true });
        return;
      }
      memoire.ecrire("mission.commencer", JSON.stringify({ ...rep, date: dateIso(new Date()) }));
      const [id1, id2] = PARCOURS[rep.bible][rep.envie];
      let liste = [id1, id2];
      if (rep.comment === "groupe" && rep.envie === "propheties") liste = [id1, "secrets-prophetie"];
      const [s1, s2] = liste.map((id) => series[id]).filter(Boolean);
      const premiere = s1.lecons.find((l) => !faites.a(l) && docLecon(l)) || s1.lecons[0];
      const d = premiere && docLecon(premiere);
      const autres = rep.envie === "vie" ? SELON_SITUATION.filter((id) => id !== s1.id && (!s2 || id !== s2.id)).map((id) => series[id]).filter(Boolean) : [];
      const conseil = {
        seul: "Lisez une étude à la fois, à votre rythme : vos réponses restent sur votre téléphone, et chaque verset s’ouvre d’un toucher.",
        deux: "Envoyez le lien de la série à la personne qui vous accompagne : vous lirez la même étude, chacun sur son téléphone.",
        groupe: "Chaque étude a sa fiche du participant, et souvent un guide pour l’animateur, avec les réponses.",
      }[rep.comment];
      zone.innerHTML = `<div class="debut-reponse">
          <a class="debut-couv" href="#/serie/${s1.id}" tabindex="-1" aria-hidden="true"><span class="livret-couv" style="${styleCouv(couvSerie(s1).t)}"><img src="assets/images/livrets/${s1.id}.webp" alt="" width="480" height="640" decoding="async" onerror="reessayer(this)"></span></a>
          <div class="debut-dit">
            <p class="debut-etape">La série pour vous</p>
            <h2 class="debut-question" tabindex="-1">${fr(s1.titre)}</h2>
            <p class="debut-texte">${fr(s1.texte)}</p>
            <div class="debut-boutons">
              ${d ? `<a class="bt-or" ${cible(d)}>${faites.nombre(s1) ? "Continuer" : "Commencer"}${premiere.num ? ` : ${fr(`Étude ${premiere.num}`)}` : ""}${chevronDroit}</a>` : ""}
              <a class="doc" href="#/serie/${s1.id}">Voir la série</a>
              ${rep.comment === "deux" ? `<a class="doc" href="#/inviter/${s1.id}">${icone.inviter}Inviter la personne</a>` : ""}
            </div>
            <p class="debut-conseil">${fr(conseil)}</p>
          </div>
        </div>
        ${rep.comment === "groupe" ? `<div class="debut-groupe">${carteGroupe(rep.envie === "disciple" ? "fast" : "care")}</div>` : ""}
        ${s2 ? `<h3 class="debut-aussi">Ou bien</h3><ul class="series-lignes">${ligneSerie(s2)}</ul>` : ""}
        ${autres.length ? `<h3 class="debut-aussi">Selon votre situation</h3>
          <ul class="rayon-livrets">${autres.map((x) => `<li>${livret(x)}</li>`).join("")}</ul>` : ""}
        <p class="debut-refaire"><button type="button" class="grp-lien" data-debut="refaire">Refaire les trois questions</button></p>`;
      const h = zone.querySelector(".debut-question");
      if (h && !premiereFois) h.focus({ preventScroll: true });
    };
    let premiereFois = true;
    zone.addEventListener("click", (ev) => {
      premiereFois = false;
      const b = ev.target.closest("[data-rep]");
      if (b) { rep[QUESTIONS_DEBUT[etape].id] = b.dataset.rep; etape += 1; montrer(); return; }
      const a = ev.target.closest("[data-debut]");
      if (!a) return;
      if (a.dataset.debut === "retour") etape = Math.max(0, etape - 1);
      else { etape = 0; Object.keys(rep).forEach((k) => delete rep[k]); try { localStorage.removeItem("mission.commencer"); } catch (e) { /* rien */ } }
      montrer();
    });
    montrer();
    return true;
  }

  // ---------- mon carnet : réponses, passages surlignés et notes de toutes les études (#/carnet) ----------
  // tout vient de l’appareil (mission.rep.*, mission.surl.*) ; les questions sont relues dans le texte des études
  function contenuCarnet() {
    const parDoc = new Map();
    const ajouter = (f) => {
      if (!parDoc.has(f)) parDoc.set(f, { reponses: 0, blancs: 0, coches: 0, surl: [] });
      return parDoc.get(f);
    };
    let cles = [];
    try { cles = Object.keys(localStorage); } catch (e) { cles = []; }
    cles.forEach((k) => {
      if (k.startsWith("mission.rep.")) {
        const reste = k.slice(12);
        const i = reste.lastIndexOf(".");
        const f = reste.slice(0, i);
        const quoi = reste.slice(i + 1);
        const v = memoire.lire(k, "");
        if (!documents.has(f) || !v.trim()) return;
        const x = ajouter(f);
        if (quoi.startsWith("q")) x.reponses += 1;
        else if (quoi.startsWith("b")) x.blancs += 1;
        else if (quoi.startsWith("c") && v === "1") x.coches += 1;
      } else if (k.startsWith("mission.surl.")) {
        const f = k.slice(13);
        if (!documents.has(f)) return;
        const l = surl.lire(f);
        if (l.length) ajouter(f).surl = l;
      }
    });
    const ordre = [...documents.keys()];
    return [...parDoc.entries()].sort((a, b) => ordre.indexOf(a[0]) - ordre.indexOf(b[0]));
  }
  const groupesSurl = (l) => {
    const m = new Map();
    l.forEach((h) => {
      if (!m.has(h.g)) m.set(h.g, { c: h.c, t: [], n: "", date: h.date });
      const x = m.get(h.g);
      x.t.push(h.t);
      if (h.n) x.n = h.n;
    });
    return [...m.values()];
  };
  // les questions et les réponses d’une étude, relues dans son texte
  const textesCarnet = new Map();
  function detailCarnet(f) {
    if (!textesCarnet.has(f)) {
      const p = fetch(adresseLecture(f))
        .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.text(); })
        .then((h) => {
          const a = document.createElement("article");
          a.innerHTML = h;
          ajouterZonesReponse(a, f);
          const propre = (el) => {
            const c = el.cloneNode(true);
            c.querySelectorAll("textarea, .lec-cache, .lec-q-num, input").forEach((x) => x.remove());
            return c.textContent.replace(/\s+/g, " ").trim();
          };
          const vues = new Set();
          const qr = [...a.querySelectorAll("textarea[data-q]")].map((t) => {
            vues.add(`q${t.dataset.q}`);
            const v = memoire.lire(`mission.rep.${f}.q${t.dataset.q}`, "").trim();
            if (!v) return null;
            const q = t.closest(".lec-q");
            const num = q && q.querySelector(".lec-q-num");
            const ligne = t.closest(".lec-lignes > li");
            let question = "";
            if (q) {
              const c = (q.querySelector(".lec-q-corps") || q).cloneNode(true);
              c.querySelectorAll(".lec-lignes, .lec-rep-titre, .lec-coches").forEach((x) => x.remove());
              question = [propre(c), ligne ? propre(ligne) : ""].filter(Boolean).join(" · ");
            }
            if (!question && t.previousElementSibling) question = propre(t.previousElementSibling);
            return { num: num && /[\da-h]/.test(num.textContent) ? num.textContent.trim() : "", question, reponse: v };
          }).filter(Boolean);
          try {
            Object.keys(localStorage).forEach((k) => {
              const m = k.startsWith(`mission.rep.${f}.`) && /\.(q[\w-]+)$/.exec(k);
              if (m && !vues.has(m[1]) && memoire.lire(k, "").trim()) qr.push({ num: "", question: "Autre note", reponse: memoire.lire(k, "").trim() });
            });
          } catch (e) { /* rien */ }
          // phrases à compléter : la phrase, avec les mots écrits
          const phrases = [];
          const vus = new Set();
          a.querySelectorAll("input.lec-blanc[data-b]").forEach((t) => {
            const v = memoire.lire(`mission.rep.${f}.b${t.dataset.b}`, "").trim();
            if (t.classList.contains("lec-code-saisie")) {      // colonne « Code » d'un tableau : le code, puis la rangée
              const rang = t.closest("tr");
              const textes = rang ? [...rang.cells].filter((c) => !c.classList.contains("lec-code")).map((c) => c.textContent.trim()).filter(Boolean) : [];
              if (v) phrases.push(`<strong>${esc(v)}</strong> · ${esc(textes.join(" → "))}`);
              return;
            }
            const bloc = t.closest("p, li, td, blockquote") || t.parentElement;
            if (!v || vus.has(bloc)) return;
            vus.add(bloc);
            const c = bloc.cloneNode(true);
            c.querySelectorAll("input.lec-blanc[data-b]").forEach((x) => {
              const w = memoire.lire(`mission.rep.${f}.b${x.dataset.b}`, "").trim();
              const m = document.createElement("strong");
              m.textContent = w || "……";
              x.replaceWith(m);
            });
            c.querySelectorAll("textarea, .lec-cache").forEach((x) => x.remove());
            phrases.push(c.innerHTML.replace(/<(?!\/?strong>)[^>]+>/g, ""));
          });
          return { qr, phrases };
        });
      p.catch(() => textesCarnet.delete(f));
      textesCarnet.set(f, p);
    }
    return textesCarnet.get(f);
  }
  const resumeCarnet = (x) => [
    x.reponses && pluriel(x.reponses, "réponse", "réponses"),
    x.blancs && pluriel(x.blancs, "mot complété", "mots complétés"),
    x.surl.length && pluriel(groupesSurl(x.surl).length, "passage surligné", "passages surlignés"),
    groupesSurl(x.surl).filter((g) => g.n).length && pluriel(groupesSurl(x.surl).filter((g) => g.n).length, "note", "notes"),
  ].filter(Boolean).join(" · ");
  function carnetPage() {
    document.title = "Mon carnet — Mission";
    const docs = contenuCarnet();
    const nbFaites = Object.keys(faites.lire()).length;
    const total = docs.reduce((t, [, x]) => t + x.reponses + x.blancs, 0);
    const passages = docs.reduce((t, [, x]) => t + groupesSurl(x.surl).length, 0);
    app.innerHTML = `
      ${tete({ photo: "trinite-8", y: 45, gy: 40, etapes: [["Accueil", "#/"], ["Mon carnet"]], titre: "Mon carnet",
        chapeau: "Vos réponses, vos passages surlignés et vos notes, étude par étude. Tout reste sur cet appareil." })}
      <div class="page page-carnet">
        <ul class="carnet-chiffres">
          <li><strong>${docs.length}</strong> ${docs.length > 1 ? "études annotées" : "étude annotée"}</li>
          <li><strong>${total}</strong> ${total > 1 ? "réponses" : "réponse"}</li>
          <li><strong>${passages}</strong> ${passages > 1 ? "passages surlignés" : "passage surligné"}</li>
          <li><strong>${nbFaites}</strong> ${nbFaites > 1 ? "études terminées" : "étude terminée"}</li>
        </ul>
        <div class="serie-outils carnet-outils">
          <a class="serie-outil" href="#/versets">${icone.cartes}<span>Mémoriser les versets</span></a>
          ${docs.length ? `<button type="button" class="serie-outil" data-carnet="copier">${icone.copier}<span>Copier tout</span></button>
            ${navigator.share ? `<button type="button" class="serie-outil" data-carnet="partager">${icone.partager}<span>Partager</span></button>` : ""}
            <button type="button" class="serie-outil" data-carnet="imprimer">${icone.imprimer}<span>Imprimer</span></button>` : ""}
        </div>
        ${docs.length ? `<div class="carnet-liste">${docs.map(([f, x]) => {
          const e = documents.get(f);
          const ou = e.j ? `Semaine ${e.l.num} · ` : e.l && e.l.num ? `Étude ${e.l.num} · ` : "";
          return `<details class="carnet-doc" data-f="${esc(f)}">
            <summary><span class="carnet-titre">${fr(titreDoc(e))}</span>
              <span class="carnet-ou">${esc(ou)}${fr(e.s.titre)}</span>
              <span class="carnet-resume">${esc(resumeCarnet(x))}</span></summary>
            <div class="carnet-detail"><p class="grp-note">Ouverture…</p></div>
          </details>`;
        }).join("")}</div>`
        : `<div class="carnet-vide">${icone.carnet}<p>Rien pour l’instant. Dans une étude, écrivez sous les questions, ou choisissez quelques mots du texte pour les surligner et y ajouter une note : tout se retrouvera ici.</p>
            <a class="doc principal" href="#/commencer">${icone.boussole}Par où commencer ?</a></div>`}
      </div>`;
    const remplir = async (det) => {
      const f = det.dataset.f;
      const zone = det.querySelector(".carnet-detail");
      if (zone.dataset.pret) return;
      const x = docs.find(([g]) => g === f)[1];
      const gs = groupesSurl(x.surl);
      const blocSurl = gs.length ? `<h3 class="carnet-sous">Passages surlignés</h3><ul class="carnet-surl">${gs.map((g) =>
        `<li class="c-${esc(g.c)}"><q>${fr(g.t.join(" … "))}</q>${g.n ? `<p class="carnet-note">${icone.note}<span>${fr(g.n)}</span></p>` : ""}</li>`).join("")}</ul>` : "";
      try {
        const { qr, phrases } = await detailCarnet(f);
        zone.innerHTML = `${qr.length ? `<h3 class="carnet-sous">Mes réponses</h3><ol class="carnet-qr">${qr.map((r) =>
          `<li><p class="carnet-q">${r.num ? `<span class="carnet-num">${esc(r.num)}</span>` : ""}${fr(r.question)}</p><p class="carnet-r">${fr(r.reponse).replace(/\n/g, "<br>")}</p></li>`).join("")}</ol>` : ""}
          ${phrases.length ? `<h3 class="carnet-sous">Phrases complétées</h3><ul class="carnet-phrases">${phrases.map((h) => `<li>${h}</li>`).join("")}</ul>` : ""}
          ${blocSurl}
          <p><a class="doc" href="#/lire/${esc(f)}">${icone.lecture}Ouvrir l’étude</a></p>`;
      } catch (e) {
        zone.innerHTML = `${blocSurl}<p class="grp-note">Les questions ne s’affichent pas sans connexion.</p><p><a class="doc" href="#/lire/${esc(f)}">Ouvrir l’étude</a></p>`;
      }
      zone.dataset.pret = "1";
    };
    app.querySelectorAll(".carnet-doc").forEach((det) => det.addEventListener("toggle", () => { if (det.open) remplir(det); }));
    // tout en texte : pour le copier, le partager, le garder
    const enTexte = async () => {
      const morceaux = ["Mon carnet — Mission", ""];
      for (const [f, x] of docs) {
        const e = documents.get(f);
        morceaux.push(`== ${titreDoc(e)} (${e.s.titre})`);
        try {
          const { qr, phrases } = await detailCarnet(f);
          qr.forEach((r) => morceaux.push(`${r.num ? `${r.num}. ` : ""}${r.question}`, `→ ${r.reponse}`, ""));
          phrases.forEach((h) => morceaux.push(`• ${h.replace(/<\/?strong>/g, "")}`));
        } catch (er) { /* sans connexion : les passages seulement */ }
        groupesSurl(x.surl).forEach((g) => morceaux.push(`« ${g.t.join(" … ")} »${g.n ? `\n  Note : ${g.n}` : ""}`));
        morceaux.push("");
      }
      return morceaux.join("\n").trim();
    };
    app.querySelector(".page-carnet").addEventListener("click", async (ev) => {
      const b = ev.target.closest("[data-carnet]");
      if (!b) return;
      const quoi = b.dataset.carnet;
      if (quoi === "imprimer") {
        const dets = [...app.querySelectorAll(".carnet-doc")];
        const charger = dets.some((d) => !d.querySelector(".carnet-detail").dataset.pret);
        await Promise.all(dets.map((d) => { d.open = true; return remplir(d); }));
        // l’iPhone n’ouvre plus la fenêtre d’impression après le chargement des études : un bouton la demande
        if (SANS_IMPRESSION) {
          b.setAttribute("aria-busy", "true");
          try {
            const fichier = await pdfDeLImpression("Mon carnet");
            proposerImpression("Le carnet est prêt : choisissez « Imprimer » dans la feuille qui s’ouvre.", "Feuilles A4 (PDF)", () => {}, () => partagerPret(fichier, "Mon carnet"));
          } catch (err) { console.error("pdf", err); bulle("Le PDF du carnet n’a pas pu être préparé."); }
          b.removeAttribute("aria-busy");
        } else if (charger && TACTILE_IOS) proposerImpression("Le carnet est prêt à imprimer.", "Feuilles A4", () => {});
        else window.print();
        return;
      }
      b.setAttribute("aria-busy", "true");
      const t = await enTexte();
      b.removeAttribute("aria-busy");
      if (quoi === "copier") copierTexte(t); else partagerTexte(t);
    });
    return true;
  }

  // ---------- mémoriser les versets (#/versets) : lire, premières lettres, mots cachés, réciter ; révision espacée ----------
  // mission.versets = { appris: { <référence>: { r, t (texte), s (série d’où il vient, ou « perso »), b (boîte 1 à 5),
  // p (prochaine révision, AAAA-MM-JJ) } } } ; un verset su passe à la boîte suivante et revient plus tard
  const INTERVALLES = [0, 1, 3, 7, 14, 30];
  const versets = {
    lire() {
      const o = lireJson("mission.versets", {}, (v) => typeof v === "object" && !Array.isArray(v));
      return { appris: o.appris && typeof o.appris === "object" && !Array.isArray(o.appris) ? o.appris : {} };
    },
    maj(f) { const o = this.lire(); f(o); memoire.ecrire("mission.versets", JSON.stringify(o)); return o; },
  };
  const ajouterJours = (iso, n) => { const [a, m, j] = iso.split("-").map(Number); return dateIso(new Date(a, m - 1, j + n)); };
  const aujourdhui = () => dateIso(new Date());
  function apprendre(r, t, source) {
    let nouveau = false;
    versets.maj((o) => {
      // déjà appris dans une étude et choisi maintenant soi-même : il passe dans « Ma liste », sans perdre sa boîte
      if (o.appris[r]) { if (source === "perso" && o.appris[r].s !== "perso") { o.appris[r].s = "perso"; nouveau = true; } return; }
      o.appris[r] = { r, t, s: source, b: 1, p: aujourdhui() };
      nouveau = true;
    });
    return nouveau;
  }
  const aRevoir = (o) => Object.values(o.appris).filter((x) => x.p <= aujourdhui())
    .sort((a, b) => a.b - b.b || (a.p < b.p ? -1 : a.p > b.p ? 1 : 0));
  const quand = (iso) => {
    const [a, m, j] = iso.split("-").map(Number);
    const n = Math.round((new Date(a, m - 1, j) - new Date(new Date().toDateString())) / 86400000);
    return n <= 0 ? "aujourd’hui" : n === 1 ? "demain" : `dans ${n} jours`;
  };
  const motsDe = (t) => t.replace(/\s+/g, " ").trim().split(" ");
  // « Car Dieu a tant aimé le monde, » → « C D a t a l m, »
  const premieresLettres = (t) => motsDe(t).map((m) => m.replace(/[\p{L}\p{N}]+/gu, (x) => x[0])).join(" ");
  // ---------- réciter à voix haute : ce qui a été dit, comparé mot à mot au verset ----------
  // La reconnaissance vocale ne distingue pas les homophones (et/est, aimé/aimer, ses/ces) : deux mots sont tenus pour
  // identiques s’ils s’écrivent pareil sans les accents, ou s’ils se prononcent pareil (cleSon, volontairement large).
  const sansAccents = (x) => x.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/œ/g, "oe").replace(/æ/g, "ae");
  // les nombres : « 40 » ou « quarante », « 1er » ou « premier », c’est le même mot dit
  const UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"];
  const DIZAINES = ["", "", "vingt", "trente", "quarante", "cinquante", "soixante", "soixante", "quatre-vingt", "quatre-vingt"];
  const enLettres = (n) => {
    if (n < 20) return UNITES[n];
    if (n < 100) {
      const d = Math.floor(n / 10), u = n % 10;
      if (d === 7 || d === 9) return `${DIZAINES[d]}${d === 7 && u === 1 ? " et " : "-"}${UNITES[10 + u]}`;
      return `${DIZAINES[d]}${u === 1 && d !== 8 ? " et un" : u ? `-${UNITES[u]}` : ""}`;
    }
    if (n < 1000) { const c = Math.floor(n / 100), r = n % 100; return `${c > 1 ? `${UNITES[c]} ` : ""}cent${r ? ` ${enLettres(r)}` : ""}`; }
    const m = Math.floor(n / 1000), r = n % 1000;
    return `${m > 1 ? `${enLettres(m)} ` : ""}mille${r ? ` ${enLettres(r)}` : ""}`;
  };
  const ORDINAUX = ["", "premier", "deuxième", "troisième", "quatrième", "cinquième", "sixième", "septième", "huitième", "neuvième", "dixième", "onzième", "douzième"];
  const nombresEnMots = (t) => t
    .replace(/\b(\d{1,2})\s?(?:er|ère|re|e|ème|eme)\b/g, (x, n) => ORDINAUX[Number(n)] || x)
    .replace(/\d{1,6}/g, (x) => enLettres(Number(x)));
  // mots qui se disent pareil et s’écrivent autrement : la reconnaissance vocale choisit l’un ou l’autre
  const HOMOPHONES = { et: "E", est: "E", es: "E", ai: "E", ait: "E", aie: "E", a: "A", as: "A", c: "S", s: "S", ces: "SE", ses: "SE", ce: "SEU", se: "SEU",
    sa: "SA", ca: "SA", son: "SON", sont: "SON", on: "ON", ont: "ON", leur: "LEUR", leurs: "LEUR", ou: "OU", la: "LA", un: "UN", une: "UN",
    mes: "MAIS", mais: "MAIS", met: "MAIS", mets: "MAIS", les: "LES", des: "DES", tes: "TES", fils: "FIS", fis: "FIS", coeur: "KEUR", choeur: "KEUR",
    cent: "SAN", sang: "SAN", sans: "SAN", sens: "SANS", vingt: "VIN", vin: "VIN", vain: "VIN", vint: "VIN", sept: "SET", cet: "SET", cette: "SET",
    six: "SIS", dix: "DIS", huit: "UIT", neuf: "NEUF", oeil: "EUIL", yeux: "IEU", eux: "EU", oeuvre: "EUVR", oeuvres: "EUVR" };
  const PAS_NASALE = "(?![aeiouyéèêëàâîïôûùnmE])";
  const cleSon = (mot) => {
    const nu = sansAccents(mot);
    if (HOMOPHONES[nu]) return HOMOPHONES[nu];
    let x = mot.length > 3 ? mot.replace(/[sx]$/u, "") : mot;                  // pluriel muet
    const avant = x;
    x = x.replace(/(ées|ée|és|é|ez|ais|ait|aient|ai)$/u, "E");                 // aimé, aimez, aimait : même son
    if (x === avant && x.length >= 5) x = x.replace(/er$/u, "E");              // aimer (mais pas mer, fer, cher)
    let muet = x !== avant;
    if (!muet && x.length >= 6) x = x.replace(/ent$/u, "e");                   // ils aiment : comme « aime »
    // les consonnes qui dépendent de la voyelle suivante, avant d’enlever le « e » muet (grâce, grasse)
    x = x.replace(/ç/g, "s").replace(/c(?=[eiyéèêë])/g, "s").replace(/ch(?=[rl])|ch$/g, "k").replace(/qu/g, "k").replace(/ph/g, "f").replace(/ss/g, "s")
      .replace(/gu(?=[eiyéèê])/g, "g").replace(/c(?!h)/g, "k")
      // les voyelles nasales, avant le « e » muet aussi : « main » en a une, « mine » non
      .replace(new RegExp(`(ain|ein|aim|ym|yn|in|im|un|um)${PAS_NASALE}`, "gu"), "IN")
      .replace(new RegExp(`(an|am|en|em)${PAS_NASALE}`, "gu"), "AN").replace(new RegExp(`(on|om)${PAS_NASALE}`, "gu"), "ON");
    if (!muet) {
      const y = x.replace(/([iuyé])e$/u, "$1");                                // vie, rue, joie
      const z = y === x && x.length > 3 ? x.replace(/e$/u, "") : y;
      muet = z !== x;
      x = z;
    }
    // « è », « ê », « ai », et le « e » devant deux consonnes ou une consonne finale (terre, mer) : le même son
    x = sansAccents(x.replace(/[èê]/g, "E").replace(/e(?=[bcdfghjklmnprstvxz]{2})|e(?=[bcdfgjklmnprstvz]$)/g, "E"))
      .replace(/^h/, "").replace(/eau|au/g, "o").replace(/ai|ei/g, "E").replace(/(.)\1/g, "$1");
    if (!muet && x.length > 2) x = x.replace(/[sxtdzpg]$/, "");                // consonne finale muette
    return x;
  };
  const jetons = (t) => (nombresEnMots(t.toLowerCase()).replace(/[’']/g, " ").match(/[\p{L}\p{N}]+/gu) || [])
    .map((m) => ({ m, k: m, s: cleSon(m), nu: sansAccents(m) }));
  const ecart = (a, b) => {   // distance d’édition entre deux mots courts
    let l = Array.from({ length: b.length + 1 }, (x, k) => k);
    for (let i = 1; i <= a.length; i++) {
      const n = [i];
      for (let j = 1; j <= b.length; j++) n[j] = Math.min(l[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1), l[j] + 1, n[j - 1] + 1);
      l = n;
    }
    return l[b.length];
  };
  // un nom propre (Melchisédek, Capernaüm) est rarement écrit comme dans la Bible : on accepte ce qui s’en approche
  const memeMot = (a, b) => a.k === b.k || a.s === b.s || (a.propre && a.s.length >= 4 && ecart(a.s, b.s) <= Math.floor(a.s.length / 4));
  function corrigerRecitation(attendu, dit, ref) {
    const mots = motsDe(attendu), A = [];
    mots.forEach((m, i) => {
      // nom propre : une majuscule en cours de phrase (après une ponctuation, c’est un début de ligne ou de phrase)
      const propre = i > 0 && /^[«“(]?\p{Lu}/u.test(m) && !/[.!?:;,»”]$/.test(mots[i - 1]);
      jetons(m).forEach((j) => A.push({ ...j, i, propre }));
    });
    let D = jetons(dit);
    // écrit au clavier sans aucun accent : les accents ne sont pas comptés (la dictée, elle, les met toujours)
    if (!/[àâäéèêëîïôöùûüç]/i.test(dit)) { A.forEach((x) => { x.k = x.nu; }); D.forEach((x) => { x.k = x.nu; }); }
    // la référence dite avant ou après le verset (« Jean 3:16 … Jean 3:16 ») n’est pas comptée
    const NOMBRE = /^(zero|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingts?|trente|quarante|cinquante|soixante|cents?|mille|premiere?|deuxieme|seconde?|troisieme)$/;
    const chiffre = (x) => NOMBRE.test(x.nu);
    const livre = jetons(ref).filter((x) => !chiffre(x)).map((x) => x.nu);
    const duLivre = (x) => livre.includes(x.nu);
    const refNumerotee = chiffre(jetons(ref)[0] || { nu: "" });   // « 1 Jean », « 2 Timothée »
    const deRef = (l, k) => chiffre(l[k]) || /^(chapitres?|versets?)$/.test(l[k].nu) || (/^(a|au|et)$/.test(l[k].nu) && k + 1 < l.length && chiffre(l[k + 1]));
    if (livre.length && !A.slice(0, 3).some(duLivre)) {
      const debut = D.slice(0, 3).findIndex(duLivre);
      if (debut >= 0 && debut <= (refNumerotee ? 1 : 0) && D.slice(0, debut).every(chiffre)) { let k = debut + 1; while (k < D.length && duLivre(D[k])) k += 1; while (k < D.length && deRef(D, k)) k += 1; D = D.slice(k); }
    }
    if (livre.length && !A.slice(-3).some(duLivre)) {
      let fin = -1;
      for (let k = D.length - 1; k >= Math.max(0, D.length - 12); k--) if (duLivre(D[k])) { fin = k; break; }
      if (fin >= 0 && D.slice(fin + 1).every((x, k) => duLivre(x) || deRef(D, fin + 1 + k))) {
        while (fin > 0 && duLivre(D[fin - 1])) fin -= 1;
        if (refNumerotee && fin > 0 && chiffre(D[fin - 1])) fin -= 1;
        D = D.slice(0, fin);
      }
    }
    const n = A.length, m = D.length, W = m + 1, c = new Uint16Array((n + 1) * W);
    for (let i = 0; i <= n; i++) c[i * W] = i;
    for (let j = 0; j <= m; j++) c[j] = j;
    for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) {
      c[i * W + j] = Math.min(c[(i - 1) * W + j - 1] + (memeMot(A[i - 1], D[j - 1]) ? 0 : 1), c[(i - 1) * W + j] + 1, c[i * W + j - 1] + 1);
    }
    const etat = mots.map(() => ({ ok: true, dit: [] })), enTrop = [];
    let i = n, j = m, justes = 0;
    while (i > 0 || j > 0) {
      if (i > 0 && j > 0 && memeMot(A[i - 1], D[j - 1]) && c[i * W + j] === c[(i - 1) * W + j - 1]) { justes += 1; i -= 1; j -= 1; }
      else if (i > 0 && j > 0 && c[i * W + j] === c[(i - 1) * W + j - 1] + 1) { const e = etat[A[i - 1].i]; e.ok = false; e.dit.unshift(D[j - 1].m); i -= 1; j -= 1; }
      else if (i > 0 && c[i * W + j] === c[(i - 1) * W + j] + 1) { etat[A[i - 1].i].ok = false; i -= 1; }
      else { enTrop.unshift(D[j - 1].m); j -= 1; }
    }
    // le compte se fait sur les mots affichés (« qu’il » est un mot, pas deux)
    const comptes = new Set(A.map((x) => x.i));
    return { mots, etat, enTrop, comptes: [...comptes], justes: [...comptes].filter((k) => etat[k].ok).length, total: comptes.size };
  }
  // ---------- trouver la référence : le site montre le verset, on dit d’où il vient ----------
  // « Jean 3:16 » se dit « Jean trois seize », « Jean chapitre 3 verset 16 », « première de Jean… » ; le téléphone écrit
  // parfois « 316 ». On ne garde que le rang du livre (1 Jean), son nom et les nombres, dans l’ordre.
  const NOMBRES_DITS = new Map(Array.from({ length: 201 }, (x, n) => [sansAccents(enLettres(n)).replace(/-/g, " ").replace(/ et /g, " "), n]).concat([["une", 1]]));
  const ORDINAUX_DITS = { premier: 1, premiere: 1, deuxieme: 2, second: 2, seconde: 2, troisieme: 3 };
  const MOTS_VIDES = new Set(["chapitre", "chapitres", "verset", "versets", "a", "au", "et", "epitre", "de", "du", "des", "aux", "selon", "evangile", "livre", "le", "la", "les", "l", "d", "saint", "jusqu", "puis"]);
  function lireReferenceDite(texte) {
    const mots = sansAccents(texte.toLowerCase()).replace(/[’']/g, " ").match(/[a-z]+|\d+/g) || [], suite = [];
    for (let k = 0; k < mots.length;) {
      if (/^\d+$/.test(mots[k])) { suite.push(Number(mots[k])); k += 1; continue; }
      if (ORDINAUX_DITS[mots[k]]) { suite.push(ORDINAUX_DITS[mots[k]]); k += 1; continue; }
      let pris = 0;
      for (let n = Math.min(5, mots.length - k); n >= 1 && !pris; n--) {   // « quatre vingt dix neuf » : le plus long d’abord
        const cle = mots.slice(k, k + n).filter((m) => m !== "et").join(" ");
        if (mots[k] !== "et" && NOMBRES_DITS.has(cle)) { suite.push(NOMBRES_DITS.get(cle)); pris = n; }
      }
      if (!pris && !MOTS_VIDES.has(mots[k])) suite.push(mots[k]);
      k += pris || 1;
    }
    const k = suite.findIndex((x) => typeof x === "string");
    if (k < 0) return { rang: 0, livre: "", nombres: suite };
    let fin = k;
    while (fin < suite.length && typeof suite[fin] === "string") fin += 1;
    return { rang: k > 0 && suite[k - 1] <= 3 ? suite[k - 1] : 0, livre: suite.slice(k, fin).join(" "), nombres: suite.slice(fin).filter((x) => typeof x === "number") };
  }
  function comparerReference(ref, dit) {
    const a = lireReferenceDite(ref), b = lireReferenceDite(dit);
    const memeLivre = !!b.livre && a.rang === b.rang
      && (cleSon(a.livre.split(" ")[0]) === cleSon(b.livre.split(" ")[0]) || ecart(a.livre, b.livre) <= Math.max(1, Math.floor(a.livre.length / 4)));
    let nb = b.nombres;
    if (nb.length === 1 && a.nombres.length >= 2 && String(nb[0]) === `${a.nombres[0]}${a.nombres[1]}`) nb = a.nombres.slice(0, 2);   // « 316 »
    if (a.nombres[0] === 1 && nb.length && nb[0] !== 1 && nb[0] === a.nombres[1]) nb = [1, ...nb];   // « Jude 24 » : un seul chapitre
    const chapitre = nb[0] === a.nombres[0], debut = chapitre && nb[1] === a.nombres[1];
    const tout = debut && a.nombres.length === nb.length && a.nombres.every((n, k) => n === nb[k]);
    if (memeLivre && tout) return { niveau: "parfait", titre: "Juste !", message: `C’est bien ${ref}.` };
    if (memeLivre && debut) return { niveau: "parfait", titre: "Juste !", message: `Le passage entier : ${ref}.` };
    if (memeLivre && chapitre) return { niveau: "presque", titre: "Presque", message: `Bon livre et bon chapitre, pas le bon verset : c’était ${ref}.` };
    if (memeLivre) return { niveau: "presque", titre: "Presque", message: `Bon livre, pas le bon chapitre : c’était ${ref}.` };
    return { niveau: "revoir", titre: "Pas cette fois", message: `C’était ${ref}.` };
  }
  // Deux listes qui ne se mélangent pas : « Ma liste » (#/versets/liste : les versets choisis soi-même, s = « perso ») et
  // « Des études » (#/versets/etudes : les versets clés pris dans les séries) ; chacune a ses révisions du jour.
  // #/versets tout court ouvre « Ma liste », sauf pour qui n’a encore que des versets d’études.
  function versetsPage(arg) {
    const appris0 = Object.values(versets.lire().appris);
    const etudes = arg === "etudes" || (arg !== "liste" && appris0.length > 0 && !appris0.some((x) => x.s === "perso"));
    const dansOnglet = (x) => (x.s === "perso") !== etudes;
    document.title = `${etudes ? "Versets des études" : "Ma liste de versets"} — Mémoriser les versets — Mission`;
    app.innerHTML = `
      ${tete({ photo: "prendre-vie-3", y: 45, gy: 45, etapes: [["Accueil", "#/"], ["Mon carnet", "#/carnet"], ["Versets"]], titre: "Mémoriser les versets",
        chapeau: "Lisez, cachez des mots, puis récitez à voix haute : le site vous corrige." })}
      <div class="page page-versets">
        <div class="vs-zone"></div>
      </div>`;
    const zone = app.querySelector(".vs-zone");
    let SH = [];
    let revue = null; // { liste, i, mode, trous, sus }
    // la liste personnelle d’Olivier (donnees/perso/versets-olivier.json) : tout est à revoir, cinq versets par jour,
    // ceux qu’il avait cochés d’abord ; un verset déjà dans la liste n’est pas touché. Elle est aussi dans son compte
    // (document « versets », ajoutée le 4 déc. 2026) : une application reliée la reçoit toute seule ; ceci sert aux autres.
    const importerPerso = (bouton) => {
      bouton.disabled = true;
      fetch("donnees/perso/versets-olivier.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }).then((l) => {
        let n = 0;
        let deplaces = 0;
        versets.maj((o) => {
          [...l.filter((v) => v.su), ...l.filter((v) => !v.su)].forEach((v) => {
            if (!v || typeof v.r !== "string" || typeof v.t !== "string") return;
            // déjà là : il n’est pas touché, sauf qu’un verset appris dans une étude rejoint « Ma liste »
            if (o.appris[v.r]) { if (o.appris[v.r].s !== "perso") { o.appris[v.r].s = "perso"; deplaces += 1; } return; }
            o.appris[v.r] = { r: v.r, t: v.t, s: "perso", b: v.su ? 3 : 2, p: ajouterJours(aujourdhui(), Math.floor(n / 5)) };
            n += 1;
          });
        });
        memoire.ecrire("mission.versets.perso", "1");
        bulle(n ? `${pluriel(n, "verset ajouté", "versets ajoutés")} : cinq à revoir par jour` : deplaces ? `${pluriel(deplaces, "verset rangé", "versets rangés")} dans votre liste` : "Ces versets sont déjà dans votre liste");
        liste();
      }).catch(() => { bouton.disabled = false; bulle("La liste ne se charge pas : vérifiez la connexion."); });
    };
    // la synchronisation du compte apporte des versets (ceux d’un autre appareil, ou la liste ajoutée au compte) :
    // la liste affichée se redessine ; une révision en cours n’est pas dérangée
    redessiner = () => { if (!revue) liste(); };
    const liste = () => {
      const o = versets.lire();
      const dusPartout = aRevoir(o);
      const dus = dusPartout.filter(dansOnglet);
      const ailleurs = dusPartout.length - dus.length;   // à revoir dans l’autre liste : affiché sur son onglet
      const tous = Object.values(o.appris).filter(dansOnglet).sort((a, b) => (a.p < b.p ? -1 : a.p > b.p ? 1 : a.r < b.r ? -1 : 1));
      const compteOnglet = (n) => (n ? ` <span class="grp-compte" aria-label="${n} à revoir aujourd’hui">${n}</span>` : "");
      const parSerie = new Map();
      SH.forEach((x) => {
        if (!parSerie.has(x.serie.id)) parSerie.set(x.serie.id, { s: x.serie, v: new Map() });
        const g = parSerie.get(x.serie.id);
        if (!g.v.has(x.r)) g.v.set(x.r, x);
      });
      const boites = (b) => `<span class="vs-boites" aria-label="Boîte ${b} sur 5">${[1, 2, 3, 4, 5].map((k) => `<span${k <= b ? ' class="plein"' : ""}></span>`).join("")}</span>`;
      const listeAppris = tous.length ? `<ul class="vs-liste">${tous.map((x) => `<li>
              <button type="button" class="vs-verset" data-vs-voir="${esc(x.r)}"><strong>${fr(x.r)}</strong><span>${fr(x.t)}</span></button>
              <span class="vs-etat">${boites(x.b)}<span>${x.p <= aujourdhui() ? "à revoir" : esc(quand(x.p))}</span></span>
              <button type="button" class="grp-lien" data-vs-retirer="${esc(x.r)}">Retirer</button>
            </li>`).join("")}</ul>` : "";
      zone.innerHTML = `
        <nav class="grp-onglets vs-onglets" aria-label="Les deux listes de versets">
          <a href="#/versets/liste"${etudes ? "" : ' aria-current="page"'}>Ma liste${compteOnglet(etudes ? ailleurs : dus.length)}</a>
          <a href="#/versets/etudes"${etudes ? ' aria-current="page"' : ""}>Des études${compteOnglet(etudes ? dus.length : ailleurs)}</a>
        </nav>
        <section class="vs-revoir">
          ${dus.length ? `<p class="vs-revoir-texte"><strong>${pluriel(dus.length, "verset", "versets")}</strong> à revoir aujourd’hui</p>
            <button type="button" class="doc principal grp-grand" data-vs="reviser">${icone.cartes}Réviser maintenant</button>`
            : tous.length ? `<p class="vs-revoir-texte">${icone.coche}Rien à revoir aujourd’hui. Prochaine révision : ${esc(quand(tous[0].p))}.</p>`
              : etudes ? `<p class="vs-revoir-texte">Choisissez un verset ci-dessous : il apparaîtra ici chaque jour où il faut le revoir.</p>`
                : `<p class="vs-revoir-texte">Ajoutez ci-dessous les versets que vous voulez savoir par cœur : ils apparaîtront ici chaque jour où il faut les revoir.</p>`}
        </section>
        ${etudes ? `${tous.length ? `<section class="vs-section" aria-labelledby="vs-miens">
          <h2 id="vs-miens" class="section-titre">Appris dans les études</h2>
          ${listeAppris}
        </section>` : ""}
        <section class="vs-section" aria-labelledby="vs-series">
          <h2 id="vs-series" class="section-titre">Les versets clés des séries</h2>
          <p class="grp-note">Un verset clé par étude, celui de son short.</p>
          ${[...parSerie.values()].map(({ s, v }) => `<details class="vs-serie">
              <summary><span>${fr(s.titre)}</span><span class="compte">${pluriel(v.size, "verset", "versets")}</span></summary>
              <ul>${[...v.values()].map((x) => `<li><span class="vs-cle"><strong>${fr(x.r)}</strong> ${fr(x.t)}</span>
                ${o.appris[x.r] ? `<span class="vs-deja">${icone.coche}Appris</span>` : `<button type="button" class="serie-outil" data-vs-apprendre="${esc(x.r)}">Apprendre</button>`}</li>`).join("")}</ul>
              <p><button type="button" class="doc" data-vs-tout="${s.id}">Apprendre ${v.size > 1 ? `les ${v.size} versets` : "le verset"}</button></p>
            </details>`).join("") || '<p class="grp-note">Chargement…</p>'}
        </section>` : `<section class="vs-section" aria-labelledby="vs-miens">
          <h2 id="vs-miens" class="section-titre">Ma liste</h2>
          <form class="vs-ajout" autocomplete="off">
            <label for="vs-ref">Ajouter un verset</label>
            <div class="vs-ajout-ligne"><input id="vs-ref" name="ref" placeholder="Jean 3:16, Ps 23:1-3…" enterkeyhint="done"><button type="submit" class="doc principal">Ajouter</button></div>
            <p class="grp-note vs-ajout-etat" role="status"></p>
          </form>
          ${listeAppris || '<p class="grp-note">Les versets clés des séries sont à part, dans l’onglet « Des études ».</p>'}
        </section>`}`;
      const ajout = zone.querySelector(".vs-ajout");
      if (ajout) ajout.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const etat = zone.querySelector(".vs-ajout-etat");
        // « ma liste », écrit ici, importe la liste personnelle d’Olivier même sans compte connecté sur ce téléphone
        if (/^(ma|mes) (liste|versets)$/.test(sansAccents(ev.target.ref.value).toLowerCase().replace(/\s+/g, " ").trim())) { importerPerso(ev.target.querySelector("button")); return; }
        const brut = Bible.lireReference(ev.target.ref.value);
        if (!brut) { etat.textContent = "Référence non reconnue : écrivez par exemple « Jean 3:16 » ou « Psaume 23:1-3 »."; return; }
        try {
          const x = await Bible.texte(brut);
          if (x.versets > 8) { etat.textContent = `${x.titre} : ${x.versets} versets, c’est beaucoup. Choisissez-en au plus 8.`; return; }
          apprendre(x.titre, x.texte, "perso");
          bulle(`${x.titre} ajouté`);
          liste();
        } catch (e) {
          etat.textContent = "Ce passage ne s’affiche pas (pas de connexion, ou référence inexistante).";
        }
      });
    };
    const texteSelon = () => {
      const x = revue.liste[revue.i];
      const mots = motsDe(x.t);
      if (revue.mode === "lettres") return `<p class="vs-lettres">${esc(premieresLettres(x.t))}</p><p class="grp-note">Touchez le texte pour voir le verset.</p>`;
      if (revue.mode === "reference") return `<div class="vs-oral">
        <p class="vs-lire">${fr(x.t)}</p>
        <p class="vs-reciter">D’où vient ce passage ? Dites la référence, ou écrivez-la.</p>
        ${Reco ? `<p><button type="button" class="doc principal vs-micro" data-vs="micro" aria-pressed="false">${icone.micro}<span>Dire la référence</span></button></p>` : ""}
        <p class="vs-oral-direct" role="status"></p>
        <div class="vs-ajout-ligne"><input class="vs-ref-saisie" aria-label="La référence" placeholder="Jean 3:16" enterkeyhint="done" autocomplete="off"><button type="button" class="doc" data-vs="verifier-ref">Vérifier</button></div>
        <div class="vs-correction" hidden></div>
      </div>`;
      if (revue.mode === "reciter") return `<div class="vs-oral">
        <p class="vs-reciter">Dites le verset de mémoire : le site écoute, puis corrige mot à mot.</p>
        ${Reco ? `<p><button type="button" class="doc principal vs-micro" data-vs="micro" aria-pressed="false">${icone.micro}<span>Réciter à voix haute</span></button></p>` : ""}
        <p class="vs-oral-direct" role="status"></p>
        <details class="vs-clavier"${Reco ? "" : " open"}><summary>${Reco ? "Ou dicter au clavier, ou écrire" : "Dicter au clavier, ou écrire"}</summary>
          <textarea class="vs-saisie" rows="3" aria-label="Le verset, de mémoire" placeholder="Touchez le micro du clavier et dites le verset, ou écrivez-le."></textarea>
          <p><button type="button" class="doc" data-vs="corriger">Corriger</button></p>
        </details>
        <div class="vs-correction" hidden></div>
        <p class="grp-note">${compte.lire() ? "La reconnaissance vocale est celle du téléphone. Compte connecté : le texte entendu est envoyé au coach (Claude) pour avis ; aucun son n’est envoyé."
          : "La reconnaissance vocale est celle du téléphone : le site n’enregistre rien et ne reçoit rien."}</p>
      </div>`;
      if (revue.mode === "trous") {
        const part = [0.35, 0.6, 1][revue.niveau];
        return `<p class="vs-trous">${mots.map((m, k) => {
          const cache = ((k * 7 + 3) % 10) / 10 < part && /[\p{L}\p{N}]{2,}/u.test(m);
          return cache ? `<button type="button" class="vs-trou" data-mot="${esc(m)}" aria-label="Mot caché : toucher pour le voir">${"_".repeat(Math.min(10, m.length))}</button>` : esc(m);
        }).join(" ")}</p>
        <p><button type="button" class="grp-lien" data-vs="plus-de-trous">${revue.niveau < 2 ? "Cacher plus de mots" : "Remettre quelques mots"}</button></p>`;
      }
      return `<p class="vs-lire">${fr(x.t)}</p>`;
    };
    // --- réciter à voix haute : reconnaissance vocale du téléphone (fr-FR), puis correction mot à mot
    const Reco = window.SpeechRecognition || window.webkitSpeechRecognition;
    let oral = null;
    const arreterOral = () => { if (oral) { const r = oral; oral = null; try { r.abort(); } catch (e) { /* déjà arrêtée */ } } };
    const etatMicro = (actif) => {
      const b = zone.querySelector('[data-vs="micro"]');
      if (!b) return;
      b.setAttribute("aria-pressed", String(actif));
      b.querySelector("span").textContent = actif ? "J’ai fini" : revue && revue.mode === "reference" ? "Dire la référence" : "Réciter à voix haute";
    };
    const versClavier = (message) => {
      const d = zone.querySelector(".vs-clavier"), e = zone.querySelector(".vs-oral-direct");
      if (d) d.open = true;
      if (e) e.textContent = message;
    };
    // r : le résultat de corrigerRecitation ; coach : le bloc du coach (attente, puis avis), s’il y en a un
    const afficherCorrection = (r, dit, coach) => {
      const boite = zone.querySelector(".vs-correction");
      if (!boite) return;
      const justes = r.comptes.filter((k) => r.etat[k].ok).length;
      const pc = r.total ? Math.round((100 * justes) / r.total) : 0;
      const parfait = justes === r.total && !r.enTrop.length;
      boite.hidden = false;
      boite.innerHTML = `
        <p class="vs-note" data-niveau="${parfait ? "parfait" : pc >= 90 ? "presque" : "revoir"}"><strong>${parfait ? "Parfait, mot pour mot !" : `${pc} %`}</strong>
          ${parfait ? "" : `<span>${justes} ${justes > 1 ? "mots justes" : "mot juste"} sur ${r.total}</span>`}</p>
        <p class="vs-corrige">${r.mots.map((m, k) => {
          const e = r.etat[k];
          return e.entendu ? `<span class="vs-entendu">${esc(m)}<small>entendu : ${esc(e.dit.join(" "))}</small></span>`
            : e.ok ? esc(m) : e.dit.length ? `<span class="vs-faux">${esc(m)}<small>dit : ${esc(e.dit.join(" "))}</small></span>` : `<span class="vs-manque">${esc(m)}</span>`;
        }).join(" ")}</p>
        ${justes === r.total ? "" : '<p class="grp-note">En rouge souligné : mot oublié. En rouge avec « dit » : un autre mot à la place.</p>'}
        ${r.enTrop.length ? `<p class="grp-note">En trop : « ${esc(r.enTrop.join(" "))} »</p>` : ""}
        <p class="grp-note">Entendu : « ${esc(dit)} »</p>
        ${coach || ""}`;
      const su = zone.querySelector('[data-vs="su"]');
      if (su) su.classList.toggle("conseille", parfait || pc >= 95);
    };
    // Le coach, pour le compte connecté seulement (fonction « journee », action « reciter ») : Claude relit les écarts —
    // mot mal écrit par le téléphone, ou vraie faute ? — puis dit ce qui manque et comment le retenir. Sans compte,
    // sans réseau ou sans réponse, la correction mot à mot reste telle quelle.
    let tourCoach = 0;
    const demanderCoach = (x, dit, r) => {
      const ecarts = [];
      r.mots.forEach((m, k) => { if (!r.etat[k].ok) ecarts.push({ k, mot: m.replace(/^[«“(]+|[.,;:!?»”)]+$/g, ""), dit: r.etat[k].dit.join(" ") }); });
      if (!compte.lire() || navigator.onLine === false || (!ecarts.length && !r.enTrop.length)) return;
      const tour = (tourCoach += 1);
      const encore = () => tour === tourCoach && revue && revue.liste[revue.i] === x && zone.querySelector(".vs-correction");
      afficherCorrection(r, dit, '<p class="vs-coach" role="status"><em>Le coach relit ta récitation…</em></p>');
      fonctionJournee({ action: "reciter", ref: x.r, attendu: x.t, dit, ecarts: ecarts.map((e) => ({ mot: e.mot, dit: e.dit })), enTrop: r.enTrop.join(" ") })
        .then((d) => {
          if (!encore()) return;
          (Array.isArray(d.transcription) ? d.transcription : []).map((n) => ecarts[n - 1]).filter(Boolean)
            .forEach((e) => { r.etat[e.k].ok = true; r.etat[e.k].entendu = true; });
          afficherCorrection(r, dit, d.bilan || d.astuce
            ? `<div class="vs-coach"><p><strong>Coach</strong> ${esc(d.bilan || "")}</p>${d.astuce ? `<p class="vs-astuce">${esc(d.astuce)}</p>` : ""}</div>` : "");
        })
        .catch(() => { if (encore()) afficherCorrection(r, dit, ""); });
    };
    const montrerCorrection = (dit) => {
      const x = revue && revue.liste[revue.i];
      if (!x || !zone.querySelector(".vs-correction")) return;
      const r = corrigerRecitation(x.t, dit, x.r);
      tourCoach += 1;
      afficherCorrection(r, dit, "");
      zone.querySelector(".vs-correction").scrollIntoView({ block: "nearest", behavior: mouvementReduit() ? "auto" : "smooth" });
      demanderCoach(x, dit, r);
    };
    const verifierReference = (dit) => {
      const x = revue && revue.liste[revue.i], boite = zone.querySelector(".vs-correction");
      if (!x || !boite) return;
      const v = comparerReference(x.r, dit);
      revue.refVue = true;
      const h = zone.querySelector(".vs-ref");
      if (h) h.innerHTML = fr(x.r);
      boite.hidden = false;
      boite.innerHTML = `<p class="vs-note" data-niveau="${v.niveau}"><strong>${v.titre}</strong><span>${esc(v.message)}</span></p><p class="grp-note">Entendu : « ${esc(dit)} »</p>`;
      const su = zone.querySelector('[data-vs="su"]');
      if (su) su.classList.toggle("conseille", v.niveau === "parfait");
      boite.scrollIntoView({ block: "nearest", behavior: mouvementReduit() ? "auto" : "smooth" });
    };
    const reciterOral = () => {
      if (oral) { oral.stop(); return; }   // second toucher : « J’ai fini »
      arreterParole();
      const direct = zone.querySelector(".vs-oral-direct"), boite = zone.querySelector(".vs-correction");
      let r;
      try { r = new Reco(); } catch (e) { versClavier("La reconnaissance vocale n’est pas disponible ici : dictez avec le micro du clavier."); return; }
      r.lang = "fr-FR";
      r.interimResults = true;
      r.continuous = true;   // on peut hésiter : l’écoute ne s’arrête pas au premier silence
      let texte = "", erreur = "", silence = 0;
      r.onresult = (ev) => {
        // Chrome sur Android répète parfois tout le début dans chaque résultat : on ne le garde qu’une fois
        let tout = "";
        for (const x of ev.results) {
          const t = x[0].transcript.trim();
          if (!t) continue;
          tout = tout && t.toLowerCase().startsWith(tout.toLowerCase()) ? t : tout ? `${tout} ${t}` : t;
        }
        texte = tout;
        if (direct) direct.textContent = texte;
        clearTimeout(silence);
        silence = setTimeout(() => { if (oral === r) r.stop(); }, revue && revue.mode === "reference" ? 2500 : 6000);   // plus rien depuis 6 s : c’est fini
      };
      r.onerror = (ev) => { erreur = ev.error || "erreur"; };
      r.onend = () => {
        clearTimeout(silence);
        if (oral !== r) return;   // arrêtée parce qu’on a changé de carte
        oral = null;
        etatMicro(false);
        if (texte) { if (direct) direct.textContent = ""; (revue && revue.mode === "reference" ? verifierReference : montrerCorrection)(texte); return; }
        if (/not-allowed|audio-capture/.test(erreur)) versClavier("Le micro n’est pas autorisé pour ce site. Autorisez-le, ou dictez avec le micro du clavier ci-dessous.");
        else if (/network/.test(erreur)) versClavier("La reconnaissance vocale a besoin du réseau. Sans réseau, écrivez le verset ci-dessous.");
        else if (erreur && erreur !== "no-speech" && erreur !== "aborted") versClavier("La reconnaissance vocale n’est pas disponible ici : dictez avec le micro du clavier ci-dessous.");
        else if (direct) direct.textContent = "Je n’ai rien entendu. Touchez le bouton, puis dites le verset.";
      };
      try { r.start(); } catch (e) { versClavier("La reconnaissance vocale n’a pas démarré : dictez avec le micro du clavier ci-dessous."); return; }
      oral = r;
      etatMicro(true);
      if (direct) direct.textContent = "Je vous écoute…";
      if (boite) boite.hidden = true;
      window.addEventListener("hashchange", arreterOral, { once: true });
    };
    const carte = () => {
      arreterOral();
      tourCoach += 1;   // un avis du coach encore en route ne s’affichera pas sur une autre carte
      const x = revue.liste[revue.i];
      if (!x) {
        zone.innerHTML = `<section class="vs-fini"><h2 class="debut-question">${icone.coche}Fini pour aujourd’hui</h2>
          <p>${pluriel(revue.sus, "verset su", "versets sus")} sur ${revue.liste.length}. Les autres reviendront demain.</p>
          <p><button type="button" class="doc principal" data-vs="liste">Revenir à mes versets</button></p></section>`;
        revue = null;
        return;
      }
      zone.innerHTML = `<section class="vs-carte" aria-live="polite">
        <p class="vs-compte">${revue.seul ? "Entraînement" : `Verset ${revue.i + 1} sur ${revue.liste.length}`} · boîte ${x.b} sur 5</p>
        <h2 class="vs-ref">${revue.mode === "reference" && !revue.refVue ? "Quel passage ?" : fr(x.r)}</h2>
        <div class="vs-modes" role="group" aria-label="Façon de s’entraîner">${[["lire", "Lire"], ["lettres", "Premières lettres"], ["trous", "Mots cachés"], ["reciter", "Réciter"], ["reference", "Trouver la référence"]]
          .map(([id, nom]) => `<button type="button" data-vs-mode="${id}" aria-pressed="${revue.mode === id}">${nom}</button>`).join("")}</div>
        <div class="vs-texte" data-vs="montrer">${texteSelon()}</div>
        <div class="vs-boutons">
          ${synthese ? `<button type="button" class="doc" data-vs="ecouter">${icone.ecouter}Écouter</button>` : ""}
          <button type="button" class="doc" data-vs="revoir">À revoir</button>
          <button type="button" class="doc principal" data-vs="su">${icone.coche}Je le savais</button>
        </div>
        <p><button type="button" class="grp-lien" data-vs="liste">Arrêter</button></p>
      </section>`;
    };
    const reviser = (liste2, seul) => {
      const garde = memoire.lire("mission.versets.mode", "lire");
      revue = { liste: liste2, i: 0, mode: ["lire", "lettres", "trous", "reciter", "reference"].includes(garde) ? garde : "lire", niveau: 0, sus: 0, seul, refVue: false };
      carte();
      zone.scrollIntoView({ block: "start" });
    };
    zone.addEventListener("click", (ev) => {
      const t = ev.target;
      if (t.closest(".vs-trou")) { const b = t.closest(".vs-trou"); b.replaceWith(document.createTextNode(b.dataset.mot)); return; }
      const m = t.closest("[data-vs-mode]");
      if (m && revue) { revue.mode = m.dataset.vsMode; revue.refVue = false; memoire.ecrire("mission.versets.mode", revue.mode); carte(); return; }
      const ap = t.closest("[data-vs-apprendre]");
      if (ap) {
        const x = SH.find((y) => y.r === ap.dataset.vsApprendre);
        if (x) { apprendre(x.r, x.t, x.serie.id); ap.outerHTML = `<span class="vs-deja">${icone.coche}Appris</span>`; bulle(`${insecables(x.r)} : à revoir dès aujourd’hui`); }
        return;
      }
      const tout = t.closest("[data-vs-tout]");
      if (tout) {
        let n = 0;
        SH.filter((x) => x.serie.id === tout.dataset.vsTout).forEach((x) => { if (apprendre(x.r, x.t, x.serie.id)) n += 1; });
        bulle(n ? `${pluriel(n, "verset ajouté", "versets ajoutés")}` : "Ces versets sont déjà dans votre liste");
        liste();
        return;
      }
      const ret = t.closest("[data-vs-retirer]");
      if (ret) { versets.maj((o) => { delete o.appris[ret.dataset.vsRetirer]; }); liste(); return; }
      const voir = t.closest("[data-vs-voir]");
      if (voir) { const x = versets.lire().appris[voir.dataset.vsVoir]; if (x) reviser([x], true); return; }
      const a = t.closest("[data-vs]");
      if (!a) return;
      const quoi = a.dataset.vs;
      if (quoi === "reviser") { const l = aRevoir(versets.lire()).filter(dansOnglet); if (l.length) reviser(l, false); return; }
      if (quoi === "liste") { arreterParole(); arreterOral(); revue = null; liste(); return; }
      if (!revue) return;
      const x = revue.liste[revue.i];
      if (quoi === "montrer" && revue.mode === "lettres") { a.innerHTML = `<p class="vs-lire">${fr(x.t)}</p>`; return; }
      if (quoi === "plus-de-trous") { revue.niveau = (revue.niveau + 1) % 3; carte(); return; }
      if (quoi === "ecouter") { arreterOral(); etatMicro(false); parler(revue.mode === "reference" && !revue.refVue ? x.t : `${pourOreille(x.r)}. ${x.t}`); return; }
      if (quoi === "verifier-ref") {
        const saisie = zone.querySelector(".vs-ref-saisie");
        if (saisie && saisie.value.trim()) verifierReference(saisie.value.trim());
        else bulle("Dites ou écrivez d’abord la référence.");
        return;
      }
      if (quoi === "micro") { reciterOral(); return; }
      if (quoi === "corriger") {
        const saisie = zone.querySelector(".vs-saisie");
        if (saisie && saisie.value.trim()) montrerCorrection(saisie.value.trim());
        else bulle("Dictez ou écrivez d’abord le verset.");
        return;
      }
      if (quoi === "su" || quoi === "revoir") {
        arreterParole();
        versets.maj((o) => {
          const y = o.appris[x.r];
          if (!y) return;
          y.b = quoi === "su" ? Math.min(5, y.b + 1) : 1;
          y.v = aujourdhui(); // révisé ce jour-là (pour « Ma journée »)
          y.p = ajouterJours(aujourdhui(), quoi === "su" ? INTERVALLES[y.b] : 1);
        });
        if (quoi === "su") revue.sus += 1;
        if (revue.seul) { bulle(quoi === "su" ? "Bien ! Il reviendra plus tard." : "Il reviendra demain."); revue = null; liste(); return; }
        revue.i += 1;
        revue.niveau = 0;
        revue.refVue = false;   // la façon de s’entraîner, elle, reste celle qu’on a choisie
        carte();
      }
    });
    // le texte de la Bible du site est parfois corrigé (une coquille, une majuscule) : un verset déjà appris reprend sa version
    // corrigée ; celui qu’on a appris dans une autre traduction garde la sienne. Une fois par version du texte.
    const corrigerTextes = async () => {
      if (!Bible.version || memoire.lire("mission.versets.texte", "") === Bible.version) return;
      const lettres = (x) => sansAccents(x).toLowerCase().match(/[a-z]+/g) || [];
      const neufs = new Map();
      for (const x of Object.values(versets.lire().appris)) {
        const brut = Bible.lireReference(x.r);
        let y = null;
        try { y = brut && (await Bible.texte(brut)); } catch (e) { return; }   // pas de réseau, et la Bible pas encore gardée : une autre fois
        if (!y) continue;
        const [a, b] = [lettres(x.t), lettres(y.texte)];
        if (a.length !== b.length || a.filter((m, i) => m !== b[i]).length > 1) continue;
        // les vers gardent leurs retours à la ligne : seuls les mots changent
        const mots = y.texte.split(/\s+/);
        const t = x.t.trim().split(/\s+/).length === mots.length ? x.t.trim().replace(/\S+/g, () => mots.shift()) : y.texte;
        if (t !== x.t) neufs.set(x.r, t);
      }
      if (neufs.size) versets.maj((o) => neufs.forEach((t, r) => { if (o.appris[r]) o.appris[r].t = t; }));
      memoire.ecrire("mission.versets.texte", Bible.version);
      if (neufs.size && !revue && zone.isConnected) liste();
    };
    liste();
    chargerShorts().then((tous) => { SH = tous; if (!revue) liste(); }).catch(() => {});
    setTimeout(() => { corrigerTextes().catch(() => {}); }, 1500);
    return true;
  }

  // ---------- journal de prière (#/priere) : les requêtes, les promesses de Dieu et ses réponses ----------
  // Sur le modèle de la formation FAST (« Commencer un journal de prière ») : une fiche par requête, avec sa date,
  // une promesse de la Bible, les jours où l’on a prié et ce que Dieu fait, noté au fur et à mesure ; un signet pour
  // reprendre la prière là où on l’a laissée ; les requêtes urgentes, chaque jour ; les prières exaucées gardées à part.
  // Tout reste sur l’appareil (mission.priere) et marche sans connexion : rien n’est envoyé.
  const PROMESSES = [ // texte de la Bible du site (Segond 1910), gardé ici pour être lisible hors ligne
    ["Inquiétude", "Philippiens 4:6-7", "Ne vous inquiétez de rien; mais en toute chose faites connaître vos besoins à Dieu par des prières et des supplications, avec des actions de grâces. Et la paix de Dieu, qui surpasse toute intelligence, gardera vos cœurs et vos pensées en Jésus-Christ."],
    ["Demander", "Matthieu 7:7", "Demandez, et l’on vous donnera; cherchez, et vous trouverez; frappez, et l’on vous ouvrira."],
    ["Détresse", "Psaume 50:15", "Et invoque-moi au jour de la détresse; Je te délivrerai, et tu me glorifieras."],
    ["Réponse", "Jérémie 33:3", "Invoque-moi, et je te répondrai; Je t’annoncerai de grandes choses, des choses cachées, Que tu ne connais pas."],
    ["Soucis", "1 Pierre 5:7", "et déchargez-vous sur lui de tous vos soucis, car lui-même prend soin de vous."],
    ["Peur", "Ésaïe 41:10", "Ne crains rien, car je suis avec toi; Ne promène pas des regards inquiets, car je suis ton Dieu; Je te fortifie, je viens à ton secours, Je te soutiens de ma droite triomphante."],
    ["Confiance", "Psaume 37:5", "Recommande ton sort à l’Éternel, Mets en lui ta confiance, et il agira."],
    ["Besoins", "Philippiens 4:19", "Et mon Dieu pourvoira à tous vos besoins selon sa richesse, avec gloire, en Jésus-Christ."],
    ["Sagesse", "Jacques 1:5", "Si quelqu’un d’entre vous manque de sagesse, qu’il la demande à Dieu, qui donne à tous simplement et sans reproche, et elle lui sera donnée."],
    ["Pardon", "1 Jean 1:9", "Si nous confessons nos péchés, il est fidèle et juste pour nous les pardonner, et pour nous purifier de toute iniquité."],
    ["Volonté de Dieu", "1 Jean 5:14", "Nous avons auprès de lui cette assurance, que si nous demandons quelque chose selon sa volonté, il nous écoute."],
    ["Foi", "Marc 11:24", "C’est pourquoi je vous dis: Tout ce que vous demanderez en priant, croyez que vous l’avez reçu, et vous le verrez s’accomplir."],
  ];
  const journal = {
    lire() {
      const o = lireJson("mission.priere", {}, (v) => typeof v === "object" && !Array.isArray(v));
      return {
        requetes: Array.isArray(o.requetes) ? o.requetes.filter((r) => r && typeof r.id === "string" && typeof r.texte === "string" && r.texte) : [],
        signet: typeof o.signet === "string" ? o.signet : "",
      };
    },
    maj(f) { const o = this.lire(); f(o); memoire.ecrire("mission.priere", JSON.stringify(o)); return o; },
  };
  const requeteDe = (o, id) => o.requetes.find((r) => r.id === id);
  const enPriere = (o) => o.requetes.filter((r) => !r.exaucee);
  const exaucees = (o) => o.requetes.filter((r) => r.exaucee).sort((a, b) => (a.exaucee < b.exaucee ? 1 : a.exaucee > b.exaucee ? -1 : 0));
  const prieesDe = (r) => (Array.isArray(r.prieres) ? r.prieres.filter((d) => typeof d === "string") : []);
  const notesDe = (r) => (Array.isArray(r.notes) ? r.notes.filter((n) => n && typeof n.t === "string" && n.t) : []);
  const prieeAujourdhui = (r) => prieesDe(r).includes(aujourdhui());
  const jourDe = (iso) => { const [a, m, j] = String(iso).split("-").map(Number); return new Date(a, m - 1, j); };
  const joursEntre = (a, b) => Math.round((jourDe(b) - jourDe(a)) / 86400000);
  const dateCourte = (iso) => {
    const d = jourDe(iso);
    if (Number.isNaN(d.getTime())) return "";
    return premier(d.toLocaleDateString("fr-FR", d.getFullYear() === new Date().getFullYear()
      ? { day: "numeric", month: "long" } : { day: "numeric", month: "long", year: "numeric" }));
  };
  const ilYa = (iso) => {
    const n = joursEntre(iso, aujourdhui());
    return n <= 0 ? "aujourd’hui" : n === 1 ? "hier" : n < 7 ? `il y a ${n} jours` : `le ${dateCourte(iso)}`;
  };
  // les jours où l’on a prié, en une phrase : « le 25, 27 et 28 novembre, le 2 décembre »
  function phraseJours(dates) {
    const groupes = [];
    [...new Set(dates)].sort().forEach((iso) => {
      const d = jourDe(iso);
      const cle = `${d.getFullYear()}-${d.getMonth()}`;
      let g = groupes[groupes.length - 1];
      if (!g || g.cle !== cle) { g = { cle, d, jours: [] }; groupes.push(g); }
      g.jours.push(d.getDate() === 1 ? "1er" : String(d.getDate()));
    });
    return groupes.map((g) => {
      const mois = g.d.toLocaleDateString("fr-FR", g.d.getFullYear() === new Date().getFullYear() ? { month: "long" } : { month: "long", year: "numeric" });
      const j = g.jours.length > 1 ? `${g.jours.slice(0, -1).join(", ")} et ${g.jours[g.jours.length - 1]}` : g.jours[0];
      return `le ${j} ${mois}`;
    }).join(", ");
  }
  // sur la fiche : chaque jour de prière s’inscrit (« J’ai prié », ou « Amen » dans Prier maintenant)
  const blocJours = (r) => {
    const j = prieesDe(r);
    if (!j.length) return r.exaucee ? "" : '<p class="jp-jours jp-jours-vide">Touchez « J’ai prié » : la date s’inscrit ici, chaque jour où vous priez.</p>';
    return j.length <= 12
      ? `<p class="jp-jours">${icone.coche}<span>Priée ${phraseJours(j)}</span></p>`
      : `<details class="jp-jours"><summary>${icone.coche}<span>Priée ${j.length} fois, du ${dateCourte(j[0])} au ${dateCourte(j[j.length - 1])}</span></summary>
          <p>${phraseJours(j)}</p></details>`;
  };
  // dans « Modifier » : les jours notés, un à retirer, une date oubliée à ajouter
  const listeJours = (r) => {
    const j = prieesDe(r);
    return j.length
      ? `<ul class="jp-dates-liste">${[...j].reverse().map((d) => `<li><span>${dateCourte(d)}</span><button type="button" class="jp-date-x" data-jp-date-x="${d}"
          aria-label="Retirer le ${dateCourte(d)}">${icone.fermer}</button></li>`).join("")}</ul>`
      : '<p class="grp-note">Aucun jour noté pour l’instant.</p>';
  };
  const editeurJours = (r) => `<fieldset class="grp-champ jp-dates" data-jp-dates>
      <legend>Les jours où j’ai prié <small>une date oubliée s’ajoute ici</small></legend>
      ${listeJours(r)}
      <div class="jp-date-ajout"><input type="date" name="jour" max="${aujourdhui()}" value="${aujourdhui()}" aria-label="Jour de prière à ajouter">
        <button type="button" class="doc" data-jp="ajouter-jour">Ajouter ce jour</button></div>
    </fieldset>`;
  const nouvelleRequete = (v) => ({
    id: `r${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, date: aujourdhui(), texte: v.texte, pour: v.pour || "",
    promesse: v.promesse || "", promesseTexte: v.promesseTexte || "", promesseLibre: !!v.promesseLibre, urgente: !!v.urgente, prieres: [], notes: [], exaucee: "", reponse: "",
  });
  // la promesse du jour, en tête du journal
  const promesseDuJour = () => {
    const d = new Date();
    return PROMESSES[Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 86400000) % PROMESSES.length];
  };
  // la promesse tapée : une simple référence (son texte est pris dans la liste ou dans la Bible du site), ou un texte
  // libre — le verset recopié, plusieurs versets, ce qu'on veut y ajouter — gardé tel quel (promesseLibre)
  const PROMESSE_MAX = 1500;
  async function textePromesse(valeur) {
    const net = String(valeur || "").trim();
    if (!net) return { promesse: "", promesseTexte: "", promesseLibre: false };
    const connue = PROMESSES.find((p) => norm(p[1]).replace(/\s/g, "") === norm(net).replace(/\s/g, ""));
    if (connue) return { promesse: connue[1], promesseTexte: connue[2], promesseLibre: false };
    const brut = window.Bible && Bible.lireReference(net);
    // sans la Bible du site, une courte ligne avec un chiffre passe pour une référence (son texte viendra plus tard)
    const commeRef = !window.Bible && net.length <= 40 && /\d/.test(net) && !net.includes("\n");
    if (!brut && !commeRef) return { promesse: "", promesseTexte: net.slice(0, PROMESSE_MAX), promesseLibre: true };
    if (!brut) return { promesse: net, promesseTexte: "", promesseLibre: false };
    try {
      const x = await Promise.race([Bible.texte(brut), new Promise((ok, non) => setTimeout(() => non(new Error("lent")), 4000))]);
      return { promesse: x.titre, promesseTexte: x.versets > 12 ? "" : x.texte, promesseLibre: false };
    } catch (e) {
      return { promesse: net, promesseTexte: "", promesseLibre: false };
    }
  }
  // dans un texte libre, les références (« Jean 6:47 ») deviennent des liens vers le verset
  const lierReferences = (h) => (window.Bible ? h.replace(/((?:[1-3]\s?)?[A-ZÉÈÊÔ][a-zà-ÿœ]+(?:\s(?:des|de|du)\s[A-ZÉ][a-zà-ÿ]+)?)\s?(\d{1,3})[:.,]\s?(\d{1,3})(?:\s?[-–]\s?\d{1,3})?/g,
    (m) => (Bible.lireReference(m) ? `<a href="#/chercher/${encodeURIComponent(m)}">${m}</a>` : m)) : h);
  const valeurPromesse = (r) => (r.promesseLibre ? r.promesseTexte || "" : r.promesse || "");
  // une promesse notée sans connexion (sa référence seulement) : son texte est ajouté dès que la Bible répond
  const promessesEssayees = new Set();
  function completerPromesses(page) {
    if (!navigator.onLine) return;
    journal.lire().requetes.filter((r) => r.promesse && !r.promesseTexte && !r.promesseLibre && !promessesEssayees.has(r.id)).forEach((r) => {
      promessesEssayees.add(r.id);
      textePromesse(r.promesse).then((v) => {
        if (!v.promesseTexte) return;
        journal.maj((o) => { const x = requeteDe(o, r.id); if (x && !x.promesseTexte) Object.assign(x, v); });
        const p = page.querySelector(`.jp-fiche[data-id="${CSS.escape(r.id)}"] .jp-verset`);
        if (p && p.isConnected) p.outerHTML = versetRequete({ ...r, ...v });
      });
    });
  }
  const versetRequete = (r) => (r.promesseLibre
    ? (r.promesseTexte ? `<p class="jp-verset jp-libre">${lierReferences(fr(r.promesseTexte))}</p>` : "")
    : r.promesse ? `<p class="jp-verset"><span class="jp-ref">${fr(r.promesse)}</span> ${r.promesseTexte
      ? fr(r.promesseTexte) : `<a href="#/chercher/${encodeURIComponent(r.promesse)}">Lire le verset</a>`}</p>` : "");
  function ficheRequete(r) {
    const notes = notesDe(r);
    const fait = prieeAujourdhui(r);
    const duree = r.exaucee ? joursEntre(r.date, r.exaucee) : 0;
    const infos = [
      r.pour ? `Pour ${esc(r.pour)}` : "",
      r.exaucee ? `demandée le ${dateCourte(r.date)}, exaucée le ${dateCourte(r.exaucee)}${duree > 0 ? ` (${pluriel(duree, "jour", "jours")} après)` : ""}`
        : `depuis le ${dateCourte(r.date)}`,
    ].filter(Boolean).join(" · ");
    return `<li class="jp-fiche${r.urgente && !r.exaucee ? " urgente" : ""}${r.exaucee ? " exaucee" : ""}" data-id="${esc(r.id)}">
      ${r.urgente && !r.exaucee ? '<span class="jp-badge">Chaque jour</span>' : ""}
      <p class="jp-texte">${fr(r.texte)}</p>
      <p class="jp-infos">${infos}</p>
      ${blocJours(r)}
      ${versetRequete(r)}
      ${r.exaucee && r.reponse ? `<p class="jp-reponse"><strong>La réponse de Dieu :</strong> ${fr(r.reponse)}</p>` : ""}
      ${notes.length ? `<details class="jp-notes"><summary>${notes.length === 1 ? "Ce que Dieu a fait : 1 note" : `Ce que Dieu a fait : ${notes.length} notes`}</summary>
        <ul>${notes.map((n) => `<li><span class="jp-date">${dateCourte(n.d)}</span> ${fr(n.t)}</li>`).join("")}</ul></details>` : ""}
      <div class="jp-actions">${r.exaucee
        ? `<button type="button" class="doc" data-jp="reprendre">Remettre en prière</button>
           <button type="button" class="doc jp-discret" data-jp="retirer">Retirer</button>`
        : `<button type="button" class="doc jp-priee${fait ? " fait" : ""}" data-jp="priee" aria-pressed="${fait}">${icone.coche}${fait ? "Priée aujourd’hui" : "J’ai prié"}</button>
           <button type="button" class="doc" data-jp="noter">Noter</button>
           <button type="button" class="doc" data-jp="exaucee">Exaucée</button>
           <button type="button" class="doc jp-discret" data-jp="modifier">Modifier</button>`}</div>
      <div class="jp-tiroir" hidden></div>
    </li>`;
  }
  const formulaireRequete = (r) => `<form class="jp-form grp-form" data-jp-form="${r.id ? "modifier" : "ajouter"}">
      <label class="grp-champ"><span>${r.id ? "La requête" : "Ma requête"}</span>
        <textarea name="texte" rows="${Math.min(10, Math.max(3, Math.ceil((r.texte || "").length / 36)))}" maxlength="1500" required placeholder="Que voulez-vous exactement que Dieu fasse ?">${esc(r.texte || "")}</textarea></label>
      <label class="grp-champ"><span>Pour qui ou pour quoi ? <small>une personne, un projet ; facultatif</small></span>
        <textarea name="pour" class="jp-pour-champ" rows="${Math.min(6, Math.max(1, Math.ceil((r.pour || "").length / 36)))}" maxlength="300" autocomplete="off" placeholder="Une personne, un projet…">${esc(r.pour || "")}</textarea></label>
      <label class="grp-champ"><span>Une promesse de la Bible <small>une référence, ou le verset en entier ; facultatif</small></span>
        <textarea name="promesse" class="jp-promesse-champ" rows="${Math.min(8, Math.max(2, Math.ceil(valeurPromesse(r).length / 36)))}" maxlength="${PROMESSE_MAX}"
          autocomplete="off" placeholder="Philippiens 4:19, ou le verset recopié en entier, avec ce que vous voulez y ajouter">${esc(valeurPromesse(r))}</textarea></label>
      <div class="jp-idees" role="group" aria-label="Une promesse selon le besoin">${PROMESSES.map((p, k) =>
        `<button type="button" class="jp-idee" data-jp-idee="${k}" aria-label="${esc(`${p[0]} : ${p[1]}`)}">${p[0]}</button>`).join("")}</div>
      <p class="jp-apercu"${r.promesseTexte ? "" : " hidden"}>${r.promesseTexte ? fr(r.promesseTexte) : ""}</p>
      <label class="jp-case"><input type="checkbox" name="urgente"${r.urgente ? " checked" : ""}><span>Urgente : prier pour elle chaque jour</span></label>
      ${r.id ? editeurJours(r) : ""}
      <div class="grp-boutons">
        <button type="submit" class="doc principal">${r.id ? "Enregistrer" : "Ajouter au journal"}</button>
        ${r.id ? `<button type="button" class="doc" data-jp="fermer">Annuler</button>
          <button type="button" class="doc jp-discret" data-jp="retirer">Retirer du journal</button>` : ""}
      </div>
    </form>`;
  const tiroirs = {
    noter: () => `<form class="jp-form grp-form" data-jp-form="noter">
        <label class="grp-champ"><span>Ce que Dieu fait <small>daté d’aujourd’hui</small></span>
          <textarea name="t" rows="2" maxlength="500" required placeholder="Une réponse, même petite, un signe de son action…"></textarea></label>
        <div class="grp-boutons"><button type="submit" class="doc principal">Noter</button><button type="button" class="doc" data-jp="fermer">Annuler</button></div>
      </form>`,
    exaucee: () => `<form class="jp-form grp-form" data-jp-form="exaucee">
        <label class="grp-champ"><span>Comment Dieu a-t-il répondu ? <small>facultatif</small></span>
          <textarea name="t" rows="2" maxlength="500"></textarea></label>
        <div class="grp-boutons"><button type="submit" class="doc principal">C’est exaucé</button><button type="button" class="doc" data-jp="fermer">Annuler</button></div>
      </form>`,
  };
  // sauvegarde : un fichier texte lisible, avec à la fin les données pour « Restaurer » (sur ce téléphone ou un autre)
  const MARQUE_SAUVEGARDE = "----- sauvegarde du journal (à garder telle quelle) -----";
  function texteJournal(o) {
    const lignes = [`Journal de prière — ${dateLongue(aujourdhui())}`, ""];
    const fiche = (r) => {
      lignes.push(`• ${r.urgente && !r.exaucee ? "[Chaque jour] " : ""}${r.texte}`);
      lignes.push(`  ${r.pour ? `Pour ${r.pour} · ` : ""}demandée le ${dateCourte(r.date)}${r.exaucee ? ` · exaucée le ${dateCourte(r.exaucee)}` : ""}`);
      if (prieesDe(r).length) lignes.push(`  Priée ${phraseJours(prieesDe(r))}`);
      if (r.promesseLibre && r.promesseTexte) lignes.push(`  Promesse : ${r.promesseTexte.replace(/\n/g, "\n    ")}`);
      else if (r.promesse) lignes.push(`  Promesse : ${r.promesse}${r.promesseTexte ? ` — « ${r.promesseTexte} »` : ""}`);
      notesDe(r).forEach((x) => lignes.push(`  ${dateCourte(x.d)} : ${x.t}`));
      if (r.reponse) lignes.push(`  La réponse de Dieu : ${r.reponse}`);
      lignes.push("");
    };
    const actives = enPriere(o);
    if (actives.length) { lignes.push("EN PRIÈRE", ""); actives.forEach(fiche); }
    const faites = exaucees(o);
    if (faites.length) { lignes.push("PRIÈRES EXAUCÉES", ""); faites.forEach(fiche); }
    lignes.push(MARQUE_SAUVEGARDE, JSON.stringify({ v: 1, requetes: o.requetes, signet: o.signet }));
    return lignes.join("\n");
  }
  async function sauverJournal() {
    const o = journal.lire();
    if (!o.requetes.length) { bulle("Le journal est vide : rien à sauvegarder."); return; }
    const nom = `journal-de-priere-${aujourdhui()}.txt`;
    const fichier = new File([texteJournal(o)], nom, { type: "text/plain" });
    if (navigator.canShare && navigator.canShare({ files: [fichier] })) {
      try { await navigator.share({ files: [fichier], title: "Journal de prière" }); return; } catch (e) { if (e && e.name === "AbortError") return; }
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(fichier);
    a.download = nom;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    bulle("Sauvegarde enregistrée dans vos téléchargements");
  }
  async function restaurerJournal(fichier) {
    const t = await fichier.text().catch(() => "");
    const k = t.indexOf(MARQUE_SAUVEGARDE);
    let d = null;
    try { d = JSON.parse(t.slice(k + MARQUE_SAUVEGARDE.length).trim()); } catch (e) { d = null; }
    if (k < 0 || !d || !Array.isArray(d.requetes)) { bulle("Ce fichier n’est pas une sauvegarde du journal de prière."); return; }
    let n = 0;
    journal.maj((o) => {
      d.requetes.filter((r) => r && typeof r.id === "string" && typeof r.texte === "string" && r.texte).forEach((r) => {
        if (!requeteDe(o, r.id)) { o.requetes.push(r); n++; }
      });
      if (!o.signet && typeof d.signet === "string") o.signet = d.signet;
    });
    bulle(n ? `${pluriel(n, "requête retrouvée", "requêtes retrouvées")}` : "Rien de nouveau : tout est déjà dans le journal.");
  }

  function prierePage(arg) {
    if (arg === "prier") return tempsDePriere();
    const onglet = arg === "exaucees" ? "exaucees" : "requetes";
    const p = promesseDuJour();
    document.title = "Journal de prière — Mission";
    app.innerHTML = `
      ${tete({ photo: "fast-formation-de-base-2", y: 40, gy: 45, etapes: [["Accueil", "#/"], ["Journal de prière"]], titre: "Journal de prière",
        chapeau: "Vos requêtes, les promesses de Dieu et ses réponses. Tout reste sur cet appareil." })}
      <div class="page page-priere">
        <div class="outil-mise">
        <div class="outil-cote">
          <figure class="jp-promesse"><blockquote>${fr(p[2])}</blockquote><figcaption>${fr(p[1])}</figcaption></figure>
          <a class="doc principal grp-grand jp-prier" href="#/priere/prier" hidden>${icone.priere}Prier maintenant</a>
        </div>
        <div class="outil-principal">
        <nav class="grp-onglets" aria-label="Journal de prière">
          <a href="#/priere"${onglet === "requetes" ? ' aria-current="page"' : ""}>En prière <span class="grp-compte" data-compte="requetes"></span></a>
          <a href="#/priere/exaucees"${onglet === "exaucees" ? ' aria-current="page"' : ""}>Exaucées <span class="grp-compte" data-compte="exaucees"></span></a>
        </nav>
        <section class="jp-zone" aria-label="${onglet === "exaucees" ? "Prières exaucées" : "Requêtes en prière"}"></section>
        </div>
        </div>
        <section class="jp-garder" aria-labelledby="jp-garder-titre">
          <h2 class="grp-titre" id="jp-garder-titre">Garder son journal</h2>
          <p class="grp-note">Il reste sur cet appareil. Pour ne pas le perdre (nouveau téléphone, données effacées), sauvegardez-le de temps en temps et gardez le fichier dans vos notes, vos e-mails ou votre Drive.</p>
          <div class="grp-boutons">
            <button type="button" class="doc" data-jp="sauver">${icone.telecharger}Sauvegarder</button>
            <label class="doc jp-restaurer">Restaurer une sauvegarde<input type="file" accept=".txt,text/plain" class="cache" data-jp-fichier></label>
          </div>
          <div class="jp-compte" data-compte-journal>${blocCompteJournal()}</div>
        </section>
      </div>`;
    const page = app.querySelector(".page-priere");
    const zone = page.querySelector(".jp-zone");
    const dessiner = () => {
      const o = journal.lire();
      const actives = enPriere(o);
      const faites = exaucees(o);
      page.querySelector('[data-compte="requetes"]').textContent = actives.length;
      page.querySelector('[data-compte="exaucees"]').textContent = faites.length;
      page.querySelector(".jp-prier").hidden = !actives.length;
      if (onglet === "exaucees") {
        zone.innerHTML = faites.length
          ? `<p class="grp-note">Gardez la trace des réponses de Dieu : elles fortifient la foi.</p><ul class="jp-liste">${faites.map(ficheRequete).join("")}</ul>`
          : '<p class="jp-vide">Quand Dieu répond à une requête, touchez « Exaucée » : elle vient ici, avec sa réponse.</p>';
        return;
      }
      const urgentes = actives.filter((r) => r.urgente);
      const autres = actives.filter((r) => !r.urgente);
      zone.innerHTML = `
        <details class="jp-ajout"${actives.length ? "" : " open"}>
          <summary class="doc principal">${icone.plus}Nouvelle requête</summary>
          ${formulaireRequete({})}
        </details>
        ${actives.length ? "" : '<p class="jp-vide">Notez votre première requête : que voulez-vous exactement que Dieu fasse ? Ajoutez si possible une promesse de la Bible.</p>'}
        ${urgentes.length ? `<h2 class="grp-titre">Chaque jour <span class="grp-compte">${urgentes.length}</span></h2>
          <ul class="jp-liste">${urgentes.map(ficheRequete).join("")}</ul>` : ""}
        ${autres.length ? `<h2 class="grp-titre">${urgentes.length ? "Les autres requêtes" : "Mes requêtes"} <span class="grp-compte">${autres.length}</span></h2>
          <ul class="jp-liste">${autres.map(ficheRequete).join("")}</ul>` : ""}`;
      completerPromesses(page);
    };
    const ficheDe = (el) => el.closest(".jp-fiche");
    // un jour de prière ajouté ou retiré (dans « Modifier ») : enregistré tout de suite, la fiche suit
    const majJours = (li, f) => {
      let r = null;
      journal.maj((o) => { r = requeteDe(o, li.dataset.id); if (r) r.prieres = [...new Set(f(prieesDe(r)))].sort().slice(-500); });
      if (!r) return;
      li.dataset.change = "1";
      const liste = li.querySelector("[data-jp-dates] .jp-dates-liste, [data-jp-dates] .grp-note");
      if (liste) liste.outerHTML = listeJours(r);
      const ligne = li.querySelector(":scope > .jp-jours");
      if (ligne) ligne.outerHTML = blocJours(r);
    };
    const ouvrirTiroir = (li, html) => {
      page.querySelectorAll(".jp-tiroir:not([hidden])").forEach((t) => { if (t !== li.querySelector(".jp-tiroir")) { t.hidden = true; t.innerHTML = ""; } });
      const t = li.querySelector(".jp-tiroir");
      t.innerHTML = html;
      t.hidden = false;
      const champ = t.querySelector("textarea, input");
      if (champ) champ.focus();
    };
    const apresChangement = (id, quoi) => {
      dessiner();
      const b = id && page.querySelector(`.jp-fiche[data-id="${CSS.escape(id)}"] [data-jp="${quoi}"]`);
      (b || app.querySelector("h1")).focus({ preventScroll: !!b });
    };
    // le choix d’une promesse : sa référence dans le champ, son texte en aperçu
    const majApercu = (f) => {
      const ap = f.querySelector(".jp-apercu");
      const v = norm(f.promesse.value).replace(/\s/g, "");
      const connue = PROMESSES.find((x) => norm(x[1]).replace(/\s/g, "") === v);
      ap.hidden = !connue;
      ap.textContent = connue ? connue[2] : "";
    };
    page.addEventListener("input", (e) => {
      if (!e.target.closest(".jp-form") || !/^(texte|pour|promesse)$/.test(e.target.name)) return;
      if (e.target.name === "promesse") majApercu(e.target.form);
      const t = e.target;                  // le champ grandit avec le texte
      t.style.height = "auto";
      t.style.height = `${Math.min(t.scrollHeight + 2, 340)}px`;
    });
    page.addEventListener("click", async (e) => {
      const idee = e.target.closest("[data-jp-idee]");
      if (idee) {
        const f = idee.closest("form");
        f.promesse.value = PROMESSES[Number(idee.dataset.jpIdee)][1];
        majApercu(f);
        return;
      }
      const x = e.target.closest("[data-jp-date-x]");
      if (x) { majJours(ficheDe(x), (j) => j.filter((d) => d !== x.dataset.jpDateX)); return; }
      const b = e.target.closest("[data-jp]");
      if (!b) return;
      const action = b.dataset.jp;
      if (action === "sauver") { sauverJournal(); return; }
      const li = ficheDe(b);
      const id = li && li.dataset.id;
      if (action === "ajouter-jour") {
        const d = (li.querySelector('[name="jour"]') || {}).value || "";
        if (!/^\d{4}-\d{2}-\d{2}$/.test(d) || d > aujourdhui()) { bulle("Choisissez aujourd’hui ou un jour passé."); return; }
        majJours(li, (j) => [...j, d]);
        bulle(`Jour de prière ajouté : ${dateCourte(d)}`);
        return;
      }
      if (action === "fermer" && li.dataset.change) { apresChangement(id, "modifier"); return; }
      if (action === "fermer") {
        const t = li.querySelector(".jp-tiroir");
        t.hidden = true;
        t.innerHTML = "";
        const retour = li.querySelector('.jp-actions [data-jp="modifier"]') || li.querySelector(".jp-actions button");
        if (retour) retour.focus();
        return;
      }
      if (action === "noter" || action === "exaucee") { ouvrirTiroir(li, tiroirs[action]()); return; }
      if (action === "modifier") { ouvrirTiroir(li, formulaireRequete(requeteDe(journal.lire(), id) || {})); return; }
      if (action === "priee") {
        const fait = b.getAttribute("aria-pressed") === "true";
        journal.maj((o) => {
          const r = requeteDe(o, id);
          if (!r) return;
          const p = prieesDe(r).filter((d) => d !== aujourdhui());
          if (!fait) p.push(aujourdhui());
          r.prieres = p.slice(-500);
        });
        apresChangement(id, "priee");
        return;
      }
      if (action === "reprendre") {
        journal.maj((o) => { const r = requeteDe(o, id); if (r) { r.exaucee = ""; r.reponse = ""; } });
        bulle("Remise en prière");
        apresChangement(null);
        return;
      }
      if (action === "retirer") {
        // deux touchers, pour ne pas retirer une requête par erreur
        if (!b.dataset.confirmer) {
          b.dataset.confirmer = "1";
          b.dataset.texte = b.textContent;
          b.textContent = "Toucher encore pour retirer";
          setTimeout(() => { if (b.isConnected) { delete b.dataset.confirmer; b.textContent = b.dataset.texte; } }, 4000);
          return;
        }
        journal.maj((o) => { o.requetes = o.requetes.filter((r) => r.id !== id); if (o.signet === id) o.signet = ""; });
        bulle("Requête retirée du journal");
        apresChangement(null);
      }
    });
    page.addEventListener("submit", async (e) => {
      if (e.target.closest("[data-compte-form]")) return; // la connexion au compte a son propre traitement
      e.preventDefault();
      const f = e.target;
      const sorte = f.dataset.jpForm;
      const li = ficheDe(f);
      const id = li && li.dataset.id;
      if (sorte === "noter" || sorte === "exaucee") {
        const t = f.t.value.trim();
        if (sorte === "noter" && !t) return;
        journal.maj((o) => {
          const r = requeteDe(o, id);
          if (!r) return;
          if (sorte === "noter") r.notes = [...notesDe(r), { d: aujourdhui(), t }].slice(-100);
          else { r.exaucee = aujourdhui(); r.reponse = t; }
        });
        bulle(sorte === "noter" ? "Noté dans le journal" : "Gloire à Dieu ! La requête est dans « Exaucées ».");
        apresChangement(sorte === "noter" ? id : null, "noter");
        return;
      }
      const texte = f.texte.value.trim();
      if (!texte) return;
      const bouton = f.querySelector('[type="submit"]');
      bouton.disabled = true;
      const v = { texte, pour: f.pour.value.replace(/\s+/g, " ").trim(), urgente: f.urgente.checked, ...(await textePromesse(f.promesse.value)) };
      if (sorte === "ajouter") {
        journal.maj((o) => { o.requetes.push(nouvelleRequete(v)); });
        if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
        bulle("Requête ajoutée au journal");
      } else {
        journal.maj((o) => { const r = requeteDe(o, id); if (r) Object.assign(r, v); });
        bulle("Requête modifiée");
      }
      apresChangement(sorte === "modifier" ? id : null, "modifier");
    });
    page.addEventListener("change", async (e) => {
      if (!e.target.matches("[data-jp-fichier]") || !e.target.files[0]) return;
      await restaurerJournal(e.target.files[0]);
      e.target.value = "";
      dessiner();
    });
    // relier à la Todolist : caché aux membres de l’église ; cinq touchers rapides sur le titre le font paraître
    let touches = 0;
    let dernierToucher = 0;
    app.querySelector("h1").addEventListener("click", () => {
      const t = Date.now();
      touches = t - dernierToucher < 1500 ? touches + 1 : 1;
      dernierToucher = t;
      if (touches < 5) return;
      touches = 0;
      const r = page.querySelector(".jp-relier");
      if (r) { r.hidden = false; r.querySelector("input").focus(); }
    });
    redessiner = () => {
      dessiner();
      const c = page.querySelector("[data-compte-journal]");
      if (c && !c.contains(document.activeElement)) c.innerHTML = blocCompteJournal();
    };
    dessiner();
    return true;
  }

  // prier maintenant : les requêtes une à une — les urgentes, puis les autres à partir du signet ; « Arrêter ici »
  // garde le signet sur la requête, pour reprendre le lendemain (une fois au bout, on recommence au début)
  function tempsDePriere() {
    document.title = "Prier — Journal de prière — Mission";
    const o = journal.lire();
    const actives = enPriere(o);
    const urgentes = actives.filter((r) => r.urgente);
    const autres = actives.filter((r) => !r.urgente);
    const k0 = Math.max(0, autres.findIndex((r) => r.id === o.signet));
    const suite = [...urgentes, ...autres.slice(k0), ...autres.slice(0, k0)].map((r) => r.id);
    const merci = exaucees(o).slice(0, 3);
    let i = merci.length && suite.length ? -1 : 0;
    let priees = 0;
    let arrete = false;
    app.innerHTML = `
      <div class="page page-priere jp-temps">
        ${fil([["Accueil", "#/"], ["Journal de prière", "#/priere"], ["Prier"]])}
        <h1 class="titre-page" tabindex="-1">Prier</h1>
        <div class="jp-carte"></div>
      </div>`;
    const page = app.querySelector(".jp-temps");
    const carte = page.querySelector(".jp-carte");
    if (!suite.length) {
      carte.innerHTML = '<p class="jp-vide">Aucune requête en prière pour l’instant. <a href="#/priere">Notez-en une dans le journal</a>.</p>';
      return true;
    }
    const signetApres = (id) => {
      const k = autres.findIndex((r) => r.id === id);
      if (k >= 0) journal.maj((x) => { x.signet = autres[(k + 1) % autres.length].id; });
    };
    const dessiner = (focus) => {
      if (i === -1) {
        carte.innerHTML = `<p class="jp-etape">Pour commencer</p>
          <h2 class="jp-grand" tabindex="-1">Louez Dieu et remerciez-le pour ses réponses</h2>
          <ul class="jp-merci">${merci.map((r) => `<li>${fr(r.texte)}${r.reponse ? `<span>${fr(r.reponse)}</span>` : ""}</li>`).join("")}</ul>
          <div class="grp-boutons"><button type="button" class="doc principal grp-grand" data-t="suite">Commencer ›</button></div>`;
      } else if (i >= suite.length) {
        carte.innerHTML = `<h2 class="jp-grand" tabindex="-1">Amen</h2>
          <p>${priees ? `Vous avez prié pour ${pluriel(priees, "requête", "requêtes")}.` : "Vous pourrez reprendre à tout moment."}${
            arrete ? " La prochaine fois, la prière reprendra là où vous vous êtes arrêté." : ""}</p>
          <div class="grp-boutons"><a class="doc principal grp-grand" href="#/priere">Retour au journal</a></div>`;
      } else {
        const r = requeteDe(journal.lire(), suite[i]);
        if (!r) { i++; dessiner(focus); return; }
        const derniere = notesDe(r).slice(-1)[0];
        carte.innerHTML = `<p class="jp-etape">Requête ${i + 1} sur ${suite.length}${r.urgente ? ' <span class="jp-badge">Chaque jour</span>' : ""}</p>
          <div class="jp-barre" aria-hidden="true"><span style="width:${Math.round((i / suite.length) * 100)}%"></span></div>
          <h2 class="jp-grand" tabindex="-1">${fr(r.texte)}</h2>
          ${r.pour ? `<p class="jp-infos">Pour ${esc(r.pour)}</p>` : ""}
          ${prieesDe(r).length ? `<p class="jp-infos">Déjà priée ${prieesDe(r).length <= 12 ? phraseJours(prieesDe(r))
            : `${prieesDe(r).length} fois, dernière fois ${ilYa(prieesDe(r).slice(-1)[0])}`}</p>` : ""}
          ${versetRequete(r)}
          ${derniere ? `<p class="jp-infos">Dernière note, le ${dateCourte(derniere.d)} : ${fr(derniere.t)}</p>` : ""}
          <div class="grp-boutons">
            <button type="button" class="doc principal grp-grand" data-t="amen">Amen, suivante ›</button>
            <button type="button" class="doc" data-t="passer">Passer</button>
            <button type="button" class="doc" data-t="noter">Noter ce que Dieu fait</button>
          </div>
          <form class="jp-form grp-form jp-note-rapide" hidden>
            <label class="grp-champ"><span>Ce que Dieu fait <small>daté d’aujourd’hui</small></span>
              <textarea name="t" rows="2" maxlength="500" required></textarea></label>
            <div class="grp-boutons"><button type="submit" class="doc principal">Noter</button></div>
          </form>
          <p class="jp-arret"><button type="button" class="doc jp-discret" data-t="arreter">Arrêter ici et reprendre plus tard</button></p>`;
      }
      if (focus !== false) carte.querySelector("h2").focus();
    };
    page.addEventListener("click", (e) => {
      const b = e.target.closest("[data-t]");
      if (!b) return;
      const t = b.dataset.t;
      const id = suite[i];
      if (t === "suite") i = 0;
      else if (t === "amen") {
        journal.maj((x) => { const r = requeteDe(x, id); if (r && !prieesDe(r).includes(aujourdhui())) r.prieres = [...prieesDe(r), aujourdhui()].slice(-500); });
        signetApres(id);
        priees++;
        i++;
      } else if (t === "passer") { signetApres(id); i++; }
      else if (t === "noter") {
        const f = carte.querySelector(".jp-note-rapide");
        f.hidden = false;
        f.t.focus();
        return;
      } else if (t === "arreter") {
        if (autres.some((r) => r.id === id)) journal.maj((x) => { x.signet = id; });
        arrete = true;
        i = suite.length;
      }
      dessiner();
    });
    page.addEventListener("submit", (e) => {
      e.preventDefault();
      const t = e.target.t.value.trim();
      if (!t) return;
      const id = suite[i];
      journal.maj((x) => { const r = requeteDe(x, id); if (r) r.notes = [...notesDe(r), { d: aujourdhui(), t }].slice(-100); });
      bulle("Noté dans le journal");
      dessiner();
    });
    dessiner(false);
    return true;
  }
  // un sujet de prière du bilan d’un petit groupe, gardé dans le journal du leader
  function versJournal(texte, pour) {
    const t = String(texte || "").trim();
    if (!t) { bulle("Écrivez d’abord les sujets de prière."); return false; }
    journal.maj((o) => { o.requetes.push(nouvelleRequete({ texte: t.slice(0, 600), pour })); });
    bulle("Ajouté à votre journal de prière");
    return true;
  }

  // ---------- relier ses applications : le compte du site SI (Supabase), pour la Todolist d’Olivier ----------
  // Une fois connecté avec le compte professeur du site SI, le journal de prière, les versets, les études lues et la
  // Todolist suivent d’un appareil (et d’une application installée) à l’autre ; la Todolist lit aussi ce qu’écrivent
  // l’entraînement à l’agrégation (si.ka-ilei.com/agreg) et la fonction « journee » (courses Strava, bilans du soir).
  // Table perso et fonction perso_fusionner : supabase/journee.sql ; fonction : supabase/functions/journee/index.ts.
  // Sans connexion à ce compte, rien ne part : les membres de l’église n’ont rien de tout cela.
  const SUPA = { url: "https://zhxbjarkimttlmfvvcyb.supabase.co", cle: "sb_publishable_5z3o1duIU-0bJpGTyiLyaw_vZsXXF7U" };
  const FONCTION_JOURNEE = `${SUPA.url}/functions/v1/journee`;
  const estObjet = (v) => !!v && typeof v === "object" && !Array.isArray(v);
  const effacer = (...cles) => { try { cles.forEach((c) => localStorage.removeItem(c)); } catch (e) { /* stockage interdit */ } };
  const compte = {
    lire: () => lireJson("mission.compte", null, (v) => estObjet(v) && typeof v.refresh_token === "string" && typeof v.access_token === "string"),
    ecrire(s) { memoire.ecrire("mission.compte", JSON.stringify(s)); },
  };
  // réseau qui rame : au bout du délai on abandonne (erreur « réseau »), la synchronisation reprendra plus tard
  const appelLimite = (url, options, ms) => {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), ms);
    return fetch(url, { ...options, signal: ac.signal }).finally(() => clearTimeout(t));
  };
  class ErreurCompte extends Error { constructor(m, statut) { super(m); this.statut = statut; } }
  async function appelAuth(chemin, corps) {
    let r;
    try {
      r = await appelLimite(`${SUPA.url}/auth/v1/${chemin}`, { method: "POST", headers: { apikey: SUPA.cle, "Content-Type": "application/json" }, body: JSON.stringify(corps) }, 15000);
    } catch (e) { throw new ErreurCompte("RESEAU", 0); }
    const d = await r.json().catch(() => null);
    if (!r.ok || !d || typeof d.access_token !== "string") throw new ErreurCompte((d && (d.error_code || d.error)) || "AUTH", r.status);
    return { access_token: d.access_token, refresh_token: d.refresh_token, expire: Date.now() + (Number(d.expires_in) || 3600) * 1000,
      email: (d.user && d.user.email) || "", id: (d.user && d.user.id) || "" };
  }
  let rafraichir = null;
  function jetonCompte() {
    const s = compte.lire();
    if (!s) return Promise.resolve(null);
    if (s.expire > Date.now() + 60000) return Promise.resolve(s.access_token);
    if (!rafraichir) {
      rafraichir = appelAuth("token?grant_type=refresh_token", { refresh_token: s.refresh_token })
        .then((n) => { compte.ecrire({ ...s, ...n, email: n.email || s.email }); return n.access_token; })
        .catch((e) => { if (e.statut >= 400 && e.statut < 500 && e.statut !== 429) sortirDuCompte(); return null; })
        .finally(() => { rafraichir = null; });
    }
    return rafraichir;
  }
  async function appelCompte(url, corps, methode = "POST") {
    const j = await jetonCompte();
    if (!j) throw compte.lire() ? new ErreurCompte("RESEAU", 0) : new ErreurCompte("NON_CONNECTE", 401);
    let r;
    try {
      r = await appelLimite(url, { method: methode, headers: { apikey: SUPA.cle, Authorization: `Bearer ${j}`, "Content-Type": "application/json" },
        body: corps === undefined ? undefined : JSON.stringify(corps) }, 45000);
    } catch (e) { throw new ErreurCompte("RESEAU", 0); }
    const d = await r.json().catch(() => null);
    if (!r.ok) throw new ErreurCompte((d && (d.erreur || d.message)) || `HTTP ${r.status}`, r.status);
    return d;
  }
  const rpcCompte = (nom, corps) => appelCompte(`${SUPA.url}/rest/v1/rpc/${nom}`, corps);
  const fonctionJournee = (corps) => appelCompte(FONCTION_JOURNEE, corps);

  // les documents qui suivent d’un appareil à l’autre : chacun mis à plat en entrées (identifiant → valeur)
  const stable = (v) => Array.isArray(v) ? `[${v.map(stable).join(",")}]`
    : estObjet(v) ? `{${Object.keys(v).filter((k) => v[k] !== undefined).sort().map((k) => `${JSON.stringify(k)}:${stable(v[k])}`).join(",")}}`
    : JSON.stringify(v === undefined ? null : v);
  const empreinte = (v) => {
    const s = stable(v);
    let h = 0x811c9dc5;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return `${(h >>> 0).toString(36)}.${s.length.toString(36)}`;
  };
  const DOCS = {
    priere: {
      cle: "mission.priere",
      aplatir(o) {
        const e = {};
        (Array.isArray(o.requetes) ? o.requetes : []).forEach((r) => {
          if (!estObjet(r) || typeof r.id !== "string" || typeof r.texte !== "string") return;
          const { prieres, notes, ...base } = r;
          e[`r|${r.id}`] = base;
          (Array.isArray(prieres) ? prieres : []).forEach((d) => { if (typeof d === "string" && d) e[`p|${r.id}|${d}`] = 1; });
          (Array.isArray(notes) ? notes : []).forEach((n) => { if (estObjet(n) && typeof n.t === "string" && n.t) e[`n|${r.id}|${n.d || ""}|${empreinte(n.t)}`] = n; });
        });
        if (typeof o.signet === "string" && o.signet) e.s = o.signet;
        return e;
      },
      reconstruire(e) {
        const req = new Map();
        for (const [k, v] of Object.entries(e)) if (k.startsWith("r|") && estObjet(v) && typeof v.texte === "string") req.set(k.slice(2), { ...v, prieres: [], notes: [] });
        for (const [k, v] of Object.entries(e)) {
          const [t, id, d] = k.split("|");
          const r = req.get(id);
          if (!r) continue;
          if (t === "p" && d) r.prieres.push(d);
          else if (t === "n" && estObjet(v)) r.notes.push(v);
        }
        const requetes = [...req.values()].sort((a, b) => (`${a.date || ""}${a.id}` < `${b.date || ""}${b.id}` ? -1 : 1));
        requetes.forEach((r) => { r.prieres.sort(); r.notes.sort((a, b) => (String(a.d) < String(b.d) ? -1 : String(a.d) > String(b.d) ? 1 : 0)); });
        return { requetes, signet: typeof e.s === "string" ? e.s : "" };
      },
    },
    versets: {
      cle: "mission.versets",
      aplatir(o) {
        const e = {};
        for (const [r, v] of Object.entries(estObjet(o.appris) ? o.appris : {})) if (estObjet(v)) e[`v|${r}`] = v;
        return e;
      },
      reconstruire(e) {
        const appris = {};
        for (const [k, v] of Object.entries(e)) if (k.startsWith("v|") && estObjet(v)) appris[k.slice(2)] = v;
        return { appris };
      },
    },
    lectures: {
      cle: "mission.lectures",
      aplatir(o) {
        const e = {};
        for (const [k, v] of Object.entries(o)) if (estObjet(v) && /^\d{4}-\d{2}-\d{2}\|/.test(k)) e[`l|${k}`] = v;
        return e;
      },
      reconstruire(e) {
        const o = {};
        for (const [k, v] of Object.entries(e)) if (k.startsWith("l|") && estObjet(v)) o[k.slice(2)] = v;
        return o;
      },
    },
    todo: {
      cle: "mission.todo",
      todoSeulement: true,
      aplatir(o) {
        const e = {};
        for (const [iso, j] of Object.entries(estObjet(o.jours) ? o.jours : {})) {
          if (!estObjet(j)) continue;
          for (const [id, v] of Object.entries(estObjet(j.faits) ? j.faits : {})) if (v) e[`f|${iso}|${id}`] = v;
          for (const [id, v] of Object.entries(estObjet(j.notes) ? j.notes : {})) if (typeof v === "string" && v) e[`o|${iso}|${id}`] = v;
          if (Number(j.km) > 0) e[`k|${iso}`] = Number(j.km);
        }
        (Array.isArray(o.taches) ? o.taches : []).forEach((t) => { if (estObjet(t) && typeof t.id === "string" && typeof t.texte === "string") e[`t|${t.id}`] = t; });
        for (const [k, v] of Object.entries(estObjet(o.reglages) ? o.reglages : {})) if (v !== undefined && v !== null && v !== "") e[`g|${k}`] = v;
        return e;
      },
      reconstruire(e) {
        const jours = {};
        const taches = [];
        const reglages = {};
        const jour = (iso) => (jours[iso] = jours[iso] || {});
        for (const [k, v] of Object.entries(e)) {
          const [t, a, b] = k.split("|");
          if (t === "f" && b) { const j = jour(a); j.faits = { ...(j.faits || {}), [b]: v }; }
          else if (t === "o" && b && typeof v === "string") { const j = jour(a); j.notes = { ...(j.notes || {}), [b]: v }; }
          else if (t === "k") jour(a).km = Number(v) || 0;
          else if (t === "t" && estObjet(v) && typeof v.texte === "string") taches.push(v);
          else if (t === "g" && a) reglages[a] = v;
        }
        taches.sort((x, y) => (`${x.cree || ""}${x.id}` < `${y.cree || ""}${y.id}` ? -1 : 1));
        return { jours, taches, reglages };
      },
    },
  };
  const DOC_DE_CLE = new Map(Object.entries(DOCS).map(([nom, d]) => [d.cle, nom]));
  const docsActifs = () => Object.keys(DOCS).filter((n) => MODE_TODO || !DOCS[n].todoSeulement);
  const etatSynchro = { encours: false, encore: false, derniere: 0, erreur: "", minuterie: 0 };
  let redessiner = null; // la page ouverte se redessine quand la synchronisation apporte du neuf
  // toute écriture d’un document suivi part (une seconde et demie plus tard) ; celles de la synchronisation, non
  const ecrireSansSynchro = memoire.ecrire.bind(memoire);
  memoire.ecrire = (cle, v) => {
    ecrireSansSynchro(cle, v);
    if (DOC_DE_CLE.has(cle) && compte.lire()) planifierSynchro(1500);
  };
  function planifierSynchro(ms) {
    clearTimeout(etatSynchro.minuterie);
    etatSynchro.minuterie = setTimeout(() => { synchroniser(); }, ms);
  }
  // un document : ce qui a changé ici depuis la dernière fois part (et ce qui a été effacé), le document réuni revient
  async function synchroDoc(nom) {
    const d = DOCS[nom];
    const brut = memoire.lire(d.cle, "");
    let o = {};
    try { o = brut ? JSON.parse(brut) : {}; } catch (e) { o = {}; }
    const local = d.aplatir(estObjet(o) ? o : {});
    const ombres = lireJson("mission.sync.ombre", {}, estObjet);
    const ombre = estObjet(ombres[nom]) ? ombres[nom] : {};
    const m = Date.now();
    const e = {};
    const x = {};
    for (const [id, v] of Object.entries(local)) if (ombre[id] !== empreinte(v)) e[id] = { v, m };
    for (const id of Object.keys(ombre)) if (!(id in local)) x[id] = m;
    const doc = await rpcCompte("perso_fusionner", { p_cle: nom, p_donnees: { e, x } });
    if (memoire.lire(d.cle, "") !== brut) return "rejouer"; // modifié pendant l’envoi : on recommence juste après
    const entrees = {};
    const nouvelle = {};
    for (const [id, w] of Object.entries(estObjet(doc && doc.e) ? doc.e : {})) {
      if (!estObjet(w) || !("v" in w)) continue;
      entrees[id] = w.v;
      nouvelle[id] = empreinte(w.v);
    }
    const change = Object.keys(entrees).length !== Object.keys(local).length
      || Object.keys(entrees).some((id) => !(id in local) || empreinte(local[id]) !== nouvelle[id]);
    if (change) ecrireSansSynchro(d.cle, JSON.stringify(d.reconstruire(entrees)));
    const toutes = lireJson("mission.sync.ombre", {}, estObjet);
    toutes[nom] = nouvelle;
    ecrireSansSynchro("mission.sync.ombre", JSON.stringify(toutes));
    return change;
  }
  // ce que les autres applications écrivent : l’agrégation, les courses (Strava), les bilans du soir
  const DISTANTS = ["agreg", "course", "bilans"];
  async function lireDistants() {
    const d = await appelCompte(`${SUPA.url}/rest/v1/perso?select=cle,donnees&cle=in.(${DISTANTS.join(",")})`, undefined, "GET");
    const o = {};
    (Array.isArray(d) ? d : []).forEach((l) => { if (l && DISTANTS.includes(l.cle) && estObjet(l.donnees)) o[l.cle] = estObjet(l.donnees.e) ? l.donnees.e : {}; });
    const s = JSON.stringify(o);
    if (s === memoire.lire("mission.distant", "")) return false;
    ecrireSansSynchro("mission.distant", s);
    return true;
  }
  async function synchroniser() {
    if (!compte.lire()) return false;
    if (etatSynchro.encours) { etatSynchro.encore = true; return false; }
    if (navigator.onLine === false) { etatSynchro.erreur = "reseau"; majEtatCompte(); return false; }
    etatSynchro.encours = true;
    majEtatCompte();
    let change = false;
    try {
      for (const nom of docsActifs()) {
        const r = await synchroDoc(nom);
        if (r === "rejouer") etatSynchro.encore = true;
        else if (r) change = true;
      }
      if (MODE_TODO && await lireDistants()) change = true;
      etatSynchro.derniere = Date.now();
      etatSynchro.erreur = "";
    } catch (e) {
      etatSynchro.erreur = e.statut === 401 && !compte.lire() ? "session" : "reseau";
    } finally {
      etatSynchro.encours = false;
      majEtatCompte();
      if (etatSynchro.encore) { etatSynchro.encore = false; planifierSynchro(600); }
    }
    if (change) apresSynchro();
    return change;
  }
  let dessinEnAttente = false;
  function apresSynchro() {
    if (!redessiner) return;
    const a = document.activeElement;
    if (a && app.contains(a) && a.matches && a.matches("input, textarea, select")) { dessinEnAttente = true; return; }
    redessiner();
  }
  app.addEventListener("focusout", () => {
    if (!dessinEnAttente) return;
    setTimeout(() => {
      const a = document.activeElement;
      if (a && app.contains(a) && a.matches && a.matches("input, textarea, select")) return;
      dessinEnAttente = false;
      if (redessiner) redessiner();
    }, 60);
  });

  // se connecter, se déconnecter
  async function seConnecter(email, mdp) {
    const s = await appelAuth("token?grant_type=password", { email: String(email).trim(), password: mdp });
    compte.ecrire(s);
    let prof = false;
    try { prof = (await rpcCompte("is_prof", {})) === true; } catch (e) { effacer("mission.compte"); throw e; }
    if (!prof) { effacer("mission.compte"); throw new ErreurCompte("PAS_PROF", 403); }
    effacer("mission.sync.ombre"); // première fois sur cet appareil : tout ce qu’il a part
    await synchroniser();
    if (MODE_TODO) { await etatStrava(); if (strava.lire().relie) { await synchroStrava(true); } }
  }
  function sortirDuCompte() {
    effacer("mission.compte", "mission.sync.ombre", "mission.distant", "mission.strava");
    majEtatCompte();
    if (redessiner) redessiner();
  }
  function seDeconnecter() {
    const s = compte.lire();
    if (s) fetch(`${SUPA.url}/auth/v1/logout`, { method: "POST", headers: { apikey: SUPA.cle, Authorization: `Bearer ${s.access_token}` } }).catch(() => {});
    sortirDuCompte();
  }
  const heureDe = (ms) => { const d = new Date(ms); return `${d.getHours()} h ${String(d.getMinutes()).padStart(2, "0")}`; };
  function texteEtatCompte() {
    if (etatSynchro.encours) return "synchronisation…";
    if (etatSynchro.erreur === "reseau") return "pas de réseau : ce sera envoyé plus tard";
    if (etatSynchro.derniere) return `synchronisé à ${heureDe(etatSynchro.derniere)}`;
    return "pas encore synchronisé";
  }
  function majEtatCompte() { document.querySelectorAll("[data-etat-compte]").forEach((el) => { el.textContent = texteEtatCompte(); }); }
  const formulaireCompte = (p) => `<form class="grp-form compte-form" data-compte-form>
      <label for="${p}-email">E-mail</label>
      <input id="${p}-email" name="email" type="email" autocomplete="username" autocapitalize="off" spellcheck="false" required>
      <label for="${p}-mdp">Mot de passe</label>
      <input id="${p}-mdp" name="mdp" type="password" autocomplete="current-password" required>
      <button type="submit" class="doc principal">Se connecter</button>
      <p class="compte-erreur" role="alert" hidden></p>
    </form>`;
  document.addEventListener("submit", async (e) => {
    const f = e.target.closest && e.target.closest("[data-compte-form]");
    if (!f) return;
    e.preventDefault();
    const err = f.querySelector(".compte-erreur");
    const b = f.querySelector("[type=submit]");
    err.hidden = true;
    b.disabled = true;
    b.textContent = "Connexion…";
    try {
      await seConnecter(f.email.value, f.mdp.value);
      bulle("Connecté : tes applications sont reliées");
      if (redessiner) redessiner();
    } catch (x) {
      err.textContent = x.message === "PAS_PROF" ? "Ce compte n’est pas le compte professeur du site SI."
        : x.statut === 0 ? "Pas de réseau : réessaie quand tu seras connecté à internet."
        : x.statut === 400 ? "E-mail ou mot de passe incorrect."
        : "La connexion n’a pas marché. Réessaie dans un moment.";
      err.hidden = false;
    } finally {
      if (f.isConnected) { b.disabled = false; b.textContent = "Se connecter"; f.mdp.value = ""; }
    }
  });
  document.addEventListener("click", (e) => {
    const s = e.target.closest && e.target.closest("[data-compte-sortir]");
    if (!s) return;
    if (!s.dataset.confirmer) {
      s.dataset.confirmer = "1";
      s.textContent = "Toucher encore pour se déconnecter";
      setTimeout(() => { if (s.isConnected) { delete s.dataset.confirmer; s.textContent = "Se déconnecter"; } }, 4000);
      return;
    }
    seDeconnecter();
    bulle("Déconnecté : tout reste aussi sur cet appareil");
  });

  // les études lues, jour par jour (pour « Méditation » et le bilan du soir) ; 45 jours gardés
  function noterLecture(f, titre, serieTitre) {
    const iso = aujourdhui();
    const o = lireJson("mission.lectures", {}, estObjet);
    const limite = ajouterJours(iso, -45);
    for (const k of Object.keys(o)) if (k.slice(0, 10) < limite) delete o[k];
    const v = { t: String(titre || "").slice(0, 160), s: String(serieTitre || "").slice(0, 160) };
    const k = `${iso}|${f}`;
    if (estObjet(o[k]) && o[k].t === v.t && o[k].s === v.s) return;
    o[k] = v;
    memoire.ecrire("mission.lectures", JSON.stringify(o));
  }
  // lus une fois par rendu : ces documents peuvent être longs
  const cacheJson = new Map();
  function lireCache(cle) {
    const brut = memoire.lire(cle, "");
    const c = cacheJson.get(cle);
    if (c && c.brut === brut) return c.o;
    let o = {};
    try { o = brut ? JSON.parse(brut) : {}; } catch (e) { o = {}; }
    if (!estObjet(o)) o = {};
    cacheJson.set(cle, { brut, o, parJour: new Map() });
    return o;
  }
  const distant = (nom) => { const o = lireCache("mission.distant"); return estObjet(o[nom]) ? o[nom] : {}; };
  const valeurDe = (w) => (estObjet(w) && "v" in w ? w.v : null);
  const lecturesDu = (iso) => Object.entries(lireCache("mission.lectures")).filter(([k, v]) => k.startsWith(`${iso}|`) && estObjet(v)).map(([, v]) => v);
  function agregDu(iso) {
    lireCache("mission.distant");
    const parJour = cacheJson.get("mission.distant").parJour;
    if (parJour.has(iso)) return parJour.get(iso);
    let min = 0;
    let q = 0;
    let ok = 0;
    const p = {};
    for (const [k, w] of Object.entries(distant("agreg"))) {
      const v = valeurDe(w);
      if (!k.startsWith(`a|${iso}|`) || !estObjet(v)) continue;
      min += Number(v.min) || 0;
      q += Number(v.q) || 0;
      ok += Number(v.ok) || 0;
      if (estObjet(v.p)) for (const [n, x] of Object.entries(v.p)) p[n] = (p[n] || 0) + (Number(x) || 0);
    }
    const a = { min: Math.round(min), q, ok, parts: Object.entries(p).sort((x, y) => y[1] - x[1]).slice(0, 3).map(([n]) => n) };
    parJour.set(iso, a);
    return a;
  }
  const agregFaite = (a) => a.min >= 15 || a.q >= 10;
  const texteAgreg = (a) => [a.min ? `${a.min} min d’entraînement` : "",
    a.q ? `${pluriel(a.q, "question", "questions")}${a.ok ? `, ${a.ok} ${a.ok > 1 ? "justes" : "juste"} du premier coup` : ""}` : "",
    a.parts.join(", ")].filter(Boolean).join(" · ");
  function courseDu(iso) {
    const v = valeurDe(distant("course")[`c|${iso}`]);
    return estObjet(v) ? { km: Number(v.km) || 0, sorties: Array.isArray(v.sorties) ? v.sorties.filter(estObjet) : [] } : { km: 0, sorties: [] };
  }
  const bilanDu = (iso) => { const v = valeurDe(distant("bilans")[`b|${iso}`]); return estObjet(v) && typeof v.t === "string" && v.t ? v : null; };
  const bilanSemaineDu = (dimanche) => { const v = valeurDe(distant("bilans")[`s|${dimanche}`]); return estObjet(v) && typeof v.t === "string" && v.t ? v : null; };
  // les questions de l'entraînement à réviser aujourd'hui (l'agrégation envoie le nombre de révisions par jour)
  function revisionsDues(iso) {
    const v = valeurDe(distant("agreg")["v|revisions"]);
    if (!estObjet(v) || !estObjet(v.jours)) return null;
    let n = 0;
    for (const [j, k] of Object.entries(v.jours)) if (j <= iso) n += Number(k) || 0;
    return n;
  }
  const km1 = (x) => String(Math.round((Number(x) || 0) * 10) / 10).replace(".", ",");

  // Strava (Todolist) : l’état du lien et les sorties, par la fonction journee
  const strava = { lire: () => lireJson("mission.strava", {}, estObjet), ecrire: (o) => ecrireSansSynchro("mission.strava", JSON.stringify(o)) };
  async function etatStrava() {
    try {
      const r = await fonctionJournee({ action: "strava-etat" });
      const avant = strava.lire();
      strava.ecrire({ ...avant, relie: !!r.relie, appli: !!r.appli, athlete: r.athlete || "", verifie: Date.now() });
      if (r.relie) stravaUrl = "";
      return !!r.relie !== !!avant.relie;
    } catch (e) { return false; }
  }
  let dernierStrava = 0;
  async function synchroStrava(forcer) {
    if (!MODE_TODO || !compte.lire() || navigator.onLine === false || !strava.lire().relie) return false;
    if (!forcer && Date.now() - dernierStrava < 5 * 60000) return false;
    dernierStrava = Date.now();
    try {
      const r = await fonctionJournee({ action: "strava-synchro", aujourdhui: aujourdhui(), forcer: !!forcer });
      strava.ecrire({ ...strava.lire(), relie: !!r.relie, statut: r.statut || "", quand: Date.now() });
      if (r.course && estObjet(r.course.e)) {
        const o = lireJson("mission.distant", {}, estObjet);
        const s = JSON.stringify(r.course.e);
        if (JSON.stringify(o.course || {}) !== s) { o.course = r.course.e; ecrireSansSynchro("mission.distant", JSON.stringify(o)); return true; }
      }
      return !r.relie;
    } catch (e) { return false; }
  }
  // à l’ouverture, au retour dans l’application, quand le réseau revient ; toutes les 3 minutes dans la Todolist
  // ce qui attend Olivier sur le site SI (erreurs signalées, schémas envoyés, documents de projet déposés)
  const travailSi = () => { const o = lireJson("mission.travail", {}, estObjet); return estObjet(o.d) ? o : { d: null, quand: 0 }; };
  async function lireTravailSi(forcer) {
    if (!MODE_TODO || !compte.lire() || (!forcer && Date.now() - travailSi().quand < 5 * 60000)) return false;
    try {
      const d = await rpcCompte("journee_travail_si", {});
      const avant = JSON.stringify(travailSi().d);
      ecrireSansSynchro("mission.travail", JSON.stringify({ d: estObjet(d) ? d : {}, quand: Date.now() }));
      return avant !== JSON.stringify(estObjet(d) ? d : {});
    } catch (e) { return false; }
  }
  async function rafraichirTout(forcerStrava) {
    if (!compte.lire()) return;
    let c = await synchroniser();
    if (MODE_TODO) {
      const s = strava.lire();
      if (!s.relie || !s.verifie || Date.now() - s.verifie > 6 * 3600000) c = (await etatStrava()) || c;
      c = (await synchroStrava(forcerStrava)) || c;
      c = (await lireTravailSi(false)) || c;
      if (!memoire.lire("mission.push.cle", "")) {
        try { const r = await fonctionJournee({ action: "push-cle" }); if (r && r.cle) ecrireSansSynchro("mission.push.cle", r.cle); } catch (e) { /* plus tard */ }
      }
    }
    if (c) apresSynchro();
  }
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && compte.lire() && Date.now() - etatSynchro.derniere > 15000) rafraichirTout(false);
  });
  window.addEventListener("online", () => { if (compte.lire()) rafraichirTout(false); });
  setInterval(() => { if (MODE_TODO && document.visibilityState === "visible" && compte.lire()) rafraichirTout(false); }, 180000);
  setTimeout(() => { if (compte.lire()) rafraichirTout(false); }, 700);

  // dans le journal de prière : l’état du lien, ou (caché) la connexion
  function blocCompteJournal() {
    const s = compte.lire();
    if (s) {
      return `<p class="grp-note jp-relie">${icone.coche}<span>Relié à ta Todolist (${esc(s.email || "compte du site SI")}) : le journal suit sur tes appareils
        · <span data-etat-compte>${texteEtatCompte()}</span> · <button type="button" class="grp-lien" data-compte-sortir>Se déconnecter</button></span></p>`;
    }
    return `<div class="jp-relier" hidden>
        <h3 class="grp-titre">Relier à ma Todolist</h3>
        <p class="grp-note">Avec le compte professeur du site SI : le journal et les versets suivront sur tes appareils, et la Todolist verra tes prières.</p>
        ${formulaireCompte("jp")}
      </div>`;
  }

  // ---------- Ma journée (#/journee) : la todolist d’Olivier, ouverte avec mission.ka-ilei.com/?todo ----------
  // Une application à part (todo.webmanifest : son nom, son icône, elle s’ouvre sur la journée), mais sur le même site :
  // elle voit donc ce qui est fait dans Mission sur ce téléphone — la prière (journal), les versets révisés, l’étude lue —
  // et coche d’elle-même. S’y ajoutent l’agrégation (entraînement de si.ka-ilei.com), la course (10 km) et le travail
  // (corrections, préparation des cours). Le samedi, jour du sabbat, ni travail, ni entraînement, ni course.
  // Tout reste sur l’appareil (mission.todo), sans aucune page vue comptée ; une fois connecté au compte du site SI
  // (voir plus haut), la journée suit sur ses appareils et la Todolist voit aussi ce que font Mission (application
  // installée à part), l’entraînement à l’agrégation et Strava ; le soir, Claude écrit le bilan de la journée.
  const AGREG = "https://si.ka-ilei.com/agreg/";
  const OBJECTIF_KM = 10;
  const HABITUDES = [
    { id: "priere", nom: "Prière", groupe: "mission", aide: "Prier pour vos requêtes, avec le journal de prière.", action: "Prier", lien: () => "#/priere/prier" },
    { id: "verset", nom: "Verset", groupe: "mission", aide: "Réviser vos versets à mémoriser.", action: "Réviser", lien: () => "#/versets" },
    { id: "meditation", nom: "Méditation", groupe: "mission", aide: "Lire et méditer une étude.", action: "Lire",
      lien: () => { const c = cibleReprise(); return c ? `#/lire/${c.f}` : "#/etudes"; }, note: "Ce que je retiens…" },
    { id: "temoignage", nom: "Témoignage", groupe: "mission", aide: "Parler de Jésus autour de vous.", action: "Inviter", lien: () => "#/inviter",
      note: "À qui ? Ce que Dieu a fait…" },
    { id: "agregation", nom: "Agrégation", groupe: "agreg", aide: "Une séance d’entraînement.", action: "S’entraîner", lien: () => AGREG, dehors: true,
      note: "Ce que j’ai travaillé…" },
    { id: "course", nom: "Course", groupe: "course" },
  ];
  const CATEGORIES = [["correction", "Correction"], ["preparation", "Préparation de cours"], ["agregation", "Agrégation"], ["autre", "Autre"]];
  const nomCategorie = (c) => (CATEGORIES.find(([k]) => k === c) || CATEGORIES[3])[1];
  const todo = {
    lire() {
      const o = lireJson("mission.todo", {}, (v) => typeof v === "object" && !Array.isArray(v));
      return {
        jours: o.jours && typeof o.jours === "object" && !Array.isArray(o.jours) ? o.jours : {},
        taches: Array.isArray(o.taches) ? o.taches.filter((t) => t && typeof t.id === "string" && typeof t.texte === "string" && t.texte) : [],
        reglages: o.reglages && typeof o.reglages === "object" && !Array.isArray(o.reglages) ? o.reglages : {},
      };
    },
    maj(f) { const o = this.lire(); f(o); memoire.ecrire("mission.todo", JSON.stringify(o)); return o; },
  };
  const jourTodo = (o, iso) => {
    const j = o.jours[iso];
    return j && typeof j === "object" ? j : {};
  };
  const estSabbat = (iso) => jourDe(iso).getDay() === 6;
  // ce que Mission sait déjà de la journée, sur ce téléphone
  function signaux(iso) {
    const s = {};
    const priees = journal.lire().requetes.filter((r) => prieesDe(r).includes(iso)).length;
    if (priees) s.priere = `${pluriel(priees, "requête priée", "requêtes priées")} dans le journal`;
    const revus = Object.values(versets.lire().appris).filter((x) => x && x.v === iso).length;
    if (revus) s.verset = `${pluriel(revus, "verset révisé", "versets révisés")}`;
    const lus = lecturesDu(iso);
    if (lus.length === 1) s.meditation = lus[0].t ? `Étude « ${lus[0].t} » lue` : "Une étude lue";
    else if (lus.length > 1) s.meditation = `${lus.length} études lues`;
    else if (memoire.lire("mission.lu", "") === iso) s.meditation = "Une étude lue dans Mission";
    const a = agregDu(iso);
    if (agregFaite(a)) s.agregation = texteAgreg(a);
    return s;
  }
  const kmDu = (o, iso) => (Number(jourTodo(o, iso).km) || 0) + courseDu(iso).km;
  function faitLe(o, iso, h, prieres) {
    const j = jourTodo(o, iso);
    if (h.id === "course") return kmDu(o, iso) >= OBJECTIF_KM;
    if (j.faits && j.faits[h.id]) return true;
    if (h.id === "agregation" && agregFaite(agregDu(iso))) return true;
    return h.id === "priere" && prieres.has(iso);
  }
  const joursDePriere = () => new Set(journal.lire().requetes.flatMap((r) => prieesDe(r)));
  // série : les jours d’affilée (le sabbat ne coupe pas la série du travail, de l’agrégation et de la course)
  function serieDe(o, h, prieres) {
    let iso = aujourdhui();
    if (!faitLe(o, iso, h, prieres)) iso = ajouterJours(iso, -1);
    let n = 0;
    for (let k = 0; k < 400; k++) {
      if (h.groupe !== "mission" && estSabbat(iso)) { iso = ajouterJours(iso, -1); continue; }
      if (!faitLe(o, iso, h, prieres)) break;
      n++;
      iso = ajouterJours(iso, -1);
    }
    return n;
  }
  function ligneHabitude(h, o, iso, sig, aide) {
    const j = jourTodo(o, iso);
    const auto = sig[h.id];
    const fait = !!(auto || (j.faits && j.faits[h.id]));
    const note = h.note ? (j.notes && typeof j.notes[h.id] === "string" ? j.notes[h.id] : "") : "";
    return `<li class="jn-hab${fait ? " fait" : ""}" data-hab="${h.id}">
      <button type="button" class="jn-case" data-jn-cocher="${h.id}" aria-pressed="${fait}"${auto ? " disabled" : ""}
        aria-label="${h.nom} : ${fait ? "fait" : "à faire"}">${icone.coche}</button>
      <div class="jn-corps">
        <p class="jn-nom">${h.nom}</p>
        <p class="jn-info">${fr(auto ? `${auto} : c’est fait.` : aide || h.aide)}</p>
        ${h.note ? `<label class="cache" for="jn-note-${h.id}">${h.nom} : note</label>
          <textarea id="jn-note-${h.id}" class="jn-note" rows="1" maxlength="400" data-jn-note="${h.id}" placeholder="${h.note}">${esc(note)}</textarea>` : ""}
        ${h.id === "agregation" ? `<p class="jn-liens"><a href="${AGREG}#semaine" target="_blank" rel="noopener">Défis de la semaine</a>
          <a href="${AGREG}#prepa" target="_blank" rel="noopener">Prépa du mercredi</a></p>` : ""}
      </div>
      <a class="doc jn-aller" href="${h.lien()}"${h.dehors ? ' target="_blank" rel="noopener"' : ""}>${h.action}</a>
    </li>`;
  }
  function ligneCourse(o, iso) {
    const manuel = Number(jourTodo(o, iso).km) || 0;
    const c = courseDu(iso);
    const km = manuel + c.km;
    const fait = km >= OBJECTIF_KM;
    let semaine = 0;
    for (let k = 0; k < 7; k++) semaine += kmDu(o, ajouterJours(iso, -k));
    const relieCompte = MODE_TODO && !!compte.lire();
    const st = relieCompte ? strava.lire() : {};
    const relie = !!st.relie;
    const heure = (h) => (/^\d{2}:\d{2}$/.test(h || "") ? ` · ${Number(h.slice(0, 2))} h ${h.slice(3)}` : "");
    return `<li class="jn-hab jn-course${fait ? " fait" : ""}" data-hab="course">
      <span class="jn-case" aria-hidden="true">${icone.coche}</span>
      <div class="jn-corps">
        <p class="jn-nom">Course <span class="jn-objectif">objectif ${OBJECTIF_KM} km</span></p>
        ${relie ? (c.sorties.length ? `<ul class="jn-sorties">${c.sorties.map((x) => `<li><strong>${fr(x.n || "Course")}</strong> · ${km1(x.km)} km${x.min ? ` · ${x.min} min` : ""}${heure(x.h)}</li>`).join("")}</ul>`
          : '<p class="jn-info">Strava : pas encore de course aujourd’hui.</p>') : ""}
        <label class="jn-km">${relie ? "Sans la montre" : "Aujourd’hui"} <input type="text" inputmode="decimal" autocomplete="off" maxlength="5" data-jn-km
          value="${manuel ? km1(manuel) : ""}" placeholder="0"> km</label>
        <div class="jn-barre" role="img" aria-label="${km1(km)} km sur ${OBJECTIF_KM}"><span style="width:${Math.min(100, Math.round((km / OBJECTIF_KM) * 100))}%"></span></div>
        <p class="jn-info">${relie && c.km ? `Aujourd’hui : ${km1(km)} km · ` : ""}Sur 7 jours : ${km1(semaine)} km</p>
        ${relieCompte ? (relie ? `<p class="jn-liens jn-strava-relie">Strava relié${st.athlete ? ` (${esc(st.athlete)})` : ""}
            · <button type="button" class="grp-lien" data-jn-strava="actualiser">Actualiser</button>
            · <button type="button" class="grp-lien" data-jn-strava="delier">Délier</button></p>` : blocStrava(st)) : ""}
      </div>
    </li>`;
  }
  function ligneTache(t) {
    const auj = aujourdhui();
    const retard = t.echeance && !t.fait && t.echeance < auj;
    const meta = [nomCategorie(t.cat),
      t.fait ? `faite ${ilYa(t.fait)}` : t.echeance ? (retard ? `en retard : c’était pour le ${dateCourte(t.echeance)}` : t.echeance === auj ? "pour aujourd’hui" : `pour le ${dateCourte(t.echeance)}`) : "",
    ].filter(Boolean).join(" · ");
    return `<li class="jn-tache${t.fait ? " fait" : ""}${retard ? " retard" : ""}" data-tache="${esc(t.id)}">
      <button type="button" class="jn-case" data-jn-tache="${esc(t.id)}" aria-pressed="${!!t.fait}" aria-label="${esc(t.texte)} : ${t.fait ? "faite" : "à faire"}">${icone.coche}</button>
      <div class="jn-corps"><p class="jn-nom">${fr(t.texte)}</p><p class="jn-info">${meta}</p></div>
      <button type="button" class="jn-suppr" data-jn-suppr="${esc(t.id)}" aria-label="Supprimer : ${esc(t.texte)}">${icone.fermer}</button>
    </li>`;
  }
  // les tâches à faire d’abord (les plus pressées en tête), puis celles faites aujourd’hui
  const trierTaches = (l) => [...l].sort((a, b) => (a.echeance || "9999") < (b.echeance || "9999") ? -1 : (a.echeance || "9999") > (b.echeance || "9999") ? 1 : a.cree < b.cree ? -1 : 1);
  function listeTaches(o, cats) {
    const auj = aujourdhui();
    const a = o.taches.filter((t) => cats.includes(t.cat));
    const ouvertes = trierTaches(a.filter((t) => !t.fait));
    const duJour = a.filter((t) => t.fait === auj);
    const avant = a.filter((t) => t.fait && t.fait !== auj).sort((x, y) => (x.fait < y.fait ? 1 : -1)).slice(0, 30);
    return `${ouvertes.length || duJour.length ? `<ul class="jn-liste">${ouvertes.map(ligneTache).join("")}${duJour.map(ligneTache).join("")}</ul>` : ""}
      ${avant.length ? `<details class="jn-faites"><summary>Déjà faites (${avant.length})</summary><ul class="jn-liste">${avant.map(ligneTache).join("")}</ul></details>` : ""}`;
  }
  const formulaireTache = (cat, exemple) => `<form class="jn-ajout grp-form" data-jn-ajout>
      <label class="cache" for="jn-tache-${cat}">Nouvelle tâche</label>
      <input id="jn-tache-${cat}" name="texte" maxlength="200" required autocomplete="off" placeholder="${exemple}">
      <div class="jn-ajout-ligne">
        <label class="cache" for="jn-cat-${cat}">Sorte de tâche</label>
        <select id="jn-cat-${cat}" name="cat">${CATEGORIES.map(([k, n]) => `<option value="${k}"${k === cat ? " selected" : ""}>${n}</option>`).join("")}</select>
        <label class="cache" for="jn-ech-${cat}">Pour le (facultatif)</label>
        <input id="jn-ech-${cat}" type="date" name="echeance" min="${aujourdhui()}">
        <button type="submit" class="doc principal">Ajouter</button>
      </div>
    </form>`;
  function grilleSemaine(o, iso, prieres) {
    const jours = Array.from({ length: 7 }, (x, k) => ajouterJours(iso, k - 6));
    const initiale = (d) => jourDe(d).toLocaleDateString("fr-FR", { weekday: "short" }).replace(".", "");
    let faites = 0;
    o.taches.forEach((t) => { if (t.fait && t.fait >= jours[0]) faites++; });
    let km = 0;
    jours.forEach((d) => { km += kmDu(o, d); });
    return `<section class="jn-bloc jn-semaine" aria-labelledby="jn-semaine-titre">
        <h2 class="jn-titre" id="jn-semaine-titre">Ma semaine</h2>
        <div class="jn-grille-cadre"><table class="jn-grille">
          <thead><tr><th scope="col"><span class="cache">Habitude</span></th>${jours.map((d) =>
            `<th scope="col"${d === iso ? ' class="auj"' : ""}><abbr title="${esc(dateLongue(d))}">${initiale(d)}</abbr><span>${jourDe(d).getDate()}</span></th>`).join("")}</tr></thead>
          <tbody>${HABITUDES.map((h) => {
            const n = serieDe(o, h, prieres);
            return `<tr><th scope="row">${h.nom}${n > 1 ? `<small>${n} jours d’affilée</small>` : ""}</th>${jours.map((d) => {
              if (h.groupe !== "mission" && estSabbat(d)) return '<td class="sabbat"><span aria-label="sabbat">–</span></td>';
              return faitLe(o, d, h, prieres) ? `<td class="ok">${icone.coche}<span class="cache">fait</span></td>` : '<td><span aria-label="pas fait">·</span></td>';
            }).join("")}</tr>`;
          }).join("")}</tbody>
        </table></div>
        <p class="jn-info">Course : ${String(Math.round(km * 10) / 10).replace(".", ",")} km en 7 jours · ${pluriel(faites, "tâche faite", "tâches faites")}</p>
      </section>`;
  }

  // ---------- Ma journée reliée : connexion, bilan du soir, Strava ----------
  function blocRelier() {
    return `<section class="jn-bloc jn-relier" aria-labelledby="jn-relier-titre">
        <h2 class="jn-titre" id="jn-relier-titre">Relier tes applications</h2>
        <p>Connecte-toi une fois avec ton compte professeur du site SI, le même que pour l’agrégation. Ensuite, la prière, les versets et les études de Mission, ton entraînement à l’agrégation et tes courses Strava se cochent tout seuls ici, sur tous tes appareils, et Claude te fait le bilan du soir.</p>
        ${formulaireCompte("jn")}
      </section>`;
  }
  function ligneCompte() {
    const s = compte.lire();
    if (!s) return "";
    return `<p class="jn-compte">${icone.coche}<span>Relié à ${esc(s.email || "ton compte du site SI")} · <span data-etat-compte>${texteEtatCompte()}</span>
      · <button type="button" class="grp-lien" data-compte-sortir>Se déconnecter</button></span></p>`;
  }
  // le bilan du soir : à demander dès 18 h (le vendredi dès 15 h, avant le sabbat), fait tout seul à partir de 20 h
  function momentDuSoir(iso) {
    const d = new Date();
    const h = d.getHours() + d.getMinutes() / 60;
    const j = jourDe(iso).getDay();
    return { sabbat: j === 6, soir: j === 5 ? h >= 15 : h >= 18, auto: j === 5 ? h >= 16.5 : h >= 20 };
  }
  let bilanEnCours = "";
  let bilanErreur = "";
  const bilansTentes = new Set();
  function blocBilan(iso) {
    const b = bilanDu(iso);
    const m = momentDuSoir(iso);
    const enCours = bilanEnCours === iso;
    if (m.sabbat || (!b && !m.soir && !enCours)) return "";
    return `<section class="jn-bloc jn-bilan" aria-labelledby="jn-bilan-titre">
        <h2 class="jn-titre" id="jn-bilan-titre">Bilan du soir</h2>
        ${b ? `<div class="jn-bilan-texte">${b.t.split(/\n+/).filter((x) => x.trim()).map((x) => `<p>${fr(x.trim())}</p>`).join("")}</div>`
          : '<p class="jn-info">Claude fait le point sur ta journée : ce qui est fait, ce qui reste, la priorité de demain.</p>'}
        <p class="jn-bilan-pied">${enCours ? '<span class="jn-bilan-etat" role="status">Claude écrit ton bilan…</span>'
          : `${b && b.c ? `<span class="jn-info">Écrit par Claude à ${heureDe(b.c)}</span>` : ""}
            <button type="button" class="${b ? "grp-lien" : "doc principal"}" data-jn-bilan>${b ? "Refaire le bilan" : "Faire le bilan de ma journée"}</button>`}</p>
        ${bilanErreur && !enCours ? `<p class="jn-bilan-erreur" role="alert">${bilanErreur}</p>` : ""}
      </section>`;
  }
  async function faireBilan(iso) {
    if (bilanEnCours) return;
    bilanEnCours = iso;
    bilanErreur = "";
    if (redessiner) redessiner();
    try {
      await synchroniser();
      await synchroStrava(true);
      const r = await fonctionJournee({ action: "bilan", jour: iso });
      if (r && r.bilans && estObjet(r.bilans.e)) {
        const o = lireJson("mission.distant", {}, estObjet);
        o.bilans = r.bilans.e;
        ecrireSansSynchro("mission.distant", JSON.stringify(o));
      }
    } catch (e) {
      bilanErreur = e.statut === 0 ? "Pas de réseau : le bilan se fera quand tu seras connecté."
        : e.statut === 401 ? "Reconnecte-toi pour avoir ton bilan."
        : "Le bilan n’a pas pu être écrit. Réessaie dans un moment.";
    } finally {
      bilanEnCours = "";
      apresSynchro();
    }
  }
  // le bilan de la semaine : le dimanche soir (et le lundi, pour garder les priorités sous les yeux)
  const dimancheDe = (iso) => ajouterJours(iso, -jourDe(iso).getDay());
  let semaineEnCours = "";
  let semaineErreur = "";
  function blocSemaine(iso, demande) {
    const dim = dimancheDe(iso);
    const b = bilanSemaineDu(dim);
    const j = jourDe(iso).getDay();
    const soirDuDimanche = j === 0 && new Date().getHours() >= 18;
    const enCours = semaineEnCours === dim;
    if (!demande && !enCours && !(b && (j === 0 || j === 1)) && !soirDuDimanche) return "";
    return `<section class="jn-bloc jn-bilan jn-bilan-semaine" id="jn-bilan-semaine" aria-labelledby="jn-semaine-bilan-titre">
        <h2 class="jn-titre" id="jn-semaine-bilan-titre">Bilan de la semaine</h2>
        ${b ? `<div class="jn-bilan-texte">${b.t.split(/\n+/).filter((x) => x.trim()).map((x) => `<p>${fr(x.trim())}</p>`).join("")}</div>`
          : '<p class="jn-info">Claude fait le point sur ta semaine et te propose les priorités de la semaine qui commence.</p>'}
        <p class="jn-bilan-pied">${enCours ? '<span class="jn-bilan-etat" role="status">Claude écrit le bilan de ta semaine…</span>'
          : `${b && b.c ? `<span class="jn-info">Écrit par Claude le ${dateCourte(dim)} à ${heureDe(b.c)}</span>` : ""}
            ${j === 0 || !b ? `<button type="button" class="${b ? "grp-lien" : "doc principal"}" data-jn-semaine>${b ? "Refaire le bilan de la semaine" : "Faire le bilan de la semaine"}</button>` : ""}`}</p>
        ${semaineErreur && !enCours ? `<p class="jn-bilan-erreur" role="alert">${semaineErreur}</p>` : ""}
      </section>`;
  }
  async function faireBilanSemaine(iso) {
    const dim = dimancheDe(iso);
    if (semaineEnCours) return;
    semaineEnCours = dim;
    semaineErreur = "";
    if (redessiner) redessiner();
    try {
      await synchroniser();
      const r = await fonctionJournee({ action: "bilan-semaine", jour: dim });
      if (r && r.bilans && estObjet(r.bilans.e)) {
        const o = lireJson("mission.distant", {}, estObjet);
        o.bilans = r.bilans.e;
        ecrireSansSynchro("mission.distant", JSON.stringify(o));
      }
    } catch (e) {
      semaineErreur = e.statut === 0 ? "Pas de réseau : réessaie quand tu seras connecté." : "Le bilan de la semaine n’a pas pu être écrit. Réessaie dans un moment.";
    } finally {
      semaineEnCours = "";
      apresSynchro();
    }
  }
  // l'agrégation : les écrits qui approchent, les révisions du jour, le temps sur l'objectif
  // premiers jours des écrits (fenêtres officielles), quand le programme du site SI ne donne pas les dates saisies
  const ECRITS = [["l’interne", "2027-01-25", "interne"], ["l’externe", "2027-02-17", "externe"]];
  const OBJECTIFS_AGREG = [30, 45, 60, 90, 120, 150, 180];
  // les nuits de l'agrégation (programme du site SI, entrée n|nuits) : à Tahiti, les écrits se composent de nuit ;
  // ces soirs-là, les notifications arrivent au plus tard 30 min avant le début (fonction journee). Seuls les vrais
  // écrits comptent : Olivier ne fait pas les compositions de nuit du programme (1 h d'agrégation par jour).
  const NUITS = { composition: ["Composition de nuit", "la composition"], repetition: ["Répétition générale", "la répétition"], epreuve: ["Épreuve écrite", "l’épreuve"] };
  const tahitiDe = (u) => new Date(u - 10 * 3600000);
  const jourNuit = (u) => tahitiDe(u).toISOString().slice(0, 10);
  const heureNuit = (u) => { const t = tahitiDe(u); return `${t.getUTCHours()} h${t.getUTCMinutes() ? ` ${String(t.getUTCMinutes()).padStart(2, "0")}` : ""}`; };
  function nuitsAgreg() {
    const v = valeurDe(distant("agreg")["n|nuits"]);
    if (!estObjet(v) || !Array.isArray(v.l)) return [];
    return v.l.filter(estObjet).map((y) => ({ u: Number(y.u), d: Number(y.d), k: String(y.k || ""), n: String(y.n || "").slice(0, 60),
      c: String(y.c || ""), s: String(y.s || "").slice(0, 120), id: String(y.id || "").slice(0, 40) }))
      .filter((y) => Number.isFinite(y.u) && y.u > 1.7e12 && Number.isFinite(y.d) && y.d >= 30 && y.d <= 720 && y.k === "epreuve")
      .sort((a, b) => a.u - b.u);
  }
  function ligneNuit(iso) {
    const l = nuitsAgreg();
    const soir = l.find((y) => jourNuit(y.u) === iso && y.u + y.d * 60000 > Date.now());
    if (soir) {
      const [nom, la] = NUITS[soir.k];
      const lien = soir.id ? ` · <a href="${AGREG}#ecrits-compo-${encodeURIComponent(soir.id)}" target="_blank" rel="noopener">Composer au chronomètre</a>` : "";
      const notif = pushLocal().endpoint ? `<br><span class="jn-info">${fr(`Tes notifications arrivent avant ${heureNuit(soir.u - 30 * 60000)}, rien pendant ${la}.`)}</span>` : "";
      return `<p class="jn-nuit jn-nuit-soir"><strong>Ce soir, ${heureNuit(soir.u)} → ${heureNuit(soir.u + soir.d * 60000)}</strong> : ${esc(nom.toLowerCase())}${soir.n ? `, ${esc(soir.n)}` : ""}${soir.s ? ` · ${esc(soir.s)}` : ""}${lien}${notif}</p>`;
    }
    return "";
  }
  // le premier jour des écrits de chaque concours : dates saisies dans le programme, sinon fenêtre officielle
  function joursEcrits(iso) {
    const l = nuitsAgreg();
    return ECRITS.map(([n, d, c]) => {
      const e = l.filter((y) => y.k === "epreuve" && y.c === c);
      const a = e.find((y) => jourNuit(y.u) >= iso);
      return [n, a ? jourNuit(a.u) : e.length ? "" : d];
    }).filter(([, d]) => d).map(([n, d]) => [n, d, joursEntre(iso, d)]).filter(([, , j]) => j >= 0);
  }
  const objectifAgreg = (o) => { const n = Number((o.reglages || {}).agregMin); return n >= 10 && n <= 600 ? n : 60; };
  function blocAgregObjectif(o, iso) {
    if (!MODE_TODO || !compte.lire()) return "";
    const a = agregDu(iso);
    const obj = objectifAgreg(o);
    const dues = revisionsDues(iso);
    const ecrits = joursEcrits(iso);
    return `<div class="jn-agreg-objectif">
        ${ecrits.length ? `<p class="jn-ecrits">${ecrits.map(([n, d, j]) => `<span><strong>${j === 0 ? "Aujourd’hui" : `J−${j}`}</strong> écrits de ${n} (${dateCourte(d)})</span>`).join("")}</p>` : ""}
        ${ligneNuit(iso)}
        ${dues !== null ? `<p class="jn-revisions">${dues ? `<strong>${pluriel(dues, "question", "questions")}</strong> à réviser aujourd’hui` : "Aucune révision en retard"} ·
          <a href="${AGREG}#seance" target="_blank" rel="noopener">Séance du jour</a></p>` : ""}
        <div class="jn-barre" role="img" aria-label="${pluriel(a.min, "minute", "minutes")} sur ${obj}"><span style="width:${Math.min(100, Math.round((a.min / obj) * 100))}%"></span></div>
        <p class="jn-info">Aujourd’hui : ${a.min} min sur ${obj} ·
          <label>objectif <select data-jn-objectif aria-label="Objectif d’entraînement par jour">${OBJECTIFS_AGREG.map((n) => `<option value="${n}"${n === obj ? " selected" : ""}>${n}</option>`).join("")}</select> min par jour</label></p>
      </div>`;
  }
  // le travail qui attend sur le site SI
  const SUPERVISION = "https://si.ka-ilei.com/prof.html";
  function blocTravailSi() {
    if (!MODE_TODO || !compte.lire()) return "";
    const t = travailSi().d;
    if (!estObjet(t)) return "";
    const l = [["signalements", "erreur signalée par les élèves", "erreurs signalées par les élèves"],
      ["schemas", "schéma envoyé par un élève", "schémas envoyés par les élèves"],
      ["depots", "document de projet déposé", "documents de projet déposés"]]
      .filter(([k]) => estObjet(t[k]) && Number(t[k].n) > 0)
      .map(([k, s1, s2]) => `<li><a href="${SUPERVISION}" target="_blank" rel="noopener">${pluriel(Number(t[k].n), s1, s2)}</a>${t[k].niveaux ? ` <span class="jn-info">${esc(t[k].niveaux)}</span>` : ""}</li>`);
    return `<div class="jn-si"><p class="jn-si-titre">Sur le site SI</p>
        ${l.length ? `<ul class="jn-si-liste">${l.join("")}</ul>` : '<p class="jn-info">Rien ne t’attend sur le site SI.</p>'}</div>`;
  }
  // les notifications de cet appareil : rappel 19 h, bilan 20 h, bilan de la semaine dimanche 20 h 30 (avant 19 h 30
  // les soirs d'écrits de l'agrégation)
  const pushPossible = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  const enApplication = () => !!(navigator.standalone || (window.matchMedia && matchMedia("(display-mode: standalone)").matches));
  const pushLocal = () => lireJson("mission.push", {}, estObjet);
  let pushMessage = "";
  function blocNotifications() {
    if (!MODE_TODO || !compte.lire()) return "";
    const horaires = "Rappel à 19 h s’il manque la prière, le verset ou la course ; bilan du soir à 20 h ; bilan de la semaine le dimanche à 20 h 30. Le vendredi, 15 h 30 et 16 h 30 ; rien pendant le sabbat. Les soirs d’écrits de l’agrégation, tout arrive avant 19 h 30 et rien pendant l’épreuve.";
    let corps;
    if (!pushPossible()) {
      corps = `<p class="jn-info">${fr(horaires)}</p><p class="jn-info">Pour les recevoir sur l’iPhone, ouvre la Todolist depuis son icône de l’écran d’accueil (installée depuis <a href="todo.html">mission.ka-ilei.com/todo.html</a>), puis reviens ici.</p>`;
    } else if (Notification.permission === "denied") {
      corps = `<p class="jn-info">${fr(`Les notifications sont bloquées pour la Todolist : ${enApplication() ? "Réglages de l’iPhone → Notifications → Todolist" : "autorise-les dans les réglages du navigateur"}.`)}</p>`;
    } else if (pushLocal().endpoint && Notification.permission === "granted") {
      corps = `<p class="jn-info">${icone.coche} Activées sur cet appareil. ${fr(horaires)}</p>
        <p class="jn-liens"><button type="button" class="grp-lien" data-jn-push="essayer">Essayer</button>
          <button type="button" class="grp-lien" data-jn-push="couper">Couper</button></p>`;
    } else {
      corps = `<p class="jn-info">${fr(horaires)}</p><button type="button" class="doc principal" data-jn-push="activer">Activer les notifications</button>`;
    }
    return `<section class="jn-bloc jn-notifications" aria-labelledby="jn-notif-titre">
        <h2 class="jn-titre" id="jn-notif-titre">Notifications</h2>${corps}
        ${pushMessage ? `<p class="jn-bilan-erreur" role="status">${pushMessage}</p>` : ""}
      </section>`;
  }
  const versOctets = (b64) => { const t = b64.replace(/-/g, "+").replace(/_/g, "/"); const s = atob(t + "===".slice((t.length + 3) % 4)); return Uint8Array.from(s, (c) => c.charCodeAt(0)); };
  const avecDelai = (p, ms) => Promise.race([p, new Promise((ok, non) => setTimeout(() => non(new Error("DELAI")), ms))]);
  async function actionNotifications(quoi, b) {
    pushMessage = "";
    b.disabled = true;
    try {
      if (quoi === "activer") {
        // la demande d'autorisation d'abord, dans le geste (l'iPhone l'exige)
        const perm = await Notification.requestPermission();
        if (perm !== "granted") { if (redessiner) redessiner(); return; }
        const reg = await avecDelai(navigator.serviceWorker.ready, 10000);
        let cle = memoire.lire("mission.push.cle", "");
        if (!cle) { cle = (await fonctionJournee({ action: "push-cle" })).cle; ecrireSansSynchro("mission.push.cle", cle); }
        let sub = await reg.pushManager.getSubscription();
        if (!sub) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: versOctets(cle) });
        await fonctionJournee({ action: "push-abonner", abonnement: sub.toJSON(), appareil: `${enApplication() ? "application" : "navigateur"} · ${navigator.platform || ""}`.slice(0, 120) });
        ecrireSansSynchro("mission.push", JSON.stringify({ endpoint: sub.endpoint, quand: Date.now() }));
        bulle("Notifications activées");
      } else if (quoi === "essayer") {
        const r = await fonctionJournee({ action: "push-essai" });
        bulle(r && r.envoyes ? "Notification envoyée" : "Aucun appareil n’a reçu la notification");
      } else if (quoi === "couper") {
        const reg = await avecDelai(navigator.serviceWorker.ready, 10000);
        const sub = await reg.pushManager.getSubscription();
        const ep = (sub && sub.endpoint) || pushLocal().endpoint;
        if (ep) await fonctionJournee({ action: "push-desabonner", endpoint: ep });
        if (sub) await sub.unsubscribe();
        effacer("mission.push");
        bulle("Notifications coupées sur cet appareil");
      }
    } catch (e) {
      pushMessage = e && e.statut === 0 ? "Pas de réseau : réessaie quand tu seras connecté."
        : e && e.message === "DELAI" ? "La Todolist doit être ouverte depuis son icône, en ligne, pour activer les notifications."
        : "Les notifications n’ont pas pu être réglées. Réessaie dans un moment.";
    }
    if (redessiner) redessiner();
  }
  // un toucher sur une notification : la page dite (le service worker l'envoie à la fenêtre déjà ouverte)
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", (e) => {
      const d = e.data || {};
      if (d && d.sorte === "aller" && typeof d.hash === "string" && /^#\/[a-z/-]*$/.test(d.hash)) location.hash = d.hash;
    });
  }

  // Strava : l’application d’Olivier (ses clés collées par lui), puis « Autoriser » chez Strava
  const DOMAINE_RAPPEL = SUPA.url.replace(/^https?:\/\//, "");
  let stravaUrl = "";
  function blocStrava(st) {
    return `<details class="jn-strava"${stravaUrl ? " open" : ""}>
        <summary>Relier Strava : tes courses arriveront toutes seules</summary>
        <ol class="jn-etapes">
          <li>Ouvre <a href="https://www.strava.com/settings/api" target="_blank" rel="noopener">strava.com/settings/api</a>, connecté à Strava, et crée ton application :
            <dl class="jn-champs">
              <div><dt>Nom</dt><dd>Todolist</dd></div>
              <div><dt>Catégorie</dt><dd>Autre</dd></div>
              <div><dt>Site web</dt><dd><code>https://mission.ka-ilei.com</code></dd></div>
              <div><dt>Domaine de rappel</dt><dd><code>${DOMAINE_RAPPEL}</code> <button type="button" class="grp-lien" data-copier="${DOMAINE_RAPPEL}">Copier</button></dd></div>
              <div><dt>Icône</dt><dd><a href="assets/icones/todo-512.png" download="todolist.png">celle de la Todolist</a></dd></div>
            </dl></li>
          <li>Recopie ici l’ID client et le secret client que Strava affiche.</li>
        </ol>
        <form class="grp-form jn-strava-form" data-jn-strava-form>
          <label for="jn-strava-client">ID client</label>
          <input id="jn-strava-client" name="client" inputmode="numeric" autocomplete="off" required pattern="[0-9]{1,12}">
          <label for="jn-strava-secret">Secret client</label>
          <input id="jn-strava-secret" name="secret" autocomplete="off" autocapitalize="off" spellcheck="false" required minlength="20">
          <button type="submit" class="doc principal">Enregistrer</button>
          <p class="compte-erreur" role="alert" hidden></p>
        </form>
        ${stravaUrl ? `<p class="jn-strava-aller"><strong>Dernière étape :</strong> <a class="doc principal" href="${esc(stravaUrl)}" target="_blank" rel="noopener">Autoriser dans Strava</a>
            Laisse cochées les cases qui donnent accès à tes activités, puis reviens ici.</p>`
          : st.appli ? '<p class="jn-info">Ton application Strava est déjà enregistrée : <button type="button" class="grp-lien" data-jn-strava="autoriser">l’autoriser à nouveau</button>.</p>' : ""}
      </details>`;
  }
  async function enregistrerStrava(f) {
    const err = f.querySelector(".compte-erreur");
    const b = f.querySelector("[type=submit]");
    err.hidden = true;
    b.disabled = true;
    try {
      const r = await fonctionJournee({ action: "strava-cles", client_id: f.client.value.trim(), client_secret: f.secret.value.trim() });
      strava.ecrire({ ...strava.lire(), appli: true });
      stravaUrl = (r && r.url) || "";
      if (redessiner) redessiner();
    } catch (x) {
      err.textContent = x.message === "CLES" ? "L’ID client est un nombre, et le secret client une suite de 40 lettres et chiffres : vérifie-les."
        : x.statut === 0 ? "Pas de réseau : réessaie quand tu seras connecté."
        : "Strava n’a pas pu être enregistré. Réessaie dans un moment.";
      err.hidden = false;
      b.disabled = false;
    }
  }
  async function actionStrava(quoi, b) {
    if (quoi === "delier" && !b.dataset.confirmer) {
      b.dataset.confirmer = "1";
      b.textContent = "Toucher encore pour délier";
      setTimeout(() => { if (b.isConnected) { delete b.dataset.confirmer; b.textContent = "Délier"; } }, 4000);
      return;
    }
    b.disabled = true;
    try {
      if (quoi === "actualiser") bulle((await synchroStrava(true)) ? "Courses mises à jour" : "Rien de nouveau sur Strava");
      else if (quoi === "autoriser") stravaUrl = (await fonctionJournee({ action: "strava-autoriser" })).url || "";
      else if (quoi === "delier") { await fonctionJournee({ action: "strava-delier" }); strava.ecrire({}); stravaUrl = ""; bulle("Strava délié"); }
    } catch (e) {
      bulle(e.statut === 0 ? "Pas de réseau" : "Strava ne répond pas : réessaie dans un moment");
    }
    if (redessiner) redessiner();
  }

  function journeePage(arg) {
    document.title = MODE_TODO ? "Ma journée — Todolist" : "Ma journée — Mission";
    const iso = aujourdhui();
    app.innerHTML = '<div class="page page-journee"></div>';
    const page = app.querySelector(".page-journee");
    const dessiner = () => {
      const sig = signaux(iso);
      // ce que Mission a vu aujourd’hui reste coché dans l’historique
      let o = todo.lire();
      const aGarder = ["verset", "meditation"].filter((k) => sig[k] && !(jourTodo(o, iso).faits || {})[k]);
      if (aGarder.length) o = todo.maj((x) => { const j = x.jours[iso] = jourTodo(x, iso); j.faits = { ...(j.faits || {}) }; aGarder.forEach((k) => { j.faits[k] = "auto"; }); });
      const prieres = joursDePriere();
      const sabbat = estSabbat(iso);
      const habs = HABITUDES.filter((h) => !sabbat || h.groupe === "mission");
      const n = habs.filter((h) => (sig[h.id] ? true : faitLe(o, iso, h, prieres))).length;
      const part = habs.length ? n / habs.length : 0;
      page.innerHTML = `
        <header class="jn-tete">
          <div>
            <p class="jn-date">${dateLongue(iso)}</p>
            <h1 class="titre-page" tabindex="-1">Ma journée</h1>
          </div>
          <div class="jn-anneau${n === habs.length ? " complet" : ""}" role="img" aria-label="${n} sur ${habs.length} fait${n > 1 ? "s" : ""} aujourd’hui">
            <svg viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="19"/><circle class="jn-anneau-plein" cx="22" cy="22" r="19"
              style="stroke-dasharray:${(part * 119.38).toFixed(2)} 119.38"/></svg>
            <span><strong>${n}</strong>/${habs.length}</span>
          </div>
        </header>
        ${MODE_TODO ? (compte.lire() ? blocSemaine(iso, arg === "semaine") + blocBilan(iso) : blocRelier()) : ""}
        <section class="jn-bloc" aria-labelledby="jn-mission">
          <h2 class="jn-titre" id="jn-mission">Mission</h2>
          <ul class="jn-liste">${HABITUDES.filter((h) => h.groupe === "mission").map((h) => ligneHabitude(h, o, iso, sig)).join("")}</ul>
        </section>
        ${sabbat ? `<section class="jn-bloc jn-sabbat"><h2 class="jn-titre">Sabbat</h2>
            <p>Un jour de repos et de communion avec Dieu : ni travail, ni entraînement, ni course aujourd’hui.</p></section>`
          : `<section class="jn-bloc" aria-labelledby="jn-agreg">
            <h2 class="jn-titre" id="jn-agreg">Agrégation</h2>
            ${blocAgregObjectif(o, iso)}
            <ul class="jn-liste">${ligneHabitude(HABITUDES.find((h) => h.id === "agregation"), o, iso, sig, aideAgreg(iso))}</ul>
            ${listeTaches(o, ["agregation"])}
          </section>
          <section class="jn-bloc" aria-labelledby="jn-course">
            <h2 class="jn-titre" id="jn-course">Course</h2>
            <ul class="jn-liste">${ligneCourse(o, iso)}</ul>
          </section>
          <section class="jn-bloc" aria-labelledby="jn-travail">
            <h2 class="jn-titre" id="jn-travail">Travail</h2>
            ${blocTravailSi()}
            ${listeTaches(o, ["correction", "preparation", "autre"])}
            ${formulaireTache("correction", "Corriger des copies, préparer un cours…")}
          </section>`}
        ${grilleSemaine(o, iso, prieres)}
        ${blocNotifications()}
        ${MODE_TODO ? ligneCompte() : ""}`;
      page.querySelectorAll(".jn-note").forEach(ajusterNote);
    };
    redessiner = dessiner;
    // une note s’agrandit avec son texte
    function ajusterNote(t) { t.style.height = "auto"; t.style.height = `${Math.min(t.scrollHeight + 2, 240)}px`; }
    const cocher = (id, valeur) => todo.maj((o) => {
      const j = o.jours[iso] = jourTodo(o, iso);
      j.faits = { ...(j.faits || {}) };
      if (valeur) j.faits[id] = true; else delete j.faits[id];
    });
    const garderFocus = (sel) => { const el = page.querySelector(sel); if (el) el.focus({ preventScroll: true }); };
    page.addEventListener("click", (e) => {
      if (e.target.closest("[data-jn-bilan]")) { faireBilan(iso); return; }
      if (e.target.closest("[data-jn-semaine]")) { faireBilanSemaine(iso); return; }
      const pu = e.target.closest("[data-jn-push]");
      if (pu) { actionNotifications(pu.dataset.jnPush, pu); return; }
      const sv = e.target.closest("[data-jn-strava]");
      if (sv) { actionStrava(sv.dataset.jnStrava, sv); return; }
      const cp = e.target.closest("[data-copier]");
      if (cp) { copierTexte(cp.dataset.copier); bulle("Copié"); return; }
      const c = e.target.closest("[data-jn-cocher]");
      if (c) {
        cocher(c.dataset.jnCocher, c.getAttribute("aria-pressed") !== "true");
        dessiner();
        garderFocus(`[data-jn-cocher="${c.dataset.jnCocher}"]`);
        return;
      }
      const t = e.target.closest("[data-jn-tache]");
      if (t) {
        const id = t.dataset.jnTache;
        const faite = t.getAttribute("aria-pressed") === "true";
        todo.maj((o) => { const x = o.taches.find((y) => y.id === id); if (x) x.fait = faite ? "" : aujourdhui(); });
        if (!faite) bulle("Tâche faite");
        dessiner();
        garderFocus(`[data-jn-tache="${CSS.escape(id)}"]`);
        return;
      }
      const s = e.target.closest("[data-jn-suppr]");
      if (s) {
        // deux touchers, pour ne pas effacer une tâche par erreur
        if (!s.dataset.confirmer) {
          s.dataset.confirmer = "1";
          s.setAttribute("aria-label", "Toucher encore pour supprimer");
          setTimeout(() => { if (s.isConnected) delete s.dataset.confirmer; }, 4000);
          return;
        }
        const id = s.dataset.jnSuppr;
        todo.maj((o) => { o.taches = o.taches.filter((y) => y.id !== id); });
        bulle("Tâche supprimée");
        dessiner();
      }
    });
    let minuterie = 0;
    page.addEventListener("input", (e) => {
      const t = e.target.closest("[data-jn-note]");
      if (!t) return;
      ajusterNote(t);
      clearTimeout(minuterie);
      minuterie = setTimeout(() => {
        const id = t.dataset.jnNote;
        const v = t.value.trim();
        todo.maj((o) => {
          const j = o.jours[iso] = jourTodo(o, iso);
          j.notes = { ...(j.notes || {}), [id]: v };
          if (v) j.faits = { ...(j.faits || {}), [id]: (j.faits || {})[id] || true }; // écrire, c’est l’avoir fait
        });
        const li = t.closest(".jn-hab");
        if (v && li && !li.classList.contains("fait")) {
          li.classList.add("fait");
          const b = li.querySelector("[data-jn-cocher]");
          if (b) b.setAttribute("aria-pressed", "true");
        }
      }, 500);
    });
    page.addEventListener("change", (e) => {
      const ob = e.target.closest("[data-jn-objectif]");
      if (ob) {
        const n = Number(ob.value);
        if (OBJECTIFS_AGREG.includes(n)) todo.maj((o) => { o.reglages = { ...(o.reglages || {}), agregMin: n }; });
        dessiner();
        garderFocus("[data-jn-objectif]");
        return;
      }
      const k = e.target.closest("[data-jn-km]");
      if (!k) return;
      const v = Math.max(0, Math.min(100, Number(String(k.value).replace(",", ".")) || 0));
      todo.maj((o) => { const j = o.jours[iso] = jourTodo(o, iso); j.km = Math.round(v * 10) / 10; });
      if (v >= OBJECTIF_KM) bulle(`${String(v).replace(".", ",")} km : objectif atteint !`);
      dessiner();
    });
    page.addEventListener("submit", (e) => {
      const sf = e.target.closest("[data-jn-strava-form]");
      if (sf) { e.preventDefault(); enregistrerStrava(sf); return; }
      const f = e.target.closest("[data-jn-ajout]");
      if (!f) return;
      e.preventDefault();
      const texte = f.texte.value.trim();
      if (!texte) return;
      const cat = CATEGORIES.some(([k]) => k === f.cat.value) ? f.cat.value : "autre";
      const echeance = /^\d{4}-\d{2}-\d{2}$/.test(f.echeance.value) ? f.echeance.value : "";
      todo.maj((o) => { o.taches.push({ id: `t${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, texte: texte.slice(0, 200), cat, echeance, fait: "", cree: aujourdhui() }); });
      bulle(cat === "agregation" ? "Ajoutée à l’agrégation" : "Tâche ajoutée");
      dessiner();
      garderFocus("[data-jn-ajout] [name=texte]");
    });
    dessiner();
    if (arg === "semaine") { const b = page.querySelector("#jn-bilan-semaine"); if (b) b.scrollIntoView({ block: "start" }); }
    // le soir, le bilan se fait tout seul à l’ouverture (une fois), avec les données du jour à jour
    if (MODE_TODO && compte.lire() && momentDuSoir(iso).auto && !bilanDu(iso) && !bilansTentes.has(iso) && navigator.onLine !== false) {
      bilansTentes.add(iso);
      setTimeout(() => { if (redessiner === dessiner) faireBilan(iso); }, 1500);
    }
    // le dimanche soir (à partir de 20 h 30), le bilan de la semaine aussi
    const h = new Date().getHours() + new Date().getMinutes() / 60;
    if (MODE_TODO && compte.lire() && jourDe(iso).getDay() === 0 && h >= 20.5 && !bilanSemaineDu(iso) && !bilansTentes.has(`s|${iso}`) && navigator.onLine !== false) {
      bilansTentes.add(`s|${iso}`);
      setTimeout(() => { if (redessiner === dessiner) faireBilanSemaine(iso); }, 5000);
    }
    return true;
  }
  // l’agrégation commencée mais pas encore une séance : où on en est
  function aideAgreg(iso) {
    const a = agregDu(iso);
    if (agregFaite(a) || !(a.min || a.q)) return "";
    return `Aujourd’hui : ${texteAgreg(a)}. Une séance compte à partir de 15 minutes ou de 10 questions.`;
  }
  // la Todolist : son accueil est la journée, ses onglets Ma journée, Prière, Études, Chercher
  if (MODE_TODO) {
    document.body.classList.add("mode-todo");
    const nom = document.querySelector(".marque-nom");
    const sous = document.querySelector(".marque-sous");
    if (nom) nom.textContent = "Todolist";
    if (sous) sous.textContent = "Mission · agrégation · course · travail";
    const marque = document.querySelector(".marque");
    if (marque) marque.setAttribute("aria-label", "Todolist, ma journée");
    const accueilOnglet = document.querySelector('.onglets [data-onglet="accueil"]');
    if (accueilOnglet) {
      accueilOnglet.dataset.onglet = "journee";
      accueilOnglet.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="3.5" width="16" height="17" rx="2.5"/><path d="m7.5 8.5 1.5 1.5 3-3M7.5 14.5l1.5 1.5 3-3M14 9h3M14 15h3"/></svg>Ma journée';
    }
    const shorts = document.querySelector('.onglets [data-onglet="shorts"]');
    if (shorts) {
      shorts.dataset.onglet = "etudes";
      shorts.setAttribute("href", "#/etudes");
      shorts.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 11.2 12 4.2l8.5 7M6 9.5V20h4.5v-5.5h3V20H18V9.5"/></svg>Études';
    }
  }

  // ---------- autour d’un passage biblique : l’apprendre par cœur, les études qui le citent (donnees/versets.json) ----------
  const VERSION_VERSETS = "21";
  let indexVersets = null;
  function chargerIndexVersets() {
    if (!indexVersets) {
      indexVersets = fetch(`donnees/versets.json?v=${VERSION_VERSETS}`).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); });
      indexVersets.catch(() => { indexVersets = null; });
    }
    return indexVersets;
  }
  function etudesDuPassage(ix, seg, sauf) {
    const score = new Map();
    const compter = (cle, poids) => (ix.r[cle] || []).forEach((n) => score.set(n, (score.get(n) || 0) + poids));
    seg.forEach((x) => {
      for (let c = x.c1; c <= x.c2; c++) {
        compter(`${x.livre}.${c}`, 0.5);
        if (!x.v1) continue;
        const de = c === x.c1 ? x.v1 : 1;
        const a = c === x.c2 ? x.v2 : 180;
        for (let v = de; v <= a; v++) compter(`${x.livre}.${c}.${v}`, 1);
      }
    });
    const ici = sauf && documents.get(sauf);
    return [...score.entries()]
      .filter(([n]) => { const e = documents.get(ix.e[n][0]); return e && !(ici && ici.l && e.l === ici.l); })
      .sort((a, b) => b[1] - a[1] || a[0] - b[0])
      .map(([n]) => ix.e[n]);
  }
  function brancherBiblePlus(panneau, fCourant, signal) {
    const plus = panneau.querySelector(".bible-plus");
    if (!plus) return;
    panneau.addEventListener("passage", (ev) => {
      const { seg, titre: t, texte: tx, versets: nb } = ev.detail;
      const jeton = {};
      plus.jeton = jeton;
      plus.hidden = false;
      const deja = !!versets.lire().appris[t];
      plus.innerHTML = `${nb <= 8 ? `<button type="button" class="bible-apprendre" data-apprendre${deja ? " disabled" : ""}>${icone.cartes}<span>${deja ? "Dans mes versets à mémoriser" : "Apprendre par cœur"}</span></button>` : ""}
        <div class="bible-etudes"></div>`;
      const b = plus.querySelector("[data-apprendre]");
      if (b) b.addEventListener("click", () => {
        apprendre(t, tx, "perso");
        b.disabled = true;
        b.querySelector("span").textContent = "Dans mes versets à mémoriser";
        bulle(`${t} : à revoir dans « Mémoriser les versets »`);
      });
      chargerIndexVersets().then((ix) => {
        if (plus.jeton !== jeton) return;
        const liste = etudesDuPassage(ix, seg, fCourant);
        if (!liste.length) return;
        const ligne = ([f, titre, serie]) => `<li><a href="#/lire/${esc(f)}"><strong>${fr(titre)}</strong><span>${fr(serie)}</span></a></li>`;
        const zoneE = plus.querySelector(".bible-etudes");
        zoneE.innerHTML = `<h3 class="bible-etudes-titre">${fCourant ? "Dans d’autres études" : "Dans les études"} <span>${liste.length}</span></h3>
          <ul class="bible-etudes-liste">${liste.slice(0, 5).map(ligne).join("")}</ul>
          ${liste.length > 5 ? `<button type="button" class="grp-lien" data-tout>Voir les ${liste.length} études</button>` : ""}`;
        const tout = zoneE.querySelector("[data-tout]");
        if (tout) tout.addEventListener("click", () => { zoneE.querySelector("ul").innerHTML = liste.map(ligne).join(""); tout.remove(); });
      }).catch(() => {});
    }, signal ? { signal } : undefined);
  }

  // ---------- sans réseau : ce qui est gardé sur l’appareil ----------
  // D’office (« garde », plus bas) : le texte de toutes les études et leurs images, la Bible, la recherche, le lecteur
  // PDF et les documents courts qui n’ont pas de mode lecture. Le service (sw.js) range ce qu’il voit passer dans le
  // cache « mission-contenu » ; les documents, eux, y sont rangés d’ici.
  // À la demande (bouton « Garder hors ligne » d’une série, cache « mission-hors-ligne ») : les grandes images de la
  // série et ses documents sans mode lecture. C’est le seul moyen pour une série lourde (des présentations : 185 Mo),
  // qui n’est jamais prise d’office.
  const CACHE_HORS_LIGNE = "mission-hors-ligne";
  const CACHE_CONTENU = "mission-contenu";
  const horsLigne = {
    lire: () => lireJson("mission.horsligne", {}, (o) => typeof o === "object" && !Array.isArray(o)),
    maj(f) { const o = this.lire(); f(o); memoire.ecrire("mission.horsligne", JSON.stringify(o)); },
  };
  const docsDe = (s) => [...s.lecons.flatMap((l) => [...l.docs, ...(l.jours || []).flatMap((j) => j.docs)]), ...s.ressources];
  const docsAvecTexte = (s) => [...new Set(docsDe(s).map((d) => d.f).filter((f) => f && aTexte(f)))];
  // les documents sans mode lecture (présentations, PDF seuls) : c’est leur PDF qu’il faut garder pour les ouvrir sans réseau
  const docsSansTexte = (s) => [...new Map(docsDe(s).filter((d) => d.f && !aTexte(d.f)).map((d) => [d.f, d])).values()];
  const poidsDe = (docs) => docs.reduce((t, d) => t + (d.o || 0), 0);
  // au-delà de ce poids de documents sans mode lecture, une série n’est pas prise d’office : elle se garde à la demande
  const LOURD = 12e6;
  const serieLourde = (s) => poidsDe(docsSansTexte(s)) > LOURD;
  // le lecteur PDF et ce qu’il charge en route (langue, décodeurs d’images, polices de secours)
  const FICHIERS_LECTEUR = [
    ...["pdf.min.js", "pdf.worker.min.js", "pdf_viewer.min.js", "pdf_viewer.min.css"].map((f) => `lecteur/${f}?v=${VERSION_PDFJS}`),
    ...["locale/locale.json", "locale/fr/viewer.ftl", "wasm/openjpeg.wasm", "wasm/openjpeg_nowasm_fallback.js", "wasm/qcms_bg.wasm",
      "wasm/jbig2.wasm", "wasm/jbig2_nowasm_fallback.js", "iccs/CGATS001Compat-v2-micro.icc",
      ...["FoxitDingbats.pfb", "FoxitFixed.pfb", "FoxitFixedBold.pfb", "FoxitFixedBoldItalic.pfb", "FoxitFixedItalic.pfb", "FoxitSerif.pfb",
        "FoxitSerifBold.pfb", "FoxitSerifBoldItalic.pfb", "FoxitSerifItalic.pfb", "FoxitSymbol.pfb", "LiberationSans-Bold.ttf",
        "LiberationSans-BoldItalic.ttf", "LiberationSans-Italic.ttf", "LiberationSans-Regular.ttf"].map((f) => `standard_fonts/${f}`),
    ].map((f) => `lecteur/${f}`),
  ];
  const delai = (ms) => (window.AbortSignal && AbortSignal.timeout ? AbortSignal.timeout(ms) : undefined);
  const absent = (e) => /^(404|410)$/.test(String((e && e.message) || ""));      // le fichier n’est pas sur le site
  // la copie gardée d’un document est-elle celle d’aujourd’hui ? Un PDF refait garde son adresse ; sa taille, elle, change.
  const memeDocument = (r, d) => !!r && (!d.o || !r.headers.get("content-length") || Number(r.headers.get("content-length")) === d.o);
  // Range un document sur l’appareil. S’il a été refait, l’ancienne copie est d’abord retirée de tous les caches (sinon le
  // service la rendrait à la place de la nouvelle) ; elle est remise si le téléchargement échoue.
  async function rangerDocument(cache, u, telecharger) {
    const ancienne = await caches.match(u), corps = ancienne ? await ancienne.blob() : null;
    if (ancienne) await Promise.all((await caches.keys()).map(async (k) => (await caches.open(k)).delete(u)));
    try {
      await cache.put(u, await telecharger());
    } catch (e) {
      if (corps) await cache.put(u, new Response(corps, { status: 200, headers: ancienne.headers })).catch(() => {});
      throw e;
    }
  }
  // Une demande au réseau, refaite deux fois si elle échoue (connexion refermée en route, serveur qui fait patienter) :
  // sur un millier de fichiers demandés d’affilée, il y en a toujours un ou deux. signal : pour arrêter (sinon 45 s d’attente au plus).
  async function demander(u, signal, essais = 3) {
    for (let k = 1; ; k++) {
      try {
        const r = await fetch(u, { signal: signal || delai(45000) });
        if (r.ok || r.status === 404 || r.status === 410 || k >= essais) return r;
      } catch (e) {
        if (k >= essais || (signal && signal.aborted) || navigator.onLine === false) throw e;
      }
      await new Promise((ok) => setTimeout(ok, 1500 * k));
    }
  }
  // un fichier pris par le réseau s’il n’est pas déjà gardé, et lu jusqu’au bout : le service le range dans « mission-contenu »
  async function prendre(u, signal, commeTexte) {
    let r = await caches.match(u);
    if (r && !commeTexte) return null;
    if (!r) {
      r = await demander(u, signal);
      if (!r.ok) throw new Error(String(r.status));
      // réseau trop lent : le service a répondu avec l’ancienne version du texte (sw.js) ; la nouvelle n’est pas encore là
      if (r.url && new URL(r.url).search !== new URL(u, document.baseURI).search) throw new Error("ancienne");
    }
    return commeTexte ? r.text() : r.arrayBuffer().then(() => null);
  }
  // Un document téléchargé en entier, en disant ce qui arrive (suivi : octets reçus), rendu prêt à ranger dans un cache.
  // Un téléchargement coupé en route repart du début, deux fois au plus (ce qui était arrivé est décompté du suivi).
  // signal : un signal d’arrêt, ou une fonction qui en donne un neuf à chaque essai (délai d’attente).
  async function telechargerFichier(u, signal, suivi, essais = 3) {
    for (let k = 1; ; k++) {
      const s = typeof signal === "function" ? signal() : signal;
      let recus = 0;
      try {
        return await telechargerUneFois(u, s, (n) => { recus += n; if (suivi) suivi(n); });
      } catch (e) {
        if (k >= essais || absent(e) || (s && s.aborted && typeof signal !== "function") || navigator.onLine === false) throw e;
        if (suivi) suivi(-recus);
        await new Promise((ok) => setTimeout(ok, 2000 * k));
      }
    }
  }
  async function telechargerUneFois(u, signal, suivi) {
    const r = await fetch(u, { signal, cache: "no-cache" });      // « no-cache » : la copie du navigateur est vérifiée auprès du site
    if (!r.ok) throw new Error(String(r.status));
    const type = r.headers.get("content-type") || "application/pdf";
    let corps;
    if (r.body && r.body.getReader) {
      const flux = r.body.getReader(), morceaux = [];
      for (;;) {
        const { done, value } = await flux.read();
        if (done) break;
        morceaux.push(value);
        if (suivi) suivi(value.byteLength);
      }
      corps = new Blob(morceaux, { type });
    } else {
      corps = await r.blob();
      if (suivi) suivi(corps.size);
    }
    return new Response(corps, { status: 200, headers: { "Content-Type": type, "Content-Length": String(corps.size), "Accept-Ranges": "bytes" } });
  }

  function etatHorsLigne(s) {
    const x = horsLigne.lire()[s.id];
    if (!x) return { garde: false };
    const u = new Set(x.u || []);
    // à jour : chaque texte de la série, à son adresse d’aujourd’hui, et chaque document sans mode lecture sont gardés
    const aJour = !x.partiel && docsAvecTexte(s).every((f) => u.has(adresseLecture(f))) && docsSansTexte(s).every((d) => u.has(fichierPdf(d)));
    return { ...x, garde: true, aJour };
  }
  const gardesEnCours = new Map();      // série en cours de téléchargement → { texte, arret, debut }
  function boutonHorsLigne(s) {
    const pdfs = docsSansTexte(s);
    if (!("caches" in window) || (!docsAvecTexte(s).length && !pdfs.length)) return "";
    const bouton = (action, dessin, texte, plus = "") =>
      `<button type="button" class="serie-outil" data-hors-ligne="${action}"${plus}>${dessin}<span>${texte}</span></button>`;
    const cours = gardesEnCours.get(s.id);
    if (cours) return bouton("arreter", icone.horsLigne, esc(cours.texte), ' aria-busy="true"');
    const e = etatHorsLigne(s), lourde = serieLourde(s);
    const dOffice = garde.etat.fini && !lourde;      // tout ce que la série contient est déjà gardé d’office
    if (e.garde && e.partiel) return bouton("garder", icone.horsLigne, `Reprendre (${e.fait || 0} sur ${e.sur || pdfs.length} gardé${e.fait > 1 ? "s" : ""})`);
    if (e.garde && (e.aJour || dOffice)) return bouton("retirer", icone.coche, `Hors ligne · ${taille(e.o)} · Retirer`, ' aria-pressed="true"');
    if (e.garde) return bouton("garder", icone.horsLigne, "Mettre à jour (hors ligne)");
    if (dOffice) return `<span class="serie-outil serie-gardee">${icone.coche}<span>Lisible sans réseau</span></span>`;
    // le poids annoncé : celui des documents à télécharger (le texte des études, lui, est léger)
    return bouton("garder", icone.horsLigne, `Garder hors ligne${lourde ? ` (${taille(poidsDe(pdfs))})` : ""}`);
  }
  async function garderHorsLigne(s) {
    if (gardesEnCours.has(s.id)) return;
    const cours = { texte: "Préparation…", arret: new AbortController(), debut: Date.now() };
    gardesEnCours.set(s.id, cours);
    const { signal } = cours.arret;
    const dire = (t) => {
      cours.texte = t;
      document.querySelectorAll(`.serie-hors-ligne[data-serie="${s.id}"] [data-hors-ligne] span`).forEach((x) => { x.textContent = t; });
    };
    majGarde();
    const docs = docsAvecTexte(s), pdfs = docsSansTexte(s), besoin = poidsDe(pdfs), lourde = besoin > LOURD;
    const ancien = horsLigne.lire()[s.id];
    const gardees = [];
    let octets = 0, fait = 0, verrou = null, c = null;
    try {
      if (lourde && navigator.storage && navigator.storage.estimate) {
        const { quota, usage } = await navigator.storage.estimate();
        if (quota && quota - (usage || 0) < besoin * 1.05) throw Object.assign(new Error("place"), { name: "QuotaExceededError" });
      }
      // un long téléchargement : l’écran reste allumé, sinon le téléphone se met en veille et le coupe
      // (demandé sans attendre la réponse : rien ne doit retenir le téléchargement)
      if (lourde && navigator.wakeLock) {
        navigator.wakeLock.request("screen").then((v) => { if (gardesEnCours.get(s.id) === cours) verrou = v; else v.release().catch(() => {}); }).catch(() => {});
      }
      c = await caches.open(CACHE_HORS_LIGNE);
      const images = new Set([photoSerie(s), ...s.lecons.map((l) => l.image)].filter(Boolean).map((n) => `assets/images/${encodeURIComponent(n)}.webp`));
      for (let k = 0; k < docs.length; k++) {
        dire(`Études : ${k + 1} sur ${docs.length}…`);
        const u = adresseLecture(docs[k]);
        const r = await fetch(u, { signal });
        if (!r.ok) throw new Error(String(r.status));
        const h = await r.clone().text();
        await c.put(u, r);
        gardees.push(u);
        octets += new Blob([h]).size;
        (h.match(/src="lecture\/[^"]+"/g) || []).forEach((m) => images.add(m.slice(5, -1)));
      }
      const liste = [...images];
      for (let k = 0; k < liste.length; k++) {
        dire(`Images : ${k + 1} sur ${liste.length}…`);
        const r = await fetch(liste[k], { signal }).catch((e) => { if (signal.aborted) throw e; return null; });
        if (!r || !r.ok) continue;
        octets += Number(r.headers.get("content-length")) || (await r.clone().blob()).size;
        await c.put(liste[k], r);
        gardees.push(liste[k]);
      }
      // les documents sans mode lecture : leur PDF entier, et le lecteur PDF pour les ouvrir sans réseau
      if (pdfs.length) {
        dire("Lecteur de documents…");
        await Promise.all(FICHIERS_LECTEUR.map((u) => prendre(u, signal).catch((e) => { if (signal.aborted) throw e; })));
        let recus = 0, vu = 0;
        const avance = () => (lourde ? `${taille(recus)} sur ${taille(besoin)} · Arrêter` : `Documents : ${Math.min(fait + 1, pdfs.length)} sur ${pdfs.length}…`);
        for (const d of pdfs) {
          const u = fichierPdf(d), avant = recus;
          dire(avance());
          if (!memeDocument(await c.match(u), d)) {
            await rangerDocument(c, u, () => telechargerFichier(u, signal, (n) => {
              recus += n;
              if (Date.now() - vu > 300) { vu = Date.now(); dire(avance()); }
            }));
          }
          recus = avant + (d.o || 0);
          gardees.push(u);
          octets += d.o || 0;
          fait += 1;
        }
      }
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
      horsLigne.maj((o) => { o[s.id] = { v: VERSION_LECTURE, date: aujourdhui(), n: docs.length + pdfs.length, o: octets, u: gardees }; });
      // les anciennes versions des textes de la série ne restent pas dans le cache (sauf ce qu’une autre série gardée utilise)
      const utiles = new Set(Object.values(horsLigne.lire()).flatMap((y) => y.u || []));
      await Promise.all(((ancien && ancien.u) || []).filter((u) => !utiles.has(u)).map((u) => c.delete(u)));
      bulle(`${s.titre} : disponible sans réseau`);
    } catch (e) {
      // ce qui est arrivé reste gardé : « Reprendre » continue où le téléchargement s’est arrêté
      if (pdfs.length && gardees.length) {
        horsLigne.maj((o) => {
          o[s.id] = { v: VERSION_LECTURE, date: aujourdhui(), n: gardees.length, o: octets, u: [...new Set([...((ancien && ancien.u) || []), ...gardees])],
            partiel: true, fait, sur: pdfs.length };
        });
      }
      bulle(signal.aborted ? "Téléchargement arrêté. Ce qui est arrivé reste gardé."
        : e && e.name === "QuotaExceededError" ? "Il n’y a pas assez de place sur cet appareil pour tout garder."
          : "Pas tout gardé : vérifiez la connexion, puis réessayez.");
    }
    if (verrou) verrou.release().catch(() => {});
    gardesEnCours.delete(s.id);
    majGarde();
  }
  async function retirerHorsLigne(s) {
    const x = horsLigne.lire()[s.id];
    try {
      const c = await caches.open(CACHE_HORS_LIGNE);
      // une image partagée avec une autre série gardée reste
      const autres = new Set(Object.entries(horsLigne.lire()).filter(([id]) => id !== s.id).flatMap(([, y]) => y.u || []));
      await Promise.all(((x && x.u) || []).filter((u) => !autres.has(u)).map((u) => c.delete(u)));
    } catch (e) { /* rien */ }
    horsLigne.maj((o) => { delete o[s.id]; });
    bulle(`${s.titre} n’est plus gardée hors ligne`);
    majGarde();
  }

  // ---------- tout est gardé d’avance : les études se lisent sans réseau ----------
  // Quelques secondes après l’ouverture de l’application installée (45 s dans un navigateur), puis à chaque retour du
  // réseau : le texte de toutes les études (2,3 Mo à télécharger), la Bible, les index (recherche, versets), la vignette
  // de chaque étude et de chaque short, le lecteur PDF, les images des textes et les documents courts sans mode
  // lecture ; une vingtaine de Mo la première fois (22 Mo en décembre 2026). Quatre fichiers à la fois. Ce qui est
  // déjà gardé n’est pas redemandé, et l’adresse d’un texte porte son empreinte (adresseLecture) : après une mise à jour,
  // seuls les textes retouchés sont repris. Rien si le réseau est coupé ou si le téléphone est en « économie de
  // données », sauf demande (« Tout garder maintenant », page L’application). L’état se lit sur l’accueil, sur la page
  // L’application et sur chaque série (majGarde).
  const garde = (() => {
    const CLE = "mission.lecture.gardee";
    const FORME = "4";      // ce que la garde contient ; à avancer si elle s’élargit, pour qu’elle repasse sur chaque appareil
    const MARQUE = `${FORME}.${VERSION_LECTURE}`;
    const textes = Object.keys(TEXTES).map(adresseLecture);
    const pris = "caches" in window && "serviceWorker" in navigator && textes.length > 0;
    const etat = { total: textes.length, faits: 0, reste: 0, resteFaits: 0, enCours: false, fini: false, erreur: false, econome: false };
    etat.fini = pris && memoire.lire(CLE, "") === MARQUE;
    if (etat.fini) etat.faits = etat.total;
    const ecoute = new Set();
    let dit = 0;
    const dire = (tout) => {
      if (!tout && Date.now() - dit < 250) return;
      dit = Date.now();
      ecoute.forEach((f) => { try { f(etat); } catch (e) { /* une page fermée entre-temps */ } });
    };
    // ce qui s’ajoute aux textes : la Bible, les index, la vignette de chaque étude et de chaque short, le lecteur PDF
    const autres = async () => {
      const noms = new Set();
      B.niveaux.forEach((n) => { if (n.image) noms.add(n.image); });
      B.series.forEach((s) => { noms.add(photoSerie(s)); s.lecons.forEach((l) => { if (l.image) noms.add(l.image); }); });
      (await chargerShorts().catch(() => [])).forEach((x) => { if (x.img) noms.add(x.img); });
      return [
        ...(window.Bible && Bible.fichiers ? Bible.fichiers() : []),
        `donnees/recherche.json?v=${VERSION_RECHERCHE}`, `donnees/versets.json?v=${VERSION_VERSETS}`,
        ...[...noms].map(imgPetit),
        // les couvertures des séries, et la grande photo en tête de chaque série et de chaque étape
        ...B.series.map((s) => `assets/images/livrets/${s.id}.webp`),
        ...bd.vignettes(),
        ...[...new Set([...B.series.map((s) => couvSerie(s).g), ...Object.values(PHOTO_ETAPE).map((x) => x.photo)])].map((n) => `assets/images/${n}.webp`),
        ...FICHIERS_LECTEUR,
      ];
    };
    const petitsDocuments = () => B.series.filter((s) => !serieLourde(s)).flatMap(docsSansTexte);
    let tache = null, reprises = 0;
    function lancer(force) {
      if (!pris || etat.fini) return Promise.resolve(etat.fini);
      if (tache) return tache;
      if (!navigator.serviceWorker.controller || navigator.onLine === false) return Promise.resolve(false);
      etat.econome = !!(navigator.connection && navigator.connection.saveData);
      if (etat.econome && !force) { dire(true); return Promise.resolve(false); }
      Object.assign(etat, { enCours: true, erreur: false, faits: 0, reste: 0, resteFaits: 0 });
      dire(true);
      tache = (async () => {
        let rates = 0;
        // une file, quatre porteurs : chacun prend le fichier suivant
        const porter = (file, un) => {
          const porteur = async () => {
            for (let x = file.shift(); x !== undefined; x = file.shift()) {
              try { await un(x); } catch (e) {
                if (!absent(e)) rates += 1;                                             // un fichier absent du site n’arrête rien
                if ((e && e.message) === "ancienne" || navigator.onLine === false) file.length = 0;   // réseau coupé ou trop lent : la suite plus tard
              }
            }
          };
          return Promise.all([porteur(), porteur(), porteur(), porteur()]);
        };
        try {
          // 1. les textes ; on y relève les images qu’ils contiennent
          const images = new Set();
          await porter([...textes], async (u) => {
            ((await prendre(u, null, true)).match(/src="lecture\/[^"]+"/g) || []).forEach((m) => images.add(m.slice(5, -1)));
            etat.faits += 1;
            dire();
          });
          // 2. le reste, si les textes sont tous là
          if (!rates) {
            const reste = [...(await autres()), ...images], docs = petitsDocuments();
            etat.reste = reste.length + docs.length;
            dire(true);
            await porter(reste, async (u) => { await prendre(u); etat.resteFaits += 1; dire(); });
            if (!rates && docs.length) {
              const c = await caches.open(CACHE_CONTENU);
              await porter(docs, async (d) => {
                const u = fichierPdf(d);
                if (!memeDocument(await caches.match(u), d)) await rangerDocument(c, u, () => telechargerFichier(u, () => delai(180000)));
                etat.resteFaits += 1;
                dire();
              });
            }
          }
          // 3. le service a-t-il bien tout rangé ? (une copie échoue si la place manque) : les textes et la Bible sont recomptés
          if (!rates) {
            await new Promise((ok) => setTimeout(ok, 1500));
            const dus = [...textes, ...(window.Bible && Bible.fichiers ? Bible.fichiers() : [])];
            rates += (await Promise.all(dus.map((u) => caches.match(u)))).filter((r) => !r).length;
          }
        } catch (e) { rates += 1; }
        Object.assign(etat, { enCours: false, erreur: rates > 0 });
        tache = null;
        if (!rates) {
          etat.fini = true;
          etat.faits = etat.total;
          memoire.ecrire(CLE, MARQUE);
          if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
          // la première fois sur cet appareil, on le dit
          if (!MODE_TODO && memoire.lire(`${CLE}.dit`, "") !== "1") {
            memoire.ecrire(`${CLE}.dit`, "1");
            bulle("Tout est gardé sur cet appareil : les études se lisent sans réseau.");
          }
        } else if (navigator.onLine !== false && reprises < 3) {
          reprises += 1;
          setTimeout(() => lancer(force), 60000);     // un fichier a manqué : nouvel essai dans une minute
        }
        dire(true);
        return etat.fini;
      })();
      return tache;
    }
    if (pris) {
      // dans un navigateur, on laisse au visiteur de passage le temps de repartir ; l’application installée commence tout de suite
      const depart = Date.now() + (installee() ? 6000 : 45000);
      const demarrer = () => { lancer(false); };
      const bientot = () => setTimeout(demarrer, Math.max(3000, depart - Date.now()));
      if (etat.fini) {
        // gardé d’après la marque : coup d’œil pour s’en assurer (le navigateur a pu vider le cache)
        setTimeout(async () => {
          try {
            const temoins = [textes[0], textes[textes.length >> 1], textes[textes.length - 1]];
            if ((await Promise.all(temoins.map((u) => caches.match(u)))).every(Boolean)) return;
          } catch (e) { return; }
          Object.assign(etat, { fini: false, faits: 0 });
          memoire.ecrire(CLE, "");
          dire(true);
          demarrer();
        }, 4000);
      } else setTimeout(demarrer, depart - Date.now());
      window.addEventListener("online", bientot);
      navigator.serviceWorker.addEventListener("controllerchange", bientot);
    }
    window.addEventListener("online", () => dire(true));
    window.addEventListener("offline", () => dire(true));
    return { etat, lancer, pris, suivre: (f) => { ecoute.add(f); } };
  })();
  // ce que l’on en dit : une ligne sur l’accueil ([data-garde]), le détail sur la page L’application, l’état de chaque série
  const rendus = new WeakMap();      // zone d’une série → le bouton qu’elle montre
  function majGarde() {
    const e = garde.etat, coupe = navigator.onLine === false;
    const part = Math.round(100 * (0.6 * (e.faits / Math.max(1, e.total)) + 0.4 * (e.reste ? e.resteFaits / e.reste : 0)));
    const court = !garde.pris ? "" : e.fini ? "Toutes les études se lisent sans réseau"
      : e.enCours ? `Préparation pour lire sans réseau : ${part} %…`
        : coupe ? "Pas de réseau : seules les études déjà gardées s’ouvrent" : "";
    document.querySelectorAll("[data-garde]").forEach((x) => {
      if (x.dataset.dit === court) return;
      x.dataset.dit = court;
      x.hidden = !court;
      x.classList.toggle("fini", e.fini);
      x.innerHTML = court ? `${e.fini ? icone.coche : icone.horsLigne}<span>${court}</span>` : "";
    });
    document.querySelectorAll("[data-garde-detail]").forEach((x) => {
      const zone = x.closest(".appli-garde"), barre = zone.querySelector(".garde-barre");
      barre.hidden = !e.enCours;
      barre.firstElementChild.style.width = `${part}%`;
      zone.querySelector("[data-garde-lancer]").hidden = !garde.pris || e.fini || e.enCours;
      x.textContent = !garde.pris ? "Ce navigateur ne sait pas garder les études : il faut une connexion pour les lire."
        : e.fini ? "Tout est gardé sur cet appareil : les études, la Bible, la recherche, vos notes, vos versets et votre journal de prière s’ouvrent sans réseau."
          : e.enCours ? `Préparation : ${part} %… Gardez l’application ouverte encore un instant.`
            : coupe ? "Pas de réseau pour l’instant : ce qui est déjà gardé s’ouvre quand même. Le reste sera gardé au retour du réseau."
              : e.erreur ? "Tout n’a pas pu être gardé : le réseau a manqué en route. Un nouvel essai se fera tout seul ; vous pouvez aussi le relancer."
                : e.econome ? "Ce téléphone est en économie de données : rien n’est téléchargé d’office. Pour garder les études sur l’appareil (une vingtaine de Mo) :"
                  : "Les études se gardent d’elles-mêmes sur l’appareil, peu après l’ouverture (une vingtaine de Mo la première fois). Pour le faire tout de suite :";
    });
    document.querySelectorAll(".serie-hors-ligne[data-serie]").forEach((x) => {
      const s = B.series.find((y) => y.id === x.dataset.serie);
      if (!s || (gardesEnCours.has(s.id) && x.querySelector("[aria-busy]"))) return;   // en cours : seul son texte change (garderHorsLigne)
      const h = boutonHorsLigne(s);
      if (rendus.get(x) !== h) { rendus.set(x, h); x.innerHTML = h; }
    });
  }
  garde.suivre(majGarde);
  document.addEventListener("click", (ev) => {
    if (ev.target.closest("[data-garde-lancer]")) {
      if (!navigator.serviceWorker || !navigator.serviceWorker.controller) bulle("L’application finit de s’installer : réessayez dans un instant.");
      else if (navigator.onLine === false) bulle("Pas de réseau : rien ne peut être gardé pour l’instant.");
      else garde.lancer(true);
      return;
    }
    const b = ev.target.closest("[data-hors-ligne]");
    const zone = b && b.closest(".serie-hors-ligne");
    const s = zone && B.series.find((y) => y.id === zone.dataset.serie);
    if (!s) return;
    const cours = gardesEnCours.get(s.id);
    if (cours) { if (Date.now() - cours.debut > 1200) cours.arret.abort(); return; }   // un second appui (pas un double appui) arrête
    if (b.dataset.horsLigne === "garder") garderHorsLigne(s);
    else if (b.dataset.horsLigne !== "retirer") return;
    else if (!serieLourde(s) || confirm(`Retirer « ${s.titre} » de cet appareil ? Il faudra une connexion pour la télécharger de nouveau.`)) retirerHorsLigne(s);
  });

  // ---------- projeter une étude sur un écran (mode lecture) : une diapositive par idée, une par question ----------
  // touche → ou toucher la droite : suivante (elle dévoile d’abord les mots à compléter et la réponse) ; ← ou la gauche : précédente ;
  // Échap : quitter ; une référence s’affiche en grand
  function diaposDe(article, e) {
    const { s, l, j, d } = e;
    const c = article.cloneNode(true);
    c.querySelectorAll(".lec-surtitre .lec-cache").forEach((x) => x.replaceWith(x.textContent));      // « Illustration : Table de multiplication »
    c.querySelectorAll("textarea, .lec-cache, .lec-credits, .lec-source, .lec-voir-mot, .reponse-imprimee, label.lec-rep-titre, .lec-lignes.lettres, .lec-coches input").forEach((x) => x.remove());
    c.querySelectorAll(".lec-souffle").forEach((x) => x.remove());
    c.querySelectorAll(".insecable").forEach((x) => x.replaceWith(...x.childNodes));
    c.normalize();
    c.querySelectorAll("mark").forEach((m) => m.replaceWith(...m.childNodes));
    c.querySelectorAll("input.lec-blanc").forEach((x) => {
      const b = document.createElement("span");
      b.className = "proj-blanc";
      if (x.dataset.r) b.dataset.r = x.dataset.r;
      x.replaceWith(b);
    });
    c.querySelectorAll("img[loading]").forEach((i) => i.removeAttribute("loading"));
    c.querySelectorAll("[id]").forEach((x) => x.removeAttribute("id"));
    const titre = titreDoc(e);
    const num = j ? `Semaine ${l.num}` : l && l.num ? `Étude ${l.num}` : "";
    const img = (l && l.image) || photoSerie(s);
    const lien = `${SITE}#/lire/${d.f}`;
    const liste = [{ type: "titre", html: `${img ? `<img class="proj-fond" src="assets/images/${encodeURIComponent(img)}.webp" alt="">` : ""}
      <div class="proj-titre-texte"><p class="proj-serie">${fr(s.titre)}${num ? ` · ${esc(num)}` : ""}</p><h2>${fr(titre)}</h2>
      <div class="proj-qr"><span data-qr-proj="${esc(lien)}"></span><span>Suivre sur son téléphone :<br>${esc(adresseCourte(lien))}</span></div></div>` }];
    let section = "";
    let courante = null;
    const fermer = () => { if (courante) liste.push(courante); courante = null; };
    const entete = () => (section ? `<p class="proj-section">${esc(section)}</p>` : "");
    // un très long paragraphe (sans lien ni mise en forme) est coupé entre deux phrases
    const morceaux = (el) => {
      if (el.tagName === "P" && !el.children.length && el.textContent.length > 650) {
        const phrases = el.textContent.match(/[^.!?…]+[.!?…]+[»”)]*\s*|[^.!?…]+$/g) || [el.textContent];
        const groupes = [];
        let g = "";
        phrases.forEach((ph) => { if (g && (g + ph).length > 460) { groupes.push(g); g = ""; } g += ph; });
        if (g.trim()) groupes.push(g);
        return groupes.map((t) => `<p>${fr(t.trim())}</p>`);
      }
      return [el.outerHTML];
    };
    let etiquette = ""; // petite ligne au-dessus d’un passage : elle suit le passage, jamais seule à l’écran
    [...c.children].forEach((el) => {
      // « Lecture Luc 19:1-10 » : le passage s’affiche au-dessus de sa question
      if (el.matches(".lec-etiquette") || (el.matches(".lec-lire") && el.nextElementSibling && el.nextElementSibling.matches(".lec-q"))) { etiquette += el.outerHTML; return; }
      if (el.matches("h2, h3, h4")) { fermer(); section = el.textContent.trim(); return; }
      if (etiquette && !el.matches("figure, .lec-galerie, .lec-table")) {
        const h = etiquette;
        etiquette = "";
        if (el.matches(".lec-q, .lec-quiz, .lec-frise")) { fermer(); liste.push({ type: "question", html: entete() + h + el.outerHTML }); return; }
        if (courante) fermer();
        courante = { type: "texte", html: entete() + h, taille: 0 };
      }
      if (el.matches(".lec-q, .lec-quiz, .lec-frise")) { fermer(); liste.push({ type: "question", html: entete() + el.outerHTML }); return; }
      if (el.matches("figure, .lec-galerie, .lec-table")) { fermer(); liste.push({ type: el.matches(".lec-table") ? "tableau" : "image", html: entete() + el.outerHTML }); return; }
      if (!el.textContent.replace(/\s+/g, " ").trim() && !el.querySelector("img")) return;
      morceaux(el).forEach((h) => {
        const t = h.replace(/<[^>]+>/g, "").length;
        if (courante && courante.taille + t > 520) fermer();
        if (!courante) courante = { type: "texte", html: entete(), taille: 0 };
        courante.html += h;
        courante.taille += t;
      });
    });
    fermer();
    liste.push({ type: "fin", html: `<h2>Fin ${j ? "de la leçon" : "de l’étude"}</h2><p class="proj-serie">${fr(titre)}</p>
      <div class="proj-qr"><span data-qr-proj="${esc(lien)}"></span><span>Pour la relire chez soi :<br>${esc(adresseCourte(lien))}</span></div>` });
    return liste;
  }
  let projection = null;
  function fermerProjection() {
    if (!projection) return;
    const p = projection;
    projection = null;
    p.ac.abort();
    p.boite.remove();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    corps.classList.remove("en-projection");
    garderEcran(false);
    if (p.retour && p.retour.isConnected) p.retour.focus({ preventScroll: true });
  }
  function projeter(article, e, retour) { projeterDiapos(diaposDe(article, e), titreDoc(e), retour); }
  // Une diapositive trop pleine en devient deux ou trois : la coupe passe entre deux blocs, deux points d’une liste ou deux rangées
  // d’un tableau, à défaut entre deux phrases ; l’intertitre, le numéro de la question et les titres du tableau sont redits.
  // `zone` : la diapositive à l’écran, où l’on mesure. En dessous de `SEUIL`, le texte serait trop petit pour être lu de loin.
  const SEUIL = { question: 0.62, texte: 0.72, tableau: 0.8 };
  function partagerDiapo(dp, zone) {
    const seuil = SEUIL[dp.type];
    const bas = zone.clientHeight < 520;                   // téléphone couché : une diapositive est vite pleine
    if (!seuil || (dp.html.replace(/<[^>]+>/g, "").length < (bas ? 170 : 420) && (dp.html.match(/<(?:li|tr|p)\b/g) || []).length < (bas ? 4 : 7))) return [dp];
    zone.className = `proj-diapo proj-${dp.type}`;
    zone.style.setProperty("--k", String(seuil));
    const cs = getComputedStyle(zone);
    const place = zone.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const haut = (x) => x.getBoundingClientRect().top;
    const parts = [];
    zone.innerHTML = dp.html;
    for (let tour = 0; tour < 40; tour += 1) {
      const y0 = haut(zone.firstElementChild), total = zone.lastElementChild.getBoundingClientRect().bottom - y0;
      if (total <= place + 1) break;
      const coupes = [];                                   // [hauteur, nœud, rang dans le texte]
      const phrases = (el) => {
        const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        while (w.nextNode()) {
          const re = /[.!?…][»”")\u00a0\u202f]*\s+(?=[«“"(\u00a0]*[A-ZÀ-ÖØ-Þ0-9])/g;
          let m;
          while ((m = re.exec(w.currentNode.data))) {
            const r = document.createRange(), k = m.index + m[0].length;
            if (k >= w.currentNode.data.length) continue;
            r.setStart(w.currentNode, k); r.setEnd(w.currentNode, k + 1);
            coupes.push([r.getBoundingClientRect().top - y0, w.currentNode, k]);
          }
        }
      };
      const voir = (el) => {
        [...el.children].forEach((x, i, tous) => {
          const av = tous[i - 1];
          if (av && !av.matches(".proj-section, .lec-etiquette, .lec-q-num, h3, h4, dt") && !(x.tagName === "TR" && i === 1) && !x.matches("br, span, strong, em, a, b, i, img, td, th, sup, .lec-q-corps")) coupes.push([haut(x) - y0, x]);
          if (x.matches("div, section, ul, ol, dl, table, tbody, blockquote") || (x.tagName === "LI" && x.querySelector("p, ul, ol"))) voir(x);
          else if (x.matches("p, li, dd") && x.textContent.length > 260) phrases(x);
        });
      };
      voir(zone);
      // des parts à peu près égales, plutôt qu’une diapositive pleine et trois mots sur la suivante
      const visee = total / Math.ceil(total / place);
      const bonnes = coupes.filter(([y]) => y > 8 && y <= place + 1);
      if (!bonnes.length) break;
      const ecart = ([y, , k]) => Math.abs(y - visee) + (k === undefined ? 0 : place * 0.18);
      const [, noeud, k] = bonnes.reduce((a, b) => (ecart(b) < ecart(a) ? b : a));
      const r = document.createRange();
      if (k === undefined) r.setStartBefore(noeud); else r.setStart(noeud, k);
      r.setEndAfter(zone.lastChild);
      const section = zone.querySelector(":scope > .proj-section"), num = zone.querySelector(":scope > .lec-q > .lec-q-num");
      const table = zone.querySelector(":scope > .lec-table:not(.sans-tete) > table"), titres = table && table.rows[0];
      const etiquette = zone.querySelector(".lec-reponse > .lec-etiquette");
      const suite = document.createElement("div");
      suite.append(r.extractContents());
      if (section) suite.prepend(section.cloneNode(true));
      const q = suite.querySelector(":scope > .lec-q");
      if (q && num && !q.querySelector(":scope > .lec-q-num")) q.prepend(num.cloneNode(true));
      const rep = suite.querySelector(".lec-reponse");
      if (rep && etiquette && !rep.querySelector(".lec-etiquette")) rep.prepend(etiquette.cloneNode(true));
      const t2 = suite.querySelector(":scope > .lec-table > table");
      if (t2 && titres && titres.isConnected) (t2.tBodies[0] || t2).prepend(titres.cloneNode(true));
      parts.push({ type: dp.type, html: zone.innerHTML });
      zone.innerHTML = suite.innerHTML;
    }
    parts.push({ type: dp.type, html: zone.innerHTML });
    return parts;
  }
  // diapos : [{ type: "titre" | "texte" | "question" | "tableau" | "image" | "fin", html }] ; nom : ce qui est projeté
  function projeterDiapos(entieres, nom, retour) {
    fermerProjection();
    const boite = document.createElement("div");
    boite.className = "projection";
    boite.setAttribute("role", "dialog");
    boite.setAttribute("aria-modal", "true");
    boite.setAttribute("aria-label", `Projection : ${nom}`);
    boite.innerHTML = `<div class="proj-diapo" tabindex="-1"></div>
      <div class="proj-verset" hidden><div class="proj-verset-boite">
        <h2 class="bible-titre"></h2>
        <div class="bible-outils"><button type="button" class="bible-tout" aria-pressed="false" hidden>Voir tout le chapitre</button><a class="bible-strong" hidden></a></div>
        <div class="bible-corps"><div class="bible-texte"></div></div>
        <button type="button" class="proj-verset-fermer" data-proj="verset">Revenir à l’étude</button>
      </div></div>
      <div class="proj-bas">
        <span class="proj-barre" aria-hidden="true"><span></span></span>
        <button type="button" data-proj="-1" aria-label="Diapositive précédente">${chevron}</button>
        <span class="proj-num" aria-live="polite"></span>
        <button type="button" data-proj="1" aria-label="Diapositive suivante">${chevronDroit}</button>
        ${document.fullscreenEnabled ? `<button type="button" data-proj="plein" aria-label="Plein écran">${icone.ajuster}</button>` : ""}
        <button type="button" data-proj="fin" aria-label="Quitter la projection">${icone.fermer}</button>
      </div>`;
    document.body.append(boite);
    corps.classList.add("en-projection");
    const ac = new AbortController();
    const { signal } = ac;
    projection = { boite, ac, retour };
    garderEcran(true);
    if (document.fullscreenEnabled) boite.requestFullscreen().catch(() => {});
    const zone = boite.querySelector(".proj-diapo");
    const verset = boite.querySelector(".proj-verset");
    let i = 0, diapos = [], taille = [0, 0];
    // les diapositives trop pleines sont coupées pour cet écran ; `de` : leur rang avant la coupe
    const couper = () => {
      taille = [zone.clientWidth, zone.clientHeight];
      diapos = entieres.flatMap((d, de) => partagerDiapo(d, zone).map((x) => ({ ...x, de })));
    };
    // le texte rapetisse tant qu’il dépasse de l’écran
    const ajuster = () => {
      let k = 1;
      zone.style.setProperty("--k", "1");
      while (zone.scrollHeight > zone.clientHeight + 2 && k > 0.5) {
        k -= 0.05;
        zone.style.setProperty("--k", k.toFixed(2));
      }
    };
    const montrer = (n) => {
      i = Math.max(0, Math.min(diapos.length - 1, n));
      const dp = diapos[i];
      zone.className = `proj-diapo proj-${dp.type}`;
      zone.innerHTML = dp.html;
      // la réponse attendue se cache d’abord, quand sa question est à l’écran : au groupe de chercher
      zone.querySelectorAll(".lec-q-corps > .lec-reponse").forEach((x) => { if (x.previousElementSibling && x.previousElementSibling.textContent.trim()) x.classList.add("cachee"); });
      boite.querySelector(".proj-num").textContent = `${i + 1} / ${diapos.length}`;
      boite.querySelector(".proj-barre span").style.width = `${((i + 1) / diapos.length) * 100}%`;
      boite.querySelector('[data-proj="-1"]').disabled = i === 0;
      boite.querySelector('[data-proj="1"]').disabled = i === diapos.length - 1;
      zone.querySelectorAll("[data-qr-proj]").forEach((q) => chargerQr().then(() => { q.innerHTML = svgQr(q.dataset.qrProj); }).catch(() => q.remove()));
      ajuster();
      zone.querySelectorAll("img").forEach((im) => { if (!im.complete) im.addEventListener("load", ajuster, { once: true }); });
    };
    // « Suivante » dévoile d’abord les mots à compléter, puis la réponse attendue ; toucher un blanc ne dévoile que lui
    const devoiler = (x) => {
      if (x.matches(".cachee")) { x.classList.remove("cachee"); return; }
      x.classList.add("vu");
      x.textContent = x.dataset.r;
    };
    const suivante = () => {
      const mots = [...zone.querySelectorAll(".proj-blanc[data-r]:not(.vu)")], reponse = zone.querySelector(".lec-reponse.cachee");
      if (!mots.length && !reponse) { montrer(i + 1); return; }
      (mots.length ? mots : [reponse]).forEach(devoiler);
      ajuster();
    };
    const fermerVerset = () => { verset.hidden = true; zone.focus({ preventScroll: true }); };
    boite.addEventListener("click", (ev) => {
      const a = ev.target.closest("a.ref");
      if (a) {
        ev.preventDefault();
        const brut = Bible.analyser(Bible.passageDuLien(a.getAttribute("href")));
        if (!brut) return;
        verset.hidden = false;
        Bible.montrerPassage(verset, brut, a.getAttribute("href"));
        return;
      }
      const b = ev.target.closest("[data-proj]");
      if (b) {
        const q = b.dataset.proj;
        if (q === "fin") fermerProjection();
        else if (q === "verset") fermerVerset();
        else if (q === "plein") { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); else boite.requestFullscreen().catch(() => {}); }
        else if (q === "1") suivante(); else montrer(i - 1);
        return;
      }
      if (!verset.hidden || ev.target.closest("a, button, .proj-bas")) return;
      const cache = ev.target.closest(".proj-blanc[data-r]:not(.vu), .lec-reponse.cachee");
      if (cache) { devoiler(cache); ajuster(); return; }
      // toucher la diapositive : à droite la suivante, à gauche la précédente
      if (ev.clientX > window.innerWidth / 3) suivante(); else montrer(i - 1);
    }, { signal });
    let depart = null;
    boite.addEventListener("pointerdown", (ev) => { depart = { x: ev.clientX, y: ev.clientY }; }, { signal });
    boite.addEventListener("pointerup", (ev) => {
      if (!depart || !verset.hidden) return;
      const dx = ev.clientX - depart.x;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(ev.clientY - depart.y)) { if (dx < 0) suivante(); else montrer(i - 1); depart = null; }
    }, { signal });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") { ev.preventDefault(); if (!verset.hidden) fermerVerset(); else fermerProjection(); return; }
      if (!verset.hidden) return;
      const sens = { ArrowRight: 1, PageDown: 1, " ": 1, Enter: 1, ArrowDown: 1, ArrowLeft: -1, PageUp: -1, ArrowUp: -1, Backspace: -1 }[ev.key];
      if (sens) { ev.preventDefault(); if (sens > 0) suivante(); else montrer(i - 1); } else if (ev.key === "Home") montrer(0); else if (ev.key === "End") montrer(diapos.length - 1);
    }, { signal });
    let attente = 0;
    window.addEventListener("resize", () => {
      ajuster();
      clearTimeout(attente);
      // plein écran, téléphone tourné : la coupe est refaite, et l’on reste au même endroit
      attente = setTimeout(() => {
        if (signal.aborted || (Math.abs(zone.clientWidth - taille[0]) < 40 && Math.abs(zone.clientHeight - taille[1]) < 40)) return;
        const la = diapos[i] ? diapos[i].de : 0, part = i - diapos.findIndex((x) => x.de === la), avant = diapos.filter((x) => x.de === la).length;
        couper();
        const debut = diapos.findIndex((x) => x.de === la), apres = diapos.filter((x) => x.de === la).length;
        montrer(debut + Math.min(apres - 1, Math.floor((part / avant) * apres)));
      }, 180);
    }, { signal });
    couper();
    montrer(0);
    zone.focus({ preventScroll: true });
  }

  // ---------- livret A5 : une étude, ou toute une série, prête à imprimer et à plier ----------
  // pages A5 ; dans la fenêtre d’impression, « Livret » (ou 2 pages par feuille) donne des feuilles A4 à plier
  const docsLivret = (s) => s.lecons.flatMap((l) => (aDesJours(l)
    ? l.jours.map((j) => j.docs[0] && j.docs[0].f).filter((f) => f && aTexte(f))
    : [(l.docs.find((d) => d.f && d.role !== "animateur" && aTexte(d.f)) || l.docs.find((d) => d.f && aTexte(d.f)) || {}).f].filter(Boolean)));
  // un livret imprimé laisse sa taille de page tant qu'il est là : on le retire avant toute autre impression, en changeant
  // de page, et quand la fenêtre d'impression se ferme (afterprint, ou la fin du média « print » sur l'iPhone)
  function nettoyerLivret() {
    const pret = document.getElementById("pret-impression");
    if (pret) pret.remove();
    corps.classList.remove("impression-livret");
    const z = document.getElementById("impression-livret");
    if (z) z.remove();
    const st = document.getElementById("style-livret");
    if (st) st.remove();
  }
  const TACTILE_IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  function proposerImpression(texte, format, annuler = nettoyerLivret, imprimer = () => window.print()) {
    const d = document.createElement("div");
    d.id = "pret-impression";
    d.className = "pret-impression";
    d.setAttribute("role", "dialog");
    d.setAttribute("aria-modal", "true");
    d.setAttribute("aria-labelledby", "pret-impression-titre");
    d.innerHTML = `<div class="pret-impression-boite">
        <p id="pret-impression-titre">${esc(texte)}</p>
        <p class="pret-impression-format">${esc(format)}</p>
        <button type="button" class="doc principal" data-pret="imprimer">${icone.imprimer}Imprimer</button>
        <button type="button" class="doc" data-pret="annuler">Annuler</button>
      </div>`;
    d.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-pret]");
      if (!b) return;
      d.remove();
      if (b.dataset.pret === "imprimer") imprimer();      // dans le toucher : la fenêtre (ou la feuille de partage) s'ouvre
      else annuler();
    });
    document.body.append(d);
    d.querySelector('[data-pret="imprimer"]').focus();
  }
  // pose dans la page la zone du livret (cachée à l’écran), sa règle @page et la classe d’impression ; nettoyerLivret les retire
  async function preparerLivret({ titre, sousTitre, texte, image: img, lien, docs, format = "A4" }) {
      const textes = await Promise.all(docs.map((f) => fetch(adresseLecture(f)).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.text(); })));
      await chargerQr().catch(() => null);
      nettoyerLivret();
      const a5 = format === "A5";
      const zone = document.createElement("div");
      zone.id = "impression-livret";
      zone.className = `${a5 ? "livret-a5" : "livret-a4"}${SANS_IMPRESSION ? " pdf-maison" : ""}`;
      const qr = window.qrcode ? `<div class="livret-qr">${svgQr(lien)}<span>${esc(adresseCourte(lien))}</span></div>` : "";
      const serie = docs.length > 1;
      const etudes = docs.map((f, k) => {
        const e = documents.get(f);
        const a = document.createElement("div");
        a.innerHTML = textes[k];
        ajouterZonesReponse(a, f, true);
        a.querySelectorAll("textarea").forEach((t) => {
          const lignes = document.createElement("div");
          lignes.className = "livret-lignes";
          lignes.innerHTML = "<span></span>".repeat(t.closest(".lec-lignes") ? 1 : Math.max(2, Math.min(4, Number(t.getAttribute("rows")) || 3)));
          t.replaceWith(lignes);
        });
        a.querySelectorAll("input.lec-blanc").forEach((x) => {
          const b = document.createElement("span");
          b.className = "livret-blanc";
          b.style.minWidth = `${Math.max(3, Number(x.getAttribute("size")) || 8) * 0.6}em`;
          x.replaceWith(b);
        });
        a.querySelectorAll(".lec-cache, .lec-credits").forEach((x) => x.remove());
        a.querySelectorAll("img[loading]").forEach((im) => im.setAttribute("loading", "eager"));
        a.querySelectorAll("[id]").forEach((x) => x.removeAttribute("id"));
        a.querySelectorAll("a.ref").forEach((r) => { const sp = document.createElement("span"); sp.className = "ref"; sp.textContent = r.textContent; r.replaceWith(sp); });
        const { l, j } = e;
        const ou = `${fr(e.s.titre)}${j ? ` · Semaine ${esc(l.num)}` : l && l.num ? ` · Étude ${esc(l.num)}` : ""}`;
        const titreEtude = `<p class="livret-ou">${ou}</p><h2>${fr(titreDoc(e))}</h2>`;
        // une étude seule : son code en haut de la première feuille (à la fin, il demandait parfois une page de plus)
        const code = window.qrcode ? `<div class="livret-qr">${svgQr(lien)}<span>${esc(adresseCourte(SITE))}</span></div>` : "";
        return `<section class="livret-etude">${serie ? titreEtude : `<div class="livret-tete"><div>${titreEtude}</div>${code}</div>`}${a.innerHTML}</section>`;
      }).join("");
      zone.innerHTML = (serie ? `<section class="livret-couverture">
          ${img ? `<img src="assets/images/${encodeURIComponent(img)}.webp" alt="">` : ""}
          <div class="livret-couverture-texte"><p class="livret-marque">Mission · études bibliques</p><h1>${fr(titre)}</h1>
          ${sousTitre ? `<p class="livret-sous">${fr(sousTitre)}</p>` : ""}${texte ? `<p class="livret-texte">${fr(texte)}</p>` : ""}${qr}</div>
        </section>
        <section class="livret-sommaire"><h2>Sommaire</h2><ol>${docs.map((f) => `<li>${fr(titreDoc(documents.get(f)))}</li>`).join("")}</ol></section>` : "") + etudes;
      document.body.append(zone);
      const style = document.createElement("style");
      style.id = "style-livret";
      style.textContent = `@page { size: ${a5 ? "A5" : "A4"} portrait; margin: ${a5 ? "13mm 12mm 15mm" : "16mm 16mm 18mm"};
          @bottom-center { content: counter(page); font: 9pt sans-serif; color: #666; } }
        ${serie ? "@page :first { margin: 0; @bottom-center { content: none; } }" : ""}`;
      document.head.append(style);
      corps.classList.add("impression-livret");
      await Promise.all([...zone.querySelectorAll("img")].map((im) => (im.complete ? Promise.resolve()
        : new Promise((ok) => { im.addEventListener("load", ok, { once: true }); im.addEventListener("error", ok, { once: true }); }))));
      return { serie, a5 };
  }
  async function imprimerLivret(options, bouton) {
    if (bouton) bouton.setAttribute("aria-busy", "true");
    const etiquetteEl = bouton && bouton.querySelector("span");
    const etiquette = etiquetteEl ? etiquetteEl.firstChild : null;
    const ancienTexte = etiquette && etiquette.nodeType === 3 ? etiquette.data : null;
    try {
      if (ancienTexte !== null) etiquette.data = "Préparation du livret…";
      const { serie, a5 } = await preparerLivret(options);
      if (SANS_IMPRESSION) {
        // pas de fenêtre d’impression : le PDF du livret, puis la feuille de partage au toucher du bouton
        let fichier;
        try { fichier = await pdfDeLImpression(`${options.titre}${a5 ? " – livret A5" : ""}`); } finally { nettoyerLivret(); }
        proposerImpression(serie ? "La série est prête : choisissez « Imprimer » dans la feuille qui s’ouvre." : "L’étude est prête : choisissez « Imprimer » dans la feuille qui s’ouvre.",
          a5 ? "Livret A5 (PDF)" : "Feuilles A4 (PDF)", () => {}, () => partagerPret(fichier, options.titre));
        return;
      }
      const mediaPrint = matchMedia("print");
      const fin = () => { nettoyerLivret(); window.removeEventListener("afterprint", fin); mediaPrint.removeEventListener("change", surMedia); };
      const surMedia = (ev) => { if (!ev.matches) setTimeout(fin, 500); };
      window.addEventListener("afterprint", fin);
      mediaPrint.addEventListener("change", surMedia);
      // l'iPhone et l'iPad n'ouvrent la fenêtre d'impression que juste après un toucher : la préparation (le texte de
      // chaque étude, les images) a pris ce délai, alors un bouton « Imprimer » le demande ; ailleurs, elle s'ouvre tout de suite
      if (TACTILE_IOS) proposerImpression(serie ? "La série est prête à imprimer." : "L’étude est prête à imprimer.", a5 ? "Livret A5 à plier" : "Feuilles A4");
      else window.print();
    } catch (err) {
      bulle("Le livret n’a pas pu être préparé : vérifiez la connexion.");
    } finally {
      if (bouton) bouton.removeAttribute("aria-busy");
      if (ancienTexte !== null) etiquette.data = ancienTexte;
    }
  }

  // ---------- tableau du responsable : bilans et pages lues, vers son Google Sheet (outils/groupe/tableau-apps-script.gs) ----------
  // l’application Web du script (projet « Mission — tableau des bilans », déployé le 27 novembre 2026) ;
  // vide : rien ne part du site
  const SCRIPT_MISSION = "https://script.google.com/macros/s/AKfycbw0nEBnOSPDm8xqZf0NnTIBnKoBR0DlvcCblQ7Ow6XxfZ_5i7AE1NEY12U7QcEimFsK9w/exec";
  const envois = {
    lire: () => lireJson("mission.envois", [], (l) => Array.isArray(l)),
    ecrire: (l) => memoire.ecrire("mission.envois", JSON.stringify(l.slice(-40))),
  };
  const enAttente = (id) => envois.lire().some((y) => y.id === id);
  async function poster(x) {
    const corps = { method: "POST", body: JSON.stringify(x), credentials: "omit", headers: { "Content-Type": "text/plain;charset=utf-8" } };
    try {
      const r = await fetch(SCRIPT_MISSION, corps);
      const o = await r.json();
      if (!o || !o.ok) throw new Error((o && o.erreur) || "refusé");
      return true;
    } catch (e) {
      if (!navigator.onLine || (e && e.message && e.message !== "Failed to fetch" && !/NetworkError|Load failed/i.test(e.message))) return false;
      // réponse illisible (le tableau renvoie ailleurs) : l’envoi est parti ; un double ne fait que remplacer sa ligne
      await fetch(SCRIPT_MISSION, { ...corps, mode: "no-cors" });
      return true;
    }
  }
  let envoiEnCours = null;
  // envoie ce qui attend, dans l’ordre ; ce qui échoue reste en attente (sans réseau : au retour du réseau)
  function viderEnvois() {
    if (!SCRIPT_MISSION || envoiEnCours || !navigator.onLine || !envois.lire().length) return envoiEnCours || Promise.resolve();
    envoiEnCours = (async () => {
      // la file est relue à chaque tour : un bilan ajouté (ou corrigé) pendant l’envoi part aussi
      for (let tour = 0; tour < 50; tour++) {
        const x = envois.lire()[0];
        if (!x) break;
        let ok = false;
        try { ok = await poster(x); } catch (e) { ok = false; }
        if (!ok) break;
        const parti = JSON.stringify(x);
        envois.ecrire(envois.lire().filter((y) => JSON.stringify(y) !== parti));
        document.dispatchEvent(new CustomEvent("mission-envoye", { detail: x.id }));
      }
    })().finally(() => { envoiEnCours = null; });
    return envoiEnCours;
  }
  function envoyerAuTableau(x) {
    envois.ecrire([...envois.lire().filter((y) => y.id !== x.id), x]);
    return viderEnvois();
  }
  window.addEventListener("online", () => viderEnvois());
  // ---------- signaler un problème : un message court, sans nom, rangé dans le tableau du responsable ----------
  const SUJETS_SIGNALEMENT = ["Une image ne convient pas", "Une faute dans le texte", "Quelque chose ne marche pas", "Autre"];
  function signalerProbleme() {
    document.getElementById("signalement")?.remove();
    const page = decodeURIComponent(location.hash.replace(/^#\/?/, "")) || "accueil";
    const titre = document.title.replace(/ — Mission$/, "");
    const d = document.createElement("div");
    d.id = "signalement";
    d.className = "pret-impression signalement";
    d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true"); d.setAttribute("aria-labelledby", "signalement-titre");
    d.innerHTML = `<form class="pret-impression-boite">
        <p id="signalement-titre">Signaler un problème</p>
        <p class="pret-impression-format">Sur cette page : ${fr(titre)}. Votre message part sans votre nom.</p>
        <label class="signalement-champ"><span>De quoi s’agit-il ?</span>
          <select name="sujet">${SUJETS_SIGNALEMENT.map((x) => `<option>${x}</option>`).join("")}</select></label>
        <label class="signalement-champ"><span>Expliquez en quelques mots</span>
          <textarea name="message" rows="4" maxlength="1500" required placeholder="Par exemple : l’image de l’étude 3 ne va pas avec le sujet."></textarea></label>
        <button type="submit" class="doc principal">Envoyer</button>
        <button type="button" class="doc" data-sig="fermer">Annuler</button>
      </form>`;
    const f = d.querySelector("form");
    d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest('[data-sig="fermer"]')) d.remove(); });
    d.addEventListener("keydown", (ev) => { if (ev.key === "Escape") d.remove(); });
    f.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const message = f.message.value.trim();
      if (!message) return;
      envoyerAuTableau({ type: "signalement", id: `sig-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`,
        sujet: f.sujet.value, page, titre, message });
      d.remove();
      bulle(navigator.onLine ? "Merci, c’est envoyé." : "Merci. Le message partira au retour du réseau.");
    });
    document.body.append(d);
    f.message.focus();
  }
  document.addEventListener("click", (ev) => { if (SCRIPT_MISSION && ev.target.closest("[data-signaler]")) signalerProbleme(); });
  const idGroupe = () => groupe.lire().id || groupe.maj((g) => { g.id = Math.random().toString(36).slice(2, 10); }).id;
  function bilanPourTableau(g, v) {
    const care = P.id === "care";
    const s = series[v.s];
    const l = s && s.lecons[v.i];
    return {
      type: "bilan", id: `${idGroupe()}-${v.date}`, date: v.date, groupe: `${care ? "Care group" : "FAST"}${g.nom ? ` · ${g.nom}` : ""}`, leader: g.leader || "",
      serie: s ? s.titre : "", etude: l ? nomEtude(l, v.i) : "", duree: v.duree,
      presents: v.nombre !== null ? v.nombre : v.presents.length + (care ? v.visiteurs : 0),
      membres: v.nombre !== null ? "" : v.presents.length + v.absents.length,
      nomsPresents: v.presents.join(", "), absents: v.absents.join(", "),
      visiteurs: care && v.nombre === null ? v.invites.length + v.visiteurs : v.visiteurs,
      versets: v.versets === null ? "" : v.versets, partage: v.partage, priere: v.priere,
    };
  }

  // pages lues : des totaux par jour et par page, sans cookie, sans identifiant, sans ce qu’on cherche ;
  // gardés sur l’appareil puis envoyés par paquets. Le bas de page permet de refuser.
  const statsRefusees = () => memoire.lire("mission.stats.non", "") === "1" || navigator.globalPrivacyControl === true;
  const TITRES_STATS = { "": "Accueil", chercher: "Recherche", shorts: "Shorts", application: "L’application", bible: "La Bible",
    commencer: "Par où commencer ?", bd: "La Bible en BD", carnet: "Mon carnet", versets: "Mémoriser les versets", inviter: "Inviter un ami", priere: "Journal de prière" };
  function compterPage(page, arg) {
    if (MODE_TODO) return; // la Todolist est personnelle : pas même les pages vues
    if (!SCRIPT_MISSION || statsRefusees()) return;
    const p = ["niveau", "serie", "lire", "original", "bd"].includes(page) && arg ? `${page === "original" ? "lire" : page}/${arg}`
      : page === "groupe" && arg ? `groupe/${P.id}` : page || "accueil";
    const t = TITRES_STATS[page] !== undefined && !((page === "inviter" || page === "bd") && arg) ? TITRES_STATS[page] : document.title.replace(/ — Mission$/, "");
    const o = lireJson("mission.stats", {}, (v) => typeof v === "object" && !Array.isArray(v));
    const cle = `${dateIso(new Date())}|${p}`;
    o[cle] = { t: t.slice(0, 200), n: ((o[cle] && o[cle].n) || 0) + 1 };
    memoire.ecrire("mission.stats", JSON.stringify(o));
    if (Object.values(o).reduce((a, x) => a + x.n, 0) >= 15) envoyerStats();
  }
  function envoyerStats() {
    if (!SCRIPT_MISSION || !navigator.onLine) return;
    const o = lireJson("mission.stats", {}, (v) => typeof v === "object" && !Array.isArray(v));
    const pages = Object.entries(o).map(([k, v]) => {
      const [jour, ...p] = k.split("|");
      return { jour, p: p.join("|"), t: v.t, n: v.n };
    });
    if (!pages.length) return;
    memoire.ecrire("mission.stats", "{}");
    try {
      fetch(SCRIPT_MISSION, { method: "POST", mode: "no-cors", keepalive: true, credentials: "omit",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify({ type: "visites", lot: Math.random().toString(36).slice(2, 12), pages }) }).catch(() => {});
    } catch (e) { /* tant pis : ce ne sont que des totaux */ }
  }
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") envoyerStats(); });
  function majPiedStats() {
    const zone = document.querySelector("[data-pied-stats]");
    if (!zone) return;
    zone.hidden = !SCRIPT_MISSION;
    if (!SCRIPT_MISSION) return;
    const non = statsRefusees();
    zone.innerHTML = `Pour savoir quelles études servent, le site compte les pages lues : sans cookie, sans nom, sans ce que vous cherchez.
      <button type="button" class="pied-bouton" data-stats>${non ? "Compter à nouveau mes visites" : "Ne pas compter mes visites"}</button>`;
  }
  document.addEventListener("click", (ev) => {
    if (!ev.target.closest("[data-stats]")) return;
    const non = memoire.lire("mission.stats.non", "") !== "1";
    memoire.ecrire("mission.stats.non", non ? "1" : "");
    if (non) memoire.ecrire("mission.stats", "{}");
    majPiedStats();
    bulle(non ? "Vos visites ne sont plus comptées" : "Vos visites sont à nouveau comptées");
  });

  // ---------- codes QR (assets/qr.js, chargé à la demande) ----------
  let qrCharge = null;
  function chargerQr() {
    if (window.qrcode) return Promise.resolve(window.qrcode);
    if (!qrCharge) {
      qrCharge = new Promise((ok, ko) => {
        const sc = document.createElement("script");
        sc.src = "assets/qr.js?v=1";
        sc.onload = () => (window.qrcode ? ok(window.qrcode) : ko(new Error("qr")));
        sc.onerror = () => { qrCharge = null; ko(new Error("qr")); };
        document.head.append(sc);
      });
    }
    return qrCharge;
  }
  // le code QR d’une adresse, en SVG net à toute taille
  function svgQr(texte, couleur) {
    const q = window.qrcode(0, "M");
    q.addData(texte);
    q.make();
    const n = q.getModuleCount();
    let d = "";
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + 4} ${r + 4}h1v1h-1z`;
    return `<svg viewBox="0 0 ${n + 8} ${n + 8}" shape-rendering="crispEdges" aria-hidden="true"><rect width="${n + 8}" height="${n + 8}" fill="#fff"/><path d="${d}" fill="${couleur || "#0f2321"}"/></svg>`;
  }
  const SITE = "https://mission.ka-ilei.com/";
  // ---------- partager le site : un code QR à faire scanner, depuis l’en-tête de toutes les pages ----------
  function partagerSite() {
    document.getElementById("partage-site")?.remove();
    const d = document.createElement("div");
    d.id = "partage-site";
    d.className = "pret-impression partage-site";
    d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true"); d.setAttribute("aria-labelledby", "partage-site-titre");
    d.innerHTML = `<div class="pret-impression-boite">
        <p id="partage-site-titre">Partager Mission</p>
        <p class="pret-impression-format">Faites scanner ce code avec l’appareil photo d’un téléphone : le site s’ouvre, et peut s’installer comme une application.</p>
        <div class="partage-site-qr" aria-label="Code QR de mission.ka-ilei.com"></div>
        <p class="partage-site-adresse">mission.ka-ilei.com</p>
        <button type="button" class="doc principal" data-ps="partager">${icone.partager || ""}Envoyer le lien</button>
        <a class="doc" href="#/application" data-ps="fermer">Installer l’application</a>
        <button type="button" class="doc" data-ps="fermer">Fermer</button>
      </div>`;
    d.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-ps]");
      if (!b && ev.target !== d) return;
      if (b && b.dataset.ps === "partager") { partagerTexte(`Mission, des études bibliques pour les petits groupes : ${SITE}`); return; }
      d.remove();
    });
    d.addEventListener("keydown", (ev) => { if (ev.key === "Escape") d.remove(); });
    document.body.append(d);
    d.querySelector('[data-ps="partager"]').focus();
    chargerQr().then(() => { const z = d.querySelector(".partage-site-qr"); if (z) z.innerHTML = svgQr(SITE); })
      .catch(() => { const z = d.querySelector(".partage-site-qr"); if (z) z.textContent = "Le code ne s’affiche pas sans connexion."; });
  }
  document.addEventListener("click", (ev) => { if (ev.target.closest("[data-partager-site]")) partagerSite(); });
  const adresseCourte = (u) => u.replace(/^https?:\/\//, "").replace(/\/$/, "");

  // ---------- inviter un ami (#/inviter, #/inviter/<série>) : un message avec le lien, un code QR à scanner, des cartes à imprimer ----------
  function messageInvitation(s, lien) {
    return s
      ? `Bonjour ! Je te propose la série « ${s.titre} » : ${s.texte.replace(/\s*$/, "")} Ça se lit sur le téléphone, seul ou en petit groupe : ${lien}`
      : `Bonjour ! Je voulais te partager Mission : des études bibliques à lire sur le téléphone, seul ou en petit groupe. Tu peux commencer ici : ${lien}`;
  }
  function inviterPage(arg) {
    const choisie = series[arg] ? arg : "";
    document.title = "Inviter un ami — Mission";
    const options = B.niveaux.map((n) => {
      const ss = seriesDe(n.id).filter((s) => s.lecons.length);
      return ss.length ? `<optgroup label="${esc(`${n.num}. ${n.verbe}`)}">${ss.map((s) =>
        `<option value="${s.id}"${s.id === choisie ? " selected" : ""}>${esc(s.titre)}</option>`).join("")}</optgroup>` : "";
    }).join("");
    app.innerHTML = `
      ${tete({ photo: "fast-formation-de-base-6", x: 60, y: 25, gy: 25, etapes: [["Accueil", "#/"], ["Inviter un ami"]], titre: "Inviter un ami",
        chapeau: "Un message avec le lien, ou le code à scanner avec l’appareil photo." })}
      <div class="page page-inviter">
        <div class="inviter-mise">
          <form class="grp-form inviter-form" autocomplete="off">
            <label class="grp-champ"><span>Inviter à</span><select name="quoi"><option value="">Mission, tout le site</option>${options}</select></label>
            <label class="grp-champ"><span>Le message</span><textarea name="message" rows="6" maxlength="1200"></textarea></label>
            <div class="grp-boutons">
              <a class="doc principal grp-grand" data-inviter="whatsapp" href="#" target="_blank" rel="noopener">${icone.envoyer}Envoyer sur WhatsApp</a>
              ${navigator.share ? `<button type="button" class="doc" data-inviter="partager">${icone.partager}Autre application</button>` : ""}
              <button type="button" class="doc" data-inviter="copier">${icone.copier}Copier</button>
            </div>
          </form>
          <figure class="inviter-qr">
            <div class="qr-cadre" data-qr></div>
            <figcaption><strong data-qr-titre></strong><span data-qr-lien></span></figcaption>
            <button type="button" class="doc" data-inviter="imprimer">${icone.imprimer}Imprimer des cartes d’invitation</button>
          </figure>
        </div>
      </div>`;
    const f = app.querySelector(".inviter-form");
    const zoneQr = app.querySelector("[data-qr]");
    const whatsapp = app.querySelector('[data-inviter="whatsapp"]');
    let modifie = false;
    const etat = () => {
      const s = series[f.quoi.value] || null;
      return { s, lien: s ? lienPartage(s.id) : lienPartage("inviter"), direct: s ? `${SITE}#/serie/${s.id}` : SITE };
    };
    const majQr = () => {
      const { s, direct } = etat();
      app.querySelector("[data-qr-titre]").textContent = s ? s.titre : "Mission, études bibliques";
      app.querySelector("[data-qr-lien]").textContent = adresseCourte(direct);
      chargerQr().then(() => { if (zoneQr.isConnected) zoneQr.innerHTML = svgQr(direct); })
        .catch(() => { zoneQr.innerHTML = '<p class="grp-note">Le code ne s’affiche pas sans connexion.</p>'; });
    };
    const maj = (refaire) => {
      const { s, lien } = etat();
      if (refaire || !modifie) { f.message.value = messageInvitation(s, lien); modifie = false; }
      whatsapp.href = `https://wa.me/?text=${encodeURIComponent(f.message.value)}`;
    };
    maj(true);
    majQr();
    f.addEventListener("input", (ev) => { if (ev.target.name === "message") modifie = true; maj(false); });
    f.addEventListener("change", (ev) => {
      if (ev.target.name !== "quoi") return;
      history.replaceState(history.state, "", f.quoi.value ? `#/inviter/${f.quoi.value}` : "#/inviter");
      maj(false);
      majQr();
    });
    app.querySelector(".page-inviter").addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-inviter]");
      if (!b) return;
      const quoi = b.dataset.inviter;
      if (quoi === "partager") { ev.preventDefault(); partagerTexte(f.message.value); }
      else if (quoi === "copier") { ev.preventDefault(); copierTexte(f.message.value); }
      else if (quoi === "imprimer") { ev.preventDefault(); imprimerCartes(etat()); }
    });
    return true;
  }
  // huit cartes par feuille A4, à découper : le nom, une phrase, le code QR et l’adresse
  function imprimerCartes({ s, direct }) {
    chargerQr().then(async () => {
      document.getElementById("impression-cartes")?.remove();
      const zone = document.createElement("div");
      zone.id = "impression-cartes";
      const qr = svgQr(direct);
      const carte = `<div class="carte-invit">
          <div class="carte-invit-texte">
            <p class="carte-invit-nom">Mission</p>
            <p class="carte-invit-titre">${s ? fr(s.titre) : "Études bibliques"}</p>
            <p class="carte-invit-phrase">${s ? fr(s.texte) : "Rencontrer, grandir, mûrir en Jésus-Christ : des études à lire sur le téléphone, seul ou en petit groupe."}</p>
            <p class="carte-invit-lien">${esc(adresseCourte(direct))}</p>
          </div>
          <div class="carte-invit-qr">${qr}<span>Scannez-moi</span></div>
        </div>`;
      zone.innerHTML = carte.repeat(8);
      document.body.append(zone);
      corps.classList.add("impression-cartes");
      const fin = () => { corps.classList.remove("impression-cartes"); zone.remove(); window.removeEventListener("afterprint", fin); };
      if (SANS_IMPRESSION) {
        try {
          const fichier = await pdfDeLImpression("Cartes d’invitation").finally(fin);
          proposerImpression("Les cartes sont prêtes : choisissez « Imprimer » dans la feuille qui s’ouvre.", "8 cartes sur une feuille A4 (PDF)", () => {}, () => partagerPret(fichier, "Cartes d’invitation"));
        } catch (err) { console.error("pdf", err); bulle("Le PDF des cartes n’a pas pu être préparé."); }
        return;
      }
      window.addEventListener("afterprint", fin);
      window.print();
    }).catch(() => bulle("Le code QR ne s’affiche pas sans connexion."));
  }

  // ---------- études découpées : un long document devenu plusieurs études (DECOUPES du générateur) ----------
  // ancien document → ses parties, avec le numéro de la dernière question et du dernier blanc qui précèdent chacune :
  // les réponses déjà écrites suivent leur question, les anciens liens mènent à la première partie
  const DECOUPES = {
    "sept-eglises/01-les-secrets-de-l-esperance-les-sept-eglises": [
      ["sept-eglises/01-jesus-au-milieu-des-chandeliers", 0, 0],
      ["sept-eglises/02-ephese-l-eglise-qui-a-perdu-son-premier-amour", 6, 10],
      ["sept-eglises/03-smyrne-l-eglise-persecutee", 16, 34],
      ["sept-eglises/04-pergame-l-eglise-tolerante", 26, 46],
      ["sept-eglises/05-thyatire-l-eglise-compromise", 34, 62],
      ["sept-eglises/07-philadelphie-l-eglise-missionnaire", 44, 83],
      ["sept-eglises/08-laodicee-l-eglise-arrogante", 49, 103],
    ],
  };
  (function demenagerReponses() {
    try {
      const cles = [];
      for (let i = 0; i < localStorage.length; i++) cles.push(localStorage.key(i));
      for (const [ancien, parties] of Object.entries(DECOUPES)) {
        for (const k of cles) {
          if (k === `mission.pos.${ancien}`) { localStorage.removeItem(k); continue; }
          if (!k.startsWith(`mission.rep.${ancien}.`)) continue;
          const m = /^([qb])(\d+)$/.exec(k.slice(`mission.rep.${ancien}.`.length));
          if (!m) continue;
          const n = Number(m[2]), col = m[1] === "q" ? 1 : 2;
          const partie = [...parties].reverse().find((x) => x[col] < n);
          if (!partie) continue;
          const neuve = `mission.rep.${partie[0]}.${m[1]}${n - partie[col]}`;
          if (localStorage.getItem(neuve) === null) localStorage.setItem(neuve, localStorage.getItem(k));
          localStorage.removeItem(k);
        }
        if (localStorage.getItem("mission.derniere") === ancien) localStorage.setItem("mission.derniere", parties[0][0]);
      }
    } catch (e) { /* stockage interdit : rien à déménager */ }
  })();

  // ---------- navigation ----------
  const positions = new Map(); // défilement des pages quittées pour un document
  let premiere = true;
  let precedente = "";
  // ---------- La Bible (#/bible) : les 66 livres, un chapitre à lire, un passage ouvert en tapant sa référence ----------
  // Le texte (Louis Segond 1910, donnees/bible, voir assets/bible.js) est déjà dans l’application pour les versets des
  // études : il se lit aussi sans réseau. #/bible/jean/3/16-18 ouvre Jean 3 et montre les versets 16 à 18.
  // Toucher un verset le choisit : le copier, le partager, l’apprendre par cœur, le projeter ; les études qui le citent.
  const titreChapitre = (l, c) => (l.chapitres === 1 ? l.nom : l.n === 19 ? `Psaume ${c}` : `${l.nom} ${c}`);
  // l’adresse, dans le site, d’un passage lu par Bible.lireReference ou Bible.analyser
  const lienBible = (brut) => {
    if (!window.Bible || !brut || !brut.length) return "";
    const a = brut[0], l = Bible.livres[a.livre - 1];
    if (!l || a.c1 > l.chapitres) return "";
    return `#/bible/${l.cle}/${a.c1}${a.v1 ? `/${a.v1}${a.c2 === a.c1 && a.v2 > a.v1 ? `-${a.v2}` : ""}` : ""}`;
  };
  const bibleIci = {      // le dernier chapitre ouvert, pour « Reprendre la lecture »
    lire: () => lireJson("mission.bible.ici", null, (o) => !!o && typeof o === "object" && typeof o.cle === "string" && Number.isInteger(o.c)),
    ecrire(cle, c) { memoire.ecrire("mission.bible.ici", JSON.stringify({ cle, c })); },
  };
  let bibleSession = null;
  function fermerBible() {
    if (!bibleSession) return;
    bibleSession.abort();
    bibleSession = null;
    corps.classList.remove("bible-choix-ouvert");
  }

  function biblePage(arg) {
    if (!window.Bible || !Bible.livres) return introuvable();
    const [cle, chap, vers] = (arg || "").split("/");
    if (!cle) return bibleAccueil();
    const l = Bible.livreDeCle(cle);
    if (!l) return introuvable();
    if (!chap) {
      if (l.chapitres === 1) { location.replace(`#/bible/${l.cle}/1`); return true; }
      return bibleLivre(l);
    }
    const c = Number(chap);
    if (!Number.isInteger(c) || c < 1 || c > l.chapitres) return introuvable();
    return bibleChapitre(l, c, vers || "");
  }

  function bibleAccueil() {
    document.title = "La Bible — Mission";
    const ici = bibleIci.lire();
    const li = ici && Bible.livreDeCle(ici.cle);
    const liste = (de, a) => Bible.livres.slice(de, a)
      .map((l) => `<li data-livre="${l.n}"><a href="#/bible/${l.cle}${l.chapitres === 1 ? "/1" : ""}">${esc(l.nom)}</a></li>`).join("");
    app.innerHTML = `
      ${tete({ photo: "quete-certitude-1", y: 40, gy: 45, etapes: [["Accueil", "#/"], ["La Bible"]], titre: "La Bible",
        chapeau: "Louis Segond 1910, avec la King James à côté. Elle se lit aussi sans réseau." })}
      <div class="page page-bible">
        <form class="bible-aller" role="search">
          <div class="champ">${loupe}<input id="ref" type="search" autocomplete="off" autocapitalize="words" enterkeyhint="go"
            aria-label="Ouvrir un passage ou chercher un livre" placeholder="Jean 3:16, Psaume 23…"></div>
          <button type="submit" class="doc principal">Ouvrir</button>
        </form>
        <p class="bible-aide" role="status"></p>
        ${li && ici.c <= li.chapitres ? `<a class="bible-reprendre" href="#/bible/${li.cle}/${ici.c}">${icone.bible}
          <span class="bible-reprendre-texte"><span>Reprendre la lecture</span><strong>${esc(titreChapitre(li, ici.c))}</strong></span>${chevronDroit}</a>` : ""}
        <p class="bible-testaments" role="group" aria-label="Quel testament montrer"><button type="button" data-testament="at" aria-pressed="false">Ancien Testament</button><button type="button" data-testament="nt" aria-pressed="false">Nouveau Testament</button></p>
        <section data-t="at" aria-labelledby="titre-at"><h2 class="section-titre cache-ecran" id="titre-at">Ancien Testament</h2><ul class="bible-livres">${liste(0, 39)}</ul></section>
        <section data-t="nt" aria-labelledby="titre-nt"><h2 class="section-titre cache-ecran" id="titre-nt">Nouveau Testament</h2><ul class="bible-livres">${liste(39, 66)}</ul></section>
        <p class="bible-vide" hidden>Aucun livre de ce nom. Essayez « Jean », « Ps 23 » ou « 1 Co 13 ».</p>
      </div>`;
    const champ = app.querySelector("#ref");
    const aide = app.querySelector(".bible-aide");
    const vide = app.querySelector(".bible-vide");
    // un testament à la fois (celui du dernier livre ouvert, sinon le Nouveau) ; les deux quand on cherche un livre
    const page = app.querySelector(".page-bible");
    const testament = (t) => {
      page.dataset.testament = t;
      memoire.ecrire("mission.bible.testament", t);
      app.querySelectorAll("[data-testament]").forEach((x) => { if (x !== page) x.setAttribute("aria-pressed", String(x.dataset.testament === t)); });
    };
    testament(li ? (li.n <= 39 ? "at" : "nt") : memoire.lire("mission.bible.testament", "nt") === "at" ? "at" : "nt");
    // ce qui est tapé filtre la liste des livres ; une référence complète s’ouvre avec « Ouvrir » (ou Entrée)
    const nomTape = (t) => t.replace(/[\s.]*\d[\d\s:.,–-]*$/, "").trim() || (/^[1-3]\s*$/.test(t) ? "" : t.trim());
    const filtrer = () => {
      const t = champ.value.trim();
      const ref = t && Bible.lireReference(t);
      const nom = nomTape(t);
      const proches = nom && !/^\d+$/.test(nom) ? Bible.livresProches(nom) : null;
      let vus = 0;
      app.querySelectorAll(".bible-livres li").forEach((x) => { x.hidden = !!proches && !proches.includes(Number(x.dataset.livre)); if (!x.hidden) vus += 1; });
      app.querySelectorAll(".page-bible section").forEach((x) => { x.hidden = !x.querySelector("li:not([hidden])"); });
      app.querySelector(".bible-testaments").hidden = !!proches;
      page.classList.toggle("bible-cherche", !!proches);
      vide.hidden = vus > 0;
      aide.textContent = ref && lienBible(ref) ? `Entrée ou « Ouvrir » : ${Bible.titre(ref)}` : "";
    };
    champ.addEventListener("input", filtrer);
    app.querySelector(".bible-aller").addEventListener("submit", (ev) => {
      ev.preventDefault();
      const t = champ.value.trim();
      if (!t) { champ.focus(); return; }
      const ref = Bible.lireReference(t);
      const proches = Bible.livresProches(nomTape(t));
      const n = Bible.trouverLivre(t) || (proches.length === 1 ? proches[0] : 0);
      if (ref && lienBible(ref)) location.hash = lienBible(ref);
      else if (n) location.hash = `#/bible/${Bible.livres[n - 1].cle}`;
      else aide.textContent = "Cette référence n’est pas reconnue. Exemples : Jean 3:16, Ps 23, 1 Co 13.";
    });
    app.querySelector(".bible-testaments").addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-testament]");
      if (b) testament(b.dataset.testament);
    });
    return true;
  }

  function bibleLivre(l) {
    document.title = `${l.nom} — La Bible — Mission`;
    const avant = Bible.livres[l.n - 2];
    const apres = Bible.livres[l.n];
    const psaumes = l.n === 19;
    app.innerHTML = `
      ${tete({ photo: "quete-certitude-1", y: 40, gy: 45, etapes: [["Accueil", "#/"], ["La Bible", "#/bible"], [l.nom]], titre: esc(l.nom),
        chapeau: pluriel(l.chapitres, psaumes ? "psaume" : "chapitre", psaumes ? "psaumes" : "chapitres") })}
      <div class="page page-bible">
        <ol class="bible-chapitres">${Array.from({ length: l.chapitres }, (x, i) => `<li><a href="#/bible/${l.cle}/${i + 1}" aria-label="${esc(titreChapitre(l, i + 1))}">${i + 1}</a></li>`).join("")}</ol>
        <nav class="bible-barre bible-barre-bas" aria-label="Livres voisins">
          ${avant ? `<a class="doc bible-avant" href="#/bible/${avant.cle}${avant.chapitres === 1 ? "/1" : ""}">${chevron}<span>${esc(avant.nom)}</span></a>` : '<span class="bible-avant"></span>'}
          <a class="doc bible-choisir" href="#/bible">Tous les livres</a>
          ${apres ? `<a class="doc bible-apres" href="#/bible/${apres.cle}${apres.chapitres === 1 ? "/1" : ""}"><span>${esc(apres.nom)}</span>${chevronDroit}</a>` : '<span class="bible-apres"></span>'}
        </nav>
      </div>`;
    return true;
  }

  function bibleChapitre(l, c, vers) {
    const titre = titreChapitre(l, c);
    document.title = `${titre} — La Bible — Mission`;
    bibleIci.ecrire(l.cle, c);
    // le chapitre voisin : au bout d’un livre, celui du livre d’à côté
    const voisin = (sens) => {
      if (sens < 0) { if (c > 1) return [l, c - 1]; const a = Bible.livres[l.n - 2]; return a ? [a, a.chapitres] : null; }
      if (c < l.chapitres) return [l, c + 1];
      const a = Bible.livres[l.n];
      return a ? [a, 1] : null;
    };
    const lienVoisin = (sens) => {
      const v = voisin(sens);
      const cls = sens < 0 ? "bible-avant" : "bible-apres";
      if (!v) return `<span class="${cls}"></span>`;
      const t = esc(titreChapitre(v[0], v[1]));
      const court = v[0] === l ? String(v[1]) : t;      // dans le même livre, le numéro suffit
      return sens < 0
        ? `<a class="doc ${cls}" href="#/bible/${v[0].cle}/${v[1]}" aria-label="Chapitre précédent : ${t}">${chevron}<span>${court}</span></a>`
        : `<a class="doc ${cls}" href="#/bible/${v[0].cle}/${v[1]}" aria-label="Chapitre suivant : ${t}"><span>${court}</span>${chevronDroit}</a>`;
    };
    const m = /^(\d{1,3})(?:-(\d{1,3}))?$/.exec(vers);
    const marques = new Set();
    if (m) for (let v = Number(m[1]); v <= Number(m[2] || m[1]) && marques.size < 200; v++) marques.add(v);
    const plusieurs = l.chapitres > 1;
    app.innerHTML = `
      <div class="page page-bible bible-lecture">
        ${fil([["Accueil", "#/"], ["La Bible", "#/bible"], ...(plusieurs ? [[l.nom, `#/bible/${l.cle}`]] : []), [plusieurs ? (l.n === 19 ? `Psaume ${c}` : `Chapitre ${c}`) : l.nom]])}
        <header class="bible-tete">
          <h1 class="titre-page" tabindex="-1">${esc(titre)}</h1>
          <p class="bible-version">Louis Segond 1910</p>
        </header>
        <nav class="bible-barre" aria-label="Changer de chapitre">
          ${lienVoisin(-1)}
          <a class="doc bible-choisir" href="#/bible${plusieurs ? `/${l.cle}` : ""}">${plusieurs ? (l.n === 19 ? "Psaumes" : "Chapitres") : "Livres"}</a>
          ${lienVoisin(1)}
        </nav>
        <div class="bible-reglages">
          <span class="bible-taille" role="group" aria-label="Taille du texte"><button type="button" data-bible-taille="-1" aria-label="Texte plus petit">A−</button><button type="button" data-bible-taille="1" aria-label="Texte plus grand">A+</button></span>
          <button type="button" class="bible-kjv" aria-pressed="false" aria-label="Afficher aussi la King James, en anglais">King James</button>${Bible.boutonNkjv}
          <button type="button" class="bible-outil" data-bible-projeter aria-label="Projeter ce chapitre sur un écran">${icone.projeter}<span>Projeter</span></button>
        </div>
        ${plusieurs ? `<nav class="bible-cote" aria-label="${l.n === 19 ? "Les psaumes" : `Les chapitres : ${esc(l.nom)}`}">
          <p class="bible-cote-titre">${esc(l.nom)}</p>
          <ol class="bible-chapitres">${Array.from({ length: l.chapitres }, (x, i) => `<li><a href="#/bible/${l.cle}/${i + 1}"${i + 1 === c ? ' aria-current="page"' : ""} aria-label="${esc(titreChapitre(l, i + 1))}">${i + 1}</a></li>`).join("")}</ol>
        </nav>` : ""}
        <article class="bible-chapitre" aria-label="${esc(titre)}"><p class="bible-info">Ouverture du texte…</p></article>
        <p class="bible-astuce" hidden>Touchez un verset pour le copier, le partager, l’apprendre par cœur ou le projeter.</p>
        <nav class="bible-barre bible-barre-bas" aria-label="Changer de chapitre">${lienVoisin(-1)}<a class="doc bible-choisir" href="#/bible">Tous les livres</a>${lienVoisin(1)}</nav>
        ${bd.pourChapitre(l.cle, c)}
        <section class="bible-plus bible-plus-page" hidden></section>
        <div class="bible-choix" role="region" aria-label="Versets choisis" hidden>
          <p class="bible-choix-ref" aria-live="polite"></p>
          <div class="bible-choix-actions">
            <button type="button" data-choix-v="copier">${icone.copier}<span>Copier</span></button>
            <button type="button" data-choix-v="partager">${icone.partager}<span>Partager</span></button>
            <button type="button" data-choix-v="apprendre">${icone.cartes}<span>Apprendre</span></button>
            <button type="button" data-choix-v="projeter">${icone.projeter}<span>Projeter</span></button>
            <button type="button" class="bible-choix-fermer" data-choix-v="fermer" aria-label="Ne plus choisir ces versets">${icone.fermer}</button>
          </div>
        </div>
      </div>`;
    const ac = (bibleSession = new AbortController());
    const { signal } = ac;
    const article = app.querySelector(".bible-chapitre");
    const barre = app.querySelector(".bible-choix");
    const plus = app.querySelector(".bible-plus-page");
    const kjv = app.querySelector(".bible-kjv");
    const nkjv = app.querySelector(".bible-nkjv");
    let liste = [];
    const taille = () => { article.style.fontSize = `${reglages.taille}px`; };
    taille();
    app.querySelector(".bible-reglages").addEventListener("click", (ev) => {
      const t = ev.target.closest("[data-bible-taille]");
      if (!t) return;
      const i = TAILLES.indexOf(reglages.taille) + Number(t.dataset.bibleTaille);
      if (i < 0 || i >= TAILLES.length) return;
      reglages.taille = TAILLES[i];
      memoire.ecrire("mission.lecture.taille", String(reglages.taille));
      taille();
    }, { signal });

    const choisis = () => [...article.querySelectorAll(".bible-v.choisi")].map((x) => Number(x.dataset.v));
    const segDe = (vs) => {          // les versets qui se suivent font un seul passage
      const seg = [];
      vs.forEach((v) => { const d = seg[seg.length - 1]; if (d && d.v2 === v - 1) d.v2 = v; else seg.push({ livre: l.n, c1: c, v1: v, c2: c, v2: v }); });
      return seg;
    };
    const texteDe = (vs) => Bible.typo(vs.map((v) => (liste[v - 1] || "").replace(/\n/g, " ").trim()).join(" "));
    const adresse = (vs) => `${SITE}#/bible/${l.cle}/${c}${vs.length ? `/${vs[0]}${vs.length > 1 && vs[vs.length - 1] - vs[0] === vs.length - 1 ? `-${vs[vs.length - 1]}` : ""}` : ""}`;
    // les études qui citent le chapitre, ou les versets choisis
    let jetonEtudes = null;
    const majEtudes = (seg) => {
      const jeton = (jetonEtudes = {});
      chargerIndexVersets().then((ix) => {
        if (jeton !== jetonEtudes || signal.aborted) return;
        const trouvees = etudesDuPassage(ix, seg, null);
        plus.hidden = !trouvees.length;
        if (!trouvees.length) return;
        const ligne = ([f, t, serie]) => `<li><a href="#/lire/${esc(f)}"><strong>${fr(t)}</strong><span>${fr(serie)}</span></a></li>`;
        plus.innerHTML = `<h2 class="bible-etudes-titre">${seg[0].v1 ? `${esc(Bible.titre(seg))} dans les études` : "Ce chapitre dans les études"} <span>${trouvees.length}</span></h2>
          <ul class="bible-etudes-liste">${trouvees.slice(0, 5).map(ligne).join("")}</ul>
          ${trouvees.length > 5 ? `<button type="button" class="grp-lien" data-tout>Voir les ${trouvees.length} études</button>` : ""}`;
        const tout = plus.querySelector("[data-tout]");
        if (tout) tout.addEventListener("click", () => { plus.querySelector("ul").innerHTML = trouvees.map(ligne).join(""); tout.remove(); });
      }).catch(() => {});
    };
    const majChoix = () => {
      const vs = choisis();
      barre.hidden = !vs.length;
      corps.classList.toggle("bible-choix-ouvert", vs.length > 0);
      if (vs.length) {
        app.querySelector(".bible-choix-ref").textContent = Bible.titre(segDe(vs));
        app.querySelector('[data-choix-v="apprendre"]').hidden = vs.length > 8;
      }
      const seg = vs.length ? segDe(vs) : [{ livre: l.n, c1: c, v1: 0, c2: c, v2: 0 }];
      if (!Bible.nkjvIci) nkjv.href = Bible.adresseNkjv(seg);      // le chapitre, ou les versets choisis
      majEtudes(seg);
    };
    const toutLacher = () => { article.querySelectorAll(".bible-v.choisi").forEach((x) => x.classList.remove("choisi")); majChoix(); };
    article.addEventListener("click", (ev) => {
      const v = ev.target.closest(".bible-v");
      if (!v || String(window.getSelection && window.getSelection()).trim()) return;   // un texte sélectionné à la souris : on ne touche à rien
      v.classList.toggle("choisi");
      majChoix();
    }, { signal });

    // projeter : le chapitre entier, ou seulement les versets choisis
    const diapos = (vs) => {
      const tous = vs.length ? vs : liste.map((x, i) => i + 1);
      const t = vs.length ? Bible.titre(segDe(vs)) : titre;
      const lien = adresse(vs);
      const d = [{ type: "titre", html: `<div class="proj-titre-texte"><p class="proj-serie">La Bible · Louis Segond 1910</p><h2>${esc(t)}</h2>
        <div class="proj-qr"><span data-qr-proj="${esc(lien)}"></span><span>Suivre sur son téléphone :<br>${esc(adresseCourte(lien))}</span></div></div>` }];
      let courante = null;
      tous.forEach((v) => {
        const tx = (liste[v - 1] || "").replace(/^\n/, "");
        if (courante && courante.taille + tx.length > 420) { d.push(courante); courante = null; }
        if (!courante) courante = { type: "texte", html: `<p class="proj-section">${esc(titre)}</p><p class="bible-passage">`, taille: 0 };
        courante.html += `<span class="bible-v"><sup class="bible-n">${v}</sup>${esc(Bible.typo(tx)).replace(/\n/g, "<br>")}</span> `;
        courante.taille += tx.length;
      });
      if (courante) d.push(courante);
      d.forEach((x) => { if (x.type === "texte") x.html += "</p>"; });
      d.push({ type: "fin", html: `<h2>${esc(t)}</h2><p class="proj-serie">La Bible · Louis Segond 1910</p>` });
      return d;
    };
    app.querySelector("[data-bible-projeter]").addEventListener("click", (ev) => { if (liste.length) projeterDiapos(diapos(choisis()), titre, ev.currentTarget); }, { signal });
    barre.addEventListener("click", async (ev) => {
      const b = ev.target.closest("[data-choix-v]");
      if (!b) return;
      const vs = choisis();
      const seg = segDe(vs);
      const ref = vs.length ? Bible.titre(seg) : "";
      const q = b.dataset.choixV;
      if (q === "fermer") toutLacher();
      else if (!vs.length) return;
      else if (q === "copier") { await copierTexte(`${texteDe(vs)}\n${ref} (Louis Segond)`); bulle(`${ref} : copié`); }
      else if (q === "partager") partagerLien(ref, `« ${texteDe(vs)} » ${ref}`, adresse(vs));
      else if (q === "apprendre") bulle(apprendre(ref, texteDe(vs), "perso") ? `${ref} : à revoir dans « Mémoriser les versets »` : `${ref} est déjà dans vos versets à mémoriser`);
      else if (q === "projeter") projeterDiapos(diapos(vs), ref, b);
    }, { signal });

    // la King James, à la suite du chapitre (le même réglage que dans le panneau des études)
    const majKjv = () => {
      const oui = Bible.kjvVoulue();
      kjv.setAttribute("aria-pressed", String(oui));
      let bloc = article.querySelector(".bible-anglais:not(.bible-nkjv-texte)");
      if (bloc) bloc.remove();
      if (!oui || !liste.length) return;
      bloc = document.createElement("div");
      bloc.className = "bible-anglais";
      bloc.lang = "en";
      bloc.innerHTML = '<p class="bible-version bible-version-en" lang="fr">King James Version (anglais)</p><p class="bible-info" lang="fr">Ouverture du texte…</p>';
      article.append(bloc);
      Bible.chargerKjv(l.n).then((k) => {
        if (!bloc.isConnected) return;
        bloc.lastElementChild.outerHTML = `<p class="bible-passage">${(k.chapitres[c - 1] || [])
          .map((t, i) => `<span class="bible-v-en"><sup class="bible-n">${i + 1}</sup>${esc(String(t).replace(/^\n/, "")).replace(/\n/g, "<br>")}</span> `).join("")}</p>`;
      }).catch(() => { if (bloc.isConnected) bloc.lastElementChild.textContent = "La King James ne s’affiche pas (pas de connexion ?)."; });
    };
    kjv.addEventListener("click", () => { memoire.ecrire("mission.bible.kjv", Bible.kjvVoulue() ? "0" : "1"); majKjv(); }, { signal });
    // la New King James, de même (quand la fonction « bible » a sa clé ; sinon le bouton est un lien vers BibleGateway)
    const majNkjv = () => {
      if (!Bible.nkjvIci) return;
      const oui = Bible.nkjvVoulue();
      nkjv.setAttribute("aria-pressed", String(oui));
      const ancien = article.querySelector(".bible-nkjv-texte");
      if (ancien) ancien.remove();
      if (!oui || !liste.length) return;
      const bloc = document.createElement("div");
      article.append(bloc);
      Bible.montrerNkjv(bloc, [{ livre: l.n, c1: c, v1: 0, c2: c, v2: 0 }]);
    };
    if (Bible.nkjvIci) nkjv.addEventListener("click", () => { Bible.basculerNkjv(); majNkjv(); }, { signal });

    // ← et → : chapitre précédent, suivant
    document.addEventListener("keydown", (ev) => {
      if (projection || ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey || (ev.target.closest && ev.target.closest("input, textarea, select, [contenteditable]"))) return;
      if (ev.key === "Escape" && choisis().length) { toutLacher(); return; }
      const v = ev.key === "ArrowLeft" ? voisin(-1) : ev.key === "ArrowRight" ? voisin(1) : null;
      if (v) location.hash = `#/bible/${v[0].cle}/${v[1]}`;
    }, { signal });

    Bible.charger(l.n).then((livre) => {
      if (signal.aborted) return;
      liste = livre.chapitres[c - 1] || [];
      let h = '<p class="bible-passage">';
      liste.forEach((t, i) => {
        const v = i + 1;
        h += `${t.startsWith("\n") && v > 1 ? Bible.ALINEA : ""}<span class="bible-v${marques.has(v) ? " choisi" : ""}" data-v="${v}"><sup class="bible-n">${v}</sup>${esc(Bible.typo(t.replace(/^\n/, ""))).replace(/\n/g, "<br>")}</span> `;
      });
      article.innerHTML = `${h}</p>`;
      app.querySelector(".bible-astuce").hidden = false;
      majKjv();
      majNkjv();
      majChoix();
      const premier = article.querySelector(".bible-v.choisi");
      if (premier) requestAnimationFrame(() => premier.scrollIntoView({ block: "center" }));
    }).catch(() => {
      if (signal.aborted) return;
      article.innerHTML = '<p class="bible-info">Le texte ne s’affiche pas : pas de connexion ? Il sera gardé dans l’application dès qu’il aura été ouvert une fois avec du réseau.</p>';
    });
    return true;
  }

  // La place dans chaque page. Chaque page visitée a sa marque dans l’historique du navigateur : revenir en arrière
  // (geste, bouton du navigateur) rend la page là où on l’avait laissée ; le fil (« ‹ Grandir ») aussi.
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  const places = new Map();       // marque de la visite → défilement
  const placesPage = new Map();   // adresse de la page → son dernier défilement
  let visite = null;
  let parLeFil = false;
  let visites = 0;
  window.addEventListener("scroll", () => { if (visite) places.set(visite, window.scrollY); }, { passive: true });

  // la Bible en BD (assets/bd.js) : ses pages, et ce qu’elle ajoute à l’accueil, à la recherche et à la Bible
  const bd = window.MissionBD({ app, corps, esc, fr, norm, icone, chevron, chevronDroit, tete, styleCouv, pluriel, taille, bulle, memoire, lireJson,
    partagerLien, lienPartage, introuvable, demander });

  function route() {
    nettoyerLivret();
    redessiner = null;
    const h = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
    const [page, ...reste] = h.split("/");
    const arg = reste.join("/");
    if ((page === "lire" || page === "original") && DECOUPES[arg]) { location.replace(`#/${page}/${DECOUPES[arg][0][0]}`); return; }
    const estDoc = (h2) => h2.startsWith("lire/") || h2.startsWith("original/");
    const docDe = (h2) => (h2.startsWith("lire/") ? h2.slice(5) : h2.startsWith("original/") ? h2.slice(9) : null);
    if ((page === "lire" || page === "original") && precedente && !estDoc(precedente)) positions.set(precedente, window.scrollY);
    if (visite) placesPage.set(precedente, places.get(visite) || 0);
    const connue = history.state && history.state.visite;
    visite = connue || `${Date.now().toString(36)}-${visites += 1}`;
    if (!connue) { try { history.replaceState({ ...(history.state || {}), visite }, ""); } catch (e) { /* tant pis : la page s’ouvrira en haut */ } }
    const placeRendue = premiere ? 0 : connue ? places.get(visite) : parLeFil ? placesPage.get(h) : 0;
    parLeFil = false;
    const depuisDocument = docDe(precedente);
    if (page !== "lire" && page !== "original") { fermerLecteur(); fermerTexte(); }
    arreterParole();
    fermerFeuille();
    fermerBible();
    poserPalettePage(null);
    if (page !== "shorts") fermerShorts();
    if (page !== "groupe") fermerGroupe();
    bd.fermer();
    if (page === "lire" || page === "original") retourShorts = precedente.startsWith("shorts") || retourShorts === arg ? arg : null;
    corps.classList.toggle("en-lecture", page === "lire" || page === "original");
    corps.classList.toggle("en-shorts", page === "shorts");
    marquerNav(null);
    majOnglets(page);
    let champ = null;
    if (!page) { if (MODE_TODO) journeePage(); else accueil(); }
    else if (page === "etudes") accueil();
    else if (page === "journee") journeePage(arg);
    else if (page === "niveau") niveau(arg);
    else if (page === "serie") serie(arg);
    else if (page === "chercher") champ = chercher(arg);
    else if (page === "shorts") shortsPage(arg);
    else if (page === "application") application();
    else if (page === "groupe") groupePage(arg);
    else if (page === "inviter") inviterPage(arg);
    else if (page === "commencer") commencerPage();
    else if (page === "pour") pourPage(arg);
    else if (page === "carnet") carnetPage();
    else if (page === "versets") versetsPage(arg);
    else if (page === "priere") prierePage(arg);
    else if (page === "bible") biblePage(arg);
    else if (page === "bd") bd.page(arg);
    else if (page === "lire") { fermerLecteur(); fermerTexte(); if (aTexte(arg)) lireTexte(arg); else lire(arg); }
    else if (page === "original") { fermerLecteur(); fermerTexte(); lire(arg); }
    else introuvable();
    corps.classList.toggle("a-couv", !!app.querySelector(".couv"));
    majCouleurBarre();
    majGarde();
    // retour d’un document : on retrouve sa place dans la liste
    const lienDoc = depuisDocument && app.querySelector(`a[href="#/lire/${CSS.escape(depuisDocument)}"]`);
    // lien rangé dans une liste « Leçons du jour » repliée : on la déplie
    const listeJours = lienDoc && lienDoc.closest(".jours");
    if (listeJours && listeJours.hidden) {
      const b = app.querySelector(`[aria-controls="${listeJours.id}"]`);
      if (b) basculerJours(b, true);
    }
    if (lienDoc && positions.has(h)) {
      window.scrollTo(0, positions.get(h));
      const r = lienDoc.getBoundingClientRect();
      if (r.top < 0 || r.bottom > window.innerHeight) lienDoc.scrollIntoView({ block: "center" });
      lienDoc.focus({ preventScroll: true });
    } else {
      window.scrollTo(0, placeRendue || (page === "bd" ? bd.place() : 0));
      if (!premiere) {
        if (champ && !arg) champ.focus();
        else (app.querySelector("h1[tabindex]") || app).focus({ preventScroll: true });
      }
    }
    premiere = false;
    precedente = h;
    compterPage(page, arg);
  }

  // Passer d’une page à l’autre : la nouvelle arrive en fondu, et la couverture touchée grandit jusqu’en haut de la page
  // suivante (View Transitions). Rien de cela si le navigateur ne sait pas faire, si l’on préfère moins d’animations,
  // dans les shorts, ou quand le navigateur anime déjà le retour (glissement du doigt sur iPhone).
  const moinsDAnimations = window.matchMedia("(prefers-reduced-motion: reduce)");
  let photoTouchee = null;
  let retourAnime = false;
  window.addEventListener("popstate", (ev) => { retourAnime = !!ev.hasUAVisualTransition; });
  document.addEventListener("click", (ev) => {
    const a = ev.target.closest && ev.target.closest('a[href^="#/"]');
    parLeFil = !!(a && a.closest(".fil"));
    photoTouchee = a ? a.querySelector(".livret-couv, .etude-vignette, .pour-rond") || (a.closest(".couv-jour, .etude, .resultat") || a).querySelector(".etude-vignette, .resultat-img") || a.closest(".couv") : null;
  }, true);
  window.addEventListener("hashchange", () => {
    const photo = photoTouchee;
    photoTouchee = null;
    const simple = !document.startViewTransition || moinsDAnimations.matches || retourAnime || document.hidden || corps.classList.contains("en-shorts") || location.hash.startsWith("#/shorts");
    retourAnime = false;
    if (simple) { route(); return; }
    const NOM = "mission-photo";
    if (photo && photo.isConnected) photo.style.viewTransitionName = NOM;
    let arrivee = null;
    const t = document.startViewTransition(() => {
      route();
      if (photo) photo.style.viewTransitionName = "";
      arrivee = photo && app.querySelector(".couv, .lecture-tete.avec-image");
      if (arrivee) arrivee.style.viewTransitionName = NOM;
    });
    t.ready.catch(() => {});
    t.finished.catch(() => {}).then(() => { if (arrivee) arrivee.style.viewTransitionName = ""; });
  });
  route();
  majPiedStats();
  viderEnvois();

  // ---------- mise à jour de l’application installée ----------
  // Installée sur un téléphone, l’application reste en mémoire des jours entiers et sa page ne se recharge jamais
  // d’elle-même : les nouveautés mises en ligne restaient invisibles (constaté sur iPhone). À l’ouverture, puis à
  // chaque retour au premier plan, on redemande sw.js ; dès que la page gardée par le service worker (index.html)
  // annonce d’autres fichiers que ceux qui tournent ici, la page se recharge : tout de suite si l’on vient d’arriver
  // et que rien n’est en cours (saisie, lecture à voix haute, révision, prière…), sinon au prochain changement de page
  // ou quand l’application passe à l’arrière-plan. La place dans la page est rendue après le rechargement.
  // window.__sw : seulement pour les essais locaux (le site d’essai est en http).
  const majPlace = (() => { try { const v = JSON.parse(sessionStorage.getItem("mission.maj.place") || "null"); sessionStorage.removeItem("mission.maj.place"); return v; } catch (e) { return null; } })();
  if (majPlace && majPlace.h === location.hash && majPlace.y > 0) {
    // le contenu (étude, liste) arrive parfois après coup : on réessaie jusqu’à ce que la page soit assez haute
    let essais = 0;
    let touche = false;   // dès que l’on touche la page, on ne la déplace plus
    ["pointerdown", "touchstart", "wheel", "keydown"].forEach((ev) => window.addEventListener(ev, () => { touche = true; }, { once: true, passive: true }));
    const replacer = () => {
      if (touche) return;
      window.scrollTo(0, majPlace.y);
      essais += 1;
      if (Math.abs(window.scrollY - majPlace.y) > 4 && essais < 40) setTimeout(replacer, 150);
    };
    setTimeout(replacer, 0);
  }
  if (majPlace) setTimeout(() => bulle("Application mise à jour"), 600);
  if ("serviceWorker" in navigator && (location.protocol === "https:" || window.__sw)) {
    const ANNONCES = /(?:src|href)="((?:assets|donnees)\/[^"?]+\?v=\d+)"/g;
    const ici = new Set([...document.querySelectorAll("script[src], link[href]")].map((e) => e.getAttribute("src") || e.getAttribute("href")));
    let perimee = false;
    let arrivee = Date.now();
    let dernierControle = 0;
    // rien ne doit être coupé : un texte en cours, une lecture à voix haute, une révision, un temps de prière, une projection
    const occupe = () => {
      const a = document.activeElement;
      if (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return true;
      if ([...document.querySelectorAll("textarea, input")].some((c) => !/^(checkbox|radio|button|submit|hidden|range|file)$/.test(c.type) && c.value !== c.defaultValue)) return true;
      if (window.speechSynthesis && (window.speechSynthesis.speaking || window.speechSynthesis.pending)) return true;
      if ([...document.querySelectorAll("video, audio")].some((m) => !m.paused && !m.ended)) return true;
      return !!document.fullscreenElement || document.body.classList.contains("en-shorts")
        || !!document.querySelector(".vs-carte, .jp-temps, .proj-diapo, .rv-fil, .feuille, .lecteur-zone.projection");
    };
    const recharger = () => {
      try {
        // jamais deux rechargements de suite, quoi qu’il arrive
        if (Date.now() - (Number(sessionStorage.getItem("mission.maj.quand")) || 0) < 120000) return;
        sessionStorage.setItem("mission.maj.quand", String(Date.now()));
        sessionStorage.setItem("mission.maj.place", JSON.stringify({ h: location.hash, y: Math.round(window.scrollY) }));
      } catch (e) { return; }
      location.reload();
    };
    const tenter = (changementDePage) => {
      if (!perimee || occupe()) return;
      if (document.hidden || changementDePage || Date.now() - arrivee < 60000) recharger();
    };
    // la page que le service worker servirait maintenant annonce-t-elle d’autres fichiers que ceux d’ici ?
    const comparer = async () => {
      if (perimee || !("caches" in window)) return;
      try {
        // tant que le nouveau service worker n’a pas pris la main, la page rechargée serait encore l’ancienne
        const reg = await navigator.serviceWorker.getRegistration();
        if (!reg || reg.installing || reg.waiting) return;
        const noms = (await caches.keys()).filter((k) => /^mission-v\d+$/.test(k)).sort((x, y) => Number(y.slice(9)) - Number(x.slice(9)));
        const rep = noms.length ? await (await caches.open(noms[0])).match("index.html") : null;
        if (!rep) return;
        const annonces = [...(await rep.text()).matchAll(ANNONCES)].map((m) => m[1]);
        if (annonces.length && annonces.some((f) => !ici.has(f))) { perimee = true; tenter(false); }
      } catch (e) { /* cache illisible : on ne recharge pas */ }
    };
    navigator.serviceWorker.addEventListener("controllerchange", () => setTimeout(comparer, 400));
    navigator.serviceWorker.register("sw.js").then((reg) => {
      const controler = () => {
        if (perimee) { tenter(false); return; }
        if (navigator.onLine === false) return;
        if (Date.now() - dernierControle < 60000) { comparer(); return; }
        dernierControle = Date.now();
        reg.update().catch(() => {}).then(comparer);
      };
      setTimeout(controler, 3000);
      setTimeout(comparer, 15000);
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) { tenter(false); return; }
        arrivee = Date.now();
        controler();
      });
      window.addEventListener("hashchange", () => setTimeout(() => tenter(true), 0));
    }).catch(() => {});
  }
})();
