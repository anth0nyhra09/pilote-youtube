"""08/12 : après un refus de Claude, aucun rattrapage automatique le MÊME jour (quotas entamés) ; le jour de secours
du lendemain refait la longue. Sans réseau."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import calendrier, doublons  # noqa: E402
from pipeline.config import load_config  # noqa: E402

CFG = load_config()
echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


def a(jour, h="11:53"):
    return dt.datetime.fromisoformat(f"{jour}T{h}:00").replace(tzinfo=calendrier.PARIS)


def choix(histo, quand, type_voulu="longue"):
    c = calendrier.a_produire(CFG, histo, quand, type_voulu, set())
    return (c[0], c[1].isoformat()) if c else None


# mardi 08/12/2026 = jour de longue
refusee = {"type": "longue", "statut": "reserve", "date": "2026-12-08", "pour": "2026-12-08", "jour_utc": "2026-12-08",
           "controle_claude": {"etat": "refuse"}}

verifie("jour J sans rien : on fabrique", choix([], a("2026-12-08")) == ("longue", "2026-12-08"), choix([], a("2026-12-08")))
verifie("refusée aujourd'hui : aucune longue le même jour (ni rattrapage ni avance)",
        choix([refusee], a("2026-12-08")) is None, choix([refusee], a("2026-12-08")))
verifie("refusée aujourd'hui : le Short du jour reste fabriqué",
        choix([refusee], a("2026-12-08"), "short") == ("short", "2026-12-08"), choix([refusee], a("2026-12-08"), "short"))
verifie("le lendemain, le jour de secours la refait",
        choix([refusee], a("2026-12-09", "09:13")) == ("longue", "2026-12-08"), choix([refusee], a("2026-12-09", "09:13")))
d_avance = {**refusee, "pour": "2026-12-10"}
verifie("longue d'avance fabriquée puis refusée aujourd'hui : pas refaite le même jour",
        choix([d_avance], a("2026-12-08", "15:00")) is None, choix([d_avance], a("2026-12-08", "15:00")))

# un sujet jamais mis en ligne (refusé) n'est pas « déjà traité » : il peut être refait
publiee = {"type": "longue", "statut": "publiee", "video_id": "abc", "sujet": "Titanic", "titre": "Titanic"}
jetee = {**refusee, "video_id": "xyz", "sujet": "Musée d'Orsay", "titre": "Musée d'Orsay"}
ids = [h["video_id"] for h in doublons.traites([publiee, jetee])]
verifie("vidéo refusée jamais publiée : son sujet reste libre", ids == ["abc"], ids)
verifie("refusée mais déjà passée en ligne : sujet toujours pris",
        len(doublons.traites([{**jetee, "publication": "2026-12-08T16:30:00Z"}])) == 1)

print("OK" if not echecs else f"{len(echecs)} échec(s)")
sys.exit(1 if echecs else 0)
