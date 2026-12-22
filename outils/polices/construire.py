#!/usr/bin/env python3
"""Fabrique les deux petites polices d'appoint du site, dans assets/fonts/.

    python3 outils/polices/construire.py DOSSIER_NPM

DOSSIER_NPM : un dossier où l'on a fait « npm install @fontsource/alegreya-sc ».
Il faut aussi fontTools et brotli (pip).

1. mission-chiffres-400.woff2 et -700.woff2 : un seul caractère, le zéro. Celui d'Atkinson Hyperlegible
   est barré (« 1Ø min ») ; celui-ci est le même dessin, au même encombrement, sans la barre.
   La licence de la police (SIL OFL) permet de la modifier à condition de changer son nom.
2. alegreya-sc-latin-700.woff2 : les petites capitales d'Alegreya, pour les titres des études. Seuls restent
   les minuscules, les chiffres et la ponctuation : la feuille de style met ces titres en minuscules
   (text-transform: lowercase), ce qui donne la même allure aux titres écrits EN CAPITALES et aux autres.
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

RACINE = Path(__file__).resolve().parents[2]
POLICES = RACINE / "assets" / "fonts"


def options(**k):
    o = subset.Options()
    o.flavor = "woff2"
    o.hinting = False
    o.layout_features = ["*"]
    o.name_IDs = ["*"]
    o.notdef_outline = False
    for c, v in k.items():
        setattr(o, c, v)
    return o


def renommer(police, famille, graisse, note):
    nom = police["name"]
    postscript = famille.replace(" ", "") + "-" + graisse
    for r in list(nom.names):
        if r.nameID in (1, 16):
            r.string = famille
        elif r.nameID in (2, 17):
            r.string = graisse
        elif r.nameID == 3:
            r.string = "1.0;" + postscript
        elif r.nameID == 4:
            r.string = famille + " " + graisse
        elif r.nameID == 6:
            r.string = postscript
        elif r.nameID == 0:
            r.string = r.toUnicode() + ". " + note
        elif r.nameID in (7, 8, 9, 10, 11, 12, 18, 19, 25):
            nom.removeNames(nameID=r.nameID)


def zero(source, sortie, graisse):
    police = TTFont(POLICES / source)
    sub = subset.Subsetter(options())
    sub.populate(unicodes=[0x30])
    sub.subset(police)
    gs, glyf = police.getGlyphSet(), police["glyf"]
    # trois contours : l'ovale, puis le creux coupé en deux par la barre. On rend au creux sa forme entière :
    # le quart en haut à droite existe dans le dessin d'origine, les trois autres en sont le reflet.
    dessins = {}
    for g in [x for x in police.getGlyphOrder() if x.startswith("zero")]:
        plume = DecomposingRecordingPen(gs)
        gs[g].draw(plume)
        dessins[g] = plume.value
    for g, traits in dessins.items():
        debuts = [i for i, (o, _) in enumerate(traits) if o == "moveTo"]
        ovale, haut, bas = (traits[i:j] for i, j in zip(debuts, debuts[1:] + [None]))
        (xd, y1), (x2, yh), (cx, _) = next(a for o, a in haut if o == "qCurveTo" and len(a) == 3)
        yb = bas[0][1][0][1]
        cy = (yh + yb) / 2

        def reflet(x, y, gauche, dessous):
            return (round(2 * cx - x) if gauche else x, round(2 * cy - y) if dessous else y)

        plume = TTGlyphPen(None)
        for o, a in ovale:
            getattr(plume, o)(*a)
        plume.moveTo((cx, yb))
        plume.qCurveTo(reflet(x2, yh, 0, 1), reflet(xd, y1, 0, 1), (xd, round(cy)))
        plume.qCurveTo((xd, y1), (x2, yh), (cx, yh))
        plume.qCurveTo(reflet(x2, yh, 1, 0), reflet(xd, y1, 1, 0), (round(2 * cx - xd), round(cy)))
        plume.qCurveTo(reflet(xd, y1, 1, 1), reflet(x2, yh, 1, 1), (cx, yb))
        plume.closePath()
        largeur, _ = police["hmtx"][g]
        glyf[g] = plume.glyph()
        glyf[g].recalcBounds(glyf)
        police["hmtx"][g] = (largeur, glyf[g].xMin)
    renommer(police, "Mission Chiffres", graisse, "Zero without its slash, renamed as the SIL Open Font License requires.")
    police.flavor = "woff2"
    police.save(POLICES / sortie)
    print(sortie, (POLICES / sortie).stat().st_size, "octets")


def petites_capitales(npm):
    police = TTFont(Path(npm) / "node_modules/@fontsource/alegreya-sc/files/alegreya-sc-latin-700-normal.woff2")
    garder = [ord(c) for c in " abcdefghijklmnopqrstuvwxyzàâäæçéèêëîïôöœùûüÿñáíóúãõåøß0123456789.,;:!?…'’‘\"“”«»()[]-–—/+=&%°§*#@·•×<>|\u00a0\u202f\u2011"]
    sub = subset.Subsetter(options(layout_features=["kern", "liga", "ccmp", "locl", "mark", "lnum", "pnum", "tnum"]))
    sub.populate(unicodes=garder)
    sub.subset(police)
    police.flavor = "woff2"
    sortie = POLICES / "alegreya-sc-latin-700-normal.woff2"
    police.save(sortie)
    manque = [chr(c) for c in garder if c not in police.getBestCmap()]
    print(sortie.name, sortie.stat().st_size, "octets", "sans :", manque)


zero("atkinson-hyperlegible-latin-400-normal.woff2", "mission-chiffres-400.woff2", "Regular")
zero("atkinson-hyperlegible-latin-700-normal.woff2", "mission-chiffres-700.woff2", "Bold")
if len(sys.argv) > 1:
    petites_capitales(sys.argv[1])
