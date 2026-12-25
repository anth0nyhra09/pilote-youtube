"""25/12 : le programmateur a renvoyé deux fois un JSON à échappement « \\u » cassé → Short du 26/12 perdu (JSONDecodeError).
Un agent qui ne fait que CHOISIR ne fait plus tomber la vidéo : la première idée vérifiée est gardée. Les écrivains, eux,
continuent d'échouer (jamais de texte réparé à l'aveugle). python tests/test_choix_illisible.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.gemini import Gemini  # noqa: E402

CASSE = '{"choix": 1, "raison": "No\\u00g9l"}'  # échappement \u invalide

g = Gemini.__new__(Gemini)
g.ask = lambda *a, **kw: CASSE

for agent in ("programmateur", "programmateur_long"):
    assert g.ask_json(agent, "s", "u") == {}, agent
print("✅ choix illisible deux fois : {} (la première idée est gardée)")

for agent in ("scenariste", "verificateur"):
    try:
        g.ask_json(agent, "s", "u")
        raise SystemExit(f"{agent} : une réponse illisible a été acceptée")
    except ValueError:
        pass
print("✅ écrivain et vérificateur : toujours en échec")
