"""21/12 (audit textes) : règles de récit vérifiables par le code, sur les phrases RÉELLES du Short Peugeot 205 refusé
(chronologie : 1982, 1985, 1983, 1984 ; « Cette usine » sans usine). Sans réseau. Lancer : python tests/test_style_recit.py"""
import os
import sys
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import faits  # noqa: E402

REEL = ["La Peugeot 205 n'aurait jamais dû ressembler à ça.",
        "Sais-tu qu'un dessin clandestin a sauvé l'entreprise de la ruine ?",
        "Dès 1977, le styliste Gérard Godfroy travaille en cachette sur le projet M24.",
        "Le rebond arrive en décembre 1982 avec le lancement de la production alsacienne.",
        "Cette usine livre son millionième exemplaire de 205 à la fin de l'année 1985.",
        "Le lancement commercial grand public de la voiture intervient le 24 février 1983.",
        "En 1984, la mythique version GTI débarque et change l'image de la marque.",
        "Le compteur s'arrête le 31 décembre 1998 sur un record de 5 278 300 exemplaires.",
        "Le dossier complet est sur la chaîne : abonne-toi pour le voir."]
c = faits.chronologie(REEL)
assert len(c) == 2 and c[0].startswith("phrase 6") and c[1].startswith("phrase 7"), c
r = faits.referents(REEL)
assert len(r) == 1 and r[0].startswith("phrase 5"), r
assert any(x.startswith("phrase 5") for x in faits.defauts_texte(REEL, "", "Peugeot 205")), "branché sur defauts_texte (Short)"

BON = ["Tu connais cette scène.", "En 1969, Armstrong marche sur la Lune.", "Cette fois, l'équipe attend.",
       "Avant cela, en 1961, Kennedy promet la Lune.", "En 1972, la mission s'arrête.", "Abonne-toi."]
assert faits.chronologie(BON) == [] and faits.referents(BON) == [], (faits.chronologie(BON), faits.referents(BON))
# une seule inversion = flash-back possible : pas de réécriture
assert faits.chronologie(["Accroche.", "En 2003, le dernier vol.", "En juillet 2000, le crash.", "Abonne-toi."]) == []
# un lieu nommé dans la phrase précédente : « Cette usine » est correct
assert faits.referents(["Accroche.", "À Mulhouse, l'usine tourne jour et nuit.", "Cette usine livre un million de voitures.", "Fin."]) == []
# une longue garde son récit libre (sans_fait=False : ni chronologie ni référents)
assert not [x for x in faits.defauts_texte(REEL, "", "Peugeot 205", sans_fait=False) if "chronolog" in x or "renvoie à rien" in x]
print("OK style de récit")
