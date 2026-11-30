"""Musique libre de droits (Kevin MacLeod, incompetech.com, licence CC BY 4.0 : crédit ajouté automatiquement)."""
from __future__ import annotations

import random
import re
from pathlib import Path
from urllib.parse import quote

import requests

from .config import log, mock_mode

CATALOGUE = "https://incompetech.com/music/royalty-free/pieces.json"
MP3 = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/{}"
LICENCE = "Creative Commons Attribution 4.0 — http://creativecommons.org/licenses/by/4.0/"

AMBIANCES = {
    "epique": ["Epic", "Action", "Intense", "Driving", "Uplifting"],
    "mysterieux": ["Mysterious", "Mystical", "Eerie", "Dark"],
    "tension": ["Suspenseful", "Unnerving", "Intense", "Dark", "Aggressive"],
    "dynamique": ["Driving", "Action", "Grooving", "Intense", "Bouncy"],
    "calme": ["Calming", "Relaxed", "Bright"],
    "melancolique": ["Somber", "Dark", "Calming"],
    "joyeux": ["Bright", "Uplifting", "Bouncy", "Humorous"],
}


def _secondes(h: str) -> int:
    try:
        p = [int(x) for x in h.split(":")]
        return p[0] * 3600 + p[1] * 60 + p[2]
    except Exception:  # noqa: BLE001
        return 0


def choisir(ambiance: str, deja: list[str], dossier: Path, nom: str = "musique",
            duree_min: int = 60) -> tuple[Path | None, str]:
    """Télécharge un morceau adapté à l'ambiance. Renvoie (fichier, ligne de crédit)."""
    if mock_mode():
        from .mock import fake_music

        return fake_music(dossier / f"{nom}.wav"), f"Musique : « test {nom} »"
    try:
        pieces = requests.get(CATALOGUE, timeout=30).json()
    except Exception as e:  # noqa: BLE001
        log(f"  ! catalogue musical indisponible ({str(e)[:100]}) : vidéo sans musique")
        return None, ""
    voulus = AMBIANCES.get(ambiance, AMBIANCES["dynamique"])

    def score(p: dict) -> float:
        feel = (p.get("feel") or "")
        s = sum(2 if f in feel else 0 for f in voulus[:2]) + sum(1 for f in voulus[2:] if f in feel)
        try:
            bpm = int(p.get("bpm") or 0)
        except ValueError:
            bpm = 0
        if ambiance in ("dynamique", "epique", "tension") and bpm >= 110:
            s += 1
        return s

    # crash test 30/11 soir : « Cartoon Battle » choisi pour un documentaire → morceaux comiques ou enfantins exclus
    comique = re.compile(r"cartoon|comic|funny|silly|goofy|clown|circus|polka|kids|monkey|wacky", re.I)
    drole = re.compile(r"Humorous|Silly", re.I) if ambiance != "joyeux" else re.compile(r"$^")
    candidats = [p for p in pieces if p.get("filename", "").endswith(".mp3")
                 and not comique.search(p.get("title") or "") and not drole.search(p.get("feel") or "")
                 and duree_min <= _secondes(p.get("length", "0:0:0")) <= 480 and p.get("title") not in deja[-15:]]
    candidats.sort(key=score, reverse=True)
    top = [p for p in candidats if score(p) >= max(1, score(candidats[0]) - 1)][:25] if candidats else []
    random.shuffle(top)
    for p in top[:4]:
        try:
            r = requests.get(MP3.format(quote(p["filename"])), timeout=60)
            if r.status_code == 200 and len(r.content) > 100_000:
                out = dossier / f"{nom}.mp3"
                out.write_bytes(r.content)
                log(f"  musique : « {p['title']} » ({p.get('feel')})")
                return out, f"Musique : « {p['title']} » de Kevin MacLeod (incompetech.com), licence {LICENCE}"
        except Exception as e:  # noqa: BLE001
            log(f"  ! morceau {p.get('title')} : {str(e)[:80]}")
    log("  ! aucun morceau téléchargeable : vidéo sans musique")
    return None, ""
