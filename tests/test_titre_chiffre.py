"""01/01 (Short Canette : « 670 boîtes pour 1 vélo » à l'écran, phrase des 670 canettes retirée par le vérificateur) : un
chiffre du titre doit être dit par la voix off. Et Commons « trop occupé » = fichiers liés au sujet pour un Short aussi.
python tests/test_titre_chiffre.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import faits  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

SANS = ["En 1935, une brasserie vend sa bière dans des boîtes en fer-blanc.", "La canette peut finir en vélo."]
AVEC = SANS + ["Il en faut six cent soixante-dix."]
for titre in ("Canette : 670 boîtes pour 1 vélo", "670 boîtes pour fabriquer un seul vélo 🥤"):
    assert "670" in faits.chiffre_du_titre_absent(titre, SANS, "Canette"), titre
    assert not faits.chiffre_du_titre_absent(titre, AVEC, "Canette"), titre
assert not faits.chiffre_du_titre_absent("La canette de 1935", SANS, "Canette")
assert not faits.chiffre_du_titre_absent("Apollo 11 : le détail oublié", SANS, "Apollo 11"), "numéro du nom du sujet"
assert not faits.chiffre_du_titre_absent("D'où vient la canette ?", SANS, "Canette")

p = Pilote(load_config(), Path(__file__).resolve().parents[1] / "sortie" / "test_titre_chiffre", forcer=True)
p._ask = lambda agent, user, **k: {"titre": "670 boîtes pour fabriquer un seul vélo 🥤", "description": "x",
                                   "commentaire": "Tu tries ?", "tags": []}
sujet = {"sujet": "Canette", "format": "fait_choc", "signal": "s"}
t = p.textes(sujet, {"phrases": SANS, "titre_ecran": "Canette : 670 boîtes pour 1 vélo"}, {}, "")["titre"]
assert "670" not in t, t
t = p.textes(sujet, {"phrases": AVEC, "titre_ecran": "Canette : 670 boîtes pour 1 vélo"}, {}, "")["titre"]
assert "670" in t, t

code = (Path(__file__).resolve().parents[1] / "pipeline" / "orchestre.py").read_text(encoding="utf-8")
assert "medias.reservoir(str(sujet.get(\"sujet\") or \"\"), anglais" in code, "le Short complète avec les fichiers liés"
print("OK chiffre du titre dit par la voix off")
