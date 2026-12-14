"""14/12 : Short Tour de Pise, plusieurs plans sur la seule cathédrale : des photos larges « cathédrale + tour » recadrées
au centre en vertical perdaient la tour. Pour un Short, les photos verticales passent d'abord. Sans réseau.
Lancer : python tests/test_cadrage.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import medias  # noqa: E402


def page(i, titre, w, h):
    info = {"mime": "image/jpeg", "width": w, "height": h, "url": f"https://x/{i}.jpg",
            "extmetadata": {"LicenseShortName": {"value": "CC BY 4.0"}}}
    return {"index": i, "pageid": i, "title": f"File:{titre}.jpg", "imageinfo": [info]}


pages = {"1": page(1, "Cathedral and Leaning Tower of Pisa", 4000, 2700), "2": page(2, "Leaning Tower of Pisa", 2000, 3000)}
medias._get = lambda *a, **k: {"query": {"pages": pages}}
medias.mock_mode = lambda: False


def ids(orientation, n):
    return [c["id"] for c in medias.chercher("Leaning Tower of Pisa", "archive", orientation, n, commons_seul=True)]


cas = [("Short : la photo verticale d'abord, même pour un seul choix", ids("portrait", 1) == ["commons-2"]),
       ("Short : la photo large reste disponible", ids("portrait", 2) == ["commons-2", "commons-1"]),
       ("longue : ordre de Commons gardé", ids("landscape", 2) == ["commons-1", "commons-2"])]
for nom, ok in cas:
    print(("✓ " if ok else "✗ ") + nom)
sys.exit(0 if all(ok for _, ok in cas) else 1)
