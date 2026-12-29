"""29/12 (Shorts Caddie et Canette refusés « premisse_douteuse » : le journal ne dit pas pourquoi) : un refus sur le
fait central garde ce que le vérificateur a contesté (data/echecs_detail.json), et dit si un tour suivant l'a confirmé."""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
racine = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(racine))
from pipeline import config, popularite  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

notes = []
vrai_noter, vrai_libre = config.noter_echec, popularite.reserve_libre
config.noter_echec = lambda genre, detail: notes.append((genre, detail))
popularite.reserve_libre = lambda histo: []
try:
    p = Pilote(load_config(), racine / "sortie" / "test_premisse_detail", forcer=True)
    phrases = ["En 1937, le caddie apparaît.", "Son inventeur vit en Alsace."]
    p._detail_premisse("verification_1", 0, {"risque": "fait central absent des sources", "verdicts": [
        {"phrase": 1, "verdict": "ok"}, {"phrase": 2, "verdict": "faux", "source": "Wikipédia"}]}, phrases)
    d = p.faits["premisse_detail"][0]
    assert d["contestees"] == ["[faux] Son inventeur vit en Alsace. — Wikipédia"], d
    p._src = {"titre": "Caddie (entreprise)"}
    p._noter_premisse("short", "Caddie")
    genre, fiche = notes[-1]
    assert genre == "short" and fiche["article"] == "Caddie (entreprise)" and fiche["reserve_libre"] == []
    assert fiche["premisse"][0]["risque"] == "fait central absent des sources"
finally:
    config.noter_echec, popularite.reserve_libre = vrai_noter, vrai_libre

# le refus du Short et de la longue passe bien par la note
for fichier, genre in (("orchestre.py", "short"), ("longue.py", "longue")):
    code = (racine / "pipeline" / fichier).read_text(encoding="utf-8")
    assert f'self._noter_premisse("{genre}"' in code and "self._detail_premisse(" in code, fichier
print("OK")
