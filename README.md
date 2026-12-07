# Pilote YouTube — chaîne « Faits Cachés », 100 % automatique et gratuite

**Objectif n° 1 : la monétisation** (palier 1 : 500 abonnés + 3 000 h de vidéos longues sur 12 mois, visé au
31/05/2027 ; pubs : 1 000 abonnés + 8 000 h dès le 1er février 2027). Les vidéos longues sont la priorité ; chaque vidéo doit faire mieux que la précédente.

Une équipe d'agents IA fabrique et publie seule, chaque semaine :

- **3 vidéos longues** (16:9, 8 à 12 min, chapitres, miniature A/B, sous-titres) mardi, jeudi et samedi à 17 h 30 ;
- **1 Short par jour** à 18 h 30. Un jour de vidéo longue, le Short en est la bande-annonce.

Rythme volontairement réduit (qualité plutôt que volume, règle YouTube 2026 sur les contenus « inauthentiques »).
Tout tourne sur GitHub Actions (gratuit pour un dépôt public). Coût : **0 €**.

## L'identité de la chaîne

- **Le Gardien des Faits Cachés** : présentateur fictif (déclaré comme tel), toujours le même : manteau sarcelle,
  chapeau noir, écharpe rouge, visage dans l'ombre, lanterne. Il « présente et monte » les vidéos : il ouvre le
  dossier, relance l'attention, invite à s'abonner, conclut. 12 postures (`config.yaml` → `identite.gardien.poses`),
  portraits officiels dans `assets/gardien/`, choisies selon ce qu'il dit, jamais deux fois la même à la suite.
- **Séries** (une playlist chacune, remplie automatiquement) : Histoires vraies, Dossiers non résolus,
  Derrière l'actu, Le Top des archives, Et si… ?, Les Coulisses ; côté Shorts : POV : tu y es, Le fait caché du
  jour, Mystères en 40 secondes…
- **6 structures de récit** qui tournent (enquête à indices, compte à rebours, mythe/réalité, destins croisés,
  thriller chronologique, trois questions) + un chapitre d'analyse originale dans chaque vidéo.
- Visuels de la chaîne (photo, bannière, filigrane) : `assets/chaine/`.

## Ce qui est utilisé (gratuit)

| Rôle | Service | Limite gratuite |
|---|---|---|
| Agents (texte, vision, écoute, visionnage de vidéos YouTube) | Gemini (Google AI Studio) | quota gratuit quotidien, modèles de secours |
| Voix off | Gemini TTS (voix Charon imposée), secours Microsoft Edge | — |
| Images IA, portraits du Gardien, transcription | Cloudflare Workers AI (FLUX.2, Whisper) | 10 000 neurones/jour (budget suivi, réserve pour les vidéos) |
| Vraies vidéos et photos | Pexels, Pixabay | clés gratuites |
| Archives historiques | Wikimedia Commons | licences libres filtrées, crédits automatiques |
| Musique | incompetech (Kevin MacLeod, CC BY) | crédit automatique |
| Publication, playlists, statistiques, recherche de concurrents | YouTube Data API v3 + Analytics | quota quotidien |
| Calcul et montage | GitHub Actions + ffmpeg | illimité (dépôt public) |

## Les agents (dossier `prompts/`)

**Vidéos longues** : veilleur_long → programmateur_long → architecte (plan, structure imposée) → redacteur
(le Gardien parle à la 1re personne, choisit ses postures) → verificateur → directeur_voix_long → controle_voix →
documentaliste → controle_medias → controle_image → monteur_long → miniaturiste → controle_miniature (A/B) →
community_manager_long → controle_final_long.

**Shorts** : veilleur → programmateur → scenariste → verificateur → directeur_voix → controle_voix →
directeur_artistique → controle_image → monteur → controle_final → community_manager.

**Apprentissage** (tous les agents reçoivent identité + carnet de leçons + stratégie + connaissances) :

- **Relanceur** (après chaque vidéo longue, 48 à 120 h) : si elle démarre moins bien que les autres, nouveau
  titre et miniature B.
- **Bilan du dimanche soir** (`bilan.yml`, lancé à l'issue du Short du dimanche) : statistiques réelles (vues, heures, rétention, sources de trafic,
  progression vers la monétisation) → **Autopsie** (regarde la meilleure et la moins bonne vidéo) → **Coach**
  (étudie les vidéos qui expliquent comment faire grandir une chaîne) → **Décortiqueur** (regarde les débuts des
  vidéos concurrentes qui cartonnent) → **Stratège** (stratégie de la semaine + règles apprises) → Telegram.
- **Expert algorithme YouTube** (bilan du dimanche soir, ou outil `algorithme`) : lit ce que l'algorithme « voit » de chaque
  vidéo (vues engagées, heures réelles, surfaces, recherche, vidéos voisines, vitesse, impressions et clic) avec un
  savoir officiel daté (`data/connaissances/algorithme.json`), puis donne des consignes à chaque agent.
- **Carnet de leçons** `data/lecons.json` : règles prouvées par les chiffres et erreurs corrigées, jamais refaites.

## Garde-fous automatiques

- Faits vérifiés avant publication (2 tours de correction), sources Wikipédia sous la vidéo.
- Voix écoutée deux fois (agent + transcription) ; une seule voix du début à la fin d'une vidéo longue.
- Chaque image IA est regardée ; les ratées sont refaites. Contrôle final technique et visuel avant envoi.
- Budget Cloudflare suivi au neurone près, y compris pour les portraits du Gardien (réserve pour le Short du jour).
- Jusqu'à une semaine d'avance, construite avec le rab des quotas (`pipeline/calendrier.py`) : une panne ne coûte
  plus une publication ; lancements sans doublon ; vérification que la vidéo est publique à son heure.
- IA déclarée (« contenu modifié ou synthétique ») et Gardien présenté comme personnage fictif.
- Les simulations n'écrivent jamais dans `data/` (tout va dans `sortie/simulation/`).

## Commandes

```bash
python main.py video          # un Short (créneau du moment)
python main.py longue         # la vidéo longue du jour (si c'est un jour prévu)
python main.py bilan          # bilan de la semaine (stats, concurrents, stratégie, Telegram)
python main.py message        # envoie data/bilan/message.md sur Telegram
python main.py diagnostic     # teste chaque clé et service pour de vrai
python main.py test           # Short complet en simulation, rien n'est appelé
python main.py test-longue    # vidéo longue complète en simulation
python tests/test_pannes.py   # répétitions avec pannes provoquées (une seule exécution à la fois)
python main.py gardien --nouvelles [--vertical]          # portraits des postures qui n'en ont pas encore
python main.py adopter-gardien 7 --seulement a,b [--vertical]   # range les bons portraits comme officiels
```

Sur GitHub : onglet **Actions** → « Outils » → Run workflow → choisir l'action (diagnostic, test, test-longue,
test-pannes, gardien-postures, gardien-vertical, bilan, message).

## Réglages

Tout est dans `config.yaml` (modifiable sur GitHub, icône crayon) : jours et heures, objectif, identité et
postures du Gardien, séries, structures, concurrents suivis, relance, budgets. Les secrets (clés) sont dans
Settings → Secrets and variables → Actions : `GEMINI_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`,
`PEXELS_API_KEY`, `PIXABAY_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
et, en option, `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID` (alertes et bilans sur ton téléphone).

Installation : voir `INSTALL_CLAUDE.md` (Claude la fait dans ton navigateur).
