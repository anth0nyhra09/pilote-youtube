"""18/12 : la longue « Appel du 18 juin » disait 2 ou 3 fois la même idée avec d'autres mots. python tests/test_redites.py"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import faits  # noqa: E402

REEL = json.loads((Path(__file__).parent / "donnees" / "longue_appel_18_juin_redites.json").read_text(encoding="utf-8"))


def test_texte_reel_redit():
    r = faits.redites(REEL)
    paires = {tuple(int(x) for x in d.replace("phrases ", "").split(" : ")[0].split(" et ")) for d in r}
    for attendue in [(7, 19), (36, 37), (66, 72), (10, 71)]:  # Pétain, 100 000 francs, appel aux ingénieurs, diffusion
        assert attendue in paires, (attendue, r)
    assert len(r) >= 5


def test_longue_les_retire_un_short_non():
    assert any("même idée" in d for d in faits.defauts_texte(REEL, "", "Charles de Gaulle", sans_fait=False))
    assert not any("même idée" in d for d in faits.defauts_texte(REEL[:25], "", "Charles de Gaulle", sans_fait=True))


def test_texte_sain():
    sain = ["Le 10 septembre 1898, une femme en noir s'effondre sur un quai de Genève.",
            "Elle se relève, monte à bord du bateau et s'évanouit en pleine traversée du lac.",
            "Le médecin découvre une minuscule blessure sous le sein gauche.",
            "La lime d'un anarchiste italien, Luigi Lucheni, a traversé le cœur.",
            "L'impératrice Élisabeth meurt à 60 ans, sans avoir compris ce qui lui arrivait.",
            "Lucheni sera condamné à la prison à vie et se pendra en 1910."]
    assert faits.redites(sain) == []


def test_meme_chiffre_redit_plus_loin():
    """30/12, longue Rubik : la même réponse chiffrée dite deux fois, à cinq phrases d'écart."""
    texte = ["La démonstration est formelle : n'importe quel cube mélangé peut être résolu en 20 mouvements de face maximum.",
             "Le Nombre de Dieu est désormais connu : il est exactement de vingt.",
             "La position appelée superflip demande le plus long chemin.",
             "Les champions de vitesse continuent de repousser leurs limites.",
             "En 2010, des scientifiques ont démontré que n'importe quelle position du cube peut être résolue en 20 mouvements maximum."]
    assert "phrases 1 et 5 : même idée redite" in faits.redites(texte)


def test_short_meme_chiffre_meme_tournure():
    azerty = ["Résultat, tu réalises près de 59 % des frappes avec la main gauche.",
              "En 2019, l'AFNOR a normalisé le BÉPO en même temps qu'un nouvel AZERTY.",
              "Tu réalises près de 59 % des frappes à gauche, abonne-toi pour le prochain."]
    assert faits.doublons(azerty) == ["phrases 3 et 1 : la même phrase répétée"]  # l'abonnement reste
    assert faits.doublons(["Le premier vol du Concorde a eu lieu en 1969 à Toulouse.",
                           "Le dernier vol du Concorde a eu lieu en 2003 à Toulouse."]) == []


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("OK", nom)
