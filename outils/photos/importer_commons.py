"""Met en place de vraies photos de Wikimedia Commons à la place d’images peintes.

    python3 outils/photos/importer_commons.py mission-photos-commons.json

Le fichier (fait dans le navigateur : photos choisies sur Commons, recadrées en 800 × 600 pour les études et
720 × 1280 pour les shorts) contient {"images": {nom: webp en base64}, "credits": [{noms, titre, page, auteur,
licence, licenceUrl}]}. Les images vont dans assets/images/ ; auteurs et licences dans outils/photos/photos.json
(liste « commons ») et dans credits.html, que le pied de page du site indique. Les shorts concernés quittent
outils/shorts/images.json (ce ne sont plus des images générées)."""
import base64, html, json, re, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
d = json.load(open(sys.argv[1], encoding="utf-8"))
d.setdefault("images", {})
for c in d["credits"]:  # images déjà en place (versées par le navigateur) : seuls les crédits arrivent
    for nom in c["noms"]:
        assert (RACINE / "assets/images" / f"{nom}.webp").exists(), nom
placees = [n for c in d["credits"] for n in c["noms"]]
for nom, b in d["images"].items():
    assert re.fullmatch(r"(shorts/)?[A-Za-z0-9-]+", nom), nom
    f = RACINE / "assets/images" / f"{nom}.webp"
    donnees = base64.b64decode(b)
    assert donnees[:4] == b"RIFF" and donnees[8:12] == b"WEBP", nom
    f.write_bytes(donnees)
p = RACINE / "outils/photos/photos.json"
photos = json.load(open(p, encoding="utf-8"))
anciens = {c["titre"]: c for c in photos.get("commons", [])}
# une image qui change de photo quitte le crédit de l’ancienne (sinon cinq photos étaient créditées deux fois)
for titre, noms in [(c["titre"], set(c["noms"])) for c in d["credits"]]:
    for autre in [k for k in anciens if k != titre]:
        anciens[autre]["noms"] = [n for n in anciens[autre]["noms"] if n not in noms]
        if not anciens[autre]["noms"]:
            del anciens[autre]
for c in d["credits"]:
    c = {k: c[k] for k in ("noms", "titre", "page", "auteur", "licence", "licenceUrl")}
    if c["titre"] in anciens:  # la même photo sert à d’autres images : on garde tous les noms
        c["noms"] = sorted(set(anciens[c["titre"]]["noms"]) | set(c["noms"]))
    anciens[c["titre"]] = c
photos["commons"] = sorted(anciens.values(), key=lambda c: c["noms"][0])
p.write_text(json.dumps(photos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
p = RACINE / "outils/shorts/images.json"
gen = json.load(open(p, encoding="utf-8"))
for nom in placees:
    if nom.startswith("shorts/"):
        gen.pop(nom[7:], None)
p.write_text(json.dumps(gen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
e = html.escape


def auteur(a):
    """« Unknown authorUnknown author », ou le style de la page ramassé avec le nom : Commons les donne ainsi"""
    a = (a or "").strip()
    assert "mw-parser" not in a and "{" not in a, f"auteur à écrire à la main dans photos.json : {a}"
    return "auteur inconnu" if re.fullmatch(r"(Unknown author)*", a) else re.sub(r"^Anonymous(Unknown author)?$", "anonyme", a)


def licence(l):
    return "domaine public" if l == "Public domain" else l


lignes = "\n".join(
    f'<li><a href="{e(c["page"])}">{e(c["titre"].replace("File:", ""))}</a>, {e(auteur(c["auteur"]))}, '
    + (f'<a href="{e(c["licenceUrl"])}">{e(licence(c["licence"]))}</a>' if c.get("licenceUrl") else e(licence(c["licence"]))) + "</li>"
    for c in photos["commons"])
(RACINE / "credits.html").write_text(f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Crédits des photos — Mission</title>
<style>body{{font:1rem/1.5 system-ui,sans-serif;max-width:44rem;margin:2rem auto;padding:0 1rem;color:#1E3D3A}}a{{color:#2F6B5E}}li{{margin:.4rem 0}}</style></head>
<body><p><a href="./">← Mission</a></p><h1>Crédits des photos</h1>
<p>Photos de Wikimedia Commons, recadrées pour le site. Chacune reste sous la licence indiquée.</p>
<ul>
{lignes}
</ul></body></html>
""", encoding="utf-8")
print(len(placees), "images,", len(photos["commons"]), "photos créditées")
