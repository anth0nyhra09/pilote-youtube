"""08/12 (Anthony : « je ne sais jamais si ça va passer ce soir ») : un message clair chaque après-midi. Sans réseau."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import calendrier  # noqa: E402
from pipeline.config import load_config  # noqa: E402

cfg = load_config()
MAR = dt.datetime(2026, 12, 15, 15, 20, tzinfo=calendrier.PARIS)  # mardi : longue + Short
pret = lambda t, **k: {"type": t, "pour": "2026-12-15", "statut": "programmee", **k}

m = calendrier.etat_du_soir(cfg, [pret("longue"), pret("short")], MAR)
assert "✅ Vidéo longue prête (17:30)" in m and "✅ Short prêt (18:30)" in m, m
m = calendrier.etat_du_soir(cfg, [pret("short", statut="fabriquee", controle_claude={"etat": "en_attente"})], MAR)
assert "❌ Vidéo longue pas prête" in m and "⏳ Short : en attente du contrôle de Claude" in m, m
m = calendrier.etat_du_soir(cfg, [], MAR + dt.timedelta(days=1))  # mercredi : pas de longue prévue
assert "longue" not in m.split("\n📅")[0].lower() and "❌ Short pas prêt" in m, m
print("OK")
