"""Heures réelles et vues engagées (02/12/2026) : python tests/test_heures.py
Sans réseau. Vérifie que « heures » = minutes réellement regardées, que les abonnés pour 1 000 vues se calculent sur
les vues ENGAGÉES, et qu'une expérience avant/après ne mélange jamais deux bases de calcul."""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import statisticien as S  # noqa: E402
from pipeline.youtube import YouTube  # noqa: E402

ok = 0


def verifier(cond: bool, quoi: str) -> None:
    global ok
    if not cond:
        raise AssertionError(quoi)
    ok += 1
    print(f"✅ {quoi}")


# 1. ligne du rapport Analytics → champs stockés (avec et sans « engagedViews »)
complet = {"video": "a", "views": 1000, "engagedViews": 400, "estimatedMinutesWatched": 3000.4,
           "averageViewDuration": 25.4, "averageViewPercentage": 62.34, "subscribersGained": 8}
r = YouTube.ligne_retention(complet)
verifier(r == {"duree_moy_s": 25, "retention_pct": 62.3, "abonnes_gagnes": 8, "vues_engagees": 400,
               "minutes_regardees": 3000.4}, "ligne Analytics complète : vues engagées + minutes regardées")
ancien = {k: v for k, v in complet.items() if k not in ("engagedViews", "estimatedMinutesWatched")}
r = YouTube.ligne_retention(ancien)
verifier("vues_engagees" not in r and "minutes_regardees" not in r and r["abonnes_gagnes"] == 8,
         "repli sans engagedViews : rien d'inventé")
verifier(YouTube.ligne_retention({**complet, "engagedViews": 0})["vues_engagees"] == 0, "0 vue engagée reste 0 (pas None)")
r = YouTube.ligne_retention({"video": "a", "averageViewDuration": None, "averageViewPercentage": None,
                             "subscribersGained": None, "engagedViews": 10})
verifier(r == {"vues_engagees": 10}, "valeur absente (null) : jamais transformée en 0 inventé")

# 1 bis. repli des variantes : seulement sur HTTP 400 (métrique refusée), jamais sur 401/403/429/5xx
import pipeline.youtube as PY  # noqa: E402


class _Rep:
    def __init__(self, code: int, rows=None):
        self.status_code, self.text = code, "x"
        self._rows = rows or []

    def json(self):
        noms = ["video", "views", "averageViewDuration", "averageViewPercentage", "subscribersGained"]
        return {"columnHeaders": [{"name": n} for n in noms], "rows": self._rows}


def _essayer(codes: list[int]) -> tuple[dict, int]:
    appels = []

    def faux_get(url, **kw):
        appels.append(kw["params"]["metrics"])
        return _Rep(codes[min(len(appels) - 1, len(codes) - 1)], [["a", 100, 20, 50.0, 3]])

    vrai_get, vrai_mock, vraie_h = PY.requests.get, PY.mock_mode, YouTube._h
    PY.requests.get, PY.mock_mode, YouTube._h = faux_get, (lambda: False), (lambda self: {})
    try:
        return YouTube.__new__(YouTube).retention(["a"]), len(appels)
    finally:
        PY.requests.get, PY.mock_mode, YouTube._h = vrai_get, vrai_mock, vraie_h


res, n = _essayer([401])
verifier(res == {} and n == 1, "autorisation refusée (401) : 1 seul appel, pas de repli inutile")
res, n = _essayer([500])
verifier(res == {} and n == 1, "panne (500) : 1 seul appel, pas de repli qui fausserait la base")
res, n = _essayer([400, 400, 200])
verifier(n == 3 and res["a"]["duree_moy_s"] == 20 and "vues_engagees" not in res["a"],
         "métrique refusée (400) : repli jusqu'à la variante qui marche, sans vues engagées inventées")
verifier(all("estimatedMinutesWatched" in m for m in YouTube.METRIQUES_RETENTION[:2])
         and "engagedViews" in YouTube.METRIQUES_RETENTION[0]
         and "engagedViews" not in YouTube.METRIQUES_RETENTION[1], "variantes : complète, sans engagedViews, ancienne")

# 2. mesures : heures réelles, pas « vues × durée moyenne »
auj = dt.date(2026, 12, 2)
longue = {"id": "L1", "titre": "Titanic", "type": "longue", "publie": "2026-11-20", "duree_s": 515, "vues": 1000,
          "vues_engagees": 400, "minutes_regardees": 600.0, "duree_moy_s": 120, "retention_pct": 23.3,
          "abonnes_gagnes": 4}
m = S.mesures([longue], auj)[0]
verifier(m["heures"] == 10.0, "heures = minutes regardées / 60 (10 h), pas vues × durée (33,3 h)")
verifier(m["vues_publiques"] == 1000 and m["vues_engagees"] == 400 and m["vues"] == 1000, "vues publiques gardées")
verifier(m["abonnes_1000"] == 10.0 and m["abonnes_1000_base"] == "vues engagées",
         "abonnés pour 1 000 vues sur les vues engagées (4/400, pas 4/1000)")

# 3. minutes inconnues : pas d'heures inventées
sans = {**longue, "id": "L2"}
sans.pop("minutes_regardees")
verifier("heures" not in S.mesures([sans], auj)[0], "minutes inconnues → pas d'heures (jamais l'ancien calcul)")

# 4. base unique : une vidéo sans vues engagées force la base « vues publiques » pour TOUTES les vidéos
sans_eng = {**longue, "id": "L3"}
sans_eng.pop("vues_engagees")
ms = S.mesures([longue, sans_eng], auj)
verifier({x["abonnes_1000_base"] for x in ms} == {"vues publiques"} and ms[0]["abonnes_1000"] == 4.0,
         "base unique : jamais un mélange engagées / publiques dans un même tableau")
# une vidéo toute neuve sans relevé Analytics ne force pas le repli
neuve = {"id": "N1", "titre": "Neuve", "type": "short", "publie": "2026-12-02", "duree_s": 60, "vues": 5}
ms = S.mesures([longue, neuve], auj)
verifier(ms[0]["abonnes_1000_base"] == "vues engagées" and "abonnes_1000" not in ms[1],
         "vidéo sans relevé Analytics : ignorée pour le choix de la base, pas de chiffre inventé")

# 5. expérience avant/après : les deux groupes sont recalculés de la même façon
cfg = {"statistiques": {"age_min_heures": 72, "min_videos_par_groupe": 3, "experiences": [
    {"id": "e", "nom": "test", "depuis": "2026-11-25", "type": "longue",
     "metriques": ["heures", "abonnes_1000"]}]}}


def v(i: int, jour: str, minutes: float, eng: int | None) -> dict:
    d = {"id": f"V{i}", "titre": "t", "type": "longue", "publie": jour, "duree_s": 600, "vues": 1000,
         "minutes_regardees": minutes, "duree_moy_s": 100, "retention_pct": 20.0, "abonnes_gagnes": 5}
    if eng is not None:
        d["vues_engagees"] = eng
    return d


groupe = [v(i, "2026-11-10", 600, 500) for i in range(3)] + [v(i + 3, "2026-11-28", 1200, 500) for i in range(3)]
e = S.experiences(cfg, S.mesures(groupe, auj))[0]
verifier(e["concluable"] and e["comparaison"]["heures"] == {"avant": 10.0, "apres": 20.0}
         and e["comparaison"]["abonnes_1000"] == {"avant": 10.0, "apres": 10.0},
         "expérience : heures réelles et abonnés/1 000 engagées dans les deux groupes")
# un seul relevé « après » sans vues engagées : TOUT le tableau passe en vues publiques (même base des deux côtés)
mixte = groupe[:5] + [v(5, "2026-11-28", 1200, None)]
e = S.experiences(cfg, S.mesures(mixte, auj))[0]
verifier(e["comparaison"]["abonnes_1000"] == {"avant": 5.0, "apres": 5.0},
         "expérience : un relevé sans vues engagées bascule les deux groupes sur la même base (5 / 1 000 publiques)")

# 6. texte envoyé au Statisticien : base annoncée, vues publiques nommées
t = {"releve_du": "2026-12-02", "base_abonnes_1000": "vues engagées", "videos": S.mesures([longue], auj),
     "experiences": [], "longues": S.mesures([longue], auj)}
txt = S._texte(t)
verifier("vues publiques (400 engagées)" in txt and "calculés sur les vues engagées" in txt and "10.0 h regardées" in txt,
         "texte du Statisticien : vues publiques / engagées / heures réelles")

print(f"\n{ok} vérifications OK")
