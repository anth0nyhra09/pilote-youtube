"""Anti-doublon de sujets (Anthony, 30/11 : « corrige impérativement »).

Constat : le veilleur long avait reçu le Short « Tunnel sous la Manche » dans « Déjà traités » et l'a quand même
choisi. Une consigne à l'IA ne suffit pas : ce contrôle est fait par le CODE, pour les Shorts ET les vidéos longues,
toutes vidéos confondues (un sujet déjà traité en Short est interdit en longue, et inversement).

Seule exception voulue : le Short « bande-annonce » d'une longue (format teaser), qui ne passe pas par ici.
"""
from __future__ import annotations

import re
import unicodedata

# mots trop généraux pour distinguer deux sujets
GENERIQUES = set("""
avant apres pendant depuis entre contre comme quand dans sous sur vers chez sans pour avec leur leurs cette ces
histoire histoires secret secrets secrete cache caches cachee fait faits verite vraie vrai incroyable fou folle
mystere mysteres enfer defi epopee legende legendaire jamais toujours personne monde france francais francaise
premier premiere dernier derniere grand grande grands petit petite jour jours annee annees siecle siecles
seconde guerre mondiale moment minute minutes heure heures fin debut sujet video dossier gardien shorts short
pov immersif immersion revelation revele etait etre avoir fait faire font sont plus moins tres tout tous toute
comment pourquoi ceux celle celui quel quelle quels quelles vous votre tes ton nous notre elle elles
calvaire chaos drame tragedie catastrophe incroyable inconnue inconnu oublie oubliee oublies
""".split())


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def mots(texte: str) -> set[str]:
    """Mots qui caractérisent un sujet : noms propres, lieux, objets, années (4 chiffres)."""
    out = set()
    for m in re.findall(r"[a-z0-9]+", _plat(texte)):
        if m in GENERIQUES:
            continue
        if m.isdigit():
            if len(m) == 4:
                out.add(m)
            continue
        if len(m) >= 4:
            out.add(m[:-1] if m.endswith("s") and len(m) > 4 else m)
    return out


def _texte(x: dict) -> str:
    return " ".join(str(x.get(k) or "") for k in ("sujet", "titre", "titre_provisoire", "titre_ecran"))


def traites(histo: list[dict]) -> list[dict]:
    """Vidéos qui comptent comme « déjà traitées » : tout ce qui a été publié ou programmé (Shorts, longues, même
    les Shorts exclus des analyses). Pas les essais (rien n'est publié) ni les lignes d'outils."""
    return [h for h in histo
            if h.get("type") not in ("outil", "essai_longue", "essai") and h.get("video_id")
            and h.get("video_id") != "TEST_VIDEO_ID" and h.get("format") != "teaser" and _texte(h).strip()]


def doublon_de(idee: dict, histo: list[dict]) -> dict | None:
    """Vidéo déjà faite dont l'idée est un doublon, ou None.
    Doublon = au moins 2 mots caractéristiques en commun ET ≥ 40 % des mots du plus court des deux sujets,
    ou bien tous les mots du plus court se retrouvent dans l'autre (« Le Titanic » contre « Naufrage du Titanic »)
    (« Tunnel sous la Manche, jonction 1990 » contre « Traversée de la Manche avant/après le Tunnel, 1990 »)."""
    a = mots(_texte(idee))
    if not a:
        return None
    for h in traites(histo):
        b = mots(_texte(h))
        if not b:
            continue
        commun = a & b
        petit = min(len(a), len(b))
        if (len(commun) >= 2 and len(commun) / petit >= 0.4) or (commun and len(commun) == petit):
            return h
    return None


def filtrer(idees: list[dict], histo: list[dict], log=print) -> list[dict]:
    """Retire les idées qui reprennent un sujet déjà traité (en le disant dans le journal)."""
    gardees = []
    for i in idees:
        if not isinstance(i, dict):
            continue
        h = doublon_de(i, histo)
        if h:
            log(f"  ✗ doublon écarté : « {i.get('sujet')} » (déjà traité : « {h.get('sujet') or h.get('titre')} »)")
        else:
            gardees.append(i)
    return gardees


def liste_interdits(histo: list[dict]) -> str:
    return "\n".join(f"- {h.get('sujet') or h.get('titre')}" for h in traites(histo))
