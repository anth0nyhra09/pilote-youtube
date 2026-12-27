"""09/12 (relecture du Short Louis XVI) : la planche à 6 captures ne montre que 6 des ~22 plans d'un Short.
`montage.planche_complete` : une image toutes les 2 s, marquée de son instant. Vraie vidéo de 6 s (rouge, vert, bleu)."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from pipeline import montage  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    ent = []
    for c in ("red", "green", "blue"):
        ent += ["-f", "lavfi", "-i", f"color=c={c}:s=1080x1920:r=30:d=2"]
    video = tmp / "v.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]",
                    "-map", "[v]", "-c:v", "libx264", str(video)], check=True)
    total = round(montage.duree(video), 3)
    # pas = 1 s → 6 images, 6 colonnes : une seule ligne de 6 × 180 px
    sortie = montage.planche_complete(video, total, tmp / "pc.jpg", pas=1.0, colonnes=6)
    im = Image.open(sortie).convert("RGB")
    assert im.size == (6 * 180, 320), im.size
    rouge, vert, bleu = im.getpixel((90, 200)), im.getpixel((3 * 180 + 90, 200)), im.getpixel((5 * 180 + 90, 200))
    assert rouge[0] > 200 and rouge[1] < 60, rouge
    assert vert[1] > 100 and vert[0] < 60, vert
    assert bleu[2] > 200 and bleu[0] < 60, bleu
    # pas = 2 s sur 6 s → 3 images ; 2 colonnes → 2 lignes (la 4e case reste noire)
    im2 = Image.open(montage.planche_complete(video, total, tmp / "pc2.jpg", pas=2.0, colonnes=2)).convert("RGB")
    assert im2.size == (2 * 180, 2 * 320), im2.size
    assert sum(im2.getpixel((180 + 90, 320 + 200))) < 40  # case vide = noir
with tempfile.TemporaryDirectory() as tmp:
    # 27/12 (Short Rocky retouché, phrase coupée) : la piste image finissait avant le son, la dernière capture était vide
    # et la planche entière n'était jamais écrite, sans aucun message : la relecture ne voyait plus que 6 images
    tmp = Path(tmp)
    court = tmp / "court.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=216x384:r=30:d=4",
                    "-f", "lavfi", "-i", "sine=d=5.3", "-c:v", "libx264", "-c:a", "aac", str(court)], check=True)
    sortie = montage.planche_complete(court, round(montage.duree(court), 3), tmp / "pc.jpg")
    assert sortie.exists(), "planche complète non écrite"
print("OK planche complète")
