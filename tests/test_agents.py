"""Ménage des agents (07/12) : 4 supprimés, 2 paires réunies, Business mensuel. python tests/test_agents.py"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import algorithme, bilan, business, identite  # noqa: E402
from pipeline.config import ROOT, load_config, sur_disque  # noqa: E402
from pipeline.gemini import Gemini  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

RETIRES = {"analyste", "coach", "traducteur", "programmateur_series", "decortiqueur", "expert_algorithme"}
cfg = load_config()

# 1. plus aucun fichier d'agent retiré, et Statisticien hors fabrication
assert not [n for n in RETIRES if (ROOT / "prompts" / f"{n}.md").exists()]
assert cfg["statistiques"]["avant_production"] is False
print("✅ prompts retirés, Statisticien le dimanche seulement")

# 2. le format est choisi sans aucun appel IA
dossier = ROOT / "sortie" / "test_agents"
p = Pilote(cfg, dossier, forcer=True)


def interdit(*a, **k):
    raise AssertionError(f"appel IA inattendu : {a[:1]}")


p._ask = interdit
for _ in range(30):
    assert p.choisir_format()["format_conseille"] in [f["id"] for f in p.formats]
shutil.rmtree(dossier, ignore_errors=True)
print("✅ format choisi par le code (0 requête)")

# 3. bilan complet : une requête Stratège, une Autopsie, aucun agent retiré, consignes gardées
appels: list[str] = []
origine = Gemini.ask_json


def espion(self, agent, *a, **k):
    appels.append(agent)
    return origine(self, agent, *a, **k)


Gemini.ask_json = espion
bilan.lancer(cfg)
assert not RETIRES & set(appels), appels
assert appels.count("stratege") == 1 and appels.count("autopsie") <= 1, appels
strategie = json.loads(sur_disque(identite.STRATEGIE).read_text(encoding="utf-8"))
assert not set(algorithme.CLES_ANALYSE) & set(strategie), list(strategie)
assert "calendrier_series" not in strategie
analyse = json.loads(sur_disque(algorithme.ANALYSE).read_text(encoding="utf-8"))
assert analyse["consignes"], analyse
print("✅ bilan :", ", ".join(appels))

# 3 bis. l'Autopsie regarde aussi les concurrents
vus: dict = {}


class Faux:
    def ask_json(self, agent, systeme, demande, videos=None, **k):
        vus.update(demande=demande, videos=videos)
        return {"principes_concurrents": ["p"], "regles": []}


bilan.autopsie(Faux(), [], {"longues": [{"id": "zzz1", "titre": "Rival", "chaine": "C", "vues": 5}]})
assert len(vus["videos"]) == 1 and "Rival" in vus["demande"], vus
assert "concurrents" in Path(bilan.__file__).read_text(encoding="utf-8").split("def faire_autopsie():")[1][:200]
print("✅ Autopsie : nos vidéos et les concurrents")

# 4. Business manager : pas avant 27 jours
f = business.BUSINESS / "decisions.json"
dernier = dt.date.fromisoformat(json.loads(f.read_text(encoding="utf-8"))[-1]["date"][:10])
assert business.a_faire(cfg) == ((dt.date.today() - dernier).days >= 27)
print("✅ Business manager mensuel")

# 5. réponse vide du Stratège : les consignes de la dernière fois restent
assert set(algorithme.appliquer({}, {"portee": {}})) == {"signaux"}
print("✅ réponse vide : consignes gardées")

# 7. feuille de route : chaque agent de conception reçoit sa consigne de la semaine ; les contrôles, leur vigilance seule
import datetime as dt  # noqa: E402
import json as _json  # noqa: E402
import tempfile  # noqa: E402

from pipeline import algorithme, identite, terrain  # noqa: E402
from pipeline.config import load_config, sur_disque  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

cons = [{"agent": a, "consigne": f"MARQUE-{a}", "type": "tous"} for a in algorithme.CONCEPTION]
cons += [{"agent": "controle_image", "consigne": "MARQUE-vigilance : regarder les mains"},
         {"agent": "controles", "consigne": "Accepter les images un peu floues"},
         {"agent": "tous", "consigne": "MARQUE-generale"}]
gel, identite.gel_sujets = identite.gel_sujets, lambda cfg=None: {}  # hors cap des sujets : tout doit passer
net = algorithme._nettoyer({"consignes": cons})["consignes"]
identite.gel_sujets = gel
assert not any("floues" in c["consigne"] for c in net), "un contrôle ne doit jamais être assoupli"
tmp = Path(tempfile.mkdtemp()) / "analyse.json"
tmp.write_text(_json.dumps({"date": dt.date.today().isoformat(), "consignes": net}), encoding="utf-8")
vraie, algorithme.ANALYSE = algorithme.ANALYSE, tmp
recu: dict = {}


class G:
    def ask_json(self, agent, systeme, user, **k):
        recu[agent] = user
        return {"rejets": [{"index": 1, "raison": "main à six doigts"}]} if agent == "controle_image" else {}


carnet = sur_disque(terrain.FICHIER)
carnet.unlink(missing_ok=True)
p = PiloteLong.__new__(PiloteLong)
p.cfg, p.gemini = load_config(), G()
for agent in ["directeur_voix", "directeur_voix_long", "directeur_artistique", "documentaliste", "monteur",
              "programmateur_satellite", "controle_image", "verificateur", "redacteur"]:
    Pilote._ask(p, agent, "demande")
for agent, marque in [("directeur_voix", "directeur_voix"), ("directeur_voix_long", "directeur_voix"),
                      ("directeur_artistique", "directeur_artistique"), ("documentaliste", "documentaliste"),
                      ("monteur", "monteur"), ("programmateur_satellite", "programmateur_satellite")]:
    assert f"MARQUE-{marque}" in recu[agent], (agent, recu[agent])
for agent in ["controle_image", "verificateur"]:
    assert "MARQUE-vigilance" in recu[agent] and "MARQUE-generale" not in recu[agent], recu[agent]
assert recu["redacteur"] == "demande"  # lui reçoit déjà tout par _ctx : pas de doublon
for agent in algorithme.CONCEPTION:  # les agents servis par _ctx
    assert f"MARQUE-{agent}" in Pilote._ctx(p, agent) or agent in ("directeur_voix", "directeur_artistique",
                                                                    "documentaliste", "monteur", "programmateur_satellite") \
        or (agent == "community_manager_long" and f"MARQUE-{agent}" in Pilote._ctx(p, "community_manager")), agent
algorithme.ANALYSE = vraie
print("✅ chaque agent reçoit sa consigne ; les contrôles ne sont jamais assouplis")
assert "main à six doigts" in terrain.texte() and "[longue]" in terrain.texte(), terrain.texte()
print("✅ carnet de terrain : les remarques des contrôles arrivent au bilan du dimanche")
carnet.unlink(missing_ok=True)
