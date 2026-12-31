"""31/12 (longue Nutella) : une image verticale posée dans une longue (16:9) garde sa tête et ses pieds."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from pipeline import montage_long, retouche  # noqa: E402

d = Path(tempfile.mkdtemp())
im = Image.new("RGB", (600, 1200), (0, 255, 0))
im.paste((255, 0, 0), (0, 0, 600, 100))  # la « tête », tout en haut
im.save(d / "portrait.png")
sortie = retouche.fond_flou(d / "portrait.png", montage_long.TAILLE, d / "out.jpg")
o = Image.open(sortie)
assert o.size == tuple(montage_long.TAILLE), o.size
r, g, b = o.getpixel((o.width // 2, 20))
assert r > 200 and g < 60, f"tête coupée : {(r, g, b)}"
# image large ou vidéo verticale (Short) : inchangée
Image.new("RGB", (1600, 900)).save(d / "large.png")
assert retouche.fond_flou(d / "large.png", montage_long.TAILLE, d / "x.jpg") == d / "large.png"
assert retouche.fond_flou(d / "portrait.png", (1080, 1920), d / "y.jpg") == d / "portrait.png"
print("test_retouche_vertical : OK")
