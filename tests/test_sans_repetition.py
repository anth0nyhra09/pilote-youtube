"""13/12 (Short Concorde 7/10 « plans identiques », longue Concorde « 42 plans réutilisés sur 122 ») : un plan plus
long plutôt qu'une image remontrée. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import montage, montage_long  # noqa: E402

# Short : 24 plans, 18 fichiers différents (certains répétés dans la liste)
fichiers = [f"p{i}.jpg" for i in range(18)] + ["p0.jpg", "p1.jpg"]
edl = {"plans": [{"debut": k * 1.95, "image": k % 20} for k in range(24)]}
montage.sans_repetition(edl, fichiers, 46.8)
vus = [fichiers[p["image"]] for p in edl["plans"]]
assert len(vus) == len(set(vus)) == 18, vus
assert max(p["fin"] - p["debut"] for p in edl["plans"]) <= 4.5 and edl["plans"][-1]["fin"] == 46.8
# une image refusée ne revient pas
montage.sans_repetition(edl, fichiers, 46.8, exclus={"p3.jpg"})
assert "p3.jpg" not in [fichiers[p["image"]] for p in edl["plans"]]

# longue : les reprises allongent le plan voisin du même chapitre
plans = [{"debut": i * 4.0, "fin": (i + 1) * 4.0, "chapitre": i // 4, "source": "reprise" if i in (1, 4) else "archive"}
         for i in range(8)]
out = montage_long.fondre_reprises(plans)
assert len(out) == 6 and not [p for p in out if p["source"] == "reprise"]
assert all(a["fin"] == b["debut"] for a, b in zip(out, out[1:])) and out[0]["debut"] == 0 and out[-1]["fin"] == 32
print("OK")
