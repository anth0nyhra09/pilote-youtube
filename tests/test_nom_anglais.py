"""28/12 (Short Micro-ondes : 18 images IA fausses) : les fichiers Commons sont nommés en anglais ; le nom anglais de
l'article est ajouté à la recherche des photos d'un fait daté."""
import sys
from pathlib import Path

racine = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(racine))
from pipeline import medias  # noqa: E402

vrai_mock, vraie_lecture = medias.mock_mode, medias._lecture
medias.mock_mode = lambda: False
demandes = []


def lecture(url, params):
    demandes.append(params["titles"])
    if params["titles"] == "Four à micro-ondes":
        return {"query": {"pages": {"1": {"langlinks": [{"lang": "en", "*": "Microwave oven"}]}}}}
    return {}


medias._lecture = lecture
try:
    assert medias.nom_anglais("", "inconnu", "Four à micro-ondes") == "Microwave oven" and demandes[0] == "inconnu"
    assert medias.nom_anglais("inconnu") == ""
finally:
    medias.mock_mode, medias._lecture = vrai_mock, vraie_lecture
assert medias.pertinent("Microwave oven, front", "Microwave oven", "Four à micro-ondes | Microwave oven",
                        principal="Microwave oven, front")
assert "| {anglais}" in (racine / "pipeline/orchestre.py").read_text(encoding="utf-8")
print("OK nom anglais")
