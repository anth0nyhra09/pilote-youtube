"""08/12 : longue Orsay refusée. Wikimedia Commons avait renvoyé un plan des dossiers Epstein (« EFTA00001488 », FBI),
une photo de mariage, une calculatrice… Les cas ci-dessous sont les vrais fichiers de ce jour-là."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import exigences, medias, montage, securite  # noqa: E402

echecs = []


def verifie(cond, nom):
    print(("  ✓ " if cond else "  ✗ ") + nom)
    if not cond:
        echecs.append(nom)


# --- 1. fichiers jamais acceptables, quel que soit le sujet ----------------------------------------------------------
for t in ("EFTA00001488 - Detailed architectural floor plan from the late 1970s Federal Bureau of Investigation",
          "Category: 2019 FBI raid on Epstein's townhouse", "Jeffrey Epstein house interior 05",
          "Manhattan Federal Ghislaine Maxwell trial evidence exhibits", "Crime scene photograph 1975",
          "Gustave Courbet - L'Origine du monde", "Courbet The Origin of the World", "Female nude study 1890",
          "Paris street with swastika flags 1940", "Mugshot of a suspect"):
    verifie(securite.fichier_interdit(t), f"fichier interdit : {t[:70]}")
for t in ("Gare d'Orsay vue de la Seine 1900", "Evidence of the Eiffel Tower construction",
          "La Nuit étoilée Vincent van Gogh", "Pont Royal and Musée d'Orsay, Paris"):
    verifie(not securite.fichier_interdit(t), f"fichier normal accepté : {t[:60]}")

# --- 2. une archive doit nommer ce qui est cherché (ou le sujet) -----------------------------------------------------
ORSAY = "Gare d'Orsay"
for requete, texte in (
        ("architectural floor plan late 1970s", "Detailed architectural floor plan from the late 1970s of a residence"),
        ("press photographers vintage camera", "Best Wedding Photography Picture about Professional Photographers"),
        ("vintage mechanical calculator", "Vintage Swift Mechanical Calculator, Made In Hong Kong"),
        ("hand writing signature document", "Hånd som skriver"),
        ("Orsay hotel project floor plan", "Floor plan of a hotel in New York")):
    verifie(not medias.pertinent(texte, requete, ORSAY), f"hors sujet écarté : {texte[:60]}")
for requete, texte in (
        ("architectural floor plan late 1970s", "Plan de la gare d'Orsay 1900"),
        ("Georges Pompidou 1970", "Georges Pompidou en 1969"),
        ("Claude Monet water lilies", "Seerosen Water Lilies Claude Monet"),
        ("Valéry Giscard d'Estaing portrait", "Valery Giscard d'Estaing (1975)"),
        ("train station interior 1900", "Interieur de la gare d'Orsay, agence Rol"),
        ("RMS Titanic 1912", "Titanic leaving Southampton")):
    verifie(medias.pertinent(texte, requete, ORSAY), f"archive du sujet gardée : {texte[:60]}")
verifie(medias.pertinent("Great Pyramid of Giza", "Egyptian pyramids", "Pyramides"), "pluriel et singulier du même nom")
verifie(not medias.pertinent("Paris Sainte Chapelle interior", "stained glass", "Mont-Saint-Michel"),
        "« saint » seul ne suffit pas (Sainte-Chapelle sur le Mont-Saint-Michel)")
verifie(medias.pertinent("Le Mont Saint-Michel au soleil", "abbey aerial", "Mont-Saint-Michel"), "Mont-Saint-Michel gardé")
verifie(medias.pertinent("n'importe quoi", "old black and white photo", ""), "sans aucun repère : on ne juge pas")


# --- 3. la recherche Commons applique les deux barrières, requête raccourcie comprise ---------------------------------
def page(i, titre, desc="", cats="", auteur="x"):
    meta = {"LicenseShortName": {"value": "Public domain"}, "ObjectName": {"value": titre}, "Artist": {"value": auteur},
            "ImageDescription": {"value": desc}, "Categories": {"value": cats}}
    return {"index": i, "pageid": i, "title": f"File:{titre}.jpg", "imageinfo": [{
        "extmetadata": meta, "mime": "image/jpeg", "width": 1600, "url": f"https://x/{i}.jpg",
        "thumburl": f"https://x/thumb/{i}.jpg/1280px-{i}.jpg"}]}


PAGES = [page(1, "EFTA00001488 - Detailed floor plan", "residence", "2019 FBI raid on Epstein's townhouse"),
         page(2, "Floor plan of a house", "a house"),
         page(3, "Sans titre 12", "Plan de la gare d'Orsay", "Gare d'Orsay")]
demandes = []
vrai_get, vrai_mock = medias._get, medias.mock_mode
medias._get = lambda url, **kw: (demandes.append(kw["params"]), {"query": {"pages": {str(p["pageid"]): p for p in PAGES}}})[1]
medias.mock_mode = lambda: False
try:
    r = medias.chercher("architectural floor plan late 1970s", "archive", commons_seul=True, ancre=ORSAY)
    verifie([c["id"] for c in r] == ["commons-3"], f"seul le plan d'Orsay est proposé ({[c['id'] for c in r]})")
    verifie("ImageDescription" in demandes[0]["iiextmetadatafilter"] and "Categories" in demandes[0]["iiextmetadatafilter"],
            "description et catégories demandées à Wikimedia")
    verifie(r and r[0].get("titre") == "Sans titre 12", "le titre du fichier est gardé pour le contrôle d'images")
finally:
    medias._get, medias.mock_mode = vrai_get, vrai_mock

# --- 4. le Gardien ne désigne pas à l'écran une preuve que personne n'a vérifiée ------------------------------------
for phrase in ("Regarde bien ce croquis officiel : le projet de béton était déjà totalement validé.",
               "Regardez cette photo : on y voit l'architecte.", "Voici le document signé de sa main.",
               "Regarde ce plan officiel, signé en 1970."):
    verifie(exigences.preuve_inventee(phrase), f"preuve montrée repérée : {phrase}")
for phrase in ("Regarde bien ce détail du récit.", "Regarde comment la verrière a été restaurée.",
               "Garde cette image en tête.", "Les architectes dessinent un nouveau plan."):
    verifie(not exigences.preuve_inventee(phrase), f"phrase normale acceptée : {phrase}")

# --- 5. planche de relecture d'une longue : toute la vidéo, pas 6 images ---------------------------------------------
with tempfile.TemporaryDirectory() as d:
    video, planche = Path(d) / "v.mp4", Path(d) / "p.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:d=120:r=5", str(video)],
                   check=True)
    montage.planche_longue(video, 120.0, planche)
    taille = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                             str(planche)], capture_output=True, text=True).stdout.strip()
    verifie(taille == "1920,405", f"une image toutes les 6 s, 8 par ligne ({taille})")

print("OK" if not echecs else f"{len(echecs)} échec(s)")
sys.exit(1 if echecs else 0)
