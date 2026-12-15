"""15/12 : le contrôle médias accepte la photo récente de l'objet-sujet (sinon 94 refus sur 110 pour une voiture)."""
import pathlib
t = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "controle_medias.md").read_text(encoding="utf-8")
assert "EXCEPTION OBJET" in t and "jamais pour une personne" in t
print("OK test_exception_objet")
