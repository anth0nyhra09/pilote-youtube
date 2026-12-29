"""13/12 : un sujet sans assez de photos libres est écarté AVANT de dépenser le quota. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias  # noqa: E402

dispo = {"n": 3}
vu = {}
medias.nom_anglais = lambda *noms: "Shopping cart"


def _faux_reservoir(sujet, ancre, n=150, exclus=None, wiki=""):
    vu.update(sujet=sujet, ancre=ancre, wiki=wiki)
    return [{"id": i} for i in range(min(n, dispo["n"]))]


medias.reservoir = _faux_reservoir
date = {"sujet": "Miss France", "angle": "de 1920 à 2026"}
assert not medias.assez_de_photos(date, False), "3 photos : écarté"
dispo["n"] = 4
assert medias.assez_de_photos(date, False) and not medias.assez_de_photos(date, True)
dispo["n"] = 0
assert medias.assez_de_photos({"sujet": "Les pieuvres", "angle": "leurs trois cœurs"}, False), "non daté : IA permise"
# 29/12 : compté avec le nom anglais et les images de l'article
dispo["n"] = 4
assert medias.assez_de_photos({"sujet": "Chariot de supermarché", "wiki": "Chariot de supermarché", "angle": "en 1937"}, False)
assert vu["ancre"] == "Shopping cart" and vu["wiki"] == "Chariot de supermarché", vu

# 29/12 : un texte de Claude n'est jamais remplacé en silence faute de photos
code = (Path(__file__).resolve().parent.parent / "pipeline" / "orchestre.py").read_text(encoding="utf-8")
assert 'if not sujet.get("script_claude"):\n                return None' in code
assert "L'accroche (phrase 1) pose une question" in code
print("OK")
