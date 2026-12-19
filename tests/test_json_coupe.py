"""19/12 : longue Chocolat perdue à 09 h 16 : le vérificateur a renvoyé ~100 verdicts, la réponse a été coupée en plein
milieu (« Expecting value: line 1 column 6583 »), le code a redemandé TOUT et abandonné la longue.
Désormais : la partie complète est gardée et seules les phrases sans verdict sont redemandées.
python tests/test_json_coupe.py"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline.config import ROOT, extract_json, extract_json_tronque, load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402

echecs = []


def verifie(ok, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


# --- 1. récupération d'un JSON coupé -----------------------------------------------------------------------------
verdicts = [{"phrase": i, "verdict": "ok", "source": f"Wikipédia « {i} »"} for i in range(1, 41)]
complet = json.dumps({"premisse_confirmee": True, "verdicts": verdicts}, ensure_ascii=False)
coupe = complet[: complet.index('{"phrase": 31')] + '{"phrase": 31, "verd'  # coupée en plein verdict n°31
try:
    extract_json(coupe)
    verifie(False, "la réponse coupée est bien illisible pour extract_json")
except Exception:  # noqa: BLE001
    verifie(True, "la réponse coupée est bien illisible pour extract_json")
r = extract_json_tronque(coupe)
verifie(isinstance(r, dict) and len(r["verdicts"]) == 30 and r["premisse_confirmee"] is True,
        f"JSON coupé : les 30 verdicts complets sont gardés ({len(r['verdicts']) if r else None})")
verifie(extract_json_tronque('{"verdicts": [{"phrase": 1, "verdict": "ok"}, {"phrase": 2, "ver')["verdicts"][0]["phrase"] == 1,
        "coupée dans la 2e entrée : la 1re reste")
verifie(extract_json_tronque("pas de json") is None and extract_json_tronque('{"verdicts": [{"phra') is None,
        "rien de récupérable = None")
verifie(extract_json_tronque('Voici : ```json\n{"a": [1, 2]}\n```') == {"a": [1, 2]}, "réponse complète inchangée")
verifie(extract_json_tronque('{"t": "guillemet \\" dans le texte", "verdicts": [{"phrase": 1, "verdict": "ok"}, {"phr')
        ["verdicts"] == [{"phrase": 1, "verdict": "ok"}], "guillemets échappés : le découpage reste juste")

# --- 2. la vérification d'une longue redemande SEULEMENT les phrases manquantes ----------------------------------------
CFG = load_config()
SORTIE = ROOT / "sortie" / "test_json_coupe"
shutil.rmtree(SORTIE, ignore_errors=True)
pl = PiloteLong(CFG, SORTIE, forcer=True)
variees = ["En 1860, Lyon compte ses ponts.", "Le maire signe un décret en 1860.", "Un orage frappe Paris en 1860.",
           "La gare ouvre ses portes en 1860.", "Victor écrit à sa sœur en 1860.", "Les ouvriers réclament un salaire.",
           "Un navire quitte Marseille en 1860.", "Le préfet visite les quais du Rhône.", "La foule envahit la place.",
           "Un incendie détruit trois maisons en 1860.", "Le journal titre sur la crue.", "Napoléon III reçoit le maire.",
           "Les cloches sonnent à minuit pile.", "Un pont suspendu cède sous le poids.", "Le chantier reprend en 1860."]
textes = [variees[c * 5:(c + 1) * 5] for c in range(3)]
pl._src = {"cle": "x|None", "llm": "En 1860.", "complet": "En 1860.", "titre": "x"}
appels = []


def ask_coupe(agent, demande, **k):
    appels.append(demande)
    n = int(re.search(r"Script long \((\d+) phrases\)", demande).group(1))
    if len(appels) == 1:  # 1re réponse : seulement les 9 premiers verdicts, puis coupée
        return {"verdicts": [{"phrase": i, "verdict": "ok"} for i in range(1, 10)], "tronque": True}
    numeros = [int(x) for x in re.findall(r"^(\d+)\. ", demande, re.M)]
    return {"verdicts": [{"phrase": i, "verdict": "ok"} for i in numeros]}


pl._ask = ask_coupe
r = pl.verifier_tout({"sujet": "x"}, textes)
verifie(len(appels) == 2, f"réponse coupée : un 2e appel seulement ({len(appels)} appels)")
verifie(not pl.faits.get("impossible"), "réponse coupée puis complétée : vérification rendue, pas d'arrêt")
numeros_2 = [int(x) for x in re.findall(r"^(\d+)\. ", appels[1], re.M)] if len(appels) > 1 else []
verifie(numeros_2 == list(range(10, 16)), f"le 2e appel ne contient que les phrases 10 à 15 ({numeros_2})")
verifie(sum(len(ch) for ch in r) == 15, "toutes les phrases sont conservées")

# aucun progrès au 2e essai : on s'arrête (pas d'essais en série) et la longue est bloquée AVANT la voix
appels.clear()
pl2 = PiloteLong(CFG, SORTIE / "b", forcer=True)
pl2._src = dict(pl._src)
pl2._ask = lambda agent, demande, **k: (appels.append(demande), {"verdicts": [{"phrase": 1, "verdict": "ok"}]})[1]
try:
    pl2.verifier_tout({"sujet": "x"}, textes)
    verifie(False, "verdicts jamais complets = arrêt")
except RuntimeError as e:
    verifie("vérification des faits impossible" in str(e) and len(appels) == 2,
            f"aucun progrès : arrêt après 2 appels ({len(appels)})")

if echecs:
    print(f"\n{len(echecs)} échec(s)")
    sys.exit(1)
print("\ntout est bon")
