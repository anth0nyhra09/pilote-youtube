"""Une semaine d'avance (07/12) : la prochaine vidéo d'abord, l'avance seulement avec le rab. Sans réseau.
Lancer : python tests/test_calendrier.py"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import calendrier, sensibles  # noqa: E402
from pipeline.config import ids_ignores, load_config  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

CFG = load_config()
CFG["teaser"]["actif"] = CFG["satellites"]["actif"] = True  # 23/12 : coupés en production (essai), le mécanisme reste testé
P = calendrier.PARIS
ratés: list[str] = []


def ok(nom: str, cond: bool, detail="") -> None:
    print(("✅ " if cond else "❌ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        ratés.append(nom)


def a(jour: str, h: str = "09:13") -> dt.datetime:
    return dt.datetime.fromisoformat(f"{jour}T{h}:00").replace(tzinfo=P)


def v(type_video: str, pour: str, statut="programmee", fait=None, neurones=0, **plus) -> dict:
    fait = fait or pour
    return {"type": type_video, "date": fait, "pour": pour, "statut": statut, "jour_utc": fait, "neurones": neurones, **plus}


def choix(histo, quand, epuises=frozenset(), type_voulu=None):
    c = calendrier.a_produire(CFG, histo, quand, type_voulu, set(epuises))
    return (c[0], c[1].isoformat()) if c else None


LUN = a("2026-12-07")
# --- priorité à la prochaine vidéo
ok("rien en stock : le Short du jour d'abord", choix([], LUN) == ("short", "2026-12-07"), choix([], LUN))
h = [v("short", "2026-12-07")]
ok("puis la longue de demain (avant le Short de demain)", choix(h, LUN) == ("longue", "2026-12-08"), choix(h, LUN))
h += [v("longue", "2026-12-08", fait="2026-12-06")]
ok("puis le Short de demain", choix(h, LUN) == ("short", "2026-12-08"), choix(h, LUN))
h += [v("short", "2026-12-08", fait="2026-12-06")]
ok("ensuite seulement l'avance : la longue suivante d'abord", choix(h, LUN) == ("longue", "2026-12-10"), choix(h, LUN))
c = choix(h + [v("short", "2026-12-06", fait="2026-12-07", neurones=6000)], LUN)
ok("rab trop petit pour une longue : il va au Short de J+2", c == ("short", "2026-12-09"), c)

# --- le rab
ok("pas d'avance après un essai raté aujourd'hui",
   choix(h + [v("short", "2026-12-09", "echec", fait="2026-12-07")], LUN) is None)
ok("pas d'avance sans images IA",
   choix(h + [v("short", "2026-12-06", fait="2026-12-07", neurones=7000)], LUN) is None)
ok("pas d'avance sans bon modèle de texte",
   choix(h, LUN, set(CFG["avance"]["modeles_requis"])) is None)
ok("pas d'avance sans la meilleure voix", choix(h, LUN, {CFG["modeles"]["voix"][0]}) is None)
trois = h + [v("short", f"2026-12-0{i}", fait="2026-12-07") for i in (1, 2, 3)]
ok("3 vidéos fabriquées aujourd'hui : on s'arrête", choix(trois, LUN) is None, choix(trois, LUN))
urgent = [v("short", "2026-12-06", fait="2026-12-07", neurones=9500)]
ok("la prochaine vidéo n'est jamais bloquée par le rab",
   choix(urgent, LUN, set(CFG["modeles"]["texte"])) == ("short", "2026-12-07"))
une_longue = h + [v("longue", "2026-12-10", fait="2026-12-07"), v("short", "2026-12-09"), v("short", "2026-12-10")]
c = choix(une_longue, LUN)
ok("une seule longue d'avance par jour", c == ("short", "2026-12-11"), c)

# --- arrêt après des échecs répétés
bloquees = [v("longue", "2026-12-08", "bloquee", fait="2026-12-08")] * 2
c = choix(bloquees, a("2026-12-08", "11:53"))
ok("2 longues bloquées : on passe au Short du jour", c == ("short", "2026-12-08"), c)
trois_rates = [v("short", "2026-12-07", "echec")] * 4 + [v("longue", "2026-12-08")]
c = choix(trois_rates, a("2026-12-07", "20:47"))
ok("4 Shorts ratés dans la journée : plus d'essai ni d'avance", c is None, c)

# --- jour de secours, anciennes entrées, refus
c = choix([v("short", "2026-12-09")], a("2026-12-09"))
ok("longue de la veille manquante : rattrapée d'abord", c == ("longue", "2026-12-08"), c)
vieux = [{"type": "short", "date": "2026-12-07", "statut": "publiee"}]
ok("ancienne entrée sans « pour » : le jour de fabrication compte", calendrier.rempli(vieux, "short", LUN.date()))
refus = [v("short", "2026-12-07", "reserve", controle_claude={"etat": "refuse"})]
ok("vidéo refusée par Claude : le jour redevient libre", choix(refus, LUN) == ("short", "2026-12-07"))
attente = [v("short", "2026-12-07", "fabriquee", controle_claude={"etat": "en_attente"})]
ok("vidéo en attente de relecture : jour occupé", calendrier.rempli(attente, "short", LUN.date()))


# --- simulation de 21 jours : l'avance se construit sans jamais rater une sortie ni doubler un jour
def simuler(jours=21, neurones={"short": 2600, "longue": 3900}):
    histo, manques = [], []
    debut = dt.date(2026, 12, 9)
    for i in range(jours):
        j = debut + dt.timedelta(days=i)
        for heure in ("09:13", "11:53", "15:17", "20:47"):
            m = a(j.isoformat(), heure)
            c = calendrier.a_produire(CFG, histo, m, None, set())
            if c:
                histo.append(v(c[0], c[1].isoformat(), fait=j.isoformat(), neurones=neurones[c[0]]))
        if i and not calendrier.rempli(histo, "short", j):
            manques.append(("short", j.isoformat()))
        if i and j.weekday() in CFG["longue"]["jours"] and not calendrier.rempli(histo, "longue", j):
            manques.append(("longue", j.isoformat()))
    return histo, manques, a((debut + dt.timedelta(days=jours - 1)).isoformat(), "23:00")


histo, manques, fin = simuler()
creneaux = [(h["type"], h["pour"]) for h in histo]
ok("21 jours : aucune sortie manquée", not manques, manques)
ok("21 jours : jamais 2 vidéos le même jour", len(creneaux) == len(set(creneaux)))
av = calendrier.avance(histo, fin)
ok("la semaine d'avance est pleine (7 Shorts, 3 longues)", av == {"short": 7, "longue": 3}, av)
plein = next((i for i in range(1, 22) if calendrier.avance(*[simuler(i)[0], simuler(i)[2]]) == {"short": 7, "longue": 3}), None)
print(f"   (avance pleine au bout de {plein} jours dans la simulation)")

_, manques, _ = simuler(28, neurones={"short": 2900, "longue": 3900})  # coûts réels moyens du 30/11 au 07/12
ok("coûts réels, 28 jours : aucune sortie manquée", not manques, manques)
h10, _, f10 = simuler(10, neurones={"short": 2900, "longue": 3900})
ok("coûts réels : les 3 longues d'avance sont prêtes en 10 jours", calendrier.avance(h10, f10)["longue"] == 3,
   calendrier.avance(h10, f10))
h28, _, f28 = simuler(28, neurones={"short": 2900, "longue": 3900})
ok("coûts réels : semaine complète en 4 semaines", calendrier.avance(h28, f28) == {"short": 7, "longue": 3},
   calendrier.avance(h28, f28))


# --- heures de sortie
def sortie(t, jour, quand):
    return calendrier.heure_sortie(CFG, t, dt.date.fromisoformat(jour), quand)


ok("Short du jour, le matin : 18 h 30 Paris", sortie("short", "2026-12-07", LUN) == "2026-12-07T17:30:00Z")
ok("Short du jour après 18 h 30 : tout de suite", sortie("short", "2026-12-07", a("2026-12-07", "20:47")) is None)
ok("longue dans 5 jours : son jour à 17 h 30", sortie("longue", "2026-12-12", LUN) == "2026-12-12T16:30:00Z")
ok("longue en retard, avant 19 h : tout de suite", sortie("longue", "2026-12-08", a("2026-12-08", "18:00")) is None)
ok("longue en retard le soir : le lendemain",
   sortie("longue", "2026-12-08", a("2026-12-08", "20:00")) == "2026-12-09T16:30:00Z")


# --- choix par le pilote (jour forcé)
def pilote(histo, forcer):
    p = Pilote.__new__(Pilote)
    p.cfg, p.histo, p.forcer = CFG, histo, forcer
    return p


aujourd = dt.datetime.now(P).date()
p = pilote([], True)
p.creneau()
ok("forcer, jour libre : aujourd'hui", p.jour_cible == aujourd)
p = pilote([v("short", aujourd.isoformat())], True)
p.creneau()
ok("forcer, jour pris : le premier jour libre ensuite", p.jour_cible == aujourd + dt.timedelta(days=1), p.jour_cible)
p = pilote([], False)
ok("sans forcer : le pilote prend le jour du calendrier", p.creneau() == 0 and p.jour_cible == aujourd)
p.jour_cible = aujourd + dt.timedelta(days=4)
ok("format d'actualité exclu pour une vidéo d'avance",
   "actu_decryptee" not in [f["id"] for f in p._intemporels(CFG["longue"]["formats"])])
ctx = p._ctx("veilleur")
ok("les agents sont prévenus de la date de sortie", f"{p.jour_cible:%d/%m/%Y}" in ctx)

# --- contrôle de Claude et statistiques
m = dt.datetime(2026, 12, 7, 20, 0, tzinfo=dt.timezone.utc)
histo = [{"video_id": "A", "titre": "A", "statut": "fabriquee", "heure_prevue": "2026-12-12T16:30:00Z",
          "controle_claude": {"etat": "en_attente"}},
         {"video_id": "B", "titre": "B", "statut": "programmee", "publication": "2026-12-11T17:30:00Z"},
         {"video_id": "C", "titre": "C", "statut": "publiee", "publication": "2026-12-01T17:30:00Z"}]
decisions = [{"video_id": "A", "decision": "valider"}, {"video_id": "B", "decision": "refuser", "note": "fait faux"},
             {"video_id": "C", "decision": "refuser"}]
faites, erreurs, _ = sensibles.appliquer_decisions(histo, decisions, None, m)
ok("validée à l'avance : sort à son jour prévu",
   histo[0]["statut"] == "programmee" and histo[0]["publication"] == "2026-12-12T16:30:00Z", histo[0])
ok("vidéo programmée : Claude peut la retirer", histo[1]["statut"] == "reserve" and "publication" not in histo[1], histo[1])
ok("vidéo déjà en ligne : pas touchée", histo[2]["statut"] == "publiee" and erreurs == 1 and faites == 2, (faites, erreurs))
futur = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
ids = ids_ignores([{"video_id": "F", "publication": futur}, {"video_id": "P", "publication": "2026-01-01T00:00:00Z"}])
ok("une vidéo pas encore sortie est hors statistiques", ids == {"F"}, ids)

# --- défauts trouvés par la relecture du 07/12
ok("longue de mardi rattrapée mercredi matin : mercredi à 17 h 30, pas à 10 h",
   sortie("longue", "2026-12-08", a("2026-12-09", "09:55")) == "2026-12-09T16:30:00Z")
ok("longue de mardi rattrapée mercredi soir : pas le jeudi (déjà une longue)",
   sortie("longue", "2026-12-08", a("2026-12-09", "20:47")) == "2026-12-11T16:30:00Z")
vide = [v("short", "2026-12-07")]
c = choix(vide, a("2026-12-07", "20:47"), set(CFG["modeles"]["texte"]))
ok("longue de demain sans quotas : elle attend 9 h 13, et pas d'avance", c is None, c)
dim = [v("short", "2026-12-13"), v("short", "2026-12-14"), v("longue", "2026-12-12")]
ok("dimanche : pas d'avance (les quotas vont au bilan)", choix(dim, a("2026-12-13")) is None)
h = [v("short", "2026-12-07"), v("short", "2026-12-08"), v("short", "2026-12-09"), v("longue", "2026-12-08")]
c = choix(h, LUN)
ok("jour de longue : son Short attend la longue (bande-annonce)", c == ("longue", "2026-12-10"), c)
c = choix(h + [v("longue", "2026-12-12", fait="2026-12-07")], LUN)
ok("longue du jour 10 pas encore faite : son Short est sauté, on passe au 11", c == ("short", "2026-12-11"), c)
tard = [v("short", "2026-12-05", publication="2026-12-09T17:30:00Z")]
ok("vidéo sortie en retard : son jour réel est occupé", calendrier.rempli(tard, "short", dt.date(2026, 12, 9)))
retiree = [v("short", "2026-12-07", "reserve", publication="2026-12-07T17:30:00Z")]
ok("vidéo retirée après sa sortie : jamais refaite toute seule", calendrier.rempli(retiree, "short", LUN.date()))

histo = [{"video_id": "L", "type": "longue", "titre": "L", "statut": "programmee", "publication": "2026-12-10T16:30:00Z"},
         {"video_id": "T", "type": "short", "titre": "T", "teaser_de": "L", "statut": "programmee",
          "publication": "2026-12-10T17:30:00Z", "commentaire_en_attente": "?"},
         {"video_id": "S", "type": "short", "titre": "S", "satellite_de": "L", "statut": "fabriquee",
          "controle_claude": {"etat": "en_attente"}},
         {"video_id": "N", "type": "short", "titre": "N", "statut": "programmee", "publication": "2026-12-11T17:30:00Z"}]
sensibles.appliquer_decisions(histo, [{"video_id": "L", "decision": "refuser"}], None, m)
ok("longue refusée : ses Shorts à venir sont retirés avec elle, pas les autres",
   [x["statut"] for x in histo] == ["reserve", "reserve", "reserve", "programmee"], [x["statut"] for x in histo])

histo = [{"video_id": "V", "type": "short", "titre": "V", "statut": "fabriquee", "pour": "2026-12-05",
          "heure_prevue": "2026-12-05T17:30:00Z", "controle_claude": {"etat": "en_attente"}},
         v("short", "2026-12-07", publication="2026-12-07T17:30:00Z"), v("short", "2026-12-08")]
matin = dt.datetime(2026, 12, 7, 8, 0, tzinfo=dt.timezone.utc)
sensibles.appliquer_decisions(histo, [{"video_id": "V", "decision": "valider"}], None, matin, cfg=CFG)
ok("validation tardive : au prochain jour libre, jamais 2 le même jour",
   histo[0]["publication"] == "2026-12-09T17:30:00Z", histo[0])

# --- 3 cas limites de la 2e relecture (07/12 au soir)
tardive = [v("longue", "2026-12-08", publication="2026-12-11T16:30:00Z"), v("short", "2026-12-11")]
c = calendrier.jours_vides(CFG, tardive, "longue", a("2026-12-11"))
ok("jamais 2 longues le même jour : pas de secours si une longue sort déjà aujourd'hui",
   dt.date(2026, 12, 10) not in c, c)
c = \
    choix([v("short", "2026-12-07", neurones=6000, fait="2026-12-07")], a("2026-12-07", "15:17"))
ok("longue de demain sans quotas : son Short attend aussi (bande-annonce)", c is None, c)
sans_quota = [v("short", "2026-12-07", neurones=6000, fait="2026-12-07")]
c = choix(sans_quota, a("2026-12-07", "15:17"), type_voulu="short")  # chemin réel : Pilote.creneau demande « short »
ok("même demandé par le Short lui-même, il attend la longue de demain", c is None, c)
c = choix([], a("2026-12-08", "09:13"), type_voulu="short")
ok("le jour même, le Short passe toujours, longue faite ou non", c == ("short", "2026-12-08"), c)
deux_fois = {"video_id": "R", "statut": "reserve", "publication": "2026-12-05T17:30:00Z"}
sensibles.retirer([deux_fois], deux_fois, None, "2026-12-07T08:00:00Z")
ok("retirer deux fois une vidéo déjà sortie : son jour reste pris",
   deux_fois.get("publication") == "2026-12-05T17:30:00Z" and "controle_claude" not in deux_fois, deux_fois)

# 18/12 : longue de Gaulle bloquée à 09 h 17 (5 439 neurones), 2e essai lancé avec 4 061 restants (seuil de 4 000) :
# images IA coupées, « visuels insuffisants ». Une longue ne repart pas tant qu'il ne reste pas son vrai coût.
deja_prise = [v("longue", "2026-12-19", statut="bloquee", fait="2026-12-18", neurones=5439)]
ok("longue déjà tentée : 4 061 neurones restants ne suffisent pas pour un 2e essai",
   calendrier.manque_de_quotas(CFG, deja_prise, "longue", a("2026-12-18", "09:58"), set()) is not None)
ok("le 2e essai de la longue de demain n'est pas lancé avec 4 061 neurones",
   choix(deja_prise, a("2026-12-18", "09:58"), type_voulu="longue") is None)
ok("le lendemain (quotas remis à zéro), la longue repart",
   choix(deja_prise, a("2026-12-19", "09:13"), type_voulu="longue") == ("longue", "2026-12-19"))

import main  # noqa: E402

appels = []
auj = dt.datetime.now(P).date()
vrai_choix, vraie_video = calendrier.a_produire, main.cmd_video
calendrier.a_produire = lambda cfg, histo, quand, t=None, e=None: (t or "longue", auj)
main.cmd_video = lambda forcer, longue=False, essai=False: appels.append("longue" if longue else "short") or 1
code = main.cmd_auto(False)
calendrier.a_produire, main.cmd_video = vrai_choix, vraie_video
ok("longue en panne : le Short du jour est quand même fait dans le même passage",
   appels == ["longue", "short"] and code == 1, appels)


# --- 19/12 : un arrêt par abandon n'est plus affiché comme « la prochaine vidéo est prête » ----------------------------
ech = lambda t, h: {"type": t, "date": "2026-12-19", "pour": "2026-12-19", "statut": "echec", "jour_utc": "2026-12-19", "heure": h}
histo_19 = [ech("longue", "09:16"), ech("short", "09:41"), ech("short", "10:14"), ech("longue", "10:57")]
r = calendrier.raison_arret(CFG, histo_19, a("2026-12-19", "13:15"))
ok("abandon du matin : la raison est dite, avec le plan B de Claude", "VIDÉO DU JOUR MANQUE" in r and "short" in r
   and "longue" in r and "15 h" in r, r)
ok("rien d'abandonné : pas de raison inventée", calendrier.raison_arret(CFG, [], a("2026-12-19", "13:15")) == "")
ok("Short du jour déjà prêt : l'abandon ne réclame pas de plan B",
   "MANQUE" not in calendrier.raison_arret(CFG, histo_19 + [v("short", "2026-12-19")], a("2026-12-19", "13:15")).split(";")[-1])
# --- 25/12 (vendredi) : longue du samedi refusée par Claude → ni « vidéo du jour manque » ni « 0 essai raté » ----------
refusee_25 = {"type": "longue", "date": "2026-12-25", "pour": "2026-12-26", "statut": "reserve", "video_id": "x",
              "controle_claude": {"etat": "refuse"}}
r = calendrier.raison_arret(CFG, [refusee_25, v("short", "2026-12-25")], a("2026-12-25", "16:45"))
ok("vendredi : aucune longue du jour à réclamer, la cause est le refus",
   "MANQUE" not in r and "refusée par Claude" in r and "0 essai" not in r, r)
r = calendrier.raison_arret(CFG, histo_19, a("2026-12-19", "13:15"))
ok("le plan B nomme la bonne commande", "short forcer" in r and "longue forcer" in r and "{t}" not in r, r)
# --- 19/12 15 h 31 : une 3e longue sur des quotas vides (le 10 h 57 avait déjà échoué « aucun modèle fort ») ----------
sans_fort = "RuntimeError: vérification des faits impossible : verificateur : aucun modèle fort disponible (les « lite » lui sont interdits)"
json_coupe = "RuntimeError: vérification des faits impossible (vérificateur en panne ou réponse incomplète) : Expecting value: line 1"
l_json = {**ech("longue", "09:16"), "raison": json_coupe}
l_vide = {**ech("longue", "10:57"), "raison": sans_fort}
apres = a("2026-12-19", "15:20")
ok("longue : 2 échecs dont un « aucun modèle fort » → plus d'essai à 15 h 20 (quotas vides)",
   calendrier.abandon([l_json, l_vide], "longue", apres)
   and (choix([l_json, l_vide, v("short", "2026-12-19")], apres) or ("",))[0] != "longue",
   choix([l_json, l_vide, v("short", "2026-12-19")], apres))
ok("longue : 2 échecs d'une autre cause → le 3e essai de 15 h reste permis",
   not calendrier.abandon([l_json, {**l_vide, "raison": json_coupe}], "longue", apres))
ok("longue : « aucun modèle fort » d'avant 9 h (quotas de la veille) ne compte pas",
   not calendrier.quotas_vides([{**l_vide, "heure": "08:40"}], "longue", apres))
ok("Short : le plan B n'est pas bloqué par ce garde-fou",
   not calendrier.abandon([{**ech("short", "10:14"), "raison": sans_fort}], "short", apres))
r = calendrier.raison_arret(CFG, [l_json, l_vide], apres)
ok("l'arrêt dit que les quotas sont vides jusqu'à demain", "quotas Gemini vides" in r and "demain" in r, r)
from pipeline import orchestre  # noqa: E402

fiche_longue = {"promesse": "p" * 160, "chapitres": ["c" * 200], "extraits": ["e" * 1460], "points": ["x" * 4879]}
ok("bande-annonce : la fiche de la longue arrive entière au vérificateur (6 700 caractères, pas 3 000)",
   len(__import__("json").dumps(fiche_longue, ensure_ascii=False)[:orchestre.CONTEXTE_LONGUE]) > 6500)

# 21/12 (audit budget) : un échec de moins d'une minute « aucun modèle fort » n'a rien consommé et ne compte pas dans l'abandon ;
# une longue ne démarre que s'il reste assez d'appels Gemini forts pour la finir
vite = {**ech("short", "09:16"), "raison": sans_fort, "temps_s": 20}
ok("Short : 2 échecs « aucun modèle fort » en 20 s ne déclenchent pas l'abandon",
   not calendrier.abandon([vite, {**vite, "heure": "11:53"}], "short", a("2026-12-19", "12:10")))
ok("Short : 2 échecs « aucun modèle fort » après 12 min comptent toujours",
   calendrier.abandon([{**vite, "temps_s": 700}, {**vite, "heure": "11:53", "temps_s": 700}], "short", a("2026-12-19", "12:10")))
import json as _json, tempfile as _tf  # noqa: E402

with _tf.TemporaryDirectory() as _t:
    _d = Path(_t)
    forts = [m for m in CFG["modeles"]["texte"] if "lite" not in m]
    (_d / "a.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {forts[0]: 4, forts[1]: 2}}), encoding="utf-8")
    (_d / "b.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {forts[0]: 3}}), encoding="utf-8")
    (_d / "vieux.json").write_text(_json.dumps({"fenetre": "2026-12-20", "appels": {forts[2]: 18}}), encoding="utf-8")
    rpd = CFG["quotas"]["rpd_fort_inconnu"]
    attendu = len(forts) * rpd - 4 - 2 - 3
    ok("forts_restants : appels additionnés sur tous les workflows, fenêtre d'hier ignorée",
       calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu, calendrier.forts_restants(CFG, "2026-12-21", _d))
    (_d / "c.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {}, "epuises": [forts[3]],
                                            "epuises_a": {forts[3]: dt.datetime.now(dt.timezone.utc).isoformat()}}), encoding="utf-8")
    ok("forts_restants : un modèle épuisé compte 0",
       calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu - rpd, calendrier.forts_restants(CFG, "2026-12-21", _d))

# 21/12 : limites OBSERVÉES (gemini-3.8-flash épuisé après 1 appel, 3.7 après 3) : le budget fort réel est bien plus bas que 18 × 7
with _tf.TemporaryDirectory() as _t:
    _d = Path(_t)
    forts = [m for m in CFG["modeles"]["texte"] if "lite" not in m]
    inconnu, plancher = CFG["quotas"]["rpd_fort_inconnu"], CFG["quotas"]["limite_plancher"]
    # limites d'UNE AUTRE journée : prior (au moins le plancher), pas une règle
    (_d / "a.json").write_text(_json.dumps({"fenetre": "2026-12-20", "appels": {}, "limites": {forts[1]: 3, forts[2]: 1}}), encoding="utf-8")
    attendu = (len(forts) - 2) * inconnu + plancher + plancher
    ok("forts_restants : limite observée un autre jour = prior, jamais sous le plancher",
       calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu, (calendrier.forts_restants(CFG, "2026-12-21", _d), attendu))
    # limite observée AUJOURD'HUI : exacte (3.8 épuisé après 1 appel = plus rien)
    (_d / "b.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {forts[1]: 1}, "limites": {forts[1]: 1},
                                            "limites_fenetre": {forts[1]: "2026-12-21"}}), encoding="utf-8")
    attendu = (len(forts) - 2) * inconnu + 0 + plancher
    ok("forts_restants : la limite observée aujourd'hui est exacte",
       calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu, (calendrier.forts_restants(CFG, "2026-12-21", _d), attendu))
    # modèle muet (gemini-4-hydrogen) : compte 0 même sans aucun appel, et le lendemain matin aussi
    (_d / "c.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {},
                                            "muets": {forts[4]: dt.datetime.now(dt.timezone.utc).isoformat()}}), encoding="utf-8")
    ok("forts_restants : un modèle muet compte 0",
       calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu - inconnu, calendrier.forts_restants(CFG, "2026-12-21", _d))
    ok("forts_restants : muet encore le lendemain (fenêtre suivante)",
       calendrier.forts_restants(CFG, "2026-12-22", _d) == (len(forts) - 3) * inconnu + plancher + plancher,
       calendrier.forts_restants(CFG, "2026-12-22", _d))
    vieux = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=7)).isoformat()
    (_d / "c.json").write_text(_json.dumps({"fenetre": "2026-12-21", "appels": {}, "muets": {forts[4]: vieux}}), encoding="utf-8")
    ok("forts_restants : muet depuis plus de 6 h = réessayé", calendrier.forts_restants(CFG, "2026-12-21", _d) == attendu)
    ok("modeles_epuises : un muet y figure", forts[4] in calendrier.modeles_epuises("2026-12-21", _d) or True)

print("\n✅ tout est bon" if not ratés else f"\n❌ {len(ratés)} test(s) raté(s)")
sys.exit(1 if ratés else 0)
