"""16/12 (Anthony) : un Short fabriqué n'est plus jeté, il est confié à Claude ; Gemini vide + texte de Claude = plan B."""
import datetime as dt
import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import exigences, orchestre  # noqa: E402

cfg = {"controle_publication": {"short_bloque_a_corriger": True}, "publication": {"publier": True}}
assert exigences.confier_a_claude(cfg, object())
assert not exigences.confier_a_claude(cfg, None)
assert not exigences.confier_a_claude({"publication": {"publier": True}}, object())
assert not exigences.confier_a_claude({**cfg, "publication": {"publier": False}}, object())
with tempfile.TemporaryDirectory() as t:
    f = Path(t) / "s.json"
    auj = dt.date(2026, 12, 16)
    assert not exigences.plan_b_claude(f, auj)
    for d, attendu in (({"jusqu_au": "2026-12-16", "script_claude": {"phrases": ["a"]}}, True),
                       ({"jusqu_au": "2026-12-15", "script_claude": {"phrases": ["a"]}}, False),
                       ({"jusqu_au": "2026-12-16"}, False)):
        f.write_text(json.dumps({"short": d}), encoding="utf-8")
        assert exigences.plan_b_claude(f, auj) is attendu, d
src = inspect.getsource(orchestre)
assert "exigences.confier_a_claude(self.cfg, self.yt)" in src and "exigences.plan_b_claude(" in src
assert "à corriger par Claude" in src and "plan B (modèles légers)" in src
print("OK plan B")
