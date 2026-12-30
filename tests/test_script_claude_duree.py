"""30/12 (Short emmental écrit à la main : 111 mots = 33,9 s, sous les 35 s voulues). Avant de pousser un
`script_claude` de Short : python tests/test_script_claude_duree.py"""
from __future__ import annotations

import json
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / "data" / "sujets_forces.json"


def mots(phrases: list[str]) -> int:
    return sum(len([m for m in p.split() if any(c.isalnum() for c in m)]) for p in phrases)


def test_un_short_ecrit_a_la_main_dure_au_moins_35_s():
    court = json.loads(FICHIER.read_text(encoding="utf-8")).get("short") or {}
    if str(court.get("jusqu_au") or "") <= "2026-12-30" or not court.get("script_claude"):
        return  # rien d'écrit depuis la règle
    n = mots(court["script_claude"]["phrases"])
    assert 118 <= n <= 145, f"{n} mots : viser 120 à 135 (la voix lit ~3,3 mots/s)"


if __name__ == "__main__":
    test_un_short_ecrit_a_la_main_dure_au_moins_35_s()
    print("OK durée du script écrit à la main")
