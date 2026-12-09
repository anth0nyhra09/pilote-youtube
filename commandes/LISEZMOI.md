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
  `capture=N | requête Wikimedia | rang`).

Suivi des lancements (dépôt public, aucun jeton nécessaire) :
`curl -s "https://api.github.com/repos/anth0nyhra09/pilote-youtube/actions/runs?per_page=5"`
