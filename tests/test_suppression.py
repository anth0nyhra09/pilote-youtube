"""08/12 (Anthony : « toutes les vidéos refusées doivent être supprimées ») : refus = suppression sur YouTube.
Jamais une vidéo qui n'est pas en privé. Sans réseau. Lancer : python tests/test_suppression.py"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import sensibles, youtube  # noqa: E402
from pipeline.config import ids_ignores  # noqa: E402

echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


class Yt:
    def __init__(self, marche=True):
        self.marche, self.supprimees = marche, []

    def mettre_en_reserve(self, vid):
        return True

    def supprimer(self, vid):
        if self.marche:
            self.supprimees.append(vid)
        return self.marche


def attente():
    return {"video_id": "aaa", "titre": "T", "statut": "fabriquee", "commentaire_en_attente": "?",
            "controle_claude": {"etat": "en_attente"}}


# refus → suppression
h, yt = [attente()], Yt()
faites, erreurs, msg = sensibles.appliquer_decisions(h, [{"video_id": "aaa", "decision": "refuser"}], yt)
verifie("refus : vidéo supprimée de YouTube", yt.supprimees == ["aaa"], yt.supprimees)
verifie("refus : notée supprimée, plus de commentaire à poster",
        bool(h[0].get("supprimee")) and "commentaire_en_attente" not in h[0], h[0])
verifie("le message dit qu'elle est supprimée", faites == 1 and "supprimée" in msg[0], msg)

# suppression ratée : le refus tient, nouvel essai au passage suivant
h = [attente()]
faites, erreurs, msg = sensibles.appliquer_decisions(h, [{"video_id": "aaa", "decision": "refuser"}], Yt(False))
verifie("suppression ratée : refus appliqué quand même, rien noté supprimé",
        h[0]["statut"] == "reserve" and not h[0].get("supprimee") and "privé" in msg[0], (h[0], msg))
yt = Yt()
n, m = sensibles.supprimer_refusees(h, yt)
verifie("rattrapage : supprimée au passage suivant", n == 1 and yt.supprimees == ["aaa"], (n, yt.supprimees))

# rattrapage : seulement les refusées / en réserve, jamais deux fois
h = [{"video_id": "pub", "statut": "publiee"}, {"video_id": "att", "statut": "fabriquee", "controle_claude": {"etat": "en_attente"}},
     {"video_id": "res", "statut": "reserve", "a_supprimer": True},
     {"video_id": "vieux", "statut": "reserve", "a_supprimer": True, "supprimee": "2026-12-01"},
     {"statut": "reserve"}, {"video_id": "ancienne", "statut": "reserve", "publication": "2026-11-01T17:00:00Z"}]
yt = Yt()
sensibles.supprimer_refusees(h, yt)
verifie("ni les publiées ni celles en attente ne sont touchées", yt.supprimees == ["res"], yt.supprimees)
verifie("vidéo supprimée exclue des analyses", "res" in ids_ignores(h), ids_ignores(h))


# une mise en réserve (outil corriger, Short d'une longue retirée) n'est pas un refus : rien n'est supprimé
h = [{"video_id": "x", "statut": "reserve", "controle_claude": {"etat": "refuse"}}, {"video_id": "y", "statut": "reserve"}]
yt = Yt()
sensibles.supprimer_refusees(h, yt)
verifie("réserve sans refus explicite : jamais supprimée", yt.supprimees == [], yt.supprimees)


# 09/12 (Anthony) : corrigeable → corrigée, sinon SUPPRIMÉE tout de suite (jamais gardée en privé « au cas où »)
MAINT = "2026-12-09T13:00:00Z"
h = [{"video_id": "ps", "type": "short", "statut": "reserve", "verrouillee": True, "sujet": "Concorde", "date": "2026-12-08"},
     {"video_id": "fab", "type": "short", "statut": "fabriquee", "sujet": "Versailles", "pour": "2026-12-09",
      "commentaire_en_attente": "?"}]
yt = Yt()
ok = sensibles.supprimer_definitivement(h, "ps", yt, MAINT, "voix ratée")
verifie("réserve non corrigeable : supprimée tout de suite", ok and yt.supprimees == ["ps"] and h[0]["supprimee"] == MAINT, (ok, h[0]))
verifie("jamais sortie : sujet et jour libérés (état « refuse », pas de date)",
        h[0]["controle_claude"]["etat"] == "refuse" and "publication" not in h[0], h[0])
from pipeline import doublons  # noqa: E402
verifie("son sujet n'est plus « déjà traité »", not doublons.traites(h[:1]), doublons.traites(h[:1]))
ok = sensibles.supprimer_definitivement(h, "fab", yt, MAINT)
verifie("vidéo fabriquée en privé : supprimée aussi, plus de commentaire à poster",
        ok and h[1].get("supprimee") and "commentaire_en_attente" not in h[1], h[1])
pub = [{"video_id": "pub", "type": "short", "statut": "reserve", "publication": "2026-12-08T17:30:00Z"}]
sensibles.supprimer_definitivement(pub, "pub", yt, MAINT, "retirée après sa sortie")
verifie("déjà sortie un jour : son sujet reste pris (jamais de vidéo refaite toute seule)",
        pub[0]["supprimee"] and "controle_claude" not in pub[0] and pub[0]["publication"], pub[0])
yt = Yt(False)
h = [{"video_id": "z", "type": "short", "statut": "reserve", "sujet": "x"}]
ok = sensibles.supprimer_definitivement(h, "z", yt, MAINT)
verifie("suppression ratée : a_supprimer reste posé pour le passage suivant",
        not ok and h[0]["a_supprimer"] and not h[0].get("supprimee"), h[0])
yt = Yt()
n, _ = sensibles.supprimer_refusees(h, yt)
verifie("rattrapage au passage suivant", n == 1 and yt.supprimees == ["z"], (n, yt.supprimees))
verifie("vidéo hors historique (reste d'essai) : supprimée quand même",
        sensibles.supprimer_definitivement([], "inconnue", yt, MAINT) and yt.supprimees[-1] == "inconnue", yt.supprimees)

# Shorts d'une longue retirée : supprimés (plus gardés en privé)
histo = [{"video_id": "L", "type": "longue", "statut": "programmee", "publication": "2026-12-11T16:30:00Z", "titre": "Longue"},
         {"video_id": "S1", "type": "short", "titre": "Bande-annonce", "teaser_de": "L", "statut": "programmee",
          "publication": "2026-12-11T17:30:00Z"},
         {"video_id": "S2", "type": "short", "titre": "Autre", "statut": "programmee", "publication": "2026-12-11T17:30:00Z"}]
yt = Yt()
msgs = sensibles.retirer(histo, histo[0], yt, MAINT, "refus")
verifie("Short de la longue retirée : supprimé, l'autre Short n'est pas touché",
        yt.supprimees == ["S1"] and histo[1]["supprimee"] and not histo[2].get("supprimee") and "supprimé" in msgs[0], (yt.supprimees, msgs))
verifie("son jour est libre", "publication" not in histo[1] and histo[1]["controle_claude"]["etat"] == "refuse", histo[1])

# anciennes versions d'une retouche : retentées jusqu'à leur suppression
histo = [{"video_id": "N", "titre": "T", "orphelines": ["vieille1", "vieille2"]}]
yt = Yt()
n, m = sensibles.supprimer_refusees(histo, yt)
verifie("anciennes versions d'une retouche supprimées au passage suivant",
        n == 2 and yt.supprimees == ["vieille1", "vieille2"] and "orphelines" not in histo[0], (n, yt.supprimees, histo))


# YouTube : jamais une vidéo qui n'est pas en privé
def essai(items):
    appels = []
    faux = SimpleNamespace(_get=lambda *a, **k: {"items": items}, _h=lambda: {})
    vrai, mock = youtube.requests.delete, youtube.mock_mode
    youtube.requests.delete = lambda *a, **k: (appels.append(k["params"]["id"]), SimpleNamespace(status_code=204, text=""))[1]
    youtube.mock_mode = lambda: False
    try:
        return youtube.YouTube.supprimer(faux, "zzz"), appels
    finally:
        youtube.requests.delete, youtube.mock_mode = vrai, mock


ok, appels = essai([{"status": {"privacyStatus": "public"}}])
verifie("vidéo publique : jamais supprimée", not ok and not appels, (ok, appels))
ok, appels = essai([{"status": {"privacyStatus": "private"}}])
verifie("vidéo privée : supprimée", ok and appels == ["zzz"], (ok, appels))
ok, appels = essai([])
verifie("vidéo déjà absente : rien à faire", ok and not appels, (ok, appels))

print("OK" if not echecs else f"{len(echecs)} échec(s)")
sys.exit(1 if echecs else 0)
