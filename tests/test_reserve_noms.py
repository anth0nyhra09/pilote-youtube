"""31/12 (longue Nutella) : un fichier de réserve qui porte un nom propre d'une phrase va au plan de cette phrase."""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.longue import repartir_reserve  # noqa: E402

phrases = ["En avril 2026, pendant la mission Artemis II, un pot de Nutella traverse la capsule.",
           "Quelques années plus tôt, la marque avait déjà dû répondre devant la justice.",
           "En 2017, un premier restaurant Nutella ouvre ses portes à Chicago."]
stock = [{"titre": "Nutella jar"}, {"titre": "Window of the Nutella Cafe Chicago"}, {"titre": "Nutella donut"},
         {"titre": "Nutella in Artemis 2 (00m11s0)"}, {"titre": "Crêpe au Nutella"}]
lots = repartir_reserve(stock, phrases, "Nutella")
assert lots[0][0]["titre"].startswith("Nutella in Artemis"), lots[0]
assert lots[2][0]["titre"].endswith("Chicago"), lots[2]
assert [x["titre"] for x in lots[1]][0] == "Nutella jar", lots[1]
donnes = [x["titre"] for lot in lots for x in lot]
assert sorted(donnes) == sorted(x["titre"] for x in stock), donnes  # rien de perdu, rien en double
# sans aucun nom propre : distribution d'avant (1er candidat à chacun d'abord)
autres = repartir_reserve([{"titre": f"f{i}"} for i in range(7)], ["a b", "c d", "e f"], "x")
assert [[x["titre"] for x in lot] for lot in autres] == [["f0", "f3", "f6"], ["f1", "f4"], ["f2", "f5"]], autres
assert repartir_reserve([], [], "x") == []
print("test_reserve_noms : OK")
