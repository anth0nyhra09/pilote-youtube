# Commandes à distance (sans Chrome, sans PC)

Pousser une modification d'un de ces fichiers sur `main` lance le travail sur GitHub Actions.
Seule la **1re ligne** compte ; ajouter une 2e ligne (date, raison) pour que le fichier change à chaque fois.

- `lancer.txt` → workflow « Pilote YouTube » : `auto` (ce qui manque : la prochaine vidéo, sinon de l'avance),
  `short`, `longue`, ou `short forcer` / `longue forcer` (forcer = aujourd'hui sans regarder le rab ; si aujourd'hui est
  déjà pris, le premier jour libre).
- `outil.txt` → workflow « Outils » : `diagnostic`, `modeles` (modèles Gemini gratuits disponibles), `secours` (teste Gemma et GitHub Models), `verif-youtube`, `telegram`, `test`, `test-longue`,
  `test-pannes`, `gardien`, `gardien-postures`, `gardien-vertical`, `bilan`, `business`, `message`, `liens-commentaires`,
  `regarder` (liens YouTube dans `commandes/regarder.txt`),
  `controle-claude` (applique `data/controle_claude/decisions.json` : feu vert ou refus de Claude pour une vidéo
  gardée en privé, ou retrait d'une vidéo programmée pas encore sortie ; voir CLAUDE.md, directive 12),
  `retoucher` (remplace une image dans une vidéo déjà envoyée, sans tout refaire ; `commandes/retouche.txt` :
  `video=<id>`, `run=<n° du run d'origine>`, `artefact=video-<n°>`, puis une ligne par image :
  `capture=N | requête Wikimedia | rang`). Depuis le 11/12, la vidéo retouchée repart en privé « en_attente » avec son
  heure prévue : la revoir (planche) puis la valider (`controle-claude`). Le n° d'un plan est dans `plans.txt` du dossier de relecture ; une retouche repart de la vidéo d'origine : y remettre tous les remplacements.

Suivi des lancements (dépôt public, aucun jeton nécessaire) :
`curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=5"`

Règle d'Anthony (09/12) : une vidéo est corrigeable (on la corrige avant sa sortie) ou supprimée tout de suite, jamais gardée
en privé hors programme d'avance. `data/corrections.json` : `{"video_id": "…", "statut": "supprimer", "note": "…"}` puis outil
`corriger` supprime la vidéo (privée seulement) et libère son jour ; `"statut": "prive"` reste un retrait d'URGENCE d'une vidéo
déjà en ligne, à suivre aussitôt d'une correction (`retoucher`) ou d'une suppression.

Phrase fausse dans un Short fabriqué (17/12) : ligne `couper=4,8` dans `retouche.txt` (n° des phrases de la voix off), seule ou
avec des lignes `plan=`. Repart toujours de la vidéo d'origine : remettre toutes les lignes à chaque retouche.

Repêcher une vidéo bloquée ou supprimée (16/12, directive 26) : `retouche.txt` = `repecher=1`, `run=…`, `artefact=video-…`, puis
`retoucher` dans `outil.txt`. Elle est renvoyée en privé « en_attente » : la relire, la retoucher, puis `controle-claude`.

- Image d'un autre plan : `plan=7! | plan:23` (longue). Sur un Short le sous-titre est incrusté : l'outil refuse (28/12),
  donner une requête précise (titre exact du fichier en 4e champ si l'ordre Wikimedia varie).
- Fin de phrase sans source (28/12) : `couper_fin=3:radars` retire ce qui suit « radars » dans la phrase 3. Numéros des
  phrases : `phrases.txt` du dossier de relecture (ou `apercu=1`).
- Miniature d'une longue (17/12) : `commandes/retouche.txt` = `video=<id>` puis `miniature=requête Commons | TEXTE | rang`, outil `retoucher`. Pas besoin de run ni d'artefact.

Photo répétée sur plusieurs plans (17/12) : `plan=7!` ne change que le plan 7. 4e champ = nom que la photo doit porter
(personne ou lieu secondaire) : `plan=6! | Bastien-Thiry | 1 | Bastien-Thiry`. Outil `archives` : même chose avec `requête | nom`.

Image précise (30/12, à préférer) : `plan=7! | File:Nom exact.jpg` (le nom entre crochets dans `data/archives/liste.txt`) ;
un rang de recherche change quand le moteur de Commons est saturé.
