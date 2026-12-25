"""Accès à Gemini (offre gratuite de Google AI Studio) pour tous les agents : texte, vision, écoute, voix."""
from __future__ import annotations

import base64
import io
import os
import re
import threading
import time
import wave
from pathlib import Path

import requests

from .config import CleRefusee, Compteur, QuotaEpuise, extract_json, extract_json_tronque, log, mock_mode, secret

_VERROU_QUOTAS = threading.Lock()

BASE = "https://generativelanguage.googleapis.com/v1beta/models"
GITHUB_MODELS = "https://models.github.ai/inference/chat/completions"
# 21/12 (Anthony : « trouve un plan B au quota Gemini, efficace et fiable »). Fournisseurs gratuits SANS carte bancaire, au format
# OpenAI ; chacun n'existe que si son secret GitHub est posé (sinon il est ignoré). Préfixe du modèle = fournisseur.
# Cloudflare (déjà là) n'est PAS retenu pour le texte : ses 10 000 neurones/jour sont réservés aux images (≈ 7 500 par jour).
COMPAT = {"mistral": ("https://api.mistral.ai/v1/chat/completions", "MISTRAL_API_KEY"),
          "cerebras": ("https://api.cerebras.ai/v1/chat/completions", "CEREBRAS_API_KEY"),
          "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
          "cloudflare": ("https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1/chat/completions", "CF_API_TOKEN")}
_DERNIER_APPEL: dict[str, float] = {}
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".wav": "audio/wav", ".mp3": "audio/mp3"}


# 12/12 : un 429 « du jour » ne vaut pas jusqu'au lendemain. Les 5 bons modèles « épuisés » entre 9 h 46 et 10 h 35
# répondaient tous à 12 h 02 (outil modeles) : on les réessaie après ce délai au lieu de perdre la journée.
REPRISE_APRES_H = 2


def epuises_actifs(q: dict, maintenant=None) -> set[str]:
    """Modèles d'un fichier de quotas signalés épuisés depuis moins de REPRISE_APRES_H heures."""
    import datetime as _dt

    maintenant = maintenant or _dt.datetime.now(_dt.timezone.utc)
    depuis, actifs = q.get("epuises_a") or {}, set()
    for m in q.get("epuises") or []:
        try:
            if maintenant - _dt.datetime.fromisoformat(depuis[m]) < _dt.timedelta(hours=REPRISE_APRES_H):
                actifs.add(m)
        except (KeyError, TypeError, ValueError):
            continue
    return actifs


MUET_APRES_H = 6  # 21/12 : un modèle « sans réponse » est écarté pour ce délai, tous workflows (gemini-4-hydrogen : 3 × 90 s par run)


def muets_actifs(q: dict, maintenant=None) -> set[str]:
    """Modèles d'un fichier de quotas notés muets (aucune réponse dans le délai) depuis moins de MUET_APRES_H heures."""
    import datetime as _dt

    maintenant = maintenant or _dt.datetime.now(_dt.timezone.utc)
    actifs = set()
    for m, quand in (q.get("muets") or {}).items():
        try:
            if maintenant - _dt.datetime.fromisoformat(quand) < _dt.timedelta(hours=MUET_APRES_H):
                actifs.add(m)
        except (TypeError, ValueError):
            continue
    return actifs


class Gemini:
    depannage = False  # 14/12 : posé par le Short du soir seulement (exigences.depannage)

    def __init__(self, cfg: dict, compteur: Compteur):
        self.cfg = cfg
        self.compteur = compteur
        self.cle = None if mock_mode() else secret("GEMINI_API_KEY")
        # secours (Anthony, 30/11 : plus de marge sans perdre en qualité) : jeton GitHub fourni par Actions
        self.jeton_github = None if mock_mode() else secret("GITHUB_TOKEN", required=False)
        self.echecs_voix: dict[str, int] = {}
        self.echecs_texte: dict[str, int] = {}
        self.morts: set[str] = set()  # modèles indisponibles ou à court de quota pendant ce run
        self.lite_fort: set[str] = set()  # 17/12 : agents « forts » servis par un modèle lite → relecture de Claude
        self.morts_recherche: set[str] = set()  # modèles dont la recherche Google est refusée (quota gratuit)
        self.quotas = {"fenetre": self._fenetre(), "appels": {}, "epuises": []}
        self._charger_quotas()

    # ------------------------------------------------------------------ Gardien des quotas (30/11)
    # Les quotas/jour Gemini repartent à minuit heure du Pacifique (9 h à Paris). Chaque workflow écrit son propre
    # fichier data/quotas/<workflow>.json (jamais deux écritures concurrentes du même fichier → pas de conflit git) ;
    # au démarrage, on relit tous les fichiers de la même fenêtre : un modèle déjà épuisé n'est plus essayé
    # (chaque essai inutile coûte des pauses de 20 s et des requêtes).
    @staticmethod
    def _fenetre() -> str:
        import datetime as _dt
        from zoneinfo import ZoneInfo

        return _dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()

    def _fichier_quotas(self) -> Path:
        import os

        from .config import DATA

        nom = re.sub(r"[^a-z0-9]+", "_", (os.environ.get("GITHUB_WORKFLOW") or "local").lower()).strip("_") or "local"
        return DATA / "quotas" / f"{nom}.json"

    def _charger_quotas(self) -> None:
        if mock_mode():
            return
        import json

        try:
            dossier = self._fichier_quotas().parent
            for f in dossier.glob("*.json") if dossier.exists() else []:
                try:
                    q = json.loads(f.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001  (audit n°5 : un fichier abîmé n'efface pas les autres)
                    continue
                if f == self._fichier_quotas():  # 21/12 : les limites observées survivent à la remise à zéro de 9 h
                    self.quotas.setdefault("limites", {}).update(q.get("limites") or {})
                self.morts |= muets_actifs(q)
                if f == self._fichier_quotas() and q.get("muets"):
                    self.quotas["muets"] = q["muets"]
                if q.get("fenetre") != self.quotas["fenetre"]:
                    continue
                if f == self._fichier_quotas():
                    self.quotas = {**self.quotas, **q}
                self.morts |= epuises_actifs(q) | muets_actifs(q)
            if self.morts:
                log(f"  gardien des quotas : déjà épuisés aujourd'hui → {', '.join(sorted(self.morts))}")
        except Exception as e:  # noqa: BLE001
            log(f"  ! gardien des quotas : lecture impossible ({str(e)[:80]})")

    def _appels_autres_workflows(self, model: str) -> int:
        import json

        n = 0
        try:
            propre = self._fichier_quotas()
            for f in propre.parent.glob("*.json"):
                if f == propre:
                    continue
                try:
                    q = json.loads(f.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                if q.get("fenetre") == self._fenetre():
                    n += int((q.get("appels") or {}).get(model, 0))
        except Exception:  # noqa: BLE001
            pass
        return n

    def _noter(self, model: str, epuise: bool = False) -> None:
        if mock_mode():
            return
        import json

        from .config import sur_disque

        try:
            with _VERROU_QUOTAS:  # audit n°5 : plusieurs fils écrivent ce fichier en même temps
                if self.quotas.get("fenetre") != self._fenetre():
                    self.quotas = {"fenetre": self._fenetre(), "appels": {}, "epuises": [],
                                   "limites": self.quotas.get("limites", {})}
                if epuise:
                    # 21/12 : la limite réelle du modèle = tous les appels du jour (tous workflows) au moment où il se déclare épuisé.
                    # Le 21/12, gemini-3.8-flash et 3.7-flash étaient épuisés après 1 et 3 appels, pas 18 : le budget fort réel est ≈ 35/jour.
                    total = self.quotas["appels"].get(model, 0) + self._appels_autres_workflows(model)
                    if total > 0:
                        self.quotas.setdefault("limites", {})[model] = total
                        self.quotas.setdefault("limites_fenetre", {})[model] = self._fenetre()  # limite EXACTE pour ce jour seulement
                    if model not in self.quotas["epuises"]:
                        self.quotas["epuises"].append(model)
                    import datetime as _dt

                    self.quotas.setdefault("epuises_a", {})[model] = _dt.datetime.now(_dt.timezone.utc).isoformat(
                        timespec="seconds")
                else:
                    self.quotas["appels"][model] = self.quotas["appels"].get(model, 0) + 1
                sur_disque(self._fichier_quotas()).write_text(json.dumps(self.quotas, ensure_ascii=False, indent=1),
                                                              encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass

    def _noter_muet(self, model: str) -> None:
        """21/12 : écrit dans le fichier de quotas qu'un modèle ne répond plus (voir `muets_actifs`)."""
        if mock_mode():
            return
        import datetime as _dt
        import json

        from .config import sur_disque

        try:
            with _VERROU_QUOTAS:
                self.quotas.setdefault("muets", {})[model] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
                sur_disque(self._fichier_quotas()).write_text(json.dumps(self.quotas, ensure_ascii=False, indent=1),
                                                              encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass

    @classmethod
    def forts_epuises(cls, cfg: dict, epuises: set[str]) -> bool:
        """12/12 : plus un seul modèle fort aujourd'hui → aucune vidéo ne peut être écrite ni contrôlée."""
        forts = [m for m in cfg["modeles"]["texte"] if not cls.faible(m)]
        return bool(forts) and all(m in epuises for m in forts)

    def economiser(self, agent: str) -> bool:
        """Agent facultatif + 2 meilleurs modèles texte épuisés → on le saute pour garder le quota aux vidéos."""
        fac = (self.cfg.get("quotas") or {}).get("facultatifs") or []
        meilleurs = self.cfg["modeles"]["texte"][:2]
        return agent in fac and all(m in self.morts for m in meilleurs)

    # ------------------------------------------------------------------ bas niveau
    def _post(self, model: str, body: dict, timeout: int = 300) -> dict:
        """Un appel generateContent, avec gestion fine des quotas gratuits."""
        for essai in range(4):
            try:
                r = requests.post(f"{BASE}/{model}:generateContent", json=body, timeout=(15, timeout),
                                  headers={"x-goog-api-key": self.cle})
            except requests.exceptions.ReadTimeout as e:
                # 12/12 : la demande est arrivée chez Google et compte dans le quota du jour (≈ 20 par modèle).
                # Renvoyée 3 fois après 150 s, elle avait vidé tous les bons modèles avec un seul Short : on attend
                # plus longtemps, UNE fois, puis on passe au modèle suivant.
                self._noter(model)
                raise RuntimeError(f"{model} : pas de réponse en {timeout} s (demande comptée, pas renvoyée)") from e
            except requests.RequestException as e:
                if essai == 3:
                    raise
                log(f"  ! réseau Gemini ({type(e).__name__}), nouvel essai")
                time.sleep(4 * (essai + 1))
                continue
            if r.status_code == 200:
                return r.json()
            txt = r.text[:600]
            if r.status_code in (401, 403) or "API key not valid" in txt or "API_KEY_INVALID" in txt:
                raise CleRefusee(f"Gemini refuse la clé (HTTP {r.status_code}) : {txt[:200]}")
            if r.status_code == 404 or "is not found" in txt or "not supported" in txt:
                raise QuotaEpuise(f"{model} indisponible")
            if r.status_code == 429 and body.get("tools") and essai >= 1:
                # la recherche Google a son propre quota gratuit : inutile d'attendre des minutes
                raison = re.sub(r"\s+", " ", txt)[:220]
                raise QuotaEpuise(f"{model} : recherche Google refusée ({raison})")
            if r.status_code == 429:
                if "PerDay" in txt or "per day" in txt.lower() or "limit: 0" in txt:
                    detail = re.findall(r'"quota(?:Id|Value)":\s*"([^"]+)"', r.text)[:4]  # 12/12 : quel quota ?
                    raise QuotaEpuise(f"{model} : quota gratuit du jour épuisé ({' '.join(detail) or 'non précisé'})")
                m = re.search(r'"retryDelay":\s*"(\d+)', txt)
                attente = min(int(m.group(1)) + 2 if m else 20 * (essai + 1), 70)
                log(f"  ⏳ {model} : limite par minute, pause {attente}s")
                time.sleep(attente)
                continue
            if r.status_code >= 500:
                time.sleep(5 * (essai + 1))
                continue
            raise RuntimeError(f"Gemini HTTP {r.status_code} : {txt}")
        raise RuntimeError(f"{model} : pas de réponse après plusieurs essais")

    @staticmethod
    def _texte(resp: dict) -> str:
        cands = resp.get("candidates") or []
        if not cands:
            raise RuntimeError(f"réponse vide ({resp.get('promptFeedback', {}).get('blockReason', '?')})")
        parts = (cands[0].get("content") or {}).get("parts") or []
        txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not txt.strip():
            raise RuntimeError(f"réponse sans texte (fin : {cands[0].get('finishReason')})")
        return txt

    def _chaine(self, liste: str, agent: str = "") -> list[str]:
        exclus = self.morts | (self.morts_recherche if liste == "recherche" else set())
        modeles = list(self.cfg["modeles"][liste])
        if liste == "texte":  # secours : seulement quand tous les Gemini sont épuisés ou en panne
            modeles += [m for m in self.cfg["modeles"].get("secours", []) if m not in modeles]
            modeles += [m for m in self.cfg["modeles"].get("externes") or [] if m not in modeles]
            # 21/12 (audit : « Gemini fort = vérité + vision ; l'externe écrit ») : les ÉCRIVAINS (architecte, scénariste, rédacteur :
            # 8 à 25 appels forts par longue) passent d'abord par un externe VALIDÉ (outil « secours »), Gemini fort ensuite ;
            # le quota Gemini fort est gardé aux vérificateurs et aux contrôles, qui ne vont jamais chez un externe.
            if agent in (self.cfg["modeles"].get("agents_ecrivains") or []):
                fe = [m for m in self.cfg["modeles"].get("forts_externes") or [] if m not in exclus]
                modeles = fe + [m for m in modeles if m not in fe]
            if agent in (self.cfg["modeles"].get("agents_lite_dabord") or []):
                # 17/12 (Anthony) : les ≈ 20 requêtes par jour de chaque modèle fort sont gardées aux agents forts
                rang = lambda m: 0 if "lite" in m else 1 if self.secours(m) else 2
                modeles.sort(key=rang)
        return [m for m in modeles if m not in exclus and not (self.externe(m) and not self.cle_externe(m))]

    # ------------------------------------------------------------------ modèles de secours (texte seul)
    @staticmethod
    def externe(model: str) -> bool:
        """« mistral:… », « cerebras:… », « groq:… » : fournisseur externe gratuit (plan B du quota Gemini)."""
        return ":" in model and model.split(":", 1)[0] in COMPAT

    @staticmethod
    def cle_externe(model: str) -> str | None:
        return (os.environ.get(COMPAT[model.split(":", 1)[0]][1]) or "").strip() or None

    @classmethod
    def secours(cls, model: str) -> bool:
        return model.startswith(("gemma", "github:")) or cls.externe(model)

    @classmethod
    def faible(cls, model: str) -> bool:
        """11/12 : modèle « lite » ou de secours. Interdit aux agents qui écrivent ou vérifient les faits
        (`modeles.agents_forts`) : le Short Concorde écrit par 3.5-flash-lite disait « vingt ans de service » pour 27."""
        return "lite" in model or cls.secours(model)

    def _gemma(self, model: str, system: str, user: str, json_mode: bool, temperature: float) -> str:
        """Gemma via la même clé Gemini (quota séparé, bien plus large). Gemma ne prend ni consigne système ni mode
        JSON forcé : tout passe dans le message, le JSON est relu par extract_json comme d'habitude."""
        consigne = "\n\nRéponds UNIQUEMENT avec le JSON demandé, sans aucun texte autour." if json_mode else ""
        body = {"contents": [{"role": "user", "parts": [{"text": f"{system}\n\n---\n\n{user}{consigne}"}]}],
                "generationConfig": {"temperature": temperature}}
        return self._texte(self._post(model, body))

    def _github(self, model: str, system: str, user: str, json_mode: bool, temperature: float) -> str:
        """GitHub Models (gratuit avec le jeton GitHub Actions, permission models: read)."""
        if not self.jeton_github:
            raise QuotaEpuise(f"{model} : pas de jeton GitHub (permission models: read)")
        body: dict = {"model": model.split(":", 1)[1], "temperature": temperature,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        for essai in range(3):
            try:
                r = requests.post(GITHUB_MODELS, json=body, timeout=(15, 180), allow_redirects=False,
                                  headers={"Authorization": f"Bearer {self.jeton_github}",
                                           "Accept": "application/vnd.github+json",
                                           "X-GitHub-Api-Version": "2022-11-28"})
            except requests.RequestException:
                if essai == 2:
                    raise
                time.sleep(5)
                continue
            if r.status_code == 200:
                try:
                    d = r.json()
                except ValueError:
                    raise RuntimeError(f"réponse illisible ({r.headers.get('content-type')}, {r.url}) : {r.text[:120]!r}")
                txt = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                if not txt.strip():
                    raise RuntimeError("réponse vide")
                return txt
            if r.status_code in (301, 302, 307, 308, 401, 403, 404):
                raise QuotaEpuise(f"{model} indisponible (HTTP {r.status_code})")
            if r.status_code == 429:
                raise QuotaEpuise(f"{model} : limite gratuite atteinte")
            if r.status_code == 413 or "tokens_limit" in r.text:
                raise RuntimeError(f"{model} : demande trop longue pour l'offre gratuite")
            if r.status_code >= 500:
                time.sleep(5 * (essai + 1))
                continue
            raise RuntimeError(f"GitHub Models HTTP {r.status_code} : {r.text[:200]}")
        raise RuntimeError(f"{model} : pas de réponse")

    def _externe(self, model: str, system: str, user: str, json_mode: bool, temperature: float) -> str:
        """Fournisseur gratuit externe au format OpenAI (plan B, 21/12). Limite atteinte ou clé refusée = modèle suivant ;
        jamais une panne du run."""
        prefixe, nom = model.split(":", 1)
        url, _ = COMPAT[prefixe]
        url = url.replace("{acc}", (os.environ.get("CF_ACCOUNT_ID") or "").strip())
        cle = self.cle_externe(model)
        if not cle:
            raise QuotaEpuise(f"{model} : pas de clé {COMPAT[prefixe][1]}")
        consigne = "\n\nRéponds UNIQUEMENT avec le JSON demandé, sans aucun texte autour." if json_mode else ""
        body: dict = {"model": nom, "temperature": min(temperature, 1.0),
                      "messages": [{"role": "system", "content": system + consigne}, {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        if prefixe == "cloudflare":
            body["max_tokens"] = 8000  # 22/12 : la valeur par défaut coupait la réponse au milieu
        for essai in range(3):
            attente = 1.2 - (time.time() - _DERNIER_APPEL.get(prefixe, 0))  # offres gratuites : ≈ 1 requête/s
            if attente > 0:
                time.sleep(attente)
            _DERNIER_APPEL[prefixe] = time.time()
            try:
                r = requests.post(url, json=body, timeout=(15, 180), headers={"Authorization": f"Bearer {cle}"})
            except requests.RequestException:
                if essai == 2:
                    raise
                time.sleep(5)
                continue
            if r.status_code == 200:
                try:
                    msg = (r.json().get("choices") or [{}])[0].get("message") or {}
                except ValueError:
                    raise RuntimeError(f"réponse illisible ({r.headers.get('content-type')}) : {r.text[:120]!r}")
                txt = msg.get("content") or ""
                if isinstance(txt, list):  # certains modèles renvoient des blocs
                    txt = "".join(b.get("text", "") for b in txt if isinstance(b, dict))
                if not txt.strip():
                    raise RuntimeError("réponse vide")
                return txt
            if r.status_code in (401, 402, 403, 404):
                # 22/12 : le motif du fournisseur, sans rien qui ressemble à une clé (il finit dans un fichier du dépôt)
                motif = re.sub(r"[A-Za-z0-9_\-]{16,}", "…", str(r.text or "").replace(cle, "…"))
                raise QuotaEpuise(f"{model} indisponible (HTTP {r.status_code}) {' '.join(motif.split())[:100]}".rstrip())
            if r.status_code == 400 and json_mode and "response_format" in body:
                body.pop("response_format")  # modèle sans mode JSON forcé : la consigne du message suffit
                continue
            if r.status_code == 429:
                attente = float(r.headers.get("retry-after") or 0) if str(r.headers.get("retry-after") or "").replace(".", "").isdigit() else 0
                if 0 < attente <= 20 and essai < 2:
                    time.sleep(attente)
                    continue
                raise QuotaEpuise(f"{model} : limite gratuite atteinte du jour")
            if r.status_code >= 500:
                time.sleep(5 * (essai + 1))
                continue
            raise RuntimeError(f"{model} HTTP {r.status_code} : {r.text[:200]}")
        raise RuntimeError(f"{model} : pas de réponse")

    # ------------------------------------------------------------------ agents
    def ask(self, agent: str, system: str, user: str, *, web: bool = False, json_mode: bool = True,
            fichiers: list[Path] | None = None, temperature: float = 0.9,
            videos: list[tuple[str, int, int]] | None = None) -> str:
        """videos : vidéos YouTube publiques à faire regarder au modèle [(url, début_s, fin_s)]."""
        if mock_mode():
            from .mock import fake_llm

            return fake_llm(agent, user)

        parts: list[dict] = []
        for url, debut, fin in videos or []:
            parts.append({"fileData": {"fileUri": url},
                          "videoMetadata": {"startOffset": f"{int(debut)}s", "endOffset": f"{int(fin)}s"}})
        for p in fichiers or []:
            p = Path(p)
            parts.append({"inlineData": {"mimeType": MIME.get(p.suffix.lower(), "application/octet-stream"),
                                         "data": base64.b64encode(p.read_bytes()).decode()}})
        parts.append({"text": user})
        import datetime as _dt
        jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                "novembre", "décembre"]
        d = _dt.date.today()
        date_fr = f"{jours[d.weekday()]} {d.day} {mois[d.month - 1]} {d.year}"
        system = (f"Date du jour : {date_fr}. Tes connaissances peuvent s'arrêter avant cette date : un fait n'est "
                  f"jamais faux simplement parce qu'il est récent ou que tu ne le connais pas.\n\n{system}")
        body: dict = {"systemInstruction": {"parts": [{"text": system}]},
                      "contents": [{"role": "user", "parts": parts}],
                      "generationConfig": {"temperature": temperature}}
        if videos:
            body["generationConfig"]["mediaResolution"] = "MEDIA_RESOLUTION_LOW"
        if web:
            body["tools"] = [{"google_search": {}}]
        elif json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        if self.economiser(agent):
            raise QuotaEpuise(f"{agent} sauté pour économiser le quota (meilleurs modèles épuisés)")
        m_cfg = self.cfg.get("modeles") or {}
        fort = agent in m_cfg.get("agents_forts", []) and not self.depannage
        lite_permis = agent not in m_cfg.get("agents_jamais_lite", ["verificateur"])
        derniere = None
        for model in self._chaine("recherche" if web else "texte", agent):
            if self.secours(model) and (fichiers or videos):
                continue  # les secours ne lisent ni image, ni son, ni vidéo : ces agents restent sur Gemini
            # 21/12 : un externe validé par l'outil « secours » peut ÉCRIRE (agents_ecrivains), jamais vérifier ni contrôler
            valide = model in (m_cfg.get("forts_externes") or []) and agent in (m_cfg.get("agents_ecrivains") or [])
            if fort and self.faible(model) and not valide and (self.secours(model) or not lite_permis):
                continue  # 11/12 : jamais Gemma pour un agent fort, jamais de modèle faible pour vérifier les faits
            try:
                if model.startswith("github:"):
                    txt = self._github(model, system, user, json_mode, temperature)
                elif self.externe(model):
                    txt = self._externe(model, system, user, json_mode, temperature)
                elif self.secours(model):
                    txt = self._gemma(model, system, user, json_mode, temperature)
                else:
                    txt = self._texte(self._post(model, body, timeout=420) if videos else self._post(model, body))
                if valide:
                    if m_cfg.get("relecture_externes"):
                        self.lite_fort = getattr(self, "lite_fort", set()) | {agent}
                    log(f"  ↪ {agent} : plan B validé {model} (quota Gemini épuisé)")
                elif self.secours(model):
                    log(f"  ↪ {agent} : modèle de secours {model}")
                elif fort and self.faible(model):
                    self.lite_fort = getattr(self, "lite_fort", set()) | {agent}
                    log(f"  ↪ {agent} : modèles forts indisponibles, {model} (relecture de Claude obligatoire)")
                self.compteur.appel(f"Gemini {agent}")
                self.compteur.appel(f"modèle {model}")
                self._noter(model)
                return txt
            except QuotaEpuise as e:
                self.compteur.appel(f"quota épuisé {model}")
                (self.morts_recherche if web and "recherche Google" in str(e) else self.morts).add(model)
                if "du jour" in str(e):
                    self._noter(model, epuise=True)
                derniere = e
                log(f"  ↪ {e} — modèle suivant")
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                derniere = e
                # audit 30/11 : un modèle surchargé (503) coûte ≈ 50 s à chaque appel → abandonné après 2 échecs
                self.noter_echec_texte(model, e)
                log(f"  ↪ {model} ({agent}) : {str(e)[:160]} — modèle suivant")
        if web:  # plus de recherche web gratuite : on continue sans, avec les sources fournies dans la demande
            log("  ↪ recherche Google indisponible, vérification sur les sources fournies")
            return self.ask(agent, system, user, web=False, json_mode=json_mode, fichiers=fichiers,
                            temperature=temperature, videos=videos)  # audit n°4 : garder la température (vérificateur 0,2)
        if fort:
            raise RuntimeError(f"{agent} : aucun modèle fort disponible"
                               + ("" if lite_permis else " (les « lite » lui sont interdits : il vérifie les faits)")
                               + f" — la vidéo attend des quotas frais ({derniere})")
        raise RuntimeError(f"{agent} : aucun modèle Gemini disponible ({derniere})")

    # agents qui renvoient {"<clé>": [...]} : si l'IA renvoie directement la liste, on la remet sous sa clé
    # (crash test 30/11 : le documentaliste a renvoyé une liste → plantage ; audit 30/11 : idem possible partout)
    CHOIX_FACULTATIF = ("programmateur", "programmateur_long")  # ils ne font que choisir une idée déjà vérifiée
    LISTES = {"documentaliste": "plans", "controle_medias": "choix", "controle_image": "rejets",
              "monteur_long": "plans", "monteur": "plans", "miniaturiste": "concepts", "veilleur": "idees",
              "veilleur_long": "idees", "directeur_artistique": "images", "repondeur": "reponses",
              "autopsie": "regles", "stratege": "regles_apprises", "statisticien": "actions",
              "controle_monetisation": "risques",
              "redacteur": "phrases", "scenariste": "phrases", "verificateur": "verdicts"}

    def ask_json(self, agent: str, system: str, user: str, **kw) -> dict:
        """Toujours un dict (jamais une liste ni None) : aucun agent ne peut faire planter le code par sa forme."""
        tronque_ok = kw.pop("tronque_ok", False)  # 19/12 : l'appelant sait redemander seul ce qui manque
        txt = self.ask(agent, system, user, **kw)
        try:
            r = extract_json(txt)
        except Exception:  # noqa: BLE001
            part = extract_json_tronque(txt) if tronque_ok else None
            if isinstance(part, dict) and part:  # réponse coupée : on garde le complet, sans redemander tout (quota)
                log(f"  ! {agent} : réponse coupée, j'en garde la partie complète ({len(txt)} caractères)")
                return {**part, "tronque": True}
            log(f"  ! {agent} : JSON illisible, je redemande")
            txt = self.ask(agent, system, user + "\n\nRéponds UNIQUEMENT avec le JSON demandé.", **kw)
            try:
                r = extract_json(txt)
            except ValueError:
                # 25/12 : deux « \u » cassés du programmateur ont fait perdre un Short entier
                if agent not in self.CHOIX_FACULTATIF:
                    raise
                log(f"  ! {agent} : toujours illisible, je garde la première idée vérifiée")
                return {}
        if isinstance(r, list):
            # audit n°6 : [{"phrases": [...]}] = l'objet entier mis dans une liste → on le déballe
            if len(r) == 1 and isinstance(r[0], dict) and (agent not in self.LISTES or self.LISTES[agent] in r[0]):
                return r[0]
            cle = self.LISTES.get(agent, "elements")
            log(f"  ↪ {agent} : liste reçue au lieu d'un objet, remise sous « {cle} »")
            return {cle: r}
        return r if isinstance(r, dict) else {}

    def noter_echec_texte(self, model: str, e: Exception) -> None:
        """21/12 (refonte) : un modèle muet (« pas de réponse en 300 s », gemini-4-hydrogen) coûtait 5 min PAR essai et 2 essais
        avant d'être écarté : il l'est dès le premier silence. Les autres pannes (503…) gardent 2 essais."""
        self.echecs_texte[model] = self.echecs_texte.get(model, 0) + 1
        if self.echecs_texte[model] >= 2 or "pas de réponse en" in str(e):
            self.morts.add(model)
            if "pas de réponse" in str(e):  # 21/12 : muet = écarté 6 h pour TOUS les runs, pas seulement celui-ci
                self._noter_muet(model)

    # ------------------------------------------------------------------ voix
    def tts(self, texte: str, voix: str) -> bytes:
        """Synthèse vocale Gemini. Renvoie un WAV."""
        body = {"contents": [{"role": "user", "parts": [{"text": texte}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voix}}}}}
        derniere = None
        for model in self._chaine("voix"):
            resp = None
            try:
                resp = self._post(model, body, timeout=300)
                part = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
                raw = base64.b64decode(part["data"])
                self.compteur.appel("Gemini voix")
                self.compteur.appel(f"modèle {model}")
                self._noter(model)
                if raw[:4] == b"RIFF":
                    return raw
                rate = int((re.search(r"rate=(\d+)", part.get("mimeType", "")) or [0, 24000])[1])
                buf = io.BytesIO()
                with wave.open(buf, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes(raw)
                return buf.getvalue()
            except QuotaEpuise as e:
                self.compteur.appel(f"quota épuisé {model}")
                self.morts.add(model)
                if "du jour" in str(e):
                    self._noter(model, epuise=True)
                derniere = e
                log(f"  ↪ {e} — modèle de voix suivant")
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                derniere = e
                # crash test 30/11 : gemini-3.1-flash-tts-preview a répondu sans audio à chaque bloc (≈ 30 s perdues
                # par bloc) → après 2 échecs dans le même run, on passe directement au modèle suivant
                self.echecs_voix[model] = self.echecs_voix.get(model, 0) + 1
                if self.echecs_voix[model] >= 2:
                    self.morts.add(model)
                raison = ""
                try:
                    raison = f" (fin : {resp['candidates'][0].get('finishReason')})" if resp else ""
                except Exception:  # noqa: BLE001
                    pass
                log(f"  ↪ voix {model} : {type(e).__name__} {str(e)[:140]}{raison}")
        raise RuntimeError(f"voix Gemini indisponible ({derniere})")
