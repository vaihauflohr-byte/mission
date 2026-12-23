# -*- coding: utf-8 -*-
from bande import *


def ch1():
    B = Bande(1, 'Une promesse inattendue', 'Juges 13:1-7')
    c = B.case('p01-1'); B.recit('Les enfants d’Israël firent encore ce qui déplaît à l’Éternel ;', c, 'hg', 440, mini=(330, 92))
    c = B.case('p01-1', (478, 118, 958, 400)); B.recit('et l’Éternel les livra entre les mains des Philistins, pendant quarante ans.', c, 'bc', 640, dy=-22)
    c = B.case('p01-2'); B.recit('Il y avait un homme de Tsorea, de la famille des Danites, et qui s’appelait Manoach.', c, 'hg', 470)
    c = B.case('p01-2', (600, 318, 1080, 640), x=60, w=880); B.recit('Sa femme était stérile, et n’enfantait pas.', c, 'bg', 420, dx=-30, dy=20)
    B.y += 14; c = B.case('p01-3'); B.recit('Un ange de l’Éternel apparut à la femme, et lui dit :', c, 'hg', 320)
    B.dit(c, [('Voici, tu es stérile, et tu n’as point d’enfants ;', (500, 82), 310)], (735, 205), 'ange')
    c = B.case('p01-3', (322, 196, 742, 480)); B.dit(c, [('tu deviendras|enceinte, et tu|enfanteras un fils.', (715, 128), 330)], ('px', 988, 60), 'ange')
    c = B.case('p01-4'); B.dit(c, [('Maintenant prends bien garde, ne bois ni vin ni liqueur forte, et ne mange rien d’impur.', (262, 88), 470, 2.6)], (674, 328), 'ange')
    c = B.case('p01-4', (560, 60, 1104, 800), x=345, w=640, apres=70); B.dit(c, [('Le rasoir ne passera point sur sa tête, parce que cet enfant sera consacré à Dieu dès le ventre de sa mère ;', (222, 196), 350), ('et ce sera lui qui commencera à délivrer Israël de la main des Philistins.', (258, None), 350)], ('px', 480, 322), 'ange', de=0)
    c = B.case('p01-5'); B.recit('La femme alla dire à son mari :', c, 'hg', 262)
    B.dit(c, [('Un homme de Dieu est venu vers moi, et il avait l’aspect d’un ange de Dieu, un aspect redoutable.', (505, 58), 430)], (500, 286))
    c = B.case('p01-5', (296, 215, 606, 525), x=15, w=540); B.dit(c, [('Je ne lui ai pas demandé d’où il était, et il ne m’a pas fait connaître son nom.', (772, 170), 340)], (506, 312))
    c = B.case('p01-5', (650, 175, 1010, 560), x=425, w=560); B.dit(c, [('Mais il m’a dit : Tu vas devenir enceinte, et tu enfanteras un fils…', (228, 112), 350, 1.9), ('…cet enfant sera consacré à Dieu dès le ventre de sa mère jusqu’au jour de sa mort.', (250, None), 350)], ('px', 262, -58), de=0)
    B.fin()
    return B, B.controle(['13:%d' % i for i in range(1, 8)], [('13:3', "et lui dit: Voici"), ('13:5', 'Car tu vas devenir enceinte et tu enfanteras un fils.'), ('13:7', "et maintenant ne bois ni vin ni liqueur forte, et ne mange rien d'impur, parce que")] if False else
                         [('13:5', 'Car tu vas devenir enceinte et tu enfanteras un fils.'), ('13:7', "et maintenant ne bois ni vin ni liqueur forte, et ne mange rien d'impur, parce que")])


def ch2():
    B = Bande(2, 'Un nom merveilleux', 'Juges 13:8-23')
    B.texte('Manoach fit cette prière à l’Éternel :', apres=188, x=30, ancre='hg'); c = B.case('p02-1')
    B.dit(c, [('Ah ! Seigneur, que|l’homme de Dieu que tu|as envoyé vienne encore|vers nous, et qu’il nous|enseigne ce que nous|devons faire pour|l’enfant qui naîtra !', (292, 0), 500, 2.3)], (752, 243), 'priere', corps=31)
    B.texte('Dieu exauça la prière de Manoach, et l’ange de Dieu vint encore vers la femme.', larg=700)
    c = B.case('p02-2', (425, 60, 1129, 500)); B.recit('Elle était assise dans un champ, et Manoach, son mari, n’était pas avec elle.', c, 'bg', 600, dx=30, dy=22)
    B.y += 26; c = B.case('p01-5', (270, 225, 570, 720), x=555, w=430, miroir=True); B.recit('Elle courut promptement donner cette nouvelle à son mari, et lui dit :', c, 'hg', 480, dx=-525, dy=34)
    B.dit(c, [('Voici, l’homme|qui était venu|l’autre jour vers|moi m’est apparu.', (285, 385), 360)], (506, 316))
    B.texte('Manoach se leva, suivit sa femme, alla vers l’homme, et lui dit :', larg=700, apres=62); c = B.case('p02-2')
    B.dit(c, [('Est-ce toi qui as parlé à cette femme ?', (318, 50), 330)], (324, 262)); B.dit(c, [('C’est moi.', (640, 92), 220)], (868, 232), 'ange')
    g, d = B.duo(('p02-2', (160, 165, 430, 450), 580, -24), ('p02-2', (790, 100, 1060, 380), 575, -18), 560, apres=70)
    B.dit(None, [('Maintenant, si|ta parole s’accomplit,|que faudra-t-il|observer à l’égard|de l’enfant, et qu’y|aura-t-il à faire ?', (262, g.y + 482), 390)], ('px', *[g.p(303, 292)[0], g.p(303, 292)[1]])); B.dit(None, [('La femme s’abstiendra de tout ce que je lui ai dit.', (775, d.y + 462), 330)], ('px', *[d.p(905, 256)[0], d.p(905, 256)[1]]), 'ange')
    B.y += 62; c = B.case('p02-3'); B.dit(c, [('Permets-nous de te retenir, et de t’apprêter un chevreau.', (318, 44), 420, 2.4)], ('px', 480, 236))
    c = B.case('p02-3', (610, 62, 1050, 402)); B.dit(c, [('Quand tu me retiendrais, je ne mangerais pas de ton mets ; mais si tu veux faire un holocauste, tu l’offriras à l’Éternel.', (762, 178), 400, 1.4)], (842, 196), 'ange'); B.recit('Manoach ne savait point que ce fût un ange de l’Éternel.', c, 'bd', 430, dx=-24, dy=20)
    B.y += 10; c = B.case('p02-3', (400, 60, 900, 400)); B.dit(c, [('Quel est ton nom, afin que nous te rendions gloire, quand ta parole s’accomplira ?', (242, 126), 380)], (524, 283)); B.dit(c, [('Pourquoi demandes-tu mon nom ? Il est merveilleux.', (765, 566), 400)], (752, 226), 'ange')
    B.texte('Manoach prit le chevreau et l’offrande, et fit un sacrifice à l’Éternel sur le rocher. Il s’opéra un prodige, pendant que Manoach et sa femme regardaient.', larg=760)
    c = B.case('p02-4'); B.recit('Comme la flamme montait de dessus l’autel vers le ciel, l’ange de l’Éternel monta dans la flamme de l’autel.', c, 'hg', 345)
    c = B.case('p02-4', (90, 600, 640, 895)); B.recit('À cette vue, Manoach et sa femme tombèrent la face contre terre.', c, 'hc', 560, dy=-20)
    B.texte('L’ange de l’Éternel n’apparut plus à Manoach et à sa femme. Alors Manoach comprit que c’était l’ange de l’Éternel, et il dit à sa femme :', larg=760)
    c = B.case('p02-5'); B.dit(c, [('Nous allons|mourir, car nous|avons vu Dieu.', (400, 168), 330)], ('px', 508, 306))
    c = B.case('p02-5', (740, 255, 1130, 650), x=425, w=560); B.dit(c, [('Si l’Éternel eût voulu nous faire mourir, il n’aurait pas pris de nos mains l’holocauste et l’offrande,', (238, 128), 380), ('il ne nous aurait|pas fait voir tout|cela, et il ne nous|aurait pas maintenant|fait entendre|pareilles choses.', (262, None), 380)], (858, 390), de=0)
    B.fin()
    return B, B.controle(['13:%d' % i for i in range(8, 24)], [('13:11', "Il répondit:"), ('13:12', 'Manoach dit:'), ('13:13', "L'ange de l'Éternel répondit à Manoach:"), ('13:14', JUGES['13:14']), ('13:15', "Manoach dit à l'ange de l'Éternel:"), ('13:16', "L'ange de l'Éternel répondit à Manoach:"), ('13:17', "Et Manoach dit à l'ange de l'Éternel:"), ('13:18', "L'ange de l'Éternel lui répondit:"), ('13:23', 'Sa femme lui répondit:')])


def ch3():
    B = Bande(3, 'Consacré à Dieu', 'Juges 13:24-25 ; Nombres 6:2-5')
    c = B.case('p03-1', x=60, w=880); B.recit('La femme enfanta un fils,', c, 'hg', 340, dx=-20, dy=-12, corps=33, mini=(352, 142))
    c = B.case('p03-1', (290, 335, 590, 690), x=150, w=700, apres=62); B.recit('et lui donna le nom de Samson.', c, 'bc', 560, dy=34, corps=33)
    c = B.case('p03-2', (0, 60, 896, 1120)); B.recit('L’enfant grandit, et l’Éternel le bénit.', c, 'hc', 640, dy=34, corps=33)
    B.y += 10; d = ImageDraw.Draw(B.im); d.text((500, B.y + 6), 'NOMBRES 6:2-5', font=bd.police(bd.F_TITRE, 26, 600), anchor='mm', fill=(140, 100, 60)); B.y += 34
    B.texte('Lorsqu’un homme ou une femme se séparera des autres en faisant vœu de naziréat, pour se consacrer à l’Éternel,', larg=720, apres=26)
    for k, (b, t) in enumerate((((49, 425, 847, 778), 'il s’abstiendra de vin et de boisson enivrante…'), ((49, 53, 847, 398), 'il ne mangera rien de ce qui provient de la vigne…'), ((49, 805, 847, 1148), 'le rasoir ne passera point sur sa tête…'))):
        c = B.case('p03-3', b, x=50 if k % 2 == 0 else 430, w=520, apres=26); B.recit(t, c, 'cc', 380, dx=440 if k % 2 == 0 else -440)
    B.y += 24; c = B.case('p03-4', (215, 185, 575, 425)); B.recit('Et l’esprit de l’Éternel commença à l’agiter…', c, 'bg', 430, dx=24, dy=-22)
    c = B.case('p03-4'); B.recit('…à Machané-Dan, entre Tsorea et Eschthaol.', c, 'hg', 372, corps=31, mini=(366, 164))
    B.fin()
    return B, B.controle(['13:24', '13:24', 'N6:2', 'N6:3', 'N6:4', 'N6:5', '13:25'][1:], [('N6:2', "Parle aux enfants d’Israël, et tu leur diras:"), ('N6:3', JUGES['N6:3'].split(';', 1)[1]), ('N6:4', 'Pendant tout le temps de son naziréat,'), ('N6:4', "depuis les pépins jusqu’à la peau du raisin."), ('N6:5', 'Pendant tout le temps de son naziréat,'), ('N6:5', JUGES['N6:5'].split(';', 1)[1])])


if __name__ == '__main__':
    import time
    for n in sys.argv[1:] or '123':
        t = time.time(); B, A = globals()['ch' + n](); print('chapitre', n, B.sauver(), round(time.time() - t), 's', '— rien à signaler' if not A else ''); [print('   !', a) for a in A]
