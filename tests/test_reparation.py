"""08/12 : une image refusée par le contrôle final est remplacée, la vidéo n'est plus jetée ; les « fautes » absurdes
sont écartées. Sans réseau. Lancer : python tests/test_reparation.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import reparation  # noqa: E402
from pipeline.montage_long import MOUVEMENTS_LONGS  # noqa: E402

echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


edl = {"plans": [{"debut": 0.0, "image": 0}, {"debut": 2.0, "image": 1}, {"debut": 4.0, "image": 2},
                 {"debut": 6.0, "image": 1}, {"debut": 8.0, "image": 3}]}
temps = [0.4, 2.5, 4.5, 6.5, 8.5, 9.4]
ok = reparation.reparer_short(edl, temps, {"captures_fautives": [2]})
images = [p["image"] for p in edl["plans"]]
verifie("Short : l'image fautive disparaît de tous ses plans", ok and 1 not in images, images)
verifie("Short : jamais la même image deux plans de suite", all(a != b for a, b in zip(images, images[1:])), images)

plans = [{"debut": i * 3.0, "fichier": f"f{i}.jpg", "est_video": i == 3} for i in range(5)]
ok = reparation.reparer_long(plans, [1.0, 4.0, 7.0], {"captures_fautives": ["2"]})
verifie("longue : le fichier fautif est remplacé", ok and "f1.jpg" not in [p["fichier"] for p in plans], plans)
verifie("longue : le type suit le fichier", all(p["est_video"] == (p["fichier"] == "f3.jpg") for p in plans), plans)

plans = [{"debut": 0.0, "fichier": "g.jpg", "est_video": False, "credit": "G", "mouvement": "lent_haut"},
         {"debut": 3.0, "fichier": "v.mp4", "est_video": True, "mouvement": "fixe", "credit": "MAUVAIS", "media": "pexels-1"}]
reparation.reparer_long(plans, [1.0, 4.0], {"captures_fautives": 2})
verifie("vidéo remplacée par une photo : mouvement valable (numéro seul accepté)",
        plans[1]["fichier"] == "g.jpg" and plans[1]["mouvement"] in MOUVEMENTS_LONGS, plans[1])
verifie("le crédit de l'image refusée disparaît", plans[1].get("credit") == "G" and plans[1].get("media") is None, plans[1])
verifie("mot doublé à l'écran : vrai défaut",
        reparation.nettoyer({"publier": False, "problemes": ["'LE LE SECRET' au lieu de 'LE SECRET'."]})["publier"] is False)

for nom, qa in [("aucune capture désignée", {}), ("numéro inconnu", {"captures_fautives": [12, "x"]}),
                ("toutes les images fautives", {"captures_fautives": [1, 2, 3, 4, 5, 6]})]:
    e = {"plans": [dict(p) for p in edl["plans"]]}
    verifie(f"{nom} : rien à réparer", reparation.reparer_short(e, temps, qa) is False and e == edl, e)

# 31/12 (Short Velcro) : une seule image saine ne doit pas envahir toute la vidéo
e = {"plans": [{"debut": 2.0 * i, "image": i} for i in range(12)]}
avant = [dict(p) for p in e["plans"]]
ok = reparation.reparer_short(e, [2.0 * i + 0.5 for i in range(12)], {"captures_fautives": list(range(2, 13))})
verifie("une seule image saine : pas de réparation qui la recopie partout", ok is False and e["plans"] == avant, e)

absurde = ("Faute d'orthographe manifeste dans le sous-titre de la première image : 'LE SECRET D'INCEPTION' au lieu de "
           "'D'INCEPTION'.")
qa = reparation.nettoyer({"publier": False, "problemes": [absurde]})
verifie("« faute » où le mot attendu est déjà écrit : écartée", qa["publier"] is True and not qa["problemes"], qa)
for vrai in ["Faute : 'SUBSCCRIBE' au lieu de 'SUBSCRIBE'.", "Sous-titre : 'LE' au lieu de 'LES'.",
             absurde + " De plus, une image montre un cadavre.", "Image noire au milieu."]:
    qa = reparation.nettoyer({"publier": False, "problemes": [vrai]})
    verifie(f"vrai défaut gardé : {vrai[:45]}", qa["publier"] is False and qa["problemes"] == [vrai], qa)

for nom in ("controle_final", "controle_final_long"):
    txt = (Path(__file__).resolve().parent.parent / "prompts" / f"{nom}.md").read_text(encoding="utf-8")
    verifie(f"{nom} : demande les captures fautives", "captures_fautives" in txt)

print("OK" if not echecs else f"{len(echecs)} échec(s)")
sys.exit(1 if echecs else 0)
