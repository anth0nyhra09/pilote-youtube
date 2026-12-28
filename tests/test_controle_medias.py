"""Contrôle des médias (06/12, crash test bloqué à 3/10) : python tests/test_controle_medias.py
1. un plan refusé n'est plus remplacé par une photo de banque d'images, ni par une photo jamais regardée ;
2. les plans sans verdict du contrôle sont redemandés (un appel par chapitre), puis journalisés."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import medias, mock  # noqa: E402
from pipeline.config import ROOT, load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import chemin_historique  # noqa: E402

echecs = []


def verifie(ok: bool, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


# 1. chercher(commons_seul=True) : Wikimedia Commons uniquement, jamais Pexels ni Pixabay
appels = []
vrai_mock = medias.mock_mode
medias.mock_mode = lambda: False
orig = (medias.commons, medias.pexels, medias.pixabay)
medias.commons = lambda q, n=4, *a: appels.append("commons") or []
medias.pexels = lambda *a, **k: appels.append("pexels") or []
medias.pixabay = lambda *a, **k: appels.append("pixabay") or []
try:
    medias.chercher("Operation Fortitude 1944", "archive", "landscape", 6, commons_seul=True)
    verifie(appels == ["commons"], f"archive stricte : Commons seul (appels : {appels})")
    appels.clear()
    medias.chercher("Operation Fortitude 1944", "archive", "landscape", 3)
    verifie(appels == ["commons", "pexels", "pixabay"], f"archive normale : l'ordre d'avant est conservé ({appels})")
finally:
    medias.mock_mode = vrai_mock
    medias.commons, medias.pexels, medias.pixabay = orig

# 2. simulation complète : le contrôle oublie un plan sur quatre à son 1er passage
appels_chercher, appels_controle = [], []
vrai_llm, vrai_chercher = mock.fake_llm, medias.chercher


def llm_etourdi(agent: str, user: str) -> str:
    rep = vrai_llm(agent, user)
    if agent != "controle_medias":
        return rep
    appels_controle.append(user)
    if "tu as oublié" in user:
        return rep  # 2e passage : réponse complète
    d = json.loads(rep)
    d["choix"] = [x for x in d["choix"] if int(x["k"]) % 4 != 0]
    return json.dumps(d)


def chercher_espion(requete, source, orientation="landscape", n=3, commons_seul=False, historique=False, ancre=""):
    appels_chercher.append((source, commons_seul))
    if source == "archive":
        ancres.append(ancre)
    return vrai_chercher(requete, source, orientation, n, commons_seul=commons_seul, historique=historique)


ancres = []
mock.fake_llm = llm_etourdi
medias.chercher = chercher_espion
dossier = ROOT / "sortie" / "test_controle_medias"
shutil.rmtree(dossier, ignore_errors=True)
sortie = io.StringIO()
try:
    with contextlib.redirect_stdout(sortie):
        PiloteLong(load_config(), dossier, forcer=True).lancer()
finally:
    mock.fake_llm, medias.chercher = vrai_llm, vrai_chercher
    chemin_historique().unlink(missing_ok=True)
    shutil.rmtree(dossier, ignore_errors=True)
assert ancres and all(a.strip() for a in ancres), f"chaque recherche d'archive doit nommer le sujet : {ancres}"
journal = sortie.getvalue()

relances = [u for u in appels_controle if "tu as oublié" in u]
verifie(len(relances) >= 1, f"les plans oubliés sont redemandés ({len(relances)} appel(s) de relance)")
verifie(all(len(re.findall(r"\d+", u.split("tu as oublié")[1])) >= 1 for u in relances),
        "chaque relance nomme les plans oubliés")
m = re.search(r"contrôle médias : ([^\n|]+)\| refusés remplacés : (\d+) par une archive Commons, (\d+) par l'IA, "
              r"(\d+) par un plan déjà validé", journal)
verifie(m is not None, "le journal résume les verdicts et les remplacements")
if m:
    verifie("sans" not in m.group(1), f"plus aucun plan sans verdict après la relance ({m.group(1).strip()})")
    verifie("aucun" in m.group(1), "des plans ont été refusés dans la simulation")
verifie(m is not None and m.group(2) == "0",
        "un plan refusé n'est jamais remplacé par une photo que le contrôle n'a pas vue (28/12, module Apollo)")
verifie(any(s == "archive" and not c for s, c in appels_chercher),
        "la recherche d'archive normale (candidats des plans) reste inchangée")
verifie("Résultat" in journal or "résultat" in journal.lower() or len(journal) > 500, "la simulation est allée au bout")

if echecs:
    print(f"\n❌ {len(echecs)} échec(s)")
    sys.exit(1)
print("\nTEST CONTRÔLE MÉDIAS RÉUSSI")
