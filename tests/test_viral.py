"""23/12 : la réserve virale passe le contrôle de popularité et sort en tête. Lancer : python tests/test_viral.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import popularite as p  # noqa: E402

# 24/12 : une entrée sans faits vérifiés n'est pas dans la réserve (AZERTY : question posée, jamais répondue)
assert all(e.get("faits") for e in p.sujets_viraux()) and p.sujets_viraux()
p.sujets_viraux = lambda: [{"sujet": "Post-it"}, {"sujet": "Four à micro-ondes"}]
assert p.viral("Post-it") and p.viral("Le four à micro-ondes de 1945") and not p.viral("Poste") and not p.viral("Béret basque")
c = dict(p.DEFAUT)
assert p.verdict({"viral": True, "vidiq_volume": 10}, c) == "ok"
assert p.verdict({"viral": False, "vidiq_volume": 10}, c) == "non", "un sujet hors réserve reste filtré"
p.mesurer = lambda i, yt=None, c=None: {"viral": p.viral(i["sujet"]), "vidiq_volume": 50000, "vues_30j": 1 if p.viral(i["sujet"]) else 90000}
g, _ = p.filtrer([{"sujet": "Chocolat"}, {"sujet": "Post-it"}], {}, log=lambda *_: None)
assert [i["sujet"] for i in g] == ["Post-it", "Chocolat"], g
from pipeline import calendrier, viralite as v  # noqa: E402

G = lambda *n: dict(zip(v.CRITERES, n))  # noqa: E731
forte, tiede = {"sujet": "Larmes", "viralite": G(2, 2, 2, 2, 1)}, {"sujet": "Béret", "viralite": G(1, 1, 1, 1, 1)}
niche, sans = {"sujet": "Obscur", "viralite": G(0, 2, 2, 2, 2)}, {"sujet": "Oubli"}
assert [i["sujet"] for i in v.classer([tiede, sans, niche, forte], {})] == ["Larmes", "Oubli"]
assert v.classer([tiede], {}) == [tiede], "jamais zéro idée"
assert v.note({"viralite": {"connu": "x"}}) is None and v.note({"viralite": G(9, 9, 9, 9, 9)}) == 10
p.mesurer = lambda i, yt=None, c=None: {"vidiq_volume": 5000}  # « faible »
g, e = p.filtrer([forte, tiede], {}, log=lambda *_: None)
assert g == [forte] and e == [tiede], "faible en recherche mais très partageable : gardé"
import datetime as dt  # noqa: E402

jeudi = dt.date(2026, 12, 24)
cfg = {"longue": {"actif": True, "jours": [1, 3, 5]}}
assert calendrier.attend_sa_longue({**cfg, "teaser": {"actif": True}}, [], "short", jeudi)
assert not calendrier.attend_sa_longue({**cfg, "teaser": {"actif": False}}, [], "short", jeudi)
print("OK réserve et grille virales")
