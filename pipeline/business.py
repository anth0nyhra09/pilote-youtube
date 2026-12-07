"""Business manager : la chaîne est gérée comme une entreprise qui doit faire du profit.

Chaque lundi, après le Stratège (bilan.py) :
1. tableau de bord calculé sans IA : abonnés, heures longues 12 mois, vues Shorts 90 j, rythme de progression,
   date prévue de chaque seuil, état des jalons go / no-go, revenus et coûts, sources de revenus ;
2. l'agent business_manager en tire un verdict (accélérer, continuer, pivoter, arrêter), les priorités de l'équipe
   et au plus 2 demandes à Anthony ;
3. tout est gardé dans data/business/ ; les priorités rejoignent data/strategie.json (lues par tous les agents).
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .config import DATA, ROOT, log, mock_mode, prompt, sur_disque

BUSINESS = DATA / "business"
STATS = DATA / "stats"
STRATEGIE = DATA / "strategie.json"

# seuils YouTube (vérifiés le 29/11/2026) : palier 1 = soutiens des fans et Shopping ; complet = pubs et Premium
SEUILS = {
    "palier1": {"abonnes": 500, "heures": 3000, "vues_shorts_90j": 3_000_000},
    "complet": {"abonnes": 1000, "heures": 8000, "vues_shorts_90j": 20_000_000},  # règle au 01/02/2027
}


def _lire(f: Path, defaut):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return defaut


def _jour(s: str) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def releves() -> list[dict]:
    """Un relevé par bilan du lundi (data/stats/AAAA-MM-JJ.json), du plus ancien au plus récent."""
    dossiers = [STATS]
    if mock_mode():
        dossiers.append(ROOT / "sortie" / "simulation" / "data" / "stats")
    pts: dict[str, dict] = {}
    for d in dossiers:
        for f in sorted(d.glob("20*.json")):
            mo = ((_lire(f, {}).get("chaine") or {}).get("monetisation")) or {}
            if mo:
                pts[f.stem] = {"date": f.stem, "abonnes": int(mo.get("abonnes") or 0),
                               "heures": float(mo.get("heures_longues_365j") or 0),
                               "vues_shorts_90j": int(mo.get("vues_shorts_90j") or 0),
                               # 02/12 : le YPP compte les vues ENGAGÉES ; les relevés d'avant sont en vues publiques
                               "vues_shorts_90j_base": mo.get("vues_shorts_90j_base") or "publiques"}
    return [pts[k] for k in sorted(pts)]


def rythme(pts: list[dict], cle: str, debut: dt.date) -> float:
    """Progression par jour : sur les 4 dernières semaines si on a deux relevés espacés d'au moins 7 jours,
    sinon depuis le début de la chaîne."""
    if not pts:
        return 0.0
    der = pts[-1]
    j_der = _jour(der["date"])
    ref = next((p for p in reversed(pts[:-1]) if 7 <= (j_der - _jour(p["date"])).days <= 35), None)
    if ref is None:
        ref = next((p for p in pts[:-1] if (j_der - _jour(p["date"])).days >= 7), None)
    if ref is not None:
        return max((der[cle] - ref[cle]) / (j_der - _jour(ref["date"])).days, 0.0)
    return max(der[cle] / max((j_der - debut).days, 1), 0.0)


def prevision(actuel: float, cible: float, par_jour: float, auj: dt.date) -> str:
    if actuel >= cible:
        return "atteint"
    if par_jour <= 0:
        return "jamais à ce rythme"
    jours = (cible - actuel) / par_jour
    if jours > 3650:
        return "plus de 10 ans à ce rythme"
    return (auj + dt.timedelta(days=round(jours))).isoformat()


def revenus() -> dict:
    """data/business/revenus.json : [{"mois": "AAAA-MM", "source": "<id>", "montant_eur": 0.0}] (saisi par Claude
    quand Anthony donne un chiffre ; aucune donnée bancaire ici)."""
    lignes = _lire(BUSINESS / "revenus.json", [])
    total = round(sum(float(x.get("montant_eur") or 0) for x in lignes), 2)
    par_mois: dict[str, float] = {}
    for x in lignes:
        par_mois[x.get("mois", "?")] = round(par_mois.get(x.get("mois", "?"), 0) + float(x.get("montant_eur") or 0), 2)
    dernier = max(par_mois) if par_mois else None
    return {"total_eur": total, "par_mois": par_mois, "dernier_mois": dernier,
            "dernier_mois_eur": par_mois.get(dernier, 0.0) if dernier else 0.0}


def tableau(cfg: dict, auj: dt.date | None = None) -> dict:
    auj = auj or dt.date.today()
    b = cfg.get("business", {})
    debut = _jour(b.get("debut", "2026-11-13"))
    pts = releves()
    der = pts[-1] if pts else {"date": auj.isoformat(), "abonnes": 0, "heures": 0.0, "vues_shorts_90j": 0}
    r = {k: rythme(pts, k, debut) for k in ("abonnes", "heures")}
    rev = revenus()
    couts = float(b.get("couts_mensuels_eur", 0))

    jalons = []
    for j in b.get("jalons", []):
        date_j = _jour(j["date"])
        restant = (date_j - auj).days
        manque, prevu = [], []
        # Règle YouTube : abonnés + (heures longues OU vues Shorts) ; le seuil Shorts atteint remplace les heures.
        shorts_ok = "ou_vues_shorts_90j" in j and der.get("vues_shorts_90j", 0) >= j["ou_vues_shorts_90j"]
        for cle, val, nom in (("abonnes", der["abonnes"], "abonnés"), ("heures_longues", der["heures"], "h longues"),
                              ("revenu_mensuel_eur", rev["dernier_mois_eur"], "€/mois")):
            if cle not in j or (cle == "heures_longues" and shorts_ok):
                continue
            if val < j[cle]:
                manque.append(f"{nom} {val:g}/{j[cle]:g}")
            vit = r.get({"abonnes": "abonnes", "heures_longues": "heures"}.get(cle, ""), 0.0)
            prevu.append(val + vit * max(restant, 0) >= j[cle] if cle != "revenu_mensuel_eur" else val >= j[cle])
        if not manque:
            etat = "atteint"
        elif restant < 0:
            etat = "raté"
        elif all(prevu):
            etat = "en bonne voie"
        else:
            etat = "en retard"
        jalons.append({"nom": j["nom"], "date": j["date"], "jours_restants": restant, "etat": etat,
                       "manque": manque, "si_rate": j.get("si_rate", "")})

    # Sources « en attente d'un palier » : declencheur = {abonnes, heures_longues} ; atteint → à proposer à Anthony.
    sources = []
    for s in b.get("sources", []):
        s = dict(s)
        dec = s.get("declencheur")
        if isinstance(dec, dict):
            s["declencheur_atteint"] = (der["abonnes"] >= dec.get("abonnes", 0)
                                        and der["heures"] >= dec.get("heures_longues", 0))
        sources.append(s)

    previsions = {}
    for palier, s in SEUILS.items():
        previsions[palier] = {
            "abonnes": prevision(der["abonnes"], s["abonnes"], r["abonnes"], auj),
            "heures_longues": prevision(der["heures"], s["heures"], r["heures"], auj)}
    return {
        "date": auj.isoformat(), "releves": len(pts),
        "actuel": der,
        "rythme_par_semaine": {"abonnes": round(r["abonnes"] * 7, 1), "heures_longues": round(r["heures"] * 7, 1)},
        "seuils": SEUILS, "previsions": previsions,
        "jalons": jalons, "jalons_valides_par_anthony": bool(b.get("jalons_valides_par_anthony")),
        "revenus": rev, "couts_mensuels_eur": couts,
        "resultat_dernier_mois_eur": round(rev["dernier_mois_eur"] - couts, 2),
        "sources": sources,
    }


def _texte_tableau(t: dict) -> str:
    a, rs = t["actuel"], t["rythme_par_semaine"]
    lignes = [f"Relevés disponibles : {t['releves']} (date {t['date']})",
              f"Abonnés : {a['abonnes']} (+{rs['abonnes']}/semaine) | heures longues 12 mois : {a['heures']:g} "
              f"(+{rs['heures_longues']}/semaine) | vues Shorts 90 j ({a.get('vues_shorts_90j_base', 'publiques')}) : "
              f"{a['vues_shorts_90j']}"]
    for palier, nom in (("palier1", "Palier 1 YouTube"), ("complet", "Monétisation complète")):
        s, p = t["seuils"][palier], t["previsions"][palier]
        vues = f"{s['vues_shorts_90j']:,}".replace(",", " ")
        lignes.append(f"{nom} ({s['abonnes']} abonnés + {s['heures']} h, ou {vues} vues Shorts/90 j)"
                      f" — prévu à ce rythme : abonnés {p['abonnes']}, heures {p['heures_longues']}")
    lignes.append("Jalons" + ("" if t["jalons_valides_par_anthony"] else " (proposés, pas encore validés par Anthony)")
                  + " :")
    for j in t["jalons"]:
        lignes.append(f"- {j['nom']} au {j['date']} ({j['jours_restants']} j) : {j['etat']}"
                      + (f" — manque {', '.join(j['manque'])}" if j["manque"] else "") + f" — si raté : {j['si_rate']}")
    rv = t["revenus"]
    lignes.append(f"Revenus : {rv['total_eur']} € au total, dernier mois {rv['dernier_mois_eur']} € ; coûts "
                  f"{t['couts_mensuels_eur']} €/mois ; résultat dernier mois {t['resultat_dernier_mois_eur']} €")
    lignes.append("Sources de revenus :")
    for s in t["sources"]:
        ligne = f"- {s['id']} [{s['statut']}] {s['nom']} — condition : {s['condition']}"
        if "declencheur_atteint" in s:
            d = s["declencheur"]
            ligne += (f" — déclencheur ({d.get('abonnes', 0)} abonnés + {d.get('heures_longues', 0)} h longues) : "
                      + ("ATTEINT, à proposer à Anthony cette semaine" if s["declencheur_atteint"]
                         else "pas encore atteint, ne pas en parler à Anthony"))
        lignes.append(ligne)
    return "\n".join(lignes)


def a_faire(cfg: dict) -> bool:
    """Le Business manager (IA) passe une fois par mois (Anthony, 07/12) : vrai si sa dernière décision a 27 jours."""
    decisions = _lire(BUSINESS / "decisions.json", [])
    try:
        dernier = dt.date.fromisoformat(str(decisions[-1]["date"])[:10])
    except Exception:  # noqa: BLE001
        return True
    return (dt.date.today() - dernier).days >= int((cfg.get("business") or {}).get("jours_entre_decisions", 27))


def lancer(cfg: dict, g=None) -> dict:
    """Tableau + décision du business manager. Renvoie la décision (avec la clé "tableau")."""
    t = tableau(cfg)
    decisions = _lire(BUSINESS / "decisions.json", [])
    strategie = _lire(STRATEGIE, {})
    decision: dict = {}
    if g is not None:
        demande = ("# Tableau de bord\n" + _texte_tableau(t)
                   + "\n\n# Stratégie de la semaine (Stratège)\n"
                   + json.dumps({k: strategie.get(k) for k in ("constats", "sujets_porteurs", "objectif_semaine",
                                                                 "formats_prioritaires_longue",
                                                                 "formats_prioritaires_short", "consignes")},
                                ensure_ascii=False)[:2500]
                   + "\n\n# Tes décisions des semaines précédentes\n"
                   + json.dumps([{k: d.get(k) for k in ("date", "verdict", "kpi_cle", "priorites",
                                                        "demandes_a_anthony")} for d in decisions[-4:]],
                                ensure_ascii=False)[:2500])
        try:
            from .identite import lecons_texte

            demande += "\n\n# Carnet de leçons\n" + (lecons_texte() or "(vide)")
        except Exception:  # noqa: BLE001
            pass
        try:
            decision = g.ask_json("business_manager", prompt("business_manager"), demande, temperature=0.4) or {}
        except Exception as e:  # noqa: BLE001
            log(f"  ! business manager indisponible : {str(e)[:150]}")
    decision = {"date": t["date"], **decision}
    sur_disque(BUSINESS / "tableau.json").write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
    if decision.get("verdict"):
        decisions = (decisions + [decision])[-26:]
        sur_disque(BUSINESS / "decisions.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=2),
                                                           encoding="utf-8")
        if decision.get("priorites") and STRATEGIE.exists():
            strategie["priorites_business"] = decision["priorites"]
            sur_disque(STRATEGIE).write_text(json.dumps(strategie, ensure_ascii=False, indent=2), encoding="utf-8")
    decision["tableau"] = t
    return decision


def message(decision: dict) -> list[str]:
    """Lignes Telegram du business manager (ajoutées au bilan du lundi)."""
    t = decision.get("tableau") or {}
    lignes = ["", "💼 Business manager"]
    if decision.get("verdict"):
        lignes.append(f"Verdict : {decision['verdict'].upper()} — {decision.get('pourquoi', '')}")
    for j in t.get("jalons", []):
        if j["etat"] != "atteint" and j["jours_restants"] >= -31:
            lignes.append(f"Jalon « {j['nom']} » ({j['date']}) : {j['etat']}")
            break
    if t:
        lignes.append(f"Revenus : {t['revenus']['dernier_mois_eur']} € le dernier mois — coûts : "
                      f"{t['couts_mensuels_eur']} €")
    if decision.get("message"):
        lignes.append(decision["message"])
    for d in decision.get("demandes_a_anthony") or []:
        lignes.append(f"👉 {d}")
    return lignes
