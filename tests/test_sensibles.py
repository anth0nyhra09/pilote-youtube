"""Contrôle obligatoire de Claude pour les sujets sensibles (06/12) : python tests/test_sensibles.py
Détection par le code, mise en attente (privé, sans date de sortie), décisions de Claude, Short et longue en simulation."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import sensibles  # noqa: E402
from pipeline.config import ROOT, ids_ignores, load_config  # noqa: E402

echecs = []


def verifie(ok: bool, texte: str) -> None:
    print(("✅ " if ok else "❌ ") + texte)
    if not ok:
        echecs.append(texte)


CFG = load_config()

# --- 1. détection : ce qui doit être contrôlé, et ce qui doit passer ---------------------------------------------------
doit_etre_controle = {
    "Hitler : l'ascension d'un dictateur": "hitler",
    "Les secrets de la GESTAPO": "gestapo",
    "Le Troisième Reich en 1936": "troisieme reich",
    "Comment le nazisme a pris le pouvoir": "nazi",
    "Les néonazis en Europe": "neonazi",
    "Un génocide oublié": "genocid",
    "L'attentat du 13 novembre": "attentat",
    "Les SS dans le village": "SS",
    "Staline et Mussolini": "staline",
    "L'Etat islamique": "etat islamique",
    "Le camp d'Auschwitz": "auschwitz",
    "Le régime de Vichy": "vichy",
}
for texte, mot in doit_etre_controle.items():
    t = sensibles.detecter(CFG, texte)
    verifie(any(m.lower().startswith(mot.lower()) for m in t), f"contrôlé : « {texte} » → {t}")

doit_passer = ["Le naufrage du Titanic", "La tour Eiffel : le détail oublié", "Concorde : le dernier vol",
               "Le Mont-Saint-Michel et ses marées", "Coupe du monde 98 : la finale", "Le viaduc de Millau",
               "Un violon de 1700", "Le tunnel sous la Manche", "Les Américains à Paris", "Il est assez grand",
               "Le Louvre et la Joconde", "Napoléon à Austerlitz", "Louis XIV et Versailles"]
for texte in doit_passer:
    t = sensibles.detecter(CFG, texte)
    verifie(t == [], f"passe : « {texte} » → {t}")

# accents, majuscules, structures imbriquées (dict, listes)
verifie(sensibles.detecter(CFG, {"a": ["rien", {"b": "Un GÉNOCIDE"}]}) == ["genocid"], "texte imbriqué, accents et majuscules")
verifie(sensibles.detecter(CFG, None, "", []) == [], "objets vides ou None sans erreur")
verifie(sensibles.detecter({"controle_sensible": {"actif": False}}, "Hitler") == [], "désactivable seulement par la config")
verifie(sensibles.detecter({"controle_sensible": {"mots_en_plus": ["minitel"]}}, "Le Minitel") == ["minitel"],
        "mots_en_plus de config.yaml")
verifie(sensibles.conf(CFG)["actif"] is True, "contrôle actif dans config.yaml")
ex = sensibles.extraits("Un long texte. Puis Hitler arrive au pouvoir en 1933.", ["hitler"])
verifie(len(ex) == 1 and "Hitler" in ex[0], f"extrait du passage : {ex}")

# --- 2. mise en attente : dossier de relecture, historique, jamais de date de sortie -------------------------------------
dossier_sim = ROOT / "sortie" / "simulation" / "data" / "controle_claude"
shutil.rmtree(dossier_sim, ignore_errors=True)
entree = {"type": "short", "video_id": "VID_TEST", "url": "https://youtube.com/shorts/VID_TEST", "sujet": "Hitler en 1933",
          "titre": "Hitler en 1933", "statut": "fabriquee", "publication": "2026-12-09T17:30:00Z"}
meta = {"titre": "Hitler en 1933", "description": "Un fait factuel.", "tags": ["histoire"], "commentaire": "Et toi ?"}
fiche = sensibles.mettre_en_attente(CFG, entree, ["hitler"], meta=meta, voix_off={"phrases": ["Phrase un.", "Phrase deux."]},
                                    video=None)
verifie(entree["controle_claude"]["etat"] == "en_attente", "historique : état « en_attente »")
verifie("publication" not in entree, "aucune date de publication tant que Claude n'a pas validé")
verifie((dossier_sim / "VID_TEST" / "fiche.json").exists() and (dossier_sim / "VID_TEST" / "voix_off.txt").exists(),
        "dossier de relecture écrit (en simulation : sortie/simulation/data/, jamais data/)")
verifie(not (ROOT / "data" / "controle_claude" / "VID_TEST").exists(), "la simulation n'écrit pas dans data/")
verifie(fiche["a_verifier"] and fiche["ou_dans_le_texte"], "fiche : liste de contrôle + passages sensibles")
verifie(sensibles.en_attente(entree), "en_attente() reconnaît la vidéo")
verifie("VID_TEST" in ids_ignores([entree]), "une vidéo en attente est exclue de toute analyse")

# --- 3. décisions de Claude ----------------------------------------------------------------------------------------------
now = dt.datetime(2026, 12, 9, 12, 0, tzinfo=dt.timezone.utc)


def lot() -> list[dict]:
    return [{"video_id": f"V{i}", "titre": f"Vidéo {i}", "statut": "fabriquee", "verrouillee": True,
             "controle_claude": {"etat": "en_attente", "motifs": ["hitler"]}, "commentaire_en_attente": "Et toi ?"}
            for i in (1, 2, 3)] + [{"video_id": "OK", "titre": "Normale", "statut": "publiee",
                                    "publication": "2026-12-01T17:30:00Z"}]


histo = lot()
dec = [{"video_id": "V1", "decision": "valider", "note": "factuel, rien à redire"},
       {"video_id": "V2", "decision": "valider", "publier_a": "2026-12-09T16:30:00Z"},
       {"video_id": "V3", "decision": "refuser", "note": "images douteuses"}]
faites, erreurs, msgs = sensibles.appliquer_decisions(histo, dec, None, now)
verifie((faites, erreurs, len(msgs)) == (3, 0, 3), f"3 décisions appliquées : {(faites, erreurs, len(msgs))}")
v1, v2, v3 = histo[0], histo[1], histo[2]
verifie(v1["statut"] == "publiee" and v1["publication"] == "2026-12-09T12:00:00Z" and "verrouillee" not in v1,
        "valider tout de suite → publiée, date posée")
verifie(v1["controle_claude"]["etat"] == "valide" and v1["controle_claude"]["note"] == "factuel, rien à redire",
        "état « valide » + note de Claude")
verifie(v2["statut"] == "programmee" and v2["publication"] == "2026-12-09T16:30:00Z", "valider à une heure → programmée")
verifie(v3["statut"] == "reserve" and v3["verrouillee"] and v3["controle_claude"]["etat"] == "refuse",
        "refuser → réserve, reste privée")
apres = "2026-12-10T00:00:00Z"  # une fois V1 et V2 sorties (avant, une vidéo à venir est hors statistiques)
verifie("VID" not in "".join(ids_ignores(histo, apres)) and "V3" in ids_ignores(histo, apres)
        and "V1" not in ids_ignores(histo, apres),
        "refusée exclue des analyses, validée comptée")
verifie(all(d.get("fait") for d in dec), "chaque décision est marquée « fait »")
faites, erreurs, _ = sensibles.appliquer_decisions(histo, dec, None, now)
verifie((faites, erreurs) == (0, 0), "une décision déjà faite n'est jamais rejouée")

histo = lot()
faites, erreurs, _ = sensibles.appliquer_decisions(
    histo, [{"video_id": "OK", "decision": "valider"}, {"video_id": "INCONNU", "decision": "valider"},
            {"video_id": "V1", "decision": "peut-être"}], None, now)
verifie((faites, erreurs) == (0, 3), "vidéo normale, inconnue ou décision floue : refusées, aucune publication")
verifie(histo[3]["statut"] == "publiee" and histo[0]["controle_claude"]["etat"] == "en_attente",
        "rien n'a bougé dans l'historique")


class YtRefuse:
    def mettre_en_ligne(self, *_):
        return False

    def mettre_en_reserve(self, *_):
        return False


histo = lot()
dec = [{"video_id": "V1", "decision": "valider"}]
faites, erreurs, _ = sensibles.appliquer_decisions(histo, dec, YtRefuse(), now)
verifie((faites, erreurs) == (0, 1) and histo[0]["controle_claude"]["etat"] == "en_attente" and not dec[0].get("fait"),
        "YouTube refuse : la vidéo reste en attente, la décision sera retentée")

# --- 4. de bout en bout en simulation : un sujet sensible ne sort jamais seul ----------------------------------------------
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote, chemin_historique  # noqa: E402

vrai = sensibles.detecter
sensibles.detecter = lambda cfg, *o: ["hitler"]  # le « sujet » du test est jugé sensible
try:
    for nom, classe in (("Short", Pilote), ("longue", PiloteLong)):
        dossier = ROOT / "sortie" / f"test_sensible_{nom}"
        shutil.rmtree(dossier, ignore_errors=True)
        shutil.rmtree(dossier_sim, ignore_errors=True)
        try:
            r = classe(CFG, dossier, forcer=True).lancer()
        finally:
            chemin_historique().unlink(missing_ok=True)
        cc = r.get("controle_claude") or {}
        verifie(cc.get("etat") == "en_attente", f"{nom} : état « en_attente » dans l'entrée")
        verifie("publication" not in r, f"{nom} : aucune date de publication")
        verifie(bool(r.get("commentaire_en_attente")), f"{nom} : premier commentaire gardé pour après le feu vert")
        verifie((dossier_sim / "TEST_VIDEO_ID" / "fiche.json").exists(), f"{nom} : fiche de relecture écrite")
        verifie((dossier_sim / "TEST_VIDEO_ID" / "planche.jpg").exists(), f"{nom} : planche d'images pour la relecture")
        shutil.rmtree(dossier, ignore_errors=True)
finally:
    sensibles.detecter = vrai
    shutil.rmtree(dossier_sim, ignore_errors=True)

print()
if echecs:
    print(f"❌ {len(echecs)} échec(s)")
    sys.exit(1)
print("✅ tout est bon")
