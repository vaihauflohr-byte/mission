// node outils/essais/banc_recitation.js — à relancer après toute retouche de cleSon ou de corrigerRecitation (app.js).
// Attendu : toutes les récitations exactes acceptées, tous les homophones tolérés, toutes les vraies fautes vues.
// Banc d'essai de la correction : tous les versets clés du site, récités « comme une reconnaissance vocale les rend ».
const fs = require('fs');
const src = fs.readFileSync(require('path').join(__dirname, '..', '..', 'assets', 'app.js'), 'utf8');
const i = src.indexOf("  const sansAccents = (x) =>"), j = src.indexOf("  function versetsPage() {");
const F = new Function('const motsDe = (t) => t.replace(/\\s+/g, " ").trim().split(" ");' + src.slice(i, j) + "; return { corrigerRecitation, cleSon, jetons };")();
const d = JSON.parse(fs.readFileSync(require('path').join(__dirname, '..', '..', 'donnees', 'shorts.json'), 'utf8'));
const V = Object.values(Array.isArray(d) ? d : (d.shorts || Object.values(d)[0])).filter((x) => x.r && x.t);
const vus = new Set(), versets = V.filter((x) => !vus.has(x.r) && vus.add(x.r));
const dicte = (t) => t.toLowerCase().replace(/[.,;:!?«»“”"()\[\]—–]/g, " ").replace(/\s+/g, " ").trim();
const parfait = (r) => r.justes === r.total && !r.enTrop.length;
// homophones qu'une reconnaissance vocale peut rendre l'un pour l'autre
const HOMO = [["et", "est"], ["a", "à"], ["ou", "où"], ["ses", "ces"], ["son", "sont"], ["on", "ont"], ["la", "là"], ["ce", "se"], ["c'est", "s'est"], ["m'a", "ma"], ["l'a", "la"], ["t'a", "ta"],
  ["foi", "fois"], ["voie", "voix"], ["cœur", "chœur"], ["père", "paire"], ["sang", "sans"], ["paix", "paie"], ["temps", "tant"], ["nom", "non"], ["loi", "lois"], ["dieu", "dieux"], ["saint", "sain"],
  ["péché", "pécher"], ["péchés", "pécher"], ["peut", "peu"], ["tout", "tous"], ["toute", "toutes"], ["lui", "luit"], ["vie", "vit"], ["mais", "mes"], ["dans", "dent"],
  ["esprit", "esprits"], ["terre", "taire"], ["ciel", "ciels"], ["fils", "fis"], ["mort", "mors"], ["corps", "cor"], ["point", "poing"], ["vous", "voue"], ["nous", "noue"],
  ["fait", "fais"], ["dit", "dis"], ["voici", "voici"], ["éternel", "éternelle"], ["seigneur", "seigneurs"], ["christ", "crist"], ["jésus", "jésu"], ["grâce", "grasse"], ["quarante", "40"], ["douze", "12"], ["trois", "3"], ["sept", "7"], ["premier", "1er"], ["cent", "100"], ["mille", "1000"]];
const versHomo = (t) => { let x = " " + dicte(t) + " "; for (const [a, b] of HOMO) x = x.split(" " + a + " ").join(" " + b + " "); return x.trim().split(" ").map((m) => m.replace(/(.{3,})(ées|ée|és|é)$/, "$1er")).join(" "); };
const stats = { n: versets.length, plain: 0, homo: 0, oubli: 0, remplace: 0, inverse: 0 }, rates = { plain: [], homo: {}, passe: [] };
const AUTRES = ["maison", "montagne", "jamais", "toujours", "parler", "bleu", "courir", "table"];
let g = 12345; const alea = (n) => { g = (g * 1103515245 + 12345) & 0x7fffffff; return g % n; };
for (const x of versets) {
  const base = dicte(x.t), mots = base.split(" ");
  let r = F.corrigerRecitation(x.t, base, x.r); if (parfait(r)) stats.plain++; else rates.plain.push(x.r + " : " + r.mots.filter((m, k) => !r.etat[k].ok).join(" "));
  r = F.corrigerRecitation(x.t, versHomo(x.t), x.r);
  if (parfait(r)) stats.homo++; else r.mots.forEach((m, k) => { if (!r.etat[k].ok) { const c = dicte(m) + "←" + (r.etat[k].dit.join(" ") || "∅"); rates.homo[c] = (rates.homo[c] || 0) + 1; } });
  // de vraies fautes : elles doivent être vues
  const longs = mots.map((m, k) => [m, k]).filter(([m]) => m.replace(/[^\p{L}]/gu, "").length >= 4);
  if (longs.length < 3) continue;
  const [, k1] = longs[alea(longs.length)];
  r = F.corrigerRecitation(x.t, mots.filter((m, k) => k !== k1).join(" "), x.r); if (!parfait(r)) stats.oubli++; else rates.passe.push("oubli de « " + mots[k1] + " » — " + x.r);
  r = F.corrigerRecitation(x.t, mots.map((m, k) => (k === k1 ? AUTRES[alea(AUTRES.length)] : m)).join(" "), x.r); if (!parfait(r)) stats.remplace++; else rates.passe.push("remplacement de « " + mots[k1] + " » — " + x.r);
  const k2 = Math.min(mots.length - 2, Math.max(0, k1)); const inv = mots.slice(); [inv[k2], inv[k2 + 1]] = [inv[k2 + 1], inv[k2]];
  if (inv[k2] !== inv[k2 + 1]) { r = F.corrigerRecitation(x.t, inv.join(" "), x.r); if (!parfait(r)) stats.inverse++; else rates.passe.push("inversion « " + mots[k2] + " / " + mots[k2 + 1] + " » — " + x.r); } else stats.inverse++;
}
console.log(JSON.stringify(stats));
console.log("récitation exacte refusée :", rates.plain.slice(0, 12));
console.log("homophones comptés comme fautes :", Object.entries(rates.homo).sort((a, b) => b[1] - a[1]).slice(0, 45).map(([k, n]) => k + "×" + n).join("  "));
console.log("vraies fautes non vues :", rates.passe.slice(0, 15));
