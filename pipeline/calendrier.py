"""Une semaine d'avance (Anthony, 07/12 : « 1 semaine pleine d'avance en Shorts et longues », « on y arrive petit à
petit : après avoir fait tout ce qu'il faut pour la prochaine vidéo, on utilise le rab »).

Chaque vidéo est fabriquée pour un JOUR DE SORTIE (champ « pour » de l'historique), envoyée à YouTube en privé avec sa
date : YouTube la publie seul. Ordre de fabrication :
  1. la prochaine vidéo (sortie aujourd'hui ou demain) : toujours ;
  2. ensuite seulement, avec le RAB des quotas gratuits, les jours vides des 7 jours suivants (longues d'abord).
Ce module ne fait aucun appel réseau."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import DATA

PARIS = ZoneInfo("Europe/Paris")
OCCUPE = ("publiee", "programmee", "fabriquee")  # « fabriquee » = gardée en privé pour le contrôle de Claude
RATE = ("echec", "bloquee")
TYPES = ("longue", "short")


def reglages(cfg: dict) -> dict:
    return cfg.get("avance") or {}


def jour_prevu(h: dict) -> str:
    """Jour de sortie visé (les anciennes entrées n'avaient que la date de fabrication = jour de sortie)."""
    return str(h.get("pour") or h.get("date") or "")


def jours_occupes(h: dict) -> set[str]:
    """Jour visé ET jour réel de mise en ligne (une vidéo validée ou rattrapée tard occupe aussi son jour de sortie)."""
    jours = {jour_prevu(h)}
    if h.get("publication"):
        try:
            jours.add(dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00")).astimezone(PARIS).date().isoformat())
        except ValueError:
            pass
    return jours


def rempli(histo: list[dict], type_video: str, jour: dt.date) -> bool:
    j = jour.isoformat()
    return any(h.get("type", "short") == type_video and occupe(h) and j in jours_occupes(h) for h in histo)


def occupe(h: dict) -> bool:
    """Une vidéo retirée AVANT sa sortie libère son jour (le prochain passage le refait) ; une vidéo retirée après
    avoir été en ligne garde le sien (jamais de vidéo refaite toute seule)."""
    if h.get("statut") == "reserve":
        return bool(h.get("publication"))
    return h.get("statut") in OCCUPE and (h.get("controle_claude") or {}).get("etat") != "refuse"


def quotas_vides(histo: list[dict], type_video: str, maintenant: dt.datetime) -> bool:
    """19/12 : une LONGUE ratée aujourd'hui (depuis la remise à zéro de 9 h) faute de modèle fort a prouvé que les quotas
    gratuits du jour sont vides : le 3e essai de 15 h 31 a tourné 12 min pour échouer au même vérificateur. Plus d'essai
    avant demain 9 h. Les Shorts gardent leur plan B (`script_claude`, `short forcer`), qui ne passe pas par ici."""
    if type_video != "longue":
        return False
    auj = maintenant.date().isoformat()
    return any(h.get("date") == auj and h.get("type") == "longue" and h.get("statut") in RATE
               and str(h.get("heure") or "00:00") >= "09:00" and "aucun modèle fort" in str(h.get("raison") or "")
               for h in histo)


def abandon(histo: list[dict], type_video: str, maintenant: dt.datetime) -> bool:
    """Trop d'essais ratés aujourd'hui : on s'arrête (leçon du 07/12 : pas d'essais en série sur des quotas vides).
    08/12 : longue fabriquée aujourd'hui puis refusée par Claude → quotas entamés, pas d'autre longue avant demain."""
    auj = maintenant.date().isoformat()
    if type_video == "longue" and any(h.get("date") == auj and h.get("type") == "longue"
                                      and (h.get("controle_claude") or {}).get("etat") == "refuse" for h in histo):
        return True
    if quotas_vides(histo, type_video, maintenant):
        return True
    # 21/12 (audit budget) : un échec de moins d'une minute « aucun modèle fort » n'a rien consommé : il ne compte pas dans les essais
    rates = [h["statut"] for h in histo if h.get("date") == auj and h.get("type", "short") == type_video
             and h.get("statut") in RATE
             and not (float(h.get("temps_s") or 999) < 60 and "aucun modèle fort" in str(h.get("raison") or ""))]
    # après 15 h, un dernier essai si la vidéo du jour manque encore (la panne du matin est peut-être finie)
    limite = 3 if maintenant.hour >= LIMITE_RELECTURE and not rempli(histo, type_video, maintenant.date()) else 2
    return len(rates) >= limite or (type_video == "longue" and rates.count("bloquee") >= 2)


def heure(cfg: dict, type_video: str) -> tuple[int, int]:
    t = cfg["longue"]["heure"] if type_video == "longue" else cfg["publication"]["heures"][0]
    h, m = map(int, t.split(":"))
    return h, m


def heure_sortie(cfg: dict, type_video: str, jour: dt.date, maintenant: dt.datetime) -> str | None:
    """Heure de mise en ligne (ISO UTC) pour le jour visé ; None = tout de suite. Longue prête après 19 h pour une
    heure déjà passée : le lendemain (Anthony, 30/11)."""
    h, m = heure(cfg, type_video)
    jour = max(jour, maintenant.date())  # rattrapage d'un jour passé : à l'heure habituelle d'aujourd'hui
    cible = dt.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=PARIS)
    marge = dt.timedelta(minutes=30 if type_video == "longue" else 20)
    if cible - maintenant < marge:
        if type_video != "longue" or maintenant.hour < 19:
            return None
        suivant = maintenant.date() + dt.timedelta(days=1)
        while suivant.weekday() in cfg["longue"].get("jours", []):  # jamais 2 longues le même jour
            suivant += dt.timedelta(days=1)
        cible = dt.datetime(suivant.year, suivant.month, suivant.day, h, m, tzinfo=PARIS)
    return cible.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def jours_vides(cfg: dict, histo: list[dict], type_video: str, maintenant: dt.datetime) -> list[dt.date]:
    """Jours de sortie sans vidéo, d'aujourd'hui à J+7 (longues : mardi, jeudi, samedi, plus celle d'hier si elle a
    manqué : jour de secours)."""
    if type_video == "longue" and not cfg["longue"].get("actif"):
        return []
    auj = maintenant.date()
    jours = [auj + dt.timedelta(days=i) for i in range(int(reglages(cfg).get("jours", 7)) + 1)]
    if type_video == "longue":
        prevus = cfg["longue"].get("jours", [1, 3, 5])
        jours = [j for j in jours if j.weekday() in prevus]
        hier = auj - dt.timedelta(days=1)
        if cfg["longue"].get("secours_lendemain", True) and hier.weekday() in prevus \
                and not rempli(histo, type_video, auj):  # jamais 2 longues le même jour
            jours.insert(0, hier)
    return [j for j in jours if not rempli(histo, type_video, j)]


# ------------------------------------------------------------------ rab des quotas gratuits
def modeles_epuises(fenetre: str, dossier: Path | None = None) -> set[str]:
    from .gemini import epuises_actifs, muets_actifs

    morts: set[str] = set()
    for f in sorted((dossier or DATA / "quotas").glob("*.json")):
        try:
            q = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        morts |= muets_actifs(q)  # 21/12 : un modèle muet l'est aussi après la remise à zéro de 9 h
        if q.get("fenetre") == fenetre:
            morts |= epuises_actifs(q)
    return morts


def forts_restants(cfg: dict, fenetre: str, dossier: Path | None = None) -> float:
    """21/12 (audit budget) : appels Gemini FORTS encore possibles aujourd'hui = Σ (limite par modèle − appels déjà faits, tous
    workflows confondus). Épuisé ou muet = 0. Limite d'un modèle : (1) celle OBSERVÉE aujourd'hui à son épuisement (exacte) ;
    (2) sinon la plus basse observée un autre jour, au moins `quotas.limite_plancher` (une journée anormale ne bloque pas les
    suivantes) ; (3) sinon `quotas.rpd_fort_inconnu` (8 : le 21/12 trois modèles sur sept étaient épuisés après 1 à 3 appels,
    le budget réel est ≈ 35 appels forts par jour, pas 18 × 7)."""
    from .gemini import epuises_actifs, muets_actifs

    q_cfg = cfg.get("quotas") or {}
    inconnu = float(q_cfg.get("rpd_fort_inconnu", q_cfg.get("rpd_fort", 18)))
    plancher = float(q_cfg.get("limite_plancher", 5))
    appels: dict[str, int] = {}
    morts: set[str] = set()
    avant: dict[str, float] = {}   # limites observées un autre jour : la plus basse
    exactes: dict[str, float] = {}  # limites observées AUJOURD'HUI : la plus basse
    for f in sorted((dossier or DATA / "quotas").glob("*.json")):
        try:
            q = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        morts |= muets_actifs(q)
        for m, n in (q.get("limites") or {}).items():
            if (q.get("limites_fenetre") or {}).get(m) == fenetre:
                exactes[m] = min(float(n), exactes.get(m, float(n)))
            else:
                avant[m] = min(float(n), avant.get(m, float(n)))
        if q.get("fenetre") == fenetre:
            morts |= epuises_actifs(q)
            for m, n in (q.get("appels") or {}).items():
                appels[m] = appels.get(m, 0) + int(n)

    def limite(m: str) -> float:
        if m in exactes:
            return exactes[m]
        return max(plancher, avant[m]) if m in avant else inconnu

    forts = [m for m in cfg["modeles"]["texte"] if "lite" not in m]
    return sum(0.0 if m in morts else max(0.0, limite(m) - appels.get(m, 0)) for m in forts)


def pas_de_rab(cfg: dict, histo: list[dict], type_video: str, maintenant: dt.datetime,
               epuises: set[str] | None = None) -> str | None:
    """Raison pour laquelle on ne prend PAS d'avance maintenant, ou None s'il reste du rab."""
    auj = maintenant.date().isoformat()
    if maintenant.weekday() == 6:
        return "dimanche : le reste des quotas va au bilan de la semaine"
    if any(h.get("date") == auj and h.get("type", "short") in TYPES and h.get("statut") in RATE for h in histo):
        return "un essai a raté aujourd'hui : le reste des quotas est gardé pour la prochaine vidéo"
    faites = [h for h in histo if h.get("date") == auj and h.get("type", "short") in TYPES and h.get("statut") in OCCUPE]
    if len(faites) >= int(reglages(cfg).get("max_par_jour", 3)):
        return "assez de vidéos fabriquées aujourd'hui"
    if type_video == "longue" and any(h.get("type") == "longue" for h in faites):
        return "une longue a déjà été fabriquée aujourd'hui"
    return manque_de_quotas(cfg, histo, type_video, maintenant, epuises)


def manque_de_quotas(cfg: dict, histo: list[dict], type_video: str, maintenant: dt.datetime,
                     epuises: set[str] | None = None) -> str | None:
    """Raison pour laquelle les quotas gratuits ne suffisent pas pour une vidéo de qualité, ou None."""
    jour_utc = maintenant.astimezone(dt.timezone.utc).date().isoformat()
    pris = sum(float(h.get("neurones", 0) or 0) for h in histo if h.get("jour_utc") == jour_utc)
    cout = float(reglages(cfg).get(f"neurones_{type_video}", 4300 if type_video == "longue" else 3200))
    reste = float(cfg["garde_fous"]["neurones_jour"]) - pris
    if reste < cout:
        return f"plus assez d'images IA aujourd'hui ({reste:.0f} neurones, il en faut {cout:.0f})"
    if epuises is None:
        from .gemini import Gemini

        epuises = modeles_epuises(Gemini._fenetre())
        q = cfg.get("quotas") or {}
        if type_video == "longue" and q.get("forts_longue"):
            # 21/12 : une longue ne démarre que si le budget fort du jour la mène au bout (3 longues perdues le 19/12) ; tant que le
            # Short du jour manque, on lui garde `forts_short` appels
            besoin = float(q["forts_longue"]) + (0 if rempli(histo, "short", maintenant.date()) else float(q.get("forts_short", 10)))
            reste_f = forts_restants(cfg, Gemini._fenetre())
            if reste_f < besoin:
                return f"plus assez d'appels Gemini forts aujourd'hui (≈ {reste_f:.0f} restants, il en faut ≈ {besoin:.0f})"
    requis = reglages(cfg).get("modeles_requis") or cfg["modeles"]["texte"][:2]
    if all(m in epuises for m in requis):
        return "plus de bon modèle de texte libre aujourd'hui"
    if cfg["modeles"]["voix"][0] in epuises:
        return "la meilleure voix est épuisée"
    return None


def apres_validation(cfg: dict, histo: list[dict], entree: dict, maintenant: dt.datetime) -> str | None:
    """Quand sort une vidéo que Claude vient de valider : à son heure prévue ; si elle est passée, tout de suite, sauf
    si aujourd'hui a déjà sa vidéo (alors au prochain jour libre : jamais 2 le même jour)."""
    horodate = maintenant.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    type_video = entree.get("type", "short")
    # seules comptent les vidéos qui sortiront vraiment (une autre en attente ne bloque pas la validée)
    autres = [h for h in histo if h is not entree and (h.get("controle_claude") or {}).get("etat") != "en_attente"]
    ici = maintenant.astimezone(PARIS)
    prevue = str(entree.get("heure_prevue") or "")
    if prevue > horodate:
        jour = dt.datetime.fromisoformat(prevue.replace("Z", "+00:00")).astimezone(PARIS).date()
        if not rempli(autres, type_video, jour):
            return prevue
    elif not rempli(autres, type_video, ici.date()):
        return None
    for i in range(1, 30):
        jour = ici.date() + dt.timedelta(days=i)
        if type_video == "longue" and jour.weekday() not in cfg["longue"].get("jours", []):
            continue
        if not rempli(autres, type_video, jour):
            return heure_sortie(cfg, type_video, jour, ici)
    return None


# ------------------------------------------------------------------ choix
def attend_sa_longue(cfg: dict, histo: list[dict], type_video: str, jour: dt.date) -> bool:
    """Short d'un jour de longue pas encore faite : la longue d'abord, son Short en sera la bande-annonce."""
    if not (cfg.get("teaser") or {}).get("actif", True):  # 23/12 : sans bande-annonce, le Short n'attend plus sa longue
        return False
    return (type_video == "short" and bool(cfg["longue"].get("actif")) and jour.weekday() in cfg["longue"].get("jours", [])
            and not rempli(histo, "longue", jour))


LIMITE_RELECTURE = 15  # heure de Paris : au-delà, une vidéo du jour pas relue est remplacée (Anthony, 08/12)


def _retenues_trop_tard(histo: list[dict], type_video: str, maintenant: dt.datetime) -> list[dict]:
    """Vidéos du jour encore en attente de contrôle à 15 h : elles ne doivent plus vider la soirée. Une longue faite
    le jour même reste (quotas entamés) ; au bout de deux retenues, on n'insiste pas."""
    if maintenant.hour < LIMITE_RELECTURE:
        return []
    auj = maintenant.date().isoformat()
    r = [h for h in histo if h.get("type", "short") == type_video and jour_prevu(h) == auj
         and (h.get("controle_claude") or {}).get("etat") == "en_attente"
         and not (type_video == "longue" and h.get("date") == auj)]
    return r if len(r) == 1 else []


def remplacement(histo: list[dict], type_video: str, maintenant: dt.datetime) -> bool:
    return bool(_retenues_trop_tard(histo, type_video, maintenant))


def raison_arret(cfg: dict, histo: list[dict], maintenant: dt.datetime) -> str:
    """19/12 : « Rien à fabriquer : la prochaine vidéo est prête » s'affichait aussi quand le pilote avait ABANDONNÉ
    (2 essais ratés avant 15 h) alors que ni le Short ni la longue du jour n'existaient : personne ne voyait la panne.
    Dit la vraie raison, et réclame le plan B de Claude (directive 26) quand la vidéo du jour manque."""
    auj = maintenant.date()
    morceaux = []
    for t in TYPES:
        if not abandon(histo, t, maintenant):
            continue
        n = sum(1 for h in histo if h.get("date") == auj.isoformat() and h.get("type", "short") == t
                and h.get("statut") in RATE)
        # 25/12 (vendredi) : « LA VIDÉO DU JOUR MANQUE » et « 0 essai raté » pour une longue refusée, un jour sans longue
        jour_de_sortie = t != "longue" or auj.weekday() in cfg["longue"].get("jours", [1, 3, 5])
        manque = jour_de_sortie and not rempli(histo, t, auj)
        vides = quotas_vides(histo, t, maintenant)
        refusee = t == "longue" and any(h.get("date") == auj.isoformat() and h.get("type") == "longue"
                                        and (h.get("controle_claude") or {}).get("etat") == "refuse" for h in histo)
        cause = "refusée par Claude aujourd'hui" if refusee and not n else f"{n} essai(s) raté(s) aujourd'hui"
        morceaux.append(f"{t} : {cause}, arrêt jusqu'à "
                        + ("15 h" if maintenant.hour < LIMITE_RELECTURE and not vides else "demain")
                        + (" (quotas Gemini vides jusqu'à 9 h)" if vides else "")
                        + (f" — LA VIDÉO DU JOUR MANQUE : plan B de Claude (script_claude + {t} forcer)" if manque else ""))
    return " ; ".join(morceaux)


def a_produire(cfg: dict, histo: list[dict], maintenant: dt.datetime, type_voulu: str | None = None,
               epuises: set[str] | None = None) -> tuple[str, dt.date] | None:
    """(type, jour de sortie) de la vidéo à fabriquer maintenant, ou None."""
    auj = maintenant.date()
    demain = auj + dt.timedelta(days=1)
    actifs = [t for t in TYPES if not abandon(histo, t, maintenant)]
    ecartees = [h for t in TYPES for h in _retenues_trop_tard(histo, t, maintenant)]
    histo = [h for h in histo if all(h is not e for e in ecartees)]
    vides = [(j, heure(cfg, t), t) for t in actifs if type_voulu in (None, t)
             for j in jours_vides(cfg, histo, t, maintenant)]
    # la sortie la plus proche d'abord ; 11/12 (audit, directive 1) : la longue MANQUÉE d'hier (jour de secours) passe
    # APRÈS les vidéos d'aujourd'hui. Le 11/12, deux longues « pour le 10/12 » (70 min, tous les Gemini « flash »
    # épuisés) sont passées avant le Short du jour, écrit puis « vérifié » par un modèle « lite » : faits faux.
    # 12/12 : une longue déjà ratée aujourd'hui repasse APRÈS le Short du jour (directive 1 : le Short n'est jamais
    # rogné) ; sinon son nouvel essai prend les dernières demandes du jour et les deux sont perdus
    longue_ratee = any(h.get("type") == "longue" and h.get("date") == auj.isoformat() and h.get("statut") in RATE
                       for h in histo)
    vides.sort(key=lambda x: (0 if x[0] == auj else (1 if x[0] < auj else 2),
                              longue_ratee and x[0] == auj and x[2] == "longue", x))
    for jour, _, t in vides:
        # la sortie du jour passe toujours ; celle de demain attend des quotas frais s'il n'en reste pas assez
        if jour == auj:
            return t, jour
        if jour < auj:  # jour de secours : seulement avec assez de quotas (sinon elle ne ferait qu'affamer le reste)
            if manque_de_quotas(cfg, histo, t, maintenant, epuises) is None:
                return t, jour
            continue
        if jour == demain and not attend_sa_longue(cfg, histo, t, jour) \
                and manque_de_quotas(cfg, histo, t, maintenant, epuises) is None:
            return t, jour
    if not vides:
        return None
    # rab : seulement quand TOUTES les prochaines vidéos (longue et Short) sont prêtes
    if any(j <= demain for t in actifs for j in jours_vides(cfg, histo, t, maintenant)):
        return None
    # dans le rab, les longues passent avant tout (heures de visionnage) ; les Shorts prennent ce qui reste
    for jour, _, t in sorted(vides, key=lambda x: x[2] != "longue"):
        if attend_sa_longue(cfg, histo, t, jour):
            continue
        if pas_de_rab(cfg, histo, t, maintenant, epuises) is None:
            return t, jour
    return None


def avance(histo: list[dict], maintenant: dt.datetime) -> dict:
    """Vidéos déjà prêtes pour les jours suivants (après aujourd'hui)."""
    auj = maintenant.date().isoformat()
    return {t: len({j for h in histo if h.get("type", "short") == t and occupe(h)
                    for j in jours_occupes(h) if j > auj}) for t in TYPES}


def texte_avance(histo: list[dict], maintenant: dt.datetime) -> str:
    a = avance(histo, maintenant)
    return f"📅 D'avance : {a['short']} Short(s) sur 7, {a['longue']} longue(s) sur 3"


def etat_du_soir(cfg: dict, histo: list[dict], maintenant: dt.datetime) -> str:
    """Message Telegram de l'après-midi : ce qui sort ce soir est-il prêt ?"""
    auj = maintenant.date()
    j = auj.isoformat()
    lignes = [f"📺 Ce soir ({auj:%d/%m})"]
    for t, nom, e in (("longue", "Vidéo longue", "e"), ("short", "Short", "")):
        videos = [h for h in histo if h.get("type", "short") == t and occupe(h)
                  and (j in jours_occupes(h) or ((h.get("controle_claude") or {}).get("etat") == "en_attente"
                                                 and str(h.get("heure_prevue") or "").startswith(j)))]
        if t == "longue" and not videos and (not cfg["longue"].get("actif")
                                             or auj.weekday() not in cfg["longue"].get("jours", [])):
            continue
        h, m = heure(cfg, t)
        if not videos:
            lignes.append(f"❌ {nom} pas prêt{e} : nouveaux essais en cours")
        elif all((v.get("controle_claude") or {}).get("etat") == "en_attente" for v in videos):
            lignes.append(f"⏳ {nom} : en attente du contrôle de Claude")
        else:
            lignes.append(f"✅ {nom} prêt{e} ({h:02d}:{m:02d})")
    return "\n".join([*lignes, texte_avance(histo, maintenant)])


def fusionner_decisions(local: list[dict], distant: list[dict]) -> list[dict]:
    """Une décision de Claude prise PENDANT une fabrication ne doit pas être écrasée par l'historique de la
    fabrication (audit du 08/12 : date de sortie perdue, donc jour cru vide)."""
    decidees = {h["video_id"]: h for h in distant
                if h.get("video_id") and (h.get("controle_claude") or {}).get("etat") in ("valide", "refuse")}
    return [decidees[h["video_id"]] if h.get("video_id") in decidees
            and (h.get("controle_claude") or {}).get("etat") == "en_attente" else h for h in local]
