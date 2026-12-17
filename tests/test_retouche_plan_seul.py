"""17/12 (Short de Gaulle : 5 photos pour 19 plans) : quand une photo est répétée, une retouche doit pouvoir ne changer
qu'un plan (`plan=7!`) et chercher une personne ou un lieu secondaire (4e champ), sinon le Short n'est pas réparable."""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.retouche import lire_commande  # noqa: E402

c = lire_commande("video=X\nplan=6! | Bastien-Thiry | 1 | Bastien-Thiry\nplan=9 | Citroën DS | 2\n")
assert c["remplacements"] == [(-6, "Bastien-Thiry", 1), (-9, "Citroën DS", 2)], c
assert c["seuls"] == {-6} and c["ancres"] == {-6: "Bastien-Thiry"}, c
print("OK")
