"""Montage dynamique : plans courts calés sur la voix, mouvements, transitions punchy, bruitages,
sous-titres mot à mot, musique qui s'efface sous la voix, barre de progression."""
from __future__ import annotations

import math
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .config import FONTS, SFX, log

FPS = 30
W, H = 1080, 1920

# nom → (z, position x 0-1, position y 0-1) ; p = avancement 0→1, e = avancement amorti
MOUVEMENTS = {
    "zoom_avant": ("1+0.24*E", "0.5", "0.5"),
    "zoom_arriere": ("1.30-0.26*E", "0.5", "0.5"),
    "punch": ("1+0.22*(1-pow(1-Q,3))+0.05*P", "0.5", "0.45"),
    "pan_gauche": ("1.32", "0.92-0.84*E", "0.5"),
    "pan_droite": ("1.32", "0.08+0.84*E", "0.5"),
    "pan_haut": ("1.26", "0.5", "0.88-0.76*E"),
    "pan_bas": ("1.26", "0.5", "0.12+0.76*E"),
    "derive": ("1.08+0.14*P", "0.35+0.30*P", "0.62-0.24*P"),
    "secousse": ("1.18", "0.5+0.035*sin(on*2.3)*max(0,1-on/14)", "0.5+0.03*cos(on*1.9)*max(0,1-on/14)"),
    # mouvements lents et réguliers (vidéos longues, archives) — effet « documentaire »
    "lent_avant": ("1.02+0.13*P", "0.5", "0.5"),
    "lent_arriere": ("1.16-0.13*P", "0.5", "0.5"),
    "lent_gauche": ("1.16", "0.82-0.64*P", "0.5"),
    "lent_droite": ("1.16", "0.18+0.64*P", "0.5"),
    "lent_haut": ("1.14", "0.5", "0.80-0.60*P"),
    "lent_bas": ("1.14", "0.5", "0.20+0.60*P"),
}
# nom → (transition ffmpeg, durée en secondes)
TRANSITIONS = {
    "cut": ("fade", 1 / FPS),
    "whip_gauche": ("slideleft", 0.2),
    "whip_droite": ("slideright", 0.2),
    "whip_haut": ("slideup", 0.2),
    "flash": ("fadewhite", 0.2),
    "zoom": ("zoomin", 0.27),
    "glitch": ("pixelize", 0.2),
    "flou": ("hblur", 0.2),
    "fondu_noir": ("fadeblack", 0.33),
    "fondu": ("fade", 0.4),
}
# nom → (fichier, décalage du départ par rapport à la coupe, volume dB)
BRUITAGES = {
    "whoosh": ("whoosh.wav", -0.20, -9),
    "impact": ("impact.wav", -0.02, -8),
    "riser": ("riser.wav", -1.05, -13),
    "glitch": ("glitch.wav", -0.06, -14),
    "pop": ("pop.wav", 0.0, -12),
    "aucun": None,
}
AUTO_SFX = {"whip_gauche": "whoosh", "whip_droite": "whoosh", "whip_haut": "whoosh", "zoom": "whoosh",
            "flash": "impact", "glitch": "glitch", "flou": "whoosh"}


def run(cmd: list[str], cwd: Path | None = None) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg : {p.stderr[-1200:]}")
    return p.stderr


def duree(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


# ====================================================================== plan de montage
def plan_par_defaut(mots: list[dict], images_phrase: list[int], total: float, cfg: dict) -> dict:
    """Montage de secours « à la règle », si le monteur IA rend un plan inutilisable."""
    cible = (cfg["format"]["plan_min"] + cfg["format"]["plan_max"]) / 2
    coupes, derniere, phrase = [(0.0, mots[0]["phrase"] if mots else 0)], 0.0, 0
    for m in mots:
        nouvelle_phrase = m["phrase"] != phrase
        phrase = m["phrase"]
        if (nouvelle_phrase and m["debut"] - derniere >= cfg["format"]["plan_min"]) or m["debut"] - derniere >= cible:
            coupes.append((m["debut"], m["phrase"]))
            derniere = m["debut"]
    mouvs = ["punch", "zoom_avant", "pan_droite", "zoom_arriere", "pan_gauche", "derive", "pan_haut"]
    deja: dict[int, int] = {}
    plans = []
    for k, (c, ph) in enumerate(coupes):
        cands = [i for i, p in enumerate(images_phrase) if p == ph] or list(range(len(images_phrase)))
        img = cands[deja.get(ph, 0) % len(cands)]
        deja[ph] = deja.get(ph, 0) + 1
        tr = "cut"  # 21/12 (Anthony) : aucune transition entre deux images d'un Short
        plans.append({"debut": c, "image": img, "mouvement": mouvs[k % len(mouvs)],
                      "transition": tr, "sfx": "impact" if k == 0 else "auto"})
    return {"plans": plans, "mots_forts": []}


def normaliser(edl: dict, mots: list[dict], images_phrase: list[int], total: float, cfg: dict) -> dict:
    """Rend le plan du monteur exploitable : coupes calées sur les mots, durées bornées, valeurs valides."""
    fmt = cfg["format"]
    pmin, pmax = fmt["plan_min"], fmt["plan_max"]
    n_images = len(images_phrase)
    try:
        bruts = sorted((p for p in edl.get("plans", []) if isinstance(p, dict)), key=lambda p: float(p["debut"]))
    except Exception:  # noqa: BLE001
        bruts = []
    if len(bruts) < max(4, total / (pmax * 1.5)):
        log("  ! plan du monteur inutilisable, montage de secours")
        edl = plan_par_defaut(mots, images_phrase, total, cfg)
        bruts = edl["plans"]

    debuts_mots = [m["debut"] for m in mots] or [0.0]

    def caler(t: float) -> float:
        proche = min(debuts_mots, key=lambda x: abs(x - t))
        return proche if abs(proche - t) <= 0.35 else t

    plans: list[dict] = []
    for p in bruts:
        try:
            t = 0.0 if not plans else caler(float(p["debut"]))
        except Exception:  # noqa: BLE001
            continue
        if plans and (t - plans[-1]["debut"] < pmin or t > total - pmin):
            continue
        img = p.get("image", len(plans))
        img = int(img) % n_images if str(img).lstrip("-").isdigit() else len(plans) % n_images
        mv = p.get("mouvement") if p.get("mouvement") in MOUVEMENTS else list(MOUVEMENTS)[len(plans) % 7]
        tr = "cut"  # 21/12 (Anthony : « aucune transition ferait bien l'affaire ») : coupe franche, quoi que propose le monteur
        sfx = p.get("sfx") if p.get("sfx") in BRUITAGES or p.get("sfx") == "auto" else "auto"
        plans.append({"debut": round(t, 3), "image": img, "mouvement": mv, "transition": "cut" if not plans else tr,
                      "sfx": sfx})

    # plans trop longs : recadrage sur la même image (coupe franche, autre mouvement)
    k = 0
    while k < len(plans):
        fin = plans[k + 1]["debut"] if k + 1 < len(plans) else total
        if fin - plans[k]["debut"] > pmax:
            cible = plans[k]["debut"] + min(pmax * 0.8, (fin - plans[k]["debut"]) / 2)
            t = caler(cible)
            if pmin <= t - plans[k]["debut"] and fin - t >= pmin:
                autre = "punch" if plans[k]["mouvement"] != "punch" else "zoom_arriere"
                plans.insert(k + 1, {"debut": t, "image": plans[k]["image"], "mouvement": autre,
                                     "transition": "cut", "sfx": "aucun"})
                continue
        k += 1

    # deux plans identiques d'affilée : on change le mouvement
    for a, b in zip(plans, plans[1:]):
        if a["image"] == b["image"] and a["mouvement"] == b["mouvement"]:
            b["mouvement"] = "punch" if a["mouvement"] != "punch" else "derive"

    # bruitages : automatiques selon la transition, espacés d'au moins 0,8 s, 14 au maximum
    dernier, n = -9.0, 0
    for k, p in enumerate(plans):
        s = AUTO_SFX.get(p["transition"], "aucun") if p["sfx"] == "auto" else p["sfx"]
        if k == 0 and s == "aucun":
            s = "impact"
        if s != "aucun" and (p["debut"] - dernier < 0.8 or n >= 14):
            s = "aucun"
        if s != "aucun":
            dernier, n = p["debut"], n + 1
        p["sfx"] = s

    for k, p in enumerate(plans):
        p["fin"] = plans[k + 1]["debut"] if k + 1 < len(plans) else total
    forts = {int(i) for i in edl.get("mots_forts", []) if str(i).isdigit() and int(i) < len(mots)}
    return {"plans": plans, "mots_forts": sorted(forts)}


def sans_repetition(edl: dict, fichiers: list, total: float, plan_maxi: float = 4.5, exclus=()) -> dict:
    """13/12 (Short Concorde 7/10 « plans identiques répétés » : 24 plans pour 18 photos) : jamais deux plans avec la
    même image. S'il manque des images, les plans les plus courts sont fondus (plan plus long), jusqu'à `plan_maxi`."""
    plans = edl["plans"]
    dispo: dict[str, int] = {}
    for i, f in enumerate(fichiers):
        if str(f) not in exclus:
            dispo.setdefault(str(f), i)
    while len(plans) > max(1, len(dispo)):
        fins = [p["debut"] for p in plans[1:]] + [total]
        k = min(range(1, len(plans)), key=lambda j: fins[j] - plans[j - 1]["debut"])
        if fins[k] - plans[k - 1]["debut"] > plan_maxi:
            break
        del plans[k]
    pris: set[str] = set()
    for p in plans:
        if str(fichiers[p["image"]]) in pris or str(fichiers[p["image"]]) in exclus:
            libres = [i for f, i in dispo.items() if f not in pris]
            if libres:
                p["image"] = min(libres, key=lambda i: abs(i - p["image"]))
        pris.add(str(fichiers[p["image"]]))
    for k, p in enumerate(plans):
        p["fin"] = plans[k + 1]["debut"] if k + 1 < len(plans) else total
    return edl


# ====================================================================== rendu image/vidéo → plan animé
VIDEO = (".mp4", ".mov", ".webm", ".m4v")


def _filtre_mouvement(nom: str, n: int, marge: int = 0, taille: tuple[int, int] = (W, H)) -> str:
    w, h = taille
    z, x, y = MOUVEMENTS[nom]
    n1 = max(n - 1, 1)
    o = f"min(on,{n1})"  # les images de marge en fin de plan restent figées
    rep = {"E": f"(1-pow(1-{o}/{n1},3))", "P": f"({o}/{n1})", "Q": f"min(1,on/{max(1, int(n * 0.3))})"}
    for k, v in rep.items():
        z, x, y = (re.sub(rf"\b{k}\b", v, s) for s in (z, x, y))
    return (f"scale={2 * w}:{2 * h}:force_original_aspect_ratio=increase:flags=lanczos,crop={2 * w}:{2 * h},"
            f"zoompan=z='{z}':x='(iw-iw/zoom)*({x})':y='(ih-ih/zoom)*({y})':d={n + marge}:s={w}x{h}:fps={FPS},"
            "setsar=1,format=yuv420p")


def _filtre_video(nom: str, n: int, taille: tuple[int, int]) -> str:
    """Vraie vidéo : recadrée plein cadre, léger mouvement de caméra, étalonnage commun à toute la vidéo."""
    w, h = taille
    d = max(n / FPS, 0.5)
    if nom in ("pan_gauche", "pan_droite", "derive", "lent_gauche", "lent_droite"):
        sens = f"1-t/{d:.3f}" if nom in ("pan_gauche", "lent_gauche") else f"t/{d:.3f}"
        cadre = (f"scale={int(w * 1.14) // 2 * 2}:{int(h * 1.14) // 2 * 2}:force_original_aspect_ratio=increase,"
                 f"crop={w}:{h}:x='(iw-ow)*min(1,max(0,{sens}))':y='(ih-oh)/2'")
    elif nom in ("zoom_avant", "punch", "secousse", "zoom_arriere", "lent_avant", "lent_arriere"):
        f = f"(1.0+0.10*t/{d:.3f})" if "arriere" not in nom else f"(1.10-0.10*t/{d:.3f})"
        cadre = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                 f"scale=w='trunc({w}*{f}/2)*2':h='trunc({h}*{f}/2)*2':eval=frame,crop={w}:{h}")
    else:
        cadre = (f"scale={int(w * 1.06) // 2 * 2}:{int(h * 1.06) // 2 * 2}:force_original_aspect_ratio=increase,"
                 f"crop={w}:{h}")
    return f"fps={FPS},{cadre},setsar=1,eq=contrast=1.05:saturation=1.07,format=yuv420p"


MARGE = 4  # images en plus à la fin de chaque plan : le fondu enchaîné ne tombe jamais à court d'images


def _rendre_plan(source: Path, mouvement: str, n: int, dest: Path, taille: tuple[int, int] = (W, H),
                 debut: float = 0.0) -> Path:
    if source.suffix.lower() in VIDEO:
        run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", f"{debut:.2f}", "-i", str(source),
             "-vf", _filtre_video(mouvement, n, taille), "-an", "-frames:v", str(n + MARGE),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", str(FPS), str(dest)])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(source), "-filter_complex",
             _filtre_mouvement(mouvement, n, MARGE, taille),
             "-frames:v", str(n + MARGE), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", str(FPS),
             str(dest)])
    return dest


def longueurs_plans(coupes: list[int], trans: list[int]) -> list[int]:
    """Longueur (en images) de chaque plan pour que chaque transition soit centrée sur sa coupe."""
    out = []
    for k in range(len(coupes) - 1):
        d_sortie = trans[k + 1] if k + 1 < len(trans) else 0
        out.append((coupes[k + 1] - coupes[k]) + d_sortie // 2 + (trans[k] - trans[k] // 2))
    return out


def chaine_xfade(longueurs: list[int], trans: list[int], noms: list[str]) -> tuple[list[str], str]:
    """Filtres ffmpeg qui enchaînent les entrées [0:v]…[n:v] avec leurs transitions, à l'image près."""
    filtres = [f"[{k}:v]settb=AVTB,setpts=PTS-STARTPTS[c{k}]" for k in range(len(longueurs))]
    courant, longueur_sortie = "[c0]", longueurs[0]
    for k in range(1, len(longueurs)):
        d = trans[k]
        offset = (longueur_sortie - d) / FPS
        filtres.append(f"{courant}[c{k}]xfade=transition={noms[k]}:duration={d / FPS:.6f}:offset={offset:.6f}[x{k}]")
        courant = f"[x{k}]"
        longueur_sortie += longueurs[k] - d
    return filtres, courant


# ====================================================================== sous-titres
def _ass_txt(s: str) -> str:
    return re.sub(r"[{}\\]", "", s).replace("’", "'")


def _ts(t: float) -> str:
    t = max(t, 0)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _couper_titre(t: str, largeur: int = 17) -> str:
    lignes, cur = [], ""
    for w in t.split():
        if cur and len(cur) + 1 + len(w) > largeur:
            lignes.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lignes.append(cur)
    return r"\N".join(lignes[:3])


def ecrire_sous_titres(mots: list[dict], forts: list[int], titre: str, total: float, dest: Path) -> Path:
    jaune, accent, blanc = "&H0000E6FF&", "&H002E4BFF&", "&H00FFFFFF&"
    entete = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n"
        "Style: Mot,Anton,100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,7,4,5,40,40,0,1\n"
        "Style: Titre,Anton,108,&H0000E6FF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,8,5,5,40,40,0,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    lignes = []
    if titre:
        lignes.append(f"Dialogue: 2,{_ts(0)},{_ts(2.1)},Titre,,0,0,0,,"
                      r"{\pos(540,430)\fscx60\fscy60\t(0,110,\fscx106\fscy106)\t(110,200,\fscx100\fscy100)\fad(0,180)}"
                      + _couper_titre(_ass_txt(titre.upper())))
    # paquets de 1 à 3 mots, coupés à la ponctuation et au changement de phrase
    paquets, cur = [], []
    for i, m in enumerate(mots):
        if cur:
            prec = mots[cur[-1]]
            longueur = sum(len(mots[j]["mot"]) + 1 for j in cur) + len(m["mot"])
            if (len(cur) >= 3 or longueur > 17 or m["phrase"] != prec["phrase"]
                    or re.search(r"[.,;:!?…]$", prec["mot"]) or m["debut"] - prec["fin"] > 0.35):
                paquets.append(cur)
                cur = []
        cur.append(i)
    if cur:
        paquets.append(cur)
    for k, paq in enumerate(paquets):
        fin_paq = mots[paquets[k + 1][0]]["debut"] if k + 1 < len(paquets) else total
        fin_paq = min(fin_paq, mots[paq[-1]]["fin"] + 1.0)
        for j, idx in enumerate(paq):
            t0 = mots[paq[0]]["debut"] if j == 0 else mots[idx]["debut"]
            t1 = mots[paq[j + 1]]["debut"] if j + 1 < len(paq) else fin_paq
            if t1 - t0 < 0.02:
                continue
            morceaux = []
            for x in paq:
                mot = _ass_txt(mots[x]["mot"].upper())
                if x == idx:
                    morceaux.append(f"{{\\c{accent if x in forts else jaune}}}{mot}{{\\c{blanc}}}")
                elif x in forts:
                    morceaux.append(f"{{\\c{accent}}}{mot}{{\\c{blanc}}}")
                else:
                    morceaux.append(mot)
            pop = r"\fscx78\fscy78\t(0,90,\fscx100\fscy100)" if j == 0 else ""
            lignes.append(f"Dialogue: 1,{_ts(t0)},{_ts(t1)},Mot,,0,0,0,,{{\\pos(540,1270){pop}}}" + " ".join(morceaux))
    dest.write_text(entete + "\n".join(lignes) + "\n", encoding="utf-8")
    return dest


# ====================================================================== son
def _volume_moyen(path: Path) -> float:
    p = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", p.stderr)
    return float(m.group(1)) if m else -20.0


def mixer(voix: Path, musique: Path | None, plans: list[dict], total: float, sous_voix_db: float, dest: Path) -> Path:
    entrees = ["-i", str(voix)]
    filtres = [f"[0:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur={total:.3f},asplit=2[v][vk]"]
    a_mixer = ["[v]"]
    n = 1
    if musique:
        gain = (_volume_moyen(voix) - sous_voix_db) - _volume_moyen(musique)
        entrees += ["-stream_loop", "-1", "-i", str(musique)]
        filtres.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{total:.3f},asetpts=N/SR/TB,"
                       f"volume={gain:.1f}dB,afade=t=in:d=0.4,afade=t=out:st={max(total - 1.3, 0):.2f}:d=1.3[m0];"
                       "[m0][vk]sidechaincompress=threshold=0.035:ratio=5:attack=15:release=320[m]")
        a_mixer.append("[m]")
        n += 1
    else:
        filtres.append("[vk]anullsink")
    for p in plans:
        b = BRUITAGES.get(p["sfx"])
        if not b or not (SFX / b[0]).exists():
            continue
        fichier, decal, vol = b
        ms = int(max(0.0, p["debut"] + decal) * 1000)
        entrees += ["-i", str(SFX / fichier)]
        filtres.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol}dB,adelay={ms}:all=1[s{n}]")
        a_mixer.append(f"[s{n}]")
        n += 1
    filtres.append("".join(a_mixer) + f"amix=inputs={len(a_mixer)}:duration=first:normalize=0,"
                   f"alimiter=limit=0.95,atrim=0:{total:.3f}[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-ar", "44100", "-ac", "2", str(dest)])
    return dest


# ====================================================================== assemblage
def monter(images: list[Path], edl: dict, mots: list[dict], titre: str, voix: Path, musique: Path | None,
           total: float, cfg: dict, dossier: Path) -> Path:
    plans = edl["plans"]
    # tout en images (frames) pour un calage exact
    coupes = [round(p["debut"] * FPS) for p in plans] + [round(total * FPS)]
    trans = [max(1, round(TRANSITIONS[p["transition"]][1] * FPS)) for p in plans]  # transition qui OUVRE le plan
    trans[0] = 0
    longueurs = longueurs_plans(coupes, trans)
    log(f"  montage : {len(plans)} plans, durée moyenne {total / len(plans):.2f}s")

    seg_dir = dossier / "plans"
    seg_dir.mkdir(exist_ok=True)
    # une vraie vidéo réutilisée repart plus loin dans le clip (jamais deux fois le même passage)
    usages: dict[int, int] = {}
    departs = []
    for p in plans:
        departs.append(0.4 + 2.6 * usages.get(p["image"], 0))
        usages[p["image"]] = usages.get(p["image"], 0) + 1
    with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 2)) as ex:
        clips = list(ex.map(lambda k: _rendre_plan(images[plans[k]["image"]], plans[k]["mouvement"], longueurs[k],
                                                   seg_dir / f"plan_{k:02d}.mp4", debut=departs[k]),
                            range(len(plans))))

    ass = ecrire_sous_titres(mots, edl.get("mots_forts", []), titre, total, dossier / "sous_titres.ass")
    audio = mixer(voix, musique, plans, total, cfg["format"]["musique_sous_voix_db"], dossier / "mix.wav")

    entrees = []
    for c in clips:
        entrees += ["-i", str(c.resolve())]
    filtres, courant = chaine_xfade(longueurs, trans, [TRANSITIONS[p["transition"]][0] for p in plans])
    fonts = str(FONTS).replace("\\", "/").replace(":", r"\:")
    filtres.append(f"{courant}subtitles={ass.name}:fontsdir='{fonts}'[st]")
    # barre de progression jaune qui avance en haut de l'écran (incite à regarder jusqu'au bout)
    filtres.append(f"color=c=0xFFD400:s={W}x12:r={FPS}:d={total + 1:.3f}[barre]")
    filtres.append(f"[st][barre]overlay=x='-w+w*t/{total:.3f}':y=0:shortest=1,format=yuv420p[vid]")
    entrees += ["-i", audio.name]
    sortie = dossier / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", *entrees,
         "-filter_complex", ";".join(filtres), "-map", "[vid]", "-map", f"{len(clips)}:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "main", "-level", "4.0",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
         "-t", f"{total:.3f}", "-movflags", "+faststart", sortie.name], cwd=dossier)
    return sortie


# ====================================================================== contrôles visuels
def vignette(media: Path, dest: Path) -> Path:
    """Image représentative d'un média (une vraie vidéo : l'image à 1 s ; une photo : elle-même)."""
    if media.suffix.lower() not in VIDEO:
        return media
    run(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-i", str(media), "-frames:v", "1", "-vf", "scale=640:-2",
         "-q:v", "3", str(dest)])
    return dest


def planche_images(images: list[Path], dest: Path, tw: int = 216, th: int = 384) -> Path:
    """Toutes les images numérotées sur une seule planche (pour un seul contrôle qualité)."""
    cols = 5 if tw < th else 4
    rows = math.ceil(len(images) / cols)
    font = str(FONTS / "Anton-Regular.ttf").replace(":", r"\:")
    entrees, filtres = [], []
    for k, im in enumerate(images):
        entrees += ["-i", str(im)]
        filtres.append(f"[{k}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},"
                       f"drawtext=fontfile='{font}':text='{k}':x=8:y=6:fontsize=44:fontcolor=yellow:"
                       f"borderw=4:bordercolor=black[i{k}]")
    for k in range(len(images), rows * cols):
        filtres.append(f"color=c=black:s={tw}x{th}:d=1[i{k}]")
    layout = "|".join(f"{(k % cols) * tw}_{(k // cols) * th}" for k in range(rows * cols))
    filtres.append("".join(f"[i{k}]" for k in range(rows * cols)) + f"xstack=inputs={rows * cols}:layout={layout}[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-frames:v", "1", "-q:v", "3", str(dest)])
    return dest


def temps_planche(total: float) -> list[float]:
    return [0.4, total * 0.18, total * 0.36, total * 0.54, total * 0.72, total - 0.6]


def planche_video(video: Path, total: float, dest: Path) -> Path:
    temps = temps_planche(total)
    entrees, filtres = [], []
    for k, t in enumerate(temps):
        entrees += ["-ss", f"{t:.2f}", "-i", str(video)]
        filtres.append(f"[{k}:v]scale=360:640,setsar=1[f{k}]")
    filtres.append("".join(f"[f{k}]" for k in range(6)) +
                   "xstack=inputs=6:layout=0_0|360_0|720_0|0_640|360_640|720_640[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-frames:v", "1", "-q:v", "3", str(dest)])
    return dest


def planche_plans(video: Path, plans: list[dict], total: float, dest: Path, colonnes: int = 8) -> list[Path]:
    """22/12 : la planche d'une longue (1 image / 6 s) cachait la moitié des plans. Ici une image par PLAN, marquée de son
    numéro (« p12 » = ligne `plan=12` de retoucher), 64 par feuille : planche_plans_1.jpg, _2.jpg…"""
    police = str(FONTS / "Anton-Regular.ttf").replace(":", r"\:")
    feuilles = []
    for f, a in enumerate(range(0, len(plans), 64), 1):
        entrees, filtres, lot = [], [], plans[a:a + 64]
        for k, p in enumerate(lot):
            fin = plans[a + k + 1]["debut"] if a + k + 1 < len(plans) else total
            t = min(total - 0.05, p["debut"] + max(0.0, fin - p["debut"]) * 0.6)
            entrees += ["-ss", f"{t:.2f}", "-i", str(video)]
            filtres.append(f"[{k}:v]scale=320:180:force_original_aspect_ratio=increase,crop=320:180,setsar=1,"
                           f"drawtext=fontfile='{police}':text='p{p.get('numero', a + k + 1)}':x=6:y=6:fontsize=34:fontcolor=yellow:"
                           f"borderw=3:bordercolor=black,trim=end_frame=1[i{k}]")
        cases = -(-len(lot) // colonnes) * colonnes
        filtres += [f"color=c=black:s=320x180:d=1,trim=end_frame=1[i{k}]" for k in range(len(lot), cases)]
        disposition = "|".join(f"{(k % colonnes) * 320}_{(k // colonnes) * 180}" for k in range(cases))
        filtres.append("".join(f"[i{k}]" for k in range(cases)) + f"xstack=inputs={cases}:layout={disposition}[out]")
        sortie = dest / f"planche_plans_{f}.jpg"
        run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
             "-frames:v", "1", "-q:v", "4", str(sortie)])
        feuilles.append(sortie)
    return feuilles


def planche_candidats(images: list[tuple[str, Path]], dest: Path, colonnes: int = 6) -> Path:
    """28/12 : voir les photos libres candidates AVANT une retouche (chaque retouche renvoie la vidéo entière)."""
    from PIL import Image, ImageDraw, ImageFont

    lw, lh = 320, 240
    fond = Image.new("RGB", (colonnes * lw, -(-len(images) // colonnes) * lh), "black")
    police = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), 26)
    for k, (etiquette, chemin) in enumerate(images):
        x, y = (k % colonnes) * lw, (k // colonnes) * lh
        try:
            im = Image.open(chemin).convert("RGB")
            im.thumbnail((lw, lh))
            fond.paste(im, (x + (lw - im.width) // 2, y + (lh - im.height) // 2))
        except OSError:
            pass
        ImageDraw.Draw(fond).text((x + 6, y + 2), etiquette, font=police, fill="yellow", stroke_width=3,
                                  stroke_fill="black")
    fond.save(dest, quality=80)
    return dest


def planche_complete(video: Path, total: float, dest: Path, pas: float = 1.2, colonnes: int = 7) -> Path:
    """09/12 (Claude, relecture du Short Louis XVI) : les 6 captures de `planche_video` ne montrent que 6 des ~22 plans
    d'un Short (et une image toutes les 2 s en rate encore : un plan dure parfois 1,3 s). Ici : une image toutes les `pas` secondes sur TOUTE la vidéo, chacune marquée de son instant (« 12.0s »),
    en vertical, pour répondre « est-ce le sujet ? » à CHAQUE image et pas seulement à six."""
    # 27/12 (Short retouché, phrase coupée) : la piste image peut finir avant le son ; une capture demandée après la
    # dernière image était vide et ffmpeg n'écrivait RIEN, sans erreur : on s'arrête à la fin de la piste image
    piste = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                            "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    try:
        total = min(total, float(piste))
    except ValueError:
        pass
    n = max(1, math.ceil(total / pas))
    lignes = math.ceil(n / colonnes)
    tw, th = 180, 320
    police = str(FONTS / "Anton-Regular.ttf").replace(":", r"\:")
    entrees, filtres = [], []
    for k in range(n):
        t = min(total - 0.05, (k + 0.5) * pas)
        entrees += ["-ss", f"{max(0.0, t):.2f}", "-i", str(video)]
        filtres.append(f"[{k}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},setsar=1,"
                       f"drawtext=fontfile='{police}':text='{t:.1f}s':x=6:y=6:fontsize=30:fontcolor=yellow:"
                       f"borderw=3:bordercolor=black[i{k}]")
    for k in range(n, lignes * colonnes):
        filtres.append(f"color=c=black:s={tw}x{th}:d=1[i{k}]")
    disposition = "|".join(f"{(k % colonnes) * tw}_{(k // colonnes) * th}" for k in range(lignes * colonnes))
    filtres.append("".join(f"[i{k}]" for k in range(lignes * colonnes))
                   + f"xstack=inputs={lignes * colonnes}:layout={disposition}[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-frames:v", "1", "-q:v", "3", str(dest)])
    if not Path(dest).exists():
        raise RuntimeError("planche complète non écrite")
    return dest


def temps_plans(plans: list[dict], total: float, maxi: int = 35) -> list[float]:
    """11/12 (audit) : le contrôle final ne voyait que 6 instants sur ~21 plans (Tu-144 et Téhéran passés entre deux
    captures). Un instant au MILIEU de chaque plan, au plus `maxi`."""
    debuts = sorted(float(p.get("debut", 0)) for p in plans or [])
    if not debuts:
        return temps_planche(total)
    fins = debuts[1:] + [total]
    t = [round(min(total - 0.1, (a + b) / 2), 2) for a, b in zip(debuts, fins) if b - a > 0.05]
    if len(t) > maxi:
        pas = len(t) / maxi
        t = [t[int(k * pas)] for k in range(maxi)]
    return t or temps_planche(total)


def planche_numerotee(video: Path, temps: list[float], dest: Path, colonnes: int = 7, premier: int = 1,
                      taille: tuple[int, int] = (180, 320)) -> Path:
    """Une capture par instant, numérotée « premier », « premier + 1 »… (le contrôle final décrit chacune).
    `taille` = vignette (180×320 pour un Short vertical, 256×144 pour une longue)."""
    n = len(temps)
    lignes = math.ceil(n / colonnes)
    tw, th = taille
    police = str(FONTS / "Anton-Regular.ttf").replace(":", r"\:")
    entrees, filtres = [], []
    for k, t in enumerate(temps):
        entrees += ["-ss", f"{max(0.0, t):.2f}", "-i", str(video)]
        filtres.append(f"[{k}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},setsar=1,"
                       f"drawtext=fontfile='{police}':text='{k + premier}':x=6:y=6:fontsize=34:fontcolor=yellow:"
                       f"borderw=3:bordercolor=black[i{k}]")
    for k in range(n, lignes * colonnes):
        filtres.append(f"color=c=black:s={tw}x{th}:d=1[i{k}]")
    disposition = "|".join(f"{(k % colonnes) * tw}_{(k // colonnes) * th}" for k in range(lignes * colonnes))
    filtres.append("".join(f"[i{k}]" for k in range(lignes * colonnes))
                   + f"xstack=inputs={lignes * colonnes}:layout={disposition}[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-frames:v", "1", "-q:v", "3", str(dest)])
    return dest


def planche_longue(video: Path, total: float, dest: Path, pas: float = 6.0) -> Path:
    """Planche de relecture d'une longue : une image toutes les 6 s sur TOUTE la vidéo (08/12 : 6 images ne montraient
    presque rien des 167 plans)."""
    pas = max(pas, total / 96)
    lignes = max(1, math.ceil(total / pas / 8))
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
         f"fps=1/{pas:.3f},scale=240:135:force_original_aspect_ratio=increase,crop=240:135,tile=8x{lignes}", "-frames:v", "1", "-q:v", "4", str(dest)])
    return dest


def infos(video: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=width,height,nb_read_packets,r_frame_rate", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True).stdout.strip().split(",")
    img = int(out[3])
    return {"largeur": int(out[0]), "hauteur": int(out[1]), "images": img, "duree_image": round(img / FPS, 3),
            "duree": duree(video)}
