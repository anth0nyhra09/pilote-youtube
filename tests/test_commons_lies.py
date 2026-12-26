"""26/12 (longue Galette des rois, 2 essais perdus) : Commons « recherche trop occupée » → repli par nom de fichier (14
fichiers) → 49 plans refusés, 32 reprises. La réserve d'une longue prend d'abord les fichiers LIÉS au sujet, lus en base
sans moteur de recherche : images des articles Wikipédia (FR, EN) et catégorie Commons (Wikidata), sous-catégories comprises.
python tests/test_commons_lies.py"""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import medias  # noqa: E402


def page(n: int, titre: str, licence: str = "CC0", categorie: str = "Divers") -> dict:
    """Image de l'article français : gardée sans nommer le sujet. Ailleurs (catégorie, article anglais) elle doit le nommer."""
    return {"pageid": n, "title": titre, "imageinfo": [{
        "url": f"https://exemple.org/{n}.jpg", "thumburl": f"https://exemple.org/thumb/{n}.jpg/1280px-{n}.jpg",
        "width": 1000, "height": 700, "mime": "image/jpeg", "extmetadata": {
            "LicenseShortName": {"value": licence}, "Artist": {"value": "Anonyme"}, "ObjectName": {"value": f"objet {n}"},
            "ImageDescription": {"value": "Une photo"}, "Categories": {"value": categorie}}}]}


FICHIERS = {"File:Le roi boit.jpg": page(1, "File:Le roi boit.jpg"), "File:King cake.jpg": page(2, "File:King cake.jpg"),
            "File:Porcelaine.jpg": page(3, "File:Porcelaine.jpg", categorie="Galettes des Rois"),
            "File:Ancienne.jpg": page(4, "File:Ancienne.jpg", categorie="Fèves de galette"),
            "File:Payante.jpg": page(5, "File:Payante.jpg", "CC BY-NC")}
appels = []


def faux_get(url, **kw):
    p = kw.get("params", {})
    appels.append((url, p))
    if "fr.wikipedia" in url:
        return {"query": {"pages": {"10": {"title": "Galette des Rois", "images": [{"title": "Fichier:Le roi boit.jpg"},
                {"title": "Fichier:Payante.jpg"}], "langlinks": [{"lang": "en", "*": "King cake"}],
                "pageprops": {"wikibase_item": "Q1"}}}}}
    if "en.wikipedia" in url:
        return {"query": {"pages": {"11": {"title": "King cake", "images": [{"title": "File:King cake.jpg"}]}}}}
    if "wikidata" in url:
        return {"claims": {"P373": [{"mainsnak": {"datavalue": {"value": "Galettes des Rois"}}}]}}
    if p.get("list") == "categorymembers":
        if p["cmtitle"] == "Category:Galettes des Rois":
            return {"query": {"categorymembers": [{"ns": 6, "title": "File:Porcelaine.jpg"},
                                                  {"ns": 14, "title": "Category:Fèves"}]}}
        return {"query": {"categorymembers": [{"ns": 6, "title": "File:Ancienne.jpg"}]}}
    if p.get("titles"):
        return {"query": {"pages": {str(i): FICHIERS[t] for i, t in enumerate(p["titles"].split("|"))}}}
    if p.get("generator") == "allimages":
        return {"query": {"pages": {}}}
    return {"error": {"code": "cirrussearch-too-busy-error"}}


medias.mock_mode = lambda: False
medias._get = faux_get
medias.time.sleep = lambda s: None
medias.COMMONS_INTERVALLE_S = 0.0

trouves = medias.reservoir("Galette des rois", "fève", 10, wiki="Galette des Rois")
ids = [c["id"] for c in trouves]
assert ids == ["commons-1", "commons-3", "commons-4"], (ids, "article puis catégorie ; King cake (boutiques) et NC écartés")
assert "Wikimedia Commons" in trouves[0]["credit"] and trouves[0]["genre"] == "image", trouves[0]

# lire la base ne doit pas faire croire que le moteur de recherche est revenu (sinon 65 s de pauses à chaque plan)
medias._COMMONS_OCCUPE_JUSQUA[0] = medias.time.monotonic() + 500
medias._commons_lies(["Galette des Rois"])
assert medias._COMMONS_OCCUPE_JUSQUA[0] > 0, "drapeau « occupé » effacé par une lecture en base"

# déjà proposés : jamais deux fois ; sans article wiki : rien ne change
assert [c["id"] for c in medias.reservoir("Galette des rois", "fève", 10, exclus={"commons-1"},
                                          wiki="Galette des Rois")] == ["commons-3", "commons-4"]
appels.clear()
medias.reservoir("Galette des rois", "fève", 10)
assert not any("wikipedia" in u for u, _ in appels), "sans wiki : aucune lecture Wikipédia"


# Wikipédia ou Wikidata en panne : la réserve continue avec la recherche, jamais d'exception
def casse(url, **kw):
    if "commons" not in url:
        raise OSError("panne")
    return {"query": {"pages": {}}}


medias._get = casse
assert medias.reservoir("Galette des rois", "fève", 10, wiki="Galette des Rois") == []
print("OK")
