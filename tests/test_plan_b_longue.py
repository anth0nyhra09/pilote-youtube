"""22/12 (Anthony : « tous les plans b des shorts valent pour les longues ») : texte de Claude accepté pour la longue."""
import datetime as dt, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import exigences

jour = dt.date(2026, 12, 22)
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "s.json"
    f.write_text(json.dumps({"longue": {"jusqu_au": "2026-12-22", "script_claude": {"textes": [["a b"]]}}}), encoding="utf-8")
    assert exigences.plan_b_claude(f, jour, "longue")
    assert not exigences.plan_b_claude(f, jour)  # la longue n'ouvre pas le plan B du Short
    assert not exigences.plan_b_claude(f, jour + dt.timedelta(days=1), "longue")
src = (Path(__file__).resolve().parents[1] / "pipeline" / "longue.py").read_text(encoding="utf-8")
assert src.count('get("script_claude")') >= 2 and "texte fourni par Claude : relecture" in src
print("OK plan B longue")

# retouche d'une image dans une longue : paysage, sans barre de progression
import subprocess
from pipeline import montage, montage_long, retouche

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    w, h = montage_long.TAILLE
    def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
    ff("-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r={montage.FPS}:d=4", "-f", "lavfi", "-i", "anullsrc", "-t", "4",
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(d / "v.mp4"))
    ff("-f", "lavfi", "-i", "testsrc=s=640x480:d=1", "-frames:v", "1", str(d / "i.png"))
    ass = montage_long.ecrire_ass([], [], None, 4.0, [], d / "habillage.ass")
    plans = [{"debut": 0.0, "transition": "cut", "mouvement": "zoom_avant"},
             {"debut": 2.0, "transition": "cut", "mouvement": "zoom_avant"}]
    plans = [{**p, "transition": next(iter(montage.TRANSITIONS))} for p in plans]
    out = retouche.remplacer_plans(d / "v.mp4", ass, plans, 4.0, {1: d / "i.png"}, d / "rendu", d / "o.mp4",
                                   montage_long.TAILLE, False)
    infos = montage_long.infos(out)
    assert (infos["largeur"], infos["hauteur"]) == (w, h) and abs(infos["duree"] - 4) < 0.3
print("OK retouche longue")

# homonyme écarté (clown « Chocolat ») et une image par plan d'une longue
from pipeline import medias
assert not medias.pertinent("Chocolat dansant au bar, clown, Toulouse-Lautrec", "chocolat affiche", "Chocolat")
assert not medias.pertinent("Chocolat - Cimetière protestant de Bordeaux", "chocolat", "Chocolat")
assert medias.pertinent("Chocolat Menier advertisement", "chocolat Menier", "Chocolat")
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:d=4", "-pix_fmt", "yuv420p", str(d / "v.mp4")], check=True)
    f = montage.planche_plans(d / "v.mp4", [{"debut": 0.0}, {"debut": 2.0}], 4.0, d)
    assert len(f) == 1 and f[0].stat().st_size > 1000
print("OK homonymes et planche par plan")

# 22/12 : l'aperçu d'une longue plantait (montage_final.json en liste)
assert retouche.liste_plans([{"debut": 0, "fichier": "a.jpg"}])[0]["image"] == "a.jpg"
assert retouche.liste_plans({"plans": [{"debut": 0, "image": "b"}]})[0]["image"] == "b"
print("OK liste des plans")
