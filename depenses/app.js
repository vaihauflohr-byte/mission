/* =====================================================================
   Dépenses — l'appli des dépenses du foyer (mission.ka-ilei.com/depenses/). Voir LISEZMOI.md, partie « Dépenses ».
   - Une dépense se note en photo (Claude lit le ticket) ou en tapant le montant, dans une enveloppe.
   - L'accueil dit combien il reste depuis la paie, enveloppe par enveloppe, et cette semaine.
   - Tout reste sur le téléphone (localStorage) et suit d'un téléphone à l'autre par la fonction Supabase
     « depenses » (supabase/functions/depenses/index.ts ; base : supabase/depenses.sql).
   - Documents : « reglages » (enveloppes, étapes de la paie, objectif d'épargne…) et un par année (« annee-2026 »),
     mis à plat en entrées datées { e: { id: { v, m } }, x: { id: ms } } : la plus récente gagne.
   - Les montants et réglages du foyer ne sont jamais dans ce fichier (le dépôt est public) : ils vivent dans le
     document « reglages » du foyer.
   ===================================================================== */
"use strict";
(() => {
  const FONCTION = "https://zhxbjarkimttlmfvvcyb.supabase.co/functions/v1/depenses";
  const CLES = {
    docs: "depenses.docs", envoye: "depenses.envoye", connus: "depenses.connus", jeton: "depenses.jeton",
    moi: "depenses.moi", theme: "depenses.theme",
  };
  // Les enveloppes : leurs montants se règlent dans l'appli (document « reglages », entrées env-<clé>).
  const ENVELOPPES = [
    { cle: "courses", nom: "Grosses courses", icone: "🛒", aide: "supermarché : Carrefour, Champion, Super U, Easy Market…", budget: true },
    { cle: "petits", nom: "Petits achats", icone: "🥖", aide: "épicerie du quartier, pain, snack, roulotte", budget: true },
    { cle: "sante", nom: "Pharmacie et médecin", icone: "💊", aide: "pharmacie, médecin, opticien, dentiste", budget: true },
    { cle: "divers", nom: "Vêtements, coiffure, divers", icone: "👕", aide: "vêtements, chaussures, coiffeur, maison", budget: true },
    { cle: "essence", nom: "Essence", icone: "⛽", aide: "station-service", budget: true },
    { cle: "ecole", nom: "École", icone: "🎒", aide: "fournitures, papeterie, cantine", budget: true },
    { cle: "autre", nom: "Autre", icone: "🎁", aide: "cadeaux, sorties, imprévus", budget: true },
    { cle: "voyage", nom: "Voyage", icone: "✈️", aide: "dépenses du voyage, payées avec l’argent mis de côté", budget: false },
    { cle: "kf3d", nom: "KF 3D", icone: "🖨️", aide: "achats pour KF 3D, pas pour la maison", budget: false },
  ];
  const NIVEAUX = { bon: "✓ Ça va", attention: "⚠ Presque fini", depasse: "✕ Dépassé" };

  // ---------- petits outils ----------
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const NF = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
  const nombre = (n) => NF.format(Math.round(Number(n) || 0));
  const F = (n) => `${nombre(n)} F`;
  const entier = (v) => { const n = Number(String(v ?? "").replace(/[^\d-]/g, "")); return Number.isFinite(n) ? Math.round(n) : 0; };
  const lireLS = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (_) { return d; } };
  const ecrireLS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (_) { return false; } };
  const deux = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
  const aujourdhui = () => iso(new Date());
  const maintenantHM = () => { const d = new Date(); return `${deux(d.getHours())}:${deux(d.getMinutes())}`; };
  const dateDe = (j) => { const [a, m, d] = String(j).split("-").map(Number); return new Date(a, (m || 1) - 1, d || 1, 12); };
  const plusJours = (j, n) => { const d = dateDe(j); d.setDate(d.getDate() + n); return iso(d); };
  const ecart = (a, b) => Math.round((dateDe(b) - dateDe(a)) / 86400000);
  const lundiDe = (j) => { const d = dateDe(j); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return iso(d); };
  const moisDe = (j) => String(j).slice(0, 7);
  const finDuMois = (m) => { const [a, n] = m.split("-").map(Number); return iso(new Date(a, n, 0, 12)); };
  const moisPlus = (m, n) => { const [a, k] = m.split("-").map(Number); const d = new Date(a, k - 1 + n, 1, 12); return `${d.getFullYear()}-${deux(d.getMonth() + 1)}`; };
  const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  const MOIS_C = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
  const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
  const quantieme = (d) => (d.getDate() === 1 ? "1er" : d.getDate());
  const jourCourt = (j) => { const d = dateDe(j); return `${quantieme(d)} ${MOIS_C[d.getMonth()]}`; };
  const jourMoyen = (j) => { const d = dateDe(j); return `${quantieme(d)} ${MOIS[d.getMonth()]}`; };
  const jourLong = (j) => {
    const t = aujourdhui();
    if (j === t) return "aujourd’hui";
    if (j === plusJours(t, -1)) return "hier";
    const d = dateDe(j);
    return `${JOURS[d.getDay()]} ${quantieme(d)} ${MOIS[d.getMonth()]}${d.getFullYear() !== dateDe(t).getFullYear() ? ` ${d.getFullYear()}` : ""}`;
  };
  const nomMois = (m) => { const [a, n] = m.split("-").map(Number); return `${MOIS[n - 1]} ${a}`; };
  const nouvelId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  const estIOS = () => /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const installee = () => navigator.standalone === true || (window.matchMedia && matchMedia("(display-mode: standalone)").matches);
  // page ouverte dans le navigateur d'une appli (Messenger, Facebook, Instagram…) : l'appli ne peut pas s'y installer
  const navigateurIntegre = () => /FBAN|FBAV|FB_IAB|FBIOS|Instagram|Line\/|MicroMessenger|Snapchat|musical_ly|TikTok/i.test(navigator.userAgent);
  // le code d'une invitation dans un texte : le code seul, ou le lien entier
  function codeDans(t) {
    const s = String(t || "").toUpperCase().trim();
    const m = s.match(/REJOINDRE\/([A-Z0-9]{4})-?([A-Z0-9]{4})/) || s.match(/\b([A-Z0-9]{4})-([A-Z0-9]{4})\b/) || s.match(/^([A-Z0-9]{4})([A-Z0-9]{4})$/);
    return m ? `${m[1]}-${m[2]}` : "";
  }
  async function copier(t) {
    try { await navigator.clipboard.writeText(t); return true; } catch (_) { /* ancienne méthode */ }
    try {
      const z = document.createElement("textarea");
      z.value = t; z.setAttribute("readonly", ""); z.style.position = "fixed"; z.style.opacity = "0";
      document.body.appendChild(z); z.select(); z.setSelectionRange(0, t.length);
      const ok = document.execCommand("copy");
      z.remove();
      return ok;
    } catch (_) { return false; }
  }
  const ICONE_OK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>';
  const ICONE_PHOTO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>';
  const ICONE_CLAVIER = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h.01M11 10h.01M15 10h.01M7 14h10"/></svg>';
  const ICONE_IMAGE = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/></svg>';
  const ICONE_FLECHE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>';
  const ICONE_GAUCHE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>';

  // ---------- état et stockage ----------
  const E = {
    docs: lireLS(CLES.docs, {}) || {},
    envoye: lireLS(CLES.envoye, {}) || {},
    connus: lireLS(CLES.connus, {}) || {},
    jeton: lireLS(CLES.jeton, "") || "",
    moi: lireLS(CLES.moi, null),
    cache: null,
    sync: { enCours: false, encore: false, minuterie: 0, etat: "", message: "", derniere: 0 },
  };
  function doc(cle) {
    if (!E.docs[cle] || typeof E.docs[cle] !== "object") E.docs[cle] = { e: {}, x: {} };
    const d = E.docs[cle];
    if (!d.e || typeof d.e !== "object") d.e = {};
    if (!d.x || typeof d.x !== "object") d.x = {};
    return d;
  }
  function sauver() {
    E.cache = null;
    if (!ecrireLS(CLES.docs, E.docs)) toast("La mémoire du téléphone est pleine : fais une sauvegarde (Plus › Sauvegarder).");
    ecrireLS(CLES.envoye, E.envoye);
    ecrireLS(CLES.connus, E.connus);
  }
  function poser(cle, id, v) {
    const d = doc(cle), avant = d.e[id];
    const m = Math.max(Date.now(), avant ? avant.m + 1 : 0, d.x[id] ? d.x[id] + 1 : 0);
    d.e[id] = { v, m };
    delete d.x[id];
    sauver();
    planifierSynchro();
  }
  function oter(cle, id) {
    const d = doc(cle), avant = d.e[id];
    delete d.e[id];
    d.x[id] = Math.max(Date.now(), avant ? avant.m + 1 : 0);
    sauver();
    planifierSynchro();
  }

  // réglages du foyer
  const reg = (cle, d) => {
    const en = E.docs.reglages && E.docs.reglages.e && E.docs.reglages.e[cle];
    return en && en.v != null ? en.v : d;
  };
  const poserReg = (cle, v) => poser("reglages", cle, v);
  function enveloppes() {
    return ENVELOPPES.map((e) => {
      const r = reg(`env-${e.cle}`, null) || {};
      const mois = entier(r.mois);
      return { ...e, nom: r.nom || e.nom, mois, ete: r.ete === undefined || r.ete === null || r.ete === "" ? mois : entier(r.ete), semaine: entier(r.semaine) };
    });
  }
  const envDe = (cle) => enveloppes().find((e) => e.cle === cle) || enveloppes().find((e) => e.cle === "autre");
  const moisEte = () => (Array.isArray(reg("ete", [])) ? reg("ete", []) : []).map(Number);
  const estEte = (j) => moisEte().includes(Number(String(j).slice(5, 7)));
  const gens = () => {
    const g = reg("gens", null);
    const l = Array.isArray(g) ? g.filter((x) => typeof x === "string" && x.trim()) : [];
    if (E.moi && E.moi.qui && !l.includes(E.moi.qui)) l.push(E.moi.qui);
    return l;
  };

  // opérations : d = dépense, r = retrait de liquide, p = paie, v = mis de côté (+) ou repris (−) pour l'objectif
  function ops() {
    if (E.cache) return E.cache;
    const l = [];
    for (const [cle, d] of Object.entries(E.docs)) {
      if (!/^annee-\d{4}$/.test(cle) || !d || !d.e) continue;
      for (const [id, en] of Object.entries(d.e)) {
        const v = en && en.v;
        if (v && typeof v === "object" && typeof v.j === "string" && v.k) l.push({ ...v, s: entier(v.s), id, cle, m: en.m });
      }
    }
    l.sort((a, b) => (b.j + (b.h || "")).localeCompare(a.j + (a.h || "")) || b.m - a.m);
    return (E.cache = l);
  }
  const cleAnnee = (j) => `annee-${String(j).slice(0, 4)}`;
  function enregistrerOp(op) {
    const id = op.id || nouvelId();
    const v = { ...op };
    delete v.id; delete v.cle; delete v.m;
    for (const k of Object.keys(v)) if (v[k] === "" || v[k] === null || v[k] === undefined) delete v[k];
    const cle = cleAnnee(v.j);
    const ancienne = op.id ? ops().find((o) => o.id === op.id) : null;
    if (ancienne && ancienne.cle !== cle) oter(ancienne.cle, id);
    poser(cle, id, v);
    return id;
  }
  const opDe = (id) => ops().find((o) => o.id === id);

  // ---------- calculs ----------
  // période en cours : depuis la dernière paie notée (au plus 45 jours), sinon depuis le 1er du mois
  function periode(ref = aujourdhui()) {
    const paie = ops().find((o) => o.k === "p" && o.j <= ref && o.j > plusJours(ref, -46));
    const debut = paie ? paie.j : `${moisDe(ref)}-01`;
    const longueur = paie ? 30 : ecart(debut, finDuMois(moisDe(ref))) + 1;
    return { debut, fin: ref, paie, ete: estEte(debut), longueur, jour: Math.min(longueur, ecart(debut, ref) + 1) };
  }
  const budgetDe = (e, ete) => (ete ? e.ete : e.mois);
  function niveau(depense, budget) {
    if (!budget) return depense > 0 ? "depasse" : "bon";
    const r = depense / budget;
    return r > 1 ? "depasse" : r >= 0.8 ? "attention" : "bon";
  }
  function bilanPeriode(debut, fin, ete) {
    const env = enveloppes();
    const dep = ops().filter((o) => o.k === "d" && o.j >= debut && o.j <= fin);
    const parEnv = {};
    for (const o of dep) parEnv[o.e] = (parEnv[o.e] || 0) + o.s;
    const quotidien = dep.filter((o) => envDe(o.e).budget);
    const budget = env.filter((e) => e.budget).reduce((t, e) => t + budgetDe(e, ete), 0);
    const depense = quotidien.reduce((t, o) => t + o.s, 0);
    return { env, dep, parEnv, budget, depense, reste: budget - depense };
  }
  const somme = (l) => l.reduce((t, o) => t + o.s, 0);
  function semaine(ref = aujourdhui()) {
    const l = lundiDe(ref);
    const tout = ops();
    const courses = somme(tout.filter((o) => o.k === "d" && o.e === "courses" && o.j >= l && o.j <= ref));
    const retire = somme(tout.filter((o) => o.k === "r" && o.j >= l && o.j <= ref));
    const retraits = tout.filter((o) => o.k === "r");
    const porteMonnaie = somme(retraits) - somme(tout.filter((o) => o.k === "d" && o.p === "liquide" && retraits.length && o.j >= retraits[retraits.length - 1].j));
    return { lundi: l, courses, retire, porteMonnaie, retraits: retraits.length };
  }
  function epargne() {
    const obj = reg("objectif", null);
    const l = ops().filter((o) => o.k === "v");
    const mis = somme(l);
    const depVoyage = somme(ops().filter((o) => o.k === "d" && o.e === "voyage"));
    return { obj: obj && obj.nom ? obj : null, mis, liste: l, depVoyage };
  }
  // la paie : ce qui part, et ce qui reste pour le mois (étapes réglées dans « reglages », entrée « paie »)
  function planPaie(montant, j) {
    const cfg = reg("paie", null);
    if (!cfg || !Array.isArray(cfg.etapes) || !cfg.etapes.length) return null;
    const obj = reg("objectif", null);
    const pct = cfg.etapes.reduce((t, e) => t + (Number(e.pct) || 0), 0);
    const seuil = entier(cfg.seuil);
    const lignes = cfg.etapes.map((e) => {
      let s = 0, surplus = 0, detail = "";
      if (Number(e.pct)) {
        const a = entier(e.arrondi) || 1;
        s = Math.ceil((montant * Number(e.pct)) / 100 / a) * a;
      } else if (Array.isArray(e.liste)) {
        s = e.liste.reduce((t, x) => t + entier(x.s), 0);
        detail = e.liste.map((x) => `${x.nom} ${F(x.s)}`).join(" · ");
      } else s = entier(e.s);
      if (e.objectif) {
        const actif = obj && obj.nom && (!obj.limite || j <= obj.limite);
        if (!actif) s = 0;
        else if (seuil && montant > seuil) {
          surplus = Math.floor(((montant - seuil) * (1 - pct / 100)) / 1000) * 1000;
          s += surplus;
        }
      }
      return { id: e.id, nom: e.nom, aide: e.aide || "", groupe: e.groupe || "", pct: Number(e.pct) || 0, objectif: !!e.objectif, montant: s, surplus, detail };
    });
    const total = lignes.reduce((t, l) => t + l.montant, 0);
    return { lignes, total, budget: montant - total, seuil, pct };
  }

  // ---------- appels à la fonction ----------
  function erreur(code, statut = 0) { const e = new Error(code); e.code = code; e.statut = statut; return e; }
  async function appel(action, donnees = {}, delai = 30000) {
    if (navigator.onLine === false) throw erreur("HORS_LIGNE");
    const ctl = new AbortController();
    const minuterie = setTimeout(() => ctl.abort(), delai);
    try {
      const r = await fetch(FONCTION, {
        method: "POST", signal: ctl.signal,
        headers: { "Content-Type": "application/json", ...(E.jeton ? { "x-jeton": E.jeton } : {}) },
        body: JSON.stringify({ action, ...donnees }),
      });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw erreur(d.erreur || "SERVEUR", r.status);
      return d;
    } catch (e) {
      if (e && e.code) throw e;
      throw erreur("HORS_LIGNE");
    } finally { clearTimeout(minuterie); }
  }

  // ---------- synchronisation ----------
  function fusionLocale(local, serveur) {
    const e = { ...((serveur && serveur.e) || {}) }, x = { ...((serveur && serveur.x) || {}) };
    for (const [id, t] of Object.entries((local && local.x) || {})) if (!(x[id] >= t)) x[id] = t;
    for (const [id, en] of Object.entries((local && local.e) || {})) if (!e[id] || e[id].m < en.m) e[id] = en;
    for (const id of Object.keys(e)) if (x[id] != null && e[id].m <= x[id]) delete e[id];
    return { e, x };
  }
  function aEnvoyer() {
    const docs = {}, envoi = {};
    for (const [cle, d] of Object.entries(E.docs)) {
      if (!/^[a-z][a-z0-9-]{0,39}$/.test(cle)) continue;
      const deja = E.envoye[cle] || {};
      const e = {}, x = {};
      for (const [id, en] of Object.entries(d.e || {})) if (deja[id] !== en.m) e[id] = en;
      for (const [id, t] of Object.entries(d.x || {})) if (deja[`x:${id}`] !== t) x[id] = t;
      if (Object.keys(e).length || Object.keys(x).length) { docs[cle] = { e, x }; envoi[cle] = { e, x }; }
    }
    return { docs, envoi };
  }
  function appliquerSynchro(res) {
    let change = false;
    for (const [cle, d] of Object.entries(res || {})) {
      if (!d || typeof d !== "object") continue;
      if (d.e) {
        const avant = JSON.stringify(E.docs[cle] || null);
        const fus = fusionLocale(E.docs[cle], d);
        E.docs[cle] = fus;
        const deja = (E.envoye[cle] = {});
        for (const [id, en] of Object.entries(fus.e)) if (d.e[id] && d.e[id].m >= en.m) deja[id] = en.m;
        for (const [id, t] of Object.entries(fus.x)) if (d.x && d.x[id] >= t) deja[`x:${id}`] = t;
        if (JSON.stringify(fus) !== avant) change = true;
      }
      if (typeof d.maj === "number") E.connus[cle] = d.maj;
    }
    sauver();
    return change;
  }
  function planifierSynchro(ms = 1500) {
    if (!E.jeton) return;
    clearTimeout(E.sync.minuterie);
    E.sync.minuterie = setTimeout(() => synchro(), ms);
  }
  async function synchro() {
    if (!E.jeton) { etatSync(""); return; }
    if (E.sync.enCours) { E.sync.encore = true; return; }
    if (navigator.onLine === false) { etatSync("hors"); return; }
    E.sync.enCours = true;
    etatSync("envoi");
    try {
      await envoyerPhotosEnAttente();
      const { docs } = aEnvoyer();
      const r = await appel("synchro", { docs, connus: E.connus }, 45000);
      const change = appliquerSynchro(r.docs);
      E.sync.derniere = Date.now();
      etatSync("ok");
      if (change && $("#feuille").hidden) rendre();
    } catch (e) {
      if (e.code === "INCONNU") { deRelier(); return; }
      etatSync(e.code === "HORS_LIGNE" ? "hors" : "erreur", e.code);
    } finally {
      E.sync.enCours = false;
      if (E.sync.encore) { E.sync.encore = false; planifierSynchro(400); }
    }
  }
  function etatSync(etat, message = "") {
    E.sync.etat = etat; E.sync.message = message;
    const b = $("#synchro");
    if (!b) return;
    const textes = { "": E.jeton ? "…" : "Sur ce téléphone", ok: "À jour", envoi: "Envoi…", hors: "Hors ligne", erreur: "À réessayer" };
    b.dataset.etat = etat;
    $(".synchro-texte", b).textContent = textes[etat] || "";
  }
  function deRelier() {
    E.jeton = ""; ecrireLS(CLES.jeton, "");
    if (E.moi) { E.moi.seul = true; delete E.moi.foyer; delete E.moi.appareil; ecrireLS(CLES.moi, E.moi); }
    E.envoye = {}; E.connus = {}; sauver();
    etatSync("");
    toast("Ce téléphone n’est plus relié au foyer. Tes dépenses restent ici ; relie-le avec un code (Plus › Téléphones).", { duree: 8000 });
  }

  // ---------- photos : compression, attente hors ligne (IndexedDB) ----------
  const IDB = (() => {
    let base = null;
    const ouvrir = () => base ? Promise.resolve(base) : new Promise((ok, ko) => {
      const r = indexedDB.open("depenses", 1);
      r.onupgradeneeded = () => r.result.createObjectStore("photos");
      r.onsuccess = () => ok((base = r.result));
      r.onerror = () => ko(r.error);
    });
    const tx = (mode, f) => ouvrir().then((b) => new Promise((ok, ko) => {
      const t = b.transaction("photos", mode), req = f(t.objectStore("photos"));
      t.oncomplete = () => ok(req ? req.result : undefined);
      t.onerror = () => ko(t.error);
    }));
    return {
      mettre: (k, v) => tx("readwrite", (s) => s.put(v, k)),
      prendre: (k) => tx("readonly", (s) => s.get(k)),
      oter: (k) => tx("readwrite", (s) => s.delete(k)),
    };
  })();
  async function compresser(fichier) {
    let img;
    try { img = await createImageBitmap(fichier, { imageOrientation: "from-image" }); }
    catch (_) {
      img = await new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ko(new Error("image")); i.src = URL.createObjectURL(fichier); });
    }
    const w = img.width, h = img.height;
    for (const [max, q] of [[1568, 0.82], [1400, 0.74], [1100, 0.7]]) {
      const r = Math.min(1, max / Math.max(w, h));
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(w * r)); c.height = Math.max(1, Math.round(h * r));
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      const url = c.toDataURL("image/jpeg", q);
      if (url.length < 1500000 || max === 1100) return url;
    }
    return "";
  }
  async function envoyerPhotosEnAttente() {
    if (!E.jeton) return;
    const enAttente = ops().filter((o) => typeof o.ph === "string" && o.ph.startsWith("attente:"));
    for (const o of enAttente.slice(0, 3)) {
      const cle = o.ph.slice(8);
      const image = await IDB.prendre(cle).catch(() => null);
      if (!image) { enregistrerOp({ ...o, ph: "" }); continue; }
      const r = await appel("envoyer-photo", { id: cle, image: String(image).split(",")[1] || "" }, 60000);
      const actuelle = opDe(o.id);
      if (actuelle && actuelle.ph === o.ph) enregistrerOp({ ...actuelle, ph: r.ph });
      await IDB.oter(cle).catch(() => {});
    }
  }

  // ---------- affichage : petites briques ----------
  function toast(message, { action, libelle, duree = 4500 } = {}) {
    const t = $("#toast");
    t.innerHTML = `<span>${esc(message)}</span>${action ? `<button type="button">${esc(libelle || "Annuler")}</button>` : ""}`;
    t.hidden = false;
    clearTimeout(toast.m);
    if (action) $("button", t).onclick = () => { t.hidden = true; action(); };
    toast.m = setTimeout(() => { t.hidden = true; }, duree);
  }
  function titre(t) { $("#titre").textContent = t; document.title = t === "Dépenses" ? "Dépenses" : `${t} · Dépenses`; }
  function jaugeHTML(depense, budget, etiquette, temps) {
    const niv = niveau(depense, budget);
    const p = budget ? Math.min(100, (depense / budget) * 100) : depense > 0 ? 100 : 0;
    return `<div class="jauge" role="img" aria-label="${esc(etiquette)}"><div class="jauge-rempli" data-niveau="${niv}" style="width:${p.toFixed(1)}%"></div>${temps != null ? `<div class="jauge-temps" style="left:calc(${(temps * 100).toFixed(1)}% - 1px)"></div>` : ""}</div>`;
  }
  function libelleOp(o) {
    if (o.k === "r") return "Retrait de liquide";
    if (o.k === "p") return `Paie${o.q ? ` de ${o.q}` : ""}`;
    if (o.k === "v") return o.s < 0 ? "Repris" : "Mis de côté";
    return o.o || envDe(o.e).nom;
  }
  function iconeOp(o) { return o.k === "r" ? "💵" : o.k === "p" ? "💰" : o.k === "v" ? "🐷" : envDe(o.e).icone; }
  function opHTML(o) {
    const details = [];
    if (o.k === "d") { if (o.o) details.push(envDe(o.e).nom); details.push(o.p === "liquide" ? "liquide" : o.p === "virement" ? "virement" : "carte"); }
    if (o.k === "v") { const ob = reg("objectif", null); if (ob && ob.nom) details.push(ob.nom); }
    if (o.n) details.push(o.n);
    if (gens().length > 1 && o.q && o.k !== "p") details.push(o.q);
    if (o.ph) details.push("📷");
    const classe = o.k === "p" ? "plus" : o.k === "d" ? "" : "neutre";
    const montant = o.k === "p" ? `+${F(o.s)}` : o.k === "v" ? `${o.s < 0 ? "−" : ""}${F(Math.abs(o.s))}` : F(o.s);
    return `<li><button type="button" class="op" data-op="${esc(o.id)}">
      <span class="op-icone" aria-hidden="true">${iconeOp(o)}</span>
      <span class="op-texte"><span class="op-lieu">${esc(libelleOp(o))}</span><span class="op-detail">${esc(details.join(" · "))}</span></span>
      <span class="op-montant montant ${classe}">${montant}</span></button></li>`;
  }
  function brancherOps(racine) {
    $$("[data-op]", racine).forEach((b) => b.addEventListener("click", () => ouvrirOp(b.dataset.op)));
  }
  function ouvrirOp(id) {
    const o = opDe(id);
    if (!o) return;
    if (o.k === "d") ouvrirSaisie(o);
    else if (o.k === "r") ouvrirRetrait(o);
    else if (o.k === "v") ouvrirVersement(o);
    else if (o.k === "p") location.hash = `#/paie/${o.id}`;
  }
  function lieuxConnus(envCle) {
    const compte = new Map();
    for (const o of ops()) {
      if (o.k !== "d" || !o.o) continue;
      const k = o.o.trim();
      const c = compte.get(k) || { n: 0, env: {} };
      c.n += 1; c.env[o.e] = (c.env[o.e] || 0) + 1;
      compte.set(k, c);
    }
    let l = Array.from(compte.entries()).map(([lieu, c]) => ({ lieu, n: c.n, env: Object.entries(c.env).sort((a, b) => b[1] - a[1])[0][0] }));
    if (envCle) l = l.filter((x) => x.env === envCle);
    return l.sort((a, b) => b.n - a.n);
  }

  // ---------- feuille (saisie, retrait…) ----------
  let feuilleHist = false;
  function ouvrirFeuille(t, construire) {
    const f = $("#feuille");
    $("#feuille-titre").textContent = t;
    const corps = $("#feuille-corps");
    corps.innerHTML = "";
    construire(corps);
    f.hidden = false;
    corps.scrollTop = 0;
    if (!feuilleHist) { history.pushState({ feuille: true }, ""); feuilleHist = true; }
  }
  function fermerFeuille(depuisHistorique) {
    const f = $("#feuille");
    if (f.hidden) return;
    f.hidden = true;
    $("#feuille-corps").innerHTML = "";
    if (finTouches) { finTouches(); finTouches = null; }
    saisieEnCours = null;
    if (feuilleHist && !depuisHistorique) { feuilleHist = false; history.back(); }
    else feuilleHist = false;
    rendre();
  }

  // clavier à chiffres (montant)
  function clavierHTML() {
    return `<div class="clavier" role="group" aria-label="Clavier">${["1", "2", "3", "4", "5", "6", "7", "8", "9", "000", "0", "⌫"]
      .map((t) => `<button type="button" data-touche="${t}" aria-label="${t === "⌫" ? "Effacer" : t}">${t}</button>`).join("")}</div>`;
  }
  function brancherClavier(racine, lire, ecrire) {
    $$("[data-touche]", racine).forEach((b) => b.addEventListener("click", () => {
      const t = b.dataset.touche;
      let v = String(lire() || "");
      if (t === "⌫") v = v.slice(0, -1);
      else if (v.length < 8) v = (v === "0" ? "" : v) + t;
      v = v.replace(/^0+(?=\d)/, "").slice(0, 8);
      ecrire(entier(v));
    }));
  }
  function ecouterTouches(lire, ecrire) {
    const f = (ev) => {
      if ($("#feuille").hidden) return;
      const cible = ev.target;
      if (cible && /^(INPUT|TEXTAREA|SELECT)$/.test(cible.tagName)) return;
      if (/^\d$/.test(ev.key)) { const v = String(lire() || ""); if (v.length < 8) ecrire(entier((v === "0" ? "" : v) + ev.key)); ev.preventDefault(); }
      else if (ev.key === "Backspace") { ecrire(entier(String(lire() || "").slice(0, -1))); ev.preventDefault(); }
    };
    document.addEventListener("keydown", f);
    return () => document.removeEventListener("keydown", f);
  }
  let finTouches = null;

  // ----- saisie d'une dépense -----
  function ouvrirSaisie(o, { fichier } = {}) {
    const s = {
      id: o ? o.id : "", montant: o ? o.s : 0, e: o ? o.e : "", lieu: o ? o.o || "" : "", p: o ? o.p || "carte" : "carte",
      j: o ? o.j : aujourdhui(), h: o ? o.h || "" : maintenantHM(), q: o ? o.q || "" : (E.moi && E.moi.qui) || "", n: o ? o.n || "" : "",
      ph: o ? o.ph || "" : "", a: o && Array.isArray(o.a) ? o.a : null, src: o ? o.src || "main" : "main", lecture: false, note: "",
      apercu: "", confirmer: false,
    };
    const env = enveloppes();
    const personnes = gens();
    ouvrirFeuille(o ? "La dépense" : "Nouvelle dépense", (c) => {
      c.innerHTML = `<div id="s-photo"></div>
        <div class="saisie-montant"><span class="valeur montant" id="s-montant"></span><span class="unite">F</span></div>
        ${clavierHTML()}
        <div class="champ"><span class="libelle" id="s-env-titre">Pour quoi ?</span>
          <div class="choix-env" role="group" aria-labelledby="s-env-titre">${env.map((e) => `<button type="button" data-env="${e.cle}" aria-pressed="false"><span aria-hidden="true">${e.icone}</span><span>${esc(e.nom)}</span></button>`).join("")}</div></div>
        <div class="champ"><label for="s-lieu">Où ?</label><input id="s-lieu" type="text" autocomplete="off" maxlength="60" placeholder="Le magasin, le snack…">
          <div class="suggestions" id="s-sugg"></div></div>
        <div class="champ"><span class="libelle" id="s-p-titre">Payé avec</span>
          <div class="segment" role="group" aria-labelledby="s-p-titre"><button type="button" data-p="carte">Carte</button><button type="button" data-p="liquide">Liquide</button><button type="button" data-p="virement">Virement</button></div></div>
        <div class="champ"><span class="libelle" id="s-j-titre">Quand ?</span>
          <div class="segment" role="group" aria-labelledby="s-j-titre"><button type="button" data-j="0">Aujourd’hui</button><button type="button" data-j="-1">Hier</button><button type="button" data-j="autre">Autre jour</button></div>
          <input type="date" id="s-date" class="entree" style="margin-top:.5rem" hidden></div>
        ${personnes.length > 1 ? `<div class="champ"><span class="libelle" id="s-q-titre">Qui a payé ?</span><div class="segment" role="group" aria-labelledby="s-q-titre">${personnes.map((p) => `<button type="button" data-q="${esc(p)}">${esc(p)}</button>`).join("")}</div></div>` : ""}
        <div class="champ"><label for="s-note">Note (si tu veux)</label><input id="s-note" type="text" maxlength="120" placeholder="Ex. : anniversaire de Léo"></div>
        <div id="s-articles"></div>
        <div class="pied-saisie"><button type="button" class="bouton large" id="s-ok">Enregistrer</button>${o ? '<button type="button" class="bouton danger large" id="s-suppr">Supprimer</button>' : ""}</div>`;

      const majMontant = () => {
        const v = $("#s-montant", c);
        v.textContent = s.montant ? nombre(s.montant) : "0";
        v.classList.toggle("vide-montant", !s.montant);
        $("#s-ok", c).disabled = !(s.montant > 0 && s.e);
      };
      const majEnv = () => { $$("[data-env]", c).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.env === s.e))); majSugg(); majMontant(); };
      const majSugg = () => {
        const l = lieuxConnus(s.e).filter((x) => x.lieu !== s.lieu).slice(0, 6);
        $("#s-sugg", c).innerHTML = l.map((x) => `<button type="button" data-lieu="${esc(x.lieu)}">${esc(x.lieu)}</button>`).join("");
        $$("[data-lieu]", c).forEach((b) => b.addEventListener("click", () => { s.lieu = b.dataset.lieu; $("#s-lieu", c).value = s.lieu; majSugg(); }));
      };
      const majP = () => $$("[data-p]", c).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.p === s.p)));
      const majQ = () => $$("[data-q]", c).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.q === s.q)));
      const majJ = () => {
        const t = aujourdhui();
        const choix = s.j === t ? "0" : s.j === plusJours(t, -1) ? "-1" : "autre";
        $$("[data-j]", c).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.j === choix)));
        const d = $("#s-date", c);
        d.hidden = choix !== "autre"; d.value = s.j; d.max = t;
      };
      const majArticles = () => {
        const z = $("#s-articles", c);
        z.innerHTML = s.a && s.a.length ? `<details><summary>Ce qu’il y a sur le ticket (${s.a.length} ligne${s.a.length > 1 ? "s" : ""})</summary><ul class="articles">${s.a.map((x) => `<li><span>${esc(x.nom)}</span><span class="montant">${F(x.prix)}</span></li>`).join("")}</ul></details>` : "";
      };
      const majPhoto = () => {
        const z = $("#s-photo", c);
        if (s.lecture) {
          z.innerHTML = `<div class="photo-apercu">${s.apercu ? `<img src="${s.apercu}" alt="">` : ""}<div class="lecture"><span class="tourne" aria-hidden="true"></span><p>Je lis ton ticket…</p></div></div>`;
          return;
        }
        if (s.ph || s.apercu) {
          z.innerHTML = `<div class="photo-apercu">${s.apercu ? `<img src="${s.apercu}" alt="Photo du ticket">` : `<span class="op-icone" aria-hidden="true">📷</span>`}
            <div><p><strong>Photo du ticket</strong></p><button type="button" class="lien" id="s-voir">Voir la photo</button> · <button type="button" class="lien" id="s-refaire">Reprendre</button></div></div>
            ${s.note ? `<p class="note-ia">${esc(s.note)}</p>` : ""}
            ${s.relire && s.imageLue && E.jeton ? `<button type="button" class="bouton-petit" id="s-relire" style="margin-top:.6rem">Relire le ticket</button>` : ""}<div class="visionneuse" id="s-vision" style="margin-top:.6rem"></div>`;
          $("#s-voir", c).addEventListener("click", () => voirPhoto(s, $("#s-vision", c)));
          $("#s-refaire", c).addEventListener("click", () => $("#photo-camera").click());
          const relire = $("#s-relire", c);
          if (relire) relire.addEventListener("click", () => lireLaPhoto(s.imageLue, s.id));
          return;
        }
        z.innerHTML = `<div class="boutons-photo"><button type="button" class="bouton second" id="s-camera">${ICONE_PHOTO}Photo du ticket</button>
          <button type="button" class="bouton second" id="s-galerie" aria-label="Choisir une photo déjà prise">${ICONE_IMAGE}</button></div>
          ${s.note ? `<p class="note-ia">${esc(s.note)}</p>` : ""}`;
        $("#s-camera", c).addEventListener("click", () => $("#photo-camera").click());
        $("#s-galerie", c).addEventListener("click", () => $("#photo-choisir").click());
      };

      brancherClavier(c, () => s.montant, (v) => { s.montant = v; majMontant(); });
      if (finTouches) finTouches();
      finTouches = ecouterTouches(() => s.montant, (v) => { s.montant = v; majMontant(); });
      $$("[data-env]", c).forEach((b) => b.addEventListener("click", () => { s.e = b.dataset.env; majEnv(); }));
      $$("[data-p]", c).forEach((b) => b.addEventListener("click", () => { s.p = b.dataset.p; majP(); }));
      $$("[data-q]", c).forEach((b) => b.addEventListener("click", () => { s.q = b.dataset.q; majQ(); }));
      $$("[data-j]", c).forEach((b) => b.addEventListener("click", () => {
        if (b.dataset.j === "autre") { s.j = s.j >= plusJours(aujourdhui(), -1) ? plusJours(aujourdhui(), -2) : s.j; majJ(); $("#s-date", c).focus(); return; }
        s.j = plusJours(aujourdhui(), Number(b.dataset.j)); majJ();
      }));
      $("#s-date", c).addEventListener("change", (ev) => { if (ev.target.value) { s.j = ev.target.value > aujourdhui() ? aujourdhui() : ev.target.value; majJ(); } });
      const champLieu = $("#s-lieu", c);
      champLieu.value = s.lieu;
      champLieu.addEventListener("input", () => {
        s.lieu = champLieu.value;
        if (!s.e) { const connu = lieuxConnus().find((x) => x.lieu.toLowerCase() === s.lieu.trim().toLowerCase()); if (connu) { s.e = connu.env; majEnv(); } }
      });
      const champNote = $("#s-note", c);
      champNote.value = s.n;
      champNote.addEventListener("input", () => { s.n = champNote.value; });

      $("#s-ok", c).addEventListener("click", () => {
        if (!(s.montant > 0 && s.e)) return;
        const id = enregistrerOp({ id: s.id || undefined, k: "d", j: s.j, h: s.h, s: s.montant, e: s.e, o: s.lieu.trim().slice(0, 60), p: s.p, q: s.q, n: s.n.trim().slice(0, 120), ph: s.ph, a: s.a && s.a.length ? s.a : null, src: s.src });
        if (finTouches) { finTouches(); finTouches = null; }
        fermerFeuille();
        toast(messageApres(id), o ? {} : { action: () => { const x = opDe(id); if (x) { oter(x.cle, x.id); rendre(); } }, libelle: "Annuler" });
      });
      if (o) {
        $("#s-suppr", c).addEventListener("click", (ev) => {
          const b = ev.currentTarget;
          if (!s.confirmer) { s.confirmer = true; b.classList.add("confirmer"); b.textContent = "Toucher encore pour supprimer"; return; }
          const garde = { ...o };
          oter(o.cle, o.id);
          if (finTouches) { finTouches(); finTouches = null; }
          fermerFeuille();
          toast("Dépense supprimée.", { action: () => { enregistrerOp(garde); rendre(); }, libelle: "Annuler" });
        });
      }
      // la photo choisie arrive ici (bouton « Photo du ticket » de la feuille ou de l'accueil)
      s.recevoirPhoto = async (f) => {
        s.lecture = true; s.note = ""; s.apercu = "";
        majPhoto();
        let image = "";
        try { image = await compresser(f); } catch (_) { image = ""; }
        if (!image) { s.lecture = false; s.note = "Je n’arrive pas à ouvrir cette photo. Tape le montant."; majPhoto(); return; }
        s.apercu = image;
        majPhoto();
        const cle = s.id || nouvelId();
        if (!s.id) s.id = cle;
        if (!E.jeton) {
          await IDB.mettre(`p-${cle}`, image).catch(() => {});
          s.ph = `local:p-${cle}`; s.src = "photo"; s.lecture = false;
          s.note = "La lecture automatique du ticket marche une fois le téléphone relié au foyer. Tape le montant.";
          majPhoto(); return;
        }
        s.ph = ""; s.imageLue = image;
        await lireLaPhoto(image, cle);
      };
      // Claude lit le ticket ; si le serveur a un raté, une 2e fois toute seule ; sinon le bouton « Relire le ticket »
      const lireLaPhoto = async (image, cle) => {
        s.lecture = true; s.relire = false; s.note = "";
        majPhoto();
        const demande = () => appel("lire", { image: image.split(",")[1], id: `t-${cle}`, enveloppes: enveloppes().map((e) => ({ cle: e.cle, nom: e.nom, aide: e.aide })) }, 70000);
        try {
          let r;
          try { r = await demande(); }
          catch (e) {
            if (!(e.code === "SERVEUR" || e.statut >= 500)) throw e;
            await new Promise((ok) => setTimeout(ok, 1500));
            r = await demande();
          }
          s.src = "photo";
          if (r.ph) {
            if (s.ph && s.ph.startsWith("attente:")) await IDB.oter(s.ph.slice(8)).catch(() => {});
            s.ph = r.ph;
          } else if (!s.ph) { await IDB.mettre(`t-${cle}`, image).catch(() => {}); s.ph = `attente:t-${cle}`; }
          const t = r.ticket;
          if (t && t.lisible) {
            s.montant = t.total || s.montant;
            if (t.date) s.j = t.date > aujourdhui() ? aujourdhui() : t.date;
            if (t.heure) s.h = t.heure;
            if (t.lieu) { s.lieu = t.lieu; champLieu.value = t.lieu; }
            if (t.enveloppe) s.e = t.enveloppe;
            if (t.moyen === "carte" || t.moyen === "liquide") s.p = t.moyen;
            s.a = Array.isArray(t.articles) ? t.articles.slice(0, 30).map((x) => ({ nom: String(x.nom).slice(0, 40), prix: entier(x.prix) })) : null;
            s.note = `Lu sur le ticket : ${F(t.total)}${t.lieu ? `, ${t.lieu}` : ""}${t.date ? `, le ${jourMoyen(t.date)}` : ""}. Vérifie, puis touche « Enregistrer ».${t.remarque ? ` ${t.remarque}` : ""}`;
          } else if (t && !t.lisible) {
            s.note = "Je n’arrive pas à lire ce ticket : tape le montant, ou reprends la photo bien à plat. La photo reste avec la dépense.";
          } else {
            s.relire = true;
            s.note = r.erreur === "IA_OCCUPEE" ? "La lecture est occupée : réessaie dans un instant, ou tape le montant. La photo reste avec la dépense."
              : "Je n’ai pas pu lire le ticket : réessaie, ou tape le montant. La photo reste avec la dépense.";
          }
        } catch (e) {
          if (!s.ph) { await IDB.mettre(`t-${cle}`, image).catch(() => {}); s.ph = `attente:t-${cle}`; }
          s.src = "photo";
          s.relire = e.code !== "QUOTA";
          s.note = e.code === "HORS_LIGNE" ? "Pas de réseau : tape le montant, ou réessaie plus tard. La photo partira toute seule."
            : e.code === "QUOTA" ? "Trop de tickets lus aujourd’hui : tape le montant." : "Je n’ai pas pu lire le ticket : réessaie, ou tape le montant.";
        }
        s.lecture = false;
        champLieu.value = s.lieu;
        majPhoto(); majEnv(); majP(); majJ(); majArticles(); majMontant();
        const corpsFeuille = $("#feuille-corps");
        if (corpsFeuille) corpsFeuille.scrollTop = 0;
      };
      saisieEnCours = s;
      majPhoto(); majEnv(); majP(); majQ(); majJ(); majArticles(); majMontant();
      if (fichier) s.recevoirPhoto(fichier);
    });
  }
  let saisieEnCours = null;
  async function voirPhoto(s, zone) {
    zone.innerHTML = `<div class="lecture"><span class="tourne" aria-hidden="true"></span><p>Chargement…</p></div>`;
    try {
      let src = s.apercu || "";
      if (!src && /^(attente|local):/.test(s.ph)) src = await IDB.prendre(s.ph.split(":")[1]);
      if (!src && s.ph) src = (await appel("photo", { ph: s.ph })).url;
      zone.innerHTML = src ? `<img src="${esc(src)}" alt="Photo du ticket">` : `<p class="petit">La photo n’est plus disponible.</p>`;
    } catch (e) {
      zone.innerHTML = `<p class="petit">${e.code === "HORS_LIGNE" ? "Il faut du réseau pour voir la photo." : "Impossible d’afficher la photo pour l’instant."}</p>`;
    }
  }
  function messageApres(id) {
    const o = opDe(id);
    if (!o) return "Enregistré.";
    const t = aujourdhui();
    const env = envDe(o.e);
    if (o.e === "courses" && env.semaine) {
      const reste = env.semaine - semaine(t).courses;
      return reste >= 0 ? `Enregistré. Il reste ${F(reste)} pour les grosses courses cette semaine.` : `Enregistré. Grosses courses : ${F(-reste)} de plus que prévu cette semaine.`;
    }
    const p = periode(t);
    const b = bilanPeriode(p.debut, t, p.ete);
    const budget = budgetDe(env, p.ete);
    if (env.budget && budget) {
      const reste = budget - (b.parEnv[o.e] || 0);
      return reste >= 0 ? `Enregistré. ${env.nom} : il reste ${F(reste)}.` : `Enregistré. ${env.nom} : ${F(-reste)} de plus que prévu.`;
    }
    return `Enregistré : ${F(o.s)}.`;
  }

  // ----- retrait de liquide -----
  function ouvrirRetrait(o) {
    const env = envDe("petits");
    const s = { montant: o ? o.s : env.semaine || 0, j: o ? o.j : aujourdhui(), q: o ? o.q || "" : (E.moi && E.moi.qui) || "", confirmer: false };
    ouvrirFeuille(o ? "Retrait de liquide" : "J’ai retiré du liquide", (c) => {
      c.innerHTML = `<p class="sous">Le liquide sert aux petits achats de la semaine${env.semaine ? ` (${F(env.semaine)} prévus par semaine)` : ""}.</p>
        <div class="saisie-montant"><span class="valeur montant" id="r-montant"></span><span class="unite">F</span></div>${clavierHTML()}
        <div class="champ"><label for="r-date">Quand ?</label><input type="date" id="r-date"></div>
        <div class="pied-saisie"><button type="button" class="bouton large" id="r-ok">Enregistrer</button>${o ? '<button type="button" class="bouton danger large" id="r-suppr">Supprimer</button>' : ""}</div>`;
      const maj = () => { $("#r-montant", c).textContent = nombre(s.montant); $("#r-ok", c).disabled = !(s.montant > 0); };
      brancherClavier(c, () => s.montant, (v) => { s.montant = v; maj(); });
      if (finTouches) finTouches();
      finTouches = ecouterTouches(() => s.montant, (v) => { s.montant = v; maj(); });
      const d = $("#r-date", c); d.value = s.j; d.max = aujourdhui();
      d.addEventListener("change", () => { if (d.value) s.j = d.value; });
      $("#r-ok", c).addEventListener("click", () => {
        enregistrerOp({ id: o ? o.id : undefined, k: "r", j: s.j, h: maintenantHM(), s: s.montant, q: s.q });
        if (finTouches) { finTouches(); finTouches = null; }
        fermerFeuille();
        toast(`Retrait noté : ${F(s.montant)}.`);
      });
      if (o) $("#r-suppr", c).addEventListener("click", (ev) => {
        if (!s.confirmer) { s.confirmer = true; ev.currentTarget.classList.add("confirmer"); ev.currentTarget.textContent = "Toucher encore pour supprimer"; return; }
        oter(o.cle, o.id); if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(); toast("Retrait supprimé.");
      });
      maj();
    });
  }

  // ----- versement vers l'objectif (ou argent repris) -----
  function ouvrirVersement(o, sens = 1) {
    const ob = reg("objectif", null);
    const s = { montant: o ? Math.abs(o.s) : 0, sens: o ? (o.s < 0 ? -1 : 1) : sens, j: o ? o.j : aujourdhui(), n: o ? o.n || "" : "", confirmer: false };
    ouvrirFeuille(ob && ob.nom ? ob.nom : "Objectif", (c) => {
      c.innerHTML = `<div class="segment" role="group" aria-label="Sens"><button type="button" data-sens="1">Mis de côté</button><button type="button" data-sens="-1">Repris</button></div>
        <div class="saisie-montant"><span class="valeur montant" id="v-montant"></span><span class="unite">F</span></div>${clavierHTML()}
        <div class="champ"><label for="v-date">Quand ?</label><input type="date" id="v-date"></div>
        <div class="champ"><label for="v-note">Note (si tu veux)</label><input type="text" id="v-note" maxlength="120"></div>
        <div class="pied-saisie"><button type="button" class="bouton large" id="v-ok">Enregistrer</button>${o ? '<button type="button" class="bouton danger large" id="v-suppr">Supprimer</button>' : ""}</div>`;
      const maj = () => {
        $("#v-montant", c).textContent = nombre(s.montant);
        $("#v-ok", c).disabled = !(s.montant > 0);
        $$("[data-sens]", c).forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.sens) === s.sens)));
      };
      $$("[data-sens]", c).forEach((b) => b.addEventListener("click", () => { s.sens = Number(b.dataset.sens); maj(); }));
      brancherClavier(c, () => s.montant, (v) => { s.montant = v; maj(); });
      if (finTouches) finTouches();
      finTouches = ecouterTouches(() => s.montant, (v) => { s.montant = v; maj(); });
      const d = $("#v-date", c); d.value = s.j; d.max = aujourdhui(); d.addEventListener("change", () => { if (d.value) s.j = d.value; });
      const n = $("#v-note", c); n.value = s.n; n.addEventListener("input", () => { s.n = n.value; });
      $("#v-ok", c).addEventListener("click", () => {
        enregistrerOp({ id: o ? o.id : undefined, k: "v", j: s.j, h: maintenantHM(), s: s.sens * s.montant, n: s.n.trim().slice(0, 120), q: (E.moi && E.moi.qui) || "" });
        if (finTouches) { finTouches(); finTouches = null; }
        fermerFeuille();
        toast(s.sens > 0 ? `Bravo : ${F(s.montant)} de plus de côté.` : `Noté : ${F(s.montant)} repris.`);
      });
      if (o) $("#v-suppr", c).addEventListener("click", (ev) => {
        if (!s.confirmer) { s.confirmer = true; ev.currentTarget.classList.add("confirmer"); ev.currentTarget.textContent = "Toucher encore pour supprimer"; return; }
        oter(o.cle, o.id); if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(); toast("Supprimé.");
      });
      maj();
    });
  }

  // ---------- vues ----------
  function vueAccueil(vue) {
    titre("Dépenses");
    const t = aujourdhui();
    const p = periode(t);
    const b = bilanPeriode(p.debut, t, p.ete);
    const sem = semaine(t);
    const env = b.env;
    const courses = env.find((e) => e.cle === "courses"), petits = env.find((e) => e.cle === "petits");
    const temps = p.jour / p.longueur;
    const fraction = b.budget ? b.depense / b.budget : 0;
    const statut = !b.budget ? "" : b.reste < 0 ? "✕ Budget dépassé" : fraction > temps + 0.12 ? "⚠ Un peu vite" : "✓ Dans les temps";
    const ep = epargne();
    const html = [];

    const jourMois = Number(t.slice(8, 10));
    if (!p.paie && reg("paie", null) && jourMois >= 20) {
      html.push(`<a class="encart" href="#/paie" style="display:block;text-decoration:none;color:inherit"><strong>Ta paie est arrivée ?</strong>Fais le point en une minute : ce qui part, et ton budget du mois. ${ICONE_FLECHE}</a>`);
    }
    if (!b.budget) {
      html.push(`<section class="carte"><h2>Ton budget du mois</h2><p class="sous" style="margin-top:.3rem">Indique combien tu prévois pour chaque enveloppe : l’appli te dira ce qu’il reste.</p>
        <p style="margin:.8rem 0 0"><a class="bouton-petit" href="#/reglages">Régler mon budget</a></p>
        ${b.depense ? `<p class="petit" style="margin:.8rem 0 0">Dépensé ${p.paie ? "depuis la paie" : "ce mois-ci"} : <strong class="montant">${F(b.depense)}</strong></p>` : ""}</section>`);
    } else {
      html.push(`<section class="carte reste" aria-label="Ce qu’il reste">
        <p class="reste-libelle">${b.reste >= 0 ? `Il te reste ${p.paie ? "jusqu’à la prochaine paie" : "ce mois-ci"}` : "Budget dépassé de"}</p>
        <p class="reste-montant montant">${F(Math.abs(b.reste))}</p>
        <p class="reste-sur">sur ${F(b.budget)} · dépensé ${F(b.depense)}</p>
        <div class="jauge" role="img" aria-label="Dépensé ${esc(F(b.depense))} sur ${esc(F(b.budget))}, jour ${p.jour} sur ${p.longueur}"><div class="jauge-rempli" style="width:${Math.min(100, fraction * 100).toFixed(1)}%"></div><div class="jauge-temps" style="left:calc(${(temps * 100).toFixed(1)}% - 1px)"></div></div>
        <div class="reste-pied"><span class="etiquette">${statut}</span><span>${p.paie ? `Paie du ${jourCourt(p.paie.j)} · jour ${p.jour}` : `Jour ${p.jour} sur ${p.longueur}`}</span></div></section>`);
    }

    const cartes = [];
    if (courses && courses.semaine) {
      cartes.push(`<a class="carte mini" href="#/liste?e=courses" style="text-decoration:none;color:inherit"><p class="mini-titre">🛒 Grosses courses</p><p class="mini-chiffre montant">${F(sem.courses)}</p>
        <p class="mini-sur">sur ${F(courses.semaine)} cette semaine</p>${jaugeHTML(sem.courses, courses.semaine, `Grosses courses : ${F(sem.courses)} sur ${F(courses.semaine)} cette semaine`)}</a>`);
    }
    if ((petits && petits.semaine) || sem.retraits) {
      cartes.push(`<section class="carte mini"><p class="mini-titre">💵 Liquide</p><p class="mini-chiffre montant">${F(sem.retire)}</p>
        <p class="mini-sur">retiré cette semaine${petits && petits.semaine ? ` sur ${F(petits.semaine)}` : ""}</p>
        ${sem.retraits ? `<p class="petit" style="margin:0">Il te reste en liquide : <strong class="montant">${F(Math.max(0, sem.porteMonnaie))}</strong></p>` : ""}
        <button type="button" class="bouton-petit" id="a-retrait">J’ai retiré</button></section>`);
    }
    if (cartes.length) html.push(`<div class="semaine">${cartes.join("")}</div>`);

    html.push(`<div class="actions"><button type="button" class="bouton" id="a-photo">${ICONE_PHOTO}Photo du ticket</button><button type="button" class="bouton second" id="a-taper">${ICONE_CLAVIER}Taper le montant</button></div>`);

    const lignesEnv = env.filter((e) => e.budget && (budgetDe(e, p.ete) || b.parEnv[e.cle]));
    if (lignesEnv.length) {
      html.push(`<section class="carte"><div class="carte-tete"><h2>Les enveloppes</h2><a href="#/bilan">Bilan</a></div><ul class="enveloppes">${lignesEnv.map((e) => {
        const dep = b.parEnv[e.cle] || 0, bud = budgetDe(e, p.ete), niv = niveau(dep, bud);
        const etat = bud ? (dep <= bud ? `Il reste <strong class="montant">${F(bud - dep)}</strong>` : `<strong class="montant">${F(dep - bud)}</strong> de plus que prévu`) : "Hors budget";
        return `<li><a class="enveloppe" href="#/liste?e=${e.cle}" style="text-decoration:none;color:inherit">
          <span class="enveloppe-icone" aria-hidden="true">${e.icone}</span><span class="enveloppe-nom">${esc(e.nom)}</span>
          <span class="enveloppe-chiffre montant">${F(dep)}${bud ? `<small>sur ${F(bud)}</small>` : ""}</span>
          ${jaugeHTML(dep, bud, `${e.nom} : ${F(dep)} sur ${F(bud)}`, b.budget ? temps : null)}
          <span class="enveloppe-etat"><span class="niveau" data-niveau="${niv}">${bud ? NIVEAUX[niv] : "Hors budget"}</span> · ${etat}</span></a></li>`;
      }).join("")}</ul></section>`);
    }
    const horsBudget = env.filter((e) => !e.budget && b.parEnv[e.cle]);
    if (horsBudget.length) {
      html.push(`<section class="carte"><h2 style="margin-bottom:.4rem">À part</h2>${horsBudget.map((e) => `<p class="sous" style="display:flex;justify-content:space-between"><span>${e.icone} ${esc(e.nom)}</span><strong class="montant">${F(b.parEnv[e.cle])}</strong></p>`).join("")}</section>`);
    }

    if (ep.obj) html.push(objectifHTML(ep, true));

    const recents = ops().slice(0, 6);
    html.push(`<section class="carte"><div class="carte-tete"><h2>Récemment</h2><a href="#/liste">Tout voir</a></div>
      ${recents.length ? `<ul class="ops">${recents.map(opHTML).join("")}</ul>` : `<div class="vide"><strong>Rien pour l’instant</strong>Touche <b>Photo du ticket</b> ou le <b>+</b> en bas pour noter ta première dépense.</div>`}</section>`);
    vue.innerHTML = html.join("");
    $("#a-photo", vue).addEventListener("click", () => $("#photo-camera").click());
    $("#a-taper", vue).addEventListener("click", () => ouvrirSaisie());
    const r = $("#a-retrait", vue);
    if (r) r.addEventListener("click", () => ouvrirRetrait());
    brancherOps(vue);
  }

  function objectifHTML(ep, lien) {
    const ob = ep.obj, cible = entier(ob.cible), t = aujourdhui();
    const reste = Math.max(0, cible - ep.mis);
    const jours = ob.depart ? ecart(t, ob.depart) : null;
    const limite = ob.limite || ob.depart;
    const moisRestants = limite ? Math.max(1, Math.ceil(ecart(t, limite) / 30.4)) : 0;
    const parMois = limite && reste > 0 && ecart(t, limite) > 0 ? Math.ceil(reste / moisRestants / 1000) * 1000 : 0;
    const enVoyage = ob.depart && t >= ob.depart && (!ob.retour || t <= ob.retour);
    return `<section class="carte objectif"><div class="carte-tete"><h2>${enVoyage ? "✈️" : "🐷"} ${esc(ob.nom)}</h2>${lien ? `<a href="#/objectif">Voir</a>` : ""}</div>
      <div class="objectif-chiffres"><strong class="montant">${F(ep.mis)}</strong><span class="sous">sur ${F(cible)}</span></div>
      ${jaugeHTML(Math.min(ep.mis, cible), cible || 1, `${ob.nom} : ${F(ep.mis)} mis de côté sur ${F(cible)}`).replace('data-niveau="attention"', 'data-niveau="bon"').replace('data-niveau="depasse"', 'data-niveau="bon"')}
      <p class="sous" style="margin-top:.55rem">${enVoyage ? `Dépensé pendant le voyage : <strong class="montant">${F(ep.depVoyage)}</strong> · il reste <strong class="montant">${F(ep.mis - ep.depVoyage)}</strong>`
        : reste <= 0 ? "✓ Objectif atteint !" : `${jours != null && jours > 0 ? `Départ dans ${jours} jour${jours > 1 ? "s" : ""} · ` : ""}${parMois ? `il faut environ ${F(parMois)} par mois` : `il manque ${F(reste)}`}`}</p></section>`;
  }

  function vueListe(vue, r) {
    titre("Liste");
    const t = aujourdhui();
    const m = /^\d{4}-\d{2}$/.test(r.q.get("m") || "") ? r.q.get("m") : moisDe(t);
    const filtre = r.q.get("e") || "";
    let recherche = "";
    const env = enveloppes();
    const debut = `${m}-01`, fin = finDuMois(m);
    const tout = ops().filter((o) => o.j >= debut && o.j <= fin);
    const premier = ops().length ? moisDe(ops()[ops().length - 1].j) : m;
    vue.innerHTML = `<div class="mois"><button type="button" class="rond" id="l-avant" aria-label="Mois précédent" ${m <= premier ? "disabled" : ""}>${ICONE_GAUCHE}</button>
        <strong>${nomMois(m)}</strong><button type="button" class="rond" id="l-apres" aria-label="Mois suivant" ${m >= moisDe(t) ? "disabled" : ""}>${ICONE_FLECHE}</button></div>
      <input type="search" class="chercher" id="l-chercher" placeholder="Chercher un magasin, une note…" aria-label="Chercher">
      <div class="puces" role="group" aria-label="Enveloppes"><button type="button" class="puce" data-f="" aria-pressed="${!filtre}">Tout</button>${env.filter((e) => tout.some((o) => o.e === e.cle)).map((e) => `<button type="button" class="puce" data-f="${e.cle}" aria-pressed="${filtre === e.cle}">${e.icone} ${esc(e.nom)}</button>`).join("")}</div>
      <div id="l-liste"></div>
      ${tout.length ? `<p style="text-align:center"><button type="button" class="bouton-petit" id="l-export">Exporter ${nomMois(m)} (tableur)</button></p>` : ""}`;
    const dessiner = () => {
      const q = recherche.trim().toLowerCase();
      const l = tout.filter((o) => (!filtre || o.e === filtre) && (!q || `${libelleOp(o)} ${o.n || ""} ${o.k === "d" ? envDe(o.e).nom : ""}`.toLowerCase().includes(q)));
      if (!l.length) { $("#l-liste", vue).innerHTML = `<div class="vide"><strong>Rien ici</strong>${tout.length ? "Essaie un autre filtre." : "Aucune dépense ce mois-ci."}</div>`; return; }
      const parJour = new Map();
      for (const o of l) { if (!parJour.has(o.j)) parJour.set(o.j, []); parJour.get(o.j).push(o); }
      const totalDep = somme(l.filter((o) => o.k === "d"));
      $("#l-liste", vue).innerHTML = `<p class="sous" style="margin:.2rem 0 0">${filtre ? esc(envDe(filtre).nom) + " · " : ""}Dépensé : <strong class="montant">${F(totalDep)}</strong></p>` +
        Array.from(parJour.entries()).map(([j, os]) => `<div class="jour"><span>${jourLong(j)}</span><span class="montant">${F(somme(os.filter((o) => o.k === "d")))}</span></div>
        <section class="carte" style="padding:.2rem 1rem"><ul class="ops">${os.map(opHTML).join("")}</ul></section>`).join("");
      brancherOps(vue);
    };
    const aller = (mm, ff = filtre) => { location.hash = `#/liste?m=${mm}${ff ? `&e=${ff}` : ""}`; };
    $("#l-avant", vue).addEventListener("click", () => aller(moisPlus(m, -1)));
    $("#l-apres", vue).addEventListener("click", () => aller(moisPlus(m, 1)));
    $$("[data-f]", vue).forEach((b) => b.addEventListener("click", () => aller(m, b.dataset.f)));
    $("#l-chercher", vue).addEventListener("input", (ev) => { recherche = ev.target.value; dessiner(); });
    const ex = $("#l-export", vue);
    if (ex) ex.addEventListener("click", () => exporterCSV(tout, `depenses-${m}.csv`));
    dessiner();
  }

  function vueBilan(vue, r) {
    titre("Bilan");
    const t = aujourdhui();
    const m = /^\d{4}-\d{2}$/.test(r.q.get("m") || "") ? r.q.get("m") : moisDe(t);
    const debut = `${m}-01`, fin = m === moisDe(t) ? t : finDuMois(m);
    const ete = estEte(debut);
    const b = bilanPeriode(debut, fin, ete);
    const premier = ops().length ? moisDe(ops()[ops().length - 1].j) : m;
    const html = [`<div class="mois"><button type="button" class="rond" id="b-avant" aria-label="Mois précédent" ${m <= premier ? "disabled" : ""}>${ICONE_GAUCHE}</button>
      <strong>${nomMois(m)}</strong><button type="button" class="rond" id="b-apres" aria-label="Mois suivant" ${m >= moisDe(t) ? "disabled" : ""}>${ICONE_FLECHE}</button></div>`];
    html.push(`<div class="chiffres"><div><strong class="montant">${F(b.depense)}</strong><span>dépensé</span></div><div><strong class="montant">${b.budget ? F(b.budget) : "—"}</strong><span>budget${ete ? " (été)" : ""}</span></div>
      <div><strong class="montant">${b.budget ? F(Math.abs(b.reste)) : "—"}</strong><span>${b.reste >= 0 ? "reste" : "en trop"}</span></div></div>`);

    // où va l'argent : barres rangées, la plus grande d'abord, avec le budget de chaque enveloppe
    const lignes = b.env.map((e) => ({ e, dep: b.parEnv[e.cle] || 0, bud: e.budget ? budgetDe(e, ete) : 0 })).filter((x) => x.dep || x.bud).sort((x, y) => y.dep - x.dep);
    const max = Math.max(1, ...lignes.map((x) => Math.max(x.dep, x.bud)));
    html.push(`<section class="carte"><div class="carte-tete"><h2>Où va l’argent</h2></div>${lignes.length ? `<ul class="barres">${lignes.map((x) => `<li>
      <span class="nom">${x.e.icone} ${esc(x.e.nom)}</span>
      <span class="valeur"><span class="montant">${F(x.dep)}</span>${x.bud ? `<small class="montant"> / ${F(x.bud)}</small>` : ""}${x.bud && x.dep > x.bud ? ' <b class="niveau" data-niveau="depasse">✕ dépassé</b>' : ""}</span>
      <span class="barre-h" role="img" aria-label="${esc(x.e.nom)} : ${esc(F(x.dep))}${x.bud ? ` sur ${esc(F(x.bud))} prévus` : ""}"><span style="width:${((x.dep / max) * 100).toFixed(1)}%"></span>${x.bud ? `<i style="left:calc(${((x.bud / max) * 100).toFixed(1)}% - 1px)"></i>` : ""}</span></li>`).join("")}</ul>
      <div class="legende"><span>Dépensé</span><span class="cible">Prévu pour le mois</span></div>` : `<div class="vide">Aucune dépense ce mois-ci.</div>`}</section>`);

    // grosses courses semaine par semaine (8 dernières semaines jusqu'à la fin du mois affiché)
    const courses = b.env.find((e) => e.cle === "courses");
    const semaines = [];
    let l = lundiDe(fin);
    for (let i = 0; i < 8; i++) { semaines.unshift(l); l = plusJours(l, -7); }
    const valeurs = semaines.map((d) => somme(ops().filter((o) => o.k === "d" && o.e === "courses" && o.j >= d && o.j <= plusJours(d, 6))));
    if (valeurs.some((v) => v) || (courses && courses.semaine)) {
      const cible = courses ? courses.semaine : 0;
      const haut = Math.max(1, cible, ...valeurs) * 1.08;
      html.push(`<section class="carte"><div class="carte-tete"><h2>Grosses courses, semaine par semaine</h2></div>
        <div class="colonnes" id="b-colonnes">${semaines.map((d, i) => `<button type="button" class="colonne" data-bulle="Semaine du ${jourCourt(d)} : ${esc(F(valeurs[i]))}" ${cible && valeurs[i] > cible ? 'data-depasse="1"' : ""} aria-label="Semaine du ${jourCourt(d)} : ${esc(F(valeurs[i]))}"><span style="height:${((valeurs[i] / haut) * 100).toFixed(1)}%"></span></button>`).join("")}
          ${cible ? `<div class="ligne-cible" style="bottom:${((cible / haut) * 100).toFixed(1)}%"><em>${F(cible)}</em></div>` : ""}</div>
        <div class="axe">${semaines.map((d) => `<span>${jourCourt(d).replace(/\s.*/, "")}</span>`).join("")}</div>
        <div class="legende"><span>Grosses courses de la semaine</span>${cible ? '<span class="cible">Prévu par semaine</span>' : ""}</div></section>`);
    }

    // les lieux
    const lieux = new Map();
    for (const o of b.dep) { if (!o.o) continue; const x = lieux.get(o.o) || { n: 0, s: 0 }; x.n++; x.s += o.s; lieux.set(o.o, x); }
    const top = Array.from(lieux.entries()).sort((a, z) => z[1].s - a[1].s).slice(0, 8);
    if (top.length) {
      html.push(`<section class="carte"><div class="carte-tete"><h2>Les lieux</h2></div><table class="tableau"><thead><tr><th>Lieu</th><th>Passages</th><th>Total</th></tr></thead>
        <tbody>${top.map(([lieu, x]) => `<tr><td>${esc(lieu)}</td><td class="chiffre">${x.n}</td><td class="montant">${F(x.s)}</td></tr>`).join("")}</tbody></table></section>`);
    }

    // avant / maintenant (moyennes d'avant, gardées dans les réglages du foyer)
    const avant = reg("avant", null);
    if (avant && avant.parEnv) {
      const totalAvant = Object.values(avant.parEnv).reduce((s, v) => s + entier(v), 0);
      html.push(`<section class="carte"><div class="carte-tete"><h2>Avant et maintenant</h2></div>
        <p class="sous" style="margin-bottom:.5rem">Avant : la moyenne par mois ${esc(avant.periode || "")}.</p>
        <table class="tableau"><thead><tr><th>Enveloppe</th><th>Avant</th><th>${esc(MOIS_C[Number(m.slice(5)) - 1])}</th></tr></thead><tbody>
        ${b.env.filter((e) => avant.parEnv[e.cle] != null).map((e) => `<tr><td>${e.icone} ${esc(e.nom)}</td><td class="montant">${F(avant.parEnv[e.cle])}</td><td class="montant">${F(b.parEnv[e.cle] || 0)}</td></tr>`).join("")}
        <tr><td><strong>Total</strong></td><td class="montant"><strong>${F(totalAvant)}</strong></td><td class="montant"><strong>${F(b.depense)}</strong></td></tr></tbody></table></section>`);
    }

    // paie, charges et épargne du mois
    const paies = ops().filter((o) => o.k === "p" && o.j >= debut && o.j <= fin);
    const versements = somme(ops().filter((o) => o.k === "v" && o.j >= debut && o.j <= fin));
    if (paies.length || versements) {
      const lignesP = [];
      for (const p of paies) {
        const plan = planPaie(p.s, p.j);
        lignesP.push(`<tr><td>💰 Paie du ${jourCourt(p.j)}</td><td class="montant">${F(p.s)}</td></tr>`);
        if (plan) {
          const groupes = new Map();
          for (const x of plan.lignes) { const g = x.groupe || x.nom; groupes.set(g, (groupes.get(g) || 0) + x.montant); }
          for (const [g, s] of groupes) if (s) lignesP.push(`<tr><td>${esc(g)}</td><td class="montant">${F(s)}</td></tr>`);
        }
      }
      if (versements) lignesP.push(`<tr><td>🐷 Mis de côté</td><td class="montant">${F(versements)}</td></tr>`);
      html.push(`<section class="carte"><div class="carte-tete"><h2>Paie et charges</h2></div><table class="tableau"><tbody>${lignesP.join("")}</tbody></table></section>`);
    }
    if (b.dep.length) html.push(`<p style="text-align:center"><button type="button" class="bouton-petit" id="b-export">Exporter ${nomMois(m)} (tableur)</button></p>`);
    vue.innerHTML = html.join("");
    const aller = (mm) => { location.hash = `#/bilan?m=${mm}`; };
    $("#b-avant", vue).addEventListener("click", () => aller(moisPlus(m, -1)));
    $("#b-apres", vue).addEventListener("click", () => aller(moisPlus(m, 1)));
    const ex = $("#b-export", vue);
    if (ex) ex.addEventListener("click", () => exporterCSV(ops().filter((o) => o.j >= debut && o.j <= fin), `depenses-${m}.csv`));
    brancherBulles(vue);
  }
  function brancherBulles(racine) {
    let bulle = $(".bulle");
    if (!bulle) { bulle = document.createElement("div"); bulle.className = "bulle"; bulle.hidden = true; bulle.setAttribute("aria-hidden", "true"); document.body.appendChild(bulle); }
    const montrer = (b) => {
      const r = b.getBoundingClientRect(), barre = $("span", b).getBoundingClientRect();
      bulle.textContent = b.dataset.bulle;
      bulle.style.left = `${r.left + r.width / 2}px`;
      bulle.style.top = `${Math.min(barre.top, r.bottom - 8)}px`;
      bulle.hidden = false;
    };
    const cacher = () => { bulle.hidden = true; };
    $$("[data-bulle]", racine).forEach((b) => {
      b.addEventListener("pointerenter", () => montrer(b));
      b.addEventListener("pointerleave", cacher);
      b.addEventListener("focus", () => montrer(b));
      b.addEventListener("blur", cacher);
      b.addEventListener("click", () => { montrer(b); clearTimeout(brancherBulles.m); brancherBulles.m = setTimeout(cacher, 2500); });
    });
    window.addEventListener("scroll", cacher, { passive: true, once: true });
  }

  function vuePlus(vue) {
    titre("Plus");
    const ob = reg("objectif", null);
    const theme = lireLS(CLES.theme, "auto");
    vue.innerHTML = `<section class="carte"><ul class="menu">
        <li><a href="#/paie"><span class="menu-icone" aria-hidden="true">💰</span><span>J’ai été payé(e)<small>Ce qui part, et le budget du mois</small></span><span class="fleche">${ICONE_FLECHE}</span></a></li>
        <li><a href="#/objectif"><span class="menu-icone" aria-hidden="true">🐷</span><span>${ob && ob.nom ? esc(ob.nom) : "Objectif d’épargne"}<small>Ce qui est mis de côté</small></span><span class="fleche">${ICONE_FLECHE}</span></a></li>
        <li><button type="button" id="p-retrait"><span class="menu-icone" aria-hidden="true">💵</span><span>J’ai retiré du liquide<small>Pour les petits achats</small></span></button></li>
      </ul></section>
      <section class="carte"><ul class="menu">
        <li><a href="#/reglages"><span class="menu-icone" aria-hidden="true">⚙️</span><span>Réglages<small>Budget des enveloppes, paie, objectif</small></span><span class="fleche">${ICONE_FLECHE}</span></a></li>
        <li><a href="#/telephones"><span class="menu-icone" aria-hidden="true">📱</span><span>Téléphones du foyer<small>${E.jeton ? "Inviter un autre téléphone" : "Relier ce téléphone"}</small></span><span class="fleche">${ICONE_FLECHE}</span></a></li>
        <li><a href="#/installer"><span class="menu-icone" aria-hidden="true">⬇️</span><span>Installer l’appli<small>Une icône sur l’écran d’accueil</small></span><span class="fleche">${ICONE_FLECHE}</span></a></li>
      </ul></section>
      <section class="carte"><ul class="menu">
        <li><button type="button" id="p-csv"><span class="menu-icone" aria-hidden="true">📊</span><span>Exporter tout (tableur)<small>Fichier .csv pour Excel ou Sheets</small></span></button></li>
        <li><button type="button" id="p-sauver"><span class="menu-icone" aria-hidden="true">💾</span><span>Sauvegarder<small>Un fichier avec toutes les données</small></span></button></li>
        <li><button type="button" id="p-restaurer"><span class="menu-icone" aria-hidden="true">📂</span><span>Restaurer une sauvegarde<small>Rien n’est effacé : les données s’ajoutent</small></span></button></li>
      </ul></section>
      <section class="carte"><h2 style="margin-bottom:.6rem">Couleurs</h2><div class="segment" role="group" aria-label="Couleurs">
        <button type="button" data-theme="auto" aria-pressed="${theme === "auto"}">Auto</button><button type="button" data-theme="clair" aria-pressed="${theme === "clair"}">Clair</button><button type="button" data-theme="sombre" aria-pressed="${theme === "sombre"}">Sombre</button></div>
        <p class="petit" style="margin:.5rem 0 0">Auto : sombre le soir, de 18 h à 6 h.</p></section>
      <p class="petit" style="text-align:center">${E.moi && E.moi.qui ? `${esc(E.moi.qui)} · ` : ""}${E.jeton ? "Relié au foyer" : "Sur ce téléphone seulement"}</p>`;
    $("#p-retrait", vue).addEventListener("click", () => ouvrirRetrait());
    $("#p-csv", vue).addEventListener("click", () => exporterCSV(ops(), `depenses-${aujourdhui()}.csv`));
    $("#p-sauver", vue).addEventListener("click", sauvegarder);
    $("#p-restaurer", vue).addEventListener("click", () => $("#fichier-restaurer").click());
    $$("[data-theme]", vue).forEach((b) => b.addEventListener("click", () => { ecrireLS(CLES.theme, b.dataset.theme); appliquerTheme(); vuePlus(vue); }));
  }

  function vuePaie(vue, r) {
    titre("La paie");
    const existante = r.args[0] ? opDe(r.args[0]) : null;
    const s = { id: existante ? existante.id : "", montant: existante ? existante.s : 0, j: existante ? existante.j : aujourdhui(), faits: existante && existante.faits ? { ...existante.faits } : {} };
    const cfg = reg("paie", null);
    const grouper = (plan) => {
      const groupes = [];
      if (!plan) return groupes;
      for (const l of plan.lignes) {
        const g = l.groupe || l.nom;
        let x = groupes.find((y) => y.nom === g);
        if (!x) { x = { nom: g, lignes: [], montant: 0, id: l.groupe ? `g-${g}` : l.id, objectif: false, aide: l.aide }; groupes.push(x); }
        x.lignes.push(l); x.montant += l.montant; x.objectif = x.objectif || l.objectif;
      }
      return groupes;
    };
    const dessiner = () => {
      const plan = s.montant ? planPaie(s.montant, s.j) : null;
      const ete = estEte(s.j);
      const prevu = enveloppes().filter((e) => e.budget).reduce((t, e) => t + budgetDe(e, ete), 0);
      const z = $("#paie-plan", vue);
      if (!cfg || !cfg.etapes || !cfg.etapes.length) {
        z.innerHTML = `<section class="carte"><p class="sous">Les étapes de la paie (dons, virements, prélèvements…) ne sont pas encore réglées.</p><p style="margin:.7rem 0 0"><a class="bouton-petit" href="#/reglages">Les régler</a></p></section>`;
        return;
      }
      if (!plan) { z.innerHTML = ""; return; }
      const groupes = grouper(plan);
      z.innerHTML = `<section class="carte"><h2 style="margin-bottom:.2rem">Dans l’ordre</h2><p class="sous">Coche chaque étape quand c’est fait.</p><ol class="etapes">
        ${groupes.filter((g) => g.montant > 0).map((g) => {
          const detail = g.lignes.length > 1 ? g.lignes.filter((l) => l.montant).map((l) => `${l.nom} ${F(l.montant)}`).join(" · ")
            : g.lignes[0].detail || g.lignes[0].aide || "";
          const surplus = g.lignes.reduce((t, l) => t + l.surplus, 0);
          return `<li class="etape"><button type="button" class="etape-coche" data-fait="${esc(g.id)}" aria-pressed="${!!s.faits[g.id]}" aria-label="${esc(g.nom)} : fait">${ICONE_OK}</button>
            <span><span class="etape-nom">${esc(g.nom)}</span><span class="etape-aide">${esc(detail)}${surplus ? ` (dont ${F(surplus)} : ta paie dépasse ${F(plan.seuil)})` : ""}</span></span>
            <span class="etape-montant montant">${F(g.montant)}</span></li>`;
        }).join("")}
        <li class="etape budget"><span aria-hidden="true" style="font-size:1.4rem;text-align:center">🧺</span><span><span class="etape-nom">Ton budget du mois</span><span class="etape-aide">${prevu ? `Prévu : ${F(prevu)}${ete ? " (mois d’été)" : ""}. ` : ""}${!prevu ? "" : plan.budget < prevu - 5000 ? `${F(prevu - plan.budget)} de moins que prévu : fais attention aux petits achats.` : plan.budget > prevu + 5000 ? `${F(plan.budget - prevu)} de plus que prévu : tu peux les garder de côté.` : "C’est ce qui était prévu."}</span></span><span class="etape-montant montant">${F(plan.budget)}</span></li></ol></section>`;
      $$("[data-fait]", z).forEach((b) => b.addEventListener("click", () => {
        s.faits[b.dataset.fait] = !s.faits[b.dataset.fait];
        b.setAttribute("aria-pressed", String(!!s.faits[b.dataset.fait]));
        enregistrerPaie();
      }));
    };
    const enregistrerPaie = () => {
      if (!(s.montant > 0)) return;
      const groupes = grouper(planPaie(s.montant, s.j));
      s.id = enregistrerOp({ id: s.id || undefined, k: "p", j: s.j, h: maintenantHM(), s: s.montant, q: (E.moi && E.moi.qui) || "", faits: s.faits });
      // l'étape « objectif » cochée devient un versement (Mis de côté), décoché il disparaît
      const g = groupes.find((x) => x.objectif);
      const idV = `${s.id}-o`;
      const v = opDe(idV);
      if (g && s.faits[g.id] && g.montant > 0) enregistrerOp({ id: idV, k: "v", j: s.j, h: maintenantHM(), s: g.montant, n: `Paie du ${jourCourt(s.j)}`, q: (E.moi && E.moi.qui) || "" });
      else if (v) oter(v.cle, v.id);
      listePaies();
    };
    const listePaies = () => {
      const z = $("#paie-liste", vue);
      if (!z) return;
      const l = ops().filter((o) => o.k === "p").slice(0, 12);
      z.innerHTML = l.length ? `<ul class="ops">${l.map(opHTML).join("")}</ul>` : '<p class="sous">Aucune paie notée.</p>';
      brancherOps(z);
    };
    vue.innerHTML = `<section class="carte"><div class="champ" style="margin-top:0"><label for="paie-montant">Combien as-tu reçu ?</label>
        <input id="paie-montant" type="text" inputmode="numeric" autocomplete="off" placeholder="Le montant sur ton compte" style="font-size:1.4rem;font-weight:700"></div>
        <div class="champ"><label for="paie-date">Le jour</label><input id="paie-date" type="date"></div>
        ${existante ? '<p style="margin:.8rem 0 0"><button type="button" class="bouton danger" id="paie-suppr">Supprimer cette paie</button></p>' : ""}</section>
      <div id="paie-plan"></div>
      <section class="carte"><h2 style="margin-bottom:.4rem">Les paies</h2><div id="paie-liste"></div></section>`;
    const champ = $("#paie-montant", vue);
    champ.value = s.montant ? nombre(s.montant) : "";
    champ.addEventListener("input", () => { s.montant = entier(champ.value); dessiner(); });
    champ.addEventListener("blur", () => { champ.value = s.montant ? nombre(s.montant) : ""; if (s.id && s.montant > 0) enregistrerPaie(); });
    const d = $("#paie-date", vue); d.value = s.j; d.max = aujourdhui();
    d.addEventListener("change", () => { if (d.value) { s.j = d.value; dessiner(); if (s.id) enregistrerPaie(); } });
    const sup = $("#paie-suppr", vue);
    if (sup) {
      let confirmer = false;
      sup.addEventListener("click", () => {
        if (!confirmer) { confirmer = true; sup.classList.add("confirmer"); sup.textContent = "Toucher encore pour supprimer"; return; }
        const v = opDe(`${existante.id}-o`); if (v) oter(v.cle, v.id);
        oter(existante.cle, existante.id); location.hash = "#/paie"; toast("Paie supprimée.");
      });
    }
    listePaies();
    dessiner();
  }

  function vueObjectif(vue) {
    const ep = epargne();
    titre(ep.obj ? ep.obj.nom : "Objectif");
    if (!ep.obj) {
      vue.innerHTML = `<section class="carte"><h2>Un objectif d’épargne</h2><p class="sous" style="margin-top:.3rem">Un voyage, un achat : indique combien tu veux mettre de côté et pour quand, l’appli suit où tu en es.</p>
        <p style="margin:.8rem 0 0"><a class="bouton-petit" href="#/reglages">Créer l’objectif</a></p></section>`;
      return;
    }
    vue.innerHTML = objectifHTML(ep, false) + `<div class="actions"><button type="button" class="bouton" id="o-plus">J’ai mis de côté</button><button type="button" class="bouton second" id="o-moins">J’ai repris</button></div>
      <section class="carte"><div class="carte-tete"><h2>L’argent mis de côté</h2><a href="#/reglages">Modifier l’objectif</a></div>${ep.liste.length ? `<ul class="ops">${ep.liste.map(opHTML).join("")}</ul>` : '<p class="sous">Rien pour l’instant. À chaque paie, l’étape « mettre de côté » s’ajoute ici quand tu la coches.</p>'}</section>
      ${ep.depVoyage ? `<section class="carte"><div class="carte-tete"><h2>Dépenses du voyage</h2><a href="#/liste?e=voyage">Voir</a></div><p class="sous">Total : <strong class="montant">${F(ep.depVoyage)}</strong></p></section>` : ""}`;
    $("#o-plus", vue).addEventListener("click", () => ouvrirVersement(null, 1));
    $("#o-moins", vue).addEventListener("click", () => ouvrirVersement(null, -1));
    brancherOps(vue);
  }

  function vueReglages(vue) {
    titre("Réglages");
    const env = enveloppes();
    const ete = moisEte();
    const cfg = JSON.parse(JSON.stringify(reg("paie", null) || { seuil: 0, etapes: [] }));
    if (!Array.isArray(cfg.etapes)) cfg.etapes = [];
    const ob = { nom: "", cible: 0, depart: "", limite: "", ...(reg("objectif", null) || {}) };
    const personnes = (reg("gens", null) || []).filter(Boolean);
    const champNombre = (id, v, libelle) => `<input type="text" inputmode="numeric" id="${id}" value="${v ? nombre(v) : ""}" placeholder="0" aria-label="${esc(libelle)}">`;
    const etapesHTML = () => cfg.etapes.map((e, i) => {
      if (Array.isArray(e.liste)) {
        return `<div style="padding:.5rem 0;border-top:1px solid var(--trait)"><p style="margin:0 0 .3rem"><strong>${esc(e.nom)}</strong></p>${e.liste.map((x, k) => `<div class="ligne-reglage">
          <input type="text" data-liste="${i}" data-k="${k}" data-champ="nom" value="${esc(x.nom)}" style="text-align:left" aria-label="Nom"><input type="text" inputmode="numeric" data-liste="${i}" data-k="${k}" data-champ="s" value="${x.s ? nombre(x.s) : ""}" aria-label="Montant de ${esc(x.nom)}"></div>`).join("")}
          <button type="button" class="lien" data-ajout-liste="${i}">+ Ajouter une ligne</button></div>`;
      }
      return `<div class="ligne-reglage"><span><span class="nom-env">${esc(e.nom)}</span>${e.groupe ? `<small>${esc(e.groupe)}</small>` : ""}${e.objectif ? "<small>va dans l’objectif d’épargne</small>" : ""}</span>
        ${e.pct ? `<input type="text" inputmode="decimal" data-etape="${i}" data-champ="pct" value="${e.pct}" aria-label="${esc(e.nom)} en pourcentage"><span class="petit" style="grid-column:2;text-align:right;margin-top:-.3rem">% de la paie</span>`
          : `<input type="text" inputmode="numeric" data-etape="${i}" data-champ="s" value="${e.s ? nombre(e.s) : ""}" aria-label="${esc(e.nom)}">`}</div>`;
    }).join("");
    vue.innerHTML = `<section class="carte"><h2>Budget du mois, par enveloppe</h2><p class="sous" style="margin:.3rem 0 .4rem">En francs. « Mois d’été » : pour les mois où la paie est plus petite.</p>
        <div class="colonnes-reglage entete"><span>Enveloppe</span><span>Mois normal</span><span>Mois d’été</span></div>
        ${env.filter((e) => e.budget).map((e) => `<div class="colonnes-reglage"><span>${e.icone} ${esc(e.nom)}</span>${champNombre(`m-${e.cle}`, e.mois, `${e.nom}, mois normal`)}${champNombre(`e-${e.cle}`, e.ete, `${e.nom}, mois d’été`)}</div>`).join("")}
        <p class="titre-section">Par semaine</p>
        <div class="ligne-reglage"><span><span class="nom-env">🛒 Grosses courses</span><small>pas plus par semaine</small></span>${champNombre("s-courses", env.find((e) => e.cle === "courses").semaine, "Grosses courses par semaine")}</div>
        <div class="ligne-reglage"><span><span class="nom-env">💵 Liquide</span><small>retiré chaque lundi</small></span>${champNombre("s-petits", env.find((e) => e.cle === "petits").semaine, "Liquide par semaine")}</div>
        <p class="titre-section">Mois d’été</p><div class="puces" style="flex-wrap:wrap">${MOIS_C.map((m, i) => `<button type="button" class="puce" data-ete="${i + 1}" aria-pressed="${ete.includes(i + 1)}">${m}</button>`).join("")}</div></section>
      <section class="carte"><h2>La paie</h2><p class="sous" style="margin:.3rem 0 .4rem">Ce qui part à chaque paie, dans l’ordre.</p>
        <div id="r-etapes">${etapesHTML()}</div>
        <div class="ligne-reglage" style="border-top:1px solid var(--trait)"><span><span class="nom-env">Paie habituelle</span><small>au-dessus, le supplément va dans l’objectif (après les dons en %)</small></span>${champNombre("r-seuil", cfg.seuil, "Paie habituelle")}</div></section>
      <section class="carte"><h2>Objectif d’épargne</h2>
        <div class="champ"><label for="o-nom">Pour quoi ?</label><input type="text" id="o-nom" maxlength="40" value="${esc(ob.nom)}" placeholder="Ex. : voyage"></div>
        <div class="champ"><label for="o-cible">Combien ?</label><input type="text" inputmode="numeric" id="o-cible" value="${ob.cible ? nombre(ob.cible) : ""}" placeholder="0"></div>
        <div class="champ"><label for="o-limite">Mettre de côté jusqu’au</label><input type="date" id="o-limite" value="${esc(ob.limite || "")}"></div>
        <div class="champ"><label for="o-depart">Départ (si c’est un voyage)</label><input type="date" id="o-depart" value="${esc(ob.depart || "")}"></div>
        <div class="champ"><label for="o-retour">Retour</label><input type="date" id="o-retour" value="${esc(ob.retour || "")}"></div></section>
      <section class="carte"><h2>Les personnes</h2><p class="sous" style="margin:.3rem 0 .4rem">Leurs prénoms, séparés par des virgules.</p>
        <div class="champ" style="margin-top:0"><input type="text" id="g-noms" value="${esc(personnes.join(", "))}" placeholder="Ex. : Marie, Paul" aria-label="Prénoms"></div>
        <div class="champ"><label for="g-moi">Sur ce téléphone, c’est</label><input type="text" id="g-moi" value="${esc((E.moi && E.moi.qui) || "")}" maxlength="40"></div></section>
      <button type="button" class="bouton large" id="r-ok">Enregistrer les réglages</button>`;
    $$("[data-ete]", vue).forEach((b) => b.addEventListener("click", () => b.setAttribute("aria-pressed", String(b.getAttribute("aria-pressed") !== "true"))));
    $("#r-etapes", vue).addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-ajout-liste]");
      if (!b) return;
      lireEtapes();
      cfg.etapes[Number(b.dataset.ajoutListe)].liste.push({ nom: "Nouvelle ligne", s: 0 });
      $("#r-etapes", vue).innerHTML = etapesHTML();
    });
    function lireEtapes() {
      $$("[data-etape]", vue).forEach((i) => {
        const e = cfg.etapes[Number(i.dataset.etape)];
        if (i.dataset.champ === "pct") e.pct = Math.max(0, Math.min(100, Number(String(i.value).replace(",", ".")) || 0));
        else e.s = entier(i.value);
      });
      $$("[data-liste]", vue).forEach((i) => {
        const x = cfg.etapes[Number(i.dataset.liste)].liste[Number(i.dataset.k)];
        if (i.dataset.champ === "nom") x.nom = i.value.trim().slice(0, 40) || "Sans nom"; else x.s = entier(i.value);
      });
      for (const e of cfg.etapes) if (Array.isArray(e.liste)) e.liste = e.liste.filter((x) => x.s || x.nom !== "Nouvelle ligne");
    }
    $("#r-ok", vue).addEventListener("click", () => {
      for (const e of env) {
        const r = { ...(reg(`env-${e.cle}`, null) || {}) };
        if (e.budget) { r.mois = entier($(`#m-${e.cle}`, vue).value); r.ete = entier($(`#e-${e.cle}`, vue).value || $(`#m-${e.cle}`, vue).value); }
        if (e.cle === "courses") r.semaine = entier($("#s-courses", vue).value);
        if (e.cle === "petits") r.semaine = entier($("#s-petits", vue).value);
        if (JSON.stringify(r) !== JSON.stringify(reg(`env-${e.cle}`, null) || {})) poserReg(`env-${e.cle}`, r);
      }
      const eteChoisi = $$("[data-ete]", vue).filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => Number(b.dataset.ete));
      if (JSON.stringify(eteChoisi) !== JSON.stringify(ete)) poserReg("ete", eteChoisi);
      lireEtapes();
      cfg.seuil = entier($("#r-seuil", vue).value);
      if (JSON.stringify(cfg) !== JSON.stringify(reg("paie", null) || { seuil: 0, etapes: [] })) poserReg("paie", cfg);
      const nob = { ...(reg("objectif", null) || {}), nom: $("#o-nom", vue).value.trim().slice(0, 40), cible: entier($("#o-cible", vue).value),
        limite: $("#o-limite", vue).value || "", depart: $("#o-depart", vue).value || "", retour: $("#o-retour", vue).value || "" };
      if (JSON.stringify(nob) !== JSON.stringify(reg("objectif", null) || {})) poserReg("objectif", nob);
      const noms = $("#g-noms", vue).value.split(",").map((x) => x.trim()).filter(Boolean).slice(0, 8);
      if (JSON.stringify(noms) !== JSON.stringify(personnes)) poserReg("gens", noms);
      const moi = $("#g-moi", vue).value.trim().slice(0, 40);
      if (E.moi && moi && moi !== E.moi.qui) {
        E.moi.qui = moi; ecrireLS(CLES.moi, E.moi);
        if (E.jeton) appel("renommer", { nom: E.moi.nom || `Téléphone de ${moi}`, qui: moi }).catch(() => {});
      }
      toast("Réglages enregistrés.");
      location.hash = "#/";
    });
  }

  // relier ce téléphone : « créer » tant que le foyer n'existe pas, ensuite « j'ai un code » (les deux sans réseau)
  async function boutonsRelier(zone) {
    zone.innerHTML = `<div class="lecture" style="justify-content:center"><span class="tourne" aria-hidden="true"></span></div>`;
    let existe = null;
    try { const r = await appel("existe", {}, 6000); if (typeof r.existe === "boolean") existe = r.existe; } catch (_) { /* sans réseau : les deux boutons */ }
    if (!zone.isConnected) return;
    const code = `<a class="bouton large" href="#/rejoindre">J’ai un code</a>`;
    const creer = (second) => `<a class="bouton${second ? " second" : ""} large" href="#/creer">Premier téléphone : créer notre espace</a>`;
    zone.innerHTML = existe === false ? `${creer(false)}<p class="petit" style="margin:0;text-align:center">Ensuite, tu inviteras l’autre téléphone du foyer.</p>`
      : existe === true ? `${code}<p class="petit" style="margin:0;text-align:center">Votre espace existe déjà : demande une invitation sur un téléphone qui l’a (Plus › Téléphones du foyer).</p>`
      : `${code}${creer(true)}`;
  }

  async function vueTelephones(vue, r) {
    titre("Téléphones");
    if (!E.jeton) {
      vue.innerHTML = `<section class="carte"><h2>Ce téléphone n’est pas relié</h2><p class="sous" style="margin-top:.3rem">Relié au foyer, il partage les dépenses avec les autres téléphones, et la photo du ticket se lit toute seule.</p>
        <div class="pile" id="t-choix" style="margin-top:.9rem"></div></section>`;
      boutonsRelier($("#t-choix", vue));
      return;
    }
    const nouveau = !!(r && r.q && r.q.has("nouveau"));
    vue.innerHTML = `<section class="carte">${nouveau ? `<div class="encart" style="margin-bottom:.9rem"><strong>✓ Votre espace est prêt.</strong>Il reste à inviter l’autre téléphone du foyer.</div>` : ""}
        <h2>Inviter un téléphone</h2><p class="sous" style="margin:.3rem 0 .8rem">Il reçoit un lien à ouvrir, ou scanne un code QR. L’invitation sert une seule fois, pendant 24 heures.</p>
        <div id="t-code"><button type="button" class="bouton large" id="t-nouveau">Inviter un téléphone</button></div>
        ${nouveau ? `<p style="margin:.8rem 0 0;text-align:center"><a class="lien" href="#/">Plus tard</a></p>` : ""}</section>
      <section class="carte"><div class="carte-tete"><h2>Les téléphones du foyer</h2></div><div id="t-liste"><div class="lecture"><span class="tourne" aria-hidden="true"></span><p>Chargement…</p></div></div></section>`;
    $("#t-nouveau", vue).addEventListener("click", async () => {
      const z = $("#t-code", vue);
      z.innerHTML = `<div class="lecture"><span class="tourne" aria-hidden="true"></span><p>Un instant…</p></div>`;
      try {
        const rep = await appel("code");
        const lien = `${location.origin}${location.pathname}#/rejoindre/${rep.code}`;
        const message = "Voici l’invitation pour notre appli Dépenses : ouvre ce lien sur ton téléphone (il sert une seule fois, pendant 24 heures).";
        let qr = "";
        try { if (window.qrcode) { const q = window.qrcode(0, "M"); q.addData(lien); q.make(); qr = q.createSvgTag({ cellSize: 4, margin: 2, scalable: true }); } } catch (_) { qr = ""; }
        z.innerHTML = `<button type="button" class="bouton large" id="t-envoyer">Envoyer l’invitation par message</button>
          ${qr ? `<p class="sous" style="margin:1rem 0 0;text-align:center">Ou, si l’autre téléphone est à côté : scanne ce code QR avec son appareil photo.</p><div class="qr" aria-label="Code QR de l’invitation">${qr}</div>` : ""}
          <p class="sous" style="margin:.3rem 0 0;text-align:center">Le code, s’il faut le taper :</p><p class="code-grand">${esc(rep.code)}</p>
          <p class="petit" style="margin:.4rem 0 0">Sur iPhone, l’invitation explique comment installer l’appli d’abord. <button type="button" class="lien" id="t-copier">Copier le lien</button></p>`;
        $("#t-envoyer", z).addEventListener("click", async () => {
          if (navigator.share) {
            try { await navigator.share({ title: "Dépenses", text: message, url: lien }); return; }
            catch (e) { if (e && e.name === "AbortError") return; }
          }
          toast(await copier(`${message}\n${lien}`) ? "Invitation copiée : colle-la dans un message." : "Copie impossible : fais scanner le code QR.");
        });
        $("#t-copier", z).addEventListener("click", async () => { toast(await copier(lien) ? "Lien copié." : "Copie impossible."); });
      } catch (e) { z.innerHTML = `<p class="sous">${e.code === "HORS_LIGNE" ? "Il faut du réseau pour inviter un téléphone." : "Impossible pour l’instant. Réessaie dans un moment."}</p>`; }
    });
    try {
      const r = await appel("etat");
      const z = $("#t-liste", vue);
      if (!z) return;
      z.innerHTML = `<ul class="ops">${(r.appareils || []).map((a) => {
        const vu = a.vu ? iso(new Date(a.vu)) : "";
        return `<li class="op" style="grid-template-columns:2.4rem 1fr auto"><span class="op-icone" aria-hidden="true">📱</span>
          <span class="op-texte"><span class="op-lieu">${esc(a.nom)}${a.id === r.moi ? " (celui-ci)" : ""}</span><span class="op-detail">${esc(a.qui || "")}${vu ? ` · vu ${jourLong(vu)}` : ""}</span></span>
          ${a.id === r.moi ? "" : `<button type="button" class="bouton-petit" data-retirer="${esc(a.id)}">Retirer</button>`}</li>`;
      }).join("")}</ul><p class="petit" style="margin:.6rem 0 0">Foyer : ${esc((r.foyer && r.foyer.nom) || "")}</p>`;
      $$("[data-retirer]", z).forEach((b) => {
        let confirmer = false;
        b.addEventListener("click", async () => {
          if (!confirmer) { confirmer = true; b.textContent = "Sûr ? Toucher encore"; return; }
          try { await appel("retirer", { id: b.dataset.retirer }); toast("Téléphone retiré du foyer."); vueTelephones(vue); }
          catch (_) { toast("Impossible pour l’instant."); }
        });
      });
    } catch (e) {
      const z = $("#t-liste", vue);
      if (z) z.innerHTML = `<p class="sous">${e.code === "HORS_LIGNE" ? "Il faut du réseau pour voir les téléphones." : "Impossible de charger la liste pour l’instant."}</p>`;
    }
  }

  function instructionsInstall() {
    if (installee()) return `<div class="encart"><strong>✓ L’appli est installée.</strong>Tu l’ouvres depuis son icône « Dépenses ».</div>`;
    if (navigateurIntegre()) {
      return `<ol class="sous" style="padding-left:1.2rem;margin:0"><li>Touche <strong>⋯</strong> (ou <strong>⋮</strong>) en haut de l’écran.</li>
        <li>Choisis <strong>Ouvrir dans Safari</strong> sur iPhone, ou <strong>Ouvrir dans Chrome</strong> sur Android.</li></ol>
        <p class="petit" style="margin:.5rem 0 0">Ici, dans Messenger (ou une autre appli), l’appli ne peut pas s’installer.</p>`;
    }
    if (estIOS()) {
      return `<ol class="sous" style="padding-left:1.2rem;margin:0"><li>Ici, dans <strong>Safari</strong>, touche <strong>Partager</strong> (le carré avec la flèche ; s’il n’est pas visible, touche d’abord <strong>⋯</strong>).</li>
        <li>Choisis <strong>Sur l’écran d’accueil</strong>, puis <strong>Ajouter</strong>.</li><li>Ouvre l’appli depuis sa nouvelle icône <strong>Dépenses</strong>.</li></ol>`;
    }
    return `<ol class="sous" style="padding-left:1.2rem;margin:0"><li>Dans Chrome, touche le menu <strong>⋮</strong> en haut à droite.</li><li>Choisis <strong>Installer l’application</strong> (ou <strong>Ajouter à l’écran d’accueil</strong>).</li></ol>
      ${evenementInstall ? '<p style="margin:.8rem 0 0"><button type="button" class="bouton" id="i-installer">Installer maintenant</button></p>' : ""}`;
  }
  function vueInstaller(vue) {
    titre("Installer");
    vue.innerHTML = `<section class="carte"><h2 style="margin-bottom:.5rem">Une icône sur l’écran d’accueil</h2>${instructionsInstall()}</section>
      <p class="petit">Sur iPhone, l’appli installée garde ses données à part : relie-la au foyer depuis son icône, avec une invitation (Plus › Téléphones du foyer).</p>`;
    const b = $("#i-installer", vue);
    if (b) b.addEventListener("click", async () => { evenementInstall.prompt(); await evenementInstall.userChoice.catch(() => {}); evenementInstall = null; vueInstaller(vue); });
  }
  let evenementInstall = null;
  window.addEventListener("beforeinstallprompt", (ev) => { ev.preventDefault(); evenementInstall = ev; });

  // ----- bienvenue, rejoindre, créer -----
  function vueBienvenue(vue) {
    titre("Dépenses");
    vue.innerHTML = `<div class="bienvenue"><img src="icones/icone-192.png" alt=""><h2>Nos dépenses</h2>
      <p>Note chaque dépense en quelques secondes — en photo du ticket ou en tapant le montant — et vois tout de suite combien il te reste.</p></div>
      ${navigateurIntegre() || (estIOS() && !installee()) ? `<section class="encart alerte"><strong>${navigateurIntegre() ? "Ouvre d’abord cette page dans ton navigateur" : "Sur iPhone : installe d’abord l’appli"}</strong>${instructionsInstall()}</section>` : ""}
      <div class="pile"><div class="pile" id="b-choix"></div>
      <button type="button" class="lien" id="b-seul" style="justify-self:center;margin-top:.3rem">Essayer sans compte, sur ce téléphone seulement</button></div>`;
    boutonsRelier($("#b-choix", vue));
    $("#b-seul", vue).addEventListener("click", () => {
      vue.innerHTML = `<section class="carte"><div class="champ" style="margin-top:0"><label for="b-qui">Ton prénom</label><input type="text" id="b-qui" maxlength="40" autocomplete="given-name"></div>
        <button type="button" class="bouton large" id="b-go" style="margin-top:1rem">Commencer</button><p class="petit" style="margin:.7rem 0 0">Tu pourras relier ce téléphone au foyer plus tard : rien ne sera perdu.</p></section>`;
      $("#b-go", vue).addEventListener("click", () => {
        const qui = $("#b-qui", vue).value.trim().slice(0, 40);
        if (!qui) { $("#b-qui", vue).focus(); return; }
        E.moi = { qui, nom: `Téléphone de ${qui}`, seul: true }; ecrireLS(CLES.moi, E.moi);
        location.hash = "#/";
      });
    });
  }
  function formulaireRelier(vue, { code, creer }) {
    titre(creer ? "Créer notre espace" : "Relier ce téléphone");
    const deja = E.moi && E.moi.qui ? E.moi.qui : "";
    vue.innerHTML = `<section class="carte">${creer ? `<p class="sous" style="margin:0 0 .4rem">Une seule fois, sur le premier téléphone. Ensuite, tu inviteras les autres téléphones du foyer.</p>` : ""}
      ${creer ? "" : `<div class="champ" style="margin-top:0"><label for="f-code">Le code (8 lettres et chiffres)</label><div class="champ-ligne"><input type="text" id="f-code" autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" maxlength="300" placeholder="ABCD-2345" style="font-size:1.4rem;letter-spacing:.1em;text-transform:uppercase">${navigator.clipboard && navigator.clipboard.readText ? `<button type="button" class="bouton-petit" id="f-coller">Coller</button>` : ""}</div></div>`}
      <div class="champ"${creer ? ' style="margin-top:0"' : ""}><label for="f-qui">Ton prénom</label><input type="text" id="f-qui" maxlength="40" autocomplete="given-name" value="${esc(deja)}"></div>
      ${creer ? `<div class="champ"><label for="f-foyer">Le nom de votre foyer</label><input type="text" id="f-foyer" maxlength="40" value="Notre foyer"></div>` : ""}
      <p class="sous" id="f-erreur" role="alert" style="color:var(--depasse-encre);margin:.6rem 0 0"></p>
      <button type="button" class="bouton large" id="f-ok" style="margin-top:.8rem">${creer ? "Créer" : "Relier ce téléphone"}</button></section>
      ${E.moi && E.moi.seul && ops().length ? `<p class="petit">${ops().length > 1 ? `Les ${ops().length} opérations déjà notées sur ce téléphone seront ajoutées` : "L’opération déjà notée sur ce téléphone sera ajoutée"} au foyer.</p>` : ""}`;
    const champCode = $("#f-code", vue);
    if (champCode) {
      champCode.value = code || "";
      champCode.addEventListener("input", () => {
        const trouve = champCode.value.length > 9 ? codeDans(champCode.value) : "";
        const v = (trouve || champCode.value).toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 8);
        champCode.value = v.length > 4 ? `${v.slice(0, 4)}-${v.slice(4)}` : v;
      });
    }
    const coller = $("#f-coller", vue);
    if (coller) {
      coller.addEventListener("click", async () => {
        const err = $("#f-erreur", vue);
        try {
          const c = codeDans(await navigator.clipboard.readText());
          if (c) { champCode.value = c; err.textContent = ""; if (!$("#f-qui", vue).value) $("#f-qui", vue).focus(); }
          else err.textContent = "Rien à coller : copie d’abord le code, ou tape-le.";
        } catch (_) { err.textContent = "Impossible de coller ici : tape le code."; }
      });
    }
    $("#f-ok", vue).addEventListener("click", async (ev) => {
      const bouton = ev.currentTarget;
      const qui = $("#f-qui", vue).value.trim().slice(0, 40);
      const err = $("#f-erreur", vue);
      err.textContent = "";
      if (champCode && champCode.value.replace(/[^A-Z0-9]/gi, "").length !== 8) { err.textContent = "Le code a 8 lettres et chiffres."; champCode.focus(); return; }
      if (!qui) { err.textContent = "Écris ton prénom."; $("#f-qui", vue).focus(); return; }
      bouton.disabled = true; bouton.textContent = "Un instant…";
      try {
        const nom = `Téléphone de ${qui}`;
        const r = creer ? await appel("creer", { qui, nom, foyer: $("#f-foyer", vue).value.trim().slice(0, 40) })
          : await appel("rejoindre", { code: champCode.value, qui, nom });
        E.jeton = r.jeton; ecrireLS(CLES.jeton, r.jeton);
        E.moi = { qui, nom, appareil: r.appareil, foyer: r.foyer };
        ecrireLS(CLES.moi, E.moi);
        E.envoye = {}; E.connus = {}; sauver();
        location.hash = creer ? "#/telephones?nouveau=1" : "#/";
        if (!creer) toast(installee() || estIOS() ? "Téléphone relié au foyer." : "Téléphone relié au foyer. Pour l’avoir en icône : Plus › Installer.", { duree: 6000 });
        synchro();
      } catch (e) {
        bouton.disabled = false; bouton.textContent = creer ? "Créer" : "Relier ce téléphone";
        err.textContent = {
          CODE: "Ce code ne marche pas : il a déjà servi, ou il a plus de 24 heures. Demande une nouvelle invitation.",
          DEJA: "Votre espace existe déjà : demande une invitation sur un téléphone qui l’a (Plus › Téléphones du foyer).",
          ATTENDS: "Trop d’essais : attends un quart d’heure.",
          HORS_LIGNE: "Pas de réseau. Réessaie avec internet.",
        }[e.code] || "Ça n’a pas marché. Réessaie dans un moment.";
      }
    });
  }
  // invitation ouverte sur un iPhone où l'appli n'est pas encore installée, ou dans Messenger : d'abord le bon endroit
  function vueInvitation(vue, code) {
    titre("Invitation");
    const integre = navigateurIntegre();
    vue.innerHTML = `<div class="bienvenue" style="padding-top:.5rem"><img src="icones/icone-192.png" alt=""><h2>On t’invite !</h2>
        <p>Pour noter ensemble les dépenses du foyer, sur ton téléphone.</p></div>
      <section class="carte"><p class="sous" style="margin:0;text-align:center">Ton code d’invitation</p><p class="code-grand">${esc(code)}</p>
        <button type="button" class="bouton second large" id="i-copier">Copier le code</button></section>
      <section class="carte"><h2 style="margin-bottom:.5rem">${integre ? "D’abord, ouvre l’invitation dans ton navigateur" : "Sur iPhone, installe d’abord l’appli"}</h2>
        ${integre ? instructionsInstall() : `<ol class="sous" style="padding-left:1.2rem;margin:0"><li>Touche <strong>Copier le code</strong>, juste au-dessus.</li>
          <li>Touche <strong>Partager</strong> (le carré avec la flèche ; s’il n’est pas visible, touche d’abord <strong>⋯</strong>), puis <strong>Sur l’écran d’accueil</strong>, puis <strong>Ajouter</strong>.</li>
          <li>Ouvre l’appli depuis sa nouvelle icône <strong>Dépenses</strong>.</li>
          <li>Touche <strong>J’ai un code</strong>, puis <strong>Coller</strong>, puis <strong>Relier ce téléphone</strong>.</li></ol>`}</section>
      <p class="petit" style="text-align:center">L’invitation sert une seule fois, pendant 24 heures.${integre ? "" : `<br><a class="lien" href="#/rejoindre/${esc(code)}?ici=1">Utiliser l’appli ici, dans Safari, sans l’installer</a>`}</p>`;
    $("#i-copier", vue).addEventListener("click", async (ev) => {
      const b = ev.currentTarget;
      b.textContent = (await copier(code)) ? "✓ Code copié" : "Copie impossible : retiens le code";
    });
  }
  function vueRejoindre(vue, r) {
    const code = codeDans(r.args[0] || "");
    if (E.jeton) {
      titre("Invitation");
      vue.innerHTML = `<section class="carte"><h2>Ce téléphone est déjà relié au foyer</h2><p class="sous" style="margin-top:.3rem">Cette invitation peut servir à un autre téléphone.</p>
        <a class="bouton large" href="#/" style="margin-top:.9rem">Aller à l’accueil</a></section>`;
      return;
    }
    if (code && !r.q.has("ici") && (navigateurIntegre() || (estIOS() && !installee()))) { vueInvitation(vue, code); return; }
    formulaireRelier(vue, { code });
  }
  const vueCreer = (vue) => formulaireRelier(vue, { creer: true });

  // ---------- fichiers : tableur, sauvegarde ----------
  function telecharger(blob, nom) {
    try {
      const f = new File([blob], nom, { type: blob.type });
      if (estIOS() && navigator.canShare && navigator.canShare({ files: [f] })) { navigator.share({ files: [f], title: nom }).catch(() => {}); return; }
    } catch (_) { /* partage indisponible */ }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = nom;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  }
  function exporterCSV(liste, nom) {
    const types = { d: "Dépense", r: "Retrait de liquide", p: "Paie", v: "Mis de côté" };
    const cellule = (c) => {
      let t = String(c ?? "");
      if (/^[=+\-@\t\r]/.test(t) && !/^-?\d+$/.test(t)) t = `'${t}`;
      return /[;"\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
    };
    const lignes = [["Date", "Heure", "Type", "Montant (F)", "Enveloppe", "Lieu", "Payé avec", "Qui", "Note"]];
    for (const o of liste.slice().reverse()) {
      lignes.push([o.j, o.h || "", types[o.k] || o.k, o.s, o.k === "d" ? envDe(o.e).nom : "", o.o || "", o.k === "d" ? o.p || "carte" : "", o.q || "", o.n || ""]);
    }
    telecharger(new Blob(["﻿" + lignes.map((l) => l.map(cellule).join(";")).join("\r\n")], { type: "text/csv;charset=utf-8" }), nom);
  }
  function sauvegarder() {
    const contenu = { appli: "depenses", version: 1, date: new Date().toISOString(), docs: E.docs };
    telecharger(new Blob([JSON.stringify(contenu)], { type: "application/json" }), `depenses-sauvegarde-${aujourdhui()}.json`);
  }
  async function restaurer(fichier) {
    try {
      const d = JSON.parse(await fichier.text());
      if (!d || d.appli !== "depenses" || !d.docs || typeof d.docs !== "object") throw new Error("fichier");
      let n = 0;
      for (const [cle, contenu] of Object.entries(d.docs)) {
        if (!/^[a-z][a-z0-9-]{0,39}$/.test(cle) || !contenu || typeof contenu !== "object") continue;
        const avant = Object.keys(doc(cle).e).length;
        E.docs[cle] = fusionLocale(E.docs[cle], { e: contenu.e || {}, x: contenu.x || {} });
        n += Math.max(0, Object.keys(E.docs[cle].e).length - avant);
      }
      sauver(); planifierSynchro(200); rendre();
      toast(n ? `Sauvegarde ajoutée : ${n} élément${n > 1 ? "s" : ""} de plus.` : "Sauvegarde relue : rien de nouveau.");
    } catch (_) { toast("Ce fichier n’est pas une sauvegarde de l’appli."); }
  }

  // ---------- thème, routes, démarrage ----------
  function appliquerTheme() {
    const t = lireLS(CLES.theme, "auto");
    const h = new Date().getHours();
    const choisi = t === "auto" ? (h >= 18 || h < 6 ? "sombre" : "clair") : t;
    document.documentElement.dataset.theme = choisi;
    const meta = $('meta[name="theme-color"]');
    if (meta) meta.content = choisi === "sombre" ? "#0B1412" : "#F3F6F5";
  }
  const ROUTES = {
    "": vueAccueil, liste: vueListe, bilan: vueBilan, plus: vuePlus, paie: vuePaie, objectif: vueObjectif, reglages: vueReglages,
    telephones: vueTelephones, installer: vueInstaller, bienvenue: vueBienvenue, rejoindre: vueRejoindre, creer: vueCreer,
  };
  const SANS_COMPTE = ["bienvenue", "rejoindre", "creer", "installer"];
  const SOUS_PAGES = ["paie", "objectif", "reglages", "telephones", "installer", "rejoindre", "creer"];
  function route() {
    const h = location.hash.replace(/^#\/?/, "");
    const [chemin, requete] = h.split("?");
    const [nom, ...args] = chemin.split("/");
    return { nom: ROUTES[nom] ? nom : "", args: args.map(decodeURIComponent), q: new URLSearchParams(requete || "") };
  }
  function rendre() {
    const r = route();
    if (!E.moi && !SANS_COMPTE.includes(r.nom)) { location.replace("#/bienvenue"); return; }
    if (E.moi && r.nom === "bienvenue") { location.replace("#/"); return; }
    const onglet = { "": "accueil", liste: "liste", bilan: "bilan", plus: "plus" }[r.nom] || (SOUS_PAGES.includes(r.nom) && E.moi ? "plus" : "");
    $$("#onglets a").forEach((a) => { if (a.dataset.onglet === onglet) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    document.body.classList.toggle("sans-onglets", !E.moi);
    $("#retour").hidden = !(SOUS_PAGES.includes(r.nom) && (E.moi || r.nom !== "installer"));
    const vue = $("#vue");
    vue.innerHTML = "";
    const b = $(".bulle"); if (b) b.hidden = true;
    ROUTES[r.nom](vue, r);
  }
  function demarrer() {
    appliquerTheme();
    setInterval(appliquerTheme, 5 * 60000);
    $("#ajouter").addEventListener("click", () => ouvrirSaisie());
    $("#retour").addEventListener("click", () => {
      const r = route();
      if (["rejoindre", "creer"].includes(r.nom) && !E.moi) location.hash = "#/bienvenue";
      else if (["rejoindre", "creer", "installer"].includes(r.nom)) location.hash = "#/plus";
      else if (SOUS_PAGES.includes(r.nom)) location.hash = r.nom === "paie" && r.args.length ? "#/paie" : "#/plus";
      else location.hash = "#/";
    });
    $("#synchro").addEventListener("click", () => {
      if (!E.jeton) { toast("Les dépenses restent sur ce téléphone. Pour les partager : Plus › Téléphones du foyer."); return; }
      const m = { ok: "Tout est à jour.", hors: "Pas de réseau : tout partira tout seul au retour du réseau.", erreur: "La synchronisation n’a pas marché. Nouvel essai…" }[E.sync.etat];
      if (m) toast(m);
      synchro();
    });
    $$("[data-fermer]").forEach((b) => b.addEventListener("click", () => { if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(); }));
    document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !$("#feuille").hidden) { if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(); } });
    window.addEventListener("popstate", () => { if (!$("#feuille").hidden) { if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(true); } });
    const recevoir = async (ev) => {
      const f = ev.target.files && ev.target.files[0];
      ev.target.value = "";
      if (!f) return;
      if (!E.moi) return;
      if (!$("#feuille").hidden && saisieEnCours && saisieEnCours.recevoirPhoto) saisieEnCours.recevoirPhoto(f);
      else ouvrirSaisie(null, { fichier: f });
    };
    $("#photo-camera").addEventListener("change", recevoir);
    $("#photo-choisir").addEventListener("change", recevoir);
    $("#fichier-restaurer").addEventListener("change", (ev) => { const f = ev.target.files && ev.target.files[0]; ev.target.value = ""; if (f) restaurer(f); });
    window.addEventListener("hashchange", () => { if (!$("#feuille").hidden) { if (finTouches) { finTouches(); finTouches = null; } fermerFeuille(true); } rendre(); window.scrollTo(0, 0); });
    window.addEventListener("online", () => synchro());
    window.addEventListener("offline", () => etatSync("hors"));
    let jour = aujourdhui();
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState !== "visible") return;
      appliquerTheme();
      if (aujourdhui() !== jour) { jour = aujourdhui(); if ($("#feuille").hidden) rendre(); }
      synchro();
    });
    setInterval(() => { if (document.visibilityState === "visible") synchro(); }, 120000);
    window.addEventListener("storage", (ev) => {
      if (ev.key !== CLES.docs) return;
      E.docs = lireLS(CLES.docs, {}) || {}; E.cache = null;
      if ($("#feuille").hidden) rendre();
    });
    etatSync("");
    rendre();
    synchro();
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js", { scope: "./" }).catch(() => {});
  }
  demarrer();
})();
