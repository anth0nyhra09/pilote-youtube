"""Monteur IA en panne (07/12 : quota Gemini épuisé, Short perdu) → montage de secours — python tests/test_monteur_secours.py"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline.config import ROOT, load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

dossier = ROOT / "sortie" / "test_monteur"
p = Pilote(load_config(), dossier, forcer=True)


def panne(*a, **k):
    raise RuntimeError("monteur : aucun modèle Gemini disponible")


p._ask = panne
mots = [{"mot": f"m{i}", "debut": i * 0.4, "fin": i * 0.4 + 0.3, "phrase": i // 10} for i in range(90)]
imgs = [{"phrase": i, "prompt": "x"} for i in range(9) for _ in range(2)]
try:
    plan = p.monteur({"mots_forts": []}, {"mots": mots, "duree": 36.0}, imgs)
    ok = len(plan.get("plans") or []) >= 8
except Exception as e:  # noqa: BLE001
    ok = False
    print("exception :", e)
shutil.rmtree(dossier, ignore_errors=True)
print(("✅" if ok else "❌") + " monteur en panne : le Short est monté quand même")
sys.exit(0 if ok else 1)
