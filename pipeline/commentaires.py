"""Réponses automatiques aux commentaires des spectateurs, dans la voix du Gardien des Faits Cachés.

Lancé deux fois par jour par .github/workflows/commentaires.yml (ou : python main.py commentaires).
- lit les derniers fils de la chaîne (y compris les réponses des spectateurs à la question d'ouverture) ;
- saute ce qui a déjà une réponse de la chaîne (automatique ou faite à la main par Anthony) ;
- priorité aux commentaires de moins de 24 h, puis aux plus aimés ; rien au-delà de age_max_jours ;
- l'agent « repondeur » choisit : répondre, ignorer (spam, insulte…) ou signaler à Anthony (Telegram) ;
- au plus max_par_jour réponses par jour ; mémoire dans data/commentaires.json.
L'API YouTube ne permet ni « j'aime » ni cœur sur un commentaire : ça reste manuel (appli YouTube Studio)."""
from __future__ import annotations

import datetime as dt
import json

from .config import DATA, log, prompt, sur_disque
from .identite import bloc_identite

FICHIER = DATA / "commentaires.json"


def _charger() -> dict:
    for f in (sur_disque(FICHIER), FICHIER):
        if f.exists():
            try:
                return json.loads(f.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                pass
    return {"traites": {}, "journal": []}


def _sauver(etat: dict) -> None:
    traites = etat.get("traites", {})
    if len(traites) > 3000:  # on garde les plus récents
        etat["traites"] = dict(list(traites.items())[-3000:])
    etat["journal"] = etat.get("journal", [])[-400:]
    sur_disque(FICHIER).write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")


def _date(s: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return dt.datetime.now(dt.timezone.utc)


def _videos() -> dict[str, dict]:
    """video_id -> {titre, sujet} d'après l'historique et les dernières statistiques."""
    v: dict[str, dict] = {}
    for f, cle in ((DATA / "stats" / "dernier.json", "videos"), (DATA / "historique.json", None)):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        for x in (d.get(cle, []) if cle else d):
            vid = x.get("video_id") or x.get("id")
            if vid:
                v.setdefault(vid, {}).update({k: x[k] for k in ("titre", "sujet") if x.get(k)})
    return v


def candidats(fils: list[dict], chaine_id: str, traites: dict, yt, age_max_h: float) -> list[dict]:
    """Commentaires de spectateurs qui attendent une réponse de la chaîne."""
    maintenant = dt.datetime.now(dt.timezone.utc)
    out = []

    def age(c: dict) -> float:
        return (maintenant - _date(c["date"])).total_seconds() / 3600

    for f in fils:
        reps = f.get("reponses", [])
        if f.get("nb_reponses", 0) > len(reps):
            reps = yt.reponses(f["id"], f["video_id"]) or reps
        if f["auteur_id"] == chaine_id:
            # fil ouvert par la chaîne (question d'ouverture) : on répond aux spectateurs qui y ont répondu
            for r in reps:
                if r["auteur_id"] == chaine_id or r["id"] in traites or age(r) > age_max_h:
                    continue
                deja = any(x["auteur_id"] == chaine_id and x["date"] > r["date"] and r["auteur"]
                           and r["auteur"] in x["texte"] for x in reps)
                if deja:
                    traites[r["id"]] = {"action": "deja", "date": maintenant.isoformat(timespec="seconds")}
                    continue
                out.append({**r, "parent": f["id"], "mention": r["auteur"], "question": f["texte"], "age_h": age(r)})
        else:
            if f["id"] in traites or age(f) > age_max_h:
                continue
            if any(x["auteur_id"] == chaine_id for x in reps):  # déjà répondu (à la main ou avant)
                traites[f["id"]] = {"action": "deja", "date": maintenant.isoformat(timespec="seconds")}
                continue
            out.append({**f, "parent": f["id"], "mention": "", "age_h": age(f)})
    # priorité : les commentaires frais (fenêtre des 24 premières heures), puis les plus aimés
    out.sort(key=lambda c: (c["age_h"] > 24, -c.get("likes", 0), c["age_h"]))
    return out


def lancer(cfg: dict, gem, yt=None) -> dict:
    c = cfg.get("commentaires") or {}
    bilan = {"repondus": 0, "ignores": 0, "signales": []}
    if not c.get("actif", True):
        log("Réponses aux commentaires désactivées (config.yaml → commentaires.actif).")
        return bilan
    if yt is None:
        from .youtube import YouTube

        yt = YouTube()
    etat = _charger()
    traites = etat.setdefault("traites", {})
    journal = etat.setdefault("journal", [])
    maintenant = dt.datetime.now(dt.timezone.utc)
    jour = maintenant.date().isoformat()
    faites = sum(1 for j in journal if j.get("date", "").startswith(jour) and j.get("action") == "repondre")
    reste = min(c.get("max_par_passage", 10), c.get("max_par_jour", 15) - faites)
    if reste <= 0:
        log(f"Commentaires : limite du jour atteinte ({faites} réponses).")
        return bilan

    chaine_id = yt.chaine()["id"]
    fils = yt.fils_commentaires(chaine_id, c.get("fils_lus", 60))
    liste = candidats(fils, chaine_id, traites, yt, c.get("age_max_jours", 7) * 24)
    log(f"Commentaires : {len(fils)} fils lus, {len(liste)} en attente de réponse, {reste} réponses possibles.")
    if not liste:
        _sauver(etat)
        return bilan
    liste = liste[:reste]
    videos = _videos()
    entree = [{"id": x["id"], "video": videos.get(x["video_id"], {}).get("titre", ""),
               "sujet": videos.get(x["video_id"], {}).get("sujet", ""), "auteur": x["auteur"],
               "texte": x["texte"][:600], "age_h": round(x["age_h"], 1), **({"question": x["question"][:300]}
                                                                          if x.get("question") else {})}
              for x in liste]
    systeme = prompt("repondeur") + "\n\n" + bloc_identite(cfg)
    try:
        rep = gem.ask_json("repondeur", systeme, "COMMENTAIRES : " + json.dumps(entree, ensure_ascii=False),
                           temperature=0.8)
    except Exception as e:  # noqa: BLE001  (audit n°4 : quota épuisé → on garde l'état, on réessaiera au prochain passage)
        log(f"  ! répondeur indisponible ({str(e)[:120]}) : réponses au prochain passage")
        _sauver(etat)
        return {**bilan, "erreur": str(e)[:200]}
    choix = {r.get("id"): r for r in (rep.get("reponses") or []) if isinstance(r, dict)}

    deja_dits = {j.get("texte", "").strip().lower() for j in journal[-80:]}
    for x in liste:
        r = choix.get(x["id"])
        if not r:
            continue  # l'agent l'a oublié : on réessaiera au prochain passage
        action, texte = r.get("action", ""), (r.get("texte") or "").strip()
        lien = f"https://www.youtube.com/watch?v={x['video_id']}&lc={x['id']}"
        note = {"date": maintenant.isoformat(timespec="seconds"), "action": action, "video": x["video_id"],
                "commentaire": x["texte"][:300], "raison": r.get("raison", "")}
        if action == "repondre":
            # Anthony (30/11) : pas de signes d'IA ; le tiret long en est un → remplacé par une virgule.
            texte = texte.replace(" — ", ", ").replace("—", ", ").strip()
            bloque = (not texte or len(texte) > 320 or "http" in texte or "www." in texte
                      or texte.lower() in deja_dits)
            if bloque:
                log(f"  ✗ réponse refusée par les garde-fous : {texte[:80]!r}")
                continue  # pas marqué traité : nouvel essai au prochain passage
            if x.get("mention") and not texte.startswith("@"):
                texte = f"{x['mention']} {texte}" if x["mention"].startswith("@") else f"@{x['mention']} {texte}"
            rid = yt.repondre(x["parent"], texte)
            if not rid:
                continue
            bilan["repondus"] += 1
            deja_dits.add(r.get("texte", "").strip().lower())
            log(f"  ✓ {x['auteur']} : « {x['texte'][:60]} » → « {texte[:90]} »")
            traites[x["id"]] = note | {"texte": texte, "reponse_id": rid}
            journal.append(note | {"texte": texte, "lien": lien})
        elif action in ("ignorer", "signaler"):
            traites[x["id"]] = note
            journal.append(note | {"lien": lien})
            if action == "signaler":
                bilan["signales"].append(f"• {x['auteur']} : « {x['texte'][:200]} » ({r.get('raison', '')})\n  {lien}")
            else:
                bilan["ignores"] += 1
    _sauver(etat)

    if bilan["signales"]:
        from .orchestre import notifier

        notifier("💬 Faits Cachés : commentaire(s) à voir toi-même (pas de réponse automatique) :\n"
                 + "\n".join(bilan["signales"]))
    log(f"Commentaires : {bilan['repondus']} réponses, {bilan['ignores']} ignorés, "
        f"{len(bilan['signales'])} signalés à Anthony.")
    return bilan
