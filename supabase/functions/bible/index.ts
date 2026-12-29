// =====================================================================
//  Bible — fonction Supabase « bible » (mission.ka-ilei.com : la New King James sous la Segond)
//  La New King James Version est sous droits (Thomas Nelson, groupe HarperCollins) : son texte ne peut pas être copié
//  dans le site. API.Bible (American Bible Society) la fournit sans frais aux applications non commerciales de moins de
//  5 000 lecteurs par mois (conditions d'API.Bible, § 9.11 ; plan « Starter » : 5 000 appels par mois). Cette fonction
//  garde la clé (elle ne doit pas être dans le site, § 12) et rend le chapitre demandé.
//
//    GET ?c=PRO.14   →   { c: "PRO.14", versets: ["…", "…"], droits: "…", jeton: "…" }
//
//  versets : un texte par verset ; « \n » au début du verset qui ouvre un paragraphe et entre deux lignes d'un poème ;
//  les mots ajoutés par les traducteurs, en italique dans la NKJV, entre \u0001 et \u0002.
//  jeton : le site le déclare à API.Bible quand le texte s'affiche (FUMS, obligatoire pour un site, § 3.3 et 14).
//  Rien n'est écrit dans la base : la fonction garde un chapitre un jour en mémoire, le navigateur une semaine
//  (30 jours au plus sont permis, § 11).
//
//  Déploiement : Supabase > Edge Functions > Deploy a new function > Via Editor, nom « bible », coller ce fichier, Deploy ;
//  dans ses réglages, « Verify JWT » désactivé (les lecteurs n'ont pas de session). Secret : API_BIBLE_CLE.
//  Facultatifs : API_BIBLE_NKJV (l'identifiant de la NKJV ; sinon la fonction le cherche), BIBLE_ORIGINES.
// =====================================================================

const API = (Deno.env.get("API_BIBLE_URL") || "https://rest.api.bible/v1").replace(/\/$/, "");
const ORIGINES = (Deno.env.get("BIBLE_ORIGINES") || "https://mission.ka-ilei.com")
  .split(",").map((s) => s.trim().replace(/\/$/, "")).filter(Boolean);
const DROITS = "New King James Version®, Copyright © 1982, Thomas Nelson. All rights reserved.";
const JOUR_MS = 86400000;
// les 66 livres (sigles d'API.Bible) et leur nombre de chapitres : rien d'autre n'est demandé
const CHAPITRES: Record<string, number> = {
  GEN: 50, EXO: 40, LEV: 27, NUM: 36, DEU: 34, JOS: 24, JDG: 21, RUT: 4, "1SA": 31, "2SA": 24, "1KI": 22, "2KI": 25, "1CH": 29,
  "2CH": 36, EZR: 10, NEH: 13, EST: 10, JOB: 42, PSA: 150, PRO: 31, ECC: 12, SNG: 8, ISA: 66, JER: 52, LAM: 5, EZK: 48, DAN: 12,
  HOS: 14, JOL: 3, AMO: 9, OBA: 1, JON: 4, MIC: 7, NAM: 3, HAB: 3, ZEP: 3, HAG: 2, ZEC: 14, MAL: 4, MAT: 28, MRK: 16, LUK: 24,
  JHN: 21, ACT: 28, ROM: 16, "1CO": 16, "2CO": 13, GAL: 6, EPH: 6, PHP: 4, COL: 4, "1TH": 5, "2TH": 3, "1TI": 6, "2TI": 4, TIT: 3,
  PHM: 1, HEB: 13, JAS: 5, "1PE": 5, "2PE": 3, "1JN": 5, "2JN": 1, "3JN": 1, JUD: 1, REV: 22,
};

// deno-lint-ignore no-explicit-any
type Objet = Record<string, any>;
type Chapitre = { c: string; versets: string[]; droits: string; jeton: string };
class Refus extends Error {
  code: string;
  statut: number;
  constructor(code: string, statut: number) { super(code); this.code = code; this.statut = statut; }
}

const gardes = new Map<string, { quand: number; chapitre: Chapitre }>();
let nkjv = Deno.env.get("API_BIBLE_NKJV") || "";

async function api(chemin: string): Promise<Objet> {
  const cle = Deno.env.get("API_BIBLE_CLE") || "";
  if (!cle) throw new Refus("CLE", 503);
  let r: Response;
  try { r = await fetch(`${API}${chemin}`, { headers: { "api-key": cle, accept: "application/json" }, signal: AbortSignal.timeout(9000) }); }
  catch (_) { throw new Refus("INJOIGNABLE", 502); }
  if (r.status === 429) throw new Refus("QUOTA", 429);
  if (r.status === 401 || r.status === 403) throw new Refus("ACCES", 503);
  if (!r.ok) throw new Refus(`API_${r.status}`, 502);
  return await r.json();
}

// l'identifiant de la NKJV dans le compte (absente : elle n'y est pas encore activée)
async function trouverNkjv(): Promise<string> {
  if (nkjv) return nkjv;
  const l = (await api("/bibles?language=eng")).data;
  const b = (Array.isArray(l) ? l : []).find((x: Objet) => /^(eng)?nkjv$/i.test(String(x.abbreviationLocal || x.abbreviation || "")) || /new king james/i.test(String(x.nameLocal || x.name || "")));
  if (!b) throw new Refus("NKJV_ABSENTE", 503);
  return (nkjv = String(b.id));
}

// le contenu d'API.Bible (paragraphes, versets, mots) → un texte par verset
function lireVersets(contenu: unknown): string[] {
  const blocs: Objet[] = Array.isArray(contenu) ? contenu : JSON.parse(String(contenu || "[]"));
  const v: string[] = [];
  let ouvre = false;      // on entre dans un nouveau paragraphe ou une nouvelle ligne de poème
  const poser = (n: number, t: string) => {
    const avant = v[n - 1];
    if (ouvre && avant === undefined) v[n - 1] = "\n" + t.replace(/^\s+/, "");
    else if (ouvre) v[n - 1] = avant.replace(/\s+$/, "") + "\n" + t.replace(/^\s+/, "");
    else v[n - 1] = (avant || "") + t;
    ouvre = false;
  };
  const voir = (x: Objet, style: string) => {
    if (x.type === "text") {
      const m = /\.(\d{1,3})$/.exec(String((x.attrs || {}).verseId || ""));
      if (!m || !x.text) return;
      let t = String(x.text).replace(/¶\s*/g, "").replace(/\s+/g, " ");
      if (style === "nd") t = t.toUpperCase();                                   // « Lord » en petites capitales : LORD
      else if (style === "add" && t.trim()) t = t.replace(/^(\s*)([\s\S]*?)(\s*)$/, "$1\u0001$2\u0002$3");
      if (t) poser(Number(m[1]), t);
      return;
    }
    if (x.name === "verse") return;                                              // le numéro, écrit par le site
    const s = String((x.attrs || {}).style || "");
    for (const y of x.items || []) voir(y, s === "nd" || s === "add" ? s : style);
  };
  for (const b of blocs) {
    if (b.name === "para" && /^(s|ms|mr|r|sr|sp|cl|cp|cd|mt)\d*$/.test(String((b.attrs || {}).style || ""))) continue;   // titres et renvois
    ouvre = true;
    voir(b, "");
  }
  for (let i = 0; i < v.length; i++) v[i] = (v[i] || "").replace(/[ \t]+\n/g, "\n").replace(/ {2,}/g, " ").replace(/\s+$/, "");
  return v;
}

async function chapitre(c: string): Promise<Chapitre> {
  const g = gardes.get(c);
  if (g && Date.now() - g.quand < JOUR_MS) return g.chapitre;
  const id = await trouverNkjv();
  const r = await api(`/bibles/${id}/chapters/${c}?content-type=json&include-notes=false&include-titles=false&include-chapter-numbers=false&include-verse-numbers=true&include-verse-spans=false`);
  const versets = lireVersets((r.data || {}).content);
  if (!versets.length) throw new Refus("VIDE", 502);
  const chap = { c, versets, droits: DROITS, jeton: String((r.meta || {}).fumsToken || "") };
  if (gardes.size > 400) gardes.delete(gardes.keys().next().value as string);
  gardes.set(c, { quand: Date.now(), chapitre: chap });
  return chap;
}

Deno.serve(async (req: Request) => {
  const origine = (req.headers.get("origin") || "").replace(/\/$/, "");
  const permise = ORIGINES.includes("*") || ORIGINES.includes(origine);
  const cors: Record<string, string> = {
    "Access-Control-Allow-Origin": permise ? origine || "*" : ORIGINES[0] || "",
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
  const json = (o: unknown, statut = 200, garde = "no-store") => new Response(JSON.stringify(o), {
    status: statut, headers: { ...cors, "Content-Type": "application/json; charset=utf-8", "Cache-Control": garde },
  });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (req.method !== "GET") return json({ erreur: "METHODE" }, 405);
  if (!permise) return json({ erreur: "ORIGINE" }, 403);
  const c = String(new URL(req.url).searchParams.get("c") || "");
  const m = /^([1-3A-Z]{3})\.(\d{1,3})$/.exec(c);
  if (!m || !Object.hasOwn(CHAPITRES, m[1]) || Number(m[2]) < 1 || Number(m[2]) > CHAPITRES[m[1]]) return json({ erreur: "CHAPITRE" }, 400);
  try {
    return json(await chapitre(`${m[1]}.${Number(m[2])}`), 200, "private, max-age=604800");
  } catch (e) {
    if (e instanceof Refus) return json({ erreur: e.code }, e.statut);
    console.error("bible", e);
    return json({ erreur: "ERREUR" }, 500);
  }
});
