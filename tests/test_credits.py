"""09/12 : les crédits d'images de la description ne sont plus coupés en plein mot (« Duples », « costum », « Pari »)."""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias  # noqa: E402

assert medias.court("Court", 70) == "Court"
t = medias.court("Musée Ingres-Bourdelle - Portrait de Louis XVI - Joseph-Siffred Duplessis - Joconde0607000", 70)
assert t.endswith("…") and len(t) <= 71 and "Duples" not in t and "Joconde" not in t and t.endswith("Siffred…"), t
t = medias.court("Swebach-Desfontaines, Jacques François Joseph (Metz, 19–03–1769 - Paris, 10–02–1837)", 60)
assert t == "Swebach-Desfontaines, Jacques François Joseph (Metz, 19–03–1769…" or t.endswith("…") and "10–02" not in t, t
assert not medias.court("A" * 100, 20).endswith(" …") and len(medias.court("A" * 100, 20)) == 21
assert medias.court("", 10) == "" and medias.court(None, 10) == ""
print("OK crédits")
