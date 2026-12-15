"""15/12 : le dossier de relecture donne le numéro et le début de chaque plan (plans.txt), pour que la ligne
« plan=N » de l'outil retoucher vise la bonne image (Short guillotine : plans 6, 8, 10 demandés, 3 voisins remplacés)."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import json  # noqa: E402

from pipeline import sensibles  # noqa: E402

PLANS = [{"debut": 0.0}, {"debut": 2.4}, {"debut": 4.8}]
assert sensibles.numeros_de_plans(PLANS) == "plan 1 : 0.0 s\nplan 2 : 2.4 s\nplan 3 : 4.8 s\n"

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / "montage_final.json").write_text(json.dumps({"plans": PLANS}), encoding="utf-8")
    (t / "video.mp4").write_bytes(b"pas une vraie video")  # la planche échoue (journalisé) mais plans.txt est écrit
    entree = {"video_id": "TEST_PLANS", "type": "short", "sujet": "x"}
    sensibles.ecrire_dossier(entree, [], meta={"titre": "t", "description": "d"}, voix_off={"phrases": ["a"]}, video=t / "video.mp4")
    dossier = sensibles.sur_disque(sensibles.DOSSIER / "TEST_PLANS" / "fiche.json").parent
    assert (dossier / "plans.txt").read_text(encoding="utf-8") == "plan 1 : 0.0 s\nplan 2 : 2.4 s\nplan 3 : 4.8 s\n", dossier
    import shutil
    shutil.rmtree(dossier, ignore_errors=True)
print("OK")
