"""Expert algorithme YouTube (Anthony, 30/11/2026 : « un agent expert en algorithme YouTube qui aide à faire les bons
choix, qui va très loin dans son analyse, décèle les moindres subtilités et aide tous les autres agents »).

Trois étages :
1. SIGNAUX, calculés par le CODE (0 requête Gemini) dans YouTube Analytics : ce que l'algorithme « voit » de chaque
   vidéo — vues ENGAGÉES (≠ vues publiques depuis le 24/08/2026), heures réelles, part de chaque surface (fil Shorts,
   Accueil, Suggestions, Recherche…), mots tapés dans la recherche, vidéos à côté desquelles YouTube nous suggère,
   abonnés / non-abonnés, partages, vitesse jour par jour (2e vague ?), public (âge, pays) et, si l'API Reporting est
   activée, impressions et taux de clic des miniatures. Plus des contrôles de code : dispersion de la ligne, titres
   trop semblables (politique « contenu répétitif »), heures surestimées par le calcul « vues × durée moyenne ».
2. SAVOIR (data/connaissances/algorithme.json) : principes officiels datés et sourcés, tenus à jour par Claude.
3. EXPERT (Gemini, 1 requête) : diagnostic, lecture vidéo par vidéo, consignes PAR AGENT, risques, expériences,
   demandes à Anthony. Ses consignes arrivent aux agents par identite.contexte_agents() : aucune requête de plus
   par vidéo.

Lancé au bilan du lundi (avant le Stratège, qui le lit) ou seul : python main.py algorithme (outil « algorithme »).
Règle commune : il ne bloque jamais une vidéo ; en panne, le bilan continue sans lui.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import statistics
from difflib import SequenceMatcher

import requests

from . import terrain
from .config import DATA, ids_ignores, log, mock_mode, prompt, sur_disque
from .statisticien import age_min_h

DOSSIER = DATA / "algorithme"
SAVOIR = DATA / "connaissances" / "algorithme.json"
SIGNAUX = DOSSIER / "signaux.json"
ANALYSE = DOSSIER / "analyse.json"
PORTEE = DOSSIER / "portee.json"
REPORTING = "https://youtubereporting.googleapis.com/v1"
RAPPORTS_PORTEE = ("channel_reach_basic_a1", "channel_reach_combined_a1")

# noms lisibles des surfaces (insightTrafficSourceType) — « SUBSCRIBER » = Accueil + fil Abonnements, PAS les abonnés
SURFACES = {"SHORTS": "fil Shorts", "SUBSCRIBER": "Accueil et fil Abonnements", "RELATED_VIDEO": "Suggestions",
            "YT_SEARCH": "Recherche YouTube", "YT_CHANNEL": "page de la chaîne", "PLAYLIST": "playlists",
            "YT_PLAYLIST_PAGE": "page de playlist", "EXT_URL": "sites externes (dont Google)",
            "NOTIFICATION": "notifications", "END_SCREEN": "écrans de fin", "NO_LINK_OTHER": "accès direct",
            "YT_OTHER_PAGE": "autres pages YouTube", "HASHTAGS": "pages de hashtags",
            "SHORTS_CONTENT_LINKS": "liens depuis un Short", "NO_LINK_EMBEDDED": "lecteur intégré",
            "VIDEO_REMIXES": "remix", "SOUND_PAGE": "pages de son"}
ALGO = ("SUBSCRIBER", "RELATED_VIDEO")  # surfaces où l'algorithme choisit pour le spectateur (vidéos longues)
# agents qui conçoivent les vidéos : chacun reçoit sa consigne de la semaine (Anthony, 07/12)
CONCEPTION = ("veilleur", "programmateur", "programmateur_satellite", "architecte", "redacteur", "scenariste",
              "directeur_voix", "directeur_artistique", "documentaliste", "monteur", "monteur_long", "miniaturiste",
              "community_manager", "community_manager_long")
# « controles » : points de vigilance donnés à tous les contrôles, qui ne peuvent que les renforcer
AGENTS = {*CONCEPTION, "controles", "tous"}
RENVOIS = {"relanceur": "community_manager_long", "programmateur_long": "programmateur", "veilleur_long": "veilleur",
           "redacteur_long": "redacteur", "directeur_voix_long": "directeur_voix",
           **{c: "controles" for c in terrain.CONTROLES}}
# une consigne hebdomadaire ne doit jamais rendre un contrôle plus indulgent
ASSOUPLIT = re.compile(r"\b(accept\w*|tol[ée]r\w*|ignor\w*|assoupli\w*|laisse\w* passer|indulgen\w*|moins (strict|exigeant|"
                       r"s[ée]v[èe]re)\w*|ne (pas |plus |jamais )?(bloqu|refus|rejet|signal)\w*)", re.I)


def _conf(cfg: dict) -> dict:
    return cfg.get("algorithme") or {}


def _lire(f, defaut):
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else defaut
    except Exception:  # noqa: BLE001
        return defaut


def _num(x) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def _pct(a: float, b: float) -> float | None:
    return round(100 * a / b, 1) if b else None


class Lecteur:
    """Requêtes YouTube Analytics protégées : une requête refusée (combinaison non permise, donnée absente) ne fait
    jamais échouer l'analyse ; on essaie la variante suivante, puis on note le manque."""

    def __init__(self, yt):
        self.yt = yt
        self.manques: list[str] = []

    def lignes(self, nom: str, variantes: list[dict]) -> list[dict]:
        for k, v in enumerate(variantes):
            try:
                return self.yt.analytics(v["debut"], v["fin"], v["metrics"], v.get("dimensions"),
                                         filters=v.get("filters"), sort=v.get("sort"), n=v.get("n")) or []
            except Exception as e:  # noqa: BLE001
                if k == len(variantes) - 1:
                    self.manques.append(f"{nom} : {str(e)[:120]}")
        return []


# ---------------------------------------------------------------------------------------------- 1. signaux
def _par_video(lec: Lecteur, ids: list[str], fin: str) -> dict[str, dict]:
    """Métriques de chaque vidéo depuis sa sortie : vues publiques ET engagées, heures réelles, interactions."""
    if not ids:
        return {}
    complet = "views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage," \
              "subscribersGained,subscribersLost,likes,comments,shares"
    base = {"debut": "2025-01-01", "fin": fin, "dimensions": "video", "filters": "video==" + ",".join(ids[:200]),
            "n": 200}
    rows = lec.lignes("métriques par vidéo", [{**base, "metrics": complet},
                                             {**base, "metrics": complet.replace("engagedViews,", "")}])
    return {r["video"]: r for r in rows if isinstance(r, dict) and r.get("video")}


def _sources(lec: Lecteur, vid: str, debut: str, fin: str) -> dict[str, dict]:
    rows = lec.lignes(f"sources de {vid}", [
        {"debut": debut, "fin": fin, "metrics": "views,engagedViews,estimatedMinutesWatched",
         "dimensions": "insightTrafficSourceType", "filters": f"video=={vid}"},
        {"debut": debut, "fin": fin, "metrics": "views,estimatedMinutesWatched",
         "dimensions": "insightTrafficSourceType", "filters": f"video=={vid}"}])
    return {r["insightTrafficSourceType"]: {"vues": int(_num(r.get("views"))),
                                            "engagees": int(_num(r.get("engagedViews"))) if "engagedViews" in r else None,
                                            "minutes": round(_num(r.get("estimatedMinutesWatched")))}
            for r in rows if r.get("insightTrafficSourceType")}


def _par_jour(lec: Lecteur, vid: str, debut: str, fin: str) -> list[tuple[str, int]]:
    rows = lec.lignes(f"vitesse de {vid}", [
        {"debut": debut, "fin": fin, "metrics": "engagedViews", "dimensions": "day", "filters": f"video=={vid}"},
        {"debut": debut, "fin": fin, "metrics": "views", "dimensions": "day", "filters": f"video=={vid}"}])
    return sorted((r["day"], int(_num(r.get("engagedViews", r.get("views"))))) for r in rows if r.get("day"))


def vitesse(jours: list[tuple[str, int]], aujourd: dt.date | None = None) -> dict:
    """Profil de diffusion : jour du pic, part des 3 derniers jours, 2e vague (l'algorithme relance la vidéo)."""
    if not jours:
        return {}
    aujourd = aujourd or dt.date.today()
    total = sum(v for _, v in jours) or 0
    if not total:
        return {"total": 0}
    pic_j, pic_v = max(jours, key=lambda x: x[1])
    d0 = dt.date.fromisoformat(jours[0][0])
    recents = sum(v for d, v in jours if (aujourd - dt.date.fromisoformat(d)).days <= 3)
    vague = False
    for k in range(3, len(jours)):  # un jour qui repasse au-dessus de la moitié du pic après un creux
        avant = min(v for _, v in jours[max(k - 3, 0):k])
        if jours[k][1] >= 0.5 * pic_v and avant < 0.25 * pic_v and jours[k][0] != pic_j:
            vague = True
            break
    return {"total": total, "jours_suivis": len(jours), "pic_le": pic_j,
            "pic_jour_n": (dt.date.fromisoformat(pic_j) - d0).days + 1, "pic_part_pct": _pct(pic_v, total),
            "part_3_derniers_jours_pct": _pct(recents, total), "deuxieme_vague": vague}


def _detail(lec: Lecteur, source: str, debut: str, fin: str, video: str | None = None) -> list[dict]:
    filtre = f"insightTrafficSourceType=={source}" + (f";video=={video}" if video else "")
    rows = lec.lignes(f"détail {source}" + (f" de {video}" if video else ""), [
        {"debut": debut, "fin": fin, "metrics": "views,estimatedMinutesWatched",
         "dimensions": "insightTrafficSourceDetail", "filters": filtre, "sort": "-views", "n": 25}])
    return [{"detail": str(r.get("insightTrafficSourceDetail")), "vues": int(_num(r.get("views"))),
             "minutes": round(_num(r.get("estimatedMinutesWatched")))}
            for r in rows if r.get("insightTrafficSourceDetail") not in (None, "")]


def _voisins(yt, details: list[dict], nos_ids: set[str]) -> list[dict]:
    """Vidéos à côté desquelles YouTube suggère les nôtres (source Suggestions) : le voisinage qu'il nous attribue."""
    ids = [d["detail"] for d in details if re.fullmatch(r"[\w-]{11}", d["detail"]) and d["detail"] not in nos_ids]
    if not ids:
        return []
    try:
        infos = {v["id"]: v for v in yt.details(ids[:25])}
    except Exception as e:  # noqa: BLE001
        log(f"  ! expert algorithme, voisins : {str(e)[:100]}")
        infos = {}
    out = []
    for d in details:
        v = infos.get(d["detail"])
        if v:
            out.append({"vues_apportees": d["vues"], "titre": v.get("titre"), "chaine": v.get("chaine"),
                        "chaine_id": v.get("chaine_id"), "duree_s": v.get("duree_s"), "vues": v.get("vues")})
    return out


def _ages(lignes: list[dict]) -> dict[str, float]:
    """Les 4 tranches d'âge les plus présentes (hommes et femmes additionnés)."""
    ages: dict[str, float] = {}
    for r in lignes:
        if r.get("ageGroup"):
            cle = r["ageGroup"].replace("age", "")
            ages[cle] = round(ages.get(cle, 0) + _num(r.get("viewerPercentage")), 1)
    return dict(sorted(ages.items(), key=lambda x: -x[1])[:4])


def _public(lec: Lecteur, debut: str, fin: str) -> dict:
    abo = lec.lignes("abonnés / non-abonnés", [{"debut": debut, "fin": fin, "metrics": "views,estimatedMinutesWatched",
                                               "dimensions": "subscribedStatus"}])
    age = lec.lignes("âge et genre", [{"debut": debut, "fin": fin, "metrics": "viewerPercentage",
                                       "dimensions": "ageGroup,gender"}])
    pays = lec.lignes("pays", [{"debut": debut, "fin": fin, "metrics": "views,estimatedMinutesWatched",
                                "dimensions": "country", "sort": "-views", "n": 6}])
    tot = sum(_num(r.get("views")) for r in abo) or 0
    # question d'Anthony (06/12) : âge du public des Shorts, des longues et des abonnés, séparément. Trop peu de vues :
    # YouTube ne renvoie rien, on n'écrit alors rien.
    par_public = {}
    for cle, filtre in (("ages_shorts_pct", "creatorContentType==SHORTS"),
                        ("ages_longues_pct", "creatorContentType==VIDEO_ON_DEMAND"),
                        ("ages_abonnes_pct", "subscribedStatus==SUBSCRIBED")):
        lignes = lec.lignes(f"âge ({filtre})", [{"debut": debut, "fin": fin, "metrics": "viewerPercentage",
                                                 "dimensions": "ageGroup,gender", "filters": filtre}])
        groupes = _ages(lignes)
        if groupes:
            par_public[cle] = groupes
    tot_p = sum(_num(r.get("views")) for r in pays) or 0
    return {**par_public,
            "non_abonnes_pct": _pct(sum(_num(r.get("views")) for r in abo if r.get("subscribedStatus") == "UNSUBSCRIBED"), tot),
            "ages_pct": _ages(age),
            "pays_pct": {r.get("country"): _pct(_num(r.get("views")), tot_p) for r in pays if r.get("country")}}


# ---------------------------------------------------------------------------------------------- portée (impressions, clic)
def _portee_simulee(ids: list[str]) -> dict:
    return {"etat": "simulation", "videos": {i: {"impressions": 1000 + 100 * k, "ctr_pct": 4.0 + k / 2,
                                                 "par_surface": {"SUBSCRIBER": {"impressions": 600, "ctr_pct": 3.5}}}
                                            for k, i in enumerate(ids[:3])}}


def lire_csv(texte: str) -> list[dict]:
    """Un rapport YouTube Reporting (CSV avec en-tête) → lignes."""
    return [dict(r) for r in csv.DictReader(io.StringIO(texte))]


def agreger_portee(lignes_par_rapport: list[tuple[str, list[dict]]]) -> dict[str, dict]:
    """Impressions et taux de clic par vidéo (et par surface si le rapport combiné est là). Un rapport plus récent
    (rattrapage YouTube) remplace l'ancien pour le même jour : on garde la dernière version de chaque (jour, vidéo, surface)."""
    vus: dict[tuple, tuple[float, float]] = {}
    for _cree, lignes in sorted(lignes_par_rapport, key=lambda x: x[0]):
        for r in lignes:
            vid = r.get("video_id")
            if not vid:
                continue
            imp = _num(r.get("video_thumbnail_impressions"))
            ctr = _num(r.get("video_thumbnail_impressions_ctr"))
            ctr = ctr * 100 if ctr <= 1 else ctr  # fraction (0,05) ou pourcentage (5) selon la version
            cle = (r.get("date"), vid, r.get("traffic_source_type", "TOUT"), r.get("traffic_source_detail", ""),
                   r.get("operating_system", ""), r.get("device_type", ""))
            vus[cle] = (imp, ctr)
    out: dict[str, dict] = {}
    for (date, vid, src, *_), (imp, ctr) in vus.items():
        v = out.setdefault(vid, {"impressions": 0.0, "_clics": 0.0, "par_surface": {}, "jours": set()})
        if src == "TOUT":
            v["impressions"] += imp
            v["_clics"] += imp * ctr / 100
            v["jours"].add(date)
        else:
            s = v["par_surface"].setdefault(src, {"impressions": 0.0, "_clics": 0.0})
            s["impressions"] += imp
            s["_clics"] += imp * ctr / 100
    for v in out.values():
        if not v["impressions"] and v["par_surface"]:  # seulement le rapport combiné : total = somme des surfaces
            v["impressions"] = sum(s["impressions"] for s in v["par_surface"].values())
            v["_clics"] = sum(s["_clics"] for s in v["par_surface"].values())
        v["ctr_pct"] = round(100 * v.pop("_clics") / v["impressions"], 2) if v["impressions"] else None
        v["impressions"] = int(v["impressions"])
        v["jours"] = len(v["jours"])
        for s in v["par_surface"].values():
            s["ctr_pct"] = round(100 * s.pop("_clics") / s["impressions"], 2) if s["impressions"] else None
            s["impressions"] = int(s["impressions"])
    return out


def portee(yt, ids: list[str]) -> dict:
    """Impressions et taux de clic des miniatures (API YouTube Reporting, rapports « Reach »). Crée les tâches de
    rapport au premier passage (YouTube fournit alors 30 jours d'historique sous ~48 h). Si l'API n'est pas activée
    dans le projet Google Cloud, renvoie etat="api_desactivee" : une demande à Anthony (1 clic, gratuit)."""
    if mock_mode():
        return _portee_simulee(ids)
    memo = _lire(PORTEE, {"taches": {}})
    try:
        h = yt._h()
        r = requests.get(f"{REPORTING}/jobs", headers=h, timeout=30)
        if r.status_code == 403 and re.search(r"SERVICE_DISABLED|accessNotConfigured|has not been used|is disabled",
                                              r.text):
            return {"etat": "api_desactivee", "detail": r.text[:200]}
        if r.status_code != 200:
            return {"etat": "erreur", "detail": f"HTTP {r.status_code} {r.text[:200]}"}
        taches = {j.get("reportTypeId"): j.get("id") for j in r.json().get("jobs") or []}
        crees = []
        for t in RAPPORTS_PORTEE:
            if t not in taches:
                c = requests.post(f"{REPORTING}/jobs", headers=h, timeout=30,
                                  json={"reportTypeId": t, "name": f"faits-caches-{t}"})
                if c.status_code == 200:
                    taches[t] = c.json().get("id")
                    crees.append(t)
                else:
                    log(f"  ! portée : création de la tâche {t} refusée (HTTP {c.status_code} {c.text[:120]})")
        memo["taches"] = {k: v for k, v in taches.items() if k in RAPPORTS_PORTEE and v}
        lots = []
        for t, job in memo["taches"].items():
            rep = requests.get(f"{REPORTING}/jobs/{job}/reports", headers=h, timeout=30).json().get("reports") or []
            for x in sorted(rep, key=lambda x: x.get("startTime", ""))[-45:]:  # 45 derniers jours au plus
                d = requests.get(x["downloadUrl"], headers={**h, "Accept-Encoding": "gzip"}, timeout=60)
                if d.status_code == 200:
                    lots.append((x.get("createTime", ""), lire_csv(d.text)))
        sur_disque(PORTEE).write_text(json.dumps(memo, ensure_ascii=False, indent=2), encoding="utf-8")
        if not lots:
            return {"etat": "en_attente", "taches_creees": crees,
                    "detail": "tâches de rapport prêtes ; YouTube livre les premiers fichiers sous ~48 h"}
        return {"etat": "ok", "rapports_lus": len(lots), "videos": agreger_portee(lots)}
    except Exception as e:  # noqa: BLE001
        return {"etat": "erreur", "detail": str(e)[:200]}


# ---------------------------------------------------------------------------------------------- 2. contrôles de code
def dispersion(histo: list[dict], n: int = 10) -> dict:
    """Combien de familles différentes dans les n dernières vidéos (Beaupré, 01/09/2026 : une chaîne neuve doit
    trouver UN public ; trop de familles différentes = l'algorithme ne sait pas à qui la proposer)."""
    ignores = ids_ignores(histo)  # exclus, refusés, ou pas encore sortis
    der = [h for h in histo if h.get("video_id") and h.get("type") in ("short", "longue")
           and h["video_id"] not in ignores][-n:]
    if not der:
        return {}
    return {"videos": len(der), "modeles": sorted({h.get("modele") for h in der if h.get("modele")}),
            "formats": sorted({h.get("format") for h in der if h.get("format")}),
            "series": sorted({h.get("serie") for h in der if h.get("serie")})}


def titres_semblables(titres: list[str], seuil: float = 0.62, exclure: set | None = None) -> list[dict]:
    """Paires de titres au même moule (politique « contenu générique ou répétitif ») : même squelette une fois les
    noms propres et les nombres retirés. `exclure` : paires voulues (frozenset de 2 titres), ex. la bande-annonce ou le
    satellite d'une longue, qui reprend volontairement son titre (exception d'Anthony, 30/11 ; audit 02/12 : la paire
    Titanic Short/longue avait été comptée comme « moule répétitif » grave)."""
    def squelette(t: str) -> str:
        t = re.sub(r"#\w+", "", t or "")
        t = re.sub(r"\b[A-ZÉÈÀÂÎÔÛ][\wéèêàâîôûç'-]+", "X", t)
        return re.sub(r"\d+", "N", t).lower().strip()

    sq = [(t, squelette(t)) for t in titres if t]
    out = []
    for i in range(len(sq)):
        for j in range(i + 1, len(sq)):
            if exclure and frozenset((sq[i][0], sq[j][0])) in exclure:
                continue
            r = SequenceMatcher(None, sq[i][1], sq[j][1]).ratio()
            if r >= seuil:
                out.append({"a": sq[i][0], "b": sq[j][0], "ressemblance": round(r, 2)})
    return sorted(out, key=lambda x: -x["ressemblance"])[:5]


def paires_voulues(titre_de: dict[str, str], meta: dict[str, dict]) -> set:
    """Paires {titre d'une bande-annonce ou d'un satellite, titre de sa longue} : titres proches par conception."""
    out = set()
    for vid, h in meta.items():
        cible = h.get("teaser_de") or h.get("satellite_de")
        if cible and vid in titre_de and cible in titre_de:
            out.add(frozenset((titre_de[vid], titre_de[cible])))
    return out


def diagnostics(videos: list[dict], public: dict, disp: dict, semblables: list[dict], portee_d: dict) -> list[str]:
    """Constats de code (indices, pas preuves) que l'Expert IA doit lire en premier."""
    d = []
    for v in videos:
        if (v.get("age_h") or 0) < age_min_h(v.get("type")):  # Shorts 24 h, longues 72 h (Anthony, 02/12)
            continue
        nom = f"« {str(v.get('titre'))[:50]} »"
        src = v.get("sources_pct") or {}
        if v["type"] == "short":
            if v.get("engagees_sur_vues_pct") is not None and v["engagees_sur_vues_pct"] < 50:
                d.append(f"Short {nom} : seulement {v['engagees_sur_vues_pct']} % des lectures deviennent des vues "
                         "engagées → accroche (1re seconde) à revoir.")
            if (v.get("pct_regarde") or 0) > 100:
                if (v.get("vues_engagees") or 0) >= 30:
                    d.append(f"Short {nom} : {v['pct_regarde']} % regardé (> 100 %) → revu en boucle, excellent signal.")
                else:  # bilan 06/12 : 1 471 % sur 4 vues engagées = quelques spectateurs qui rejouent, pas un signal
                    d.append(f"Short {nom} : {v['pct_regarde']} % regardé (> 100 %) mais seulement "
                             f"{v.get('vues_engagees') or 0} vues engagées → échantillon trop petit, rien à conclure.")
        else:
            algo = sum(src.get(s, 0) for s in ALGO)
            if src and algo < 20:
                d.append(f"Longue {nom} : seulement {algo} % des vues viennent de l'Accueil et des Suggestions → "
                         "l'algorithme la propose peu (titre/miniature/sujet, ou trop tôt).")
            if src and not src.get("SHORTS_CONTENT_LINKS") and not src.get("SHORTS"):
                d.append(f"Longue {nom} : 0 vue venue des Shorts → les passerelles Short → longue ne marchent pas.")
        vit = v.get("vitesse") or {}
        if vit.get("deuxieme_vague"):
            d.append(f"{nom} : 2e vague de diffusion → l'algorithme l'a relancée ; refaire ce sujet/angle.")
        elif (vit.get("part_3_derniers_jours_pct") or 0) >= 30 and (v.get("age_j") or 0) >= 7:
            d.append(f"{nom} : {vit['part_3_derniers_jours_pct']} % de ses vues sur les 3 derniers jours → encore poussée.")
    ecart = [v for v in videos if v.get("heures_reelles") is not None and v.get("heures_calcul_vues") is not None
             and v["heures_calcul_vues"] > 1.15 * max(v["heures_reelles"], 0.01) and v["heures_calcul_vues"] >= 0.2]
    if ecart:
        d.append(f"{len(ecart)} vidéo(s) où « vues × durée moyenne » surestime les heures de plus de 15 % (vues comptées "
                 "dès la 1re image depuis le 24/08/2026) : ne juger qu'avec les heures réelles (estimatedMinutesWatched).")
    if public.get("non_abonnes_pct") is not None:
        d.append(f"{public['non_abonnes_pct']} % des vues (28 j) viennent de NON-abonnés.")
    if disp and len(disp.get("modeles") or []) + len(disp.get("formats") or []) >= 8:
        d.append(f"Dispersion : {len(disp.get('modeles') or [])} modèles et {len(disp.get('formats') or [])} formats sur les "
                 f"{disp['videos']} dernières vidéos → risque que l'algorithme ne trouve pas UN public.")
    for s in semblables[:2]:
        d.append(f"Titres au même moule ({int(100 * s['ressemblance'])} %) : « {s['a'][:45]} » / « {s['b'][:45]} » → "
                 "risque « contenu répétitif ».")
    if portee_d.get("etat") == "api_desactivee":
        d.append("Impressions et taux de clic indisponibles : l'API « YouTube Reporting » n'est pas activée dans le "
                 "projet Google Cloud (demande à Anthony, 1 clic, gratuit).")
    return d


def signaux(cfg: dict, yt, videos: list[dict] | None, histo: list[dict]) -> dict:
    """Tout ce que l'algorithme « voit », chiffré par le code. Ne lève jamais d'exception."""
    c = _conf(cfg)
    auj = dt.date.today()
    fin = auj.isoformat()
    d28 = (auj - dt.timedelta(days=int(c.get("jours", 28)))).isoformat()
    lec = Lecteur(yt)
    ignores = ids_ignores(histo)
    if videos is None:
        try:
            from .bilan import videos_de_la_chaine

            videos = videos_de_la_chaine(yt, histo, yt.chaine().get("id"))
        except Exception as e:  # noqa: BLE001
            log(f"  ! expert algorithme : vidéos de la chaîne illisibles ({str(e)[:100]})")
            videos = []
    meta = {h.get("video_id"): h for h in histo if h.get("video_id")}
    videos = [v for v in videos if v.get("id") and v["id"] not in ignores][-int(c.get("videos_max", 20)):]
    ids = [v["id"] for v in videos]
    metr = _par_video(lec, ids, fin)
    out_v = []
    for v in videos:
        m = metr.get(v["id"], {})
        h = meta.get(v["id"], {})
        try:
            iso = str(v.get("publie_iso") or v.get("publie"))
            pub = dt.datetime.fromisoformat(iso[:19].replace("Z", "")).replace(tzinfo=dt.timezone.utc)
            if len(iso) <= 10:  # date seule : publication supposée en fin de journée (âge jamais surestimé)
                pub += dt.timedelta(hours=24)
            age_h = round(max((dt.datetime.now(dt.timezone.utc) - pub).total_seconds(), 0) / 3600, 1)
        except Exception:  # noqa: BLE001
            age_h = v.get("age_h")
        vues = _num(m.get("views")) or _num(v.get("vues"))
        eng = _num(m.get("engagedViews")) if "engagedViews" in m else None
        minutes = _num(m.get("estimatedMinutesWatched")) if m else None
        duree_moy = _num(m.get("averageViewDuration")) if m else _num(v.get("duree_moy_s"))
        abos = _num(m.get("subscribersGained")) - _num(m.get("subscribersLost")) if m else _num(v.get("abonnes_gagnes"))
        # vues ENGAGÉES seulement (audit 02/12) : sans elles (relevé absent ou 0), pas de chiffre « pour 1 000 »
        # plutôt qu'un chiffre sur les vues publiques étiqueté « engagées » (bases mélangées dans un même tableau)
        base = eng
        x = {"id": v["id"], "titre": v.get("titre"), "type": v.get("type") or ("short" if (v.get("duree_s") or 0) <= 180 else "longue"),
             "publie": str(v.get("publie"))[:10], "age_h": age_h, "age_j": round((age_h or 0) / 24, 1),
             "duree_s": v.get("duree_s"), "format": h.get("format") or v.get("format"),
             "modele": h.get("modele") or v.get("modele"), "serie": h.get("serie") or v.get("serie"),
             "structure": h.get("structure") or v.get("structure"),
             "vues_publiques": int(vues), "vues_engagees": int(eng) if eng is not None else None,
             "engagees_sur_vues_pct": _pct(eng, vues) if eng is not None else None,
             "heures_reelles": round(minutes / 60, 2) if minutes is not None else None,
             "heures_calcul_vues": round(vues * duree_moy / 3600, 2) if duree_moy else None,
             "duree_moy_s": round(duree_moy) if duree_moy else None,
             "pct_regarde": round(_num(m.get("averageViewPercentage")), 1) if m.get("averageViewPercentage") is not None else v.get("retention_pct"),
             "abonnes_nets": int(abos), "abonnes_1000_engagees": round(1000 * abos / base, 2) if base else None,
             "likes_1000": round(1000 * _num(m.get("likes")) / base, 1) if base and m else None,
             "commentaires_1000": round(1000 * _num(m.get("comments")) / base, 1) if base and m else None,
             "partages_1000": round(1000 * _num(m.get("shares")) / base, 1) if base and m else None}
        debut = x["publie"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x["publie"] or "") else d28
        src = _sources(lec, v["id"], debut, fin)
        tot = sum(s["vues"] for s in src.values()) or 0
        x["sources_pct"] = {k: _pct(s["vues"], tot) for k, s in sorted(src.items(), key=lambda s: -s[1]["vues"])} if tot else {}
        if x["type"] == "longue" and tot:
            x["minutes_par_surface"] = {k: s["minutes"] for k, s in src.items() if s["minutes"]}
            x["accueil_detail"] = _detail(lec, "SUBSCRIBER", debut, fin, v["id"])[:4]
        if len(out_v) >= len(videos) - int(c.get("vitesse_max", 12)):  # vitesse : les plus récentes seulement
            x["vitesse"] = vitesse(_par_jour(lec, v["id"], debut, fin), auj)
        out_v.append(x)
    recherche = _detail(lec, "YT_SEARCH", d28, fin)
    nos = set(ids)
    sugg = _detail(lec, "RELATED_VIDEO", d28, fin)
    pub = _public(lec, d28, fin)
    p = portee(yt, ids) if c.get("reporting", True) else {"etat": "desactive"}
    for x in out_v:
        pv = (p.get("videos") or {}).get(x["id"])
        if pv:
            x["impressions"] = pv.get("impressions")
            x["ctr_pct"] = pv.get("ctr_pct")
            x["ctr_par_surface"] = {k: s.get("ctr_pct") for k, s in (pv.get("par_surface") or {}).items()
                                    if s.get("impressions", 0) >= 50}
    disp = dispersion(histo, int(c.get("dispersion_n", 10)))
    sem = titres_semblables([x["titre"] for x in out_v if x["type"] == "longue"][-10:]
                            + [x["titre"] for x in out_v if x["type"] == "short"][-10:],
                            exclure=paires_voulues({x["id"]: x["titre"] for x in out_v}, meta))
    longues = [x for x in out_v if x["type"] == "longue" and (x.get("age_h") or 0) >= 72]
    return {"date": fin, "videos": out_v, "recherche_28j": recherche[:15],
            "voisins_suggestions_28j": _voisins(yt, sugg, nos)[:12], "public_28j": pub,
            "portee": {k: v for k, v in p.items() if k != "videos"}, "dispersion": disp, "titres_semblables": sem,
            "medianes_longues": {"heures_reelles": statistics.median([x["heures_reelles"] for x in longues
                                                                      if x.get("heures_reelles") is not None] or [0]),
                                 "videos": len(longues)},
            "diagnostics": diagnostics(out_v, pub, disp, sem, p), "manques": lec.manques[:12]}


# ---------------------------------------------------------------------------------------------- 3. expert IA
def savoir_texte() -> str:
    s = _lire(SAVOIR, {})
    lignes = [f"# Savoir de référence (mis à jour le {s.get('maj', '?')} ; {s.get('regle_de_lecture', '')})"]
    for p in s.get("principes") or []:
        lignes.append(f"- [{p.get('niveau')}|{p.get('domaine')}|{p.get('id')}] {p.get('principe')} → Pour nous : "
                      f"{p.get('consequence')}")
    if s.get("a_ne_jamais_faire"):
        lignes.append("\nÀ ne jamais proposer : " + " ; ".join(s["a_ne_jamais_faire"]))
    return "\n".join(lignes)


def _ligne(x: dict) -> str:
    l = (f"- [{x['type']}] « {x.get('titre')} » | {x.get('publie')} ({x.get('age_h')} h)"
         + (f" | MOINS DE {age_min_h(x.get('type')):g} H : ne prouve rien" if (x.get("age_h") or 0) < age_min_h(x.get("type")) else "")
         + f" | {x.get('duree_s')} s | modèle {x.get('modele') or '?'}, format {x.get('format') or '?'}, structure "
         f"{x.get('structure') or '-'}\n    vues publiques {x.get('vues_publiques')}, engagées {x.get('vues_engagees')}"
         f" ({x.get('engagees_sur_vues_pct')} %) | heures réelles {x.get('heures_reelles')} | durée moyenne "
         f"{x.get('duree_moy_s')} s ({x.get('pct_regarde')} %) | abonnés nets {x.get('abonnes_nets')} "
         f"({x.get('abonnes_1000_engagees')} / 1 000 vues engagées) | likes {x.get('likes_1000')}, commentaires "
         f"{x.get('commentaires_1000')}, partages {x.get('partages_1000')} pour 1 000")
    if x.get("sources_pct"):
        l += "\n    surfaces (% des vues) : " + ", ".join(f"{SURFACES.get(k, k)} {v}" for k, v in x["sources_pct"].items())
    if x.get("accueil_detail"):
        l += "\n    détail Accueil/Abonnements : " + ", ".join(f"{d['detail']} {d['vues']}" for d in x["accueil_detail"])
    if x.get("impressions") is not None:
        l += (f"\n    impressions {x['impressions']}, taux de clic {x.get('ctr_pct')} %"
              + (" ; par surface : " + ", ".join(f"{SURFACES.get(k, k)} {v} %" for k, v in x["ctr_par_surface"].items())
                 if x.get("ctr_par_surface") else ""))
    if x.get("vitesse"):
        vt = x["vitesse"]
        l += (f"\n    diffusion : pic le jour {vt.get('pic_jour_n')} ({vt.get('pic_part_pct')} % du total), "
              f"{vt.get('part_3_derniers_jours_pct')} % sur les 3 derniers jours"
              + (", 2e VAGUE" if vt.get("deuxieme_vague") else ""))
    return l


def texte_signaux(s: dict, stats_chaine: dict | None = None) -> str:
    t = [f"Relevé du {s['date']} (chiffres exacts, calculés par le code ; les 4 premiers Shorts de l'ancien modèle "
         "sont exclus).", "", "# Constats du code (indices à vérifier, pas des preuves)"]
    t += [f"- {d}" for d in s.get("diagnostics") or []] or ["- (aucun)"]
    if stats_chaine:
        t += ["", "# Chaîne", json.dumps(stats_chaine, ensure_ascii=False)[:1500]]
    t += ["", "# Vidéos (de la plus ancienne à la plus récente)"] + [_ligne(x) for x in s.get("videos") or []]
    t += ["", "# Termes tapés dans la recherche YouTube (28 j)"]
    t += [", ".join(f"« {r['detail']} » {r['vues']}" for r in s.get("recherche_28j") or []) or "(aucune donnée)"]
    t += ["", "# Vidéos à côté desquelles YouTube nous suggère (28 j) : notre voisinage"]
    t += [f"- {v['titre']} — {v['chaine']} ({v.get('vues')} vues ; nous a apporté {v['vues_apportees']} vues)"
          for v in s.get("voisins_suggestions_28j") or []] or ["(aucune donnée)"]
    t += ["", f"# Public (28 j) : {json.dumps(s.get('public_28j') or {}, ensure_ascii=False)}",
          f"# Portée (impressions/clic) : {json.dumps(s.get('portee') or {}, ensure_ascii=False)[:300]}",
          f"# Ligne éditoriale récente : {json.dumps(s.get('dispersion') or {}, ensure_ascii=False)}",
          f"# Titres au même moule : {json.dumps(s.get('titres_semblables') or [], ensure_ascii=False)[:600]}"]
    if s.get("manques"):
        t += ["", "# Données que l'API n'a pas données (ne rien en déduire)"] + [f"- {m}" for m in s["manques"]]
    return "\n".join(t)


def _nettoyer(r: dict) -> dict:
    from .identite import gel_sujets, regle_de_sujet

    gel = gel_sujets()  # cap des sujets figé (Anthony, 01/12) : aucune consigne ne change le CHOIX des sujets
    cons = []
    for x in r.get("consignes") or []:
        if not isinstance(x, dict) or not str(x.get("consigne") or "").strip():
            continue
        agent = str(x.get("agent") or "tous").strip().lower()
        agent = RENVOIS.get(agent, agent)
        x["agent"] = agent if agent in AGENTS else "tous"
        if gel and regle_de_sujet({"pour": x["agent"], "regle": x["consigne"]}):
            log(f"  ↪ consigne refusée (choix des sujets figé jusqu'au {gel.get('jusqu_au')}) : {str(x['consigne'])[:90]}")
            continue
        if x["agent"] == "controles" and ASSOUPLIT.search(str(x["consigne"])):
            log(f"  ↪ consigne refusée (elle assouplirait un contrôle) : {str(x['consigne'])[:90]}")
            continue
        x["type"] = x.get("type") if x.get("type") in ("short", "longue", "tous") else "tous"
        try:
            x["priorite"] = max(1, min(5, int(x.get("priorite") or 3)))
        except (TypeError, ValueError):
            x["priorite"] = 3
        cons.append(x)
    r["consignes"] = sorted(cons, key=lambda x: -x["priorite"])[:40]
    for k in ("risques", "experiences", "demandes_anthony", "videos", "subtilites", "lecture_surfaces", "mots_cles"):
        r[k] = [x for x in r.get(k) or [] if x][:12]
    return r


def filtrer_demandes(demandes: list, etat_portee: str | None) -> list:
    """Audit 02/12 : une fois l'API YouTube Reporting activée (portée en_attente, ok…), l'Expert ne redemande plus à
    Anthony de l'activer (la 2e analyse du soir le faisait encore, après son clic)."""
    if etat_portee == "api_desactivee":
        return demandes
    return [d for d in demandes if "reporting" not in str(d).lower()]


CLES_ANALYSE = ("diagnostic", "lecture_surfaces", "videos", "subtilites", "consignes_agents", "risques",
                "experiences", "mots_cles", "demandes_anthony")


def preparer(cfg: dict, yt, videos: list[dict] | None = None, histo: list[dict] | None = None,
             stats_chaine: dict | None = None) -> dict:
    """Signaux calculés par le CODE (0 requête) : écrit signaux.json, renvoie {"signaux", "texte"} pour le Stratège."""
    if histo is None:
        from .orchestre import charger_historique

        histo = charger_historique()
    s = signaux(cfg, yt, videos, histo)
    sur_disque(SIGNAUX).write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"  algorithme : {len(s['videos'])} vidéo(s) lue(s), {len(s['diagnostics'])} constat(s) de code, "
        f"portée : {s['portee'].get('etat')}" + (f", {len(s['manques'])} donnée(s) absente(s)" if s["manques"] else ""))
    ancienne = _lire(ANALYSE, {})
    texte = texte_signaux(s, stats_chaine)
    if ancienne.get("consignes"):
        texte += ("\n\n# Tes consignes aux agents de la dernière fois (garde celles qui tiennent, corrige les autres)\n"
                  + "\n".join(f"- [{c.get('agent')}] {c.get('consigne')}" for c in ancienne["consignes"][:10]))
    return {"signaux": s, "texte": texte}


def appliquer(r: dict, s: dict) -> dict:
    """Partie « algorithme » de la réponse du Stratège : nettoyée par le code, puis écrite dans analyse.json."""
    r = dict(r if isinstance(r, dict) else {})
    r["consignes"] = r.pop("consignes_agents", None) or []
    if not (r["consignes"] or r.get("diagnostic")):
        log("  ! algorithme : le Stratège n'a rien rendu, consignes de la dernière fois gardées")
        return {"signaux": s}
    r = _nettoyer(r)
    r["demandes_anthony"] = filtrer_demandes(r["demandes_anthony"], s["portee"].get("etat"))
    servis = {c["agent"] for c in r["consignes"]}
    r["sans_consigne"] = [a for a in CONCEPTION if a not in servis]  # à compléter par le bilan Claude
    r.update(date=s["date"], portee=s["portee"].get("etat"))
    if s["portee"].get("etat") == "api_desactivee" and not any("Reporting" in str(d) for d in r["demandes_anthony"]):
        r["demandes_anthony"].insert(0, {  # demande sûre, posée par le code (pas laissée au bon vouloir de l'IA)
            "demande": "Ouvrir https://console.cloud.google.com/apis/library/youtubereporting.googleapis.com?project="
                       "pilote-youtube-516212 avec le compte Google de la chaîne, puis « Activer » (gratuit)",
            "pourquoi": "débloque les impressions et le taux de clic des miniatures (titre/miniature ou contenu ?)",
            "temps": "1 min"})
    sur_disque(ANALYSE).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"  algorithme : {len(r['consignes'])} consigne(s) pour les agents, {len(r['risques'])} risque(s)")
    return {**r, "signaux": s}


def lancer(cfg: dict, gem, yt, videos: list[dict] | None = None, histo: list[dict] | None = None,
           stats_chaine: dict | None = None) -> dict:
    """Outil « algorithme » seul : signaux (code) + lecture du Stratège (1 requête), sans changer la stratégie."""
    if not _conf(cfg).get("actif", True):
        return {}
    p = preparer(cfg, yt, videos, histo, stats_chaine)
    try:
        r = gem.ask_json("stratege", prompt("stratege") + "\n\n" + savoir_texte(),
                         "Cette fois : lecture de l'algorithme SEULE (pas de stratégie à écrire).\n\n" + p["texte"],
                         temperature=0.3)
    except Exception as e:  # noqa: BLE001
        log(f"  ! stratège indisponible ({str(e)[:150]}) : consignes de la dernière fois gardées")
        return {"signaux": p["signaux"]}
    return appliquer(r, p["signaux"])


# ---------------------------------------------------------------------------------------------- pour les agents
def consignes_texte(pour: str = "tous", proches: set[str] | None = None, max_jours: int = 14) -> str:
    """Consignes de l'Expert destinées à CET agent (lues par identite.contexte_agents). Vide si l'analyse a plus de
    max_jours (périmée) ou n'existe pas. Ne lève jamais d'exception."""
    try:
        a = _lire(ANALYSE, {})
        if not a.get("consignes"):
            return ""
        if (dt.date.today() - dt.date.fromisoformat(str(a.get("date"))[:10])).days > max_jours:
            return ""
        proches = proches or {pour, "tous"}
        cs = [c for c in a["consignes"] if pour == "tous" or c.get("agent") in proches]
        if pour == "tous":  # « tous » : consignes générales d'abord, puis les plus prioritaires
            cs = sorted(cs, key=lambda c: (c.get("agent") != "tous", -int(c.get("priorite") or 3)))[:6]
        if not cs:
            return ""
        lignes = [f"Consignes du Stratège d'après l'algorithme YouTube (signaux réels du {a.get('date')}) :"]
        for c in cs[:6]:
            t = {"short": "[Shorts] ", "longue": "[vidéos longues] "}.get(c.get("type"), "")
            lignes.append(f"- {t}{c.get('consigne')}" + (f" (pourquoi : {c.get('pourquoi')})" if c.get("pourquoi") else ""))
        return "\n".join(lignes)[:1500]
    except Exception:  # noqa: BLE001
        return ""


def message(r: dict) -> list[str]:
    """Lignes du message Telegram (bilan du lundi ou outil seul)."""
    graves = [x for x in (r or {}).get("risques") or [] if isinstance(x, dict) and x.get("gravite") == "grave"]
    if not r or not (r.get("message") or r.get("demandes_anthony") or graves):
        return []
    lignes = ["", "🧠 Algorithme : " + str(r.get("message") or r.get("diagnostic") or "").strip()]
    for d in (r.get("demandes_anthony") or [])[:2]:
        if isinstance(d, dict) and d.get("demande"):
            lignes.append(f"🙋 À faire par toi ({d.get('temps', '?')}) : {d['demande']}")
    for x in graves[:2]:
        lignes.append(f"⚠️ {x.get('risque')} → {x.get('parade')}")
    return lignes
