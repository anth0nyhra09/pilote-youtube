"""Quota d'images IA épuisé (07/12 : Short « Concorde » bloqué, 13 photos hors sujet cherchées avec les premiers mots
anglais de la consigne) → vraies photos du SUJET (Wikimedia Commons), créditées — python tests/test_images_secours.py"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import cloudflare, medias  # noqa: E402
from pipeline.config import ROOT, QuotaEpuise, load_config  # noqa: E402
from pipeline.mock import fake_image  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402


ia_dispo = [False]


appels_ia: list[str] = []


def pas_ia(cfg, compteur, prompt, dest, *a, **k):
    appels_ia.append(prompt)
    if ia_dispo[0]:  # image factice, sans toucher au compteur de quota réel
        return fake_image(prompt, dest, 540, 960)
    raise QuotaEpuise("Budget images du jour atteint (0/148 neurones)")


cloudflare.generer_image = pas_ia

appels: list[tuple] = []
archives = [0]  # nombre de photos d'archive disponibles
vides: set[str] = set()  # recherches qui ne trouvent rien


def chercher(requete, source, orientation="landscape", n=3, commons_seul=False, historique=False, ancre=""):
    appels.append((requete, source, commons_seul or historique))
    nom = "commons" if source == "archive" else "pixabay"
    dispo = 0 if requete in vides else (archives[0] if source == "archive" else 40)
    cle = "" if source == "archive" else requete[:12] + "-"  # archives : mêmes photos quel que soit le mot cherché
    return [{"id": f"{nom}-{cle}{i}", "genre": "image", "url": "mock", "apercu": "mock",
             "graine": f"{requete}{i}", "orientation": "portrait",
             "credit": f"Photo {i} — auteur (CC BY-SA 4.0), Wikimedia Commons" if nom == "commons" else None}
            for i in range(min(n, dispo))]


medias.chercher = chercher

lies = [0]  # fichiers LIÉS au sujet (article, catégorie), lus sans le moteur de recherche (01/01)


def reservoir(sujet, ancre, n=150, exclus=None, wiki=""):
    return [{"id": f"lie-{i}", "genre": "image", "url": "mock", "apercu": "mock", "graine": f"lie{i}",
             "orientation": "portrait", "credit": f"Fichier lié {i} — auteur (CC0), Wikimedia Commons"}
            for i in range(min(n, lies[0])) if f"lie-{i}" not in (exclus or ())]


medias.reservoir = reservoir

CONSIGNE = "Documentary photograph, close-up of an elderly woman looking at the sky, 35mm film"
phrases = [f"Phrase {i} sur le Concorde." for i in range(8)]
stock_demande = [""]
demandes_qa: list[str] = []
rejeter: list[int] = []  # numéros refusés au 1er tour du contrôle image
toujours: list[int] = []  # numéros refusés aussi aux tours suivants
precis: list[str] = []  # recherche d'archive précise donnée par le directeur artistique
par_plan: list[str] = []  # 10/12 : recherche Commons propre à chaque plan (« commons »)


def ask(agent, demande, **k):
    if agent == "directeur_artistique":
        return {"style": "", "archive": precis[0] if precis else "",
                "images": [{"phrase": i // 2 + 1, "stock": stock_demande[0], "prompt": CONSIGNE,
                            "commons": par_plan[i] if i < len(par_plan) else ""} for i in range(16)]}
    if agent == "controle_image":
        demandes_qa.append(demande)
        refus = rejeter if len(demandes_qa) == 1 else toujours
        return {"rejets": [{"index": i, "raison": "hors sujet"} for i in refus]}
    return {}


dossier = ROOT / "sortie" / "test_images_secours"
shutil.rmtree(dossier, ignore_errors=True)
p = Pilote(load_config(), dossier, forcer=True)
p.cfg["images"]["paralleles"] = 1  # ordre fixe : la photo n° 0 va au plan n° 0 (sinon le test est aléatoire)
p._ask = ask
SUJET = {"format": "pov", "sujet": "Concorde", "wiki": "concorde (avion)"}
SCRIPT = {"phrases": phrases, "epoque_lieu": "1976, Paris", "titre_ecran": "Concorde"}
MODERNE = {"phrases": phrases, "epoque_lieu": "Paris aujourd'hui", "titre_ecran": "Concorde"}
erreurs: list[str] = []


def verifie(nom: str, ok: bool):
    print(("✅" if ok else "❌") + " " + nom)
    if not ok:
        erreurs.append(nom)


def fabrique(nb_archives: int, stock: str = "", script: dict | None = None):
    appels.clear()
    demandes_qa.clear()
    appels_ia.clear()
    archives[0], stock_demande[0] = nb_archives, stock
    try:
        return p.branche_images(dict(SUJET), script or SCRIPT)
    except RuntimeError as e:
        return str(e)


imgs = fabrique(16)
verifie("aucune recherche faite avec les mots de la consigne d'image",
        not any("Documentary" in q for q, _, _ in appels))
verifie("photos cherchées sur le SUJET dans Wikimedia seul",
        ("concorde avion", "archive", True) in appels)
verifie("16 images, toutes créditées", isinstance(imgs, list) and len(imgs) == 16
        and all(x.get("fichier") and x.get("credit") for x in imgs))
verifie("le contrôle image sait que c'est une photo du sujet (jamais « None »)",
        bool(demandes_qa) and "None" not in demandes_qa[0] and "photo réelle du sujet" in demandes_qa[0])

if isinstance(imgs, list):
    texte = p.textes(dict(SUJET), SCRIPT, {}, "", imgs)["description"]
    verifie("crédits Wikimedia dans la description, sans mention de Pixabay",
            "Photo 0 — auteur (CC BY-SA 4.0), Wikimedia Commons" in texte and "Pixabay" not in texte
            and len(texte) <= 4900)
else:
    verifie("crédits Wikimedia dans la description, sans mention de Pixabay", False)

imgs = fabrique(11)
verifie("11 photos seulement : les plans restants reprennent une photo du sujet",
        isinstance(imgs, list) and len(imgs) == 16 and len({str(x["fichier"]) for x in imgs}) == 11)

verifie("aucune photo du sujet : échec franc, pas de remplissage hors sujet",
        isinstance(fabrique(0), str))

fabrique(0, "vintage 1970s airport crowd")
verifie("sujet d'époque : la requête de stock datée n'est jamais utilisée, même en secours",
        not any(s == "stock" for _, s, _ in appels))

verifie("4 photos (Short Miss France) : échec franc", isinstance(fabrique(4), str))

rejeter.append(0)
imgs = fabrique(16)
verifie("photo refusée par le contrôle : remplacée par une autre, sans doublon d'elle ailleurs",
        isinstance(imgs, list) and len(imgs) == 16
        and not any(str(x.get("media_id", "")).endswith("-0") for x in imgs))
imgs = fabrique(11)
verifie("refus avec peu de photos : toutes les copies de la photo refusée disparaissent",
        isinstance(imgs, list) and len(imgs) == 16
        and not any(str(x.get("media_id", "")).endswith("-0") for x in imgs))
# 07/12 (Orsay, Inception) : les images refaites au dernier tour partaient à l'écran sans être revérifiées
# (sujet moderne : les images IA restent permises ; un sujet d'époque n'en a plus du tout, voir plus bas)
ia_dispo[0] = True
rejeter[:] = [3]
toujours[:] = [3]
imgs = fabrique(16, script=MODERNE)
fichiers = [str(x["fichier"]) for x in imgs] if isinstance(imgs, list) else []
verifie("l'image refaite au dernier tour est revérifiée", len(demandes_qa) == 3)
verifie("encore refusée : remplacée par une image déjà validée",
        len(fichiers) == 16 and fichiers.count(fichiers[3]) == 2)
rejeter.clear()
toujours.clear()

ia_dispo[0] = False
vides.add("concorde avion")
imgs = fabrique(16)
verifie("article Wikipédia sans photo : on cherche aussi le nom du sujet",
        isinstance(imgs, list) and len(imgs) == 16 and ("Concorde", "archive", True) in appels)

# 07/12 (Pearl Harbor illustré par des monuments aux morts) : sujet trop large, chercher l'événement précis
vides.clear()
precis.append("Attack on Pearl Harbor")
imgs = fabrique(16)
cherches = [q for q, s, _ in appels if s == "archive"]
verifie("l'événement précis du directeur artistique est cherché en premier",
        bool(cherches) and cherches[0] == "Attack on Pearl Harbor")
precis.clear()

# 10/12 (faux Louis XVI, faux Gabin) puis 13/12 (Anthony : « il faut remettre les images IA ») : sur un sujet daté,
# les photos passent d'abord, l'IA complète, jamais avec une personne réelle
from pipeline import securite

ia_dispo[0] = True
imgs = fabrique(16)
verifie("sujet d'époque, assez de photos : 16 photos d'archive, aucune image IA",
        not appels_ia and isinstance(imgs, list) and len(imgs) == 16
        and all(x.get("genre") == "photo" and x.get("archive") and x.get("credit") for x in imgs))
if isinstance(imgs, list):
    texte = p.textes(dict(SUJET), SCRIPT, {}, "", imgs)["description"]
    verifie("description d'un Short tout en archives : ni « certaines images IA » ni Pixabay",
            "certaines images" not in texte and "Voix générée par IA." in texte and "Pixabay" not in texte)
imgs = fabrique(3)
verifie("sujet d'époque avec 3 photos : l'IA complète les 13 autres plans, sans personne réelle",
        isinstance(imgs, list) and len(imgs) == 16 and sum(x.get("genre") == "ia" for x in imgs) == 13
        and len(appels_ia) == 13 and all(securite.IA_SANS_PERSONNE in a for a in appels_ia))
verifie("sujet d'époque : le Short est marqué « sujet daté » (relecture si image IA)", p.sujet_date is True)
ia_dispo[0] = False
imgs = fabrique(3)
verifie("sujet d'époque, 3 photos et quota IA épuisé : échec franc", isinstance(imgs, str))
ia_dispo[0] = True

par_plan[:] = [f"Concorde Air France {1969 + i}" for i in range(16)]
imgs = fabrique(16)
cherches = [q for q, s, _ in appels if s == "archive"]
verifie("la recherche Commons propre à chaque plan est faite (Wikimedia seul)",
        ("Concorde Air France 1969", "archive", True) in appels and ("Concorde Air France 1984", "archive", True) in appels)
verifie("plan illustré par sa recherche précise, notée pour le contrôle image",
        isinstance(imgs, list) and imgs[0].get("archive_requete") == "Concorde Air France 1969"
        and bool(demandes_qa) and "photo réelle « Concorde Air France 1969 »" in demandes_qa[0])
vides.update(par_plan[:8])
imgs = fabrique(16)
verifie("recherche précise vide : photo du sujet à la place, jamais d'IA",
        isinstance(imgs, list) and len(imgs) == 16 and not appels_ia
        and not imgs[0].get("archive_requete") and imgs[0].get("archive"))
vides.clear()
par_plan.clear()

# audit 10/12 + 13/12 : une photo refusée par le contrôle est remplacée (autre photo ou IA), jamais gardée
ia_dispo[0] = False
rejeter[:] = list(range(16))
toujours[:] = list(range(16))
imgs = fabrique(16)
verifie("sujet d'époque : toutes les photos refusées, quota IA épuisé → échec franc, jamais gardées faute de mieux",
        isinstance(imgs, str))
ia_dispo[0] = True
rejeter.clear()
toujours.clear()


def ask_sans_prompt(agent, demande, **k):
    if agent == "directeur_artistique":
        demandes_da.append(demande)
        return {"style": "", "archive": "", "images": [{"phrase": i // 2 + 1, "stock": "", "commons": f"Concorde {i}"}
                                                       for i in range(16)]}
    return ask(agent, demande, **k)


demandes_da: list[str] = []
p._ask = ask_sans_prompt
imgs = fabrique(16)
verifie("sujet d'époque : le directeur artistique est prévenu (SUJET HISTORIQUE, « commons » partout)",
        bool(demandes_da) and "SUJET HISTORIQUE" in demandes_da[0])
verifie("sujet d'époque : plans avec « commons » sans « prompt » gardés (16 photos d'archive)",
        isinstance(imgs, list) and len(imgs) == 16 and all(x.get("archive") for x in imgs))
demandes_da.clear()
fabrique(16, script=MODERNE)
verifie("sujet moderne : pas de consigne SUJET HISTORIQUE", bool(demandes_da) and "SUJET HISTORIQUE" not in demandes_da[0])
# 11/12 (Short Florence Arthaud 2011 refusé : fausse Florence Arthaud dessinée par l'IA) : fait réel daté RÉCENT = archives
demandes_da.clear()
ia_dispo[0] = True
RECENT = {"phrases": phrases, "epoque_lieu": "Gonesse, 25 juillet 2000", "titre_ecran": "Concorde"}
imgs = fabrique(16, script=RECENT)
verifie("fait réel daté de 2000 : consigne SUJET HISTORIQUE, aucune image IA, 16 photos d'archive",
        bool(demandes_da) and "SUJET HISTORIQUE" in demandes_da[0] and not appels_ia
        and isinstance(imgs, list) and len(imgs) == 16 and all(x.get("archive") for x in imgs))
p._ask = ask

imgs = fabrique(16, script=MODERNE)
verifie("sujet moderne : les images IA restent utilisées", bool(appels_ia))
if isinstance(imgs, list):
    texte = p.textes(dict(SUJET), MODERNE, {}, "", imgs)["description"]
    verifie("description avec des images IA : « certaines images générées par IA »",
            "Voix et certaines images générées par IA." in texte)
ia_dispo[0] = False

# 01/01 (Short Canette : Commons « trop occupé » 10 min, 4 fichiers pour 12 plans) : les fichiers liés complètent
lies[0] = 16
imgs = fabrique(4)
verifie("recherche presque vide : les fichiers liés au sujet complètent, aucune image IA",
        isinstance(imgs, list) and len(imgs) == 16 and not appels_ia
        and len({str(x["fichier"]) for x in imgs}) == 16)
lies[0] = 0

# 02/01 (Short Lego) : assez de photos au départ, puis des refus du contrôle image vident la réserve
lies[0] = 16
rejeter[:] = [0, 1, 2]
imgs = fabrique(16)
verifie("réserve vidée par les refus : les fichiers liés remplacent, aucune photo en double",
        isinstance(imgs, list) and len(imgs) == 16 and len({str(x["fichier"]) for x in imgs}) == 16
        and sum(str(x.get("media_id", "")).startswith("lie-") for x in imgs) == 3)
rejeter.clear()
lies[0] = 0

shutil.rmtree(dossier, ignore_errors=True)
sys.exit(1 if erreurs else 0)
