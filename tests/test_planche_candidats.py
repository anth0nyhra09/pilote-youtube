"""28/12 : l'outil « archives » montre les photos candidates (les journaux des runs sont illisibles depuis Claude)."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
racine = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(racine))
from PIL import Image  # noqa: E402

from pipeline import montage  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    Image.new("RGB", (330, 500), "red").save(t / "a.jpg")
    dest = montage.planche_candidats([(f"R1.{i}", t / "a.jpg") for i in range(1, 8)], t / "p.jpg")
    assert Image.open(dest).size == (1920, 480)
outils = (racine / ".github/workflows/outils.yml").read_text(encoding="utf-8")
assert "env.ACTION == 'archives'" in outils, "la planche des candidats n'est pas enregistrée par le workflow"
print("OK planche des candidats")
