"""15/12 (Anthony : « si Gemini n'a plus de quota, tu rattrapes toi les vidéos ; on ne jette plus de vidéos »).
Quand une vidéo échoue faute de quota Gemini, le pilote ne la jette pas : il dépose ici le sujet, le brouillon de texte
et la cause. La tâche programmée de Claude (14 h 47, 16 h 47) ou une session lit `data/a_rattraper.json`, écrit le
texte vérifié (`script_claude`, directive 23) et relance. Effacé dès que la vidéo est envoyée."""
from __future__ import annotations

import datetime as dt
import json

from .config import DATA, log, mock_mode

DEFAUT = DATA / "a_rattraper.json"
FICHIER = DEFAUT
MOTS_QUOTA = ("aucun modèle fort", "quota", "épuis")


def _actif() -> bool:
    return FICHIER != DEFAUT or not mock_mode()


def cause_quota(erreur: BaseException) -> bool:
    t = str(erreur).lower()
    return any(m in t for m in MOTS_QUOTA)


def _lire() -> dict:
    try:
        return json.loads(FICHIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def demander(type_video: str, sujet: dict, raison: str, brouillon: dict | None = None) -> None:
    if not _actif():
        return
    d = _lire()
    d[type_video] = {"date": dt.date.today().isoformat(), "sujet": sujet, "raison": str(raison)[:300],
                     "brouillon": (brouillon or {}).get("phrases") or []}
    FICHIER.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"  🆘 vidéo gardée pour le rattrapage de Claude : « {sujet.get('sujet')} » ({raison[:80]})")


def en_attente() -> dict:
    return _lire()


def effacer(type_video: str) -> None:
    if _actif() and type_video in (d := _lire()):
        d.pop(type_video)
        FICHIER.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
