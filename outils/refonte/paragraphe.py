"""Récrit un seul paragraphe d'un PDF déjà refait (même police, même corps, même place), sans repasser par l'original :

    python3 paragraphe.py entree.pdf sortie.pdf PAGE "début du paragraphe" texte.html
"""
import sys, pymupdf
import natif
from typo import fr, refs, cesure


def recrire(d, n, debut, html, fam='gill'):
    p = d[n - 1]
    B = [b for b in p.get_text('dict')['blocks'] if b.get('lines') and ''.join(s['text'] for s in b['lines'][0]['spans']).strip().startswith(debut)]
    assert len(B) == 1, len(B)
    L = B[0]['lines']; s = L[0]['spans'][0]
    x0 = min(l['bbox'][0] for l in L); x1 = max(l['bbox'][2] for l in L)
    il = (L[-1]['bbox'][1] - L[0]['bbox'][1]) / (len(L) - 1)
    ind = L[0]['bbox'][0] - x0
    for l in L:
        r = pymupdf.Rect(l['bbox']); p.add_redact_annot(pymupdf.Rect(r.x0 - .3, r.y0 + 1, r.x1 + .3, r.y1 - 1), fill=False)
    p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    arch = natif.archive()
    dec = natif.decalage_base(fam, '', round(s['size'], 2), round(il, 2), arch)
    rect = pymupdf.Rect(x0, s['origin'][1] - dec, x1 + 1.5, L[-1]['bbox'][3] + 3)
    css = natif.CSS_POLICES + f"* {{font-family: {fam}; font-size: {s['size']:.2f}pt; line-height: {il:.2f}pt; margin: 0; padding: 0; color: #{s['color']:06x};}} body {{text-indent: {ind:.1f}pt;}}"
    reste, ech = p.insert_htmlbox(rect, cesure(refs(fr(html))), css=css, archive=arch, scale_low=0.9)
    print(n, debut[:30], 'reste', round(reste, 1), 'échelle', round(ech, 3))


if __name__ == '__main__':
    entree, sortie, page, debut, texte = sys.argv[1:6]
    doc = pymupdf.open(entree)
    recrire(doc, int(page), debut, open(texte, encoding='utf-8').read().strip())
    doc.subset_fonts()
    doc.save(sortie, garbage=4, deflate=True)
