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

# 28/12 (Short Micro-ondes) : la fin d'une phrase sans source se coupe seule ; après une coupe, la relecture garde
# tous les plans (numéros d'origine) et la liste numérotée des phrases
from pipeline import sensibles  # noqa: E402

c = retouche.lire_commande("video=A\ncouper_fin=3:radars\n")
assert c["couper_fin"] == [(3, "radars")], c
m = [{"phrase": 0, "mot": "Il", "debut": 0.0, "fin": 0.4}, {"phrase": 0, "mot": "radars,", "debut": 0.5, "fin": 1.0},
     {"phrase": 0, "mot": "quand", "debut": 1.2, "fin": 1.5}, {"phrase": 1, "mot": "En", "debut": 2.0, "fin": 2.3}]
assert retouche.coupe_de_fin(m, 1, "radars", 3.0) == (1.1, 1.97)
for mot in ("absent", "quand"):
    try:
        retouche.coupe_de_fin(m, 1, mot, 3.0)
        raise SystemExit(f"coupe de fin acceptée : {mot}")
    except ValueError:
        pass
s, couples = retouche.fins_raccourcies({"phrases": ["Il voit des radars quand il a chaud.", "En 1945."]}, [(1, "radars")])
assert s["phrases"][0] == "Il voit des radars." and couples[0][1] == "Il voit des radars.", s
plans = [{"debut": 0.0}, {"debut": 2.0}, {"debut": 4.0}]
reste = retouche.plans_apres_coupe(plans, [(2.0, 4.0)], 6.0)
assert [(p["numero"], p["debut"]) for p in reste] == [(1, 0.0), (3, 2.0)], reste
assert sensibles.numeros_de_plans(reste) == "plan 1 : 0.0 s\nplan 3 : 2.0 s\n"
txt = sensibles.numeros_de_phrases({"chapitres": [{"titre": "a", "phrases": ["x", "y"]}]}, [{"phrase": 1, "debut": 65.0}], {2})
assert txt == "## a\n1 x\n2 ✂ [01:05] y\n", repr(txt)
with tempfile.TemporaryDirectory() as t:  # la coupe se cale sur le silence voisin (ici de 0,9 à 1,1 s)
    wav = Path(t) / "son.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2", "-af",
                    "volume=0:enable='between(t,0.9,1.1)'", str(wav)], check=True)
    assert 0.9 <= retouche.creux(wav, 0.84) <= 1.1, retouche.creux(wav, 0.84)
print("OK fin de phrase")

# 28/12 : miniature = sujet poussé à droite, le texte est à gauche
assert retouche.lire_commande("video=A\nplan=1 | plan:2\nvignette=2 | CE PETIT TROU | TROU | 0.22\n")["decalage"] == 0.22
from PIL import Image  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    jpg = Path(t) / "v.jpg"
    Image.new("RGB", (100, 50), "white").save(jpg)
    retouche.decaler_a_droite(jpg, 0.3)
    im = Image.open(jpg)
    assert im.size == (100, 50) and sum(im.getpixel((10, 25))) < 60 and sum(im.getpixel((80, 25))) > 600, im.getpixel((80, 25))
print("OK miniature décalée")

# 28/12 (longue Hublot) : un plan tiré d'une vidéo (« fixe ») remplacé par une photo faisait tout échouer (KeyError)
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=30:d=4", "-f", "lavfi", "-i",
                    "sine=f=440:d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(t / "v.mp4")],
                   check=True)
    (t / "h.ass").write_text("[Script Info]\nScriptType: v4.00+\n[Events]\nFormat: Layer, Start, End, Style, Text\n",
                             encoding="utf-8")
    Image.new("RGB", (640, 360), "white").save(t / "n.jpg")
    plans = [{"debut": 0.0, "transition": "cut", "mouvement": "fixe"}, {"debut": 2.0, "transition": "cut", "mouvement": "fixe"}]
    out = retouche.remplacer_plans(t / "v.mp4", t / "h.ass", plans, 4.0, {1: t / "n.jpg"}, t / "rendu", t / "out.mp4",
                                   (320, 180), False)
    assert abs(montage.duree(out) - 4.0) < 0.2
print("OK plan fixe")

# 28/12 : toutes les anciennes archives retirées → un seul intitulé, avec les neuves
r = retouche.credits_retouches({"description": "Texte\n\nArchives (Wikimedia Commons) :\n- vieux"}, ["neuf"], ["vieux"])
assert r["description"].count("Archives (Wikimedia Commons)") == 1 and "- neuf" in r["description"], r["description"]
print("OK intitulé")

# 28/12 : « plan:N » ne recopie jamais un sous-titre incrusté
with tempfile.TemporaryDirectory() as t:
    ass = Path(t) / "s.ass"
    ass.write_text("[Events]\nDialogue: 0,0:00:00.90,0:00:03.00,S,,0,0,0,,MOT\n", encoding="utf-8")
    libre = retouche.instant_sans_texte(ass, 0.0, 2.0)
    assert libre is not None and libre < 0.9, libre
    assert retouche.instant_sans_texte(ass, 1.0, 2.0) is None
    assert retouche.instant_sans_texte(None, 1.0, 2.0) == 1.5
print("OK sans texte")
