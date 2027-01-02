# Journal du projet « Faits Cachés »

Entrées complètes depuis le 12/12/2026 17 h 50 ; 06/12 → 12/12 matin : index ci-dessous + `docs/journal_archive.md` ; avant le 06/12 : même fichier (partie haute). À lire avec `CLAUDE.md`.
Chaque session Claude ajoute ses décisions en bas, datées.

## Repères

| Quoi | Valeur |
|---|---|
| Chaîne | « Faits Cachés », @faits.caches, ID `UCOWGwdi0pCDClfHvHmMwDpw` (ex-« POV Histoire ») |
| Dépôt | github.com/anth0nyhra09/pilote-youtube (public, GitHub Actions gratuit) |
| Telegram | bot @FaitsCachesPiloteBot (alertes, bilans du dimanche soir) |
| Guide d'installation | doc Claude « POV Histoire — Installer le pilote automatique » : https://claude.ai/artifact/7JyvMdUv1HTz6PEJESLj4z |
| Tâche programmée | « Bilan hebdo chaîne Faits Cachés », dimanche + rattrapage lun/mar/mer, 19 h 47 (Paris, depuis le 06/12), id `trig_013et8tFkr8w6k1wTH2NHrQg` |
| Secrets GitHub | GEMINI_API_KEY, CF_ACCOUNT_ID, CF_API_TOKEN, PEXELS_API_KEY, PIXABAY_API_KEY, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (valeurs jamais écrites ailleurs) |

## Ce qu'Anthony veut (ses mots, résumés)
- Un revenu complémentaire, depuis son téléphone, sans avancer d'argent, sans y passer de temps. Ni sa voix ni son visage.
- Un système 100 % autonome et gratuit (améliorations payantes plus tard, payées par les revenus). Claude fait tout.
- **Objectif principal : la monétisation le plus vite possible.** Priorité aux vidéos longues. « Tout est autorisé » :
  réduire le rythme, s'adapter aux stats, étudier les autres chaînes, faire des bilans.
- Le système doit apprendre, se corriger, ne jamais refaire une erreur, s'adapter à ce qui marche.
- Chaque vidéo doit faire plus de vues que la précédente.
- Se démarquer ; pas attaché à l'histoire si un autre sujet marche mieux (changer l'identité si nécessaire).
- Un présentateur récurrent (le Gardien), animé : postures différentes, interventions pertinentes.
- Réponses en français, courtes, pour téléphone.

## Pièges techniques déjà rencontrés
- Gemini gratuit : la recherche Google intégrée (grounding) est refusée ; modèles qui marchent : 3.5-flash,
  3-flash-preview, 3.1-flash-lite. Gemini peut regarder une vidéo YouTube publique (fileData + videoMetadata).
- Cloudflare FLUX.2 klein : `seed` + image de référence `input_image_0` = même personnage d'une image à l'autre,
  mais la référence impose aussi la pose (d'où la clé `reference` par posture). ~625 neurones par image 1920×1080.
- YouTube : les heures de Shorts ne comptent pas pour les 4 000 h ; search.list coûte 100 unités de quota.
- Deux tests lancés en même temps se marchent dessus ; un test tué en plein milieu ne restaure rien.

## Index des entrées archivées (06/12 → 12/12, texte intégral dans `docs/journal_archive.md`, section « Entrées du journal du 06/12 au 12/12/2026 »)
Rien n'est supprimé : chercher le titre avec `grep -n "titre" docs/journal_archive.md`. Ne lire que l'entrée utile.

- 06/12/2026 (17 h 40) — Objectif de croissance : abonnés ×2 chaque semaine (décision d'Anthony)
- 06/12/2026 (18 h) — Règle : Anthony n'a jamais à intervenir pour les chiffres (décision d'Anthony)
- 06/12/2026 (18 h 40) — Tous les bilans passent au dimanche soir, après le Short (décision d'Anthony)
- 06/12/2026 (18 h 50) — Audit des tâches programmées Claude : regroupement (demande d'Anthony)
- 06/12/2026 (19 h 10) — Le bilan part à l'issue du Short du dimanche (décision d'Anthony)
- 06/12/2026 (bilan hebdo Claude) — premier bilan du dimanche soir, restitution en PDF
- 06/12/2026 (21 h 15) — Longues plus vives et flash d'abonnement du Gardien (décision d'Anthony : « on teste »)
- 06/12/2026 (nuit) — crash test du flash : bloqué à 3/10, causes trouvées et corrigées
- 06/12/2026 (23 h 30) — Crash test « Débarquement 1944 » bloqué : vraie cause, correctifs, audit (demande d'Anthony)
- 06/12/2026 (23 h 30) — Sujets sensibles : contrôle de Claude OBLIGATOIRE avant toute publication (décision d'Anthony)
- 07/12/2026 — Liens sous les Shorts non cliquables (signalé par Anthony)
- 07/12/2026 (13 h 39) — « Vidéo associée » : prévu ce soir avec Chrome (Anthony)
- 07/12/2026 (13 h 45) — Idée d'une 2e chaîne d'humour animalier (à l'étude, rien de décidé)
- 07/12/2026 (14 h 30) — Lien cliquable automatique depuis les Shorts (Anthony : « il y a un moyen, trouve-le »)
- 07/12/2026 (14 h 36) — Hashtag : page vide, retiré des commentaires
- 07/12/2026 (15 h 50) — Images de banque et monétisation : règles vérifiées, remplacement proposé (en attente d'Anthony)
- 07/12/2026 (17 h) — Demande d'Anthony : une réserve de vidéos + un protocole remis au propre
- 07/12/2026 (17 h) — Exigences YouTube : pilote durci (Anthony : « modifie tout en ce sens »)
- 07/12/2026 (18 h 45) — Pourquoi les Shorts ont été bloqués, et correctif (demande d'Anthony)
- 07/12/2026 (19 h 25) — Crash test de validation de 19 h 20 : volontairement NON lancé
- 07/12/2026 (19 h 30) — Pourquoi autant d'erreurs de publication aujourd'hui, et ce qui change (demande d'Anthony)
- 07/12/2026 (19 h 45) — « Vidéo similaire » posée sur 7 Shorts (Claude in Chrome, Anthony a ouvert Chrome)
- 07/12/2026 — Ménage dans les agents (37 → 31)
- 07/12/2026 (soir) — Feuille de route du dimanche
- 07/12/2026 (soir) — Une semaine d'avance : « go » d'Anthony, codé sur la branche `une-semaine-avance`
- 07/12/2026 (nuit) — Semaine d'avance prête sur la branche `une-semaine-avance`, pas encore en service
- 08/12/2026 — Longue « Musée d'Orsay » refusée par Claude (xIp6Ib25e6g), images corrigées
- 08/12/2026 — Vidéos refusées : supprimées, plus gardées en privé
- 08/12/2026 (après-midi) — Ratés des contrôles : réparer au lieu de jeter (Anthony : « le code n'est pas assez bon »)
- 08/12/2026 (17 h-18 h) — Audit demandé par Anthony (sous-agent, lecture seule)
- 09/12 (midi) — outil retoucher, Orsay refusée, sources Wikipédia
- 09/12 (12 h) — Short Concorde : contrôle trop faible
- 09/12 (14 h) — contrôle drastique (Anthony : « raison de ban de la chaîne »)
- 09/12 (14 h 10) — relecture du Short Louis XVI (directive 16)
- 09/12 (14 h 20) — Short Louis XVI : la planche à 6 captures ne montrait que 8 plans sur 22 (relecture n° 2)
- 09/12 (15 h 10) — relecture n° 2 du Short Louis XVI, refus d'Orsay appliqué
- 09/12 (15 h) — règle d'Anthony : corrigeable ou supprimée tout de suite (directive 17)
- 09/12 (16 h 55) — relecture n° 3 du Short Louis XVI `z2OCDatjmT8` : REFUSÉ (voix off)
- 09/12 (17 h 55) — état des lieux de fin de journée (demande d'Anthony : « je ne veux rien perdre »)
- 10/12 (10 h 55) — relecture de 10 h 47 : 3 vidéos refusées (supprimées), rien ne sort ce soir pour l'instant
- 10/12 (13 h 47) — relecture : Short Jean Gabin refusé ; Shorts d'époque désormais 100 % archives Commons
- 10/12 (17 h) — relecture de 16 h 47 : rien à relire, aucune vidéo ce soir ; passage de 15 h 17 perdu (corrigé)
- 11/12 (10 h 53) — relecture de 10 h 47 : 3 Shorts refusés (supprimés), rien de prêt pour ce soir à cette heure
- 11/12 (11 h 30) — Shorts sur un fait réel daté, même récent : photos d'archive Commons seules (plus de fausse personne réelle en IA)
- 11/12 (13 h 55) — relecture de 13 h 47 : Short Concorde et longue Michel-Ange refusés (supprimés)
- 11/12 (17 h 05) — relecture de 16 h 47 : Shorts General Sherman et Concorde refusés (supprimés), pas de Short ce soir
- 11/12 (17 h 15) — Directive 18 (Anthony) : « chaque erreur = audit du code + corrections » ; code FERMÉ par défaut
- 12/12 (matin) — Longue et Short du jour en échec : quota gaspillé et archives réutilisées (directives 14 et 18)
- 12/12 (12 h) — Les quotas « épuisés » ne l'étaient pas pour la journée
- 12/12 (13 h) — Relance de 12 h 31 : quota réellement vide, longue refusée au texte

## 12/12 (17 h 50) — Mode économe (Anthony : « les contrôles me prennent tous mes quota Claude, aucune vidéo ne sort »)
- Tâche de contrôle : 3 passages (10 h 47, 13 h 47, 16 h 47) → 1 seul à 16 h 47, arrêt immédiat s'il n'y a rien à relire.
- Plus de sous-agents ni d'audits complets sans sa demande (directive 19).
- Blocage du 12/12 : quota gratuit Gemini épuisé (20 demandes/jour/modèle) et Short noté 5/10 ; aucune vidéo arrivée jusqu'à la relecture Claude.

## 12/12 (16 h 47 → 17 h 50) — relecture : rien à relire ; Short de 15 h 31 bloqué à 5/10, causes corrigées (directive 18)
- Relecture : aucune vidéo en attente ni d'avance (`data/controle_claude/` inchangé). Ce soir : ni longue ni Short (4 échecs chacun dans la journée, quotas forts épuisés ; directive 15). La longue de 15 h 40 a échoué faute de modèle fort (quota, pas un défaut de code).
- Short Marie Curie (15 h 31, bloqué avant l'envoi, comme prévu) : titre « carnets toxiques » jamais expliqué ; appel final « chaque lieu célèbre… » pour des carnets ; portraits répétés. Causes : (1) la promesse du titre à l'écran n'était contrôlée qu'après voix, images et montage ; (2) l'appel et l'accroche du modèle « coulisses » supposaient un lieu (même faute que « Chaque monument… » sur le Sherman) ; (3) mots maximum calculés à 3,0 mots/s alors que la voix en fait 2,4 à 3,0 : 126 mots → 53 s, 26 plans pour 18 photos.
- Corrections : le vérificateur juge le titre (`titre_tenu`) avant la voix, réécriture ciblée, au pire titre neutre (nom du sujet) sans perdre le Short ; texte raccourci AVANT la vérification (la réponse au titre ne disparaît plus après) ; maximum 115 mots (`voix.debit_reel: 2.7`), rappelé aux réécritures ; appel et accroche « coulisses » valables pour un objet.
- Vérifié : tests des 3 défauts ajoutés (`test_ferme`), tous les `tests/test_*.py`, simulations Short et longue, `data/` intact. 1er audit en lecture seule : 10 points, corrigés (sauf le « trop long » non bloquant après réécriture, laissé pour économiser le quota) ; 2e audit : 3 points (simulation cassée, consigne de bande-annonce, titre coupé), corrigés et revérifiés par les tests, sans 3e audit. Ces 2 audits ont été faits avant l'arrivée de la directive 19 ; plus de sous-agent ensuite.
- À voir sur le prochain Short : durée réelle (35 à 48 s attendues).

## 12/12 (17 h 55) — Plus de sorties (Anthony : « OK passe à 8 », « épuiser les quotas Gemini c'est impensable »)
- `note_minimale` 9 → 8 ; `relecture_claude_toutes: false` : seuls les sujets sensibles attendent Claude (directive 20).
- Quota Gemini : 8 essais ratés le 12/12 (4 longues, 4 Shorts), 0 vidéo. Limite par jour et par type : 3 (4 après 15 h) → 2 (3 après 15 h).
- Risque accepté : erreurs en ligne possibles (les Shorts à 8/10 refusés le 11/12 avaient des faits faux).

## 13/12 (19 h 35) — 0 vidéo : répétitions d'images corrigées
- 5 essais : Short Concorde 5/10 puis 7/10 (« plans identiques répétés », 24 plans pour 18 photos) ; longue Concorde « 42 plans réutilisés sur 122 » ; longue Peugeot 205 (vérificateur en panne) ; Short Miss France (prémisse douteuse).
- Corrigé : Short = jamais deux plans avec la même image (`montage.sans_repetition`, plans jusqu'à 4,5 s) ; longue = une reprise allonge le plan voisin (`montage_long.fondre_reprises`, jusqu'à 10 s). Test `test_sans_repetition`, simulations Short et longue OK.
- Non traité : vérificateur en panne, sujet à prémisse douteuse.

## 13/12 (19 h 55) — Demande d'Anthony : sortir le Short Miss France, puis la longue Peugeot 205
- Cause commune : vérification faite sur le mauvais article (« miss univers » pour Miss France, « peugeot » pour la 205). Corrigé : `tendances.wiki_coherent`.
- `data/sujets_forces.json` : sujet demandé, avant le veilleur, jusqu'à la date indiquée (Short jusqu'au 16/12, longue jusqu'au 19/12). Gagnante vérifiée : Shana Mendes (France 24, 13/12).
- Short lancé le 13/12 au soir ; longue au créneau du mardi 15/12.

## 13/12 (20 h 05) — Short Miss France fabriqué puis bloqué à 4/10
- Bonne page vérifiée, mais seulement 4 photos Commons différentes sur 13 plans (14 rejets sur 18 au contrôle image), voix 6/10. Non publié.
- Retiré des sujets demandés pour ne pas brûler le quota demain avec le même résultat. Longue Peugeot 205 toujours demandée.

## 13/12/2026 (bilan hebdo Claude) — chaîne à l'arrêt depuis le 07/12
- Chiffres : 22 abonnés (cible ×2 36, écart −14 ; cible 20/12 : 72) ; palier 1 : 22/500, 1,2 h/3 000 h ; jalon 31/12 en retard. Shorts 7 j : 2 594 vues, +3 ; longues : 40 vues, +1.
- Production : 1 sortie sur 10 prévues. 33 essais du 08 au 13/12 : 14 refusés à la relecture, 8 bloqués par le contrôle, 11 échecs. Réserve vide (0/7 Shorts, 0/3 longues), rien en attente.
- Longues de plus de 72 h (MSM, Titanic, Notre-Dame : 88, 13, 6 vues) : trop peu pour juger le cap des sujets et `qualite_longues`. Proposé à Anthony : prolonger `gel_sujets` jusqu'au 31/12 (non appliqué sans sa réponse). Flash : pas de courbe de rétention ; flash sur les Shorts proposé après la reprise des sorties.
- Consignes (`data/algorithme/analyse.json`) : veilleur, programmateur, programmateur_satellite complétés (sujets connus ET riches en photos libres) ; corrigé « rejet de monétisation » (risque seulement), « épingler le lien » (impossible), « publier moins ».
- Code : `pipeline/algorithme.py` relève aussi l'âge du public des Shorts, des longues et des abonnés (question du 06/12) ; `test_algorithme` OK. Simulations non relancées (fabrication inchangée).
- Bilan GitHub lancé à la main à 19 h 48 (Short du jour bloqué : il n'attendait que le filet de 21 h 15). `verif-youtube` : OK, autorisation durable.
- Vu : autopsie avec vidéos refusée par Gemini (403), repli sur les chiffres, cause non cherchée. Étude vidIQ des tendances non refaite (facultative).

## 13/12/2026 — Cap des sujets gardé jusqu'à nouvel ordre
- Anthony : « Oui on garde jusqu'à nouvel ordre ». `gel_sujets.jusqu_au` = 2099-12-31 (sans fin). Rythme inchangé. Lui seul lève le cap.

## 13/12 (20 h 30) — Photos comptées AVANT de dépenser le quota
- Un sujet illustré par les seules archives est écarté s'il n'a pas 15 photos libres (Short) ou 40 (longue) : `medias.assez_de_photos` (veilleur, programmateur, sujet demandé). Gratuit, sans Gemini.
- Après le contrôle image, un Short d'époque avec moins de 10 photos différentes s'arrête (avant : 4).
- Vérifié en tests et simulations seulement : Commons est inaccessible d'ici, premier essai réel le 14/12.

## 13/12/2026 23 h 30 — Retour aux réglages du début décembre, avec contrôle et réparation (Anthony)
- Demande : remettre les images IA « si elles sont correctes » et les paramètres d'avant le blocage, avec contrôle et réparation.
- Fait (directive 21) : IA sur sujets datés (sans personne réelle, relecture Claude) ; note / phrase vague / voix ne bloquent
  plus ; phrases non sourcées retirées ; 2 réparations d'images ; photos minimum 4 (Short) / 15 (longue).
- Conservé : sujets sensibles, faits vérifiés, pas de vidéo de banque sur un sujet daté, modèles forts, 2 essais par jour.
- Tests ciblés et simulations Short + longue OK. Aucune preuve en réel : 1er essai le 14/12 à 9 h 13. Pas d'audit (directive 19).
- 13/12 23 h 26 : Anthony autorise le contrôle à 14 h 47 et 16 h 47 (avant la limite de 15 h) ; tâche programmée modifiée.

- 14/12 14 h 50 : Short Tour de Pise REFUSÉ et supprimé (voix off : « armature interne en acier » en 1998, « pieux de 15 m », 60 m3, 31 millions — faux ou non fiables). Jour libéré, le pilote le refait.
- Cause probable : faits repris de la page Wikipédia française sans 2e source. À traiter (pas d’audit en mode économe).
- 14/12 15 h 25 : cause corrigée (Tour de Pise) : le vérificateur (Short et longue) reçoit aussi Wikipédia anglais ; détail contesté entre les deux = retiré. Test `tests/test_source_croisee.py` + simulations OK, pas encore vu en réel.
- 14/12 : directive 22 (Anthony) : toute erreur qui bloque la publication est corrigée dans le code, aussi pendant les contrôles.
- 14/12 17 h : Short Tour de Pise (nydxtIH-3rE) validé, programmé 18 h 30 : dépannage d’un jour (modèles légers, voix off écrite par Claude), 3 passes de retouche (cathédrale, manchots).
- À surveiller le 15/12 : la longue n’est pas prête (quota) ; la double source peut retirer trop de phrases. Manchots (homonyme « rocher Tour de Pise ») écartés par le code : `tests/test_homonyme.py`.
- 14/12 17 h 35 : cadrage corrigé (Short Tour de Pise : plans sur la seule cathédrale) : pour un Short, photos Commons verticales d'abord, recherche et retouche. `tests/test_cadrage.py` + simulation Short OK, pas encore vu en réel.
- Tests déjà en échec avant ce correctif, non traités : `test_parfaite.py`, `test_quotas_et_reserve.py` (cas « sans modèle fort »).

## 14/12/2026 19 h — Réussites du jour appliquées aux prochaines productions (Anthony, directive 23)
- `pipeline/reprise.py` : sujet et texte déjà vérifiés repris après une panne (Short et longue), 2 fois au plus, 3 jours.
- Texte corrigé par Claude (`script_claude`) utilisable n'importe quel jour, toujours avec relecture.
- Drapeau de dépannage du 14/12 retiré ; 2 tests rendus indépendants de ce drapeau.
- Tests et simulations OK. La reprise n'a pas encore été vue en réel.

- 15/12 11h : longue Peugeot 205 en échec « visuels insuffisants » (94 plans refusés sur 110 par le contrôle médias, plafond Cloudflare 3800 atteint, 16 images IA seulement). Correctif : `longue.images_ia_max` 24, `neurones_max` 5000 (reste sous 9500 − 4500 de réserve Short), test `tests/test_budget_longue.py`. Concorde (Short) : faits non validés, Gemini quasi épuisé (gemini-3.5-flash à sec, 9 appels restants sur gemini-3-flash-preview) : pas de relance en série, le pilote retente aux passages auto.
- 15/12 10 h 50 : longue Peugeot 205 (visuels insuffisants, 44/87 réutilisés) et Short Concorde (faits impossibles) en échec ; détail désormais dans data/echecs_detail.json ; nouvel essai du pilote dès 11 h 53 ; rappel de contrôle à 15 h 30.
- 15/12 11h15 : cause réelle du refus massif (longue Peugeot 205) = contrôle médias qui rejetait toute photo récente d'une voiture ancienne. Ajout d'une « exception objet » dans prompts/controle_medias.md (objet-sujet encore visible : photo récente OK ; jamais pour personne/événement), test tests/test_exception_objet.py.
- 15/12 11h30 : Anthony : +6 abonnés, origine NON établie (Short Tour de Pise ou longue Mont-Saint-Michel, 110 vues le 13/12 ; l'API ne donne pas toujours la source) : ne pas en tirer de leçon avant le bilan chiffré du dimanche. Les deux sont des monuments connus de tous. Directive 24 : quota Gemini épuisé = dépôt dans data/a_rattraper.json (pipeline/rattrapage.py, tests/test_rattrapage.py), Claude écrit le texte (script_claude) et relance ; plus de vidéo jetée pour un petit défaut.

- 15/12 11h : Anthony, directive 25 : quota vidIQ de retour, à ne pas gaspiller. vidIQ uniquement pour la production (vidéo, voix, miniature), jamais pour répondre, chercher ou analyser. Noté dans CLAUDE.md et la mémoire du projet. À trancher avec Anthony : la tâche « Analyse vidIQ du mardi » (5 recherches) contredit cette règle, laissée telle quelle en attendant sa réponse.

- 15/12 11h20 : Anthony (après l'analyse de la longue Mont-Saint-Michel) : retenir TOUTES les progressions positives, sans se fermer de sujets. Les monuments semblent prometteurs mais la chaîne ne doit pas se limiter à eux : simple piste à garder pour recouper les infos à terme et bâtir un fond solide. Aucun sujet exclu ; le cap de la directive 7 (sujets que tout Français connaît) ne change pas.
- Pistes positives relevées (à recouper aux prochains bilans, aucune n'est une règle) : Shorts de 35 à 45 s (5,4 abonnés/1 000 vues contre 0 au-delà d'1 min) ; satellites devant les teasers (7,2 contre 0) ; Short Tunnel sous la Manche (+11 abonnés, 75 % regardé, format avant/après) ; longue Mont-Saint-Michel : 1 286 affichages (Accueil/Abonnements) contre 291 (Notre-Dame) et 105 (Titanic), mais 110 vues, 31 engagées, 15,8 % regardé, −41,7 pts à 0:12, clic 1,4 %, 0 abonné, 0,8 h sur 3 000 h : l'affichage est bon, l'accroche et la miniature sont à travailler.
- Correction : ma phrase du 15/12 « le Tour de Pise a donné +6 abonnés » était trop affirmative : l'origine n'est pas établie (voir 11h30).

- 15/12 11h50 : Anthony veut comprendre l'algorithme en détail (abonnements, départs, quand, comment contrer) pour viser des vidéos virales. Fiche écrite dans le Projet : `claude/algorithme-abonnes-retention.md` (officiel / constaté / interne, aucune règle nouvelle tant qu'elle n'est pas testée). Constats : Shorts = 45-55 % des lectures deviennent engagées mais 55-75 % regardé pour ceux qui restent (problème = la 1re seconde) ; longues = −41,7 pts à 0:12 sur MSM ; regarder ≠ s'abonner (Pearl Harbor 1 271 vues, 1 abonné ; Tunnel +11). À tester une hypothèse à la fois (1re image sujet, chiffre en 1re phrase, fin qui boucle). Sans vidIQ (directive 25).

## 15/12/2026 (11 h 50) — Journal compacté sans perte (demande d'Anthony : « compresse, sans perdre aucune donnée »)
- JOURNAL.md : 92 Ko → ~22 Ko. Les entrées du 06/12 au 12/12 matin (508 lignes) ont été déplacées MOT POUR MOT en bas de `docs/journal_archive.md` (vérifié : aucune ligne perdue) ; un index des titres reste en tête de JOURNAL.md. Rien d'autre n'a été touché (code, données, config, directives CLAUDE.md, fiches du Projet).
- Lecture de départ d'une session : CLAUDE.md + JOURNAL.md ≈ 45 Ko au lieu de ≈ 115 Ko. Pour un détail ancien : `grep -n "titre" docs/journal_archive.md` puis lire l'entrée seule.

## 15/12/2026 (11 h 55) — CLAUDE.md allégé (demande d'Anthony : « gagne le maximum de place sans perdre de données »)
- Directives 15 et 18 résumées (leurs parties dépassées par 19, 20, 21 retirées du texte courant) ; textes intégraux d'origine gardés mot pour mot dans `docs/CLAUDE_directives_integrales.md`. Autres directives inchangées.

## 15/12/2026 (12 h 20) — Audit des tâches programmées Claude (demande d'Anthony)
- 5 tâches actives liées à la chaîne ou au compte : Contrôle des vidéos (14 h 47 et 16 h 47), Short du 15/12 (15 h 30, unique), Bilan hebdo (dim. à mer. 19 h 47), rappel clé cron-job.org (15/11/2027), Récap cours DSCG (hors chaîne, à garder). « Analyse vidIQ du mardi » contredit la directive 25 : suppression acceptée par Anthony, en attente de son accord pour l'outil (le mode automatique a bloqué la suppression). Le fichier `data/vidiq_sujets.json` ne sera plus rafraîchi : `popularite.py` doit se rabattre sur les autres sources.
- Le bilan hebdo du 14/12 a échoué (quota Claude atteint) alors que celui du 13/12 était fait : sans conséquence.
- Fiche mémoire du Projet fusionnée (anciennes fiches faits-caches et videos-ia).
- 15/12 12 h 15 : tâche « Analyse vidIQ du mardi » supprimée sur ordre explicite d'Anthony (directive 25). CLAUDE.md mis à jour.

## 15/12/2026 (16 h 30) — Short guillotine : retouché et validé (programmé 18 h 30)
- 3 images IA fausses (potence « 1792 », mur de prison avec voiture « Assemblée 1789 », cour en pierre « 1977 ») remplacées par 3 gravures d'époque (Guillotin 1789) et une photo de lame ; 1re retouche ratée : mauvais n° de plans (les voisins remplacés). Une retouche repart TOUJOURS de la vidéo d'origine : la 2e reprend tous les remplacements. Causes corrigées : `plans.txt` (n° et début de chaque plan) dans chaque dossier de relecture (`tests/test_numeros_plans.py`) ; Commons « recherche trop occupée » (HTTP 200 + erreur, vu comme « 0 image ») journalisé et réessayé (`tests/test_commons_erreur.py`, 5 essais dans `retouche.chercher_images`, `tests/test_retouche.py`) ; outil `archives` mode « portrait: » pour choisir le rang. Pas encore vu en production courante.
- Décision `controle-claude` : ne PAS écrire le champ « fait » (le code ignore alors la décision). Réserve notée : Star Wars sorti en France le 19/10/1977 (25/05/1977 aux États-Unis), phrase « à cet instant… cartonne » vraie pour les États-Unis.
- 15/12 15 h 30 : Short du jour OK (La guillotine, validé, programmé 18 h 30). Longue Peugeot 205 : 2 échecs (visuels insuffisants ; plus de modèle fort), quotas Gemini épuisés : pas de longue aujourd’hui, reprise demain à 9 h. Détail des échecs visuels à lire dans data/echecs_detail.json au prochain essai.

## 16/12/2026 (19 h 30) — Directive 26 : corriger et publier ; Short Versailles repêché
- Anthony : « ton rôle est de corriger les vidéos produites puis de les publier, pas de les refuser en boucle ». Short Versailles (bloqué à 15 h 53 faute de quota) repêché depuis son artefact, 3 images remplacées, faits vérifiés, publié à 18 h 52 : DKZB4FkI86Q.
- Code : Short bloqué → privé « en_attente » ; outil `repecher` (bloquée ou supprimée) ; `script_claude` valable → plan B modèles légers ; consigne « personne nommée » aux agents image (Grand Dauphin montré pour Louis XIV). Tests : `test_repechage`, `test_plan_b`.
- Corrigé au passage : envoi en relecture d'une longue plantait depuis le 15/12 (`montage_final.json` = liste) ; `test_pannes` aligné sur la directive 21.

## 17/12/2026 (11 h 15) — Short Verdun : corrigé et validé pour 18 h 30 (tzF-gK7QnVg)
- Bloqué faute de quota, arrivé seul en relecture (directive 26). Coupé : « six obus par m² » (faux) et « 14 000 hectares » (sans source) ; 2 images remplacées.
- Outil `retoucher` : ligne `couper=4,8` retire des phrases d'un Short fini, sans quota (`tests/test_couper.py`). Commentaire « Tu serais monté à bord ? » = exemple de la consigne recopié : exemple retiré de `prompts/community_manager.md`.

## 17/12 13h — Quotas : modèles lite autorisés, images de remplissage des longues
- Cause des quotas vides : tous les agents (commentaire, voix, monteur…) essayaient d'abord les modèles forts (~20 appels/jour chacun) ; les lite avaient servi 2 fois.
- Agents simples = lite d'abord ; agents forts = lite en dernier recours + relecture de Claude ; vérificateur = jamais lite.
- Texte vérifié : repris 6 fois au lieu de 2, et fabriqué même sans modèle fort.
- Longue Peugeot 205 (39 plans remontrés sur 86) : les plans sans image étaient rejugés contre leur phrase. Ils demandent maintenant une simple photo du sujet.
- Tests : test_lite.py (nouveau), test_secours.py et test_reprise.py adaptés.
- 14h : longue Peugeot fabriquée en entier puis bloquée pour sa seule miniature. Désormais : elle part en privé chez Claude, qui remplace la miniature (`miniature=` dans retouche.txt), la vidéo n'est pas refaite.
- 14h15 : coupe de phrases possible aussi sur une longue (chapitres de la description recalés).

## 17/12/2026 (14 h 55) — Short du 18/12 relancé (de Gaulle, Petit-Clamart)
- 3 échecs faute de quota : texte écrit et vérifié par Claude (4 sources), `short forcer`, relecture avant sortie.
- Peugeot 205 repêchée et validée restait « à rattraper » : `repecher` efface désormais l'entrée du même sujet (`tests/test_repechage.py`).

## 17/12/2026 (16 h 30) — Directive 28 : valider dès le premier contrôle
- 1er contrôle : Short de Gaulle : corrigée (Commons « trop occupé » car requêtes en parallèle : 5 photos pour 19 plans → une recherche à la fois, pauses jusqu'à 30 s, `test_commons_erreur`). Validée pour le 18/12 18 h 30 (n760rSWOTF4).
- Outil de contrôle : `plan=N!` (un seul plan d'une photo répétée) et recherche par personne ou lieu secondaire (`test_retouche_plan_seul`). Effet du correctif à vérifier sur la prochaine fabrication (nombre de photos différentes).

## 17/12/2026 — Directive 29 : phrases inexactes ou non pertinentes
- Causes (Verdun, Peugeot 205) : ratio calculé par le modèle (6 échappe au contrôle des nombres), formules absolues non sourcées, anecdotes sans source, remplissage.
- Code : `faits.affirmations_sans_appui` (ratios, formules absolues) avant fabrication, `tests/test_affirmations.py` ; consignes au vérificateur, au scénariste et au rédacteur. À mesurer : phrases coupées à la main par vidéo.

## 18/12/2026 — Longue Appel du 18 juin : blocage laissé de côté, puis traité (directive 30)
- Cause : le contrôle programmé ne regardait que les Shorts ; la longue du 19/12 (bloquée 09 h 17, échec 10 h 45) est restée sans suite. Repêchée (EEbZEEHEV-g), relue : ~10 plans hors sujet, redites, erreur de date (déchéance de nationalité = 8/12/1940) → refusée, le pilote la refait le 19/12.
- Code : `faits.redites` (paraphrases, longues seulement) + `tests/test_redites.py` (texte réel). Directive 30 et tâche programmée mises à jour. 1er contrôle : longue Appel du 18 juin : corrigée (cause → redites ; images de Gaulle encore répétées, à mesurer au prochain essai).

## 18/12/2026 (17 h 55) — Contrôle programmé : Short du jour prêt, longue du 19/12 à refaire demain
- Short de Gaulle (n760rSWOTF4) validé, programmé 18 h 30. Longue du 19/12 refusée à 16 h : le pilote la refait demain 9 h 13 (simulé : `a_produire` → longue 19/12 ; aujourd'hui `abandon` la bloque, plus de budget images).
- Cause de l'échec de 10 h 45 (« visuels insuffisants », 35 plans réutilisés sur 102) : la 1re tentative avait pris 5 439 neurones, la 2e est partie avec 4 061 (seuil 4 000) → images IA coupées, et Commons « trop occupé » ×132 dans le run. Correctif : `avance.neurones_longue` 4 000 → 5 000 + 3 cas dans `tests/test_calendrier.py`. Commons occupé : cause externe, à revoir si elle se répète demain (repli hors recherche plein texte).
- 1er contrôle : longue Appel du 18 juin (2e essai) : corrigée (cause → seuil de quota d'une longue trop bas).

## 18/12/2026 (soir) — Changement de cap des sujets (Anthony : « trop sérieux et grave »)
- Nouveau cap : faits cachés sur des choses courantes, ton léger, histoire ~1 sur 5, plus de sujets graves ni de grande Histoire. Changé : `config.yaml` (promesse, concurrence, gel_sujets), prompts veilleurs et programmateurs, `data/strategie.json`, CLAUDE.md directive 7. Reprise de la longue de Gaulle effacée (`data/reprise.json`) : demain 9 h 13 le pilote choisit un sujet selon le nouveau cap.
- vidIQ retiré de la sélection des sujets (source `tendances`, `popularite.vidiq_volume` = None, `vidiq_sujets.json` supprimé). À mesurer : vues et abonnés/1 000 vues des vidéos « choses courantes » vs anciennes, au bilan du dimanche.

## 18/12/2026 (nuit) — vidIQ rétabli, pour le choix des sujets seulement (Anthony)
- Code vidIQ remis (`tendances`, `popularite.vidiq_volume`), seuils abaissés (ok 10 000, faible 3 000 : les sujets du quotidien sont moins cherchés que l'histoire). Première analyse : Chocolat 98 068, Champagne 45 700, Monopoly 19 911 (+52 % en 1 jour), Coca-Cola 12 212 recherches/mois en France. Mesure plus large peu utile (« pourquoi » = rap et dessins animés) : mesurer des sujets précis. Directive 25 réécrite ; les contrôles rafraîchissent le fichier tous les 3-4 jours.

## 19/12/2026 (15 h) — Contrôle programmé : 4 échecs du matin (Chocolat, Peugeot ×2, Champagne), Short du jour refait par Claude
- Causes corrigées : (1) vérificateur de la longue Chocolat : réponse JSON coupée (~100 phrases), le code redemandait TOUT puis abandonnait → `config.extract_json_tronque`, `ask_json(tronque_ok)`, redemande des seules phrases sans verdict (`tests/test_json_coupe.py`) ; (2) bande-annonce Peugeot : fiche de la longue coupée à 3 000 car. sur ~6 800 → faits jugés « non sourcés », 11 appels du vérificateur pour 1 Short, quota Gemini du jour (20/modèle) vidé avant Champagne → `CONTEXTE_LONGUE` = 9 000 ; (3) « Rien à fabriquer : la prochaine vidéo est prête » affiché alors que le pilote avait abandonné (ni Short ni longue du jour) → `calendrier.raison_arret` (+ test_calendrier). La longue du 19/12 (quotas vides) n'est pas rattrapable : le pilote repart demain 9 h 13.
- Short du jour : Monopoly / Lizzie Magie (texte vérifié sur Wikipédia, Smithsonian, womenshistory.org ; `script_claude`), `short forcer` 14 h 55. 1er contrôle : à suivre.
- Commons « trop occupé » (revenu après le 18/12 : 132 requêtes à 65 s de pauses, Short Peugeot sans photos) : après les pauses, Commons est marqué occupé 10 min (1 seule tentative par requête) et la recherche se replie sur les fichiers dont le NOM commence par la requête (`allimages`) ; `tests/test_commons_erreur.py`.
- 1er contrôle : Short Monopoly (nMFWrILMH7o) : corrigée en 3 retouches. Causes → correctifs : faux portrait IA de Lizzie Magie (Commons occupé, le modèle d'images ignore « no real person ») → `securite.prompt_sans_personne` (nature morte si le prompt décrit une personne) + repli Commons resserré ; « véritable créatrice / capitalisme sauvage » dans la description → consigne `prompts/community_manager.md`. Validée pour 18 h 30.

## 19/12/2026 (17 h 50) — Contrôle programmé : Short Monopoly validé (18 h 30), longue du jour perdue, demain 9 h 13
- Longue du 19/12 non rattrapable (17 h 30 passée, 6 modèles forts épuisés dès 14 h 41) ; le 3e essai de 15 h 31 avait tourné 12 min pour échouer au vérificateur (`gemini-4-hydrogen` muet, la garde `forts_epuises` ne s'est pas déclenchée). Correctif : `calendrier.quotas_vides` — une longue ratée « aucun modèle fort » depuis 9 h = plus d'essai avant demain 9 h, raison dite dans `raison_arret` (`tests/test_calendrier.py`). Demain : Short du 20/12 puis longue à 9 h 13, quotas neufs.
- 1er contrôle : Short Monopoly (nMFWrILMH7o) : déjà validé à 14 h 18, rien à refaire ; aucune autre ligne bloquée ni `en_attente`.

## 20/12/2026 (15 h) — Contrôle programmé : longue Chocolat et Short Peugeot 205 (21/12) refusés ; Short du jour programmé 18 h 30
- Longue Chocolat (RrmxyFnZU24, en_attente 17 h 30) : récap faux (« Il s'associe en 1879 avec Henri Nestlé, inventeur du lait concentré » = fait de Daniel Peter), « élixir amère » sur la carte de chapitre, ~12 plans hors sujet (Hotel Chocolat ×2, Amazon Go, pain au chocolat ×3…), miniature refusée → supprimée, le pilote refait. Short finitions 205 (zIzRX4OZVKc) : plans 7-14 = 1-6, 4 faits non vérifiables → supprimé, le pilote refait le Short du 21/12.
- Code : `faits.recap_pronoms` (récap : « Il/Elle » + année + partenaire nommé = phrase retirée), `faits.corriger_accords` (plan, voix de longue, Short), `medias.vitrine_commerciale` (devantures/marques écartées de Commons sauf si demandées), consignes `redacteur.md`/`verificateur.md` ; `tests/test_recap_accords_commerce.py`. Boucle de plans d'un Short (7-14 = 1-6) : pas de correctif (déjà corrigé le 19/12, Commons) → à mesurer.
- 1er contrôle : longue Chocolat : refusée (cause → récap, accord, images de commerces) ; Short Peugeot 205 finitions : refusé (faits non sourcés, plans répétés).

## 20/12/2026 (18 h) — Contrôle programmé : longue Chocolat repêchée et Short Peugeot 205 du 21/12 refusés ; Short du jour programmé 18 h 30
- Longue Chocolat (xTtvTKmUBTg) : repêchée à 15 h depuis le MÊME artefact que la copie refusée (RrmxyFnZU24), donc mêmes défauts (récap Nestlé, « élixir amère », ~12 plans hors sujet) → supprimée. Cause → `retouche.repecher` : le motif dit « repêchée APRÈS REFUS de Claude » avec l'ancienne note (plus « sans raison notée ») + règle dans `lecons.json` (un repêchage ne passe pas par le code corrigé) ; `tests/test_repechage.py`. La longue est refaite par le pilote (demain 9 h 13, quotas neufs).
- Short du 21/12 (LDlMmoupXIw) : 17 plans = voitures IA qui ne sont pas des 205 + faits non confirmés (total 5 278 300 ; Peugeot donne 5 278 050) → supprimé, le pilote refait. À vérifier demain : le Short du jour (M_OcP5M1Tj4, programmé) contient aussi 5 278 300, un plan flouté (12,6 s) et la phrase « Ce dessin secret accumule le chiffre record » ; non retouché (retoucher supprime l'ancienne version avant validation, trop risqué à 30 min de 18 h 30).
- 1er contrôle : longue Chocolat : refusée (repêchage du même artefact) ; Short Peugeot 205 (21/12) : refusé (images IA hors sujet) ; Short du jour : programmé, non relu avant l'heure.

## 20/12/2026 (bilan hebdo Claude) — 38 abonnés pour 72 visés, réserve vide
- Chiffres : 38 abonnés (cible ×2 : 72, écart −34 ; +16 sur la semaine, 22 → 38). Palier 1 : 38/500, 4,3 h/3 000 h. Jalon 31/12 : abonnés possibles, heures hors de portée. Shorts 7 j : 9 234 vues, +16 ; longues : 84 vues, 0 abonné.
- Cause : diffusion. 8 vidéos sur 10 sorties (7 Shorts, 1 longue sur 3). Tour de Pise = 74 % des vues et 12 des 16 abonnés ; longue Peugeot 205 : 73 vues, 29 % regardé (échantillon trop petit).
- 1er contrôle de la semaine : 0 « OK direct » sur 8 relectures. Réserve : 0 Short, 0 longue d'avance (Peugeot 205 du 21/12 et Chocolat refusés).
- Consignes (`analyse.json`) : 8 agents complétés (veilleur, programmateur, programmateur_satellite, redacteur, scenariste, monteur_long, community_manager_long, directeur_artistique) ; retiré le texte figé « LE SECRET OUBLIÉ » du miniaturiste (rythme de masse, directive 8). Règle ajoutée dans `lecons.json` (chiffre précis seulement s'il est dans une source).
- Vu, non corrigé : Short Peugeot 205 du 20/12 (M_OcP5M1Tj4) en ligne avec « 5 278 300 » (constructeur : 5 278 050). Le bilan n'a pas le droit de supprimer une vidéo : décision laissée à Anthony.
- Non fait : étude vidIQ (hors procédure), audit et simulations (aucun code modifié, directive 19).

## 21/12/2026 — Anthony : « je ne veux plus de suppression… tu corriges et si c'est impossible, tu supprimes »
- Directive 31 (CLAUDE.md) : corriger d'abord (`corriger`, `retoucher`, `couper=`, `script_claude`), supprimer en dernier recours, jamais de privé. Les 4 suppressions du 20/12 (2 longues Chocolat, 2 Shorts Peugeot 205) étaient sans correction possible avec les outils (longue : pas de remplacement d'images ; Shorts : plans faux sur 17 sur 17, faits non vérifiés), mais la note ne le disait pas. Constat : les satellites « complement » de la Peugeot 205 ont échoué 3 fois sur 3 cette semaine (finitions, fabrication, diesel/auto-écoles : faits introuvables), le satellite « resume » (tiré de la fiche vérifiée de la longue) est sorti. Short du 21/12 : échec de 9 h 16 (sujet abandonné par prudence), le pilote réessaie dès 11 h 53 ; contrôle de 14 h 47 : texte vérifié + `short forcer` si rien n'est prêt.

## 21/12/2026 — « Il faut tout revoir » (Anthony) : audit en 3 volets, lot 1 en ligne, plan dans `docs/refonte_21-12.md`
- Chiffres : 66 tentatives depuis le 10/12, 8 vidéos publiées (19 longues en échec) ; causes : quota 18, images 17, faits 8. Budget : Short 5-8 appels forts (44 au pire), longue 22-28 (70 au pire) pour ≈ 126/jour.
- En ligne : plan B externe (Mistral/Cerebras/Groq, clés à poser par Anthony, écrivains seulement) ; objet réel nommé = photos seules (la 205 en IA, 17 plans faux) ; satellites « resume » seulement ; budget de forts avant une longue ; chronologie et référents des Shorts ; silence de l'article anglais neutre ; prompts veilleur sans contradiction. Tests : plan_b_externe, style_recit, securite, calendrier.
- Reste (reprise par étape, pré-vol des sources, « citer ou couper », stock de photos avant voix…) : voir `docs/refonte_21-12.md`. Short du jour 20/12 (M_OcP5M1Tj4) déjà public avec « 5 278 300 » : titre/description seulement corrigeables.
- 1er contrôle : sans objet (aucune vidéo relue après 18 h ; refus de 18 h : voir plus haut).

## 21/12/2026 (11 h 30) — Anthony : « lance tout ce que tu peux ; les clés plus tard, garde-le en tête »
- CLAUDE.md allégé : 29,5 Ko → ~12 Ko, mêmes règles regroupées par thème (numéros d1-d32 gardés pour le code et le journal) ; ancienne version intégrale : `docs/CLAUDE_avant_21-12.md`. But : moins de tokens Claude à chaque session.
- Reprise par étape (étape 1 de `docs/refonte_21-12.md`) : `reprise.garder_brouillon/brouillon/retirer_brouillon`, `orchestre.texte_fiable` garde le brouillon écrit AVANT la vérification ; un vérificateur sans quota ou en panne ne fait plus jeter le texte (−5 à −8 appels forts par échec). Refus sur le fond (faits, titre) = brouillon lâché. `tests/test_reprise_brouillon.py` ; simulation OK. Reste de la reprise (plan, chapitres de la longue, verdicts par phrase) : à faire.
- Clés Mistral/Cerebras/Groq : reportées par Anthony (« plus tard »), rappelées dans CLAUDE.md.
- 1er contrôle : sans objet.

## 21/12/2026 (11 h 45) — Anthony : « ne me demande plus l'autorisation sur cette conversation, fais ce qui est judicieux »
- Pré-vol des sources (étape 2 de `docs/refonte_21-12.md`) : `faits.source_pauvre` (< 800 caractères ou < 6 nombres/dates distincts) arrête le Short AVANT le scénariste et le vérificateur (gratuit ; seuils bas pour ne pas écarter de bons sujets). `tests/test_source_pauvre.py`. Longue : pas encore.
- Modèle muet : `Gemini.noter_echec_texte` écarte dès le 1er « pas de réponse en N s » (gemini-4-hydrogen : 2 × 300 s perdues par run avant) ; les 503 gardent 2 essais. `tests/test_modele_muet.py`.
- Reste du plan : « citer ou couper », code avant vérificateur, nombres par contexte, stock de photos avant la voix, `appels_llm` dans l'historique, reprise de la longue (plan, chapitres), clés externes (Anthony, plus tard).
- 1er contrôle : sans objet.

## 21/12/2026 soir — « que peux-tu mettre de plus en place pour réduire drastiquement les erreurs de production ? » (Anthony)
- En ligne : limites de quota OBSERVÉES par modèle (3.8-flash : 1 appel, 3.7-flash : 3 → budget fort réel ≈ 30-40/jour, pas 126) ; le code corrige le texte AVANT le vérificateur LLM ; photo floue, unie ou déjà prise = écartée au téléchargement (Short et longue, 0 appel Gemini) ; `appels_llm` et `appels_par_modele` dans chaque ligne de l'historique ; CI `tests.yml` (tous les tests après chaque push de code/prompts/config). Tests : code_avant_verificateur, controle_local_photos, limites_quotas.
- Tests périmés vus (cassés avant la refonte, lisent des données vivantes) : `test_doublons`, `test_sujet_force` ; exclus de la CI, à réparer. Clés Mistral/Cerebras/Groq : quand Anthony voudra (docs/refonte_21-12.md) ; ensuite `secours` puis `forts_externes`.
- Reste (par gain) : « citer ou couper », nombres par contexte, stock de photos distinctes avant la voix, reprise de la longue. Décision produit à lui : longues plus légères (moins de plans).

## 21/12/2026 (13 h) — longue Coca-Cola ratée à 12 h 01 : 12 min perdues, quotas vidés (cause corrigée)
- Cause : le garde-fou « forts restants » comptait 18 appels par modèle jamais observé épuisé (3.5 et 3.6 : épuisés après 1 appel) et gemini-4-hydrogen (muet, 3 × 90 s) comme dispo ; 56 comptés pour ≈ 10 réels → la longue démarre, les écrivains passent en lite, le vérificateur (jamais lite) n'a plus de modèle fort.
- Correctif : limite d'un modèle = observée AUJOURD'HUI (exacte) sinon prior d'un autre jour (plancher 5) sinon 8 (`quotas.rpd_fort_inconnu`) ; modèle muet noté dans le fichier de quotas (6 h, tous runs, y compris après 9 h) et compté 0. Tests : `test_calendrier`, `test_limites_quotas`.

## 21/12/2026 (12 h 50) — Anthony : « une vidéo virale = plusieurs dizaines ou centaines de milliers de vues »
- Conversion mesurée : Shorts 7 j = 16 abonnés pour 9 234 vues (≈ 0,17 %) ; bilan : 3,5 abonnés/1 000 vues pour les Shorts < 1 min (0,35 %). Donc 50 000 vues ≈ 85-175 abonnés ; 100 000 ≈ 170-350 ; 300 000 ≈ 500-1 050. Un Short à centaines de milliers de vues peut donc donner à lui seul les 500 abonnés.
- Les heures ne suivent pas : seules les LONGUES comptent pour les 3 000 h. Alternative YouTube (page YPP, 21/12) : 3 M de vues Shorts sur 90 j (palier 500 abonnés). Ajoutée dans CLAUDE.md ; à confirmer pour la France dans Studio.
- 1er contrôle : sans objet.

## 21/12/2026 (13 h) — Anthony : « tester d'autres pistes que les monuments : des sujets viraux, qui touchent plus de monde »
- Décision d'Anthony : les monuments ont marché (Pise) mais « on ne fera jamais des milliers de vues avec un monument » ; il veut tester des sujets plus larges, retenir dès le début (rythme), partages massifs, commentaires. Cap d7 (choses courantes) maintenu, monuments pas exclusifs.
- Étude web (sans vidIQ) : signal n° 1 d'un Short = « vu vs balayé » (la 1re seconde) ; rétention visée ≥ 70 % (un Short de 20 s à 85 % bat 60 s à 50 %) ; partages = poids élevé, commentaires = moyen ; formats répétables (révélation « attends la fin », listes « 5 choses que vous ne saviez pas ») plutôt que copier un clip ; micro-tendances (YouTube a supprimé l'onglet Tendances). À tester : 3 pistes × 3 Shorts, lecture à 24 h sur le « vu vs balayé » (outil `statisticien`).
- 1er contrôle : sans objet.

## 21/12/2026 (13 h) — Short du jour : Champagne (plan B, texte de Claude), validé
- Short « Dom Pérignon n'a pas inventé le champagne » (4f2oEIv8OfU) : texte écrit et vérifié sur 3 sources (National Geographic, The Conversation, Royal College of Physicians), fabriqué en 20 min avec 10 appels LLM (`appels_llm`), voix 10/10, 16 photos d'archive. Relu à la planche complète, titre et description corrigés (l'agent léger avait écrit « les bulles n'étaient pas prévues », faux).
- 1er contrôle : corrigée (titre de l'agent léger contraire au texte → `titre_youtube` / `description_youtube` du `script_claude` priment, `tests/test_titre_claude.py`).
- CI `tests.yml` : 1er rouge réel = `test_quotas_et_reserve` (lisait `data/sujets_forces.json` : le texte forcé du jour activait le plan B). Test isolé des données vivantes ; le lendemain d'un texte forcé, la CI ne doit plus rougir pour ça.

## 21/12/2026 (soir) — Anthony : « les longues pas assez mouvementées ; aucune transition entre 2 images des Shorts »
- Shorts : coupe franche seule (`montage.normaliser` et `plan_par_defaut` imposent « cut », prompt monteur mis à jour), `tests/test_shorts_sans_transition.py`. Appliqué à tous les Shorts à venir (Champagne de ce soir déjà fabriqué, inchangé).
- Longues : plus de mouvement = à traiter (plans plus courts, mouvements de caméra, `montage_long.py`) ; renoncé à les alléger.

## 21/12/2026 (15 h) — Contrôle programmé de 14 h 47 + « tu gères la chaîne » (Anthony)
- Contrôle : Short du jour (Champagne, 4f2oEIv8OfU) déjà relu et validé à 13 h, programmé 18 h 30 ; longue du 22/12 (Coca-Cola) bloquée « aucun modèle fort » (quotas Gemini épuisés : 6 modèles forts sur 7, 50 appels aujourd'hui), le garde-fou de budget (commit 7c40339) l'empêche de repartir, elle reprend demain 9 h 13 aux quotas neufs ; aucune vidéo à repêcher. Tests CI du 13 h 25 : verts. `cles_externes` : vide (clés à poser par Anthony).
- Pistes virales (décision d'Anthony, 13 h) mises en consigne : `prompts/veilleur.md` (pistes A fait choc du quotidien, B liste « 3 choses », C idée reçue démentie ; accroche 1re seconde, chute à partager, question qui divise) + expérience `pistes_virales` dans `config.yaml` (3 pistes × 3 Shorts, lecture à 24 h).
- 1er contrôle : Champagne : corrigée (titre de l'agent léger contraire au texte → `titre_youtube` fixé par Claude, déjà au journal de 13 h).

## 22/12/2026 (11 h) — Anthony : « tous les plans B des Shorts valent pour les longues ; quand je dis vidéo, cela vaut pour tout » (d33)
- Cause du jour : quotas Gemini « forts » réduits à quelques appels ; la longue Chocolat du matin (29 phrases sur 114 rejetées) les a vidés, et les longues n'avaient pas de plan B.
- Correctif : `script_claude` pour la longue (+ modèles légers, relecture obligatoire, titre/description fixés), `tests/test_plan_b_longue.py`. Longue et Short Chocolat écrits (Wikipédia FR + EN) et relancés.
- d33 suite : longue bloquée → privée pour Claude ; `retoucher plan=N` marche aussi sur les longues (fabriquées à partir de maintenant). Tests `test_doublons` et `test_sujet_force` isolés des données vivantes.
- 22/12 après-midi : Short Chocolat (WqJueHVHIos) envoyé mais historique perdu (push refusé, `git rebase --abort` arrêtait la boucle sous `bash -e`) → workflows corrigés, `tests/test_push_workflows.py`, entrée réinscrite depuis le log.
- 22/12 14 h : longue Chocolat (cFPVvJVcEcM, 17 h 30) et Short Chocolat (9DU4ctNKOIc, 18 h 30) validés et programmés.
- 1er contrôle : longue : corrigée (Wikimedia confondait avec le clown « Chocolat » → filtre d'homonymes + planche d'une image par plan) ; Short : corrigée (5 images hors sujet).

## 22/12/2026 (18 h) — Contrôle programmé : Short (9DU4ctNKOIc, 18 h 30) et longue (cFPVvJVcEcM, sortie) du jour prêts
- 1er contrôle : longue : corrigée dans le code (la retouche gardait les crédits des images retirées et pouvait perdre les neufs à la coupe des 4 900 octets → `retouche.credits_retouches`, `tests/test_retouche.py`). En ligne : images bonnes, crédits en trop laissés au commentaire.

## 22/12/2026 (19 h) — Anthony : « go installer les nouvelles clés »
- Aucune clé posée (outil `secours`, 19 h 05). Cerebras écarté (carte exigée). Modèle Groq arrêté le 16/08 (`llama-3.3-70b-versatile`) remplacé par `openai/gpt-oss-120b` dans `config.yaml`. Reste : Anthony colle `MISTRAL_API_KEY` (+ `GROQ_API_KEY`), puis `secours` → `forts_externes`.

## 22/12/2026 (19 h 35) — Clés Mistral et Groq posées, testées
- Groq (`gpt-oss-120b`) : clé OK, reste secours des agents simples seulement. NON inscrit dans `forts_externes` : Concorde « 27 ans » à un essai, « 28 ans » (faux) au suivant. `secours` accepte désormais « vingt-sept » en lettres (`tests/test_secours_nombres.py`).
- Mistral : HTTP 403 « model not available in your subscription tier » sur `mistral-large-latest` ; offre gratuite, la console demande d’activer le paiement à l’usage pour l’API : rien activé. Cerebras écarté (carte).

## 22/12/2026 (20 h 30) — Anthony : « essaie tout ce qui permet de suppléer Gemini »
- Examen (7 faits × 2) : 14/14 pour Groq `gpt-oss-120b`, `gpt-oss-20b`, `qwen3.8-27b` et Cloudflare `qwen3.8-27b`, `gemma-4-26b`, `glm-4.7-flash` ; Mistral : tous refusés (402/403) → retiré.
- En service : Groq écrit d'abord (architecte, scénariste, rédacteur), relecture de Claude obligatoire ; vérificateur et contrôles restent sur Gemini. Cloudflare GLM en dernier secours des agents simples (neurones partagés avec les images).
- À faire au prochain contrôle : relire la 1re vidéo écrite par Groq ; si elle est bonne, `relecture_externes: false`. Surveiller les HTTP 413 (limite Groq de 8 000 jetons par minute).
- `tests/test_pannes.py` : dépasse 10 min dans la session, à vérifier sur la CI.

## 23/12/2026 (11 h) — Poivrons dans le Short Chocolat du 22/12 (signalé par Anthony)
- Vers 14-15 s de 9DU4ctNKOIc, sur « relevé au piment » : photo de banque d'un saladier de gros piments, pris pour des poivrons. Raté aussi à la relecture du 22/12.
- 1er contrôle : Short Chocolat : corrigée (cause : la banque d'images rend de gros piments pour « chili » → correctif : `medias.precise_piment`, toujours « dried red chili », `tests/test_piment.py`).
- Vidéo déjà publiée : laissée en ligne, sauf demande contraire d'Anthony (d6).

## 23/12/2026 (15 h 30) — Short Chocolat du jour (k-YAkAZrN4M) validé, sort à 18 h 30
- 1er contrôle : Short Chocolat 23/12 : corrigée (la règle « sans personne » passait 2 fois et sa propre consigne la redéclenchait : toute image IA devenait la même table → `prompt_sans_personne` idempotente et qui garde les objets, `tests/test_securite.py` ; 17 plans remplacés).
- Description à l'envers (« le cacao s'achetait avec des fèves ») → description des Shorts tirée de la voix off vérifiée (`tests/test_titre_claude.py`), mention IA retirée après retouche totale (`tests/test_retouche.py`). Longue de jeudi 24 : à vérifier demain 14 h 47 (quotas forts vides aujourd'hui).

## 23/12/2026 (soir) — Anthony : « changer notre réflexion en amont des Shorts, l'orientation de la chaîne n'est pas figée » (d34)
- Constat : 0 vue passée des Shorts aux 4 dernières longues ; sujets triés par volume de recherche alors qu'un Short est poussé par le fil. Médiane ≈ 1 100 vues, record Tour de Pise 6 997 (87 % regardés).
- Fait : grille virale notée /10 et réserve de 6 sujets sourcés (`tests/test_viral.py`) ; bandes-annonces et satellites coupés du 24/12 au 06/01. Longues inchangées. Garder si médiane > 1 100 et un Short > 5 000.

## 23/12/2026 (19 h) — Short « Papier bulle » du 24/12 refusé, refait et validé (VlqI2dqfHhw, sort le 24/12 à 18 h 30)
- 1er contrôle : Short Papier bulle : corrigée (bouton « SUBSCRIBE » demandé pour la phrase d'abonnement → visuels du sujet ; image non contrôlée remise par la réparation → refus cumulés ; « Papier » pris pour « Papier bulle » et texte disloqué par les coupes, article français trop maigre → nom complet d'abord + `faits` vérifiés dans la réserve ; `tests/test_papier_bulle.py`, CI verte).
- Longue du 24/12 pas encore faite (quotas forts insuffisants ce soir) : le pilote la fabrique le 24 à 9 h 13 ; à vérifier et relire à 14 h 47. Autres sujets de la réserve : ajouter `faits` (2 sources) au prochain regarnissage.

## 24/12/2026 (16 h 45) — Contrôle : longue Post-it (17 h 30) corrigée et programmée ; Short AZERTY du 25/12 refait et validé
- 1er contrôle : longue Post-it : corrigée (28 phrases fausses ou non confirmées coupées ; photos d'attentat/émeutes jusqu'à la miniature, « Il Post » cité en source → `photo_de_drame`, mots composés dans `wiki_pertinentes`, consigne vérificateur sur les rôles, tests).
- 1er contrôle : Short AZERTY : corrigée (question jamais répondue, « 59 % » dit deux fois → réserve virale sans `faits` écartée, redite chiffrée bloquée, texte de Claude ; Jeans, micro-ondes, balle de golf attendent leurs `faits` au bilan).

## 25/12/2026 (16 h 30) — Contrôle : Short et longue du 26/12 refusés ; Short Jeans validé (26/12, 18 h 30), longue refaite en « Galette des rois » (fabrication le 26 au matin, relecture à 14 h 47)
- 1er contrôle : Short General Sherman : corrigée (« texte trop long » retirait la phrase qui nommait l'arbre → `faits.referents_de_tete`, `_raccourcir`) ; Short Jeans : corrigée (Wikimedia saturé = 2 images en boucle notées 9/10, Claude Lévi-Strauss pris pour Levi Strauss → `exigences.images_repetees`, homonyme écarté, `tests/test_sujet_nomme.py`).
- 1er contrôle : longue Hunger Games : corrigée (photos de Comic-Con faute d'images libres d'un film, phrases redites, « SANS FOND VERT » → photos d'événement écartées, redites voisines, miniature sans négation non prouvée).

## 25/12/2026 (17 h 55) — Contrôle : Shorts des 25 et 26/12 programmés et validés ; longue « Galette des rois » prévue demain 9 h 13 (calendrier simulé), à relire à 14 h 47
- 1er contrôle : Short du 26/12, essai de 10 h 44 : corrigée (deux JSON illisibles du programmateur = Short perdu → la 1re idée vérifiée est gardée, `tests/test_choix_illisible.py` ; « la vidéo du jour manque » annoncé à tort un vendredi → `raison_arret`, `tests/test_calendrier.py`).

## 26/12/2026 (17 h 30) — Longue « Galette des rois » du jour publiée à 17 h 30 (https://youtu.be/lqZXQ98v-64)
- 1er contrôle : longue Galette des rois : corrigée (2 essais perdus, Commons saturé → images liées aux articles, `medias._commons_lies` ; boutiques King Cake à Versailles → hors article français le fichier doit nommer le sujet ; 39 images reprises d'autres plans avec `plan:N`, 21 phrases fausses coupées dont « guillotine 1791 » et « Tacite : un esclave roi », miniature « Interdit par la loi » remplacée). Cause fermée par le code : auteur nommé, menace pénale, titre de chapitre et miniature (`faits`, `tests/test_affirmations.py`, `tests/test_sujet_nomme.py`).
- Short du 27/12 : quotas du jour vides (voix, images), fabrication demain à 9 h 13 ; à vérifier à 14 h 47.

## 27/12/2026 (16 h) — Contrôle : Shorts des 27/12 (Rocky, 18 h 30) et 28/12 (Harry Potter, refait) validés
- 1er contrôle : Short Rocky : corrigée (images IA génériques, allusion « tourne pour 200 dollars » → retouche + phrase coupée ; outils réparés : planche complète jamais écrite après une coupe, « DOLLARS. » resté à l'écran, phrase coupée gardée en description ; consigne directeur artistique ; `test_couper`, `test_planche_complete`).
- 1er contrôle : Short Harry Potter : corrigée (« 3 secrets » jamais annoncés, « 17 heures », question de commentaire fausse → texte vérifié refait ; `faits.compte_non_tenu`, `commentaire_youtube`, `test_affirmations`, `test_titre_claude`).

## 27/12/2026 (bilan hebdo Claude) — 52 abonnés pour 144 visés, 10 vidéos sur 10
- Cible ×2 : 52 réels / 144 (+14 sur la semaine). Cause : diffusion (Shorts 7 j 7 097 vues contre 9 234, 12 abonnés, conversion inchangée ≈ 1,7/1 000). Longues : clic 1,1-1,2 %, 0 abonné. Palier 1 : 52/500, 7,6/3 000 h ; 31/12 : 50 abonnés atteint, 25 h manquées.
- Changements : réserve virale vide (2 sujets sourcés déjà utilisés) → tour Eiffel, hublot d'avion, micro-ondes avec `faits` ; consignes stratégie réécrites (les anciennes du 1er/12 étaient périmées) ; essai miniature/titre sur la SEULE longue du 29/12 (clic à 72 h).
- Enrichissements : `prompts/repondeur.md` (jamais d'explication devinée, `tests/test_repondeur_devine.py`) ; `data/lecons.json` +1 ; consigne fausse du stratège (titres des satellites) et seuil inventé retirés.
- 1er contrôle (commentaires) : réponse au commentaire Peugeot 205 : corrigée (cause inventée → règle du répondeur) ; réponse laissée en ligne.
- Autorisation YouTube revérifiée : OK. Réserve : 1 Short, 0 longue (longue du 29/12 à fabriquer). Peugeot 205 (M_OcP5M1Tj4) « 5 278 300 » toujours en ligne.
- Pas de sous-agent d'audit (d19) ; simulations non relancées (aucun code de pipeline modifié), CI au push.

## 28/12/2026 (15 h 40) — Contrôle : longue Hublot (29/12, 17 h 30, ~6 min) et Short Micro-ondes (29/12, 18 h 30) corrigés et programmés ; Harry Potter ce soir
- 1er contrôle : longue Hublot : corrigée (photo Commons de rechange jamais regardée = module Apollo → `longue.py` ; 28 phrases fausses/sans source → consignes vérificateur et rédacteur ; titre de l'essai ; outils : `phrases.txt`, planche après coupe, plan « fixe », miniature décalée).
- 1er contrôle : Short Micro-ondes : corrigée (aucune photo libre faute de nom anglais → `medias.nom_anglais` ; « ressent une chaleur » sans source → `couper_fin=` ; `plan:N` refusé si sous-titre incrusté ; `archives` montre les candidats dans `data/archives/`). Tests ciblés ajoutés.

## 28/12/2026 (16 h 25) — Anthony : « retoucher les images des longues pour les incohérences » et « ajuster la production selon les retours des anciennes vidéos » (d35)
- Cause : le carnet de leçons n'arrivait ni aux agents d'images, ni aux contrôles, ni au vérificateur → `identite.lecons_retour` ; 3 leçons de la longue Hublot inscrites ; tâche « Contrôle » mise à jour.
- Longue Hublot : images incohérentes laissées au 1er passage (train, vanne, carte électronique) remplacées par des photos réelles ; une retouche repose désormais les corrections de titre et de description.

## 29/12/2026 (17 h 35) — Contrôle : Short du 30/12
- 2 échecs le matin (sujet refusé, réserve virale vide) puis Short Canette refusé (accroche sans réponse, alerte santé) : supprimé, réserve regarnie, refus de sujet désormais notés dans `data/echecs_detail.json`.
- 1er contrôle : Short Chariot de supermarché : corrigée (sujet forcé abandonné faute de photos et images d'épaves ou d'une autre époque → compte des photos avec le nom anglais, script imposé gardé, filtre « objet au rebut » ; crédits des images remplacées retirés désormais).

## 30/12/2026 (16 h 35) — Contrôle : longue et Short du 31/12
- 1er contrôle : longue Rubik : corrigée (variantes acceptées, faits non sourcés, redites → 44 images par `File:` exact, 19 phrases coupées, miniature ; consignes + leçons ; Gardien : une posture par plan).
- 1er contrôle : Short Emmental (plan B, texte Claude) : corrigée (photos sans trous ou hors phrase ; 111 mots = 33,9 s → test 120-135 mots ; crédits perdus, montage_final écrit avant réparation → code).

## 31/12/2026 (16 h 15) — Contrôle : Short du 01/01 et longue du 02/01
- 1er contrôle : Short Velcro : corrigée (plan B « lite » : dates et marque fausses → texte vérifié sur 2 sources, `short forcer` ; puis une seule image sur 12 plans → 11 photos `File:`, et `reparation.py` ne recopie plus une image sur plus d'un tiers des plans, test).
- 1er contrôle : longue Nutella : corrigée (texte inventé → refait avec `script_claude` ; puis images au hasard (Commons saturé) → 44 plans replacés, miniature Artemis, validée pour samedi ; `repartir_reserve` suit les noms propres, images verticales entières en retouche, tests ; 7 leçons).

## 31/12/2026 (17 h 55) — Contrôle : rien de bloqué ni en attente (Shorts 31/12 et 01/01, longues 31/12 et 02/01 prêtes ou sorties)
- Longue Nutella : intitulé de crédits doublé après retouche → `retouche.bloc_credits` + test, commentaire épinglé corrigé, leçon (description déjà en ligne : inchangée).

## 01/01/2027 (16 h) — Contrôle : Short Canette du 02/01 refait et validé (18 h 30) ; Short du 01/01 et longue du 02/01 prêts
- 1er contrôle : Short Canette : corrigée (« 670 » du titre jamais dit, Wikimedia saturé = 4 images en boucle → `faits.chiffre_du_titre_absent`, fichiers liés aussi pour un Short, `test_titre_chiffre`, `test_images_secours`, 3 leçons ; texte vérifié et 14 images).
- Reste : Wikimedia « trop occupé » tout le run (78 refus) ; piste à essayer sur une vidéo : recherche de secours hors Wikimedia (Openverse).

## 02/01/2027 (16 h) — Contrôle : Short Lego du 03/01 refusé, refait et programmé (18 h 30) ; Short et longue du 02/01 prêts
- 1er contrôle : Short Lego : corrigée (tiret typographique « 1949‑2022 » → sujet non daté, 18 images IA, et texte « lite » amputé → `securite._norm`, consigne vérificateur, `test_short_lego` ; texte vérifié, `short forcer`, 15 images replacées).
- Wikimedia « trop occupé » (déjà vu le 01/01) : les fichiers liés complètent aussi après les refus d'images (`orchestre.py`, `test_images_secours`) ; 4 leçons.
