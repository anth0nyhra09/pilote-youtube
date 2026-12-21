"""21/12 : la limite réelle d'un modèle gratuit est notée quand il se déclare épuisé (tous workflows additionnés) et survit à la remise
à zéro de 9 h. Sans réseau. Lancer : python tests/test_limites_quotas.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.pop("PILOTE_MOCK", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.config import Compteur, load_config  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402

cfg = load_config()
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    (d / "outils.json").write_text(json.dumps({"fenetre": "2026-12-21", "appels": {"gemini-3.8-flash": 2}}), encoding="utf-8")
    g = Gemini.__new__(Gemini)
    g.cfg, g.compteur, g.cle, g.jeton_github = cfg, Compteur(9500), "x", None
    g.echecs_voix, g.echecs_texte, g.morts, g.morts_recherche, g.lite_fort = {}, {}, set(), set(), set()
    g._fenetre = staticmethod(lambda: "2026-12-21")  # type: ignore[assignment]
    g._fichier_quotas = lambda: d / "pilote_youtube.json"  # type: ignore[assignment]
    g.quotas = {"fenetre": "2026-12-21", "appels": {"gemini-3.8-flash": 1}, "epuises": []}
    g._noter("gemini-3.8-flash", epuise=True)
    q = json.loads((d / "pilote_youtube.json").read_text(encoding="utf-8"))
    assert q["limites"] == {"gemini-3.8-flash": 3}, q  # 1 appel ici + 2 d'un autre workflow
    # lendemain : nouvelle fenêtre, la limite observée est gardée
    g._fenetre = staticmethod(lambda: "2026-12-22")  # type: ignore[assignment]
    g._noter("gemini-3.5-flash")
    q = json.loads((d / "pilote_youtube.json").read_text(encoding="utf-8"))
    assert q["fenetre"] == "2026-12-22" and q["limites"] == {"gemini-3.8-flash": 3} and q["appels"] == {"gemini-3.5-flash": 1}, q
    # rechargement au démarrage d'un nouveau run du lendemain
    h = Gemini.__new__(Gemini)
    h.cfg, h.morts = cfg, set()
    h.quotas = {"fenetre": "2026-12-22", "appels": {}, "epuises": []}
    h._fenetre = staticmethod(lambda: "2026-12-22")  # type: ignore[assignment]
    h._fichier_quotas = lambda: d / "pilote_youtube.json"  # type: ignore[assignment]
    (d / "pilote_youtube.json").write_text(json.dumps({"fenetre": "2026-12-21", "appels": {}, "limites": {"x": 4}}), encoding="utf-8")
    h._charger_quotas()
    assert h.quotas["limites"] == {"x": 4}, h.quotas
print("OK limites de quotas")

# 21/12 : un modèle muet est noté dans le fichier de quotas et écarté par les runs suivants (même le lendemain)
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    g = Gemini.__new__(Gemini)
    g.cfg, g.compteur, g.cle, g.jeton_github = cfg, Compteur(9500), "x", None
    g.echecs_voix, g.echecs_texte, g.morts, g.morts_recherche, g.lite_fort = {}, {}, set(), set(), set()
    g._fenetre = staticmethod(lambda: "2026-12-21")  # type: ignore[assignment]
    g._fichier_quotas = lambda: d / "pilote_youtube.json"  # type: ignore[assignment]
    g.quotas = {"fenetre": "2026-12-21", "appels": {}, "epuises": []}
    g.noter_echec_texte("gemini-4-hydrogen", RuntimeError("gemini-4-hydrogen : pas de réponse en 90 s"))
    q = json.loads((d / "pilote_youtube.json").read_text(encoding="utf-8"))
    assert "gemini-4-hydrogen" in q["muets"] and "gemini-4-hydrogen" in g.morts, q
    g.noter_echec_texte("gemini-3.6-flash", RuntimeError("503 surchargé"))  # une panne ordinaire n'est pas « muette »
    q = json.loads((d / "pilote_youtube.json").read_text(encoding="utf-8"))
    assert "gemini-3.6-flash" not in q["muets"], q
    h = Gemini.__new__(Gemini)
    h.cfg, h.morts = cfg, set()
    h.quotas = {"fenetre": "2026-12-22", "appels": {}, "epuises": []}
    h._fenetre = staticmethod(lambda: "2026-12-22")  # type: ignore[assignment]
    h._fichier_quotas = lambda: d / "pilote_youtube.json"  # type: ignore[assignment]
    h._charger_quotas()
    assert "gemini-4-hydrogen" in h.morts, h.morts
print("OK modèle muet mémorisé")
