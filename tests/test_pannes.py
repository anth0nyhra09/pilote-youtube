"""Répétitions générales en simulation, avec pannes provoquées.

    python tests/test_pannes.py            # tous les scénarios
    python tests/test_pannes.py teaser     # un seul

Chaque scénario lance la vraie chaîne (agents simulés, vrais rendus ffmpeg) et vérifie le résultat.
L'historique réel n'est jamais touché : la simulation écrit dans sortie/simulation/.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import longue as module_longue  # noqa: E402
from pipeline.config import load_config  # noqa: E402
from pipeline.longue import PiloteLong  # noqa: E402
from pipeline.orchestre import Pilote, chemin_historique  # noqa: E402

SORTIE = RACINE / "sortie" / "test_pannes"


def _duree(f: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def _longue_publiee(il_y_a_h: float = 2.0) -> dict:
    pub = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=il_y_a_h)
    return {"type": "longue", "statut": "publiee", "video_id": "LONGUE123", "url": "https://youtu.be/LONGUE123",
            "titre": "Notre-Dame : le chantier qui a duré 800 ans", "theme": "histoire",
            "publication": pub.strftime("%Y-%m-%dT%H:%M:%SZ"), "date": pub.date().isoformat(),
            "jour_utc": (pub - dt.timedelta(days=1)).date().isoformat(), "neurones": 0,
            "fiche": {"promesse": "comprendre Notre-Dame", "chapitres": ["Le chantier", "La forêt"],
                      "extraits": ["Paris, 1163 : un évêque décide de bâtir la plus grande église jamais vue."]}}


def lancer(nom: str, longue: bool, pannes: str = "", histo: list | None = None, reglages=None) -> tuple[dict, Path]:
    os.environ["PILOTE_PANNES"] = pannes
    dossier = SORTIE / nom
    shutil.rmtree(dossier, ignore_errors=True)
    cfg = load_config()
    cfg["teaser"]["actif"] = cfg["satellites"]["actif"] = True  # 23/12 : coupés en production (essai), toujours testés
    if reglages:
        reglages(cfg)
    histo_f = chemin_historique()  # fichier de simulation, jamais data/historique.json
    assert "sortie" in histo_f.parts, histo_f
    histo_f.parent.mkdir(parents=True, exist_ok=True)
    try:
        histo_f.write_text(json.dumps(histo or [], ensure_ascii=False), encoding="utf-8")
        r = (PiloteLong if longue else Pilote)(cfg, dossier, forcer=True).lancer()
    finally:
        histo_f.unlink(missing_ok=True)
        os.environ["PILOTE_PANNES"] = ""
    return r, dossier


def _video(dossier: Path) -> Path:
    vids = [p for p in dossier.glob("*.mp4") if p.name[:4].isdigit()]
    assert vids, "aucune vidéo finale"
    return vids[0]


# ---------------------------------------------------------------------- scénarios
def teaser():
    r, d = lancer("teaser", False, histo=[_longue_publiee()])
    assert r.get("teaser_de") == "LONGUE123", r
    textes = json.loads((d / "textes.json").read_text(encoding="utf-8"))
    assert "youtu.be/LONGUE123" in textes["description"], "lien de la vidéo longue absent de la description"
    return f"Short bande-annonce OK, {r['duree']:.0f} s"


def _short_fait(**k) -> dict:
    return {"type": "short", "statut": "publiee", "video_id": "S" + str(abs(hash(str(k))))[:8], "date": "2026-11-30",
            "format": k.pop("format", "satellite"), "sujet": k.pop("sujet", "un sujet sans rapport"), **k}


def satellite():
    """Le lendemain d'une longue (bande-annonce déjà faite) : Short satellite de cette longue, avec son lien."""
    r, d = lancer("satellite", False, histo=[_longue_publiee(il_y_a_h=26),
                                             _short_fait(format="teaser", teaser_de="LONGUE123")])
    assert r.get("satellite_de") == "LONGUE123" and r.get("format") == "satellite", r
    assert r.get("satellite_type") in ("resume", "complement"), r
    assert r.get("style") in [f["id"] for f in load_config()["strategie"]["formats"]], r  # style mesuré (audit 30/11)
    textes = json.loads((d / "textes.json").read_text(encoding="utf-8"))
    # le lien du satellite lui-même (l'aiguilleur ajoute aussi l'adresse de la dernière longue : pas une preuve)
    assert "▶ La vidéo complète : https://youtu.be/LONGUE123" in textes["description"], textes["description"][:300]
    return f"Short satellite ({r['satellite_type']}) OK, {r['duree']:.0f} s"


def satellite_epuise():
    """Longue qui a déjà ses 2 satellites : Short tendance classique (veilleur), sans planter."""
    r, _ = lancer("satellite_epuise", False, histo=[
        _longue_publiee(il_y_a_h=50), _short_fait(format="teaser", teaser_de="LONGUE123"),
        _short_fait(satellite_de="LONGUE123", satellite_type="resume", sujet="A"),
        _short_fait(satellite_de="LONGUE123", satellite_type="complement", sujet="B")])
    assert not r.get("satellite_de") and r.get("format") != "satellite", r
    return "longue épuisée → Short tendance OK"


def teaser_trop_vieux():
    r, _ = lancer("teaser_vieux", False, histo=[_longue_publiee(il_y_a_h=24 * 8)])
    assert not r.get("teaser_de"), "une vidéo de 8 jours ne doit pas donner de bande-annonce"
    assert not r.get("satellite_de"), "une vidéo de 8 jours ne doit plus donner de satellite (fenêtre 6 jours)"
    return "vidéo trop ancienne : ni bande-annonce ni satellite → Short tendance OK"


def short_sans_stock_sans_gemini():
    """Short d'époque sans aucune banque d'images ni voix Gemini. Depuis le 13/12 (directive 21) les images IA sont
    rétablies sur les sujets datés : le Short se fabrique (puis attend Claude) ; sans aucun visuel, arrêt franc."""
    try:
        r, d = lancer("short_pannes", False, pannes="medias,voix")
    except RuntimeError as e:
        assert "images" in str(e) or "visuel" in str(e), e
        return f"Short d'époque sans aucun visuel : arrêt franc ({str(e)[:50]})"
    assert r.get("statut") == "test", r
    return "Short d'époque sans archive ni voix Gemini : fabriqué en plan B"


def short_sans_images_ia():
    r, d = lancer("short_sans_ia", False, pannes="images,whisper")
    assert r["statut"] == "test", r
    return f"Short sans images IA ni transcription : {r['duree']:.0f} s, {r.get('vraies_videos')} vraies vidéos"


def longue_pannes():
    ancien = module_longue.BLOC_MOTS
    module_longue.BLOC_MOTS = 80  # force plusieurs blocs de voix
    try:
        r, d = lancer("longue_pannes", True, pannes="images,voix_milieu,whisper")
    finally:
        module_longue.BLOC_MOTS = ancien
    assert r["statut"] == "test", r
    assert r["voix"].startswith("Edge"), f"voix mélangée non corrigée : {r['voix']}"
    v = _video(d)
    assert abs(_duree(v) - r["duree"]) < 1.0
    return f"longue sans images IA, voix Gemini coupée en route, sans transcription : {r['duree']:.0f} s"


def longue_sans_stock():
    """11/12 (directive 18) : sujet d'époque sans aucune archive Commons = arrêt franc (avant : 6 images IA reprises
    en boucle et le Gardien pour boucher les trous, comme la longue Michel-Ange refusée)."""
    def peu_ia(cfg):
        cfg["longue"]["images_ia_max"] = 6
    try:
        r, d = lancer("longue_sans_stock", True, pannes="medias", reglages=peu_ia)
    except RuntimeError as e:
        assert "visuel" in str(e), e
        return f"arrêt franc sans archive : {str(e)[:100]}"
    raise AssertionError(f"une longue sans aucune archive a été montée : {r.get('statut')}")


def longue_sans_rien():
    try:
        r, _ = lancer("longue_sans_rien", True, pannes="medias,images")
    except RuntimeError as e:  # 11/12 : arrêt franc obligatoire, jamais une vidéo montée sans visuel
        return f"arrêt propre sans aucun visuel possible : {str(e)[:100]}"
    raise AssertionError(f"longue sans aucun visuel montée quand même : {r.get('statut')}")


SCENARIOS = [teaser, teaser_trop_vieux, satellite, satellite_epuise, short_sans_stock_sans_gemini, short_sans_images_ia, longue_pannes,
             longue_sans_stock, longue_sans_rien]

if __name__ == "__main__":
    choix = [s for s in SCENARIOS if not sys.argv[1:] or s.__name__ in sys.argv[1:]]
    bilan = []
    for s in choix:
        t = time.time()
        try:
            res = s()
            bilan.append(f"✅ {s.__name__} ({time.time() - t:.0f} s) : {res}")
        except Exception as e:  # noqa: BLE001
            bilan.append(f"❌ {s.__name__} ({time.time() - t:.0f} s) : {type(e).__name__} {e}")
        print("\n".join(["", "=" * 60, *bilan, "=" * 60]), flush=True)
    sys.exit(0 if all(b.startswith("✅") for b in bilan) else 1)
