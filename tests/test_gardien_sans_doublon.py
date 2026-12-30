"""30/12 (longue Rubik : la même image du Gardien sur deux plans de suite, deux fois) : une posture = un seul plan."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import gardien  # noqa: E402
from pipeline import longue  # noqa: E402

gardien.image = lambda pose, long=False: f"{pose}.jpg"
classe = next(c for c in vars(longue).values() if isinstance(c, type) and "placer_gardien" in vars(c))
for poses in (["lampe", "ecrans"], ["lampe"]):
    moi = SimpleNamespace(apparitions={0: "ouverture"}, poses_gardien={0: poses})
    plans = [{"k": k, "phrase": k // 2, "chapitre": 0} for k in range(8)]
    classe.placer_gardien(moi, plans, [["a", "b", "c", "d"]])
    vus = [p["fichier"] for p in plans if p.get("source") == "gardien"]
    assert vus == [f"{x}.jpg" for x in poses], vus
print("OK : chaque posture du Gardien sur un seul plan")
