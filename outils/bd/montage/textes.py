# Les textes de chaque bande, avec leur hauteur (outils/bd/samson-textes.json) : tranches de decouper.py, lecteurs d'écran, recherche.
#   python3 textes.py <sortie.json>      après ch01.py, ch02.py, ch03.py (qui notent vues/blocs-NN.json) ; le chapitre 4 est relu ici
import glob, json, sys
sys.path.insert(0, '/root/remonte'); sys.path.insert(0, '/root/bd')
import monter                                        # ch04.py, rangé sous ce nom dans /root/remonte
L = []; ecrit, bulles = monter._recit, monter.bulles
def recit(im, t, *a, **k): b = ecrit(im, t, *a, **k); L.append([round((b[1] + b[3]) / 2), t]); return b
def bulle(img, lobes, vers, **k): R = bulles(img, lobes, vers, **k); L.extend([round((r[1] + r[3]) / 2), l[0]] for r, l in zip(R, lobes)); return R
monter.bd.recit, monter.bulles = recit, bulle; monter.monter()
T = {f[-7:-5]: [[round((b[1] + b[3]) / 2), b[4].replace('|', ' ')] for b in json.load(open(f))] for f in sorted(glob.glob('/root/samson/vues/blocs-*.json'))}
T['04'] = L; T['16'] = [[1500, 'Et que dirai-je encore ? Car le temps me manquerait pour parler de Gédéon, de Barak, de Samson, de Jephthé, de David, de Samuel, et des prophètes, qui, par la foi, vainquirent des royaumes, exercèrent la justice, obtinrent des promesses, fermèrent la gueule des lions… (Hébreux 11:32-33)']]
json.dump(T, open(sys.argv[1], 'w'), ensure_ascii=False, indent=0)
