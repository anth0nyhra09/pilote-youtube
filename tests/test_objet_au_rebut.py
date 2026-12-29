"""29/12 (Short chariot : plans de chariots jetés) : un objet abandonné n'illustre pas son usage ; un lieu abandonné, si."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.medias import objet_au_rebut  # noqa: E402

for titre in ("Shopping Cart abandoned in New Orleans", "Pahrump, Nevada - Shopping cart left in a ditch",
              "Chariot de supermarché abandonné, à Lyon (avril 2019)", "Abandoned shopping cart in Rotterdam"):
    assert objet_au_rebut(titre, "Shopping cart"), titre
assert not objet_au_rebut("Abandoned railway station in Canfranc", "Canfranc")
assert not objet_au_rebut("Shopping cart of Prisma shop", "Shopping cart")
assert not objet_au_rebut("Abandoned shopping cart", "abandoned shopping cart"), "demandé : permis"
print("OK")
