"""23/12, Short « Papier bulle » : téléphone « SUBSCRIBE » à l'écran, image refusée ou jamais contrôlée revenue après
réparation, article « Papier » pris pour « Papier bulle », faits absents de la source. Sans réseau."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import doublons, montage, popularite, reparation, securite, tendances  # noqa: E402

# 1. La phrase d'abonnement montre le sujet ; aucun bouton demandé à l'IA ou à la banque d'images.
imgs = [{"phrase": 0, "stock": "bubble wrap", "prompt": "Macro of bubble wrap"},
        {"phrase": 1, "stock": "", "prompt": "A smartphone with a green SUBSCRIBE button on bubble wrap"},
        {"phrase": 2, "stock": "phone screen", "prompt": "A thumb over a phone"}]
assert securite.visuels_sans_bouton(imgs, ["Le papier bulle.", "En 1957.", "J'en sors une : abonne-toi."]) == 2
assert all("subscribe" not in json.dumps(x).lower() and x["stock"] == "bubble wrap" for x in imgs), imgs
assert securite.suspect({"tags": "phone with subscribe button"}) and not securite.suspect({"tags": "bubble wrap"})

# 2. Les refus s'additionnent : l'image refusée au 1er tour ne revient pas au 2e.
fichiers = ["a", "b", "c", "d", "e"]
edl = {"plans": [{"debut": 0.0, "image": 0}, {"debut": 2.0, "image": 1}, {"debut": 4.0, "image": 2}]}
temps, refusees = [1.0, 3.0, 5.0], set()
for capture in (1, 2):
    qa = {"captures_fautives": [capture]}
    mauvaises = reparation.images_fautives(edl, temps, qa, fichiers)
    assert reparation.reparer_short(edl, temps, qa)
    refusees |= mauvaises
    montage.sans_repetition(edl, fichiers, 6.0, exclus=refusees)
assert refusees == {"a", "b"} and not refusees & {fichiers[p["image"]] for p in edl["plans"]}, (refusees, edl)

# 3. « Papier bulle » n'est pas « Papier » ; les vrais noms propres ne changent pas.
for nom, tete in (("Papier bulle", "Papier"), ("Four à micro-ondes", "Four"), ("Balle de golf", "Balle")):
    assert doublons._requetes(nom)[0] == nom and doublons._trop_court(tete, nom), (nom, doublons._requetes(nom))
assert not doublons._trop_court("Papier bulle", "Papier bulle")
assert doublons._requetes("Le naufrage du Titanic")[0] == "Titanic" and not doublons._trop_court("Titanic", "Titanic")
doublons._chercher = lambda q: "Papier"
assert doublons.cle_wiki("Papier bulle") == doublons.AUCUN and popularite.article("Papier bulle") == ""

# 4. Les faits vérifiés de la réserve arrivent au scénariste ET au vérificateur.
tendances.mock_mode = lambda: False
tendances.wikipedia_contexte = lambda *a, **k: ""
tendances._article = lambda *a, **k: ("Papier bulle", "Le papier bulle a été créé en 1957.")
tendances._article_anglais = lambda *a, **k: ""
src = tendances.sources_sujet({"sujet": "Papier bulle"})
assert "IBM" in src["llm"] and "1401" in src["complet"], src["llm"][:200]
assert not popularite.faits_reserve("Tour de Pise")
print("✅ papier bulle : bouton, refus cumulés, article composé, faits de réserve")
