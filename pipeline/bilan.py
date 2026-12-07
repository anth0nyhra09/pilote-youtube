"""Bilan de la semaine (chaque lundi) : statistiques de la chaîne, progression vers la monétisation, ce qui marche
chez les concurrents, puis nouvelle stratégie pour tous les agents (data/strategie.json) et message Telegram."""
from __future__ import annotations

import datetime as dt
import json
import traceback

from . import terrain
from .config import DATA, Compteur, ids_ignores, log, mock_mode, prompt, sur_disque
from .gemini import Gemini
from .orchestre import charger_historique, notifier
from .statisticien import abonnes_pour_1000, age_min_h, base_engagee, heures_reelles, sans_releve
from .youtube import YouTube

STATS = DATA / "stats"
from .identite import SAVOIR, STRATEGIE, _lire, ajouter_lecons, connaissances_texte, gel_sujets, lecons_texte  # noqa: E402,F401


def _somme(lignes: list[dict], cle: str) -> float:
    return sum(float(x.get(cle) or 0) for x in lignes)


def _par_type(lignes: list[dict]) -> dict:
    """Sépare Shorts et vidéos longues (dimension creatorContentType)."""
    out = {"shorts": {}, "longues": {}, "autres": {}}
    for x in lignes:
        t = str(x.get("creatorContentType", "")).lower()
        k = "shorts" if "short" in t else "longues" if "demand" in t else "autres"
        for m, v in x.items():
            if m != "creatorContentType":
                out[k][m] = out[k].get(m, 0) + float(v or 0)
    return out


def chiffres_chaine(yt: YouTube, cfg: dict) -> dict:
    auj = dt.date.today()
    fin = auj.isoformat()
    d7, d28, d90, d365 = (auj - dt.timedelta(days=n) for n in (7, 28, 90, 365))
    r: dict = {"date": fin, "chaine": yt.chaine()}
    m = "views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost"

    def essai(nom, fn):
        try:
            r[nom] = fn()
        except Exception as e:  # noqa: BLE001
            r[nom] = {"erreur": str(e)[:200]}
            log(f"  ! {nom} : {str(e)[:150]}")

    essai("semaine", lambda: _par_type(yt.analytics(d7.isoformat(), fin, m, "creatorContentType")))
    essai("28_jours", lambda: _par_type(yt.analytics(d28.isoformat(), fin, m, "creatorContentType")))
    essai("365_jours", lambda: _par_type(yt.analytics(d365.isoformat(), fin, "views,estimatedMinutesWatched",
                                                       "creatorContentType")))
    # 02/12 : le seuil « vues Shorts » du YPP se compte en vues ENGAGÉES (repli sur les vues publiques si l'API refuse)
    def _90j() -> dict:
        try:
            return _par_type(yt.analytics(d90.isoformat(), fin, "views,engagedViews", "creatorContentType"))
        except Exception as e:  # noqa: BLE001
            log(f"  (vues engagées 90 j indisponibles, vues publiques : {str(e)[:100]})")
            return _par_type(yt.analytics(d90.isoformat(), fin, "views", "creatorContentType"))

    essai("90_jours", _90j)
    essai("sources_trafic_28j", lambda: {x["insightTrafficSourceType"]: int(x["views"]) for x in yt.analytics(
        d28.isoformat(), fin, "views", "insightTrafficSourceType", sort="-views")})
    ignores = ids_ignores()
    essai("top_videos_28j", lambda: [x for x in yt.analytics(
        d28.isoformat(), fin, "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
        "video", sort="-views", n=25) if not (isinstance(x, dict) and x.get("video") in ignores)])
    # progression vers la monétisation
    o = cfg["objectif"]
    seuil_h = o["heures_longues_2027"] if fin >= o["date_2027"] else o["heures_longues"]
    try:
        heures = r["365_jours"]["longues"].get("estimatedMinutesWatched", 0) / 60
    except Exception:  # noqa: BLE001
        heures = 0.0
    try:
        s90 = r["90_jours"]["shorts"]
        vues_shorts_pub = s90.get("views", 0)
        engagees_90 = "engagedViews" in s90
        vues_shorts = s90["engagedViews"] if engagees_90 else vues_shorts_pub
    except Exception:  # noqa: BLE001
        vues_shorts = vues_shorts_pub = 0
        engagees_90 = False
    abonnes = int(r["chaine"].get("abonnes") or 0)
    r["monetisation"] = {
        "abonnes": abonnes, "abonnes_objectif": o["abonnes"], "abonnes_pct": round(100 * abonnes / o["abonnes"], 1),
        "heures_longues_365j": round(heures, 1), "heures_objectif": seuil_h,
        "heures_pct": round(100 * heures / seuil_h, 2),
        "heures_objectif_apres_2027": o["heures_longues_2027"],
        "vues_shorts_90j": int(vues_shorts), "vues_shorts_objectif": o["vues_shorts_90j"],
        "vues_shorts_90j_base": "engagées" if engagees_90 else "publiques",
        "vues_shorts_90j_publiques": int(vues_shorts_pub),
        "abonnes_palier1": o.get("abonnes_palier1", 500), "heures_palier1": o.get("heures_palier1", 3000)}
    return r


def videos_de_la_chaine(yt: YouTube, histo: list[dict], chaine_id: str | None) -> list[dict]:
    """Toutes les vidéos de la chaîne (y compris celles mises en ligne à la main) avec vues et rétention."""
    if chaine_id and not mock_mode():
        videos = yt.dernieres_videos(chaine_id, 50)
    else:
        ids = [h["video_id"] for h in histo if h.get("video_id") and h["video_id"] != "TEST_VIDEO_ID"]
        videos = yt.details(ids[-50:]) if ids else []
    if not videos:
        return []
    ret = yt.retention([v["id"] for v in videos])
    meta = {h.get("video_id"): h for h in histo if h.get("video_id")}
    ignores = ids_ignores(histo)
    out = []
    for v in videos:
        if v["id"] in ignores:  # ancien modèle : hors analyses (Anthony 30/11)
            continue
        h = meta.get(v["id"], {})
        out.append({**v, "type": "short" if v.get("duree_s", 0) <= 180 else "longue", "serie": h.get("serie"),
                    "format": h.get("format"), "style": h.get("style") or h.get("format"),
                    "satellite_type": h.get("satellite_type"), "modele": h.get("modele"), "structure": h.get("structure"), "automatique": bool(h),
                    "heure_publication": (h.get("publication") or "")[11:16] or None,
                    **ret.get(v["id"], {})})
    return sorted(out, key=lambda v: v.get("publie", ""))


def autopsie(g: Gemini, videos: list[dict], conc: dict | None = None) -> dict:
    """Ce qui marche, chez nous et chez les autres (07/12 : Autopsie + Décortiqueur réunis) : une seule requête qui
    regarde notre meilleure et notre moins bonne vidéo, puis le début de 2 gros succès concurrents jamais analysés."""
    techniques = SAVOIR / "techniques.json"
    deja = _lire(techniques, {"vues": [], "analyses": []})
    rivales = [x for x in (conc or {}).get("longues", []) if x["id"] not in deja["vues"]][:2]
    if len(videos) < 2 and not rivales:
        return {}
    # Leçon du 29/11 : jamais de conclusion sur une vidéo de moins de 72 h (le Short Tunnel avait été jugé
    # « échec » à 12 vues, puis « 1 222 vues/jour » le lendemain : deux règles fausses).
    def jeune(v: dict) -> bool:
        return (v.get("age_h") or 999) < age_min_h(v.get("type"))  # Shorts 24 h, longues 72 h (Anthony, 02/12)

    def a_juger(v: dict) -> bool:  # assez âgée ET chiffres Analytics arrivés (retard de 1 à 2 jours, audit 02/12)
        return not jeune(v) and not sans_releve(v)

    lignes = "\n".join(f"{v['type']} | {_ligne_video(v)} | publiée le {v.get('publie')} "
                        f"{v.get('heure_publication') or ''}"
                        + (f" | MOINS DE {age_min_h(v.get('type')):g} H : aucune règle à tirer de cette vidéo" if jeune(v)
                           else " | chiffres Analytics pas encore arrivés : aucune règle à tirer de cette vidéo"
                           if sans_releve(v) else "")
                        for v in videos)
    a_regarder = []
    for t in ("short", "longue"):
        du_type = [v for v in videos if v["type"] == t and a_juger(v)]
        if len(du_type) >= 2:
            # audit 30/11 n°2 : Shorts jugés en abonnés pour 1 000 vues, longues en heures regardées (Anthony)
            if t == "short":  # abonnés pour 1 000 vues ENGAGÉES (même base pour tous les Shorts, 02/12)
                eng = base_engagee(du_type)
                tri = sorted(du_type, key=lambda v: -(abonnes_pour_1000(v, eng) or 0))
            else:  # heures RÉELLES (estimatedMinutesWatched), plus « vues × durée moyenne » (surestimé, 02/12)
                tri = sorted(du_type, key=lambda v: -(v.get("minutes_regardees") or 0))
            for v in (tri[0], tri[-1]):
                a_regarder.append((f"https://www.youtube.com/watch?v={v['id']}", 0, min(v.get("duree_s") or 60, 90)))
    nos_videos = "Vidéos de la chaîne (type | titre | série | durée | vues) :\n" + lignes
    liste_rivales = "\n".join(f"- « {x['titre']} » — {x['chaine']} — {x['vues']} vues" for x in rivales)
    try:
        r = g.ask_json("autopsie", prompt("autopsie"), nos_videos
                       + f"\n\nTu as regardé D'ABORD {len(a_regarder[:4])} vidéo(s) de NOTRE chaîne (meilleur Short, "
                       "moins bon Short, puis meilleure et moins bonne longue, s'il y en a assez)"
                       + (f", PUIS le début de {len(rivales)} succès CONCURRENTS :\n{liste_rivales}" if rivales else "."),
                       videos=a_regarder[:4] + [(f"https://www.youtube.com/watch?v={x['id']}", 0, 90) for x in rivales],
                       temperature=0.3)
        analysees = rivales
    except Exception as e:  # noqa: BLE001
        log(f"  ! autopsie avec vidéos impossible ({str(e)[:120]}), autopsie sur les chiffres seuls")
        r = g.ask_json("autopsie", prompt("autopsie"), nos_videos
                       + "\n\n(Tu n'as pas pu regarder les vidéos : raisonne sur les chiffres et les titres ; "
                       "« principes_concurrents » vide.)", temperature=0.3)
        analysees = []
    principes = [str(p) for p in r.get("principes_concurrents") or [] if str(p).strip()]
    if analysees and principes:
        deja["analyses"] = (deja["analyses"] + [{"principes": principes, "le": dt.date.today().isoformat(),
                                                 "video": " | ".join(x["titre"] for x in analysees)}])[-15:]
        deja["vues"] = (deja["vues"] + [x["id"] for x in analysees])[-300:]
        sur_disque(techniques).write_text(json.dumps(deja, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"  autopsie : {len(principes)} principe(s) tiré(s) de {len(analysees)} succès concurrent(s)")
    f = SAVOIR / "autopsies.json"
    base = _lire(f, {"autopsies": []})
    base["autopsies"] = (base["autopsies"] + [{**r, "le": dt.date.today().isoformat()}])[-12:]
    sur_disque(f).write_text(json.dumps(base, ensure_ascii=False, indent=2), encoding="utf-8")
    # audit 30/11 n°3 : sans vidéo de plus de 72 h regardée, l'autopsie n'écrit rien au carnet (garde-fou de code)
    n = ajouter_lecons(r.get("regles"), "autopsie (meilleure contre moins bonne vidéo)") if a_regarder else 0
    log(f"  autopsie : {len(r.get('regles', []))} règle(s), {n} nouvelle(s) dans le carnet")
    return r


def concurrents(yt: YouTube, cfg: dict) -> dict:
    c = cfg.get("concurrence") or {}
    jours = c.get("jours", 30)
    longues, shorts, vus = [], [], set()
    for q in c.get("requetes", []):
        for duree, liste in (("medium", longues), ("short", shorts)):
            try:
                for v in yt.recherche(q, jours, duree, 12):
                    if v["id"] not in vus:
                        vus.add(v["id"])
                        liste.append({**v, "requete": q})
            except Exception as e:  # noqa: BLE001
                log(f"  ! recherche « {q} » ({duree}) : {str(e)[:120]}")
    for cid in c.get("chaines", []):
        try:
            for v in yt.dernieres_videos(cid, 8):
                if v["id"] not in vus:
                    vus.add(v["id"])
                    (longues if v["duree_s"] > 180 else shorts).append({**v, "requete": "chaîne suivie"})
        except Exception as e:  # noqa: BLE001
            log(f"  ! chaîne {cid} : {str(e)[:120]}")
    longues.sort(key=lambda v: -v["vues_par_jour"])
    shorts.sort(key=lambda v: -v["vues_par_jour"])
    # chaînes qui reviennent souvent parmi les succès : candidates au suivi
    freq: dict[str, dict] = {}
    for v in longues[:40] + shorts[:40]:
        f = freq.setdefault(v["chaine_id"], {"id": v["chaine_id"], "nom": v["chaine"], "succes": 0})
        f["succes"] += 1
    return {"longues": longues[:30], "shorts": shorts[:20],
            "chaines_recurrentes": sorted((f for f in freq.values() if f["succes"] >= 2), key=lambda f: -f["succes"])[:10]}


def _ligne_video(v: dict) -> str:
    d = f"{v['duree_s'] // 60} min" if v.get("duree_s", 0) >= 90 else f"{v.get('duree_s', 0)} s"
    ret = f" | {v['retention_pct']} % regardé, +{v.get('abonnes_gagnes', 0)} abonnés" if "retention_pct" in v else ""
    h = heures_reelles(v)  # heures réelles (YouTube), jamais « vues × durée moyenne » (02/12)
    ret += f", {h} h regardées" if "retention_pct" in v and h is not None else ""
    eng = f" dont {v['vues_engagees']} engagées" if v.get("vues_engagees") is not None else ""
    return (f"{v.get('titre')} | {v.get('chaine', v.get('serie') or v.get('format') or '')} | {d} | "
            f"{v.get('vues', 0)} vues publiques{eng} ({v.get('vues_par_jour', 0)}/jour){ret}")


def _priorites(strategie: str) -> str:
    try:
        return "\n".join(f"- {p}" for p in json.loads(strategie).get("priorites_business") or [])[:1500]
    except Exception:  # noqa: BLE001
        return ""


def lancer(cfg: dict) -> int:
    histo = charger_historique()
    yt = YouTube()
    rapport: dict = {"date": dt.date.today().isoformat()}
    try:
        log("▶ Chiffres de la chaîne")
        rapport["chaine"] = chiffres_chaine(yt, cfg)
        log("▶ Vidéos de la chaîne")
        rapport["videos"] = videos_de_la_chaine(yt, histo, (rapport["chaine"].get("chaine") or {}).get("id"))
        log("▶ Concurrents")
        rapport["concurrents"] = concurrents(yt, cfg)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        rapport["erreur"] = traceback.format_exc()[-600:]
    nom = STATS / f"{rapport['date']}.json"
    texte = json.dumps(rapport, ensure_ascii=False, indent=2)
    sur_disque(nom).write_text(texte, encoding="utf-8")
    sur_disque(STATS / "dernier.json").write_text(texte, encoding="utf-8")
    log(f"  statistiques enregistrées : {nom.name}")

    g = Gemini(cfg, Compteur(0))
    log("▶ Statisticien")
    stat: dict = {}
    try:
        from . import statisticien

        stat = statisticien.lancer(cfg, g, yt)
    except Exception as e:  # noqa: BLE001
        log(f"  ! statisticien : {str(e)[:150]}")
    autopsie_r: dict = {}

    def faire_autopsie():
        autopsie_r.update(autopsie(g, rapport.get("videos") or [], rapport.get("concurrents") or {}))

    log("▶ Autopsie (nos vidéos et les concurrents)")
    try:
        faire_autopsie()
    except Exception as e:  # noqa: BLE001
        log(f"  ! autopsie : {str(e)[:150]}")

    # 07/12 : l'Expert algorithme est fondu dans le Stratège. Le CODE lit d'abord les signaux, le Stratège fait le reste.
    signaux_algo: dict = {}
    if (cfg.get("algorithme") or {}).get("actif", True):
        log("▶ Signaux de l'algorithme YouTube")
        try:
            from . import algorithme

            ch0 = rapport.get("chaine") or {}
            signaux_algo = algorithme.preparer(cfg, yt, rapport.get("videos"), histo,
                                               {k: ch0.get(k) for k in ("monetisation", "semaine", "28_jours",
                                                                        "sources_trafic_28j")})
        except Exception as e:  # noqa: BLE001
            log(f"  ! signaux de l'algorithme : {str(e)[:150]}")
    algo: dict = {}

    # business manager : 1 fois par mois (07/12) ; les autres dimanches, le tableau de bord seul, calculé par le code. Avant le Stratège, qui lit ses priorités
    business_d: dict = {}
    try:
        from . import business

        du_mois = business.a_faire(cfg)
        log("▶ Business manager" if du_mois else "▶ Tableau de bord (Business manager : une fois par mois)")
        business_d = business.lancer(cfg, g if du_mois else None)
    except Exception as e:  # noqa: BLE001
        log(f"  ! business manager : {str(e)[:150]}")

    # stratégie de la semaine
    ancienne = STRATEGIE.read_text(encoding="utf-8") if STRATEGIE.exists() else "(aucune)"
    ch, conc = rapport.get("chaine", {}), rapport.get("concurrents", {})
    demande = ("# Chaîne\n" + json.dumps({k: ch.get(k) for k in ("chaine", "monetisation", "semaine", "28_jours",
                                                                   "sources_trafic_28j")}, ensure_ascii=False)
               + "\n\n# Nos vidéos (type | titre | série | durée | vues | âge)\n" + "\n".join(
                   f"{v.get('type', '?')} | {_ligne_video(v)} | {round(v.get('age_h') or 0)} h"
                   + (f" | MOINS DE {age_min_h(v.get('type')):g} H : aucune règle à tirer"
                      if (v.get("age_h") or 999) < age_min_h(v.get("type")) else "")
                   for v in rapport.get("videos", [])[-40:])
               + "\n\n# Formats possibles\nLongues : " + ", ".join(f["id"] for f in cfg["longue"]["formats"])
               + "\nShorts : " + ", ".join(f["id"] for f in cfg["strategie"]["formats"])
               + "\n\n# Succès actuels chez les concurrents — vidéos longues\n"
               + "\n".join(_ligne_video(v) for v in conc.get("longues", [])[:25])
               + "\n\n# Succès actuels chez les concurrents — Shorts\n"
               + "\n".join(_ligne_video(v) for v in conc.get("shorts", [])[:15])
               + "\n\n# Chaînes qui reviennent souvent\n" + json.dumps(conc.get("chaines_recurrentes", []),
                                                                        ensure_ascii=False)
               + "\n\n# Statisticien (chiffres exacts et verdicts)\n" + json.dumps(
                   stat.get("interpretation") or {}, ensure_ascii=False)[:2500]
               + "\n\n# Autopsie (meilleure contre moins bonne vidéo)\n" + json.dumps(autopsie_r, ensure_ascii=False)[:2000]
               + "\n\n# Principes tirés des succès concurrents\n" + connaissances_texte()
               + "\n\n# Carnet de leçons\n" + (lecons_texte() or "(vide)")
               + "\n\n# Échecs des 14 derniers jours\n" + "\n".join(
                   f"- {h.get('date')} {h.get('type')} « {h.get('sujet') or h.get('titre')} » : {h.get('statut')} — "
                   f"{h.get('raison', '')[:200]}" for h in histo
                   if h.get("statut") in ("echec", "bloquee") and h.get("date", "") >= (
                       dt.date.today() - dt.timedelta(days=14)).isoformat())
               + "\n\n# Terrain : ce que les contrôles ont relevé cette semaine\n" + (terrain.texte() or "(rien)")
               + "\n\n# Priorités du business manager\n" + (_priorites(ancienne) or "(aucune)")
               + f"\n\n# Stratégie précédente\n{ancienne[:2500]}")
    systeme = prompt("stratege")
    if signaux_algo:
        from . import algorithme

        demande += "\n\n# Signaux de l'algorithme YouTube\n" + signaux_algo["texte"][:14000]
        systeme += "\n\n" + algorithme.savoir_texte()
    log("▶ Stratège")
    try:
        s = g.ask_json("stratege", systeme, demande, temperature=0.4)
    except Exception as e:  # noqa: BLE001
        log(f"  ! stratège indisponible : {str(e)[:150]}")
        s = {}
    if s and signaux_algo:
        from . import algorithme

        try:
            partie = {k: s.pop(k) for k in algorithme.CLES_ANALYSE if k in s}
            algo = algorithme.appliquer(partie, signaux_algo["signaux"])
        except Exception as e:  # noqa: BLE001
            log(f"  ! consignes aux agents : {str(e)[:150]}")
    if s:
        s["semaine"] = rapport["date"]
        n = ajouter_lecons(s.get("regles_apprises"), "stratège (bilan du lundi)")
        log(f"  carnet de leçons : {n} règle(s) ajoutée(s)")
        if STRATEGIE.exists():  # on garde les consignes écrites par le bilan Claude
            try:
                avant = json.loads(ancienne)
                s["consignes"] = avant.get("consignes", [])
                if avant.get("priorites_business"):  # le Business manager ne passe plus qu'une fois par mois
                    s["priorites_business"] = avant["priorites_business"]
            except Exception:  # noqa: BLE001
                pass
        gel = gel_sujets(cfg)  # Anthony, 01/12 : cap des sujets figé (sujets très connus, pas de niche)
        if gel:
            for cle in ("sujets_porteurs", "a_eviter"):
                if gel.get(cle):
                    s[cle] = list(gel[cle])
            log(f"  choix des sujets figé jusqu'au {gel.get('jusqu_au')} (Anthony) : sujets porteurs / à éviter gardés")
        sur_disque(STRATEGIE).write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")

    # message Telegram
    mo = ch.get("monetisation", {})
    sem = (ch.get("semaine") or {}) if isinstance(ch.get("semaine"), dict) else {}
    lignes = ["📊 Bilan de la semaine — Faits Cachés"]
    if mo:
        p1a, p1h = mo.get("abonnes_palier1", 500), mo.get("heures_palier1", 3000)
        lignes += [f"🎯 Palier 1 (objectif n° 1) : {mo['abonnes']} / {p1a} abonnés ({round(100 * mo['abonnes'] / p1a, 1)} %), "
                   f"{mo['heures_longues_365j']} / {p1h} h de longues ({round(100 * mo['heures_longues_365j'] / p1h, 2)} %)",
                   f"Abonnés : {mo['abonnes']} / {mo['abonnes_objectif']} ({mo['abonnes_pct']} %)",
                   f"Heures vidéos longues (12 mois) : {mo['heures_longues_365j']} / {mo['heures_objectif']} "
                   f"({mo['heures_pct']} %)"]
    for k, nom_t in (("longues", "Vidéos longues"), ("shorts", "Shorts")):
        x = sem.get(k) or {}
        if x:
            lignes.append(f"{nom_t} (7 j) : {int(x.get('views', 0))} vues, "
                          f"{x.get('estimatedMinutesWatched', 0) / 60:.1f} h regardées, "
                          f"+{int(x.get('subscribersGained', 0) - x.get('subscribersLost', 0))} abonnés")
    if stat:
        from . import statisticien

        lignes += statisticien.message(stat)
    if autopsie_r.get("message"):
        lignes += ["", "🔬 " + autopsie_r["message"]]
    if algo:
        try:
            from . import algorithme

            lignes += algorithme.message(algo)
        except Exception as e:  # noqa: BLE001
            log(f"  ! message expert algorithme : {str(e)[:150]}")
    if s.get("message"):
        lignes += ["", s["message"]]
    if s.get("objectif_semaine"):
        lignes.append(f"🎯 {s['objectif_semaine']}")
    if business_d:
        try:
            from . import business

            lignes += business.message(business_d)
        except Exception as e:  # noqa: BLE001
            log(f"  ! message business : {str(e)[:150]}")
    if rapport.get("erreur"):
        lignes.append("⚠️ Une partie des statistiques n'a pas pu être lue (détail dans data/stats).")
    message = "\n".join(lignes)
    sur_disque(DATA / "bilan" / "stats.md").write_text(message, encoding="utf-8")
    notifier(message)
    log(message)
    return 0 if not mock_mode() or rapport.get("chaine") else 1
