# Journal « Faits Cachés » — archive (jusqu'au 12/12/2026 matin ; 06/12 → 12/12 en bas du fichier)

## Chronologie
- **13-20/11/2026** : concept POV « Tu te réveilles en… ». Shorts faits à la main : Été 98 (16/11, 939 vues),
  Tour Eiffel 1888 (17/11, 1 740 vues), Gladiateur (18/11, 322), Black Friday 1961 (20/11, 304).
  TikTok et Instagram abandonnés : YouTube seul.
- **Fin novembre** : construction du Pilote YouTube (24 agents, GitHub Actions, Gemini, Cloudflare, Pexels,
  Pixabay, Wikimedia, incompetech). Chaîne renommée « Faits Cachés ». Premier Short automatique le 29/11
  (Tunnel sous la Manche, format avant/après : 12 vues le 1er jour).
- **29/11/2026** :
  - Rythme réduit : 3 vidéos longues/semaine (mar/jeu/sam 17 h 30) + 1 Short/jour (18 h 30).
  - Le Gardien des Faits Cachés : personnage fictif, visage caché (manteau sarcelle, chapeau noir, écharpe rouge,
    lanterne). Choisi plutôt qu'un avatar réaliste : reconnaissable, et conforme à la règle YouTube 2026 sur les
    personas IA (déclaré fictif). 12 postures ; 10 adoptées (graine 7), « couloir » et « tiroir » à refaire.
  - Séries en playlists, 6 structures de récit tournantes, chapitre d'analyse originale, sources Wikipédia.
  - Agents ajoutés : Relanceur, Coach, Décortiqueur, Autopsie, Stratège (29 agents). Bilan du lundi + carnet de leçons.
  - Chaîne personnalisée : avatar, bannière, filigrane (toute la vidéo), description, mots-clés, pays France,
    « non conçue pour les enfants », doublage automatique activé.
  - Bug corrigé : un test interrompu avait vidé `data/historique.json` → les simulations n'écrivent plus dans `data/`.
  - Premier bilan réel : 5 abonnés, 0 h de longues, 95 % des vues via le fil Shorts.
    Leçon : la rétention ne suffit pas (Black Friday 90 % regardé mais 35 vues/jour ; Tour Eiffel 69 % et 146/jour) ;
    tout se joue dans la 1re seconde → sujet reconnaissable instantanément par un Français. Format POV imposé 7/10.
  - Tâche programmée du lundi créée ; `CLAUDE.md` et ce journal créés ; suite dans un projet claude.ai « Faits Cachés ».

## À faire / à surveiller
- Lundi 30/11 : refaire « couloir » et « tiroir » + portraits verticaux (cloture, ouverture) — prévu dans la tâche.
- Mardi 01/12 : première vidéo longue automatique → vérifier rendu, rétention, miniature, playlist.
- Quand des vidéos longues existent : bande-annonce de chaîne et sections de séries sur l'onglet Accueil (Studio).
- 1er février 2027 : le seuil passe à 8 000 h de vidéos longues.
- Si YouTube force les envois en privé : audit gratuit de l'API (voir INSTALL_CLAUDE.md §10).

## Décisions des sessions suivantes
<!-- Ajouter ici : AAAA-MM-JJ — décision — pourquoi (chiffres) -->

## 29/11/2026 (16 h) — Autonomie totale, PC éteint
- Anthony : création ET publication doivent marcher PC éteint, Chrome fermé, sans son intervention.
- Constat : déjà le cas pour le calendrier (Short du 29/11 6y2tOBizjc4 publié seul par GitHub Actions).
- Ajouté : lancement à distance par simple push (`commandes/lancer.txt` → vidéo, `commandes/outil.txt` → outils),
  car `gh` peut être sans jeton valide dans une session Claude. Suivi des runs via l'API publique (voir commandes/LISEZMOI.md).
- Ajouté : alerte Telegram si l'autorisation YouTube expire (mode « Testing » = 7 jours) ou est refusée ;
  commande `verif-youtube` → data/verif_youtube.json.
- Vérifié dans Google Cloud : projet `pilote-youtube` (ID pilote-youtube-516212), compte Google « POV Histoire »
  (celui de la chaîne, pas anth0nyhra09) → Google Auth Platform → Cible : **En production**, type Externe.
  L'autorisation YouTube ne s'arrête donc pas au bout de 7 jours ; verif-youtube : aucune expiration annoncée.
- Tâche programmée « Point 1re vidéo longue Faits Cachés » (trig_01En1QeQvajC71uvfxbHoibE) : mardi 01/12 à 21 h 07,
  dans le cloud ; vérifie la vidéo longue, la relance une fois si elle a échoué, premiers chiffres → téléphone.

## 29/11/2026 (20 h) — La chaîne devient une entreprise
- Anthony : la finalité est un business rentable ; pas de profit = fin du projet ; diversification souhaitée.
- Seuils vérifiés : YPP palier 1 (France) = 500 abonnés + 3 vidéos/90 j + 3 000 h longues/12 mois ou 3 M vues
  Shorts/90 j ; pubs = 1 000 abonnés + 4 000 h ou 10 M vues Shorts/90 j, **8 000 h ou 20 M dès le 01/02/2027**.
  4 000 h avant le 01/02/2027 est hors de portée (0 h au 29/11) → la vraie cible est 8 000 h.
  TikTok Creator Rewards (France) : 10 000 abonnés + 100 000 vues/30 j, vidéos > 1 min ; l'API TikTok publie en
  privé tant que l'appli n'est pas auditée. Facebook : monétisation sur invitation.
- Créé : agent business_manager (tableau de bord, jalons, verdict, priorités, demandes à Anthony), branché au bilan.
- Rythme au 29/11 : ≈ 2 abonnés/semaine → 500 abonnés en 2031 à ce rythme : les vidéos longues doivent changer la donne.
- Jalons proposés (à valider) : Traction 31/01/2027 (150 abonnés, 100 h) ; Palier 1 en vue 31/05/2027 (500 abonnés,
  1 000 h) ; Rentable 30/11/2027 (≥ 50 €/mois, sinon arrêt proposé).

## 29/11/2026 (21 h) — Jalons accélérés, YouTube seul
- Anthony : jalons pas assez rapides → « le plus rapide qui reste faisable » ; il veut une chaîne MONÉTISABLE, pas
  un revenu principal. TikTok / Instagram / Facebook mis de côté : YouTube seul (sources passées en plus_tard).
- Jalons validés (config.yaml, jalons_valides_par_anthony: true) : Décollage 31/12/2026 (50 abonnés + 25 h longues) ;
  Traction 28/02/2027 (200 + 500 h) ; Monétisable = palier 1 au 31/05/2027 (500 + 3 000 h ou 3 M vues Shorts/90 j) ;
  dernier délai 31/08/2027, sinon arrêt PROPOSÉ ; Pubs YouTube 30/11/2027 (1 000 + 8 000 h), bonus sans arrêt.
  Départ : 5 abonnés, 0 h longues → il faut environ 10 fois le rythme actuel ; c'est ambitieux mais pas impossible.
- business.py : nouveau seuil alternatif `ou_vues_shorts_90j` (abonnés + heures OU vues Shorts, règle YouTube).
- Point 2 (Amazon Partenaires) : guide complet envoyé à Anthony (doc « Faits Cachés — Affiliation Amazon Partenaires »).
  Conseil : s'inscrire après la 10e vidéo longue (vers le 22/12), car Amazon ferme le compte sans 3 ventes en 180 jours.
- 29/11 (21 h) : Amazon Partenaires = OUI mais plus tard. Déclencheur dans config.yaml : 200 abonnés + 500 h longues ;
  le business manager ne le repropose à Anthony qu'une fois ce palier atteint (business.py : declencheur_atteint).
- 29/11 (21 h) : livres KDP (recueils « Faits cachés » tirés des scripts) = « pourquoi pas, mais trop tôt » → source
  livres_kdp en attente, même déclencheur (200 abonnés + 500 h longues). Doublage automatique YouTube : GO d'Anthony ;
  à cocher dans Studio (Paramètres > Chaîne > Paramètres avancés > Autoriser le doublage automatique) — pas faisable
  par l'API. Vérifié le 29/11 (21 h) dans Studio : DÉJÀ COCHÉ ; les envois déclarent bien l'audio en français.

## 29/11/2026 (21 h 10) — Réponses automatiques aux commentaires
- Anthony : « ok go ». Pas de « j'aime » ni de cœur automatique (l'API YouTube ne le permet pas) : Anthony les met
  lui-même dans l'appli YouTube Studio s'il veut.
- `pipeline/commentaires.py` + `prompts/repondeur.md` + workflow `commentaires.yml` (10 h 13 et 21 h 29) + outil
  `commentaires`. Voix du Gardien, réponses courtes et précises (jamais génériques), 15 par jour au plus, priorité
  aux commentaires de moins de 24 h, rien après 7 jours. Spam ignoré ; collaboration, critique grave ou détresse :
  pas de réponse, alerte Telegram à Anthony. Répond aussi aux spectateurs qui répondent à la question d'ouverture.
  Saute tout fil où la chaîne a déjà répondu (même à la main). Mémoire : `data/commentaires.json`.

## 29/11/2026 (21 h 20) — Shorts d'au moins 1 minute
- Anthony : « On part donc sur des Shorts d'1 min minimum ; pour les vidéos longues on s'adaptera aux retours ».
  Preuve : Shorts de 58 à 73 s regardés 50 s en moyenne (Black Friday 58 s : 52 s, 90 % ; Tour Eiffel 73 s : 50 s,
  69 %), le Short auto de 37 s plafonne mécaniquement à 37 s.
- Réglages : `format` 11 à 15 phrases, 60 à 75 s (`duree_min`/`duree_max`), 180 à 205 mots ; le scénariste ajoute
  une RELANCE vers 30 s ; la voix accélère moins plutôt que de passer sous 60 s (`voix.preparer`) ; budget images
  d'un Short 3 000 → 4 500 neurones (long 3 800 + Short 4 500 < 9 500/jour).
- Leçon corrigée : le Short « avant/après » Tunnel (12 vues après quelques heures) a apporté ~6 abonnés le jour
  même (Anthony) → nouvelle règle « ne jamais conclure avant 72 h ».
- Réponses aux commentaires : âge maximum porté à 30 jours (la chaîne est petite, chaque spectateur compte).

## 29/11/2026 (21 h 35) — Agent Statisticien
- Anthony : « il faut bien faire attention aux stats, peut-être créer un agent d'analyse statistique ».
- Créé : `pipeline/statisticien.py`, `prompts/statisticien.md`, outil `statisticien`, intégré au bilan du lundi
  (avant l'Autopsie ; le Stratège lit ses verdicts ; message 📈 dans le Telegram du lundi).
- Chiffres exacts calculés par le code, verdicts d'expériences (garder / annuler / attendre), courbes de rétention
  des vidéos longues (décrochages au chapitre près : l'historique garde maintenant `chapitres_debuts`), sources des vues.
- 1re expérience suivie : `shorts_1min` depuis le 30/11 (référence : 4 POV manuels de 58 à 73 s, médiane 43,5 s
  regardées, 59,8 % ; + Tunnel 37 s). Verdict possible vers le 05/12 (3 Shorts de plus de 72 h).

## 29/11/2026 (22 h 35) — Statisticien avant chaque production
- Anthony : « l'analyse doit être faite avant l'écriture et la réalisation du prochain Short, juste avant de produire ».
- Constat : l'analyste d'avant production ne lisait rien tant qu'il n'y avait pas 3 vidéos automatiques mesurées
  (les 4 POV faits à la main n'étaient pas comptés).
- Fait : étape 1 de chaque Short et vidéo longue = Statisticien sur des chiffres relevés à l'instant (toutes les
  vidéos de la chaîne), ses actions sont ajoutées aux leçons transmises au scénariste, rédacteur, etc.
  Simulations Short et longue réussies.

## 29/11/2026 (22 h 55) — Crash test de la vidéo longue, jours d'essai
- Anthony : « prépare le crash test lundi ; les jours off sont là pour que tu puisses tester des choses pour être
  opérationnel les jours J ».
- Aucune vraie vidéo longue n'a encore été fabriquée (seulement la simulation). Risques identifiés : quota gratuit de
  la voix Gemini (environ 10 requêtes/jour selon un développeur, Google ne publie pas le chiffre ; une vidéo de 9 min =
  3 blocs de 520 mots + reprises), temps de rendu réel, quotas texte.
- Fait : option `--essai` (vidéo longue fabriquée, jamais publiée), workflow `essai.yml` (cron unique lundi 30/11 à
  7 h 47, avant le renouvellement des quotas Gemini de 9 h), journal masqué (`tests/masquer.py`, aucune clé dans le
  dépôt public), comptage des appels par modèle et des quotas épuisés, rapport dans `essais/<date>/`.
- Tâche programmée Claude « Crash test vidéo longue Faits Cachés » (trig_012bB8yuQboSWtNZ21DNLnpB), lundi 30/11
  9 h 37 : lit essais/2026-11-30/, corrige avant mardi 4 h, retire le cron unique, prévient Anthony (Telegram).
- À faire après le 30/11 : retirer la ligne cron « 47 6 30 11 * » d'essai.yml (sinon elle revient chaque 30/11).

## 30/11/2026 — Crash test vidéo longue : échec à l'étape 6, corrigé
- Run 46381207178 (cron prévu 7 h 47, parti à 9 h 22 : 1 h 35 de retard GitHub). Sujet : Chicago Pile-1
  (récit documentaire, structure mythe/réalité, 7 chapitres, 1 296 mots).
- Étapes 1 à 5 OK en 13 min 40 (analyste 20 s, veilleur 46 s, rédaction 2 min 18, vérification 3 min 16, voix 6 min 9).
  Voix : Gemini Charon (gemini-2.5-flash-preview-tts ×4, une reprise pour « Fermi »/« Illinois », note finale
  10/10), 8,0 min, 86 à 89 % des mots reconnus. Cloudflare 370 neurones. 136 plans prévus.
- Plantage étape 6 (documentaliste) : l'IA a renvoyé une LISTE au lieu de {"plans": [...]} →
  AttributeError. Étapes 6 à 12 (médias, montage, rendu, contrôle final, miniature) jamais testées en réel.
- Quotas : gemini-3.5-flash épuisé après 20 appels (≈ 20/jour), 3-flash-preview 12 appels ; 2.5-flash et
  2.5-flash-lite indisponibles ; recherche Google (vérificateur) refusée sur tous les modèles → vérification sur
  sources fournies. gemini-3.1-flash-tts-preview répond sans audio à chaque bloc (≈ 30 s perdues par bloc).
- Corrections : `_ask` remet sous sa clé toute liste renvoyée par un agent (documentaliste, contrôle médias/image,
  monteur, miniaturiste, veilleurs, directeur artistique) ; la simulation reproduit maintenant ce cas ; un modèle
  de voix qui échoue 2 fois est abandonné pour le run ; `minutes_cible` 9 → 10 (8,0 min réelles, objectif 8 à 12).
- Décision : vidéo longue fabriquée à 9 h 13 (cron 13 8 * * 2,4,6) au lieu de 5 h 23 → elle passe en PREMIER
  dans sa fenêtre de quotas Gemini 9 h → 9 h ; le crash test de ce matin (après 9 h) ne la gêne plus. Publication
  toujours à 17 h 30, rattrapage 11 h 53 inchangé. Cron unique du 30/11 retiré d'essai.yml.
- Risques mardi : étapes 6 à 12 non testées en réel (temps de rendu de 136 plans inconnu, limite 170 min) ;
  quota voix Gemini inconnu (sinon voix de secours Edge). Filet : rattrapage 11 h 53.
- À revoir (bilan) : l'autopsie du 30/11 a ajouté au carnet « viser 35 à 45 s » (pour l'architecte) en se fondant
  sur le Short Tunnel de 1 jour : contraire à la décision d'Anthony (Shorts ≥ 1 min) et à la règle des 72 h.

## 30/11/2026 (bilan hebdo Claude)
- Chiffres : 14 abonnés, 0 h de vidéos longues. Short Tunnel (avant/après, 37 s) : 884 vues en < 24 h (meilleur départ) ;
  POV : Tour Eiffel 139 vues/jour, été 98 70, Black Friday 32, Rome 28. Abonnés ≈ 0,6 / 1 000 vues.
- Pannes de la semaine : seulement le crash test (corrigé ce matin) et des diagnostics du 29/11 déjà réglés.
- Corrigé : l'autopsie du 30/11 avait tiré 3 règles du Short Tunnel âgé de < 24 h (« 35-45 s », « adjectif de souffrance
  ou de miracle », « 1 222 vues/jour »). Code : vues/jour calculées sur 1 jour minimum, `age_h` dans les détails,
  vidéos < 72 h exclues du choix meilleure/moins bonne et marquées « aucune règle » ; prompt autopsie durci.
  Carnet : 2 règles retirées, 1 requalifiée en hypothèse, 2 ajoutées (Shorts 60-75 s ; sujets français d'abord).
- Gardien : couloir_16x9 et cloture_9x16 adoptés (graine 7). Refusés (visage éclairé) : tiroir 16:9, ouverture 9:16 →
  prompt tiroir durci, `prompt_vertical` ajouté pour l'ouverture (lanterne basse). `gardien-vertical` ne refait plus
  que les postures manquantes (avant : 3 graines × 12 postures).
- À faire mercredi 2/12 (jour d'essai) : outils `gardien-postures` (tiroir) puis `gardien-vertical` (ouverture).

## 30/11/2026 — Rattrapage de la vidéo longue avancé + jour de secours
- Anthony : « le rattrapage est trop tardif », « on perd 1 jour non ? » → oui : si 9 h 13 et 11 h 53 échouaient,
  la longue du jour était perdue jusqu'au jour J suivant.
- Fait : rattrapage immédiat à 9 h 43 (mis en file derrière la 1re fabrication grâce à la concurrence : il repart
  dès qu'elle finit si elle a échoué, ne fait rien sinon), 2e rattrapage 11 h 53 gardé ; jour de secours mer/ven/dim
  9 h 13 : la longue de la veille est refaite si elle manque (quotas Gemini neufs), sinon rien. `longue.secours_lendemain`.

## 30/11/2026 — Shorts d'au moins 1 minute : verrou
- Anthony : « on avait dit au moins 1 min pour faire des tests de rétention d'abonnés » (la règle « 35 à 45 s » de
  l'autopsie, déjà retirée du carnet par le bilan Claude du 30/11).
- Verrou ajouté : `ajouter_lecons` refuse toute règle automatique (autopsie, stratège) qui fixe une durée de
  10 à 59 s ; consigne ajoutée au prompt de l'autopsie. Seuls Claude ou Anthony peuvent changer la durée des Shorts,
  après verdict de l'expérience `shorts_1min` (vers le 05/12).
- Précision d'Anthony : « pour le moment on teste 1 min ou plus, mais après l'analyste stat fera ses choix ».
  → Le verrou bloque seulement l'autopsie et le stratège ; le Statisticien peut proposer la durée des Shorts
  (garder, allonger, raccourcir) dès que le verdict `shorts_1min` est possible (consigne dans son prompt).

## 30/11/2026 (11 h) — Audit complet du système (demande d'Anthony)
- Accès : dépôt rattaché en écriture à la session ; tâches programmées « Point 1re vidéo longue » (mar. 1/12 21 h 07)
  et « Bilan hebdo » (lundi 10 h 23) réécrites : vrais seuils YPP (palier 1 = 500 abonnés + 3 000 h ; pubs = 1 000 +
  8 000 h dès le 01/02/2027, confirmé par YouTube en août 2026), nouveaux horaires (9 h 13 / 9 h 43 / 11 h 53 / secours),
  relevé de la consommation Gemini par run, outil `modeles`. Le point de mardi ne relance plus la longue le soir
  (quotas usés) : le jour de secours de mercredi 9 h 13 s'en charge.
- Risque n° 1 trouvé : le quota Gemini texte. Le crash test a usé 32 requêtes texte (3.5-flash 20 = épuisé, puis
  3-flash-preview 12) dès les étapes 1 à 5 ; il en faut ≈ 26 de plus pour 6 à 12, et le Short du jour (≈ 15) et les
  commentaires puisent dans la même fenêtre 9 h → 9 h.
- Fait : outil `modeles` (data/modeles_gemini.json) → 3.5-flash-lite, 3.1-flash-lite-preview, flash-lite-latest
  répondent et sont ajoutés (quotas gratuits séparés) ; 2.5-flash et 2.5-flash-lite retirés (404) ; 3.6/3.7/3.8-flash
  en fin de chaîne (503 ce matin) ; un modèle texte qui échoue 2 fois est abandonné pour le run (≈ 50 s perdues par
  appel sur un 503) ; recherche Google : un seul modèle tenté (refusée en gratuit). Voix : 2.5-flash-preview-tts en tête
  (Charon 10/10), 3.8-flash-tts et 3.8-flash-lite-tts en secours, 3.1-flash-tts-preview en dernier.
- Fait : la vidéo longue ne meurt plus si le quota lâche en fin de run (documentaliste → stock/archives par défaut,
  contrôle final → contrôle technique seul + alerte Telegram, community manager → titre provisoire). Simulations
  test-longue, test et « quota mort aux étapes 6 à 12 » réussies.
- À surveiller : temps de rendu réel (136 plans, limite 170 min) ; Short des jours J (même quota) ; les textes des
  commentaires des spectateurs sont stockés dans le dépôt public (data/commentaires.json) → à réduire aux IDs.
- Hors chaîne : Anthony a aussi évoqué le dropshipping comme autre idée de revenu (29/11), rien de lancé.
## 30/11/2026 (11 h) — Un modèle par sujet ; objectifs abonnés (Shorts) et abonnés + heures (longues)
- Anthony : « il nous faut un modèle différent en fonction du sujet » ; « le but des Shorts est d'apporter des abonnés
  car les vues ne sont pas prises en compte ; le but des vidéos est les abonnés et le temps de visionnage ».
- Constat : la structure des longues était tirée AU HASARD (indépendante du sujet) et l'analyste classait les formats
  en VUES par heure, Shorts compris.
- Fait : `config.yaml` → `modeles_sujet` (8 modèles : mystere, catastrophe, idee_recue, destin, coulisses, classement,
  hypothese, actualite) avec structures adaptées, ton de voix, style de miniature, accroche de Short et appel à
  l'abonnement ; 2 structures ajoutées (crescendo, scenario_etapes). `pipeline/modeles.py` : le programmateur classe
  le sujet (champ `modele`), sinon repli par mots-clés puis par format ; structure = la plus adaptée au sujet parmi
  celles non utilisées dans les 3 dernières longues. Le modèle passe à l'architecte, au directeur voix, au
  miniaturiste (longues) et au scénariste / directeur voix (Shorts). Historique : champ `modele`.
- Shorts : la dernière phrase devient l'appel à l'abonnement du modèle (la question pour les commentaires reste dans
  le commentaire épinglé) ; teaser inchangé (renvoi vers la vidéo complète).
- Analyste, programmateurs, statisticien : critère n° 1 Shorts = abonnés pour 1 000 vues ; longues = heures regardées
  + abonnés, puis durée moyenne regardée (minutes). Vidéos < 72 h signalées « ne prouve rien ».
- Expériences ajoutées : `modeles_short` et `modeles_longue` (depuis le 01/12). Simulations Short et longue réussies.

## 30/11/2026 (11 h 30) — Les 4 premiers Shorts ne comptent plus
- Anthony : « les 4 premières vidéos jusqu'au Black Friday ne sont plus à prendre en compte, car faites sous un ancien
  modèle que nous n'utilisons plus ».
- Vidéos exclues : IEdzwGe_VPs (été 98), JAjZEphyqJ8 (tour Eiffel), bRo1Mj3fq1s (gladiateur), Z3gsar0zdzQ (Black Friday
  1961). Marquées `"ignorer": true` dans data/historique.json ; `ids_ignores()` (pipeline/config.py) les retire de
  l'analyste, du bilan (liste des vidéos, top 28 jours, autopsie, coach), du Statisticien et des expériences.
  Elles restent dans les totaux de la chaîne (abonnés, vues), calculés par YouTube.
- Carnet : 4 règles retirées (preuves uniquement tirées de ces Shorts), 2 requalifiées (« 1re seconde » devient une
  hypothèse ; « POV = format principal » devient « aucun format prouvé, POV et avant/après en test »). Les 2 autopsies
  (tour Eiffel / Tunnel, Tunnel / gladiateur) sont supprimées. Stratégie : POV et avant/après à parts égales (avant :
  7/3), « la France d'abord » devient une hypothèse.
- Expérience shorts_1min : la référence « avant » n'a plus qu'un Short (Tunnel) → verdict sur les Shorts d'1 min
  eux-mêmes dès 6 Shorts de plus de 72 h.
- Conséquence : la chaîne repart presque de zéro côté preuves. Seul Short mesuré du pilote actuel : Tunnel (884 vues
  en moins de 24 h). Simulations Short et vidéo longue réussies après le changement.

## 30/11/2026 (12 h 45) — Modèles de secours : plus de marge sans perdre en qualité
- Anthony : « mets tout en place pour ne plus te limiter, sans dégrader la qualité ni ajouter de risque ».
- Fait : `modeles.secours` dans config.yaml = Gemma 4 (gemma-4-31b-it, gemma-4-26b-a4b-it : même clé Gemini, quota
  séparé, Gemma 3 = 14 400 requêtes/jour) puis GitHub Models (github:openai/gpt-4.1, gpt-4.1-mini : jeton GitHub
  Actions, permission `models: read` ajoutée aux 5 workflows, aucune clé à créer).
- Règles : les secours ne servent QUE quand tous les modèles Gemini « texte » sont épuisés ou en panne (qualité
  inchangée tant que Gemini répond) ; jamais pour un agent qui regarde une image, un son ou une vidéo.
- Écarté : plusieurs projets/comptes Google pour multiplier les quotas (contraire aux conditions de Google, risque
  de perdre la clé). Outil `secours` → data/modeles_secours.json (test réel avec une question piège) ;
  `tests/test_secours.py` (sans réseau). Simulation Short OK.
- Test réel (outil secours, 3 passages) : gemma-4-31b-it juste 2 fois sur 3 (1 fois surchargé), gemma-4-26b-a4b-it
  juste 3 fois sur 3 (8 à 53 s). GitHub Models répond « OK » en texte brut à TOUT appel (catalogue compris) depuis
  Actions → service inactif, retiré de la liste (code gardé, préfixe github:). Liste finale : les 2 Gemma.
- 30/11 (12 h 55) : Anthony « garde les modèles les plus performants en premier » → chaîne texte réordonnée :
  3.5-flash, 3-flash-preview, 3.8/3.7/3.6-flash, puis les « lite », puis Gemma 4 31b, puis 26b.

## 30/11/2026 (après-midi) — 5 nouveaux agents + audits en boucle (Anthony : « go pour tout créer, puis audit + correction jusqu'à zéro souci »)
- Nouveaux agents (pipeline/agents_plus.py, config.yaml → agents_plus / quotas) ; aucun ne peut faire échouer une vidéo :
  - Contrôleur monétisation (prompts/controle_monetisation.md) : règles YPP avant chaque longue, corrige titre/description,
    alerte Telegram si risque grave, bloque seulement si note ≤ 3/10.
  - Aiguilleur (code, 0 requête) : chaque Short renvoie vers la dernière longue EN LIGNE (description + commentaire) ;
    chaque longue renvoie vers le dossier précédent de la série + la playlist.
  - Traducteur (prompts/traducteur.md) : titre + description en anglais et espagnol (localisations) pour les longues.
  - Gardien des quotas (gemini.py) : data/quotas/<workflow>.json retient les modèles épuisés de la fenêtre 9 h → 9 h ;
    agents facultatifs (traducteur, relanceur, coach, décortiqueur, séries) sautés si les 2 meilleurs modèles sont épuisés.
  - Programmateur de séries (prompts/programmateur_series.md) : au bilan du lundi, 3 prochains épisodes (mar/jeu/sam)
    → strategie.json `calendrier_series`, lu par le veilleur long ; la fin de chaque longue annonce le dossier suivant.
- Audits complets (sous-agents) : n°1 (7 bugs, 11 contradictions), n°2 (0 critique, 7 importants), n°3 (1 critique :
  lancement de rattrapage qui lisait un historique périmé → doublon possible de la longue ; corrigé par
  `checkout ref: main` dans tous les workflows).
- Corrections principales : réponses d'IA toujours lues comme objet ; appels regroupés (vérificateur long 1 appel,
  documentaliste et contrôle médias 3 chapitres/appel, monteur 4) → longue ≈ 30-35 requêtes au lieu de ≈ 58 ;
  contrôle voix sur les 150 s écoutées ; mots visés sur le débit réel (2,75 mots/s) ; Short protégé si le quota manque ;
  règle des 72 h en heures exactes ; Shorts jugés en abonnés/1 000 vues, longues en heures (autopsie, stratège) ;
  expériences jugeables sur le groupe « après » (shorts_1min dès 6 Shorts > 72 h) ; actions du Statisticien remises au
  bon agent ; palier 1 (500 / 3 000 h) affiché au bilan ; 2 blocages max par jour pour la longue.
- Décision : le rédacteur reste à 1 chapitre par appel (qualité du texte d'abord ; la longue passe en 1re dans sa
  fenêtre de quotas avec ≈ 30 requêtes des meilleurs modèles).
- Audits n°4 à n°9 (30/11, fin d'après-midi) : n°4 0 critique / 5 importants, n°5 0 / 4, n°6 0 / 0 (2 mineurs), n°7 0 / 0
  (3 mineurs), n°8 **1 critique** : le jeton d'accès YouTube (1 h) n'était jamais renouvelé → une longue fabriquée en
  plus d'1 h n'aurait pas pu être envoyée ; corrigé (renouvelé après 45 min). **n°9 : 0 problème.**
- Corrections : envoi YouTube avec reprise de session (plus de doublon si la réponse se perd) ; description ≤ 4 900
  octets, crédits d'archives en trop → commentaire épinglé (≤ 9 500 car.) ; « < » « > » retirés avant envoi ; nouvelle
  prise de voix dans un autre dossier ; champs null de l'IA tolérés ; contrôleur monétisation et community manager du
  Short entièrement protégés ; recherche Google gratuite plus tentée (`recherche: []`, refusée en gratuit) ; verrou du
  fichier de quotas ; réserve de neurones pour la longue les jours J ; Pexels 200/h atteint → banque suivante sans attendre.
- Reste non prouvé en réel : étapes 6 à 12 de la longue (jamais allées au bout). Elles tourneront demain 9 h 13.
- Piège : ne pas pousser dans `commandes/` un matin de jour J (un lancement en attente remplacerait celui de 9 h 13).
- 30/11 (15 h 40) : Anthony : « fais toujours tous les tests dont tu as besoin pour le bon fonctionnement de la chaîne,
  je te laisse gérer les quotas et les problèmes ». Décision : vrai crash test de la longue ce soir vers 19 h 25, APRÈS
  le Short de 18 h 30 (même fenêtre de quotas Gemini 9 h → 9 h : le Short publié passe d'abord ; la longue de demain
  9 h 13 a une fenêtre neuve). But : valider en réel les étapes 6 à 12 avant demain.
- 30/11 (15 h 50) : Anthony : « s'il reste des quotas en fin de journée, profites-en pour tester, ou commence à
  produire les vidéos longues à l'avance pour garder un maximum de quota le jour J ». Décisions :
  - quota restant le soir = tests en réel (crash test, outils), jamais sur la fenêtre du jour J ;
  - **À FAIRE après la 1re longue réussie (mardi 1/12) : production d'avance.** La veille d'un jour J (lun/mer/ven),
    le soir, fabriquer la longue (sujet « intemporel », pas d'actualité) et la garder prête (artefact GitHub ou
    brouillon privé). Le jour J à 9 h 13, si une vidéo prête, contrôlée et de moins de 36 h existe, on l'envoie au lieu
    de tout refaire ; sinon fabrication normale. Pas branché avant mardi : on ne change pas le chemin du jour J la
    veille de la 1re vraie longue.
- 30/11 (16 h) : 3 directives permanentes d'Anthony, écrites en tête de CLAUDE.md : quotas longue J > Shorts > reste
  (tests et longues préparées d'avance) ; au moindre doute, audit complet + corrections sans lui ; agents enrichis en
  continu par Claude à partir des chiffres réels.
- 30/11 (16 h 30) : horaires de publication (longues 17 h 30, Shorts 18 h 30) = choix de bon sens jamais testé.
  Anthony : « garde ce choix d'heures à affiner selon les retours ». Expérience `horaires` (config.yaml, comparaison par
  créneau de Paris, statisticien) ; piste n° 1 : samedi 14 h-15 h. Tableau « Quand vos spectateurs sont sur YouTube »
  de Studio à demander à Anthony dès qu'il apparaît.
- 30/11 (16 h 55) : Anthony : « si les quotas Claude sont épuisés, relance dès qu'ils sont dispo, pas question de
  perdre une semaine ». Créé : tâche « Rattrapage bilan hebdo Faits Cachés » (lun/mar/mer 14 h 37, silencieuse si le
  bilan est fait), procédure BILAN_CLAUDE.md, rappels de secours du crash test de ce soir (21 h 40, 23 h 40).
  La création et la publication des vidéos ne dépendent pas de Claude (GitHub Actions + Gemini/Cloudflare/YouTube).
- 30/11 (17 h) : Anthony : une longue lancée tard (erreur au lancement) ne doit pas sortir à 23 h. `horaire()` (longue.py) :
  prête avant 19 h → en ligne tout de suite ; après 19 h → programmée le lendemain 17 h 30. (Les rattrapages auto
  finissent vers 13 h, donc publiés à 17 h 30 le jour même ; le jour de secours publie le lendemain à 17 h 30.)
- 30/11 (17 h 10) : Anthony valide le système de secours et de production (rattrapages 9 h 43 / 11 h 53, jour de secours, longue prête après 19 h → lendemain 17 h 30, rattrapage du bilan Claude, rappels de secours). À garder.
- 30/11 (18 h 40) : Anthony trouve les réponses aux commentaires « beaucoup trop IA ». Règle : répondre JUSTE à ce
  que dit le spectateur (pas de relance, pas de question ajoutée, pas de fait en plus), ton parlé et naturel, court,
  aucune formule d'IA ni tiret long, plus de « mes archives ». Prompt `repondeur` réécrit, tiret long retiré par le
  code. Effet dès le passage de 21 h 29 (Short du 30/11) et pour toutes les vidéos suivantes.
- 30/11 (18 h 45) : Anthony : si un spectateur demande si c'est une IA (ou une vraie personne), ne jamais répondre.
  Le répondeur classe ces commentaires en « ignorer ». Il ne prétend jamais être humain ailleurs ; l'IA reste déclarée
  sur les vidéos (politique YouTube).

## 30/11 (soir) : crash test réel
- Run 46484234715 (lancé 19 h 26 Paris, job 36 min). **Vidéo longue fabriquée de bout en bout, 12/12 étapes, rien publié** :
  les étapes 6 à 12 marchent en réel pour la 1re fois. Sujet : jonction du tunnel sous la Manche (éphéméride 1/12/1990),
  modèle « coulisses », structure mythe/réalité, 6 chapitres, 112 plans (82 vraies vidéos = 73 %, 19 photos/archives,
  11 images IA), 1920×1080, 228 Mo, contrôle final 10/10, monétisation 10/10, miniature A 8/10.
- Durées : analyste 44 s, veilleur 11 s, rédaction 83 s, vérification 3 s, voix 239 s, documentaliste 731 s, monteur 5 s,
  musique + rendu 687 s, contrôle final 3 s, community manager 2 s, miniature 351 s. Total 36 min (limite 170 min).
- Requêtes : gemini-3.5-flash-lite ×32 (3-flash-preview, 3.5-flash, 3.6-flash déjà épuisés par la journée ; 3.7 et
  3.8-flash épuisés), voix gemini-2.5-flash-preview-tts ×3 (Charon 10/10, 89-91 % des mots reconnus), Cloudflare
  image ×14 + whisper ×3 ≈ 2 059 neurones. Cloudflare FLUX.2 très lent le soir (délais de 120 s, ≈ 10 min perdues)
  → modèle de secours, sans casse.
- Problèmes et corrections :
  - Vidéo trop courte : 6,3 min (1 213 mots ; visé 1 650). Le modèle « lite » écrit 65 à 80 % des mots demandés et
    Charon a parlé plus vite (3,0 à 3,3 mots/s). → `debit_reel` 2,75 → 2,9 ; le déficit d'un chapitre passe au
    suivant (jusqu'à +30 %) ; nouvel essai du rédacteur sous 85 % (au lieu de 75 %).
  - Titre tout en minuscules (« tunnel sous la manche : … ») → prompt précisé + `casse_titre()` (config.py) : si aucun
    caractère majuscule, noms propres rétablis d'après le texte de la vidéo, 1re lettre en majuscule.
  - Musique « Cartoon Battle » sur un documentaire → morceaux au titre comique/enfantin exclus, et ambiance
    « Humorous/Silly » exclue hors ambiance joyeuse (musique.py).
  - Étape « Rapport » d'essai.yml en échec (`ls` des miniatures absentes, code 2) → `|| true` ; miniatures non copiées
    ce soir (la vidéo et les miniatures restent 3 jours en artefact GitHub).
- À améliorer (jour d'essai mercredi 2/12, pas la veille d'un jour J) : pertinence des vidéos de stock (planche : grains
  de café, champ de blé, bureau moderne sur un sujet de tunnel) → contrôle médias plus sévère sur les plans hors sujet.
- Simulations après corrections : test-longue OK, test OK ; data/ inchangé.
- Note : le sujet (tunnel sous la Manche) est le même que le Short avant/après du 29/11 (le meilleur départ) ; la longue de
  demain peut le reprendre (éphéméride du 1/12) : c'est acceptable, le Short peut renvoyer vers la longue.
- 30/11 (20 h 15) : Anthony : « corrige impérativement » le doublon de sujet (le crash test long avait pris le Tunnel
  sous la Manche, déjà traité en Short le 29/11, alors qu'il était dans « Déjà traités »). Règle : **un sujet ne sert
  qu'une fois, Short et longue confondus, même avec un autre angle** (seule exception : le Short bande-annonce d'une
  longue). Contrôle par le CODE (`pipeline/doublons.py`) dans le choix de sujet des Shorts et des longues : idées
  doublons écartées, veilleur relancé 2 fois avec la liste des interdits, sujet réécrit par le programmateur revérifié ;
  si rien de neuf, échec franc → les rattrapages relancent (jamais de doublon publié). Les essais ne comptent pas
  comme « traités ». Tests : `python tests/test_doublons.py`, simulations Short et longue OK.
- 30/11 (soir) : Anthony : « vérifie tout » + « checker les tendances des longues et adapter les Shorts autour
  des longues (complément ou résumé) ». Décisions :
  - **Crash test long : PAS 100 % nickel.** 12/12 étapes, mais 6,3 min, titre en minuscules et musique comique
    (corrigés le 30/11) ; reste les plans de stock hors sujet → à traiter mercredi 2/12 (jour d'essai).
  - **Shorts satellites** (`Pilote.satellite`, prompt `programmateur_satellite`, `config.yaml → satellites`) : après
    la bande-annonce, les Shorts partent de la dernière longue en ligne (≤ 6 jours) : « résumé » d'UN point fort (sans
    la révélation finale) ou « complément » inédit et vrai, 2 par longue au plus, types alternés par le code, renvoi
    vers la longue en dernière phrase. Short « tendance » (veilleur) seulement s'il n'y a pas de longue récente.
    Chaque satellite est écrit dans un STYLE imposé à tour de rôle par le code (POV « tu… » / avant-après, formats
    prioritaires du bilan) : le test des styles continue (expérience `styles_short`, champ `style`). Fin du Short =
    renvoi vers la longue ET appel à l'abonnement. 2 échecs pour une longue → on n'insiste plus. Expérience
    `shorts_satellites` (comparer format).
  - **Anti-doublon renforcé** : 2e filet Wikipédia (même article fr = même sujet, articles fourre-tout ignorés,
    coupe-circuit si Wikipédia ne répond pas : 3 + 5 s une seule fois, puis mots-clés seuls). Audit : un doublon exige
    un nom propre commun (« tunnel du Fréjus » ≠ « Tunnel sous la Manche », « canal de Suez » ≠ « Canal du Midi »,
    « traité » ≠ « château de Versailles ») ; même sujet sous un autre angle = doublon (« Titanic : le Carpathia
    arrive trop tard », « La Joconde volée en 1911 »), mais pas un nom cité au passage (« viaduc de Garabit,
    chef-d'œuvre d'Eiffel »). Lieu + nom = un nom (« Tunnel sous la Manche », « canal de Suez »). Les 4 Shorts exclus
    des analyses restent des sujets interdits (champ `mots_cles` ajouté dans data/historique.json pour eux).
    Vérifié sur 48 sujets français types : 0 erreur. Verdict POV / avant-après seulement avec 3 Shorts de plus
    de 72 h dans chaque style (bandes-annonces exclues). Satellites rangés dans la playlist de leur style.
  - 4 audits (sous-agents, lecture seule) : 0 critique ; tous les points importants et mineurs corrigés.
    Simulations : test, test-longue, test_doublons, test_pannes 9/9 OK.
  - **Étude vidIQ des longues** (`data/connaissances/tendances_longues.md`, à refaire chaque lundi : BILAN_CLAUDE.md
    étape 5 bis) : marchent en ce moment la vraie histoire derrière un film/une émission culte, les objets et marques du
    quotidien français, les lieux français, les vieilles catastrophes et affaires françaises ; titres concrets ; > 15 min
    possible. Veilleur long + programmateur long enrichis. Le lien « vidéo associée » d'un Short vers une longue ne se
    règle pas par l'API (seulement dans YouTube Studio) ; le lien d'un Short envoie peu de monde : son rôle = abonnés.

## 30/11/2026 (22 h) — Agent « Expert algorithme YouTube »
- Anthony : « un agent expert en algorithme YouTube qui aide à faire les bons choix, qui va très loin et décèle les
  moindres subtilités pour aider tous les autres agents ».
- Recherche faite (sources officielles 2025-2026) → `data/connaissances/algorithme.json` : 27 principes datés et sourcés
  (Beaupré/Creator Insider 01/09/2026, politique « contenu générique ou répétitif » 13/07/2026, comptage des vues du
  24/08/2026, YPP 2027, API Reporting « Reach » du 15/01/2026…), niveaux officiel / constaté / interne.
- Créé : `pipeline/algorithme.py` (signaux calculés par le code, 0 requête), `prompts/expert_algorithme.md` (1 requête),
  outil `algorithme` (outils.yml), étape du bilan du lundi avant le Stratège (qui lit son diagnostic) + lignes 🧠/🙋 dans
  le Telegram. Consignes par agent → `data/algorithme/analyse.json`, injectées dans le contexte de l'agent visé
  (`identite.algorithme_texte`), périmées après 14 jours. Config : `algorithme` dans config.yaml.
- 3 pièges trouvés dans nos chiffres actuels : (1) depuis le 24/08/2026 les vues publiques comptent dès la 1re image,
  mais durée moyenne/rétention/clic/YPP sont en vues engagées → le Statisticien calcule `heures = vues × durée moyenne`,
  ce qui SURESTIME les heures (et l'analyste/le relanceur raisonnent en vues publiques) ; (2) « SUBSCRIBER » dans les
  sources de trafic = Accueil + fil Abonnements, pas les abonnés (le Stratège le lisait brut) ; (3) abonnés par vidéo =
  seulement ceux pris sur sa page de lecture. L'Expert, lui, utilise les vues engagées et les heures réelles.
- Impressions et taux de clic : l'Expert crée seul les tâches de rapport YouTube Reporting (30 jours d'historique sous
  ~48 h). Si l'API n'est pas activée dans Google Cloud, il envoie à Anthony le lien d'activation (1 clic, gratuit).
- Pas touché ce soir (veille de la 1re vraie longue, règle du 30/11) : statisticien, analyste, relanceur, youtube.py.
  **À faire mercredi 02/12 (jour d'essai)** : passer le Statisticien et l'analyste aux heures réelles
  (estimatedMinutesWatched) et aux vues engagées (engagedViews), puis simulations ; lancer l'outil `algorithme` en réel
  et lire sa 1re analyse.
- Tests : `python tests/test_algorithme.py` (14 vérifications), bilan simulé, simulations Short et longue avec consignes
  présentes : OK ; data/ inchangé (hors savoir ajouté).

- 01/12 (7 h 55) : Anthony valide les choix du 30/11 au soir (« fais ce qui marche ») : les 4 anciens Shorts restent
  des sujets interdits, satellites POV / avant-après à tour de rôle, longues orientées par l'étude vidIQ.

## 01/12/2026 (10 h) — Référencement YouTube : recherche + points critiques
- Anthony : « cherche très précisément comment fonctionne le référencement YouTube », puis « régler tous les points
  critiques ». Fiche complète dans le projet claude.ai : `claude/referencement-youtube.md` (sources officielles).
- Déjà en place (vérifié) : IA déclarée (`containsSyntheticMedia`), objectif YPP calé sur les règles du 01/02/2027
  (8 000 h longues ; Shorts = abonnés), variété imposée contre le « contenu répétitif », accroche phrase 1, anti-doublon.
- Corrigé (Shorts) : titre 25-50 caractères, sujet dans les 3 premiers mots, **plus de « #Shorts » dans le titre**
  (`titre_short()` retire les hashtags) ; description = 1re phrase mots-clés + promesse, **5 hashtags max** regroupés
  (#shorts compris, `description_short()`) ; liens vers la longue placés APRÈS la 1re phrase (`lien_apres_accroche()`) ;
  tags réduits à 5-8 (variantes d'orthographe). Prompt `community_manager` réécrit en conséquence.
- Savoir de l'Expert algorithme : +3 principes officiels (`metadonnees_shorts`, `changer_titre`, `frequence_neutre`).
- Tests : simulation Short OK (titre sans hashtag), test_pannes OK. Vidéo longue non touchée (jour J).
- Constat : les tâches programmées GitHub partent avec 40 à 75 min de retard (Short 30/11 : 16 h 28 au lieu de
  15 h 17) ; la longue de 9 h 13 n'avait pas démarré à 10 h 05. Les rattrapages couvrent ce cas.
- 01/12 (11 h) : Anthony : « corrige toujours les erreurs de toi-même » → directive permanente n° 5 (CLAUDE.md).
  Nouvel outil `corriger` (data/corrections.json → titre/description d'une vidéo en ligne via l'API YouTube).
  1re correction : Short Malpasset, « Revivis » → « Revis ». Community managers : relecture orthographe obligatoire.
- 01/12 (9 h 40) : Anthony : le Short Malpasset (30/11) est « catastrophique », 30 vues (Tunnel sous la Manche : 884
  en 24 h). Les sujets explicites qui parlent à tous les Français (tunnel sous la Manche, tour Eiffel, Coupe du monde
  98) marchent mieux d'un premier abord. « Cet échec n'est pas grave, il permet d'essayer des choses. »
- 01/12 (10 h 52) : Anthony précise : « même pour les Shorts, comme pour les longues, on fait des sujets connus ».
  Décision : **UNIQUEMENT des sujets que tout Français reconnaît**, Shorts et longues (veilleur.md, veilleur_long.md,
  programmateur_satellite.md). Expérience `sujets_iconiques` (config.yaml) pour mesurer. Un sujet déjà traité reste
  interdit ; verdict seulement après 72 h.
- 01/12 (10 h 56) : à 10 h 55 aucune tâche programmée du jour n'avait été déclenchée par GitHub (ni longue 9 h 13 /
  9 h 43, ni commentaires 10 h 13). Longue lancée à la main (commandes/lancer.txt = « longue », run 46621291465).
  Prête avant 19 h → publiée à 17 h 30. Le rattrapage de 11 h 53, s'il part, ne refera rien (vidéo déjà là).
- 01/12 (12 h 25) : longue du jour fabriquée (run manuel 46621291465, succès) : « L'origine réelle et béarnaise du béret
  dit basque », vidéo eihfCo8rTe8, programmée 17 h 30. Titre sorti sans accent (« Origine beret basque… ») → corrigé
  via data/corrections.json + outil `corriger` (« Origine du béret basque… »). Les crons du jour sont finalement
  partis vers 11 h 42 et 12 h 05 (sans rien refaire).
- 01/12 (12 h 46) : Anthony juge le sujet béret pas assez « plébiscité » (vidIQ : « béret basque » < 750 recherches/mois
  sur YouTube). Il demande une 2e longue avec le quota restant. Lancée : `longue forcer` (run 46639726675), consignes
  « sujets iconiques » actives. Le béret (eihfCo8rTe8) sera mis en RÉSERVE quand la nouvelle sera prête : privé, rien
  supprimé, historique `statut: reserve` + `verrouillee` (plus de bande-annonce ni de lien vers elle, sujet toujours
  interdit). Nouveau : l'outil `corriger` accepte `"statut": "prive"` dans data/corrections.json
  (`YouTube.mettre_en_reserve`). À lancer APRÈS la fin du run de la longue (les deux écrivent historique.json).
- À faire (02/12, jour d'essai) : contrôle de popularité du sujet PAR LE CODE (fréquentation de la page Wikipédia fr +
  suggestions de recherche), seuil calé sur nos sujets passés. Proposé à Anthony, en attente de son accord.
- 01/12 (13 h) : cause des tâches non lancées = retards de GitHub sur les `schedule` (15 min à 2 h 30 du 29/11 au 01/12).
  Parade validée par Anthony : workflow `reveil.yml` appelé toutes les 15 min par cron-job.org (gratuit, jeton GitHub
  « Actions : lecture/écriture » limité au dépôt, collé par Anthony sur cron-job.org seulement). Il lance longue
  (mar/jeu/sam 9 h 13, 9 h 43, 11 h 53 ; secours mer/ven/dim 9 h 13), Short (15 h 17, 20 h 47) et commentaires
  (10 h 13, 21 h 29) à l'heure. Les crons GitHub restent en secours (en retard, ils ne refont rien). Bilan : cron seul.
- 01/12 (13 h 15) : **PRIORITÉ (Anthony, 12 h 51) : les sujets partent des TOP RECHERCHES du moment** ; « un béret avec
  750 recherches par mois, plus jamais ». Fait :
  - `pipeline/popularite.py` : signaux « articles Wikipédia fr les plus lus » (hier + mois dernier) en plus de Google
    Tendances ; chaque idée mesurée par le CODE (lectures de son article Wikipédia fr sur 30 j ; filet : suggestions
    de la recherche YouTube). Sous `seuil_vues_30j` (20 000) → écartée, veilleur relancé (2 fois) avec la raison ;
    dernier recours : la plus lue des idées entre plancher (8 000) et seuil ; sous le plancher, jamais. Source muette =
    on ne bloque pas. Sujet réécrit par le programmateur remesuré. Programmateur : voit les lectures de chaque idée.
    Veilleurs court et long : « PRIORITÉ N° 1 : partir des top recherches ». Config `popularite` (config.yaml).
  - Outil `popularite` (calibrage sur nos sujets passés + repères) → data/popularite_calibrage.json. **Seuils à caler.**
  - Audit (sous-agent) : 1 critique (sujet à article « large » compté à 0 → refusé à tort) + 5 importants, corrigés.
  - 2e longue (12 h 46, Concorde) en ÉCHEC : « chapitre 2 vide » (rédacteur lite). Ajout d'un 3e essai cadré du rédacteur.
    Concorde non publié → sujet de nouveau libre. 3e lancement `longue forcer` avec le nouveau code.
  - Tests : test-longue OK, test_doublons OK (stub mis à jour), test_algorithme OK.
- 01/12 (13 h 25) : calibrage réel (data/popularite_calibrage.json, lectures Wikipédia fr/30 j) : Napoléon 74 k,
  Louis XIV 53 k, tour Eiffel 29 k, Titanic 22 k, Notre-Dame 20 k, Concorde 16 k, Versailles 11 k, tunnel sous la
  Manche 8 k, TGV 8 k, Malpasset 6,7 k, CM 98 5,2 k, béret 1,4 k (« béret basque » mal relié), Chicago Pile-1 0,3 k.
  → seuil 20 000 trop haut (aurait refusé le tunnel, notre meilleur Short) : **seuil 5 000, plancher 3 000**. Limite
  connue : Wikipédia écarte sûrement la niche mais classe mal « connu » vs « très connu » ; erreurs de rattachement
  (« Jeanne d'Arc » → « Jeanne »). À affiner au bilan du lundi avec nos vrais chiffres. Le 3e lancement de la longue
  (12 h 14 UTC) tourne encore avec l'ancien seuil 20 000.
- 01/12 (13 h 16) : réveil ACTIF : cronjob « Réveil Faits Cachés » sur cron-job.org (compte d'Anthony, toutes les 15 min,
  POST dispatch de reveil.yml, jeton GitHub « reveil » Actions lecture/écriture sur pilote-youtube seul, expire le
  30/11/2027 → à renouveler avant). Tests OK (runs du 01/12 13 h 14 et 13 h 15).
- 01/12/2026 : **YouTube devient le juge prioritaire de la popularité** (Anthony : « c'est YouTube notre priorité »).
  Pour chaque idée, le code mesure les vues médianes des 10 vidéos françaises les plus pertinentes sur le sujet
  (API YouTube, 101 unités, 10 mesures max par passage). YouTube décide dès qu'il a mesuré (seuil provisoire 100 000
  vues médianes, plancher 30 000) ; Wikipédia ne tranche que si YouTube est muet. Tri des idées par score YouTube.
  Outil `popularite` : calibre aussi la médiane YouTube sur 12 repères → ajuster les seuils dans config.yaml.
- 01/12/2026 : calibrage YouTube (vues médianes FR) : Titanic 423 k, Concorde 335 k, Napoléon 256 k, TGV 132 k,
  Tunnel Manche 123 k, **Béret 118 k**, Malpasset 114 k, Viaduc Millau 44 k, **Tour Eiffel 44 k**, Canal du Midi 40 k,
  Chicago Pile-1 35 k, Minitel 31 k. Les vues des vidéos seules trompent (béret = tutos de mode ; vidIQ : béret
  < 750 recherches/mois, tour Eiffel 47 000/mois en France). Décision : YouTube juge d'abord, Wikipédia garde-fou
  (YouTube ok + article très peu lu → faible ; Wikipédia ok → ok). On enregistre aussi la 3e vidéo la plus vue
  (`youtube_3e`) pour recalibrer demain 9 h (quota YouTube neuf). Le vrai volume de recherche YouTube = vidIQ,
  accessible à Claude seulement (pas au robot GitHub).
- 01/12/2026 : 3e longue réussie : « Titanic : la terrible faille qu'on vous a cachée » (xesjxtFBEyA), sortie 17 h 30. Béret (eihfCo8rTe8) passé en privé (statut reserve).
- 01/12/2026 : Anthony : « ne pas refaire, faire dès la 1re vidéo une vidéo qui suit la tendance et les recherches YouTube ». Directive 6 de CLAUDE.md réécrite : pas de vidéo refaite (béret → Titanic = exception).
- 01/12/2026 : Anthony : « le 1er sujet doit être le bon dès le début, avec les top tendances et vues YouTube ; on
  parle en MILLIONS ». Critère YouTube = 3e vidéo française la plus vue sur le sujet ≥ 1 000 000 vues (faible dès
  500 000, sinon refusé ; YouTube « non » jamais racheté par Wikipédia). Veilleurs prévenus. Seuils à vérifier
  demain 9 h 35 (outil popularite, quota YouTube neuf) avant la longue de jeudi.
- 01/12 (15 h 50) : 1er Short lancé par le réveil (15 h 30 pile) → échec « trop peu d'images (3) » : Cloudflare épuisé par
  les 3 fabrications de longues du matin (béret, échec, Titanic) et AUCUNE clé Pexels (secret absent ; Pexels a suspendu
  la délivrance de nouvelles clés API, vérifié le 01/12). Correction : en stock, Pixabay images en dernier recours
  (medias.chercher). Short relancé à la main. Leçon : refaire une longue le même jour vide le quota d'images du Short.
- 01/12 (16 h 30) : modèle de réponse validé par Anthony le 30/11 ajouté au prompt `repondeur` comme exemple de ton
  (« Respect pour ton service 🫡 C'est vrai que rien ne remplace une traversée en mer. ») : 1 à 2 phrases, tutoiement,
  emoji seulement s'il reprend celui du spectateur, aucune question ni relance.

## 01/12/2026 (17 h 45) — Étude des vidéos « monétisé en X jours » ; anti « contenu IA de masse » ; cap des sujets figé
- Étude (99 vidéos EN/FR sur la monétisation rapide, 7 transcriptions) : 32 des 34 vidéos « promesse » vendent une
  formation ou des liens affiliés ; « en X jours » = chaînes triées sur le volet ; le seul test transparent (30 jours) :
  103 abonnés, 94 $. YouTube : politique « contenu non authentique » (13/07/2026), 16 chaînes IA fermées en janvier 2026,
  seuils doublés au 01/02/2027 (palier 1 inchangé). Verdict Claude : la chaîne peut grossir et viser le palier 1, en
  mois et pas en jours, à condition de ne pas ressembler à du contenu IA de masse.
- Anthony : « mets tout en place » + « sujets très, très communs au début, on évite les niches, on garde ce rythme pour
  pas se faire striker ». Fait :
  - Plans hors sujet : prompt `controle_medias` durci (lien évident avec la phrase ou le sujet, sinon « aucun » ; exemple
    réel du crash test : grains de café, champ de blé, bureau moderne sur le tunnel sous la Manche). `documentaliste` :
    requêtes et « secours » toujours liés au sujet, nouveau champ `ancre` (sujet en mots d'archive). Code (`longue.py`) :
    un plan refusé n'est plus remplacé par un plan de stock générique NON contrôlé, mais par une archive du sujet
    (Wikimedia, `ancre`), sinon une reconstitution IA (contrôle image), sinon la reprise d'un plan validé du chapitre.
  - Titres : promesse tenue (community managers court et long). Contrôle monétisation : un « mot de promesse » (caché,
    secret, jamais révélé, interdit, la vérité sur…) détecté par le code (`mot_de_promesse`, nom de la chaîne exclu) doit
    être prouvé par une phrase de la voix off (`preuve_promesse`), sinon titre corrigé obligatoire, sinon alerte Telegram.
    Rédacteur + vérificateur : une théorie débattue est une hypothèse (jamais « prouvé sans la moindre ambiguïté »).
  - Cap des sujets figé jusqu'au bilan du 14/12 (`config.yaml → gel_sujets`, directive 7 de CLAUDE.md) : le code refuse
    toute règle automatique sur le choix des sujets (`regle_de_sujet`), le bilan garde sujets_porteurs / a_eviter ;
    strategie.json aligné (les « sujets porteurs » du stratège parlaient de mystères scientifiques et d'expériences de
    pensée, contraires au cap). Rythme inchangé.
  - Expérience `qualite_longues` (depuis la longue du 03/12) ; directive 8 de CLAUDE.md.
- Titanic (xesjxtFBEyA, en ligne) : titre laissé tel quel (la vidéo défend vraiment cette thèse ; le contrôle l'avait noté
  9/10). La nouvelle règle s'applique dès la longue de jeudi 03/12.
- À faire 14/12 (bilan) : juger le cap des sujets et `qualite_longues`, proposer à Anthony de prolonger ou d'ajuster.

- 01/12/2026 (21 h 20) — 1re vidéo longue : le jour J a eu 3 fabrications (béret eihfCo8rTe8 → privé ; 1 échec « chapitre 2 vide » ; Titanic OK). Longue en ligne : « Titanic : la terrible faille qu'on vous a cachée » (xesjxtFBEyA), recit_documentaire / Histoires vraies, 515 s, publiée 17 h 30. Fabrication (run 46644120895, 1207 s) : étapes 1 à 12 = 3,4 / 12,5 / 50,1 / 2,7 / 217,5 / 102,5 / 5,8 / 796,5 / 3,3 / 2,1 / 1,6 / 8,7 s (l'étape 8, images/montage, pèse 66 %).
  Gemini : gemini-3.5-flash-lite ×34 + TTS ×4 (rédacteur ×14, documentaliste ×3, contrôle_médias ×3 …) ; modèles 3-flash-preview, 3.5/3.6/3.7/3.8-flash déjà épuisés au départ. Cloudflare : quota images et transcription atteints (calage proportionnel, 9 plans en secours, 2 fonds de miniature manquants, traducteur sauté).
  Short du jour : Titanic (TFE2NvNemMU) publié 17 h 30 UTC après un 1er échec (images). Chaîne à 21 h 10 : 13 abonnés, 4 486 vues. Vues de la longue : illisibles (YouTube bloque la lecture de page) ; rien à juger avant 72 h. Piège : 3 fabrications le même jour vident Cloudflare et Gemini → pas de nouvelle longue forcée le jour J.
- 01/12/2026 (22 h 15) : YouTube bloque la lecture des pages web (anti-bot) → l'outil `verif-youtube` donne maintenant les chiffres PAR VIDÉO (API officielle : vues, likes, commentaires, visibilité, âge) dans data/verif_youtube.json (`videos`). Première lecture : longue Titanic (xesjxtFBEyA) 2 vues, 0 like, 1 commentaire ; Short Titanic (TFE2NvNemMU) 5 vues, 1 like ; chaîne 13 abonnés, 4 486 vues. Trop tôt pour juger (< 72 h).
- 01/12/2026 (22 h 40) : Anthony : « on garde les processus tels quels » → AUCUN palier de réaction avant 72 h (pas d'action à 24 h). Le Relanceur reste inchangé (longue qui décolle mal : nouveau titre + miniature B entre 72 h et 120 h). Titanic (xesjxtFBEyA) : prochain point le 04/12 avec `verif-youtube` (chiffres par vidéo). Rappel : ne pas lire les pages YouTube (anti-bot), passer par `verif-youtube`.

- 01/12/2026 (22 h) — Suite de l'Expert algorithme : deux tâches Claude programmées pour le mercredi 02/12 (jour d'essai) :
  « Expert algorithme : 1re analyse + heures réelles » à 10 h 47, et « Secours » à 17 h 13 (s'arrête seule si tout est fait).
  Contenu : (a) Statisticien/analyste/relanceur/business en vues engagées + estimatedMinutesWatched ; (b) 1re analyse réelle
  de l'outil `algorithme`. Ne pas les refaire à la main : vérifier d'abord ici qu'elles n'ont pas déjà été faites.
- 02/12/2026 : calibrage « 3e vidéo FR ≥ 1 M » : trop bruité (la recherche YouTube ramène des vidéos hors sujet) :
  Titanic 39,9 M ok, Tour Eiffel 0,26 M « non », Tunnel Manche 0,33 M « non », Béret 35 M « ok » (!). Correction : un
  article Wikipédia très lu (≥ seuil) sauve un sujet jugé faible/non par YouTube ; béret et Chicago Pile-1 restent
  refusés/faibles (Wikipédia bas). Pour du vrai volume de recherche : vidIQ (Claude seulement). À recalibrer.
- 02/12/2026 : Anthony : « avoir l'analyse vidIQ AVANT la production pour savoir quoi faire ». Tâche Claude
  mar/jeu/sam 8 h 20 (avant la fabrication de 9 h 13) : vidIQ (pays FR) → `data/vidiq_sujets.json` (date + liste
  {sujet, volume_mensuel_fr}) commité avant 9 h. Le pilote le lit : signal « recherches_youtube_france_vidiq » pour les
  veilleurs, et `popularite.vidiq_volume` TRANCHE le verdict (≥ 20 000/mois ok, ≥ 5 000 faible, sinon non) ; fichier
  absent ou vieux de plus de 4 jours = ancien système (YouTube + Wikipédia). Seuils `vidiq_ok` / `vidiq_faible` dans
  popularite.DEFAUT.

- 02/12/2026 (11 h) — **Heures réelles et vues engagées** (tâche programmée « Expert algorithme : 1re analyse + heures réelles »).
  Piège corrigé : depuis le 24/08/2026 les vues publiques comptent dès la 1re image, mais durée moyenne, % regardé, abonnés
  et YPP sont en vues engagées → `heures = vues × durée moyenne` SURESTIMAIT et « abonnés/1 000 vues » SOUS-ESTIMAIT.
  - `youtube.retention()` demande `engagedViews` + `estimatedMinutesWatched` (3 variantes ; repli seulement sur HTTP 400),
    stocke `vues_engagees` et `minutes_regardees` (jamais de valeur inventée, `ligne_retention()`).
  - `statisticien.py` : heures = minutes / 60 ; abonnés/1 000 sur vues engagées ; « vues publiques » gardées ; UNE base par
    tableau (si une vidéo n'a pas ses vues engagées, toutes retombent sur les vues publiques → avant/après jamais mélangés).
    Même correction dans l'Analyste (`orchestre._analyste_formats`), l'Autopsie (tri), `_ligne_video`, et vues Shorts 90 j du
    bilan en `engagedViews` (clés `vues_shorts_90j_base` / `_publiques`, affichées par le business manager).
  - Inchangés volontairement : Relanceur (vues publiques des deux côtés ; Analytics a 1-2 j de retard, Anthony 01/12 : « inchangé »),
    `business.py` (heures longues déjà en `estimatedMinutesWatched`), `mock.py` (rétention vide en simulation, test dédié).
  - Pas d'expérience `heures_reelles` : correction de mesure, les deux groupes sont recalculés pareil (note dans config.yaml).
  - Prompts `analyste` et `statisticien` + BILAN_CLAUDE.md mis à jour. Nouveau test `tests/test_heures.py` (17 contrôles).
  - 2 audits (sous-agent, lecture seule) : 1er = 2 bugs mineurs (repli sur toute erreur HTTP, `null` devenu 0) corrigés + ancien
    `vues_engagees` écrasé à chaque relevé + `algorithme.py` (`eng or vues`) ; 2e = 0 problème. Simulations OK (test, test-longue,
    bilan), `data/` inchangé. Les relevés actuels n'ont pas encore `minutes_regardees` : « heures » apparaît au prochain relevé.

- 02/12/2026 (12 h) — **1re analyse réelle de l'Expert algorithme** (outil `algorithme`, run 46858464941, portée `api_desactivee`).
  Diagnostic : toutes les vidéos ont moins de 72 h (la plus ancienne, le Short Tunnel, 68,6 h) → l'algorithme débute ses tests,
  aucune conclusion ; le vrai blocage est l'absence d'impressions et de taux de clic (API YouTube Reporting désactivée).
  Chiffres réels : Tunnel = 960 vues publiques, 418 engagées (43,5 %), 3,82 h RÉELLES (l'ancien calcul donnait 7,73 h : ×2),
  96,1 % des vues venues du fil Shorts ; public 28 j : 99,4 % de non-abonnés, 80,7 % France, 28,4 % de 65 ans et plus.
  Sortie brute : 3 consignes (community_manager 1, veilleur 1, community_manager_long 1), 1 risque grave, 1 expérience, 2 demandes.
  **Contrôle par Claude** : 2 consignes retirées de analyse.json, la 3e gardée (traces dans `corrections_claude`) :
  - veilleur « viser le public d'histoire » : contraire au cap des sujets figé (directive 7), public lu sur < 72 h ;
  - community_manager_long « retitrer Titanic » + risque « moule 79 % » + expérience : la paire Short bande-annonce / longue
    est voulue (exception d'Anthony) ; le retitrage appartient au Relanceur (72-120 h, inchangé) ;
  - gardée : community_manager Shorts (titre 25-50 caractères, mot-clé dans les 3 premiers mots), principe officiel
    `metadonnees_shorts` ; demande « vidéo associée Titanic » non retenue (gain non prouvé) ; demande Reporting = lien du code.
  Corrigé à la source : `titres_semblables()` exclut les paires bande-annonce/satellite ↔ longue (`paires_voulues`) ;
  `_nettoyer()` supprime toute consigne de choix des sujets pendant le gel ; prompt `expert_algorithme` (gel, paires voulues,
  pas de consigne conditionnelle sur une vidéo précise, public lu sur < 72 h = indicatif) ; savoir `nouvelle_chaine_un_public`
  aligné sur le cap (plus de « faits méconnus »). Tests : `test_algorithme` 18 contrôles, `test_heures` 17.
  **Reste à faire par Anthony (1 min)** : activer « YouTube Reporting API » : https://console.cloud.google.com/apis/library/youtubereporting.googleapis.com?project=pilote-youtube-516212
  (compte Google de la chaîne, « Activer », gratuit). Ensuite les rapports arrivent sous ~48 h (état « en_attente » = normal).

- 02/12/2026 (19 h 40) — Anthony s'inquiète : longue Titanic « 2 vues dont les siennes », Short du jour « 1 vue, la sienne ». Relevé `verif-youtube` (19 h 36) : longue Titanic xesjxtFBEyA = 2 vues à 26 h ; Short Titanic TFE2NvNemMU = 9 vues à 25 h ; Short du 02/12 (pgJk-6DlQBM) = 0 vue à 12 h ; chaîne 13 abonnés, 4 503 vues (+17 en 21 h). Tendance des Shorts récents : Tunnel 1 153 → Malpasset 41 → Titanic 9 → 0. Toutes < 72 h : pas de réaction (directive du 01/12), prochain point le 04/12 avec `verif-youtube`. À regarder au 04/12 : « Vu vs balayé » et impressions (API Reporting encore à activer par Anthony).

- 02/12/2026 (21 h) — **API YouTube Reporting activée par Anthony** (« fait ») : la relance de 20 h 00 UTC donne `portee = en_attente`,
  tâches `channel_reach_basic_a1` et `channel_reach_combined_a1` créées ; premiers fichiers (impressions, taux de clic) sous ~48 h,
  soit vers le 04/12. (Les 2 relances faites par d'autres sessions à 19 h 41 et 19 h 52 UTC voyaient encore l'API désactivée.)
  2e analyse de l'Expert, contrôlée : 4 consignes en sortie, 3 gardées (`corrections_claude` dans analyse.json) :
  community_manager Shorts (titre 25-50 caractères, corrigé : l'Expert avait écrit 45), community_manager_long (nom du fait en
  tête de titre et de description, principe `recherche`), scénariste Shorts (accroche dès l'image 0, ramenée à une hypothèse,
  priorité 3, seuil inventé « 60 % » retiré). Retirées : miniaturiste « 3 mots » (aucun chiffre, contredit « 2 à 4 mots ») et les
  2 demandes à Anthony (API déjà activée ; lien Titanic non fondé). Corrigé à la source : `filtrer_demandes()` (plus de demande
  d'activer l'API une fois la portée hors `api_desactivee`) ; prompt `expert_algorithme` (chaque consigne cite un id de principe
  ou des chiffres, aucun seuil inventé, ne contredit pas les prompts des agents, 1 vidéo = hypothèse priorité 3 au plus).
  À regarder au 04/12 : impressions et taux de clic de la longue Titanic (titre/miniature ou contenu ?), 1er point des Shorts > 72 h.

- 02/12/2026 (22 h) — **Décisions d'Anthony : Shorts à ~40 s dès le Short du 03/12 (18 h 30) ; un Short se juge dès 24 h (longues : 72 h).**
  Preuve : les 3 Shorts de 60 s et plus (Malpasset 77 s = 41 vues à 49 h, teaser Titanic 75 s = 9 à 26 h, satellite du 02/12 60 s) contre
  1 153 vues pour le Tunnel (36 s). **Correction d'une erreur de mesure** : le « 0 vue » du satellite du 02/12 datait d'environ 1 h (`details()`
  arrondissait l'âge à 12 h minimum) ; à 2 h 24 il avait déjà 34 vues → seuls 2 Shorts longs (41 et 9) sont des preuves, 1 est en cours. D'où
  l'expérience `shorts_duree` (court contre 1 min et plus, `seuil_apres` 6) : c'est elle qui tranchera, pas 3 Shorts.
  Appliqué : `config.yaml` → `format` (8-10 phrases, 35-45 s), `statistiques.age_min_heures_short: 24` ; prompts (scénariste, veilleur,
  programmateur_satellite, autopsie, stratège, statisticien, analyste, expert) ; `data/lecons.json` (règle de durée = décision d'Anthony) ;
  `data/strategie.json` (consigne « 60 à 75 s » périmée remplacée) ; séries « en 1 minute » renommées « en 40 secondes » (jamais utilisées).
  **Audit lecture seule (directive 2), 7 problèmes réels corrigés** : (1) consigne « 60 à 75 s » encore active dans strategie.json ;
  (2) séries/description « 1 minute » ; (3) retard d'Analytics (1 à 2 jours) : un Short de 24 h sans chiffres valait 0 abonné et devenait le
  « moins bon Short » → `statisticien.sans_releve()` : ni jugé (autopsie) ni compté (expériences) tant que YouTube n'a rien rendu ;
  (4) aucun contrôle ne bloquait un Short TROP long → `orchestre._raccourcir()` (retire les phrases les plus longues du milieu, garde
  l'accroche, la chute et l'appel) ; (5) garde `regle_duree_short()` (« durer », « 1 min », « 60 à 75 s » passaient ; une règle sur les
  longues était bloquée à tort) ; (7) `algorithme.py` : abonnés/1 000 vues sur vues engagées SEULEMENT (plus de base mélangée) ;
  (8) `age_min_h()` relisait config.yaml 100 fois → mise en cache. Tests : `test_heures` 35 contrôles ; simulations Short, longue, bilan OK.
  `verif-youtube` : âge réel en heures, plus `synthetique`, `pour_enfants`, `envoi`, `rejet`, `duree_s` par vidéo (pour vérifier ce que YouTube voit).

- 02/12/2026 (22 h) — **Pourquoi « 0 vue » ? Analyse demandée par Anthony** (relevé `verif-youtube` 21 h 48 Paris, âge RÉEL, statuts YouTube ajoutés au relevé).
  Chaîne : 15 abonnés, 4 514 vues. Vues par vidéo : Tunnel (36 s, 29/11) 1 153 · Malpasset (77 s, 30/11) 41 à 51 h · longue Titanic (516 s) 2 à 28 h ·
  teaser Titanic (76 s) 9 à 27 h · satellite Titanic « clé oubliée » (61 s, 02/12) **56 vues et 5 « j'aime » à 3 h 20** (le « 0 vue » du relevé de
  19 h 36 était un défaut de mesure : âge arrondi à 12 h alors que la vidéo avait ~1 h, corrigé dans `details()`).
  Conclusions (hypothèses classées par force de preuve) :
  1. **Ce n'est pas l'envoi par robot / par Claude** (prouvé autant que possible) : tous les Shorts partent par la même route (API, public, immédiat).
     5 des 11 vidéos ont fait 304 à 1 748 vues par cette route ; le satellite du 02/12 démarre bien. Statuts vus par YouTube pour les 11 :
     `visibilite` public (sauf le béret, mis en réserve volontairement), `envoi` processed, `rejet` vide, `pour_enfants` false : aucun bridage technique.
  2. **Ce n'est pas un bridage de la chaîne** : l'écart 9 → 1 748 sur la même chaîne vient du mécanisme normal « lot d'essai puis réaction du public »
     (96 % des vues du Tunnel viennent du fil Shorts) : chaque Short reçoit un petit lot de spectateurs ; si le début est regardé jusqu'au bout et
     rejoué, YouTube élargit, sinon il s'arrête (9, 41). Donc le levier = ce que les premiers spectateurs font de la vidéo.
  3. **Pas lié aux sujets** : Titanic fait 2, 9 et 56 vues selon la vidéo, Malpasset 41, le Tunnel 1 153. Sujets inchangés (cap figé, Anthony).
  4. **Pistes à tester (non prouvées, 2 cas contre 1 en cours)** : durée (60 s et plus : 41, 9, puis 56 à 3 h contre 1 153 à 36 s) → test ~40 s dès le
     03/12, tranché par l'expérience `shorts_duree` (6 Shorts) ; accroche et rythme des 3 premières secondes (rétention : Tunnel 80,8 % regardé, durée
     moyenne 29 s sur 37 s ; Malpasset/teaser : Analytics n'a encore rien rendu).
  5. **Longue Titanic (2 vues à 28 h)** : quasi aucune diffusion, mais on ne sait pas si c'est l'absence d'impressions (nouvelle chaîne, 15 abonnés,
     notifications rares) ou un faible taux de clic : impressions et taux de clic = API Reporting (premiers fichiers vers le 04/12) ou chiffre lu
     par Anthony dans Studio (Titanic → Analytics → Couverture : impressions et taux de clic). Rien à conclure avant.
  6. À vérifier (non bloquant) : `containsSyntheticMedia` est envoyé à True à l'envoi (`televerser`) mais YouTube renvoie `null` pour les 11 vidéos
     en lecture → on ne peut pas confirmer que l'étiquette « contenu synthétique » est bien posée ; la déclaration IA de la description reste en place.
  Plan : (a) Short du 03/12 18 h 30 = 1er Short « ~40 s » avec `_raccourcir` (contrôle de longueur) ; (b) analyse détaillée de chaque vidéo à 24 h
  (tâche programmée proposée à Anthony, en attente de son accord : une analyse chaque soir à 19 h 40, corrections, journal) ; (c) 04/12 : 1er point
  sur les Shorts > 24 h et sur les impressions de la longue (API Reporting).

- 03/12/2026 (8 h 30) — Analyse vidIQ avant production : **crédits vidIQ épuisés (0/150, retour le 13/12 vers 18 h)**.
  data/vidiq_sujets.json : 2 volumes mesurés (Seconde Guerre mondiale 47 476, Préhistoire 12 625 ; `countryVolume` FR) ;
  9 autres sujets très connus à `null` (choisis par Claude, non mesurés : le code les juge par YouTube + Wikipédia).
  « tendance: stable » par défaut (mode rising sans données). Jusqu'au 13/12, pas de nouvelle mesure vidIQ possible.

- 03/12/2026 (19 h 15) — **Premier commentaire en retard** (signalé par Anthony). Cause : une vidéo programmée gardait son
  commentaire en attente jusqu'au prochain lancement d'une production (Short de 18 h 30 → vers 20 h 47). De plus un envoi
  refusé était perdu. Corrigé : workflow `premier_commentaire.yml` (commande `main.py premier-commentaire`) lancé par
  `reveil.yml` à 17 h 45, 18 h 45 et 19 h 15 ; refus = retenté pendant 48 h puis alerte Telegram. Pas d'épinglage.

## 03/12/2026 (19 h 50) — Revue des tâches programmées Claude + bilan 72 h du Short du 30/11
- Anthony : vérifier doublons, tâches inutiles, précision → « ok pour tout, au boulot ». Aucun doublon.
- **Analyse vidIQ : le mardi seulement** (8 h 20), 5 recherches au plus (gratuit = 150 crédits/mois). 0 crédit jusqu'au
  13/12 vers 18 h → 1re analyse utile le 15/12. Fichier du 03/12 valable jusqu'au 07/12, puis YouTube + Wikipédia.
- **BILAN_CLAUDE.md = procédure unique** du bilan du lundi ET du rattrapage (l'ancienne consigne du lundi jugeait tout
  à 72 h et ignorait des décisions récentes). Ajouts : bilan.yml bien parti, commentaires et premier commentaire,
  Expert algorithme, expériences, critiques des spectateurs, gel jusqu'au 14/12, clé cron-job.org.
- Rattrapage du bilan remis sur lun/mar/mer 14 h 37 comme prévu par la directive 4 (il n'était plus que le mardi).
- Les tâches liées au dépôt préviennent Anthony si l'accès est refusé (refusé 2 fois le 03/12 vers 19 h).
- Rappel créé : 15/11/2027, renouveler la clé « reveil » de cron-job.org. Les 16 tâches terminées sont conservées.
- **Bilan 72 h Malpasset** (la tâche prévue le 03/12 à 19 h n'est jamais partie : conversation d'origine disparue) :
  41 vues à 73 h, 16 vues engagées, 63,8 % regardé (49 s sur 77), 0 abonné, 4 « j'aime ». Repère Tunnel (37 s) :
  1 162 vues à 101 h, 520 engagées, 76,3 % regardé, ~11 abonnés. Engagement relevé à 14 h 34, vues à 19 h 43.
  Pas de nouvelle règle (1 vidéo) : `shorts_duree` tranchera. Réponses aux commentaires depuis la nouvelle consigne :
  1 seule (Titanic, 02/12), courte et naturelle.
- Chaîne à 19 h 43 : 14 abonnés, 4 609 vues.
- À traiter au bilan du 07/12 : spectateur critique la longue Titanic (voix qui change, noms mal prononcés, images sans
  rapport, opérateur radio salarié de Marconi et non de la White Star).
- En attente d'Anthony : point du 04/12 (impressions Titanic, Shorts de 24 h) non programmé (création refusée par le
  contrôle d'autorisations) ; analyse quotidienne à 19 h 40 proposée le 02/12, jamais créée.

---

# Entrées du journal du 06/12 au 12/12/2026 (déplacées mot pour mot depuis JOURNAL.md le 15/12/2026)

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
