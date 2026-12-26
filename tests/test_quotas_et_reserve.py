"""12/12 (longue Marie Curie « 30 fichiers différents, 98 plans réutilisés sur 143 » ; quotas vidés par des appels
renvoyés après 150 s) : python tests/test_quotas_et_reserve.py
1. une demande restée sans réponse n'est jamais renvoyée (elle compte dans le quota du jour) ;
2. plus aucun modèle fort libre = rien n'est lancé (pas d'échecs en série qui arrêtent la journée) ;
3. des plans qui reçoivent tous les mêmes résultats sont complétés par la réserve d'archives, contrôlée."""
from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
os.environ["PILOTE_MOCK"] = "1"

import requests  # noqa: E402

from pipeline import calendrier, exigences, gemini, medias, mock  # noqa: E402
from pipeline.config import ROOT, Compteur, load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote, chemin_historique  # noqa: E402

CFG = load_config()
echecs = []


def verifie(ok: bool, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


# 1. délai dépassé : une seule demande, et le modèle suivant prend la suite
g = gemini.Gemini(CFG, Compteur(10000))
g.cle = "test"
appels = []
vrai_post = requests.post


def post_muet(url, **kw):
    appels.append(url)
    raise requests.exceptions.ReadTimeout("pas de réponse")


requests.post = post_muet
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            g._post("gemini-test", {})
            erreur = ""
        except RuntimeError as e:
            erreur = str(e)
finally:
    requests.post = vrai_post
verifie(len(appels) == 1, f"pas de réponse = une seule demande envoyée ({len(appels)})")
verifie("pas de réponse" in erreur, "et une erreur claire, traitée comme un modèle en panne")

# 2. quotas forts vides
forts = [m for m in CFG["modeles"]["texte"] if not gemini.Gemini.faible(m)]
verifie(gemini.Gemini.forts_epuises(CFG, set(forts)), "tous les forts épuisés = détecté (même si les « lite » restent)")
verifie(not gemini.Gemini.forts_epuises(CFG, set(forts[1:])), "un fort libre = on produit")
CFG["modeles"] = {**CFG["modeles"], "depannage": ""}  # le dépannage d'un jour ne doit pas casser ce test
exigences.plan_b_claude = lambda *a, **k: False  # 21/12 : un texte forcé par Claude dans data/sujets_forces.json (plan B du jour) ne doit pas non plus casser ce test
p = Pilote(CFG, ROOT / "sortie" / "test_reserve_creneau")
p.histo = []
p.gemini.morts = set(forts)
with contextlib.redirect_stdout(io.StringIO()):
    creneau = p.creneau()
verifie(creneau is None, "sans modèle fort, aucune fabrication n'est lancée (aucun échec inscrit)")
p.forcer = True
with contextlib.redirect_stdout(io.StringIO()):
    creneau = p.creneau()
verifie(creneau == 0, "une demande « forcer » reste exécutée")
shutil.rmtree(ROOT / "sortie" / "test_reserve_creneau", ignore_errors=True)

# 2 ter. un signalement « épuisé » expire : le 12/12 les mêmes modèles répondaient 1 h 30 plus tard
maintenant = dt.datetime(2026, 12, 12, 11, 0, tzinfo=dt.timezone.utc)
q = {"epuises": ["a", "b", "c"], "epuises_a": {"a": "2026-12-12T08:30:00+00:00", "b": "2026-12-12T10:00:00+00:00"}}
verifie(gemini.epuises_actifs(q, maintenant) == {"b"}, "épuisé depuis moins de 2 h = écarté ; plus vieux = réessayé")
ecrit = gemini.Gemini(CFG, Compteur(10000))
vrai_mode_g, gemini.mock_mode = gemini.mock_mode, lambda: False
with tempfile.TemporaryDirectory() as d:
    ecrit._fichier_quotas = lambda: Path(d) / "essai.json"
    try:
        ecrit._noter("gemini-test", epuise=True)
        relu = calendrier.modeles_epuises(ecrit.quotas["fenetre"], Path(d))
    finally:
        gemini.mock_mode = vrai_mode_g
verifie(relu == {"gemini-test"}, f"un épuisement noté est daté et relu par le calendrier ({relu})")

# 2 quater. un jour de longue : la longue d'abord ; après un essai raté, le Short d'abord
midi = dt.datetime(2026, 12, 12, 9, 13, tzinfo=calendrier.PARIS)
c = calendrier.a_produire(CFG, [], midi, None, set())
verifie(c == ("longue", midi.date()), f"samedi matin : la longue d'abord ({c})")
ratee = [{"type": "longue", "date": "2026-12-12", "pour": "2026-12-12", "statut": "echec"}]
c = calendrier.a_produire(CFG, ratee, midi, None, set())
verifie(c == ("short", midi.date()), f"longue déjà ratée ce jour : le Short d'abord ({c})")
c = calendrier.a_produire(CFG, ratee, midi, "longue", set())
verifie(c == ("longue", midi.date()), f"et la longue garde son essai ensuite ({c})")

# 2 bis. la réserve réelle (sans simulation) : page après page, sans les fichiers déjà pris
vrai_commons, vrai_mode, pages = medias.commons, medias.mock_mode, []


def commons_pages(requete, n=4, exige="", ancre="", offset=0):
    pages.append((requete, offset, ancre))
    return [{"id": f"commons-{offset + i}", "genre": "image"} for i in range(20)] if offset < 100 else []


medias.commons, medias.mock_mode = commons_pages, lambda: False
try:
    stock = medias.reservoir("General Sherman (arbre)", "General Sherman", n=30, exclus={"commons-0"})
finally:
    medias.commons, medias.mock_mode = vrai_commons, vrai_mode
verifie(len(stock) == 30 and len({c["id"] for c in stock}) == 30 and "commons-0" not in {c["id"] for c in stock},
        f"réserve : 30 fichiers différents, sans ceux déjà pris ({len(stock)})")
verifie([(q, o) for q, o, _ in pages] == [("General Sherman", 0), ("General Sherman", 50)],
        f"réserve : page suivante demandée, sans la précision entre parenthèses ({[(q, o) for q, o, _ in pages]})")
verifie(all("General Sherman (arbre)" in a for _, _, a in pages), "réserve : le fichier doit toujours nommer le sujet")

# 3. toutes les recherches renvoient les 6 mêmes fichiers (le cas Marie Curie) : la réserve complète
vrai_chercher, vraie_reserve = medias.chercher, medias.reservoir
reserves = []


def chercher_pauvre(requete, source, orientation="landscape", n=3, commons_seul=False, historique=False, ancre=""):
    return vrai_chercher("toujours la même", "archive", orientation, min(n, 6))


def reserve_espion(sujet, ancre, n=150, exclus=None, wiki=""):
    r = vraie_reserve(sujet, ancre, n, exclus, wiki)
    reserves.append((n, len(r), set(exclus or ())))
    return r


def lancer_longue() -> str:
    dossier = ROOT / "sortie" / "test_reserve"
    shutil.rmtree(dossier, ignore_errors=True)
    sortie = io.StringIO()
    try:
        with contextlib.redirect_stdout(sortie):
            PiloteLong(load_config(), dossier, forcer=True).lancer()
    except Exception as e:  # noqa: BLE001
        sortie.write(f"ÉCHEC {type(e).__name__}: {e}")
    finally:
        chemin_historique().unlink(missing_ok=True)
        shutil.rmtree(dossier, ignore_errors=True)
    return sortie.getvalue()


# aucun fichier d'une longue d'époque ne doit être téléchargé sans avoir été proposé au contrôle
vrai_planche, vrai_dl, vus_au_controle, pris = medias.planche_candidats, medias.telecharger, set(), []
medias.planche_candidats = lambda groupes, dest: (vus_au_controle.update(x["id"] for _, g in groupes for x in g),
                                                  vrai_planche(groupes, dest))[1]
medias.telecharger = lambda c, dest, max_mo=90, **k: (pris.append(c["id"]), vrai_dl(c, dest, **k))[1]
demandes_plan, vrai_llm = [], mock.fake_llm
mock.fake_llm = lambda agent, user: (demandes_plan.append(user) if agent == "architecte" else None,
                                     vrai_llm(agent, user))[1]
medias.chercher = chercher_pauvre
try:
    medias.reservoir = lambda *a, **k: []  # sans réserve : la panne d'aujourd'hui
    from pipeline import cloudflare
    from pipeline.config import QuotaEpuise

    def sans_ia(*a, **k):  # 13/12 : les images IA complètent désormais ; ce cas vise le quota IA vide
        raise QuotaEpuise("plus d'images IA")

    vraie_ia, cloudflare.generer_image = cloudflare.generer_image, sans_ia
    journal = lancer_longue()
    verifie("visuels insuffisants" in journal, "sans réserve : la longue échoue bien (comme le 12/12)")
    medias.reservoir = reserve_espion
    pris.clear()
    vus_au_controle.clear()
    journal = lancer_longue()
finally:
    cloudflare.generer_image = vraie_ia
    medias.chercher, medias.reservoir = vrai_chercher, vraie_reserve
    medias.planche_candidats, medias.telecharger = vrai_planche, vrai_dl
    mock.fake_llm = vrai_llm
verifie(bool(demandes_plan) and "Sources disponibles" in demandes_plan[0],
        "le plan de la longue est fait avec les sources sous les yeux")
verifie("sujet historique ou daté" in journal, "la simulation porte bien sur un sujet d'époque")
verifie(bool(reserves) and reserves[0][1] > 0, f"la réserve d'archives est appelée ({len(reserves)} tour(s))")
verifie("visuels insuffisants" not in journal and "ÉCHEC" not in journal, "avec la réserve : la longue va au bout")
verifie(bool(pris) and set(pris) <= vus_au_controle,
        f"chaque fichier pris a d'abord été montré au contrôle ({len(set(pris) - vus_au_controle)} sans contrôle)")
if "ÉCHEC" in journal or "visuels insuffisants" in journal:
    print(journal[-1500:])

if echecs:
    print(f"\n❌ {len(echecs)} échec(s)")
    sys.exit(1)
print("\nTEST QUOTAS ET RÉSERVE RÉUSSI")
