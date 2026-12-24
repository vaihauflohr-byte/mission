"""Remonte les polices des PDF déjà refaits, quand le système n'a plus les mêmes.

Chaque PDF du site porte les lettres dont il se sert, aux mêmes numéros : on les réunit. Deux polices en ont besoin :
Caladea dans sa version étroite (celle du paquet Debian est plus large) et Mr Dafoe (titres manuscrits).

    python3 polices_des_pdf.py DOSSIER      -> DOSSIER/Caladea-*.ttf et DOSSIER/MrDafoe-Regular-c.ttf

Ensuite : REFONTE_CALADEA=DOSSIER, et MrDafoe-Regular-c.ttf dans REFONTE_POLICES. Les lettres qui manquent encore à Caladea
sont prises dans la version du système (même dessin, un peu plus large).
"""
import copy
import io
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import pymupdf
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

import chemins

SYSTEME = Path("/usr/share/fonts/truetype/crosextra")
UTILES = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzéèêëàâçîïôùûüœæÉÈÊËÀÂÇÎÏÔÙÛŒÆñöüäÿ"
          "0123456789.,;:!?«»“”„‘’-–—()[]&%/°§©*+=−×<>…•#@$|~{}")


def unicodes(doc, xref):
    """Numéro de lettre -> caractère, d'après la table ToUnicode du PDF."""
    _, v = doc.xref_get_key(xref, "ToUnicode")
    s = doc.xref_stream(int(v.split()[0])).decode("latin1")
    m = {}
    for bloc in re.findall(r"beginbfchar(.*?)endbfchar", s, re.S):
        for a, b in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", bloc):
            m[int(a, 16)] = int(b[:4], 16)
    for bloc in re.findall(r"beginbfrange(.*?)endbfrange", s, re.S):
        for a, z, b in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", bloc):
            for k in range(int(a, 16), int(z, 16) + 1):
                m[k] = int(b[:4], 16) + k - int(a, 16)
    return m


def reunir(nom, fichiers):
    """Police « nom » réunie à partir des PDF (la version la plus répandue, si plusieurs se côtoient)."""
    morceaux = []
    for f in fichiers:
        doc = pymupdf.open(f)
        vus = set()
        for page in doc:
            for x in page.get_fonts(full=True):
                if x[3].split("+")[-1] != nom or x[0] in vus:
                    continue
                vus.add(x[0])
                police = TTFont(io.BytesIO(doc.extract_font(x[0])[3]))
                morceaux.append((len(police.getGlyphOrder()), police, unicodes(doc, x[0])))
    if not morceaux:
        return None
    nombre = Counter(n for n, _, _ in morceaux).most_common(1)[0][0]
    morceaux = [(p, u) for n, p, u in morceaux if n == nombre]
    T = morceaux[0][0]
    ordre = T.getGlyphOrder()
    caracteres = {}
    for police, u in morceaux:
        for i, g in enumerate(police.getGlyphOrder()):
            if T["glyf"][ordre[i]].numberOfContours == 0 and police["glyf"][g].numberOfContours != 0:
                T["glyf"][ordre[i]] = copy.deepcopy(police["glyf"][g])
            if police["hmtx"][g][0] > T["hmtx"][ordre[i]][0]:
                T["hmtx"][ordre[i]] = police["hmtx"][g]
        for g, c in u.items():
            caracteres.setdefault(g, c)
    cm = {c: ordre[g] for g, c in caracteres.items()
          if g < len(ordre) and (T["glyf"][ordre[g]].numberOfContours != 0 or c in (32, 160))}
    if 160 in cm and 32 in cm:
        T["hmtx"][cm[160]] = T["hmtx"][cm[32]]
    st = CmapSubtable.newSubtable(4)
    st.platformID, st.platEncID, st.language, st.cmap = 3, 1, 0, cm
    T["cmap"] = newTable("cmap")
    T["cmap"].tableVersion, T["cmap"].tables = 0, [st]
    return T


def completer(T, systeme):
    """Ajoute à T les caractères utiles qui lui manquent, dessinés dans la police du système."""
    S = TTFont(systeme)
    cs, gs, cm = S.getBestCmap(), S.getGlyphSet(), T.getBestCmap()
    ajoutes = ""
    for c in sorted(set(UTILES)):
        if ord(c) in cm or ord(c) not in cs:
            continue
        stylo, trace = TTGlyphPen(None), DecomposingRecordingPen(gs)
        gs[cs[ord(c)]].draw(trace)
        trace.replay(stylo)
        nom = f"aj{ord(c):04X}"
        T.setGlyphOrder(T.getGlyphOrder() + [nom])
        T["glyf"].glyphs[nom] = stylo.glyph()
        T["glyf"].glyphOrder = T.getGlyphOrder()
        T["hmtx"][nom] = S["hmtx"][cs[ord(c)]]
        for st in T["cmap"].tables:
            st.cmap[ord(c)] = nom
        ajoutes += c
    T["maxp"].numGlyphs = len(T.getGlyphOrder())
    return ajoutes


if __name__ == "__main__":
    dossier = Path(sys.argv[1])
    dossier.mkdir(parents=True, exist_ok=True)
    pdf = sorted(f for s in ("prendre-vie", "vivre-avec-jesus") for f in (chemins.DOCUMENTS / s).glob("*.pdf"))
    for style in ("Regular", "Bold", "Italic"):
        T = reunir(f"Caladea {style}", pdf)
        plus = completer(T, SYSTEME / f"Caladea-{style}.ttf")
        T.save(dossier / f"Caladea-{style}.ttf")
        print(f"Caladea {style} :", len(T.getBestCmap()), "caractères, dont", len(plus), "du système :", plus)
    shutil.copy(SYSTEME / "Caladea-BoldItalic.ttf", dossier)
    T = reunir("Mr Dafoe Regular", pdf)
    T.save(dossier / "MrDafoe-Regular-c.ttf")
    print("Mr Dafoe :", "".join(chr(c) for c in sorted(T.getBestCmap())))
