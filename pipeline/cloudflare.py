"""Cloudflare Workers AI (10 000 neurones gratuits par jour) : images FLUX et transcription Whisper."""
from __future__ import annotations

import base64
import math
import subprocess
from pathlib import Path

import requests

from .config import CleRefusee, Compteur, QuotaEpuise, log, mock_mode, panne, retry, secret

API = "https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}"


def _duree(audio: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 60)


def _url(model: str) -> str:
    return API.format(acc=secret("CF_ACCOUNT_ID"), model=model)


def _entetes() -> dict:
    return {"Authorization": f"Bearer {secret('CF_API_TOKEN')}"}


def _verifie(r: requests.Response, quoi: str) -> dict:
    if r.status_code in (401, 403):
        raise CleRefusee(f"Cloudflare refuse le jeton ({quoi}, HTTP {r.status_code}) : {r.text[:200]}")
    if r.status_code != 200:
        t = r.text.lower()
        if r.status_code == 429 or "4006" in t or ("neuron" in t and ("limit" in t or "exceed" in t)):
            raise QuotaEpuise(f"Cloudflare : quota gratuit du jour atteint ({quoi})")
        raise RuntimeError(f"Cloudflare {quoi} HTTP {r.status_code} : {r.text[:300]}")
    j = r.json()
    if not j.get("success", True):
        raise RuntimeError(f"Cloudflare {quoi} : {j.get('errors')}")
    return j.get("result", j)


def _ecrire_image(b64: str, dest: Path) -> Path:
    raw = base64.b64decode(b64)
    ext = ".png" if raw[:4] == b"\x89PNG" else ".jpg"
    out = dest.with_suffix(ext)
    out.write_bytes(raw)
    return out


def generer_image(cfg: dict, compteur: Compteur, prompt: str, dest: Path, paysage: bool = False,
                  prioritaire: bool = False) -> Path:
    larg, haut = cfg["images"]["largeur"], cfg["images"]["hauteur"]
    if paysage:
        larg, haut = haut, larg
    if mock_mode():
        from .mock import fake_image

        if panne("images") and not prioritaire:
            raise QuotaEpuise("simulation : quota d'images Cloudflare épuisé")
        compteur.verifier(math.ceil(larg / 512) * math.ceil(haut / 512) * 26.05, prioritaire)
        compteur.neurone(math.ceil(larg / 512) * math.ceil(haut / 512) * 26.05, prioritaire)
        return fake_image(prompt, dest, larg, haut)
    tuiles = math.ceil(larg / 512) * math.ceil(haut / 512)
    model = cfg["modeles"]["image"]
    compteur.verifier(tuiles * 26.05, prioritaire)

    def principal():
        r = requests.post(_url(model), headers=_entetes(), timeout=120,
                          files={"prompt": (None, prompt), "width": (None, str(larg)), "height": (None, str(haut))})
        return _ecrire_image(_verifie(r, "image")["image"], dest)

    try:
        out = retry(principal, tries=2, base=3, what="image FLUX.2")
        compteur.neurone(tuiles * 26.05, prioritaire)
        compteur.appel("Cloudflare image")
        return out
    except (CleRefusee, QuotaEpuise):
        raise
    except Exception as e:  # noqa: BLE001
        log(f"  ↪ FLUX.2 indisponible ({str(e)[:120]}), modèle de secours")

    secours = cfg["modeles"]["image_secours"]

    def de_secours():
        r = requests.post(_url(secours), headers=_entetes(), timeout=120, json={"prompt": prompt, "steps": 8})
        return _ecrire_image(_verifie(r, "image secours")["image"], dest)

    out = retry(de_secours, tries=2, base=3, what="image de secours")
    compteur.neurone(4 * 4.8 + 8 * 9.6, prioritaire)
    compteur.appel("Cloudflare image")
    return out


def transcrire(cfg: dict, compteur: Compteur, audio: Path) -> list[dict]:
    """Mots prononcés avec leurs temps exacts (Whisper large v3 turbo)."""
    if mock_mode():
        from .mock import fake_transcription

        if panne("whisper"):
            raise RuntimeError("simulation : transcription indisponible")
        return fake_transcription(audio)

    def run():
        r = requests.post(_url(cfg["modeles"]["transcription"]), headers=_entetes(), timeout=180,
                          json={"audio": base64.b64encode(audio.read_bytes()).decode(), "language": "fr",
                                "task": "transcribe", "condition_on_previous_text": False})
        return _verifie(r, "transcription")

    minutes = max(_duree(audio), 6.0) / 60
    compteur.verifier(46.4 * minutes, prioritaire=True)
    res = retry(run, tries=3, base=3, what="transcription")
    compteur.neurone(46.4 * minutes, prioritaire=True)
    compteur.appel("Cloudflare whisper")
    mots = []
    for seg in res.get("segments") or []:
        for w in seg.get("words") or []:
            if str(w.get("word", "")).strip():
                mots.append({"mot": str(w["word"]).strip(), "debut": float(w["start"]), "fin": float(w["end"])})
    return mots
