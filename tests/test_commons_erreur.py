"""15/12 : Commons répond parfois HTTP 200 avec une erreur (« recherche trop occupée ») et aucune page : la recherche
réessaie au lieu de conclure « aucune image libre » (retouches du Short guillotine refusées à tort)."""
import os
import sys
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
medias.time.sleep = lambda s: None
trouves = medias.commons("guillotine", 6, "guillotine", "guillotine | La guillotine")
assert len(appels) == 3 and len(trouves) == 1 and trouves[0]["genre"] == "image", (appels, trouves)

# une réponse vide MAIS normale (aucun fichier ne correspond) ne déclenche pas de nouvel essai
appels.clear()
medias._get = lambda url, **kw: appels.append(url) or {"batchcomplete": ""}
assert medias.commons("zzz introuvable", 6) == [] and len(appels) == 1, appels
print("OK")
