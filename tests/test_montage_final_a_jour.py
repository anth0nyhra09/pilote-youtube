"""30/12 (Short Emmental retouché : deux photos encore à l'écran perdaient leur crédit) : montage_final.json était écrit
avant la suppression des répétitions et la réparation d'images ; il doit décrire la vidéo réellement rendue."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_pannes import lancer  # noqa: E402  (met PILOTE_MOCK=1)

from pipeline import montage  # noqa: E402
from pipeline.orchestre import credits_par_plan  # noqa: E402

# un plan dont la nouvelle photo n'a pas de crédit ne garde pas l'ancien
final = {"plans": [{"image": 0, "credit": "ancien"}, {"image": 1}]}
credits_par_plan(final, [{}, {"credit": "neuf"}])
assert [p.get("credit") for p in final["plans"]] == [None, "neuf"], final

vrai_sans, vrai_monter, rendu = montage.sans_repetition, montage.monter, []


def echange(edl, *a, **k):  # comme une réparation : les images changent après le premier enregistrement
    vrai_sans(edl, *a, **k)
    p = edl["plans"]
    p[0]["image"], p[1]["image"] = p[1]["image"], p[0]["image"]
    return edl


def monter(fichiers, edl, *a, **k):
    rendu[:] = [p["image"] for p in edl["plans"]]
    return vrai_monter(fichiers, edl, *a, **k)


montage.sans_repetition, montage.monter = echange, monter
_, dossier = lancer("montage_final", False)
ecrit = json.loads((dossier / "montage_final.json").read_text(encoding="utf-8"))
assert [p["image"] for p in ecrit["plans"]] == rendu, ([p["image"] for p in ecrit["plans"]], rendu)
print("OK : montage_final.json = la vidéo rendue")
