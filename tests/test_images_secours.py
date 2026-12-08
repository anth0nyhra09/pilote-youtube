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


def pas_ia(cfg, compteur, prompt, dest, *a, **k):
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

CONSIGNE = "Documentary photograph, close-up of an elderly woman looking at the sky, 35mm film"
phrases = [f"Phrase {i} sur le Concorde." for i in range(8)]
stock_demande = [""]
demandes_qa: list[str] = []
rejeter: list[int] = []  # numéros refusés au 1er tour du contrôle image
toujours: list[int] = []  # numéros refusés aussi aux tours suivants
precis: list[str] = []  # recherche d'archive précise donnée par le directeur artistique


def ask(agent, demande, **k):
    if agent == "directeur_artistique":
        return {"style": "", "archive": precis[0] if precis else "", "images": [{"phrase": i // 2 + 1, "stock": stock_demande[0], "prompt": CONSIGNE}
                                        for i in range(16)]}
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
erreurs: list[str] = []


def verifie(nom: str, ok: bool):
    print(("✅" if ok else "❌") + " " + nom)
    if not ok:
        erreurs.append(nom)


def fabrique(nb_archives: int, stock: str = ""):
    appels.clear()
    demandes_qa.clear()
    archives[0], stock_demande[0] = nb_archives, stock
    try:
        return p.branche_images(dict(SUJET), SCRIPT)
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

imgs = fabrique(5)
verifie("5 photos seulement : les plans restants reprennent une photo du sujet",
        isinstance(imgs, list) and len(imgs) == 16 and len({str(x["fichier"]) for x in imgs}) == 5)

verifie("aucune photo du sujet : échec franc, pas de remplissage hors sujet",
        isinstance(fabrique(0), str))

fabrique(0, "vintage 1970s airport crowd")
verifie("sujet d'époque : la requête de stock datée n'est jamais utilisée, même en secours",
        not any(s == "stock" for _, s, _ in appels))

rejeter.append(0)
imgs = fabrique(16)
verifie("photo refusée par le contrôle : remplacée par une autre, sans doublon d'elle ailleurs",
        isinstance(imgs, list) and len(imgs) == 16
        and not any(str(x.get("media_id", "")).endswith("-0") for x in imgs))
imgs = fabrique(5)
verifie("refus avec peu de photos : toutes les copies de la photo refusée disparaissent",
        isinstance(imgs, list) and len(imgs) == 16
        and not any(str(x.get("media_id", "")).endswith("-0") for x in imgs))
# 07/12 (Orsay, Inception) : les images refaites au dernier tour partaient à l'écran sans être revérifiées
ia_dispo[0] = True
rejeter[:] = [3]
toujours[:] = [3]
imgs = fabrique(16)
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

shutil.rmtree(dossier, ignore_errors=True)
sys.exit(1 if erreurs else 0)
