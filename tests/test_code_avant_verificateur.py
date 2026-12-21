"""21/12 (refonte) : le CODE voit les défauts d'un texte AVANT le vérificateur LLM (−2 à −6 appels forts par échec).
Texte réel refusé le 11/12 (Short Concorde). Sans réseau. Lancer : python tests/test_code_avant_verificateur.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.config import CleRefusee, load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

CFG = load_config()
SORTIE = Path(__file__).resolve().parents[1] / "sortie" / "test_code_avant_verif"
SOURCE = ("Concorde est un avion de ligne supersonique. Le prototype 001 effectue son premier vol le 2 mars 1969 à Toulouse. "
          "Il vole à Mach 2,02 en croisière à une altitude de 18 300 m. Le vol Paris New York dure environ 3 h 30. "
          "Le 25 juillet 2000, le vol 4590 d'Air France s'écrase à Gonesse. Il est retiré du service en 2003 après 27 ans.")
MAUVAIS = ["Traverser l'Atlantique en trois heures semblait impossible avant l'arrivée du Concorde.",
           "Le 2 mars 1969, le prototype décolle de Toulouse sous les yeux du monde.",
           "En croisière, il file à Mach 2,04 à 18 000 mètres d'altitude pour battre tous les records.",
           "Mais sa consommation excessive de carburant rend rapidement son exploitation lourdement déficitaire.",
           "Aujourd'hui, aucun avion de ligne civil ne dépasse le mur du son."]
BON = ["Traverser l'Atlantique en 3 h 30 semblait impossible avant l'arrivée du Concorde.",
       "Le 2 mars 1969, le prototype décolle de Toulouse.",
       "En croisière, il vole à Mach 2,02 à 18 300 mètres d'altitude.",
       "Le 25 juillet 2000, le vol 4590 d'Air France s'écrase à Gonesse.",
       "En 2003, il est retiré du service après 27 ans d'exploitation.",
       "Le prototype 001 effectue son premier vol à Toulouse.",
       "Le vol Paris New York dure environ 3 h 30.",
       "Le vol 4590 d'Air France relie Paris à New York en 3 h 30 environ.",
       "Chaque légende a ses vérités cachées : abonne-toi pour la suivante."]

ratés: list[str] = []


def ok(nom, cond, detail=""):
    print(("✅ " if cond else "❌ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        ratés.append(nom)


def pilote():
    p = Pilote(CFG, SORTIE, forcer=True)
    p._src = {"cle": "Concorde|None", "llm": SOURCE, "complet": SOURCE, "titre": "Concorde"}
    return p


sujet = {"sujet": "Concorde", "format": "fait_choc"}

# 1. texte avec un défaut vu par le code : réécrit d'abord, AUCUN appel au vérificateur avant
p = pilote()
appels: list[str] = []


def ask(agent, user, **k):
    appels.append(agent)
    return {"phrases": BON, "titre_ecran": "Concorde"}


p._ask = ask
r = p._corriger_avant_verif(sujet, {"phrases": list(MAUVAIS), "titre_ecran": "Concorde"}, "Concorde")
ok("défaut vu par le code : réécriture par le scénariste", appels == ["scenariste"] and r["phrases"] == BON, (appels, r))
ok("aucun appel au vérificateur avant la réécriture", "verificateur" not in appels)

# 2. texte propre : aucun appel
p = pilote()
appels.clear()
p._ask = ask
r = p._corriger_avant_verif(sujet, {"phrases": list(BON), "titre_ecran": "Concorde"}, "Concorde")
ok("texte propre : aucun appel, texte inchangé", appels == [] and r["phrases"] == BON, appels)

# 3. réécriture impossible (panne) : le texte passe tel quel, sans planter
p = pilote()


def panne(agent, user, **k):
    raise RuntimeError("quota")


p._ask = panne
r = p._corriger_avant_verif(sujet, {"phrases": list(MAUVAIS), "titre_ecran": "Concorde"}, "Concorde")
ok("réécriture en panne : le texte passe tel quel", r["phrases"] == MAUVAIS, r)

# 4. clé refusée : l'erreur remonte (jamais avalée)
p = pilote()


def refusee(agent, user, **k):
    raise CleRefusee("clé refusée")


p._ask = refusee
try:
    p._corriger_avant_verif(sujet, {"phrases": list(MAUVAIS), "titre_ecran": "Concorde"}, "Concorde")
    ok("clé refusée : l'erreur remonte", False)
except CleRefusee:
    ok("clé refusée : l'erreur remonte", True)

print("\n❌ " + ", ".join(ratés) if ratés else "\n✅ tout est bon")
sys.exit(1 if ratés else 0)
