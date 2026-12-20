"""20/12 : longue Chocolat refusée (récap faux, « élixir amère », devantures de commerce). python tests/test_recap_accords_commerce.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import faits, medias  # noqa: E402

RECAP = ["En 1836, Antoine Brutus Menier commercialise des tablettes moulées en six barres semi-cylindriques enveloppées de papier.",
         "Il s'associe en 1879 avec Henri Nestlé, inventeur du lait concentré, pour étendre la distribution de son invention.",
         "Rodolphe Lindt révolutionne ensuite la texture en 1879 grâce au conchage, une agitation continue maintenue vers 70 °C.",
         "Il meurt en 1909 à Kilchberg.",
         "Il fonde sa maison en 1845 avec Pierre Dupont."]


def test_recap_pronom_annee_partenaire_retire():
    d = faits.recap_pronoms(RECAP, 100)
    assert [x.split(" : ")[0] for x in d] == ["phrase 102", "phrase 105"], d   # Nestlé et Dupont ; ni Lindt, ni Kilchberg


def test_accords_reels():
    assert faits.corriger_accords("L'élixir amère des Aztèques") == "L'élixir amer des Aztèques"
    assert faits.corriger_accords("Comment un breuvage amère s'est-il transformé en tablette ?") \
        == "Comment un breuvage amer s'est-il transformé en tablette ?"
    assert faits.corriger_accords("Les arômes amères du cacao") == "Les arômes amers du cacao"


def test_accords_justes_intacts():
    for t in ["Une boisson froide, amère et très épicée.", "Un chocolat chaud réconfortant.", "Un cacao douce-amère.",
              "Le chocolat noir intense.", "Une tablette noire."]:
        assert faits.corriger_accords(t) == t, t
    assert faits.fautes_accord(["Un élixir amère.", "Une boisson amère."]) == ["phrase 1 : accord « élixir amère »"]


def test_devantures_de_commerce_ecartees():
    assert medias.vitrine_commerciale("Hotel Chocolat shopfront, Cambridge", "Chocolat usine")
    assert medias.vitrine_commerciale("Pain au chocolat on a Mayfield Farm Bakery bag", "papier aluminium chocolat")
    assert medias.vitrine_commerciale("Amazon Go Theo chocolate bars", "tablettes de supermarché")
    assert not medias.vitrine_commerciale("Menier chocolate advertisement", "Menier chocolat")
    assert not medias.vitrine_commerciale("Bakery in Paris, 1900", "bakery Paris 1900")  # la requête le nomme


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("OK", nom)
