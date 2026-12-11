"""11/12 (Anthony : « à chaque erreur… audit du code et tu corriges tout ; à terme tout devra être 100 % fiable dès le
début », directive 18). Le code est FERMÉ par défaut : chaque défaut refusé par Claude du 09 au 11/12 est arrêté par
le CODE, avant la voix, les images et l'envoi sur YouTube. Sans réseau. Lancer : python tests/test_ferme.py"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"  # aucun appel extérieur (Pilote sans clé)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import calendrier, exigences, faits  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.medias import pertinent  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

CFG = load_config()
SORTIE = Path(__file__).resolve().parents[1] / "sortie" / "test_ferme"
ratés: list[str] = []


def ok(nom: str, cond: bool, detail="") -> None:
    print(("✅ " if cond else "❌ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        ratés.append(nom)


# --- 1. contrôle déterministe du texte : le Short Concorde h7UeKQcFLt8 refusé le 11/12 ------------------------------
CONCORDE = ["Traverser l'Atlantique en trois heures semblait impossible avant l'arrivée du Concorde.",
            "Comment cet avion supersonique a-t-il pu disparaître totalement des pistes ?",
            "Le 2 mars 1969, le prototype décolle de Toulouse sous les yeux du monde.",
            "En croisière, il file à Mach 2,04 à 18 000 mètres d'altitude pour battre tous les records.",
            "Mais sa consommation excessive de carburant rend rapidement son exploitation lourdement déficitaire.",
            "L'unique accident majeur de juillet 2000 précipite brutalement la fin de ses vingt ans de service.",
            "Aujourd'hui, aucun avion de ligne civil ne dépasse le mur du son.",
            "Chaque légende aéronautique a ses vérités cachées : abonne-toi pour ne pas rater la suivante."]
SOURCE = ("Concorde est un avion de ligne supersonique. Le prototype 001 effectue son premier vol le 2 mars 1969 à "
          "Toulouse. Il vole à Mach 2,02 en croisière (vitesse maximale Mach 2,04) à une altitude de 18 300 m. Le vol "
          "Paris New York dure environ 3 h 30. Le 25 juillet 2000, le vol 4590 d'Air France s'écrase à Gonesse. Il est "
          "retiré du service en 2003 après 27 ans d'exploitation commerciale. Vingt exemplaires ont été construits.")
d = faits.defauts_texte(CONCORDE, SOURCE, "Concorde")
ok("Concorde : « vingt ans de service » refusé (la source dit 27 ans ; « vingt exemplaires » ne compte pas)",
   any("phrase 6" in x and "20 an" in x for x in d), d)
ok("Concorde : « 18 000 mètres » refusé (la source dit 18 300 m)", any("phrase 4" in x and "18000" in x for x in d), d)
ok("Concorde : phrase 5 sans fait refusée", any(x.startswith("phrase 5 : aucun fait") for x in d), d)
ok("Concorde : phrase 7 sans fait refusée", any(x.startswith("phrase 7 : aucun fait") for x in d), d)
ok("Concorde : accroche, question et appel final jamais refusés pour absence de fait",
   not any(x.startswith(("phrase 1 : aucun", "phrase 2 : aucun", "phrase 8 : aucun")) for x in d), d)
ok("Concorde : « 2 mars 1969 » accepté", not any(x.startswith("phrase 3") for x in d), d)
# 16 h 47 : le Short Concorde 02_WoY0WqxM a été refusé pour « en 3 heures » (la source dit 3 h 30) : refusé aussi ici
ok("Concorde : « trois heures » refusé (la source dit 3 h 30)", any(x.startswith("phrase 1 ") and "3 h" in x for x in d), d)

d = faits.defauts_texte(["Le General Sherman pèse 1 200 tonnes.", "Son bois suffirait à bâtir des milliers de maisons.",
                         "Il pousse dans le parc de Sequoia depuis 2 200 ans.", "Abonne-toi."],
                        "Le General Sherman pèse environ 1 200 tonnes ; son bois suffirait pour 120 maisons. Il a "
                        "environ 2 200 ans.", "General Sherman")
ok("Sherman : « des milliers de maisons » refusé (la source dit 120)", any("milliers" in x for x in d), d)
d = faits.defauts_texte(["Florence Arthaud tombe à l'eau en 2011.", "Après 3 heures et 20 minutes de combat, elle est sauvée.",
                         "Abonne-toi pour la suite."],
                        "En octobre 2011, Florence Arthaud tombe à l'eau au large du cap Corse ; elle est repérée vers "
                        "1 h 55 et hélitreuillée.", "Florence Arthaud")
ok("Arthaud : « 3 heures et 20 minutes » refusé (absent des sources)", any("phrase 2" in x for x in d), d)

MICHEL_ANGE = ["Florence, 1504 : Michel-Ange achève le David.",
               "Imagine la scène. Le silence règne, il est minuit.",
               "Selon certains biographes, il aurait pu observer des dissections.",
               "Pour lui, l'art n'est pas une simple inspiration divine, c'est une science exacte.",
               "Pour lui, l'art n'est pas une simple inspiration divine, c'est une science exacte."]
d = faits.defauts_texte(MICHEL_ANGE, "Michel-Ange achève le David en 1504 à Florence.", "Michel-Ange", sans_fait=False)
ok("Michel-Ange : scène inventée refusée", any("phrase 2" in x and "inventée" in x for x in d), d)
ok("Michel-Ange : « selon certains » refusé", any("phrase 3" in x for x in d), d)
ok("Michel-Ange : phrase en double entre deux chapitres refusée", any("phrases 4 et 5" in x for x in d), d)
ok("longue : une hypothèse au conditionnel reste permise (directive 8)",
   not faits.scenes_inventees(["Il aurait pu fuir en 1792, selon l'historien Jean Tulard."], strict=False))
ok("Short : conditionnel flou refusé (directive 16)",
   bool(faits.scenes_inventees(["Accroche.", "Il aurait pu fuir en 1792."], strict=True)))
ok("aucune source = pas de feu vert", bool(faits.nombres_absents(["En 1969, il vole."], "")))
ok("écritures équivalentes acceptées (1 487 m³ / 1487 m3, 2,04 / 2.04, vingt-sept / 27)",
   not faits.nombres_absents(["Il fait 1 487 m³.", "Mach 2,04.", "Après vingt-sept ans de service."],
                             "volume 1487 m3, Mach 2.04, retiré après 27 ans de service"))

# 2e audit 11/12 : ni faux refus sur les tournures courantes, ni nombres en lettres mal lus
SRC = ("Le Concorde vole de 1976 à 2003, soit 27 ans de service. Michel-Ange naît en 1475 et peint la chapelle "
       "Sixtine au XVIe siècle. Le 25 juillet 2000, un Concorde s'écrase. Bilan : 300 000 morts. 31 passagers. "
       "Paris-New York en 3 h 30. Louis XIV.")
for phrase, attendu, nom in (
        ("En 2003, c'est la fin du Concorde.", True, "« En 2003, c'est… » n'est pas « 2003 °C »"),
        ("Le 25 juillet 2000, jour noir pour Air France.", True, "« 2000, jour » n'est pas « 2000 jours »"),
        ("En 2003, t'imagines la scène ?", True, "élision « t' » ignorée"),
        ("Au 16e siècle, Michel-Ange peint.", True, "« 16e siècle » = « XVIe siècle » de la source"),
        ("Au XVe siècle, Michel-Ange peint.", False, "« XVe siècle » ≠ « XVIe »"),
        ("Il y a 551 ans naît Michel-Ange.", True, "« il y a 551 ans » calculé depuis 1475"),
        ("Trois cents morts.", False, "« trois cents » = 300 ≠ 300 000"),
        ("Trente et un passagers.", True, "« trente et un » = 31"),
        ("Vingt-sept ans de service.", True, "« vingt-sept ans » = 27 ans"),
        ("Le Concorde relie Paris à New York en 3 heures.", False,
         "« 3 heures » ≠ « 3 h 30 » de la source (Short Concorde 02_WoY0WqxM refusé à 16 h 47)"),
        ("Le Concorde relie Paris à New York en 3 h 30.", True, "« 3 h 30 » = « 3 h 30 »"),
        ("Le siècle de Louis XIV est celui du Concorde.", True, "« Le siècle » n'est pas « L siècle »")):
    d = faits.nombres_absents([phrase], SRC)
    ok("chiffres : " + nom, (not d) is attendu, d)
ok("phrase vague vue AVANT la fabrication", any("vague" in d for d in faits.defauts_texte(
    ["Accroche.", "Le vol s'est déroulé avec succès en 1976.", "Abonne-toi."], SRC + " 1976", "Concorde")))

# --- 2. vérificateur fermé ------------------------------------------------------------------------------------------
p = Pilote(CFG, SORTIE / "verif", forcer=True)
script = {"phrases": [f"Le 2 mars 1969, fait numéro {i}." for i in range(1, 9)]}


def repondre(*reponses):
    it = iter(reponses)

    def ask(agent, user, **k):
        r = next(it)
        if isinstance(r, Exception):
            raise r
        return r
    return ask


def tous(n, **plus):
    return {"verdicts": [{"phrase": i, "verdict": "ok"} for i in range(1, n + 1)], **plus}


p.faits = {}
p._ask = repondre({"verdicts": [{"phrase": 1, "verdict": "ok"}]}, {"verdicts": [{"phrase": 1, "verdict": "ok"}]})
try:
    p.verifier({"sujet": "x"}, dict(script), contexte="s")
    ok("verdict pour 1 phrase sur 8 = vérification impossible", False)
except RuntimeError:
    ok("verdict pour 1 phrase sur 8 = vérification impossible (arrêt avant la voix)", p.faits.get("impossible") is True)
p.faits = {}
p._ask = repondre({"verdicts": [{"phrase": 1, "verdict": "ok"}]}, tous(8))
p.verifier({"sujet": "x"}, dict(script), contexte="s")
ok("verdicts incomplets : une 2e demande suffit si elle est complète", not p.faits.get("impossible"))
p.faits = {}
p._ask = repondre({"verdicts": [{"phrase": 3, "verdict": "faux", "correction": "Phrase corrigée en 1970."}]
                   + [{"phrase": i, "verdict": "ok"} for i in (1, 2, 4, 5, 6, 7, 8)]}, RuntimeError("quota"))
try:
    p.verifier({"sujet": "x"}, dict(script), contexte="s")
    ok("panne au 2e tour = vérification impossible (correction jamais relue)", False)
except RuntimeError:
    ok("panne au 2e tour = vérification impossible (correction jamais relue)", p.faits.get("impossible") is True)
p.faits = {}
faux3 = {"verdicts": [{"phrase": 3, "verdict": "faux", "correction": "Corrigée en 1970."}]
         + [{"phrase": i, "verdict": "ok"} for i in (1, 2, 4, 5, 6, 7, 8)]}
p._ask = repondre(faux3, faux3, faux3)
s = p.verifier({"sujet": "x"}, {"phrases": list(script["phrases"])}, contexte="s")
ok("dernier tour : la correction non relue n'est pas gardée (phrase retirée)",
   len(s["phrases"]) == 7 and "Corrigée en 1970." not in s["phrases"], s["phrases"])

# --- 3. texte_fiable : réécriture ciblée puis abandon franc ---------------------------------------------------------
p = Pilote(CFG, SORTIE / "fiable", forcer=True)
p._src = {"cle": "Concorde|None", "llm": SOURCE, "complet": SOURCE, "titre": "Concorde"}
p.completer = lambda sujet, sc: sc
appels: list[str] = []
BON = ["Traverser l'Atlantique en 3 h 30 semblait impossible avant l'arrivée du Concorde.",
       "Comment cet avion supersonique a-t-il pu disparaître des pistes ?",
       "Le 2 mars 1969, le prototype décolle de Toulouse.",
       "En croisière, il vole à Mach 2,02 à 18 300 mètres d'altitude.",
       "Le 25 juillet 2000, le vol 4590 d'Air France s'écrase à Gonesse.",
       "En 2003, il est retiré du service après 27 ans d'exploitation.",
       "Seuls vingt exemplaires ont été construits.",
       "Chaque légende a ses vérités cachées : abonne-toi pour la suivante."]


def ask_fiable(agent, user, **k):
    appels.append(agent)
    if agent == "verificateur":
        n = sum(1 for l in user.split("\n") if l[:2].strip(". ").isdigit() and ". " in l[:4])
        return tous(n)
    if agent == "scenariste":
        return {"phrases": CONCORDE if appels.count("scenariste") == 1 else BON, "titre_ecran": "Concorde"}
    raise AssertionError(agent)


p._ask = ask_fiable
p.ecrire_script = lambda sujet, analyse: {"phrases": list(CONCORDE), "titre_ecran": "Concorde"}
appels.append("scenariste")
r = p.texte_fiable({"sujet": "Concorde", "format": "fait_choc"}, {})
ok("texte refusé par le code → réécrit par le scénariste, revérifié, puis accepté",
   r["phrases"] == BON and appels.count("scenariste") == 2, appels)
appels.clear()
p.ecrire_script = lambda sujet, analyse: {"phrases": list(CONCORDE), "titre_ecran": "Concorde"}
p._ask = lambda agent, user, **k: (tous(sum(1 for l in user.split("\n") if l[:2].strip(". ").isdigit() and ". " in l[:4]))
                                   if agent == "verificateur" else {"phrases": CONCORDE})
try:
    p.texte_fiable({"sujet": "Concorde", "format": "fait_choc"}, {})
    ok("texte jamais conforme = Short abandonné avant la voix", False)
except RuntimeError as e:
    ok("texte jamais conforme = Short abandonné avant la voix et les images", "non conforme" in str(e), e)

# --- 4. blocage AVANT l'envoi sur YouTube ---------------------------------------------------------------------------
mb = exigences.motifs_bloquants
ok("note 8/10 = bloquée (Short Concorde envoyé à 8/10 le 11/12)", bool(mb(CFG, {"note": 8}, None, {}, longue=False)))
ok("contrôle final impossible = bloquée", bool(mb(CFG, {"note": None, "ia_impossible": True}, None, {}, longue=False)))
ok("contrôle final sans note = bloquée", bool(mb(CFG, {}, None, {}, longue=False)))
ok("contrôle monétisation impossible = longue bloquée", bool(mb(CFG, {"note": 9}, {"impossible": True}, {}, longue=True)))
ok("capture hors sujet = bloquée", bool(mb(CFG, {"note": 9, "captures_hors_sujet": [3]}, None, {}, longue=False)))
ok("phrase molle = bloquée", bool(mb(CFG, {"note": 9}, None, {}, longue=False, phrases=["Le vol s'est déroulé avec succès."])))
ok("contrôle des images impossible = bloquée", bool(mb(CFG, {"note": 9}, None, {}, longue=False,
                                                        alertes=["contrôle des images impossible"])))
ok("tout parfait (9/10, contrôles rendus) = part en relecture", mb(CFG, {"note": 9}, {"note": 9}, {}, longue=True) == [])
ok("interrupteur bloquer_avant_envoi respecté",
   mb({"controle_publication": {"bloquer_avant_envoi": False}}, {"note": 2}, None, {}, longue=False) == [])
ok("config : blocage avant envoi actif, note minimale 9",
   CFG["controle_publication"].get("bloquer_avant_envoi") is True and CFG["controle_publication"].get("note_minimale") == 9)

# 2e audit 11/12 : monétisation imparfaite, note en texte
ok("monétisation 5/10 = longue bloquée", bool(mb(CFG, {"note": 9}, {"note": 5}, {}, longue=True)))
ok("monétisation : risque grave = longue bloquée",
   bool(mb(CFG, {"note": 9}, {"note": 8, "risques": [{"gravite": "grave", "detail": "titre trompeur"}]}, {}, longue=True)))
ok("monétisation sans note = longue bloquée", bool(mb(CFG, {"note": 9}, {"constats": []}, {}, longue=True)))
ok("note écrite en texte (« 9 ») = lue", mb(CFG, {"note": "9"}, None, {}, longue=False) == [])

# --- 5. calendrier : le Short du jour passe avant la longue manquée d'hier -------------------------------------------
P = calendrier.PARIS
vendredi = dt.datetime(2026, 12, 11, 9, 13, tzinfo=P)
c = calendrier.a_produire(CFG, [], vendredi, None, set())
ok("vendredi 9 h 13, longue de jeudi manquée et Short du jour vide → le Short du jour d'abord",
   c is not None and c[0] == "short" and c[1] == vendredi.date(), c)
histo = [{"type": "short", "pour": "2026-12-11", "statut": "programmee", "date": "2026-12-11",
          "jour_utc": "2026-12-11", "publication": "2026-12-11T17:30:00Z"}]
c = calendrier.a_produire(CFG, histo, vendredi, None, set())
ok("Short du jour prêt → la longue de secours (jeudi) ensuite", c is not None and c[0] == "longue"
   and c[1] == dt.date(2026, 12, 10), c)
c = calendrier.a_produire(CFG, histo, vendredi, None, set(CFG["modeles"]["texte"]))
ok("longue de secours sans quotas → attend (elle ne vide pas les quotas du reste)",
   c is None or c[1] != dt.date(2026, 12, 10), c)

# --- 6. archives Commons : le sujet doit être NOMMÉ par le fichier --------------------------------------------------
for texte, requete, ancre, attendu, nom in (
        ("Seneca Lake at sunset, Geneva, New York", "Lake Geneva", "Empress Elisabeth of Austria Sissi", False,
         "lac Seneca refusé pour Sissi"),
        ("Tupolev Tu-144 Sinsheim. Categories: Concorde", "Concorde Sinsheim", "Concorde (avion)", False,
         "Tu-144 refusé pour Concorde (le mot n'est que dans une catégorie)"),
        ("Iran Air City of Tehran at Paris", "Paris New York Concorde", "Concorde", False, "Téhéran refusé pour Concorde"),
        ("General view of a burning forest, firefighter", "Sequoia fire firefighter", "General Sherman (arbre)", False,
         "pompier générique refusé pour General Sherman"),
        ("Michelangelo David Florence statue", "David statue Florence", "Michel-Ange", True,
         "« Michelangelo » accepté pour Michel-Ange"),
        ("Air France Concorde F-BVFA at Sinsheim", "Concorde Sinsheim", "Concorde (avion)", True, "vrai Concorde accepté"),
        # 2e audit 11/12 : un seul mot du sujet ne suffit plus, le NOM entier (ancre du documentaliste OU sujet)
        ("Mont-Saint-Michel abbey at dawn", "Mont-Saint-Michel", "Sistine Chapel | Michel-Ange : les secrets", False,
         "Mont-Saint-Michel refusé pour Michel-Ange"),
        ("Colosseum in Rome at night", "Colosseum Rome", "Sistine Chapel | Michel-Ange", False,
         "Colisée refusé pour Michel-Ange"),
        ("Frauenkirche Munich chapel interior", "Munich chapel", "Sistine Chapel | Michel-Ange", False,
         "église de Munich refusée pour la chapelle Sixtine"),
        ("Sistine Chapel ceiling, 2013 restoration", "Sistine Chapel ceiling", "Sistine Chapel | Michel-Ange", True,
         "chapelle Sixtine acceptée (ancre du documentaliste)"),
        ("Louis XIV of France by Rigaud", "Louis XIV portrait", "Louis XVI | Louis XVI", False, "Louis XIV refusé pour Louis XVI"),
        ("Jean Jaurès in 1904", "Jean Jaures", "Jean Gabin | Jean Gabin", False, "Jean Jaurès refusé pour Jean Gabin")):
    principal = texte.split(". Categories")[0]
    ok("Commons : " + nom, pertinent(texte, requete, ancre, principal=principal) is attendu)

# --- 7. le code des longues ne garde plus de chemin « on continue quand même » --------------------------------------
src = (Path(__file__).resolve().parents[1] / "pipeline" / "longue.py").read_text(encoding="utf-8")
for bout, nom in (("premier choix gardé", "contrôle médias en panne"), ("images d'archive/stock par défaut",
                                                                     "documentaliste en panne"),
                  ("voix acceptée", "contrôle voix en panne"), ('" ".join(titre.split()[:3])', "titre coupé en miniature")):
    ok(f"longue : plus de repli silencieux ({nom})", bout not in src)
ok("longue : plafond des plans réutilisés", "visuels insuffisants" in src)
ok("longue : le Gardien ne bouche plus les trous", 'q.get("source") != "gardien"' in src)
ok("longue : sujet daté = Commons seul", "archives_seules(" in src)
ok("longue : sans source = arrêt", "aucune source (Wikipédia, actualités)" in src)
ok("longue : choix du contrôle médias absent ou inconnu = aucun", 'else "aucun"' in src)
ok("longue : image IA refaite = recontrôlée", "recontrôlée" in src)
ok("longue : contrôle final une capture par plan", "temps_plans(plans, total, maxi=60)" in src)
ok("longue : voix refusée = alerte", src.count("voix refusée par le contrôle") >= 1)
orc = (Path(__file__).resolve().parents[1] / "pipeline" / "orchestre.py").read_text(encoding="utf-8")
ok("Short : voix refusée = alerte", "voix refusée par le contrôle" in orc)
ok("Short : sans source = arrêt", "aucune source (Wikipédia, actualités)" in orc)
ok("titres : chiffre non sourcé contrôlé", "chiffre absent des sources" in orc)
ok("config : les contrôles n'utilisent jamais un modèle « lite »",
   {"controle_final", "controle_final_long", "controle_image", "controle_medias"} <= set(CFG["modeles"]["agents_forts"]))

print(f"\n{'❌ ' + str(len(ratés)) + ' échec(s)' if ratés else '✅ tout est fermé'}")
sys.exit(1 if ratés else 0)
