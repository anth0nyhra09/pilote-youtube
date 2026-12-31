"""08/12 (Anthony : « le code n'est pas assez bon ») : une image refusée par le contrôle final est remplacée par une
image déjà validée de la même vidéo, puis la vidéo est remontée et recontrôlée UNE fois, au lieu d'être jetée.
Aucun appel réseau ici."""
from __future__ import annotations

import re
from collections import Counter

_FAUTE = re.compile(r"(?:^|[\s(:])['«\"]\s*(.+?)\s*['»\"] au lieu de ['«\"]\s*(.+?)\s*['»\"](?=[\s.,;:)]|$)")


def _mots(t: str) -> str:
    return " " + " ".join(re.findall(r"\w+", t.lower())) + " "


def _absurde(probleme: str) -> bool:
    """« 'LE SECRET D'INCEPTION' au lieu de 'D'INCEPTION' » : le texte attendu est déjà écrit. Écarté seulement si la
    remarque ne dit rien d'autre."""
    m = _FAUTE.search(probleme)
    if not m or probleme[m.end():].strip(" .)") or re.search(r"\b(\w+) \1\b", _mots(m.group(1))):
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
    captures = qa.get("captures_fautives") or []
    for c in captures if isinstance(captures, list) else [captures]:
        if str(c).isdigit() and 1 <= int(c) <= len(temps):
            avant = [p for p in plans if p["debut"] <= temps[int(c) - 1]]
            if avant:
                out.add(avant[-1][cle])
    return out


def _remplacer(plans: list[dict], mauvaises: set, cle: str, champs: tuple[str, ...]) -> bool:
    saines = {p[cle]: p for p in plans if p[cle] not in mauvaises and not p.get("mouvement_force")}  # pas le Gardien
    if not mauvaises or not saines:
        return False
    reserve, k = list(saines.values()), 0
    essai = [dict(p) for p in plans]
    for i, p in enumerate(essai):
        if p[cle] not in mauvaises:
            continue
        voisines = {essai[j][cle] for j in (i - 1, i + 1) if 0 <= j < len(essai)}
        ordre = reserve[k % len(reserve):] + reserve[:k % len(reserve)]
        choix = next((s for s in ordre if s[cle] not in voisines), ordre[0])
        genre = p.get("est_video")
        p.update({c: choix.get(c) for c in champs})
        if "est_video" in champs and bool(genre) != bool(p["est_video"]):  # « fixe » n'existe que pour une vidéo
            p["mouvement"] = "fixe" if p["est_video"] else "lent_avant"
        k += 1
    # 31/12 (Short Velcro : la seule image saine recopiée sur les 12 plans, note 3 → 1/10) : une réparation qui met la
    # même image sur plus d'un tiers des plans est pire que le défaut ; on garde la vidéo telle quelle (retouche ensuite)
    avant, apres = (max(Counter(str(p[cle]) for p in x).values()) for x in (plans, essai))
    if apres > max(2, len(plans) // 3, avant):
        return False
    for p, neuf in zip(plans, essai):
        p.update(neuf)
    return True


def a_retoucher(qa: dict) -> bool:
    """Vidéo bloquée, ou capture signalée même si elle peut sortir : on remplace l'image."""
    return not qa.get("publier", True) or bool(qa.get("captures_fautives"))


def images_fautives(edl: dict, temps: list[float], qa: dict, fichiers: list) -> set[str]:
    """Fichiers affichés aux captures désignées (à relever AVANT la réparation)."""
    return {str(fichiers[i]) for i in _fautives(qa, temps, edl["plans"], "image")}


def reparer_short(edl: dict, temps: list[float], qa: dict) -> bool:
    return _remplacer(edl["plans"], _fautives(qa, temps, edl["plans"], "image"), "image", ("image",))


def reparer_long(plans: list[dict], temps: list[float], qa: dict) -> bool:
    return _remplacer(plans, _fautives(qa, temps, plans, "fichier"), "fichier", ("fichier", "est_video", "credit", "media"))
