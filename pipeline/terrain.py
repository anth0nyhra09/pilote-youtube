"""Carnet de terrain (Anthony, 07/12 : « on fait intervenir tout le monde pour le gros bilan du dimanche »).

Pendant la semaine, le CODE note ce que les contrôles relèvent (0 requête). Le dimanche, le Stratège lit ces remarques
avec les chiffres et écrit une consigne pour chaque agent. Ne fait jamais échouer une vidéo."""
from __future__ import annotations

import datetime as dt
import json

from .config import DATA, log, sur_disque

FICHIER = DATA / "terrain.json"
CONTROLES = {"verificateur", "controle_voix", "controle_medias", "controle_image", "controle_final",
             "controle_final_long", "controle_miniature", "controle_monetisation"}


def _dicts(x) -> list[dict]:
    return [e for e in x if isinstance(e, dict)] if isinstance(x, list) else []


def remarques(agent: str, r: dict) -> list[str]:
    """Ce que ce contrôle a trouvé à redire dans sa réponse (vide si tout va bien)."""
    if agent == "verificateur":
        out = [f"phrase {v.get('verdict')} → {v.get('correction') or 'à retirer'}" for v in _dicts(r.get("verdicts"))
               if v.get("verdict") in ("faux", "imprecis")]
        risque = str(r.get("risque") or "").strip()
        if risque and not risque.lower().startswith("aucun"):
            out.append(f"risque : {risque}")
        return out
    if agent == "controle_medias":
        return [f"plan sans image valable : {c.get('raison', '')}" for c in _dicts(r.get("choix"))
                if c.get("choix") == "aucun"]
    if agent == "controle_image":
        return [f"image rejetée : {x.get('raison', '')}" for x in _dicts(r.get("rejets"))]
    if agent == "controle_monetisation":
        return [f"{x.get('type')} : {x.get('detail', '')}" for x in _dicts(r.get("risques"))
                if x.get("gravite") in ("moyenne", "grave")]
    if agent == "controle_miniature":
        return [str(r["probleme"])] if str(r.get("probleme") or "").strip() else []
    # voix et contrôle final : une liste « problemes »
    return [str(p) for p in (r.get("problemes") or []) if str(p).strip()] if isinstance(r.get("problemes"), list) else []


def noter(agent: str, r: dict, type_video: str) -> None:
    try:
        if agent not in CONTROLES or not isinstance(r, dict):
            return
        nouvelles = remarques(agent, r)[:6]
        if not nouvelles:
            return
        jour = dt.date.today()
        limite = (jour - dt.timedelta(days=14)).isoformat()
        lignes = [x for x in _lire() if x.get("date", "") >= limite]
        lignes += [{"date": jour.isoformat(), "agent": agent, "type": type_video, "remarque": n[:180]} for n in nouvelles]
        sur_disque(FICHIER).write_text(json.dumps(lignes[-300:], ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        log(f"  ! carnet de terrain : {str(e)[:100]}")


def _lire() -> list[dict]:
    try:
        f = sur_disque(FICHIER)  # en simulation : le carnet de la simulation, jamais le vrai
        return _dicts(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else []
    except Exception:  # noqa: BLE001
        return []


def texte(jours: int = 7) -> str:
    """Remarques de la semaine, regroupées par contrôle (les plus récentes), pour le Stratège."""
    limite = (dt.date.today() - dt.timedelta(days=jours)).isoformat()
    groupes: dict[str, list[dict]] = {}
    for x in _lire():
        if x.get("date", "") >= limite:
            groupes.setdefault(x.get("agent", "?"), []).append(x)
    blocs = [f"{a} ({len(v)} remarque(s)) :\n" + "\n".join(f"- [{x.get('type')}] {x.get('remarque')}" for x in v[-8:])
             for a, v in sorted(groupes.items())]
    return "\n".join(blocs)[:4000]
