"""22/12 : une vidéo écrite par un externe validé est relue par Claude ; l'externe ne vérifie jamais."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["GROQ_API_KEY"] = "test"
os.environ["GEMINI_API_KEY"] = "test"  # aucun appel réseau ; la CI tourne sans clé
from pipeline.config import Compteur, load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
m = cfg["modeles"]
assert m["relecture_externes"] is True
assert all(x in m["externes"] for x in m["forts_externes"])
assert "verificateur" not in m["agents_ecrivains"]
assert all(x.startswith("groq:") for x in m["forts_externes"])

# 29/12 (CI rouge) : le test lisait les quotas RÉELS du jour (data/quotas) : Groq épuisé → Gemini appelé avec une fausse clé
Gemini._charger_quotas = lambda self: None
g = Gemini(cfg, Compteur(9500))
g._externe = lambda *a: '{"phrases": []}'
g._noter = lambda *a, **k: None
g.ask("redacteur", "s", "u")
assert "redacteur" in g.lite_fort
print("OK")
