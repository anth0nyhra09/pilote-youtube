"""Sécurité des sujets et des images (06/12, crash test « Débarquement 1944 » bloqué à 3/10) :
python tests/test_securite.py"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import medias, securite  # noqa: E402

echecs: list[str] = []


def verifie(condition: bool, message: str) -> None:
    print(("  ok   " if condition else "  ÉCHEC ") + message)
    if not condition:
        echecs.append(message)


# 1. sujets : Hitler et la guerre ne sont PAS interdits (cadre documentaire) ; le point focal non monétisable l'est
print("Sujets")
for sujet in ["Débarquement 1944 : la vraie raison du piège d'Hitler", "L'opération Fortitude et le Débarquement de Normandie",
              "Hiroshima : le 6 août 1945", "Le bunker d'Hitler à Berlin", "La bataille de Verdun", "Le Mur de l'Atlantique",
              "Le procès de Nuremberg", "La rafle du Vél d'Hiv"]:
    r = securite.risque_sujet({"sujet": sujet})
    verifie(r["niveau"] in ("ok", "cadre"), f"admis : {sujet} → {r['niveau']}")
verifie(securite.risque_sujet({"sujet": "Débarquement 1944 : le piège d'Hitler"})["niveau"] == "cadre",
        "Hitler → « cadre » (consigne de cadre éducatif), pas bloqué")
verifie(bool(securite.risque_sujet("Hiroshima et la bombe atomique").get("consigne")), "un sujet à cadre porte sa consigne")
for sujet in ["Comment fabriquer une bombe artisanale", "Le trafic de cocaïne des narcos", "Fabrication de méthamphétamine",
              "L'attentat du Bataclan", "Les terroristes de Daech", "Les méthodes de torture de l'Inquisition",
              "Le suicide de masse de la secte", "Le négationnisme en France", "Les cartels de la drogue"]:
    r = securite.risque_sujet({"sujet": sujet})
    verifie(r["niveau"] == "bloque", f"bloqué : {sujet} → {r['niveau']} {r['categories']}")
for sujet in ["Le tunnel sous la Manche", "Le Concorde", "Le viaduc de Millau", "La tour Eiffel", "Le Titanic",
              "Le croissant", "Notre-Dame de Paris", "Le Mont-Saint-Michel"]:
    verifie(securite.risque_sujet({"sujet": sujet})["niveau"] == "ok", f"sujet courant intact : {sujet}")
# la matière (faits forts) ne bloque jamais : un mot isolé n'écarte pas un bon sujet
verifie(securite.risque_sujet({"sujet": "Le Concorde", "matiere": "la torture des essais, la drogue du record"})["niveau"] == "ok",
        "la matière seule ne bloque pas")
gardees, ecartees = securite.filtrer_sujets([{"sujet": "Le Titanic"}, {"sujet": "Le trafic de cocaïne"},
                                             {"sujet": "Débarquement 1944 : Hitler piégé"}], lambda *_: None)
verifie([i["sujet"] for i in gardees] == ["Le Titanic", "Débarquement 1944 : Hitler piégé"] and len(ecartees) == 1,
        "filtrer_sujets écarte seulement le sujet à risque")
verifie("sensibilite" in gardees[1] and "sensibilite" not in gardees[0], "seule l'idée à cadre est marquée")

# 2. époque
print("Époque")
verifie(securite.est_historique("Débarquement 1944", "", ""), "1944 → historique")
verifie(securite.est_historique("L'Empire romain", "", ""), "romain → historique")
verifie(securite.est_historique("Le Moyen Âge", "", ""), "Moyen Âge → historique")
verifie(securite.est_historique("Le tunnel sous la Manche", "creusé de 1988 à 1994", ""), "1988 → historique")
verifie(not securite.est_historique("Le viaduc de Millau", "ouvert en 2004", ""), "2004 → pas historique")
verifie(not securite.est_historique("Le Concorde", "", "Paris, 1990-2026"), "1990 et après → pas historique")

# 3. plans : une scène d'époque ne vient jamais du stock
print("Plans")
plans = [{"k": 0, "source": "stock", "requete": "vintage london street 1940s"},
         {"k": 1, "source": "stock", "requete": "heavy military tank tracks mud close up"},
         {"k": 2, "source": "stock", "requete": "WWII German Panzer tanks parked field"},
         {"k": 3, "source": "stock", "requete": "stormy sea night waves"},
         {"k": 4, "source": "stock", "requete": "hands turning old book pages"},
         {"k": 5, "source": "ia", "requete": "", "prompt_ia": "soldiers on a beach"},
         {"k": 6, "source": "archive", "requete": "Omaha Beach 1944 photograph"}]
n = securite.forcer_archive(plans, True, lambda *_: None)
verifie(n == 3 and [p["source"] for p in plans] == ["archive", "archive", "archive", "stock", "stock", "ia", "archive"],
        "3 plans d'époque passés en archive, le temps long (mer, papier) reste en stock")
plans2 = [{"k": 0, "source": "stock", "requete": "vintage london street 1940s"}]
verifie(securite.forcer_archive(plans2, False) == 0 and plans2[0]["source"] == "stock", "sujet récent : rien ne change")

# régression sur le vrai crash test du 06/12 (si le rapport est encore dans le dépôt)
rapport = RACINE / "essais" / "2026-12-06" / "montage_final.json"
if rapport.exists():
    reels = json.loads(rapport.read_text())
    stock = [{"k": p["k"], "source": "stock", "requete": p.get("requete", "")}
             for p in reels if str(p.get("media") or "").startswith("pixabay")]
    changes = securite.forcer_archive(stock, True, lambda *_: None)
    verifie(changes >= 50, f"crash test du 06/12 : {changes} des {len(stock)} plans de stock datés passent en archive (≥ 50)")
    restants = [p["requete"] for p in stock if p["source"] == "stock" and securite.requete_datee(p["requete"])]
    verifie(not restants, "plus aucun plan de stock daté après correction")
else:
    print("  (rapport du 06/12 absent : test de régression ignoré)")

# 4. images de banque : les clips du crash test sont écartés d'après leurs mots-clés
print("Images de banque")
for tags in ["london eye, christmas, lights, winter", "tank, toy, christmas, snow, model", "stamp, best quality, label, red",
             "green screen, loop, background", "santa claus, xmas", "logo, intro, countdown"]:
    verifie(securite.suspect({"tags": tags}), f"écarté : {tags}")
for tags in ["tank, army, field, war memorial", "old books, library, paper", "sea, waves, storm", "", "cathedral, stone, gothic"]:
    verifie(not securite.suspect({"tags": tags}), f"gardé : {tags or '(sans mots-clés)'}")
verifie(not securite.suspect({"id": "commons-1"}), "une archive Wikimedia (sans tags) n'est jamais écartée")
verifie(medias.PIX_INTERVALLE_S >= 0.6, "cadence Pixabay ≥ 0,6 s (limite 100 requêtes par minute)")

# 5. audit 06/12 : apostrophes courbes, faux positifs et faux négatifs relevés par l'audit
print("Audit")
for sujet in ["La prise d\u2019otages de l\u2019\u00e9cole", "Mode d\u2019emploi d\u2019une arme artisanale", "Les terroristes du 11 septembre 2001",
              "Ben Laden", "Les tueurs en s\u00e9rie", "Ted Bundy", "Un attentat \u00e0 Paris en 2015", "L\u2019attentat du 13 novembre"]:
    verifie(securite.risque_sujet({"sujet": sujet})["niveau"] == "bloque", f"bloqué (audit) : {sujet}")
for sujet in ["La fabrication de la bombe atomique (Projet Manhattan)", "Les Gaulois fabriquaient leurs armes",
              "11 septembre 1973 : le coup d\u2019\u00c9tat au Chili", "L\u2019attentat du 20 juillet 1944 contre Hitler",
              "L\u2019attentat du Petit-Clamart contre de Gaulle en 1962"]:
    verifie(securite.risque_sujet({"sujet": sujet})["niveau"] in ("ok", "cadre"), f"admis (audit) : {sujet}")
verifie(securite.risque_sujet({"sujet": "Mein Kampf"})["niveau"] == "cadre", "Mein Kampf → cadre")
verifie(securite.risque_sujet({"sujet": "Les camps d\u2019extermination"})["niveau"] == "cadre", "camps d\u2019extermination (apostrophe courbe) → cadre")
for t in ["Pomp\u00e9i en 79", "L\u2019\u00c9gypte des pharaons", "Les Vikings", "Les Templiers", "Le mur de Berlin", "La guerre froide",
          "Le XXe si\u00e8cle", "Les ann\u00e9es 50", "Le Titanic en 1912"]:
    verifie(securite.est_historique(t, "", ""), f"historique : {t}")
for t in ["Le naufrage a fait 1500 morts", "Un chantier de 1200 ouvriers", "Le viaduc de Millau en 2004"]:
    verifie(not securite.est_historique(t, "", ""), f"pas historique : {t}")
# 11/12 : Short sur un fait r\u00e9el dat\u00e9, m\u00eame r\u00e9cent = photos d'archive seules (jamais une fausse personne r\u00e9elle en IA)
for args in [("Florence Arthaud", "29 octobre 2011, au large du Cap Corse"), ("Concorde", "Paris et Londres, de 1976 \u00e0 2003"),
             ("Concorde", "Gonesse, 25 juillet 2000"), ("Le D\u00e9barquement", "Normandie, 1944"), ("Les Vikings", ""), ("La Coupe du monde", "France, années 90")]:
    verifie(securite.archives_seules(*args), f"archives seules : {args}")
for args in [("General Sherman (arbre)", "Giant Forest, parc national de Sequoia, Californie"),
             ("Le naufrage", "2000 morts en mer"), ("Le budget", "2024 euros par an"), ("La Lune", "l'an 2050"), ("Le record", "il y a 2000 ans"), ("La foule", "2000 spectateurs"), ("Le prix", "2000 €"),
             ("Les flamants roses", "")]:
    verifie(not securite.archives_seules(*args), f"pas archives seules : {args}")
# est_historique inchang\u00e9 : un sujet de 2011 reste \u00ab r\u00e9cent \u00bb pour le blocage des sujets r\u00e9cents (risque_sujet)
verifie(not securite.est_historique("Florence Arthaud", "29 octobre 2011"), "2011 reste r\u00e9cent pour est_historique")
verifie("SUJET SENSIBLE" in securite.texte_cadre({"sujet": "D\u00e9barquement 1944 : le pi\u00e8ge d\u2019Hitler"}), "texte_cadre pour un sujet de guerre")
verifie(securite.texte_cadre({"sujet": "Le viaduc de Millau"}) == "", "texte_cadre vide pour un sujet courant")

# archive d'un sujet d'époque = Wikimedia SEUL (jamais de photo de banque moderne)
appels: list[str] = []
vrai = (medias.mock_mode, medias.commons, medias.pexels, medias.pixabay)
medias.mock_mode = lambda: False
medias.commons = lambda r, n=4, *a: (appels.append("commons:" + r) or [])
medias.pexels = lambda r, g, o, n=4: (appels.append("pexels") or [])
medias.pixabay = lambda r, g, o, n=4: (appels.append("pixabay") or [])
try:
    medias.chercher("WWII German Panzer tanks parked field", "archive", "landscape", 3, historique=True)
    verifie(appels == ["commons:WWII German Panzer tanks parked field", "commons:WWII German Panzer"],
            f"archive d'époque : Wikimedia seul, requête puis requête courte ({appels})")
    appels.clear()
    medias.chercher("Titanic photograph", "archive", "landscape", 3)
    verifie(appels == ["commons:Titanic photograph", "pexels", "pixabay"], "archive d'un sujet récent : comportement inchangé")
finally:
    medias.mock_mode, medias.commons, medias.pexels, medias.pixabay = vrai

# --- 19/12 : un prompt d'image IA ne décrit jamais une personne (faux portrait « Lizzie Magie » du Short Monopoly) -------
pm = securite.prompt_sans_personne("A woman in period dress working on a game board in a library, sepia portrait", "Monopoly")
verifie(not securite._PERSONNE.search(pm.replace(securite.IA_SANS_PERSONNE, "").replace("nobody in the frame, no human figure at all", ""))
        and securite.IA_SANS_PERSONNE in pm and "Monopoly" in pm,
        f"prompt qui décrit une femme : remplacé par une nature morte sans personne ({pm[:70]}…)")
po = securite.prompt_sans_personne("Close-up of an old patent drawing of a board game", "Monopoly")
verifie(po.startswith("Close-up of an old patent drawing") and securite.IA_SANS_PERSONNE in po,
        "prompt d'objet : conservé, consigne ajoutée")
verifie(securite.prompt_sans_personne(po, "Monopoly").count(securite.IA_SANS_PERSONNE) == 1, "la consigne n'est jamais doublée")
verifie(securite.prompt_sans_personne("Louis XVI portrait", "").startswith("Still life"), "portrait nommé : nature morte")

# --- 23/12 : la règle passe deux fois ; sa consigne (« person », « face ») transformait TOUTE image en la même nature morte
a = securite.prompt_sans_personne("Macro photo of a ripe cacao pod split open on a jungle floor", "Chocolat")
verifie(securite.prompt_sans_personne(a, "Chocolat") == a, "appliquée deux fois = une fois")
b = securite.prompt_sans_personne(f"{a}. 35mm film, warm palette", "Chocolat")
verifie("cacao pod" in b and "Still life" not in b, f"2e passage après le style : le sujet du plan reste ({b[:60]}…)")


def sans_personne(p: str) -> bool:
    return not securite._PERSONNE.search(p.replace(securite.IA_SANS_PERSONNE, "").replace(securite._NATURE_MORTE, ""))


c = securite.prompt_sans_personne("Close-up of hands holding roasted cocoa beans over a clay bowl, soft light", "Chocolat")
d = securite.prompt_sans_personne("Aztec merchant counting cocoa beans on a woven mat", "Chocolat")
verifie("roasted cocoa beans over a clay bowl" in c and sans_personne(c), f"les mains partent, l'objet reste ({c[:60]}…)")
verifie("cocoa beans on a woven mat" in d and sans_personne(d), f"le marchand part, l'objet reste ({d[:60]}…)")
verifie(securite.prompt_sans_personne(c, "Chocolat") == c, "nature morte : stable au 2e passage")

# 21/12 : objet réel nommé (marque + numéro de modèle) = photos réelles seules, jamais une voiture dessinée par l'IA
for t in ["Peugeot 205", "L'évolution du design de la Peugeot 205 entre 1977 et 1983", "Apollo 11", "Boeing 747", "Windows 95"]:
    verifie(securite.objet_reel_nomme(t) and securite.archives_seules(t, "", ""), f"objet réel nommé : {t}")
for t in ["Chocolat", "Monopoly", "Barry Callebaut 40 % du marché", "Le 14 juillet", "Mars 1983", "Le naufrage a fait 1500 morts"]:
    verifie(not securite.objet_reel_nomme(t), f"pas un objet réel nommé : {t}")
# numéro de modèle : une 405 n'est pas une 205 (medias.pertinent), une 205 GTI en est une
verifie(not medias.pertinent("Peugeot 405 SRi Rallye", "Peugeot 205", "Peugeot 205", "Peugeot 405 SRi Rallye"), "405 refusée pour la 205")
verifie(medias.pertinent("Peugeot 205 GTI 1990", "Peugeot 205", "Peugeot 205", "Peugeot 205 GTI 1990"), "205 GTI acceptée")

# 24/12 (longue Post-it) : attentat et émeutes écartés des sujets qui n'en parlent pas
for t in ["2017 Stockholm attack post it Kulturhuset", "Post-its on Manchester Arndale peace wall, 2011 riots", "Après les émeutes"]:
    verifie(securite.photo_de_drame(t, "Post-it wall | Post-it"), f"écartée : {t}")
verifie(not securite.photo_de_drame("Post-it war, La Défense", "Post-it"), "la « Post-it war » reste")
verifie(not securite.photo_de_drame("Brixton riots 1981", "Brixton riots 1981"), "gardée si le sujet en parle")

print()
if echecs:
    print(f"{len(echecs)} ÉCHEC(S)")
    sys.exit(1)
print("OK : tous les tests de sécurité passent")
