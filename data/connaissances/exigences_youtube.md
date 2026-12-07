# Exigences YouTube pour garder la monétisation (relevé du 07/12/2026)

À relire avant tout changement de format. À revérifier à chaque bilan : ces règles bougent.

## Règles officielles
- Règles de monétisation (https://support.google.com/youtube/answer/1311392) : pas de contenu « générique ou
  répétitif » (vidéos très proches avec peu de commentaire ou de variation, diaporamas pauvres, contenu IA tiré d'un
  gabarit sans apport propre), pas de contenu réutilisé sans transformation, pas de contenu « insatisfaisant » ; les
  personnages IA qui parlent de sujets sensibles sont visés. L'examinateur regarde le thème, les vidéos les plus vues,
  les plus récentes, celles qui font le plus d'heures, les titres, miniatures, descriptions et la page « À propos ».
- Contenu IA réaliste (https://support.google.com/youtube/answer/14328491) : à déclarer ; l'oubli répété peut faire
  suspendre le programme partenaire. Scripts, miniatures et infographies n'ont pas à l'être.
- Annonceurs (https://support.google.com/youtube/answer/6162278) : la guerre racontée sans images choquantes, dans un
  cadre éducatif, garde la publicité ; titres et miniatures comptent.
- Aucune règle officielle sur les images de banque ni de pourcentage maximal.

## Ce que le pilote impose (code : pipeline/exigences.py, pipeline/sensibles.py, pipeline/securite.py)
1. Contrôle final, contrôle monétisation ou vérification des faits en panne → vidéo privée, contrôle de Claude.
2. Événement central non confirmé par les sources → vidéo privée, contrôle de Claude.
3. Le Gardien n'invente aucune preuve ; plus de phrases d'ouverture et de fin toutes faites.
4. Titres : pas trois « Sujet : accroche » d'affilée, pas « secret/caché » deux fois de suite.
5. Description : plus de « Faits vérifiés » ; Pexels/Pixabay cités seulement s'ils sont utilisés.
6. Mention « contenu IA » (containsSyntheticMedia) conservée à la mise en ligne différée.

## Faiblesses connues (à traiter)
- Part d'images de banque élevée dans les longues (48 à 71 %) : risque « générique ». Piste : images réelles du sujet
  (Wikipédia / Commons) avec plusieurs cadrages, schémas animés maison, reconstitutions signalées à l'écran.
- Même voix, même musique de fond et même mise en page de miniature d'une vidéo à l'autre.
- Le vérificateur n'a pas la recherche web : il juge sur Wikipédia et les titres d'actualité.
