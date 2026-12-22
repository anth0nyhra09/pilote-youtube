"""22/12 : un candidat n'est validé qu'avec un examen parfait ; 3 fautes l'arrêtent."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main  # noqa: E402

CORR = {"Concorde": "vingt-sept ans", "Eiffel": "1889", "Lune": "Neil Armstrong", "Berlin": "1989"}


def bon(q):
    for phrase, verdict, _ in main.EXAMEN:
        if phrase in q:
            return json.dumps({"verdict": verdict, "correction": next((v for k, v in CORR.items() if k in phrase), "")})


b, t, f = main.examen(bon, json.loads)
assert (b, t, f) == (14, 14, [])
b, t, f = main.examen(lambda q: '{"verdict": "faux", "correction": "28 ans"}', json.loads)
assert len(f) == 3 and b < t
print("OK")
