"""28/12 (Anthony : « ajuster la production en fonction des retours des anciennes vidéos ») : les leçons du carnet
n'arrivaient ni aux agents qui choisissent les images ni aux contrôles (longue Hublot : train, vanne, carte électronique).
Et une retouche repartait des textes d'origine : les corrections déjà appliquées au titre et à la description sautaient."""
import json
import sys
import tempfile
from pathlib import Path

racine = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(racine))
from pipeline import identite, orchestre, retouche  # noqa: E402
from pipeline.config import load_config  # noqa: E402

lecons = [{"regle": "LEÇON-DOC requêtes d'archives", "pour": "documentaliste"},
          {"regle": "LEÇON-TOUS chaque plan visuel colle à la phrase", "pour": "tous"},
          {"regle": "LEÇON-ABO termine par l'appel à l'abonnement", "pour": "tous"},
          {"regle": "LEÇON-REDAC un chiffre par phrase", "pour": "redacteur"},
          {"regle": "LEÇON-CONTROLE rejeter toute image d'un autre véhicule", "pour": "controle"},
          {"regle": "LEÇON-PROCESS corriger avant la sortie, ni plan B", "pour": "controle"},
          {"regle": "LEÇON-FAIT une date se lit dans la source", "pour": "verificateur"}]
vrai, vraie_feuille = identite.LECONS, orchestre.algorithme_texte
identite.LECONS = Path(tempfile.mkdtemp()) / "lecons.json"
identite.LECONS.write_text(json.dumps({"regles": lecons}, ensure_ascii=False), encoding="utf-8")
orchestre.algorithme_texte = lambda cfg, pour="tous": ""
try:
    p = orchestre.Pilote.__new__(orchestre.Pilote)
    p.cfg = load_config()
    for agent in ("documentaliste", "directeur_artistique", "monteur", "controle_medias", "controle_image",
                  "controle_final", "controle_final_long"):
        t = p._feuille(agent)
        assert "LEÇON-TOUS" in t, f"{agent} ne reçoit pas les leçons sur les images"
        assert "LEÇON-ABO" not in t and "LEÇON-REDAC" not in t and "LEÇON-PROCESS" not in t, (agent, t)
    assert "LEÇON-DOC" in p._feuille("documentaliste") and "LEÇON-DOC" not in p._feuille("monteur")
    assert "LEÇON-CONTROLE" in p._feuille("controle_medias") and "ne les assouplissent jamais" in p._feuille("controle_medias")
    assert "LEÇON-CONTROLE" not in p._feuille("documentaliste")
    v = p._feuille("verificateur")
    assert "LEÇON-FAIT" in v and "LEÇON-TOUS" not in v
    assert p._feuille("controle_voix") == "" and p._feuille("scenariste") == ""  # le scénariste les a déjà (_ctx)
finally:
    identite.LECONS, orchestre.algorithme_texte = vrai, vraie_feuille

# avec le VRAI carnet : la leçon tirée de la longue Hublot atteint le contrôle des images et le documentaliste
assert "intérieur de train" in identite.lecons_retour("controle_medias", True)
assert "métaphore" in identite.lecons_retour("documentaliste", False)

# une retouche repart de textes.json : les corrections déjà appliquées (ancien identifiant compris) sont reposées
meta = {"titre": "Ancien titre", "description": "Phrase exagérée. Suite."}
corr = [{"video_id": "v1", "remplacer": [["Ancien titre", "Nouveau titre"]], "fait": "2026-12-28"},
        {"video_id": "v2", "remplacer": [["Phrase exagérée. ", ""]], "fait": "2026-12-28"},
        {"video_id": "autre", "remplacer": [["Suite", "Fin"]], "fait": "2026-12-28"}]
m = retouche.corrections_reposees(meta, {"v1", "v2", None}, corr)
assert m == {"titre": "Nouveau titre", "description": "Suite."} and meta["titre"] == "Ancien titre"
print("test_lecons_agents OK")
