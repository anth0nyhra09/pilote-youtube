"""09/12 (Anthony : « c'est pourtant facile de changer une image non ? ») : remplacer une image d'une vidéo déjà fabriquée.
Vraie vidéo de 6 s (rouge, vert, bleu) : on remplace le plan vert par une image magenta ; le reste doit rester intact."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"  # tout ce qui vise data/ part dans sortie/simulation/data/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from pipeline import medias as retouche_medias  # noqa: E402
from pipeline import montage, retouche  # noqa: E402

ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,Arial,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,4,0,2,50,50,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:02.50,0:00:03.50,D,,0,0,0,,TEST
"""
PLANS = [{"debut": 0.0, "image": 0, "mouvement": "lent_avant", "transition": "cut", "sfx": "aucun"},
         {"debut": 2.0, "image": 1, "mouvement": "lent_avant", "transition": "fondu", "sfx": "aucun"},
         {"debut": 4.0, "image": 2, "mouvement": "lent_avant", "transition": "cut", "sfx": "aucun"}]


def pixel(video: Path, t: float, dossier: Path) -> tuple:
    png = dossier / f"f_{t}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(png)], check=True)
    return Image.open(png).convert("RGB").getpixel((150, 400))


def fausse_origine(racine: Path) -> Path:
    o = racine / "reprise" / "run"
    o.mkdir(parents=True)
    ent = []
    for c in ("red", "green", "blue"):
        ent += ["-f", "lavfi", "-i", f"color=c={c}:s=1080x1920:r=30:d=2"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ent, "-f", "lavfi", "-i", "sine=f=440:d=6",
                    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]", "-map", "[v]", "-map", "3:a",
                    "-c:v", "libx264", "-c:a", "aac", "-shortest", str(o / "2026-12-09_avant_apres.mp4")], check=True)
    (o / "sous_titres.ass").write_text(ASS, encoding="utf-8")
    (o / "montage_final.json").write_text(json.dumps({"plans": PLANS}), encoding="utf-8")
    (o / "resume.json").write_text(json.dumps({"video_id": "ANCIENNE"}), encoding="utf-8")
    (o / "textes.json").write_text(json.dumps({"titre": "Titre", "description": "Desc", "tags": ["a"]}), encoding="utf-8")
    (o / "script.json").write_text(json.dumps({"phrases": ["Une phrase."]}), encoding="utf-8")
    return o


# --- 1. logique pure
assert retouche.plan_a_la_capture(PLANS, 6.0, 1) == 0
assert retouche.plan_a_la_capture(PLANS, 6.0, 3) == 1 and retouche.plan_a_la_capture(PLANS, 6.0, 6) == 2
assert retouche.plans_de_l_image([*PLANS, {"debut": 5.0, "image": 1, "mouvement": "x", "transition": "cut"}], 1) == [1, 3]
t0, t1 = retouche.fenetre(PLANS, 1, 6.0)  # fondu de 0,4 s qui ouvre le plan 2 : la fenêtre commence 0,2 s plus tôt
assert abs(t0 - 1.8) < 1e-6 and abs(t1 - 4.0167) < 1e-3, (t0, t1)
c = retouche.lire_commande("video=ABC\nrun=1\nartefact=video-9\ncapture=2 | Louis XVI portrait | 2\ncapture=5 | fichier:/tmp/x.jpg\n")
assert c == {"video": "ABC", "remplacements": [(2, "Louis XVI portrait", 2), (5, "fichier:/tmp/x.jpg", 1)]}, c
c = retouche.lire_commande("video=ABC\ncapture=2 | Louis XVI portrait | 2\nplan=7 | Galerie des Glaces | 3\nplan=9 | fichier:/tmp/y.jpg\n")
assert c["remplacements"] == [(2, "Louis XVI portrait", 2), (-7, "Galerie des Glaces", 3), (-9, "fichier:/tmp/y.jpg", 1)], c
for mauvaise in ("video=A\nplan=0 | x\n", "video=A\nplan=abc | x\n", "video=A\nplan=3 |\n"):
    try:
        retouche.lire_commande(mauvaise)
        raise SystemExit(f"ligne plan illisible acceptée : {mauvaise!r}")
    except ValueError:
        pass
try:
    retouche.lire_commande("video=ABC\n")
    raise SystemExit("une commande sans capture doit être refusée")
except ValueError:
    pass
d = retouche.credits_ajoutes("Desc", ["Image — Auteur (CC BY-SA 4.0), Wikimedia Commons"])
assert d.endswith("- Image — Auteur (CC BY-SA 4.0), Wikimedia Commons") and retouche.credits_ajoutes(d, [d.split("- ")[-1]]) == d

# 22/12 (longue Chocolat) : les images retirées restaient créditées, et un crédit neuf ajouté au bout d'une description
# presque pleine était coupé à l'envoi (youtube.octets, 4 900 octets) : attribution CC BY perdue
m = retouche.credits_retouches({"description": "Desc\n- Vieux, Wikimedia Commons\n- Gardé, Wikimedia Commons",
                                "commentaire": "Question ?\n- Vieux, Wikimedia Commons"},
                               ["Neuf, Wikimedia Commons"], ["Vieux, Wikimedia Commons"])
assert "Vieux" not in m["description"] + m["commentaire"] and "Gardé" in m["description"] and "Neuf" in m["description"], m
plein = {"description": "é" * 2400, "commentaire": "Question ?"}  # 4 800 octets
m = retouche.credits_retouches(plein, ["Neuf 1 — " + "a" * 60, "Neuf 2 — " + "b" * 60], [])
assert len(m["description"].encode()) <= 4850 and all(n in m["description"] + m["commentaire"] for n in ("Neuf 1", "Neuf 2")), m
assert "Neuf 2" in m["commentaire"] and m["commentaire"].startswith("Question ?"), m

# --- 2. vraie retouche : seul le plan du milieu change, le son est intact
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    o = fausse_origine(tmp)
    Image.new("RGB", (800, 600), (255, 0, 255)).save(tmp / "magenta.jpg")
    sortie = retouche.remplacer_plans(o / "2026-12-09_avant_apres.mp4", o / "sous_titres.ass", PLANS, 6.0,
                                      {1: tmp / "magenta.jpg"}, tmp / "rendu", tmp / "neuve.mp4")
    assert abs(montage.duree(sortie) - 6.0) < 0.1, montage.duree(sortie)
    r, g, b = pixel(sortie, 1.0, tmp)
    assert r > 200 and g < 60 and b < 60, ("avant", r, g, b)
    r, g, b = pixel(sortie, 3.0, tmp)
    assert r > 200 and g < 80 and b > 200, ("plan remplacé", r, g, b)
    r, g, b = pixel(sortie, 5.0, tmp)
    assert b > 200 and r < 60 and g < 60, ("après", r, g, b)
    sons = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0",
                           str(sortie)], capture_output=True, text=True).stdout.strip()
    assert sons == "aac", sons

    # --- 3. outil complet avec un faux YouTube : envoi, suppression de l'ancienne, historique, dossier de relecture
    class FauxYT:
        def __init__(self):
            self.appels = []

        def televerser(self, mp4, meta, quand, garder_prive=False):
            self.appels.append(("televerser", quand, garder_prive, meta["description"]))
            return "NOUVELLE"

        def supprimer(self, vid):
            self.appels.append(("supprimer", vid))
            return True

        def mettre_en_reserve(self, vid):
            self.appels.append(("reserve", vid))
            return True

        def ajouter_a_serie(self, vid, nom, desc=""):
            self.appels.append(("serie", vid, nom))
            return True

    credites = [{**x, "credit": f"Photo {i}, Wikimedia Commons"} for i, x in enumerate(PLANS)]
    origine = tmp / "reprise" / "run"
    (origine / "montage_final.json").write_text(json.dumps({"plans": credites}), encoding="utf-8")
    bloc = "\n".join(f"- Photo {i}, Wikimedia Commons" for i in range(3))
    (origine / "textes.json").write_text(json.dumps({"titre": "Titre", "description": "Desc\n" + bloc, "tags": ["a"],
                                                     "commentaire": "Question ?\n" + bloc}), encoding="utf-8")
    cmd = retouche.lire_commande(f"video=ANCIENNE\ncapture=3 | fichier:{tmp / 'magenta.jpg'}\n")
    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "Louis XVI", "statut": "programmee", "serie": "Avant / Après",
              "publication": "2099-01-01T17:30:00Z", "titre": "Titre"}]
    yt = FauxYT()
    res = retouche.retoucher(cmd, tmp / "reprise", histo, yt, tmp / "travail")
    h = histo[0]
    assert res["nouveau"] == "NOUVELLE" and h["video_id"] == "NOUVELLE" and h["retouchee_de"] == "ANCIENNE", h
    # 2e audit 11/12 (directive 16 d) : la vidéo retouchée repart en PRIVÉ sans date, en attente d'une nouvelle
    # relecture de Claude ; son heure de sortie est gardée pour la validation
    assert h["statut"] == "fabriquee" and "publication" not in h and h["retouches"], h
    assert h["heure_prevue"] == "2099-01-01T17:30:00Z" and h["controle_claude"]["etat"] == "en_attente", h
    assert yt.appels[0][:3] == ("televerser", None, True), yt.appels
    assert ("supprimer", "ANCIENNE") in yt.appels and ("serie", "NOUVELLE", "Avant / Après | Faits Cachés") in yt.appels
    assert h["dossier_avance"].endswith("NOUVELLE")
    envoyee = yt.appels[0][3]
    for texte in (envoyee, h["commentaire_en_attente"]):
        assert "Photo 1," not in texte and "Photo 0," in texte and "Photo 2," in texte, texte

    # 23/12 : plus aucune image IA à l'écran → la mention ne le dit plus ; il en reste une → elle reste
    mention = "Voix et certaines images générées par IA."
    for plans_ecrits, attendu in ((credites, False), ([credites[0], credites[1], {**credites[2], "credit": None}], True)):
        (origine / "montage_final.json").write_text(json.dumps({"plans": plans_ecrits}), encoding="utf-8")
        (origine / "textes.json").write_text(json.dumps({"titre": "Titre", "description": mention, "tags": []}), encoding="utf-8")
        h9 = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee"}]
        yt9 = FauxYT()
        sans_credit = lambda requete, ancre: [{"genre": "image", "url": "", "id": "c", "credit": "Neuve, Wikimedia Commons"}]  # noqa: E731
        vrai_tel = retouche_medias.telecharger
        retouche_medias.telecharger = lambda c, dest, **k: tmp / "magenta.jpg"
        try:
            retouche.retoucher(retouche.lire_commande("video=ANCIENNE\nplan=2! | x | 1\n"), tmp / "reprise", h9, yt9,
                               tmp / f"travail9{int(attendu)}", chercher=sans_credit)
        finally:
            retouche_medias.telecharger = vrai_tel
        assert (mention in yt9.appels[0][3]) is attendu, yt9.appels[0][3]
    (origine / "montage_final.json").write_text(json.dumps({"plans": credites}), encoding="utf-8")
    (origine / "textes.json").write_text(json.dumps({"titre": "Titre", "description": "Desc\n" + bloc, "tags": ["a"],
                                                     "commentaire": "Question ?\n" + bloc}), encoding="utf-8")

    # plan=N : le plan n° 2 (le 2e des 3) est remplacé comme avec capture=3, et la note le dit
    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee", "publication": "2099-01-01T17:30:00Z"}]
    res = retouche.retoucher(retouche.lire_commande(f"video=ANCIENNE\nplan=2 | fichier:{tmp / 'magenta.jpg'}\n"),
                             tmp / "reprise", histo, FauxYT(), tmp / "travail5")
    assert res["notes"][0].startswith("plan 2 (plans 2)"), res["notes"]
    try:
        retouche.retoucher(retouche.lire_commande(f"video=ANCIENNE\nplan=9 | fichier:{tmp / 'magenta.jpg'}\n"),
                           tmp / "reprise", [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee"}],
                           FauxYT(), tmp / "travail6")
        raise SystemExit("un plan inexistant doit être refusé")
    except ValueError:
        pass

    # 26/12 (longue Galette des rois) : « plan:N » reprend l'image d'un autre plan (crédit gardé), « vignette= » pose la
    # miniature sur le NOUVEL envoi (l'ancienne « INTERDIT PAR LA LOI » ne peut pas revenir)
    class FauxYTm(FauxYT):
        def miniature(self, vid, jpg):
            self.appels.append(("miniature", vid, Path(jpg).exists()))
            return True

    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee", "publication": "2099-01-01T17:30:00Z"}]
    yt = FauxYTm()
    retouche.retoucher(retouche.lire_commande("video=ANCIENNE\nplan=2! | plan:1\nvignette=1 | PAS DE FÈVE | FÈVE\n"),
                       tmp / "reprise", histo, yt, tmp / "travail10")
    assert ("miniature", "NOUVELLE", True) in yt.appels and histo[0]["miniature"] is True, yt.appels
    assert "Photo 0," in yt.appels[0][3] and "Photo 1," not in yt.appels[0][3], yt.appels[0][3]
    r, g, b = pixel(tmp / "travail10" / "video_retouchee.mp4", 3.0, tmp)
    assert r > 200 and g < 80 and b < 80, ("image du plan 1 reprise au plan 2", r, g, b)

    # deuxième retouche d'une vidéo déjà retouchée : on repart de l'artefact d'origine (id de la toute première vidéo)
    histo = [{"video_id": "DEUXIEME", "retouchee_de": "ANCIENNE", "video_origine": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee",
              "publication": "2099-01-01T17:30:00Z"}]
    retouche.retoucher(retouche.lire_commande(f"video=DEUXIEME\ncapture=3 | fichier:{tmp / 'magenta.jpg'}\n"),
                       tmp / "reprise", histo, FauxYT(), tmp / "travail4")
    assert histo[0]["video_id"] == "NOUVELLE" and histo[0]["retouchee_de"] == "DEUXIEME" and histo[0]["video_origine"] == "ANCIENNE", histo

    # heure de sortie déjà passée : la nouvelle reste PRIVÉE, jamais publiée par surprise
    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "Louis XVI", "statut": "programmee",
              "publication": "2020-01-01T17:30:00Z"}]
    yt = FauxYT()
    retouche.retoucher(cmd, tmp / "reprise", histo, yt, tmp / "travail2")
    assert yt.appels[0][:3] == ("televerser", None, True), yt.appels
    assert histo[0]["statut"] == "fabriquee" and "publication" not in histo[0] and histo[0]["heure_prevue"], histo

    # vidéo déjà en attente de relecture (« publication » retirée) : l'heure prévue n'est jamais perdue (2e audit 11/12)
    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "fabriquee",
              "heure_prevue": "2099-01-01T17:30:00Z", "controle_claude": {"etat": "en_attente"}}]
    retouche.retoucher(cmd, tmp / "reprise", histo, FauxYT(), tmp / "travail8")
    assert histo[0]["heure_prevue"] == "2099-01-01T17:30:00Z", histo

    # suppression de l'ancienne ratée (09/12) : elle est mise en réserve ET notée « orpheline » pour être retentée
    class YTSuppRate(FauxYT):
        def supprimer(self, vid):
            self.appels.append(("supprimer", vid))
            return False

    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee", "publication": "2099-01-01T17:30:00Z"}]
    yt = YTSuppRate()
    retouche.retoucher(cmd, tmp / "reprise", histo, yt, tmp / "travail7")
    assert ("reserve", "ANCIENNE") in yt.appels and histo[0]["orphelines"] == ["ANCIENNE"], (yt.appels, histo)

    # envoi raté : l'ancienne vidéo n'est PAS supprimée
    class YTRate(FauxYT):
        def televerser(self, *a, **k):
            return None

    yt = YTRate()
    histo = [{"video_id": "ANCIENNE", "type": "short", "sujet": "x", "statut": "programmee", "publication": "2099-01-01T17:30:00Z"}]
    try:
        retouche.retoucher(cmd, tmp / "reprise", histo, yt, tmp / "travail3")
        raise SystemExit("un envoi raté doit lever une erreur")
    except RuntimeError:
        assert not [a for a in yt.appels if a[0] in ("supprimer", "reserve")] and histo[0]["video_id"] == "ANCIENNE"

# 15/12 : recherche Commons vide au 1er essai (retouche guillotine) : nouvel essai avant d'échouer
retouche.ATTENTE_RECHERCHE = 0
appels_recherche = []


def recherche_capricieuse(requete, ancre):
    appels_recherche.append(requete)
    return [] if len(appels_recherche) < 3 else [{"genre": "image", "id": "a"}, {"genre": "video", "id": "b"}]


assert [c["id"] for c in retouche.chercher_images(recherche_capricieuse, "guillotine 1977", "guillotine", 1)] == ["a"]
assert len(appels_recherche) == 3, appels_recherche
appels_recherche.clear()
assert retouche.chercher_images(lambda r, a: appels_recherche.append(r) or [], "x", "x", 1) == [] and len(appels_recherche) == retouche.ESSAIS_RECHERCHE

# nettoyage du dossier de relecture écrit en simulation
import shutil  # noqa: E402

shutil.rmtree(Path(__file__).resolve().parent.parent / "sortie" / "simulation" / "data" / "controle_claude" / "NOUVELLE", ignore_errors=True)
print("OK")
