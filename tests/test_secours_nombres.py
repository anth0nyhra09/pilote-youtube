"""22/12 : l'outil « secours » accepte « vingt-sept » comme « 27 » (Groq juste mais non validé)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import dit_27_ans  # noqa: E402

assert dit_27_ans("pendant près de vingt\u2011sept ans, de 1976 à 2003")
assert dit_27_ans("pendant 27 ans")
assert dit_27_ans("Vingt sept ans")
assert not dit_27_ans("pendant vingt ans, de 1976 à 2003")
assert not dit_27_ans("en 1927")
print("OK")
