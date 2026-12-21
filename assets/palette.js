/* Mission — la palette de l'étude.
   Les couleurs du mode lecture suivent l'ambiance de l'étude : sa teinte vient de sa photo (une forêt donne des verts,
   le désert des ocres, la mer des bleus) ou d'un choix fait à la main (donnees/palettes.js, fait par
   outils/palettes/construire.py). Ici, on fabrique les couleurs : la clarté de chacune est fixée (espace OKLCH, où une
   même clarté donne le même contraste quelle que soit la teinte), seule la teinte change. Le texte reste donc aussi
   lisible dans toutes les palettes, de jour comme de nuit (vérifié par outils/palettes/verifier.js). */
(function () {
  "use strict";

  // OKLCH → sRGB linéaire (Björn Ottosson)
  function versRvb(L, C, H) {
    const a = C * Math.cos(H * Math.PI / 180), b = C * Math.sin(H * Math.PI / 180);
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
  }
  // la couleur en #rrggbb ; si l'écran ne sait pas la montrer, on l'adoucit (moins de chroma) jusqu'à ce qu'il sache
  function hex(L, C, H) {
    let rvb = versRvb(L, C, H);
    for (let i = 0; i < 40 && rvb.some((x) => x < -0.0002 || x > 1.0002); i++) { C *= 0.92; rvb = versRvb(L, C, H); }
    return "#" + rvb.map((x) => {
      x = Math.min(1, Math.max(0, x));
      const v = x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055;
      return Math.round(v * 255).toString(16).padStart(2, "0");
    }).join("").toUpperCase();
  }

  // [clarté, chroma] de chaque couleur ; la chroma est multipliée par la force de la palette (0 à 1)
  const RECETTE = {
    clair: {
      fond: [0.985, 0.012], carte: [0.997, 0.003], champ: [0.972, 0.014], ligne: [0.885, 0.032], pale: [0.935, 0.048],
      accent: [0.43, 0.115], texte: [0.27, 0.035], doux: [0.47, 0.04], barre: [0.30, 0.06], barreClair: [0.39, 0.065],
      voile: [0.25, 0.045],
    },
    nuit: {
      fond: [0.13, 0.015], carte: [0.19, 0.02], champ: [0.16, 0.018], ligne: [0.31, 0.03], pale: [0.265, 0.045],
      accent: [0.82, 0.10], texte: [0.915, 0.02], doux: [0.75, 0.035], barre: [0.22, 0.045], barreClair: [0.34, 0.05],
      voile: [0.2, 0.04],
    },
  };

  // teinte : 0 à 359 ; force : 0 à 100
  function couleurs(teinte, force) {
    const k = Math.min(100, Math.max(0, force)) / 100, r = {};
    for (const mode of ["clair", "nuit"]) {
      r[mode] = {};
      for (const nom of Object.keys(RECETTE[mode])) r[mode][nom] = hex(RECETTE[mode][nom][0], RECETTE[mode][nom][1] * k, teinte);
    }
    return r;
  }

  // « voile » : le dégradé sombre posé sur la photo, sous le titre (en « r, v, b » pour rgba())
  const trio = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)).join(",");
  const variables = (c) => `--l-voile:${trio(c.voile)};--l-fond:${c.fond};--l-texte:${c.texte};--l-doux:${c.doux};--l-accent:${c.accent};--l-accent-pale:${c.pale};`
    + `--l-carte:${c.carte};--l-ligne:${c.ligne};--l-champ:${c.champ};--lagon-fond:${c.barre};--lagon-clair:${c.barreClair};`;

  // la feuille de style du mode lecture pour cette palette : à l'écran seulement (l'impression reste en noir sur blanc),
  // et pas sur le fond « Sépia », qui est déjà une couleur choisie par le lecteur
  function css(teinte, force) {
    const c = couleurs(teinte, force);
    return `@media screen{.lecture.palette.fond-clair{${variables(c.clair)}}.lecture.palette.fond-nuit{${variables(c.nuit)}}}`;
  }

  // La page d'une série prend aussi les couleurs de sa photo : on y remplace, pour son contenu seulement (pas
  // l'en-tête ni la barre du bas), les couleurs du site par les mêmes rôles dans la teinte de la série.
  const PAGE = {
    clair: { lagon: [0.30, 0.06], lagonFond: [0.30, 0.06], lagonClair: [0.39, 0.065], feuille: [0.43, 0.115], feuilleFond: [0.43, 0.115],
      recif: [0.84, 0.08], recifPale: [0.935, 0.048], ligne: [0.885, 0.032] },
    nuit: { lagon: [0.90, 0.045], lagonFond: [0.30, 0.06], lagonClair: [0.37, 0.065], feuille: [0.82, 0.10], feuilleFond: [0.46, 0.09],
      recif: [0.84, 0.08], recifPale: [0.265, 0.045], ligne: [0.31, 0.03] },
  };
  function couleursPage(teinte, force) {
    const k = Math.min(100, Math.max(0, force)) / 100, r = {};
    for (const mode of ["clair", "nuit"]) {
      r[mode] = {};
      for (const nom of Object.keys(PAGE[mode])) r[mode][nom] = hex(PAGE[mode][nom][0], PAGE[mode][nom][1] * k, teinte);
    }
    return r;
  }
  const variablesPage = (c) => `--lagon:${c.lagon};--lagon-fond:${c.lagonFond};--lagon-clair:${c.lagonClair};--feuille:${c.feuille};`
    + `--feuille-fond:${c.feuilleFond};--recif:${c.recif};--recif-pale:${c.recifPale};--ligne:${c.ligne};`;
  function cssPage(teinte, force) {
    const c = couleursPage(teinte, force);
    return `@media screen{html:not(.sombre) .page.palette{${variablesPage(c.clair)}}html.sombre .page.palette{${variablesPage(c.nuit)}}}`;
  }

  // contraste de deux couleurs #rrggbb (WCAG) : pour la vérification
  function contraste(a, b) {
    const lum = (h) => {
      const v = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
      return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
    };
    const x = lum(a), y = lum(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }

  const api = { couleurs, css, couleursPage, cssPage, contraste, hex };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else window.MissionPalette = api;
})();
