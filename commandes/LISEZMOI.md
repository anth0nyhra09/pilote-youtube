# Commandes à distance (sans Chrome, sans PC)

Pousser une modification d'un de ces fichiers sur `main` lance le travail sur GitHub Actions.
Seule la **1re ligne** compte ; ajouter une 2e ligne (date, raison) pour que le fichier change à chaque fois.

- `lancer.txt` → workflow « Pilote YouTube » : `short`, `longue`, ou `short forcer` / `longue forcer`
  (forcer = vidéo en plus même si celle du créneau existe déjà).
- `outil.txt` → workflow « Outils » : `diagnostic`, `modeles` (modèles Gemini gratuits disponibles), `secours` (teste Gemma et GitHub Models), `verif-youtube`, `telegram`, `test`, `test-longue`,
  `test-pannes`, `gardien`, `gardien-postures`, `gardien-vertical`, `bilan`, `business`, `message`, `liens-commentaires`,
  `regarder` (liens YouTube dans `commandes/regarder.txt`),
  `controle-claude` (applique `data/controle_claude/decisions.json` : feu vert ou refus de Claude pour une vidéo à
  sujet sensible gardée en privé ; voir CLAUDE.md, directive 11).

Suivi des lancements (dépôt public, aucun jeton nécessaire) :
`curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=5"`
