"""13/12 : sujet demandé par Anthony, et article Wikipédia cohérent avec le sujet. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias, tendances  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

medias.assez_de_photos = lambda sujet, longue: True  # compté à part (test_assez_de_photos)
w = tendances.wiki_coherent
assert not w("Miss France", "miss univers") and not w("Peugeot 205", "peugeot")
assert w("Concorde", "concorde (avion)") and w("Peugeot 205", "Peugeot 205")

# 22/12 : test isolé de data/sujets_forces.json (données vivantes)
import json, tempfile  # noqa: E402
from pipeline import orchestre  # noqa: E402
orchestre.DATA = Path(tempfile.mkdtemp())
(orchestre.DATA / "sujets_forces.json").write_text(json.dumps({"longue": {"jusqu_au": "2999-01-01", "sujet": "Peugeot 205",
    "format": "recit_documentaire", "theme": "Automobile", "wiki": "Peugeot 205", "angle": "a", "signal": "s"}}), encoding="utf-8")

for classe, t in ((PiloteLong, "longue"),):
    p = classe.__new__(classe)
    p.cfg, p.type_video, p.histo = load_config(), t, []
    s = p.choisir_sujet({})
    assert s["sujet"] == ("Miss France" if t == "short" else "Peugeot 205") and s["modele"], s
    p.histo = [{"sujet": s["sujet"], "statut": "programmee", "type": t, "video_id": "X1", "titre": s["sujet"], "wiki": s["wiki"].lower()}]
    assert p.sujet_force() is None, "déjà fait : plus forcé"
print("OK")
