# Montage de la BD de Samson

Les bandes (1000 px de large, une par chapitre) sont montées par ces scripts à partir des dessins d’origine.
Rien n’y est payant : un gros plan est un morceau de dessin agrandi sur place par un réseau libre.

**Les dessins** ne sont pas dans le dépôt (74 images, 146 Mo) : ils sont sur le PC d’Olivier, `Bureau › BD Samson › images`
(`p01-1.png` … `p16-1.png`). Les scripts les attendent dans `/root/samson/src/` ; ceux du chapitre 4 aussi dans `/root/remonte/src/`.

| Fichier | À placer dans | Rôle |
|---|---|---|
| `bd.py` | `/root/bd/` | lettrage : bulles, récitatifs, bruitages, titres (polices Comic Neue, Bangers et Bitter, licence OFL, dans `/root/bd/polices/`) |
| `agrandir.py`, `ch04.py` (nommé `monter.py`) | `/root/remonte/` | agrandissement (Real-ESRGAN « anime 6B », poids dans `modele/`, publiés sur github.com/xinntao/Real-ESRGAN) ; chapitre 4 |
| le reste | `/root/samson/` | `dessins.py` : cadres, retouches, recadrages ; `bande.py` : cases, bulles, contrôles ; `ch01.py` (chapitres 1 à 3), `ch02.py` (5 à 9), `ch03.py` (10 à 15) ; `couv.py` : couverture et page de fin ; `vignettes.py` ; `relire.py` ; `textes.py` |

`BROUILLON=1 python3 ch03.py 14` monte un chapitre en brouillon ; sans `BROUILLON`, la version nette. Chaque montage compare
ses textes, mot à mot, avec Juges 13 à 16 (`juges.json`, Segond 1910) et signale une bulle qui touche un visage, un autre texte
ou le bord. Les passages laissés de côté sont écrits dans l’appel à `controle(…)` de chaque chapitre.
