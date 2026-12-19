"""15/12 : Commons répond parfois HTTP 200 avec une erreur (« recherche trop occupée ») et aucune page : la recherche
réessaie au lieu de conclure « aucune image libre » (retouches du Short guillotine refusées à tort)."""
import os
import sys
import time
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias  # noqa: E402

PAGE = {"pageid": 1, "title": "File:Guillotine test.jpg", "index": 1, "imageinfo": [{
    "url": "https://exemple.org/a.jpg", "thumburl": "https://exemple.org/thumb/a.jpg/1280px-a.jpg", "width": 1000,
    "height": 1400, "mime": "image/jpeg", "extmetadata": {
        "LicenseShortName": {"value": "CC0"}, "Artist": {"value": "Anonyme"}, "ObjectName": {"value": "Guillotine test"},
        "ImageDescription": {"value": "Une guillotine"}, "Categories": {"value": "Guillotines"}}}]}

appels = []


def faux_get(url, **kw):
    appels.append(url)
    if len(appels) < 3:
        return {"error": {"code": "srsearch-error", "info": "Search is currently too busy. Please try again later."}}
    return {"query": {"pages": {"1": PAGE}}}


medias._get = faux_get
vrai_sleep = medias.time.sleep
medias.time.sleep = lambda s: None
trouves = medias.commons("guillotine", 6, "guillotine", "guillotine | La guillotine")
assert len(appels) == 3 and len(trouves) == 1 and trouves[0]["genre"] == "image", (appels, trouves)

# une réponse vide MAIS normale (aucun fichier ne correspond) ne déclenche pas de nouvel essai
appels.clear()
medias._get = lambda url, **kw: appels.append(url) or {"batchcomplete": ""}
assert medias.commons("zzz introuvable", 6) == [] and len(appels) == 1, appels

# 17/12 (Short de Gaulle : 5 photos pour 19 plans) : 4 « trop occupé » de suite ne font pas perdre le plan
appels.clear()


def long_get(url, **kw):
    appels.append(url)
    if len(appels) < 5:
        return {"error": {"code": "cirrussearch-too-busy-error"}}
    return {"query": {"pages": {"1": PAGE}}}


medias._get = long_get
assert len(medias.commons("guillotine", 6, "guillotine", "guillotine | La guillotine")) == 1 and len(appels) == 5, appels

# et les plans cherchés en parallèle n'interrogent Commons qu'un par un
import threading  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

medias.time.sleep = vrai_sleep
medias.COMMONS_INTERVALLE_S = 0.0
verrou, en_cours, maxi = threading.Lock(), [0], [0]


def lent(url, **kw):
    with verrou:
        en_cours[0] += 1
        maxi[0] = max(maxi[0], en_cours[0])
    vrai_sleep(0.05)
    with verrou:
        en_cours[0] -= 1
    return {"query": {"pages": {"1": PAGE}}}


medias._get = lent
with ThreadPoolExecutor(6) as ex:
    list(ex.map(lambda _: medias.commons("guillotine", 6), range(12)))
assert maxi[0] == 1, maxi

# 19/12 : Commons « trop occupé » pendant des heures (Short Peugeot 205 perdu). Repli par NOM DE FICHIER (allimages),
# et plus de 65 s de pauses pour chaque requête suivante pendant 10 minutes.
medias.time.sleep = lambda s: None
medias.COMMONS_INTERVALLE_S = 0.0
medias._COMMONS_OCCUPE_JUSQUA[0] = 0.0
PAGE_NOM = {**PAGE, "pageid": 2, "title": "File:Lizzie Magie portrait.jpg"}
PAGE_NOM["imageinfo"] = [{**PAGE["imageinfo"][0], "extmetadata": {**PAGE["imageinfo"][0]["extmetadata"],
                         "ObjectName": {"value": "Lizzie Magie portrait"}, "ImageDescription": {"value": "Lizzie Magie"},
                         "Categories": {"value": "Lizzie Magie"}}}]
appels.clear()


def occupe_get(url, **kw):
    appels.append(kw.get("params", {}))
    if kw.get("params", {}).get("generator") == "allimages":
        assert kw["params"]["gaiprefix"].startswith("Lizzie"), kw["params"]
        return {"query": {"pages": {"2": PAGE_NOM}}}
    return {"error": {"code": "cirrussearch-too-busy-error"}}


medias._get = occupe_get
trouves = medias.commons("Lizzie Magie portrait", 4, "Lizzie Magie", "Lizzie Magie")
recherches = [a for a in appels if a.get("generator") == "search"]
assert len(trouves) == 1 and "Lizzie Magie" in trouves[0]["credit"], trouves
assert len(recherches) == 5, len(recherches)  # 1re requête : toutes les pauses, puis le repli par nom
assert medias._COMMONS_OCCUPE_JUSQUA[0] > 0, "Commons marqué occupé"
appels.clear()
trouves = medias.commons("Lizzie Magie 1904", 4, "Lizzie Magie", "Lizzie Magie")
recherches = [a for a in appels if a.get("generator") == "search"]
assert len(trouves) == 1 and len(recherches) == 1, (len(trouves), len(recherches))  # une seule tentative, plus de pauses
medias._COMMONS_OCCUPE_JUSQUA[0] = 0.0
# 19/12 : jamais le préfixe d'UN mot quand la requête en a deux (« Landlord's » → « Landlord's Hill », un paysage)
appels.clear()
medias._get = lambda url, **kw: appels.append(kw.get("params", {})) or (
    {"query": {"pages": {}}} if kw.get("params", {}).get("generator") == "allimages" else {"error": {"code": "x"}})
medias._COMMONS_OCCUPE_JUSQUA[0] = 0.0
medias.commons("Landlord's Game", 4, "Landlord's Game", "Landlord's Game")
prefixes = [a["gaiprefix"] for a in appels if a.get("generator") == "allimages"]
assert prefixes == ["Landlord's_Game"], prefixes
medias._COMMONS_OCCUPE_JUSQUA[0] = 0.0
print("OK")
