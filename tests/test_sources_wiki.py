"""09/12 : la liste « Pour aller plus loin » d'une longue ne garde que les pages Wikipédia liées au sujet
(Orsay avait reçu Bazaine, Isis, Opéra Garnier…). Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import tendances  # noqa: E402

echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


f = tendances.wiki_pertinentes
t = ["Musée d'Orsay", "Camille sur son lit de mort", "Bazaine", "Isis", "Opéra Garnier"]
verifie("Orsay : seule la page du musée reste", f("Le musée d'Orsay", t) == ["Musée d'Orsay"], f("Le musée d'Orsay", t))
verifie("accents et casse ignorés", f("MUSEE D'ORSAY", ["Musée d'Orsay"]) == ["Musée d'Orsay"])
verifie("Louis XVI : pages liées gardées", f("La mort de Louis XVI", ["Louis XVI", "Exécution de Louis XVI", "Isis"])
        == ["Louis XVI", "Exécution de Louis XVI"])
verifie("aucun lien : liste vide", f("Le Titanic", ["Isis", "Bazaine"]) == [])
verifie("mots vides seuls ne suffisent pas", f("La mort de Louis XVI", ["Mort de Marat", "La Joconde"]) == [])
verifie("ordre conservé", f("Napoléon Bonaparte", ["Bonaparte", "Napoléon Ier"]) == ["Bonaparte", "Napoléon Ier"])

verifie("24/12 : « Il Post » n'est pas le Post-it", f("Post-it", ["Il Post", "Post-it"]) == ["Post-it"],
        f("Post-it", ["Il Post", "Post-it"]))

print("\nÉCHECS : " + ", ".join(echecs) if echecs else "\nTout est vert.")
sys.exit(1 if echecs else 0)
