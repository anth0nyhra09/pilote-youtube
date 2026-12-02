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

# 7. (02/12, Anthony) Shorts jugés dès 24 h, longues à 72 h ; durée courte contre 1 minute et plus
verifier(S.age_min_h("short") == 24 and S.age_min_h("longue") == 72 and S.age_min_h(None) == 72,
         "âge minimal : Shorts 24 h, longues 72 h")
verifier(S.age_min_h("short", {"statistiques": {"age_min_heures_short": 12}}) == 12, "âge minimal des Shorts réglable dans config.yaml")
cfg_d = {"statistiques": {"min_videos_par_groupe": 3, "experiences": [
    {"id": "d", "nom": "durée", "depuis": "2026-11-29", "type": "short", "comparer": "duree_classe", "seuil_apres": 6,
     "metriques": ["abonnes_1000"]}]}}


def court(i: int, duree: int, jour: str, vues: int = 100) -> dict:
    return {"id": f"S{i}", "titre": "s", "type": "short", "publie": jour, "duree_s": duree, "vues": vues,
            "vues_engagees": vues // 2, "duree_moy_s": 20, "retention_pct": 50.0, "abonnes_gagnes": 1}


shorts = [court(i, 36, "2026-11-29") for i in range(3)] + [court(i + 3, 70, "2026-11-30") for i in range(3)]
ms = S.mesures(shorts, dt.date(2026, 12, 2))
verifier({m["duree_classe"] for m in ms} == {"moins d'1 min", "1 min et plus"}, "classe de durée : court / 1 min et plus")
e = S.experiences(cfg_d, ms)[0]
verifier(e["concluable"] and set(e["par_modele"]) == {"moins d'1 min", "1 min et plus"},
         "expérience shorts_duree : 2 classes de 3 Shorts de plus de 24 h comparées")
# un Short de 30 h compte, un Short de 20 h non (24 h pour les Shorts) ; une longue de 30 h ne compte pas (72 h)
vieux = [{**court(0, 36, "2026-12-01"), "publie_iso": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=30)).isoformat()},
         {**court(1, 36, "2026-12-01"), "publie_iso": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).isoformat()},
         {**court(2, 36, "2026-12-01"), "type": "longue",
          "publie_iso": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=30)).isoformat()}]
res = {x["id"]: x for x in S.experiences({"statistiques": {"experiences": [
    {"id": "u", "nom": "u", "depuis": "2026-12-05", "type": "short"},
    {"id": "l", "nom": "l", "depuis": "2026-12-05", "type": "longue"}]}}, S.mesures(vieux, dt.date.today()))}
verifier(res["u"]["videos_avant"] == 1 and res["l"]["videos_avant"] == 0,
         "âge : Short de 30 h compté, Short de 20 h exclu, longue de 30 h exclue")
t_txt = S._texte({"releve_du": "x", "base_abonnes_1000": "vues engagées", "videos": S.mesures(vieux, dt.date.today()),
                  "experiences": [], "longues": []})
verifier("MOINS DE 24 H" in t_txt and "MOINS DE 72 H" in t_txt, "texte du Statisticien : seuil 24 h pour un Short, 72 h pour une longue")

# 8. (audit 02/12) garde de durée, Short trop long raccourci, Short sans relevé Analytics ni jugé ni compté
from pipeline.config import load_config, nb_mots  # noqa: E402
from pipeline.identite import regle_duree_short  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

for texte, attendu in [("Les Shorts doivent durer au moins 1 minute", True), ("Viser des Shorts de 60 à 75 s", True),
                       ("Un Short de 1 min retient mieux", True), ("Shorts de 35 à 45 s : meilleure rétention", True),
                       ("Ne pas dépasser 90 s d'introduction dans une longue", False),
                       ("Dans un Short, relancer toutes les 10 s", False), ("Terminer par une question", False)]:
    verifier(regle_duree_short(texte) is attendu, f"durée de Short écrite par un agent : « {texte[:45]} » → {'refusée' if attendu else 'permise'}")

p8 = Pilote.__new__(Pilote)
p8.cfg = load_config()
f8 = p8.cfg["format"]
maxi8 = int(p8.cfg["voix"]["debit_cible"] * f8["duree_max"] * 0.95)
long_ = ["Tu as 14 ans et tu portes des pierres de 200 kilos aujourd'hui."] + \
        [f"Phrase {i} " + "mot " * (i + 8) + "fin du développement." for i in range(1, 11)] + \
        ["La chute arrive ici, simple et nette pour finir.", "Abonne-toi pour ne rien rater de la suite."]
avant8 = len(long_)
res8 = p8._raccourcir({"phrases": list(long_)})["phrases"]
verifier(avant8 > f8["phrases_max"] and f8["phrases_min"] <= len(res8) <= f8["phrases_max"]
         and sum(nb_mots(x) for x in res8) <= maxi8, "Short trop long (12 phrases) : raccourci dans le format (≤ 10 phrases, mots max)")
verifier(res8[0] == long_[0] and res8[-2:] == long_[-2:], "raccourcir garde l'accroche, la chute et l'appel (milieu seulement)")
ok8 = ["Une accroche courte de test ici.", "Deuxième phrase assez longue pour compter quelques mots utiles ici.",
       "Troisième phrase assez longue pour compter quelques mots utiles ici encore.",
       "Quatrième phrase assez longue pour compter quelques mots utiles ici.", "Cinquième phrase qui développe le sujet proprement.",
       "Sixième phrase qui développe le sujet proprement aussi.", "Septième phrase qui prépare la chute finale du Short.",
       "La chute est ici, simple et nette.", "Abonne-toi pour ne rien rater."]
verifier(p8._raccourcir({"phrases": list(ok8)})["phrases"] == ok8, "Short dans le format : rien n'est retiré")

# Short de 30 h SANS relevé Analytics (retard de 1 à 2 jours) : ni compté dans l'expérience ni jugé
sans_an = {**court(0, 36, "2026-12-01"), "publie_iso": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=30)).isoformat()}
for k in ("vues_engagees", "duree_moy_s", "retention_pct", "abonnes_gagnes"):
    sans_an.pop(k)
verifier(S.sans_releve(sans_an) and not S.sans_releve(court(1, 36, "2026-12-01")), "sans_releve : vrai sans aucun chiffre Analytics")
res8 = S.experiences({"statistiques": {"experiences": [{"id": "u", "nom": "u", "depuis": "2026-12-05", "type": "short",
                                                        "metriques": ["abonnes_1000", "duree_moy_s"]}]}},
                     S.mesures([sans_an, vieux[0]], dt.date.today()))[0]
verifier(res8["videos_avant"] == 1, "expérience : un Short de 30 h sans relevé Analytics n'est pas compté (1 sur 2)")

print(f"\n{ok} vérifications OK")
