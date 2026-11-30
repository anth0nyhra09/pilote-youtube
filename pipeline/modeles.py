"""Modèles par sujet (Anthony, 30/11) : la nature du sujet décide du modèle de la vidéo.

Un modèle fixe la structure de récit (vidéos longues), le ton de la voix, le style de miniature, l'accroche et
l'appel à l'abonnement. Objectifs : Shorts = abonnés ; vidéos longues = abonnés + heures regardées.
"""
from __future__ import annotations

import random
import unicodedata

# repli si le programmateur ne classe pas le sujet : mots-clés → modèle
_MOTS = {
    "mystere": ["mystere", "enigme", "disparu", "disparition", "inexplique", "secret", "affaire", "fantome", "maudit"],
    "catastrophe": ["catastrophe", "naufrage", "accident", "explosion", "incendie", "seisme", "crash", "tragedie",
                    "attentat", "attaque", "effondrement", "eruption"],
    "idee_recue": ["idee recue", "mythe", "legende", "faux", "vraiment", "croit", "verite"],
    "classement": ["top", "classement", "records", "les plus", "liste"],
    "hypothese": ["et si", "scenario", "futur", "hypothese"],
    "destin": ["destin", "exploit", "vie de", "histoire de", "heros", "inventeur"],
    "coulisses": ["coulisses", "comment", "construit", "construction", "chantier", "fabrique", "tour", "monument"],
    "actualite": ["actu", "aujourd", "anniversaire", "cette semaine"],
}
# format → modèle le plus probable (dernier repli)
_PAR_FORMAT = {"enquete_mystere": "mystere", "mystere": "mystere", "top_classement": "classement",
               "et_si_scenario": "hypothese", "et_si": "hypothese", "comment_ca_marche": "coulisses",
               "actu_decryptee": "actualite", "actu_expliquee": "actualite", "avant_apres": "coulisses",
               "recit_documentaire": "destin", "fait_choc": "idee_recue", "pov_immersif": "coulisses"}


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def tous(cfg: dict) -> list[dict]:
    return cfg.get("modeles_sujet") or []


def liste_texte(cfg: dict) -> str:
    """Pour le programmateur : la liste des modèles à choisir selon la nature du sujet."""
    return "\n".join(f"- {m['id']} : {m['nature']}" for m in tous(cfg))


def choisir(cfg: dict, sujet: dict) -> dict:
    """Le modèle du sujet : celui donné par le programmateur, sinon deviné (mots-clés, puis format)."""
    ms = {m["id"]: m for m in tous(cfg)}
    if not ms:
        return {"id": "libre"}
    mid = sujet.get("modele")
    if isinstance(mid, str) and mid in ms:  # audit 30/11 : une liste renvoyée par l'IA ne doit pas planter
        return ms[mid]
    texte = _plat(" ".join(str(sujet.get(k, "")) for k in ("sujet", "angle", "titre_provisoire", "titre_ecran", "theme")))
    scores = {k: sum(1 for mot in v if mot in texte) for k, v in _MOTS.items() if k in ms}
    meilleur = max(scores, key=scores.get) if scores else None
    if meilleur and scores[meilleur] > 0:
        return ms[meilleur]
    return ms.get(_PAR_FORMAT.get(sujet.get("format", "")), next(iter(ms.values())))


def structure(cfg: dict, modele: dict, recentes: list[str]) -> dict:
    """Structure adaptée au sujet, différente des 3 dernières si possible (variété exigée par YouTube)."""
    toutes = {s["id"]: s for s in (cfg.get("longue", {}).get("structures") or [])}
    if not toutes:
        return {"id": "libre", "description": "Structure libre la plus adaptée"}
    adaptees = [toutes[i] for i in modele.get("structures", []) if i in toutes]
    libres = [s for s in adaptees if s["id"] not in recentes]
    if libres:
        return libres[0] if len(libres) == 1 else random.choice(libres[:2])
    if adaptees:  # toutes les structures adaptées viennent de servir : on garde la plus adaptée (le sujet d'abord)
        return adaptees[0]
    autres = [s for s in toutes.values() if s["id"] not in recentes] or list(toutes.values())
    return random.choice(autres)


def consigne(modele: dict, longue: bool) -> str:
    """Bloc ajouté aux demandes des agents de la vidéo."""
    if modele.get("id") == "libre":
        return ""
    l = [f"\n\n# Modèle « {modele['id']} » (choisi d'après la nature du sujet)", f"- Ton : {modele.get('ton', '')}"]
    if longue:
        l += ["- Objectif de la vidéo : ABONNÉS + HEURES regardées → tenir le spectateur jusqu'au bout "
              "(ré-accroches entre chapitres, promesse tenue à la fin) et lui donner une raison de s'abonner.",
              f"- Appel à l'abonnement (une fois, naturel) : {modele.get('appel', '')}"]
    else:
        l += [f"- Accroche : {modele.get('accroche_short', '')}",
              "- Objectif du Short : gagner des ABONNÉS (ses vues ne comptent pas pour la monétisation) → donner "
              "envie de voir la suite de la série.",
              f"- Appel à l'abonnement (dernière phrase, naturel, jamais suppliant) : {modele.get('appel', '')}"]
    return "\n".join(l)
