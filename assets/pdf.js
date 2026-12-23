/* Mission — fabrique un PDF à partir de la mise en page d’impression du site (aucune bibliothèque).

   Pourquoi : l’application installée sur iPhone ou iPad n’a pas de fenêtre d’impression ; window.print() n’y fait
   rien, sans erreur. La feuille de partage d’iOS, elle, sait imprimer un fichier PDF.

   Comment : la page est recopiée dans un cadre invisible, large comme la feuille moins ses marges, où les règles
   « @media print » s’appliquent pour de bon (et les règles « @media screen » plus du tout). Le navigateur y fait la mise
   en page, en Helvetica et en Times — les polices que tout lecteur de PDF possède, donc rien à embarquer. Puis chaque
   mot, fond, trait et image est reporté à sa place dans le PDF, découpé en pages comme une impression : jamais au
   milieu d’une ligne, d’une image, ni — si possible — d’un bloc marqué « break-inside: avoid » ; les sauts de page
   demandés (break-before, break-after) sont respectés, les marges et le format viennent des règles @page.

   Ce qui n’est pas repris : dégradés et images de fond, ombres, rotations, coins arrondis des bordures inégales.

   window.MissionPdf.depuisImpression({ titre }) → Promise<Blob> (application/pdf)
*/
(() => {
  "use strict";
  const MM = 96 / 25.4; // px par millimètre
  const PT = 0.75;      // points par px
  const FORMATS = { A4: [210, 297], A5: [148, 210] };
  const POLICES = ["Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique",
    "Times-Roman", "Times-Bold", "Times-Italic", "Times-BoldItalic",
    "Courier", "Courier-Bold", "Courier-Oblique", "Courier-BoldOblique"];
  const BASE_POLICE = { h: 0, t: 4, c: 8 };
  const FAMILLES = {
    h: 'Helvetica, Arial, "Liberation Sans", sans-serif',
    t: '"Times New Roman", Times, "Liberation Serif", serif',
    c: '"Courier New", Courier, "Liberation Mono", monospace',
  };
  // WinAnsi (l’encodage des polices standard) : Latin-1, plus ces caractères rangés entre 0x80 et 0x9F
  const CP1252 = { 0x20AC: 0x80, 0x201A: 0x82, 0x0192: 0x83, 0x201E: 0x84, 0x2026: 0x85, 0x2020: 0x86, 0x2021: 0x87,
    0x02C6: 0x88, 0x2030: 0x89, 0x0160: 0x8A, 0x2039: 0x8B, 0x0152: 0x8C, 0x017D: 0x8E, 0x2018: 0x91, 0x2019: 0x92,
    0x201C: 0x93, 0x201D: 0x94, 0x2022: 0x95, 0x2013: 0x96, 0x2014: 0x97, 0x02DC: 0x98, 0x2122: 0x99, 0x0161: 0x9A,
    0x203A: 0x9B, 0x0153: 0x9C, 0x017E: 0x9E, 0x0178: 0x9F };
  const REMPLACE = { "−": "–", "‐": "-", "‑": "-", "‒": "–", "―": "—",
    "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "′": "'", "″": '"',
    "ʼ": "’", "✓": "✓" };
  const INVISIBLES = /[​-‍­﻿⁠-]/g;

  const n = (v) => { const s = (Math.round(v * 100) / 100).toString(); return s === "-0" ? "0" : s; };

  // « (mot) » pour le PDF, ou null si un caractère n’existe pas dans les polices standard (le mot devient une image)
  function coder(mot) {
    let s = "";
    for (const ch of mot) {
      const c = ch.codePointAt(0);
      if (c === 0x28 || c === 0x29 || c === 0x5C) s += "\\" + ch;
      else if (c >= 0x20 && c <= 0x7E) s += ch;
      else if (c >= 0xA0 && c <= 0xFF) s += "\\" + c.toString(8);
      else if (CP1252[c]) s += "\\" + CP1252[c].toString(8);
      else return null;
    }
    return s;
  }
  const nettoyer = (mot) => mot.replace(INVISIBLES, "").replace(/[−‐-‒―ﬀ-ﬄ′″ʼ]/g, (c) => REMPLACE[c] || c);

  let toile = null;
  function couleur(v) {
    if (!v || v === "transparent") return null;
    let m = v.match(/^rgba?\(([^)]+)\)/);
    let p = null;
    if (m) p = m[1].split(/[\s,/]+/).filter(Boolean).map((x, i) => (x.endsWith("%") ? parseFloat(x) / 100 * (i < 3 ? 255 : 1) : parseFloat(x)));
    else if ((m = v.match(/^color\(srgb\s+([^)]+)\)/))) p = m[1].split(/[\s,/]+/).filter(Boolean).map((x, i) => (x.endsWith("%") ? parseFloat(x) / 100 : parseFloat(x)) * (i < 3 ? 255 : 1));
    if (!p) {
      // autre écriture (oklch, color-mix…) : la toile sait la convertir
      try {
        toile = toile || document.createElement("canvas").getContext("2d", { willReadFrequently: true });
        toile.canvas.width = toile.canvas.height = 1;
        toile.clearRect(0, 0, 1, 1); toile.fillStyle = "#000"; toile.fillStyle = v; toile.fillRect(0, 0, 1, 1);
        const d = toile.getImageData(0, 0, 1, 1).data;
        p = [d[0], d[1], d[2], d[3] / 255];
      } catch (e) { return null; }
    }
    if (p.length < 3 || p.some((x) => Number.isNaN(x))) return null;
    const a = p.length > 3 ? Math.max(0, Math.min(1, p[3])) : 1;
    if (a < 0.02) return null;
    // sur fond blanc : une couleur à demi transparente devient sa teinte pâle
    return [0, 1, 2].map((i) => Math.max(0, Math.min(255, p[i] * a + 255 * (1 - a))) / 255);
  }
  const rg = (c) => `${n(c[0])} ${n(c[1])} ${n(c[2])}`;

  function enPx(v) {
    const m = String(v).trim().match(/^(-?[\d.]+)\s*(mm|cm|in|pt|pc|px)?$/i);
    if (!m) return null;
    const x = parseFloat(m[1]);
    const u = (m[2] || "px").toLowerCase();
    return u === "mm" ? x * MM : u === "cm" ? x * MM * 10 : u === "in" ? x * 96 : u === "pt" ? x * 96 / 72 : u === "pc" ? x * 16 : x;
  }

  // une requête de média vaut-elle pour l’impression ? true : oui, et seulement là ; false : jamais ; null : cela dépend de la largeur
  function pourImpression(media) {
    const m = (media || "").toLowerCase().trim();
    if (!m || m === "all") return null;
    let oui = false, peutEtre = false;
    m.split(",").forEach((q) => {
      q = q.trim();
      if (/^not\s+print\b/.test(q) || /^(only\s+)?screen\b/.test(q)) return;
      if (/^(only\s+)?print\b/.test(q) || /^not\s+screen\b/.test(q)) { oui = true; return; }
      peutEtre = true;
    });
    return peutEtre ? null : oui;
  }

  // format et marges demandés par les règles @page (la dernière l’emporte), hors « :first » et autres pages nommées
  function reglesDePage() {
    let format = "A4";
    let marges = [14, 13, 14, 13].map((x) => x * MM); // haut, droite, bas, gauche
    const voir = (regles) => {
      for (const r of regles) {
        if (r.type === 6) {
          if (r.selectorText && r.selectorText.trim()) continue;
          const corps = r.cssText.slice(r.cssText.indexOf("{") + 1).split("@")[0];
          const t = corps.match(/(?:^|[;{\s])size\s*:\s*([^;}]+)/i);
          if (t) format = /a5/i.test(t[1]) ? "A5" : "A4";
          const g = corps.match(/(?:^|[;{\s])margin\s*:\s*([^;}]+)/i);
          if (g) {
            const v = g[1].trim().split(/\s+/).map(enPx);
            if (v.length && v.every((x) => x !== null)) marges = [v[0], v[1] === undefined ? v[0] : v[1], v[2] === undefined ? v[0] : v[2], v[3] === undefined ? (v[1] === undefined ? v[0] : v[1]) : v[3]];
          }
        } else if (r.type === 4 && pourImpression(r.media.mediaText) !== false) voir(r.cssRules);
      }
    };
    for (const f of document.styleSheets) { try { if (pourImpression(f.media.mediaText) !== false) voir(f.cssRules); } catch (e) { /* feuille d’un autre site */ } }
    return { format, marges };
  }

  // dans le cadre : les règles d’impression deviennent des règles tout court, celles de l’écran disparaissent
  function passerEnImpression(doc) {
    for (const f of doc.styleSheets) {
      const m = pourImpression(f.media.mediaText);
      if (m === false) { f.disabled = true; continue; }
      if (m === true) { try { f.media.mediaText = "all"; } catch (e) { /* tant pis */ } }
      let regles;
      try { regles = f.cssRules; } catch (e) { continue; }
      for (let i = regles.length - 1; i >= 0; i--) {
        const r = regles[i];
        if (r.type !== 4) continue;
        const v = pourImpression(r.media.mediaText);
        if (v === null) continue;
        const dedans = v ? [...r.cssRules].map((x) => x.cssText) : [];
        f.deleteRule(i);
        for (let k = dedans.length - 1; k >= 0; k--) { try { f.insertRule(dedans[k], i); } catch (e) { /* règle que ce navigateur ne sait pas relire */ } }
      }
    }
  }

  // ::before et ::after deviennent de vrais éléments (on ne peut pas mesurer un contenu généré)
  const COPIE = ["display", "position", "top", "right", "bottom", "left", "float", "clear", "width", "height", "min-width", "min-height",
    "max-width", "max-height", "margin-top", "margin-right", "margin-bottom", "margin-left", "padding-top", "padding-right",
    "padding-bottom", "padding-left", "border-top-width", "border-right-width", "border-bottom-width", "border-left-width",
    "border-top-style", "border-right-style", "border-bottom-style", "border-left-style", "border-top-color", "border-right-color",
    "border-bottom-color", "border-left-color", "border-top-left-radius", "background-color", "color", "font-size", "font-weight",
    "font-style", "font-family", "line-height", "letter-spacing", "text-transform", "text-align", "vertical-align", "white-space",
    "flex-grow", "flex-shrink", "flex-basis", "align-self", "order", "box-sizing", "opacity", "text-decoration-line", "grid-column-start",
    "grid-column-end", "grid-row-start", "grid-row-end"];
  function contenuGenere(valeur, el) {
    if (!valeur || valeur === "none" || valeur === "normal") return null;
    let reste = valeur.trim(), texte = "";
    while (reste) {
      let m;
      if ((m = reste.match(/^"((?:[^"\\]|\\.)*)"/)) || (m = reste.match(/^'((?:[^'\\]|\\.)*)'/))) {
        texte += m[1].replace(/\\([0-9a-fA-F]{1,6})\s?/g, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/\\(.)/g, "$1");
      } else if ((m = reste.match(/^attr\(\s*([\w-]+)\s*\)/))) texte += el.getAttribute(m[1]) || "";
      else return null; // compteur, image… : on laisse
      reste = reste.slice(m[0].length).trim();
    }
    return texte;
  }
  function materialiser(doc, vue) {
    const SANS = /^(IMG|BR|HR|INPUT|TEXTAREA|SELECT|IFRAME|VIDEO|AUDIO|CANVAS|OBJECT|EMBED|SCRIPT|STYLE)$/;
    const travaux = [];
    doc.body.querySelectorAll("*").forEach((el) => {
      if (el.namespaceURI !== "http://www.w3.org/1999/xhtml" || SANS.test(el.tagName)) return;
      [["::before", "avant"], ["::after", "apres"]].forEach(([pseudo, nom]) => {
        const cs = vue.getComputedStyle(el, pseudo);
        if (!cs || cs.display === "none") return;
        const texte = contenuGenere(cs.content, el);
        if (texte === null) return;
        const sp = doc.createElement("span");
        sp.setAttribute("data-pdf-genere", "");
        sp.textContent = texte;
        COPIE.forEach((p) => { const v = cs.getPropertyValue(p); if (v) sp.style.setProperty(p, v); });
        travaux.push([el, nom, sp]);
      });
    });
    // on lit tout avant d’écrire : poser un élément changerait les styles lus ensuite
    travaux.forEach(([el, nom, sp]) => {
      el.setAttribute("data-pdf-sans", `${el.getAttribute("data-pdf-sans") || ""} ${nom}`.trim());
      if (nom === "avant") el.insertBefore(sp, el.firstChild); else el.append(sp);
    });
  }

  const ROMAINS = [[1000, "m"], [900, "cm"], [500, "d"], [400, "cd"], [100, "c"], [90, "xc"], [50, "l"], [40, "xl"], [10, "x"], [9, "ix"], [5, "v"], [4, "iv"], [1, "i"]];
  function marque(type, rang) {
    if (/^(disc|circle|square|disclosure)/.test(type)) return "•";
    if (type === "decimal") return `${rang}.`;
    if (type === "decimal-leading-zero") return `${String(rang).padStart(2, "0")}.`;
    if (/alpha|latin/.test(type)) {
      let s = "", k = rang;
      while (k > 0) { s = String.fromCharCode(97 + ((k - 1) % 26)) + s; k = Math.floor((k - 1) / 26); }
      return `${/upper/.test(type) ? s.toUpperCase() : s}.`;
    }
    if (/roman/.test(type)) {
      let s = "", k = rang;
      ROMAINS.forEach(([v, c]) => { while (k >= v) { s += c; k -= v; } });
      return `${/upper/.test(type) ? s.toUpperCase() : s}.`;
    }
    return type.startsWith('"') ? type.slice(1, -1) : "•";
  }
  function rangDansLaListe(li) {
    const liste = li.parentElement;
    let rang = liste && liste.tagName === "OL" && liste.hasAttribute("start") ? Number(liste.getAttribute("start")) || 1 : 1;
    for (const f of liste ? liste.children : []) {
      if (f.tagName !== "LI") continue;
      if (f.hasAttribute("value") && !Number.isNaN(Number(f.getAttribute("value")))) rang = Number(f.getAttribute("value"));
      if (f === li) return rang;
      rang += 1;
    }
    return rang;
  }

  const chargee = (img) => (img.complete ? Promise.resolve() : new Promise((ok) => {
    img.addEventListener("load", ok, { once: true }); img.addEventListener("error", ok, { once: true }); setTimeout(ok, 8000);
  }));
  const enOctets = (toileEl, qualite) => new Promise((ok) => toileEl.toBlob((b) => (b ? b.arrayBuffer().then((a) => ok(new Uint8Array(a))) : ok(null)), "image/jpeg", qualite));

  async function depuisImpression({ titre = "Document" } = {}) {
    const { format, marges } = reglesDePage();
    const [lmm, hmm] = FORMATS[format];
    const largeurPage = lmm * MM, hauteurPage = hmm * MM;
    const [mh, md, mb, mg] = marges;
    const largeur = largeurPage - mg - md, hauteur = hauteurPage - mh - mb;

    // ---------- 1. la page, recopiée dans un cadre où l’impression est la règle ----------
    const copie = document.body.cloneNode(true);
    const champs = [...document.body.querySelectorAll("textarea, input, select")];
    [...copie.querySelectorAll("textarea, input, select")].forEach((c, i) => {
      const o = champs[i];
      if (!o) return;
      if (c.tagName === "TEXTAREA") c.textContent = o.value;
      else if (c.tagName === "INPUT") { if (o.type === "checkbox" || o.type === "radio") c.toggleAttribute("checked", o.checked); else c.setAttribute("value", o.value); }
    });
    copie.querySelectorAll("script, noscript, iframe, video, audio, object, embed, template, #pret-impression").forEach((x) => x.remove());
    copie.querySelectorAll("img").forEach((im) => { im.setAttribute("loading", "eager"); im.setAttribute("decoding", "sync"); });
    const feuilles = [...document.querySelectorAll('link[rel~="stylesheet"], style')].map((f) => (f.tagName === "LINK"
      ? `<link rel="stylesheet" href="${f.href.replace(/"/g, "&quot;")}"${f.media && f.media !== "all" ? ` media="${f.media}"` : ""}>`
      : `<style${f.media && f.media !== "all" ? ` media="${f.media}"` : ""}>${f.textContent.replace(/<\/style/gi, "<\\/style")}</style>`)).join("");

    const cadre = document.createElement("iframe");
    cadre.setAttribute("aria-hidden", "true");
    cadre.setAttribute("scrolling", "no");
    cadre.tabIndex = -1;
    cadre.style.cssText = `position:fixed;left:-20000px;top:0;width:${largeur}px;height:${hauteur}px;border:0;margin:0;padding:0;visibility:hidden;pointer-events:none;`;
    document.body.append(cadre);
    try {
      const doc = cadre.contentDocument;
      const vue = cadre.contentWindow;
      doc.open();
      doc.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><base href="${document.baseURI.replace(/"/g, "&quot;")}">${feuilles}</head><body></body></html>`);
      doc.close();
      doc.body.className = document.body.className;
      doc.body.innerHTML = copie.innerHTML;
      await Promise.all([...doc.querySelectorAll('link[rel~="stylesheet"]')].map((l) => (l.sheet ? Promise.resolve() : new Promise((ok) => {
        l.addEventListener("load", ok, { once: true }); l.addEventListener("error", ok, { once: true }); setTimeout(ok, 10000);
      }))));
      passerEnImpression(doc);
      const regles = doc.createElement("style");
      regles.textContent = `html { -webkit-text-size-adjust: 100% !important; text-size-adjust: 100% !important; }
        html, body { background: #fff !important; margin: 0 !important; width: ${largeur}px !important; min-height: 0 !important; overflow: visible !important; }
        /* ni césure, ni crénage, ni ligature : un lecteur de PDF pose les lettres des polices standard une à une, à leur largeur nue ;
           la mise en page doit compter comme lui, sinon un mot crêné (« L’ÉVANGILE ») mord sur l’espace qui le suit */
        *, *::before, *::after { -webkit-hyphens: none !important; hyphens: none !important; animation: none !important; transition: none !important;
          font-kerning: none !important; font-variant-ligatures: none !important; font-feature-settings: "kern" 0, "liga" 0, "clig" 0, "calt" 0 !important;
          text-rendering: optimizeSpeed !important; }
        [data-pdf-sans~="avant"]::before, [data-pdf-sans~="apres"]::after { content: none !important; display: none !important; }`;
      doc.head.append(regles);
      materialiser(doc, vue);
      // les polices : sans empattement → Helvetica, à empattement → Times, à chasse fixe → Courier (mise en page et PDF d’accord)
      const familles = new Map();
      doc.body.querySelectorAll("*").forEach((el) => {
        if (el.namespaceURI !== "http://www.w3.org/1999/xhtml") return;
        const cs = vue.getComputedStyle(el), f = cs.fontFamily.toLowerCase();
        // les petites capitales d’Alegreya SC se tapent en minuscules ; avec Times, le titre garde ses majuscules (« Mise en pratique »)
        if (cs.textTransform === "lowercase" && f.includes("alegreya sc")) el.style.setProperty("text-transform", "none", "important");
        const premiere = f.split(",")[0].replace(/["']/g, "").trim();
        const sorte = /mono|courier|consolas|menlo/.test(premiere) ? "c"
          : /alegreya|serif$|georgia|times|palatino|iowan|garamond|cambria/.test(premiere) && !/sans/.test(premiere) ? "t" : "h";
        familles.set(el, sorte);
      });
      familles.forEach((sorte, el) => el.style.setProperty("font-family", FAMILLES[sorte], "important"));
      doc.body.style.setProperty("font-family", FAMILLES.h, "important");
      await Promise.all([...doc.images].map(chargee));
      if (doc.fonts && doc.fonts.ready) await Promise.race([doc.fonts.ready, new Promise((ok) => setTimeout(ok, 1500))]);
      void doc.body.offsetHeight;

      // ---------- 2. tout ce qui se voit : mots, fonds, traits, images ----------
      const mots = [], formes = [], images = [], durs = [], souples = [], forces = [];
      const ascensions = new Map();
      const ascension = (sorte, gras, italique) => {
        const cle = `${sorte}${gras ? "g" : ""}${italique ? "i" : ""}`;
        if (ascensions.has(cle)) return ascensions.get(cle);
        const p = doc.createElement("div");
        p.style.cssText = "position:absolute;left:0;top:0;visibility:hidden;white-space:nowrap;line-height:normal;font-size:100px;";
        p.style.setProperty("font-family", FAMILLES[sorte], "important");
        p.style.fontWeight = gras ? "700" : "400";
        p.style.fontStyle = italique ? "italic" : "normal";
        p.innerHTML = 'Hxg<span style="display:inline-block;width:1px;height:1px;vertical-align:baseline"></span>';
        doc.body.append(p);
        const plage = doc.createRange();
        plage.selectNodeContents(p.firstChild);
        const haut = plage.getClientRects()[0];
        const bas = p.lastChild.getBoundingClientRect();
        const v = haut ? (bas.bottom - haut.top) / 100 : 0.9;
        p.remove();
        ascensions.set(cle, v);
        return v;
      };
      const style = (cs, souligneHerite) => {
        const sorte = /times|serif/i.test(cs.fontFamily.split(",")[0]) ? "t" : /courier|mono/i.test(cs.fontFamily.split(",")[0]) ? "c" : "h";
        const gras = (parseInt(cs.fontWeight, 10) || (cs.fontWeight === "bold" ? 700 : 400)) >= 600;
        const italique = cs.fontStyle === "italic" || cs.fontStyle.startsWith("oblique");
        const taille = parseFloat(cs.fontSize) || 16;
        return { sorte, gras, italique, taille, police: BASE_POLICE[sorte] + (gras ? 1 : 0) + (italique ? 2 : 0), couleur: couleur(cs.color) || [0, 0, 0],
          espace: parseFloat(cs.letterSpacing) || 0, casse: cs.textTransform, souligne: souligneHerite || /underline/.test(cs.textDecorationLine || cs.textDecoration || ""),
          asc: ascension(sorte, gras, italique) * taille };
      };
      const transformer = (t, casse) => (casse === "uppercase" ? t.toLocaleUpperCase("fr") : casse === "lowercase" ? t.toLocaleLowerCase("fr")
        : casse === "capitalize" ? t.replace(/(^|[\s -])(\p{L})/gu, (_, a, b) => a + b.toLocaleUpperCase("fr")) : t);
      const poserMot = (brut, r, st) => {
        if (r.width <= 0 || r.height <= 0 || !croise(r, cadreCourant)) return;
        const texte = nettoyer(transformer(brut, st.casse));
        if (!texte) return;
        mots.push({ t: texte, x: r.left, y: r.top, w: r.width, h: r.height, b: r.top + st.asc, st });
        durs.push([r.top + 0.5, r.bottom - 0.5]);
      };
      const plage = doc.createRange();
      const lireTexte = (noeud, st) => {
        const brut = noeud.data;
        if (!/\S/.test(brut)) return;
        const re = /\S+/g;
        let m;
        while ((m = re.exec(brut))) {
          plage.setStart(noeud, m.index); plage.setEnd(noeud, m.index + m[0].length);
          const rects = [...plage.getClientRects()].filter((q) => q.width > 0 && q.height > 0);
          if (!rects.length) continue;
          const memeLigne = rects.every((q) => Math.abs(q.top - rects[0].top) < rects[0].height * 0.6);
          if (memeLigne) {
            const g = Math.min(...rects.map((q) => q.left)), d = Math.max(...rects.map((q) => q.right));
            poserMot(m[0], { left: g, right: d, top: rects[0].top, bottom: rects[0].bottom, width: d - g, height: rects[0].height }, st);
            continue;
          }
          // un mot coupé entre deux lignes (adresse très longue…) : lettre à lettre, ligne par ligne
          let debut = m.index, boite = null;
          for (let i = m.index; i <= m.index + m[0].length; i++) {
            let q = null;
            if (i < m.index + m[0].length) { plage.setStart(noeud, i); plage.setEnd(noeud, i + 1); q = [...plage.getClientRects()].find((x) => x.width > 0) || null; }
            if (boite && (!q || Math.abs(q.top - boite.top) > (boite.bottom - boite.top) * 0.6)) {
              poserMot(brut.slice(debut, i), { ...boite, width: boite.right - boite.left, height: boite.bottom - boite.top }, st);
              debut = i; boite = null;
            }
            if (q) boite = boite ? { left: Math.min(boite.left, q.left), right: Math.max(boite.right, q.right), top: boite.top, bottom: boite.bottom } : { left: q.left, right: q.right, top: q.top, bottom: q.bottom };
          }
        }
      };
      const COTES = [["Top", 0], ["Right", 1], ["Bottom", 2], ["Left", 3]];
      const lireBoite = (el, cs, r, dessous) => {
        if (r.width <= 0 || r.height <= 0) return dessous;
        let fond = couleur(cs.backgroundColor);
        const teinte = fond ? rg(fond) : dessous;
        if (fond && rg(fond) === dessous) fond = null;      // même couleur que ce qui est dessous : rien à peindre
        const bords = COTES.map(([c]) => {
          const l = parseFloat(cs[`border${c}Width`]) || 0;
          const s = cs[`border${c}Style`];
          return l > 0 && s !== "none" && s !== "hidden" ? { l, c: couleur(cs[`border${c}Color`]) } : null;
        });
        if (!fond && !bords.some((b) => b && b.c)) return teinte;
        let rayon = cs.borderTopLeftRadius || "0";
        rayon = rayon.endsWith("%") ? parseFloat(rayon) / 100 * Math.min(r.width, r.height) : parseFloat(rayon) || 0;
        rayon = Math.min(rayon, r.width / 2, r.height / 2);
        const rects = cs.display === "inline" ? [...el.getClientRects()].filter((q) => q.width > 0 && q.height > 0) : [r];
        rects.forEach((q, i) => {
          const egaux = bords.every((b) => b && b.c && b.l === bords[0].l && rg(b.c) === rg(bords[0].c));
          const arrondi = rayon > 0.5 && rects.length === 1;
          if (fond) formes.push({ x: q.left, y: q.top, w: q.width, h: q.height, c: fond, rayon: arrondi ? rayon : 0 });
          if (arrondi && egaux) {
            formes.push({ x: q.left + bords[0].l / 2, y: q.top + bords[0].l / 2, w: q.width - bords[0].l, h: q.height - bords[0].l, c: bords[0].c, rayon: Math.max(0, rayon - bords[0].l / 2), trait: bords[0].l });
            return;
          }
          bords.forEach((b, k) => {
            if (!b || !b.c) return;
            if (k === 3 && i > 0) return;                       // bord gauche : au début seulement
            if (k === 1 && i < rects.length - 1) return;        // bord droit : à la fin
            const f = k === 0 ? { x: q.left, y: q.top, w: q.width, h: b.l } : k === 2 ? { x: q.left, y: q.bottom - b.l, w: q.width, h: b.l }
              : k === 3 ? { x: q.left, y: q.top, w: b.l, h: q.height } : { x: q.right - b.l, y: q.top, w: b.l, h: q.height };
            formes.push({ ...f, c: b.c });
            if (k === 0 || k === 2) durs.push([f.y + 0.1, f.y + f.h - 0.1]); // un trait horizontal ne se coupe pas dans l’épaisseur (sans mordre sur celui de la rangée voisine)
          });
        });
        return teinte;
      };
      // ce qui dépasse d’une boîte « overflow: hidden » ne se voit pas (étiquettes cachées pour les lecteurs d’écran, textes tronqués)
      const croise = (a, b) => !b || (a.left < b.right - 0.5 && a.right > b.left + 0.5 && a.top < b.bottom - 0.5 && a.bottom > b.top + 0.5);
      const rogner = (cs, r, cadreParent) => {
        const cache = (v) => v && v !== "visible";
        if (!cache(cs.overflowX) && !cache(cs.overflowY) && !(cs.clip && cs.clip !== "auto") && !(cs.clipPath && cs.clipPath !== "none")) return cadreParent;
        const c = { left: cache(cs.overflowX) || cs.clip !== "auto" ? r.left : -1e9, right: cache(cs.overflowX) || cs.clip !== "auto" ? r.right : 1e9,
          top: cache(cs.overflowY) || cs.clip !== "auto" ? r.top : -1e9, bottom: cache(cs.overflowY) || cs.clip !== "auto" ? r.bottom : 1e9 };
        if (/rect\(\s*0(px)?[\s,]+0(px)?[\s,]+0(px)?[\s,]+0(px)?\s*\)/.test(cs.clip || "") || /inset\(\s*(50|100)%/.test(cs.clipPath || "")) c.right = c.left;
        if (!cadreParent) return c;
        return { left: Math.max(c.left, cadreParent.left), right: Math.min(c.right, cadreParent.right), top: Math.max(c.top, cadreParent.top), bottom: Math.min(c.bottom, cadreParent.bottom) };
      };
      const SAUT = /^(page|always|left|right|recto|verso)$/;
      let cadreCourant = null;
      const lire = (el, souligne, dessous, cadre) => {
        if (el.nodeType !== 1) return;
        const html = el.namespaceURI === "http://www.w3.org/1999/xhtml";
        const nom = html ? el.tagName : el.localName;
        if (/^(SCRIPT|STYLE|TEMPLATE|HEAD|IFRAME|VIDEO|AUDIO|CANVAS|OBJECT|EMBED|NOSCRIPT|SELECT|DATALIST)$/.test(nom)) return;
        const cs = vue.getComputedStyle(el);
        if (cs.display === "none" || cs.position === "fixed" || parseFloat(cs.opacity) === 0) return;
        const visible = cs.visibility === "visible";
        const r = el.getBoundingClientRect();
        if (visible && cs.display !== "contents") {
          const avant = cs.breakBefore || cs.pageBreakBefore, apres = cs.breakAfter || cs.pageBreakAfter;
          const dedans = cs.breakInside || cs.pageBreakInside;
          if (SAUT.test(avant)) forces.push(r.top);
          if (SAUT.test(apres)) forces.push(r.bottom);
          if (r.height > 0 && (/avoid/.test(dedans) || /^(TR|FIGURE|svg)$/.test(nom))) souples.push([r.top + 0.5, r.bottom - 0.5]);
          if (r.height > 0 && (/avoid/.test(apres) || /^H[1-6]$/.test(nom))) {
            // un titre ne reste pas seul en bas de page : il tient au début de ce qui le suit
            let suivant = el.nextElementSibling;
            while (suivant && vue.getComputedStyle(suivant).display === "none") suivant = suivant.nextElementSibling;
            const fin = suivant ? Math.min(suivant.getBoundingClientRect().bottom, suivant.getBoundingClientRect().top + 3 * (parseFloat(cs.fontSize) || 16)) : r.bottom;
            souples.push([r.top + 0.5, Math.max(r.bottom, fin) - 0.5]);
          }
          // la rangée de titres d’un tableau ne reste pas seule non plus : elle tient à la première rangée
          if (nom === "TR" && r.height > 0) {
            const t = el.closest("table"), deuxieme = t && t.rows[0] === el && t.rows[1];
            if (deuxieme) souples.push([r.top + 0.5, deuxieme.getBoundingClientRect().bottom - 0.5]);
          }
          if (croise(r, cadre)) dessous = lireBoite(el, cs, r, dessous);
        }
        if (!html) {
          if (nom === "svg" && visible && r.width > 0 && r.height > 0 && croise(r, cadre)) { images.push({ el, svg: true, x: r.left, y: r.top, w: r.width, h: r.height, couleur: cs.color }); durs.push([r.top + 0.5, r.bottom - 0.5]); }
          return;
        }
        if (nom === "IMG") {
          if (visible && r.width > 0 && r.height > 0 && el.naturalWidth > 0 && croise(r, cadre)) {
            const g = (parseFloat(cs.borderLeftWidth) || 0) + (parseFloat(cs.paddingLeft) || 0), h = (parseFloat(cs.borderTopWidth) || 0) + (parseFloat(cs.paddingTop) || 0);
            const d = (parseFloat(cs.borderRightWidth) || 0) + (parseFloat(cs.paddingRight) || 0), b = (parseFloat(cs.borderBottomWidth) || 0) + (parseFloat(cs.paddingBottom) || 0);
            images.push({ el, x: r.left + g, y: r.top + h, w: r.width - g - d, h: r.height - h - b, ajust: cs.objectFit });
            durs.push([r.top + 0.5, r.bottom - 0.5]);
          }
          return;
        }
        if (nom === "BR" || nom === "HR") return;
        const st = style(cs, souligne);
        cadre = rogner(cs, r, cadre);
        if (cadre && (cadre.right - cadre.left < 3 || cadre.bottom - cadre.top < 3)) return;   // boîte rognée à rien : son contenu ne se voit pas
        if (nom === "INPUT" && (el.type === "checkbox" || el.type === "radio")) {
          if (visible && r.width > 2 && r.height > 2 && croise(r, cadre)) {
            const c = Math.min(r.width, r.height), x = r.left + (r.width - c) / 2, y = r.top + (r.height - c) / 2;
            const rond = el.type === "radio";
            formes.push({ x: x + 0.5, y: y + 0.5, w: c - 1, h: c - 1, c: [0.33, 0.33, 0.33], rayon: rond ? c / 2 : Math.min(2.5, c / 5), trait: 1 });
            if (el.checked && rond) formes.push({ x: x + c * 0.28, y: y + c * 0.28, w: c * 0.44, h: c * 0.44, c: [0.12, 0.24, 0.23], rayon: c * 0.22 });
            else if (el.checked) formes.push({ x, y, w: c, h: c, c: [0.12, 0.24, 0.23], coche: true });
            durs.push([r.top + 0.5, r.bottom - 0.5]);
          }
          return;
        }
        if (nom === "INPUT" || nom === "TEXTAREA") {
          // ce qui est écrit dans un champ encore visible à l’impression : sur une ligne, au début du champ
          const v = nom === "INPUT" && /^(checkbox|radio|hidden|file|range|button|submit)$/.test(el.type) ? "" : (el.value || "");
          if (visible && v.trim() && r.width > 0) {
            const x = r.left + (parseFloat(cs.borderLeftWidth) || 0) + (parseFloat(cs.paddingLeft) || 0);
            const hLigne = st.taille * 1.2;
            const y = nom === "INPUT" ? r.top + (r.height - hLigne) / 2 : r.top + (parseFloat(cs.borderTopWidth) || 0) + (parseFloat(cs.paddingTop) || 0);
            cadreCourant = cadre;
            poserMot(v.replace(/\s+/g, " ").trim(), { left: x, right: r.right, top: y, bottom: y + hLigne, width: r.right - x, height: hLigne }, { ...st, asc: st.asc + (hLigne - st.taille * 1.15) / 2 });
          }
          return;
        }
        if (visible && cs.display === "list-item" && cs.listStyleType !== "none") {
          const cm = vue.getComputedStyle(el, "::marker");
          const stm = { ...st, couleur: (cm && couleur(cm.color)) || st.couleur };
          if (cm && (parseInt(cm.fontWeight, 10) || 400) >= 600 && !st.gras) { stm.gras = true; stm.police = BASE_POLICE[st.sorte] + 1 + (st.italique ? 2 : 0); stm.asc = ascension(st.sorte, true, st.italique) * st.taille; }
          el.__marque = { t: marque(cs.listStyleType, rangDansLaListe(el)), st: stm, bord: r.left + (parseFloat(cs.borderLeftWidth) || 0) + (parseFloat(cs.paddingLeft) || 0) };
        }
        const avantMots = mots.length;
        for (const f of el.childNodes) {
          if (f.nodeType === 3) { if (visible) { cadreCourant = cadre; lireTexte(f, st); } } else if (f.nodeType === 1) lire(f, st.souligne, dessous, cadre);
        }
        if (/^(P|LI|DD|BLOCKQUOTE)$/.test(nom) && mots.length > avantMots + 1 && !el.querySelector("p, li, div, table, textarea, input, img, svg")) {
          // ni une première ligne seule en bas d’une page, ni une dernière ligne seule en haut de la suivante
          const rangs = [];
          for (let k = avantMots; k < mots.length; k++) {
            const m = mots[k], d = rangs[rangs.length - 1];
            if (!d || m.y > d[1] - 2) rangs.push([m.y, m.y + m.h]);
            else { d[0] = Math.min(d[0], m.y); d[1] = Math.max(d[1], m.y + m.h); }
          }
          const n = rangs.length;
          if (n > 1) { souples.push([rangs[0][0] + 0.5, rangs[1][1] - 0.5]); souples.push([rangs[n - 2][0] + 0.5, rangs[n - 1][1] - 0.5]); }
        }
        if (el.__marque) {
          // la puce ou le numéro : à gauche du texte, sur la première ligne de l’élément
          const q = el.__marque, premier = mots[avantMots];
          const base = premier ? premier.b : r.top + q.st.asc, haut = premier ? premier.y : r.top;
          const puce = q.t === "•";
          mots.push({ t: q.t, x: q.bord - q.st.taille * (puce ? 0.5 : 0.3), y: haut, w: 0, h: q.st.taille * 1.2, b: base, st: q.st, aDroite: true });
          delete el.__marque;
        }
      };
      // ce qui est rangé hors de la feuille (lien « Aller au contenu »…) n’est pas repris
      lire(doc.body, false, "1 1 1", { left: -2, right: largeur + 2, top: -1e9, bottom: 1e9 });

      // ---------- 3. le découpage en pages ----------
      const bas = Math.max(0, ...mots.map((m) => m.y + m.h), ...images.map((i) => i.y + i.h), ...formes.map((f) => f.y + f.h));
      const reculer = (y, plancher, listes) => {
        for (let tour = 0; tour < 200; tour++) {
          let bouge = false;
          for (const liste of listes) for (const [a, b] of liste) {
            if (a < y && y < b) { if (a <= plancher + 1) return plancher; y = a; bouge = true; }
          }
          if (!bouge) break;
        }
        return y;
      };
      const sauts = [...new Set(forces.map((v) => Math.round(v)))].sort((a, b) => a - b);
      // un bloc « insécable » plus haut que la page sera coupé de toute façon : il ne repousse pas son début à la page suivante
      const tenables = souples.filter(([a, b]) => b - a < hauteur);
      // entre deux hauteurs, reste-t-il un mot, une image, ou un trait qui dépasse de plus de quelques millimètres ?
      const vide = (a, b) => !mots.some((m) => m.y + m.h > a + 1 && m.y < b - 0.5) && !images.some((i) => i.y + i.h > a + 1 && i.y < b - 0.5)
        && !formes.some((f) => f.y < b - 0.5 && Math.min(b, f.y + f.h) > a + 14);
      const pages = [];
      let debut = 0;
      while (debut < bas - 1 && pages.length < 400) {
        const limite = debut + hauteur;
        const force = sauts.find((v) => v > debut + 2 && v <= limite + 0.5);
        const butee = Math.min(bas, sauts.find((v) => v > debut + 2) ?? bas);
        let fin;
        if (force !== undefined) fin = force;
        else if (bas <= limite + 0.5) fin = bas;
        else if (vide(limite, butee)) fin = butee;   // seul le bas d’un cadre dépasse : pas de page blanche pour lui
        else {
          fin = reculer(limite, debut, [durs, tenables]);
          if (fin - debut < hauteur * 0.4) fin = reculer(limite, debut, [durs]); // un bloc « insécable » plus haut que la page : coupé entre deux lignes
          if (fin - debut < 24) fin = limite;                                    // une image plus haute que la page : coupe franche
        }
        // ce qui commence la page remonte en haut (comme une marge qui s’efface après un saut de page)
        // (le fond et le cadre comptent aussi : la première rangée d’un tableau garde son bord du haut)
        const hauts = [...mots, ...images, ...formes].filter((o) => o.y >= debut - 0.5 && o.y < fin).map((o) => o.y);
        const tete = pages.length && hauts.length ? Math.max(0, Math.min(...hauts) - debut - 2) : 0;
        pages.push({ debut, fin, tete: Math.min(tete, 40 * MM) });
        debut = fin;
      }
      if (!pages.length) pages.push({ debut: 0, fin: Math.max(bas, 1), tete: 0 });

      // ---------- 4. les images ----------
      const objetsImage = [];
      const fondBlanc = (largeurPx, hauteurPx) => {
        const c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(largeurPx)); c.height = Math.max(1, Math.round(hauteurPx));
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
        return [c, ctx];
      };
      const ajouterImage = async (c, qualite, place) => {
        const octets = await enOctets(c, qualite);
        if (!octets) return;
        objetsImage.push({ octets, l: c.width, h: c.height });
        place.image = objetsImage.length - 1;
      };
      const carres = []; // codes QR : des carrés nets plutôt qu’une image
      for (const im of images) {
        try {
          if (im.svg) {
            const vb = (im.el.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
            const chemins = [...im.el.querySelectorAll("path")];
            if (vb.length === 4 && chemins.length === 1 && im.el.querySelectorAll("*").length <= 2 && /^(M\d+ \d+h1v1h-1z)+$/.test(chemins[0].getAttribute("d") || "")) {
              const pas = im.w / vb[2];
              const fond = im.el.querySelector("rect");
              if (fond) formes.push({ x: im.x, y: im.y, w: im.w, h: im.h, c: couleur(fond.getAttribute("fill")) || [1, 1, 1] });
              const c = couleur(chemins[0].getAttribute("fill")) || [0, 0, 0];
              chemins[0].getAttribute("d").replace(/M(\d+) (\d+)h1v1h-1z/g, (_, x, y) => { carres.push({ x: im.x + (x - vb[0]) * pas, y: im.y + (y - vb[1]) * pas, w: pas, h: pas, c, y0: im.y }); return ""; });
              im.fait = true;
              continue;
            }
            const clone = im.el.cloneNode(true);
            clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
            clone.setAttribute("width", im.w); clone.setAttribute("height", im.h);
            clone.style.color = im.couleur;
            const source = new Image();
            // les couleurs du site (« var(--l-accent) ») n’existent pas dans une image à part : leur valeur prend leur place
            const variables = vue.getComputedStyle(im.el);
            const dessin = new XMLSerializer().serializeToString(clone).replace(/var\((--[\w-]+)[^)]*\)/g, (tout, nom) => variables.getPropertyValue(nom).trim() || "currentColor");
            source.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(dessin)}`;
            await chargee(source);
            if (!source.naturalWidth) continue;
            const [c, ctx] = fondBlanc(im.w * 4, im.h * 4);
            ctx.drawImage(source, 0, 0, c.width, c.height);
            await ajouterImage(c, 0.92, im);
            continue;
          }
          const nl = im.el.naturalWidth, nh = im.el.naturalHeight;
          let sx = 0, sy = 0, sl = nl, sh = nh;
          if (im.ajust === "cover") {
            const e = Math.max(im.w / nl, im.h / nh);
            sl = im.w / e; sh = im.h / e; sx = (nl - sl) / 2; sy = (nh - sh) / 2;
          } else if (im.ajust === "contain" || im.ajust === "scale-down") {
            const e = Math.min(im.w / nl, im.h / nh);
            const l = nl * e, h = nh * e;
            im.x += (im.w - l) / 2; im.y += (im.h - h) / 2; im.w = l; im.h = h;
          }
          const echelle = Math.min(1, 1800 / Math.max(sl, sh), Math.max(im.w, im.h) * 3 / Math.max(sl, sh));
          const [c, ctx] = fondBlanc(sl * echelle, sh * echelle);
          ctx.drawImage(im.el, sx, sy, sl, sh, 0, 0, c.width, c.height);
          await ajouterImage(c, 0.86, im);
        } catch (e) { /* une image illisible : la page sans elle */ }
      }
      // un mot que les polices standard n’ont pas (grec, exposants rares…) : sa petite image
      for (const m of mots) {
        m.code = coder(m.t);
        if (m.code !== null) continue;
        try {
          const k = 4;
          const [c, ctx] = fondBlanc((m.w || m.st.taille) * k + 4, m.h * k);
          ctx.fillStyle = `rgb(${m.st.couleur.map((v) => Math.round(v * 255)).join(",")})`;
          ctx.font = `${m.st.italique ? "italic " : ""}${m.st.gras ? "700 " : ""}${m.st.taille * k}px ${FAMILLES[m.st.sorte]}`;
          ctx.textBaseline = "alphabetic";
          ctx.fillText(m.t, 0, (m.b - m.y) * k);
          const place = { x: m.x, y: m.y, w: c.width / k, h: m.h };
          await ajouterImage(c, 0.9, place);
          if (place.image !== undefined) images.push(place);
        } catch (e) { /* tant pis pour ce mot */ }
      }

      // ---------- 5. le PDF ----------
      const hPt = hauteurPage * PT, lPt = largeurPage * PT;
      const contenus = pages.map((pg, rang) => {
        const X = (x) => (mg + x) * PT;
        const Y = (y) => hPt - (mh + (y - pg.debut - pg.tete)) * PT;
        // (un filet ou un fond dont le texte commence page suivante ne laisse pas un point tout en bas de celle-ci)
        const dedans = (o) => { const m = Math.min(o.h > 24 ? 6 : 2, o.h * 0.4); return o.y < pg.fin - m && o.y + o.h > pg.debut + m; };
        const ops = [];
        // rien ne déborde dans les marges du haut et du bas (les fonds et les traits qui continuent page suivante sont coupés net)
        ops.push("q", `0 ${n(hPt - (mh + (pg.fin - pg.debut - pg.tete)) * PT - 0.5)} ${n(lPt)} ${n((pg.fin - pg.debut - pg.tete) * PT + 1)} re W n`);
        const chemin = (f) => {
          const x = X(f.x), y = Y(f.y + f.h), w = f.w * PT, h = f.h * PT, r = (f.rayon || 0) * PT;
          if (r <= 0.3) return `${n(x)} ${n(y)} ${n(w)} ${n(h)} re`;
          const k = r * 0.5523;
          return `${n(x + r)} ${n(y)} m ${n(x + w - r)} ${n(y)} l ${n(x + w - r + k)} ${n(y)} ${n(x + w)} ${n(y + r - k)} ${n(x + w)} ${n(y + r)} c `
            + `${n(x + w)} ${n(y + h - r)} l ${n(x + w)} ${n(y + h - r + k)} ${n(x + w - r + k)} ${n(y + h)} ${n(x + w - r)} ${n(y + h)} c `
            + `${n(x + r)} ${n(y + h)} l ${n(x + r - k)} ${n(y + h)} ${n(x)} ${n(y + h - r + k)} ${n(x)} ${n(y + h - r)} c `
            + `${n(x)} ${n(y + r)} l ${n(x)} ${n(y + r - k)} ${n(x + r - k)} ${n(y)} ${n(x + r)} ${n(y)} c h`;
        };
        formes.filter(dedans).forEach((f) => {
          if (f.coche) { ops.push(`${rg(f.c)} RG ${n(Math.max(0.9, f.w * PT * 0.13))} w 1 J 1 j ${n(X(f.x + f.w * 0.2))} ${n(Y(f.y + f.h * 0.52))} m ${n(X(f.x + f.w * 0.42))} ${n(Y(f.y + f.h * 0.76))} l ${n(X(f.x + f.w * 0.82))} ${n(Y(f.y + f.h * 0.24))} l S 0 J 0 j`); return; }
          if (f.trait) ops.push(`${rg(f.c)} RG ${n(f.trait * PT)} w ${chemin(f)} S`);
          else ops.push(`${rg(f.c)} rg ${chemin(f)} f`);
        });
        let teinte = "";
        carres.filter(dedans).forEach((f) => {
          const t = rg(f.c);
          if (t !== teinte) { ops.push(`${t} rg`); teinte = t; }
          ops.push(`${n(X(f.x))} ${n(Y(f.y + f.h))} ${n(f.w * PT + 0.05)} ${n(f.h * PT + 0.05)} re f`);
        });
        images.filter((i) => i.image !== undefined && dedans(i)).forEach((i) => {
          ops.push(`q ${n(i.w * PT)} 0 0 ${n(i.h * PT)} ${n(X(i.x))} ${n(Y(i.y + i.h))} cm /I${i.image} Do Q`);
        });
        const ici = mots.filter((m) => m.code !== null && m.y >= pg.debut - 0.5 && m.y < pg.fin - 0.5);
        if (ici.length) {
          ops.push("BT");
          let police = "", encre = "", espace = 0;
          ici.forEach((m) => {
            const p = `/F${m.st.police} ${n(m.st.taille * PT)} Tf`;
            if (p !== police) { ops.push(p); police = p; }
            const e = rg(m.st.couleur);
            if (e !== encre) { ops.push(`${e} rg`); encre = e; }
            if (m.st.espace !== espace) { ops.push(`${n(m.st.espace * PT)} Tc`); espace = m.st.espace; }
            if (m.aDroite) {
              // la puce ou le numéro : calé à droite (on mesure sa largeur avec la même police)
              toile = toile || document.createElement("canvas").getContext("2d", { willReadFrequently: true });
              toile.font = `${m.st.italique ? "italic " : ""}${m.st.gras ? "700 " : ""}${m.st.taille}px ${FAMILLES[m.st.sorte]}`;
              m.x -= toile.measureText(m.t).width;
            }
            ops.push(`1 0 0 1 ${n(X(m.x))} ${n(Y(m.b))} Tm (${m.code}) Tj`);
          });
          ops.push("ET");
          ici.filter((m) => m.st.souligne && !m.aDroite).forEach((m) => {
            ops.push(`${rg(m.st.couleur)} rg ${n(X(m.x))} ${n(Y(m.b + m.st.taille * 0.14))} ${n(m.w * PT)} ${n(Math.max(0.4, m.st.taille * 0.055 * PT))} re f`);
          });
        }
        ops.push("Q");
        if (pages.length > 1) {
          const texte = String(rang + 1);
          ops.push(`BT /F0 9 Tf 0.4 0.4 0.4 rg 1 0 0 1 ${n(lPt / 2 - texte.length * 2.5)} ${n(Math.max(14, mb * PT * 0.42))} Tm (${texte}) Tj ET`);
        }
        return ops.join("\n");
      });

      const ascii = (s) => { const o = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); o[i] = c < 256 ? c : 63; } return o; };
      const comprimer = async (octets) => {
        if (typeof CompressionStream !== "function") return null;
        try { return new Uint8Array(await new Response(new Blob([octets]).stream().pipeThrough(new CompressionStream("deflate"))).arrayBuffer()); } catch (e) { return null; }
      };
      const hexa = (t) => { let s = "FEFF"; for (let i = 0; i < t.length; i++) s += t.charCodeAt(i).toString(16).padStart(4, "0").toUpperCase(); return `<${s}>`; };
      // numéros : 1 catalogue, 2 pages, 3 ressources, 4 infos, puis les polices, les images, et pour chaque page son contenu puis elle-même
      const premierePolice = 5, premiereImage = premierePolice + POLICES.length, premierePage = premiereImage + objetsImage.length;
      const corps = []; // [numéro, [morceaux]]
      corps.push([1, [ascii("<< /Type /Catalog /Pages 2 0 R /Lang (fr) >>")]]);
      corps.push([2, [ascii(`<< /Type /Pages /Count ${pages.length} /Kids [${pages.map((_, i) => `${premierePage + 2 * i + 1} 0 R`).join(" ")}] >>`)]]);
      corps.push([3, [ascii(`<< /Font << ${POLICES.map((_, i) => `/F${i} ${premierePolice + i} 0 R`).join(" ")} >>${objetsImage.length ? ` /XObject << ${objetsImage.map((_, i) => `/I${i} ${premiereImage + i} 0 R`).join(" ")} >>` : ""} >>`)]]);
      const d = new Date();
      const date = `D:${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}${String(d.getHours()).padStart(2, "0")}${String(d.getMinutes()).padStart(2, "0")}${String(d.getSeconds()).padStart(2, "0")}`;
      corps.push([4, [ascii(`<< /Title ${hexa(titre)} /Creator (Mission) /Producer (Mission) /CreationDate (${date}) >>`)]]);
      POLICES.forEach((nom, i) => corps.push([premierePolice + i, [ascii(`<< /Type /Font /Subtype /Type1 /BaseFont /${nom} /Encoding /WinAnsiEncoding >>`)]]));
      objetsImage.forEach((im, i) => corps.push([premiereImage + i, [ascii(`<< /Type /XObject /Subtype /Image /Width ${im.l} /Height ${im.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${im.octets.length} >>\nstream\n`), im.octets, ascii("\nendstream")]]));
      for (let i = 0; i < pages.length; i++) {
        const brut = ascii(contenus[i]);
        const serre = await comprimer(brut);
        const flux = serre && serre.length < brut.length ? serre : brut;
        corps.push([premierePage + 2 * i, [ascii(`<< /Length ${flux.length}${flux === serre ? " /Filter /FlateDecode" : ""} >>\nstream\n`), flux, ascii("\nendstream")]]);
        corps.push([premierePage + 2 * i + 1, [ascii(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${n(lPt)} ${n(hPt)}] /Resources 3 0 R /Contents ${premierePage + 2 * i} 0 R >>`)]]);
      }
      corps.sort((a, b) => a[0] - b[0]);
      const morceaux = [ascii("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n")];
      let position = morceaux[0].length;
      const adresses = [];
      corps.forEach(([num, parts]) => {
        adresses[num] = position;
        const tout = [ascii(`${num} 0 obj\n`), ...parts, ascii("\nendobj\n")];
        tout.forEach((p) => { morceaux.push(p); position += p.length; });
      });
      const total = corps.length + 1;
      let table = `xref\n0 ${total}\n0000000000 65535 f \n`;
      for (let i = 1; i < total; i++) table += `${String(adresses[i]).padStart(10, "0")} 00000 n \n`;
      table += `trailer\n<< /Size ${total} /Root 1 0 R /Info 4 0 R >>\nstartxref\n${position}\n%%EOF\n`;
      morceaux.push(ascii(table));
      return new Blob(morceaux, { type: "application/pdf" });
    } finally {
      cadre.remove();
    }
  }

  window.MissionPdf = { depuisImpression };
})();
