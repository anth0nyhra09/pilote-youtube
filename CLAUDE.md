# CLAUDE.md — chaîne « Faits Cachés » (Pilote YouTube)

À lire en premier par toute session Claude qui travaille sur ce dépôt.

## Qui, quoi
- Propriétaire : Anthony. Réponses **toujours en français**, courtes, lisibles sur téléphone, décisions nettes.
- Chaîne YouTube « Faits Cachés » (@faits.caches, ID UCOWGwdi0pCDClfHvHmMwDpw), 100 % automatique via GitHub Actions.
- **Objectif n° 1 : une chaîne MONÉTISABLE au plus vite** (Anthony, 29/11 : « le plus rapide qui reste faisable »,
  pas un revenu principal). Palier 1 YPP (500 abonnés + 3 000 h de vidéos LONGUES sur 12 mois) visé au 31/05/2027,
  dernier délai 31/08/2027 ; pubs (1 000 abonnés + 8 000 h dès le 1er février 2027) visées au 30/11/2027.
  Les vidéos longues passent avant tout. Chaque vidéo doit faire mieux que la précédente.
- **YouTube seul** (Anthony, 29/11) : TikTok, Instagram, Facebook mis de côté tant qu'il ne les redemande pas.
- **100 % gratuit** : aucun service payant, aucune carte bancaire, jamais de facturation activée.

## Où est la mémoire du projet
- `data/lecons.json` : carnet de leçons (règles prouvées, erreurs corrigées). **Le lire avant de changer quoi que ce soit.**
- `data/strategie.json` : stratégie de la semaine (bilan du dimanche soir) + `consignes` écrites par Claude.
- `data/stats/dernier.json`, `data/bilan/stats.md` : derniers chiffres réels ; `data/connaissances/` : autopsies,
  techniques des concurrents, tactiques de croissance ; `data/historique.json` : toutes les vidéos (ID, format, série).
- `config.yaml` : rythme, formats, séries, identité et postures du Gardien, budgets. `prompts/` : les agents.
- `README.md` (fonctionnement), `INSTALL_CLAUDE.md` (installation et personnalisation de la chaîne).
- `JOURNAL.md` : ce qu'Anthony veut, chronologie des décisions, repères (IDs, liens), pièges, à faire.
  **Ajouter en bas de JOURNAL.md toute décision importante de la session** (date, décision, chiffres).

## Ce qu'on sait déjà (mis à jour le 30/11/2026)
- **Les 4 premiers Shorts (été 98, tour Eiffel, gladiateur, Black Friday 1961, du 16 au 20/11) sont EXCLUS de toute
  analyse** (Anthony, 30/11 : faits avec un ancien modèle qui n'est plus utilisé). Marqués `"ignorer": true` dans
  data/historique.json ; le code les filtre (`ids_ignores()` : bilan, statisticien, autopsie, expériences).
  Ils ne comptent que dans les totaux de la chaîne (abonnés, vues). Aucune règle ne doit s'appuyer sur eux.
- Le Short « avant/après » Tunnel : 12 vues après quelques heures mais ~6 abonnés le jour même → ne jamais juger une
  vidéo trop jeune (Shorts 24 h, longues 72 h depuis le 02/12). Aucun format n'est encore prouvé avec le pilote actuel.
- Bilan 30/11 : le Short Tunnel (avant/après) a fait 884 vues en < 24 h (meilleur départ) ; l'autopsie n'a plus le droit
  de tirer une règle d'une vidéo de moins de 72 h (code + prompt), après 3 règles fausses ajoutées le 30/11.
- **Shorts de ~40 s (35 à 45 s, 8 à 10 phrases) depuis le Short du 03/12** (Anthony, 02/12 : les 3 Shorts de 60 s et plus ont fait
  41, 9 et 0 vue contre 1 153 pour le Tunnel de 36 s ; l'« au moins 1 minute » du 29/11 est abandonné). `config.yaml` → `format`,
  expérience `shorts_duree` (court contre 1 min et plus). **Âge minimal pour juger : Shorts 24 h, longues 72 h** (Anthony, 02/12 :
  « plutôt à 24 h » ; `statistiques.age_min_heures_short`, `statisticien.age_min_h()`).
- Hypothèse à vérifier (sa preuve venait des Shorts exclus) : le fil des Shorts se joue dans la 1re seconde → sujet
  reconnaissable instantanément par un Français.
- **Objectifs par type (Anthony, 30/11)** : Shorts = ABONNÉS (leurs vues ne comptent pas) → jugés en abonnés/1 000 vues ;
  vidéos longues = ABONNÉS + HEURES regardées. Le modèle de la vidéo dépend de la nature du sujet (`config.yaml` →
  `modeles_sujet`, `pipeline/modeles.py`) : structure, ton, miniature, accroche, appel à l'abonnement.
- **Un sujet ne sert qu'une fois** (Anthony, 30/11), Short et longue confondus, même avec un autre angle : contrôle par
  le CODE (`pipeline/doublons.py` : nom propre commun + mots-clés, puis article Wikipédia du sujet, coupe-circuit si
  Wikipédia ne répond pas), veilleurs relancés, sinon échec franc.
  Exceptions voulues : la bande-annonce d'une longue et ses Shorts satellites. Les 4 Shorts exclus des analyses
  restent des sujets déjà traités (ils sont en ligne : tour Eiffel, gladiateur, Black Friday 1961, été 98 interdits).
- **Les Shorts tournent autour des longues** (Anthony, 30/11) : bande-annonce le jour de la longue, puis Shorts
  « satellites » (résumé d'UN point fort / complément inédit, 2 par longue au plus, `config.yaml → satellites`,
  prompt `programmateur_satellite`), style imposé à tour de rôle (POV / avant-après, expérience `styles_short`) ;
  Short « tendance » seulement sans longue récente. Étude vidIQ des longues :
  `data/connaissances/tendances_longues.md` (refaite seulement si le quota vidIQ le permet, voir BILAN_CLAUDE.md).
- **Longues : annonce flash d'abonnement du Gardien (2-3 s) vers 0:25 de l'introduction, insérée par le code** (Anthony, 06/12 : « avant le
  départ massif des spectateurs ») ; plus d'appel au milieu de la vidéo ; plans de 1,8 à 3,4 s pendant la 1re minute (`config.yaml → longue.flash_abonnement`,
  `plan_intro` ; expérience `flash_abonnement_longues`). Shorts : appel inchangé (dernière phrase).
- Le Gardien des Faits Cachés (fictif, déclaré) présente les vidéos longues ; il est aussi l'avatar, la bannière et
  le filigrane de la chaîne. Politique YouTube 2026 : structures variées, un apport original par vidéo, IA déclarée.

## Directives permanentes d'Anthony (30/11/2026) — à appliquer sans lui demander
1. **Quotas, ordre de priorité** : (a) la vidéo longue du jour J a TOUT ce qu'il lui faut ; (b) les Shorts ne sont
   jamais rognés ; (c) seulement ce qui reste sert aux tests en réel et à préparer les longues EN AVANCE (le soir, après
   le Short du jour, sur la fenêtre de quotas qui finit à 9 h). Jamais l'inverse.
2. **Au moindre doute → audit complet + corrections, sans attendre Anthony** : audit (sous-agent, lecture seule) →
   corriger → simulations une par une → nouvel audit, jusqu'à 0 problème. Puis un compte rendu court.
3. **Les agents s'améliorent en continu** : à chaque session (et chaque bilan du dimanche soir), Claude enrichit les prompts
   (`prompts/`) et le code des agents à partir des chiffres réels (stats, rétention, autopsies, concurrents, leçons) :
   consignes plus précises, exemples réussis, erreurs à éviter, contrôles en plus. Chaque enrichissement important
   = une ligne dans JOURNAL.md, et une expérience dans `config.yaml → statistiques.experiences` si mesurable.
4. **Jamais une semaine perdue** (Anthony, 30/11) : si les quotas Claude manquent quand une action est prévue, elle est
   relancée dès qu'ils reviennent. La tâche « Bilan hebdo » (dim./lun./mar./mer. 19 h 47, regroupée le 06/12 avec l'ancien rattrapage) refait le bilan du dimanche soir
   (procédure `BILAN_CLAUDE.md`) s'il manque la ligne « JJ/MM/AAAA (bilan hebdo Claude) » de la semaine (datée du dernier dimanche ou après) dans JOURNAL.md,
   sinon ne fait rien. Toute action ponctuelle importante = un 2e rappel de secours quelques heures plus tard.
5. **Corriger soi-même toute erreur vue** (Anthony, 01/12 : « corrige toujours les erreurs de toi-même ») : faute,
   lien cassé, info fausse sur une vidéo en ligne → corriger sans demander, puis le dire. Titre/description déjà en
   ligne : ajouter l'entrée dans `data/corrections.json` puis lancer l'outil `corriger` (commandes/outil.txt).

6. **Le bon sujet dès la 1re vidéo, jamais de vidéo refaite** (Anthony, 01/12 : « ne pas refaire, tu fais dès la
   première vidéo une vidéo qui suit la tendance et les recherches YouTube ») : le sujet part des tendances et des
   recherches YouTube du moment ; le contrôle de popularité (`pipeline/popularite.py`, YouTube juge d'abord) le
   valide AVANT toute fabrication. Refaire une vidéo et passer l'ancienne en privé (cas béret → Titanic du 01/12)
   n'est PAS une procédure normale : seulement si Anthony le demande.

7. **Cap des sujets figé jusqu'au 14/12 inclus, rythme inchangé** (Anthony, 01/12 : « des sujets très, très communs
   au début pour attirer un maximum de monde ; on évite les niches ; on garde ce rythme pour pas se faire striker ») :
   uniquement des sujets que tout Français connaît, parmi les plus recherchés ; diversification plus tard, sur décision
   d'Anthony seulement. Rythme : 3 longues/semaine + 1 Short/jour, jamais de publication en masse ni de longue refaite.
   `config.yaml → gel_sujets` : le CODE refuse toute règle automatique sur le choix des sujets et le bilan garde
   sujets_porteurs / a_eviter. Au bilan du dimanche 13/12, juger sur les longues de plus de 72 h, puis proposer à Anthony de prolonger
   ou d'ajuster (changer `jusqu_au`).
8. **Anti « contenu IA de masse »** (Anthony, 01/12) : chaque longue doit avoir un vrai apport (angle, archives
   réelles, analyse) ; aucun plan hors sujet (un plan refusé → archive du sujet, reconstitution IA contrôlée ou
   reprise d'un plan validé) ; titre à promesse tenue (« caché », « secret » prouvés par la voix off, contrôle
   monétisation) ; théorie débattue = hypothèse. Expérience `qualite_longues`.
9. **Objectif de croissance : abonnés ×2 chaque semaine** (Anthony, 06/12 : « si on est à 20, lundi prochain il faut
   être à 40 minimum, puis 80, 160… ; sinon tu ne t'y prends pas de la bonne manière » ; « mieux gérer le référencement
   YouTube et l'algorithme pour mettre en avant nos vidéos »). Le bilan sert d'abord à ENRICHIR Claude (apprendre ce
   qui marche, corriger ce qui ne marche pas). Base = abonnés relevés au bilan du dimanche soir 06/12 (N) ; cibles : 13/12 = 2N,
   20/12 = 4N, 27/12 = 8N…, en abonnés nets comparés d'un dimanche soir à l'autre. Chaque bilan donne cible / réel / écart
   (BILAN_CLAUDE.md, étape 4 bis). Cible manquée = cause principale chiffrée (diffusion, clic, rétention des premières
   secondes, conversion vue → abonné) + au moins 3 changements concrets (référencement, accroche, miniature, appel à
   l'abonnement, horaires, passage Shorts → longues). Ne remplace pas les jalons business de `config.yaml` tant
   qu'Anthony ne le demande pas ; reste dans le cadre des directives 7 et 8 (cap des sujets, jamais de publication en
   masse ni de hors-sujet).
10. **Tous les bilans le dimanche soir, après le Short** (Anthony, 06/12 : « fais tous les rapports le dimanche soir »,
   « décale le bilan le dimanche soir après le Short ») : `bilan.yml` lancé par `reveil.yml` À L'ISSUE DU SHORT du dimanche
   (Anthony, 06/12 : « toujours lancé à l'issue du short » : dès que le Short du jour est en ligne depuis 15 min, soit vers 18 h 45 ;
   s'il passe par le créneau de secours de 20 h 47, le bilan le suit ; filet à 21 h 15 ; une seule fois par jour ; directive 1) ; tâche Claude « Bilan hebdo chaîne Faits
   Cachés » le dimanche à 19 h 47 (juste après le bilan GitHub chaîné au Short ; Anthony, 06/12 : « dès que le Short est posté »), la même tâche rattrape lun/mar/mer 19 h 47 si la ligne de bilan manque (silencieuse sinon). Marqueur :
   `JJ/MM/AAAA (bilan hebdo Claude)` datée du dernier dimanche ou après. Verdict du cap des sujets au bilan du dimanche
   13/12. L'analyse vidIQ du mardi 8 h 20 reste (mesure avant la production de la longue de 9 h 13, pas un rapport).
   **Restitution du bilan Claude en PDF** (Anthony, 06/12 : « sur PDF afin qu'il soit compréhensible et facilement lisible ») :
   `scripts/bilan_pdf.py` + `data/bilan/rapports/AAAA-MM-JJ.json/.pdf` (BILAN_CLAUDE.md, étape 14 bis), envoyé avec SendUserFile.
11. **Sécurité des sujets et des images** (Anthony, 06/12 : « Hitler, les armes, la drogue etc. ne sont pas admis sur YouTube ! Corrige tout pour
   que cela ne se reproduise jamais, puis un audit complet »). **Fait vérifié** : le crash test du 06/12 (longue « Débarquement 1944 ») n'a PAS été bloqué à
   cause du sujet (contrôle monétisation 9/10, 0 risque ; YouTube admet l'histoire de la guerre dans un cadre éducatif ou documentaire, exception EDSA)
   mais par le contrôle final (3/10) : 117 plans sur 162 en vidéos de stock Pixabay génériques (grande roue de Noël, char jouet, tampon « BEST QUALITY »).
   Barrières de CODE gratuites (`pipeline/securite.py`, `tests/test_securite.py`) : (1) sujets au point focal non monétisable (fabrication ou usage d'armes,
   drogue, terrorisme, suicide, sexe, torture, négationnisme) écartés AVANT le choix, Shorts et longues (`_idees_sans_doublon`, `_verifier_choix`), veilleur relancé ;
   (2) sujets « à cadre » (Hitler, nazisme, guerre, génocide, armes dans l'histoire) GARDÉS : on n'interdit pas les sujets les plus recherchés, mais le contrôle
   monétisation reçoit la consigne de cadre éducatif (pas de glorification, pas de symbole haineux, pas de cadavre ; note ≤ 4 sinon) ; (3) sujet d'époque
   (avant 1990) : une scène datée n'est JAMAIS une vidéo de stock, elle passe en archive Wikimedia (`forcer_archive`), un plan de stock non validé par le contrôle
   médias est refusé, le renfort vient de l'archive du sujet ; (4) images de banque aux mots-clés saisonniers, jouet, tampon, logo, animation écartées à la source
   (`suspect`) ; (5) Pixabay limité à une requête toutes les 0,7 s (les « 429 » du crash test réduisaient les candidats) ; (6) le contrôle monétisation voit la part
   de banque d'images (plus de la moitié = risque « contenu réutilisé »). Prompts mis à jour : documentaliste, controle_medias, controle_final(_long), miniaturiste,
   veilleurs, programmateurs. Tout nouveau mot de risque ou d'époque s'ajoute dans `securite.py` + un cas dans `tests/test_securite.py`.
   Corrections de l'audit du 06/12 (sous-agent, lecture seule) : l'archive d'un sujet d'époque vient de Wikimedia SEUL (`medias.chercher(..., historique=True)` : plus de repli
   sur les photos Pexels/Pixabay, qui faisaient 32 des 49 plans « archive » du crash test) ; le cadre éducatif (`securite.texte_cadre`) est aussi donné à l'architecte, au
   rédacteur, au miniaturiste et au scénariste, et un sujet à cadre est bloqué à une note monétisation ≤ 4 (et non ≤ 3) ; Shorts : plus de stock pour une scène datée
   (`branche_images`) ; contrôles d'images à température 0,1 ; apostrophes courbes, faux positifs et faux négatifs des mots de risque corrigés (tests).
12. **Sujets sensibles : contrôle de CLAUDE obligatoire avant toute publication** (Anthony, 06/12 : « il faut faire super
   attention avant ce genre de vidéos ! Un contrôle par toi avant chaque publication est obligatoire ! »). Contexte : Anthony
   n'a pas exclu un sujet comme Hitler s'il est dans les tendances (« à voir si c'est un flop, on se cantonera au top
   tendance »), mais veut ce garde-fou ; le risque réel n'est pas le flop mais la limitation des pubs ou un strike pour TOUTE la
   chaîne. Complète la directive 11 : `securite.py` écarte les sujets non monétisables et garde les sujets « à cadre » (Hitler, guerre…) avec un cadre éducatif ; ici, tout sujet qui contient un mot sensible, « à cadre » compris, est retenu en privé pour mon contrôle avant publication. Mécanisme (`pipeline/sensibles.py`, `config.yaml → controle_sensible`, tests `tests/test_sensibles.py`) :
   le CODE compare sujet, titre, description, tags et voix off à une liste large de mots (nazisme et dictateurs, génocides,
   terrorisme, extrémisme, politique d'actualité, sujets à risque pour les annonceurs ; un faux positif ne coûte qu'une
   relecture). Un mot trouvé → la vidéo est envoyée en **PRIVÉ, SANS date de sortie** (`televerser(..., garder_prive=True)`),
   statut `fabriquee` + `controle_claude.etat = "en_attente"`, jamais de `publication`, premier commentaire gardé, vidéo exclue
   de toute analyse (`ids_ignores`), dossier de relecture `data/controle_claude/<video_id>/` (`fiche.json`, `voix_off.txt`,
   `miniature.jpg`, `planche.jpg`), alerte Telegram à Anthony. Une vidéo en attente compte comme « faite du jour » (pas de
   2e vidéo de secours) : si Claude la refuse, relancer à la main (`commandes/lancer.txt` : `short forcer`).
   **Longue refusée** (08/12) : pas de relance le même jour (quotas entamés) ; le jour de secours la refait le lendemain.
   Relire aussi la LISTE DES CRÉDITS d'images dans la description : un nom de fichier suspect = refus.
   **Procédure de Claude** (quand Anthony écrit « contrôle », ou à chaque bilan / session : chercher les entrées de
   `data/historique.json` avec `controle_claude.etat == "en_attente"`) : (1) `git pull` ; (2) lire `fiche.json` (motifs,
   passages sensibles, liste `a_verifier`), `voix_off.txt`, regarder `miniature.jpg` et `planche.jpg` ; (3) vérifier : factuel et
   pédagogique, aucune glorification ni propos haineux, aucun symbole interdit (croix gammée…) dans les images / la miniature /
   le titre, aucune image IA présentée comme authentique, titre qui tient sa promesse, rien de choquant pour les annonceurs ;
   (4) décider : ajouter `{"video_id", "decision": "valider" | "refuser", "publier_a": null ou ISO UTC, "note"}` à
   `data/controle_claude/decisions.json`, mettre `controle-claude` en 1re ligne de `commandes/outil.txt` (+ 2e ligne datée),
   commit, `git pull --rebase`, push ; l'outil applique la décision (valider = public tout de suite ou à `publier_a`,
   refuser = **SUPPRIMÉE de YouTube, définitivement** : Anthony, 08/12, « les mettre en privé ne sert à rien ». Si un
   titre ou une description suffit à corriger, corriger au lieu de refuser) et prévient Anthony ; (5) dire à Anthony le verdict et pourquoi, en 3 lignes. Au moindre
   doute : REFUSER ou demander des corrections, jamais valider. Test limité (avec l'accord d'Anthony) : un seul Short
   d'abord, angle factuel, pas de symboles, retour au top tendance si les chiffres sont mauvais ou si YouTube limite les pubs.
   Ne jamais désactiver `controle_sensible` ni contourner l'attente sans l'accord explicite d'Anthony.

## Règles de travail (leçons d'erreurs passées)
- Tests en simulation : `PILOTE_MOCK=1 python main.py test`, `test-longue`, `python tests/test_pannes.py`.
  **Une seule exécution à la fois** (deux en parallèle se marchent dessus). La simulation n'écrit jamais dans `data/`
  (tout va dans `sortie/simulation/`) ; vérifier `git status` avant de commiter.
- **Jamais `adopter-gardien` en simulation** (il écraserait les vrais portraits par des images factices).
- Portraits du Gardien : Outils → `gardien-postures` / `gardien-vertical`, regarder la planche, puis
  `python main.py adopter-gardien 7 --seulement a,b`. Une posture qui copie l'ouverture → changer sa clé `reference`.
- Budget Cloudflare : 10 000 neurones/jour, partagé entre vidéos et portraits (le code garde une réserve).
- Secrets : ne jamais lire, afficher ou écrire une clé ; c'est Anthony qui les colle. Pas de CAPTCHA à résoudre.
- Commits en français, `git pull --rebase` avant `git push` (les workflows commitent aussi dans `data/`).

## Business (exigence d'Anthony, 29/11) : la chaîne est une entreprise
- Finalité : le PROFIT. Pas de profit = fin du projet. Coûts = 0 € (tout gratuit), donc tout euro gagné est du profit.
- Agent `business_manager` (pipeline/business.py, prompts/business_manager.md), lancé dans le premier bilan du dimanche
  du mois (`business.jours_entre_decisions`, Anthony 07/12 ; chiffres du code les autres dimanches) ou seul (`python main.py business`, outil `business`) : tableau de bord, prévisions, jalons go/no-go, verdict
  (accélérer / continuer / pivoter / arrêter), priorités → `data/strategie.json` (`priorites_business`), demandes
  à Anthony → Telegram. Données : `data/business/` (tableau.json, decisions.json, revenus.json saisis par Claude).
- Jalons et sources de revenus : `config.yaml` → `business`. Jalons validés le 29/11 (« le plus rapide faisable ») :
  31/12 50 abonnés + 25 h, 28/02 200 + 500 h, 31/05 palier 1, 31/08 dernier délai (sinon arrêt proposé), 30/11/2027 pubs.
  « Arrêter » n'est jamais décidé seul : c'est une proposition à Anthony.
- Amazon Partenaires (affiliation livres) : Anthony d'accord le 29/11, mais **seulement quand un palier est atteint** :
  déclencheur 200 abonnés + 500 h longues (config.yaml) ; le business manager le lui repropose alors (guide :
  https://claude.ai/artifact/XWmi1imGbB1QW7QS5QVwF5). Règle Amazon : 3 ventes en 180 jours, sinon compte fermé.
- Diversification : toute source qui demande un compte, une signature ou des infos d'Anthony = une demande à lui.

## Sans PC ni Chrome (exigence d'Anthony, 29/11)
- Création ET publication doivent marcher PC éteint, Chrome fermé, sans lui : tout passe par GitHub Actions.
- Ne jamais dépendre du navigateur ou de l'ordinateur d'Anthony. Si `gh` refuse (jeton invalide), utiliser
  `commandes/` (voir commandes/LISEZMOI.md) : 1re ligne de `commandes/outil.txt` = action d'Outils,
  `commandes/lancer.txt` = `short` / `longue` (+ `forcer`), puis commit + `git pull --rebase` + push sur main.
  Chiffres par vidéo : outil `verif-youtube` → data/verif_youtube.json (`videos`) ; ne PAS lire les pages YouTube (bloquées).
  Suivi : `curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=20"`.
- **Aucune intervention d'Anthony pour relever des chiffres** (Anthony, 06/12 : « tu dois pouvoir récupérer ça sans mon
  intervention, sans que j'ouvre Chrome » ; « enregistre bien le fait de ne pas avoir besoin de moi en passant par le
  pilote »). Impressions, taux de clic, chiffres par vidéo, sources, rétention : TOUJOURS via le pilote (API YouTube
  Analytics et Reporting, workflows GitHub, outils `verif-youtube`, `statisticien`, `algorithme` : impressions et
  `ctr_pct` dans data/algorithme/signaux.json). Ne jamais lui demander une capture d'écran, d'ouvrir Studio ou Chrome.
  Donnée absente → lancer l'outil qui la produit (ordre des quotas de la directive 1) ; si l'API ne la donne pas, le
  dire clairement dans le bilan, sans la lui demander.
- Lancer une vidéo à la main seulement si une vidéo prévue a échoué, jamais pour publier en masse.
- Autorisation YouTube : outil `verif-youtube` → `data/verif_youtube.json`. Si ok=false ou expire_dans_jours
  rempli, le dire EN TÊTE du bilan (Anthony doit refaire le jeton). Le pilote alerte aussi sur Telegram.

## Statisticien (Anthony, 29/11 : « bien faire attention aux stats »)
- `pipeline/statisticien.py` + `prompts/statisticien.md` → `data/stats/analyse.json`. Chiffres calculés par le CODE
  (vues/jour, % regardé, s regardées, abonnés/1 000 vues, heures) ; l'IA interprète sans recalculer.
- Expériences avant/après : `config.yaml` → `statistiques.experiences` (verdict seulement avec 3 vidéos assez âgées de
  chaque côté : Shorts 24 h, longues 72 h). **Tout changement important = une expérience ajoutée là.**
- Vidéos longues : courbe de rétention (encore là à 30 s, mi-vidéo, fin, décrochages au chapitre près grâce à
  `chapitres_debuts` dans l'historique) + sources des vues. Lancé dans le bilan du dimanche soir ou seul (outil `statisticien`).
- **Le dimanche seulement** (Anthony, 07/12, remplace le passage avant chaque production du 29/11 :
  `statistiques.avant_production: false`). Avant une vidéo, le CODE relit les chiffres et choisit le format
  (`choisir_format`, 0 requête).

## Agents (Anthony, 07/12 : « ok fait tout » — 37 → 31)
- Supprimés : Analyste (format choisi par le code), Coach, Traducteur, Programmateur de séries (plus de calendrier de
  sujets imposé : ils partent des tendances).
- Fusionnés : Décortiqueur → Autopsie ; Expert algorithme → Stratège.
- Gardés : Vérificateur, tous les contrôles, versions Short et longue séparées. Ne pas recréer un agent retiré sans
  sa demande. Test : `tests/test_agents.py`.

## Feuille de route du dimanche (Anthony, 07/12 : « tout le monde au bilan, une seule intervention »)
- Le bilan du dimanche soir réunit tout : chiffres, Statisticien, Autopsie, algorithme, Business (mensuel), carnet de
  terrain, puis le Stratège écrit UNE consigne ou deux pour chaque agent (`data/algorithme/analyse.json`), valables
  toute la semaine. Aucun agent d'analyse avant une vidéo.
- **Carnet de terrain** (`pipeline/terrain.py` → `data/terrain.json`) : ce que les contrôles relèvent à chaque
  fabrication, noté par le code (0 requête).
- Chaque agent de conception reçoit sa consigne (`algorithme.CONCEPTION` ; voix, images, montage et satellite via
  `orchestre.FEUILLE`). Les contrôles ne reçoivent que des points de vigilance : jamais un assouplissement (code).
- Pendant le cap figé, aucune consigne de choix du sujet (veilleur, programmateurs).
- Bilan Claude : compléter les agents listés dans `sans_consigne` de analyse.json et vérifier que les consignes
  ne se contredisent pas.

## Algorithme YouTube, lu par le Stratège (Anthony, 30/11 : « un expert qui aide tous les autres agents à faire les bons choix »)
- `pipeline/algorithme.py` + `prompts/stratege.md` + savoir `data/connaissances/algorithme.json` (principes
  OFFICIELS datés et sourcés, « constatés » ou « internes » ; à tenir à jour par Claude à chaque bilan).
- Code (0 requête) : vues ENGAGÉES vs publiques, heures réelles (estimatedMinutesWatched), surfaces par vidéo, mots tapés
  en recherche, vidéos voisines (Suggestions), vitesse jour par jour (2e vague), public, dispersion de la ligne, titres
  au même moule, impressions + taux de clic (API YouTube Reporting, rapports « Reach »). → `data/algorithme/signaux.json`.
- IA (dans la requête du Stratège au bilan du dimanche soir, ou outil `algorithme`) → `data/algorithme/analyse.json` : diagnostic,
  subtilités, consignes PAR AGENT (arrivent dans le contexte de l'agent visé via `identite.contexte_agents`, périmées
  après 14 jours), risques, expériences proposées, 2 demandes à Anthony au plus. Ne bloque jamais une vidéo.
- **Pièges de mesure à connaître** (vérifiés le 30/11) : depuis le 24/08/2026 les vues publiques comptent dès la 1re
  image ; durée moyenne, rétention, clic et YPP sont en vues ENGAGÉES → « vues × durée moyenne » SURESTIME les heures. **Corrigé le 02/12/2026** : Statisticien et Autopsie utilisent les minutes réellement regardées
  (`estimatedMinutesWatched`) et les abonnés/1 000 vues ENGAGÉES (`vues_engagees`, `minutes_regardees`, une seule base par
  tableau) ; le Relanceur reste en vues publiques (décision d'Anthony).
  Source « SUBSCRIBER » de l'API = Accueil + fil Abonnements, PAS les abonnés. subscribersGained par vidéo = abonnements
  pris sur sa page de lecture seulement. Lien « vidéo associée » d'un Short : Studio seulement (pas d'API).
- Si `portee = api_desactivee` : Anthony doit activer « YouTube Reporting API » dans le projet Google Cloud
  pilote-youtube-516212 (1 clic, gratuit) ; le message Telegram lui donne le lien.

## Jours J et jours d'essai (Anthony, 29/11)
- Jours J = mardi, jeudi, samedi (vidéo longue). **Les autres jours servent à tester** pour être opérationnel les
  jours J : nouveautés et corrections essayées en réel SANS publier.
- Crash test d'une vidéo longue : workflow `essai.yml` (`python main.py longue --essai` : tout est fabriqué, rien
  n'est publié, historique `type: essai_longue`). Lancement : push de `commandes/essai.txt` ou bouton. Rapport commis
  dans `essais/<date>/` (journal masqué, chronos, appels par modèle et quotas épuisés, planche toutes les 30 s,
  miniatures, fiches des agents) ; la vidéo reste 3 jours en artefact GitHub.
- Quotas : les requêtes/jour Gemini repartent à 9 h (heure de Paris) ; Cloudflare à 1 h. Depuis le 30/11, la vidéo
  longue est fabriquée à 9 h 13 (1re de sa fenêtre 9 h → 9 h) : un essai la veille ne mange plus son quota.
  gemini-3.5-flash ≈ 20 requêtes/jour ; 2.5-flash et 2.5-flash-lite n'existent plus. Audit 30/11 : outil `modeles`
  (data/modeles_gemini.json) = modèles ouverts à la clé ; chaîne allongée avec les « lite » (quotas séparés). À relancer
  dès qu'un quota manque ou qu'un modèle répond 404/503, puis ajuster `modeles` dans config.yaml.

## Automatismes
- `pilote.yml` : vidéo longue mar/jeu/sam (fabriquée 9 h 13, publiée 17 h 30), rattrapages 9 h 43 (immédiat, attend la
  fin du 1er essai) et 11 h 53 ; si tout échoue, jour de secours le lendemain 9 h 13 (Anthony, 30/11). 1 Short/jour (18 h 30).
- `commentaires.yml` : le Gardien répond aux commentaires 2 fois par jour (10 h 13, 21 h 29), 15 réponses/jour
  au plus, spam ignoré, cas délicats signalés à Anthony sur Telegram (`data/commentaires.json`, prompt `repondeur`).
  L'API ne permet ni « j'aime » ni cœur sur un commentaire : c'est Anthony, dans l'appli YouTube Studio.
- `bilan.yml` : bilan du dimanche, lancé par `reveil.yml` à l'issue du Short (vers 18 h 45, filet 21 h 15) (stats, Statisticien, Autopsie, Stratège, Business une fois par mois → Telegram) ; un push de
  `data/bilan/message.md` envoie ce message sur Telegram.
- `reveil.yml` (appelé toutes les 15 min par cron-job.org) lance les créneaux à l'heure ; `premier_commentaire.yml` poste
  le premier commentaire juste après la sortie.
- **Commentaire sous un Short : une ligne de renvoi + UNE question très brève, c'est tout** (Anthony, 07/12 : « juste une
  mention vers la vidéo complète et une petite question très brève ») : « ▶ Vidéo complète sur notre chaîne » (ou « ▶ Nos
  vidéos complètes sont sur la chaîne » sans longue sur le sujet), question de 45 caractères au plus, imposée par le CODE
  (`agents_plus.commentaire_court`). Essais réels du 07/12 : ni adresse, ni hashtag (page vide), ni @mention cliquables →
  ne plus les remettre. Le hashtag propre à chaque longue reste dans sa description. Seul lien direct = « vidéo associée »
  (Studio ou appli YouTube Studio, pas d'API), à poser **seulement vers une longue du MÊME sujet** (Anthony, 07/12 :
  « Pearl Harbor n'a rien à voir avec Titanic ») ; sans longue sur le sujet : aucune.
  **Toute nouveauté visible des spectateurs se teste sur UNE vidéo avant d'être appliquée partout.**
- Tâches programmées Claude : « Bilan hebdo chaîne Faits Cachés » (dimanche 19 h 47 ; la même tâche sert de rattrapage
  lun/mar/mer 19 h 47, silencieuse si le bilan est fait), **procédure unique dans `BILAN_CLAUDE.md`** ; « Analyse vidIQ du mardi » (mardi 8 h 20, 5 recherches au
  plus : vidIQ gratuit = 150 crédits/mois). Toute tâche qui n'accède pas au dépôt doit prévenir Anthony, jamais finir
  en silence.
