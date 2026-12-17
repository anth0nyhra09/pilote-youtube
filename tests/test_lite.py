"""17/12 (Anthony : « autorise le modèle lite, les quotas sont toujours épuisés ») : qui passe sur quel modèle."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("PILOTE_MOCK", None)

from pipeline import exigences  # noqa: E402
from pipeline.config import Compteur, QuotaEpuise, load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
Gemini._charger_quotas = lambda self: None
Gemini._noter = lambda self, model, epuise=False: None
import pipeline.gemini as G  # noqa: E402

G.secret = lambda *a, **k: "x"


def essai(agent, forts_ok=True):
    g = Gemini(cfg, Compteur(0))
    appels = []

    def post(model, body, timeout=300):
        appels.append(model)
        if not forts_ok and not Gemini.faible(model):
            raise QuotaEpuise(f"{model} : quota gratuit du jour épuisé")
        return {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}

    g._post = post
    try:
        g.ask(agent, "s", "u")
        ok = True
    except RuntimeError:
        ok = False
    return g, appels, ok


# agent simple : lite d'abord, aucun quota fort consommé
for a in ("community_manager", "monteur_long", "directeur_voix"):
    g, appels, ok = essai(a)
    assert ok and appels == ["gemini-3.5-flash-lite"], (a, appels)
# agent fort, quotas là : modèle fort, pas de relecture imposée
g, appels, ok = essai("scenariste")
assert ok and appels == ["gemini-3.5-flash"] and not exigences.motifs_lite(g)
# agent fort, forts épuisés : lite après TOUS les forts, relecture imposée
for a in ("scenariste", "controle_medias", "controle_final_long"):
    g, appels, ok = essai(a, forts_ok=False)
    assert ok and "lite" in appels[-1] and all(not Gemini.faible(m) for m in appels[:-1]), (a, appels)
    assert a in exigences.motifs_lite(g)[0]
# vérificateur : jamais de lite, jamais de Gemma
g, appels, ok = essai("verificateur", forts_ok=False)
assert not ok and appels and not any(Gemini.faible(m) for m in appels), appels
assert exigences.motifs_lite(None) == []

# les deux fabrications posent le motif de relecture
for f in ("pipeline/orchestre.py", "pipeline/longue.py"):
    assert "exigences.motifs_lite(self.gemini)" in Path(f).read_text(encoding="utf-8"), f
# les plans restés sans image ne sont plus rejugés contre leur phrase
src = Path("pipeline/longue.py").read_text(encoding="utf-8")
assert 'p["remplissage"] = True' in src and 'remplissage if p.get("remplissage")' in src

# 17/12 : une longue bloquée pour sa seule miniature part en privé chez Claude
assert exigences.miniature_seule(["miniature refusée : la 205 ne se voit pas"])
assert exigences.miniature_seule(["miniature sans image du sujet", "contrôle de la miniature impossible"])
assert not exigences.miniature_seule(["miniature refusée : x", "vérification des faits impossible"])
assert not exigences.miniature_seule([])

print("OK test_lite")
