"""21/12 (refonte, reprise par étape) : un brouillon écrit survit à une panne du vérificateur, pas à un refus sur le fond."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import reprise  # noqa: E402

reprise.FICHIER = Path(tempfile.mkdtemp()) / "reprise.json"
s = {"sujet": "Le sel", "format": "recit"}
b = {"titre_ecran": "t", "phrases": ["a", "b"]}
assert reprise.brouillon("short", "Le sel") is None
reprise.garder_brouillon("short", s, b)
assert reprise.sujet("short", []) == s, "le sujet est repris avec son brouillon"
assert reprise.contenu("short", "Le sel") is None, "un brouillon n'est pas un texte vérifié"
assert reprise.brouillon("short", "Autre") is None
got = reprise.brouillon("short", "Le sel")
assert got == b and got is not b
for _ in range(reprise.REPRISES - 1):
    reprise.brouillon("short", "Le sel")
assert reprise.brouillon("short", "Le sel") is None, "6 reprises au plus"
reprise.garder_brouillon("short", {"sujet": "Le riz"}, b)
reprise.retirer_brouillon("short", "Le riz")
assert reprise.sujet("short", []) is None, "refus sur le fond : brouillon et sujet lâchés"
reprise.garder("short", s, {"script": b})
reprise.garder_brouillon("short", s, {"phrases": ["x"]})
reprise.retirer_brouillon("short", "Le sel")
assert reprise.contenu("short", "Le sel") == {"script": b}, "le texte vérifié reste"
print("OK")
