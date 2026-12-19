"""Configuration, secrets et petits utilitaires communs à tous les agents."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROMPTS = ROOT / "prompts"
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
SFX = ASSETS / "sfx"


class QuotaEpuise(RuntimeError):
    """Quota gratuit du jour épuisé pour un modèle : on passe au suivant."""


class CleRefusee(RuntimeError):
    """Clé absente ou refusée : inutile de réessayer."""


def load_config() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def secret(name: str, required: bool = True) -> str | None:
    val = os.environ.get(name, "").strip()
    if required and not val:
        raise CleRefusee(f"Secret manquant : {name}")
    return val or None


def ids_ignores(histo: list[dict] | None = None, a_la_date: str | None = None) -> set[str]:
    """Vidéos exclues de TOUTE analyse (stats, comparaisons, autopsie, expériences, choix du format) : marquées « ignorer »
    dans data/historique.json. Anthony, 30/11 : les 4 premiers Shorts (jusqu'au Black Friday) ont été faits avec un
    ancien modèle qui n'est plus utilisé. Elles restent dans les totaux de la chaîne (abonnés, vues) calculés par YouTube."""
    if histo is None:
        f = DATA / "historique.json"
        try:
            histo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        except Exception:  # noqa: BLE001
            histo = []
    # 07/12 : une vidéo préparée à l'avance (sortie dans le futur) n'est pas « sortie » non plus
    maintenant = a_la_date or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # 06/12 : une vidéo gardée en privé pour le contrôle de Claude (ou refusée par lui) n'est pas « sortie » : 0 vue ne
    # doit fausser ni une comparaison ni une expérience
    return {h["video_id"] for h in histo if isinstance(h, dict) and h.get("video_id") and (
        h.get("ignorer") or h.get("supprimee") or (h.get("controle_claude") or {}).get("etat") in ("en_attente", "refuse")
        or str(h.get("publication") or "") > maintenant)}


def mock_mode() -> bool:
    return os.environ.get("PILOTE_MOCK", "") == "1"


def noter_echec(genre: str, detail: dict) -> None:
    """15/12 : les journaux d'Actions sont illisibles depuis Claude ; le détail d'un échec de fabrication est gardé dans
    data/echecs_detail.json (12 derniers), validé par le workflow avec l'historique. Ne fait jamais échouer la vidéo."""
    try:
        f = sur_disque(DATA / "echecs_detail.json")
        liste = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        liste.append({"quand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "genre": genre, **detail})
        f.write_text(json.dumps(liste[-12:], ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def sur_disque(f) -> Path:
    """Chemin d'écriture. En simulation, tout ce qui vise data/ part dans sortie/simulation/data/ :
    une répétition ne doit jamais modifier la mémoire réelle de la chaîne."""
    f = Path(f)
    if mock_mode():
        try:
            f = ROOT / "sortie" / "simulation" / "data" / f.resolve().relative_to(DATA.resolve())
        except ValueError:
            pass
    f.parent.mkdir(parents=True, exist_ok=True)
    return f


def panne(nom: str) -> bool:
    """Simulation : pannes à provoquer (PILOTE_PANNES=images,medias,voix,voix_milieu,whisper)."""
    return mock_mode() and nom in os.environ.get("PILOTE_PANNES", "").split(",")


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


_T0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - _T0:6.1f}s] {msg}", flush=True)


def retry(fn, tries: int = 3, base: float = 4.0, what: str = "appel"):
    """Relance en cas d'erreur passagère. Ne relance jamais une clé refusée ni un quota épuisé."""
    last = None
    for i in range(tries):
        try:
            return fn()
        except (CleRefusee, QuotaEpuise):
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            if i == tries - 1:
                break
            wait = base * (2 ** i)
            log(f"  ! {what} : {type(e).__name__} {str(e)[:160]} — nouvel essai dans {wait:.0f}s")
            time.sleep(wait)
    raise RuntimeError(f"{what} : échec après {tries} essais — {str(last)[:300]}") from last


def extract_json(text: str):
    """Récupère le premier objet/tableau JSON d'une réponse de modèle."""
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:  # noqa: BLE001
        pass
    m = re.search(r"```(?:json)?\s*([\[{].*?[\]}])\s*```", text, re.S)
    if m:
        return json.loads(m.group(1))
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        raise ValueError("Pas de JSON dans la réponse")
    raw = text[min(starts):]
    opener = raw[0]
    closer = "}" if opener == "{" else "]"
    depth, in_str, esc = 0, False, False
    for i, ch in enumerate(raw):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return json.loads(raw[: i + 1])
    return json.loads(raw)


def extract_json_tronque(text: str):
    """19/12 : une réponse coupée en plein milieu (vérificateur d'une longue : « Expecting value: line 1 column 6583 »)
    n'est plus perdue. On garde tout ce qui est complet jusqu'au dernier élément fermé, puis on referme les
    accolades. Renvoie un dict/une liste, ou None s'il n'y a rien de récupérable."""
    texte = (text or "").strip()
    i0 = min([i for i in (texte.find("{"), texte.find("[")) if i != -1], default=-1)
    if i0 < 0:
        return None
    pile: list[str] = []
    in_str = esc = False
    coupe: tuple[int, list[str]] | None = None
    for i in range(i0, len(texte)):
        ch = texte[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            pile.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if pile:
                pile.pop()
            if not pile:
                return json.loads(texte[i0: i + 1])  # réponse complète
            coupe = (i + 1, list(pile))  # dernier élément complet et ce qu'il reste à fermer
    if not coupe:
        return None
    fin, reste = coupe
    try:
        return json.loads(texte[i0:fin] + "".join(reversed(reste)))
    except Exception:  # noqa: BLE001
        return None


def norm(mot: str) -> str:
    """Mot normalisé pour comparer texte et transcription (minuscules, sans accents ni ponctuation)."""
    s = unicodedata.normalize("NFKD", mot.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s)


def nb_mots(s: str) -> int:
    return len([w for w in s.split() if re.search(r"\w", w)])


class Compteur:
    """Suit la consommation gratuite (neurones Cloudflare, appels Gemini) pour rester sous les quotas."""

    def __init__(self, neurones_max: float):
        self.neurones_max = neurones_max
        self.neurones = 0.0
        self.appels: dict[str, int] = {}

    def neurone(self, n: float, prioritaire: bool = False) -> None:
        """Compte une consommation. La transcription (prioritaire) garde une petite réserve hors plafond."""
        self.neurones += n
        if self.neurones > self.neurones_max + (500 if prioritaire else 0):
            raise QuotaEpuise(f"Plafond Cloudflare atteint pour cette vidéo ({self.neurones:.0f} neurones)")

    def verifier(self, n: float, prioritaire: bool = False) -> None:
        """Refuse AVANT l'appel si le budget ne suffit pas (aucun appel inutile)."""
        if self.neurones + n > self.neurones_max + (500 if prioritaire else 0):
            raise QuotaEpuise(f"Budget images du jour atteint ({self.neurones:.0f}/{self.neurones_max:.0f} neurones)")

    def appel(self, quoi: str) -> None:
        self.appels[quoi] = self.appels.get(quoi, 0) + 1

    def resume(self) -> str:
        a = ", ".join(f"{k} ×{v}" for k, v in sorted(self.appels.items()))
        return f"0 € — {a} | Cloudflare ≈ {self.neurones:.0f}/10 000 neurones du jour"


def casse_titre(titre: str, references: list[str]) -> str:
    """Crash test 30/11 soir : l'IA a rendu un titre tout en minuscules (« tunnel sous la manche : … »).
    Si le titre n'a aucune majuscule : noms propres rétablis d'après les textes de la vidéo, 1re lettre en majuscule."""
    if not titre or any(c.isupper() for c in titre):
        return titre
    formes: dict[str, set[str]] = {}
    for ref in references:
        for m in re.finditer(r"[^\W\d_][\w'’-]*", ref or ""):
            formes.setdefault(m.group().lower(), set()).add(m.group())

    def remplace(m: re.Match) -> str:
        mot = m.group()
        vues = formes.get(mot.lower(), set())
        if vues and not any(v.islower() for v in vues):  # jamais écrit en minuscules dans les textes = nom propre
            return sorted(vues)[0]
        return mot

    t = re.sub(r"[^\W\d_][\w'’-]*", remplace, titre)
    i = next((k for k, c in enumerate(t) if c.isalpha()), None)
    return t if i is None else t[:i] + t[i].upper() + t[i + 1:]
