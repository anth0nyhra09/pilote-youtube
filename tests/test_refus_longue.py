"""08/12 : après un refus de Claude, aucun rattrapage automatique le MÊME jour (quotas entamés) ; le jour de secours
du lendemain refait la longue."""
import datetime as dt
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import doublons, longue  # noqa: E402
from pipeline.orchestre import PARIS  # noqa: E402

echecs = []


def verifie(nom, cond):
    print(("  ✓ " if cond else "  ✗ ") + nom)
    if not cond:
        echecs.append(nom)


def creneau(videos, jours, forcer=False):
    faux = SimpleNamespace(mes_videos=videos, forcer=forcer, L={"actif": True, "jours": jours, "secours_lendemain": True})
    return longue.PiloteLong.creneau(faux)


aujourdhui = dt.datetime.now(PARIS).date()
hier = aujourdhui - dt.timedelta(days=1)
refusee = {"type": "longue", "statut": "reserve", "date": aujourdhui.isoformat(), "controle_claude": {"etat": "refuse"}}

verifie("jour J sans rien : on fabrique", creneau([], [aujourdhui.weekday()]) == 0)
verifie("refusée aujourd'hui : pas de rattrapage le même jour", creneau([refusee], [aujourdhui.weekday()]) is None)
verifie("refusée aujourd'hui : un lancement forcé reste possible", creneau([refusee], [aujourdhui.weekday()], True) == 0)
verifie("refusée hier : le jour de secours la refait",
        creneau([{**refusee, "date": hier.isoformat()}], [hier.weekday()]) == 0)

# un sujet jamais mis en ligne (refusé) n'est pas « déjà traité » : il peut être refait
publiee = {"type": "longue", "statut": "publiee", "video_id": "abc", "sujet": "Titanic", "titre": "Titanic"}
jetee = {**refusee, "video_id": "xyz", "sujet": "Musée d'Orsay", "titre": "Musée d'Orsay"}
ids = [h["video_id"] for h in doublons.traites([publiee, jetee])]
verifie("vidéo refusée jamais publiée : son sujet reste libre", ids == ["abc"])
verifie("refusée mais déjà passée en ligne : sujet toujours pris",
        len(doublons.traites([{**jetee, "publication": "2026-12-08T16:30:00Z"}])) == 1)

print("OK" if not echecs else f"{len(echecs)} échec(s)")
sys.exit(1 if echecs else 0)
