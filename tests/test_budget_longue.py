"""15/12 : le plafond d'images d'une longue doit tenir dans le budget du jour avec la réserve du Short."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import yaml
cfg = yaml.safe_load(open(pathlib.Path(__file__).resolve().parent.parent / "config.yaml", encoding="utf-8"))
L, g = cfg["longue"], cfg["garde_fous"]
assert L["neurones_max"] + g["neurones_max_par_video"] <= g["neurones_jour"] + 0.01 * g["neurones_jour"], "longue + Short > budget du jour"
print("OK test_budget_longue")
