"""Liens sous les Shorts (07/12, jamais cliquables) : python tests/test_liens_commentaires.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import agents_plus  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

echecs = []


def verifie(ok: bool, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


HISTO = [
    {"type": "longue", "statut": "publiee", "video_id": "LONG1", "url": "https://youtu.be/LONG1",
     "titre": "Titanic : la faille", "publication": "2026-12-01T16:30:00Z"},
    {"type": "short", "statut": "publiee", "video_id": "SH1", "titre": "Short 1"},
    {"type": "short", "statut": "publiee", "video_id": "SH2", "titre": "Short 2"},
]
MEME = "▶ La vidéo complète est sur la chaîne : « Titanic : la faille »"
DERNIER = "▶ Le dernier dossier complet du Gardien est sur la chaîne : « Titanic : la faille »"


def commentaire(sujet: dict) -> str:
    p = Pilote.__new__(Pilote)
    p.cfg, p.histo = load_config(), HISTO
    p._ask = lambda *a, **k: {"titre": "T", "description": "D.\n\n#histoire", "tags": [],
                              "commentaire": "Tu aurais fait quoi ?"}
    p._ctx = lambda *a: ""
    return p.textes(sujet, {"titre_ecran": "T", "phrases": ["Une phrase."]}, {}, "")["commentaire"]


c = commentaire({"format": "teaser", "lien": "https://youtu.be/LONG1"})
verifie(c == f"{MEME}\nTu aurais fait quoi ?", f"bande-annonce / satellite : renvoi sans adresse ({c!r})")
c = commentaire({"format": "pov_immersif"})
verifie(c == f"Tu aurais fait quoi ?\n\n{DERNIER}", f"autre Short : renvoi sans adresse ({c!r})")


class FauxYT:
    def __init__(self):
        self.fils = {"SH1": [
            {"id": "c1", "auteur_id": "NOUS", "texte": "La vidéo complète est ici 👉 https://youtu.be/LONG1\nAlors ?"},
            {"id": "c2", "auteur_id": "AUTRE", "texte": "La vidéo complète est ici 👉 https://youtu.be/LONG1"},
            {"id": "c3", "auteur_id": "NOUS", "texte": "Merci ! https://youtu.be/LONG1"},
            {"id": "c4", "auteur_id": "NOUS", "texte": "Dis-le moi en commentaire."},
        ]}
        self.modifs = []

    def fils_video(self, video_id):
        if video_id == "SH2":
            raise RuntimeError("commentaires désactivés")
        return self.fils.get(video_id, [])

    def modifier_commentaire(self, comment_id, texte):
        self.modifs.append(comment_id)
        for f in self.fils["SH1"]:
            if f["id"] == comment_id:
                f["texte"] = texte
        return True


yt = FauxYT()
r = agents_plus.corriger_liens_commentaires(yt, HISTO, "NOUS")
verifie(yt.modifs == ["c1", "c4"], f"seuls nos commentaires à corriger sont réécrits ({yt.modifs})")
verifie(yt.fils["SH1"][0]["texte"] == f"{MEME}\nAlors ?", "texte réécrit, question gardée")
verifie([x.get("ok") for x in r] == [True, True, False], f"compte rendu : 2 réécrits, 1 lecture en échec ({r})")
verifie(r[0]["avant"].startswith("La vidéo complète est ici"), "ancien texte gardé dans le compte rendu")
agents_plus.corriger_liens_commentaires(yt, HISTO, "NOUS")
verifie(yt.modifs == ["c1", "c4"], "2e passage : rien à refaire")
verifie(yt.fils["SH1"][3]["texte"] == "Dis-le-moi en commentaire.", "faute corrigée au passage")

print("\n" + (f"{len(echecs)} échec(s)" if echecs else "tout est bon"))
sys.exit(1 if echecs else 0)
