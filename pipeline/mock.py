"""Mode simulation (PILOTE_MOCK=1) : répétition générale gratuite de toute la chaîne, sans aucun appel extérieur.
Chaque agent renvoie une réponse plausible au bon format ; images, vidéos, voix et musique sont synthétisées."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import wave
from pathlib import Path

PHRASES = [
    "Tu as 14 ans et tu portes des pierres de 200 kilos.",
    "Nous sommes en 1163, sur l'île de la Cité, au milieu de Paris.",
    "Des centaines d'ouvriers taillent le calcaire pour l'évêque Maurice de Sully.",
    "Ici, pas de grue : une roue de 4 mètres actionnée par des hommes qui marchent dedans.",
    "Chaque pierre porte la marque de son tailleur, payé à la pièce par le chapitre de Paris.",
    "Chaque hiver, de novembre à mars, le chantier s'arrête : le gel ferait éclater le mortier.",
    "Le chantier va durer près de 200 ans, jusqu'en 1345.",
    "Tu ne verras jamais la fin, mais ta marque est encore là en 2024.",
    "Toi, tu aurais accepté de bâtir un monument que tu ne verrais jamais fini ?",
]  # 9 phrases, ~120 mots : le format Short de ~40 s (config.yaml → format)
CHAPITRES = [
    ("Le chantier impossible", [
        "Paris, 1163 : un évêque décide de bâtir la plus grande église jamais vue.",
        "Il n'a ni béton, ni acier, ni machine à vapeur.",
        "Juste des pierres, du bois, et des milliers de mains.",
        "Ce qu'il lance ce jour-là va durer près de deux siècles.",
        "Et presque personne, sur ce chantier, ne verra la fin.",
    ]),
    ("Des pierres venues d'en dessous", [
        "Les pierres de Notre-Dame ne viennent pas de loin.",
        "Elles sont extraites sous les pieds des Parisiens, dans des carrières souterraines.",
        "Ces galeries formeront plus tard une partie des fameuses catacombes.",
        "Chaque bloc est taillé sur place puis hissé par des roues géantes.",
        "Des hommes marchent dans ces roues pendant des heures pour soulever les charges.",
        "Mais le vrai défi n'est pas de monter les pierres.",
    ]),
    ("La forêt dans le ciel", [
        "Au-dessus des voûtes se cache une charpente faite de plus de 1 300 chênes.",
        "Les bâtisseurs l'appellent simplement la forêt.",
        "Certains de ces arbres ont été abattus vers 1160.",
        "Si tu aimes ces histoires, abonne-toi, il y en a une nouvelle chaque semaine.",
        "Pendant huit siècles, cette forêt va traverser guerres et révolutions.",
        "Jusqu'à une soirée d'avril 2019.",
    ]),
    ("Ce qui reste", [
        "Le 15 avril 2019, la forêt part en fumée en quelques heures.",
        "Le monde entier regarde la flèche s'effondrer en direct.",
        "Cinq ans plus tard, des charpentiers ont refait la charpente à la main.",
        "Avec les mêmes gestes que leurs ancêtres du Moyen Âge.",
        "Et toi, tu aurais aimé travailler sur ce chantier de huit siècles ?",
    ]),
]
_ETAT = {"controle_image": 0, "verificateur": 0}


def fake_sources() -> str:
    """Article de référence de la simulation : il contient chaque fait des textes simulés (11/12 : chaque nombre de la
    voix off doit figurer dans les sources, `pipeline/faits.py`)."""
    return ("[Wikipédia — Notre-Dame de Paris]\nNotre-Dame de Paris est une cathédrale de l'île de la Cité, à Paris. "
            "Sa construction commence en 1163 à l'initiative de l'évêque Maurice de Sully ; des arbres de la charpente "
            "ont été abattus vers 1160. Des centaines d'ouvriers, dont des apprentis de 14 ans, taillent le calcaire "
            "extrait des carrières de Paris, en blocs de 200 kilos. Les charges montent grâce à des roues de 4 mètres "
            "de diamètre. Le chapitre de Notre-Dame paie les tailleurs à la pièce. De novembre à mars, le gel arrête le "
            "chantier. Le chantier dure près de 200 ans et s'achève vers 1345 : près de deux siècles. La charpente, la "
            "« forêt », compte plus de 1 300 chênes. Pendant huit siècles, la cathédrale traverse guerres et "
            "révolutions, construite par des milliers de mains. Le 15 avril 2019, un incendie détruit la charpente. "
            "Cinq ans plus tard, en 2024, la cathédrale rouvre, plus de 800 ans après le début du chantier.")


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def _lignes(user: str, motif: str) -> list[int]:
    return [int(x) for x in re.findall(motif, user, re.M)]


def fake_llm(agent: str, user: str) -> str:
    r: dict = {}
    if agent == "veilleur":
        r = {"idees": [{"format": "pov_immersif", "sujet": "POV : tu construis Notre-Dame en 1163",
                        "signal": "anniversaire de la réouverture de Notre-Dame", "pourquoi_maintenant": "date",
                        "accroche": PHRASES[0], "titre_ecran": "POV : tu bâtis Notre-Dame", "potentiel": 8,
                        "risque": "faible"},
                       {"format": "fait_choc", "sujet": "Le secret des marques de tailleurs", "signal": "test",
                        "potentiel": 6, "risque": "faible"}]}
    elif agent == "programmateur_satellite":
        r = {"type": "complement" if "Type demandé : complement" in user else "resume", "chapitre": 1,
             "style": "avant_apres" if "Style demandé : avant_apres" in user else "pov_immersif",
             "theme": "histoire", "sujet": "La forêt de Notre-Dame : 1 300 chênes au-dessus des voûtes",
             "angle": "les charpentiers du XIIIe siècle et leur forêt", "accroche": PHRASES[0],
             "titre_ecran": "La forêt cachée de Notre-Dame", "modele": "coulisses", "raison": "test"}
    elif agent == "programmateur":
        r = {"choix": 0, "format": "pov_immersif", "theme": "histoire", "sujet": "POV : tu construis Notre-Dame en 1163",
             "angle": "immersion d'un apprenti", "accroche": PHRASES[0], "titre_ecran": "POV : tu bâtis Notre-Dame",
             "signal": "anniversaire de la réouverture", "modele": "coulisses", "raison": "test"}
    elif agent == "scenariste":
        r = {"titre_ecran": "POV : tu bâtis Notre-Dame en 1163", "phrases": PHRASES, "ambiance": "epique",
             "epoque_lieu": "Paris, XIIe siècle", "mots_forts": ["1163", "200 kilos", "200 ans"]}
    elif agent == "verificateur":
        _ETAT["verificateur"] += 1
        n = len(_lignes(user, r"^(\d+)\. "))
        r = {"verdicts": [{"phrase": i, "verdict": "ok", "correction": "", "source": "test"} for i in range(1, n + 1)],
             "risque": "aucun"}
        long_1 = "Script long" in user and n > 20  # vidéo longue, 1er tour : on teste aussi le circuit de correction
        if (_ETAT["verificateur"] == 2 or long_1) and n >= 3:  # une correction pour tester le circuit
            phrase = re.search(r"^3\. (.*)$", user, re.M).group(1)
            r["verdicts"][2] = {"phrase": 3, "verdict": "imprecis", "correction": phrase.replace(".", " !", 1),
                                "source": "test"}
    elif agent in ("directeur_voix",):
        r = {"voix": "Charon", "consigne": "Raconte vite et fort", "texte_dit": PHRASES, "raison": "test"}
    elif agent == "directeur_voix_long":
        r = {"voix": "Charon", "consigne": "Narrateur de documentaire", "prononciations": {"XIIe": "douzième"},
             "raison": "test"}
    elif agent == "controle_voix":
        r = {"note": 8, "ok": True, "problemes": [], "conseil": ""}
    elif agent == "directeur_artistique":
        stocks = ["medieval stone wall", "", "construction crane wheel", "", "stone carving hands", "",
                  "cathedral interior", ""]
        r = {"style": "35mm film still, natural light, film grain",
             "images": [{"phrase": i // 2 + 1, "stock": stocks[i % len(stocks)],
                         "prompt": f"medieval cathedral construction site, shot {i}"}
                        for i in range(2 * len(PHRASES))]}
    elif agent == "controle_image":
        _ETAT["controle_image"] += 1
        r = {"rejets": [{"index": 1, "raison": "main déformée", "prompt_corrige": "medieval mason hands, fixed"}]} \
            if _ETAT["controle_image"] in (1, 3) else {"rejets": []}
    elif agent == "monteur":
        mots = [(int(a), float(b)) for a, b in re.findall(r"^(\d+) \| ([\d.]+)s \|", user, re.M)]
        imgs = [(int(a), int(b)) for a, b in re.findall(r"^(\d+) \| phrase (\d+) \|", user, re.M)]
        phrase_mot = {int(a): int(b) for a, b in re.findall(r"^(\d+) \| [\d.]+s \| phrase (\d+)", user, re.M)}
        mouv = ["punch", "zoom_avant", "pan_droite", "zoom_arriere", "pan_gauche", "secousse", "derive", "pan_haut"]
        trans = ["cut", "cut", "whip_gauche", "cut", "flash", "cut", "whip_droite", "zoom", "cut", "glitch"]
        plans, dernier, k = [], -9.0, 0
        for i, t in mots:
            if t - dernier >= 1.6:
                cand = [n for n, p in imgs if p == phrase_mot[i]] or [0]
                plans.append({"debut": t if plans else 0, "image": cand[k % len(cand)], "mouvement": mouv[k % 8],
                              "transition": trans[k % 10] if plans else "cut", "sfx": "riser" if k == 9 else "auto"})
                dernier, k = t, k + 1
        r = {"plans": plans, "mots_forts": [5, 13, 60], "intention": "test"}
    elif agent == "controle_final":
        m = re.search(r"Nombre de captures : (\d+)", user)
        n = int(m.group(1)) if m else 6
        r = {"par_capture": [{"n": k, "montre": "scène du sujet", "lien_sujet": "sujet"} for k in range(1, n + 1)],
             "publier": True, "note": 9, "problemes": []}
    elif agent == "community_manager":
        r = {"titre": "Tu bâtis Notre-Dame en 1163 : tu ne la verras jamais finie",
             "description": "Plonge dans le chantier le plus long de Paris. #histoire #pov #shorts",
             "tags": ["notre-dame", "histoire", "pov"], "commentaire": "Tu aurais tenu combien de temps ?"}
    # ------------------------------------------------------------ vidéos longues
    elif agent == "veilleur_long":
        r = {"idees": [{"format": "recit_documentaire", "sujet": "Notre-Dame : le chantier de huit siècles",
                        "signal": "anniversaire de la réouverture", "pourquoi_maintenant": "décembre",
                        "promesse": "comprendre comment on a bâti puis sauvé Notre-Dame",
                        "titre_provisoire": "Notre-Dame : le chantier qui a duré 800 ans", "potentiel": 8,
                        "risque": "faible"}]}
    elif agent == "programmateur_long":
        r = {"choix": 0, "format": "recit_documentaire", "theme": "histoire",
             "sujet": "Notre-Dame : le chantier de huit siècles", "angle": "de 1163 à 2024",
             "promesse": "comprendre comment on a bâti puis sauvé Notre-Dame",
             "titre_provisoire": "Notre-Dame : le chantier qui a duré 800 ans", "signal": "anniversaire",
             "raison": "test"}  # pas de « modele » : teste le repli par mots-clés
    elif agent == "architecte":
        amb = ["mysterieux", "epique", "epique", "melancolique"]
        r = {"titre_travail": "Notre-Dame, 800 ans de chantier", "promesse": "comprendre Notre-Dame",
             "epoque_lieu": "Paris, du XIIe siècle à 2024", "mots_cles_seo": ["notre-dame histoire"],
             "chapitres": [{"titre": t, "objectif": "test", "points": ph[:2], "relance": "suite",
                            "ambiance": amb[i]} for i, (t, ph) in enumerate(CHAPITRES)],
             "abonnement_apres_chapitre": 2}
    elif agent == "redacteur":
        i = int(re.search(r"Chapitre à écrire : (\d+)", user).group(1))
        r = {"phrases": CHAPITRES[i % len(CHAPITRES)][1]}
    elif agent == "documentaliste":
        plans = []
        for k in _lignes(user, r"^(\d+) \| [\d.]+ s \|"):
            src = "ia" if k % 7 == 3 else ("archive" if k % 5 == 1 else "stock")
            plans.append({"k": k, "source": src, "requete": "" if src == "ia" else f"Notre-Dame de Paris scene {k}",
                          "prompt_ia": f"medieval builders lifting stones, shot {k}" if src == "ia" else "",
                          "secours": "old stone cathedral", "intention": f"plan {k}"})
        # crash test 30/11 : la vraie IA renvoie parfois la liste seule → on simule ce cas au chapitre 1
        r = plans if "Chapter 1:" in user else {"ancre": "Notre-Dame de Paris", "plans": plans}
    elif agent == "controle_medias":
        r = {"choix": [{"k": k, "choix": "aucun" if k % 11 == 5 else ("b" if k % 3 == 1 else "a"), "raison": "test"}
                       for k in _lignes(user, r"^(\d+) : «")]}
    elif agent == "monteur_long":
        ks = _lignes(user, r"^(\d+) \| [\d.]+s \|")
        trans = ["cut", "cut", "fondu", "cut", "whip_gauche", "cut", "cut", "zoom", "cut", "flash"]
        r = {"plans": [{"k": k, "transition": trans[j % 10], "mouvement": "lent_avant" if j % 2 else "fixe",
                        "sfx": "aucun"} for j, k in enumerate(ks)],
             "textes": [{"k": ks[min(2, len(ks) - 1)], "texte": "1163"}] if ks else []}
    elif agent == "controle_monetisation":
        r = {"note": 8, "risques": [{"type": "titre_trompeur", "gravite": "faible", "detail": "test",
                                     "correction": "test"}], "titre_corrige": "",
             "preuve_promesse": "Au-dessus des voûtes se cache une charpente faite de plus de 1 300 chênes.",
             "ajout_description": "Sources : Wikipédia (test).", "valeur_originale": "test"}
    elif agent == "miniaturiste":
        r = {"concepts": [{"idee": "flèche en feu", "prompt": "burning cathedral spire at night, dramatic",
                           "texte": "800 ANS DE CHANTIER", "mot_couleur": "800"},
                          {"idee": "bâtisseur", "prompt": "medieval builder looking up at cathedral",
                           "texte": "IL N'A JAMAIS VU LA FIN", "mot_couleur": "JAMAIS"}]}
    elif agent == "controle_miniature":
        r = {"choix": "B", "note": 8, "probleme": ""}
    elif agent == "community_manager_long":
        r = {"titre": "Notre-Dame : le chantier qui a duré 800 ans (et ce qu'il cache)",
             "description": "Comment a-t-on bâti Notre-Dame sans machines ?\nRetour sur huit siècles d'histoire. "
                            "#histoire #notredame #paris",
             "tags": ["notre-dame", "histoire de paris", "cathédrale"], "commentaire": "Tu l'as déjà visitée ?"}
    elif agent == "controle_final_long":
        m = re.search(r"Nombre de captures : (\d+)", user)
        n = int(m.group(1)) if m else 9
        r = {"par_capture": [{"n": k, "montre": "scène du sujet", "lien_sujet": "sujet"} for k in range(1, n + 1)],
             "publier": True, "note": 9, "problemes": []}
    elif agent == "stratege":
        r = {"constats": ["Les vidéos d'enquête retiennent mieux que les classements"],
             "lecons_titres": ["Une question précise dans le titre"], "lecons_miniatures": ["Un seul sujet, gros plan"],
             "sujets_porteurs": ["mystères historiques français"], "a_eviter": ["sujets trop généraux"],
             "formats_prioritaires_longue": ["enquete_mystere"], "formats_prioritaires_short": ["pov_immersif"],
             "diagnostic": "test", "lecture_surfaces": ["test"],
             "videos": [{"id": "v1", "titre": "test", "etat": "testee", "lecture": "test", "levier": "test"}],
             "subtilites": ["SUBSCRIBER = Accueil, pas les abonnés"],
             "consignes_agents": [{"agent": "veilleur", "type": "longue", "consigne": "Sujets intemporels très connus",
                            "pourquoi": "tirage_par_session", "priorite": 5},
                           {"agent": "relanceur", "type": "longue", "consigne": "Nom du sujet en tête du titre",
                            "pourquoi": "recherche", "priorite": "4"},
                           {"agent": "inconnu", "type": "x", "consigne": "Accroche en 1 seconde", "priorite": 9}],
             "risques": [{"risque": "titres au même moule", "gravite": "moyenne", "parade": "varier"}],
             "experiences": [], "mots_cles": ["test"],
             "demandes_anthony": [{"demande": "Activer l'API YouTube Reporting", "pourquoi": "test", "temps": "1 min"}],
             "chaines_a_suivre": [], "objectif_semaine": "Gagner 25 abonnés", "message": "Bilan de test."}
    elif agent == "business_manager":
        r = {"verdict": "continuer", "pourquoi": "test", "kpi_cle": "abonnés par semaine",
             "priorites": ["Vidéos longues sur les sujets français les plus reconnaissables"],
             "demandes_a_anthony": [], "diversification": [{"source": "affiliation_livres", "decision": "attendre",
                                                           "pourquoi": "test"}],
             "message": "Business de test."}
    elif agent == "autopsie":
        r = {"meilleure": "a", "moins_bonne": "b", "pourquoi_meilleure": ["sujet intemporel"],
             "pourquoi_moins_bonne": ["sujet daté"], "regles": [{"regle": "Préférer les sujets intemporels",
                                                                  "pour": "veilleur", "preuve": "test"}],
             "a_tester": ["accroche en question"], "principes_concurrents": ["Montrer la fin dès le début"], "message": "Autopsie de test."}
    elif agent == "relanceur":
        r = {"titre": "Le secret que personne n'a vu pendant 800 ans", "angle": "révélation"}
    elif agent == "statisticien":
        r = {"constats": ["test"], "experiences": [{"id": "shorts_duree", "verdict": "attendre", "pourquoi": "test"}],
             "actions": [{"action": "test", "agent": "scenariste", "preuve": "test"}], "regles": [],
             "message": "Statistiques de test."}
    elif agent == "repondeur":
        coms = json.loads(user.split("COMMENTAIRES :", 1)[1].strip())
        r = {"reponses": [{"id": c["id"], "action": "ignorer" if "http" in c["texte"] else "repondre",
                           "texte": "" if "http" in c["texte"] else f"Dans mes archives, ce détail revient souvent ({k}).",
                           "raison": "test"} for k, c in enumerate(coms)]}
    elif agent == "diagnostic":
        return "OK"
    return json.dumps(r, ensure_ascii=False)


def fake_tendances() -> dict:
    return {"recherches_google_du_jour": ["Notre-Dame (50 000+ recherches)"], "titres_actualite": ["test"],
            "actualite_insolite_science_histoire": [], "ephemerides_3_jours": ["29/11 1163 : test"]}


def _couleurs(graine: str) -> tuple[str, str]:
    h = hashlib.md5(graine.encode()).hexdigest()
    return f"0x{h[:6]}", f"0x{h[6:12]}"


def fake_image(prompt: str, dest: Path, larg: int = 864, haut: int = 1536) -> Path:
    c0, c1 = _couleurs(prompt)
    out = dest.with_suffix(".jpg")
    cote = min(larg, haut) // 2
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
          f"gradients=s={larg}x{haut}:c0={c0}:c1={c1}:x0=0:y0=0:x1={larg}:y1={haut}:d=1",
          "-f", "lavfi", "-i", f"testsrc2=s={cote}x{cote}:d=1",
          "-filter_complex", f"[0:v][1:v]overlay={(larg - cote) // 2}:{(haut - cote) // 2},noise=alls=12:allf=t",
          "-frames:v", "1", str(out)])
    return out


def fake_candidats(requete: str, source: str, n: int, orientation: str = "landscape") -> list[dict]:
    out = []
    for i in range(n):
        genre = "image" if source == "archive" or i == 2 else "video"
        cid = hashlib.md5(f"{requete}|{source}|{i}".encode()).hexdigest()[:10]
        out.append({"id": f"mock-{cid}", "genre": genre, "apercu": "mock", "url": "mock", "duree": 12,
                    "credit": f"{requete} (archive test {cid}) — auteur (Public domain), Wikimedia Commons"
                    if source == "archive" else None, "graine": f"{requete}{i}", "orientation": orientation})
    return out


def fake_apercu(c: dict, dest: Path) -> Path:
    c0, c1 = _couleurs(c.get("graine", c["id"]))
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
          f"gradients=s=320x180:c0={c0}:c1={c1}:d=1", "-frames:v", "1", str(dest)])
    return dest


def fake_media(c: dict, dest: Path) -> Path:
    c0, c1 = _couleurs(c.get("graine", c["id"]))
    portrait = "portrait" in c.get("graine", "") or c.get("orientation") == "portrait"
    s = "540x960" if portrait else "960x540"
    if c["genre"] == "video":
        out = dest.with_suffix(".mp4")
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
              f"gradients=s={s}:c0={c0}:c1={c1}:speed=0.05:d=8:r=30", "-f", "lavfi", "-i", "testsrc2=s=240x240:d=8:r=30",
              "-filter_complex", "[0:v][1:v]overlay=x='mod(t*90,600)':y=150", "-c:v", "libx264", "-preset",
              "ultrafast", "-pix_fmt", "yuv420p", str(out)])
    else:
        out = dest.with_suffix(".jpg")
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"gradients=s=1400x1000:c0={c0}:c1={c1}:d=1",
              "-f", "lavfi", "-i", "testsrc=s=500x500:d=1", "-filter_complex", "[0:v][1:v]overlay=450:250",
              "-frames:v", "1", str(out)])
    return out


def fake_voice(phrases: list[str], dest: Path) -> Path:
    """Une « voix » de bips : un bip par mot, pauses entre phrases, pour tester calage et montage."""
    import numpy as np

    sr, morceaux, jetons = 24000, [], []
    for p in phrases:
        for w in [x for x in p.split() if re.search(r"\w", x)]:
            d = 0.07 * len(w) + 0.06
            t = np.arange(int(d * sr)) / sr
            morceaux.append(0.5 * np.sin(2 * np.pi * (180 + 12 * len(w)) * t) * np.hanning(len(t)) ** 0.3)
            morceaux.append(np.zeros(int(0.07 * sr)))
            jetons.append(w)
        morceaux.append(np.zeros(int(0.45 * sr)))
    x = (np.concatenate(morceaux) * 32767).astype(np.int16)
    with wave.open(str(dest), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(x.tobytes())
    (dest.parent / "mock_jetons.json").write_text(json.dumps(jetons, ensure_ascii=False), encoding="utf-8")
    return dest


def fake_transcription(audio: Path) -> list[dict]:
    """Retrouve les « mots » (bips) dans l'audio final comme le ferait Whisper."""
    jetons = json.loads((audio.parent / "mock_jetons.json").read_text(encoding="utf-8"))
    p = subprocess.run(["ffmpeg", "-i", str(audio), "-af", "silencedetect=noise=-32dB:d=0.035", "-f", "null", "-"],
                       capture_output=True, text=True)
    debuts = [0.0] + [float(x) for x in re.findall(r"silence_end: ([\d.]+)", p.stderr)]
    fins = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", p.stderr)]
    segs = [(a, b) for a, b in zip(debuts, fins + [9e9]) if b - a > 0.05]
    return [{"mot": j, "debut": a, "fin": min(b, a + 2)} for j, (a, b) in zip(jetons, segs)]


def fake_music(dest: Path) -> Path:
    h = int(hashlib.md5(dest.name.encode()).hexdigest()[:2], 16)
    f = 98 + h % 40
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
          f"aevalsrc='0.25*sin(2*PI*{f}*t)*(0.6+0.4*sin(2*PI*2*t))+0.15*sin(2*PI*{2 * f}*t)'"
          ":s=44100:d=200", "-ac", "2", str(dest)])
    return dest


def fake_analytics(metrics: str, dimensions: str | None) -> list[dict]:
    noms = metrics.split(",")
    base = {m: 120 for m in noms}
    if dimensions == "creatorContentType":
        return [{"creatorContentType": "SHORTS", **base}, {"creatorContentType": "VIDEO_ON_DEMAND", **base}]
    if dimensions == "elapsedVideoTimeRatio":  # courbe de rétention : décrochage net vers 40 %
        return [{"elapsedVideoTimeRatio": k / 100, "audienceWatchRatio": (0.75 if k < 40 else 0.45) - k * 0.002,
                 "relativeRetentionPerformance": 0.52} for k in range(1, 101)]
    if dimensions == "insightTrafficSourceDetail":
        return [{"insightTrafficSourceDetail": d, **base} for d in ("tunnel sous la manche", "dQw4w9WgXcQ", "/")]
    if dimensions == "subscribedStatus":
        return [{"subscribedStatus": "SUBSCRIBED", **base}, {"subscribedStatus": "UNSUBSCRIBED", **base}]
    if dimensions == "ageGroup,gender":
        return [{"ageGroup": "age25-34", "gender": "male", "viewerPercentage": 40.0},
                {"ageGroup": "age35-44", "gender": "female", "viewerPercentage": 25.0}]
    if dimensions == "country":
        return [{"country": "FR", **base}, {"country": "BE", **base}]
    if dimensions == "insightTrafficSourceType":
        return [{"insightTrafficSourceType": "SHORTS", **base}, {"insightTrafficSourceType": "RELATED_VIDEO", **base}]
    if dimensions == "video":
        return [{"video": "TEST_VIDEO_ID", **base}]
    if dimensions == "day":
        return [{"day": f"2026-11-{d:02d}", **{m: 120 - 8 * abs(d - 22) for m in noms}} for d in range(18, 30)]
    return [base]


def fake_videos(ids: list[str]) -> list[dict]:
    return [{"id": f"v{i}", "titre": f"Le mystère {i} enfin résolu", "chaine": f"Chaîne {i % 3}",
             "chaine_id": f"UC{i % 3}", "publie": "2026-11-20", "duree_s": 600 if i % 2 else 50,
             "vues": 100000 * (i + 1), "likes": 900, "commentaires": 80, "vues_par_jour": 10000 * (i + 1),
             "url": f"https://youtu.be/v{i}"} for i, _ in enumerate(ids)]


def faux_commentaires(chaine_id: str) -> list[dict]:
    """Fils de commentaires plausibles pour la simulation des réponses automatiques."""
    import datetime as dt

    def il_y_a(h: float) -> str:
        return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=h)).isoformat(timespec="seconds")

    def c(i, auteur, aid, texte, h, likes=0, vid="vid_test"):
        return {"id": i, "video_id": vid, "auteur": auteur, "auteur_id": aid, "texte": texte, "date": il_y_a(h),
                "likes": likes}

    moi = chaine_id
    return [
        {**c("c1", "@marie", "UC_marie", "Je savais pas que la traversée prenait autant de temps avant le tunnel !", 3, 2),
         "nb_reponses": 0, "reponses": []},
        {**c("c2", "@spam", "UC_spam", "Gagne 500 euros par jour ici http://arnaque.example", 5), "nb_reponses": 0,
         "reponses": []},
        {**c("c3", "@Faits Cachés", moi, "Et toi, tu aurais pris le ferry ou le tunnel ?", 6), "nb_reponses": 1,
         "reponses": [c("c3r1", "@paul", "UC_paul", "Le ferry, pour la vue sur les falaises !", 2, 1)]},
        {**c("c4", "@lea", "UC_lea", "Superbe vidéo", 30), "nb_reponses": 1,
         "reponses": [c("c4r1", "@Faits Cachés", moi, "Merci Léa, un autre dossier arrive bientôt.", 20)]},
        {**c("c5", "@vieux", "UC_vieux", "Commentaire trop ancien", 24 * 30), "nb_reponses": 0, "reponses": []},
    ]
