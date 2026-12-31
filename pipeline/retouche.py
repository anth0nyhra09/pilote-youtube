"""09/12 (Anthony : « c'est pourtant facile de changer une image non ? ») : remplace UNE image d'une vidéo déjà fabriquée
sans refaire ni la voix, ni le texte, ni la musique. La vidéo d'origine (mp4 + plan de montage + sous-titres) vient de
l'artefact du run qui l'a fabriquée (gardé 10 jours). Le plan concerné est refait avec la nouvelle image (même mouvement)
et posé sur la vidéo d'origine ; le son est copié tel quel. Aucun appel réseau ici."""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

from . import montage, montage_long
from .config import FONTS

FPS, W, H = montage.FPS, montage.W, montage.H


ESSAIS_RECHERCHE, ATTENTE_RECHERCHE = 5, 6.0


def chercher_images(chercher, requete: str, ancre: str, rang: int) -> list[dict]:
    """15/12 : la recherche Commons renvoie parfois 0 résultat alors que la même requête en donne 6 une minute plus tard
    (retouche du Short guillotine refusée : « guillotine 1977 » → 0 image libre). Jusqu'à 5 essais espacés de 6 s avant d'échouer (3 essais de 3 s n'ont pas suffi le 15/12)."""
    trouves: list[dict] = []
    if requete.startswith("File:"):  # 30/12 : nom exact du fichier, aucune recherche
        from . import medias

        chercher, rang = (lambda nom, _: medias.commons_fichier(nom)), 1
    for essai in range(ESSAIS_RECHERCHE):
        trouves = [c for c in chercher(requete, ancre) if c.get("genre") == "image"]
        if len(trouves) >= rang:
            break
        if essai < ESSAIS_RECHERCHE - 1:
            time.sleep(ATTENTE_RECHERCHE)
    return trouves


def liste_plans(brut) -> list[dict]:
    """22/12 : une longue écrit montage_final.json en LISTE (un Short : {"plans": […]}) ; « image » = le fichier."""
    plans = brut.get("plans") if isinstance(brut, dict) else brut
    return [{**p, "image": str(p.get("image") or p.get("fichier"))} for p in plans]


def instant_sans_texte(ass: Path | None, debut: float, fin: float) -> float | None:
    """28/12 (Short Micro-ondes : « plan:4 » recopiait le sous-titre incrusté, deux textes superposés) : l'instant le
    plus proche du milieu du plan où aucun texte n'est à l'écran, sinon None."""
    milieu = (debut + fin) / 2
    if not ass or not Path(ass).exists():
        return milieu
    sec = lambda t: sum(float(x) * k for x, k in zip(t.strip().split(":"), (3600, 60, 1)))  # noqa: E731
    textes = [(sec(c[1]), sec(c[2])) for c in (x.split(",", 3) for x in Path(ass).read_text(encoding="utf-8").splitlines()
                                              if x.startswith("Dialogue:"))]
    essais = sorted((debut + (fin - debut) * k / 20 for k in range(2, 19)), key=lambda t: abs(t - milieu))
    return next((t for t in essais if not any(a - 0.02 <= t <= b + 0.02 for a, b in textes)), None)


def image_du_plan(video: Path, plans: list[dict], total: float, n: int, dest: Path, ass: Path | None = None) -> Path:
    """26/12 (longue Galette des rois : boutiques de La Nouvelle-Orléans pendant le chapitre Versailles) : « plan:N »
    reprend l'image d'un autre plan de la MÊME vidéo, déjà vue à la relecture, sans recherche Commons ni recherche à
    l'aveugle. Image prise au milieu du plan N d'origine (choisir un plan sans texte à l'écran)."""
    if not 1 <= n <= len(plans):
        raise ValueError(f"plan {n} inconnu (1 à {len(plans)})")
    fin = plans[n]["debut"] if n < len(plans) else total
    instant = instant_sans_texte(ass, plans[n - 1]["debut"], fin)
    if instant is None:
        raise ValueError(f"plan:{n} : un texte est incrusté sur tout ce plan (Short) — donner une requête Commons")
    dest.parent.mkdir(parents=True, exist_ok=True)
    montage.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{instant:.3f}", "-i", str(video),
                 "-frames:v", "1", "-q:v", "2", str(dest)])
    return dest


def decaler_a_droite(image: Path, part: float) -> None:
    """28/12 (miniature Hublot) : le texte occupe la moitié gauche et cachait le sujet au centre. L'image glisse à
    droite sur fond noir, bord fondu."""
    from PIL import Image

    im = Image.open(image).convert("RGB")
    fondu = max(1, im.width // 6)
    masque = Image.new("L", im.size, 255)
    for x in range(fondu):
        masque.paste(round(255 * x / fondu), (x, 0, x + 1, im.height))
    fond = Image.new("RGB", im.size)
    fond.paste(im, (round(im.width * part), 0), masque)
    fond.save(image, quality=95)


def plan_a_la_capture(plans: list[dict], total: float, n: int, temps: list[float] | None = None) -> int:
    """Numéro (0, 1, …) du plan affiché à la capture n (1 à 6) de la planche de relecture."""
    temps = temps or montage.temps_planche(total)
    if not 1 <= n <= len(temps):
        raise ValueError(f"capture {n} inconnue (1 à {len(temps)})")
    avant = [k for k, p in enumerate(plans) if p["debut"] <= temps[n - 1]]
    return avant[-1] if avant else 0


def plans_de_l_image(plans: list[dict], k: int) -> list[int]:
    """Tous les plans qui montrent la même image que le plan k (le Gardien en mouvement forcé est laissé)."""
    return [i for i, p in enumerate(plans) if p["image"] == plans[k]["image"] and not p.get("mouvement_force")]


def fenetre(plans: list[dict], k: int, total: float) -> tuple[float, float]:
    """Début et fin (s) pendant lesquels le plan k est à l'écran, transitions comprises : la nouvelle image prend la
    place de l'ancienne jusque dans les fondus, sinon un éclair de l'ancienne image resterait visible."""
    def demi(i: int) -> float:
        return montage.TRANSITIONS[plans[i]["transition"]][1] / 2 if 0 < i < len(plans) else 0.0

    debut = plans[k]["debut"] - (demi(k) if k > 0 else 0.0)
    fin = (plans[k + 1]["debut"] + demi(k + 1)) if k + 1 < len(plans) else total
    return max(0.0, debut), min(total, fin)


def fond_flou(image: Path, taille: tuple[int, int], dest: Path) -> Path:
    """31/12 (longue Nutella) : une image verticale recadrée au centre en 16:9 perdait la tête (Napoléon, Gianduja).
    Dans une longue, elle est posée entière sur un fond flou ; les autres images restent telles quelles."""
    from PIL import Image, ImageFilter, ImageOps

    w, h = taille
    if w <= h or image.suffix.lower() in montage.VIDEO:
        return image
    im = Image.open(image).convert("RGB")
    if im.height <= im.width:
        return image
    fond = ImageOps.fit(im, (w, h)).filter(ImageFilter.GaussianBlur(30))
    devant = ImageOps.contain(im, (w, h))
    fond.paste(devant, ((w - devant.width) // 2, (h - devant.height) // 2))
    dest.parent.mkdir(parents=True, exist_ok=True)
    fond.save(dest, quality=95)
    return dest


def remplacer_plans(video: Path, ass: Path, plans: list[dict], total: float, remplacements: dict[int, Path],
                    dossier: Path, dest: Path, taille: tuple[int, int] = (W, H), barre: bool = True) -> Path:
    """remplacements : numéro de plan → nouvelle image. Sous-titres du plan refaits (mêmes temps), barre de progression
    redessinée (identique : sans effet là où elle existait déjà)."""
    dossier.mkdir(parents=True, exist_ok=True)
    if ass.resolve().parent != dossier.resolve():
        shutil.copy(ass, dossier / ass.name)
    video = video.resolve()
    entrees, filtres, courant = ["-i", str(video)], [], "[0:v]"
    fonts = str(FONTS).replace("\\", "/").replace(":", r"\:")
    for i, (k, image) in enumerate(sorted(remplacements.items()), start=1):
        t0, t1 = fenetre(plans, k, total)
        n = max(2, round((t1 - t0) * FPS) + 1)
        mouvement = plans[k]["mouvement"]
        if mouvement == "fixe" and Path(image).suffix.lower() not in montage.VIDEO:
            mouvement = "lent_avant"  # 28/12 : plan issu d'une vidéo (« fixe ») remplacé par une photo → KeyError
        image = fond_flou(Path(image), taille, dossier / f"retouche_fond_{k:02d}.jpg")
        clip = montage._rendre_plan(Path(image).resolve(), mouvement, n, dossier / f"retouche_plan_{k:02d}.mp4", taille)
        entrees += ["-i", str(clip.resolve())]
        filtres.append(f"[{i}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB,subtitles={ass.name}:fontsdir='{fonts}'[s{i}]")
        filtres.append(f"{courant}[s{i}]overlay=enable='between(t,{t0:.3f},{t1:.3f})':eof_action=pass[o{i}]")
        courant = f"[o{i}]"
    if barre:  # Short seulement : la longue n'a pas de barre de progression
        filtres.append(f"color=c=0xFFD400:s={taille[0]}x12:r={FPS}:d={total + 1:.3f}[barre]")
        filtres.append(f"{courant}[barre]overlay=x='-w+w*t/{total:.3f}':y=0:shortest=1,format=yuv420p[vid]")
    else:
        filtres.append(f"{courant}format=yuv420p[vid]")
    montage.run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(filtres), "-map", "[vid]",
                 "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-profile:v", "main",
                 "-level", "4.0", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "copy", "-t", f"{total:.3f}",
                 "-movflags", "+faststart", str(dest.resolve())], cwd=dossier)
    return dest


def corrections_reposees(meta: dict, ids: set, corrections: list[dict]) -> dict:
    """28/12 (longue Hublot, 2e retouche) : une retouche repart de textes.json, donc de l'ancien titre et de l'ancienne
    description : les remplacements déjà appliqués (`data/corrections.json`, `fait`) sont reposés avant l'envoi."""
    meta = dict(meta)
    for c in corrections:
        if c.get("video_id") in ids and c.get("fait"):
            for ancien, nouveau in c.get("remplacer") or []:
                for cle in ("titre", "description"):
                    if meta.get(cle):
                        meta[cle] = meta[cle].replace(ancien, nouveau)
    return meta


def credits_ajoutes(description: str, credits: list[str]) -> str:
    """Ajoute les crédits d'archives des images remplacées à la description (licence Wikimedia Commons)."""
    neufs = [c for c in credits if c and c not in description]
    if not neufs:
        return description
    return bloc_credits(description, "Archives (Wikimedia Commons) :", neufs)


def bloc_credits(texte: str, intitule: str, credits: list[str]) -> str:
    """Complète le bloc de crédits qui termine le texte ; 31/12 (longue Nutella) : une retouche ouvrait un 2e intitulé
    identique sous le premier, dans la description comme dans le commentaire épinglé."""
    lignes = texte.rstrip().split("\n")
    queue = texte.rstrip().split(intitule)[-1].strip("\n").split("\n") if intitule in texte else []
    neuves = [f"- {c}" for c in credits]
    if queue and all(x.startswith("- ") for x in queue):
        fin = len(lignes) - 1 if lignes[-1].startswith("- (suite") else len(lignes)  # le renvoi reste en dernier
        return "\n".join(lignes[:fin] + neuves + lignes[fin:])
    return texte.rstrip() + f"\n\n{intitule}\n" + "\n".join(neuves)


def credits_retouches(meta: dict, ajoutes: list[str], retires: list[str], maxi: int = 4850) -> dict:
    """22/12 (longue Chocolat) : après retouche, les images retirées restaient créditées (clowns « Chocolat ») et les crédits
    neufs étaient ajoutés au bout de la description sans compter la place (youtube.octets coupe à 4 900 octets : attribution
    perdue). Les lignes des images retirées sortent ; ce qui ne tient pas dans la description va dans le commentaire."""
    perimes = {f"- {c[:200]}" for c in retires if c}

    def sans(texte: str) -> str:
        reste = "\n".join(x for x in str(texte or "").split("\n") if x not in perimes)
        # 28/12 : toutes ses images retirées, l'intitulé restait seul, puis revenait une 2e fois avec les neuves
        reste = re.sub(r"\n*(?:Crédits d'archives|Archives) \(Wikimedia Commons\) :(?!\n- )", "", reste)
        return re.sub(r"\n*^Images :$(?!\n- )", "", reste, flags=re.M)

    description, commentaire = sans(meta.get("description")), sans(meta.get("commentaire"))
    neufs = [c for c in dict.fromkeys(str(x)[:200] for x in ajoutes if x) if c not in description and c not in commentaire]
    n = len(neufs)
    while n and len(credits_ajoutes(description, neufs[:n]).encode()) > maxi:
        n -= 1
    if neufs[n:]:
        commentaire = bloc_credits(commentaire, "Crédits d'archives (Wikimedia Commons) :", neufs[n:]).strip()[:9000]
    return {**meta, "description": credits_ajoutes(description, neufs[:n]), "commentaire": commentaire}


# ---------------------------------------------------------------------------------------------- l'outil complet
def lire_commande(texte: str) -> dict:
    """commandes/retouche.txt :
        video=<id YouTube de la vidéo à retoucher>
        artefact=video-74 et run=<n° du run>      (pour le workflow : où est la vidéo d'origine)
        capture=2 | requête Commons | rang        (la capture n° 2 de la planche de relecture : nouvelle image)
        capture=5 | fichier:chemin/image.jpg       (ou une image déjà sur le disque)
        plan=7 | requête Commons | rang            (09/12 : le plan n° 7 de la vidéo — la planche n'en montre que 6)
        plan=7! | requête | rang | Bastien-Thiry   (17/12 : « ! » = ce plan seul ; 4e champ = nom que la photo doit porter)
        plan=7! | File:Nom exact.jpg              (30/12 : ce fichier Commons précis ; noms dans data/archives/liste.txt)"""
    cmd: dict = {"video": "", "remplacements": []}
    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, _, val = ligne.partition("=")
        cle = cle.strip().lower()
        if cle == "video":
            cmd["video"] = val.strip()
        elif cle == "couper":  # 17/12 : phrases (1, 2, …) retirées de la vidéo finie, image et son
            nums = [x.strip() for x in val.split(",") if x.strip()]
            if not nums or not all(x.isdigit() for x in nums):
                raise ValueError(f"ligne couper illisible : {ligne}")
            cmd["couper"] = sorted({int(x) for x in nums})
        elif cle == "couper_fin":  # 28/12 : « couper_fin=3:radars » = tout ce qui suit « radars » dans la phrase 3
            num, _, mot = val.partition(":")
            if not num.strip().isdigit() or not mot.strip():
                raise ValueError(f"ligne couper_fin illisible : {ligne}")
            cmd.setdefault("couper_fin", []).append((int(num), mot.strip()))
        elif cle == "vignette":  # 26/12 : miniature d'une longue retouchée, dans le même envoi (image d'un de ses plans)
            morceaux = [x.strip() for x in val.split("|")]
            if len(morceaux) < 2 or not morceaux[0].isdigit() or not morceaux[1]:
                raise ValueError(f"ligne vignette illisible : {ligne}")
            cmd["vignette"] = (int(morceaux[0]), morceaux[1], morceaux[2] if len(morceaux) > 2 else "")
            if len(morceaux) > 3 and morceaux[3]:  # 28/12 : sujet poussé à droite, hors du texte (0.22 = 22 % de large)
                cmd["decalage"] = min(0.4, max(0.0, float(morceaux[3])))
        elif cle == "capture":
            morceaux = [x.strip() for x in val.split("|")]
            if len(morceaux) < 2 or not morceaux[0].isdigit() or not morceaux[1]:
                raise ValueError(f"ligne capture illisible : {ligne}")
            rang = int(morceaux[2]) if len(morceaux) > 2 and morceaux[2].isdigit() else 1
            cmd["remplacements"].append((int(morceaux[0]), morceaux[1], rang))
        elif cle == "plan":  # numéro de plan noté en NÉGATIF dans la liste (capture n > 0, plan n < 0)
            morceaux = [x.strip() for x in val.split("|")]
            seul = morceaux[0].endswith("!")  # 17/12 : « plan=7! » = ce plan seul, même si sa photo sert ailleurs
            morceaux[0] = morceaux[0].rstrip("!").strip()
            if len(morceaux) < 2 or not morceaux[0].isdigit() or int(morceaux[0]) < 1 or not morceaux[1]:
                raise ValueError(f"ligne plan illisible : {ligne}")
            rang = int(morceaux[2]) if len(morceaux) > 2 and morceaux[2].isdigit() else 1
            cmd["remplacements"].append((-int(morceaux[0]), morceaux[1], rang))
            if seul:
                cmd.setdefault("seuls", set()).add(-int(morceaux[0]))
            if len(morceaux) > 3 and morceaux[3]:  # 4e champ : le nom que la photo doit porter (personne ou lieu secondaire)
                cmd.setdefault("ancres", {})[-int(morceaux[0])] = morceaux[3]
    if not cmd["video"] or not (cmd["remplacements"] or cmd.get("couper") or cmd.get("couper_fin")):
        raise ValueError("retouche.txt : il faut video=… et au moins une ligne capture=… ou plan=…")
    return cmd


def intervalles_a_couper(mots: list[dict], phrases: list[int], total: float) -> list[tuple[float, float]]:
    """Début et fin (s) de chaque phrase à retirer, coupés au milieu des silences qui l'entourent."""
    dernier = max(m["phrase"] for m in mots) + 1
    if not all(1 <= n <= dernier for n in phrases) or len(phrases) >= dernier:
        raise ValueError(f"phrases à couper invalides : {phrases} (la vidéo en a {dernier}, il doit en rester)")

    def frontiere(i: int) -> float:  # entre la phrase i-1 et la phrase i (indices 0)
        if i == 0:
            return 0.0
        if i == dernier:
            return total
        fin = max(m["fin"] for m in mots if m["phrase"] == i - 1)
        debut = min(m["debut"] for m in mots if m["phrase"] == i)
        return round((fin + debut) / 2, 3)

    def fin_de_coupe(n: int) -> float:
        # 27/12 (Short Rocky) : le sous-titre d'une phrase reste affiché jusqu'au mot suivant ; couper au milieu du
        # silence laissait « DOLLARS. » à l'écran après la coupe. On va jusqu'au premier mot de la phrase gardée.
        if n == dernier or n + 1 in phrases:
            return frontiere(n)
        return max(frontiere(n), round(min(m["debut"] for m in mots if m["phrase"] == n) - 0.03, 3))

    return [(frontiere(n - 1), fin_de_coupe(n)) for n in phrases]


def creux(video: Path, t: float, marge: float = 0.12) -> float:
    """Instant le plus silencieux autour de t : l'horodatage d'un mot est approché, couper à côté hacherait une syllabe."""
    import array
    import subprocess

    debut, pas = max(0.0, t - marge), 160  # 10 ms à 16 kHz
    brut = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{debut:.3f}", "-t", f"{2 * marge:.3f}", "-i", str(video),
                           "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    son = array.array("h", brut[: len(brut) // 2 * 2])
    fenetres = [(sum(x * x for x in son[i:i + pas]), abs(debut + (i + pas / 2) / 16000 - t), i)
                for i in range(0, len(son) - pas + 1, pas)]
    return round(debut + (min(fenetres)[2] + pas / 2) / 16000, 3) if fenetres else t


def coupe_de_fin(mots: list[dict], n: int, mot: str, total: float, video: Path | None = None) -> tuple[float, float]:
    """28/12 (Short Micro-ondes : « … travaille sur des radars quand il ressent une chaleur », aucune source ; couper
    la phrase entière enlevait Percy Spencer) : début et fin (s) de ce qui suit `mot` dans la phrase n."""
    de_la = [m for m in mots if m["phrase"] == n - 1]
    plat = lambda s: re.sub(r"\W", "", str(s)).lower()  # noqa: E731
    k = next((i for i, m in enumerate(de_la) if plat(m.get("mot")) == plat(mot)), None)
    if k is None or k == len(de_la) - 1:
        raise ValueError(f"couper_fin : « {mot} » introuvable avant la fin de la phrase {n}")
    debut = (de_la[k]["fin"] + de_la[k + 1]["debut"]) / 2
    debut = creux(video, debut) if video else round(debut, 3)
    suivants = [m["debut"] for m in mots if m["phrase"] == n]  # jusqu'au mot suivant : son sous-titre part avec
    return debut, round(min(suivants) - 0.03, 3) if suivants else total


def raccourcie(phrase: str, mot: str) -> str:
    trouve = re.search(r"(?i)(?<!\w)" + re.escape(mot) + r"(?!\w)", phrase)
    if not trouve:
        raise ValueError(f"couper_fin : « {mot} » absent de « {phrase} »")
    return phrase[:trouve.end()] + "."


def fins_raccourcies(script: dict, fins: list[tuple[int, str]]) -> tuple[dict, list[tuple[str, str]]]:
    """Texte avec les fins de phrases retirées (numérotation d'origine) et les couples (ancienne, nouvelle) phrase."""
    nouveaux, couples, i = dict(fins), [], 0
    blocs = script["chapitres"] if "chapitres" in script else [script]
    sortie = []
    for bloc in blocs:
        garde = []
        for p in bloc["phrases"]:
            i += 1
            if i in nouveaux:
                couples.append((str(p), raccourcie(str(p), nouveaux[i])))
                p = couples[-1][1]
            garde.append(p)
        sortie.append({**bloc, "phrases": garde})
    return ({**script, "chapitres": sortie} if "chapitres" in script else sortie[0]), couples


def plans_apres_coupe(plans: list[dict], coupes: list[tuple[float, float]], total: float) -> list[dict]:
    """28/12 : après une coupe, la longue n'avait plus sa planche plan par plan (relecture impossible). Les plans gardés
    sont décalés et gardent leur numéro D'ORIGINE, celui de la ligne plan=N."""
    def apres(t: float) -> float:
        return t - sum(max(0.0, min(b, t) - a) for a, b in coupes)

    out = []
    for i, p in enumerate(plans):
        fin = plans[i + 1]["debut"] if i + 1 < len(plans) else total
        if apres(fin) - apres(p["debut"]) >= 0.2:
            out.append({**p, "debut": round(apres(p["debut"]), 3), "numero": i + 1})
    return out


def sans_les_phrases(script: dict, phrases: list[int]) -> dict:
    """Texte sans les phrases coupées (Short : liste ; longue : numérotées d'un bout à l'autre des chapitres)."""
    if "chapitres" not in script:
        return {**script, "phrases": [p for i, p in enumerate(script["phrases"], 1) if i not in phrases]}
    out, i = [], 0
    for ch in script["chapitres"]:
        garde = []
        for p in ch["phrases"]:
            i += 1
            if i not in phrases:
                garde.append(p)
        out.append({**ch, "phrases": garde})
    return {**script, "chapitres": out}


def description_sans(description: str, phrases: list[str]) -> str:
    """27/12 (Short Rocky) : la description, tirée de la voix off, gardait la phrase coupée de la vidéo."""
    for p in phrases:
        description = str(description or "").replace(f"{p} ", "").replace(p, "")
    return description


def decaler_chapitres(description: str, coupes: list[tuple[float, float]]) -> str:
    """Horodatages « MM:SS Titre » d'une longue, avancés de ce qui a été coupé avant eux."""
    import re

    def nouveau(m):
        t = int(m[1]) * 60 + int(m[2])
        t -= sum(max(0.0, min(b, t) - a) for a, b in coupes)
        t = int(max(0.0, t))
        return f"{t // 60:02d}:{t % 60:02d}"

    return re.sub(r"(?m)^(\d{1,2}):(\d{2})(?= )", nouveau, description)


def couper_video(video: Path, coupes: list[tuple[float, float]], dest: Path) -> Path:
    """trim + concat (et non select + setpts=N/FRAME_RATE : sur le ffmpeg 6 de GitHub Actions, la durée ne baissait pas)."""
    gardes, t = [], 0.0
    for a, b in sorted(coupes):
        if a - t > 0.05:
            gardes.append((t, a))
        t = max(t, b)
    fin = montage.duree(video)
    if fin - t > 0.05:
        gardes.append((t, fin))
    n = len(gardes)
    f = [f"[0:v]split={n}" + "".join(f"[sv{i}]" for i in range(n)), f"[0:a]asplit={n}" + "".join(f"[sa{i}]" for i in range(n))]
    for i, (a, b) in enumerate(gardes):
        f.append(f"[sv{i}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}]")
        f.append(f"[sa{i}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
    f.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    montage.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
                 "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dest)])
    return dest


def trouver_origine(racine: Path, video_id: str, entree: dict | None = None) -> Path:
    """Dossier d'un run (celui qui contient resume.json) dont la vidéo porte cet identifiant."""
    import json

    for f in sorted(racine.rglob("resume.json")):
        try:
            resume = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if resume.get("video_id") == video_id:
            return f.parent
        if entree and entree.get("repechee") and not resume.get("video_id") and _meme_fabrication(resume, entree):
            return f.parent  # 16/12 : vidéo repêchée, son resume.json date d'avant l'envoi
    raise FileNotFoundError(f"vidéo {video_id} introuvable dans {racine} (artefact expiré ou mauvais run ?)")


def _meme_fabrication(resume: dict, h: dict) -> bool:
    return all(resume.get(k) and resume.get(k) == h.get(k) for k in ("type", "date", "heure", "titre"))


def repecher(racine: Path, histo: list[dict], yt, cfg: dict | None = None) -> dict:
    """16/12 (Anthony : « ton rôle est de corriger les vidéos produites puis de les publier, pas de les refuser en boucle ») :
    commandes/retouche.txt avec `repecher=1`, `run=`, `artefact=`. La vidéo fabriquée puis bloquée est envoyée en PRIVÉ, sans
    date, en attente de Claude : il la relit, la retouche si besoin, puis la valide."""
    import json

    from . import sensibles
    from .config import log

    for f in sorted(racine.rglob("resume.json")):
        resume = json.loads(f.read_text(encoding="utf-8"))
        mp4 = next(iter(sorted(f.parent.glob("20*.mp4"))), None)
        h = next((x for x in histo if (x.get("supprimee") or (x.get("statut") == "bloquee" and not x.get("video_id")))
                  and _meme_fabrication(resume, x)), None)
        if mp4 and h:
            break
    else:
        raise LookupError(f"aucune vidéo bloquée (mp4 + ligne d'historique sans identifiant) dans {racine}")
    lire = lambda nom: json.loads((f.parent / nom).read_text(encoding="utf-8"))  # noqa: E731
    meta = lire("textes.json")
    if (f.parent / "script.json").exists():
        script = lire("script.json")
    else:  # 17/12 : longue fabriquée depuis un texte repris, sans script.json
        from . import reprise

        c = ((reprise._lire().get(h.get("type", "short")) or {}).get("contenu") or {})
        script = {"chapitres": [{"titre": ch.get("titre"), "phrases": t}
                                for ch, t in zip((c.get("plan") or {}).get("chapitres") or [], c.get("textes") or [])]}
    vid = yt.televerser(mp4, meta, None, garder_prive=True)
    if not vid:
        raise RuntimeError("envoi YouTube de la vidéo repêchée raté")
    if h.get("video_id"):  # vidéo déjà supprimée de YouTube : l'ancien identifiant sert à retrouver son fichier d'origine
        h["video_origine"] = h.get("video_origine") or h["video_id"]
    for cle in ("supprimee", "a_supprimer", "verrouillee", "publication"):
        h.pop(cle, None)
    url = f"https://youtu.be/{vid}" if h.get("type") == "longue" else f"https://youtube.com/shorts/{vid}"
    h.update(video_id=vid, url=url, statut="fabriquee", repechee=True,
             commentaire_en_attente=meta.get("commentaire"))
    # 20/12 : la longue Chocolat refusée à 15 h a été repêchée du même artefact et revenue avec les MÊMES défauts, motif « sans
    # raison notée ». Un repêchage rend la même fabrication (mêmes phrases, mêmes images, rien du code corrigé depuis) : si Claude
    # l'avait refusée, son ancienne note ouvre le motif pour que la relecture ne la prenne pas pour une vidéo neuve.
    refus = (h.get("controle_claude") or {}).get("note") if (h.get("controle_claude") or {}).get("etat") == "refuse" else None
    motif = (f"repêchée APRÈS REFUS de Claude (même fabrication, mêmes défauts à revérifier) : {str(refus)[:400]}" if refus
             else f"repêchée après blocage : {h.get('raison') or 'sans raison notée'}")
    sensibles.mettre_en_attente(cfg, h, [motif], meta=meta, voix_off=script, video=mp4)
    from . import rattrapage

    genre = h.get("type", "short")  # 17/12 : la Peugeot 205 repêchée restait « à rattraper »
    if ((rattrapage.en_attente().get(genre) or {}).get("sujet") or {}).get("sujet") == h.get("sujet"):
        rattrapage.effacer(genre)
    log(f"  🛟 vidéo bloquée repêchée en privé : {vid}")
    return h


def poser_miniature(texte: str, histo: list[dict], yt, travail: Path, chercher=None) -> Path:
    """17/12 : nouvelle miniature d'une longue déjà envoyée, sans refaire la vidéo. commandes/retouche.txt :
        video=<id YouTube>
        miniature=requête Commons | TEXTE SUR L'IMAGE | rang"""
    import shutil

    from . import medias, montage_long, sensibles
    from .config import log, sur_disque

    champs = dict(x.strip().split("=", 1) for x in texte.splitlines()
                  if "=" in x and not x.strip().startswith("#"))
    vid = champs.get("video", "").strip()
    morceaux = [x.strip() for x in champs.get("miniature", "").split("|")]
    entree = next((h for h in histo if vid and h.get("video_id") == vid), None)
    if entree is None or len(morceaux) < 2 or not morceaux[0]:
        raise ValueError("miniature : il faut video=<id de l'historique> et miniature=requête | TEXTE | rang")
    rang = int(morceaux[2]) if len(morceaux) > 2 and morceaux[2].isdigit() else 1
    chercher = chercher or (lambda requete, ancre: medias.chercher(requete, "archive", "landscape", 6,
                                                                   commons_seul=True, ancre=ancre))
    trouves = chercher_images(chercher, morceaux[0], f"{entree.get('wiki') or ''} | {entree.get('sujet') or ''}", rang)
    if len(trouves) < rang:
        raise LookupError(f"« {morceaux[0]} » ne donne que {len(trouves)} image(s) libre(s)")
    travail.mkdir(parents=True, exist_ok=True)
    image = medias.telecharger(trouves[rang - 1], travail / "miniature_fond")
    if image is None:
        raise RuntimeError("téléchargement de la photo de miniature impossible")
    jpg = montage_long.miniature(Path(image), morceaux[1], "", travail / "miniature.jpg")
    if not yt.miniature(vid, jpg):
        raise RuntimeError("YouTube a refusé la miniature")
    entree["miniature"] = True
    shutil.copy(jpg, sur_disque(sensibles.DOSSIER / vid / "miniature.jpg"))
    log(f"  🖼 miniature remplacée ({vid}) : {trouves[rang - 1].get('credit') or morceaux[0]}")
    return jpg


def retoucher(cmd: dict, racine: Path, histo: list[dict], yt, travail: Path, chercher=None, maintenant=None) -> dict:
    """Refait la vidéo avec les nouvelles images, l'envoie (même heure de sortie), supprime l'ancienne, met l'historique
    et le dossier de relecture à jour. Rien n'est supprimé tant que le nouvel envoi n'a pas réussi."""
    import datetime as dt
    import json

    from . import medias, sensibles
    from .config import DATA, log, sur_disque

    ancien = cmd["video"]
    entree = next((h for h in histo if h.get("video_id") == ancien), None)
    if entree is None:
        raise LookupError(f"{ancien} n'est pas dans l'historique")
    origine = None  # déjà retouchée une fois : l'artefact d'origine porte l'identifiant de la toute première vidéo
    for essai in (ancien, entree.get("video_origine"), entree.get("retouchee_de")):
        try:
            origine = trouver_origine(racine, essai, entree) if essai else None
        except FileNotFoundError:
            origine = None
        if origine:
            break
    if origine is None:
        raise FileNotFoundError(f"vidéo {ancien} introuvable dans {racine} (artefact expiré ou mauvais run ?)")
    lire = lambda nom: json.loads((origine / nom).read_text(encoding="utf-8"))  # noqa: E731
    longue = entree.get("type") == "longue"
    if longue and cmd["remplacements"] and not (origine / "montage_final.json").exists():
        raise ValueError("longue fabriquée avant le 22/12 : pas de retouche d'image, seulement couper= ou miniature=")
    plans = [] if longue and not cmd["remplacements"] else liste_plans(lire("montage_final.json"))
    meta = lire("textes.json")
    if longue and not (origine / "script.json").exists():  # texte repris : la relecture en garde la copie
        script = json.loads((DATA / "controle_claude" / ancien / "voix_off.txt").read_text(encoding="utf-8"))
    else:
        script = lire("script.json")
    mp4 = next(iter(sorted(origine.glob("20*.mp4"))), None)
    if mp4 is None:
        raise FileNotFoundError(f"mp4 final absent de {origine}")
    total = round(montage.duree(mp4), 3)
    travail.mkdir(parents=True, exist_ok=True)

    cadre = "portrait" if entree.get("type") == "short" else "landscape"
    chercher = chercher or (lambda requete, ancre: medias.chercher(requete, "archive", cadre, 6,
                                                                   commons_seul=True, ancre=ancre))
    ass_origine = origine / ("habillage.ass" if longue else "sous_titres.ass")
    remplacements, credits, notes = {}, [], []
    credit_neuf: dict[int, str] = {}
    for capture, requete, rang in cmd["remplacements"]:
        if capture < 0:  # plan=N : le plan n° N (1 à len(plans)), pas une des 6 captures de la planche
            if -capture > len(plans):
                raise ValueError(f"plan {-capture} inconnu (1 à {len(plans)})")
            k = -capture - 1
        else:
            k = plan_a_la_capture(plans, total, capture, montage_long.temps_planche(total) if longue else None)
        repris = None
        if requete.lower().startswith("fichier:"):
            image = Path(requete.split(":", 1)[1].strip())
        elif requete.lower().startswith("plan:"):
            m = int(requete.split(":", 1)[1])
            image = image_du_plan(mp4, plans, total, m, travail / f"du_plan_{m}.jpg", ass_origine)
            repris = str(plans[m - 1].get("credit") or "")
            if repris:
                credits.append(repris)
        else:
            ancre = (cmd.get("ancres") or {}).get(capture) or f"{entree.get('wiki') or ''} | {entree.get('sujet') or ''}"
            trouves = chercher_images(chercher, requete, ancre, rang)
            if len(trouves) < rang:
                raise LookupError(f"capture {capture} : « {requete} » ne donne que {len(trouves)} image(s) libre(s)")
            image = medias.telecharger(trouves[rang - 1], travail / f"nouvelle_{capture}")
            if image is None:
                raise RuntimeError(f"capture {capture} : téléchargement impossible")
            if trouves[rang - 1].get("credit"):
                credits.append(trouves[rang - 1]["credit"])
        cibles = [k] if capture in (cmd.get("seuls") or ()) else plans_de_l_image(plans, k)
        neuf = repris if repris is not None else (
            "" if requete.lower().startswith("fichier:") else str(trouves[rang - 1].get("credit") or ""))
        for i in cibles:
            remplacements[i] = image
            credit_neuf[i] = neuf
        quoi = f"plan {-capture}" if capture < 0 else f"capture {capture}"
        notes.append(f"{quoi} (plans {', '.join(str(i + 1) for i in cibles)}) : {requete}")

    # crédits des images retirées (une image encore utilisée ailleurs reste créditée)
    gardes = {p.get("credit") for i, p in enumerate(plans) if i not in remplacements}
    retires = [plans[i]["credit"] for i in remplacements if plans[i].get("credit") and plans[i]["credit"] not in gardes]

    vignette = None
    if cmd.get("vignette"):  # tirée de la vidéo d'origine, avant que la coupe ne décale les plans
        n, texte, mot = cmd["vignette"]
        image = image_du_plan(mp4, plans, total, n, travail / "vignette_fond.jpg", ass_origine)
        if cmd.get("decalage"):
            decaler_a_droite(image, cmd["decalage"])
        vignette = montage_long.miniature(image, texte, mot, travail / "miniature.jpg")

    # à calculer AVANT la coupe, qui vide `plans` (27/12 : la mention IA restait sur un Short coupé)
    tout_archive = bool(plans) and all(credit_neuf.get(i, p.get("credit")) for i, p in enumerate(plans))
    neuve = mp4
    if remplacements:
        neuve = remplacer_plans(mp4, origine / ("habillage.ass" if longue else "sous_titres.ass"), plans, total,
                                remplacements, travail / "rendu", travail / "video_retouchee.mp4",
                                *((montage_long.TAILLE, False) if longue else ()))
    attendu = total
    phrases_txt = None
    if cmd.get("couper") or cmd.get("couper_fin"):
        mots, entieres, fins = lire("mots.json"), cmd.get("couper") or [], cmd.get("couper_fin") or []
        if set(entieres) & {n for n, _ in fins}:
            raise ValueError("une phrase ne peut pas être dans couper= ET couper_fin=")
        coupes = intervalles_a_couper(mots, entieres, total) if entieres else []
        coupes += [coupe_de_fin(mots, n, mot, total, mp4) for n, mot in fins]
        coupes.sort()
        neuve = couper_video(neuve, coupes, travail / "video_coupee.mp4")
        attendu = total - sum(b - a for a, b in coupes)
        phrases_txt = sensibles.numeros_de_phrases(script, mots, set(entieres))
        if fins:
            script, couples = fins_raccourcies(script, fins)
            for ancienne, nouvelle in couples:
                meta = {**meta, "description": str(meta.get("description") or "").replace(ancienne, nouvelle)}
        if entieres:
            if not longue:
                meta = {**meta, "description": description_sans(
                    meta.get("description"), [str(script["phrases"][n - 1]) for n in entieres])}
            script = sans_les_phrases(script, entieres)
        if longue:
            meta = {**meta, "description": decaler_chapitres(meta["description"], coupes)}
        notes += [f"phrase {n} coupée" for n in entieres] + [f"phrase {n} coupée après « {mot} »" for n, mot in fins]
        plans = plans_apres_coupe(plans, coupes, total)
    if abs(montage.duree(neuve) - attendu) > 0.3 or neuve.stat().st_size < 20_000:
        raise RuntimeError(f"vidéo retouchée anormale ({montage.duree(neuve):.2f} s au lieu de {attendu:.2f} s)")

    commentaire = entree.get("commentaire_en_attente") or meta.get("commentaire") or ""
    meta = credits_retouches({**meta, "commentaire": commentaire}, credits, retires)
    fichier = DATA / "corrections.json"
    if fichier.exists():
        meta = corrections_reposees(meta, {ancien, entree.get("video_origine"), entree.get("retouchee_de")} - {None},
                                    json.loads(fichier.read_text(encoding="utf-8")))
    # 23/12 : les images IA toutes remplacées par des archives, la description disait encore « certaines images générées par IA »
    if tout_archive:
        meta["description"] = meta["description"].replace("Voix et certaines images générées par IA.", "Voix générée par IA.")
    quand = entree.get("publication")
    maintenant = maintenant or dt.datetime.now(dt.timezone.utc)
    futur = bool(quand) and dt.datetime.fromisoformat(quand.replace("Z", "+00:00")) > maintenant + dt.timedelta(minutes=10)
    # 2e audit 11/12 (directive 16 d) : une vidéo retouchée n'est JAMAIS reprogrammée d'office ; elle repart en privé,
    # sans date, en attente d'une nouvelle relecture de Claude (la nouvelle image peut être fausse elle aussi)
    nouveau = yt.televerser(neuve, meta, None, garder_prive=True)
    if not nouveau or nouveau == ancien:
        raise RuntimeError("l'envoi de la vidéo retouchée a échoué : l'ancienne reste en place")
    # l'ancienne ne doit jamais sortir à côté de la nouvelle : suppression, sinon retrait (privée, sans date)
    ancienne_restee = not yt.supprimer(ancien)
    if ancienne_restee:
        yt.mettre_en_reserve(ancien)  # au moins elle ne sort pas ; suppression retentée par `supprimer_refusees` (09/12)
    entree.update(video_id=nouveau, url=f"https://youtu.be/{nouveau}" if longue else f"https://youtube.com/shorts/{nouveau}",
                  retouchee_de=ancien,
                  video_origine=entree.get("video_origine") or ancien,
                  retouches=[*(entree.get("retouches") or []), *notes], titre=meta.get("titre", entree.get("titre")))
    if ancienne_restee:
        entree["orphelines"] = [*(entree.get("orphelines") or []), ancien]
    if meta.get("commentaire"):  # nouvel envoi = aucun commentaire : celui-ci, crédits à jour, sera posté à la sortie
        entree["commentaire_en_attente"] = meta["commentaire"]
    entree["statut"] = "fabriquee"
    entree.pop("publication", None)
    # l'heure prévue est gardée même si la vidéo attendait déjà la relecture (« publication » déjà retirée) : sinon
    # la validation la publierait sur-le-champ (calendrier.apres_validation)
    entree["heure_prevue"] = quand or entree.get("heure_prevue")
    entree["controle_claude"] = {"etat": "en_attente", "motifs": ["vidéo retouchée : nouvelle relecture obligatoire"],
                                 "dossier": f"data/controle_claude/{nouveau}",
                                 "depuis": maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")}
    if entree.get("serie") and hasattr(yt, "ajouter_a_serie"):
        yt.ajouter_a_serie(nouveau, f"{entree['serie']} | Faits Cachés", "Une série de Shorts Faits Cachés, présentée par le Gardien.")
    ancien_dossier = sur_disque(DATA / "controle_claude" / ancien)
    shutil.rmtree(ancien_dossier, ignore_errors=True)
    if vignette and not yt.miniature(nouveau, vignette):
        log("  ! YouTube a refusé la miniature : à reposer avec « miniature= »")
        vignette = None
    entree["miniature"] = bool(vignette)
    sensibles.ecrire_dossier(entree, [], meta=meta, voix_off=script, video=neuve, plus={"retouches": notes},
                             plans=plans, miniature=vignette, phrases=phrases_txt)
    entree["dossier_avance"] = f"data/controle_claude/{nouveau}"
    log(f"  🔧 vidéo retouchée : {ancien} → {nouveau} ({'; '.join(notes)})")
    return {"ancien": ancien, "nouveau": nouveau, "notes": notes, "futur": futur}


def apercu(texte: str, racine: Path) -> int:
    """commandes/retouche.txt avec `apercu=1` et `video=<id>` : ne change rien en ligne ; écrit la planche de relecture
    et la liste des plans dans data/controle_claude/apercu_<id>/ pour que Claude puisse regarder une vidéo déjà sortie."""
    import json

    from .config import DATA

    vid = next((l.split("=", 1)[1].strip() for l in texte.splitlines() if l.strip().lower().startswith("video=")), "")
    origine = trouver_origine(racine, vid)
    mp4 = next(iter(sorted(origine.glob("20*.mp4"))))
    total = round(montage.duree(mp4), 3)
    dest = DATA / "controle_claude" / f"apercu_{vid}"
    dest.mkdir(parents=True, exist_ok=True)
    plans = liste_plans(json.loads((origine / "montage_final.json").read_text(encoding="utf-8")))
    if (origine / "script.json").exists():  # 28/12 : numéros des phrases pour couper=
        from . import sensibles

        lire = lambda nom: json.loads((origine / nom).read_text(encoding="utf-8"))  # noqa: E731
        mots = lire("mots.json") if (origine / "mots.json").exists() else None
        (dest / "phrases.txt").write_text(sensibles.numeros_de_phrases(lire("script.json"), mots), encoding="utf-8")
    if plans and "chapitre" in plans[0]:  # 22/12 : longue = une image par plan
        montage.planche_plans(mp4, plans, total, dest)
    else:
        montage.planche_video(mp4, total, dest / "planche.jpg")
        montage.planche_complete(mp4, total, dest / "planche_complete.jpg")  # 09/12 : toutes les images, pas seulement 6
    (dest / "plans.json").write_text(json.dumps(plans, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0
