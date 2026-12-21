"""21/12 (refonte, pré-vol) : une source sans matière arrête le sujet avant les appels forts. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import faits  # noqa: E402

assert "courte" in faits.source_pauvre("")
assert "courte" in faits.source_pauvre("La Peugeot 205 est une voiture. " * 5)
vide = "La Peugeot 205 est une automobile citadine produite par un constructeur français depuis longtemps. " * 12
assert "chiffrée" in faits.source_pauvre(vide)
riche = vide + " Lancée en 1983, elle atteint 5 278 050 exemplaires en 1998 ; la GTI de 1984 compte 105 ch, 115 ch en 1986, 1 905 cm3 en 1987."
assert faits.source_pauvre(riche) is None
print("OK")
