# Essais de l’impression en PDF (application installée sur iPhone)

Il faut Chrome, Playwright (Python), Pillow, `qpdf` et `pdftoppm`/`pdfinfo` (poppler), et le site servi en local :
`python3 -m http.server 8765` à la racine du dépôt.

- `pdf.py [série/étude]` : l’appli iPhone simulée (`window.__sansImpression`), les trois mises en page d’une étude → PDF dans `/tmp/mission-impression`.
- `large.py [graine] [études par série]` : beaucoup d’études, deux mises en page chacune, chaque PDF contrôlé.
- `verifier.py fichier.pdf…` : le contrôle seul — mots qui se chevauchent sur une ligne (vraies largeurs des polices Liberation, sans crénage), mots hors de la page.
- `autres.py [série]` : série en livret A4 et A5, carnet, cartes d’invitation.
- `ordinateur.py` : sur ordinateur rien ne change, chaque bouton appelle `window.print()`.

Résultat attendu de `large.py` : « ECHECS : 0, ERREURS : 0, SOUCIS : 0 » (7 déc. 2026 : 234 PDF, 2 053 pages).
