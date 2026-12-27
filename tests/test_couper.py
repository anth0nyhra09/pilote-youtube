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
# 27/12 : la coupe va jusqu'au premier mot gardé, sinon le sous-titre de la phrase retirée reste à l'écran
assert retouche.intervalles_a_couper(mots, [2], 6.0) == [(2.0, 4.17)]
assert retouche.intervalles_a_couper(mots, [1, 2], 6.0) == [(0.0, 2.0), (2.0, 4.17)]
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
prompt = (Path(__file__).resolve().parent.parent / "prompts/community_manager.md").read_text(encoding="utf-8")
assert "monté à bord" not in prompt, "un exemple de commentaire dans la consigne est recopié tel quel (Short Verdun)"
# 27/12 (Short Rocky) : la phrase coupée sort aussi de la description
d = retouche.description_sans("La vérité. En 1970, il tourne. Ruiné, il écrit.\n\n#cinema", ["En 1970, il tourne."])
assert d == "La vérité. Ruiné, il écrit.\n\n#cinema", d
print("OK coupe")

# 17/12 : couper dans une longue (phrases numérotées d'un bout à l'autre, chapitres de la description avancés)
s = {"chapitres": [{"titre": "a", "phrases": ["1", "2"]}, {"titre": "b", "phrases": ["3", "4"]}]}
assert retouche.sans_les_phrases(s, [2, 3]) == {"chapitres": [{"titre": "a", "phrases": ["1"]}, {"titre": "b", "phrases": ["4"]}]}
assert retouche.sans_les_phrases({"phrases": ["1", "2"]}, [1]) == {"phrases": ["2"]}
d = retouche.decaler_chapitres("x\n00:00 Début\n01:40 Milieu\n05:00 Fin\nà 12:30 pile", [(30.0, 40.0), (200.0, 205.0)])
assert d == "x\n00:00 Début\n01:30 Milieu\n04:45 Fin\nà 12:30 pile", d
print("OK longue")
