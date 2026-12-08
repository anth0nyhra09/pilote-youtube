"""08/12 (Anthony : « le code n'est pas assez bon ») : une image refusée par le contrôle final est remplacée par une
image déjà validée de la même vidéo, puis la vidéo est remontée et recontrôlée UNE fois, au lieu d'être jetée.
Aucun appel réseau ici."""
from __future__ import annotations

import re

_FAUTE = re.compile(r"(?:^|[\s(:])['«\"]\s*(.+?)\s*['»\"] au lieu de ['«\"]\s*(.+?)\s*['»\"](?=[\s.,;:)]|$)")


def _mots(t: str) -> str:
    return " " + " ".join(re.findall(r"\w+", t.lower())) + " "


def _absurde(probleme: str) -> bool:
    """« 'LE SECRET D'INCEPTION' au lieu de 'D'INCEPTION' » : le texte attendu est déjà écrit. Écarté seulement si la
    remarque ne dit rien d'autre."""
    m = _FAUTE.search(probleme)
    if not m or probleme[m.end():].strip(" .)"):
        return False
    return _mots(m.group(2)) in _mots(m.group(1))


def nettoyer(qa: dict) -> dict:
    problemes = [str(p) for p in qa.get("problemes") or []]
    gardes = [p for p in problemes if not _absurde(p)]
    if problemes and not gardes:
        qa = {**qa, "publier": True, "ecartes": problemes}
    return {**qa, "problemes": gardes}


def _fautives(qa: dict, temps: list[float], plans: list[dict], cle: str) -> set:
    """Images affichées aux captures désignées (numérotées à partir de 1)."""
    out = set()
    for c in qa.get("captures_fautives") or []:
        if str(c).isdigit() and 1 <= int(c) <= len(temps):
            avant = [p for p in plans if p["debut"] <= temps[int(c) - 1]]
            if avant:
                out.add(avant[-1][cle])
    return out


def _remplacer(plans: list[dict], mauvaises: set, cle: str, champs: tuple[str, ...]) -> bool:
    saines = {p[cle]: p for p in plans if p[cle] not in mauvaises}
    if not mauvaises or not saines:
        return False
    reserve, k = list(saines.values()), 0
    for i, p in enumerate(plans):
        if p[cle] not in mauvaises:
            continue
        voisines = {plans[j][cle] for j in (i - 1, i + 1) if 0 <= j < len(plans)}
        ordre = reserve[k % len(reserve):] + reserve[:k % len(reserve)]
        choix = next((s for s in ordre if s[cle] not in voisines), ordre[0])
        p.update({c: choix[c] for c in champs if c in choix})
        k += 1
    return True


def reparer_short(edl: dict, temps: list[float], qa: dict) -> bool:
    return _remplacer(edl["plans"], _fautives(qa, temps, edl["plans"], "image"), "image", ("image",))


def reparer_long(plans: list[dict], temps: list[float], qa: dict) -> bool:
    return _remplacer(plans, _fautives(qa, temps, plans, "fichier"), "fichier", ("fichier", "est_video"))
