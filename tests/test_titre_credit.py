"""30/12 (Short Emmental : « A Maid Milking a Cow in a Barntitle QS:P1476… » dans la description) : les champs de
données d'une œuvre ne font pas partie de son titre."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.medias import titre_sans_donnees  # noqa: E402

brut = 'A Maid Milking a Cow in a Barntitle QS:P1476,en:"A Maid Milking a Cow in a Barn"label QS:Len,"A Maid"'
assert titre_sans_donnees(brut) == "A Maid Milking a Cow in a Barn"
assert titre_sans_donnees('label QS:Len,"x"') == ""
assert titre_sans_donnees("Emmental (fromage) 07") == "Emmental (fromage) 07"
print("OK : titre de crédit sans champs de données")
