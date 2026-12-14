"""14/12 : les 5 flash saturés → Short du soir impossible. Il doit rester un modèle fort de réserve. Sans réseau.
Lancer : python tests/test_modele_reserve.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.config import load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
satures = {"gemini-3.5-flash", "gemini-3-flash-preview", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash",
           "gemini-4-hydrogen"}
ok = not Gemini.forts_epuises(cfg, satures)
print(("✓" if ok else "✗") + " un modèle fort reste libre quand les flash et hydrogen sont saturés")
sys.exit(0 if ok else 1)
