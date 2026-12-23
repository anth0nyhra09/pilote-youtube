"""23/12 (Anthony : « changer notre réflexion en amont », « l'orientation de la chaîne n'est pas figée ») : un Short est poussé
par le FIL, pas trouvé par la recherche. Chaque idée du veilleur est notée sur 5 critères (0 à 2), le CODE fait le total,
écarte les idées tièdes et classe. Critères tirés des Shorts français qui explosent sur de petites chaînes (vidIQ, 23/12) et de
nos chiffres (Tour de Pise : 6 997 vues, 87 % regardés ; médiane des autres ≈ 1 100). Réglages : config.yaml → viralite."""
from __future__ import annotations

CRITERES = ("connu", "question", "reponse", "partage", "visuel")
DEFAUT = {"actif": True, "minimum": 7, "excellent": 9}


def conf(cfg: dict) -> dict:
    return {**DEFAUT, **(cfg.get("viralite") or {})}


def note(idee: dict) -> int | None:
    """Total sur 10, ou None si la grille manque ou est illisible (jamais un blocage pour un oubli de l'IA)."""
    g = idee.get("viralite")
    if not isinstance(g, dict):
        return None
    try:
        return sum(max(0, min(2, int(g[c]))) for c in CRITERES)
    except (KeyError, TypeError, ValueError):
        return None


def excellente(idee: dict, cfg: dict) -> bool:
    n = note(idee)
    return conf(cfg)["actif"] and n is not None and n >= conf(cfg)["excellent"]


def classer(idees: list[dict], cfg: dict, log=lambda *_: None) -> list[dict]:
    """Meilleures d'abord ; sous le minimum ou « connu » / « question » à 0 = écartée, sauf s'il ne resterait rien."""
    c = conf(cfg)
    if not c["actif"]:
        return idees

    def bonne(i: dict) -> bool:
        n = note(i)
        return n is None or (n >= c["minimum"] and int(i["viralite"]["connu"]) > 0 and int(i["viralite"]["question"]) > 0)

    for i in idees:
        log(f"  {'✓' if bonne(i) else '✗'} viralité {note(i)}/10 : « {i.get('sujet')} »")
    tri = sorted(idees, key=lambda i: -(note(i) if note(i) is not None else 0))
    return [i for i in tri if bonne(i)] or tri
