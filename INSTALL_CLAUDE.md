# Installation — procédure pour Claude (dans le navigateur d'Anthony)

Claude fait tout dans le navigateur (Claude in Chrome ou navigateur de l'app Claude), connecté aux comptes
d'Anthony. Anthony n'intervient que pour : taper un mot de passe, valider une connexion Google,
donner un code reçu par SMS. Ne jamais lui demander autre chose.

Règles : un seul compte Google pour tout (celui de la chaîne). Noter chaque clé directement dans les secrets
GitHub (étape 8), jamais dans un fichier ni dans la conversation. Tout est gratuit : refuser toute offre
payante, ne jamais saisir de carte bancaire, ne jamais activer la facturation Google Cloud.

## 1. GitHub (hébergement + calcul, gratuit en dépôt public)
1. github.com : se connecter (ou créer le compte avec Anthony).
2. github.com/new : dépôt **public** `pilote-youtube`, sans README.
3. Envoyer le code : depuis la session Claude (GitHub relié dans les réglages de claude.ai) avec `add_repo`
   en accès `push`, puis `git push`. Si GitHub refuse les fichiers `.github/workflows/*.yml`
   (permission « workflows »), les créer à la main : Add file → Create new file → coller le contenu.
4. Onglet Actions : accepter l'activation des workflows si GitHub le demande.

## 2. Gemini (agents + voix)
1. aistudio.google.com/apikey → Create API key (nouveau projet). Ne pas activer la facturation.
2. Secret `GEMINI_API_KEY`.

## 3. Cloudflare Workers AI (images IA + transcription)
1. dash.cloudflare.com/sign-up (offre Free).
2. Account ID : page d'accueil du compte (ou Workers & Pages → colonne de droite) → secret `CF_ACCOUNT_ID`.
3. Profil → API Tokens → Create Token → modèle **Workers AI** → Continue → Create → secret `CF_API_TOKEN`.

## 4. Vraies vidéos et photos
1. pexels.com : créer un compte → pexels.com/api → demander une clé (projet : « chaîne YouTube
   éducative, montage automatique avec crédit ») → secret `PEXELS_API_KEY`.
2. pixabay.com : créer un compte → pixabay.com/api/docs → la clé apparaît dans la section « Parameters »
   → secret `PIXABAY_API_KEY`.

## 5. YouTube : chaîne et validation par téléphone
1. youtube.com : créer la chaîne si besoin (nom, photo, bannière : Claude peut les générer).
2. youtube.com/verify : validation par SMS → **demander le code à Anthony**. Débloque les miniatures
   personnalisées et les vidéos de plus de 15 min.

## 6. Google Cloud : autorisation de publier (gratuit, sans facturation)
1. console.cloud.google.com → nouveau projet `pilote-youtube`.
2. APIs & Services → Library : activer **YouTube Data API v3** et **YouTube Analytics API**.
3. Google Auth Platform → Get started : nom `Pilote YouTube`, e-mail d'assistance = le compte,
   audience **External**, e-mail de contact → Create.
4. Audience → **Publish app** → « In production ». (En mode « Testing », l'autorisation expirerait au bout
   de 7 jours.) L'application reste « non validée » : c'est normal pour un usage personnel.
5. Clients → Create client → type **Web application** → Authorized redirect URIs :
   `https://developers.google.com/oauthplayground` → Create → secrets `YT_CLIENT_ID` et `YT_CLIENT_SECRET`.
6. developers.google.com/oauthplayground → roue dentée → cocher « Use your own OAuth credentials » → coller
   l'ID et le secret.
7. Step 1, champ « Input your own scopes », coller :
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly`
   → Authorize APIs → choisir le compte **et la chaîne** → « Google n'a pas validé cette application » →
   Paramètres avancés → Accéder à Pilote YouTube → tout autoriser.
8. Step 2 → Exchange authorization code for tokens → copier le **Refresh token** → secret `YT_REFRESH_TOKEN`.

## 7. Alertes sur le téléphone (facultatif, recommandé)
1. Telegram → @BotFather → /newbot → secret `TELEGRAM_BOT_TOKEN`.
2. Anthony envoie « bonjour » au bot ; ouvrir `https://api.telegram.org/bot<TOKEN>/getUpdates` → `chat.id`
   → secret `TELEGRAM_CHAT_ID`.

## 8. Secrets GitHub
Dépôt → Settings → Secrets and variables → Actions → New repository secret, un par clé :
`GEMINI_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`, `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `YT_CLIENT_ID`,
`YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (+ `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`).

## 9. Vérifications (dans cet ordre)
1. Actions → **Outils** → Run workflow → `diagnostic`. Lire le rapport (fichier `diagnostic.json` dans les
   artefacts) : tout doit être ✅. La ligne « YouTube envoi public autorisé » fait un envoi d'essai
   non répertorié de 2 s, puis le supprime.
2. Outils → `test-longue`, puis `test-pannes` : doivent réussir.
3. Actions → **Pilote YouTube** → Run workflow → `short` : première vraie vidéo. Vérifier sur la chaîne
   qu'elle est publique (ou programmée), avec miniature et description.
4. Le lendemain, vérifier que les lancements programmés ont tourné (onglet Actions).

## 10. Seulement si le diagnostic dit « YouTube a forcé la vidéo d'essai en private »
YouTube exige alors l'audit gratuit du projet : support.google.com/youtube/contact/yt_api_form.
Remplir : usage interne, une seule chaîne (la sienne), publication automatique de ses propres vidéos,
aucune donnée d'autres utilisateurs. Joindre des captures du dépôt GitHub et d'une vidéo produite.
En attendant la réponse (quelques jours à quelques semaines), le pilote continue de fabriquer ; passer
`publication.publier: false` dans `config.yaml` pour garder les vidéos dans GitHub au lieu de les envoyer.

## 11. Personnalisation de la chaîne (YouTube Studio → Personnalisation, fait le 29/11/2026)
- Photo de profil : `assets/chaine/avatar.jpg` (le Gardien) ; bannière : `assets/chaine/banniere.jpg` ;
  filigrane : `assets/chaine/filigrane.png`, affiché pendant toute la vidéo.
- Description : présentation du Gardien + mention « personnage fictif, voix et illustrations IA ».
- Paramètres → Chaîne : pays France (obligatoire pour la monétisation), mots-clés, audience « non conçue pour
  les enfants », doublage automatique activé (audiences étrangères).
- Les portraits du Gardien se régénèrent avec Outils → `gardien-postures` / `gardien-vertical`, puis
  `python main.py adopter-gardien 7 --seulement …` après avoir regardé `assets/gardien/candidats/planche_*.jpg`.

## Entretien (rien à faire normalement)
- Chaque dimanche soir, le bilan automatique envoie les chiffres sur Telegram (progression vers la monétisation).
- GitHub désactive les tâches programmées d'un dépôt public sans activité pendant 60 jours :
  l'historique est commité à chaque vidéo, ce qui suffit.
- Si une clé est révoquée, l'alerte Telegram le signale : refaire l'étape concernée puis la 9.1.
