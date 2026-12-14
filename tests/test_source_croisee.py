"""14/12 (Short Tour de Pise refusé) : faits repris tels quels de Wikipédia français (« pieux de 15 m », « 60 m3 ») et
vérifiés contre cette même page. Le vérificateur (Short et longue) doit recevoir une 2e source : Wikipédia anglais.
Sans réseau. Lancer : python tests/test_source_croisee.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("PILOTE_MOCK", None)

from pipeline import tendances  # noqa: E402

echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


EN = ("The Leaning Tower of Pisa is a bell tower.\n\nSome unrelated paragraph about bells and music.\n\n"
      "Between 1999 and 2001, engineers removed 38 cubic metres of soil from under the raised side.")


class Rep:
    def __init__(self, d):
        self.d = d

    def json(self):
        return self.d


def faux_get(url, **kw):
    p = kw["params"]
    anglais = url.startswith("https://en.")
    if p.get("list") == "search":
        return Rep({"query": {"search": [{"title": "Tour de Pise"}]}})
    if p.get("prop") == "langlinks":
        return Rep({"query": {"pages": {"1": {"langlinks": [{"*": "Leaning Tower of Pisa"}]}}}})
    texte = EN if anglais else "La tour de Pise.\n\nEn 1999, 60 m3 d'argile sont extraits."
    return Rep({"query": {"pages": {"1": {"title": "Leaning Tower of Pisa" if anglais else "Tour de Pise",
                                          "extract": texte}}}})


tendances.requests.get = faux_get
src = tendances.sources_sujet({"sujet": "Tour de Pise", "wiki": "tour de pise"})
verifie("la 2e source (anglais) est fournie", "38 cubic metres" in src.get("anglais", ""), src.keys())
verifie("elle ne valide aucun chiffre (absente de « complet »)", "38 cubic" not in src["complet"])
bloc = tendances.bloc_croise(src, ["En 1999, on extrait 60 m3 d'argile."])
verifie("bloc donné au vérificateur : passage de l'année et règle de désaccord",
        "38 cubic metres" in bloc and "RETIRE" in bloc, bloc)
verifie("sans article anglais : bloc vide", tendances.bloc_croise({"llm": "x"}, ["a"]) == "")

# les deux vérificateurs envoient bien ce bloc
for fichier in ("orchestre.py", "longue.py"):
    code = (Path(tendances.__file__).parent / fichier).read_text(encoding="utf-8")
    verifie(f"{fichier} : le bloc est ajouté à la demande du vérificateur", "tendances.bloc_croise(" in code)

print("\nÉCHECS : " + ", ".join(echecs) if echecs else "\nTout est vert.")
sys.exit(1 if echecs else 0)
