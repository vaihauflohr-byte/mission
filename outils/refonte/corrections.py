"""Unités revues à la main (paragraphes partagés, dernière page, styles de l'original)."""
def puce(t, r):
    return f'<tr><td class="m"><span>•</span></td><td><div><span class="t">{t}</span> {r}</div></td></tr>'

def lettres(items, marques='abc'):
    return '<table>' + ''.join(f'<tr><td class="m"><span>{m}.</span></td><td><div>{t}</div></td></tr>' for m, t in zip(marques, items)) + '</table>'

CORR = {
 'vj-01': {
  '2.32': 'Quand vous pensez à la façon dont l’humanité est passée du cheval aux voyages dans l’espace au cours des cent dernières années, vous reconnaissez que la prophétie de Daniel s’est accomplie !',
  '3.00': 'Et quand Daniel parlait d’un accroissement de la connaissance, il était bien loin d’imaginer la « surcharge d’informations » à laquelle la plupart d’entre nous ont affaire dans le monde d’aujourd’hui. Les prophéties de Daniel sont des preuves frappantes que le Christ vient bientôt ; mais il y a encore d’autres signes à considérer.',
 },
 'pv-02': {
  '3.30': 'Vous avez besoin de votre Parent céleste. Votre Père qui est au ciel vous protégera, vous guidera',
  '3.01': 'et vous relèvera quand vous trébucherez et tomberez.',
 },
 'vj-11': {
  '3.31': {'html': lettres([
    'Votre corps, votre esprit et vos émotions ont besoin d’un repos régulier.',
    'Votre Seigneur est le Créateur, et vous exprimez votre foi en lui comme Créateur en vous reposant le jour qu’il a fixé.',
    'Votre Seigneur est celui qui sauve du péché. Vous ne pouvez pas gagner le ciel par vos « œuvres ». Vous devez vous « reposer » sur lui pour qu’il vous sauve. Vous vous reposez donc le jour de son sabbat pour exprimer votre foi en lui comme votre Sauveur.'])},
 },
 'vj-13': {
  '2.36': 'Mettre son royaume à la première place<br>Ne pas s’inquiéter',
 },
 'vj-14': {
  '2.11': 'LA NOURRITURE', '3.22': 'LA BOISSON', '3.11': 'LES VÊTEMENTS',
 },
 'pv-05': {
  '1.01': 'Vous grandissez !<br>Comment le savoir ?',
  '4.07': 'Tout au long du chemin, Dieu vous aidera,<br>de sorte que',
  '4.08': 'vos <span class="m">ACTES</span> découleront de votre <span class="m">AMOUR</span>, qui découle de ce que vous <span class="m">RESTEZ</span> avec lui.',
 },
 'pv-07': {
  '1.01': 'En grandissant, vous aurez<br>besoin d’amis',
  '2.23': '8. Quelles sont ces caractéristiques ? Apocalypse 12:17 (dernière partie)',
  '3.10': '10. Mais qui est la tête de l’Église ? Éphésiens 5:23',
  '3.13': '(Pour lire davantage : Colossiens 1:18)',
  '4.02': 'Que veut dire PRENDRE VIE<br>avec Jésus ?',
  '4.39': 'Église adventiste du septième jour de Papatoetoe',
  'zones': {
   ('4', 0): (None, '<table>' + ''.join((
     puce('VOUS ÊTES NÉ DE NOUVEAU', 'par la grâce de Dieu, par la foi en Jésus-Christ.'),
     puce('VOUS ÊTES UN BÉBÉ', 'qui trébuchera et tombera en apprenant à marcher. Mais Jésus vous relèvera, vous pardonnera et vous remettra sur vos pieds.'),
     puce('VOUS AUREZ FAIM ET SOIF', 'de justice, et vous trouverez vos besoins comblés en étudiant chaque jour la Parole de Dieu.'),
     puce('VOUS APPRENDREZ À PARLER', 'à Dieu, par la prière, chaque jour.'),
     puce('VOUS OBÉIREZ À DIEU', 'et commencerez à produire les fruits de l’obéissance dans votre vie, grâce à votre union avec lui.'),
     puce('VOUS EXERCEREZ VOTRE AMOUR', 'en témoignant aux autres de la bonne nouvelle du salut.'),
     puce('ET VOUS AUREZ LA JOIE DE GRANDIR', 'dans une communauté d’autres chrétiens.'))) + '</table>'),
   ('4', 1): (None, '<div class="h">MAIS NE VOUS ARRÊTEZ PAS LÀ : CONTINUEZ À GRANDIR !</div><div class="p g">Comment pouvez-vous continuer à grandir ?</div>'
     '<div class="h g">1. CONTINUEZ À ÉTUDIER LA BIBLE CHAQUE JOUR.</div><div class="p">Il existe d’autres cours d’étude à domicile, qui peuvent vous faire avancer dans un programme méthodique d’apprentissage spirituel. Renseignez-vous auprès de votre conseiller.</div>'
     '<div class="h g">2. CONTINUEZ À PRIER CHAQUE JOUR.</div>'
     '<div class="h g">3. CHERCHEZ UN GROUPE BIBLIQUE DE MAISON OU UN GROUPE DE VIE AUQUEL VOUS POUVEZ VOUS JOINDRE.</div><div class="p">Votre conseiller pourra peut-être vous aider à trouver un groupe qui vous plairait.</div>'
     '<div class="h g">4. CHERCHEZ UNE ÉGLISE ET COMMENCEZ À Y ALLER RÉGULIÈREMENT.</div>'
     '<div class="v g2">Le souhait de Dieu pour vous :</div><div class="p g">« Le Dieu de toute grâce, qui vous a appelés en Jésus-Christ à sa gloire éternelle, après que vous aurez souffert un peu de temps, vous perfectionnera lui-même, vous affermira, vous fortifiera, vous rendra inébranlables. » 1 Pierre 5:10</div>'),
  },
 },
 'vj-05': {
  '1.01': 'Où êtes-vous après la mort ?',
  '2.28': 'C’est précisément ce qu’enseigne la Bible. Quand le souffle de vie est enlevé, la vie cesse d’exister. « Les mots hébreux et grecs dont nous tirons nos mots anglais <i>soul</i> (âme) et',
  '3.00': '<i>spirit</i> (esprit) se trouvent quelque 1 700 fois dans la Bible… Dans aucune des 1 700 occurrences de ces mots originaux pour âme et esprit, l’un ou l’autre n’est dit immortel, ne mourant jamais, impérissable, indestructible, perpétuel, éternel, ou en possession de l’immortalité. Les morts ne sont pas non plus présentés comme capables d’une existence consciente en dehors du corps. »',
  '3.04': '(Arthur G. Lickey, <i>God Speaks to Modern Man</i>, Washington DC, Review and Herald Publishing Assn, 1952, p. 489)',
 },
 'vj-09': {
  '3.06': '1. Le jugement d’instruction', '3.11': '2. Le jugement de révision', '3.13': '3. Le prononcé du jugement',
  '3.08': 'C’est comme une audience préliminaire, pour décider s’il y a une accusation contre nous. Il a commencé en 1844 et se poursuit jusqu’à ce que le Christ vienne la seconde fois.',
  '3.12': 'Il y a un examen par un jury, pour établir le degré de culpabilité et prescrire le châtiment. Il a lieu pendant les mille ans.',
  '3.15': 'C’est la phase de la « sentence » du jugement, et elle a lieu à la fin des mille ans.',
  '2.17': 'Quatre empires mondiaux<br>Dix royaumes<br>Un royaume très puissant<br>Le jugement commence. Dieu établit son royaume (seconde venue de Jésus)',
  '3.18': 'À noter : le reste de cette leçon ne traitera que de la première phase du jugement.',
 },
 'vj-12': {
  '2.24': '« Luc (l’auteur des Actes) a rapporté 84 services de sabbat (après l’ascension du Christ), et une seule réunion le premier jour, celle dont il est question dans le texte ci-dessus. »',
  '2.27': '(Arthur G. Lickey, <i>God Speaks to Modern Man</i>, Washington DC, Review &amp; Herald Publishing Assn., 1952, p. 430)',
  '3.13': 'Quel est le jour du sabbat ?',
  '3.15': 'Le samedi est le jour du sabbat.',
  '3.18': 'Pourquoi observons-nous le dimanche au lieu du samedi ?',
  '3.22': 'Nous observons le dimanche au lieu du samedi parce que l’Église catholique a transféré la solennité du samedi au dimanche.',
 },
 'vj-07': {
  'zones': {
   ('1', 0): (None, 'Un homme peut aller au ciel<br>Sans santé<br>Sans richesse<br>Sans gloire<br>Sans grand nom<br>Sans instruction<br>Sans gros revenus<br>Sans culture<br>Sans amis<br>Sans mille autres choses<br>Mais il ne peut jamais aller au ciel<br>Sans le Christ<br><br>– Texte choisi –'),
  },
  '2.00': 'Dans la même idée, quelqu’un a dit un jour : « Il n’y a qu’une seule échelle pour monter au ciel : la croix. » Mais quels sont les échelons de cette échelle ? Comment pouvez-vous être sûr de connaître Jésus ?',
 },
}
