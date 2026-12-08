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
