#!/usr/bin/env python3
"""Sert le dépôt en local pour les essais, à la manière de l'hébergeur : requêtes partielles (Range) comprises.

    python3 outils/essais/serveur.py [port]        (8765 par défaut)

Rien n'est gardé par le navigateur (Cache-Control: no-store) : pendant un essai sans réseau, une page ne peut donc
venir que de ce que l'application a gardé elle-même (service worker et ses caches), pas de la mémoire du navigateur.

MISSION_DEBIT=12 (Mo par seconde) ralentit l'envoi des documents (documents/*.pdf), pour essayer en local l'arrêt et
la reprise d'un long téléchargement.
MISSION_PANNES=0.02 coupe au hasard 2 % des demandes de textes, d'images, de Bible et de documents (la connexion se
referme sans réponse), comme un réseau capricieux : l'application doit les redemander d'elle-même.
"""
import os
import random
import re
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DEBIT = float(os.environ.get("MISSION_DEBIT", "0"))      # Mo par seconde pour les documents ; 0 : sans frein
PANNES = float(os.environ.get("MISSION_PANNES", "0"))    # part des demandes coupées au hasard ; 0 : aucune
FRAGILES = ("/lecture/", "/assets/images/", "/donnees/bible/", "/documents/", "/lecteur/")


class Tranche:
    """Un morceau de fichier : de début à fin, bornes comprises."""

    def __init__(self, fichier, debut, longueur):
        self.fichier, self.reste = fichier, longueur
        fichier.seek(debut)

    def read(self, n=-1):
        if self.reste <= 0:
            return b""
        bloc = self.fichier.read(self.reste if n is None or n < 0 else min(n, self.reste))
        self.reste -= len(bloc)
        return bloc

    def close(self):
        self.fichier.close()


class Page(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(RACINE), **k)

    def log_message(self, *a):
        pass

    def copyfile(self, source, sortie):
        if not DEBIT or "/documents/" not in self.path:
            return super().copyfile(source, sortie)
        bloc = 256 * 1024
        while True:
            morceau = source.read(bloc)
            if not morceau:
                return None
            sortie.write(morceau)
            time.sleep(len(morceau) / (DEBIT * 1e6))

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if PANNES and any(x in self.path for x in FRAGILES) and random.random() < PANNES:
            self.close_connection = True      # réseau capricieux : la connexion se referme sans réponse
            return
        super().do_GET()

    def send_head(self):
        plage = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        chemin = self.translate_path(self.path)
        if not plage or not os.path.isfile(chemin) or plage.group(1) == plage.group(2) == "":
            return super().send_head()
        taille = os.path.getsize(chemin)
        if plage.group(1) == "":
            debut, fin = max(0, taille - int(plage.group(2))), taille - 1
        else:
            debut, fin = int(plage.group(1)), min(int(plage.group(2) or taille - 1), taille - 1)
        if debut > fin:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{taille}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(chemin))
        self.send_header("Content-Range", f"bytes {debut}-{fin}/{taille}")
        self.send_header("Content-Length", str(fin - debut + 1))
        self.end_headers()
        return Tranche(open(chemin, "rb"), debut, fin - debut + 1)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    ThreadingHTTPServer.allow_reuse_address = True
    ThreadingHTTPServer(("127.0.0.1", port), Page).serve_forever()
