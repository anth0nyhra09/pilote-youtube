"""21/12 (refonte) : plan flou, image vide ou MÊME photo deux fois = refusés par le code, gratuitement (Short Peugeot 205
du 20/12 : plan flouté à 12,6 s). Images de synthèse, sans réseau. Lancer : python tests/test_controle_local_photos.py"""
from __future__ import annotations

import io
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from pipeline import medias  # noqa: E402

D = Path(tempfile.mkdtemp(prefix="photos_"))
ratés: list[str] = []


def ok(nom, cond, detail=""):
    print(("✅ " if cond else "❌ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        ratés.append(nom)


def nette(graine: int, nom: str, taille=(900, 1200)) -> Path:
    """Photo « riche » : formes et bruit, détails fins."""
    r = random.Random(graine)
    im = Image.new("RGB", taille, (r.randint(40, 200), r.randint(40, 200), r.randint(40, 200)))
    d = ImageDraw.Draw(im)
    for _ in range(260):
        x, y = r.randint(0, taille[0]), r.randint(0, taille[1])
        d.rectangle([x, y, x + r.randint(5, 90), y + r.randint(5, 90)],
                    fill=(r.randint(0, 255), r.randint(0, 255), r.randint(0, 255)))
    f = D / nom
    im.save(f, quality=90)
    return f


A = nette(1, "a.jpg")
B = nette(2, "b.jpg")
ok("photo nette : acceptée", medias.defaut_image(A) is None, medias.defaut_image(A))

floue = D / "floue.jpg"
Image.open(A).filter(ImageFilter.GaussianBlur(40)).save(floue)
ok("photo floutée : refusée", medias.defaut_image(floue) == "image floue", medias.defaut_image(floue))

unie = D / "unie.jpg"
Image.new("RGB", (900, 1200), (30, 30, 30)).save(unie)
ok("image unie : refusée", medias.defaut_image(unie) == "image unie ou vide", medias.defaut_image(unie))

# scan d'archive doux mais lisible : doit passer (seuils larges)
doux = D / "doux.jpg"
Image.open(B).filter(ImageFilter.GaussianBlur(1.2)).convert("L").save(doux)
ok("scan d'archive doux : accepté", medias.defaut_image(doux) is None, medias.defaut_image(doux))

# doublons
emp: list[int] = []
ok("1re photo : acceptée et mémorisée", medias.controle_local(A, emp) is None and len(emp) == 1)
petite = D / "petite.jpg"
Image.open(A).resize((450, 600)).save(petite, quality=60)
ok("même photo redimensionnée et recompressée : doublon refusé",
   medias.controle_local(petite, emp) == "photo déjà utilisée dans cette vidéo")
ok("photo différente : acceptée", medias.controle_local(B, emp) is None and len(emp) == 2)
ok("photo floue : refusée avant même la comparaison", medias.controle_local(floue, emp) == "image floue" and len(emp) == 2)
ok("fichier illisible : pas de refus (le reste du code juge)", medias.controle_local(D / "absent.jpg", emp) is None)


# telecharger : le candidat refusé est supprimé et renvoie None
class Rep:
    def __init__(self, f: Path):
        self.data = f.read_bytes()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, n):
        for i in range(0, len(self.data), n):
            yield self.data[i:i + n]


medias.mock_mode = lambda: False
fichiers = {"http://x/floue": floue, "http://x/a": A, "http://x/a2": petite, "http://x/b": B}
medias.requests.get = lambda url, **k: Rep(fichiers[url])
emp2: list[int] = []
res = {k: medias.telecharger({"id": k, "url": k, "genre": "photo"}, D / f"dl_{k[-5:].replace('/', '')}", empreintes=emp2)
       for k in ("http://x/floue", "http://x/a", "http://x/a2", "http://x/b")}
ok("telecharger : floue refusée", res["http://x/floue"] is None)
ok("telecharger : 1re photo gardée", res["http://x/a"] is not None and res["http://x/a"].exists())
ok("telecharger : doublon refusé", res["http://x/a2"] is None)
ok("telecharger : photo différente gardée", res["http://x/b"] is not None)
sans = medias.telecharger({"id": "s", "url": "http://x/floue", "genre": "photo"}, D / "dl_sans")
ok("sans empreintes (retouche, miniature) : aucun contrôle, comme avant", sans is not None)

print("\n❌ " + ", ".join(ratés) if ratés else "\n✅ tout est bon")
sys.exit(1 if ratés else 0)
