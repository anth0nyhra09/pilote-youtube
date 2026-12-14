"""08/12 (Anthony : « elle est parfaite ou on ne la sort pas ») : texte creux, image d'un autre lieu et note moyenne
ne sortent plus sans le contrôle de Claude. Sans réseau."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import exigences, reparation  # noqa: E402
from pipeline.config import load_config  # noqa: E402

CFG = load_config()
CFG["controle_publication"] = {**CFG["controle_publication"], "reparer_au_lieu_de_bloquer": False}  # 13/12 : ces tests visent le mode strict
CFG["modeles"] = {**CFG["modeles"], "depannage": ""}  # le dépannage d'un jour ne doit pas casser ce test
CFG["controle_publication"] = {**CFG["controle_publication"], "relecture_claude_toutes": False}  # 09/12 : ces tests visent les autres motifs


def motifs(qa=None, faits=None):
    return exigences.motifs_retenue(CFG, "2026-12-20", qa, None, faits, longue=False)


assert motifs({"note": 10}) == [] and motifs({"note": 9}) == [] and motifs({"note": 8}) == [] and motifs({}) == []
assert motifs({"note": 7}) == ["contrôle final : 7/10, pas assez bon pour sortir sans relecture"]
assert motifs(faits={"texte_vide": True}) == ["texte largement réécrit à la vérification (risque de texte creux)"]

# une capture signalée est remplacée même si le contrôle laisse publier
assert reparation.a_retoucher({"publier": True, "captures_fautives": [5]})
assert reparation.a_retoucher({"publier": False, "captures_fautives": []})
assert not reparation.a_retoucher({"publier": True, "captures_fautives": []})

orchestre = (RACINE / "pipeline/orchestre.py").read_text(encoding="utf-8")
# 11/12 : une seule base de faits (`_sources`) pour le scénariste, le vérificateur et le contrôle des chiffres
assert "self._sources(sujet)" in orchestre[orchestre.index("def ecrire_script"):orchestre.index("def _actus_recentes")], \
    "le scénariste écrit à partir des mêmes sources que le vérificateur"
assert "self._sources(sujet)" in orchestre[orchestre.index("def verifier"):orchestre.index("def reecrire")]
assert 'self.faits["texte_vide"] = True' in orchestre
assert "gemini-3.5-flash-lite" not in CFG["avance"]["modeles_requis"], "pas d'avance avec les petits modèles"
for nom, mot in (("controle_final", "répète"), ("controle_final", "autre lieu"), ("controle_image", "autre lieu"),
                 ("controle_final_long", "autre lieu")):
    assert mot in (RACINE / f"prompts/{nom}.md").read_text(encoding="utf-8"), (nom, mot)
print("OK")
