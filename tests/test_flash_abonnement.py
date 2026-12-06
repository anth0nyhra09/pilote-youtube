"""Flash d'abonnement (06/12) et plans courts de la 1re minute : python tests/test_flash_abonnement.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import montage_long  # noqa: E402
from pipeline.config import nb_mots  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402

echecs = []


def verifie(ok: bool, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


def pilote(flash_actif: bool = True) -> PiloteLong:
    p = PiloteLong.__new__(PiloteLong)
    p.cfg = {"longue": {"debit_reel": 2.9, "debit_cible": 2.6,
                        "flash_abonnement": {"actif": flash_actif, "vers_s": 25, "debit_mots_s": 2.4,
                                             "phrases": ["Abonne-toi pour découvrir plus d'histoires cachées.",
                                                         "Phrase deux abonne-toi.", "Phrase trois abonne-toi."]}}}
    p.histo, p.type_video = [], "longue"
    return p


INTRO = ["En 1914, un feu ravage la cathédrale la plus célèbre de France, et personne ne s'en souvient.",
         "Cette nuit-là, trois cents tonnes de charpente brûlent sous les yeux d'un seul veilleur.",
         "Pourtant, aucun livre de classe n'en parle vraiment, jamais.",
         "Voici le dossier que l'histoire a rangé trop vite dans un tiroir.",
         "Tu vas découvrir qui a vu les premières flammes et pourquoi on a voulu les oublier.",
         "Ouvrons le dossier, calmement, pièce par pièce.", "Dossier ouvert.", "Commençons."]
SUITE = [["Chapitre un, première phrase.", "Chapitre un, deuxième.", "Chapitre un, troisième."]]

# 1. insertion : une seule fois, dans l'intro, avant le temps visé + 1 phrase, sans toucher aux 2 dernières phrases
p = pilote()
t = p.inserer_flash([list(INTRO)] + [list(c) for c in SUITE])
flash = p.flash_phrase
verifie(flash is not None and t[0].count(flash) == 1, "le flash est inséré une seule fois dans l'introduction")
pos = t[0].index(flash)
verifie(pos >= 2, f"au moins 2 phrases d'accroche avant le flash (position {pos})")
verifie(t[0][-2:] == INTRO[-2:], "les 2 dernières phrases de l'introduction restent à leur place (ouverture du Gardien)")
verifie(len(t[0]) == len(INTRO) + 1 and t[1:] == SUITE, "rien d'autre n'est modifié")
secondes = sum(nb_mots(x) for x in t[0][:pos]) / 2.4
verifie(secondes <= 30, f"le flash démarre avant 0:30 au débit réel de l'intro (≈ {secondes:.0f} s)")
verifie(nb_mots(flash) <= 10, f"le flash tient en 2-3 s ({nb_mots(flash)} mots)")
verifie(INTRO == [x for x in t[0] if x != flash], "l'ordre de l'introduction est conservé")

# 1 bis. cas réel du crash test du 06/12 : phrases de 6, 15, 13, 8, 5, 15, 10, 10, 22 mots → le flash vient après la
# phrase 5 (≈ 25,6 s mesurées sur mots.json), et non après la phrase 7 (34,7 s) comme avec le débit de 2,9 mots/s
reel = [" ".join(["mot"] * n) + "." for n in (6, 15, 13, 8, 5, 15, 10, 10, 22, 7, 12)]
rr = pilote()
tt = rr.inserer_flash([list(reel)] + [list(c) for c in SUITE])
verifie(tt[0].index(rr.flash_phrase) == 6, f"cas réel 06/12 : flash après la phrase 5 (position {tt[0].index(rr.flash_phrase)})")

# 2. rotation : une autre phrase quand il y a déjà des vidéos
p.histo = [{"type": "longue"}]
p.inserer_flash([list(INTRO)] + [list(c) for c in SUITE])
verifie(p.flash_phrase != flash, "la phrase du flash change d'une vidéo à l'autre")

# 3. désactivé, ou introduction trop courte : rien n'est inséré
q = pilote(False)
verifie(q.inserer_flash([list(INTRO)]) == [list(INTRO)] and q.flash_phrase is None, "flash désactivé : texte inchangé")
r = pilote()
court = [["Une.", "Deux phrases.", "Trois phrases ici."]]
verifie(r.inserer_flash(court) == court and r.flash_phrase is None, "introduction trop courte : texte inchangé")

# 4. apparitions du Gardien : l'ouverture reste au chapitre 0, plus de moment « abonnement » quand le flash est actif
class Faux(PiloteLong):
    def __init__(self):
        self.cfg = {"identite": {"gardien": {"apparitions_longue": True}}}


from pipeline import gardien  # noqa: E402

gardien.image = lambda *a, **k: True  # noqa: E731  (portraits absents en simulation)
f = Faux()
a_flash, a_normal = f.apparitions_gardien(8, 2, True), f.apparitions_gardien(8, 2, False)
verifie(a_flash[0] == "ouverture" and a_flash[7] == "cloture", "ouverture au chapitre 0 et clôture au dernier")
verifie("abonnement" not in a_flash.values(), "flash actif : plus d'apparition « abonnement » à mi-parcours")
verifie(a_normal.get(2) == "abonnement", "flash inactif : comportement d'avant conservé")

# 5. plans courts dans la 1re minute
mots = []
for i in range(30):
    for j in range(8):
        mots.append({"debut": i * 5.0 + j * 0.6, "fin": i * 5.0 + j * 0.6 + 0.5, "phrase": i, "mot": "x"})
total = 150.0
base = montage_long.decouper(mots, 30, total, 2.2, 5.0)
rapide = montage_long.decouper(mots, 30, total, 2.2, 5.0, intro={"secondes": 60, "plan_min": 1.8, "plan_max": 3.4})
n_base = sum(1 for x in base if x["debut"] < 60)
n_rapide = sum(1 for x in rapide if x["debut"] < 60)
verifie(n_rapide > n_base, f"plus de plans dans la 1re minute ({n_base} → {n_rapide})")
verifie([x for x in base if x["debut"] >= 60] == [x for x in rapide if x["debut"] >= 60], "après la 1re minute : découpe inchangée")
verifie(montage_long.decouper(mots, 30, total, 2.2, 5.0, intro=None) == base, "sans option intro : découpe d'avant conservée")

print()
if echecs:
    print(f"TEST FLASH ÉCHOUÉ : {len(echecs)} problème(s)")
    sys.exit(1)
print("TEST FLASH RÉUSSI")
