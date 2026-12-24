# Refonte des documents sur la mise en page d’origine

Ces outils posent le texte français sur les pages des documents anglais d’origine (mêmes colonnes,
images, lignes-réponses), puis publient le résultat sur le site. Les originaux anglais ne sont pas
dans le dépôt.

## Ce qu’il faut à côté du dépôt

| Variable | Contenu | Valeur par défaut |
| --- | --- | --- |
| `REFONTE_ORIGINAUX` | PDF anglais rangés par série (`quete-certitude/`, `prendre-vie/`…) | `/home/claude/mission-work/originaux/sortie/pdf` |
| `REFONTE_POLICES` | polices ci-dessous | `/home/claude/mission-work/polices/ttf` |
| `REFONTE_OCR_CACHE` | OCR des livrets numérisés de *En quête de certitude* 1 à 30 (`ocr_lot.py`) | `/home/claude/mission-work/refonte/ocr-cache` |

Python : `pymupdf`, `pikepdf`, `numpy`, `scipy`, `pillow`, `pyphen`, `fonttools` ; Tesseract pour `ocr_lot.py`.
Polices du système (paquets Debian) : `fonts-crosextra-caladea`, `fonts-liberation`, `fonts-adf-gillius`,
`fonts-ebgaramond`, `fonts-dejavu`.

Polices du dossier `REFONTE_POLICES` (toutes libres) : Source Sans 3 (Regular, Italic, Bold, BoldItalic,
Black), Mr Dafoe, DejaVu Sans (4 styles), Gillius ADF (Regular, Bold, Italic, BoldItalic, Cond, BoldCond),
Sorts Mill Goudy, EB Garamond 700 et 800, Kristi, Nothing You Could Do : en version « -c », faite par
`python3 polices.py SOURCE…` (copie sans table GSUB, que MuPDF applique mal) ; Anton et Archivo Black
telles quelles.

## Fichiers

- `natif.py` : moteur pour les PDF anglais natifs (texte sélectionnable) — unités de texte, effacement,
  pose du français, réglages par document (`decaler`, `bas`, `decoupe`, `zones`, `reglages`…).
  `python3 natif.py NOM` construit `sortie/NOM.pdf` ; `voir NOM [pages]` et `planche NOM` comparent
  l’original et le français.
- `livret.py` : livrets imposés (deux pages par feuille) remis page par page dans l’ordre de lecture.
- `sfc.py` (+ `refaire_scan.py`, `ocr.py`, `ocr_lot.py`) : *En quête de certitude* 1 à 30, livrets numérisés.
- `aligner.py` : premier brouillon d’un document (unités anglaises -> paragraphes français déjà publiés).
- `reprendre.py` (+ `corrections.py`) : *Prendre vie avec Jésus* (`pv-01` à `07`) et *Vivre avec Jésus* (`vj-01` à `15`) : reporte
  dans `textes/NOM.json` le texte du mode lecture (`outils/lecture/textes/`), traduit phrase par phrase de l’original. Chaque
  paragraphe retrouve son unité par ses mots ; les cas particuliers (paragraphe partagé entre deux pages, dernière page…) sont
  dans `corrections.py`. L’affichage met l’anglais et le français l’un sous l’autre : bon moyen de relire une leçon.
- `paragraphe.py` : récrit un seul paragraphe d’un PDF déjà refait, sans repasser par l’original.
- `coupures.py` : coupures de mots ordinaires, quand le module `pyphen` manque.
- `publier.py` : copie `sortie/` à la place des PDF du site (mêmes noms de fichiers) et met à jour
  `donnees/bibliotheque.js`, `outils/documents/resultat.json` et `liste.json` (source `refonte`).
- `textes/` : les traductions françaises de chaque document.
- `disciple.py` : *Devenir un disciple incroyable*. Rien à voir avec les autres : ici, pas de page anglaise à remplir. Les 144 PDF
  (leçons du jour, fiches du participant, guides de l’animateur, plan du cours, livre complet) sont mis en page à partir de
  `lecture/disciple-incroyable/`, dont le texte a été comparé phrase par phrase avec l’original anglais. Pour corriger une phrase :
  la changer dans chaque page de lecture où elle se trouve (guide, fiche, jour, quiz), puis
  `python3 disciple.py --publier` (ou `python3 disciple.py --publier 13- livre` : la semaine 13 et le livre complet).

## Refaire et publier un document

    cd outils/refonte
    python3 reprendre.py pv-05 --ecrire  # textes/pv-05.json, d’après le mode lecture
    python3 natif.py pv-05               # sortie/pv-05.pdf + liste des unités réduites ou serrées
    python3 natif.py planche pv-05       # vérification visuelle
    python3 publier.py pv 5              # sur le site (séries : sfc, pv, vj) ; puis ?v= de bibliotheque.js et CACHE de sw.js

## Le français prend plus de place que l’anglais

Réglages du document (champ `reglages` de `textes/NOM.json`), pour garder tout le texte sans le condenser :

- `echelle_corps` (0,955) : le texte courant un peu plus petit, le même dans toute la leçon ;
- `repartir` : dans chaque colonne, les paragraphes glissent dans la place libre entre les lignes-réponses, et un titre trop
  long passe sur deux lignes ;
- `ecart_min` (6) : l’espace gardé entre deux paragraphes ; un paragraphe qui déborde se réduit de quelques pour cent.

`REFONTE_CALADEA` : dossier de la police Caladea (par défaut celle du système). Les PDF publiés portent une version plus étroite
que celle du paquet Debian : `python3 polices_des_pdf.py DOSSIER` la remonte, avec Mr Dafoe (titres), en réunissant les lettres
embarquées dans les PDF du site.
