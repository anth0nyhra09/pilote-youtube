"""Correction d'une vidéo en ligne : un rectificatif en tête de description (07/12) — python tests/test_corrections.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import youtube  # noqa: E402

envoye = {}


class R:
    status_code = 200
    text = ""

    def __init__(self, d=None):
        self.d = d

    def raise_for_status(self):
        pass

    def json(self):
        return self.d


youtube.requests.get = lambda *a, **k: R({"items": [{"snippet": {
    "title": "Notre-Dame : l'incendie de 1914", "description": envoye.get("desc", "Accroche.\nSuite."),
    "categoryId": "27"}}]})
youtube.requests.put = lambda *a, **k: envoye.update(titre=k["json"]["snippet"]["title"],
                                                     desc=k["json"]["snippet"]["description"]) or R()
yt = youtube.YouTube.__new__(youtube.YouTube)
yt._h = lambda: {}
echecs = []


def verifie(ok, texte):
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


note = "Correction (07/12) : la bombe n'a que légèrement endommagé la cathédrale."
verifie(yt.corriger_textes("X", [["l'incendie", "la bombe"]], debut=note), "correction acceptée")
verifie(envoye["titre"] == "Notre-Dame : la bombe de 1914", "titre corrigé")
verifie(envoye["desc"] == note + "\n\nAccroche.\nSuite.", "rectificatif en tête de description")
yt.corriger_textes("X", [], debut=note)
verifie(envoye["desc"].count(note) == 1, "le rectificatif n'est pas ajouté deux fois")
print()
sys.exit(1 if echecs else 0)
