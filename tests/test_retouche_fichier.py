"""30/12 : une image de retouche désignée par son nom de fichier ne dépend ni du rang ni de l'état du moteur de
recherche de Commons. python tests/test_retouche_fichier.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import medias, retouche  # noqa: E402


def test_nom_exact_sans_recherche():
    vus = []
    vrai = medias.commons_fichier
    medias.commons_fichier = lambda nom: vus.append(nom) or [{"genre": "image", "titre": "x", "url": "u"}]
    try:
        def recherche(*_):
            raise AssertionError("aucune recherche pour un nom de fichier")

        trouves = retouche.chercher_images(recherche, "File:Rubiks cube by keqs.jpg", "Rubik", 5)
    finally:
        medias.commons_fichier = vrai
    assert vus == ["File:Rubiks cube by keqs.jpg"] and len(trouves) == 1


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("OK", nom)
