"""17/12 (Short Verdun : « six obus par mètre carré » faux, « 14 000 hectares » sans source) : une phrase fausse se coupe
de la vidéo finie (image + son), sans refaire ni voix ni quota."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import montage, retouche  # noqa: E402

mots = [{"phrase": p, "debut": a, "fin": b} for p, a, b in
        ((0, 0.1, 1.8), (1, 2.2, 3.0), (1, 3.0, 3.8), (2, 4.2, 5.8))]
assert retouche.intervalles_a_couper(mots, [2], 6.0) == [(2.0, 4.0)]
assert retouche.intervalles_a_couper(mots, [3], 6.0) == [(4.0, 6.0)]
for mauvais in ([4], [0], [1, 2, 3]):
    try:
        retouche.intervalles_a_couper(mots, mauvais, 6.0)
        raise SystemExit(f"coupe acceptée : {mauvais}")
    except ValueError:
        pass
c = retouche.lire_commande("video=A\ncouper=4, 8\n")
assert c == {"video": "A", "remplacements": [], "couper": [4, 8]}, c
with tempfile.TemporaryDirectory() as t:
    src = Path(t) / "src.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x240:r=30:d=6", "-f", "lavfi", "-i",
                    "sine=f=440:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)
    dest = retouche.couper_video(src, [(2.0, 4.0)], Path(t) / "coupe.mp4")
    assert abs(montage.duree(dest) - 4.0) < 0.2, montage.duree(dest)
with tempfile.TemporaryDirectory() as t:
    for nom in ("media_03_1.jpg", "media_03_2.jpg", "media_04_1.mp4"):
        (Path(t) / nom).write_bytes(b"x")
    assert retouche.image_du_plan(Path(t), [{"image": 3}], 1).name == "media_03_2.jpg"
    try:
        retouche.image_du_plan(Path(t), [{"image": 4}], 1)
        raise SystemExit("image absente acceptée")
    except LookupError:
        pass
prompt = (Path(__file__).resolve().parent.parent / "prompts/community_manager.md").read_text(encoding="utf-8")
assert "monté à bord" not in prompt, "un exemple de commentaire dans la consigne est recopié tel quel (Short Verdun)"
print("OK coupe")
