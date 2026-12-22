# Refonte du 21/12/2026 (Anthony : « il faut tout revoir… reprogrammer les agents pour que tout soit béton »)

Audit en lecture seule (3 sous-agents : budget d'appels, images, textes/sujets) sur 66 tentatives depuis le 10/12 :
**8 vidéos publiées** (7 Shorts, 1 longue) ; 19 longues en échec. Causes : 18 quota « aucun modèle fort », 17 images, 8 faits non vérifiables.
Un Short coûte 5-8 appels Gemini forts (≈ 44 au pire), une longue 22-28 (≈ 70 au pire) pour ≈ 126 par jour (7 modèles × ≈ 18).

## Fait le 21/12 (testé, en ligne)
- Plan B du quota : `pipeline/gemini.py::_externe`, fournisseurs gratuits SANS carte (Mistral, Cerebras, Groq), clés optionnelles
  (`MISTRAL_API_KEY`, `CEREBRAS_API_KEY`, `GROQ_API_KEY`, secrets GitHub). Sans clé : rien ne change. `modeles.externes` = secours des agents
  simples ; `modeles.forts_externes` (vide) = modèles VALIDÉS par l'outil `secours` ; seuls les écrivains (`agents_ecrivains` : architecte,
  scénariste, rédacteur) y passent d'abord ; vérificateur et contrôles restent sur Gemini fort. `tests/test_plan_b_externe.py`.
- Images : objet réel nommé (marque + numéro : Peugeot 205, Boeing 747…) = photos réelles seules, jamais d'IA, sujet écarté avant fabrication
  s'il manque de photos (`securite.objet_reel_nomme`, `archives_seules`, `orchestre.gen_historique`) ; un numéro de modèle compte dans la
  recherche Commons (une 405 n'est plus une 205) ; `tests/test_securite.py`.
- Satellites : « resume » seulement (« complement » : 3 échecs sur 3).
- Budget : une longue ne démarre que s'il reste ≈ 40 appels forts (+ 10 tant que le Short du jour manque) : `calendrier.forts_restants`,
  `quotas.rpd_fort/forts_short/forts_longue` ; un échec de moins d'une minute « aucun modèle fort » ne compte plus dans l'abandon.
- Textes : `faits.chronologie` (deux inversions d'années) et `faits.referents` (« Cette usine » sans usine) dans `defauts_texte` des Shorts ;
  silence de l'article anglais = neutre ; vérificateur sans « recherche web » ; prompts veilleur sans contradiction (millions de vues OU
  10 000 recherches/mois, plus de guerre/nazisme, sujet précis = nom d'article).
- Directive 31 (CLAUDE.md) : corriger d'abord, supprimer en dernier recours, jamais de privé.

## À faire ensuite (par gain décroissant ; chacun avec son test)
1. **Reprise par étape** (−15 à −30 forts/jour) : `reprise` des clés `sujet`, `plan`, `chapitres[i]`, brouillon, verdicts par hash phrase+sources ;
   `verifier()` n'envoie que les phrases sans verdict (aujourd'hui un échec au vérificateur perd tout le texte).
2. **Pré-vol des sources** avant les agents forts : fiche de faits gratuite (Wikipédia FR+EN + fiche de la longue), seuil de faits confirmés ;
   les sujets « abandonnés par prudence » (14, 15, 19, 21/12) ne consomment plus de quota.
3. **« Citer ou couper »** : chaque phrase rattachée à un fait de la fiche ; nombres, années, noms propres ⊂ faits cités ; vérificateur LLM réduit à l'entailment.
4. ~~Code avant vérificateur~~ **FAIT le 21/12 soir** (`orchestre._corriger_avant_verif`, `tests/test_code_avant_verificateur.py`).
5. **Nombres par contexte** (`faits.nombres_absents`) et désaccord FR/EN détecté par code (5 278 300 / 5 278 050) → formulation arrondie.
6. **Images** : ~~photo floue / unie / doublon refusée par le code~~ **FAIT le 21/12 soir** (`medias.controle_local`, `tests/test_controle_local_photos.py`) ;
   reste : stock de photos DISTINCTES compté avant texte et voix (≥ 12 Short, ≥ 50 longue) ; catégories Commons (`categorymembers`) ;
   filtre des devantures par catégories ; image fautive remplacée par une réserve validée ; pas de « glitch » sur une photo.
7. Documentaliste en « lite d'abord » (contrôle fort derrière) ; `gemini-4-hydrogen` muet 300 s à chaque run → mémoriser la panne ;
   `entree["appels_llm"]` dans l'historique pour mesurer le budget réel.
8. CLAUDE.md : consolider les directives empilées (2/19, 12/17/31, 15/20/21/26).


## Clés externes (Anthony, quand il voudra) — à garder en tête
1. Créer un compte gratuit **Mistral** (console.mistral.ai, offre « Experiment », sans carte, vérification par téléphone) → clé API →
   secret GitHub `MISTRAL_API_KEY` (dépôt → Settings → Secrets and variables → Actions). Facultatif : `GROQ_API_KEY` (console.groq.com).
   Cerebras : ne plus le demander, une carte est exigée (constaté le 22/12 sur des sites tiers).
   Jamais de carte bancaire ; si le site en demande une, s'arrêter.
2. Ensuite (Claude, au contrôle suivant) : lancer l'outil `secours`, lire `data/modeles_secours.json` (`cles_externes`, `fort_valide`),
   inscrire seulement les modèles VALIDÉS dans `config.yaml → modeles.forts_externes`, test, journal.
3. Tant que `cles_externes` est vide : budget Gemini fort réel ≈ 30-40 appels/jour (limites inégales, voir `quotas.limites`) =
   1 Short + 1 longue par jour au mieux ; ne pas lancer d'essais en série.

## Mesures ajoutées le 21/12 soir
- Limites RPD **observées** par modèle (`quotas["limites"]`, fusion de tous les workflows) : `calendrier.forts_restants` s'appuie dessus
  au lieu de 18 par défaut (3.8-flash : 1 appel, 3.7-flash : 3 appels le 21/12).
- `secours` publie `cles_externes` (booléens, jamais les valeurs).
- Code avant vérificateur (Short) : un défaut vu par `faits.defauts_texte` est réécrit AVANT le vérificateur LLM.
- Photos : une photo floue (laplacien < 6), unie (écart-type < 6) ou déjà prise dans la vidéo (dHash ≤ 5 bits) est écartée au téléchargement,
  Short et longue, sans appel Gemini ; le candidat suivant est essayé (retouche et miniature : inchangées).
- CI : `.github/workflows/tests.yml` lance tous les `tests/test_*.py` après chaque push de code, prompts ou config (sans clé, 60 min au plus).
  Tests périmés, à réparer : `test_doublons` (style des satellites lu dans les données vivantes) et `test_sujet_force` (attend un sujet forcé
  « Peugeot 205 » dans `data/sujets_forces.json`). Le contrôle programmé lit le dernier run de `tests.yml` ; rouge = le dire à Anthony.
