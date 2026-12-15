# Journal du projet « Faits Cachés »

Depuis le 06/12/2026 (avant : `docs/journal_archive.md`). À lire avec `CLAUDE.md`.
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

## 06/12/2026 (17 h 40) — Objectif de croissance : abonnés ×2 chaque semaine (décision d'Anthony)
- Anthony : le bilan sert d'abord à enrichir Claude pour qu'il apprenne et développe mieux la chaîne. Objectif : « si on
  est à 20, lundi prochain il faut être à 40 minimum, puis 80, 160… » ; sinon la méthode n'est pas la bonne ; il faut
  « mieux gérer le référencement YouTube et l'algorithme pour mettre en avant nos vidéos ».
- Inscrit : directive 9 (CLAUDE.md), étape 4 bis + rendez-vous daté (BILAN_CLAUDE.md). Base = abonnés du bilan du 07/12
  (14 au dernier relevé, le 03/12).
- Réserve notée par Claude : ×2 par semaine part d'une base minuscule et ne peut pas durer longtemps ; c'est une cible
  de travail, les jalons business (config.yaml) restent les planchers go/no-go. Les leviers sont le référencement, le
  clic, l'accroche et la conversion en abonnés, pas la quantité (directives 7 et 8).

## 06/12/2026 (18 h) — Règle : Anthony n'a jamais à intervenir pour les chiffres (décision d'Anthony)
- Anthony : « tu dois pouvoir récupérer ça sans mon intervention, sans que j'ouvre Chrome » (impressions et taux de clic de
  la longue Titanic), puis « enregistre bien le fait de ne pas avoir besoin de moi en passant par le pilote ».
- Erreur de Claude corrigée : il avait d'abord demandé une capture de Studio (Chrome injoignable depuis le téléphone, vidIQ
  à 0 crédit jusqu'au 13/12). Inscrit dans CLAUDE.md, section « Sans PC ni Chrome » : tout relevé passe par le pilote.
- Relevé prévu le 06/12 vers 19 h 10 : outil `algorithme` (portée = API YouTube Reporting, « en attente » depuis le 02/12),
  lancé APRÈS le Short de 18 h 30 pour ne pas rogner les quotas (directive 1). Le résultat est consigné ici dès qu'il arrive.

## 06/12/2026 (18 h 40) — Tous les bilans passent au dimanche soir, après le Short (décision d'Anthony)
- Anthony : « fais tous les rapports le dimanche soir ; décale le bilan le dimanche soir après le Short ; l'analyse de la
  chaîne, etc. » (compris : le bilan hebdo, qui contient l'analyse de la chaîne).
- Fait : `bilan.yml` n'a plus de cron GitHub (en retard ou en double) ; `reveil.yml` (cron-job.org, heure exacte) le lance le
  dimanche à 21 h 15, après le Short du jour et son créneau de secours de 20 h 47 (directive 1). Tâche Claude « Bilan hebdo
  chaîne Faits Cachés » : dimanche 21 h 47 ; rattrapage inchangé (lun/mar/mer 14 h 37) mais il cherche la ligne de bilan
  datée du dernier dimanche ou après. Directive 10 (CLAUDE.md), BILAN_CLAUDE.md, README et INSTALL mis à jour.
- Conséquences : base ×2 = abonnés du bilan du dimanche 06/12 (N) ; cibles 13/12 = 2N, 20/12 = 4N, 27/12 = 8N. Verdict du cap
  des sujets au bilan du dimanche 13/12 (gel toujours jusqu'au 14/12 inclus). « Analyse vidIQ » du mardi 8 h 20 inchangée :
  mesure avant la production de la longue de 9 h 13, pas un rapport.
- Non modifié : les commentaires et docstrings de `pipeline/*.py` qui disent « bilan du lundi » (sans effet).
- Premier bilan du dimanche soir : 06/12 (impressions et taux de clic via l'outil `algorithme` du bilan, API Reporting).

## 06/12/2026 (18 h 50) — Audit des tâches programmées Claude : regroupement (demande d'Anthony)
- Anthony : « fais l'audit de toutes les tâches programmées, supprime les doublons et regroupe ce qui est regroupable ».
- Avant : 6 tâches actives + 16 tâches ponctuelles terminées (masquées, gardées pour la trace). Après : 4 tâches actives.
- Supprimé : le rappel ponctuel de 19 h 10 (« relever impressions et taux de clic », doublon du bilan de ce soir : l'outil
  `algorithme` tourne dans le bilan de 21 h 15).
- Regroupé : « Rattrapage bilan hebdo » (lun/mar/mer 14 h 37) fusionné dans « Bilan hebdo chaîne Faits Cachés », désormais
  dim./lun./mar./mer. à 21 h 47 (silencieuse si la ligne « JJ/MM/AAAA (bilan hebdo Claude) » de la semaine existe). Contrepartie :
  un bilan raté le dimanche est refait le lundi à 21 h 47 (24 h après, au lieu de 14 h 37), toujours avant la longue du mardi 9 h 13.
- Gardées : « Analyse vidIQ du mardi » (8 h 20, doit précéder la fabrication de 9 h 13 : pas regroupable), rappel de la clé
  cron-job.org (15/11/2027), « Récap cours DSCG du matin » (projet d'études d'Anthony, sans rapport avec la chaîne).
- Docs mises à jour : CLAUDE.md (directives 4 et 10, Automatismes), BILAN_CLAUDE.md, repères ci-dessus.

## 06/12/2026 (19 h 10) — Le bilan part à l'issue du Short du dimanche (décision d'Anthony)
- Anthony : « je veux que le bilan soit toujours lancé à l'issue du short du dimanche soir ».
- Fait : `reveil.yml` ne lance plus `bilan.yml` à 21 h 15 fixe. Chaque dimanche, dès 18 h 45, au 1er passage (toutes les 15 min)
  où le Short du jour est en ligne depuis 15 min (`data/historique.json` : publication passée), il lance le bilan, une seule fois
  par jour (contrôle des lancements du jour). Short de secours (20 h 47) : le bilan le suit. Filet : à 21 h 15 il part quand même.
  Simulé (dimanche 18 h 30 : rien ; 18 h 50, 19 h 20, 21 h 20 : lancement). Ce soir : lancement attendu au passage de 19 h 15.
- Inchangé : la tâche Claude « Bilan hebdo » reste à 21 h 47 (marge après le bilan GitHub, y compris après un Short de secours).
- Docs : CLAUDE.md (directive 10, Automatismes), BILAN_CLAUDE.md, README, commentaire de `bilan.yml`.

## 06/12/2026 (bilan hebdo Claude) — premier bilan du dimanche soir, restitution en PDF
- Anthony : « le tien dès que le Short du dimanche est posté, tu peux le faire maintenant ; restitution sur PDF ou similaire, compréhensible et lisible ».
- Chiffres : 18 abonnés (base de l'objectif ×2 : cible 13/12 = 36, 20/12 = 72, 27/12 = 144) ; +13 gagnés, 4 perdus sur la semaine, dont 11 gagnés
  par le seul Short Tunnel (37 s). Shorts 7 j : 1 581 vues, 7,4 h. Longues : 0,6 h sur 12 mois (0,02 % des 3 000 h), 20 vues sur 7 j.
  Mont-Saint-Michel (longue) : 906 impressions, clic 1,1 %, 23,7 % regardé, −36,4 pts à 0:36 (11 vues engagées : à confirmer).
  Palier 1 : 3,6 % des abonnés. Jalon 31/12 (50 abonnés + 25 h) : en retard, surtout les heures.
- Cause principale de l'objectif ×2 (hypothèse à tester) : accroche des Shorts (40 à 48 % de vues engagées). Pour 36 : environ 2 700 vues de
  Shorts au taux de la semaine (8,2 abonnés / 1 000 vues) si 4 abonnés se perdent encore.
- Erreurs du bilan automatique corrigées : « 42,6 abonnés/1 000 vues sur les Shorts de ~40 s » (c'était un Short de 61 s, 2 abonnés sur 47 vues
  engagées) ; Tour Eiffel planifiée mardi alors que le sujet est déjà traité (retirée) ; règle « toutes les 40 s » inventée et règle SEO sans preuve
  retirées ; règles de 1 seul cas requalifiées en hypothèses ; 1 471 % regardé sur 4 vues pris pour un signal ; « échec de la passerelle »
  trop affirmatif ; message contradictoire (« aucune intervention requise »). Ma propre ligne « 0 abonné sur 3 Shorts de 60 s et plus » était
  fausse (2) : corrigée dans data/strategie.json.
- Code et prompts : `programmer_series` passe le calendrier par `doublons.filtrer` (test `tests/test_doublons.py`) ; l'Expert algorithme exige
  30 vues engagées avant de conclure sur un % regardé (> 100 %), `tests/test_algorithme.py` ; garde-fous ajoutés à `prompts/statisticien.md` et
  `prompts/expert_algorithme.md` (petits nombres, impressions du fil Shorts non comptées, durée réelle avant d'attribuer un chiffre).
- Enrichissements mesurables (config.yaml → statistiques.experiences) : `accroche_shorts` (dès le 07/12 : sujet ou action dès la 1re image) et
  `reaccroche_longues` (dès le 08/12 : ré-accroche avant 0:35), verdict à 6 vidéos assez âgées. Toutes les expériences en cours : attendre.
- Décisions : (1) restitution du bilan en PDF (`scripts/bilan_pdf.py`, `data/bilan/rapports/`, étape 14 bis de BILAN_CLAUDE.md) ;
  (2) tâche Claude « Bilan hebdo » recalée à 19 h 47 (dim. à mer.) pour suivre le bilan GitHub chaîné au Short (cron ne peut pas suivre
  l'événement lui-même ; si le Short passe par le secours de 20 h 47, la tâche attend sa sortie, étape 2).
- Plan : mardi 08/12 sujet par contrôle de popularité (Tour Eiffel exclue), jeudi 10/12 Masque de Fer, samedi 12/12 Joconde 1911. Bilan du 13/12 :
  relever les abonnés (cible 36) et verdict sur le cap des sujets. Demande facultative à Anthony : lien « vidéo associée » dans Studio sur les 3 Shorts
  bande-annonce (≈ 3 min/semaine, effet non prouvé). vidIQ : 0 crédit jusqu'au 13/12, étape 9 ignorée (pas une panne).

## 06/12/2026 (21 h 15) — Longues plus vives et flash d'abonnement du Gardien (décision d'Anthony : « on teste »)
- Anthony : vidéos « pas assez dynamiques » pour la rétention ; « caler une annonce flash, claire et concise, faite par le Gardien (2 ou 3 s) avant le
  départ massif des spectateurs ». Constat de base : −36,4 pts à 0:36 sur le Mont-Saint-Michel (11 vues engagées : à confirmer) ; l'appel à
  l'abonnement des longues venait après le chapitre le plus fort (25-40 %, soit 2 min 30 à 4 min), donc après la chute.
- Déjà en place (relu dans le code) : un plan toutes les 2,2 à 5 s, transitions variées, textes à l'écran, bruitages. Le levier restant = la 1re minute.
- Fait (longues seulement) : (1) `longue.flash_abonnement` (config.yaml) : le CODE insère une phrase du Gardien de 6 à 8 mots dans l'introduction
  vers 25 s (`PiloteLong.inserer_flash`, après le vérificateur ; 4 variantes en rotation ; jamais dans les 2 dernières phrases de l'intro, réservées à
  l'ouverture du Gardien) ; le rappel visuel + bruitage « pop » existants se calent dessus ; le rédacteur et l'architecte n'écrivent plus d'appel ;
  l'ancienne apparition « abonnement » du Gardien devient « enquête » (pas de second appel). (2) `longue.plan_intro` : plans de 1,8 à 3,4 s pendant la
  1re minute (avant 2,2 à 5 s ; `montage_long.decouper(..., intro=)`). (3) prompts `redacteur.md` (phrases de 6 à 14 mots dans l'intro, un fait fort
  toutes les 2 phrases) et `architecte.md`.
- Mesure : expérience `flash_abonnement_longues` (depuis le 08/12, verdict à 3 longues assez âgées de chaque côté) ; l'instant du flash est dans
  data/historique.json (`flash_abonnement_s`) pour lire la courbe de rétention à cette seconde. Limite assumée : même date que `reaccroche_longues`,
  donc effets séparables seulement par la courbe seconde par seconde.
- Pas touché : les Shorts (l'expérience `accroche_shorts` démarre le 07/12 ; flash testé sur les Shorts la semaine suivante pour ne pas mélanger).
- Tests : `tests/test_flash_abonnement.py` (17 vérifications), simulations `test-longue` et `test` OK, `test_algorithme`, `test_doublons` OK ; test de pannes lancé.
- À faire au bilan du 13/12 : décider du flash sur les Shorts (semaine du 14/12) ; âge séparé Shorts / longues et âge des abonnés (question d'Anthony du 06/12
  sur un public à 30 % de 65 ans et plus) ; lire la courbe de rétention des longues du 08, 10 et 12/12 à la seconde du flash.

## 06/12/2026 (nuit) — crash test du flash : bloqué à 3/10, causes trouvées et corrigées
- Crash test « Fortitude / Débarquement » (essais/2026-12-06, 554 s, 162 plans, 65 min, quotas Gemini déjà épuisés au départ) : statut `bloquee`,
  contrôle final 3/10 sur des IMAGES fautives (London Eye de Noël, tampon « BEST QUALITY », char jouet dans la neige, parade soviétique, champ de blé).
  Le contrôle final a eu raison : la vidéo n'aurait pas dû sortir. Rien n'est publié (essai). Le rythme des plans (3,4 s en moyenne, comme le crash test du
  30/11 noté 10/10) et le flash n'y sont pour rien : les plans fautifs sont dans le corps de la vidéo, pas dans l'intro (2 premières images IA correctes).
- Cause 1 (visuels, ancienne mais révélée) : 32 plans « archive » sur 49 venaient de photos Pixabay (Commons n'en donne que 16 sur ce sujet), et un plan
  REFUSÉ par le contrôle médias était remplacé par une recherche d'archive qui retombait aussi sur Pixabay, SANS aucun nouveau contrôle (contraire à la
  directive 8). Corrigé : `medias.chercher(..., commons_seul=True)` pour tout remplacement (vraie archive Commons, sinon IA contrôlée, sinon plan déjà validé).
- Cause 2 : un plan sans verdict du contrôle médias était accepté tel quel (« a » par défaut, jamais regardé). Corrigé : un appel de plus par chapitre
  concerné, avec la liste des plans oubliés ; le journal affiche maintenant « contrôle médias : a/b/c/aucun/sans verdict | refusés remplacés : … ».
- Cause 3 (flash) : mesuré sur mots.json, l'introduction se dit à 2,4 mots/s pauses comprises (pas 2,9) → le flash tombait à 34,7 s au lieu de 25 s,
  juste avant la chute de 0:36. Corrigé : `longue.flash_abonnement.debit_mots_s: 2.4` (sur ce texte : flash après la phrase 5, ≈ 25,6 s).
- Prompt `controle_medias.md` enrichi des cas réels refusés (directive 3). Tests : `tests/test_controle_medias.py` (nouveau), `tests/test_flash_abonnement.py`
  (cas réel 06/12 ajouté).
- Limite connue : le crash test s'est fait avec des quotas épuisés (modèles « lite ») ; la longue du 08/12 à 9 h 13 aura les quotas frais. Si le contrôle
  final bloque encore une longue, l'ancien garde-fou (un seul nouvel essai, autre sujet) s'applique ; à surveiller dans le journal du 08/12.

## 06/12/2026 (23 h 30) — Crash test « Débarquement 1944 » bloqué : vraie cause, correctifs, audit (demande d'Anthony)
- Anthony (22 h 43) : pense que le sujet (Hitler, armes, drogue) est interdit sur YouTube ; demande de tout corriger « pour que cela ne se reproduise jamais »,
  puis un audit complet. **Constat vérifié dans `essais/2026-12-06/`** : la longue (9,2 min, 65 min de fabrication, 0 €) a été bloquée par le CONTRÔLE FINAL (3/10),
  pas à cause du sujet : monétisation 9/10, 0 risque ; YouTube admet l'histoire de la guerre en cadre éducatif/documentaire (exception EDSA). Cause : 117 plans sur 162 en vidéos
  de stock Pixabay génériques (grande roue de Noël pour « Londres 1944 », char jouet dans la neige, tampon « BEST QUALITY », champ de blé), 71 requêtes de stock « datées »
  (vintage, WWII, military tank…) que la banque ne peut pas servir ; Pixabay en « 429 » ; contrôle des images probablement tourné sur un modèle de repli (quotas 3.6/3.7/3.8 épuisés, estimation de l'audit) ;
  le contrôleur monétisation ne voyait que des compteurs. Anthony informé que Hitler n'est PAS interdit (sujets très recherchés), les sujets à point focal non monétisable le sont.
- Fait : `pipeline/securite.py` (+ `tests/test_securite.py`, 84 vérifications) : filtre de sujets à risque (Shorts et longues), cadre éducatif pour guerre/nazisme, scènes
  d'époque jamais en stock (archive Wikimedia seule), mots-clés suspects des images de banque écartés, Pixabay à 1 requête/0,7 s, contrôle monétisation qui voit la part de banque
  d'images, prompts (documentaliste, controle_medias, controle_final(_long), controle_monetisation, miniaturiste, veilleurs, programmateurs, directeur_artistique), leçon au carnet,
  directive 11 de CLAUDE.md. Détail dans CLAUDE.md directive 11.
- Audit (sous-agent lecture seule) : corrigé tout de suite = repli Pexels/Pixabay de l'archive (bloquant), apostrophes courbes, faux positifs/négatifs des regex, époque mal détectée,
  cadre éducatif absent à l'écriture, seuil de blocage 3 contre « note 4 » du prompt, Shorts d'époque, température 0,1 des contrôles d'images.
- **Non corrigé, à décider avec Anthony** : (1) contrôle final « fail-open » (panne ou clé `publier` absente = la vidéo sort) : choix du 30/11 pour ne pas perdre une vidéo faute de quota ;
  (2) plafond de banque d'images (≤ 40 %) en porte de code avant le rendu : les 4 longues en ligne ont 48 à 71 % de plans de banque (risque « contenu inauthentique ») ;
  (3) réponses aux commentaires : ne jamais répondre à « es-tu une IA ? » = risque de pratique trompeuse ; (4) « Faits vérifiés » et « Pexels et Pixabay » ajoutés sans condition aux
  descriptions ; (5) disjoncteur ReadTimeout Gemini + points de reprise (script, voix) ; (6) workflows : groupe de concurrence séparé pour `premier_commentaire`, échec du push signalé ;
  (7) teaser/satellite ne passent pas par `securite` (sujets dérivés d'une longue déjà contrôlée) ; (8) titre « l'incendie de 1914 » de la longue Notre-Dame : source lue
  contradictoire (raid aérien du 11/10/1914), à relire.
- Tests : `test_securite`, `test_doublons`, `test_secours`, `test_algorithme`, `test_heures`, `test_flash_abonnement` OK ; simulations `test-longue`, `test` et `tests/test_pannes.py` : exit 0 (23 h 24, 23 h 25, 23 h 41), relancés après fusion avec les correctifs parallèles du crash test (commit e18bbd1 : `commons_seul`, verdicts « sans », re-demande des plans oubliés ; `historique` = `commons_seul` + 2e essai raccourci) : exit 0 (23 h 49, 23 h 50, 00 h 06), `tests/test_controle_medias.py` OK, `git status` : seuls les fichiers voulus modifiés (rien écrit dans `data/` par les simulations).

## 06/12/2026 (23 h 30) — Sujets sensibles : contrôle de Claude OBLIGATOIRE avant toute publication (décision d'Anthony)
- Question d'Anthony : un sujet comme Hitler pourrait-il sortir en tête des tendances à l'approche de Noël ? Réponse de Claude : aucune règle
  du pilote ne l'en empêchait (critères = top recherches + connu de tous ; seul un « interdit » dans les prompts du veilleur : haineux, politique
  partisane, drames récents). Vérification des tendances : impossible ce soir (vidIQ à 0 crédit, Google Trends lu = copie de fin octobre) ; rien
  ne montre que ce soit un sujet de Noël. Anthony : « à voir si c'est un flop, on se cantonera au top tendance », puis « il faut faire super
  attention avant ce genre de vidéos ! Un contrôle par toi avant chaque publication est obligatoire ! » et il a donné l'accès au dépôt.
- Risque rappelé à Anthony : pas le flop, mais la limitation des pubs ou un strike pour TOUTE la chaîne (irréversible, contrairement à un flop).
  Test limité conseillé et accepté : un seul Short d'abord, angle factuel, pas de symboles nazis, retour au top tendance si les chiffres sont
  mauvais ou si YouTube limite les pubs.
- Fait (directive 12 de CLAUDE.md, qui complète la directive 11 « sécurité des sujets et des images ») : `pipeline/sensibles.py` + `config.yaml → controle_sensible`. Le CODE compare sujet, titre, description, tags et
  voix off à une liste large de mots (nazisme et dictateurs, génocides, terrorisme, extrémisme, politique d'actualité, sujets à risque
  pour les annonceurs ; accents et majuscules ignorés, « SS » cherché en majuscules). Mot trouvé → la vidéo est envoyée en PRIVÉ SANS date de
  sortie (`YouTube.televerser(..., garder_prive=True)`), statut `fabriquee` + `controle_claude.etat = "en_attente"`, jamais de `publication` (donc ni
  bande-annonce, ni satellite, ni relance, ni premier commentaire), exclue des analyses (`ids_ignores`), dossier de relecture
  `data/controle_claude/<video_id>/` (fiche, voix off, miniature, planche de 6 images), alerte Telegram. Branché dans le Short (`orchestre.py`)
  et la longue (`longue.py`).
- Feu vert : Claude relit, écrit `{video_id, decision: valider|refuser, publier_a, note}` dans `data/controle_claude/decisions.json`, met
  `controle-claude` dans `commandes/outil.txt` ; l'outil (`main.py controle-claude`, `YouTube.mettre_en_ligne`) publie tout de suite ou à l'heure
  donnée, ou garde la vidéo en réserve (privée). Workflow `outils.yml` mis à jour (action + commit de `data/`).
- Limites assumées : (1) une vidéo en attente compte comme « faite du jour » (pas de vidéo de secours) : si Claude la refuse, relancer un Short
  à la main ; (2) Claude ne relit que quand une session s'ouvre (Anthony écrit « contrôle ») ou à un bilan : une vidéo sensible peut donc attendre
  plusieurs heures en privé, sans jamais sortir seule ; (3) liste de mots volontairement large (faux positifs = une relecture), modifiable par
  `mots_en_plus`. Option non créée (Anthony veut peu de tâches programmées) : une tâche Claude qui relit à heure fixe les vidéos en attente.
- Tests : `tests/test_sensibles.py` (détection, mise en attente, décisions, Short et longue de bout en bout en simulation), `main.py test`,
  `test-longue`, `test_doublons`, `test_algorithme`, `test_flash_abonnement`, `test_heures` OK ; test de pannes lancé avant le push.

## 07/12/2026 — Liens sous les Shorts non cliquables (signalé par Anthony)
- Cause : YouTube rend volontairement non cliquables les adresses dans les commentaires et descriptions des Shorts
  (support.google.com/youtube/answer/13748639). Anthony a autorisé la correction.
- Fait : le commentaire automatique des Shorts n'a plus d'adresse, il donne le titre de la longue à chercher sur la chaîne ;
  outil `liens-commentaires` pour réécrire les commentaires déjà en ligne (anciens textes gardés dans
  `data/liens_commentaires.json`). Tests : `tests/test_liens_commentaires.py`, simulation Short et `test_pannes` OK.
- Pas changé : l'adresse dans la description des Shorts (non cliquable aussi).
- Lien cliquable possible seulement par « vidéo associée » (appli YouTube Studio, fonctionnalités avancées), pas d'API.

## 07/12/2026 (13 h 39) — « Vidéo associée » : prévu ce soir avec Chrome (Anthony)
- Anthony : « garde ça en tête, je t'ouvre Chrome ce soir ». À faire dans YouTube Studio, dès qu'il dit que Chrome est ouvert :
  « vidéo associée » → longue Titanic (xesjxtFBEyA) sur TFE2NvNemMU et pgJk-6DlQBM ; longue Mont-Saint-Michel (7nRPgXbfI3s)
  sur nGcZnL3WSIY et 8oW_VTPi1_s ; longue Notre-Dame (uncTDv-BVeM) sur 0-LEeu2unok et jEHA7MIvEE4 ; et le Short du 07/12
  vers la longue qu'il cite.

## 07/12/2026 (13 h 45) — Idée d'une 2e chaîne d'humour animalier (à l'étude, rien de décidé)
- Anthony : chaîne de Shorts pur divertissement, même objectif de monétisation, tout via GitHub ; exemples zp83JDJj-R0,
  4M1mLjJX0Yg, GrH2wiwpW0I, « que l'on pourrait faire 100 % nous-mêmes ». Il ouvre Chrome ce soir : les regarder aussi.
- Analyse IA des 3 exemples (`data/connaissances/exemples_videos.json`) : vidéos amateurs reprises d'Internet, sans voix,
  bruitages ; les 2 Shorts sont des « Top 5 » (239 000 et 1,18 M de vues), le 3e dure 24 min (3,15 M).
- Avis de Claude : ne pas reprendre les vidéos d'autrui (non monétisable, risque de strike pour Faits Cachés). On peut
  reprendre le format, pas les images ; nos outils gratuits ne génèrent pas de vidéo.
- Nouvel outil `regarder` (liens dans `commandes/regarder.txt`) : Gemini (modèles « lite ») analyse des vidéos YouTube.

## 07/12/2026 (14 h 30) — Lien cliquable automatique depuis les Shorts (Anthony : « il y a un moyen, trouve-le »)
- Trouvé (aide YouTube officielle 13748639) : dans les commentaires de Shorts, les #hashtags et @mentions sont cliquables.
- Fait : hashtag propre à chaque longue (`#FaitsCachesTitanic`…) ajouté à sa description (nouvelles longues d'office,
  anciennes par l'outil `liens-commentaires`) ; commentaires des Shorts (nouveaux et en ligne) : « 👉 #hashtag ou @faits.caches ».
- Pas vérifié : que la page du hashtag affiche la longue (indexation YouTube, quelques heures possibles) → Anthony teste d'un
  toucher. Si ça ne marche pas : garder la seule mention @faits.caches. Tests unitaires, simulations `test` et `test-longue` OK.

## 07/12/2026 (14 h 36) — Hashtag : page vide, retiré des commentaires
- Essai d'Anthony (capture) : toucher le hashtag ouvre « Rien ici pour le moment ». Erreur de Claude : appliqué aux 6
  commentaires sans essai préalable. Cause non établie (indexation en cours ou hashtag trop neuf).
- Fait : commentaires (en ligne et futurs) = « titre est sur @faits.caches ». La mention n'est pas encore vérifiée
  (Anthony doit la toucher). Hashtags laissés dans les descriptions des longues : à réessayer ce soir depuis la longue.

- 07/12 14h45 (Anthony : la mention @faits.caches n'est pas cliquable et le commentaire est trop long) : essai d'un commentaire très court sur UN seul Short (TFE2NvNemMU) via `corriger` (data/corrections.json → `commentaire`). Rien d'autre ne change avant son retour.
- 07/12 14h50, décision d'Anthony (mention testée : non cliquable) : commentaire sous les Shorts = « ▶ Vidéo complète sur notre chaîne » + question très brève (≤ 45 caractères, imposée par le code), rien d'autre. Appliqué aux 6 Shorts en ligne et aux suivants.

## 07/12/2026 (15 h 50) — Images de banque et monétisation : règles vérifiées, remplacement proposé (en attente d'Anthony)
- Anthony : « c'est important que l'on sache tout sur ce sujet et agisse en conséquence ».
- Page officielle relue le 07/12 (support.google.com/youtube/answer/1311392) : quatre rubriques (contenu générique ou répétitif, contenu réutilisé,
  contenu décevant ou rebutant, personas IA sur sujets sensibles). Les images de banque n'y sont pas citées, aucun seuil. Refusé : vidéos
  similaires avec peu de commentaire ou de variation, diaporamas à narration faible, IA sur gabarit sans point de vue propre. Le Gardien n'est pas
  un « faux expert » tant qu'il reste fictif et ne conseille ni santé, ni argent, ni droit, ni politique.
- Sources secondaires (non officielles) : vague de démonétisations de chaînes IA et sans visage du 16 au 23/11/2026.
- Le plafond de 40 % de banque était une idée interne, pas une règle YouTube.
- Proposé (pas encore fait) : (1) fonds de 60 à 80 vraies images du sujet (Wikimedia : articles et catégories, domaine public et CC0 d'abord, à cause
  de la longueur des crédits en description), 2 à 3 cadrages par image ; (2) schémas animés maison (cartes, frises, chiffres, documents surlignés) ;
  (3) peu de reconstitutions IA, marquées « Reconstitution » ; (4) banque réservée aux ambiances. Calendrier proposé : construction et crash test
  mercredi 09/12, essai sur UNE seule longue avant de généraliser. Rien ne change pour la longue du 08/12.

## 07/12/2026 (17 h) — Demande d'Anthony : une réserve de vidéos + un protocole remis au propre
- Anthony : « il nous faut des Shorts et des longues d'avance au cas où il y a une erreur comme ce soir » ; « tout revoir au propre,
  notre protocole est trop brouillon, des doublons, des choses inutiles ».
- Constats (audit en lecture seule) : aucune réserve utilisable ; essai Napoléon de 16 h 30 : analyste + statisticien = 650 s sur 1021 s avant
  la fabrication, puis plus de modèle pour le monteur ; cron GitHub en retard (16 h 29) = un essai de plus au milieu du dépannage ;
  2 rappels Claude pour le même crash test ce soir (19 h 10 et 19 h 20) ; CLAUDE.md + JOURNAL.md ≈ 130 000 caractères relus à chaque session ;
  « Repères » dit bilan à 21 h 47 (réel : 19 h 47) ; 8 agents d'analyse.
- Proposé, EN ATTENTE du « go » d'Anthony, rien de changé : (1) réserve de 3 Shorts + 1 longue, contrôlés, en privé, sortis par le code
  sans IA si rien n'est prêt à l'heure ; (2) plus d'analyse dans la fabrication (dimanche seulement) ; (3) un seul déclencheur + un filet du soir ;
  (4) un CLAUDE.md court, vieux journal archivé. Chantier après la longue du 08/12.

## 07/12/2026 (17 h) — Exigences YouTube : pilote durci (Anthony : « modifie tout en ce sens »)
- Règles et faiblesses : `data/connaissances/exigences_youtube.md`. Code : `pipeline/exigences.py`.
- Contrôle final, monétisation ou vérification des faits en panne, ou événement central non confirmé → vidéo PRIVÉE
  jusqu'au contrôle de Claude (même mécanisme que les sujets sensibles).
- Gardien : plus de preuves inventées ni de phrases d'ouverture / fin toutes faites. Titres : second essai si même moule.
- Vérificateur : lit les passages de l'article qui parlent du fait. « Faits vérifiés » retiré des descriptions.
- Montage de secours si le monteur IA est en panne (3 Shorts perdus ce jour : quota Gemini, 2 blocages du contrôle final).
- Rectificatifs mis en ligne : Notre-Dame 1914 (longue + 2 Shorts), cage du Mont-Saint-Michel, Titanic.
- **Longue du mardi 08/12 retenue pour relecture** (`controle_publication.dates_relecture`) : rappels à 11 h 15 et 14 h.
- Ce soir, UN SEUL crash test (deux rappels programmés existent à 19 h 10 et 19 h 20) : si `essai.yml` a déjà été lancé
  aujourd'hui, ne pas le relancer. Il doit aussi vérifier ces changements en réel.
- À décider avec Anthony : passer en privé les vidéos au fond faux ; réponse du Gardien à « es-tu une IA ? ».
- À faire mercredi 09/12 : moins d'images de banque (images réelles du sujet, schémas, « Reconstitution » à l'écran).
- **Bilan du soir (17 h 25)** : pas de Short publié à cette heure (1 retiré pour fait faux, 3 bloqués par le contrôle
  final, 1 en échec). Quota images Cloudflare et en partie Gemini épuisés par ces essais : le créneau de secours de
  20 h 47 tentera seul ; ne PAS relancer à la main. Pas de crash test ce soir (il serait bloqué faute d'images) ; la
  relecture de la longue demain remplace ce test. Notre-Dame et Mont-Saint-Michel restent « verrouillées » (ni Shorts
  satellites ni liens) tant qu'Anthony n'a pas décidé.

## 07/12/2026 (18 h 45) — Pourquoi les Shorts ont été bloqués, et correctif (demande d'Anthony)
- Causes (journaux des essais) : (1) quota d'images IA vide ou image refusée → photos cherchées avec les premiers mots
  anglais de la consigne (Concorde : 13 photos hors sujet), et le contrôle image lisait « None » ; (2) les images
  refaites au dernier tour n'étaient jamais revérifiées (Orsay, Inception : texte raté à l'écran) ; (3) plus de
  modèle IA pour le montage (déjà corrigé) ; mes relances à la main ont vidé le quota d'images.
- Corrigé (`tests/test_images_secours.py`) : photos Wikimedia créditées de l'événement précis (clé `archive` du
  directeur artistique), puis du sujet ; revérification des images refaites ; stock daté interdit en secours.
- Essai réel 18 h 07 : Short « Quand Pearl Harbor bascule en enfer » (4izt2WTXL1M), contrôle final 10/10, public à
  18 h 22. Relu après coup (outil `regarder`) : aucun symbole haineux ni cadavre ; images faibles (monuments aux
  morts, rien de Pearl Harbor) → recherche précise ajoutée ensuite.
- À décider par Anthony : « guerre » n'est pas dans la liste de `sensibles.py` ; ce Short n'a donc pas été retenu
  pour mon contrôle avant sa sortie. L'ajouter retiendrait en privé tout sujet de guerre jusqu'à ma relecture.

## 07/12/2026 (19 h 25) — Crash test de validation de 19 h 20 : volontairement NON lancé
- Raison : fenêtre de quotas du 07/12 (9 h → 9 h) déjà vidée par les essais de l'après-midi (data/quotas/pilote_youtube.json : gemini-3.5/3.6/3.7/3.8-flash et
  3-flash-preview épuisés, seuls les « lite » restent ; images Cloudflare épuisées d'après le bilan de 17 h 25). Un essai maintenant referait les conditions de
  dimanche (modèles de repli, images manquantes) : bloqué sans rien apprendre. Même décision que le bilan de 17 h 25 (« pas de crash test ce soir »).
- Le Short du 07/12 (Pearl Harbor, 4izt2WTXL1M, 10/10) est déjà en ligne : la validation en réel des correctifs du 06/12 (Commons seul, plans oubliés redemandés,
  flash à 2,4 mots/s) se fera sur la longue du 08/12 à 9 h 13 (quotas frais), relue par Claude (rappels 11 h 15 et 14 h) ; lire alors dans son journal la ligne
  « contrôle médias : … | refusés remplacés : … » et `flash_abonnement_s` (attendu ≈ 25 s).

## 07/12/2026 (19 h 30) — Pourquoi autant d'erreurs de publication aujourd'hui, et ce qui change (demande d'Anthony)
- Anthony : « pourquoi autant d'erreurs de publication ? Que cela ne se reproduise pas. On apprend de nos erreurs. »
- Bilan du jour : 6 Shorts tentés, 1 publié (Pearl Harbor, 18 h 22). Notre-Dame retiré (fait faux), Orsay et Inception
  bloqués (texte raté dans l'image), Concorde bloqué (photos hors sujet), Napoléon en échec (plus de modèle pour le monteur).
- Causes : (1) quotas d'images et Gemini vidés, aggravés par mes relances à la main et un essai en plus lancé par le cron
  en retard ; (2) images de secours cherchées avec les premiers mots anglais de la consigne ; (3) images refaites jamais
  revérifiées ; (4) analyses (650 s sur 1021 s) avant la fabrication, puis aucun modèle libre pour le monteur ; (5) aucune réserve
  de vidéos d'avance, donc la moindre panne = pas de Short.
- Déjà corrigé (commits du 07/12) : Wikimedia précis en secours, revérification des images refaites, plus de stock daté,
  montage de secours, vidéo privée si un contrôle est en panne (`exigences.py`), refus des symboles haineux et cadavres.
- Pas encore fait, en attente du « go » d'Anthony : réserve de 3 Shorts + 1 longue prêts en privé, sortis par le code sans IA ;
  plus d'analyse pendant la fabrication (dimanche seulement) ; un seul déclencheur + un filet du soir ; CLAUDE.md raccourci.
- Règle apprise (`data/lecons.json`) : pas d'essais manuels en série quand les quotas sont vides.
- Question ouverte : ajouter « guerre » à `sensibles.py` ? (retiendrait en privé tout sujet de guerre jusqu'à ma relecture).

## 07/12/2026 (19 h 45) — « Vidéo similaire » posée sur 7 Shorts (Claude in Chrome, Anthony a ouvert Chrome)
- Fait et vérifié un par un : TFE2NvNemMU, pgJk-6DlQBM, 4izt2WTXL1M → longue Titanic ; nGcZnL3WSIY, 8oW_VTPi1_s →
  Mont-Saint-Michel ; 0-LEeu2unok, jEHA7MIvEE4 → Notre-Dame.
- Posés d'après le plan du matin : les 4 derniers pointent vers des longues « verrouillées » depuis cet après-midi →
  question posée à Anthony (garder ou retirer). Prochains Shorts : pas de lien automatique (pas d'API).
- Méthode : Studio → « Vidéo similaire » (nom français). La chaîne est sur un autre compte Google que celui actif dans
  Chrome : ajouter `?authuser=N` à l'adresse Studio (4 ce soir) ouvre la chaîne dans un seul onglet, sans changer de
  compte ailleurs.
- 07/12 19h37, Anthony : « Pearl Harbor n'a rien à voir avec Titanic » → « Vidéo similaire » retirée du Short 4izt2WTXL1M (vérifié : Aucune). Règle : lien seulement vers une longue du même sujet. Erreur de Claude (repris la longue citée en description). En attente : retirer aussi la ligne Titanic de sa description et des futurs Shorts sans longue.
- 07/12 19h38, décision d'Anthony : « ne garde que les liens cohérents ». Les 6 « Vidéo similaire » du même sujet restent (Titanic, Mont-Saint-Michel, Notre-Dame, longues verrouillées comprises ; le verrou sur les Shorts satellites ne change pas). Ligne « dernier dossier : Titanic » retirée de la description du Short Pearl Harbor ; le code n'ajoute plus ce lien hors sujet aux Shorts (le commentaire garde « Nos vidéos complètes sont sur la chaîne »).

## 07/12/2026 — Ménage dans les agents (37 → 31)
- Anthony : « ok fait tout et prend lacces en eccriture » (sur la proposition de Claude).
- Supprimés : Analyste (format choisi par le code, 0 requête), Coach, Traducteur, Programmateur de séries.
- Fusionnés : Décortiqueur → Autopsie (nos vidéos + 2 longues concurrentes) ; Expert algorithme → Stratège (1 seule requête).
- Business manager : une décision par mois. Statisticien : le dimanche seulement (plus avant chaque production).
- Calendrier des séries retiré (10/12 Masque de Fer, 12/12 Joconde ne sont plus imposés) ; tactiques du Coach plus
  données aux agents (data/connaissances/croissance.json gardé en archive).
- Tests : tous passent en simulation (Short, longue, 9 pannes, tests/test_agents.py). Pas encore vu en réel.

## 07/12/2026 (soir) — Feuille de route du dimanche
- Anthony : « on fait intervenir tout le monde pour le gros bilan du dimanche », consignes pour tous pour la semaine,
  « une seule intervention », chacun présent dans la conception, moins d'intermédiaires sans perdre en contrôle.
- Carnet de terrain : les remarques des contrôles sont notées par le code et lues par le Stratège le dimanche.
- Consignes désormais aussi pour : directeur de la voix, directeur artistique, documentaliste, monteur des Shorts,
  Short satellite ; points de vigilance pour les contrôles (jamais d'assouplissement). Business lu avant le Stratège.
- 0 requête de plus. Les agents ne sont PAS appelés un par un le dimanche (choix de Claude).

## 07/12/2026 (soir) — Une semaine d'avance : « go » d'Anthony, codé sur la branche `une-semaine-avance`
- Anthony : « ok pour ce plan, cependant je veux 1 semaine pleine d'avance » puis « on va arriver à cette avance petit à
  petit : après avoir fait tout ce qu'il faut pour notre prochaine vidéo, on utilise le rab ».
- Fait : `pipeline/calendrier.py` (la prochaine vidéo d'abord, puis le rab jusqu'à J+7 = 7 Shorts + 3 longues, publiés
  par YouTube à leur date) ; lancement unique `auto` (9 h 13, 11 h 53, 15 h 17, 20 h 47) ; plus d'analyse pendant la
  fabrication ; vidéo d'avance relisible et retirable (`controle-claude`) ; CLAUDE.md raccourci (ancien dans docs/).
- Remplace la demande du 29/11 « Statisticien avant chaque production » (annoncé à Anthony avec le plan).
- À savoir : sujets choisis jusqu'à 7 jours avant la sortie ; une correction ne se voit qu'après la réserve.
- Dans le rab, les longues passent avant les Shorts. Aux coûts réels (Short ≈ 2 900 neurones, longue ≈ 3 900 sur
  9 500 par jour) : 3 longues d'avance en 10 jours environ, la semaine complète (7 Shorts + 3 longues) en 17 jours
  environ si rien n'échoue (simulation avec le code final).
- Reste à faire : mettre en service APRÈS la sortie de la longue du 08/12.
- Fusionné le soir même avec le ménage des agents et la feuille de route (l'autre conversation).

## 07/12/2026 (nuit) — Semaine d'avance prête sur la branche `une-semaine-avance`, pas encore en service
- Fusionnée avec le ménage des agents et la feuille de route ; tests, simulations et 9 pannes passent.
- Mise en service prévue mardi 08/12 vers 19 h, après la longue (secours mercredi 10 h 45). D'ici là, toute modification
  du lancement des vidéos (reveil.yml, pilote.yml, orchestre) est à reporter sur cette branche.

## 08/12/2026 — Longue « Musée d'Orsay » refusée par Claude (xIp6Ib25e6g), images corrigées
- Relecture : parmi les images, un plan des **dossiers Epstein** (« EFTA00001488 », FBI), une photo de mariage, une
  calculatrice… et le Gardien disait « Regarde bien ce croquis officiel ». Refusée : reste en privé, jamais publiée.
- Cause : la recherche Wikimedia acceptait tout fichier contenant les mots, et le contrôle d'images ne voyait pas leur nom.
- Code : fichiers interdits (justice, nudité, symboles haineux) ; une archive doit nommer le sujet ou un nom propre de la
  requête ; noms des fichiers donnés au contrôle d'images ; « regarde ce croquis / voici la lettre » retiré de la voix ;
  planche de relecture d'une longue sur toute la vidéo. Tests : `tests/test_archives.py`, `tests/test_refus_longue.py`.
- Une longue refusée n'est plus relancée le même jour (quotas) et son sujet reste libre : refaite le 09/12 à 9 h 13
  (40 ans de l'ouverture d'Orsay), gardée en privé pour relecture (`dates_relecture`).
- Vérifié en réel (outil `archives`) : la requête « architectural floor plan late 1970s » ramenait bien le fichier
  Epstein ; il est écarté, et les photos d'Orsay, Pompidou, Giscard, Aulenti, Monet passent. La longue du 09/12 sera le
  premier essai complet.
- Reporté sur `une-semaine-avance` le 08/12 (garde-fou « longue refusée » placé dans `calendrier.abandon`).
- 08/12 à 19 h : pas de mise en service et rien à relancer (la longue est refusée, c'est voulu) ; elle se fait mercredi 10 h 45.


## 08/12/2026 — Vidéos refusées : supprimées, plus gardées en privé
- Anthony : « toutes les vidéos refusées doivent être supprimées » ; confirmé « oui » (les 3 + automatique ensuite).
- Refus par `controle-claude` = suppression définitive (jamais une vidéo non privée ; fiche gardée dans l'historique).
  Supprimées : xIp6Ib25e6g (Orsay), qYA2MYVzlJM (Short Notre-Dame), eihfCo8rTe8 (béret).

## 08/12/2026 (après-midi) — Ratés des contrôles : réparer au lieu de jeter (Anthony : « le code n'est pas assez bon »)
- Bilan des ratés : 4 vidéos bloquées par le contrôle final + 4 en échec technique + 2 refusées par Claude ; cause
  principale = images hors sujet ; une « faute » absurde (le texte attendu était déjà écrit). Aucun refus de YouTube.
- `pipeline/reparation.py` : image désignée par le contrôle (`captures_fautives`) remplacée par une image saine de la
  vidéo, remontage, 2e contrôle (une seule fois) ; fautes absurdes écartées ; prompts : sous-titres en quelques mots =
  normal. Tests : `tests/test_reparation.py`. À mesurer sur les prochaines vidéos (`repare` dans controle_final).

## 08/12/2026 (17 h-18 h) — Audit demandé par Anthony (sous-agent, lecture seule)
- Short Michel-Ange `40HCLLjtBFU` : voix à 1,07 mot/s (95 s au lieu de 40), noté 10/10 → gardé en privé avant 18 h 30.
- Corrigé : voix Gemini < 1,8 mot/s → voix de secours ; réparation d'une longue (plantage vidéo → photo, crédit de
  l'image refusée) ; suppression réservée aux refus explicites (`a_supprimer`), jamais une simple réserve.
- Erreur de Claude : la fusion du matin avait PERDU sur `une-semaine-avance` le filtre d'archives des longues
  (`git checkout --ours` sur longue.py) alors que le journal disait « reporté ». Réappliqué, avec un test.

- 08/12/2026 (17 h 30) — Contre-audit : rien de grave. Corrigé : une voix lente est refaite une fois avant la voix de secours ; le Short Michel-Ange gardé en privé est sorti des analyses (`ignorer`). Restent : contrôles plus faibles quand les quotas gratuits sont épuisés ; bilan, business, commentaires et statistiques non audités.

- 08/12/2026 (19 h) — Anthony : « je ne sais jamais si ça va passer ce soir » ; « corriger durablement et publier ». Réponse : le correctif durable est l'avance (mise en service le 09/12) + message Telegram « Ce soir » au passage de 15 h 17 (`calendrier.etat_du_soir`). Short du jour relancé à 18 h 49 à sa demande.

- 08/12/2026 (19 h 45) — Anthony : « dorénavant ça sort à l'heure et on prend de l'avance », carte blanche sur GitHub
  (CLAUDE.md, directive 14). Semaine d'avance MISE EN SERVICE ce soir (au lieu du 09/12 à 10 h 45). Ajouts, audités :
  remplacement d'un Short retenu non relu à 15 h, rattrapages 13 h 13 et 16 h 33, 4e essai après 15 h, jamais 2 vidéos
  le même jour à la validation, décisions de Claude non écrasées par une fabrication (`fusion-historique`).

- 08/12/2026 (21 h 30-22 h) — Anthony : « parfaite ou on ne la sort pas » (directive 15). Short Versailles `aGX8NmQi-Gs`
  retiré du programme et gardé en plan B (texte creux, image d'un autre château, noté 10/10). Cause : scénariste sans
  sources → 6 phrases réécrites en généralités par le vérificateur sans recherche Google. Corrigé : sources Wikipédia
  données au scénariste, retenue si note < 9 ou texte vidé, image d'un autre lieu remplacée, plus d'avance avec les
  petits modèles, sources gardées 10 jours. À construire : outil pour remplacer une image d'une vidéo déjà envoyée.

- 08/12/2026 (22 h) — Anthony : « tu modifies avant de publier, pas besoin de m'en informer ; s'il y a une erreur tu corriges et voilà ». Directive 15 complétée. La tâche quotidienne de relecture n'a PAS pu être créée (refus du système d'autorisations) : seul le 09/12 est couvert (rappels 10 h 30 et 14 h).

- 08/12/2026 (22 h 43) — Tâche « Contrôle des vidéos avant sortie » créée à la demande d'Anthony (nouvel essai) : tous les jours 13 h 47 et 16 h 47, relecture et correction selon la directive 15, message seulement si une vidéo ne sort pas ou si une action est nécessaire. Remplace la ligne précédente « n'a pas pu être créée ».

- 08/12/2026 (22 h 45) — Anthony : corriger dès qu'un souci est vu ; il veut seulement un compte rendu « la vidéo est OK », sans les étapes intermédiaires. Directive 15 et tâche de contrôle mises à jour.

- 08/12/2026 (23 h 50) — Anthony : « pas besoin de m'avertir pour ça car tu corrigeras avant ». Plus d'alerte sur les problèmes ; seulement le « OK » quand la vidéo est prête. Tâche de contrôle mise à jour.

- 09/12/2026 (11 h) — Contrôle Claude demandé par Anthony : longue Orsay `wroWsttVbvc` refusée (image de mosquée d'Istanbul, « quais de 240 m » non vérifié, crédits sans rapport ; refus déjà posé à 10 h 45, confirmé) ; Short Louis XVI `pABXfo0dorY` validé (sort à son jour, 18 h 30).

## 09/12 (midi) — outil retoucher, Orsay refusée, sources Wikipédia
- Outil `retoucher` en service (`commandes/retouche.txt` : `video=`, `run=`, `artefact=`, `capture=N | requête | rang`) : remplace une image dans une vidéo déjà envoyée sans tout refabriquer (plans refaits, incrustés dans le mp4 d'origine, audio copié), garde la date de sortie, supprime l'ancienne. Test : `tests/test_retouche.py`.
- Short Louis XVI retouché deux fois, jugé OK : `2n6NV2S7AdI`, 18 h 30 aujourd'hui.
- Longue Orsay `wroWsttVbvc` refusée (sources Wikipédia sans rapport dans la description) : le pilote la refait demain avec des quotas neufs.
- Cause racine des sources hors sujet : `tendances.wikipedia_contexte` renvoie les 3 premiers résultats de recherche sans filtre. Correctif : `tendances.wiki_pertinentes` (un mot significatif commun avec le sujet) appliqué dans `longue.py`. Test : `tests/test_sources_wiki.py`.
- Compte rendu à Anthony : une ligne « ✅ … : OK » par vidéo, rien d'autre (directive 15).

## 09/12 (12 h) — Short Concorde : contrôle trop faible
- Anthony : le Short Concorde (`9Ha-wHQTcgw`, sorti le 08/12 à 18 h 59) montrait un avion généré « vaisseau spatial » ; la planche montrait en plus une femme, un arbre, un livre sans rapport. Mon contrôle ne regardait pas assez.
- Mis en privé tout de suite, puis 4 retouches (outil `retoucher`, nouveau mode `apercu=1` pour voir la planche d'une vidéo déjà en ligne) : vraies archives Commons (Concorde 001, Berlin-Tegel, 1977, cockpit). Nouvelle vidéo `Ar62NpypfXg`, PRIVÉE, non programmée. Les intermédiaires sont supprimés ; l'original `9Ha-wHQTcgw` reste en privé.
- Retenue : la voix off est molle (« peut parfois être interceptée… », « s'est déroulé avec succès ») ; on ne la sort pas (directive 15). Elle sert de plan B de Short si besoin.
- Piège : une retouche en chaîne repart de l'artefact d'origine ; il faut donner TOUTES les captures à chaque fois.
- Leçon ajoutée dans `data/lecons.json` (contrôle : chaque capture + chaque phrase de la voix off).

## 09/12 (14 h) — contrôle drastique (Anthony : « raison de ban de la chaîne »)
- `controle_publication.relecture_claude_toutes: true` : TOUTE vidéo (Short et longue) reste en privé jusqu'à ma décision « valider ». Le Short de 18 h 30 n'est donc plus publié sans relecture ; sans relecture il ne sort pas (plan B).
- Contrôle final (Short et longue) : doit décrire chaque capture (`par_capture`) ; capture « hors_sujet » = remplacée, note ≤ 6, publication refusée ; trop d'images « ambiance » = note ≤ 8 ; sans description complète le contrôle n'est pas rendu (`exigences.durcir_controle`). Prompts `controle_final`, `controle_final_long`, `controle_image` durcis (objet réel dessiné par IA infidèle = rejet).
- Phrases vagues détectées par le code (`exigences.phrases_molles`) = vidéo retenue.
- Tâche « Contrôle des vidéos avant sortie » : 10 h 47, 13 h 47, 16 h 47 ; relecture capture par capture et phrase par phrase, décision « valider ». CLAUDE.md directive 16. Tests : `tests/test_controle_drastique.py`.

## 09/12 (14 h 10) — relecture du Short Louis XVI (directive 16)
- Planche regardée capture par capture, voix off phrase par phrase : une gravure avec légende lisible remplacée (3e retouche), mention Pexels/Pixabay inexacte retirée de la description. Short `UEMVAEQUSMA`, programmé 18 h 30, OK. Plan B Versailles inchangé.

## 09/12 (14 h 20) — Short Louis XVI : la planche à 6 captures ne montrait que 8 plans sur 22 (relecture n° 2)
- Planche complète de l'ORIGINAL (une image toutes les 1,2 s, `montage.planche_complete`, aussi écrite dans le dossier de relecture des Shorts) : 14 plans restent des images IA génériques sans rapport (grille de jardin, œil d'une femme, salle de bal, orateur IA, homme IA censé être Louis XVI, mains liées, lame, fleur dans la neige…). Le « OK » de 14 h 10 reposait sur 6 images seulement : **pas OK**.
- Outil `retoucher` : nouvelle ligne `plan=N | requête | rang` (plan n° N de la vidéo, pas seulement les 6 captures). Retouche complète du Short (tous les plans en archives Commons) en cours ; elle remplace `UEMVAEQUSMA`. Ne PAS annoncer « OK » avant la fin ; à 16 h 47, relire la planche_complete.jpg de la dernière version.

## 09/12 (15 h 10) — relecture n° 2 du Short Louis XVI, refus d'Orsay appliqué
- Short Louis XVI refait en archives Commons sur les 22 plans (`z2OCDatjmT8`, programmé 18 h 30, seule version restante ; anciennes `2n6NV2S7AdI`, `nWsJ08ZRgQE`, `0ZJi-0lzEVI`, `UEMVAEQUSMA` supprimées). Planche complète regardée image par image : tout est le sujet (bas-relief et décret du 21/09/1792, portraits Callet, Duplessis, Danloux, galerie des Glaces, carte de 1789, gravures du procès, du Temple, du 10 août, des adieux, chapelle expiatoire). Aucune image IA.
- Texte relu phrase par phrase : faits justes (21/09/1792, « Louis Capet », 21/01/1793 ; 26 millions = ordre de grandeur courant). Restent des tournures d'ambiance (« l'homme le plus puissant d'Europe », « silence de mort… salle glaciale ») : pas de faute de fait, gardé. À éviter dans les prochains scénarios (consigne au Stratège).
- Description : crédits complétés, mention Pexels/Pixabay retirée. `medias.court` : crédits désormais coupés au mot entier.
- Code : `montage.planche_complete` (planche_complete.jpg dans le dossier de relecture des Shorts et l'aperçu), `retouche` accepte `plan=N | requête | rang`. Tests : `test_planche_complete.py`, `test_credits.py`, `test_retouche.py`, `test_sensibles.py` (OK).
- Erreur corrigée : le refus d'Orsay `wroWsttVbvc` (10 h 45) n'avait jamais été appliqué (« fait » écrit à la main dans decisions.json). Appliqué à 15 h : supprimée de YouTube. Règle : ne jamais écrire « fait » à la main, c'est l'outil `controle-claude` qui le pose.
- Deux sessions Claude ont retouché le même Short à quelques minutes d'écart (3e retouche de l'autre session = UEMVAEQUSMA). Pas de dégât, mais : une seule session à la fois sur `commandes/retouche.txt`.
- Concorde `Ar62NpypfXg` et Versailles `aGX8NmQi-Gs` : restent en privé, non programmés (voix molle / texte creux). « OK » déjà annoncé à Anthony pour le Short de ce soir (`ok_annonce`) : pas de nouveau message.

## 09/12 (15 h) — règle d'Anthony : corrigeable ou supprimée tout de suite (directive 17)
- Anthony : une vidéo est corrigeable (corrigée avant sa sortie, donc jamais en privé hors programme d'avance) ou elle est supprimée immédiatement ; plus de mise de côté ni de plan B.
- Supprimées : Versailles `aGX8NmQi-Gs`, Concorde `Ar62NpypfXg` et son original `9Ha-wHQTcgw`, Michel-Ange `40HCLLjtBFU` (outil `corriger`, `statut: supprimer`). Leurs sujets redeviennent libres (jamais sortis ; Concorde sorti ~16 h le 08/12 : à voir par le pilote).
- Code : `sensibles.supprimer_definitivement` ; Shorts d'une longue retirée supprimés avec elle (avant : mis en réserve) ; anciennes versions d'une retouche non supprimées = `orphelines`, retentées par `controle-claude` ; `corriger` accepte `statut: supprimer`, `prive` = retrait d'urgence. Tests : `test_suppression`, `test_retouche`, `test_sensibles`.
- CLAUDE.md : directive 17, plan B retiré (directives 15 et 16).


## 09/12 (16 h 55) — relecture n° 3 du Short Louis XVI `z2OCDatjmT8` : REFUSÉ (voix off)
- Images : planche + planche_complete regardées image par image, toutes justes (archives Commons : bas-relief et décret du 21/09/1792, portraits, Temple, Convention, 10 août, adieux, chapelle expiatoire). Aucune image IA. Seul bémol : 19,8-22,2 s, la tour du Temple et la séparation de la famille illustrent « quand il entre dans la salle ».
- Texte relu phrase par phrase avec la règle de la directive 16 (un fait précis par phrase, rien d'inventé) : 5 phrases sur 10 n'y répondent pas (« l'homme le plus puissant d'Europe », « silence de mort… salle glaciale », « habit sombre », « la foule réclame déjà sa tête », « un destin tragique qui a marqué l'Histoire »). Les pages lues (justice.gouv.fr, worldhistory.org, futura-sciences.com, herodote.net) ne mentionnent ni silence ni tenue ; population en 1789 : 28 millions (Hérodote), la voix dit 26 (ordre de grandeur, pas retenu comme faute). Dates exactes : 21/09/1792, 21/01/1793 ; 1re comparution le 11/12/1792.
- Décision : le « OK » de 15 h 10 (même texte, « tournures d'ambiance gardées ») ne tenait pas face à la règle écrite. Texte non corrigeable (voix et sous-titres incrustés) → `refuser` (directive 17), outil `controle-claude`. Aucun Short ce soir (directive 15 : pas de plan B). Le message « OK » envoyé à Anthony à 15 h est corrigé par une notification.
- Leçon ajoutée (`data/lecons.json`, pour le scénariste) : chaque phrase d'un Short = un fait vérifiable ; seules l'accroche et l'appel à s'abonner font exception.
- Rappel de méthode : un Short retouché reste « programmé » sans état `en_attente` (la retouche garde la date), donc `valider` ne s'applique pas : seule ma relecture bloque ou laisse sortir.

## 09/12 (17 h 55) — état des lieux de fin de journée (demande d'Anthony : « je ne veux rien perdre »)
- Programmées : 0 ; en attente de correctif ou de relecture : 0 ; gardées en privé : 0. Aucun Short ce soir. Prochaine sortie prévue : jeudi 10/12 (longue 17 h 30, Short 18 h 30), rien de prêt ; dépend du pilote (20 h 47, puis 9 h 13) et de ma relecture (13 h 47, 16 h 47).
- Supprimées le 09/12 : Louis XVI `z2OCDatjmT8` et ses 5 versions intermédiaires, Orsay `wroWsttVbvc`, Concorde `9Ha-wHQTcgw` et `Ar62NpypfXg`, Versailles `aGX8NmQi-Gs`, Michel-Ange `40HCLLjtBFU`. Le 08/12 : Orsay `xIp6Ib25e6g`, Notre-Dame Short `qYA2MYVzlJM`, béret `eihfCo8rTe8`. En ligne : 3 longues et 9 Shorts (dernier : Pearl Harbor le 07/12).
- Relevé complet (motifs, identifiants) copié dans le doc du Projet « Faits Cachés » : `claude/releve-videos-09-12.md`.

## 10/12 (10 h 55) — relecture de 10 h 47 : 3 vidéos refusées (supprimées), rien ne sort ce soir pour l'instant
- Longue Sissi `VBW7idYfqIk` (prévue ce soir 17 h 30) : miniature = lac Seneca à Geneva (État de New York), sans Sissi ; nombreux plans hors sujet (cathédrale de Milan sous « corset : 40 cm », forêts, carte de l'Antarctique, journal anglais « Extra », chaises, verre), scènes de corset IA ; hôtels Beau-Rivage de Lausanne et de Neuchâtel au lieu de Genève. Texte faux : Lucheni (né en 1873) mis en parallèle avec l'enfance de Sissi (années 1840) ; « au même moment » (1889) il « se radicalise en Suisse » (il a 16 ans, arrive en Suisse vers 1897) ; taille 40 cm (50 cm couramment cité). Refusée : pas d'autre longue aujourd'hui, le pilote la refait demain.
- Short Louis XVI « armoire de fer » `i7YSIkzVJPM` : 100 % images IA ou hors sujet (femme moderne en robe à fleurs, faux Louis XVI, portes modernes, maillet de juge) ; armoire ouverte par le seul Roland le 20/11/1792 (la voix dit « les ministres » puis « les députés ») ; « coffre d'acier » ; titre terminé par « 10 déc. ». Refusé.
- Short Concorde « l'avion grandissait » `GeRkAa1Nl80` : « en 1969 les ingénieurs constatent la dilatation » (inventé, prévu à la conception) ; « commandes entièrement électriques » (secours mécanique conservé) ; hublot d'avion moderne, cockpit d'un autre avion. Refusé.
- Constat pour la prochaine session (à traiter, pas fait ici) : `securite.forcer_archive` ne bascule en archives que les plans « stock » à requête datée ; les plans générés par IA ne sont jamais concernés. Résultat : un Short sur Louis XVI entièrement en images IA, contraire à la directive 11. Piste : sujet historique → plans IA de personnes, objets et lieux réels interdits (archives obligatoires), audit complet avant (directive 2).

## 10/12 (13 h 47) — relecture : Short Jean Gabin refusé ; Shorts d'époque désormais 100 % archives Commons
- Short Jean Gabin `hiirSdFALrU` (prévu ce soir 18 h 30) : 16 plans sur 16 en images IA (faux Gabin sur scène, en studio, sur un paquebot, dans un char ; marquise « Cinema Paradiso » ; char générique ; liasses « CASH » ; projecteurs et bobines). Phrase 7 sans aucun fait précis (« physique imposant… plus grands truands et commissaires ») ; « 161 millions de spectateurs après la guerre » non sourcé ; description : « Vidéos : Pexels et Pixabay » sans vidéo, aucun crédit. Refusé (supprimé, outil `controle-claude`) : le pilote refait le Short du jour (15 h 17, 16 h 33), relecture à 16 h 47.
- Cause commune aux refus du 10/12 (Louis XVI `i7YSIkzVJPM`, Gabin) : pour un Short, l'IA était la source principale des images, même pour un sujet d'époque. Corrigé (`orchestre.branche_images` → `gen_historique`) : sujet d'époque (`securite.est_historique`) = UNIQUEMENT des photos Wikimedia Commons, d'abord une recherche par plan (`commons`, nouveau champ du directeur artistique, avec un nom propre), sinon les photos du sujet, sinon la photo voisine ; jamais d'IA ni de banque ; trop peu de photos différentes (avant OU après le contrôle image) = échec franc. Contrôle image : la personne célèbre du sujet est attendue sur une archive, une archive « par plan » doit appartenir au sujet. Description : « certaines images générées par IA » seulement s'il y en a ; « Vidéos / Photos / Vidéos et photos : Pexels et Pixabay » selon l'écran. Leçon ajoutée pour le directeur artistique.
- Méthode (directive 2) : audit en lecture seule (3 défauts sérieux + 7 mineurs, tous corrigés sauf `reparation.reparer_short` qui choisit l'image saine par numéro, défaut ancien), tests `test_images_secours` (28 vérifications), suite complète, simulation `PILOTE_MOCK=1 python main.py test`, 2e audit : 0 problème bloquant (2 points mineurs corrigés).
- Reste à faire (prochaine session ou bilan, avec audit) : les LONGUES d'époque gardent des plans IA et des plans de banque non datés (forêts, chaises, verre de la longue Sissi) ; le scénariste a encore écrit une phrase sans fait malgré la leçon du 09/12 (pas de contrôle automatique au vérificateur).

## 10/12 (17 h) — relecture de 16 h 47 : rien à relire, aucune vidéo ce soir ; passage de 15 h 17 perdu (corrigé)
- Aucune vidéo en attente ni d'avance. Le passage de 16 h 45 a fabriqué un Short « Concorde : la chute du supersonique », bloqué par le contrôle automatique (captures 2, 3, 4 et 6 hors sujet : bras dans un cockpit, pompier, vue aérienne) ; le Short General Sherman l'avait été plus tôt (doublon de capture, capture 5 sans rapport). Le contrôle automatique a joué son rôle. Ce soir : ni longue (Sissi refusée, refaite demain), ni Short (directive 15 : pas de plan B). Anthony a reçu le message Telegram « Ce soir » du passage de 16 h 45 : pas d'autre message.
- Le passage de 15 h 17 n'a jamais eu lieu : à 15 h 30, l'appel de `reveil.yml` à GitHub pour lancer `pilote.yml` a échoué (« ! échec de l'appel ») et il n'y avait pas de 2e essai. Corrigé : `lancer()` fait 3 essais (pauses 10 s puis 20 s, 15 s max par appel, erreur affichée). Simulé (succès au 1er, au 3e, jamais) et `tests/test_sortie_assuree.py` OK. Risque accepté : un appel accepté par GitHub mais sans réponse sous 15 s pourrait être relancé une fois ; le pilote est sérialisé (`concurrency: pilote`) et ne double jamais un jour.
- Constat (pour la prochaine session de fond, pas traité ici) : 2e jour sans Short. Les Shorts d'époque passent désormais en archives Commons seules (correctif de 14 h 40), mais le Concorde de 16 h 45 (sujet : le crash de 2000) n'est pas « d'époque » pour `securite.est_historique` (année ≤ 1989 seulement) : 16 images IA ou de banque, note 5 puis 4/10. Piste : tout événement réel daté (quelle que soit l'année) = archives Commons pour les plans qui le montrent ; à traiter avec audit (directive 2).

## 11/12 (10 h 53) — relecture de 10 h 47 : 3 Shorts refusés (supprimés), rien de prêt pour ce soir à cette heure
- Short Florence Arthaud `LouD2792gK0` (prévu ce soir 18 h 30) : « après 3 heures et 20 minutes de combat » faux (environ 1 h 30 à 2 h dans l'eau : chute vers 23 h - 0 h 30, repérée vers 1 h 55, hélitreuillée par un Dragon ; Europe 1, Corse Net Infos, actunautique ; le 3 h 20 vient de la seule Wikipédia anglaise, compté depuis l'appel) ; « eau glaciale » (18 °C) ; « soudain elle sent un objet dur » inventé. Images 100 % IA : fausse Florence Arthaud (6 captures), plongeur, vieux voilier aurique au lieu de l'Argade II, orage (mer calme). Faute « Revds » dans la description.
- Short Concorde `n7XoI4cj2UA` et Short General Sherman `-dWkmWWs1-o` (tous deux « pour » le 10/12, fabriqués après 21 h, restés en attente) : Concorde = photo de Téhéran sous « Paris et New York », 3 phrases sans fait, « brise net » (vols jusqu'en 2003) ; Sherman = « des milliers de maisons » (NPS : 120), titre « le plus grand » (le plus gros en volume ; le plus haut = Hyperion), arbre moussu, pompier générique.
- Les trois : décision `refuser` + outil `controle-claude`. Le pilote refait le Short de ce soir (11 h 53, 13 h 13, 15 h 17, 16 h 33) ; relecture à 13 h 47 et 16 h 47.
- Constat : le sujet de 2011 n'est pas « d'époque » (`securite.est_historique`, ≤ 1989) : une personne réelle récente reste dessinée par l'IA (même défaut que le faux Gabin). Et les chiffres faux passent le vérificateur (3 h 20, « des milliers »).

## 11/12 (11 h 30) — Shorts sur un fait réel daté, même récent : photos d'archive Commons seules (plus de fausse personne réelle en IA)
- Cause des refus Florence Arthaud (2011), Concorde (2000) et Jean Gabin : `securite.est_historique` ne couvre que les années ≤ 1989, donc un sujet récent restait illustré par l'IA (faux visages de personnes réelles). Nouveau `securite.archives_seules` : mot d'époque, « années 90/2000/2010/2020 » ou année de 1000 à aujourd'hui (hors quantités : « 2000 kg », « il y a 2000 ans », « 2000 € »…) dans le sujet, l'angle, l'époque/lieu ou le titre écran → branche `gen_historique` (Commons seul, échec franc si trop peu de photos). `est_historique` inchangée (elle décide aussi des sujets récents bloqués et des longues) ; un sujet d'époque au sens ancien le reste (jamais moins strict).
- Directeur artistique : consigne et prompt « SUJET HISTORIQUE (époque ou fait réel daté) ». Leçons ajoutées : scénariste (chiffre tel que donné par la source, pas d'ordre de grandeur gonflé, pas d'adjectif démenti, « le plus gros » ≠ « le plus grand ») et vérificateur (chaque chiffre et superlatif contrôlé). `identite.lecons_texte` : au-delà de 3 000 caractères, on retire les leçons les plus ANCIENNES (avant : les plus récentes étaient coupées, déjà le cas pour le carnet « tous » du bilan).
- Méthode (directive 2) : audit en lecture seule (0 bloquant, 5 mineurs : 4 corrigés), tests (`test_securite`, `test_images_secours` + cas « Gonesse, 25 juillet 2000 », suite complète), 2 simulations `PILOTE_MOCK=1 python main.py test`, 2e audit (0 bloquant, 4 mineurs corrigés).
- Reste à faire : les LONGUES (toujours `est_historique`) ; un sujet qui échoue faute de photos Commons peut être reproposé le même jour (`_deja` ne compte que les vidéos publiées).

## 11/12 (13 h 55) — relecture de 13 h 47 : Short Concorde et longue Michel-Ange refusés (supprimés)
- Short Concorde « la fin du vol supersonique » `h7UeKQcFLt8` (prévu ce soir 18 h 30, 8/10 au contrôle final) : images enfin correctes (photos Commons de Concorde, sauf un Tupolev Tu-144 de Sinsheim à 35-38 s), mais texte faux : « ses vingt ans de service » (1976-2003 = 27 ans), « exploitation rapidement lourdement déficitaire » sans fait et faux pour British Airways, « Mach 2,04 en croisière » (vitesse max ; croisière 2,02), « battre tous les records » vague. Voix non corrigeable → `refuser`.
- Longue Michel-Ange `x9IjH9VrOOI` (refaite pour le 10/12 à la place de Sissi) : images 100 % hors sujet (Colisée, Theatinerkirche de Munich sur une trentaine de captures, Gardien) ; texte largement inventé (« pièges tendus aux experts », « mentir sur sa provenance », « musées d'art moderne », scène de minuit) ; deux phrases en double entre chapitres 2 et 3 ; contrôle final IA et monétisation « impossibles » et pourtant mise en ligne en privé. → `refuser`.
- Outil `controle-claude` lancé. Le pilote refait le Short du jour (15 h 17, 16 h 33) ; relecture à 16 h 47. Prochaine longue : samedi 12/12.
- Constats pour la prochaine session de fond (non traités ici) : (1) pour une LONGUE, les plans de banque (Pexels/Pixabay) ne sont pas filtrés par le sujet : une église de Munich illustre Michel-Ange ; (2) une longue dont le contrôle final IA est « impossible » est quand même envoyée en relecture au lieu d'être refaite ; (3) le vérificateur laisse passer un chiffre faux (« vingt ans ») et une phrase sans fait, malgré les leçons du 09/12 et du 11/12.

## 11/12 (17 h 05) — relecture de 16 h 47 : Shorts General Sherman et Concorde refusés (supprimés), pas de Short ce soir
- Short « General Sherman, l'arbre survivant » `zJLJctm0D6c` (prévu ce soir 18 h 30, 8/10 au contrôle final) : « survit même aux violentes flammes de l'incendie de 2021 » faux (KNP Complex : arbre épargné, base sous couverture ignifuge et arrosée, flammes sur une petite partie de Giant Forest seulement ; Wikipédia « left unharmed », Fox Weather, Yahoo) ; « Planté en Californie » (jamais planté) ; 2 phrases sur 8 sans fait (question d'accroche, fin « Chaque monument cache une histoire fascinante », relevée aussi par le code). Images : 0-9 s, sous le titre, un autre séquoia (Mariposa Grove, Yosemite) ; 41-44 s guérite de péage (« Fee Collection ») ; le reste juste (General Sherman, Karl Marx sous la phrase de 1886, incendie KNP près de Moro Rock). Description : « le plus grand séquoia du monde ». Voix non corrigeable → `refuser` + outil `controle-claude`.
- Short « Concorde : 3 heures pour traverser l'Atlantique » `02_WoY0WqxM` (fabriqué à 16 h 48 par le dernier passage, 9/10 au contrôle final) : « en 1976 pour relier Paris à New York en 3 heures » faux (ligne ouverte le 22/11/1977, vol d'environ 3 h 30) ; reprise mot pour mot de la phrase refusée à 13 h 47 (« consommation géante… très déficitaire ») ; « s'écrase à Gonesse avec 113 personnes » (109 à bord + 4 au sol) ; fin sans fait. Images : photo de 1900 du chantier du métro place de la Concorde (homonyme) sous l'accident ; le reste juste (Concorde à Roissy, Heathrow, Le Bourget, stèle de Gonesse). Description : « Revors ». → `refuser` + outil `controle-claude` (1er essai de l'outil en échec : dépôt apt Microsoft en 403, relancé, OK).
- Erreur de ma part, corrigée : la 1re décision General Sherman portait le champ « fait » (copié des décisions précédentes) ; l'outil l'a donc ignorée (« 0 décision appliquée »). Renvoyée sans « fait » : appliquée. Leçon : ne JAMAIS écrire « fait » dans une décision, c'est l'outil qui le pose.
- Ce soir : pas de Short (directive 15, pas de plan B), 3e jour sans Short. Aucune autre vidéo en attente ni d'avance.
- Constats pour la prochaine session de fond : (1) le scénariste « dramatise » encore un fait (flammes) et garde une accroche et une fin sans fait, que le code relève mais laisse passer à 8/10 ; (2) la recherche Commons « par sujet » prend un séquoia d'un autre parc (Mariposa Grove), une guérite de péage et, pour Concorde, une photo de la PLACE de la Concorde (homonyme) : le contrôle image ne vérifie pas que la photo montre LE sujet nommé ; (3) le scénariste réécrit une phrase déjà refusée le jour même (Concorde « déficitaire ») : les notes de refus ne lui reviennent pas. 4 Concorde fabriqués en 2 jours, tous refusés : le sujet devrait être mis de côté après 2 refus.

## 11/12 (17 h 15) — Directive 18 (Anthony) : « chaque erreur = audit du code + corrections » ; code FERMÉ par défaut
- Demande d'Anthony : « autant d'échecs n'est pas normal ; à chaque erreur un audit du code et tu corriges tout ; à terme 100 % fiable dès le début ». Ajoutée à CLAUDE.md (directive 18).
- Causes trouvées (3 audits en lecture seule) : tout était « ouvert » (contrôle en panne, incomplet ou à 8/10 = simple motif de relecture, la vidéo partait quand même) ; Short Concorde écrit et « vérifié » par un modèle lite après une longue de rattrapage ; sources mal ciblées ; verdicts partiels acceptés ; images Commons acceptées sur un seul mot ; contrôle final : 6 captures sur ~21 plans (Short), 9 sur ~130 (longue) ; longues : réutilisation illimitée et Gardien bouche-trou, pannes avalées, miniature de secours au hasard.
- Corrections : `pipeline/faits.py` (nouveau : chaque nombre de la voix off et du titre comparé aux sources, unités, nombres en lettres, siècles romains ; phrase sans fait, scène inventée, phrase vague, doublon) ; `exigences.motifs_bloquants` → statut « bloquee » AVANT l'envoi (note < 9, contrôle impossible/incomplet, capture hors sujet, monétisation < 7 ou risque grave, voix refusée, miniature refusée) ; `texte_fiable` (Short : 2 réécritures ciblées puis abandon) ; vérificateurs fermés ; agents d'écriture ET de contrôle jamais en modèle lite/secours (`modeles.agents_forts`) ; contrôle final : une capture par plan (Short ≤ 35, longue ≤ 60) ; Commons : le NOM entier du sujet dans le titre ou la description du fichier ; longues : archives seules pour un sujet daté, plus aucun repli silencieux, plafond de réutilisation, images IA refaites recontrôlées, choix du contrôle médias absent = refusé ; calendrier : la vidéo du jour avant le rattrapage d'hier ; retouche : la vidéo repart « en_attente » avec son heure prévue (à revoir puis valider).
- Tests : `tests/test_ferme.py` (nouveau, 60 cas dont tous les textes et images refusés du 09 au 11/12), suite complète verte, `test_pannes` mis à jour (un Short d'époque sans archive s'arrête net), simulations Short et longue OK, `data/` intact.
- Effet attendu : moins de vidéos fabriquées quand les quotas forts manquent, mais plus aucune vidéo fautive envoyée sur YouTube. Les deux Shorts refusés à 16 h 47 (General Sherman `zJLJctm0D6c`, Concorde `02_WoY0WqxM`) venaient de l'ancien code. Audit de leur cause (directive 18) : Sherman était à 8/10 → désormais bloqué avant l'envoi ; « 3 heures » (source : 3 h 30) → `faits` lit maintenant « 3 h 30 » comme une seule durée et refuse « 3 heures » (test ajouté). « Survit aux flammes de 2021 » (arbre en fait protégé) est un fait déformé avec un nombre juste : aucun contrôle par le code ne le voit ; il reste au vérificateur (désormais modèle fort, verdict sur chaque phrase) et à ma relecture.

## 12/12 (matin) — Longue et Short du jour en échec : quota gaspillé et archives réutilisées (directives 14 et 18)
- Relecture : rien à relire (aucune vidéo en attente ni d'avance sans décision, `data/controle_claude/` inchangé depuis le 11/12).
- Constat : 9 h 13, longue Marie Curie « visuels insuffisants : 30 fichiers différents, 98 plans réutilisés sur 143 » (24 appels gemini-3.5-flash perdus) ; Short Marie Curie bloqué avant l'envoi (contrôles impossibles : quota) ; 10 h 35, plus aucun modèle fort : longue et Short en échec.
- Causes : (1) une demande Gemini sans réponse après 150 s était renvoyée jusqu'à 3 fois, chacune comptée dans le quota (≈ 20/jour par modèle) : une douzaine perdues sur ce seul Short ; (2) les plans d'une longue recevaient les mêmes résultats de recherche, et les plans refusés retombaient sur les 6 mêmes fichiers, pris sans contrôle ; (3) sans modèle fort, la fabrication partait quand même et ses échecs arrêtaient la journée.
- Corrections : délai 300 s et demande jamais renvoyée (`gemini._post`) ; aucun lancement sans modèle fort (`orchestre.creneau`) ; longue d'époque : un fichier proposé à un seul plan, réserve d'archives qui nomment le sujet (`medias.reservoir`, 2 tours), tout fichier passe au contrôle avant usage (plus de secours non regardé), verdict accepté seulement pour un plan montré, vignette absente = fichier écarté ; plans de 3,5 à 6,5 s après la 1re minute (`config.yaml → longue.plan_archives`) ; outil `modeles` : essaie aussi les gemini-4.
- Vérifié : `tests/test_quotas_et_reserve.py` (reproduit la panne du jour), 2 relectures du code par un sous-agent.
- **À juger à la prochaine longue d'époque** : la recherche Commons réelle n'est pas testable d'ici (réseau) et le rythme plus lent se voit à l'écran.

## 12/12 (12 h) — Les quotas « épuisés » ne l'étaient pas pour la journée
- Outil `modeles` à 12 h 02 : les 5 bons modèles signalés « épuisés pour la journée » entre 9 h 46 et 10 h 35 répondent tous, ainsi que `gemini-4-hydrogen` (offre gratuite). Cause exacte du 429 non connue (le détail n'était pas noté).
- Corrections : un signalement « épuisé » expire après 2 h (`gemini.epuises_actifs`, lu aussi par le calendrier) ; le 429 note désormais le nom du quota ; `gemini-4-hydrogen` ajouté en dernier des modèles forts (`config.yaml`).

## 12/12 (13 h) — Relance de 12 h 31 : quota réellement vide, longue refusée au texte
- Le 429 dit « GenerateRequestsPerDayPerProjectPerModel-FreeTier 20 » : 20 demandes par jour et par modèle. Les 5 « flash » étaient bien vides à 12 h 31 (le « ok » de 12 h 02 ne valait que pour une demande).
- Longue « Marie Curie et la radiofolie » (écrite et vérifiée par gemini-4-hydrogen) : 76 phrases refusées à la vérification → arrêt avant la voix. Cause probable (non prouvée, fichiers du run inaccessibles d'ici) : le plan était fait SANS les sources (chapitres « Radium Girls », « mesures du Panthéon »…). Short « avant/après l'interdiction des produits au radium » : événement non confirmé → arrêt (contrôle voulu) ; le sujet était une phrase qui supposait un fait.
- Corrections : l'architecte reçoit les sources ; les phrases refusées en masse sont notées dans le journal du run ; le sujet demandé aux veilleurs et au programmateur est le nom exact de la chose, sans date ni fait supposé.
- 13 h 45 : après une longue ratée dans la journée, le Short du jour passe AVANT le nouvel essai de la longue (`calendrier.a_produire`, directive 1 : sinon l'essai de 15 h 17 prenait les dernières demandes et les deux étaient perdus). Suite complète verte (33 lancements).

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
