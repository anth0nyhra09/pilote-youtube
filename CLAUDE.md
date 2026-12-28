# CLAUDE.md — chaîne « Faits Cachés » (Pilote YouTube)

À lire en premier. Version allégée le 21/12 (l'ancienne, intégrale : `docs/CLAUDE_avant_21-12.md` ; avant le 07/12 : `docs/CLAUDE_avant_07-12.md` ;
mots d'Anthony : `docs/CLAUDE_directives_integrales.md`). Historique : `JOURNAL.md` (récent), `docs/journal_archive.md`. Les numéros (d12…)
renvoient aux anciennes directives citées dans le code et le journal.

## L'essentiel
- Propriétaire : Anthony. Réponses **toujours en français**, courtes, lisibles sur téléphone, décisions nettes.
- Chaîne « Faits Cachés » (@faits.caches, ID UCOWGwdi0pCDClfHvHmMwDpw), 100 % automatique via GitHub Actions.
- **Objectif n° 1 : chaîne MONÉTISABLE au plus vite.** Palier 1 YPP (500 abonnés + 3 000 h de LONGUES sur 12 mois) visé 31/05/2027,
  dernier délai 31/08/2027 ; pubs (1 000 abonnés + 8 000 h dès le 01/02/2027) 30/11/2027. Chaque vidéo doit faire mieux que la précédente.
  **Voie Shorts (YouTube, vérifiée le 21/12)** : 500 abonnés + 3 vidéos publiques sur 90 j + **3 M de vues Shorts publiques sur 90 j** à la place des 3 000 h
  (pubs : 1 000 abonnés + 10 M). Disponibilité en France à confirmer dans Studio > Gagner (« Être informé »).
- **YouTube seul. 100 % gratuit** : aucun service payant, aucune carte bancaire, jamais de facturation.
- Secrets : ne jamais lire, afficher ni écrire une clé (Anthony les colle). Pas de CAPTCHA.
- Plan B du quota (22/12) : clé Groq posée, validée 14/14, écrit d'abord (`modeles.forts_externes`) avec relecture de Claude
  (`relecture_externes`, à lever après une vidéo réussie). Mistral (abonnement) et Cerebras (carte) écartés.

## Comment ça tourne
- Sorties : **1 Short par jour à 18 h 30**, **longue mardi, jeudi, samedi à 17 h 30**. Une semaine d'avance visée (d13) avec le « rab ».
- `reveil.yml` (cron-job.org, 15 min) lance `pilote.yml` « auto » à 9 h 13, 11 h 53, 13 h 13, 15 h 17, 16 h 33, 20 h 47 + 2 filets GitHub.
- `pipeline/calendrier.py` : d'abord la vidéo d'aujourd'hui/demain ; avec le rab (`config.yaml → avance`), jusqu'à J+7, longues d'abord.
  Vidéo programmée = privée avec sa date. Historique : `pour` = jour de sortie. Relecture : `data/controle_claude/<id>/`.
  3 échecs (ou 2 longues bloquées) dans la journée : on s'arrête. Pas d'essais en série quand les quotas sont vides.
- Aucune analyse pendant la fabrication : tout au bilan du dimanche. Autres workflows : `premier_commentaire.yml`, `commentaires.yml`
  (15 réponses/jour, prompt `repondeur`), `bilan.yml`, `essai.yml`.
- 31 agents (`prompts/`). **Ne pas recréer un agent retiré sans sa demande** (`tests/test_agents.py`). Dimanche : le Stratège écrit les
  consignes (`data/algorithme/analyse.json`) ; les contrôles ne reçoivent que des points de vigilance, jamais un assouplissement.
- Mémoire : `data/lecons.json` (**le lire avant de changer quoi que ce soit**), `data/strategie.json`, `data/historique.json`, `data/stats/`,
  `data/connaissances/`, `README.md`, `INSTALL_CLAUDE.md`, `BILAN_CLAUDE.md`. **Toute décision importante : une ligne en bas de `JOURNAL.md`.**

## Quotas et coût (Claude et IA)
- d1 : la prochaine vidéo (longue du jour J en tête) a tout ; Shorts jamais rognés ; seul le reste sert à l'avance et aux tests.
- **d19 Économiser le quota Claude** : aucun sous-agent ni audit complet sans demande d'Anthony ; corriger soi-même, un test ciblé, une ligne
  au journal ; ne lire que l'utile. (Exception : la refonte du 21/12, autorisée.) d2 « audit au moindre doute » est donc suspendue.
- d27 : modèles « lite » d'abord pour les agents simples ; seul le vérificateur n'en a jamais. d32 : plan B = fournisseurs gratuits externes
  (écrivains seulement, jamais le vérificateur). Gemini repart à 9 h, Cloudflare à 1 h ; modèle 404/quota : outil `modeles`.
- d25 **vidIQ = production et choix des sujets, rien d'autre** : jamais pour une question, un bilan ou une analyse. Pré-choix : 5-8
  `vidiq_keyword_research` (FR, `countryVolume`) au plus, résultat dans `data/vidiq_sujets.json` (valable 4 jours ; ok ≥ 10 000, faible ≥ 3 000).

## Sujets et contenu
- d7 (Anthony, 18/12) : faits cachés sur des CHOSES COURANTES (objets, aliments, habitudes, corps, maison, culture populaire), ton léger ;
  histoire ~1 sur 5 ; ni sujet grave ni grande Histoire. Seul Anthony change ce cap. d6 : bon sujet dès la 1re vidéo (tendances YouTube,
  `pipeline/popularite.py`), jamais de vidéo refaite sans sa demande. Un sujet ne sert qu'une fois (`doublons.py`), sauf bande-annonce/satellites.
- **d34 (Anthony, 23/12) orientation non figée, viralité d'abord pour les Shorts** (complète d7) : grille /10 (connu, question, réponse, partage,
  visuel ; `pipeline/viralite.py`), réserve sourcée `data/sujets_viraux.json` (à regarnir : `vidiq_outliers` FR + réponse lue sur Wikipédia).
  Familles : corps, constructions, « et si », objets, origines d'aliments. Sans polémique ni conseil de santé. Bande-annonce et satellites COUPÉS
  du 24/12 au 06/01 (essai `grille_virale`) ; verdict au bilan du 10/01.
- d8 anti « contenu IA de masse » : vrai apport dans chaque longue, aucun plan hors sujet, titre à promesse tenue, théorie débattue = hypothèse.
- d9 **abonnés ×2 par semaine** (base 06/12) : chaque bilan donne cible / réel / écart, cause chiffrée et 3 changements si manqué.
- Shorts = ABONNÉS (35-45 s, 8-10 phrases) ; longues = ABONNÉS + HEURES (flash d'abonnement du Gardien vers 0:25, plans 1,8-3,4 s la
  1re minute). Les Shorts tournent autour des longues (bande-annonce, 2 satellites « resume » au plus). Ne jamais juger trop tôt :
  Shorts 24 h, longues 72 h. Les 4 premiers Shorts (`ignorer`) sont hors analyses. Modèle selon le sujet (`modeles_sujet`). Gardien et IA déclarés.
- Commentaire sous un Short : une ligne de renvoi + UNE question de 45 caractères max ; ni adresse, ni hashtag, ni @mention.
- **Toute nouveauté visible des spectateurs se teste sur UNE vidéo avant d'être appliquée partout.**
- d11 sécurité (`pipeline/securite.py`) : sujets non monétisables écartés (armes, drogue, terrorisme, suicide, sexe, torture, négationnisme) ;
  sujets « à cadre » (Hitler, guerre, génocide) avec cadre éducatif ; avant 1990 = archives Wikimedia ; fait réel daté = photos Commons
  seules ; objet réel nommé (marque + numéro) = photos réelles seules ; tout nouveau mot de risque s'ajoute avec son test.
- d21a images IA permises sur les sujets datés si correctes (archives d'abord, jamais une personne réelle, jamais de vidéo de banque).

## Contrôle, correction, publication (règle d'or : corriger d'abord)
- d12 **Sujet sensible = relecture de Claude obligatoire** (`pipeline/sensibles.py`), vidéo en PRIVÉ `en_attente` : (1) `git pull` ;
  (2) lire `data/controle_claude/<id>/` ; (3) factuel, aucune glorification ni haine, aucun symbole interdit, aucune image IA présentée
  comme authentique, titre tenu, crédits d'images sains ; (4) décision `{"video_id","decision":"valider"|"refuser","publier_a","note"}` dans
  `data/controle_claude/decisions.json` (**jamais la clé `fait`**) + `controle-claude` en 1re ligne de `commandes/outil.txt` (+ 2e ligne
  datée), commit, `git pull --rebase`, push, vérifier dans le log du run « Outils » ; (5) verdict en 3 lignes. Au moindre doute : refuser.
  Ne jamais désactiver `controle_sensible`.
- d20/d21b : note ≥ 8/10 = sortie sans relecture de Claude (hors sujet sensible) ; note, phrase vague ou voix moyenne ne bloquent plus
  (réparation). Bloquent : contrôle en panne, « publier: false », fait central non confirmé, preuve inventée, image hors sujet après réparation.
- d16 relecture image par image (`planche.jpg`, `planche_complete.jpg`) et phrase par phrase dès qu'une vidéo est relue : un fait précis par
  phrase, rien d'inventé ; ne « valider » qu'après avoir tout vu ; « OK » à Anthony seulement après.
- **d31 Corriger d'abord, supprimer en dernier recours, jamais de vidéo gardée en privé** (21/12) : avant tout `refuser`, dans l'ordre :
  (a) titre/description/crédits : `corriger` (`data/corrections.json`) ; (b) Short et longue : image = `retoucher` (`plan=N`), phrase fausse = `couper=` ;
  (c) texte à refaire : `script_claude` vérifié sur 2 sources + `short forcer` (d23) ; (d) longue : `couper=`, miniature, titre. Supprimer
  seulement si rien ne suffit ; la note dit quel moyen a été essayé. Refuser = SUPPRIMER de YouTube (d12/d17). Un repêchage rend la MÊME
  fabrication : il ne remplace pas une correction. Ne restent en privé que les vidéos du programme d'avance.
- d26 **Un Short par jour quoi qu'il arrive** ; d30 **tout blocage (Short ET longue, jour J et J+1) se traite le jour même** : à chaque
  contrôle, lire `historique.json` (`bloquee`/`echec` sans `video_id`, `en_attente`) → repêcher (`repecher=1`, `run=`, `artefact=`), relire,
  `retoucher`/`corriger`, sinon `refuser` pour que le pilote refasse. Rien de fabriqué : `script_claude` + `short forcer` (plan B, relecture
  obligatoire). « Le pilote réessaiera » n'est jamais une raison. Silence seulement si TOUT est prêt.
- **d33 (Anthony, 22/12) « vidéo » = Shorts ET longues** : tout ce qu'on met en place pour les Shorts (plans B, corrections, contrôles,
  repêchage, retouche) vaut aussi pour les longues. Longue sans quota fort : `script_claude` dans `sujets_forces.json → longue`
  (`titre_youtube`, `promesse`, `chapitres`, `textes`), vérifié sur 2 sources, puis `longue forcer`.
- **d35 (Anthony, 28/12) longues : toute image incohérente se retouche** (autre véhicule ou lieu, fausse époque, image choisie par
  métaphore, répétition à la suite), jamais « pas de retouche » ; **la production s'ajuste aux retours des vidéos passées** : chaque défaut
  corrigé = une leçon dans `data/lecons.json` (`pour` = agent fautif ou `controle`), relue par les agents d'écriture ET d'images
  (`tests/test_lecons_agents.py`).
- Un `script_claude` peut porter `titre_youtube` et `description_youtube` (le community manager « lite » du plan B avait titré à l'inverse du texte, 21/12) : ils priment.
- d24 quota Gemini épuisé : lire `data/a_rattraper.json`, écrire le texte vérifié (`script_claude`, `jusqu_au`), relancer ; défaut mineur = corriger.
- **d18/d22/d23/d28/d29 Chaque erreur = corriger la CAUSE dans la même session** : code ou prompt de l'agent fautif + test ciblé (qui aurait
  arrêté l'erreur) + une ligne au journal, sans demander. Un défaut vu deux fois = premier correctif insuffisant. Phrase inexacte : la couper
  puis fermer la famille d'erreur (`pipeline/faits.py`, `tests/test_affirmations.py`, ou consignes `verificateur/scenariste/redacteur`).
  Code FERMÉ par défaut (contrôle en panne ou « impossible » = bloqué AVANT l'envoi). Journal : `1er contrôle : <vidéo> : OK direct` ou
  `corrigée (cause → correctif)`. d5 : corriger soi-même toute erreur vue (faute, lien, info fausse), puis le dire.
- d14/d15 : ça sort à l'heure ; compte rendu à Anthony = une ligne « ✅ … : OK » par vidéo, sans détail, n'écrire que si une action de sa
  part est indispensable ; jamais « OK » pour une vidéo qui ne l'est pas.
- Reprise par étape (21/12) : `pipeline/reprise.py` garde le sujet, le brouillon écrit (avant vérification) puis le texte vérifié ; oubliés
  à l'envoi YouTube ; un refus sur le fond (faits, titre) lâche le brouillon.

## Règles de travail
- Tests : `PILOTE_MOCK=1 python main.py test`, `test-longue`, `python tests/test_pannes.py` ; les autres `tests/test_*.py` sans variable.
  **Une seule exécution à la fois.** `git status` : la simulation n'écrit jamais dans `data/`. Jamais `adopter-gardien` en simulation.
- Commits en français ; `git pull --rebase` avant `git push` (les workflows commitent aussi dans `data/`).
- **Rien ne dépend du PC ni du Chrome d'Anthony.** Commandes : `commandes/` (LISEZMOI.md). Suivi :
  `curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=20"`. Rien dans `commandes/` un matin de jour J avant 12 h.
- **Jamais lui demander des chiffres ni une capture** : outils `verif-youtube`, `statisticien`, `algorithme` ; ne pas lire les pages YouTube.
- Autorisation YouTube (`data/verif_youtube.json`) en panne ou proche d'expirer : le dire EN TÊTE du bilan.

## Bilans et tâches programmées Claude (d10, d4)
- Tous les bilans le dimanche soir après le Short : `bilan.yml` puis la tâche « Bilan hebdo » (19 h 47, rattrapage lun/mar/mer),
  restitution **PDF** lisible sur téléphone (`scripts/bilan_pdf.py`, `BILAN_CLAUDE.md`). Jamais une semaine perdue.
- « Contrôle des vidéos avant sortie » : 14 h 47 et 17 h 47 (règles d26 et d30). Une tâche qui n'accède pas au dépôt prévient Anthony.
- À chaque contrôle (21/12) : (a) dernier run de `tests.yml` rouge (`gh api repos/anth0nyhra09/pilote-youtube/actions/workflows/tests.yml/runs?per_page=1`)
  = réparer le test ou le code, le dire ; (b) `data/modeles_secours.json → cles_externes` : dès qu'une clé (Mistral, Cerebras, Groq) est posée, lancer
  l'outil `secours` et inscrire les modèles validés dans `modeles.forts_externes` (`docs/refonte_21-12.md`).
- Mesures : vues publiques dès la 1re image ; durée, rétention, clic, YPP en vues ENGAGÉES ; heures = `estimatedMinutesWatched` ;
  impressions/clic : `signaux.json` (si `api_desactivee`, Anthony active « YouTube Reporting API », projet pilote-youtube-516212).

## Business
- Finalité : le PROFIT (coûts 0 €), agent `business_manager`, `data/business/`. Jalons : 31/12 50 abonnés + 25 h ; 28/02 200 + 500 h ;
  31/05 palier 1 ; 31/08 dernier délai ; 30/11/2027 pubs. « Arrêter » = une proposition à Anthony, jamais décidé seul.
- Amazon Partenaires : seulement à 200 abonnés + 500 h (guide https://claude.ai/artifact/XWmi1imGbB1QW7QS5QVwF5 ; 3 ventes en 180 jours).
  Tout compte ou signature = une demande à Anthony.
