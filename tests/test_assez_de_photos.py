"""13/12 : un sujet sans assez de photos libres est écarté AVANT de dépenser le quota. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias  # noqa: E402

dispo = {"n": 4}
medias.reservoir = lambda sujet, ancre, n=150, exclus=None: [{"id": i} for i in range(min(n, dispo["n"]))]
date = {"sujet": "Miss France", "angle": "de 1920 à 2026"}
assert not medias.assez_de_photos(date, False), "4 photos : écarté"
dispo["n"] = 15
assert medias.assez_de_photos(date, False) and not medias.assez_de_photos(date, True)
dispo["n"] = 0
assert medias.assez_de_photos({"sujet": "Les pieuvres", "angle": "leurs trois cœurs"}, False), "non daté : IA permise"
print("OK")
