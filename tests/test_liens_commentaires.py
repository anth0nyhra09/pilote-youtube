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
     "titre": "Titanic : la faille", "publication": "2026-12-01T16:30:00Z", "sujet": "Titanic",
     "hashtag": "#FaitsCachesTitanic"},
    {"type": "short", "statut": "publiee", "video_id": "SH1", "titre": "Short 1"},
    {"type": "short", "statut": "publiee", "video_id": "SH2", "titre": "Short 2"},
]
# 07/12 14 h 36 : la page du hashtag s'ouvre VIDE chez Anthony → mention seule, même si la longue a un hashtag
MEME = "▶ La vidéo complète « Titanic : la faille » est sur @faits.caches"
DERNIER = "▶ Le dernier dossier complet du Gardien « Titanic : la faille » est sur @faits.caches"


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
            {"id": "c5", "auteur_id": "NOUS",
             "texte": "▶ La vidéo complète est sur la chaîne : « Titanic : la faille »\nEt toi ?"},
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
verifie(yt.modifs == ["c1", "c4", "c5"], f"seuls nos commentaires à corriger sont réécrits ({yt.modifs})")
verifie(yt.fils["SH1"][0]["texte"] == f"{MEME}\nAlors ?", "texte réécrit, question gardée")
verifie([x.get("ok") for x in r] == [True, True, True, False], f"compte rendu : 3 réécrits, 1 lecture en échec ({r})")
verifie(r[0]["avant"].startswith("La vidéo complète est ici"), "ancien texte gardé dans le compte rendu")
agents_plus.corriger_liens_commentaires(yt, HISTO, "NOUS")
verifie(yt.modifs == ["c1", "c4", "c5"], "2e passage : rien à refaire")
verifie(yt.fils["SH1"][3]["texte"] == "Dis-le-moi en commentaire.", "faute corrigée au passage")

verifie(yt.fils["SH1"][4]["texte"] == f"{MEME}\nEt toi ?", "ancien « sur la chaîne » remplacé par le lien cliquable")

# hashtag : un par longue, posé dans sa description
verifie(agents_plus.hashtag_longue("Notre-Dame de Paris") == "#FaitsCachesNotreDameDeParis", "hashtag sans tiret")
verifie(agents_plus.hashtag_longue("L’Œil de l'été") == "#FaitsCachesLOeilDeLEte", "hashtag sans accent")
verifie(agents_plus.hashtag_longue("Notre-Dame : le chantier de 1163") == "#FaitsCachesNotreDame", "sujet long : avant « : »")
verifie(agents_plus.hashtag_longue("Les secrets du château de la Loire") == "#FaitsCachesLesSecretsDuChateau",
        "jamais fini par « de », « la »…")
sans = [{"type": "longue", "statut": "publiee", "video_id": "L2", "sujet": "Mont-Saint-Michel", "titre": "M"},
        {"type": "longue", "statut": "publiee", "video_id": "L3", "sujet": "Béret", "verrouillee": True},
        {"type": "longue", "statut": "publiee", "video_id": "L4", "sujet": "Joconde", "titre": "J"}]
verifie(agents_plus.commentaire_sans_lien("La vidéo complète est ici 👉 https://youtu.be/L2", sans)
        == "▶ La vidéo complète « M » est sur @faits.caches", "longue sans hashtag : mention seule")


class YTDesc:
    appels = []

    def corriger_textes(self, video_id, remplacements, ajouter=""):
        self.appels.append((video_id, ajouter))
        return video_id != "L4"


rate = agents_plus.poser_hashtags(YTDesc(), sans)
verifie(YTDesc.appels == [("L2", "#FaitsCachesMontSaintMichel"), ("L4", "#FaitsCachesJoconde")],
        f"description des longues en ligne seulement ({YTDesc.appels})")
verifie(sans[0].get("hashtag") == "#FaitsCachesMontSaintMichel" and "hashtag" not in sans[2] and rate == ["L4"],
        "hashtag noté seulement quand la description l'a reçu")

verifie(agents_plus.commentaire_sans_lien(
    "▶ La vidéo complète « Titanic : la faille » 👉 #FaitsCachesTitanic ou @faits.caches", HISTO) == MEME,
    "hashtag déjà posté en commentaire : retiré")

# essai sur UNE vidéo (data/corrections.json → « commentaire ») : seul notre commentaire de renvoi est remplacé
yt = FauxYT()
ok = agents_plus.remplacer_renvoi(yt, "SH1", "NOUS", "▶ Vidéo complète : @faits.caches")
verifie(ok and yt.modifs == ["c1"] and yt.fils["SH1"][0]["texte"] == "▶ Vidéo complète : @faits.caches",
        f"un seul commentaire remplacé ({yt.modifs})")
yt.fils["SH1"][0]["texte"] = "▶ Vidéo complète : @faits.caches"
verifie(agents_plus.remplacer_renvoi(yt, "SH1", "NOUS", "▶ Vidéo complète sur la chaîne") and yt.modifs == ["c1", "c1"],
        "le texte court reste reconnu comme notre renvoi")
verifie(not agents_plus.remplacer_renvoi(yt, "VIDE", "NOUS", "x"), "pas de renvoi sur la vidéo : échec signalé")

print("\n" + (f"{len(echecs)} échec(s)" if echecs else "tout est bon"))
sys.exit(1 if echecs else 0)
