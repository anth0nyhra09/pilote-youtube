"""Le Gardien des Faits Cachés : le personnage fictif qui présente et « monte » les vidéos de la chaîne.

Ses portraits sont fabriqués UNE fois (python main.py gardien), choisis, puis rangés dans assets/gardien/ :
<pose>_16x9.jpg pour les vidéos longues, <pose>_9x16.jpg pour les Shorts. Le même visuel revient dans chaque
vidéo : c'est ce qui le rend reconnaissable.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import requests

from .config import DATA, ROOT, Compteur, log, mock_mode, retry

DOSSIER = ROOT / "assets" / "gardien"
POSES = ("ouverture", "montage", "enquete", "cloture")  # postures de base (les autres sont dans config.yaml)


def poses(cfg: dict) -> dict[str, dict]:
    """Bibliothèque de postures {id: {prompt, usage}} (config.yaml)."""
    out = {}
    for k, v in (cfg.get("identite", {}).get("gardien", {}).get("poses") or {}).items():
        out[k] = v if isinstance(v, dict) else {"prompt": v, "usage": ""}
    return out


def disponibles(cfg: dict, paysage: bool = True) -> dict[str, dict]:
    """Postures dont le portrait officiel existe."""
    return {k: v for k, v in poses(cfg).items() if image(k, paysage)}


def image(pose: str, paysage: bool = True) -> Path | None:
    """Le portrait choisi pour cette pose (ou None s'il n'existe pas encore)."""
    for ext in (".jpg", ".png"):
        f = DOSSIER / f"{pose}_{'16x9' if paysage else '9x16'}{ext}"
        if f.exists():
            return f
    return None


def disponible(paysage: bool = True) -> bool:
    return all(image(p, paysage) for p in POSES)


def _flux(cfg: dict, prompt: str, dest: Path, larg: int, haut: int, seed: int, reference: Path | None) -> Path:
    from .cloudflare import _ecrire_image, _entetes, _url, _verifie

    champs = {"prompt": (None, prompt), "width": (None, str(larg)), "height": (None, str(haut)),
              "seed": (None, str(seed))}
    if reference:
        champs["input_image_0"] = (reference.name, reference.read_bytes(), "image/jpeg")
    r = requests.post(_url(cfg["modeles"]["image"]), headers=_entetes(), timeout=180, files=champs)
    if r.status_code == 400 and reference:  # référence refusée : on garde au moins la même graine
        log(f"  (image de référence refusée : {r.text[:150]})")
        champs.pop("input_image_0")
        r = requests.post(_url(cfg["modeles"]["image"]), headers=_entetes(), timeout=180, files=champs)
    return _ecrire_image(_verifie(r, "portrait du Gardien")["image"], dest)


def generer_candidats(cfg: dict, paysage: bool = True, graines: tuple[int, ...] = (7, 21, 63),
                      seulement: list[str] | None = None) -> dict:
    """Pour chaque graine : le portrait d'ouverture, puis les autres postures avec ce portrait en référence
    (même personnage). Si le portrait officiel d'ouverture existe, il sert de référence à toutes les postures
    demandées (seulement=…). Renvoie {graine: {pose: fichier}} et une planche de comparaison."""
    g = cfg["identite"]["gardien"]
    bib = poses(cfg)
    officiel = image("ouverture", True)
    liste = seulement or list(POSES)
    larg, haut = cfg["images"]["largeur"], cfg["images"]["hauteur"]
    if paysage:
        larg, haut = haut, larg
    sortie = DOSSIER / "candidats"
    sortie.mkdir(parents=True, exist_ok=True)
    tuiles = -(-larg // 512) * -(-haut // 512)
    compteur = Compteur(cfg["garde_fous"]["neurones_jour"])
    jeux: dict[int, dict[str, Path]] = {}
    for graine in graines:
        jeux[graine] = {}
        if officiel and seulement:
            jeux[graine]["ouverture"] = officiel
        for pose in liste:
            prompt = (f"{g['apparence']}. {bib[pose]['prompt']}. {g['style']}"
                      + (f". {'Wide 16:9 frame' if paysage else 'Vertical 9:16 frame, character centered'}"))
            if pose != "ouverture" and jeux[graine].get("ouverture"):
                prompt = "The exact same character as in the reference image (same coat, hat, scarf, lantern). " + prompt
            dest = sortie / f"{graine}_{pose}_{'16x9' if paysage else '9x16'}"
            try:
                if mock_mode():
                    from .mock import fake_image

                    f = fake_image(prompt, dest, larg, haut)
                else:
                    compteur.verifier(tuiles * 26.05 * 2)
                    ref = jeux[graine].get("ouverture") if pose != "ouverture" else None
                    f = retry(lambda: _flux(cfg, prompt, dest, larg, haut, graine, ref), tries=2, base=4,
                              what=f"portrait {pose}")
                    compteur.neurone(tuiles * 26.05 * (2 if pose != "ouverture" else 1))
                jeux[graine][pose] = f
                log(f"  ✓ graine {graine} — {pose}")
            except Exception as e:  # noqa: BLE001
                log(f"  ! graine {graine} — {pose} : {str(e)[:160]}")
    # planche : une ligne par graine, une colonne par pose
    from PIL import Image, ImageDraw

    tw, th = (480, 270) if paysage else (216, 384)
    planche = Image.new("RGB", (tw * min(len(liste), 4), th * len(graines) * -(-len(liste) // 4)), (0, 0, 0))
    d = ImageDraw.Draw(planche)
    for g_i, graine in enumerate(graines):
        for n_pose, pose in enumerate(liste):
            col, ligne = n_pose % 4, g_i * -(-len(liste) // 4) + n_pose // 4
            f = jeux[graine].get(pose)
            if f:
                planche.paste(Image.open(f).convert("RGB").resize((tw, th)), (col * tw, ligne * th))
            d.text((col * tw + 8, ligne * th + 6), f"{graine} {pose}", fill=(255, 230, 0))
    chemin = sortie / f"planche_{'16x9' if paysage else '9x16'}.jpg"
    planche.save(chemin, quality=88)
    # les neurones consommés comptent dans le budget du jour des vidéos
    if not mock_mode() and compteur.neurones:
        histo_f = DATA / "historique.json"
        h = json.loads(histo_f.read_text(encoding="utf-8")) if histo_f.exists() else []
        h.append({"type": "outil", "date": dt.date.today().isoformat(), "statut": "outil",
                  "jour_utc": dt.datetime.now(dt.timezone.utc).date().isoformat(),
                  "neurones": round(compteur.neurones), "note": "portraits du Gardien"})
        histo_f.write_text(json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"planche": str(chemin), "jeux": {k: {p: str(f) for p, f in v.items()} for k, v in jeux.items()},
            "neurones": round(compteur.neurones)}


def adopter(graine: int, paysage: bool = True) -> list[Path]:
    """Range le jeu choisi comme portraits officiels."""
    from PIL import Image

    suffixe = "16x9" if paysage else "9x16"
    faits = []
    for pose in [p.stem.split("_", 1)[1].rsplit("_", 1)[0] for p in (DOSSIER / "candidats").glob(f"{graine}_*_{suffixe}.*")]:
        src = next((DOSSIER / "candidats").glob(f"{graine}_{pose}_{suffixe}.*"), None)
        if src:
            dest = DOSSIER / f"{pose}_{suffixe}.jpg"
            Image.open(src).convert("RGB").save(dest, quality=92)
            faits.append(dest)
    return faits
