"""21/12 (Anthony : « trouve un plan B au quota Gemini, efficace et fiable ») : fournisseurs gratuits externes (Mistral, Cerebras,
Groq), actifs seulement avec leur clé. Aucun réseau. Lancer : python tests/test_plan_b_externe.py"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import gemini  # noqa: E402
from pipeline.config import Compteur, QuotaEpuise, load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
texte = cfg["modeles"]["texte"]
externes = cfg["modeles"]["externes"]
assert externes and all(Gemini.externe(m) and Gemini.secours(m) and Gemini.faible(m) for m in externes), externes
cfg["modeles"]["forts_externes"] = []  # les scénarios ci-dessous partent d'un état sans modèle validé
for k in ("MISTRAL_API_KEY", "CEREBRAS_API_KEY", "GROQ_API_KEY"):
    os.environ.pop(k, None)
appels: list[str] = []


def nouveau(cfg_, epuises: set[str]) -> Gemini:
    g = Gemini.__new__(Gemini)
    g.cfg, g.compteur, g.cle, g.jeton_github = cfg_, Compteur(9500), "x", None
    g.echecs_voix, g.echecs_texte, g.morts, g.morts_recherche, g.lite_fort = {}, {}, set(), set(), set()

    def post(model, body, timeout=150):
        appels.append(model)
        if model in epuises:
            raise QuotaEpuise(f"{model} : quota gratuit du jour épuisé")
        return {"candidates": [{"content": {"parts": [{"text": '{"ok": "%s"}' % model}]}}]}

    def ext(model, *a):
        appels.append(model)
        return '{"ok": "%s"}' % model

    def gemma(model, *a):
        appels.append(model)
        if model in epuises:
            raise QuotaEpuise(f"{model} : quota gratuit du jour épuisé")
        return '{"ok": "%s"}' % model

    g._post, g._externe, g._gemma = post, ext, gemma
    return g


tout = set(texte) | set(cfg["modeles"]["secours"])

# 1. SANS clé : aucun externe dans la chaîne (rien ne change pour le pilote actuel)
g = nouveau(cfg, set())
assert not [m for m in g._chaine("texte") if Gemini.externe(m)], "externe sans clé dans la chaîne"
print("✅ sans clé : chaîne inchangée")

# 2. AVEC clé : un agent simple est servi par l'externe quand tous les Gemini et Gemma sont épuisés
os.environ["MISTRAL_API_KEY"] = "m"
os.environ["GROQ_API_KEY"] = "g"
appels.clear()
g = nouveau(cfg, tout)
assert g.ask_json("community_manager", "s", "u") == {"ok": externes[0]}, appels
print("✅ plan B : agent simple servi par", externes[0])

# 3. un agent FORT (vérificateur) ne passe JAMAIS par un externe non validé → la vidéo attend des quotas frais
appels.clear()
g = nouveau(cfg, tout)
try:
    g.ask_json("verificateur", "s", "u")
    raise SystemExit("le vérificateur a été servi par un modèle non validé")
except RuntimeError as e:
    assert "aucun modèle fort" in str(e) and not any(Gemini.externe(m) for m in appels), (e, appels)
print("✅ vérificateur : jamais d'externe non validé")

# 4. externe VALIDÉ (forts_externes) : il ÉCRIT (rédacteur) en premier et épargne le quota Gemini fort ; jamais le vérificateur
cfg2 = {**cfg, "modeles": {**cfg["modeles"], "forts_externes": [externes[0]], "relecture_externes": False}}
appels.clear()
g = nouveau(cfg2, set())  # Gemini disponible : l'écrivain passe quand même d'abord par l'externe
assert g.ask_json("redacteur", "s", "u") == {"ok": externes[0]}, appels
assert not g.lite_fort and appels == [externes[0]], appels
appels.clear()
g = nouveau(cfg2, set())
assert g.ask_json("verificateur", "s", "u") == {"ok": texte[0]}, appels  # le vérificateur reste sur Gemini fort
assert externes[0] not in appels
appels.clear()
g = nouveau(cfg2, set(texte))  # plus aucun Gemini : le vérificateur n'est PAS servi par l'externe validé
try:
    g.ask_json("verificateur", "s", "u")
    raise SystemExit("le vérificateur a été servi par un externe")
except RuntimeError as e:
    assert "aucun modèle fort" in str(e) and externes[0] not in appels, (e, appels)
print("✅ externe validé : écrit d'abord, ne vérifie jamais")

# 5. forts_epuises : seuls les Gemini forts comptent (le vérificateur en dépend)
forts = {m for m in texte if not Gemini.faible(m)}
assert Gemini.forts_epuises(cfg, forts) is True and Gemini.forts_epuises(cfg2, forts) is True
print("✅ forts_epuises inchangé")

# 6. _externe : 429 = modèle suivant, 401 = indisponible, réponse vide = erreur, JSON forcé retiré si le modèle le refuse
os.environ["MISTRAL_API_KEY"] = "m"


class R:
    def __init__(self, code, data=None, headers=None, text=""):
        self.status_code, self._d, self.headers, self.text, self.url = code, data, headers or {}, text, "u"

    def json(self):
        return self._d


def essai(reponses):
    lot = list(reponses)
    envois = []
    vrai_post, vrai_sleep = gemini.requests.post, gemini.time.sleep
    gemini.requests.post = lambda url, json=None, **k: (envois.append(dict(json)), lot.pop(0))[1]
    gemini.time.sleep = lambda s: None
    gemini._DERNIER_APPEL.clear()
    try:
        g = Gemini.__new__(Gemini)
        return g._externe("mistral:mistral-large-latest", "sys", "usr", True, 0.9), envois
    finally:
        gemini.requests.post, gemini.time.sleep = vrai_post, vrai_sleep


ok = R(200, {"choices": [{"message": {"content": '{"a": 1}'}}]})
txt, envois = essai([ok])
assert txt == '{"a": 1}' and envois[0]["response_format"] == {"type": "json_object"} and envois[0]["temperature"] == 0.9
assert "JSON" in envois[0]["messages"][0]["content"]
txt, envois = essai([R(400, text="response_format unsupported"), ok])
assert "response_format" not in envois[1], "JSON forcé non retiré"
txt, envois = essai([R(429, headers={"retry-after": "3"}), ok])
assert txt == '{"a": 1}' and len(envois) == 2
# 22/12 : clés posées, Mistral répondait 403 sans qu'on sache pourquoi (le message du fournisseur était jeté)
os.environ["MISTRAL_API_KEY"] = "cle-secrete-ABCDEF0123456789"
try:
    essai([R(403, text='{"message":"Subscription inactive","key":"cle-secrete-ABCDEF0123456789","x":"sk-zzzzzzzzzzzzzzzzzzzz"}')])
    raise SystemExit("HTTP 403 accepté")
except QuotaEpuise as e:
    assert "Subscription inactive" in str(e) and "ABCDEF" not in str(e) and "zzzz" not in str(e), e
os.environ["MISTRAL_API_KEY"] = "m"
for code in (429, 401, 404):
    try:
        essai([R(code)])
        raise SystemExit(f"HTTP {code} accepté")
    except QuotaEpuise:
        pass
try:
    essai([R(200, {"choices": [{"message": {"content": None}}]})])
    raise SystemExit("réponse vide acceptée")
except RuntimeError as e:
    assert "vide" in str(e)
print("✅ _externe : 429/401/404 = modèle suivant, réponse vide refusée, JSON forcé retiré si refusé")
print("OK plan B externe")
