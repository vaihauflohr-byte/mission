# -*- coding: utf-8 -*-
from bande import *
Q = 'Les Philistins sont sur toi, Samson !'


def ch10():
    B = Bande(10, 'Les portes de Gaza', 'Juges 16:1-3')
    c = B.case('p10-3', (40, 150, 780, 600)); B.recit('Samson partit pour Gaza…', c, 'hg', 460, corps=31)
    B.nuit(150); c = B.case('p10-1', (196, 180, 740, 610)); B.recit('On dit aux gens de Gaza :', c, 'hg', 420, dy=-30); B.dit(c, [('Samson est arrivé ici.', (560, 34), 320, 2.4)], ('px', 440, 322))
    c = B.case('p10-1', apres=74); B.recit('Et ils l’environnèrent, et se tinrent en embuscade toute la nuit à la porte de la ville.', c, 'bd', 560, dx=-24, dy=40)
    c = B.case('p10-1', (512, 238, 792, 560), x=385, w=600); B.recit('Ils restèrent tranquilles toute la nuit, disant :', c, 'hg', 330, dx=-370, dy=30); B.dit(c, [('Au point du jour, nous le tuerons.', (206, 330), 330)], ('px', 474, 262))
    c = B.case('p10-2', (1086, 20, 1560, 303), apres=62); B.recit('Samson demeura couché jusqu’à minuit.', c, 'bc', 700, dy=28)
    c = B.case('p10-2', apres=28); B.recit('Vers minuit, il se leva ;', c, 'hg', 420, mini=(216, 80)); B.texte('et il saisit les battants de la porte de la ville et les deux poteaux,', larg=560)
    c = B.case('p10-2', (380, 20, 1090, 640), apres=62); B.bruit('CRAAAC !', c, 268, 96, 138, -8); B.recit('les arracha avec la barre,', c, 'bd', 460, dx=-24, dy=28)
    B.jour(120); c = B.case('p10-3'); B.recit('les mit sur ses épaules,', c, 'hg', 420, mini=(316, 70))
    c = B.case('p10-3', (660, 20, 1560, 651), apres=66); B.recit('et les porta sur le sommet de la montagne qui est en face d’Hébron.', c, 'bc', 620, dy=32)
    B.fin()
    return B, B.controle(['16:1', '16:2', '16:3'], [('16:1', 'il y vit une femme prostituée, et il entra chez elle.')])


def ch11():
    B = Bande(11, 'Delila', 'Juges 16:4-9')
    c = B.case('p11-1'); B.recit('Après cela, il aima une femme dans la vallée de Sorek.', c, 'hg', 380, mini=(318, 94))
    c = B.case('p11-1', (470, 105, 820, 330), apres=60); B.recit('Elle se nommait Delila.', c, 'bc', 460, dy=26, corps=32)
    B.texte('Les princes des Philistins montèrent vers elle, et lui dirent :', x=30, ancre='hg', larg=520, apres=104); c = B.case('p11-2', apres=100)
    B.dit(c, [('Flatte-le, pour savoir|d’où lui vient sa grande|force et comment nous|pourrions nous rendre|maîtres de lui ;', (680, 60), 480, 1.9)], ('px', 436, 508), base=28)
    c = B.case('p11-2', (440, 640, 880, 898)); B.dit(c, [('nous le lierons pour le dompter, et nous te donnerons chacun mille et cent sicles d’argent.', (400, 6), 560, 2.7)], ('px', 40, 200))
    c = B.case('p11-2', (650, 290, 990, 610), x=150, w=700, apres=118)
    c = B.case('p11-3'); B.dit(c, [('Dis-moi, je te prie, d’où vient ta grande force, et avec quoi il faudrait te lier pour te dompter.', (404, 12), 440, 1.9)], ('px', 412, 262))
    c = B.case('p11-3', (625, 65, 960, 385), x=385, w=600); B.dit(c, [('Si on me liait avec sept cordes fraîches, qui ne fussent pas encore sèches,', (212, 150), 350), ('je deviendrais faible et je serais comme un autre homme.', (218, None), 360)], (694, 262), de=0)
    B.texte('Les princes des Philistins apportèrent à Delila sept cordes fraîches, qui n’étaient pas encore sèches.', larg=720)
    c = B.case('p11-4', (190, 505, 570, 780), apres=62); B.recit('Et elle le lia avec ces cordes.', c, 'bc', 560, dy=28)
    c = B.case('p11-4', (720, 110, 1120, 590), x=180, w=640, apres=64); B.recit('Or des gens se tenaient en embuscade chez elle, dans une chambre.', c, 'bc', 560, dy=32)
    B.y += 50; c = B.case('p11-4'); B.dit(c, [(Q, (196, 72), 280)], ('px', 352, 232), 'cri')
    c = B.case('p11-5'); B.recit('Et il rompit les cordes, comme se rompt un cordon d’étoupe quand il sent le feu.', c, 'hg', 420, mini=(384, 130)); B.bruit('CLAC !', c, 690, 84, 112, -7)
    c = B.case('p11-5', (736, 222, 1000, 470), x=180, w=640, apres=62); B.recit('Et l’on ne connut point d’où venait sa force.', c, 'bc', 660, dy=28)
    B.fin()
    return B, B.controle(['16:%d' % i for i in range(4, 10)], [('16:6', 'Delila dit à Samson:'), ('16:7', 'Samson lui dit:'), ('16:9', 'Elle lui dit:')])


def ch12():
    B = Bande(12, 'Trois fois', 'Juges 16:10-14')
    B.y += 106; c = B.case('p12-1'); B.dit(c, [('Voici, tu t’es joué de moi, tu m’as dit des mensonges.', (260, -34), 380, 2.0), ('Maintenant, je te prie, indique-moi avec quoi il faut te lier.', (720, -46), 440, 2.2)][:1], ('px', 520, 118))
    c = B.case('p12-1', (690, 30, 960, 330), x=385, w=600); B.dit(c, [('Maintenant, je te prie, indique-moi avec quoi il faut te lier.', (214, 230), 350)], ('px', 566, 318))
    c = B.case('p12-1', (396, 225, 706, 615), x=15, w=600); B.dit(c, [('Si on me liait|avec des cordes|neuves, dont on|ne se fût|jamais servi,', (806, 170), 340), ('je deviendrais faible et je serais comme un autre homme.', (796, None), 350)], ('px', 372, 262), de=0)
    B.texte('Delila prit des cordes neuves, avec lesquelles elle le lia. Puis elle lui dit :', larg=640, apres=36)
    c = B.case('p12-2', (318, 285, 500, 520), x=15, w=560); B.dit(c, [(Q, (766, 220), 330)], ('px', 424, 286), 'cri')
    c = B.case('p12-2', (62, 215, 332, 590), x=385, w=600); B.recit('Or des gens se tenaient en embuscade dans une chambre.', c, 'cg', 360, dx=-370)
    c = B.case('p12-2', apres=64); B.recit('Et il rompit comme un fil les cordes qu’il avait aux bras.', c, 'bg', 420, dx=20, dy=36); B.bruit('CLAC !', c, 320, 110, 130, -8)
    B.y += 100; c = B.case('p12-3'); B.dit(c, [('Jusqu’à présent tu t’es joué de moi, tu m’as dit des mensonges. Déclare-moi avec quoi il faut te lier.', (590, -30), 480, 2.1)], ('px', 616, 296))
    c = B.case('p12-3', (290, 90, 686, 540), x=15, w=600); B.dit(c, [('Tu n’as qu’à|tisser les sept|tresses de ma tête|avec la chaîne|du tissu.', (804, 200), 340)], ('px', 372, 308))
    c = B.case('p12-4', (60, 270, 660, 780), apres=62); B.recit('Et elle les fixa par la cheville.', c, 'bc', 560, dy=28)
    B.y += 60; c = B.case('p12-4'); B.dit(c, [(Q, (690, 30), 420, 2.2)], ('px', 638, 218), 'cri')
    c = B.case('p12-5'); B.recit('Et il se réveilla de son sommeil, et il arracha la cheville du tissu et le tissu.', c, 'hg', 460); B.bruit('CRAAAC !', c, 752, 734, 134, -6)
    B.fin()
    return B, B.controle(['16:%d' % i for i in range(10, 15)], [('16:10', 'Delila dit à Samson:'), ('16:11', 'Il lui dit:'), ('16:13', 'Delila dit à Samson:'), ('16:13', 'Il lui dit:'), ('16:14', 'Puis elle lui dit:')])


def ch13():
    B = Bande(13, 'Le secret', 'Juges 16:15-20')
    B.y += 124; c = B.case('p13-1'); B.dit(c, [('Comment peux-tu dire : Je t’aime ! puisque ton cœur n’est pas avec moi ?', (430, -36), 470, 2.3)], ('px', 428, 156))
    c = B.case('p13-1', (370, 90, 640, 350), x=15, w=580); B.dit(c, [('Voilà trois fois|que tu t’es joué|de moi, et tu ne|m’as pas déclaré|d’où vient ta|grande force.', (789, 220), 350)], ('px', 446, 282))
    c = B.case('p13-1', (745, 20, 1160, 420), x=120, w=760, apres=76); B.recit('Comme elle était chaque jour à le tourmenter et à l’importuner par ses instances, son âme s’impatienta à la mort,', c, 'bc', 660, dy=44)
    B.texte('il lui ouvrit tout son cœur, et lui dit :', apres=100); c = B.case('p13-2'); B.dit(c, [('Le rasoir n’a point|passé sur ma tête,|parce que je suis|consacré à Dieu dès|le ventre de ma mère.', (690, 36), 480)], ('px', 474, 236))
    c = B.case('p13-2', (395, 115, 660, 420), x=15, w=600); B.dit(c, [('Si j’étais rasé,|ma force|m’abandonnerait,', (800, 180), 340), ('je deviendrais faible, et je serais comme tout autre homme.', (796, None), 350)], ('px', 372, 372), de=0)
    B.texte('Delila, voyant qu’il lui avait ouvert tout son cœur, envoya appeler les princes des Philistins, et leur fit dire :', larg=720)
    c = B.case('p13-2', (765, 215, 1010, 480), x=385, w=600); B.dit(c, [('Montez cette|fois, car il m’a|ouvert tout|son cœur.', (208, 200), 330)], ('px', 452, 306))
    B.nuit(120); c = B.case('p13-3'); B.recit('Et les princes des Philistins montèrent vers elle, et apportèrent l’argent dans leurs mains.', c, 'hg', 440, mini=(432, 200))
    c = B.case('p13-4'); B.recit('Elle l’endormit sur ses genoux.', c, 'hg', 420, mini=(340, 104))
    c = B.case('p13-4', (400, 440, 760, 790), x=100, w=800, apres=76); B.recit('Et ayant appelé un homme, elle rasa les sept tresses de la tête de Samson, et commença ainsi à le dompter.', c, 'bc', 680, dy=44)
    c = B.case('p13-4', (585, 768, 985, 883), apres=62); B.recit('Il perdit sa force.', c, 'bc', 460, dy=30, corps=32)
    c = B.case('p13-4', (560, 160, 815, 420), x=15, w=600); B.recit('Elle dit alors :', c, 'hg', 320, dx=640, dy=40); B.dit(c, [(Q, (800, 270), 320)], ('px', 404, 262))
    B.texte('Et il se réveilla de son sommeil, et dit :', x=30, ancre='hg', apres=62); c = B.case('p13-5'); B.dit(c, [('Je m’en tirerai|comme les autres fois,|et je me dégagerai.', (540, 34), 440, 2.2)], ('px', 324, 222))
    c = B.case('p13-5', (232, 150, 472, 350), x=150, w=700, apres=30); B.texte('Il ne savait pas que l’Éternel s’était retiré de lui.', larg=760, corps=32, apres=40); B.fin()
    return B, B.controle(['16:%d' % i for i in range(15, 21)], [('16:15', 'Elle lui dit:')])


def ch14():
    B = Bande(14, 'Dans la prison de Gaza', 'Juges 16:21-25')
    B.nuit(140); B.texte('Les Philistins le saisirent, et lui crevèrent les yeux ;', avant=70, apres=90, larg=560, corps=33)
    c = B.case('p14-1'); B.recit('ils le firent descendre à Gaza,', c, 'hg', 460)
    c = B.case('p14-2', (440, 470, 860, 780), apres=62); B.recit('et le lièrent avec des chaînes d’airain.', c, 'bc', 660, dy=28)
    c = B.case('p14-2'); B.recit('Il tournait la meule dans la prison.', c, 'hg', 400, mini=(328, 118))
    c = B.case('p14-3', apres=44); B.recit('Cependant les cheveux de sa tête recommençaient à croître, depuis qu’il avait été rasé.', c, 'hg', 400, dx=24, dy=30)
    B.texte('Or les princes des Philistins s’assemblèrent pour offrir un grand sacrifice à Dagon, leur dieu, et pour se réjouir. Ils disaient :', larg=760)
    c = B.case('p14-4', (280, 0, 1152, 411)); B.dit(c, [('Notre dieu a livré|entre nos mains Samson,|notre ennemi.', (262, 118), 400)], (424, 374))
    B.texte('Et quand le peuple le vit, ils célébrèrent leur dieu, en disant :', x=30, ancre='hg', larg=560, apres=196)
    c = B.case('p14-4', (0, 392, 270, 604)); B.dit(c, [('Notre dieu a livré entre nos mains notre ennemi, celui qui ravageait notre pays, et qui multipliait nos morts.', (560, -66), 560, 2.4)], ('px', 690, 372))
    B.texte('Dans la joie de leur cœur, ils dirent :', x=30, ancre='hg', apres=132); c = B.case('p14-5', (742, 262, 1152, 610)); B.dit(c, [('Qu’on appelle|Samson, et qu’il|nous divertisse !', (250, 4), 330)], ('px', 388, 318), 'cri')
    c = B.case('p14-5'); B.recit('Ils firent sortir Samson de la prison, et il joua devant eux.', c, 'hg', 480)
    c = B.case('p14-5', (430, 280, 750, 700), x=170, w=660, apres=64); B.recit('Ils le placèrent entre les colonnes.', c, 'bc', 620, dy=30)
    B.fin()
    return B, B.controle(['16:%d' % i for i in range(21, 26)], [])


def ch15():
    B = Bande(15, 'Souviens-toi de moi', 'Juges 16:26-31')
    B.texte('Et Samson dit au jeune homme qui le tenait par la main :', larg=720, apres=34)
    c = B.case('p15-1'); B.dit(c, [('Laisse-moi, afin que je puisse toucher les colonnes sur lesquelles repose la maison et m’appuyer contre elles.', (724, 150), 440)], ('px', 480, 326))
    c = B.case('p15-1', (657, 430, 893, 580))
    c = B.case('p15-2'); B.recit('La maison était remplie d’hommes et de femmes ; tous les princes des Philistins étaient là,', c, 'hg', 440, mini=(274, 88))
    c = B.case('p15-2', (400, 12, 1060, 245), apres=80); B.recit('et il y avait sur le toit environ trois mille personnes, hommes et femmes, qui regardaient Samson jouer.', c, 'bc', 680, dy=50)
    B.nuit(130); B.texte('Alors Samson invoqua l’Éternel, et dit :', apres=30); c = B.case('p15-3')
    B.dit(c, [('Seigneur Éternel !|souviens-toi de moi,|je te prie ;', (211, 126), 330)], ('px', 440, 214), 'priere', corps=30); B.dit(c, [('ô Dieu ! donne-moi de la force seulement cette fois,', (794, 126), 330)], ('px', 562, 214), 'priere', corps=30)
    c = B.case('p15-3', (440, 145, 720, 405), x=15, w=600); B.dit(c, [('et que|d’un seul coup|je tire vengeance|des Philistins|pour mes deux|yeux !', (806, 220), 330)], ('px', 428, 262), 'priere')
    B.texte('Et Samson embrassa les deux colonnes du milieu sur lesquelles reposait la maison, et il s’appuya contre elles ;', larg=740)
    a, b = B.rang([('p15-3', (60, 300, 372, 570)), ('p15-3', (788, 300, 1100, 570))], apres=66); B.recit('l’une était à sa droite,', a, 'bc', 420, dy=26); B.recit('et l’autre à sa gauche.', b, 'bc', 420, dy=26)
    B.y += 128; c = B.case('p15-4', (320, 330, 832, 603)); B.dit(c, [('Que je meure|avec les|Philistins !', (500, -50), 460, 3.0)], ('px', 500, 72), 'cri', retrait=2)
    c = B.case('p15-4'); B.recit('Il se pencha fortement,', c, 'hg', 420); B.bruit('CRAC !', c, 172, 672, 124, -8); B.bruit('CRAC !', c, 832, 676, 124, 7)
    c = B.case('p15-5'); B.recit('et la maison tomba sur les princes et sur tout le peuple qui y était.', c, 'hg', 460); B.bruit('BRRROUM !', c, 560, 470, 165, -6)
    B.texte('Ceux qu’il fit périr à sa mort furent plus nombreux que ceux qu’il avait tués pendant sa vie.', avant=60, apres=70, larg=620, corps=31)
    B.jour(130); c = B.case('p15-6'); B.recit('Ses frères et toute la maison de son père descendirent, et l’emportèrent.', c, 'hg', 460, mini=(362, 116))
    c = B.case('p15-6', (828, 225, 1109, 425), x=60, w=880, apres=80); B.recit('Lorsqu’ils furent remontés, ils l’enterrèrent entre Tsorea et Eschthaol dans le sépulcre de Manoach, son père.', c, 'bc', 700, dy=50)
    c = B.case('p15-6', (430, 45, 1100, 300), apres=66); B.recit('Il avait été juge en Israël pendant vingt ans.', c, 'bc', 700, dy=30, corps=31)
    B.fin()
    return B, B.controle(['16:%d' % i for i in range(26, 32)], [('16:30', 'Samson dit:')])


if __name__ == '__main__':
    import time
    for n in sys.argv[1:] or ('10', '11', '12', '13', '14', '15'):
        t = time.time(); B, A = globals()['ch' + n](); print('chapitre', n, B.sauver(), round(time.time() - t), 's', '— rien à signaler' if not A else ''); [print('   !', a) for a in A]
