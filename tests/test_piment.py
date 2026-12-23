"""« piment » ne doit jamais ramener une photo de gros piments pris pour des poivrons (Short Chocolat du 22/12)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import medias  # noqa: E402

for demande in ("chili peppers", "chili", "red hot chili peppers", "chile peppers", "hot peppers", "piment",
                "dried red chili"):
    assert medias.precise_piment(demande) == "dried red chili", (demande, medias.precise_piment(demande))
assert medias.precise_piment("chili peppers bowl") == "dried red chili bowl"
for intacte in ("Chile mountains", "black pepper", "bell pepper", "cold chill"):
    assert medias.precise_piment(intacte) == intacte, intacte

# La banque d'images reçoit bien la requête précisée.
vues = []
medias.pexels = lambda r, *a, **k: vues.append(r) or []
medias.pixabay = lambda r, *a, **k: vues.append(r) or []
medias.commons = lambda r, *a, **k: vues.append(r) or []
medias.chercher("chili peppers", "stock", "portrait")
assert vues and all(v.startswith("dried red chili") for v in vues), vues
print("✅ piment : requête toujours précisée")
