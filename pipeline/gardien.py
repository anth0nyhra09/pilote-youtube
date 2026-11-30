"""Le Gardien des Faits Cachés : le personnage fictif qui présente et « monte » les vidéos de la chaîne.

Ses portraits sont fabriqués UNE fois (python main.py gardien), choisis, puis rangés dans assets/gardien/ :
<pose>_16x9.jpg pour les vidéos longues, <pose>_9x16.jpg pour les Shorts. Le même visuel revient dans chaque
vidéo : c'est ce qui le rend reconnaissable.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import requests

from .config import ROOT, Compteur, log, mock_mode, retry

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


def budget_du_jour(cfg: dict) -> float:
    """Neurones Cloudflare encore disponibles aujourd'hui pour les portraits, sans affamer les vidéos :
    on garde une réserve tant que le Short du jour n'est pas publié (leçon du 29/11 : 9 249/10 000 utilisés)."""
    from .orchestre import charger_historique

    jour = dt.datetime.now(dt.timezone.utc).date().isoformat()
    h = charger_historique()
    deja = sum(float(x.get("neurones", 0) or 0) for x in h if x.get("jour_utc") == jour)
    short_fait = any(x.get("type") == "short" and x.get("statut") == "publiee" and x.get("jour_utc") == jour for x in h)
    reserve = 0 if short_fait else cfg["garde_fous"].get("reserve_videos", 4000)
    # audit n°4 : un jour J, la vidéo longue doit aussi garder son budget tant qu'elle n'est pas faite
    from zoneinfo import ZoneInfo

    paris = dt.datetime.now(ZoneInfo("Europe/Paris"))
    longue_faite = any(x.get("type") == "longue" and x.get("date") == paris.date().isoformat()
                       and x.get("statut") in ("publiee", "programmee", "fabriquee") for x in h)
    if paris.weekday() in (cfg.get("longue") or {}).get("jours", []) and not longue_faite:
        reserve += (cfg.get("longue") or {}).get("neurones_max", 3800)
    reste = max(0.0, cfg["garde_fous"]["neurones_jour"] - deja - reserve)
    log(f"  budget portraits : {reste:.0f} neurones (déjà {deja:.0f} aujourd'hui, réserve vidéos {reserve})")
    return reste


def reference(cfg: dict, pose: str, jeu: dict, paysage: bool = True) -> Path | None:
    """Image de référence d'une posture (même personnage). Par défaut le portrait d'ouverture ; une posture peut
    en demander une autre (reference: loupe) ou aucune (reference: aucune), car la référence impose aussi sa
    position du corps : un Gardien vu de dos ou penché sur un tiroir ne peut pas partir de l'ouverture."""
    if pose == "ouverture":  # portrait de base ; en vertical, il copie l'ouverture officielle 16:9
        return None if paysage else image("ouverture", True)
    voulue = (poses(cfg).get(pose) or {}).get("reference", "ouverture")
    if voulue in ("aucune", None, False):
        return None
    return jeu.get(voulue) or image(voulue, True) or jeu.get("ouverture")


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
    compteur = Compteur(budget_du_jour(cfg))
    jeux: dict[int, dict[str, Path]] = {}
    for graine in graines:
        jeux[graine] = {}
        if officiel and seulement:
            jeux[graine]["ouverture"] = officiel
        for pose in liste:
            texte = (bib[pose].get("prompt_vertical") if not paysage else None) or bib[pose]["prompt"]
            prompt = (f"{g['apparence']}. {texte}. {g['style']}"
                      + (f". {'Wide 16:9 frame' if paysage else 'Vertical 9:16 frame, character centered'}"))
            if reference(cfg, pose, jeux[graine], paysage):
                prompt = ("The exact same character as in the reference image (same coat, hat, scarf, lantern), "
                          "but in a NEW pose and a NEW camera angle as described. ") + prompt
            dest = sortie / f"{graine}_{pose}_{'16x9' if paysage else '9x16'}"
            try:
                if mock_mode():
                    from .mock import fake_image

                    f = fake_image(prompt, dest, larg, haut)
                else:
                    compteur.verifier(tuiles * 26.05 * 2)
                    ref = reference(cfg, pose, jeux[graine], paysage)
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
        from .orchestre import charger_historique, sauver_historique

        h = charger_historique()
        h.append({"type": "outil", "date": dt.date.today().isoformat(), "statut": "outil",
                  "jour_utc": dt.datetime.now(dt.timezone.utc).date().isoformat(),
                  "neurones": round(compteur.neurones), "note": "portraits du Gardien"})
        sauver_historique(h)
    return {"planche": str(chemin), "jeux": {k: {p: str(f) for p, f in v.items()} for k, v in jeux.items()},
            "neurones": round(compteur.neurones)}


def adopter(graine: int, paysage: bool = True, seulement: list[str] | None = None,
            sauf: list[str] | None = None) -> list[Path]:
    """Range le jeu choisi comme portraits officiels (toutes les postures, ou seulement / sauf certaines)."""
    from PIL import Image

    suffixe = "16x9" if paysage else "9x16"
    faits = []
    for pose in [p.stem.split("_", 1)[1].rsplit("_", 1)[0] for p in (DOSSIER / "candidats").glob(f"{graine}_*_{suffixe}.*")]:
        if (seulement and pose not in seulement) or (sauf and pose in sauf):
            continue
        src = next((DOSSIER / "candidats").glob(f"{graine}_{pose}_{suffixe}.*"), None)
        if src:
            dest = DOSSIER / f"{pose}_{suffixe}.jpg"
            Image.open(src).convert("RGB").save(dest, quality=92)
            faits.append(dest)
    return faits
