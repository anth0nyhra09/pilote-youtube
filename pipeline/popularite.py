"""Popularité d'un sujet, mesurée par le CODE (Anthony, 01/12 : « se baser sur les top recherches du moment »,
« un béret avec 750 recherches par mois, plus jamais »).

Sources gratuites, sans clé :
- lectures de l'article Wikipédia français du sujet sur 30 jours (API Wikimedia) = intérêt réel des Français ;
- articles Wikipédia fr les plus lus (hier et le mois dernier) = ce que les Français cherchent en ce moment ;
- suggestions de recherche YouTube (France) = le sujet est-il tapé dans la barre de recherche ?
- demande YouTube (01/12, via l'accès YouTube du pilote) : vues médianes des 10 vidéos françaises les plus
  pertinentes sur le sujet = ce que ce sujet fait vraiment sur NOTRE terrain (101 unités de quota par mesure,
  plafonné par passage). JUGE PRIORITAIRE (Anthony 01/12) ; Wikipédia ne tranche que si YouTube est muet.

Le veilleur reçoit les listes « les plus lus » comme signaux ; chaque idée reçoit un score ; les idées sous le seuil
(config.yaml → popularite) sont écartées et le veilleur est relancé avec la raison.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from urllib.parse import quote

import requests

from . import doublons, viralite
from .config import ROOT
from .config import log as _log
from .config import mock_mode

UA = {"User-Agent": "PiloteYouTube/2.1 (https://github.com/anth0nyhra09/pilote-youtube; contact via GitHub issues)"}
WM = "https://wikimedia.org/api/rest_v1/metrics/pageviews"
_SESSION = requests.Session()
_CACHE: dict[str, object] = {}
_ETAT = {"hors_service": False, "recherches_yt": 0}

# pages qui ne sont pas des sujets (accueil, pages techniques, listes, années, saisons de séries…)
_PAS_SUJET = re.compile(r"^(Wikipédia|Spécial|Special|Portail|Aide|Fichier|Catégorie|Modèle|Accueil|Main_Page|"
                        r"Liste_|Décès_en|Saison_|\d{4}$|\d{4}_en_)", re.I)

DEFAUT = {"actif": True, "seuil_vues_30j": 5000, "plancher_vues_30j": 3000, "suggestions_min": 8,
          "seuil_youtube_mediane": 100000, "plancher_youtube_mediane": 30000, "youtube_max_recherches": 10,
          "seuil_youtube_3e": 1000000, "plancher_youtube_3e": 500000,
          "vidiq_ok": 10000, "vidiq_faible": 3000}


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
        if t and (doublons.mots(t) & doublons.mots(texte)) and not doublons._trop_court(t, texte):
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


def _mediane(xs: list[int]) -> int | None:
    xs = sorted(xs)
    if not xs:
        return None
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) // 2


def youtube_demande(yt, requete: str, c: dict | None = None) -> int | None:
    """Vues médianes des 10 vidéos françaises les plus pertinentes sur la requête (toutes dates).
    None = pas mesuré (pas d'accès, plafond du passage atteint, erreur). 101 unités de quota YouTube."""
    c = c or DEFAUT
    q = (requete or "").strip()[:80]
    if not q or yt is None:
        return None
    cle = "yt:" + q.lower()
    if cle in _CACHE:
        return _CACHE[cle]  # type: ignore[return-value]
    if mock_mode():
        return 500000
    if _ETAT["recherches_yt"] >= int(c.get("youtube_max_recherches", 8)):
        return None
    _ETAT["recherches_yt"] += 1
    try:
        items = yt._get("search", part="id", q=q, type="video", order="relevance", regionCode="FR",
                        relevanceLanguage="fr", maxResults=10).get("items", [])
        ids = [it["id"]["videoId"] for it in items if it.get("id", {}).get("videoId")]
        vues = sorted((d["vues"] for d in (yt.stats(ids) or {}).values()), reverse=True)
        med = _mediane(vues)
        _CACHE["haut:" + q.lower()] = vues[2] if len(vues) >= 3 else (vues[-1] if vues else None)
    except Exception:  # noqa: BLE001  (quota épuisé, réseau : on ne sait pas, on ne bloque pas)
        med = None
    _CACHE[cle] = med
    return med


def _requete(texte: str) -> str:
    return re.sub(r"^(POV|Bande-annonce)\s*:\s*", "", texte, flags=re.I).strip()


def _sans_accents(t: str) -> str:
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")


def vidiq_volume(texte: str) -> int | None:
    """Volume mensuel de recherche YouTube France (vidIQ) si Claude a analysé ce sujet AVANT production
    (data/vidiq_sujets.json, valable 4 jours). None = sujet non analysé."""
    try:
        d = json.loads((ROOT / "data" / "vidiq_sujets.json").read_text(encoding="utf-8"))
        if (dt.date.today() - dt.date.fromisoformat(d["date"])).days > 4:
            return None
        mots = {w for w in re.findall(r"\w{4,}", _sans_accents(texte))}
        for e in d.get("sujets", []):
            cle = {w for w in re.findall(r"\w{4,}", _sans_accents(e["sujet"]))}
            if cle and cle <= mots and e.get("volume_mensuel_fr") is not None:
                return int(e["volume_mensuel_fr"])
    except Exception:  # noqa: BLE001
        return None
    return None


def sujets_viraux() -> list[dict]:
    """23/12 (Anthony : « des sujets pouvant devenir viraux en priorité ») : réserve tenue par Claude, data/sujets_viraux.json."""
    try:
        sujets = json.loads((ROOT / "data" / "sujets_viraux.json").read_text(encoding="utf-8")).get("sujets") or []
    except Exception:  # noqa: BLE001
        return []
    # 24/12 (Short AZERTY pris sans faits : la question posée n'avait aucune réponse) : sans `faits` vérifiés, pas de réserve
    return [e for e in sujets if e.get("faits")]


def reserve_libre(histo: list[dict]) -> list[str]:
    """29/12 : sujets sourcés de la réserve virale pas encore traités. Vide = le veilleur invente ses sujets, avec des
    sources faibles (Shorts Caddie et Canette refusés le matin même) : à regarnir."""
    from . import doublons

    return [e["sujet"] for e in sujets_viraux() if not doublons.doublon_de({"sujet": e["sujet"]}, histo)]


def _fiche_reserve(texte: str) -> dict | None:
    """Entrée de la réserve virale dont le nom entier figure dans le texte (« Post-it » compris)."""
    def net(t: str) -> str:
        return " " + " ".join(re.findall(r"[a-z0-9]+", _sans_accents(str(t)).lower())) + " "
    return next((e for e in sujets_viraux() if net(e.get("sujet")).strip() and net(e.get("sujet")) in net(texte)), None)


def viral(texte: str) -> bool:
    """Le sujet est-il dans la réserve virale ?"""
    return _fiche_reserve(texte) is not None


def faits_reserve(texte: str) -> str:
    """23/12 (Papier bulle : article français trop maigre, le vérificateur a coupé l'histoire) : faits vérifiés par Claude
    sur 2 sources, donnés comme source au scénariste et au vérificateur."""
    faits = (_fiche_reserve(texte) or {}).get("faits") or []
    return "[Faits vérifiés sur 2 sources]\n" + "\n".join(f"- {f}" for f in faits) if faits else ""


def mesurer(idee: dict, yt=None, c: dict | None = None) -> dict:
    """{'article', 'vues_30j', 'suggestions_youtube', 'youtube_mediane'} ; None = source muette (on ne sait pas).
    La demande YouTube est toujours mesurée quand l'accès existe (juge prioritaire, plafond par passage)."""
    c = c or DEFAUT
    texte = str(idee.get("sujet") or idee.get("titre") or "")
    if mock_mode():
        return {"article": "(simulation)", "vues_30j": 99999, "suggestions_youtube": 10,
                "youtube_mediane": 500000 if yt is not None else None,
                "youtube_3e": 2000000 if yt is not None else None}
    vq = vidiq_volume(texte)
    t = article(texte)
    v = vues_30j(t) if t else None  # audit 01/12 : sans article trouvé, on ne sait pas (≠ 0 lecture)
    q = _requete(texte)
    m = {"article": t, "vues_30j": v, "suggestions_youtube": suggestions(q[:80]) if q else None,
         "youtube_mediane": None, "vidiq_volume": vq, "viral": viral(texte)}
    if yt is not None and q:  # Anthony 01/12 : YouTube est le juge prioritaire → toujours mesuré
        m["youtube_mediane"] = youtube_demande(yt, q, c)
        m["youtube_3e"] = _CACHE.get("haut:" + q[:80].strip().lower())  # 3e vidéo la plus vue (calibrage à venir)
    return m


def _verdict_wiki(m: dict, c: dict) -> str:
    v, s = m.get("vues_30j"), m.get("suggestions_youtube")
    if v is None:
        if s is None:
            return "inconnu"
        return "ok" if s >= c["suggestions_min"] else "non"
    if v >= c["seuil_vues_30j"]:
        return "ok"
    return "faible" if v >= c["plancher_vues_30j"] else "non"


def _verdict_yt(m: dict, c: dict) -> str:
    """Anthony, 01/12 : « on parle en millions ». Critère : la 3e vidéo française la plus vue sur le sujet
    (au moins 3 vidéos à 1 million = vraie demande, pas un seul coup de chance). Médiane en secours."""
    y3 = m.get("youtube_3e")
    if y3 is not None:
        if y3 >= c["seuil_youtube_3e"]:
            return "ok"
        return "faible" if y3 >= c["plancher_youtube_3e"] else "non"
    y = m.get("youtube_mediane")
    if y is None:
        return "inconnu"
    if y >= c["seuil_youtube_mediane"]:
        return "ok"
    return "faible" if y >= c["plancher_youtube_mediane"] else "non"


def verdict(m: dict, c: dict) -> str:
    """'ok' (assez recherché), 'faible' (entre plancher et seuil), 'non' (trop peu), 'inconnu' (sources muettes).
    Anthony, 01/12 : « c'est YouTube notre priorité ». YouTube juge d'abord ; Wikipédia sert de garde-fou, car le
    calibrage du 01/12 a montré que les vues des vidéos seules trompent (béret 118 000 vues médianes = tutos de mode,
    mais < 750 recherches/mois selon vidIQ ; tour Eiffel 44 000 vues médianes mais 47 000 recherches/mois en France) :
    - YouTube « ok » mais article Wikipédia très peu lu (« non ») → « faible » ;
    - YouTube « faible » mais Wikipédia « ok » (sujet que les Français lisent) → « ok » ; (calibrage 02/12 : la recherche YouTube ramène des vidéos hors sujet, ex. tour Eiffel « non », béret 35 M ; elle ne peut plus à elle seule refuser un sujet que les Français lisent beaucoup).
    Wikipédia tranche seul si YouTube est muet."""
    if m.get("viral"):  # un Short viral est poussé par le fil, pas trouvé par la recherche : le volume ne l'écarte pas
        return "ok"
    vq = m.get("vidiq_volume")  # analyse vidIQ faite avant production : la plus fiable, elle tranche
    if vq is not None:
        return "ok" if vq >= c["vidiq_ok"] else ("faible" if vq >= c["vidiq_faible"] else "non")
    y, w = _verdict_yt(m, c), _verdict_wiki(m, c)
    if y == "inconnu":
        return w
    if y == "ok" and w == "non" and m.get("vues_30j") is not None:
        return "faible"
    if y in ("faible", "non") and w == "ok" and m.get("vues_30j") is not None:  # calibrage 02/12 : recherche YouTube trop bruitée
        return "ok"
    if y == "faible" and w == "non" and m.get("vues_30j") is not None:
        return "non"
    return y


def score(m: dict, c: dict) -> float:
    """Pour trier (1,0 = pile au seuil) : YouTube d'abord ; Wikipédia seulement si YouTube n'a pas mesuré."""
    if m.get("youtube_3e") is not None:
        return m["youtube_3e"] / max(c["seuil_youtube_3e"], 1)
    if m.get("youtube_mediane") is not None:
        return m["youtube_mediane"] / max(c["seuil_youtube_mediane"], 1)
    return (m.get("vues_30j") or 0) / max(c["seuil_vues_30j"], 1)


def filtrer(idees: list[dict], cfg: dict, log=_log, yt=None) -> tuple[list[dict], list[dict]]:
    """Mesure chaque idée. Renvoie (retenues triées de la plus recherchée à la moins, écartées).
    Une idée « faible » est écartée mais gardée en réserve par l'appelant ; « inconnu » passe (on ne bloque jamais
    une vidéo parce qu'une source gratuite est en panne)."""
    c = conf(cfg)
    if not c["actif"]:
        return idees, []
    gardees, ecartees = [], []
    for i in idees:
        try:
            m = mesurer(i, yt, c)
        except Exception as e:  # noqa: BLE001  (audit 01/12 : une mesure ratée ne bloque jamais une vidéo)
            log(f"  ! popularité non mesurée ({str(e)[:80]})")
            m = {"article": None, "vues_30j": None, "suggestions_youtube": None, "youtube_mediane": None}
        i["popularite"] = {**m, "verdict": verdict(m, c), "score": round(score(m, c), 2)}
        tag = (f"{m.get('vues_30j')} lectures Wikipédia/30 j, {m.get('suggestions_youtube')} suggestions YouTube, "
               f"3e vidéo YouTube {m.get('youtube_3e')} vues")
        if i["popularite"]["verdict"] in ("ok", "inconnu") or (
                i["popularite"]["verdict"] == "faible" and viralite.excellente(i, cfg)):  # 23/12 : le fil, pas la recherche
            gardees.append(i)
            log(f"  ✓ recherché : « {i.get('sujet')} » ({tag})")
        else:
            ecartees.append(i)
            log(f"  ✗ trop peu recherché : « {i.get('sujet')} » ({tag} ; seuils {c['seuil_vues_30j']} lectures "
                f"ou 3e vidéo YouTube à {c['seuil_youtube_3e']} vues)")
    gardees.sort(key=lambda x: (not x["popularite"].get("viral"), -(x["popularite"].get("score") or 0)))
    return gardees, ecartees


def secours(ecartees: list[dict]) -> dict | None:
    """Dernier recours après les relances : la plus recherchée des idées « faibles » (jamais une « non »)."""
    faibles = [i for i in ecartees if (i.get("popularite") or {}).get("verdict") == "faible"]
    return max(faibles, key=lambda x: x["popularite"].get("score") or 0) if faibles else None


def consigne(ecartees: list[dict], cfg: dict) -> str:
    c = conf(cfg)
    lignes = [f"- {i.get('sujet')} : {(i.get('popularite') or {}).get('vues_30j')} lectures Wikipédia/30 j, "
              f"3e vidéo YouTube la plus vue {(i.get('popularite') or {}).get('youtube_3e')} vues" for i in ecartees]
    return (f"\n\n# REFUSÉ : TROP PEU RECHERCHÉ (mesuré par le code)\nUn sujet doit dépasser {c['seuil_vues_30j']} "
            f"lectures de son article Wikipédia français sur 30 jours ; SURTOUT, au moins 3 vidéos françaises sur ce sujet doivent "
            f"dépasser {c['seuil_youtube_3e']:,} vues (on parle en MILLIONS) : c'est YouTube qui juge en priorité. Tes idées refusées :\n" + "\n".join(lignes[-12:])
            + "\nPars des listes « les plus lus » et « recherches Google du jour » des signaux : un sujet que des "
              "centaines de milliers de Français cherchent, puis le fait caché qu'ils ignorent.")


def assez_recherche(sujet: dict, cfg: dict, yt=None) -> bool:
    """Pour un sujet réécrit par le programmateur : False seulement si la mesure dit clairement « non »/« faible »."""
    if not conf(cfg)["actif"]:
        return True
    try:
        m = mesurer(sujet, yt, conf(cfg))
    except Exception:  # noqa: BLE001
        return True
    sujet["popularite"] = {**m, "verdict": verdict(m, conf(cfg)), "score": round(score(m, conf(cfg)), 2)}
    return sujet["popularite"]["verdict"] in ("ok", "inconnu")
