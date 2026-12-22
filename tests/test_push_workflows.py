"""22/12 : push refusé (2 écritures en même temps) → « git rebase --abort » échouait sous bash -e, plus aucun nouvel essai,
le Short du jour envoyé mais absent de l'historique. L'abandon d'un rebase ne doit jamais arrêter la boucle."""
from pathlib import Path

for f in (Path(__file__).resolve().parents[1] / ".github" / "workflows").glob("*.yml"):
    for ligne in f.read_text(encoding="utf-8").splitlines():
        if "rebase --abort" in ligne:
            assert "|| true" in ligne.split("rebase --abort", 1)[1].split("sleep")[0], f"{f.name} : {ligne.strip()}"
print("OK push des workflows")
