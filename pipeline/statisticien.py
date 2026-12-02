"""Statisticien : les chiffres exacts de la chaîne, calculés par le code (jamais par l'IA), puis interprétés.

- Par vidéo : âge, vues publiques par jour, % regardé, durée moyenne regardée, abonnés pour 1 000 vues ENGAGÉES,
  heures réellement regardées (estimatedMinutesWatched / 60, jamais « vues × durée moyenne » : surestimé depuis le
  24/08/2026, voir mesures()).
- Expériences (config.yaml → statistiques.experiences) : comparaison AVANT / APRÈS un changement (ex. durée des Shorts),
  en médianes, seulement sur des vidéos assez âgées : Shorts 24 h, longues 72 h (Anthony, 02/12 : « 72 h est trop long »
  pour les Shorts, qui se jouent dans les premières heures).
- Vidéos longues : courbe de rétention (où les spectateurs décrochent, à la seconde et au chapitre près),
  rétention à 30 s et à mi-vidéo, performance relative face aux vidéos de même durée, sources de trafic.
L'agent « statisticien » lit ce tableau et rend : verdicts des expériences, actions concrètes, règles prouvées.
Lancé dans le bilan du lundi, ou seul : python main.py statisticien (outil « statisticien »)."""
from __future__ import annotations

import datetime as dt
import functools
import json
import statistics

from .config import DATA, ids_ignores, log, prompt, sur_disque

SORTIE = DATA / "stats" / "analyse.json"
METRIQUES = {"vues_par_jour": "vues publiques/jour", "retention_pct": "% regardé", "duree_moy_s": "s regardées en moyenne",
             "abonnes_1000": "abonnés pour 1 000 vues", "duree_s": "durée de la vidéo (s)",
             "heures": "heures regardées (réelles)"}


def _lire(f, defaut):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return defaut


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


# --- Mesures corrigées le 02/12/2026 -----------------------------------------------------------------------
# Depuis le 24/08/2026, les vues PUBLIQUES (« vues ») comptent dès la 1re image ; durée moyenne, % regardé, abonnés
# gagnés et YPP sont mesurés sur les vues ENGAGÉES. Donc : « vues × durée moyenne » SURESTIME les heures, et
# « abonnés / vues publiques » SOUS-ESTIME la conversion. On utilise les minutes réellement regardées (YouTube) et
# les vues engagées. Une seule base pour TOUTES les vidéos d'un même tableau (jamais un mélange ancien / nouveau).
def base_engagee(videos: list[dict]) -> bool:
    """Vrai si toutes les vidéos qui ont un relevé Analytics donnent leurs vues engagées ; sinon on garde les vues
    publiques pour toutes (relevé ancien ou API qui refuse « engagedViews »)."""
    avec = [v for v in videos if v.get("abonnes_gagnes") is not None or v.get("duree_moy_s") is not None]
    return bool(avec) and all(v.get("vues_engagees") is not None for v in avec)


def heures_reelles(v: dict) -> float | None:
    """Heures réellement regardées (estimatedMinutesWatched / 60) ; None si YouTube ne les a pas données."""
    m = v.get("minutes_regardees")
    return round(float(m) / 60, 2) if m is not None else None


def abonnes_pour_1000(v: dict, engagees: bool) -> float | None:
    """Abonnés gagnés pour 1 000 vues (engagées si `engagees`, sinon publiques)."""
    abos = v.get("abonnes_gagnes")
    vues = v.get("vues_engagees") if engagees else v.get("vues")
    return round(1000 * abos / vues, 1) if abos is not None and vues else None


CLES_RELEVE = ("retention_pct", "duree_moy_s", "abonnes_gagnes", "abonnes_1000", "vues_engagees", "heures")


def sans_releve(v: dict) -> bool:
    """Vrai si YouTube Analytics n'a encore rien rendu pour cette vidéo (retard de 1 à 2 jours). Audit 02/12 : avec
    un seuil de 24 h pour les Shorts, un Short « assez âgé » mais sans chiffres Analytics valait 0 abonné et passait
    pour le moins bon Short, ou faisait compter l'expérience comme concluable : il n'est ni jugé ni compté."""
    return all(v.get(k) is None for k in CLES_RELEVE)


@functools.lru_cache(maxsize=1)
def _config_statistiques() -> dict:
    """config.yaml → statistiques, lu UNE fois par exécution (audit 02/12 : ~40 ms par lecture × 100 appels)."""
    try:
        from .config import load_config

        return (load_config() or {}).get("statistiques") or {}
    except Exception:  # noqa: BLE001
        return {}


def age_min_h(type_video: str | None, cfg: dict | None = None) -> float:
    """Âge minimal (heures) avant de juger une vidéo : Shorts 24 h (Anthony, 02/12 : « plutôt à 24 h »), longues 72 h
    (règle du 29/11, les longues montent plus lentement et le Relanceur attend 72 h)."""
    st = _config_statistiques() if cfg is None else ((cfg or {}).get("statistiques") or {})
    if str(type_video) == "short":
        return float(st.get("age_min_heures_short", 24))
    return float(st.get("age_min_heures", 72))


def mesures(videos: list[dict], aujourd: dt.date | None = None) -> list[dict]:
    """Indicateurs calculés pour chaque vidéo (dernier relevé de data/stats)."""
    aujourd = aujourd or dt.date.today()
    engagees = base_engagee(videos)
    out = []
    for v in videos:
        try:
            age_j = max((aujourd - dt.date.fromisoformat(v["publie"][:10])).days, 0)
        except Exception:  # noqa: BLE001
            continue
        vues = v.get("vues") or 0
        m = {"id": v.get("id"), "titre": (v.get("titre") or "")[:70], "type": v.get("type"), "publie": v["publie"][:10],
             "age_j": age_j, "format": v.get("format"), "style": v.get("style") or v.get("format"),
             "satellite_type": v.get("satellite_type"), "modele": v.get("modele"), "duree_s": v.get("duree_s"), "vues": vues,
             "vues_par_jour": round(vues / max(age_j, 1), 1)}
        # audit 30/11 : âge exact en heures (l'âge minimal par type ne doit jamais compter une vidéo plus jeune).
        # Sans heure de publication (anciens relevés : date seule), on suppose une publication en fin de journée :
        # l'âge est alors sous-estimé, jamais surestimé.
        try:
            iso = str(v.get("publie_iso") or "")
            if len(iso) > 10:
                pub = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
            else:
                pub = dt.datetime.fromisoformat(str(v["publie"])[:10]).replace(tzinfo=dt.timezone.utc) \
                    + dt.timedelta(hours=24)
            pub = pub if pub.tzinfo else pub.replace(tzinfo=dt.timezone.utc)
            m["age_h"] = round(max((dt.datetime.now(dt.timezone.utc) - pub).total_seconds(), 0) / 3600, 1)
            if len(iso) > 10:  # créneau de publication (heure de Paris) pour l'expérience « horaires »
                from zoneinfo import ZoneInfo

                loc = pub.astimezone(ZoneInfo("Europe/Paris"))
                m["creneau"] = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")[loc.weekday()] + f" {loc.hour}h"
        except Exception:  # noqa: BLE001
            m["age_h"] = max(age_j - 1, 0) * 24
        if v.get("retention_pct") is not None:
            m["retention_pct"] = v["retention_pct"]
        m["vues_publiques"] = vues
        if v.get("duree_s") is not None:  # classe de durée : compare les Shorts courts aux Shorts d'1 minute et plus
            m["duree_classe"] = "moins d'1 min" if v["duree_s"] < 60 else "1 min et plus"
        if v.get("vues_engagees") is not None:
            m["vues_engagees"] = v["vues_engagees"]
        if v.get("duree_moy_s") is not None:
            m["duree_moy_s"] = v["duree_moy_s"]
        h = heures_reelles(v)
        if h is not None:
            m["heures"] = h
        ab = abonnes_pour_1000(v, engagees)
        if ab is not None:
            m["abonnes_1000"] = ab
            m["abonnes_1000_base"] = "vues engagées" if engagees else "vues publiques"
        out.append(m)
    return out


def _mediane(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def experiences(cfg: dict, ms: list[dict]) -> list[dict]:
    st = cfg.get("statistiques") or {}
    n_min = st.get("min_videos_par_groupe", 3)
    out = []
    for e in st.get("experiences", []):
        age_min = age_min_h(e.get("type", "short"), cfg) / 24  # Shorts 24 h, longues 72 h
        mesure_analytics = any(k in CLES_RELEVE for k in e.get("metriques", list(METRIQUES)))
        groupe = [m for m in ms if m["type"] == e.get("type", "short")
                  and m.get("age_h", m["age_j"] * 24) >= age_min * 24
                  and not (mesure_analytics and sans_releve(m))]  # retard d'Analytics : ni jugée ni comptée
        avant = [m for m in groupe if m["publie"] < e["depuis"]]
        apres = [m for m in groupe if m["publie"] >= e["depuis"]]
        r = {"id": e["id"], "nom": e["nom"], "note": e.get("note", ""), "depuis": e["depuis"], "videos_avant": len(avant),
             "videos_apres": len(apres), "comparaison": {}}
        for k in e.get("metriques", list(METRIQUES)):
            r["comparaison"][k] = {"avant": _mediane([m.get(k) for m in avant]),
                                   "apres": _mediane([m.get(k) for m in apres])}
        r["concluable"] = len(avant) >= n_min and len(apres) >= n_min
        # audit 30/11 : sans groupe « avant » assez grand (shorts_1min : 1 seul Short ; modeles_longue : aucun),
        # l'expérience se juge sur le groupe « après » seul, dès `seuil_apres` vidéos (sinon jamais de verdict)
        seuil = e.get("seuil_apres")
        if not r["concluable"] and seuil and len(avant) < n_min:
            r["mode"] = "apres_seul"
            r["concluable"] = len(apres) >= int(seuil)
        if e.get("comparer") in ("modele", "creneau", "format", "style", "satellite_type", "duree_classe"):  # comparaison entre groupes (médianes)
            par = {}
            for m in apres:
                par.setdefault(m.get(e["comparer"]) or "?", []).append(m)
            r["par_modele"] = {k: {"videos": len(v), **{x: _mediane([m.get(x) for m in v])
                                                        for x in e.get("metriques", list(METRIQUES))}}
                               for k, v in par.items()}
            # audit 30/11 : une expérience qui compare des groupes se juge sur les groupes → il en faut au moins 2 de
            # n_min vidéos chacun (« ? » exclu ; bandes-annonces exclues d'une comparaison de styles), pas 6 au total
            if r["concluable"]:
                valides = {k: len(v) for k, v in par.items()
                           if k != "?" and not (e["comparer"] == "style" and k == "teaser")}
                if sum(1 for n in valides.values() if n >= n_min) < 2:
                    r["concluable"] = False
                    r["attente_groupes"] = (f"il faut au moins 2 groupes ({e['comparer']}) de {n_min} vidéos de plus "
                                            f"de {int(age_min * 24)} h chacun (aujourd'hui : "
                                            + (", ".join(f"{k} {n}" for k, n in valides.items()) or "aucun") + ")")
        if not r["concluable"]:
            r["attente"] = r.get("attente_groupes") or (f"il faut {seuil} vidéos « après » de plus de {int(age_min * 24)} h (après : {len(apres)})"
                            if r.get("mode") == "apres_seul" else
                            f"il faut {n_min} vidéos de plus de {int(age_min * 24)} h de chaque côté "
                            f"(avant : {len(avant)}, après : {len(apres)})")
        out.append(r)
    return out


def courbe(yt, v: dict, chapitres: list[dict]) -> dict:
    """Où les spectateurs d'une vidéo longue décrochent (YouTube Analytics, 100 points)."""
    duree = v.get("duree_s") or 0
    lignes = yt.analytics(v["publie"][:10], dt.date.today().isoformat(),
                          "audienceWatchRatio,relativeRetentionPerformance", "elapsedVideoTimeRatio",
                          filters=f"video=={v['id']}")
    pts = sorted((float(x["elapsedVideoTimeRatio"]), float(x["audienceWatchRatio"]),
                  float(x.get("relativeRetentionPerformance") or 0)) for x in lignes if "elapsedVideoTimeRatio" in x)
    if len(pts) < 10 or not duree:
        return {}

    def a(t: float) -> float:  # part des spectateurs encore là à t secondes
        return min(pts, key=lambda p: abs(p[0] * duree - t))[1]

    def chapitre(t: float) -> str:
        nom = ""
        for c in chapitres:
            if c.get("t", 0) <= t:
                nom = c.get("titre", "")
        return nom

    chutes = []
    for i in range(1, len(pts) - 1):  # pertes sur une fenêtre de 3 % de la vidéo, hors toute première seconde
        j = min(i + 3, len(pts) - 1)
        chutes.append((pts[i][1] - pts[j][1], pts[i][0] * duree))
    chutes.sort(reverse=True)
    pires, pris = [], []
    for perte, t in chutes:
        if perte > 0.01 and all(abs(t - x) > duree * 0.06 for x in pris):
            pris.append(t)
            pires.append({"a": _mmss(t), "perte_pct": round(100 * perte, 1), "chapitre": chapitre(t)})
        if len(pires) == 3:
            break
    rebonds = [{"a": _mmss(p[0] * duree), "chapitre": chapitre(p[0] * duree)}
               for k, p in enumerate(pts[1:], 1) if p[1] > pts[k - 1][1] + 0.03][:3]
    return {"restent_30s_pct": round(100 * a(30), 1), "restent_mi_video_pct": round(100 * a(duree / 2), 1),
            "restent_fin_pct": round(100 * pts[-1][1], 1),
            "perf_relative": round(statistics.mean(p[2] for p in pts), 2),
            "pires_decrochages": pires, "passages_revus": rebonds}


def sources(yt, v: dict) -> dict:
    lignes = yt.analytics(v["publie"][:10], dt.date.today().isoformat(), "views", "insightTrafficSourceType",
                          filters=f"video=={v['id']}")
    total = sum(float(x.get("views", 0)) for x in lignes) or 1
    return {x["insightTrafficSourceType"]: round(100 * float(x.get("views", 0)) / total)
            for x in sorted(lignes, key=lambda x: -float(x.get("views", 0)))[:5]}


def tableau(cfg: dict, yt=None, videos: list[dict] | None = None) -> dict:
    rel = _lire(DATA / "stats" / "dernier.json", {})
    if videos is not None:  # chiffres frais, relevés juste avant une production
        rel = {"date": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "videos": videos}
    ignores = ids_ignores()
    videos = [v for v in (rel.get("videos") or []) if v.get("id") not in ignores]  # ancien modèle exclu (30/11)
    ms = mesures(videos)
    histo = {h.get("video_id"): h for h in _lire(DATA / "historique.json", []) if h.get("video_id")}
    longues = []
    for v in [x for x in videos if x.get("type") == "longue"][-6:]:
        m = next((x for x in ms if x["id"] == v.get("id")), {})
        d = {**m}
        if yt is not None and m.get("age_j", 0) >= 2:  # YouTube met ~48 h à calculer la courbe
            for cle, fn in (("courbe", lambda: courbe(yt, v, histo.get(v["id"], {}).get("chapitres_debuts") or [])),
                            ("sources_pct", lambda: sources(yt, v))):
                try:
                    d[cle] = fn()
                except Exception as e:  # noqa: BLE001
                    log(f"  ! statisticien, {cle} de {v.get('id')} : {str(e)[:120]}")
        longues.append(d)
    return {"date": dt.date.today().isoformat(), "releve_du": rel.get("date"), "videos": ms,
            "base_abonnes_1000": "vues engagées" if base_engagee(videos) else "vues publiques",
            "experiences": experiences(cfg, ms), "longues": longues}


def _texte(t: dict) -> str:
    base = t.get("base_abonnes_1000") or "vues publiques"
    l = [f"Relevé du {t.get('releve_du')} (chiffres exacts, calculés par le code)",
         "Mesures : « vues publiques » comptent dès la 1re image (depuis le 24/08/2026) ; les « vues engagées », la "
         "durée moyenne, le % regardé et les abonnés gagnés sont mesurés sur les vues engagées. Heures = minutes "
         f"réellement regardées (YouTube). Abonnés pour 1 000 vues = calculés sur les {base}"
         + ("" if base == "vues engagées" else " (relevé sans vues engagées : base identique pour toutes les vidéos)")
         + ".", "", "# Vidéos"]
    for m in t["videos"][-25:]:
        eng = f" ({m['vues_engagees']} engagées)" if m.get("vues_engagees") is not None else ""
        l.append(f"- [{m['type']}] {m['publie']} ({m['age_j']} j)"
                 + (f" MOINS DE {age_min_h(m['type']):g} H, ne prouve rien" if m.get("age_h", 999) < age_min_h(m["type"]) else "")
                 + f" « {m['titre']} » {m.get('duree_s')} s | "
                 f"{m['vues']} vues publiques{eng}, {m['vues_par_jour']}/jour | {m.get('retention_pct', '?')} % regardé, "
                 f"{m.get('duree_moy_s', '?')} s en moyenne | {m.get('abonnes_1000', '?')} abonnés/1 000 vues | "
                 f"{m.get('heures', '?')} h regardées | format {m.get('format') or '?'}"
                 + (f" (style {m['style']})" if m.get("style") and m.get("style") != m.get("format") else "")
                 + (f" (satellite {m['satellite_type']})" if m.get("satellite_type") else "")
                 + f" | modèle {m.get('modele') or '?'}")
    l += ["", "# Expériences (médianes ; vidéos assez âgées : Shorts 24 h, longues 72 h)"]
    for e in t["experiences"]:
        l.append(f"- {e['nom']} (depuis le {e['depuis']}) : {e['videos_avant']} vidéos avant, "
                 f"{e['videos_apres']} après" + ("" if e["concluable"] else f" → PAS ENCORE CONCLUABLE : {e['attente']}"))
        if e.get("note"):
            l.append(f"    ({e['note']})")
        if e.get("mode") == "apres_seul":
            l.append("    (pas de groupe « avant » suffisant : juge le groupe « après » sur ses propres chiffres)")
        for k, c in e["comparaison"].items():
            l.append(f"    {METRIQUES.get(k, k)} : avant {c['avant']} → après {c['apres']}")
        for mod, v in (e.get("par_modele") or {}).items():
            l.append(f"    { {'creneau': 'créneau', 'format': 'format', 'style': 'style', 'satellite_type': 'satellite', 'duree_classe': 'durée'}.get(e.get('comparer'), 'modèle')} {mod} ({v.get('videos')} vidéos) : " + ", ".join(
                f"{METRIQUES.get(k, k)} {x}" for k, x in v.items() if k != "videos"))
    l += ["", "# Vidéos longues"]
    for d in t["longues"] or []:
        c = d.get("courbe") or {}
        l.append(f"- « {d.get('titre')} » ({d.get('age_j')} j) : {d.get('vues')} vues publiques, {d.get('heures', '?')} h "
                 f"regardées, {d.get('retention_pct', '?')} % regardé")
        if c:
            l.append(f"    encore là à 30 s : {c['restent_30s_pct']} % ; à mi-vidéo : {c['restent_mi_video_pct']} % ; "
                     f"à la fin : {c['restent_fin_pct']} % ; performance relative {c['perf_relative']} "
                     "(0,5 = comme les vidéos de même durée sur YouTube)")
            for p in c["pires_decrochages"]:
                l.append(f"    décrochage à {p['a']} (−{p['perte_pct']} points) chapitre « {p['chapitre']} »")
            for p in c["passages_revus"]:
                l.append(f"    passage revu à {p['a']} (chapitre « {p['chapitre']} »)")
        if d.get("sources_pct"):
            l.append(f"    sources des vues (%) : {d['sources_pct']}")
    if not t["longues"]:
        l.append("(aucune vidéo longue publiée pour l'instant)")
    return "\n".join(l)


def lancer(cfg: dict, gem, yt=None, videos: list[dict] | None = None, prochaine: str = "",
           regles: bool = True) -> dict:
    t = tableau(cfg, yt, videos)
    texte = _texte(t)
    if prochaine:
        texte += (f"\n\n# Prochaine production : {prochaine}\nDonne en priorité les actions utiles pour CETTE "
                  "vidéo (agents qui la fabriquent).")
    try:
        r = gem.ask_json("statisticien", prompt("statisticien"), texte, temperature=0.3)
    except Exception as e:  # noqa: BLE001
        log(f"  ! statisticien indisponible : {str(e)[:150]}")
        r = {}
    t["interpretation"] = r
    t["texte"] = texte
    # audit 30/11 n°2 : l'analyse d'avant production ne doit pas écraser celle du bilan du lundi
    sortie = SORTIE if regles else SORTIE.with_name("avant_production.json")
    sur_disque(sortie).write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
    if regles and r.get("regles"):  # le carnet n'est enrichi qu'au bilan du lundi
        from .identite import ajouter_lecons

        n = ajouter_lecons(r["regles"], "statisticien (chiffres du bilan)")
        log(f"  statisticien : {n} règle(s) ajoutée(s) au carnet")
    log(texte)
    return t


def avant_production(cfg: dict, gem, yt, histo: list[dict], type_video: str) -> dict:
    """Juste avant d'écrire une vidéo : chiffres relevés à l'instant sur YouTube (vidéos faites à la main comprises),
    puis lecture du statisticien. Ne bloque jamais la production."""
    videos = None
    if yt is not None:
        from .bilan import videos_de_la_chaine

        try:
            videos = videos_de_la_chaine(yt, histo, yt.chaine().get("id"))
        except Exception as e:  # noqa: BLE001
            log(f"  ! statisticien : relevé YouTube impossible ({str(e)[:100]}), dernier relevé utilisé")
    t = lancer(cfg, gem, yt, videos, "vidéo longue" if type_video == "longue" else "Short", regles=False)
    return t.get("interpretation") or {}


def message(t: dict) -> list[str]:
    r = t.get("interpretation") or {}
    lignes = []
    if r.get("message"):
        lignes += ["", "📈 " + r["message"]]
    for e in r.get("experiences") or []:
        if isinstance(e, dict) and e.get("verdict") in ("garder", "annuler"):
            lignes.append(f"• {e.get('id')} : {e['verdict'].upper()} — {e.get('pourquoi', '')}")
    return lignes
