"""Popularité d'un sujet, mesurée par le CODE (Anthony, 01/12 : « se baser sur les top recherches du moment »,
« un béret avec 750 recherches par mois, plus jamais »).

Sources gratuites, sans clé :
- lectures de l'article Wikipédia français du sujet sur 30 jours (API Wikimedia) = intérêt réel des Français ;
- articles Wikipédia fr les plus lus (hier et le mois dernier) = ce que les Français cherchent en ce moment ;
- suggestions de recherche YouTube (France) = le sujet est-il tapé dans la barre de recherche ?

Le veilleur reçoit les listes « les plus lus » comme signaux ; chaque idée reçoit un score ; les idées sous le seuil
(config.yaml → popularite) sont écartées et le veilleur est relancé avec la raison.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from urllib.parse import quote

import requests

from . import doublons
from .config import log as _log
from .config import mock_mode

UA = {"User-Agent": "PiloteYouTube/2.1 (https://github.com/anth0nyhra09/pilote-youtube; contact via GitHub issues)"}
WM = "https://wikimedia.org/api/rest_v1/metrics/pageviews"
_SESSION = requests.Session()
_CACHE: dict[str, object] = {}
_ETAT = {"hors_service": False}

# pages qui ne sont pas des sujets (accueil, pages techniques, listes, années, saisons de séries…)
_PAS_SUJET = re.compile(r"^(Wikipédia|Spécial|Special|Portail|Aide|Fichier|Catégorie|Modèle|Accueil|Main_Page|"
                        r"Liste_|Décès_en|Saison_|\d{4}$|\d{4}_en_)", re.I)

DEFAUT = {"actif": True, "seuil_vues_30j": 20000, "plancher_vues_30j": 8000, "suggestions_min": 8}


def conf(cfg: dict) -> dict:
    return {**DEFAUT, **(cfg.get("popularite") or {})}


def _get(url: str, **params):
    r = _SESSION.get(url, headers=UA, timeout=(4, 8), params=params or None)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------------------------- signaux du moment
def _top(chemin: str, n: int) -> list[str]:
    arts = (_get(f"{WM}/top/fr.wikipedia/all-access/{chemin}").get("items") or [{}])[0].get("articles") or []
    out = []
    for a in arts:
        t = a.get("article", "")
        if not t or _PAS_SUJET.match(t):
            continue
        out.append(f"{t.replace('_', ' ')} ({a.get('views', 0):,} lectures)".replace(",", " "))
        if len(out) >= n:
            break
    return out


def top_wikipedia_jour(n: int = 40) -> list[str]:
    """Articles Wikipédia fr les plus lus hier (ou avant-hier si la journée n'est pas encore publiée)."""
    for recul in (1, 2, 3):
        d = dt.date.today() - dt.timedelta(days=recul)
        try:
            return _top(f"{d:%Y/%m/%d}", n)
        except Exception:  # noqa: BLE001  (journée pas encore calculée)
            continue
    return []


def top_wikipedia_mois(n: int = 60) -> list[str]:
    """Articles Wikipédia fr les plus lus le mois dernier (intérêt durable, pas seulement l'actualité)."""
    d = dt.date.today().replace(day=1) - dt.timedelta(days=1)
    try:
        return _top(f"{d:%Y/%m}/all-days", n)
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------------------------------------- score d'une idée
def article(texte: str) -> str | None:
    """Titre exact de l'article Wikipédia fr du sujet ('' si aucun article fiable ; None si Wikipédia muet)."""
    if mock_mode() or _ETAT["hors_service"] or doublons._ETAT["hors_service"]:
        return None
    # audit 01/12 : un article « large » (Louis XIV, Paris, Révolution française) compte ici : il est très lu.
    # Seul le lien de sens (un mot en commun) est exigé.
    for q in doublons._requetes(texte):  # mêmes requêtes que l'anti-doublon (cache partagé)
        t = doublons._chercher(q)
        if t is None:
            return None
        if t and (doublons.mots(t) & doublons.mots(texte)):
            return t
    return ""


def vues_30j(titre: str) -> int | None:
    """Lectures (humains) de l'article sur les 30 derniers jours ; None si l'API ne répond pas."""
    cle = "v:" + titre
    if cle not in _CACHE:
        fin = dt.date.today() - dt.timedelta(days=1)
        debut = fin - dt.timedelta(days=29)
        try:
            d = _get(f"{WM}/per-article/fr.wikipedia/all-access/user/{quote(titre.replace(' ', '_'), safe='')}"
                     f"/daily/{debut:%Y%m%d}00/{fin:%Y%m%d}00")
            _CACHE[cle] = sum(int(i.get("views", 0)) for i in d.get("items") or [])
        except requests.HTTPError as e:
            _CACHE[cle] = 0 if e.response is not None and e.response.status_code == 404 else None
        except Exception:  # noqa: BLE001
            _ETAT["hors_service"] = True
            _CACHE[cle] = None
    return _CACHE[cle]  # type: ignore[return-value]


def suggestions(requete: str) -> int | None:
    """Nombre de suggestions de la barre de recherche YouTube (France) pour cette requête (0 à 10)."""
    cle = "s:" + requete
    if cle not in _CACHE:
        try:
            r = _SESSION.get("https://suggestqueries.google.com/complete/search", headers=UA, timeout=(4, 8),
                             params={"client": "firefox", "ds": "yt", "hl": "fr", "gl": "fr", "q": requete})
            r.raise_for_status()
            _CACHE[cle] = len(json.loads(r.text)[1])
        except Exception:  # noqa: BLE001
            _CACHE[cle] = None
    return _CACHE[cle]  # type: ignore[return-value]


def mesurer(idee: dict) -> dict:
    """{'article', 'vues_30j', 'suggestions_youtube'} ; valeurs None = source muette (on ne sait pas)."""
    texte = str(idee.get("sujet") or idee.get("titre") or "")
    if mock_mode():
        return {"article": "(simulation)", "vues_30j": 99999, "suggestions_youtube": 10}
    t = article(texte)
    v = vues_30j(t) if t else None  # audit 01/12 : sans article trouvé, on ne sait pas (≠ 0 lecture)
    q = re.sub(r"^(POV|Bande-annonce)\s*:\s*", "", texte, flags=re.I).strip()
    return {"article": t, "vues_30j": v, "suggestions_youtube": suggestions(q[:80]) if q else None}


def verdict(m: dict, c: dict) -> str:
    """'ok' (assez recherché), 'faible' (entre plancher et seuil), 'non' (trop peu), 'inconnu' (sources muettes)."""
    v, s = m.get("vues_30j"), m.get("suggestions_youtube")
    if v is None:
        if s is None:
            return "inconnu"
        return "ok" if s >= c["suggestions_min"] else "non"
    if v >= c["seuil_vues_30j"]:
        return "ok"
    return "faible" if v >= c["plancher_vues_30j"] else "non"


def filtrer(idees: list[dict], cfg: dict, log=_log) -> tuple[list[dict], list[dict]]:
    """Mesure chaque idée. Renvoie (retenues triées de la plus recherchée à la moins, écartées).
    Une idée « faible » est écartée mais gardée en réserve par l'appelant ; « inconnu » passe (on ne bloque jamais
    une vidéo parce qu'une source gratuite est en panne)."""
    c = conf(cfg)
    if not c["actif"]:
        return idees, []
    gardees, ecartees = [], []
    for i in idees:
        try:
            m = mesurer(i)
        except Exception as e:  # noqa: BLE001  (audit 01/12 : une mesure ratée ne bloque jamais une vidéo)
            log(f"  ! popularité non mesurée ({str(e)[:80]})")
            m = {"article": None, "vues_30j": None, "suggestions_youtube": None}
        i["popularite"] = {**m, "verdict": verdict(m, c)}
        tag = f"{m.get('vues_30j')} lectures Wikipédia/30 j, {m.get('suggestions_youtube')} suggestions YouTube"
        if i["popularite"]["verdict"] in ("ok", "inconnu"):
            gardees.append(i)
            log(f"  ✓ recherché : « {i.get('sujet')} » ({tag})")
        else:
            ecartees.append(i)
            log(f"  ✗ trop peu recherché : « {i.get('sujet')} » ({tag} ; seuil {c['seuil_vues_30j']})")
    gardees.sort(key=lambda x: -(x["popularite"].get("vues_30j") or 0))
    return gardees, ecartees


def secours(ecartees: list[dict]) -> dict | None:
    """Dernier recours après les relances : la plus recherchée des idées « faibles » (jamais une « non »)."""
    faibles = [i for i in ecartees if (i.get("popularite") or {}).get("verdict") == "faible"]
    return max(faibles, key=lambda x: x["popularite"].get("vues_30j") or 0) if faibles else None


def consigne(ecartees: list[dict], cfg: dict) -> str:
    c = conf(cfg)
    lignes = [f"- {i.get('sujet')} : {(i.get('popularite') or {}).get('vues_30j')} lectures/30 j" for i in ecartees]
    return (f"\n\n# REFUSÉ : TROP PEU RECHERCHÉ (mesuré par le code)\nUn sujet doit dépasser {c['seuil_vues_30j']} "
            "lectures de son article Wikipédia français sur 30 jours. Tes idées refusées :\n" + "\n".join(lignes[-12:])
            + "\nPars des listes « les plus lus » et « recherches Google du jour » des signaux : un sujet que des "
              "centaines de milliers de Français cherchent, puis le fait caché qu'ils ignorent.")


def assez_recherche(sujet: dict, cfg: dict) -> bool:
    """Pour un sujet réécrit par le programmateur : False seulement si la mesure dit clairement « non »/« faible »."""
    if not conf(cfg)["actif"]:
        return True
    try:
        m = mesurer(sujet)
    except Exception:  # noqa: BLE001
        return True
    sujet["popularite"] = {**m, "verdict": verdict(m, conf(cfg))}
    return sujet["popularite"]["verdict"] in ("ok", "inconnu")
