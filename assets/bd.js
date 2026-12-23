/* Mission — la Bible en BD : #/bd, #/bd/<bande dessinée>, #/bd/<bande dessinée>/<chapitre>
   Une bande dessinée se lit comme un webtoon : une seule image de haut en bas, un chapitre à la fois.
   Données : donnees/bd.js (window.BD), images : assets/images/bd/<id>/, faites par outils/bd/decouper.py.
   app.js donne les outils du site (typographie, icônes, tête de page, mémoire…) et appelle : rond(), etagere(),
   chercher(), pourChapitre() pour ses pages, page(arg) et place() pour la route, fermer() en changeant de page. */
(function () {
  "use strict";

  window.MissionBD = function (o) {
    const { app, corps, esc, fr, norm, icone, chevron, chevronDroit, tete, styleCouv, pluriel, taille, bulle, memoire, lireJson,
      partagerLien, lienPartage, introuvable, demander } = o;
    const BDS = window.BD || [];
    const TEINTE = [52, 80];                        // la terre cuite et l'or des dessins
    const FONDS = ["#F7F2E8", "#161210"];           // l'espace entre les cases : crème le jour, noir la nuit
    const LARGEUR = 1000;                           // largeur des images
    const CACHE = "mission-contenu";                // le cache où sw.js range les images déjà vues
    const dessin = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="2"/><path d="M3.5 10.5h17M11.5 3.5v7M8.5 10.5v10"/></svg>';

    const trouver = (id) => BDS.find((b) => b.id === id);
    const deux = (n) => String(n).padStart(2, "0");
    const dossier = (b) => `assets/images/bd/${b.id}/`;
    const tranche = (b, c, k) => `${dossier(b)}${deux(c.n)}-${k + 1}.webp?v=${c.v}`;
    const vignette = (b, n) => `${dossier(b)}v${deux(n)}.webp`;
    const nomBd = (b) => `${b.titre}, ${b.sous}`;
    const lien = (b, c) => `#/bd/${b.id}${c ? `/${c.n}` : ""}`;

    // ---------- où l'on en est (gardé sur l'appareil, clé mission.bd) ----------
    // ch : le chapitre ouvert en dernier ; pos : l'endroit (part de sa hauteur) ; lus : les chapitres lus jusqu'au bout
    const VIDE = { ch: 0, pos: 0, lus: [] };
    const suivi = {
      tout: () => lireJson("mission.bd", {}, (x) => !!x && typeof x === "object" && !Array.isArray(x)),
      de(b) { const s = { ...VIDE, ...(this.tout()[b.id] || {}) }; return { ...s, lus: Array.isArray(s.lus) ? s.lus : [] }; },
      maj(b, f) { const t = this.tout(), s = this.de(b); f(s); t[b.id] = s; memoire.ecrire("mission.bd", JSON.stringify(t)); },
    };
    // le chapitre à ouvrir ensuite : celui qu'on lisait, sinon le premier pas encore lu après lui
    const aSuivre = (b) => {
      const s = suivi.de(b);
      if (!s.ch) return null;
      const reste = b.chapitres.filter((c) => !s.lus.includes(c.n));
      return reste.find((c) => c.n >= s.ch) || reste[0] || null;
    };

    // ---------- sur les pages du site ----------
    // les petites images de l'accueil, gardées d'avance avec celles des études (« garde », app.js)
    const vignettes = () => BDS.flatMap((b) => [0, ...b.chapitres.map((c) => c.n)].map((n) => vignette(b, n)));
    // accueil, rangée ronde : la BD tout de suite
    const rond = () => BDS.slice(0, 1).map((b) => `<li><a class="pour-lien" href="#/bd"><span class="pour-rond"><img src="${vignette(b, 5)}" alt="" width="480" height="640"
        loading="lazy" decoding="async" style="object-position:52% 8%" onerror="reessayer(this)"></span>La Bible en\u00a0BD</a></li>`).join("");

    const couverture = (b) => `<a class="livret bd-couverture" href="${lien(b)}">
        <span class="livret-couv" style="${styleCouv(TEINTE)}"><img src="${vignette(b, 0)}" alt="${esc(nomBd(b))}" width="480" height="643" loading="lazy" decoding="async" onerror="reessayer(this)"></span>
        <span class="livret-compte">${pluriel(b.chapitres.length, "chapitre", "chapitres")}</span>
      </a>`;
    const livretChapitre = (b, c, lus) => `<a class="livret" href="${lien(b, c)}">
        <span class="livret-couv" style="${styleCouv(TEINTE)}">
          <img src="${vignette(b, c.n)}" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)">
          ${lus.includes(c.n) ? `<span class="livret-fini" aria-hidden="true">${icone.coche}</span>` : ""}
          <span class="livret-titre${c.t.length > 20 ? " long" : ""}"><span class="livret-label">Chapitre ${c.n}</span>${fr(c.t)}</span>
        </span>
        <span class="livret-compte">${esc(c.r)}</span>
      </a>`;
    // accueil, étagère : la couverture, puis les chapitres (avec plusieurs bandes dessinées : leurs couvertures)
    function etagere() {
      if (!BDS.length) return "";
      const [b] = BDS, seule = BDS.length === 1, { lus } = suivi.de(b), suite = aSuivre(b);
      const chapitres = suite && lus.length ? b.chapitres.slice(b.chapitres.indexOf(suite)) : b.chapitres;      // à partir de celui qu'on lit
      return `<section class="dedans etagere bd-etagere" aria-labelledby="bd-etagere-titre">
        <div class="etagere-tete">
          <h2 id="bd-etagere-titre" class="etagere-titre">${dessin}La Bible en BD</h2>
          <p class="etagere-sous">${seule ? `${fr(nomBd(b))} : ${esc(b.ref)}, à lire en faisant défiler.` : "Des histoires de la Bible, à lire en faisant défiler."}</p>
          <a class="etagere-tout" href="#/bd">Tout voir${chevronDroit}</a>
        </div>
        <ul class="rayon-livrets">${seule ? [couverture(b), ...chapitres.map((c) => livretChapitre(b, c, lus))].map((x) => `<li>${x}</li>`).join("")
          : BDS.map((x) => `<li>${couverture(x)}</li>`).join("")}</ul>
      </section>`;
    }

    // recherche : la bande dessinée, et trois chapitres au plus
    function chercher(q) {
      const mots = norm(q).split(/\s+/).filter((m) => m.length > 2);
      if (!mots.length) return "";
      const tous = (cle) => mots.every((m) => cle.includes(m));
      const lignes = BDS.flatMap((b) => {
        const chapitres = b.chapitres.filter((c) => tous(norm(`${c.t} ${c.s}`))).slice(0, 3);
        const entiere = tous(norm(`${b.titre} ${b.sous} ${b.mots} la bible en`));
        return [...(entiere ? [`<li class="resultat"><img class="resultat-img" style="object-position:50% 4%" src="${vignette(b, 0)}" alt="" width="480" height="643" loading="lazy" decoding="async" onerror="reessayer(this)">
            <a class="resultat-titre" href="${lien(b)}">${fr(nomBd(b))}</a><span class="resultat-ou">Bande dessinée de ${pluriel(b.chapitres.length, "chapitre", "chapitres")}, ${esc(b.ref)}</span></li>`] : []),
          ...chapitres.map((c) => `<li class="resultat"><img class="resultat-img" src="${vignette(b, c.n)}" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)">
            <a class="resultat-titre" href="${lien(b, c)}">${fr(c.t)}</a><span class="resultat-ou">${fr(b.titre)} en BD, chapitre ${c.n}, ${esc(c.r)}</span></li>`)];
      });
      return lignes.length ? `<h2 class="resultats-titre">En bande dessinée</h2><ul class="resultats bd-resultats">${lignes.join("")}</ul>` : "";
    }

    // la Bible du site : sous un chapitre raconté en BD, le lien vers la bande dessinée
    function pourChapitre(cle, n) {
      return BDS.map((b) => {
        const la = b.chapitres.filter((c) => c.l.startsWith(`${cle}/${n}/`));
        if (!la.length) return "";
        const fin = la[la.length - 1];
        return `<a class="bd-lien" href="${lien(b, la[0])}"><img src="${vignette(b, la[0].n)}" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)">
          <span><small>Cette histoire en BD</small><strong>${fr(b.titre)}, ${la.length > 1 ? `chapitres ${la[0].n} à ${fin.n}` : `chapitre ${fin.n}`}</strong></span>${chevronDroit}</a>`;
      }).join("");
    }

    // ---------- la page d'une bande dessinée ----------
    function toutes() {
      document.title = "La Bible en BD — Mission";
      app.innerHTML = `
        ${tete({ photo: `bd/${BDS[0].id}/tete`, y: 30, gy: 32, teinte: TEINTE, etapes: [["Accueil", "#/"], ["La Bible en BD"]], titre: "La Bible en BD",
          chapeau: "Des histoires de la Bible en bandes dessinées, avec le texte de la Louis Segond 1910." })}
        <div class="page page-bd"><ul class="bd-couvertures">${BDS.map((b) => `<li>${couverture(b)}</li>`).join("")}</ul></div>`;
      return true;
    }

    function album(b) {
      document.title = `${nomBd(b)} — La Bible en BD — Mission`;
      const s = suivi.de(b), total = b.chapitres.length, faits = s.lus.length, fini = faits >= total;
      const suite = aSuivre(b), ouvrir = suite || b.chapitres[0];
      const etapes = [["Accueil", "#/"], ...(BDS.length > 1 ? [["La Bible en BD", "#/bd"], [b.titre]] : [["La Bible en BD"]])];
      app.innerHTML = `
        ${tete({ photo: `bd/${b.id}/tete`, x: 50, y: 38, gx: 50, gy: 33, teinte: TEINTE, classe: "couv-serie couv-bd", etapes, titre: fr(b.titre),
          suite: `<p class="bd-sous">${fr(b.sous.charAt(0).toUpperCase() + b.sous.slice(1))}</p>
            <p class="couv-compte">Bande dessinée · ${pluriel(total, "chapitre", "chapitres")} · ${esc(b.ref)}</p>
            <div class="serie-progression">
              ${fini ? `<p class="progression-texte progression-fini">${icone.coche}Lue en entier : les ${total} chapitres</p>`
                : faits ? `<p class="progression-texte"><strong>${faits}</strong> ${faits > 1 ? "chapitres lus" : "chapitre lu"} sur ${total}</p>
                  <span class="progression-barre" aria-hidden="true"><span style="width:${Math.round((faits / total) * 100)}%"></span></span>` : ""}
              <p class="progression-suite"><a class="bt-or" href="${lien(b, ouvrir)}" aria-label="${fini ? "Relire" : suite ? "Continuer" : "Commencer"} : chapitre ${ouvrir.n}, ${esc(ouvrir.t)}">${fini ? "Relire" : suite ? "Continuer" : "Commencer"}${chevronDroit}</a>
                <span class="progression-nom" aria-hidden="true">Chapitre ${ouvrir.n} · ${fr(ouvrir.t)}</span></p>
            </div>` })}
        <div class="page page-serie page-bd">
          <div class="serie-mise">
            <p class="chapeau serie-presentation">${fr(b.texte)} Le texte est celui de la Bible Louis Segond 1910.</p>
            <div class="serie-cote"><div class="serie-outils">
              <button type="button" class="serie-outil" data-bd-partager>${icone.partager}<span>Partager</span></button>
              <a class="serie-outil" href="#/bible/${b.livre}">${icone.bible}<span>Lire dans la Bible</span></a>
              <span class="bd-hors-ligne" data-bd-hors-ligne="${b.id}"></span>
            </div></div>
            <section class="serie-etudes" aria-labelledby="bd-chapitres-titre">
              <h2 id="bd-chapitres-titre" class="section-titre">Les chapitres</h2>
              <ol class="bd-chapitres">${b.chapitres.map((c) => `<li class="${s.lus.includes(c.n) ? "lu" : ""}"><a href="${lien(b, c)}">
                <span class="bd-image"><img src="${vignette(b, c.n)}" alt="" width="480" height="640" loading="${c.n < 5 ? "eager" : "lazy"}" decoding="async" onerror="reessayer(this)">${s.lus.includes(c.n) ? `<span class="livret-fini">${icone.coche}</span>` : ""}</span>
                <span class="bd-texte"><span class="bd-num">Chapitre ${c.n}${s.lus.includes(c.n) ? '<span class="cache">, lu</span>' : ""}</span><strong>${fr(c.t)}</strong><span>${fr(c.s)}</span><small>${esc(c.r)}</small></span></a></li>`).join("")}</ol>
              <p class="bd-credits">Bande dessinée d’${esc(b.auteur)}, illustrations créées par IA. Quelques passages ne sont pas repris : l’histoire entière se lit <a href="#/bible/${b.livre}">dans la Bible</a>.</p>
            </section>
          </div>
        </div>`;
      const ac = (session = new AbortController());
      app.querySelector(".page-bd").addEventListener("click", (ev) => {
        if (ev.target.closest("[data-bd-partager]")) partager(b);
        else if (ev.target.closest("[data-bd-garder]")) garder(b);
        else if (ev.target.closest("[data-bd-arreter]")) { if (garde && Date.now() - garde.debut > 1200) garde.ac.abort(); }
        else if (ev.target.closest("[data-bd-retirer]")) retirer(b);
      }, { signal: ac.signal });
      majHorsLigne(b);
      return true;
    }
    const partager = (b, c) => (c
      ? partagerLien(`${b.titre}, chapitre ${c.n}`, `${b.titre} en BD, chapitre ${c.n} : ${c.t} (${c.r})`, lienPartage(`bd/${b.id}/${c.n}`))
      : partagerLien(nomBd(b), `${nomBd(b)} : ${b.ref} en bande dessinée`, lienPartage(`bd/${b.id}`)));

    // ---------- sans réseau : toute la bande dessinée gardée sur l'appareil, à la demande ----------
    // Un chapitre lu reste de lui-même sur l'appareil (sw.js) ; ce bouton prend aussi les autres. Les vignettes, elles, sont
    // gardées d'office avec celles des études.
    const adresses = (b) => [...[...b.chapitres, ...(b.fin ? [b.fin] : [])].flatMap((c) => c.i.map((x, k) => tranche(b, c, k))),
      `${dossier(b)}tete.webp`];
    let garde = null;      // le téléchargement en cours : { b, ac, debut, fait, sur }
    const zoneGarde = (b) => document.querySelector(`[data-bd-hors-ligne="${b.id}"]`);
    async function majHorsLigne(b) {
      const zone = zoneGarde(b);
      if (!zone || !("caches" in window)) return;
      const bouton = (action, ic, texte, plus = "") => `<button type="button" class="serie-outil" data-bd-${action}${plus}>${ic}<span>${texte}</span></button>`;
      if (garde && garde.b === b) { zone.innerHTML = bouton("arreter", icone.horsLigne, `${garde.fait} sur ${garde.sur} · Arrêter`, ' aria-busy="true"'); return; }
      let tout = false;
      try { tout = (await Promise.all(adresses(b).map((u) => caches.match(u)))).every(Boolean); } catch (e) { /* cache interdit : rien n'est gardé */ }
      if (!zone.isConnected || (garde && garde.b === b)) return;
      zone.innerHTML = tout ? bouton("retirer", icone.coche, `Hors ligne · ${taille(b.o)} · Retirer`, ' aria-pressed="true"') : bouton("garder", icone.horsLigne, `Garder hors ligne (${taille(b.o)})`);
    }
    async function garder(b) {
      if (garde) return;
      const file = adresses(b), ac = new AbortController();
      const g = (garde = { b, ac, debut: Date.now(), fait: 0, sur: file.length });
      majHorsLigne(b);
      let erreur = null;
      try {
        const c = await caches.open(CACHE);
        const porteur = async () => {
          for (let u = file.shift(); u !== undefined && !erreur; u = file.shift()) {
            try {
              if (!(await caches.match(u))) {
                const r = await demander(u, ac.signal);
                if (!r.ok) throw new Error(String(r.status));
                await c.put(u, r);
              }
              g.fait += 1;
              const z = zoneGarde(b), t = z && z.querySelector("[data-bd-arreter] span");
              if (t) t.textContent = `${g.fait} sur ${g.sur} · Arrêter`;
            } catch (e) { erreur = e; }
          }
        };
        await Promise.all([porteur(), porteur(), porteur(), porteur()]);
        if (!erreur && navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
      } catch (e) { erreur = e; }
      garde = null;
      bulle(!erreur ? `${b.titre} en BD : lisible sans réseau`
        : ac.signal.aborted ? "Téléchargement arrêté. Ce qui est arrivé reste gardé."
          : erreur.name === "QuotaExceededError" ? "Il n’y a pas assez de place sur cet appareil pour tout garder."
            : "Pas tout gardé : vérifiez la connexion, puis réessayez.");
      majHorsLigne(b);
    }
    async function retirer(b) {
      try { const c = await caches.open(CACHE); await Promise.all(adresses(b).map((u) => c.delete(u))); } catch (e) { /* rien à retirer */ }
      bulle(`${b.titre} en BD n’est plus gardée hors ligne`);
      majHorsLigne(b);
    }

    // ---------- le lecteur : un chapitre, de haut en bas ----------
    let session = null;      // les écoutes de la page ouverte
    let reprise = null;      // { b, c, pos } : où reprendre le chapitre qui s'ouvre
    const uneTranche = (b, c, k, vite) => { const [h, f, t] = c.i[k];
      return `<img src="${tranche(b, c, k)}" width="${LARGEUR}" height="${h}" alt="${esc(t)}" style="background:${FONDS[f]}" loading="${vite ? "eager" : "lazy"}"${vite && !k ? ' fetchpriority="high"' : ""} decoding="async">`; };

    function chapitre(b, c) {
      const rang = b.chapitres.indexOf(c), apres = b.chapitres[rang + 1], avant = b.chapitres[rang - 1];
      const s = suivi.de(b);
      reprise = s.ch === c.n && s.pos > 0.02 ? { b, c, pos: s.pos } : null;
      suivi.maj(b, (x) => { if (x.ch !== c.n) { x.ch = c.n; x.pos = 0; } });
      document.title = `${c.t} — ${b.titre} en BD, chapitre ${c.n} — Mission`;
      corps.classList.add("en-bd");
      const fin = !apres && b.fin ? b.fin : null;
      app.innerHTML = `
        <div class="bd-lecteur">
          <div class="bd-barre">
            <a class="bd-retour" href="${lien(b)}" aria-label="Tous les chapitres de ${esc(b.titre)}">${chevron}<span>Chapitres</span></a>
            <h1 class="bd-titre" tabindex="-1"><span>${fr(b.titre)}, chapitre ${c.n}</span>${fr(c.t)}</h1>
            <button type="button" class="bd-outil" data-bd-partager aria-label="Partager ce chapitre">${icone.partager}</button>
            <span class="bd-avance" aria-hidden="true"><span></span></span>
          </div>
          <div class="bd-bande">${c.i.map((x, k) => uneTranche(b, c, k, k < 2)).join("")}${fin ? fin.i.map((x, k) => uneTranche(b, fin, k)).join("") : ""}</div>
          <footer class="bd-fin">
            ${apres ? `<a class="bd-suite" href="${lien(b, apres)}"><img src="${vignette(b, apres.n)}" alt="" width="480" height="640" loading="lazy" decoding="async" onerror="reessayer(this)">
              <span><small>Chapitre ${apres.n}</small><strong>${fr(apres.t)}</strong></span>${chevronDroit}</a>`
              : `<p class="bd-fin-titre">Fin de l’histoire</p>`}
            <div class="bd-fin-liens">
              <a href="#/bible/${c.l}">${icone.bible}<span>${esc(c.r)} dans la Bible</span></a>
              ${avant ? `<a href="${lien(b, avant)}">${icone.lecture}<span>Chapitre ${avant.n}</span></a>` : ""}
              <a href="${lien(b)}">${icone.sommaire}<span>Tous les chapitres</span></a>
              <button type="button" data-bd-partager>${icone.partager}<span>${apres ? "Partager" : "Partager la BD"}</span></button>
              <button type="button" data-signaler>${icone.note}<span>Signaler un problème</span></button>
            </div>
          </footer>
          <div class="bd-note" role="status" hidden><span>Vous reprenez où vous vous étiez arrêté.</span><button type="button" data-bd-debut>Revenir au début</button></div>
        </div>`;
      const { signal } = (session = new AbortController());
      const lecteur = app.querySelector(".bd-lecteur"), bande = lecteur.querySelector(".bd-bande"), barre = lecteur.querySelector(".bd-barre");
      const avance = barre.querySelector(".bd-avance span"), note = lecteur.querySelector(".bd-note");

      lecteur.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-bd-partager]")) partager(b, apres || ev.target.closest(".bd-barre") ? c : null);
        else if (ev.target.closest("[data-bd-debut]")) { note.hidden = true; window.scrollTo({ top: 0, behavior: "auto" }); }
        else if (ev.target.closest("[data-bd-encore]")) bande.querySelectorAll(".bd-manque").forEach(revenir);
        else if (ev.target.closest(".bd-bande")) barre.classList.toggle("cachee");      // toucher la BD montre ou range la barre
      }, { signal });

      // les tranches arrivent dans l'ordre : chacune, une fois là, appelle les deux suivantes
      const toutesTranches = () => [...bande.children];
      const brancher = (im) => {
        const suite = () => toutesTranches().slice(toutesTranches().indexOf(im) + 1).slice(0, 2).forEach((x) => { if (x.tagName === "IMG") x.loading = "eager"; });
        im.addEventListener("load", suite, { once: true, signal });
        im.addEventListener("error", () => {
          // deux essais, puis la place garde le texte : l'histoire se suit quand même
          if (!im.dataset.encore) { im.dataset.encore = "1"; setTimeout(() => { if (im.isConnected) im.src = im.getAttribute("src"); }, 1500); return; }
          const x = document.createElement("div");
          x.className = "bd-manque";
          x.image = im;
          x.innerHTML = `<p><strong>Cette partie n’est pas arrivée.</strong> Il faut une connexion la première fois.</p><p class="bd-manque-texte">${fr(im.alt)}</p><button type="button" class="doc principal" data-bd-encore>Réessayer</button>`;
          im.replaceWith(x);
        }, { signal });
        if (im.complete && im.naturalWidth) suite();
      };
      const revenir = (x) => { const im = x.image.cloneNode(); delete im.dataset.encore; im.loading = "eager"; x.replaceWith(im); brancher(im); };
      toutesTranches().forEach(brancher);

      // défilement : la barre se range en descendant et revient en remontant ; l'endroit est retenu ; la fin marque le chapitre lu
      let y0 = window.scrollY, prevu = false, ecrit = 0, lu = s.lus.includes(c.n), bouge = false;
      const mesurer = () => {
        prevu = false;
        if (signal.aborted) return;
        const y = window.scrollY, r = bande.getBoundingClientRect(), h = window.innerHeight;
        const bas = r.bottom < h + 60;
        if (y < 90 || y < y0 - 5 || bas) barre.classList.remove("cachee");
        else if (y > y0 + 5) barre.classList.add("cachee");
        if (Math.abs(y - y0) > 5) y0 = y;
        avance.style.width = `${Math.round(100 * Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - h))))}%`;
        if (bas && bouge && !lu) {
          lu = true;
          suivi.maj(b, (x) => { x.ch = c.n; x.pos = 0; if (!x.lus.includes(c.n)) x.lus.push(c.n); });
          if (apres && !(navigator.connection && navigator.connection.saveData)) [0, 1].forEach((k) => { if (apres.i[k]) new Image().src = tranche(b, apres, k); });
        } else if (Date.now() - ecrit > 700) {
          ecrit = Date.now();
          suivi.maj(b, (x) => { x.ch = c.n; x.pos = bas ? 0 : Math.max(0, Math.round((-r.top / r.height) * 1e4) / 1e4); });
        }
        if (!note.hidden && Math.abs(y - (note.depart || y)) > h * 1.5) note.hidden = true;
      };
      const demanderMesure = () => { if (!prevu) { prevu = true; requestAnimationFrame(mesurer); } };
      let arrete = 0;      // une dernière mesure quand le défilement s'est arrêté : c'est là que l'on reprendra
      window.addEventListener("scroll", () => { bouge = true; demanderMesure(); clearTimeout(arrete); arrete = setTimeout(mesurer, 750); }, { signal, passive: true });
      window.addEventListener("resize", demanderMesure, { signal });
      barre.addEventListener("focusin", () => barre.classList.remove("cachee"), { signal });
      return true;
    }

    // la hauteur où poser la page qui vient de s'ouvrir (route(), app.js) : 0, sauf un chapitre laissé en route
    function place() {
      const p = reprise;
      reprise = null;
      const bande = p && app.querySelector(".bd-bande"), note = p && app.querySelector(".bd-note");
      if (!bande) return 0;
      // la page de fin suit le dernier chapitre dans la même bande : la part se compte sur l'ensemble, comme à l'écriture
      const y = Math.round(bande.getBoundingClientRect().top + window.scrollY + p.pos * bande.offsetHeight);
      note.hidden = false;
      note.depart = y;
      setTimeout(() => { note.hidden = true; }, 7000);
      return y;
    }

    function fermer() {
      if (session) { session.abort(); session = null; }
      corps.classList.remove("en-bd");
    }

    function page(arg) {
      const [id, n] = String(arg || "").split("/");
      if (!BDS.length) return introuvable();
      if (!id) return BDS.length === 1 ? album(BDS[0]) : toutes();
      const b = trouver(id);
      if (!b) return introuvable();
      if (!n) return album(b);
      const c = b.chapitres.find((x) => String(x.n) === n);
      return c ? chapitre(b, c) : introuvable();
    }

    return { vignettes, rond, etagere, chercher, pourChapitre, page, place, fermer };
  };
})();
