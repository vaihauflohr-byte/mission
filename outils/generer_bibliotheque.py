"""Construit donnees/bibliotheque.js à partir de l'inventaire du dossier Drive
« Eglise / Etude petit groupe ».

Usage : python3 outils/generer_bibliotheque.py inventaire.json [--seulement SÉRIE…]

--seulement : ne reconstruit que ces séries (inventaire limité à leurs dossiers) et garde
les autres telles qu’elles sont dans donnees/bibliotheque.js et outils/documents/liste.json.

inventaire.json : dictionnaire {id: fichier} tel que renvoyé par l'API Drive
(champs id, title, mimeType, parentId). Chaque série du site correspond à un
dossier Drive (SERIES ci-dessous) ; les sous-dossiers sont parcourus.
"""
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

NIVEAUX = [
    {
        "id": "connaitre",
        "num": 1,
        "verbe": "Rencontrer",
        "titre": "Rencontrer Jésus-Christ",
        "texte": "Pour découvrir la Bible et Jésus.",
        "invite": "Convient à des invités.",
    },
    {
        "id": "grandir",
        "num": 2,
        "verbe": "Grandir",
        "titre": "Grandir en Jésus-Christ",
        "texte": "Pour approfondir la foi : la vie avec Jésus, le sanctuaire, les prophéties.",
        "invite": "Convient aussi à des invités.",
    },
    {
        "id": "murir",
        "num": 3,
        "verbe": "Mûrir",
        "titre": "Mûrir en Jésus-Christ",
        "texte": "Pour la vie chrétienne de chaque jour : excellence, couple, enfants, pureté, doctrine.",
    },
    {
        "id": "disciple",
        "num": 3,
        "verbe": "Devenir disciple",
        "titre": "Devenir un disciple du Christ",
        "texte": "Le parcours FAST et la formation « Devenir un disciple incroyable » : apprendre l’Écriture par cœur, "
                 "vivre en disciple, gagner des âmes et former d’autres disciples.",
        "parallele": "En parallèle de l’étape 3",
    },
]

# Une entrée par série : dossier Drive, niveau, titre affiché, présentation.
SERIES = [
    # Connaître
    ("connaitre", "fiabilite-bible", "1g0Yp_7Xc-khemL90fz1kvQPprEjxZRjW", "Fiabilité de la Bible",
     "Pourquoi peut-on faire confiance à la Bible ? Une étude pour commencer."),
    ("connaitre", "prendre-vie", "1kpDORy1UeaUvHsgIF5KLhq-bJt7UFoBF", "Prendre vie avec Jésus",
     "Les premiers pas avec Jésus : la tentation, l’étude de la Bible, la prière, l’obéissance, la communion fraternelle."),
    ("connaitre", "vers-jesus", "1Okjg9du2O2E66o_4RW6QBKkrbesu1T2v", "Vers Jésus",
     "Fiches d’étude pour lire le livre Vers Jésus."),
    ("connaitre", "quete-certitude", "12URWhX0ZaE5mIjQQN3V7oKJ3RPxcpIu2", "En quête de certitude",
     "30 études sur les grandes questions : la Bible, les prophéties, le retour du Christ, la mort, le jugement, l’Église. Six études complémentaires en plus."),
    ("connaitre", "explorateur", "12QzizinAah_SguLWZ_LT7Xcu4dALKZ0B", "Classe Explorateur",
     "18 études sur les bases de la foi, de la Bible jusqu’au baptême."),
    # Grandir
    ("grandir", "vivre-avec-jesus", "1_7vAlyGMjeBn3nFKpn674Lb_8UONxHoC", "Vivre avec Jésus",
     "15 études : le retour de Jésus, la mort, le baptême, le sabbat, le temps, les biens et le corps confiés au Seigneur."),
    ("grandir", "rencontre-avec-jesus", "1v69bBz7RBdYJmrTbaFDOmH6cpcusykQD", "Rencontre avec Jésus",
     "30 rencontres de Jésus dans les Évangiles, du lépreux à Pierre au bord de la mer de Tibériade."),
    ("grandir", "cep-sarment", "1BPY3p971IPJ9xsx9G0pH0Dv_pM0FzcQN", "Le cep et le sarment",
     "10 études sur Jean 15 : demeurer en Christ, porter du fruit, refléter son amour."),
    ("grandir", "daniel", "1tq4cWC0nn6A7qYtZqdyrPleTqLyzEhHq", "Daniel verset par verset",
     "Les clés du royaume : le livre de Daniel, chapitre après chapitre."),
    ("grandir", "sanctuaire", "1IdaXfxs0ztdqZxNFzdeHs5Fh6oQJjm1x", "Le sanctuaire, le plan céleste",
     "12 études, de l’autel des holocaustes à Jésus, notre souverain sacrificateur."),
    ("grandir", "decouvrir", "1eHc4kEWUbZu0rzhq-hErlVOzDWyOGodZ", "Classe Découvreur",
     "Ressource pour l’enseignement, en trois séries : le sanctuaire, le message des trois anges et la justice par la foi."),
    ("grandir", "secrets-prophetie", "1GI-AI6hrKS-5WmSsHYYiBf8r0et7nsM8", "Les secrets de la prophétie",
     "Présentations à projeter sur les prophéties de Daniel et de l’Apocalypse."),
    ("grandir", "sept-eglises", "1QiKRIZOr90H3Zd8oym8oXHVgWoXe3sNu", "Les sept Églises de l’Apocalypse",
     "Un séminaire sur Apocalypse 1 à 3 : Jésus au milieu des chandeliers, puis ses lettres aux Églises, une par séance "
     "(celle de Sardes manque dans le document d’origine)."),
    ("grandir", "historacles", "1b5VCs1iSfJ9z9Em7OUB-b0llE4QZl79e", "Historacles et Prophétie",
     "24 études : chaque leçon part d’une histoire de la Bible pour ouvrir une vérité, de Daniel 2 au retour de Jésus. "
     "Remises par le pasteur Jérémie Allamelou aux conférences bibliques de Mataiea, avec son étude sur les sept derniers fléaux."),
    # Mûrir
    ("murir", "excellence", "1TN40N-S-d4xYHz-dO7SXDmXI1Y3box0g", "L’excellence dans la vie",
     "7 études : le besoin, la clé, les objectifs, les étapes et le chemin de l’excellence, jusque dans les relations."),
    ("murir", "frequentations", "1l0vy8Qipo-RE31ZOvoiODAzVsK6bW4F7", "Fréquentations et relations",
     "9 études pour les jeunes et les couples : trouver l’âme sœur, bien choisir son conjoint, rester pur."),
    ("murir", "enfants", "19209wGsV-ki3RVmEP8Grz1pM36s-fif0", "Élever ses enfants dans la foi",
     "12 études pour les parents : amour et confiance, discipline, culte de famille, sabbat, éducation."),
    ("murir", "homme-de-dieu", "1J1O_fQifhxs239hyQiE2_NgnNvYb5no_", "Être un homme de Dieu",
     "5 études pour les hommes : le but du mariage, l’autorité, le prêtre du foyer."),
    ("murir", "convoitise", "1zIm3_5JR6fk00aMXs_RF3hF9-nU6W7_C", "Vaincre la convoitise",
     "Rançon et réconciliation : 7 études, du sanctuaire à la maîtrise de soi."),
    ("murir", "trinite", "1XaIjFEQc_GomQJP1C5T72zEcpiEB4XU-", "La Trinité et la Divinité",
     "Études bibliques et articles sur la Divinité et le Saint-Esprit."),
    # Devenir disciple (en parallèle de Mûrir) : le parcours FAST, dans son ordre, puis les ressources des leaders
    # (dossiers Drive dans « 9 - FAST - Mémorisation de l’Écriture », étape 2)
    ("disciple", "fast-kit-de-survie", "1lUAFNBGzIzjSr1up8w-JzLP-IHlr94H-", "FAST : Kit de survie",
     "5 études pour bien commencer : la grâce, regarder à Jésus, vaincre la tentation, connaître la volonté de Dieu, "
     "la communion fraternelle. Un verset à apprendre par cœur chaque semaine."),
    ("disciple", "fast-formation-de-base", "1nbbygdD7LUiPVC3mW2mHbSNwlqwaUb6B", "FAST : Formation de base",
     "9 études pour vivre en disciple : l’engagement, la veille du matin, les promesses de Dieu, l’épée de l’Esprit, "
     "le témoignage, les équipes de croyants, la multiplication."),
    ("disciple", "fast-tactiques-d-equipe", "1DVFtBttV7gx4Y8O7BF5d-kx8r7bh4V8q", "FAST : Tactiques d’équipe",
     "9 études pour lancer un groupe qui forme des disciples et gagne des âmes : la stratégie, la Parole de vie, "
     "le lancement, l’appel au leadership, la vision du monde."),
    ("disciple", "fast-cles-de-reveil", "1F5pumNjCkupKh-Pp7OSaYd6upSI3LrtG", "FAST : Clés de réveil",
     "9 études sur le réveil, de l’embrasement spirituel à une course enflammée."),
    ("disciple", "fast-leaders", "1al__n4k2awCXC1XS0JNBAcNwWs6pEoCT", "FAST : pour les leaders",
     "Le manuel du leader pour diriger les cours FAST, et La formule explosive : former les membres pour le ministère."),
    # « Amazing Disciples » (Amazing Facts, édition de l’enseignant), traduit et vérifié sur l’original anglais
    # (dossier Drive « 11 - Devenir un disciple incroyable » de l’étape 2)
    ("disciple", "disciple-incroyable", "1EA7SD4uvpjU8p7n2tQ40SS11hRuNHtye", "Devenir un disciple incroyable",
     "13 semaines de formation d’Amazing Facts pour gagner des âmes et former des disciples : la commission divine, "
     "la méthode du Christ, l’amitié, les études bibliques, les objections, les décisions, les nouveaux croyants. "
     "Chaque semaine : une leçon par jour, le quiz de la semaine et le guide de l’animateur."),
]

# Séries dont chaque étude (une semaine) se lit aussi jour par jour. Fichiers du sous-dossier « Leçons du jour » :
# « NN - Introduction », « NN - Jour K - Titre du jour », « NN - Quiz de la semaine », rattachés à l’étude NN
# (champ « jours » du catalogue). Un « : » ou un « ? » ne peut pas figurer dans un nom de fichier (Windows) :
# « Phase un - se lier… » devient « Phase un : se lier… » ; les « ? » sont rendus par TITRES.
JOUR_PAR_JOUR = {"disciple-incroyable"}

# Un long PDF du Drive découpé en plusieurs études : par série, titre de l’étude du Drive → le titre répété qui
# ouvre chaque partie dans le PDF (« repere ») et, dans l’ordre, le numéro et le titre de chaque partie.
# `outils/documents/importer.py` coupe le PDF à l’endroit exact de ce titre, même au milieu d’une page (champ
# « coupe » de liste.json). Les sept Églises : un séminaire en séances ; la sixième (Sardes) manque dans la source.
DECOUPES = {
    "sept-eglises": {
        "Les secrets de l’espérance : les sept Églises": {
            "repere": "LES SECRETS DE L’ESPÉRANCE",
            "parties": [
                ("1", "Jésus au milieu des chandeliers"),
                ("2", "Éphèse : l’Église qui a perdu son premier amour"),
                ("3", "Smyrne : l’Église persécutée"),
                ("4", "Pergame : l’Église tolérante"),
                ("5", "Thyatire : l’Église compromise"),
                ("7", "Philadelphie : l’Église missionnaire"),
                ("8", "Laodicée : l’Église arrogante"),
            ],
        },
    },
}
RE_PARTIE = re.compile(r"^(Introduction|Jour (\d)|Quiz de la semaine)(?: - (.+))?$")

# Études numérotées par une lettre (« A - … ») : titre du groupe affiché après les études de la série.
GROUPES_COMPLEMENTAIRES = {
    "quete-certitude": "Études complémentaires",
    "historacles": "Étude complémentaire du pasteur Jérémie Allamelou",
}

# Sujet de chaque étude, affiché sous son titre quand le titre seul ne dit pas de quoi elle parle
# (titres tirés d’une histoire). Clé : numéro de l’étude. Le sujet compte aussi pour la recherche.
SUJETS = {
    "historacles": {
        "1": "Daniel 2 : la statue et les empires du monde",
        "2": "La Bible et comment l’étudier",
        "3": "Le retour de Jésus",
        "4": "Satan et l’origine du mal",
        "5": "Le salut et la nouvelle naissance",
        "6": "La loi de Dieu, la grâce et les deux alliances",
        "7": "Le sabbat, septième jour de la semaine",
        "8": "Le ciel et la nouvelle terre",
        "9": "L’état des morts et le spiritisme",
        "10": "L’enfer et la fin des méchants",
        "11": "Le baptême par immersion",
        "12": "Les mille ans (le millénium)",
        "13": "La bête d’Apocalypse 13 et le nombre 666",
        "14": "Le sceau de Dieu, la marque de la bête et le sabbat",
        "15": "Le sanctuaire et le jour des expiations",
        "16": "Les 2300 jours et le jugement (Daniel 8 et 9)",
        "17": "La vraie Église de la fin des temps (Apocalypse 12)",
        "18": "La dîme et les offrandes",
        "19": "Babylone (Apocalypse 17) et les États-Unis dans la prophétie",
        "20": "La santé : aliments purs et impurs, alcool",
        "21": "Le mode de vie chrétien : tenue, bijoux, musique, loisirs",
        "22": "Le don de prophétie et comment éprouver un prophète",
        "23": "Le Saint-Esprit, ses dons et le parler en langues",
        "24": "Obéir à Dieu plutôt qu’à la foule",
        "A": "Apocalypse 15 et 16, fléau par fléau",
    },
}

# Précision affichée après le titre de la série dans le sommaire de l’accueil.
NOTES = {
    "excellence": "surtout pour les jeunes adultes",
}

# Résumé d’une ligne de chaque étude, montré sous son titre dans la page de la série
# (écrit d’après le texte de l’étude). Clé : identifiant de la série, puis titre de l’étude.
RESUMES_ETUDES = json.loads((Path(__file__).resolve().parent / "resumes_etudes.json").read_text(encoding="utf-8"))

# Résumé d’une ligne de chaque série, montré sur sa carte à l’accueil.
RESUMES = {
    "fiabilite-bible": "Pourquoi faire confiance à la Bible ? Une étude pour commencer.",
    "prendre-vie": "Les premiers pas avec Jésus : la prière, la Bible, la tentation, l’obéissance.",
    "vers-jesus": "Le livre Vers Jésus, à lire avec des fiches d’étude.",
    "quete-certitude": "Les grandes questions : la Bible, l’avenir, la mort, le jugement, l’Église.",
    "explorateur": "Les bases de la foi, de la Bible jusqu’au baptême.",
    "vivre-avec-jesus": "Le retour de Jésus, la mort, le baptême, le sabbat, une vie confiée au Seigneur.",
    "rencontre-avec-jesus": "Ceux que Jésus a rencontrés dans les Évangiles, de Nicodème à Zachée.",
    "cep-sarment": "Jean 15 : demeurer en Christ et porter du fruit.",
    "daniel": "Le livre de Daniel, chapitre après chapitre.",
    "sanctuaire": "Le sanctuaire, de l’autel à Jésus, notre souverain sacrificateur.",
    "decouvrir": "Le sanctuaire, le message des trois anges et la justice par la foi.",
    "secrets-prophetie": "Les prophéties de Daniel et de l’Apocalypse, en présentations à projeter.",
    "sept-eglises": "Les lettres aux sept Églises, Apocalypse 2 et 3.",
    "historacles": "Une histoire de la Bible ouvre chaque vérité, de Daniel 2 au retour de Jésus.",
    "excellence": "Viser l’excellence avec Dieu, jusque dans ses relations.",
    "frequentations": "Bien choisir son conjoint et rester pur : pour les jeunes et les couples.",
    "enfants": "Pour les parents : amour, discipline, culte de famille, sabbat.",
    "homme-de-dieu": "Pour les hommes : le mariage, l’autorité, le prêtre du foyer.",
    "convoitise": "Vaincre la convoitise : le sanctuaire et la maîtrise de soi.",
    "trinite": "Le Père, le Fils et le Saint-Esprit : études bibliques et articles.",
    "fast-kit-de-survie": "Bien commencer : la grâce, la tentation, la volonté de Dieu.",
    "fast-formation-de-base": "Vivre en disciple : la veille du matin, la Parole, le témoignage.",
    "fast-tactiques-d-equipe": "Lancer un groupe qui forme des disciples et gagne des âmes.",
    "fast-cles-de-reveil": "Le réveil, de l’embrasement spirituel à une course enflammée.",
    "fast-leaders": "Le manuel pour diriger les cours FAST et former les membres.",
    "disciple-incroyable": "Gagner des âmes et former des disciples avec la méthode du Christ.",
}

# Fichiers laissés hors du site (doublons, documents propres à un autre pays, livres publiés).
EXCLURE = [
    "Source chinoise",
    "PolyU",
    "Se préparer à la vie professionnelle",
    "Se préparer à un mariage heureux",
    "Le sanctuaire expliqué simplement",
]

# Variantes reconnues en fin de nom de fichier, de la plus longue à la plus courte.
VARIANTES = [
    ("Avec réponses - Version 2", "Avec les réponses (version 2)", "animateur"),
    ("Fiche du participant", "Fiche du participant", "participant"),
    ("Guide de l’animateur", "Guide de l’animateur", "animateur"),
    ("Avec réponses", "Avec les réponses", "animateur"),
    ("Notes de la présentation", "Notes de présentation", "animateur"),
]

# Documents de la série plutôt que leçons.
RESSOURCES = {
    "Plan du cours": "Plan du cours",
    "Couverture et consignes": "Couverture et consignes",
    "Coordonnées des participants": "Feuille des coordonnées des participants",
    "Brochure": "Brochure de présentation",
    "Révision du cours": "Révision du cours",
    "Révision - Élever ses enfants dans la foi": "Révision du cours",
    "Élever les enfants de Dieu - Plan du cours": "Plan du cours",
    "Planification selon Stephen Covey": "Tableau de planification (Stephen Covey)",
    "Ressources pour l’animateur": "Ressource pour l’enseignement",
    "Couverture du livret": "Couverture du livret",
    "Les illustrations": "Les illustrations du cours",
    "Les 10 clés de mémorisation": "Les 10 clés de mémorisation",
    "Livre complet": "Le livre complet",
}

# Une ressource dont le titre a changé garde le nom de son fichier (les réponses et les liens partagés en dépendent).
NOMS = {"Ressource pour l’enseignement": "Ressources pour l’animateur"}

# Titres corrigés à la main (points d’interrogation perdus dans les noms de fichiers, auteurs…).
TITRES = {
    "Un Dieu bon, un monde mauvais pourquoi": "Un Dieu bon, un monde mauvais : pourquoi ?",
    "Rendez-vous avec le destin le jugement": "Rendez-vous avec le destin : le jugement",
    "Pourquoi la criminalité, la violence et l’immoralité augmentent-elles": "Pourquoi la criminalité, la violence et l’immoralité augmentent-elles ?",
    "Notre plus grand besoin un nouveau mode de vie": "Notre plus grand besoin : un nouveau mode de vie",
    "Qui est Jésus": "Qui est Jésus ?",
    "Qu’est-ce que la foi": "Qu’est-ce que la foi ?",
    "Pourquoi sommes-nous ici": "Pourquoi sommes-nous ici ?",
    "Pourquoi tant d’églises": "Pourquoi tant d’Églises ?",
    "Le baptême est-il nécessaire": "Le baptême est-il nécessaire ?",
    "Où êtes-vous après la mort": "Où êtes-vous après la mort ?",
    "Pourquoi tant de chrétiens célèbrent-ils le dimanche": "Pourquoi tant de chrétiens célèbrent-ils le dimanche ?",
    "Qui dominera le monde": "Qui dominera le monde ?",
    "Comment le monde finira-t-il": "Comment le monde finira-t-il ?",
    "Dieu se soucie-t-il de nous": "Dieu se soucie-t-il de nous ?",
    "Où se trouve l’enfer": "Où se trouve l’enfer ?",
    "Qui est l’Antichrist - 1re partie": "Qui est l’Antichrist ? (1re partie)",
    "Qui est l’Antichrist - 2e partie": "Qui est l’Antichrist ? (2e partie)",
    "Face au monde - Première partie": "Face au monde (1re partie)",
    "Face au monde - Deuxième partie": "Face au monde (2e partie)",
    "Le lieu saint — première partie": "Le lieu saint (1re partie)",
    "Le lieu saint — deuxième partie": "Le lieu saint (2e partie)",
    "Le jour des Expiations — le remède au péché": "Le jour des Expiations : le remède au péché",
    "Si je tombe - Quand le sanctuaire pourra-t-il fermer": "Si je tombe : quand le sanctuaire pourra-t-il fermer ?",
    "Résoudre le grand problème - Quelle est votre valeur": "Résoudre le grand problème : quelle est votre valeur ?",
    "Raoul Dederen - Réflexion sur la doctrine de la Trinité": "Réflexion sur la doctrine de la Trinité (Raoul Dederen)",
    "Pfandl - Les pionniers adventistes et la doctrine de la Trinité": "Les pionniers adventistes et la doctrine de la Trinité (Gerhard Pfandl)",
    "Amazing Facts - Le parler en langues": "Le parler en langues (Amazing Facts)",
    "Les pionniers adventistes et la Trinité - Français": "Les pionniers adventistes et la Trinité (présentation)",
    "Esprit de prophétie - Le Saint-Esprit et son œuvre - Torres": "Esprit de prophétie : le Saint-Esprit et son œuvre (Torres)",
    "Défendre la Divinité - Vance Ferrell": "Défendre la Divinité (Vance Ferrell)",
    "Fiabilité de la Bible": "Fiabilité de la Bible",
    "M’entendez-vous maintenant": "M’entendez-vous maintenant ?",
    "Est-ce maintenant le moment": "Est-ce maintenant le moment ?",
    "Vers Jésus - Fiches d’étude": "Vers Jésus : fiches d’étude",
    "Les secrets de l’espérance - Les sept Églises": "Les secrets de l’espérance : les sept Églises",
}

# Études refaites sur la mise en page de l’original anglais (source « refonte » dans
# outils/documents/resultat.json) : le titre affiché est celui de la nouvelle couverture.
# Clé : chemin du document sur le site, qui ne change pas (liens déjà partagés).
TITRES_REFAITS = {
    "quete-certitude/02-notre-epoque-a-la-lumiere-des-propheties-bibliques": "Notre époque et la prophétie biblique",
    "quete-certitude/03-un-monde-en-plein-bouleversement": "Un monde dans la tourmente",
    "quete-certitude/07-un-dieu-bon-un-monde-mauvais-pourquoi": "Dieu bon, monde mauvais : pourquoi ?",
    "quete-certitude/08-le-message-le-plus-passionnant-de-l-apocalypse": "Le message palpitant de l’Apocalypse",
    "quete-certitude/09-la-prophetie-biblique-la-plus-longue-et-la-plus-etonnante": "La plus longue et la plus étonnante prophétie",
    "quete-certitude/11-pourquoi-la-criminalite-la-violence-et-l-immoralite": "Crime, violence, immoralité : pourquoi ?",
    "quete-certitude/13-la-constitution-du-ciel-modifiee": "Atteinte à la constitution du ciel",
    "quete-certitude/14-cinq-moyens-de-reconnaitre-les-sectes-modernes": "Cinq signes pour reconnaître une secte",
    "quete-certitude/15-notre-plus-grand-besoin-un-nouveau-mode-de-vie": "Notre plus grand besoin : un mode de vie nouveau",
    "quete-certitude/17-l-amour-de-dieu-dans-les-feux-de-l-enfer": "L’amour de Dieu et le feu de l’enfer",
    "quete-certitude/18-comment-enterrer-definitivement-le-passe": "Comment enterrer vraiment le passé",
    "quete-certitude/20-grandir-dans-la-vie-chretienne": "Grandir comme chrétien",
    "quete-certitude/22-prophetes-et-propheties-visions-et-reves": "Prophètes et prophétie, visions et songes",
    "quete-certitude/23-le-mystere-de-la-babylone-spirituelle-devoile": "Le mystère de la Babylone spirituelle",
    "quete-certitude/26-la-marque-de-la-bete-et-le-nombre-mysterieux-666": "La marque de la bête et le mystère du nombre 666",
    "quete-certitude/28-harmaguedon-et-les-sept-derniers-fleaux": "Armageddon et les sept derniers fléaux",
    "quete-certitude/29-l-apocalypse-annonce-mille-ans-de-tenebres-sur-le-monde": "L’Apocalypse annonce mille ans de ténèbres",
    "quete-certitude/30-le-denouement-glorieux-de-l-apocalypse": "L’apothéose de l’Apocalypse",
}

FORMATS = {
    "application/pdf": "PDF",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "Word",
    "application/msword": "Word",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "PowerPoint",
    "application/vnd.ms-powerpoint": "PowerPoint",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "Excel",
    "application/vnd.ms-excel": "Excel",
    "application/vnd.google-apps.document": "Google Docs",
    "application/vnd.google-apps.presentation": "Google Slides",
}


def sans_ext(nom):
    return re.sub(r"\.(pdf|docx?|pptx?|xlsx?|png|jpe?g)$", "", nom, flags=re.I).strip()


def joli(titre):
    """Titre affiché : correction manuelle, sinon « A - b » devient « A : b »."""
    titre = re.sub(r"\s+", " ", titre.replace("'", "’")).strip()
    if titre in TITRES:
        return TITRES[titre]
    if " - " in titre:
        tete, reste = titre.split(" - ", 1)
        reste = reste.replace(" - ", ", ")
        if reste[:1].isupper() and not reste.split(" ")[0].isupper():
            mot = reste.split(" ")[0]
            # garde la majuscule des noms propres courants
            if mot not in {"Jésus", "Dieu", "Christ", "Daniel", "Pierre", "Simon", "Pilate", "Esprit", "Écritures"}:
                reste = reste[0].lower() + reste[1:]
        return f"{tete} : {reste}"
    return titre


def cle_tri(num):
    m = re.match(r"(\d+)([A-Z]?)$", num)
    if m:
        return (0, int(m.group(1)), m.group(2))
    return (1, 0, num)


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def slug(s, longueur=60):
    s = sans_accents(s).replace("œ", "oe").replace("æ", "ae")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > longueur:
        s = s[:longueur].rsplit("-", 1)[0]
    return s


# suffixe du fichier PDF quand une étude a plusieurs documents
SUFFIXES = {
    "Fiche du participant": "participant",
    "Guide de l’animateur": "animateur",
    "Avec les réponses": "reponses",
    "Avec les réponses (version 2)": "reponses-2",
    "Notes de présentation": "notes",
    "Présentation": "presentation",
    "Étude": "etude",
    "1re partie": "partie-1",
    "2e partie": "partie-2",
}

DOSSIER_DOCS = Path(__file__).resolve().parent / "documents"
DEPOT = "vaihauflohr-byte/mission"
VERSION_ORIGINAUX = "powerpoint"  # publication GitHub qui garde les PowerPoint d’origine


def chemins(series):
    """Nom de fichier de chaque document sur le site : documents/<série>/<nom>.pdf.

    Renvoie la liste des documents à importer (outils/documents/liste.json)."""
    liste, pris = [], set()

    def unique(chemin):
        base, n = chemin, 2
        while chemin in pris:
            chemin = f"{base}-{n}"
            n += 1
        pris.add(chemin)
        return chemin

    for se in series:
        for i, le in enumerate(se["lecons"], 1):
            num = le["num"] if se["id"] != "daniel" else None
            tete = f"{int(num):02d}" if num and num.isdigit() else (num.lower() if num else f"{i:02d}")
            for d in le["docs"]:
                nom = f"{tete}-{slug(le['titre'])}"
                if len(le["docs"]) > 1:
                    nom += "-" + SUFFIXES.get(d["libelle"], slug(d["libelle"]))
                d["_chemin"] = unique(f"{se['id']}/{nom}")
                titre = le["titre"] if len(le["docs"]) == 1 else f"{le['titre']} — {d['libelle']}"
                liste.append((d, titre, se))
            for j in le.get("jours", []):  # leçons du jour : documents/<série>/01-jour-1-le-dernier-message.pdf
                nom = f"{tete}-{slug(j['nom'])}" + (f"-{slug(j['titre'])}" if j.get("titre") else "")
                titre = f"{le['titre']} — {j['nom']}" + (f" : {j['titre']}" if j.get("titre") else "")
                for d in j["docs"]:
                    d["_chemin"] = unique(f"{se['id']}/{nom}")
                    liste.append((d, titre, se))
        for d in se["ressources"]:
            d["_chemin"] = unique(f"{se['id']}/{slug(NOMS.get(d['titre'], d['titre']))}")
            liste.append((d, d["titre"], se))
    sortie = []
    for d, titre, se in liste:
        e = {"id": d["id"], "source": d["format"], "chemin": d["_chemin"], "titre": titre,
             "sujet": f"{se['titre']} — Mission, études bibliques pour les petits groupes"}
        if d["format"] == "PowerPoint":
            e["original"] = d["_chemin"].replace("/", "-") + ".pptx"
        elif d["format"] == "Excel":
            e["original"] = d["_chemin"] + ".xlsx"
        if d.get("_coupe"):
            e["coupe"] = d["_coupe"]
        sortie.append(e)
    return sortie


def tous_les_docs(se):
    """Documents d’une série : ceux des études, de leurs leçons du jour, puis les ressources."""
    return ([d for le in se["lecons"] for d in le["docs"]]
            + [d for le in se["lecons"] for j in le.get("jours", []) for d in j["docs"]] + se["ressources"])


def relier_documents(series, resultat):
    """Remplace le lien Drive par le PDF importé sur le site (outils/documents/resultat.json)."""
    manquants = []
    for se in series:
        for d in tous_les_docs(se):
            r = resultat.get(d["_chemin"])
            if not r:
                manquants.append(d["_chemin"])
                continue
            d["f"] = d["_chemin"]
            d["o"] = r["octets"]
            d["p"] = r["pages"]
            if r.get("original"):
                o = r["original"]
                url = (f"https://github.com/{DEPOT}/releases/download/{VERSION_ORIGINAUX}/{o['nom']}"
                       if d["format"] == "PowerPoint" else f"documents/{o['nom']}")
                d["original"] = {"url": url, "o": o["octets"]}
            del d["id"]
    return manquants


def main(chemin, seulement=None):
    fichiers = json.load(open(chemin, encoding="utf-8"))
    enfants = defaultdict(list)
    for f in fichiers.values():
        enfants[f.get("parentId")].append(f)

    def tous_les_fichiers(dossier):
        for f in enfants.get(dossier, []):
            if f["mimeType"].endswith(".folder"):
                yield from tous_les_fichiers(f["id"])
            else:
                yield f

    series = []
    oublies = []
    for niveau, slug, dossier, titre, texte in SERIES:
        if seulement and slug not in seulement:
            continue
        lecons = {}
        ressources = []
        jours = defaultdict(list)  # leçons du jour, par numéro d’étude
        for f in tous_les_fichiers(dossier):
            nom = sans_ext(f["title"]).replace("'", "’")
            if any(x in nom for x in EXCLURE):
                continue
            fmt = FORMATS.get(f["mimeType"])
            if not fmt:
                oublies.append(f"{slug}: {f['title']} ({f['mimeType']})")
                continue
            doc = {"id": f["id"], "format": fmt}
            # numéro de leçon en tête : « 07 - », « A - », « Daniel 2A - »
            m = re.match(r"^(?:(\d{1,2})\.?|([A-G])|Daniel (\d{1,2}[AB]?)) - (.+)$", nom)
            corps = m.group(4) if m else nom
            num = (m.group(1) or m.group(2) or m.group(3)) if m else None
            if num and num.isdigit():
                num = str(int(num))
            # leçon du jour d’une étude (JOUR_PAR_JOUR)
            p = RE_PARTIE.match(corps) if slug in JOUR_PAR_JOUR and num else None
            if p:
                partie = {"nom": p.group(1)}
                if p.group(3):
                    partie["titre"] = joli(p.group(3))
                doc.update(libelle="Leçon du jour", role="participant")
                partie["docs"] = [doc]
                partie["_ordre"] = 0 if p.group(1) == "Introduction" else int(p.group(2) or 8)
                jours[num].append(partie)
                continue
            # variante en fin de nom
            variante, role = None, None
            for suffixe, libelle, r in VARIANTES:
                if corps.endswith(" - " + suffixe):
                    corps = corps[: -len(suffixe) - 3]
                    variante, role = libelle, r
                    break
            # ressource de la série ?
            ress = None
            for motif, libelle in RESSOURCES.items():
                if corps.startswith(motif) or nom.startswith(motif) or (" - " + motif) in nom:
                    ress = libelle
                    break
            if ress or num == "0":
                doc["titre"] = ress or joli(corps)
                doc["_variante"] = variante
                ressources.append(doc)
                continue
            partie = re.match(r"^(.*) — partie (\d) sur \d$", corps)
            if partie:
                corps = partie.group(1)
                variante = "1re partie" if partie.group(2) == "1" else partie.group(2) + "e partie"
                role = "tous"
            tri = cle_tri(num or "ZZ" + corps)
            if slug == "daniel":
                m2 = re.match(r"(\d+)([AB]?)$", num)
                corps = f"Daniel {m2.group(1)}" + {"A": " (1re partie)", "B": " (2e partie)", "": ""}[m2.group(2)]
                num = None
            cle = tri
            le = lecons.setdefault(cle, {"num": num, "titre": joli(corps), "docs": [], "_tri": tri})
            doc["libelle"] = variante or ("Présentation" if fmt in ("PowerPoint", "Google Slides") else "Étude")
            doc["role"] = role or "tous"
            le["docs"].append(doc)
        ordre_role = {"participant": 0, "tous": 1, "animateur": 2}
        liste = []
        for le in sorted(lecons.values(), key=lambda x: x.pop("_tri")):
            le["docs"].sort(key=lambda d: (ordre_role[d["role"]], d["libelle"]))
            if le["num"] and not le["num"].isdigit() and slug in GROUPES_COMPLEMENTAIRES:
                le["groupe"] = GROUPES_COMPLEMENTAIRES[slug]
            if le["num"] in SUJETS.get(slug, {}):
                le["sujet"] = SUJETS[slug][le["num"]]
            if le["titre"] in RESUMES_ETUDES.get(slug, {}):
                le["resume"] = RESUMES_ETUDES[slug][le["titre"]]
            if jours.get(le["num"]):
                le["jours"] = sorted(jours.pop(le["num"]), key=lambda j: j["_ordre"])
                for j in le["jours"]:
                    del j["_ordre"]
            decoupe = DECOUPES.get(slug, {}).get(le["titre"])
            if decoupe:  # un PDF, plusieurs études
                for rang, (n, t) in enumerate(decoupe["parties"]):
                    partie = {"num": n, "titre": t}
                    if t in RESUMES_ETUDES.get(slug, {}):
                        partie["resume"] = RESUMES_ETUDES[slug][t]
                    partie["docs"] = [dict(d, _coupe={"repere": decoupe["repere"], "rang": rang}) for d in le["docs"]]
                    liste.append(partie)
                continue
            liste.append(le)
        for num in jours:
            print(f"!! leçons du jour sans étude : {slug} {num}", file=sys.stderr)
        if not liste and not ressources:
            print(f"!! série vide : {slug}", file=sys.stderr)
        vus = defaultdict(int)
        for d in ressources:
            vus[d["titre"]] += 1
        for d in ressources:
            v = d.pop("_variante")
            if v and vus[d["titre"]] > 1:
                d["titre"] += f" ({v[0].lower() + v[1:]})"
        ressources.sort(key=lambda d: d["titre"])
        serie = {"id": slug, "niveau": niveau, "titre": titre, "texte": texte}
        if slug in RESUMES:
            serie["resume"] = RESUMES[slug]
        if slug in NOTES:
            serie["note"] = NOTES[slug]
        serie.update({"lecons": liste, "ressources": ressources})
        series.append(serie)

    # images (assets/images/<id>.webp) : étape, série, étude
    dossier_img = Path(__file__).resolve().parent.parent / "assets" / "images"
    prompts = Path(__file__).resolve().parent / "images" / "prompts.json"
    prevues = {i["id"] for i in json.load(open(prompts, encoding="utf-8"))["images"]} if prompts.exists() else set()
    def image(nom):
        return nom if (dossier_img / f"{nom}.webp").exists() or nom in prevues else None
    niveaux = [dict(n) for n in NIVEAUX]
    for n in niveaux:
        if image(f"niveau-{n['id']}"):
            n["image"] = f"niveau-{n['id']}"
    for se in series:
        if image(f"serie-{se['id']}"):
            se["image"] = f"serie-{se['id']}"
        if len(se["lecons"]) > 1:
            for i, le in enumerate(se["lecons"], 1):
                nom = f"{se['id']}-{le['num'] or i}"
                if image(nom):
                    le["image"] = nom

    # documents : nom sur le site, liste pour l’import, lien vers le PDF importé
    DOSSIER_DOCS.mkdir(exist_ok=True)
    liste = chemins(series)
    for se in series:
        for le in se["lecons"]:
            for d in le["docs"]:
                le["titre"] = TITRES_REFAITS.get(d["_chemin"], le["titre"])
    for e in liste:
        e["titre"] = TITRES_REFAITS.get(e["chemin"], e["titre"])
    if seulement:  # les autres séries gardent leur liste d’import
        anciens = json.load(open(DOSSIER_DOCS / "liste.json", encoding="utf-8"))
        liste = [e for e in anciens if e["chemin"].split("/")[0] not in seulement] + liste
    (DOSSIER_DOCS / "liste.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    fichier_resultat = DOSSIER_DOCS / "resultat.json"
    if fichier_resultat.exists():
        manquants = relier_documents(series, json.load(open(fichier_resultat, encoding="utf-8")))
        for m in manquants:
            print("!! document non importé :", m, file=sys.stderr)
    for se in series:
        for d in tous_les_docs(se):
            d.pop("_chemin", None)
            d.pop("_coupe", None)

    sortie = Path(__file__).resolve().parent.parent / "donnees" / "bibliotheque.js"
    if seulement:  # les autres séries sont reprises telles quelles du catalogue actuel
        texte = sortie.read_text(encoding="utf-8")
        actuel = json.loads(texte[texte.index("{"): texte.rstrip().rindex(";")])
        par_id = {s["id"]: s for s in actuel["series"]}
        par_id.update({s["id"]: s for s in series})
        series = [par_id[slug] for _, slug, *_ in SERIES if slug in par_id]
    donnees = {"niveaux": niveaux, "series": series}
    sortie.parent.mkdir(exist_ok=True)
    texte_js = ("/* Généré par outils/generer_bibliotheque.py à partir du Drive — ne pas modifier à la main. */\n"
                "window.BIBLIO = " + json.dumps(donnees, ensure_ascii=False, indent=1) + ";\n")
    sortie.write_text(texte_js, encoding="utf-8")
    n_lecons = sum(len(s["lecons"]) for s in series)
    n_docs = sum(len(tous_les_docs(s)) for s in series)
    n_jours = sum(len(l.get("jours", [])) for s in series for l in s["lecons"])
    print(f"{len(series)} séries, {n_lecons} études, {n_jours} leçons du jour, {n_docs} documents -> {sortie}")
    for o in oublies:
        print("   format ignoré :", o, file=sys.stderr)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("inventaire")
    ap.add_argument("--seulement", nargs="*",
                    help="séries à (re)construire ; les autres restent comme dans le catalogue actuel")
    args = ap.parse_args()
    main(args.inventaire, set(args.seulement or []))
