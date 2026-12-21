"""21/12 : Short Champagne (plan B) : l'agent « lite » avait titré « les bulles n'étaient pas prévues », à l'inverse du texte vérifié
par Claude. Un `script_claude` peut porter `titre_youtube` et `description_youtube` : ils priment. Lancer : python tests/test_titre_claude.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.config import load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

CFG = load_config()
SORTIE = Path(__file__).resolve().parents[1] / "sortie" / "test_titre_claude"
PH = ["Dom Pérignon n'a pas inventé le champagne : il cherchait à supprimer ses bulles.",
      "En 1662, l'Anglais Christopher Merret explique à la Royal Society que l'on ajoute du sucre au vin pour le faire mousser."]
sujet = {"sujet": "Champagne", "format": "fait_choc", "signal": "s"}


def pilote():
    p = Pilote(CFG, SORTIE, forcer=True)
    p._ask = lambda agent, user, **k: {"titre": "Champagne : les bulles n'étaient pas prévues 🍾",
                                       "description": "Le champagne et son histoire insolite.", "commentaire": "Tu le savais ?",
                                       "tags": ["champagne"]}
    return p


m = pilote().textes(sujet, {"phrases": PH, "titre_ecran": "Dom Pérignon n'a pas inventé le champagne",
                            "titre_youtube": "Dom Pérignon n'a pas inventé le champagne 🍾",
                            "description_youtube": "Le vrai début du champagne : un Anglais, en 1662, avant Dom Pérignon."}, {}, "")
assert m["titre"].startswith("Dom Pérignon n'a pas inventé le champagne"), m["titre"]
assert m["description"].startswith("Le vrai début du champagne"), m["description"]
assert "Voix" in m["description"], "les mentions IA et crédits sont toujours ajoutées"
m = pilote().textes(sujet, {"phrases": PH, "titre_ecran": "Dom Pérignon n'a pas inventé le champagne"}, {}, "")
assert "les bulles n'étaient pas prévues" in m["titre"], m["titre"]  # sans titre de Claude : l'agent décide, comme avant
print("OK titre et description écrits par Claude")
