"""30/12 (longue Rubik's Cube : mégaminx, pyraminx, cube miroir et brevet d'une autre invention acceptés par le juge
d'images, 2e fois que des images incohérentes sortent d'une longue). python tests/test_variante_objet.py"""
from __future__ import annotations

from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def test_le_juge_refuse_les_variantes():
    consigne = (RACINE / "prompts" / "controle_medias.md").read_text(encoding="utf-8")
    assert "VARIANTE ≠ L'OBJET" in consigne and "sauf si la phrase la cite" in consigne
    assert "une variante (autre forme, taille ou modèle)" in (RACINE / "pipeline" / "longue.py").read_text(encoding="utf-8")


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("OK", nom)
