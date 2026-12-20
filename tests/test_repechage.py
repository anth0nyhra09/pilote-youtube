"""16/12 (Anthony : « ton rôle est de corriger les vidéos produites puis de les publier, pas de les refuser en boucle ») :
un Short fabriqué puis bloqué est repêché depuis l'artefact de son run : envoyé en PRIVÉ, en attente de Claude, retouchable."""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["PILOTE_MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import rattrapage, retouche, sensibles  # noqa: E402


class YT:
    envois: list = []

    def televerser(self, mp4, meta, publier_a, garder_prive=False):
        self.envois.append((meta["titre"], publier_a, garder_prive))
        return "REPECHE"


sensibles.ecrire_dossier = lambda entree, motifs, **k: {"cree_le": "2026-12-16T18:00:00Z"}
with tempfile.TemporaryDirectory() as t:
    o = Path(t) / "run"
    o.mkdir()
    rattrapage.FICHIER = Path(t) / "a_rattraper.json"
    autre = {"sujet": {"sujet": "Autre sujet"}}
    rattrapage.FICHIER.write_text(json.dumps({"short": {"sujet": {"sujet": "Versailles"}}, "longue": autre}), encoding="utf-8")
    base = {"type": "short", "date": "2026-12-16", "heure": "15:31", "titre": "Versailles", "statut": "bloquee"}
    (o / "resume.json").write_text(json.dumps(base), encoding="utf-8")
    (o / "2026-12-16_avant_apres.mp4").write_bytes(b"x")
    (o / "textes.json").write_text(json.dumps({"titre": "Versailles", "description": "d"}), encoding="utf-8")
    (o / "script.json").write_text(json.dumps({"phrases": ["Une phrase."]}), encoding="utf-8")
    matin = {**base, "heure": "10:30", "titre": "Autre"}
    histo = [matin, {**base, "sujet": "Versailles", "raison": "contrôle final IA impossible"}]
    h = retouche.repecher(Path(t), histo, YT())
    assert h is histo[1] and "video_id" not in matin
    assert YT.envois == [("Versailles", None, True)], YT.envois  # privé, sans date : rien ne sort sans Claude
    assert h["video_id"] == "REPECHE" and h["statut"] == "fabriquee" and sensibles.en_attente(h)
    assert not h.get("publication")
    assert rattrapage.en_attente() == {"longue": autre}  # 17/12 : repêchée = plus « à rattraper », le reste est gardé
    assert retouche.trouver_origine(Path(t), "AUTRE_ID", h) == o  # l'outil retoucher retrouve son fichier d'origine
    try:
        retouche.repecher(Path(t), histo, YT())
        raise SystemExit("double envoi accepté")
    except LookupError:
        assert len(YT.envois) == 1
    # vidéo refusée puis SUPPRIMÉE de YouTube : repêchable aussi tant que l'artefact existe
    sup = {**base, "statut": "reserve", "video_id": "VIEILLE", "supprimee": "2026-12-16T16:00:00Z", "a_supprimer": True,
           "verrouillee": True, "controle_claude": {"etat": "refuse"}}
    h2 = retouche.repecher(Path(t), [sup], YT())
    assert h2["video_id"] == "REPECHE" and h2["video_origine"] == "VIEILLE" and sensibles.en_attente(h2)
    assert not h2.get("supprimee") and not h2.get("a_supprimer")
    # 20/12 : repêchage d'une vidéo que Claude avait refusée = le motif le dit (plus de « sans raison notée »)
    sup2 = {**base, "statut": "reserve", "video_id": "REFUSEE", "supprimee": "2026-12-20T13:00:00Z", "a_supprimer": True,
            "controle_claude": {"etat": "refuse", "note": "récap faux, plans hors sujet"}}
    h3 = retouche.repecher(Path(t), [sup2], YT())
    motif = h3["controle_claude"]["motifs"][0]
    assert "APRÈS REFUS de Claude" in motif and "récap faux" in motif and "sans raison notée" not in motif, motif
print("OK repêchage")
