# CLAUDE.md — chaîne « Faits Cachés » (Pilote YouTube)

À lire en premier. Détails et historique : `JOURNAL.md` (récent depuis le 12/12 + index de tout l'ancien), `docs/journal_archive.md` (texte intégral avant le 12/12 17 h 50),
`docs/CLAUDE_avant_07-12.md` (ancienne version longue de ce fichier, avec les mots d'Anthony et les chiffres).

## L'essentiel
- Propriétaire : Anthony. Réponses **toujours en français**, courtes, lisibles sur téléphone, décisions nettes.
- Chaîne « Faits Cachés » (@faits.caches, ID UCOWGwdi0pCDClfHvHmMwDpw), 100 % automatique via GitHub Actions.
- **Objectif n° 1 : une chaîne MONÉTISABLE au plus vite.** Palier 1 YPP (500 abonnés + 3 000 h de vidéos LONGUES sur
  12 mois) visé au 31/05/2027, dernier délai 31/08/2027 ; pubs (1 000 abonnés + 8 000 h dès le 01/02/2027) au
  30/11/2027. Les longues passent avant tout. Chaque vidéo doit faire mieux que la précédente.
- **YouTube seul. 100 % gratuit** : aucun service payant, aucune carte bancaire, jamais de facturation activée.

## Comment ça tourne (depuis le 07/12 : une semaine d'avance)
- Sorties : **1 Short par jour à 18 h 30**, **longue mardi, jeudi, samedi à 17 h 30**.
- `reveil.yml` (cron-job.org, toutes les 15 min) lance `pilote.yml` « auto » à 9 h 13, 11 h 53, 13 h 13, 15 h 17, 16 h 33, 20 h 47 ; deux
  tâches programmées GitHub en filet.
- `pipeline/calendrier.py` : **d'abord la vidéo qui sort aujourd'hui ou demain** ; ensuite seulement, avec le **rab**
  des quotas (`config.yaml → avance`), les jours libres jusqu'à J+7, **longues d'abord**. La vidéo part en privé avec sa date : YouTube la
  publie seul. 3 échecs (ou 2 longues bloquées) dans la journée : on s'arrête.
- Historique : champ `pour` = jour de sortie. Vidéo d'avance : dossier de relecture `data/controle_claude/<id>/`
  (effacé après la sortie). La retirer = décision `refuser` (directive 12) : le pilote refait ce jour tout seul.
- **Aucune analyse pendant la fabrication** (`statistiques.avant_production: false`) : tout se fait au
  bilan du dimanche. Une nouveauté ne se voit donc qu'après les vidéos déjà en réserve : si elle corrige un défaut
  grave, retirer les vidéos d'avance concernées.
- Autres : `premier_commentaire.yml` (17 h 45, 18 h 45, 19 h 15) ; `commentaires.yml` (10 h 13, 21 h 29 ; 15 réponses/jour,
  spam ignoré, cas délicats sur Telegram, prompt `repondeur` ; ni « j'aime » ni cœur par l'API) ; `bilan.yml` (dimanche
  à l'issue du Short ; un push de `data/bilan/message.md` envoie le message sur Telegram) ; `essai.yml` (crash test).

## Agents et bilan du dimanche (Anthony, 07/12)
- 37 → 31 agents : plus d'Analyste (format choisi par le code), de Coach, de Traducteur ni de Programmateur de séries ;
  Décortiqueur → Autopsie ; Expert algorithme → Stratège. **Ne pas recréer un agent retiré sans sa demande**
  (`tests/test_agents.py`).
- Le dimanche, tout le monde au bilan : le Stratège écrit une consigne ou deux par agent pour la semaine
  (`data/algorithme/analyse.json`) ; les remarques des contrôles sont notées par le code (`data/terrain.json`). Les
  contrôles ne reçoivent que des points de vigilance, jamais un assouplissement. Bilan Claude : compléter les agents
  listés dans `sans_consigne`.

## Mémoire du projet
- `data/lecons.json` : règles prouvées et erreurs corrigées. **Le lire avant de changer quoi que ce soit.**
- `data/strategie.json` (stratégie + consignes), `data/stats/`, `data/bilan/stats.md`, `data/connaissances/`,
  `data/historique.json` (toutes les vidéos). `config.yaml`, `prompts/` (les agents).
- `README.md` (fonctionnement), `INSTALL_CLAUDE.md` (installation), `BILAN_CLAUDE.md` (bilan hebdo).
- **Ajouter en bas de `JOURNAL.md` toute décision importante** (date, décision, chiffres).

## Directives permanentes d'Anthony (à appliquer sans lui demander)
1. **Quotas** : (a) la prochaine vidéo, longue du jour J en tête, a TOUT ce qu'il lui faut ; (b) les Shorts ne sont
   jamais rognés ; (c) seul le reste sert à l'avance et aux tests. Jamais l'inverse.
2. **Au moindre doute → audit complet** (sous-agent en lecture seule) → corrections → simulations une par une → nouvel
   audit, jusqu'à 0 problème. Puis un compte rendu court.
3. **Les agents s'améliorent en continu** à partir des chiffres réels. Enrichissement important = une ligne dans
   JOURNAL.md, et une expérience dans `config.yaml → statistiques.experiences` si mesurable.
4. **Jamais une semaine perdue** : action prévue sans quotas Claude = relancée dès leur retour. La tâche « Bilan hebdo »
   rattrape lun/mar/mer si la ligne « JJ/MM/AAAA (bilan hebdo Claude) » manque. Action ponctuelle importante = un 2e
   rappel de secours.
5. **Corriger soi-même toute erreur vue** (faute, lien cassé, info fausse en ligne), puis le dire. Titre ou description :
   `data/corrections.json` puis outil `corriger`.
6. **Le bon sujet dès la 1re vidéo, jamais de vidéo refaite** : sujet tiré des tendances et recherches YouTube, validé
   par `pipeline/popularite.py` AVANT fabrication. Refaire une vidéo en ligne seulement si Anthony le demande.
7. **Cap des sujets CHANGÉ** (Anthony, 18/12 : « trop sérieux et grave ») : faits cachés sur des CHOSES COURANTES qui parlent à
   plus de monde (objets, aliments, habitudes, corps, maison, culture populaire), ton léger ; histoire seulement en petite dose
   (~1 sur 5) ; plus de sujets graves/lourds ni de grande Histoire. Réglages : `config.yaml → identite.promesse, concurrence,
   gel_sujets`, prompts `veilleur*`, `programmateur*`. **vidIQ = choix des sujets du moment** (analyse AVANT le choix, `data/vidiq_sujets.json`, voir directive 25). Rythme inchangé. Seul Anthony change ce cap.
8. **Anti « contenu IA de masse »** : vrai apport dans chaque longue (angle, archives réelles, analyse), aucun plan hors
   sujet, titre à promesse tenue, théorie débattue = hypothèse.
9. **Abonnés ×2 chaque semaine** (base : dimanche 06/12 ; 13/12 = 2N, 20/12 = 4N…). Chaque bilan : cible / réel / écart ;
   cible manquée = cause principale chiffrée + au moins 3 changements concrets, dans le cadre des directives 7 et 8.
10. **Tous les bilans le dimanche soir après le Short** (`bilan.yml` puis la tâche Claude à 19 h 47), restitution Claude en
    **PDF** lisible sur téléphone (`scripts/bilan_pdf.py`, BILAN_CLAUDE.md étape 14 bis).
11. **Sécurité des sujets et des images** (`pipeline/securite.py`, `tests/test_securite.py`) : sujets non monétisables
    (armes, drogue, terrorisme, suicide, sexe, torture, négationnisme) écartés avant le choix ; sujets « à cadre »
    (Hitler, guerre, génocide) gardés avec cadre éducatif ; sujet d'avant 1990 = archives Wikimedia, jamais de vidéo de
    banque pour une scène datée ; **Short d'époque ou sur un fait réel daté, même récent = photos Commons seules, aucune image IA** (10/12 et 11/12, `gen_historique`, `securite.archives_seules`,
    `tests/test_images_secours.py` ; les longues restent à traiter). Tout nouveau mot de risque s'ajoute avec son test.
12. **Sujet sensible = contrôle de CLAUDE obligatoire avant publication** (`pipeline/sensibles.py`) : la vidéo reste en
    PRIVÉ sans date (`controle_claude.etat = "en_attente"`). Quand Anthony écrit « contrôle », ou à chaque session et
    bilan : (1) `git pull` ; (2) lire `data/controle_claude/<id>/` (fiche, voix off, miniature, planche) ; (3) vérifier :
    factuel et pédagogique, aucune glorification ni haine, aucun symbole interdit, aucune image IA présentée comme
    authentique, titre tenu, rien de choquant pour les annonceurs ; (4) ajouter `{"video_id", "decision": "valider" |
    "refuser", "publier_a": null ou ISO UTC, "note"}` à `data/controle_claude/decisions.json`, `controle-claude` en 1re
    ligne de `commandes/outil.txt` (+ 2e ligne datée), commit, `git pull --rebase`, push. Validée sans heure : elle sort à
    son jour prévu (`"maintenant": true` pour tout de suite) ; refusée : reste privée, le pilote refait le jour ;
    (5) verdict à Anthony en 3 lignes. **Au moindre doute : refuser. Ne jamais désactiver `controle_sensible` ni
    contourner l'attente sans l'accord explicite d'Anthony.** Relire aussi la LISTE DES CRÉDITS d'images dans la
    description : un nom de fichier suspect = refus. **Refuser = SUPPRIMER de YouTube, définitivement** (Anthony, 08/12) : si le
    titre ou la description suffit, corriger au lieu de refuser. Longue refusée : pas d'autre longue le même jour (quotas entamés),
    le pilote la refait le lendemain (08/12).
13. **Une semaine d'avance, construite avec le rab** (07/12 : « après avoir fait tout ce qu'il faut pour notre
    prochaine vidéo, on utilise le rab ») : voir « Comment ça tourne ».

19. **Économiser le quota Claude** (Anthony, 12/12 : « tous ces contrôles me prennent tous mes quota Claude »). Aucun
   sous-agent ni audit complet sans sa demande (remplace cette partie des directives 2 et 18) : corriger la cause
   soi-même, un test ciblé, une ligne au journal. Ne lire que ce qui est utile à la demande.

20. **Plus de sorties** (Anthony, 12/12 : « OK passe à 8 »). Prime sur les directives 15, 16 et 18 : une vidéo notée
   **8/10 ou plus** sort **sans relecture de Claude**, sauf sujet sensible (directive 12, inchangée). Les autres
   blocages du code restent (images hors sujet, faits, contrôle impossible). Ne pas rétablir sans sa demande.
   Quota Gemini : 2 essais ratés au plus par jour et par type (un 3e après 15 h si la vidéo du jour manque), au lieu de 4.

21. **Retour aux réglages du début décembre, avec contrôle et réparation** (Anthony, 13/12 soir). Prime sur 11, 14, 15,
   16, 18 et 20 quand elles se contredisent ; la directive 12 (sujets sensibles) est inchangée.
   (a) **Images IA rétablies** sur les sujets datés (« OK du moment qu'elles sont correctes ») : photos d'archive d'abord,
   IA pour les plans sans photo, **jamais une personne réelle**, jamais de vidéo de banque. Une vidéo datée avec images IA
   attend la relecture de Claude : remplacer SEULEMENT l'image fausse (Short : `retoucher` ; longue : pas de retouche).
   (b) `controle_publication.reparer_au_lieu_de_bloquer: true` : note, phrase vague, voix moyenne ne bloquent plus ; phrase
   non sourcée retirée, image refusée remplacée. Bloquent encore : contrôle en panne, « publier: false », fait central non
   confirmé, preuve inventée, image hors sujet après réparation, risque grave.

## Règles de contenu
- Les 4 premiers Shorts (`"ignorer": true`) sont **exclus de toute analyse** ; leurs sujets restent interdits.
- Ne jamais juger une vidéo trop jeune : **Shorts 24 h, longues 72 h**.
- Objectifs : Shorts = ABONNÉS (leurs vues ne comptent pas) ; longues = ABONNÉS + HEURES.
- Shorts de **35 à 45 s** (8 à 10 phrases). Hypothèse à vérifier : tout se joue à la 1re seconde.
- **Un sujet ne sert qu'une fois** (`pipeline/doublons.py`), sauf bande-annonce et Shorts satellites d'une longue.
- Les Shorts tournent autour des longues : bande-annonce le jour de la longue, puis 2 satellites au plus.
- Longues : annonce flash d'abonnement du Gardien vers 0:25 ; plans de 1,8 à 3,4 s la 1re minute.
- Le modèle de la vidéo dépend du sujet (`config.yaml → modeles_sujet`). Le Gardien est fictif et déclaré ; IA déclarée.
- **Commentaire sous un Short : une ligne de renvoi + UNE question de 45 caractères au plus** (`commentaire_court`) :
  ni adresse, ni hashtag, ni @mention (rien n'est cliquable). « Vidéo similaire » (Studio seulement) **uniquement vers
  une longue du même sujet**.
- **Toute nouveauté visible des spectateurs se teste sur UNE vidéo avant d'être appliquée partout.**

14. **Ça sort à l'heure** (Anthony, 08/12 : « tu fais comme tu veux mais dorénavant ça sort à l'heure et on prend de
   l'avance ; si tu dois tout recoder ou vérifier tu fais ; tu prends toutes les autorisations nécessaires dans GitHub »).
   Claude corrige et met en service sans redemander (limites inchangées : 100 % gratuit, secrets, contrôle sensible,
   exigences YouTube). En place : avance ; passages jusqu'à 16 h 33 ; un 4e essai après 15 h ; Short retenu non relu à
   15 h remplacé ; message Telegram « Ce soir : prêt ou pas » à 15 h 17.

15. **Parfaite ou elle ne sort pas** (Anthony, 08/12). Vidéo moyenne vue par Claude : la corriger, à défaut la SUPPRIMER tout de
   suite (directive 17) ; plus de plan B ni de « mise de côté ». Corriger AVANT la publication. Compte rendu à Anthony : une
   ligne « ✅ … : OK » par vidéo, aucun détail des corrections (elles vont dans JOURNAL.md), aucune alerte sur les problèmes
   (écrire seulement si une action de sa part est indispensable) ; jamais « OK » pour une vidéo qui ne l'est pas.
   Corriger une image = outil `retoucher` (`commandes/retouche.txt`, `commandes/LISEZMOI.md`) : l'heure prévue est gardée, la
   nouvelle vidéo repart en PRIVÉ « en_attente » : la revoir puis `valider`. Seuils de note : directives 20 et 21.
   (Texte intégral d'origine : `docs/CLAUDE_directives_integrales.md`.)

16. **Contrôle drastique : aucune vidéo ne sort sans la relecture de Claude** (Anthony, 09/12, après le Short Concorde sorti avec
   5 images sans rapport et un faux avion : « une raison de ban de la chaîne et de décrédibilisation »). En code :
   `controle_publication.relecture_claude_toutes: true` (config.yaml) garde TOUTE vidéo en PRIVÉ (`controle_claude.etat =
   "en_attente"`) jusqu'à une décision `valider` de Claude (mécanisme de la directive 12) ; le contrôle final doit DÉCRIRE
   chaque capture (`par_capture`), toute capture hors sujet est remplacée et plafonne la note à 6 ; phrases vagues détectées
   (`exigences.phrases_molles`). **Ma relecture, à chaque vidéo, sans exception** : (a) `git pull`, ouvrir `planche.jpg` ET, pour un Short, `planche_complete.jpg`
   (une image toutes les 1,2 s : la planche seule ne montre que 6 plans sur ~22) et répondre pour CHAQUE image « est-ce le sujet ? » ;
   un plan faux = ligne `plan=N | requête | rang` de l'outil `retoucher` ; un objet réel (avion, navire, monument) dessiné par IA = refus ;
   (b) lire la voix off PHRASE PAR PHRASE : un fait précis (date, nom, chiffre) dans chacune, aucune phrase molle, rien d'inventé ;
   (c) vérifier le titre, la description, les crédits ; (d) une seule capture ou phrase douteuse : corriger (`retoucher`
   pour une image) puis REVOIR la planche, sinon refuser ; (e) ne « valider » qu'après avoir tout vu, jamais en bloc ;
   (f) dire « OK » à Anthony seulement après. Vidéo d'avance non relue à temps : elle ne sort pas (elle reste dans la file de relecture).

17. **Corrigeable ou supprimée, jamais gardée en privé** (Anthony, 09/12 : « une vidéo est soit corrigeable et tu la
   corriges avant, ce qui fait qu'elle ne reste pas en privé, sauf si elle fait partie du programme d'avance de Shorts et
   longues ; soit tu la supprimes immédiatement, car cela ne sert à rien de garder ce qu'on supprimera »). En pratique :
   (a) défaut d'image ou de titre/description → `retoucher` / `corriger`, puis relecture ; (b) défaut de texte, de voix ou de
   fait (non corrigeable par ces outils) → SUPPRESSION IMMÉDIATE : décision `refuser` (vidéo en attente ou programmée) ou
   ligne `{"video_id", "statut": "supprimer", "note"}` dans `data/corrections.json` + outil `corriger` (vidéo en réserve ou
   hors historique ; seulement si elle est privée) ; (c) ne restent en privé que les vidéos du programme d'avance
   (programmées avec leur date, ou `en_attente` de ma relecture) ; (d) `statut: prive` = retrait d'URGENCE d'une vidéo déjà
   en ligne, à suivre aussitôt d'une correction ou d'une suppression ; (e) code : `sensibles.supprimer_definitivement`
   (libère le jour et, si la vidéo n'est jamais sortie, le sujet), Shorts d'une longue retirée supprimés avec elle, anciennes
   versions d'une retouche retentées (`orphelines`). Plus de plan B ni de « réserve ».

18. **Chaque erreur = corriger la CAUSE dans le code, dans la même session** (Anthony, 11/12 : « à terme tout devra être 100 % fiable
   dès le début »). Vidéo refusée, retenue ou en échec : chercher la cause, corriger, ajouter le test qui l'aurait arrêtée, simuler,
   journaliser ; jamais « à traiter plus tard ». Code FERMÉ par défaut : contrôle en panne, « impossible » ou note insuffisante =
   vidéo bloquée AVANT l'envoi sur YouTube. Sous-agent et audit complet : seulement sur demande d'Anthony (directive 19).
   (Texte intégral d'origine : `docs/CLAUDE_directives_integrales.md`.)

22. **Chaque erreur qui bloque la publication = correction du code** (Anthony, 14/12 : « à chaque erreur qui bloque la
   publication je veux une correction du code pour que le problème qui vient de survenir ne se produise plus »). Dans la
   même session, contrôles programmés compris : vidéo refusée, retenue ou manquante → trouver la cause, corriger le code
   soi-même (ni sous-agent ni audit complet, directive 19), ajouter le test qui l'aurait arrêtée, journal. Refuser la
   vidéo ne suffit jamais.

23. **Le contrôle doit devenir une formalité** (Anthony, 14/12 : « à chaque erreur, tu corriges toi-même les vidéos et
   appliques les corrections dans le code ; chaque erreur ne doit survenir qu'une fois »). Complète la 22. À chaque
   erreur, contrôles programmés compris : (a) **réparer la vidéo**, pas seulement la refuser : image → `retoucher`
   (Short) ; texte ou fait faux → refuser puis écrire la voix off corrigée et vérifiée phrase par phrase sur 2 sources
   dans `data/sujets_forces.json` (`short.script_claude`, avec `jusqu_au`) et relancer (`commandes/lancer.txt`, « short
   forcer ») : la vidéo revient en relecture ; (b) corriger la cause dans le code avec un test qui l'aurait arrêtée ;
   (c) journal. Un texte vérifié survit à une panne (`pipeline/reprise.py`) : ne pas le réécrire à la main.

24. **Quota Gemini épuisé = Claude rattrape, aucune vidéo jetée** (Anthony, 15/12 : « si Gemini n'a plus de quota, tu rattrapes toi les vidéos ; on essaie au maximum de ne plus jeter de vidéos ; petits problèmes corrigeables = tu gardes et tu corriges »). Une vidéo qui échoue faute de quota dépose sujet + brouillon dans `data/a_rattraper.json` (`pipeline/rattrapage.py`). À chaque contrôle programmé ou session : lire ce fichier ; pour chaque entrée, écrire la voix off vérifiée phrase par phrase sur 2 sources dans `data/sujets_forces.json` (`script_claude`, directive 23), relancer (`commandes/lancer.txt`) si les quotas le permettent. Un défaut mineur = corriger (retoucher / corriger / texte), jamais supprimer.

25. **vidIQ = production ET choix des sujets, rien d'autre** (Anthony, 15/12 : économiser le quota ; modifiée le 18/12 soir : « vidIQ seulement pour choisir les sujets top du moment, analyse pré-construction, pré-choix »). Pas de vidIQ pour répondre à une question, un bilan ou une analyse de chaîne. Pré-choix : Claude mesure des sujets candidats (choses courantes, cap directive 7) avec `vidiq_keyword_research` (mode research, `country: FR`, lire `countryVolume`) et écrit `data/vidiq_sujets.json` (`date`, `sujets[{sujet, volume_mensuel_fr, tendance}]`) ; valable 4 jours, lu par `popularite` (ok ≥ 10 000, faible ≥ 3 000) et par le veilleur. Le rafraîchir à chaque contrôle programmé quand le fichier a plus de 3 jours : 5-8 mesures au plus (5 crédits chacune), jamais plus.

26. **Corriger et publier, ne pas refuser en boucle. Un Short par jour, quoi qu'il arrive** (Anthony, 16/12 : « ton rôle est
   de corriger les vidéos produites puis de les publier » ; « même avec des quotas Gemini vides tu trouves un plan B viable »).
   Prime sur 15, 17, 18, 21b et sur « arrêt en silence » quand le Short du jour manque. Dans l'ordre :
   (a) Short fabriqué mais bloqué : il part seul en privé « en_attente » (`short_bloque_a_corriger`) → relire, `retoucher`, `valider`.
   (b) Vidéo déjà bloquée sans identifiant, ou refusée et **supprimée** (artefact gardé 10 jours) : `commandes/retouche.txt` =
   `repecher=1`, `run=<run Pilote>`, `artefact=video-<n°>`, outil `retoucher` → elle revient en privé « en_attente » → relire,
   retoucher, `valider` (`"maintenant": true` si son heure est passée).
   (c) Rien de fabriqué : écrire le texte vérifié (`script_claude`, `jusqu_au` = aujourd'hui), `short forcer` : tant que ce texte est
   valable, le Short passe en modèles légers et voix de secours (plan B, `exigences.plan_b_claude`), relecture obligatoire.
   (d) Dans la même session : corriger la cause (code ou prompt) pour que la vidéo suivante soit bonne dès sa création.
   Rien ne sort sans avoir vu toutes les images et vérifié chaque phrase ; directive 12 (sujets sensibles) inchangée.

27. **Modèles « lite » autorisés, quotas forts protégés** (Anthony, 17/12 : « autorise le modèle lite, sauf trop consommateur
   ou qualité insuffisante »). `config.yaml → modeles` : les agents simples prennent un lite d'abord (`agents_lite_dabord`),
   un agent fort passe en lite quand tous les forts ont échoué et la vidéo attend alors la relecture de Claude ; seul le
   vérificateur des faits reste sans lite (`agents_jamais_lite`). Un texte déjà vérifié se fabrique même sans modèle fort.

28. **Validée dès le premier contrôle** (Anthony, 17/12 : « il faut tendre vers la validation immédiate dès ton premier
   contrôle ; fais en permanence des ajustements GitHub ou de tes contrôles pour que tout soit parfait et autonome »).
   À chaque contrôle, programmé ou non : toute chose corrigée à la main (image, phrase, miniature, titre, relance) donne
   dans la même session l'ajustement qui l'aurait évitée : code ou prompt de l'agent fautif + test ciblé, ou l'outil de
   contrôle si c'est lui qui a manqué. Sans lui demander. Un défaut vu deux fois = le premier correctif était
   insuffisant : le reprendre. Au journal : `1er contrôle : <vidéo> : OK direct` ou `corrigée (cause → correctif)` ; le
   bilan du dimanche donne la part de « OK direct » de la semaine. Toujours sans sous-agent ni audit (19).

29. **Phrase inexacte ou non pertinente = corrigée, puis rendue impossible** (Anthony, 17/12 : « dès que des phrases ne
   sont pas exactes ou pertinentes, tu les corriges et mets à jour le code, GitHub, les consignes pour que cela n'arrive
   plus »). À chaque relecture, Short ou longue : (a) corriger ou couper la phrase avant la sortie (`couper=`) ;
   (b) dans la même session, fermer la famille d'erreur : règle dans `pipeline/faits.py` + la phrase réelle en cas de test
   (`tests/test_affirmations.py`) si le code peut la détecter, sinon consigne aux agents (`prompts/verificateur.md`,
   `scenariste.md`, `redacteur.md`) ; (c) une ligne au journal. Sans lui demander.

30. **Un blocage, longue comprise, se traite le jour même** (Anthony, 18/12 : « tu es censée corriger ces blocages afin que
   les vidéos sortent quand même ; pourquoi ne le fais-tu pas sans que je le demande ? »). À CHAQUE contrôle programmé,
   regarder TOUTES les lignes de `historique.json` des jours J et J+1 (Short ET longue) : `bloquee` ou `echec` sans
   `video_id`, ou `en_attente`. Pour une longue `bloquee` : repêcher (`repecher=1`, `run=`, `artefact=` ; l'artefact est
   dans le run « Pilote YouTube » de l'heure de la ligne), relire, `retoucher`/`corriger` si le défaut est une image
   isolée ou le titre, sinon `refuser` (texte ou fait faux, images trop nombreuses à refaire) pour que le pilote la refasse.
   « Le pilote réessaiera » n'est jamais une raison de laisser une vidéo bloquée : la longue du lendemain (17 h 30) compte
   autant que le Short du jour. Ne rester en silence que si TOUT est prêt, Shorts et longues du jour et du lendemain.
   Après chaque défaut vu : l'ajustement dans le code (ex. 18/12 : `faits.redites`, `tests/test_redites.py`).
   Décision dans `decisions.json` : ne JAMAIS écrire la clé `fait` (posée par le code une fois appliquée ; sinon « 0 décision appliquée »). Vérifier dans le log du run « Outils » que la décision est bien appliquée.

31. **Corriger d'abord, supprimer seulement si c'est impossible, jamais de vidéo gardée en privé** (Anthony, 21/12 : « je ne veux plus
   de suppression… tu ne gardes pas en privé, tu corriges et si c'est impossible, tu supprimes »). Précise 12, 17, 23 et 26 : avant
   tout `refuser`, essayer dans l'ordre (a) titre, description, crédits : `corriger` ; (b) Short : image = `retoucher` (`plan=N`),
   phrase fausse = `couper=` ; (c) texte à refaire : `script_claude` vérifié sur 2 sources + `short forcer` (directive 23) ;
   (d) longue : `couper=`, miniature, titre. Supprimer seulement quand aucun de ces moyens ne suffit (longue aux images
   fausses, Short dont il ne resterait que 3-4 phrases) ; la note de la décision dit quel moyen a été essayé et pourquoi il ne
   suffit pas. Un repêchage rend la MÊME fabrication (leçon 20/12) : il ne remplace pas une correction.

32. **Refonte du 21/12** (Anthony : « il faut tout revoir… reprogrammer les agents pour que tout soit béton ») : audit autorisé par lui (exception
   à la directive 19), plan et reste à faire dans `docs/refonte_21-12.md`. Plan B du quota Gemini = fournisseurs gratuits externes
   (clés `MISTRAL_API_KEY`, `CEREBRAS_API_KEY`, `GROQ_API_KEY` posées par Anthony ; outil `secours` valide un modèle avant de l'inscrire dans
   `modeles.forts_externes` ; seuls les écrivains l'utilisent, jamais le vérificateur). Objet réel nommé (marque + numéro) = photos réelles seules.

## Règles de travail
- Tests en simulation : `PILOTE_MOCK=1 python main.py test`, `test-longue`, `python tests/test_pannes.py` ; les autres
  `tests/test_*.py` se lancent sans la variable. **Une seule exécution à la fois.** Vérifier `git status` : la
  simulation n'écrit jamais dans `data/`.
- **Jamais `adopter-gardien` en simulation.** Portraits : outils `gardien-postures` / `gardien-vertical`, regarder la
  planche, puis `python main.py adopter-gardien 7 --seulement a,b`.
- Secrets : ne jamais lire, afficher ou écrire une clé ; c'est Anthony qui les colle. Pas de CAPTCHA.
- Commits en français ; `git pull --rebase` avant `git push` (les workflows commitent aussi dans `data/`).
- **Rien ne dépend du PC ni du Chrome d'Anthony.** Commandes à distance : `commandes/` (voir LISEZMOI.md). Suivi :
  `curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=20"`.
- **Jamais lui demander des chiffres ni une capture** : outils `verif-youtube`, `statisticien`, `algorithme` ; ne pas
  lire les pages YouTube. Donnée absente de l'API : le dire.
- Lancer une vidéo à la main seulement si une vidéo prévue a échoué ; **pas d'essais en série quand les quotas sont
  vides** ; rien dans `commandes/` un matin de jour J avant 12 h.
- Autorisation YouTube (`data/verif_youtube.json`) en panne ou proche d'expirer : le dire EN TÊTE du bilan.
- Quotas : Gemini repart à 9 h (Paris), Cloudflare à 1 h (10 000 neurones/jour). Modèle 404/503 ou quota manquant :
  outil `modeles` (data/modeles_gemini.json), ajuster `modeles` dans config.yaml.

## Mesures (pièges)
- Vues publiques comptées dès la 1re image (depuis le 24/08/2026) ; durée, rétention, clic et YPP en vues ENGAGÉES.
  Heures = `estimatedMinutesWatched`, jamais vues × durée moyenne ; abonnés/1 000 vues ENGAGÉES (le Relanceur reste en
  vues publiques). Source « SUBSCRIBER » = Accueil + Abonnements. `subscribersGained` = page de lecture seulement.
- Statisticien (`data/stats/analyse.json`) et algorithme lu par le Stratège (`data/algorithme/`, savoir daté dans
  `data/connaissances/algorithme.json`) : au bilan du dimanche ou en outil. Impressions et clic : `signaux.json` (si
  `api_desactivee`, Anthony doit activer « YouTube Reporting API », projet pilote-youtube-516212).

## Business
- Finalité : le PROFIT (coûts 0 €). Agent `business_manager` (décision au 1er bilan du dimanche du mois,
  chiffres du code les autres dimanches) : jalons et verdict ; `data/business/`.
- Jalons : 31/12 50 abonnés + 25 h ; 28/02 200 + 500 h ; 31/05 palier 1 ; 31/08 dernier délai ; 30/11/2027 pubs.
  « Arrêter » n'est jamais décidé seul : c'est une proposition à Anthony.
- Amazon Partenaires : d'accord, mais seulement à 200 abonnés + 500 h (guide :
  https://claude.ai/artifact/XWmi1imGbB1QW7QS5QVwF5 ; règle : 3 ventes en 180 jours). Tout compte ou signature = une
  demande à Anthony.

## Tâches programmées Claude
- « Contrôle des vidéos avant sortie » : à 14 h 47 et 17 h 47 (16/12, directive 26) ; arrêt en silence seulement si rien à relire, rien à rattraper, Short du jour prêt ET aucune longue J/J+1 bloquée (directive 30) ; sinon repêcher ou produire, corriger, publier.
- « Bilan hebdo chaîne Faits Cachés » : dimanche 19 h 47 + rattrapage lun/mar/mer (silencieuse si fait) ; procédure
  unique dans `BILAN_CLAUDE.md`. « Analyse vidIQ du mardi » : SUPPRIMÉE le 15/12 (directive 25) ; `data/vidiq_sujets.json` est rafraîchi par les contrôles (directive 25 modifiée le 18/12).
- Une tâche qui n'accède pas au dépôt prévient Anthony, elle ne finit jamais en silence.
