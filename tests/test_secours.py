"""Modèles de secours (30/11) : utilisés seulement quand tous les Gemini sont épuisés, jamais pour image/son/vidéo.
Aucun appel réseau : _post et _github sont simulés. Lancer : python tests/test_secours.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.config import Compteur, QuotaEpuise, load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
appels: list[str] = []


def nouveau(epuises: set[str]) -> Gemini:
    g = Gemini.__new__(Gemini)
    g.cfg, g.compteur, g.cle, g.jeton_github = cfg, Compteur(9500), "x", "y"
    g.echecs_voix, g.echecs_texte, g.morts, g.morts_recherche = {}, {}, set(), set()

    def post(model, body, timeout=150):
        appels.append(model)
        if model in epuises:
            raise QuotaEpuise(f"{model} : quota gratuit du jour épuisé")
        if model.startswith("gemma"):
            assert "systemInstruction" not in body and "responseMimeType" not in body["generationConfig"]
        return {"candidates": [{"content": {"parts": [{"text": '{"ok": "%s"}' % model}]}}]}

    def github(model, *a):
        appels.append(model)
        return '{"ok": "%s"}' % model

    g._post, g._github = post, github
    return g


texte = cfg["modeles"]["texte"]
secours = cfg["modeles"]["secours"]
assert secours and all(Gemini.secours(m) for m in secours), "liste de secours invalide"

# 1. Gemini disponible : le 1er modèle habituel répond, aucun secours touché
g = nouveau(set())
assert g.ask_json("redacteur", "s", "u") == {"ok": texte[0]}
print("✅ Gemini disponible : modèle habituel", texte[0])

# 2. tous les Gemini épuisés : Gemma prend le relais (agents qui n'écrivent ni ne vérifient les faits)
g = nouveau(set(texte))
r = g.ask_json("community_manager", "s", "u")
assert r == {"ok": secours[0]}, r
print("✅ Gemini épuisés : relais par", secours[0])

# 2 bis. 17/12 : le vérificateur n'utilise JAMAIS un modèle faible ; les autres agents forts passent en « lite »
# quand tous les forts ont échoué, jamais en secours
forts = cfg["modeles"]["agents_forts"]
assert {"scenariste", "verificateur", "redacteur"} <= set(forts), forts
legers = {m for m in texte if "lite" in m}
for agent in forts:
    g = nouveau(set(texte) - legers)
    appels.clear()
    if agent in cfg["modeles"]["agents_jamais_lite"]:
        try:
            g.ask_json(agent, "s", "u")
            raise SystemExit(f"❌ {agent} a répondu avec un modèle faible")
        except RuntimeError as ex:
            assert "modèle fort" in str(ex), ex
            assert not any(Gemini.faible(m) for m in appels), appels
    else:
        assert "lite" in g.ask_json(agent, "s", "u")["ok"] and agent in g.lite_fort
    g = nouveau(set(texte))
    appels.clear()
    try:
        g.ask_json(agent, "s", "u")
        raise SystemExit(f"❌ {agent} a répondu avec un modèle de secours")
    except RuntimeError:
        assert not any(Gemini.secours(m) for m in appels), appels
g = nouveau(set(texte) - legers)
assert "lite" in g.ask_json("community_manager", "s", "u")["ok"], "les autres agents gardent les « lite »"
print("✅ vérificateur : jamais de modèle faible ; agents forts : lite en repli, jamais de secours")

# 3. Gemini + Gemma épuisés : GitHub Models s'il est dans la liste, sinon erreur claire comme avant
g = nouveau(set(texte) | {m for m in secours if m.startswith("gemma")})
if any(m.startswith("github:") for m in secours):
    r = g.ask_json("community_manager", "s", "u")
    assert r["ok"].startswith("github:"), r
    print("✅ Gemini + Gemma épuisés : relais par", r["ok"])
else:
    try:
        g.ask_json("community_manager", "s", "u")
        raise SystemExit("❌ aucun modèle ne devait répondre")
    except RuntimeError:
        print("✅ Gemini + Gemma épuisés : erreur claire (rattrapages prévus par le calendrier)")

# 4. agent avec image : jamais de secours (erreur comme avant plutôt qu'un modèle aveugle)
g = nouveau(set(texte))
appels.clear()
try:
    g.ask("controle_image", "s", "u", fichiers=[Path(__file__)])
    raise SystemExit("❌ un secours a répondu à un agent qui doit voir une image")
except RuntimeError:
    assert not any(Gemini.secours(m) for m in appels), appels
print("✅ agent avec image : aucun secours utilisé")
print("Tous les tests de secours sont passés.")
