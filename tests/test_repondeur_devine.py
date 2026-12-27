"""27/12 : le répondeur a inventé la cause de l'arrêt d'une production. La consigne doit rester dans son prompt."""
from pathlib import Path

p = (Path(__file__).resolve().parent.parent / "prompts" / "repondeur.md").read_text(encoding="utf-8")
assert "Jamais une\n  explication générale devinée" in p and 'action "signaler"' in p
print("OK test_repondeur_devine")
