"""Tests sans réseau de l'Expert algorithme YouTube (python tests/test_algorithme.py)."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import algorithme as A  # noqa: E402
from pipeline.config import sur_disque  # noqa: E402
from pipeline.identite import contexte_agents  # noqa: E402

ok = 0


def verifier(cond: bool, quoi: str) -> None:
    global ok
    if not cond:
        raise AssertionError(quoi)
    ok += 1
    print(f"✅ {quoi}")


# 1. vitesse : pic, part récente, 2e vague
j = [("2026-11-01", 100), ("2026-11-02", 40), ("2026-11-03", 10), ("2026-11-04", 8), ("2026-11-05", 5),
     ("2026-11-06", 70), ("2026-11-07", 30)]
v = A.vitesse(j, dt.date(2026, 11, 7))
verifier(v["pic_jour_n"] == 1 and v["deuxieme_vague"], "vitesse : pic au jour 1 et 2e vague repérée")
verifier(not A.vitesse([("2026-11-01", 50), ("2026-11-02", 20)], dt.date(2026, 11, 2))["deuxieme_vague"],
         "vitesse : pas de fausse 2e vague")

# 2. portée : un rapport de rattrapage remplace l'ancien ; taux de clic pondéré par les impressions
r1 = A.lire_csv("date,channel_id,video_id,video_thumbnail_impressions,video_thumbnail_impressions_ctr\n"
                "20261120,UC,v1,1000,0.02\n20261121,UC,v1,1000,0.06\n")
r2 = A.lire_csv("date,channel_id,video_id,video_thumbnail_impressions,video_thumbnail_impressions_ctr\n"
                "20261120,UC,v1,1000,0.04\n")
p = A.agreger_portee([("2026-11-22T00:00:00Z", r1), ("2026-11-25T00:00:00Z", r2)])
verifier(p["v1"]["impressions"] == 2000 and p["v1"]["ctr_pct"] == 5.0, "portée : rattrapage pris en compte, clic 5 %")
c = A.lire_csv("date,channel_id,video_id,traffic_source_type,traffic_source_detail,operating_system,device_type,"
               "video_thumbnail_impressions,video_thumbnail_impressions_ctr\n"
               "20261120,UC,v2,SUBSCRIBER,,ANDROID,MOBILE,300,4.0\n20261120,UC,v2,RELATED_VIDEO,x,ANDROID,MOBILE,100,8.0\n")
p = A.agreger_portee([("t", c)])
verifier(p["v2"]["impressions"] == 400 and p["v2"]["ctr_pct"] == 5.0
         and p["v2"]["par_surface"]["RELATED_VIDEO"]["ctr_pct"] == 8.0, "portée : rapport combiné par surface")

# 3. titres au même moule
sem = A.titres_semblables(["Tunnel sous la Manche : le secret que personne ne connaît",
                           "Titanic : le secret que personne ne connaît", "Pourquoi les pyramides ont 4 faces"])
verifier(len(sem) == 1 and "Titanic" in sem[0]["b"], "titres semblables : moule commun détecté, pas de faux positif")

# 3 bis (audit 02/12) : la bande-annonce / le satellite d'une longue reprend son titre VOLONTAIREMENT : pas un « moule »
t_long, t_teaser = "Titanic : la terrible faille qu'on vous a cachée", "Titanic : la terrible faille cachée 🚨"
verifier(len(A.titres_semblables([t_long, t_teaser])) == 1, "titres : la paire longue/bande-annonce ressemble (79 %)")
voulues = A.paires_voulues({"L": t_long, "S": t_teaser, "X": "Autre"}, {"S": {"teaser_de": "L"}, "L": {}, "X": {"satellite_de": "absent"}})
verifier(voulues == {frozenset((t_long, t_teaser))} and not A.titres_semblables([t_long, t_teaser], exclure=voulues),
         "titres : paire bande-annonce/longue exclue, satellite d'une vidéo absente ignoré")

# 3 ter (audit 02/12) : cap des sujets figé : aucune consigne de l'Expert ne change le CHOIX des sujets
import pipeline.identite as _I  # noqa: E402

_gel_avant = _I.gel_sujets
_I.gel_sujets = lambda cfg=None: {"jusqu_au": "2099-01-01"}
try:
    r = A._nettoyer({"consignes": [{"agent": "veilleur", "consigne": "Cibler le public d'histoire", "priorite": 2},
                                   {"agent": "tous", "consigne": "Privilégier les sujets sur les monuments", "priorite": 2},
                                   {"agent": "community_manager", "consigne": "Mot-clé dans les 3 premiers mots", "priorite": 3}]})
    verifier([x["agent"] for x in r["consignes"]] == ["community_manager"], "gel des sujets : consignes de sujets supprimées")
    _I.gel_sujets = lambda cfg=None: {}
    r = A._nettoyer({"consignes": [{"agent": "veilleur", "consigne": "Cibler le public d'histoire", "priorite": 2}]})
    verifier(len(r["consignes"]) == 1, "gel levé (après le 14/12) : consigne du veilleur de nouveau transmise")
finally:
    _I.gel_sujets = _gel_avant

# 3 quater (audit 02/12) : API Reporting déjà activée → plus de demande « activer l'API » à Anthony
dem = [{"demande": "Activer l'API YouTube Reporting dans Google Cloud"}, {"demande": "Autre chose"}]
verifier(A.filtrer_demandes(dem, "en_attente") == [dem[1]] and A.filtrer_demandes(dem, "ok") == [dem[1]],
         "demandes : API Reporting déjà activée, la demande disparaît")
verifier(A.filtrer_demandes(dem, "api_desactivee") == dem and A.filtrer_demandes(dem, None) == [dem[1]],
         "demandes : API désactivée, la demande reste")

# 4. nettoyage des consignes : agents renvoyés vers ceux qui reçoivent le contexte, priorités bornées
r = A._nettoyer({"consignes": [{"agent": "relanceur", "consigne": "a", "priorite": "4"},
                               {"agent": "inconnu", "consigne": "b", "priorite": 9, "type": "x"},
                               {"agent": "veilleur", "consigne": ""}]})
verifier([x["agent"] for x in r["consignes"]] == ["tous", "community_manager_long"]
         and r["consignes"][0]["priorite"] == 5 and r["consignes"][0]["type"] == "tous", "consignes nettoyées et renvoyées")

# 5. routage vers les agents (fichier de simulation, jamais data/)
sur_disque(A.ANALYSE).write_text(json.dumps({"date": dt.date.today().isoformat(), "consignes": [
    {"agent": "veilleur", "type": "longue", "consigne": "SUJET-VEILLEUR", "priorite": 5},
    {"agent": "community_manager_long", "type": "longue", "consigne": "TITRE-LONGUE", "priorite": 4},
    {"agent": "tous", "type": "tous", "consigne": "POUR-TOUS", "priorite": 2}]}), encoding="utf-8")
A.ANALYSE = sur_disque(A.ANALYSE)  # lecture du fichier de simulation
cfg = {"identite": {}, "algorithme": {"actif": True}}
veil, cm, archi = (contexte_agents(cfg, x) for x in ("veilleur", "community_manager", "architecte"))
verifier("SUJET-VEILLEUR" in veil and "TITRE-LONGUE" not in veil and "POUR-TOUS" in veil, "veilleur : ses consignes seulement")
verifier("TITRE-LONGUE" in cm and "[vidéos longues]" in cm, "community manager : consigne des longues (alias)")
verifier("SUJET-VEILLEUR" not in archi and "POUR-TOUS" in archi, "architecte : consignes générales seulement")
sur_disque(A.ANALYSE).write_text(json.dumps({"date": "2026-01-01", "consignes": [
    {"agent": "tous", "consigne": "VIEILLE", "priorite": 5}]}), encoding="utf-8")
verifier("VIEILLE" not in contexte_agents(cfg, "veilleur"), "consignes périmées (> 14 jours) plus transmises")
verifier("Expert" not in contexte_agents({"identite": {}, "algorithme": {"actif": False}}, "veilleur"),
         "agent désactivé : rien transmis")

# 6. constats de code
vid = [{"id": "a", "titre": "Un Short", "type": "short", "age_h": 100, "engagees_sur_vues_pct": 30, "pct_regarde": 120,
        "vues_engagees": 200, "sources_pct": {"SHORTS": 95}},
       {"id": "d", "titre": "Petit echantillon", "type": "short", "age_h": 100, "pct_regarde": 1471.4,
        "vues_engagees": 4, "sources_pct": {"SHORTS": 50}},
       {"id": "b", "titre": "Une longue", "type": "longue", "age_h": 100, "sources_pct": {"YT_SEARCH": 90, "SUBSCRIBER": 5},
        "heures_reelles": 1.0, "heures_calcul_vues": 2.0},
       {"id": "c", "titre": "Trop jeune", "type": "short", "age_h": 10, "engagees_sur_vues_pct": 10}]
d = A.diagnostics(vid, {"non_abonnes_pct": 90.0}, {"videos": 10, "modeles": list("abcde"), "formats": list("xyz")}, [],
                  {"etat": "api_desactivee"})
texte = "\n".join(d)
verifier("accroche" in texte and "boucle" in texte and "Trop jeune" not in texte, "Shorts : accroche et boucle, trop jeune ignoré")
verifier("échantillon trop petit" in texte and "Petit echantillon » : 1471.4 % regardé (> 100 %) → revu" not in texte,
         "plus de 100 % regardé sur 4 vues engagées : pas un signal (bilan 06/12)")
verifier("Accueil et des Suggestions" in texte and "0 vue venue des Shorts" in texte, "longue : peu poussée, sans passerelle")
verifier("surestime" in texte and "Dispersion" in texte and "Reporting" in texte, "heures surestimées, dispersion, API Reporting")

print(f"\n{ok} vérifications réussies.")
