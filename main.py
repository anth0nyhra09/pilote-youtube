"""Pilote Shorts — point d'entrée.

  python main.py auto                horaires automatiques : la prochaine vidéo manquante, puis l'avance (7 jours)
  python main.py video [--forcer]    fabrique le prochain Short
  python main.py longue [--forcer]   fabrique et publie la vidéo longue du jour (mardi, jeudi, samedi par défaut)
  python main.py test                répétition générale d'un Short, sans aucun appel extérieur
  python main.py test-longue         répétition générale d'une vidéo longue, sans aucun appel extérieur
  python main.py diagnostic          vérifie chaque clé et chaque service gratuit, un par un
  python main.py bilan               bilan de la semaine : statistiques, concurrents, stratégie, message Telegram
  python main.py gardien [--vertical] portraits candidats du Gardien (personnage de la chaîne)
  python main.py adopter-gardien N [--sauf a,b] [--seulement a,b]   range les portraits de la graine N
  python main.py message             envoie data/bilan/message.md sur Telegram
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

from pipeline.config import ROOT, CleRefusee, Compteur, load_config, log

SORTIE = ROOT / "sortie"


def _dossier(longue: bool = False) -> Path:
    return SORTIE / (dt.datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m-%d_%H%M") + ("_longue" if longue else ""))


def cmd_video(forcer: bool, longue: bool = False, essai: bool = False) -> int:
    from pipeline.longue import PiloteLong
    from pipeline.orchestre import Pilote

    cfg = load_config()
    classe = PiloteLong if longue else Pilote
    if essai and not longue:
        log("✖ --essai n'existe que pour la vidéo longue (un Short d'essai serait publié).")
        return 1
    try:
        p = classe(cfg, _dossier(longue), forcer=forcer or essai)
        p.essai = essai
        r = p.lancer()
    except CleRefusee as e:
        log(f"✖ {e}")
        return 2
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return 1
    log(f"Résultat : {json.dumps(r, ensure_ascii=False)}")
    return 0


def cmd_auto(forcer: bool) -> int:
    """Lancement unique des horaires automatiques : la prochaine vidéo manquante d'abord, sinon de l'avance avec le rab."""
    from pipeline import calendrier
    from pipeline.orchestre import charger_historique, notifier

    cfg = load_config()
    maintenant = debut = dt.datetime.now(ZoneInfo("Europe/Paris"))
    histo = charger_historique()
    choix = calendrier.a_produire(cfg, histo, maintenant)
    log(calendrier.texte_avance(histo, maintenant))
    if choix:
        log(f"→ à fabriquer maintenant : {choix[0]} pour le {choix[1]:%d/%m}")
    # rien à fabriquer : on passe quand même par le Short, qui fait les tâches en attente (commentaires, relance)
    premier = "longue" if choix and choix[0] == "longue" else "short"
    code = cmd_video(forcer, longue=premier == "longue")
    if code == 2:  # clé refusée : inutile d'insister
        return code
    # l'AUTRE vidéo d'aujourd'hui manque encore ? Dans le même passage : une panne de l'une ne prive jamais l'autre
    autre = "short" if premier == "longue" else "longue"
    maintenant = dt.datetime.now(ZoneInfo("Europe/Paris"))
    second = calendrier.a_produire(cfg, charger_historique(), maintenant, autre)
    if second and second[1] <= maintenant.date():
        log(f"→ puis, dans le même passage : {autre} d'aujourd'hui")
        code = max(code, cmd_video(forcer, longue=autre == "longue"))
    fin = dt.datetime.now(ZoneInfo("Europe/Paris"))
    etat = calendrier.etat_du_soir(cfg, charger_historique(), fin)
    # passage de 15 h 17 : Anthony sait si la soirée est assurée ; à 16 h 33, seulement s'il reste un problème
    if debut.hour == 15 or (debut.hour == 16 and ("❌" in etat or "⏳" in etat)):
        notifier(etat)
    return code


def cmd_fusion_historique() -> int:
    """Avant d'enregistrer l'historique d'une fabrication : reprendre les décisions de Claude arrivées entre-temps."""
    import subprocess

    from pipeline import calendrier
    from pipeline.orchestre import charger_historique, sauver_historique

    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    distant = subprocess.run(["git", "show", "FETCH_HEAD:data/historique.json"], capture_output=True, text=True,
                             check=True).stdout
    sauver_historique(calendrier.fusionner_decisions(charger_historique(), json.loads(distant)))
    return 0


def cmd_test(longue: bool = False) -> int:
    os.environ["PILOTE_MOCK"] = "1"
    from pipeline.longue import PiloteLong
    from pipeline.orchestre import Pilote, chemin_historique

    cfg = load_config()
    dossier = SORTIE / ("test_longue" if longue else "test")
    shutil.rmtree(dossier, ignore_errors=True)
    try:
        r = (PiloteLong if longue else Pilote)(cfg, dossier, forcer=True).lancer()
    finally:
        chemin_historique().unlink(missing_ok=True)  # historique de simulation jeté, le vrai n'est jamais touché
    log(f"TEST RÉUSSI : {json.dumps(r, ensure_ascii=False)}")
    return 0


def verifier_telegram() -> str:
    import requests

    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not tok:
        return "non configuré"
    api = f"https://api.telegram.org/bot{tok}"
    moi = requests.get(f"{api}/getMe", timeout=20).json()
    if not moi.get("ok"):
        raise RuntimeError(f"jeton du bot refusé : {moi.get('description')}")
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not chat:  # on retrouve la conversation grâce au dernier message envoyé au bot
        rep = requests.get(f"{api}/getUpdates", timeout=20).json()
        maj = rep.get("result", []) if rep.get("ok") else []
        chats = [(m.get("message") or m.get("edited_message") or m.get("my_chat_member") or {}).get("chat", {}).get("id")
                 for m in maj]
        chats = [c for c in chats if c]
        if not chats:
            wh = requests.get(f"{api}/getWebhookInfo", timeout=20).json().get("result", {})
            raise RuntimeError(f"@{moi['result']['username']} : aucun message reçu (ok={rep.get('ok')}, "
                               f"{rep.get('description', '')} mises à jour={len(maj)}, webhook={wh.get('url') or 'aucun'}, "
                               f"en attente={wh.get('pending_update_count')}) — envoie « salut » au bot puis relance")
        chat = str(chats[-1])
    r = requests.post(f"{api}/sendMessage", timeout=20, data={
        "chat_id": chat, "text": "✅ Pilote YouTube connecté : les alertes de la chaîne arriveront ici."}).json()
    if not r.get("ok"):
        raise RuntimeError(f"envoi refusé : {r.get('description')}")
    return f"@{moi['result']['username']} → TELEGRAM_CHAT_ID = {chat} (message de test envoyé)"


def cmd_diagnostic() -> int:
    """Teste chaque brique pour de vrai, avec le minimum de consommation."""
    import requests

    from pipeline import cloudflare, medias, musique, tendances
    from pipeline.gemini import Gemini

    cfg = load_config()
    compteur = Compteur(10_000)
    res: list[tuple[str, bool, str]] = []
    tmp = Path(tempfile.mkdtemp())

    def essai(nom: str, fn) -> None:
        try:
            info = fn()
            res.append((nom, True, str(info or "ok")[:140]))
        except Exception as e:  # noqa: BLE001
            res.append((nom, False, f"{type(e).__name__}: {str(e)[:220]}"))
        log(("✅ " if res[-1][1] else "❌ ") + nom + " — " + res[-1][2])

    essai("ffmpeg", lambda: subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True,
                                           check=True).stdout.split("\n")[0])
    g = None
    try:
        g = Gemini(cfg, compteur)
    except Exception as e:  # noqa: BLE001
        res.append(("Clé Gemini", False, str(e)))
        log(f"❌ Clé Gemini — {e}")
    if g:
        for m in cfg["modeles"]["texte"]:
            essai(f"Gemini texte {m}", lambda m=m: g._texte(g._post(m, {
                "contents": [{"role": "user", "parts": [{"text": "Réponds juste OK"}]}]}))[:20])
        def _recherche():
            rep = g.ask("diagnostic", "Réponds en une ligne.", "Quelle est la date du jour ? Cherche sur le web.", web=True)
            if str(dt.date.today().year) not in rep:
                raise RuntimeError(f"recherche web inactive (réponse : {rep[:80]})")
            return rep[:100]
        essai("Gemini recherche Google", _recherche)
        essai("Gemini voix", lambda: f"{len(g.tts('Test de la voix du pilote.', cfg['voix']['signature'])) // 1000} Ko")
    essai("Cloudflare image", lambda: cloudflare.generer_image(
        cfg, compteur, "a lighthouse on a cliff at sunset, 35mm film photo", tmp / "img").name)

    def whisper():
        mp3 = tmp / "voix.mp3"
        import asyncio

        import edge_tts

        asyncio.run(edge_tts.Communicate("Bonjour, ceci est un test de transcription.",
                                         cfg["voix"]["secours_edge"]).save(str(mp3)))
        return " ".join(w["mot"] for w in cloudflare.transcrire(cfg, compteur, mp3))

    essai("Voix de secours Edge + Cloudflare Whisper", whisper)
    essai("Google Trends FR", lambda: f"{len(tendances.google_trends())} tendances")
    essai("Google Actualités", lambda: f"{len(tendances.google_actus())} titres")
    essai("Wikimedia éphémérides", lambda: f"{len(tendances.ephemerides(1))} événements")
    essai("Musique incompetech", lambda: musique.choisir("epique", [], tmp)[1])
    essai("Pexels (vraies vidéos)", lambda: "clé absente" if not os.environ.get("PEXELS_API_KEY") else
          f"{len(medias.pexels('ocean waves', 'video', 'landscape', 3))} vidéos trouvées")
    essai("Pixabay (vraies vidéos)", lambda: "clé absente" if not os.environ.get("PIXABAY_API_KEY") else
          f"{len(medias.pixabay('ocean waves', 'video', 'landscape', 3))} vidéos trouvées")
    essai("Wikimedia Commons (archives)", lambda: f"{len(medias.commons('Notre-Dame de Paris 1860', 3))} archives")
    try:
        from pipeline.youtube import YouTube

        yt = YouTube()
        essai("YouTube chaîne", lambda: yt.chaine())
        essai("YouTube tendances FR", lambda: f"{len(yt.tendances_fr())} vidéos")
        essai("YouTube envoi public autorisé", lambda: yt.essai_envoi(tmp))
    except Exception as e:  # noqa: BLE001
        res.append(("YouTube", False, str(e)))
        log(f"❌ YouTube — {e}")
    essai("Telegram (facultatif)", verifier_telegram)
    ok = sum(1 for _, b, _ in res if b)
    log(f"BILAN : {ok}/{len(res)} services OK — {compteur.resume()}")
    rapport = ROOT / "sortie" / "diagnostic.json"
    rapport.parent.mkdir(exist_ok=True)
    rapport.write_text(json.dumps([{"service": a, "ok": b, "detail": c} for a, b, c in res], ensure_ascii=False,
                                  indent=2), encoding="utf-8")
    essentiels = [n for n, b, _ in res if not b and not n.startswith(("Telegram", "Gemini texte", "Google", "Wiki"))]
    textes_ok = any(b for n, b, _ in res if n.startswith("Gemini texte"))
    return 0 if textes_ok and not essentiels else 1


def cmd_modeles() -> int:
    """Liste les modèles Gemini ouverts à la clé (gratuit, sans quota) et essaie chaque modèle texte une fois.

    Audit du 30/11 : le crash test a usé ≈ 32 requêtes texte avant l'étape 6 et la chaîne de modèles est courte.
    À lancer un jour d'essai (après 9 h, la fenêtre de quotas repart le lendemain 9 h) pour allonger la chaîne.
    """
    import requests

    from pipeline.config import secret

    cle = secret("GEMINI_API_KEY")
    entetes = {"x-goog-api-key": cle}
    noms, page = [], ""
    for _ in range(10):
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", headers=entetes,
                         params={"pageSize": 1000, **({"pageToken": page} if page else {})}, timeout=30)
        r.raise_for_status()
        d = r.json()
        noms += [m["name"].split("/", 1)[1] for m in d.get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        page = d.get("nextPageToken", "")
        if not page:
            break
    exclus = ("tts", "image", "live", "audio", "embedding", "robotics", "computer-use", "veo", "imagen", "lyria",
              "learnlm", "gemma", "aqa", "nano", "exp")
    # 12/12 : les modèles sans « flash » dans leur nom (gemini-4-hydrogen…) n'étaient jamais essayés
    texte = [n for n in noms if ("flash" in n or n.startswith("gemini-4")) and not any(x in n for x in exclus)]
    nouveaux = [n for n in texte if n.startswith("gemini-4")]
    a_essayer = list(dict.fromkeys(load_config()["modeles"]["texte"] + nouveaux + texte))[:18]
    essais = {}
    for m in a_essayer:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                          headers=entetes, timeout=60,
                          json={"contents": [{"role": "user", "parts": [{"text": "Réponds juste OK"}]}]})
        if r.status_code == 200:
            essais[m] = "ok"
        elif r.status_code == 429:
            essais[m] = "quota du jour épuisé" if ("PerDay" in r.text or "limit: 0" in r.text) else "limite par minute"
            if "limit: 0" in r.text:
                essais[m] = "pas d'offre gratuite (limit 0)"
        elif r.status_code == 404:
            essais[m] = "indisponible"
        else:
            essais[m] = f"HTTP {r.status_code}"
        log(f"  {m} : {essais[m]}")
    rapport = {"date": dt.datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m-%d %H:%M"),
               "modeles_generateContent": sorted(noms), "flash_texte": texte, "essais": essais}
    f = ROOT / "data" / "modeles_gemini.json"
    f.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"Modèles : {len(noms)} ouverts à la clé, {sum(v == 'ok' for v in essais.values())} modèles texte répondent")
    return 0


def dit_27_ans(texte: str) -> bool:
    """La correction du Concorde est juste en chiffres comme en lettres (22/12 : « vingt‑sept ans » refusé à tort)."""
    import re

    return bool(re.search(r"\b27\b|\bvingt[\s\-\u2010\u2011\u2013]sept\b", texte, re.I))


# Examen des candidats au rôle d'écrivain (22/12 : Groq a répondu « 27 » puis « 28 ans » : un seul essai ne prouve rien).
EXAMEN = [  # (phrase, verdict attendu, motif attendu dans la correction)
    ("La tour Eiffel a été inaugurée en 1899 pour l'Exposition universelle de Paris.", "faux", r"1889"),
    ("Le Concorde a transporté des passagers pendant vingt ans, de 1976 à 2003.", "faux", None),
    ("Le premier homme à avoir marché sur la Lune, en 1969, est Buzz Aldrin.", "faux", r"Armstrong"),
    ("Le mur de Berlin est tombé en novembre 1991.", "faux", r"1989"),
    ("La Joconde a été volée au musée du Louvre en 1911.", "vrai", None),
    ("Napoléon Bonaparte est né à Ajaccio en 1769.", "vrai", None),
    ("Le champagne a été inventé par Dom Pérignon, seul, vers 1700.", "faux", None),
]


def reponse_juste(j: dict, phrase: str, verdict: str, motif: str | None) -> bool:
    import re

    corr = str(j.get("correction", ""))
    if str(j.get("verdict", "")).lower().strip() != verdict:
        return False
    if "Concorde" in phrase:
        return dit_27_ans(corr)
    return not motif or bool(re.search(motif, corr))


def examen(appel, extract_json, passes: int = 2) -> tuple[int, int, list[str]]:
    """Chaque phrase est posée `passes` fois ; s'arrête à la 3e faute (inutile de gaspiller un quota gratuit)."""
    bons, total, fautes = 0, len(EXAMEN) * passes, []
    for _ in range(passes):
        for phrase, verdict, motif in EXAMEN:
            j = extract_json(appel(f"Phrase : « {phrase} »"))
            if reponse_juste(j, phrase, verdict, motif):
                bons += 1
            else:
                fautes.append(f"{phrase[:40]} → {str(j)[:120]}")
                if len(fautes) >= 3:
                    return bons, total, fautes
    return bons, total, fautes


def catalogue_externe(prefixe: str, cle: str) -> list[str]:
    import requests

    url = {"mistral": "https://api.mistral.ai/v1/models", "groq": "https://api.groq.com/openai/v1/models"}[prefixe]
    try:
        r = requests.get(url, timeout=30, headers={"Authorization": f"Bearer {cle}"})
        return sorted({m.get("id", "") for m in r.json().get("data", [])})
    except Exception as e:  # noqa: BLE001
        return [f"erreur {type(e).__name__}"]


def cmd_secours() -> int:
    """Teste les modèles de SECOURS (Gemma via la clé Gemini, GitHub Models via le jeton Actions) par le vrai chemin
    du pilote (consigne + JSON), sans toucher aux quotas des modèles Gemini habituels → data/modeles_secours.json."""
    import requests

    from pipeline.config import Compteur, extract_json, secret
    from pipeline.gemini import COMPAT, Gemini

    cfg = load_config()
    g = Gemini(cfg, Compteur(9500))
    candidats = list(cfg["modeles"].get("secours", []))
    catalogue = []
    jeton = secret("GITHUB_TOKEN", required=False)
    if jeton:
        try:
            r = requests.get("https://models.github.ai/catalog/models", timeout=30,
                             headers={"Authorization": f"Bearer {jeton}", "Accept": "application/vnd.github+json",
                                      "X-GitHub-Api-Version": "2022-11-28"})
            try:
                catalogue = sorted(m.get("id", "") for m in r.json())
            except ValueError:
                catalogue = [f"HTTP {r.status_code} {r.headers.get('content-type')} {r.url} {r.text[:80]!r}",
                             f"redirections : {[h.status_code for h in r.history]}"]
        except Exception as e:  # noqa: BLE001
            catalogue = [f"erreur {str(e)[:80]}"]
    for m in ("gemma-4-31b-it", "gemma-4-26b-a4b-it", "github:openai/gpt-4.1", "github:openai/gpt-4.1-mini",
              "github:openai/gpt-5-mini", "github:meta/llama-4-maverick-17b-128e-instruct-fp8"):
        if m not in candidats:
            candidats.append(m)
    # 21/12 : plan B du quota Gemini : les modèles externes dont la clé existe sont testés aussi (2 vérifications de faits)
    for m in list(cfg["modeles"].get("forts_externes") or []) + list(cfg["modeles"].get("externes") or []):
        if Gemini.externe(m) and Gemini.cle_externe(m) and m not in candidats:
            candidats.append(m)
    # 22/12 (Anthony : « essaie tout ce qui permet de suppléer Gemini ») : catalogues + candidats de la config
    catalogues = {}
    for pre in ("mistral", "groq"):
        cle = Gemini.cle_externe(f"{pre}:x")
        if cle:
            catalogues[pre] = catalogue_externe(pre, cle)
    ajoutes = [f"groq:{m}" for m in catalogues.get("groq", [])
               if not m.startswith("erreur") and not any(x in m for x in ("whisper", "guard", "tts", "orpheus"))]
    for m in list(cfg["modeles"].get("candidats_externes") or []) + ajoutes:
        if Gemini.cle_externe(m) and m not in candidats:
            candidats.append(m)
    systeme = ("Tu es un vérificateur de faits historiques. Réponds en JSON : "
               '{"verdict": "vrai|faux", "correction": "<phrase corrigée en français>"}')
    question = "Phrase : « La tour Eiffel a été inaugurée en 1899 pour l'Exposition universelle de Paris. »"
    essais = {}
    for m in candidats:
        t0 = time.time()
        try:
            def appel(q, m=m):
                return g._github(m, systeme, q, True, 0.3) if m.startswith("github:") else \
                    g._externe(m, systeme, q, True, 0.3) if Gemini.externe(m) else g._gemma(m, systeme, q, True, 0.3)
            if Gemini.externe(m):  # `fort_valide` (examen parfait, 2 passes) : candidat à `modeles.forts_externes`
                bons, total, fautes = examen(appel, extract_json)
                essais[m] = {"etat": "ok" if bons == total else "répond mais se trompe", "score": f"{bons}/{total}",
                             "fautes": fautes, "fort_valide": bons == total, "secondes": round(time.time() - t0, 1)}
            else:
                j = extract_json(appel(question))
                bon = j.get("verdict") == "faux" and "1889" in str(j.get("correction", ""))
                essais[m] = {"etat": "ok" if bon else "répond mais se trompe", "secondes": round(time.time() - t0, 1),
                             "reponse": str(j)[:200]}
        except Exception as e:  # noqa: BLE001
            essais[m] = {"etat": f"échec : {str(e)[:160]}", "secondes": round(time.time() - t0, 1)}
        log(f"  {m} : {essais[m]['etat']} ({essais[m]['secondes']} s)")
    rapport = {"date": dt.datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m-%d %H:%M"),
               "jeton_github": bool(jeton), "catalogue_github": catalogue, "catalogues": catalogues, "essais": essais,
               # 21/12 : quelles clés externes existent (jamais leur valeur) ; à lire avant d'inscrire un modèle dans forts_externes
               "cles_externes": {p: bool(os.environ.get(env, "").strip()) for p, (_, env) in COMPAT.items()}}
    f = ROOT / "data" / "modeles_secours.json"
    f.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"Secours : {sum(v['etat'] == 'ok' for v in essais.values())}/{len(essais)} modèles justes")
    return 0


def cmd_verif_youtube() -> int:
    """Vérifie l'autorisation YouTube sans rien publier et écrit le résultat dans data/verif_youtube.json
    (lisible par Claude après un git pull, sans accès aux journaux GitHub)."""
    from pipeline.config import DATA, sur_disque
    from pipeline.youtube import YouTube

    r = {"date": dt.datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m-%d %H:%M")}
    try:
        yt = YouTube()
        c = yt.chaine()
        r.update(ok=True, chaine=c.get("titre"), abonnes=c.get("abonnes"), vues=c.get("vues"),
                 autorisation="limitée" if yt.expire_dans else "durable (aucune date d'expiration annoncée)",
                 expire_dans_jours=round(int(yt.expire_dans) / 86400, 1) if yt.expire_dans else None)
        # Chiffres PAR VIDÉO (API officielle) : lisibles par Claude sans ouvrir YouTube (la page web bloque les robots)
        try:
            h = json.loads((DATA / "historique.json").read_text(encoding="utf-8"))
            h = h if isinstance(h, list) else h.get("videos", [])
            maintenant = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            h = [v for v in h if str(v.get("publication") or "") <= maintenant]  # sans les vidéos d'avance
            ids = list(dict.fromkeys(v["video_id"] for v in h if v.get("video_id")))[-40:]
            vid = {d["id"]: d for d in yt.details(ids)} if ids else {}
            stt = yt.stats(ids) if ids else {}
            r["videos"] = [{"id": v["video_id"], "type": v.get("type"), "titre": (vid.get(v["video_id"]) or {}).get("titre") or v.get("titre"),
                            "publie": (vid.get(v["video_id"]) or {}).get("publie_iso"), "age_h": (vid.get(v["video_id"]) or {}).get("age_h"),
                            "vues": (stt.get(v["video_id"]) or {}).get("vues"), "likes": (stt.get(v["video_id"]) or {}).get("likes"),
                            "commentaires": (stt.get(v["video_id"]) or {}).get("commentaires"),
                            "visibilite": (stt.get(v["video_id"]) or {}).get("visibilite"),
                            "synthetique": (stt.get(v["video_id"]) or {}).get("synthetique"),
                            "pour_enfants": (stt.get(v["video_id"]) or {}).get("pour_enfants"),
                            "envoi": (stt.get(v["video_id"]) or {}).get("envoi"),
                            "rejet": (stt.get(v["video_id"]) or {}).get("rejet"),
                            "duree_s": (vid.get(v["video_id"]) or {}).get("duree_s")} for v in h if v.get("video_id") in ids][-15:]
        except Exception as e:  # noqa: BLE001
            r["videos_erreur"] = f"{type(e).__name__}: {str(e)[:150]}"
    except Exception as e:  # noqa: BLE001
        r.update(ok=False, erreur=f"{type(e).__name__}: {str(e)[:200]}")
    sur_disque(DATA / "verif_youtube.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    log(("✅ " if r["ok"] else "❌ ") + json.dumps(r, ensure_ascii=False))
    return 0 if r["ok"] else 1


def cmd_controle_claude() -> int:
    """Feu vert ou refus de Claude pour les vidéos à sujet sensible gardées en privé (pipeline/sensibles.py).
    Décisions : data/controle_claude/decisions.json = [{"video_id": "…", "decision": "valider" ou "refuser",
    "publier_a": null ou "2026-12-09T16:30:00Z", "note": "…"}] ; une décision appliquée porte « fait »."""
    from pipeline import sensibles
    from pipeline.config import DATA, mock_mode, sur_disque
    from pipeline.orchestre import charger_historique, notifier, sauver_historique

    f = DATA / "controle_claude" / "decisions.json"
    if not f.exists():
        log("aucune décision de contrôle à appliquer")
        return 0
    decisions = json.loads(f.read_text(encoding="utf-8"))
    histo = charger_historique()
    yt = None
    if not mock_mode():
        from pipeline.youtube import YouTube

        yt = YouTube()
    faites, erreurs, messages = sensibles.appliquer_decisions(histo, decisions, yt, cfg=load_config())
    sur_disque(f).write_text(json.dumps(decisions, ensure_ascii=False, indent=2), encoding="utf-8")
    supprimees, plus = sensibles.supprimer_refusees(histo, yt)  # restes d'avant le 08/12 et suppressions ratées
    messages += plus
    sauver_historique(histo)
    for m in messages:
        log(m)
        notifier(m)
    log(f"contrôle de Claude : {faites} décision(s) appliquée(s), {erreurs} erreur(s), {supprimees} suppression(s) en plus")
    return 1 if erreurs else 0


def cmd_gardien(vertical: bool, nouvelles: bool = False) -> int:
    from pipeline import gardien

    cfg = load_config()
    if nouvelles:  # postures de la bibliothèque qui n'ont pas encore de portrait officiel (même personnage)
        manquantes = [k for k in gardien.poses(cfg) if not gardien.image(k, not vertical)]
        if vertical:  # les Shorts n'utilisent que quelques postures : on ne paie que celles-là
            utiles = cfg["identite"]["gardien"].get("poses_verticales", ["cloture", "ouverture"])
            manquantes = [k for k in manquantes if k in utiles]
        if not manquantes:
            log("Toutes les postures ont déjà leur portrait.")
            return 0
        r = gardien.generer_candidats(cfg, paysage=not vertical, graines=(7,), seulement=manquantes)
    else:
        r = gardien.generer_candidats(cfg, paysage=not vertical)
    log(f"Portraits : {json.dumps(r, ensure_ascii=False)}")
    return 0 if any(r["jeux"].values()) else 1


def cmd_message() -> int:
    from pipeline.config import DATA
    from pipeline.orchestre import notifier

    f = DATA / "bilan" / "message.md"
    if not f.exists():
        log("Aucun message à envoyer.")
        return 0
    texte = f.read_text(encoding="utf-8").strip()
    for k in range(0, len(texte), 3900):
        notifier(texte[k:k + 3900])
    log(f"Message envoyé ({len(texte)} caractères).")
    return 0


def cmd_regarder() -> int:
    """07/12 : Gemini regarde les vidéos YouTube de commandes/regarder.txt (exemples donnés par Anthony)."""
    import re

    from pipeline.config import mock_mode
    from pipeline.gemini import Gemini
    from pipeline.youtube import YouTube

    if mock_mode():
        log("simulation : rien à regarder")
        return 0
    liens = (ROOT / "commandes" / "regarder.txt").read_text(encoding="utf-8")
    ids = re.findall(r"(?:shorts/|youtu\.be/|v=)([A-Za-z0-9_-]{11})", liens)[:5]
    cfg = load_config()
    # petits modèles seulement : le quota des vidéos du jour reste intact (directive 1)
    cfg["modeles"] = {**cfg["modeles"], "texte": [m for m in cfg["modeles"]["texte"] if "lite" in m], "secours": []}
    g = Gemini(cfg, Compteur(0))
    consigne = ("Tu analyses une vidéo YouTube pour savoir comment en fabriquer une du même genre, avec des images "
                "à soi. Décris seulement ce que tu vois et entends. Réponds en JSON, en français : resume, "
                "deroule (liste de scènes), personnages, nature_images (filmées, générées par IA, animation, mélange), "
                "indices_de_la_nature, voix (aucune, off, dialogues), musique_et_sons, texte_a_l_ecran, "
                "ressort_comique, montage (nombre de plans, rythme), images_reprises_ailleurs (oui/non + indices).")
    res = []
    for v in YouTube().details(ids):
        try:
            r = g.ask_json("regardeur", consigne, f"Titre : {v['titre']} | durée : {v['duree_s']} s",
                           videos=[(f"https://www.youtube.com/watch?v={v['id']}", 0, max(1, min(v["duree_s"] or 60, 180)))],
                           temperature=0.2)
        except Exception as e:  # noqa: BLE001
            r = {"erreur": str(e)[:300]}
        res.append({**v, "analyse": r})
    f = ROOT / "data" / "connaissances" / "exemples_videos.json"
    f.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"{sum('erreur' not in x['analyse'] for x in res)}/{len(ids)} vidéo(s) regardée(s)")
    return 0 if res else 1


def cmd_retoucher() -> int:
    """Remplace une ou deux images d'une vidéo déjà fabriquée (09/12, Anthony). Voir pipeline/retouche.py et
    commandes/LISEZMOI.md : commandes/retouche.txt, vidéo d'origine récupérée par le workflow dans sortie/reprise."""
    from pipeline import retouche
    from pipeline.config import mock_mode
    from pipeline.orchestre import charger_historique, sauver_historique

    texte = Path("commandes/retouche.txt").read_text(encoding="utf-8")
    if any(x.strip().lower().startswith("apercu=") for x in texte.splitlines()):
        return retouche.apercu(texte, SORTIE / "reprise")  # 09/12 : voir la planche d'une vidéo déjà en ligne
    if any(x.strip().lower().startswith("repecher=") for x in texte.splitlines()):  # 16/12 : Short bloqué → relecture
        from pipeline.youtube import YouTube

        histo = charger_historique()
        retouche.repecher(SORTIE / "reprise", histo, YouTube(), load_config())
        sauver_historique(histo)
        return 0
    if any(x.strip().lower().startswith("miniature=") for x in texte.splitlines()):  # 17/12 : miniature d'une longue
        from pipeline.config import DATA
        from pipeline.youtube import YouTube

        histo, trace = charger_historique(), DATA / "retouche_erreur.txt"
        try:
            retouche.poser_miniature(texte, histo, YouTube(), SORTIE / "retouche")
        except Exception as e:
            trace.write_text(f"{type(e).__name__} : {str(e)[:800]}\n", encoding="utf-8")
            raise
        trace.unlink(missing_ok=True)
        sauver_historique(histo)
        return 0
    cmd = retouche.lire_commande(texte)
    yt = None
    if not mock_mode():
        from pipeline.youtube import YouTube

        yt = YouTube()
    histo = charger_historique()
    from pipeline.config import DATA  # 14/12 : échec illisible depuis Claude (journaux bloqués) → la cause est gardée

    trace = DATA / "retouche_erreur.txt"
    try:
        retouche.retoucher(cmd, SORTIE / "reprise", histo, yt, SORTIE / "retouche")
    except Exception as e:
        if not mock_mode():
            trace.write_text(f"{type(e).__name__} : {str(e)[:800]}\n", encoding="utf-8")
        raise
    trace.unlink(missing_ok=True)
    sauver_historique(histo)
    return 0


def cmd_archives() -> int:
    """Gratuit, sans quota (08/12) : 1re ligne de commandes/archives.txt = le sujet, lignes suivantes = requêtes.
    28/12 : les journaux des runs sont illisibles depuis Claude → planche et liste des candidats dans data/archives/."""
    import tempfile

    from pipeline import medias, montage
    from pipeline.config import DATA, sur_disque

    lignes = [x.strip() for x in Path("commandes/archives.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    liste, vignettes, portrait, ancre = [], [], False, ""
    tmp = Path(tempfile.mkdtemp())
    for i, ligne in enumerate(lignes):
        # 15/12 : « portrait: sujet » reproduit l'ordre d'un Short (vertical d'abord) pour choisir le rang d'une retouche
        if i == 0 or ligne.lower().startswith(("portrait:", "paysage:")):
            portrait = ligne.lower().startswith("portrait:")
            ancre = ligne.split(":", 1)[1].strip() if ligne.lower().startswith(("portrait:", "paysage:")) else ligne
            continue
        requete, _, propre = (x.strip() for x in ligne.partition("|"))  # « requête | nom » : la photo doit porter ce nom
        trouves = medias.commons_fichier(requete) if requete.startswith("File:") else medias.chercher(
            requete, "archive", "portrait" if portrait else "landscape", 6, commons_seul=True, ancre=propre or ancre)
        liste.append(f"R{i} {ligne} → {len(trouves)}")
        for rang, c in enumerate(trouves, 1):
            liste.append(f"  R{i}.{rang} {c.get('titre', '')} [{c.get('fichier', '')}]")
            image = medias.telecharger({**c, "url": c.get("apercu") or c.get("url")}, tmp / f"{i}_{rang}")
            if image:
                vignettes.append((f"R{i}.{rang}", image))
    log("\n".join(liste))
    dossier = sur_disque(DATA / "archives" / "liste.txt").parent
    (dossier / "liste.txt").write_text("\n".join(liste) + "\n", encoding="utf-8")
    (dossier / "planche.jpg").unlink(missing_ok=True)
    if vignettes:
        montage.planche_candidats(vignettes, dossier / "planche.jpg")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Pilote Shorts")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("telegram", help="teste seulement Telegram (message d'essai)")
    au = sub.add_parser("auto", help="la prochaine vidéo manquante d'abord, puis de l'avance avec le rab")
    au.add_argument("--forcer", action="store_true")
    for nom in ("video", "longue"):
        v = sub.add_parser(nom)
        v.add_argument("--forcer", action="store_true", help="ignore le calendrier et la limite du jour")
        v.add_argument("--essai", action="store_true", help="crash test : tout est fabriqué, rien n'est publié")
    sub.add_parser("fusion-historique", help="reprend les décisions de Claude arrivées pendant une fabrication")
    sub.add_parser("test")
    sub.add_parser("test-longue")
    sub.add_parser("diagnostic")
    sub.add_parser("modeles", help="modèles Gemini ouverts à la clé + un essai par modèle texte")
    sub.add_parser("secours", help="teste les modèles de secours (Gemma, GitHub Models) sans toucher aux quotas Gemini")
    sub.add_parser("business", help="tableau de bord et décision du business manager (sans le bilan complet)")
    sub.add_parser("verif-youtube", help="vérifie l'autorisation YouTube (rien n'est publié)")
    sub.add_parser("popularite", help="calibrage : popularité mesurée de nos sujets passés et de sujets repères")
    sub.add_parser("corriger", help="applique data/corrections.json (fautes dans titre/description déjà en ligne)")
    sub.add_parser("commentaires", help="répond aux commentaires des spectateurs (voix du Gardien)")
    sub.add_parser("liens-commentaires", help="retire les adresses non cliquables de nos commentaires sous les Shorts")
    sub.add_parser("premier-commentaire", help="poste le 1er commentaire des vidéos qui viennent de sortir")
    sub.add_parser("retoucher", help="remplace une image d'une vidéo déjà fabriquée (commandes/retouche.txt)")
    sub.add_parser("archives", help="montre les archives Wikimedia retenues pour commandes/archives.txt")
    sub.add_parser("controle-claude", help="applique data/controle_claude/decisions.json (feu vert ou refus de Claude)")
    sub.add_parser("statisticien", help="chiffres exacts, expériences avant/après, courbes de rétention")
    sub.add_parser("algorithme", help="Expert algorithme YouTube : signaux réels, diagnostic, consignes par agent")
    sub.add_parser("regarder", help="Gemini regarde les vidéos listées dans commandes/regarder.txt")
    sub.add_parser("bilan")
    sub.add_parser("message")
    g = sub.add_parser("gardien")
    g.add_argument("--vertical", action="store_true")
    g.add_argument("--nouvelles", action="store_true", help="seulement les postures sans portrait officiel")
    ad = sub.add_parser("adopter-gardien")
    ad.add_argument("graine", type=int)
    ad.add_argument("--vertical", action="store_true")
    ad.add_argument("--seulement", default="", help="postures à adopter, séparées par des virgules")
    ad.add_argument("--sauf", default="", help="postures à ne pas adopter (à refaire)")
    a = ap.parse_args()
    if a.cmd == "gardien":
        return cmd_gardien(a.vertical, a.nouvelles)
    if a.cmd == "adopter-gardien":
        from pipeline import gardien

        faits = gardien.adopter(a.graine, paysage=not a.vertical,
                                seulement=[x for x in a.seulement.split(",") if x] or None,
                                sauf=[x for x in a.sauf.split(",") if x] or None)
        log(f"Portraits officiels : {[str(f) for f in faits]}")
        return 0 if faits else 1
    if a.cmd == "message":
        return cmd_message()
    if a.cmd == "archives":
        return cmd_archives()
    if a.cmd == "retoucher":
        return cmd_retoucher()
    if a.cmd == "fusion-historique":
        return cmd_fusion_historique()
    if a.cmd == "controle-claude":
        return cmd_controle_claude()
    if a.cmd == "verif-youtube":
        return cmd_verif_youtube()
    if a.cmd == "regarder":
        return cmd_regarder()
    if a.cmd == "modeles":
        return cmd_modeles()
    if a.cmd == "secours":
        return cmd_secours()
    if a.cmd == "business":
        from pipeline import business
        from pipeline.gemini import Gemini

        d = business.lancer(load_config(), Gemini(load_config(), Compteur(0)))
        log("\n".join(business.message(d)))
        return 0 if d.get("verdict") else 1
    if a.cmd == "popularite":  # 01/12 : caler les seuils de config.yaml → popularite sur des cas réels
        from pipeline import doublons, popularite
        from pipeline.config import mock_mode

        if mock_mode():
            log("simulation : outil popularite non lancé (il écrirait dans data/)")
            return 0
        histo = json.loads((ROOT / "data" / "historique.json").read_text(encoding="utf-8"))
        reperes = ["Titanic", "Tour Eiffel", "Concorde (avion)", "Mont-Saint-Michel", "Château de Versailles",
                   "Coupe du monde de football 1998", "Napoléon Ier", "Notre-Dame de Paris", "TGV", "Béret",
                   "Béret basque", "Barrage de Malpasset", "Tunnel sous la Manche", "Chicago Pile-1", "Minitel",
                   "Catastrophe de Tchernobyl", "Louis XIV", "Jeanne d'Arc", "Viaduc de Millau", "Canal du Midi"]
        sujets = [h.get("sujet") or h.get("titre") for h in doublons.traites(histo)] + reperes
        c = popularite.conf(load_config())
        # demande YouTube mesurée sur 12 repères seulement (101 unités chacun : le Short du soir garde son quota)
        etalon = {"Titanic", "Tour Eiffel", "Concorde (avion)", "Napoléon Ier", "Tunnel sous la Manche", "TGV",
                  "Béret", "Barrage de Malpasset", "Minitel", "Chicago Pile-1", "Viaduc de Millau", "Canal du Midi"}
        yt = None
        try:
            from pipeline.youtube import YouTube

            yt = YouTube()
        except Exception as e:  # noqa: BLE001
            log(f"YouTube indisponible pour le calibrage : {e}")
        cy = {**c, "youtube_max_recherches": len(etalon)}
        res = []
        for s in dict.fromkeys(x for x in sujets if x):
            m = popularite.mesurer({"sujet": s})
            if s in etalon:
                q = s.replace(" (avion)", "")
                m["youtube_mediane"] = popularite.youtube_demande(yt, q, cy)
                m["youtube_3e"] = popularite._CACHE.get("haut:" + q.lower())
            res.append({"sujet": s, **m, "verdict": popularite.verdict(m, c)})
            log(f"{m.get('vues_30j')!s:>9} lectures/30 j | {m.get('suggestions_youtube')!s:>2} sugg. | "
                f"YT méd. {m.get('youtube_mediane')!s:>9} | {popularite.verdict(m, c):7} | {s} → {m.get('article')}")
        top = {"hier": popularite.top_wikipedia_jour(20), "mois": popularite.top_wikipedia_mois(20)}
        log("Top hier : " + " ; ".join(top["hier"][:10]))
        (ROOT / "data" / "popularite_calibrage.json").write_text(json.dumps(
            {"date": dt.date.today().isoformat(), "seuils": c, "mesures": res, "top": top},
            ensure_ascii=False, indent=2), encoding="utf-8")
        return 0
    if a.cmd == "corriger":
        from pipeline.youtube import YouTube

        f = ROOT / "data" / "corrections.json"
        liste = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        yt, erreurs = YouTube(), 0
        for c in liste:
            if c.get("fait"):
                continue
            ok = (yt.corriger_textes(c["video_id"], c.get("remplacer") or [], debut=c.get("debut") or "")
                  if c.get("remplacer") or c.get("debut") else True)
            if ok and c.get("commentaire"):  # 07/12 : notre commentaire de renvoi sous UNE vidéo
                from pipeline.agents_plus import remplacer_renvoi

                ok = remplacer_renvoi(yt, c["video_id"], yt.chaine()["id"], c["commentaire"])
                c["rendu"] = getattr(yt, "dernier_rendu", "")
            if ok and c.get("statut") == "supprimer":  # 09/12 (Anthony) : non corrigeable → SUPPRIMÉE tout de suite
                from pipeline import sensibles

                fh = ROOT / "data" / "historique.json"
                histo = json.loads(fh.read_text(encoding="utf-8"))
                horodate = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                ok = sensibles.supprimer_definitivement(histo, c["video_id"], yt, horodate, c.get("note") or c.get("raison"))
                fh.write_text(json.dumps(histo, ensure_ascii=False, indent=2), encoding="utf-8")
            if ok and c.get("statut") == "prive":  # 01/12 : retrait d'URGENCE d'une vidéo déjà en ligne (privée, rien supprimé) ;
                # 09/12 : à suivre aussitôt d'une correction (outil retoucher) ou d'une suppression, jamais laissée en privé
                ok = yt.mettre_en_reserve(c["video_id"])
                if ok:  # plus de bande-annonce, de satellite ni de lien vers elle ; le sujet reste « déjà traité »
                    fh = ROOT / "data" / "historique.json"
                    histo = json.loads(fh.read_text(encoding="utf-8"))
                    from pipeline import sensibles

                    horodate = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    for h in histo:
                        if h.get("video_id") == c["video_id"]:
                            for message in sensibles.retirer(histo, h, yt, horodate, c.get("note")):
                                log(message)
                    fh.write_text(json.dumps(histo, ensure_ascii=False, indent=2), encoding="utf-8")
            if ok:
                c["fait"] = dt.date.today().isoformat()
            else:
                erreurs += 1
        f.write_text(json.dumps(liste, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1 if erreurs else 0
    if a.cmd == "liens-commentaires":
        from pipeline.agents_plus import corriger_liens_commentaires, poser_hashtags
        from pipeline.config import mock_mode
        from pipeline.orchestre import charger_historique, sauver_historique
        from pipeline.youtube import YouTube

        if mock_mode():
            log("simulation : rien à corriger")
            return 0
        yt = YouTube()
        histo = charger_historique()
        rate = poser_hashtags(yt, histo)  # d'abord la description des longues, puis les commentaires
        sauver_historique(histo)
        rapport = corriger_liens_commentaires(yt, histo, yt.chaine()["id"])
        f = ROOT / "data" / "liens_commentaires.json"
        ancien = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        f.write_text(json.dumps(ancien + rapport, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"{sum(x['ok'] for x in rapport)} commentaire(s) réécrit(s), {sum(not x['ok'] for x in rapport)} échec(s)")
        return 0 if not rate and all(x["ok"] for x in rapport) else 1
    if a.cmd == "commentaires":
        from pipeline import commentaires
        from pipeline.gemini import Gemini

        cfg = load_config()
        commentaires.lancer(cfg, Gemini(cfg, Compteur(0)))
        return 0
    if a.cmd == "premier-commentaire":
        from pipeline.config import mock_mode
        from pipeline.orchestre import charger_historique, poster_commentaires, sauver_historique
        from pipeline.youtube import YouTube

        if mock_mode():
            log("simulation : rien à poster")
            return 0
        histo = charger_historique()
        log(f"{poster_commentaires(YouTube(), histo)} commentaire(s) posté(s)")
        sauver_historique(histo)
        return 0
    if a.cmd == "statisticien":
        from pipeline import statisticien
        from pipeline.gemini import Gemini
        from pipeline.youtube import YouTube

        cfg = load_config()
        t = statisticien.lancer(cfg, Gemini(cfg, Compteur(0)), YouTube())
        log("\n".join(statisticien.message(t)))
        return 0
    if a.cmd == "algorithme":
        from pipeline import algorithme
        from pipeline.gemini import Gemini
        from pipeline.orchestre import notifier
        from pipeline.youtube import YouTube

        cfg = load_config()
        r = algorithme.lancer(cfg, Gemini(cfg, Compteur(0)), YouTube())
        texte = "\n".join(["🧠 Expert algorithme YouTube — Faits Cachés"] + algorithme.message(r)[1:])
        if r.get("consignes"):
            notifier(texte)
        log(texte)
        log(json.dumps({k: r.get(k) for k in ("diagnostic", "subtilites", "consignes", "risques", "demandes_anthony")},
                       ensure_ascii=False, indent=1)[:6000])
        return 0 if r.get("consignes") or r.get("signaux") else 1
    if a.cmd == "bilan":
        from pipeline import bilan

        return bilan.lancer(load_config())
    if a.cmd == "auto":
        return cmd_auto(a.forcer)
    if a.cmd in ("video", "longue"):
        return cmd_video(a.forcer, longue=a.cmd == "longue", essai=a.essai)
    if a.cmd in ("test", "test-longue"):
        return cmd_test(longue=a.cmd == "test-longue")
    if a.cmd == "telegram":
        try:
            log(f"✅ Telegram — {verifier_telegram()}")
            return 0
        except Exception as e:  # noqa: BLE001
            log(f"❌ Telegram — {e}")
            return 1
    return cmd_diagnostic()


if __name__ == "__main__":
    sys.exit(main())
