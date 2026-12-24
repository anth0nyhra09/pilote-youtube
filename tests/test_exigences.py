"""Exigences YouTube (07/12) : python tests/test_exigences.py
Contrôle en panne = vidéo retenue, aucune preuve inventée par le Gardien, titres qui varient, faits relus sur le bon
passage, mentions exactes, et vidéo gardée en privé de bout en bout quand un contrôle ne peut pas tourner."""
from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import agents_plus, exigences, longue, montage, montage_long, orchestre  # noqa: E402
from pipeline.config import ROOT, load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote, chemin_historique  # noqa: E402

echecs = []


def verifie(ok, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


CFG = load_config()
CFG["controle_publication"] = {**CFG["controle_publication"], "reparer_au_lieu_de_bloquer": False}  # 13/12 : ces tests visent le mode strict
CFG["controle_publication"] = {**CFG["controle_publication"], "relecture_claude_toutes": False}  # 09/12 : ces tests visent les autres motifs
SORTIE = ROOT / "sortie" / "test_exigences"
shutil.rmtree(SORTIE, ignore_errors=True)


def panne(*a, **k):
    raise RuntimeError("quota épuisé")


# --- 1. un contrôle qui n'a pas pu tourner n'est pas un feu vert ---------------------------------------------------
verifie(exigences.avis_publier({"publier": False}) is False, "avis « publier: false » respecté")
verifie(exigences.avis_publier({"publier": "false"}) is False, "avis « false » écrit en texte respecté")
verifie(exigences.avis_publier({"publier": "non"}) is False, "avis « non » respecté")
verifie(exigences.avis_publier({"publier": True}) is True, "avis positif respecté")
verifie(exigences.motifs_retenue(CFG, "2026-12-20", {"publier": True}, {}, {}, longue=True) == [],
        "tout va bien : rien n'est retenu")
for nom, args in (("contrôle final en panne", ({"ia_impossible": True}, {}, {})),
                  ("contrôle monétisation en panne", ({}, {"impossible": True}, {})),
                  ("vérification des faits en panne", ({}, {}, {"impossible": True})),
                  ("événement central non confirmé", ({}, {}, {"premisse_douteuse": True})),
                  ("preuve inventée restée dans le texte", ({}, {}, {"preuve_inventee": True}))):
    verifie(len(exigences.motifs_retenue(CFG, "2026-12-20", *args, longue=False)) == 1, f"retenue : {nom}")
cfg_date = {"controle_publication": {"dates_relecture": ["2026-12-08"]}}
verifie(exigences.motifs_retenue(cfg_date, "2026-12-08", {}, {}, {}, longue=True), "longue relue à la date demandée")
verifie(not exigences.motifs_retenue(cfg_date, "2026-12-08", {}, {}, {}, longue=False),
        "la relecture datée ne touche pas les Shorts")
verifie("2026-12-08" in CFG["controle_publication"]["dates_relecture"], "config : longue du 08/12 relue avant sa sortie")

vrais = (montage.infos, montage.planche_video, montage_long.infos, montage_long.planche, montage.planche_numerotee)
montage.infos = lambda v: {"largeur": 1080, "hauteur": 1920, "duree": 40.0, "duree_image": 40.0}
montage.planche_video = lambda *a: SORTIE / "p.jpg"
montage.planche_numerotee = lambda *a, **k: SORTIE / "p.jpg"
montage_long.infos = lambda v: {"largeur": 1920, "hauteur": 1080, "duree": 600.0, "duree_image": 600.0}
montage_long.planche = lambda *a: SORTIE / "p.jpg"
vrai_notifier = (longue.notifier, orchestre.notifier)
longue.notifier = orchestre.notifier = lambda *a: None
try:
    p = Pilote(CFG, SORTIE / "court", forcer=True)
    p._ask = panne
    verifie(p.controle_final(Path("x.mp4"), 40.0, {"phrases": ["a"]}).get("ia_impossible") is True,
            "Short : contrôle final en panne signalé")
    p._ask = lambda *a, **k: {"note": 8}
    verifie(p.controle_final(Path("x.mp4"), 40.0, {"phrases": ["a"]}).get("ia_impossible") is True,
            "Short : réponse sans « publier » = contrôle non rendu")
    p._ask = lambda *a, **k: {"publier": "false", "note": 3}
    verifie(p.controle_final(Path("x.mp4"), 40.0, {"phrases": ["a"]}).get("publier") is False,
            "Short : « false » en texte bloque")
    pl = PiloteLong(CFG, SORTIE / "long", forcer=True)
    pl._ask = panne
    verifie(pl.controle_final_long(Path("x.mp4"), 600.0, "t", []).get("ia_impossible") is True,
            "longue : contrôle final en panne signalé")
    verifie(agents_plus.controle_monetisation(pl, {}, {"chapitres": []}, [["a"]], {"titre": "t", "description": "IA"},
                                              []).get("impossible") is True,
            "longue : contrôle monétisation en panne signalé")
    pl._ask = lambda *a, **k: {}
    verifie(agents_plus.controle_monetisation(pl, {}, {"chapitres": []}, [["a"]], {"titre": "t", "description": "IA"},
                                              []).get("impossible") is True,
            "longue : réponse vide du contrôle monétisation = non rendu")
finally:
    montage.infos, montage.planche_video, montage_long.infos, montage_long.planche, montage.planche_numerotee = vrais
    longue.notifier, orchestre.notifier = vrai_notifier

# --- 2. le Gardien n'invente aucune preuve --------------------------------------------------------------------------
for phrase in ("Mes registres de 1860 prouvent qu'il mentait.", "Mes dossiers prouvent le contraire.",
               "J'ai retrouvé le rapport original.", "J’ai exhumé une lettre oubliée.",
               "Dans mes archives, un document confirme tout."):
    verifie(exigences.preuve_inventee(phrase), f"preuve inventée repérée : {phrase}")
for phrase in ("J'arrête le montage une seconde.", "Les archives de la ville donnent un autre chiffre.",
               "D'autres dossiers t'attendent sur la chaîne.", "Regarde bien ce détail."):
    verifie(not exigences.preuve_inventee(phrase), f"phrase normale acceptée : {phrase}")
textes_moments = " ".join(m[0] for m in PiloteLong.MOMENTS.values())
verifie("Ce dossier, je l'ai sorti des archives" not in textes_moments and "Dossier refermé" not in textes_moments,
        "plus de formule toute faite pour ouvrir et fermer les longues")
verifie("montre une preuve" not in textes_moments, "plus d'ordre de « montrer une preuve »")

# --- 3. titres qui ne sortent pas tous du même moule ----------------------------------------------------------------
moule = ["Mont-Saint-Michel : de l'abbaye au bagne", "Notre-Dame : l'incendie de 1914"]
verifie(exigences.titre_repete("Titanic : la nuit de 1912", moule), "3e titre « Sujet : … » d'affilée refusé")
verifie(not exigences.titre_repete("Pourquoi le Titanic a-t-il coulé si vite ?", moule), "autre construction acceptée")
verifie(not exigences.titre_repete("Titanic : la nuit de 1912", ["Comment Eiffel a sauvé sa tour", moule[0]]),
        "deux « Sujet : … » séparés par un autre titre acceptés")
verifie(exigences.titre_repete("Le secret du Titanic enfin expliqué",
                               ["Louvre, le secret du vol", "Comment Eiffel a fait", "Un jour de 1998"]),
        "« secret » deux fois dans les derniers titres refusé")
histo = [{"type": "longue", "statut": "publiee", "titre": t} for t in moule]
consigne = exigences.consigne_variete(histo, "longue")
verifie(moule[0] in consigne and "deux-points" in consigne, "le rédacteur de titres reçoit les derniers titres")

# --- 4. la vérification lit le passage qui parle du fait, pas seulement l'introduction -------------------------------
article = ("Introduction sur la cathédrale.\n\n" + "\n\n".join(f"Paragraphe d'architecture numéro {i}. " * 12
                                                              for i in range(60))
           + "\n\nEn octobre 1914, une bombe allemande endommage légèrement la cathédrale Notre-Dame.")
extrait = exigences.passages_utiles(article, "Notre-Dame et le bombardement de 1914", maxi=4000)
verifie("légèrement la cathédrale" in extrait and extrait.startswith("Introduction") and len(extrait) <= 4000,
        "le paragraphe de 1914 est envoyé au vérificateur, même loin dans l'article")

script = {"phrases": [f"Phrase numéro {i}." for i in range(1, 9)]}
p = Pilote(CFG, SORTIE / "verif", forcer=True)
p._ask = panne
try:  # 11/12 (directive 18) : fermé par défaut, plus de Short « non vérifié » qui continue
    p.verifier({"sujet": "x"}, dict(script), contexte="")
    verifie(False, "Short : vérificateur en panne = arrêt")
except RuntimeError:
    verifie(p.faits.get("impossible") is True, "Short : vérificateur en panne = arrêt avant la voix")


def tous_ok(n, **extra):
    return lambda *a, **k: {"verdicts": [{"phrase": i, "verdict": "ok"} for i in range(1, n + 1)], **extra}


p.faits = {}
p._ask = lambda *a, **k: {"verdicts": [], "premisse_confirmee": False}
try:
    p.verifier({"sujet": "x"}, dict(script), contexte="source")
    verifie(False, "Short : verdicts manquants = arrêt")
except RuntimeError:
    verifie(p.faits.get("impossible") is True, "Short : verdicts manquants = vérification impossible")
p.faits = {}
p._ask = tous_ok(8, premisse_confirmee=False)
p.verifier({"sujet": "x"}, dict(script), contexte="source")
verifie(p.faits.get("premisse_douteuse") is True and not p.faits.get("impossible"),
        "Short : événement central non confirmé signalé")
p.faits = {}
p._ask = tous_ok(9)
s = p.verifier({"sujet": "x"}, {"phrases": script["phrases"] + ["Mes dossiers prouvent tout."]}, contexte="source")
verifie("Mes dossiers prouvent tout." not in s["phrases"], "preuve inventée retirée du Short")

pl = PiloteLong(CFG, SORTIE / "verif_long", forcer=True)
textes = [[f"Chapitre {c} phrase {i}." for i in range(5)] for c in range(3)]
textes[1].append("Mes registres de 1860 prouvent qu'il mentait.")
pl._ask = panne
try:  # 11/12 (directive 18) : fermé par défaut
    pl.verifier_tout({"sujet": "x"}, textes)
    verifie(False, "longue : vérificateur en panne = arrêt")
except RuntimeError:
    verifie(pl.faits.get("impossible") is True, "longue : vérificateur en panne = arrêt avant la voix")


def tous_long(*a, **k):
    n = int(re.search(r"Script long \((\d+) phrases\)", a[1]).group(1))
    return {"verdicts": [{"phrase": i, "verdict": "ok"} for i in range(1, n + 1)]}


pl._ask = tous_long
_variees = ["En 1860, Lyon compte ses ponts.", "Le maire signe un décret en 1860.", "Un orage frappe Paris en 1860.",
            "La gare ouvre ses portes en 1860.", "Victor écrit à sa sœur en 1860.", "Les ouvriers réclament un salaire.",
            "Un navire quitte Marseille en 1860.", "Le préfet visite les quais du Rhône.", "La foule envahit la place.",
            "Un incendie détruit trois maisons en 1860.", "Le journal titre sur la crue.", "Napoléon III reçoit le maire.",
            "Les cloches sonnent à minuit pile.", "Un pont suspendu cède sous le poids.", "Le chantier reprend en 1860."]
textes_sources = [_variees[c * 5:(c + 1) * 5] for c in range(3)]
textes_sources[1].append("Mes registres de 1860 prouvent qu'il mentait.")
pl._src = {"cle": "x|None", "llm": "En 1860.", "complet": "En 1860.", "titre": "x"}
r = pl.verifier_tout({"sujet": "x"}, textes_sources)
verifie(all("prouvent" not in ph for ch in r for ph in ch), "preuve inventée retirée de la longue")
verifie(not pl.faits.get("impossible"), "longue : vérification rendue = pas de retenue")

# --- 5. mentions exactes dans les descriptions ----------------------------------------------------------------------
p = Pilote(CFG, SORTIE / "textes", forcer=True)
p._ask = lambda *a, **k: {"titre": "Pourquoi la tour penche ?", "description": "Un fait."}
base = {"format": "x", "sujet": "x"}
sans = p.textes(base, {"phrases": ["a"]}, {}, "", [{"genre": "ia", "fichier": "a"}])["description"]
avec = p.textes(base, {"phrases": ["a"]}, {}, "", [{"media_id": "pexels-v1", "fichier": "a"}])["description"]
verifie("Pexels" not in sans and "Pexels" in avec, "Pexels/Pixabay cités seulement s'ils sont utilisés")
verifie("Faits vérifiés" not in sans + avec, "plus de promesse « Faits vérifiés »")
verifie("IA" in sans, "la mention IA reste")

# --- 6. de bout en bout en simulation : contrôle en panne → privé, en attente de Claude -----------------------------
dossier_sim = ROOT / "sortie" / "simulation" / "data" / "controle_claude"
vrai = exigences.motifs_retenue
exigences.motifs_retenue = lambda *a, **k: ["contrôle final IA impossible"]
try:
    for nom, classe in (("Short", Pilote), ("longue", PiloteLong)):
        dossier = SORTIE / f"bout_en_bout_{nom}"
        shutil.rmtree(dossier_sim, ignore_errors=True)
        try:
            r = classe(CFG, dossier, forcer=True).lancer()
        finally:
            chemin_historique().unlink(missing_ok=True)
        cc = r.get("controle_claude") or {}
        verifie(cc.get("etat") == "en_attente" and "contrôle final IA impossible" in cc.get("motifs", []),
                f"{nom} : retenue en attente avec son motif")
        verifie("publication" not in r, f"{nom} : aucune date de publication")
    verifie(exigences.phrases_molles(["La fabrication s'élève aujourd'hui à des volumes élevés chaque année."]) != [],
            "24/12 : « des volumes élevés » est une phrase creuse")
finally:
    exigences.motifs_retenue = vrai
    shutil.rmtree(dossier_sim, ignore_errors=True)
    shutil.rmtree(SORTIE, ignore_errors=True)

print()
if echecs:
    print(f"❌ {len(echecs)} échec(s)")
    sys.exit(1)
print("✅ tout est bon")
