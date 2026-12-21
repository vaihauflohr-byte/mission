// Vérifie que toutes les palettes possibles restent lisibles : node outils/palettes/verifier.js
// Pour chaque teinte (0 à 359) et plusieurs forces, on mesure le contraste (WCAG) des couples de couleurs utilisés
// par le mode lecture, de jour et de nuit.
const P = require("../../assets/palette.js");
const COUPLES = [            // [couleur du texte, fond, contraste minimal]
  ["texte", "fond", 7], ["texte", "carte", 7], ["texte", "champ", 7], ["texte", "pale", 7],
  ["doux", "fond", 4.5], ["doux", "carte", 4.5],
  ["accent", "fond", 4.5], ["accent", "carte", 4.5], ["accent", "pale", 4.5], ["accent", "champ", 4.5],
  ["carte", "accent", 4.5],   // texte des boutons pleins
];
const ECUME = "#F3F7F5";
let pire = {}, soucis = 0;
for (let t = 0; t < 360; t++) for (const f of [0, 15, 40, 70, 100]) {
  const c = P.couleurs(t, f);
  for (const mode of ["clair", "nuit"]) {
    for (const [a, b, min] of COUPLES) {
      const r = P.contraste(c[mode][a], c[mode][b]), cle = `${mode} ${a}/${b}`;
      if (!pire[cle] || r < pire[cle][0]) pire[cle] = [r, t, f];
      if (r < min) soucis++;
    }
    for (const b of ["barre", "barreClair"]) {
      const r = P.contraste(ECUME, c[mode][b]), cle = `${mode} écume/${b}`;
      if (!pire[cle] || r < pire[cle][0]) pire[cle] = [r, t, f];
      if (r < (b === "barre" ? 7 : 4.5)) soucis++;
    }
  }
}
// la page d'une série : ses couleurs sur les fonds du site (clair : écume et blanc ; nuit : presque noir)
const FONDS = { clair: ["#F3F7F5", "#FFFFFF"], nuit: ["#060908", "#111816"] };
for (let t = 0; t < 360; t++) for (const f of [0, 15, 40, 70, 100]) {
  const c = P.couleursPage(t, f);
  for (const mode of ["clair", "nuit"]) {
    const essais = [["lagon", c[mode].recifPale, 7], ["feuille", c[mode].recifPale, 4.5]];
    FONDS[mode].forEach((fond) => { essais.push(["lagon", fond, 7], ["feuille", fond, 4.5]); });
    essais.push(["#FFFFFF", c[mode].lagonFond, 7, "blanc/lagonFond"], ["#FFFFFF", c[mode].feuilleFond, 4.5, "blanc/feuilleFond"], [c[mode].recif, c[mode].lagonFond, 4.5, "recif/lagonFond"]);
    for (const [a, b, min, nom] of essais) {
      const r = P.contraste(a.startsWith("#") ? a : c[mode][a], b), cle = `page ${mode} ${nom || `${a}/${b === c[mode].recifPale ? "recifPale" : b}`}`;
      if (!pire[cle] || r < pire[cle][0]) pire[cle] = [r, t, f];
      if (r < min) soucis++;
    }
  }
}
for (const [cle, [r, t, f]] of Object.entries(pire)) console.log(cle.padEnd(34), r.toFixed(2), `(teinte ${t}, force ${f})`);
console.log(soucis ? `${soucis} couple(s) sous le seuil` : "Tous les contrastes tiennent.");
process.exit(soucis ? 1 : 0);
