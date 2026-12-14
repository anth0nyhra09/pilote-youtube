"""14/12 : « Emperor penguins and the Tour de Pise rock » pris pour la tour de Pise. Sans réseau.
Lancer : python tests/test_homonyme.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.medias import pertinent  # noqa: E402

a = "tour de pise | Tour de Pise"
manchots = "Anaglyphic picture of Emperor penguins and the Tour de Pise rock"
cas = [("rocher d'Antarctique écarté", not pertinent(manchots, "Tour de Pise", a, principal=manchots)),
       ("vraie tour gardée", pertinent("Tour de Pise-2017", "Tour de Pise", a, principal="Tour de Pise-2017")),
       ("sujet polaire : manchots permis", pertinent("Manchot empereur en Terre Adélie", "Manchot empereur",
                                                     "Manchot empereur", principal="Manchot empereur en Terre Adélie"))]
for nom, ok in cas:
    print(("✓ " if ok else "✗ ") + nom)
sys.exit(0 if all(ok for _, ok in cas) else 1)
