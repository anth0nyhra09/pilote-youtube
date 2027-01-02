"""02/01 (Short Lego : époque « Billund, Danemark (1949‑2022) » avec un tiret insécable : les années disparaissaient,
le sujet n'était pas vu comme daté → 18 images IA, aucune photo ; « The Lego Group » lu en français).
Lancer : python tests/test_short_lego.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import faits, securite  # noqa: E402


def test_un_tiret_typographique_ne_cache_pas_les_annees():
    for tiret in "-\u2010\u2011\u2012\u2013\u2014\u2212":
        epoque = f"Billund, Danemark (1949{tiret}2022)"
        assert securite.archives_seules("Lego", "", epoque), f"U+{ord(tiret):04X} : années perdues"


def test_un_nom_de_societe_anglais_est_dit_en_francais():
    assert faits.corriger_accords("The Lego Group fabrique des briques.") == "Le groupe Lego fabrique des briques."
    assert faits.corriger_accords("Le patron de The Lego Group.") == "Le patron du groupe Lego."
    assert faits.corriger_accords("The Beatles chantent.") == "The Beatles chantent."


if __name__ == "__main__":
    test_un_tiret_typographique_ne_cache_pas_les_annees()
    test_un_nom_de_societe_anglais_est_dit_en_francais()
    print("OK Short Lego : tirets et nom de société")
