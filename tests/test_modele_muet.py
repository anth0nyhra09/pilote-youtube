"""21/12 (refonte) : un modèle qui ne répond pas dans le délai est écarté dès le 1er silence ; un 503 garde 2 essais. Sans réseau."""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.gemini import Gemini  # noqa: E402

g = Gemini.__new__(Gemini)
g.echecs_texte, g.morts = {}, set()
g.noter_echec_texte("gemini-4-hydrogen", RuntimeError("gemini-4-hydrogen : pas de réponse en 300 s (demande comptée, pas renvoyée)"))
assert "gemini-4-hydrogen" in g.morts
g.noter_echec_texte("m503", RuntimeError("503 surchargé"))
assert "m503" not in g.morts
g.noter_echec_texte("m503", RuntimeError("503 surchargé"))
assert "m503" in g.morts
print("OK")
