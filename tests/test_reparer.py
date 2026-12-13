"""13/12 (Anthony : réglages du début décembre, avec contrôle et réparation) : ce qui bloque encore, ce qui ne bloque plus."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import exigences  # noqa: E402
from pipeline.config import load_config  # noqa: E402

CFG = load_config()
assert exigences.reparer_au_lieu_de_bloquer(CFG)


def bloque(qa, monet=None, faits=None, longue=False, **k):
    return exigences.motifs_bloquants(CFG, qa, monet, faits, longue=longue, **k)


assert bloque({"note": 6}, phrases=["Certains disent que c'est fou."],
              alertes=["voix refusée par le contrôle (6/10)"]) == []
assert bloque({"note": 6}, faits={"texte_vide": True}) == []
assert bloque({"note": 8}, {"note": 6}, longue=True) == []
assert bloque({"ia_impossible": True, "note": 9})
assert bloque({"note": None})
assert bloque({"note": 9, "captures_hors_sujet": [2]})
assert bloque({"note": 9}, faits={"premisse_douteuse": True})
assert bloque({"note": 9}, faits={"preuve_inventee": True})
assert bloque({"note": 9}, alertes=["contrôle des images impossible"])
assert bloque({"note": 9}, {"note": 9, "bloquer": True}, longue=True)
assert exigences.motifs_retenue(CFG, "2026-12-20", {"note": 6}, None, {}, longue=False,
                                phrases=["Certains disent que c'est fou."]) == []
print("OK")
