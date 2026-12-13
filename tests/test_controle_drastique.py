"""09/12 (Anthony, Short Concorde : images sans rapport, faux avion) : contrôle drastique, sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import exigences  # noqa: E402
from pipeline.config import load_config  # noqa: E402

CFG = load_config()
CFG["controle_publication"] = {**CFG["controle_publication"], "reparer_au_lieu_de_bloquer": False}  # 13/12 : ces tests visent le mode strict
echecs = []


def verifie(nom, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + nom + ("" if cond else f"  → {detail}"))
    if not cond:
        echecs.append(nom)


def cap(*liens):
    return [{"n": k + 1, "montre": "x", "lien_sujet": l} for k, l in enumerate(liens)]


# --- phrases vagues (celles du Concorde)
verifie("« peut parfois » détecté", exigences.phrases_molles(["Une éclipse peut parfois être interceptée."]))
verifie("« s'est déroulé avec succès » détecté", exigences.phrases_molles(["Ce vol d'essai s'est déroulé avec succès."]))
verifie("phrase précise acceptée", not exigences.phrases_molles(["Le 30 juin 1973, le Concorde 001 suit l'ombre de la Lune pendant 74 minutes."]))

# --- contrôle final : description de chaque capture obligatoire
qa = exigences.durcir_controle({"publier": True, "note": 10}, 6, 1)
verifie("sans par_capture : contrôle non rendu", qa.get("ia_impossible") is True)
qa = exigences.durcir_controle({"publier": True, "note": 10, "par_capture": cap("sujet", "sujet")}, 6, 1)
verifie("description incomplète : contrôle non rendu", qa.get("ia_impossible") is True)

# --- une capture hors sujet : remplacée, note ≤ 6, vidéo non publiable
qa = exigences.durcir_controle({"publier": True, "note": 10, "par_capture": cap("ambiance", "hors_sujet", "sujet", "hors_sujet", "sujet", "sujet")}, 6, 1)
verifie("hors sujet : captures 2 et 4", qa["captures_hors_sujet"] == [2, 4], qa.get("captures_hors_sujet"))
verifie("hors sujet : à remplacer", qa["captures_fautives"] == [2, 4])
verifie("hors sujet : note ≤ 6 et publier faux", qa["note"] <= 6 and qa["publier"] is False)
verifie("hors sujet : motif de retenue", any("sans rapport" in m for m in exigences.motifs_retenue(CFG, "2026-12-10", qa, None, None, longue=False)))

# --- trop d'ambiance
qa = exigences.durcir_controle({"publier": True, "note": 10, "par_capture": cap("ambiance", "ambiance", "sujet", "sujet", "sujet", "sujet")}, 6, 1)
verifie("2 ambiances sur 6 : note ≤ 8", qa["note"] <= 8)

# --- vidéo irréprochable : seule la relecture de Claude la retient
qa = exigences.durcir_controle({"publier": True, "note": 10, "par_capture": cap("sujet", "sujet", "ambiance", "sujet", "sujet", "sujet")}, 6, 1)
m = exigences.motifs_retenue(CFG, "2026-12-10", qa, {}, {}, longue=False, phrases=["Le 30 juin 1973, le Concorde suit l'ombre."])
verifie("irréprochable : sort sans relecture de Claude (12/12)", m == [], m)
verifie("config : relecture de Claude réservée aux sujets sensibles (12/12)", CFG["controle_publication"]["relecture_claude_toutes"] is False)
verifie("phrase vague → motif", any("vague" in x for x in exigences.motifs_retenue(CFG, "2026-12-10", qa, {}, {}, longue=False, phrases=["Il peut parfois arriver que."])))

print("\nÉCHECS : " + ", ".join(echecs) if echecs else "\nTout est vert.")
sys.exit(1 if echecs else 0)
