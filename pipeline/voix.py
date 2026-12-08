"""Voix off : synthèse (Gemini, secours Microsoft Edge), nettoyage, rythme et horodatage mot à mot."""
from __future__ import annotations

import asyncio
import difflib
import re
import subprocess
from pathlib import Path

from .config import Compteur, log, mock_mode, norm, panne, retry
from . import cloudflare


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg : {p.stderr[-800:]}")
    return p.stderr


def duree(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


# ---------------------------------------------------------------------- synthèse
def synthetiser(cfg: dict, gemini, direction: dict, phrases: list[str], dossier: Path,
                nom: str = "voix_brute") -> tuple[Path, str]:
    """Renvoie (fichier audio brut, moteur utilisé)."""
    texte_dit = direction.get("texte_dit") or phrases
    if len(texte_dit) != len(phrases):
        texte_dit = phrases
    voix = direction.get("voix") or cfg["voix"]["signature"]
    if cfg["voix"].get("imposer_signature"):  # la voix du Gardien : reconnaissable d'une vidéo à l'autre
        voix = cfg["voix"]["signature"]
    if voix not in cfg["voix"]["casting"]:
        voix = cfg["voix"]["signature"]
    consigne = (direction.get("consigne") or cfg["voix"]["consigne_defaut"]).strip().rstrip(":")
    texte = f"{consigne} :\n" + "\n".join(texte_dit)

    if mock_mode():
        from .mock import fake_voice

        milieu = panne("voix_milieu") and "bloc_00" not in str(dossier)
        if direction.get("forcer_edge") or panne("voix") or milieu:
            if not direction.get("forcer_edge"):
                log("  ↪ voix Gemini indisponible (simulation), voix de secours Microsoft")
            return fake_voice(phrases, dossier / f"{nom}.wav"), "Edge simulation"
        return fake_voice(phrases, dossier / f"{nom}.wav"), "simulation"
    try:
        if direction.get("forcer_edge"):
            raise RuntimeError("voix de secours demandée pour garder une seule voix")
        p = dossier / f"{nom}.wav"

        def prise():
            p.write_bytes(gemini.tts(texte, voix))
            if anormale(duree(p), phrases):
                raise RuntimeError(f"voix anormalement lente ({duree(p):.0f} s)")

        retry(prise, tries=2, base=5, what="voix Gemini")
        return p, f"Gemini {voix}"
    except Exception as e:  # noqa: BLE001
        log(f"  ↪ voix Gemini indisponible ({str(e)[:150]}), voix de secours Microsoft")
    import edge_tts

    p = dossier / f"{nom}.mp3"

    async def go():
        await edge_tts.Communicate("\n".join(texte_dit), cfg["voix"]["secours_edge"], rate=direction.get("vitesse_edge", "+12%")).save(str(p))

    retry(lambda: asyncio.run(go()), tries=3, base=3, what="voix de secours")
    return p, f"Edge {cfg['voix']['secours_edge']}"


def anormale(secondes: float, phrases: list[str]) -> bool:
    """Voix à moins de 1,8 mot/s (normal : 2,7 à 3,3) : blancs ou répétitions (Short de 95 s au lieu de 40, 08/12)."""
    mots = len(_tokens(phrases))
    return mots >= 20 and mots / max(secondes, 0.1) < 1.8


# ---------------------------------------------------------------------- nettoyage + rythme
def preparer(cfg: dict, brut: Path, phrases: list[str], dest: Path, reglages: dict | None = None) -> tuple[Path, float]:
    """Coupe les blancs, resserre les pauses, normalise le volume puis accélère si besoin. Renvoie (wav, tempo)."""
    r = {**cfg["voix"], "duree_max": cfg["format"]["duree_max"], "duree_min": cfg["format"].get("duree_min", 0),
         **(reglages or {})}
    tmp = dest.with_name(dest.stem + "_nette.wav")
    run(["ffmpeg", "-y", "-i", str(brut), "-af",
         "aresample=44100,"
         "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
         "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,"
         f"silenceremove=stop_periods=-1:stop_duration={r['pause_max']}:stop_threshold=-42dB"
         f":stop_silence={r['pause_gardee']},"
         "loudnorm=I=-15:TP=-1.5:LRA=9", "-ac", "1", "-ar", "44100", str(tmp)])
    d = duree(tmp)
    mots = sum(len([w for w in p.split() if re.search(r"\w", w)]) for p in phrases)
    debit = mots / max(d, 0.1)
    tempo = r["debit_cible"] / debit if debit else 1.0
    tempo = max(1.0, min(tempo, r["tempo_max"]))
    if r.get("duree_min") and d / tempo < r["duree_min"]:  # on accélère moins plutôt que de passer sous la durée minimale
        tempo = max(1.0, min(tempo, d / r["duree_min"]))
    if d / tempo > r["duree_max"]:
        tempo = min(max(tempo, d / r["duree_max"]), r["tempo_max"] + 0.05)
    run(["ffmpeg", "-y", "-i", str(tmp), "-af", f"atempo={tempo:.3f}", "-ar", "44100", "-ac", "1", str(dest)])
    log(f"  voix : {d:.1f}s → {duree(dest):.1f}s (débit {debit:.2f} → {debit * tempo:.2f} mots/s, tempo ×{tempo:.2f})")
    return dest, tempo


# ---------------------------------------------------------------------- horodatage
def _tokens(phrases: list[str]) -> list[tuple[int, str]]:
    return [(i, t) for i, p in enumerate(phrases) for t in p.split() if re.search(r"\w", t)]


def aligner(phrases: list[str], entendus: list[dict], total: float) -> list[dict]:
    return aligner_score(phrases, entendus, total)[0]


def aligner_score(phrases: list[str], entendus: list[dict], total: float) -> tuple[list[dict], float]:
    """Associe chaque mot du script à son temps réel (ce qui est affiché = le script, calé sur l'audio).
    Renvoie aussi la part des mots du script réellement entendus (contrôle automatique de la voix)."""
    script = _tokens(phrases)
    n = len(script)
    temps: list[tuple[float, float] | None] = [None] * n
    score = -1.0  # -1 = pas de transcription disponible
    if entendus:
        sm = difflib.SequenceMatcher(None, [norm(t) for _, t in script], [norm(w["mot"]) for w in entendus],
                                     autojunk=False)
        for a, b, size in sm.get_matching_blocks():
            for k in range(size):
                temps[a + k] = (entendus[b + k]["debut"], entendus[b + k]["fin"])
        trouves = sum(1 for t in temps if t)
        score = trouves / max(n, 1)
        if trouves < 0.4 * n:
            log(f"  ! transcription peu fiable ({trouves}/{n} mots reconnus), calage proportionnel")
            temps = [None] * n
    debut_audio = entendus[0]["debut"] if entendus else 0.05
    k = 0
    while k < n:
        if temps[k] is not None:
            k += 1
            continue
        j = k
        while j < n and temps[j] is None:
            j += 1
        t0 = temps[k - 1][1] if k > 0 else debut_audio
        t1 = temps[j][0] if j < n else total - 0.15
        if t1 <= t0:
            t1 = t0 + 0.12 * (j - k)
        poids = [len(script[x][1]) + 2 for x in range(k, j)]
        cur, tot = t0, sum(poids)
        for x, w in zip(range(k, j), poids):
            d = (t1 - t0) * w / tot
            temps[x] = (cur, cur + d)
            cur += d
        k = j
    mots, dernier = [], 0.0
    for (i, tok), (a, b) in zip(script, temps):
        a = max(a, dernier)
        b = max(b, a + 0.05)
        mots.append({"mot": tok, "phrase": i, "debut": round(a, 3), "fin": round(b, 3)})
        dernier = a
    return mots, score


def horodater(cfg: dict, compteur: Compteur, wav: Path, phrases: list[str], score: bool = False):
    """Mots du script avec leurs temps. Avec score=True : (mots, part des mots entendus, -1 si inconnue)."""
    total = duree(wav)
    mp3 = wav.with_suffix(".mp3")
    run(["ffmpeg", "-y", "-i", str(wav), "-ac", "1", "-ar", "16000", "-b:a", "48k", str(mp3)])
    try:
        entendus = cloudflare.transcrire(cfg, compteur, mp3)
    except Exception as e:  # noqa: BLE001
        log(f"  ! transcription impossible ({str(e)[:150]}), calage proportionnel")
        entendus = []
    mots, s = aligner_score(phrases, entendus, total)
    if s >= 0:
        log(f"  écoute automatique : {100 * s:.0f} % des mots du texte reconnus dans la voix")
    return (mots, s) if score else mots
