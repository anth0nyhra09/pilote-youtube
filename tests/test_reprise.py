"""14/12 : un texte vérifié est repris après une panne, jamais après l'envoi à YouTube. Sans réseau."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import reprise  # noqa: E402

reprise.FICHIER = Path(tempfile.mkdtemp()) / "reprise.json"
s = {"sujet": "Peugeot 205", "format": "recit"}
reprise.garder("longue", s, {"textes": [["a"]]})
assert reprise.sujet("longue", []) == s
assert reprise.sujet("short", []) is None
assert reprise.sujet("longue", [{"sujet": "Peugeot 205", "type": "longue"}]) is None
assert reprise.contenu("longue", "Jean Gabin") is None
assert reprise.contenu("longue", "Peugeot 205") == {"textes": [["a"]]}
for _ in range(reprise.REPRISES - 1):
    assert reprise.contenu("longue", "Peugeot 205")
assert reprise.REPRISES == 6
assert reprise.contenu("longue", "Peugeot 205") is None, "6 reprises au plus"
reprise.garder("longue", s, {"textes": [["a"]]})
assert reprise.sujet("longue", []) is None, "le même sujet ne remet pas le compteur à zéro"
reprise.garder("longue", {"sujet": "Tour Eiffel"}, {})
assert reprise.sujet("longue", [])
d = json.loads(reprise.FICHIER.read_text())
d["longue"]["date"] = "2020-01-01"
reprise.FICHIER.write_text(json.dumps(d))
assert reprise.sujet("longue", []) is None, "périmé"
reprise.oublier("longue")
assert json.loads(reprise.FICHIER.read_text()) == {}
print("OK")
