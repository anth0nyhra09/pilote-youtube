"""14/12 : longue en simulation, panne après la vérification puis nouvel essai : ni réécriture ni revérification."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import reprise  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402

reprise.FICHIER = Path(tempfile.mkdtemp()) / "reprise.json"
CFG = load_config()
appels: list[str] = []


def essai(panne: bool):
    d = ROOT / "sortie" / "test_reprise_longue"
    shutil.rmtree(d, ignore_errors=True)
    p = PiloteLong(CFG, d, forcer=True)
    vrai = p._ask
    p._ask = lambda a, *x, **k: (appels.append(a), vrai(a, *x, **k))[1]
    if panne:
        def casse(*a, **k):
            raise RuntimeError("panne après le texte")
        p.voix_longue = casse
    journal = io.StringIO()
    with contextlib.redirect_stdout(journal):
        try:
            r = p.lancer()
        except Exception as e:  # noqa: BLE001
            r = {"statut": "echec", "raison": str(e)}
    return r, journal.getvalue()


r, j = essai(True)
assert "scenariste" in appels or "redacteur" in appels, appels
assert reprise.FICHIER.exists(), j[-800:]
appels.clear()
r, j = essai(False)
assert "texte déjà vérifié" in j, j[-1500:]
assert not {"architecte", "redacteur", "verificateur"} & set(appels), appels
assert r.get("statut") != "echec", (r, j[-1500:])
print("OK")
