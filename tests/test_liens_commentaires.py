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
# 07/12 14 h 50 (Anthony) : « juste une mention vers la vidéo complète et une petite question très brève, c'est tout »
MEME = "▶ Vidéo complète sur notre chaîne"
AUTRE = "▶ Nos vidéos complètes sont sur la chaîne"


def textes(sujet: dict, question: str = "Tu aurais fait quoi ?") -> dict:
    p = Pilote.__new__(Pilote)
    p.cfg, p.histo = load_config(), HISTO
    p._ask = lambda *a, **k: {"titre": "T", "description": "D.\n\n#histoire", "tags": [], "commentaire": question}
    p._ctx = lambda *a: ""
    return p.textes(sujet, {"titre_ecran": "T", "phrases": ["Une phrase."]}, {}, "")


def commentaire(sujet: dict, question: str = "Tu aurais fait quoi ?") -> str:
    return textes(sujet, question)["commentaire"]


LIEE = {"format": "teaser", "lien": "https://youtu.be/LONG1"}
# 07/12 19 h 38 (Anthony) : « ne garde que les liens cohérents » → jamais une longue d'un autre sujet en description
d = textes({"format": "avant_apres"})["description"]
verifie("youtu.be" not in d and "dernier dossier" not in d, f"autre Short : aucun lien hors sujet en description ({d[:60]!r})")
verifie("▶ La vidéo complète : https://youtu.be/LONG1" in textes(LIEE)["description"], "Short lié : lien du même sujet gardé")
c = commentaire(LIEE)
verifie(c == f"{MEME}\nTu aurais fait quoi ?", f"bande-annonce / satellite : renvoi + question ({c!r})")
c = commentaire({"format": "pov_immersif"})
verifie(c == f"{AUTRE}\nTu aurais fait quoi ?", f"autre Short : renvoi vers la chaîne + question ({c!r})")
c = commentaire(LIEE, "Si tu avais été sur le toit ce jour-là, aurais-tu risqué ta vie pour ce drapeau ?")
verifie(c == f"{MEME}\nTu le savais ?", f"question trop longue : question de secours ({c!r})")
c = commentaire(LIEE, "Quelle histoire ! Tu serais monté ? 👇 Dis-le-moi.")
verifie(c == f"{MEME}\nTu serais monté ?", f"bavardage : seule la question reste ({c!r})")
c = commentaire(LIEE, "")
verifie(c == f"{MEME}\nTu le savais ?", f"community manager muet : question de secours ({c!r})")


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
verifie(yt.fils["SH1"][0]["texte"] == f"{MEME}\nAlors ?", "ancien commentaire à adresse : format court")
verifie([x.get("ok") for x in r] == [True, True, True, False], f"compte rendu : 3 réécrits, 1 lecture en échec ({r})")
verifie(r[0]["avant"].startswith("La vidéo complète est ici"), "ancien texte gardé dans le compte rendu")
agents_plus.corriger_liens_commentaires(yt, HISTO, "NOUS")
verifie(yt.modifs == ["c1", "c4", "c5"], "2e passage : rien à refaire")
verifie(yt.fils["SH1"][3]["texte"] == "Dis-le-moi en commentaire.", "faute corrigée au passage")

verifie(yt.fils["SH1"][4]["texte"] == f"{MEME}\nEt toi ?", "ancien « sur la chaîne » passé au format court")

# hashtag : un par longue, posé dans sa description
verifie(agents_plus.hashtag_longue("Notre-Dame de Paris") == "#FaitsCachesNotreDameDeParis", "hashtag sans tiret")
verifie(agents_plus.hashtag_longue("L’Œil de l'été") == "#FaitsCachesLOeilDeLEte", "hashtag sans accent")
verifie(agents_plus.hashtag_longue("Notre-Dame : le chantier de 1163") == "#FaitsCachesNotreDame", "sujet long : avant « : »")
verifie(agents_plus.hashtag_longue("Les secrets du château de la Loire") == "#FaitsCachesLesSecretsDuChateau",
        "jamais fini par « de », « la »…")
sans = [{"type": "longue", "statut": "publiee", "video_id": "L2", "sujet": "Mont-Saint-Michel", "titre": "M"},
        {"type": "longue", "statut": "publiee", "video_id": "L3", "sujet": "Béret", "verrouillee": True},
        {"type": "longue", "statut": "publiee", "video_id": "L4", "sujet": "Joconde", "titre": "J"}]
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

for ancien, nouveau in [
    ("▶ La vidéo complète « Titanic : la faille » 👉 #FaitsCachesTitanic ou @faits.caches\nQui ?", f"{MEME}\nQui ?"),
    ("▶ La vidéo complète « Titanic : la faille » est sur @faits.caches\nQui ?", f"{MEME}\nQui ?"),
    ("Qui ?\n\n▶ Le dernier dossier complet du Gardien « T » est sur @faits.caches", f"{AUTRE}\nQui ?"),
    (f"{AUTRE}\nQui ?", f"{AUTRE}\nQui ?"),
    ("Merci pour ta question !", "Merci pour ta question !"),
]:
    r = agents_plus.commentaire_a_jour(ancien)
    verifie(r == nouveau, f"mise à jour {ancien[:30]!r} → {r!r}")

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
