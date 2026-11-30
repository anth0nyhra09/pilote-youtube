"""Anti-doublon de sujets (30/11) : python tests/test_doublons.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import doublons  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

HISTO = [
    {"type": "short", "video_id": "a", "format": "avant_apres",
     "sujet": "La traversée de la Manche avant et après le percement du Tunnel sous la Manche en 1990"},
    {"type": "short", "video_id": "b", "sujet": "La catastrophe du barrage de Malpasset en 1959"},
    {"type": "short", "video_id": "c", "sujet": "Le naufrage du Titanic"},
    {"type": "essai_longue", "sujet": "Chicago Pile-1, le premier réacteur nucléaire"},  # essai : ne compte pas
    {"type": "outil"},
]
DOUBLONS = ["Le tunnel sous la Manche : l'incroyable défi fou de la jonction de 1990",
            "Malpasset : la nuit où le barrage a cédé", "Titanic", "Le Titanic : ce qu'on ne vous a jamais dit"]
LIBRES = ["Chicago Pile-1 : le réacteur nucléaire sous un stade", "Le viaduc de Millau",
          "Le Débarquement en Normandie", "La construction de la tour Eiffel", "Le naufrage du Lusitania"]


class Faux:
    """Assez de Pilote pour tester _idees_sans_doublon et _verifier_choix sans rien lancer."""
    _idees_sans_doublon = Pilote._idees_sans_doublon
    _verifier_choix = Pilote._verifier_choix

    def __init__(self, reponses):
        self.histo, self.reponses, self.demandes = HISTO, list(reponses), []

    def _ask(self, agent, demande):
        self.demandes.append(demande)
        return {"idees": [{"sujet": s} for s in self.reponses.pop(0)]}

    def _sauve(self, *a):
        pass


def main() -> None:
    for s in DOUBLONS:
        assert doublons.doublon_de({"sujet": s}, HISTO), f"doublon non vu : {s}"
    for s in LIBRES:
        assert not doublons.doublon_de({"sujet": s}, HISTO), f"faux doublon : {s}"
    # 1 doublon parmi les idées → écarté
    f = Faux([[DOUBLONS[0], LIBRES[1]]])
    assert [i["sujet"] for i in f._idees_sans_doublon("veilleur_long", "x")] == [LIBRES[1]]
    # que des doublons → relance avec la liste des interdits
    f = Faux([DOUBLONS[:2], [LIBRES[2]]])
    assert [i["sujet"] for i in f._idees_sans_doublon("veilleur_long", "x")] == [LIBRES[2]]
    assert "INTERDIT" in f.demandes[1]
    # toujours des doublons → échec franc (les rattrapages relanceront), jamais un doublon publié
    f = Faux([DOUBLONS[:2]] * 3)
    try:
        f._idees_sans_doublon("veilleur", "x")
        raise AssertionError("aurait dû échouer")
    except RuntimeError:
        pass
    # le programmateur réécrit le sujet en doublon → on revient à l'idée du veilleur
    base = {"sujet": LIBRES[1], "format": "recit_documentaire"}
    s = f._verifier_choix({"sujet": DOUBLONS[0], "format": "recit_documentaire"}, [base], base)
    assert s["sujet"] == LIBRES[1]
    print("TEST DOUBLONS RÉUSSI")


if __name__ == "__main__":
    main()
