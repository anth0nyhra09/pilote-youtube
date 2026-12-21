"""21/12 (Anthony) : aucune transition entre deux images d'un Short. python tests/test_shorts_sans_transition.py"""
import os, sys
from pathlib import Path
os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import montage
from pipeline.config import load_config
cfg = load_config()
mots = [{"i": i, "debut": i * 0.4, "fin": i * 0.4 + 0.3, "mot": "a", "phrase": i // 8} for i in range(90)]
edl = {"plans": [{"debut": k * 1.8, "image": k % 6, "mouvement": "zoom_avant", "transition": t, "sfx": "auto"}
                 for k, t in enumerate(["whip_gauche", "flash", "glitch", "zoom", "fondu", "flou", "whip_haut", "cut"] * 2)]}
r = montage.normaliser(edl, mots, list(range(6)), 30.0, cfg)
assert r["plans"] and all(p["transition"] == "cut" for p in r["plans"]), [p["transition"] for p in r["plans"]]
d = montage.plan_par_defaut(mots, list(range(6)), 30.0, cfg)
assert all(p["transition"] == "cut" for p in d["plans"])
print("OK Shorts sans transition")
