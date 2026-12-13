"""08/12 (Anthony : « dorénavant ça sort à l'heure ») : une vidéo retenue pour contrôle et pas relue ne vide plus la
soirée ; passages de rattrapage avant la sortie. Sans réseau."""
import datetime as dt
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import calendrier  # noqa: E402
from pipeline.config import load_config  # noqa: E402

CFG = load_config()
CFG["controle_publication"] = {**CFG["controle_publication"], "reparer_au_lieu_de_bloquer": False}  # 13/12 : ces tests visent le mode strict


def a(jour, h):
    return dt.datetime.fromisoformat(f"{jour}T{h}:00").replace(tzinfo=calendrier.PARIS)


def retenue(t, pour, fait):
    return {"type": t, "pour": pour, "date": fait, "statut": "fabriquee", "controle_claude": {"etat": "en_attente"}}


def choix(histo, quand, t):
    c = calendrier.a_produire(CFG, histo, quand, t, set())
    return (c[0], c[1].isoformat()) if c else None


MER, J = "2026-12-09", "2026-12-09"
h = [retenue("short", J, J)]
assert choix(h, a(J, "11:53"), "short") != ("short", J), "avant 15 h : Claude a le temps de la relire"
assert choix(h, a(J, "15:17"), "short") == ("short", J), "pas relue à 15 h : une autre la remplace"
assert calendrier.remplacement(h, "short", a(J, "15:17"))
assert not calendrier.remplacement([], "short", a(J, "15:17"))
assert choix(h * 2, a(J, "16:33"), "short") != ("short", J), "au plus un remplacement : jamais en série"
JEU = "2026-12-10"
assert choix([retenue("longue", JEU, JEU)], a(JEU, "15:17"), "longue") != ("longue", JEU), \
    "longue faite le jour même : quotas entamés, pas de 2e longue"
assert choix([retenue("longue", JEU, "2026-12-08")], a(JEU, "15:17"), "longue") == ("longue", JEU)

reveil = (RACINE / ".github/workflows/reveil.yml").read_text(encoding="utf-8")
for passage in ("dans 9 13", "dans 11 53", "dans 13 13", "dans 15 17", "dans 16 33", "dans 20 47"):
    assert passage in reveil, passage

from pipeline.orchestre import Pilote  # noqa: E402


class Faux:
    cfg = CFG


sensible = {"sujet": "Hitler et la guerre"}
sage = {"sujet": "Le croissant"}
p = Faux()
p.remplacement = True
assert Pilote._sans_sensibles(p, [sensible, sage]) == [sage]
assert Pilote._sans_sensibles(p, [sensible]) == [sensible], "faute de mieux : on garde (elle sera relue)"
p.remplacement = False
assert Pilote._sans_sensibles(p, [sensible, sage]) == [sensible, sage]
print("OK")

# --- audit du 08/12 : validation après remplacement, message du soir, dernier essai, fusion de l'historique
def prog(t, pour, publication, **k):
    return {"type": t, "pour": pour, "date": pour, "statut": "programmee", "publication": publication, **k}


orig = {**retenue("short", J, J), "heure_prevue": f"{J}T17:30:00Z"}
rempl = prog("short", J, f"{J}T17:30:00Z")
q = calendrier.apres_validation(CFG, [orig, rempl], orig, a(J, "17:00"))
assert q == f"{JEU}T17:30:00Z", ("jamais 2 Shorts le même jour", q)
autre = retenue("short", J, J)
q = calendrier.apres_validation(CFG, [orig, autre], orig, a(J, "19:00"))
assert q is None, ("une vidéo en attente ne bloque pas la validée : elle sort ce soir", q)

tard = {**retenue("longue", "2026-12-08", J), "heure_prevue": f"{J}T16:30:00Z"}
m = calendrier.etat_du_soir(CFG, [tard], a(J, "15:20"))
assert "⏳ Vidéo longue : en attente du contrôle de Claude" in m, m

rate = {"type": "short", "date": J, "statut": "echec"}
assert calendrier.abandon([rate] * 2, "short", a(J, "13:13"))
assert not calendrier.abandon([rate] * 2, "short", a(J, "15:17")), "un dernier essai l'après-midi"
assert calendrier.abandon([rate] * 3, "short", a(J, "16:33"))
assert calendrier.abandon([rate] * 2 + [prog("short", J, f"{J}T17:30:00Z")], "short", a(J, "15:17"))

att = {"video_id": "A", "statut": "fabriquee", "controle_claude": {"etat": "en_attente"}}
val = {"video_id": "A", "statut": "programmee", "publication": "x", "controle_claude": {"etat": "valide"}}
neuve = {"video_id": "B", "statut": "programmee"}
assert calendrier.fusionner_decisions([att, neuve], [val]) == [val, neuve], "la décision de Claude n'est jamais écrasée"
assert calendrier.fusionner_decisions([att], [att]) == [att]
print("OK audit")
