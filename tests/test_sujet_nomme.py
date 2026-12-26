"""25/12 : Short General Sherman (« texte trop long » avait retiré la seule phrase qui nommait l'arbre ; la voix commençait par
« Sa plus grosse branche ») et longue Hunger Games (photos de Comic-Con sur 60 plans, phrases redites, « SANS FOND VERT »).
python tests/test_sujet_nomme.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import exigences, faits, medias  # noqa: E402
from pipeline.config import nb_mots  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

SHERMAN = ["Sa plus grosse branche, tombée en 2006, mesurait plus de deux mètres de diamètre.",
           "Situé dans la Giant Forest, son tronc affiche un volume de 1 487 m³.",
           "En 1931, il est identifié comme étant le plus grand arbre au monde.",
           "Protégé du feu en 2021, ce géant millénaire résiste encore.",
           "S'il mesure 83,8 mètres de haut, c'est son volume qui en fait l'organisme le plus imposant.",
           "Un nouveau classement chaque semaine : abonne-toi pour voir le prochain."]


def test_sujet_jamais_nomme_et_possessif_en_tete():
    d = faits.referents_de_tete(SHERMAN, "General Sherman (arbre)")
    assert any("jamais nommé" in x for x in d), d
    assert any(x.startswith("phrase 1 :") for x in d), d
    assert any("jamais nommé" in x for x in faits.defauts_texte(SHERMAN, "", "General Sherman (arbre)"))


def test_texte_qui_nomme_son_sujet():
    bon = ["Le plus gros arbre du monde a porté le nom de Karl Marx.", "On l'appelle aujourd'hui General Sherman."]
    assert faits.referents_de_tete(bon, "General Sherman (arbre)") == []
    assert faits.referents_de_tete(["Il y a des rivets sur ton jean.", "Le jean date de 1873."], "Jeans") == []
    assert faits.referents_de_tete(["Pourquoi ton clavier est-il en désordre ?", "C'est l'AZERTY."], "AZERTY") == []


def test_sujet_phrase_non_exige():
    titre = "La forêt de Notre-Dame : 1 300 chênes au-dessus des voûtes"
    assert faits.referents_de_tete(["La charpente brûle le 15 avril 2019.", "Elle datait du XIIIe siècle."], titre) == []


def test_le_raccourci_garde_la_phrase_qui_nomme():
    class P:
        cfg = {"format": {"phrases_max": 5, "phrases_min": 4, "duree_min": 10, "duree_max": 60},
               "voix": {"debit_cible": 1.0, "debit_reel": 3.0}}
        _mots_maxi = Pilote._mots_maxi

    ph = ["Cet arbre pèse plus de mille tonnes.", "Il mesure 83 mètres.",
          "C'est le General Sherman, un séquoia géant de la Giant Forest en Californie, très ancien.",
          "Il date de 2 200 ans.", "Ses branches sont énormes.", "Abonne-toi pour la suite."]
    s = Pilote._raccourcir(P(), {"phrases": list(ph)}, "General Sherman (arbre)")
    assert len(s["phrases"]) == 5 and ph[2] in s["phrases"], s["phrases"]
    assert sum(map(nb_mots, s["phrases"])) < sum(map(nb_mots, ph))


def test_superlatif_organisme_conteste():
    d = faits.affirmations_sans_appui(SHERMAN, "Le General Sherman est le plus gros organisme vivant à tige unique.")
    assert any("phrase 5" in x for x in d), d


def test_redites_voisines():
    ph = ["La musique aux accents de péplum renforce cette atmosphère d'empire impitoyable.",
          "La musique, notamment avec les trompettes, donne au film des accents de péplum.",
          "Le tournage a commencé à Atlanta.", "Le premier volet est réalisé par Gary Ross."]
    assert any("1 et 2" in x for x in faits.redites(ph)), faits.redites(ph)


def test_photos_d_evenement_ecartees():
    for t in ["SDCC 2015 - Conan O'Brien", "Hunger Games cosplay at Fan Expo Denver", "Hunger Games Mall Tour - the fans",
              "Joseph Zada at the world premiere of the hunger games", "WonderCon 2012 - Katniss"]:
        assert medias.photo_d_evenement(t, "Hunger Games"), t
    for t in ["Hala Stulecia we Wrocławiu", "Swan House Atlanta", "Panneaux solaires", "Premiere locomotive 1829"]:
        assert not medias.photo_d_evenement(t, "Hunger Games"), t
    assert not medias.photo_d_evenement("Cosplay at Japan Expo", "cosplay japan expo")


def test_deux_images_en_boucle_bloquees():
    assert exigences.images_repetees(["a.jpg", "b.jpg"] * 9)
    assert exigences.images_repetees([f"{i}.jpg" for i in range(8)] * 2) == []


def test_claude_levi_strauss_ecarte():
    for t in ["Levi-strauss 260 (cropped) UNESCO/Michel Ravassard", "Raymond Lévi-Strauss Fillette de l'Aven",
              "uit aan prof Claude Levi Strauss in Tropenmuseum"]:
        assert not medias.pertinent(t, "Levi Strauss portrait", "Jeans | Jeans"), t
    assert medias.pertinent("Levi Strauss-Museum Buttenheim 01", "Levi Strauss portrait", "Strauss")


def test_promesse_sans_preuve():
    for t in ["SANS FOND VERT", "SANS TRUCAGE", "Sans abuser du fond vert", "sans abuser des effets numériques"]:
        assert faits.promesse_sans_preuve(t), t
    for t in ["DES DÉCORS RÉELS", "SANS LE SAVOIR", "PERSONNE NE SAVAIT"]:
        assert not faits.promesse_sans_preuve(t), t
    # 26/12 : « INTERDIT PAR LA LOI » alors que la voix off ne parlait que d'une coutume
    voix = "Il est formellement interdit d'y cacher la moindre fève. La Loire sépare deux recettes."
    for t in ["INTERDIT PAR LA LOI", "C'EST ILLÉGAL", "PEINE DE PRISON"]:
        assert faits.promesse_sans_preuve(t, voix), t
    assert not faits.promesse_sans_preuve("INTERDIT PAR LA LOI", "Une loi de 1905 l'interdit.")
    assert not faits.promesse_sans_preuve("PAS DE FÈVE À L'ÉLYSÉE", voix)


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("OK", nom)
