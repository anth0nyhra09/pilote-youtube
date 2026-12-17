"""14/12 (Anthony : « applique ces réussites aux prochaines productions ») : un texte écrit, vérifié et contrôlé n'est
plus perdu quand la fabrication échoue ensuite (longue Peugeot 205 du 14/12 : texte vérifié, puis contrôle médias sans
quota ; chaque nouvel essai réécrivait et revérifiait tout avec les mêmes 20 requêtes par jour et par modèle).
L'essai suivant reprend le MÊME sujet et le MÊME texte. Oublié dès que la vidéo est envoyée à YouTube (un refus de
relecture ne réutilise donc jamais le texte refusé), après 6 reprises ou 3 jours."""
from __future__ import annotations

import datetime as dt
import json

from .config import DATA, log, mock_mode

DEFAUT = DATA / "reprise.json"
FICHIER = DEFAUT
JOURS, REPRISES = 3, 6  # 17/12 : 2 reprises jetaient un texte vérifié en une matinée


def _actif() -> bool:
    return FICHIER != DEFAUT or not mock_mode()  # une simulation n'écrit jamais dans data/


def _lire() -> dict:
    try:
        return json.loads(FICHIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _ecrire(d: dict) -> None:
    FICHIER.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def garder(type_video: str, sujet: dict, contenu: dict) -> None:
    if not _actif():
        return
    d = _lire()
    ancien = d.get(type_video) or {}
    reprises = ancien.get("reprises", 0) if (ancien.get("sujet") or {}).get("sujet") == sujet.get("sujet") else 0
    d[type_video] = {"date": dt.date.today().isoformat(), "reprises": reprises, "sujet": sujet, "contenu": contenu}
    _ecrire(d)


def _valable(type_video: str) -> dict | None:
    if not _actif():
        return None
    e = _lire().get(type_video)
    if not e or e.get("reprises", 0) >= REPRISES \
            or (dt.date.today() - dt.date.fromisoformat(e["date"])).days > JOURS:
        return None
    return e


def sujet(type_video: str, deja_faits: list[dict]) -> dict | None:
    """Sujet à reprendre avant d'en chercher un autre."""
    e = _valable(type_video)
    if not e or any(h.get("sujet") == e["sujet"].get("sujet") and h.get("type", "short") == type_video
                    for h in deja_faits):
        return None
    return dict(e["sujet"])


def contenu(type_video: str, nom: str) -> dict | None:
    """Texte déjà vérifié de ce sujet (compte une reprise)."""
    e = _valable(type_video)
    if not e or e["sujet"].get("sujet") != nom:
        return None
    d = _lire()
    d[type_video]["reprises"] = e.get("reprises", 0) + 1
    _ecrire(d)
    log(f"  ♻ texte déjà vérifié de « {nom} » repris (ni réécriture ni nouvelle vérification)")
    return e["contenu"]


def oublier(type_video: str) -> None:
    if _actif() and type_video in (d := _lire()):
        del d[type_video]
        _ecrire(d)
