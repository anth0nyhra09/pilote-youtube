"""Montage des vidéos longues (16:9, 1920x1080) : plans calés sur les phrases, vraies vidéos + archives animées,
transitions par chapitre, cartons de chapitres, textes à l'écran, rappel d'abonnement, musique par chapitre,
sous-titres SRT pour YouTube et miniature."""
from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .config import FONTS, SFX, log
from .montage import (BRUITAGES, FPS, MOUVEMENTS, TRANSITIONS, _ass_txt, _rendre_plan, _ts, _volume_moyen,
                      chaine_xfade, duree, longueurs_plans, run)

TAILLE = (1920, 1080)
W, H = TAILLE
TRANSITIONS_LONGUES = ["cut", "fondu", "whip_gauche", "whip_droite", "zoom", "flash", "flou"]
MOUVEMENTS_LONGS = ["lent_avant", "lent_droite", "lent_arriere", "lent_gauche", "lent_haut", "lent_bas", "derive"]


# ====================================================================== découpage en plans
def phrases_debuts(mots: list[dict], n_phrases: int) -> list[float]:
    debuts: dict[int, float] = {}
    for m in mots:
        debuts.setdefault(m["phrase"], m["debut"])
    out, dernier = [], 0.0
    for i in range(n_phrases):
        dernier = max(debuts.get(i, dernier), dernier)
        out.append(dernier)
    out[0] = 0.0
    return out


def decouper(mots: list[dict], n_phrases: int, total: float, pmin: float, pmax: float,
             intro: dict | None = None) -> list[dict]:
    """Chaque phrase reçoit 1 à 4 plans de durée proche de (pmin+pmax)/2, coupés sur des débuts de mots.
    `intro` ({secondes, plan_min, plan_max}) : plans plus courts pendant la 1re minute (rythme de l'accroche)."""
    debuts = phrases_debuts(mots, n_phrases) + [total]
    plans = []
    for i in range(n_phrases):
        a, b = debuts[i], debuts[i + 1]
        if b - a < 0.05:
            continue
        pmin_i, pmax_i = (pmin, pmax)
        if intro and a < float(intro.get("secondes", 0)):
            pmin_i, pmax_i = float(intro.get("plan_min", pmin)), float(intro.get("plan_max", pmax))
        cible = (pmin_i + pmax_i) / 2
        n = max(1, min(4, round((b - a) / cible)))
        while n > 1 and (b - a) / n < pmin_i:
            n -= 1
        while (b - a) / n > pmax_i * 1.35 and n < 4:
            n += 1
        dedans = [m["debut"] for m in mots if m["phrase"] == i and a + 0.5 < m["debut"] < b - 0.5]
        coupes = [a]
        for j in range(1, n):
            t = a + j * (b - a) / n
            proche = min(dedans, key=lambda x: abs(x - t)) if dedans else t
            if proche - coupes[-1] >= min(pmin_i, 1.2) and b - proche >= min(pmin_i, 1.2):
                coupes.append(proche)
        coupes.append(b)
        for j in range(len(coupes) - 1):
            plans.append({"phrase": i, "debut": round(coupes[j], 3), "fin": round(coupes[j + 1], 3)})
    return plans


def fondre_reprises(plans: list[dict], plan_maxi: float = 10.0) -> list[dict]:
    """13/12 (longue Concorde refusée : 42 plans sur 122 en reprise) : au lieu de remontrer un visuel, le plan voisin du
    même chapitre dure plus longtemps (jusqu'à `plan_maxi` secondes). Sinon la reprise reste."""
    garde: list[dict] = []
    attente = None  # début à donner au plan suivant du même chapitre
    for i, p in enumerate(plans):
        if attente is not None:
            p["debut"], attente = attente, None
        if p.get("source") == "reprise":
            avant = garde[-1] if garde else None
            if avant and avant["chapitre"] == p["chapitre"] and p["fin"] - avant["debut"] <= plan_maxi:
                avant["fin"] = p["fin"]
                continue
            apres = plans[i + 1] if i + 1 < len(plans) else None
            if apres and apres["chapitre"] == p["chapitre"] and apres["fin"] - p["debut"] <= plan_maxi:
                attente = p["debut"]
                continue
        garde.append(p)
    return garde


def normaliser(plans: list[dict], decisions: list[dict], est_video: list[bool]) -> None:
    """Applique (et sécurise) les choix du monteur : transition, mouvement, bruitage de chaque plan."""
    for k, p in enumerate(plans):
        d = decisions[k] if k < len(decisions) and isinstance(decisions[k], dict) else {}
        tr = d.get("transition") if d.get("transition") in TRANSITIONS_LONGUES else "cut"
        if k > 0 and plans[k - 1].get("transition") not in ("cut", "fondu") and tr not in ("cut", "fondu"):
            tr = "cut"  # jamais deux transitions spectaculaires d'affilée
        mv = d.get("mouvement")
        if p.get("mouvement_force"):  # le Gardien : mouvements alternés imposés (impression d'animation)
            p["mouvement"] = p["mouvement_force"]
            tr = "cut" if tr not in ("cut", "fondu") else tr
        elif est_video[k]:
            p["mouvement"] = mv if mv in MOUVEMENTS else "fixe"  # une vraie vidéo bouge déjà toute seule
        else:
            p["mouvement"] = mv if mv in MOUVEMENTS_LONGS else MOUVEMENTS_LONGS[k % len(MOUVEMENTS_LONGS)]
        p["transition"] = tr
        sfx = d.get("sfx")
        p["sfx"] = sfx if sfx in BRUITAGES else {"whip_gauche": "whoosh", "whip_droite": "whoosh", "zoom": "whoosh",
                                                  "flash": "impact", "flou": "whoosh"}.get(tr, "aucun")


# ====================================================================== rendu vidéo
def _rendre_chapitre(clips: list[Path], plans: list[dict], debut_ch: int, fin_ch: int, dest: Path,
                     fondu_entree: bool, fondu_sortie: bool) -> Path:
    coupes = [round(p["debut"] * FPS) for p in plans] + [fin_ch]
    coupes[0] = debut_ch
    trans = [max(1, round(TRANSITIONS[p["transition"]][1] * FPS)) for p in plans]
    trans[0] = 0
    longueurs = longueurs_plans(coupes, trans)
    n_images = fin_ch - debut_ch
    entrees = []
    for c in clips:
        entrees += ["-i", str(c)]
    if len(clips) == 1:
        filtres, courant = ["[0:v]settb=AVTB,setpts=PTS-STARTPTS[c0]"], "[c0]"
    else:
        filtres, courant = chaine_xfade(longueurs, trans, [TRANSITIONS[p["transition"]][0] for p in plans])
    fondus = []
    if fondu_entree:
        fondus.append("fade=t=in:st=0:d=0.22")
    if fondu_sortie:
        fondus.append(f"fade=t=out:st={max(0, n_images / FPS - 0.22):.3f}:d=0.22")
    filtres.append(f"{courant}{','.join(fondus + ['format=yuv420p']) if fondus else 'format=yuv420p'}[v]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[v]",
         "-frames:v", str(n_images), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-g", "60", str(dest)])
    return dest


def rendre_corps(plans: list[dict], chapitres_debut: list[float], total: float, dossier: Path) -> Path:
    """Rend chaque plan, puis chaque chapitre (avec ses transitions), puis les colle bout à bout."""
    seg = dossier / "plans"
    seg.mkdir(exist_ok=True)
    total_images = round(total * FPS)
    bornes = [round(t * FPS) for t in chapitres_debut] + [total_images]
    # longueur de chaque plan avec la marge de transition (calculée chapitre par chapitre)
    taches = []
    for c in range(len(chapitres_debut)):
        idx = [k for k, p in enumerate(plans) if p["chapitre"] == c]
        if not idx:
            continue
        coupes = [round(plans[k]["debut"] * FPS) for k in idx] + [bornes[c + 1]]
        coupes[0] = bornes[c]
        trans = [max(1, round(TRANSITIONS[plans[k]["transition"]][1] * FPS)) for k in idx]
        trans[0] = 0
        for k, n in zip(idx, longueurs_plans(coupes, trans)):
            taches.append((k, n))
    usages: dict[str, int] = {}
    departs = {}
    for k, _ in taches:
        f = str(plans[k]["fichier"])
        departs[k] = plans[k].get("depart", 0.6) + 3.1 * usages.get(f, 0)
        usages[f] = usages.get(f, 0) + 1

    def un(t: tuple[int, int]) -> Path:
        k, n = t
        p = plans[k]
        return _rendre_plan(Path(p["fichier"]), p["mouvement"], n, seg / f"plan_{k:03d}.mp4", TAILLE, departs[k])

    log(f"  rendu de {len(taches)} plans ({sum(1 for k, _ in taches if plans[k]['est_video'])} vraies vidéos)")
    with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 2)) as ex:
        clips = dict(zip([k for k, _ in taches], ex.map(un, taches)))

    def chapitre(c: int) -> Path:
        idx = [k for k, p in enumerate(plans) if p["chapitre"] == c]
        return _rendre_chapitre([clips[k] for k in idx], [plans[k] for k in idx], bornes[c], bornes[c + 1],
                                dossier / f"chapitre_{c:02d}.mp4", fondu_entree=c > 0,
                                fondu_sortie=c < len(chapitres_debut) - 1)

    chapitres = [c for c in range(len(chapitres_debut)) if any(p["chapitre"] == c for p in plans)]
    with ThreadPoolExecutor(max_workers=2) as ex:
        fichiers = list(ex.map(chapitre, chapitres))
    liste = dossier / "chapitres.txt"
    liste.write_text("".join(f"file '{f.name}'\n" for f in fichiers), encoding="utf-8")
    corps = dossier / "corps.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", liste.name, "-c", "copy", corps.name],
        cwd=dossier)
    return corps


# ====================================================================== textes à l'écran
def _coupe_mots(texte: str, n: int) -> str:
    """Raccourcit sans couper un mot en deux."""
    texte = " ".join(texte.split())
    if len(texte) <= n:
        return texte
    return texte[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:-–") or texte[:n]


def ecrire_ass(chapitres: list[dict], callouts: list[dict], abonnement: tuple[float, float] | None, total: float,
               sous_titres: list[tuple[float, float, str]] | None, dest: Path) -> Path:
    entete = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n"
        "Style: Numero,Anton,68,&H0000D4FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,10,0,1,5,0,5,40,40,0,1\n"
        "Style: Chapitre,Anton,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,7,6,5,40,40,0,1\n"
        "Style: Bandeau,Arial,10,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
        "Style: Texte,Anton,150,&H0000D4FF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,2,0,1,8,6,5,40,40,0,1\n"
        "Style: Abo,Anton,66,&H00FFFFFF,&H00FFFFFF,&H002E2EE6,&H00000000,0,0,0,0,100,100,2,0,3,16,0,1,70,70,80,1\n"
        "Style: ST,Arial,52,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,1,2,120,120,60,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    L = []
    for ch in chapitres:
        if ch["numero"] == 0:
            continue
        t0, t1 = ch["debut"] + 0.15, min(ch["debut"] + 2.7, total)
        # bande sombre derrière le titre, numéro, titre qui « tombe » en place
        L.append(f"Dialogue: 0,{_ts(t0)},{_ts(t1)},Bandeau,,0,0,0,,{{\\pos(0,0)\\1c&H000000&\\1a&H60&\\fad(150,250)"
                 r"\p1}m 0 370 l 1920 370 l 1920 710 l 0 710{\p0}")
        L.append(f"Dialogue: 1,{_ts(t0)},{_ts(t1)},Numero,,0,0,0,,{{\\pos(960,438)\\fad(150,250)}}"
                 f"CHAPITRE {ch['numero']}")
        titre = _coupe_mots(ch["titre"].upper(), 44)
        e = min(100, int(100 * 34 / max(len(titre), 1)))  # titres longs : on resserre au lieu de déborder
        L.append(f"Dialogue: 1,{_ts(t0)},{_ts(t1)},Chapitre,,0,0,0,,{{\\move(960,575,960,565,0,260)"
                 f"\\fscx{int(e * 1.12)}\\fscy112\\t(0,260,\\fscx{e}\\fscy100)\\fad(120,250)}}{_ass_txt(titre)}")
    for c in callouts:
        t0, t1 = c["debut"], min(c["fin"], total)
        L.append(f"Dialogue: 2,{_ts(t0)},{_ts(t1)},Texte,,0,0,0,,{{\\pos(960,850)\\fscx70\\fscy70"
                 f"\\t(0,120,\\fscx104\\fscy104)\\t(120,200,\\fscx100\\fscy100)\\fad(0,200)}}"
                 f"{_ass_txt(_coupe_mots(c['texte'].upper(), 30))}")
    if abonnement is not None:
        L.append(f"Dialogue: 3,{_ts(abonnement[0])},{_ts(min(abonnement[1], total))},Abo,,0,0,0,,"
                 r"{\fscx60\fscy60\t(0,150,\fscx100\fscy100)\fad(0,250)}  ABONNE-TOI POUR LA SUITE  ")
    for t0, t1, txt in sous_titres or []:
        L.append(f"Dialogue: 0,{_ts(t0)},{_ts(t1)},ST,,0,0,0,,{_ass_txt(txt)}")
    dest.write_text(entete + "\n".join(L) + "\n", encoding="utf-8")
    return dest


def segments_sous_titres(mots: list[dict], total: float, max_car: int = 42) -> list[tuple[float, float, str]]:
    """Découpe la voix en sous-titres lisibles (≤ 42 caractères, coupés à la ponctuation et aux phrases)."""
    segs, cur = [], []
    for i, m in enumerate(mots):
        if cur:
            prec = mots[cur[-1]]
            texte = " ".join(mots[j]["mot"] for j in cur)
            if (len(texte) + 1 + len(m["mot"]) > max_car or m["phrase"] != prec["phrase"]
                    or (re.search(r"[.,;:!?…]$", prec["mot"]) and len(texte) > 18)):
                segs.append(cur)
                cur = []
        cur.append(i)
    if cur:
        segs.append(cur)
    out = []
    for k, s in enumerate(segs):
        t0 = mots[s[0]]["debut"]
        t1 = mots[segs[k + 1][0]]["debut"] - 0.02 if k + 1 < len(segs) else min(total, mots[s[-1]]["fin"] + 0.6)
        t1 = min(t1, mots[s[-1]]["fin"] + 0.8)
        out.append((round(t0, 2), round(max(t1, t0 + 0.4), 2), " ".join(mots[j]["mot"] for j in s)))
    return out


def ecrire_srt(segments: list[tuple[float, float, str]], dest: Path) -> Path:
    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    dest.write_text("\n".join(f"{k}\n{ts(a)} --> {ts(b)}\n{t}\n" for k, (a, b, t) in enumerate(segments, 1)),
                    encoding="utf-8")
    return dest


# ====================================================================== son
def mixer_long(voix: Path, musiques: list[tuple[Path, float, float]], bruitages: list[tuple[str, float]],
               total: float, sous_voix_db: float, dest: Path) -> Path:
    entrees = ["-i", str(voix)]
    filtres = [f"[0:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur={total:.3f},asplit=2[v][vk]"]
    a_mixer = ["[v]"]
    n = 1
    v_moy = _volume_moyen(voix)
    morceaux = []
    for k, (piste, t0, t1) in enumerate(musiques):
        gain = (v_moy - sous_voix_db) - _volume_moyen(piste)
        d = max(t1 - t0, 1.0)
        entrees += ["-stream_loop", "-1", "-i", str(piste)]
        filtres.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{d + 1.5:.3f},"
                       f"asetpts=N/SR/TB,volume={gain:.1f}dB,afade=t=in:d={0.3 if k == 0 else 1.5},"
                       f"afade=t=out:st={d - 0.5:.2f}:d=2,adelay={int(t0 * 1000)}:all=1[mu{k}]")
        morceaux.append(f"[mu{k}]")
        n += 1
    if morceaux:
        filtres.append("".join(morceaux) + f"amix=inputs={len(morceaux)}:duration=longest:normalize=0,"
                       f"atrim=0:{total:.3f}[mus];[mus][vk]sidechaincompress=threshold=0.03:ratio=4:attack=20:"
                       "release=400[m]")
        a_mixer.append("[m]")
    else:
        filtres.append("[vk]anullsink")
    par_type: dict[str, list[float]] = {}
    for nom, t in bruitages:
        b = BRUITAGES.get(nom)
        if b and (SFX / b[0]).exists():
            par_type.setdefault(nom, []).append(t)
    for nom, temps in par_type.items():
        fichier, decal, vol = BRUITAGES[nom]
        entrees += ["-i", str(SFX / fichier)]
        noms = [f"[b{n}_{j}]" for j in range(len(temps))]
        filtres.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol - 3}dB,"
                       f"asplit={len(temps)}" + "".join(noms) if len(temps) > 1 else
                       f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol - 3}dB{noms[0]}")
        for j, t in enumerate(temps):
            filtres.append(f"{noms[j]}adelay={int(max(0.0, t + decal) * 1000)}:all=1[s{n}_{j}]")
            a_mixer.append(f"[s{n}_{j}]")
        n += 1
    filtres.append("".join(a_mixer) + f"amix=inputs={len(a_mixer)}:duration=first:normalize=0,"
                   f"alimiter=limit=0.95,atrim=0:{total:.3f}[out]")
    script = dest.with_suffix(".filtres.txt")
    script.write_text(";\n".join(filtres), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex_script", str(script), "-map", "[out]",
         "-ar", "44100", "-ac", "2", str(dest)])
    return dest


# ====================================================================== assemblage final
def finaliser(corps: Path, audio: Path, ass: Path, total: float, dossier: Path) -> Path:
    fonts = str(FONTS).replace("\\", "/").replace(":", r"\:")
    sortie = dossier / "video_longue.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", corps.name, "-i", audio.name, "-filter_complex",
         f"[0:v]subtitles={ass.name}:fontsdir='{fonts}',format=yuv420p[v]", "-map", "[v]", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "9M", "-bufsize", "18M",
         "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart",
         sortie.name], cwd=dossier)
    return sortie


def temps_planche(total: float, n: int = 9) -> list[float]:
    return [total * (k + 0.5) / n for k in range(n)]


def planche(video: Path, total: float, dest: Path, n: int = 9) -> Path:
    """9 captures réparties sur toute la vidéo (3x3), pour le contrôle final."""
    temps = temps_planche(total, n)
    entrees, filtres = [], []
    for k, t in enumerate(temps):
        entrees += ["-ss", f"{t:.2f}", "-i", str(video)]
        filtres.append(f"[{k}:v]scale=640:360,setsar=1[f{k}]")
    layout = "|".join(f"{(k % 3) * 640}_{(k // 3) * 360}" for k in range(n))
    filtres.append("".join(f"[f{k}]" for k in range(n)) + f"xstack=inputs={n}:layout={layout}[out]")
    run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[out]",
         "-frames:v", "1", "-q:v", "3", str(dest)])
    return dest


# ====================================================================== miniature
def miniature(image: Path, texte: str, mot_couleur: str, dest: Path) -> Path:
    """Miniature 1280x720 : image contrastée, dégradé sombre côté texte, 2 à 4 mots énormes, 1 mot en jaune."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

    im = Image.open(image).convert("RGB")
    r = max(1280 / im.width, 720 / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - 1280) // 2, (im.height - 720) // 2
    im = im.crop((x, y, x + 1280, y + 720))
    im = ImageEnhance.Contrast(im).enhance(1.18)
    im = ImageEnhance.Color(im).enhance(1.25)
    im = ImageEnhance.Sharpness(im).enhance(1.3)
    # dégradé sombre à gauche pour la lisibilité
    masque = Image.linear_gradient("L").rotate(90).resize((1280, 720))
    sombre = Image.new("RGB", (1280, 720), (0, 0, 0))
    im = Image.composite(im, sombre, masque.point(lambda v: min(255, int(45 + v * 1.1))))
    mots = texte.upper().split()[:6] or ["?"]
    for largeur in (10, 12, 14, 17, 40):  # coupe en 3 lignes maximum, sans jamais perdre de mot
        lignes, cur = [], []
        for m in mots:
            if cur and len(" ".join(cur + [m])) > largeur:
                lignes.append(cur)
                cur = []
            cur.append(m)
        lignes.append(cur)
        if len(lignes) <= 3:
            break
    taille = 190
    police = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), taille)
    while taille > 60 and (max(police.getlength(" ".join(l)) for l in lignes) > 600
                           or int(taille * 1.08) * len(lignes) > 620):
        taille -= 6
        police = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), taille)
    hauteur = int(taille * 1.08) * len(lignes)
    y = (720 - hauteur) // 2
    ombre = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    d_ombre = ImageDraw.Draw(ombre)
    d = ImageDraw.Draw(im)
    accent = re.sub(r"\W", "", (mot_couleur or "").upper())
    for ligne in lignes:
        x = 56
        for m in ligne:
            d_ombre.text((x + 8, y + 10), m, font=police, fill=(0, 0, 0, 200))
            x += police.getlength(m + " ")
        y += int(taille * 1.08)
    im.paste(Image.new("RGB", (1280, 720), (0, 0, 0)), (0, 0), ombre.filter(ImageFilter.GaussianBlur(8)))
    y = (720 - hauteur) // 2
    for ligne in lignes:
        x = 56
        for m in ligne:
            couleur = (255, 212, 0) if accent and re.sub(r"\W", "", m) == accent else (255, 255, 255)
            d.text((x, y), m, font=police, fill=couleur, stroke_width=max(6, taille // 18), stroke_fill=(0, 0, 0))
            x += police.getlength(m + " ")
        y += int(taille * 1.08)
    im.save(dest, quality=90)
    return dest


def infos(video: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=width,height,nb_read_packets", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True).stdout.strip().split(",")
    img = int(out[2])
    return {"largeur": int(out[0]), "hauteur": int(out[1]), "images": img, "duree_image": round(img / FPS, 3),
            "duree": duree(video), "taille_mo": round(video.stat().st_size / 1e6, 1)}
