"""22/12 (Anthony : « tous les plans b des shorts valent pour les longues ») : texte de Claude accepté pour la longue."""
import datetime as dt, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import exigences

jour = dt.date(2026, 12, 22)
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "s.json"
    f.write_text(json.dumps({"longue": {"jusqu_au": "2026-12-22", "script_claude": {"textes": [["a b"]]}}}), encoding="utf-8")
    assert exigences.plan_b_claude(f, jour, "longue")
    assert not exigences.plan_b_claude(f, jour)  # la longue n'ouvre pas le plan B du Short
    assert not exigences.plan_b_claude(f, jour + dt.timedelta(days=1), "longue")
src = (Path(__file__).resolve().parents[1] / "pipeline" / "longue.py").read_text(encoding="utf-8")
assert src.count('get("script_claude")') >= 2 and "texte fourni par Claude : relecture" in src
print("OK plan B longue")
