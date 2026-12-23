# -*- coding: utf-8 -*-
from bande import *


def ch5():
    B = Bande(5, 'L’énigme', 'Juges 14:7-14')
    c = B.case('p04-1', (420, 120, 1040, 540)); B.recit('Il descendit et parla à la femme, et elle lui plut.', c, 'bc', 460, dy=24)
    B.y += 14; c = B.case('p05-1'); B.recit('Quelque temps après, il se rendit de nouveau à Thimna pour la prendre, et se détourna pour voir le cadavre du lion.', c, 'hg', 610)
    c = B.case('p05-1', (390, 375, 720, 650)); B.recit('Et voici, il y avait un essaim d’abeilles et du miel dans le corps du lion.', c, 'bc', 620, dy=24)
    B.y += 14; c = B.case('p05-2'); B.recit('Il prit entre ses mains le miel, dont il mangea pendant la route ;', c, 'hg', 380, mini=(354, 96))
    a, b = B.rang([('p05-2', (235, 185, 605, 640)), ('p05-2', (690, 140, 1060, 595))], apres=70)
    B.recit('et lorsqu’il fut arrivé près de son père et de sa mère, il leur en donna, et ils en mangèrent.', a, 'bc', 440, dy=30); B.recit('Mais il ne leur dit pas qu’il avait pris ce miel dans le corps du lion.', b, 'bc', 440, dy=30)
    B.y += 40; c = B.case('p05-3', apres=60); B.recit('Le père de Samson descendit chez la femme. Et là, Samson fit un festin, car c’était la coutume des jeunes gens.', c, 'hg', 560, dy=-34); B.recit('Dès qu’on le vit, on invita trente compagnons qui se tinrent avec lui.', c, 'bc', 560, dy=26)
    c = B.case('p05-4'); B.dit(c, [('Je vais|vous proposer|une énigme.', (490, 84), 300)], (356, 258))
    B.y += 34; c = B.case('p05-4', (120, 150, 520, 560), x=15, w=560, apres=60); B.dit(c, [('Si vous me l’expliquez pendant les sept jours du festin, et si vous la découvrez, je vous donnerai trente chemises et trente vêtements de rechange.', (766, 140), 390), ('Mais si vous ne pouvez pas me l’expliquer, ce sera vous qui me donnerez trente chemises et trente vêtements de rechange.', (754, None), 390)], (350, 262), de=0)
    c = B.case('p05-4', (600, 120, 1130, 520)); B.dit(c, [('Propose ton énigme, et nous l’écouterons.', (230, 110), 340)], (756, 430))
    c = B.case('p05-5'); B.dit(c, [('De celui qui mange est sorti ce qui se mange, et du fort est sorti le doux.', (218, 98), 370, 1.75)], ('px', 440, 214))
    a, b = B.rang([('p05-5', (45, 240, 402, 590)), ('p05-5', (838, 240, 1112, 590))], apres=66); B.recit('Pendant trois jours, ils ne purent expliquer l’énigme.', a, 'bg', 760, dx=128, dy=28)
    B.fin()
    return B, B.controle(['14:%d' % i for i in range(7, 15)], [('14:12', 'Samson leur dit:'), ('14:13', 'Ils lui dirent:'), ('14:14', 'Et il leur dit:')])


def ch6():
    B = Bande(6, 'Le secret trahi', 'Juges 14:15-20')
    B.texte('Le septième jour, ils dirent à la femme de Samson :', apres=214, x=30, ancre='hg'); c = B.case('p06-1', (90, 0, 1290, 768))
    B.dit(c, [('Persuade à ton mari de nous expliquer l’énigme ; sinon, nous te brûlerons, toi et la maison de ton père.', (330, -72), 480, 2.1)], ('px', 562, 188)); B.dit(c, [('C’est pour nous dépouiller que vous nous avez invités, n’est-ce pas ?', (800, -46), 320, 1.5)], ('px', 756, 188))
    c = B.case('p06-1', (420, 130, 760, 400), x=120, w=760)
    c = B.case('p06-2'); B.recit('La femme de Samson pleurait auprès de lui, et disait :', c, 'hg', 420, mini=(404, 160))
    c = B.case('p06-2', (410, 330, 800, 690), x=385, w=600); B.dit(c, [('Tu n’as pour moi que de la haine, et tu ne m’aimes pas ;', (222, 112), 350), ('tu as proposé une énigme aux enfants de mon peuple, et tu ne me l’as point expliquée !', (232, None), 370)], (500, 505), de=0)
    c = B.case('p06-2', (530, 215, 850, 500), x=15, w=560); B.dit(c, [('Je ne l’ai expliquée ni à mon père ni à ma mère ;', (782, 122), 350), ('est-ce à toi|que je|l’expliquerais ?', (782, None), 390)], ('px', 440, 246), de=0)
    B.texte('Elle pleura auprès de lui pendant les sept jours que dura leur festin ; et le septième jour, il la lui expliqua, car elle le tourmentait.', larg=740)
    c = B.case('p06-3', (546, 180, 783, 420), x=180, w=640, apres=62); B.recit('Et elle donna l’explication de l’énigme aux enfants de son peuple.', c, 'bc', 560, dy=28)
    B.texte('Les gens de la ville dirent à Samson le septième jour, avant le coucher du soleil :', larg=720, apres=168); c = B.case('p06-3')
    B.dit(c, [('Quoi de plus doux que le miel, et quoi de plus fort que le lion ?', (226, 0), 400, 2.1)], ('px', 316, 262)); B.dit(c, [('Si vous n’aviez|pas labouré avec ma|génisse, vous n’auriez|pas découvert|mon énigme.', (716, -34), 430, 2.0)], ('px', 668, 262))
    c = B.case('p06-3', (770, 95, 1152, 480), x=150, w=700, apres=58); B.recit('L’esprit de l’Éternel le saisit,', c, 'bc', 560, dy=26, corps=32)
    c = B.case('p06-4', apres=56); B.recit('et il descendit à Askalon. Il y tua trente hommes, prit leurs dépouilles,', c, 'hg', 480); B.recit('et donna les vêtements de rechange à ceux qui avaient expliqué l’énigme.', c, 'bg', 520, dx=24, dy=24)
    c = B.case('p06-5'); B.recit('Il était enflammé de colère, et il monta à la maison de son père.', c, 'hg', 520, dx=128, dy=22)
    c = B.case('p06-5', (150, 560, 440, 830), x=180, w=640, apres=66); B.recit('Sa femme fut donnée à l’un de ses compagnons, avec lequel il était lié.', c, 'bc', 560, dy=30)
    B.fin()
    return B, B.controle(['14:%d' % i for i in range(15, 21)], [('14:16', 'Et il lui répondait:'), ('14:18', 'Et il leur dit:')])


def ch7():
    B = Bande(7, 'Les renards et le feu', 'Juges 15:1-8')
    B.texte('Quelque temps après, à l’époque de la moisson des blés, Samson alla voir sa femme, et lui porta un chevreau.', larg=720, apres=126); c = B.case('p07-1', (150, 0, 1290, 768), apres=56)
    B.dit(c, [('Je veux entrer vers ma femme dans sa chambre.', (316, -34), 380, 2.4)], ('px', 392, 162)); B.recit('Mais le père de sa femme ne lui permit pas d’entrer.', c, 'bd', 440, dx=-24, dy=26)
    c = B.case('p07-1', (740, 90, 1180, 500), x=345, w=640); B.dit(c, [('J’ai pensé que tu avais pour elle de la haine, et je l’ai donnée à ton compagnon.', (220, 122), 360), ('Est-ce que sa jeune sœur n’est pas plus belle qu’elle ? Prends-la donc à sa place.', (232, None), 370)], ('px', 520, 168), de=0)
    c = B.case('p07-2'); B.dit(c, [('Cette fois je ne serai pas coupable envers les Philistins, si je leur fais du mal.', (218, 112), 360)], (468, 268))
    B.nuit(110); c = B.case('p07-3', apres=62); B.recit('Samson s’en alla. Il attrapa trois cents renards, et prit des flambeaux ;', c, 'hg', 400, mini=(342, 106)); B.recit('puis il tourna queue contre queue, et mit un flambeau entre deux queues, au milieu.', c, 'bc', 640, dy=28)
    c = B.case('p07-4', (540, 570, 1000, 810)); B.recit('Il alluma les flambeaux, lâcha les renards dans les blés des Philistins,', c, 'hg', 560)
    c = B.case('p07-4'); B.recit('et embrasa les tas de gerbes, le blé sur pied, et jusqu’aux plantations d’oliviers.', c, 'hg', 520, dx=24, dy=24)
    c = B.case('p07-4', (690, 190, 1134, 520)); B.recit('Les Philistins dirent :', c, 'hg', 400, dx=24, dy=22); B.dit(c, [('Qui a fait cela ?', (250, 160), 260)], ('px', 52, 268)); B.recit('On répondit :', c, 'hd', 300, dx=-60, dy=196)
    B.dit(c, [('Samson, le gendre du Thimnien, parce que celui-ci lui a pris sa femme et l’a donnée à son compagnon.', (690, 432), 450, 1.9)], ('px', 962, 600))
    B.texte('Et les Philistins montèrent, et ils la brûlèrent, elle et son père.', avant=26, apres=54, larg=560)
    c = B.case('p07-4', (120, 300, 540, 760), x=15, w=600); B.dit(c, [('Est-ce ainsi que vous agissez ?', (776, 130), 330), ('Je ne cesserai qu’après m’être vengé de vous.', (786, None), 340)], (384, 398), de=0)
    B.texte('Il les battit rudement, dos et ventre ;', avant=10, apres=34)
    c = B.case('p07-5'); B.recit('puis il descendit, et se retira dans la caverne du rocher d’Étam.', c, 'hg', 470)
    B.fin()
    return B, B.controle(['15:%d' % i for i in range(1, 9)], [('15:1', 'Il dit:'), ('15:2', 'dit-il,'), ('15:3', 'Samson leur dit:'), ('15:7', 'Samson leur dit:')])


def ch8():
    B = Bande(8, 'Livré par les siens', 'Juges 15:9-13')
    c = B.case('p08-1', (0, 0, 896, 1010)); B.recit('Alors les Philistins se mirent en marche, campèrent en Juda, et s’étendirent jusqu’à Léchi.', c, 'hg', 520)
    g, d = B.duo(('p08-1', (450, 480, 720, 770), 585, -20), ('p08-1', (60, 770, 300, 1020), 580, -10), 560, apres=80)
    B.dit(None, [('Pourquoi êtes-vous montés contre nous ?', (212, g.y + 498), 340)], ('px', *g.p(548, 662))); B.dit(None, [('Nous sommes|montés pour lier|Samson, afin de le|traiter comme|il nous a traités.', (764, d.y + 470), 390)], ('px', *d.p(168, 896)))
    c = B.case('p08-2', (0, 0, 896, 1060)); B.recit('Sur quoi trois mille hommes de Juda descendirent à la caverne du rocher d’Étam, et dirent à Samson :', c, 'hd', 340)
    c = B.case('p08-2', (290, 740, 896, 1170), apres=60); B.dit(c, [('Ne sais-tu pas que les Philistins dominent sur nous ? Que nous as-tu donc fait ?', (300, 640), 460, 2.2)], (578, 960))
    B.y += 60; c = B.case('p08-2', (190, 180, 520, 480), x=15, w=620); B.dit(c, [('Je les ai|traités comme|ils m’ont traité.', (800, 190), 310)], (356, 286))
    c = B.case('p08-3'); B.dit(c, [('Nous sommes descendus pour te lier,', (742, 84), 380, 2.0)], ('px', 726, 470), base=26)
    c = B.case('p08-3', (478, 312, 841, 790), x=385, w=600); B.dit(c, [('afin de te livrer entre les mains des Philistins.', (222, 360), 350)], (622, 636))
    c = B.case('p08-3', (190, 120, 560, 520), x=15, w=600); B.dit(c, [('Jurez-moi|que vous ne me|tuerez pas.', (800, 200), 300)], (430, 330))
    B.y += 50; c = B.case('p08-4', (0, 20, 896, 1160)); B.dit(c, [('Non ; nous voulons seulement te lier et te livrer entre leurs mains, mais nous ne te ferons pas mourir.', (520, 62), 520, 2.5)], ('px', 276, 352))
    c = B.case('p08-4', (270, 575, 660, 775)); B.recit('Et ils le lièrent avec deux cordes neuves,', c, 'bg', 420, dx=24, dy=22)
    c = B.case('p08-4', (330, 215, 600, 480), x=190, w=620, apres=62); B.recit('et le firent sortir du rocher.', c, 'bc', 520, dy=28)
    B.fin()
    return B, B.controle(['15:%d' % i for i in range(9, 14)], [('15:10', 'Les hommes de Juda dirent:'), ('15:10', 'Ils répondirent:'), ('15:11', 'Il leur répondit:'), ('15:12', 'Ils lui dirent:'), ('15:12', 'Samson leur dit:'), ('15:13', 'Ils lui répondirent:')])


def ch9():
    B = Bande(9, 'La mâchoire et la source', 'Juges 15:14-20')
    B.texte('Lorsqu’il arriva à Léchi, les Philistins poussèrent des cris à sa rencontre.', larg=620, apres=22); c = B.case('p09-1', (770, 40, 1376, 470)); B.bruit('YAAAAH !', c, 262, 606, 150, -8)
    c = B.case('p09-1', (100, 0, 1100, 768)); B.recit('Alors l’esprit de l’Éternel le saisit.', c, 'hg', 300); B.bruit('CRAC !', c, 190, 640, 128, -8); B.bruit('CRAC !', c, 770, 650, 128, 7)
    a, b = B.rang([('p09-1', (100, 370, 330, 660)), ('p09-1', (735, 350, 965, 640))], apres=76); B.recit('Les cordes qu’il avait aux bras devinrent comme du lin brûlé par le feu, et ses liens tombèrent de ses mains.', a, 'bg', 740, dx=138, dy=36)
    c = B.case('p09-2'); B.recit('Il trouva une mâchoire d’âne fraîche, il étendit sa main pour la prendre,', c, 'hg', 400)
    c = B.case('p09-3'); B.recit('et il en tua mille hommes.', c, 'hg', 420, corps=31)
    c = B.case('p09-3', (440, 50, 740, 470), x=425, w=560); B.dit(c, [('Avec une mâchoire|d’âne, un monceau,|deux monceaux ;', (218, 330), 350), ('avec une mâchoire|d’âne, j’ai tué|mille hommes.', (218, None), 350)], ('px', 610, 474), de=0)
    B.texte('Quand il eut achevé de parler, il jeta de sa main la mâchoire. Et l’on appela ce lieu Ramath-Léchi.', larg=700); c = B.case('p09-2', (250, 650, 600, 890), x=150, w=700)
    B.texte('Pressé par la soif, il invoqua l’Éternel, et dit :', x=30, ancre='hg', avant=6, apres=132); c = B.case('p09-4'); B.dit(c, [('C’est toi|qui as permis par|la main de ton|serviteur cette|grande délivrance ;|et maintenant|mourrais-je|de soif ?', (214, 44), 380)], ('px', 470, 214), 'priere', corps=30)
    c = B.case('p09-5', (33, 39, 640, 560)); B.recit('Dieu fendit la cavité du rocher qui est à Léchi, et il en sortit de l’eau.', c, 'hg', 470); B.bruit('PSCHHHH !', c, 286, 740, 140, -6, (150, 214, 240))
    c = B.case('p09-5', apres=70); B.recit('Samson but, son esprit se ranima, et il reprit vie.', c, 'hg', 380); B.recit('C’est de là qu’on a appelé cette source En-Hakkoré ; elle existe encore aujourd’hui à Léchi.', c, 'bc', 660, dy=36)
    B.texte('Samson fut juge en Israël, au temps des Philistins, pendant vingt ans.', avant=6, larg=620); B.fin(8)
    return B, B.controle(['15:%d' % i for i in range(14, 21)], [('15:16', 'Et Samson dit:'), ('15:18', ', et tomberais-je entre les mains des incirconcis')])


if __name__ == '__main__':
    import time
    for n in sys.argv[1:] or '56789':
        t = time.time(); B, A = globals()['ch' + n](); print('chapitre', n, B.sauver(), round(time.time() - t), 's', '— rien à signaler' if not A else ''); [print('   !', a) for a in A]
