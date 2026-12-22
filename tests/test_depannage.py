"""14/12 : plus aucun modèle fort le soir. Dépannage d'un jour : Short en modèles légers, relecture de Claude forcée.
Sans réseau. Lancer : python tests/test_depannage.py"""
import copy
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import exigences  # noqa: E402
from pipeline.config import load_config  # noqa: E402

cfg = load_config()
jour = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
oui, non = copy.deepcopy(cfg), copy.deepcopy(cfg)
oui["modeles"]["depannage"] = jour.isoformat()
non["modeles"]["depannage"] = (jour - dt.timedelta(days=1)).isoformat()
m = lambda c, longue: exigences.motifs_retenue(c, jour.isoformat(), {}, {}, {}, longue=longue)
cas = [("actif le jour dit", exigences.depannage(oui)), ("inactif un autre jour", not exigences.depannage(non)),
       ("Short gardé pour relecture", any("dépannage" in x for x in m(oui, False))),
       ("longue gardée pour relecture aussi (22/12)", any("dépannage" in x for x in m(oui, True))),
       ("hors dépannage : pas de motif", not any("dépannage" in x for x in m(non, False)))]
for nom, ok in cas:
    print(("✓ " if ok else "✗ ") + nom)
sys.exit(0 if all(ok for _, ok in cas) else 1)
