"""29/12 (retouche du Short chariot) : la description gardait les crédits des 14 photos remplacées.
    python tests/test_credit_par_plan.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import orchestre, retouche  # noqa: E402

m = {"plans": [{"image": 0}, {"image": 1}, {"image": 0}]}
orchestre.credits_par_plan(m, [{"credit": "Photo A, Wikimedia Commons"}, {}])
assert [p.get("credit") for p in m["plans"]] == ["Photo A, Wikimedia Commons", None, "Photo A, Wikimedia Commons"]

r = retouche.credits_retouches({"description": "Texte\n\nImages :\n- Photo A, Wikimedia Commons"},
                               ["Photo B"], ["Photo A, Wikimedia Commons"])
assert r["description"] == "Texte\n\nArchives (Wikimedia Commons) :\n- Photo B", r["description"]

r = retouche.credits_retouches({"description": "Texte\n\nImages :\n- Photo A\n- Photo C"}, [], ["Photo A"])
assert r["description"] == "Texte\n\nImages :\n- Photo C", r["description"]
print("OK : le crédit suit le plan et sort de la description avec sa photo")

# 31/12 (longue Nutella) : après retouche, « Archives » et « Crédits d'archives » apparaissaient deux fois
renvoi = "- (suite des crédits d'archives dans le commentaire épinglé)"
d = retouche.credits_ajoutes(f"Texte\n\nArchives (Wikimedia Commons) :\n- A\n{renvoi}", ["B"])
assert d == f"Texte\n\nArchives (Wikimedia Commons) :\n- A\n- B\n{renvoi}", d
r = retouche.credits_retouches({"description": "é" * 2430,  # description pleine : le crédit va au commentaire
                                "commentaire": "Question ?\n\nCrédits d'archives (Wikimedia Commons) :\n- A"}, ["B"], [])
assert r["commentaire"] == "Question ?\n\nCrédits d'archives (Wikimedia Commons) :\n- A\n- B", r["commentaire"]
print("OK un seul intitulé de crédits")
