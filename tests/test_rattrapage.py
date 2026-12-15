"""15/12 : un échec de quota dépose la vidéo pour le rattrapage de Claude au lieu de la jeter."""
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import rattrapage

rattrapage.FICHIER = pathlib.Path(tempfile.mkdtemp()) / "a_rattraper.json"
assert rattrapage.cause_quota(RuntimeError("verificateur : aucun modèle fort disponible (les « lite »"))
assert rattrapage.cause_quota(RuntimeError("quota gratuit du jour épuisé"))
assert not rattrapage.cause_quota(RuntimeError("faits impossibles à valider : sujet abandonné"))
rattrapage.demander("short", {"sujet": "Concorde"}, "aucun modèle fort disponible", {"phrases": ["a", "b"]})
d = rattrapage.en_attente()
assert d["short"]["sujet"]["sujet"] == "Concorde" and d["short"]["brouillon"] == ["a", "b"]
rattrapage.effacer("short")
assert "short" not in rattrapage.en_attente()
print("OK test_rattrapage")
