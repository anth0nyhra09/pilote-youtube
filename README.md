# Pilote YouTube — chaîne 100 % automatique et gratuite

Une équipe de 24 agents IA fabrique et publie seule, chaque semaine :

- **3 vidéos longues** (16:9, 8 à 12 min, chapitres, miniature, sous-titres) les mardis, jeudis et samedis à 17 h 30 ;
- **14 Shorts** (2 par jour, 12 h 30 et 18 h 30). Le Short de 18 h 30 d'un jour de vidéo longue en est la bande-annonce.

Tout tourne sur GitHub Actions (gratuit pour un dépôt public). Coût : **0 €**.

## Ce qui est utilisé (gratuit)

| Rôle | Service | Limite gratuite |
|---|---|---|
| Agents (texte, recherche Google, vision, écoute) | Gemini (Google AI Studio) | quota gratuit quotidien, modèles de secours |
| Voix off | Gemini TTS, secours Microsoft Edge | — |
| Images IA, transcription mot à mot | Cloudflare Workers AI (FLUX.2, Whisper) | 10 000 neurones/jour (budget suivi) |
| Vraies vidéos et photos | Pexels, Pixabay | clés gratuites |
| Archives historiques | Wikimedia Commons | licences libres filtrées, crédits automatiques |
| Musique | incompetech (Kevin MacLeod, CC BY) | crédit automatique |
| Publication, statistiques, rétention | YouTube Data API v3 + Analytics | 100 envois/jour |
| Calcul et montage | GitHub Actions + ffmpeg | illimité (dépôt public) |

## Les agents (dossier `prompts/`)

**Vidéos longues** : veilleur_long (actu et tendances) → programmateur_long → architecte (plan en chapitres) →
redacteur (un chapitre à la fois) → verificateur (faits, avec recherche Google) → directeur_voix_long →
controle_voix (écoute) → documentaliste (vraie vidéo, archive ou image IA pour chaque plan) → controle_medias
(regarde les candidats) → controle_image → monteur_long (mouvements, transitions, textes à l'écran) →
miniaturiste → controle_miniature (duel A/B) → community_manager_long → controle_final_long (regarde la vidéo).

**Shorts** : veilleur → programmateur → scenariste → verificateur → directeur_voix → controle_voix →
directeur_artistique → controle_image → monteur → controle_final → community_manager.

**Pilotage** : analyste (lit vues, likes et rétention, oriente les formats).

## Garde-fous automatiques

- Faits vérifiés avant publication (2 tours de correction).
- Voix écoutée deux fois : par un agent (ton, erreurs) et par transcription (mots sautés ou déformés → nouvelle prise).
- Une seule voix du début à la fin d'une vidéo longue (si Gemini lâche en route, tout passe en voix de secours).
- Chaque image IA est regardée ; les ratées sont refaites. Les médias réels sont choisis sur planche.
- Contrôle final technique (durée, 1080p) et visuel avant envoi : une vidéo ratée n'est pas publiée.
- Budget Cloudflare suivi au neurone près ; si le quota d'images est épuisé, bascule sur les vraies vidéos.
- Lancements de rattrapage : rien n'est publié en double.
- Après publication, vérification que la vidéo est bien publique à son heure (alerte sinon).

## Commandes

```bash
python main.py video          # un Short (créneau du moment)
python main.py longue         # la vidéo longue du jour (si c'est un jour prévu)
python main.py diagnostic     # teste chaque clé et service pour de vrai (dont un envoi d'essai supprimé aussitôt)
python main.py test           # Short complet en simulation, rien n'est appelé
python main.py test-longue    # vidéo longue complète en simulation
python tests/test_pannes.py   # 7 répétitions avec pannes provoquées
```

Sur GitHub : onglet **Actions** → « Outils » → Run workflow → choisir l'action.

## Réglages

Tout est dans `config.yaml` (modifiable sur GitHub, icône crayon) : jours et heures, durée visée,
formats, nombre d'images IA, budgets. Les secrets (clés) sont dans
Settings → Secrets and variables → Actions : `GEMINI_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`,
`PEXELS_API_KEY`, `PIXABAY_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
et, en option, `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID` (alertes sur ton téléphone).

Installation : voir `INSTALL_CLAUDE.md` (Claude la fait dans ton navigateur).
