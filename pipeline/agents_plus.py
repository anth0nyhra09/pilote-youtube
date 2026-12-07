"""Agents ajoutés le 30/11/2026 (demande d'Anthony : « go pour tout créer »).

- Contrôleur monétisation : chaque vidéo longue relue avec les règles du Programme Partenaire YouTube
  (contenu réutilisé, IA déclarée, titre trompeur, droits, sujets sensibles) AVANT publication.
- Aiguilleur : relie les vidéos entre elles (Short → dernière vidéo longue, longue → dossier précédent et playlist)
  pour transformer les vues des Shorts en heures de vidéos longues. Pur code : 0 requête Gemini.
- Traducteur : titre et description en anglais et en espagnol (localisations YouTube) après publication.
- Programmateur de séries : calendrier des 3 prochains épisodes (mar/jeu/sam), lancé au bilan du lundi.
(Le Gardien des quotas est dans gemini.py : il retient d'un run à l'autre les modèles épuisés.)

Règle commune : aucun de ces agents ne peut faire échouer une vidéo. En cas de panne, la vidéo continue sans lui.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata

from . import securite
from .config import DATA, log, mock_mode, prompt, sur_disque

JOURS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def _conf(cfg: dict) -> dict:
    return cfg.get("agents_plus") or {}


# ---------------------------------------------------------------------------------------------- monétisation
_PROMESSE = re.compile(r"(on vous (l'|les |la |le )?a cach\w*|qu'on vous cache|ce qu'(?:il|elle|ils|elles|on) (?:nous |vous )?cach\w*|\bcach(?:é|ée|és|ées|ee|ees)\b|\bsecrets?\b|"
                       r"jamais r[ée]v[ée]l[ée]\w*|interdit\w*|la v[ée]rit[ée] sur|personne ne (vous )?dit)", re.I)


def mot_de_promesse(titre: str) -> str:
    """Mot du titre qui promet une révélation (« caché », « secret »…) ; vide s'il n'y en a pas."""
    m = _PROMESSE.search(re.sub(r"faits cach[ée]s", "", titre or "", flags=re.I))  # le nom de la chaîne ne compte pas
    return m.group(0) if m else ""


def controle_monetisation(orch, sujet: dict, plan: dict, textes: list[list[str]], meta: dict,
                          plans: list[dict]) -> dict:
    """Relit titre, description et texte avec les règles de monétisation. Corrige ce qui peut l'être
    (titre trompeur, mention IA manquante), alerte Anthony si un risque sérieux subsiste.
    Renvoie {"bloquer": bool, ...}. Ne bloque que si la note est très basse (≤ seuil_blocage)."""
    c = _conf(cfg := orch.cfg).get("monetisation") or {}
    if not c.get("actif", True):
        return {}
    n_ia = sum(1 for p in plans if p.get("source") == "ia" and p.get("fichier"))
    n_vrais = sum(1 for p in plans if p.get("fichier")) or 1
    # 06/12 : le contrôleur voit la part de banque d'images générique (crash test 1944 : 117 plans sur 162, noté 9/10)
    n_banque = sum(1 for p in plans if str(p.get("media") or "").startswith(("pixabay", "pexels")))
    sens = sujet.get("sensibilite") or {}
    # contrôles de code (gratuits) d'abord
    constats = []
    if "IA" not in meta.get("description", ""):
        meta["description"] = (meta.get("description", "").rstrip()
                               + "\n\nVoix off et certaines illustrations générées par IA.")[:4900]
        constats.append("mention IA ajoutée à la description")
    texte = "\n".join(f"[{plan['chapitres'][i]['titre'] if i < len(plan.get('chapitres', [])) else i}] "
                      + " ".join(ch) for i, ch in enumerate(textes))
    # 01/12 (Anthony : promesse tenue) : un « mot de promesse » dans le titre doit être prouvé par la voix off
    promesse = mot_de_promesse(meta.get("titre", ""))
    try:
        r = orch._ask("controle_monetisation",
                      f"Titre : {meta.get('titre')}\n"
                      + (f"MOT DE PROMESSE dans le titre : « {promesse} » → preuve_promesse obligatoire, "
                         "sinon titre_corrige obligatoire.\n" if promesse else "")
                      + f"Sujet : {sujet.get('sujet')}\nFormat : {sujet.get('format')}\n"
                      + (f"SUJET SENSIBLE ({', '.join(sens.get('categories') or [])}) : {securite.CONSIGNE_CADRE} "
                         "Note 4 ou moins si ce cadre n'est pas tenu dans le titre, l'introduction ou le texte.\n"
                         if sens else "")
                      + f"Visuels : {n_vrais} plans dont {n_ia} images générées par IA ({100 * n_ia // n_vrais} %), "
                      f"{n_banque} plans de banque d'images générique (Pixabay/Pexels : {100 * n_banque // n_vrais} %), "
                      "le reste en archives libres (Wikimedia) et plans du Gardien, crédités.\n"
                      "Voix : synthèse vocale (IA déclarée à YouTube : containsSyntheticMedia=true).\n"
                      "Présentateur : le Gardien des Faits Cachés, personnage fictif déclaré.\n\n"
                      f"Description :\n{meta.get('description', '')[:2500]}\n\nTexte complet de la voix off :\n"
                      f"{texte[:14000]}", temperature=0.2)
    except Exception as e:  # noqa: BLE001
        log(f"  ! contrôle monétisation impossible ({str(e)[:100]}) : vidéo retenue jusqu'au contrôle de Claude")
        return {"constats": constats, "impossible": True}
    try:  # audit n°5 : une réponse mal formée ne fait jamais échouer la vidéo
        note = r.get("note")
        if note is None:  # 07/12 : pas de note = contrôle non rendu
            return {"constats": constats, "impossible": True}
        note = int(note) if isinstance(note, (int, float)) or str(note).isdigit() else 7
        risques = [x for x in r.get("risques") or [] if isinstance(x, dict)]
        titre = re.sub(r"\s+", " ", re.sub(r"#\w+", "", str(r.get("titre_corrige") or ""))).strip()
        if titre and titre != meta.get("titre") and 40 <= len(titre) <= 70:
            constats.append(f"titre corrigé : « {meta.get('titre')} » → « {titre} »")
            meta["titre"] = titre
        elif promesse and not str(r.get("preuve_promesse") or "").strip():
            # promesse non prouvée et aucun titre de remplacement valable : on prévient Anthony (Telegram)
            risques.append({"type": "titre_trompeur", "gravite": "grave",
                            "detail": f"« {promesse} » dans le titre sans preuve dans la voix off, titre non corrigé"})
            constats.append(f"promesse « {promesse} » non prouvée")
        ajout = str(r.get("ajout_description") or "").strip()
        if ajout and ajout not in meta.get("description", ""):
            # audit n°7 : avant les chapitres et crédits, sinon la coupe à 4 900 octets pourrait la faire disparaître
            if "\n\n⏱ Chapitres" in meta["description"]:
                meta["description"] = meta["description"].replace("\n\n⏱ Chapitres", "\n\n" + ajout[:600]
                                                                  + "\n\n⏱ Chapitres", 1)
            else:
                meta["description"] = (meta["description"].rstrip() + "\n\n" + ajout)[:4900]
            constats.append("précision ajoutée à la description")
        seuil = int(c.get("seuil_blocage", 3))
        if sens:  # audit 06/12 : « note 4 ou moins » est le seuil du prompt pour un sujet sensible, pas 3
            seuil = max(seuil, 4)
        bloquer = note <= seuil
        log(f"  monétisation : {note}/10, {len(risques)} risque(s)"
            + (f" — {'; '.join(constats)}" if constats else "") + (" — ✋ BLOQUÉE" if bloquer else ""))
        sur_disque(orch.dossier / "controle_monetisation.json").write_text(
            json.dumps({**r, "constats": constats}, ensure_ascii=False, indent=2), encoding="utf-8")
        graves = [x for x in risques if x.get("gravite") == "grave"]
        if graves or bloquer:
            from .orchestre import notifier

            notifier("⚠️ Contrôle monétisation : " + ("vidéo BLOQUÉE" if bloquer else "risque à regarder")
                     + f" ({note}/10)\n« {meta.get('titre')} »\n"
                     + "\n".join(f"• {x.get('type')} : {str(x.get('detail') or '')[:150]}" for x in (graves or risques)[:3]))
        return {"note": note, "risques": risques, "constats": constats, "bloquer": bloquer}
    except Exception as e:  # noqa: BLE001
        log(f"  ! contrôle monétisation : réponse inexploitable ({str(e)[:100]}) : vidéo retenue")
        return {"constats": constats, "impossible": True}


# ---------------------------------------------------------------------------------------------- aiguilleur
def derniere_longue(histo: list[dict]) -> dict | None:
    """Dernière vidéo longue déjà EN LIGNE (jamais un lien vers une vidéo encore privée)."""
    maintenant = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for h in reversed(histo):
        if (h.get("type") == "longue" and h.get("video_id") and h.get("video_id") != "TEST_VIDEO_ID"
                and not h.get("verrouillee")
                and h.get("statut") in ("publiee", "programmee") and (h.get("publication") or "") <= maintenant):
            return h
    return None


def lien_vers_longue(cfg: dict, histo: list[dict]) -> str:
    """Ligne « ▶ Le dossier complet » à mettre dans le commentaire épinglé et la description d'un Short."""
    if not (_conf(cfg).get("aiguilleur") or {}).get("actif", True):
        return ""
    h = derniere_longue(histo)
    if not h:
        return ""
    return f"▶ Le dernier dossier complet du Gardien : {h.get('titre', '')} https://youtu.be/{h['video_id']}"


# 07/12 14 h 50 (Anthony) : sous un Short, ni adresse, ni #hashtag (page vide), ni @mention ne se sont révélés
# cliquables à l'essai. Le commentaire = UNE ligne de renvoi + UNE question très brève, rien d'autre.
RENVOI = "▶ Vidéo complète sur notre chaîne"
RENVOI_AUTRE = "▶ Nos vidéos complètes sont sur la chaîne"  # Short sans longue sur le même sujet
QUESTION_SECOURS = "Tu le savais ?"
QUESTION_MAX = 45  # caractères
# nos lignes de renvoi, anciens formats compris
LIGNE_RENVOI = re.compile(r"^(?:▶ )?(?:La vidéo complète|Vidéo complète|Nos vidéos complètes|"
                          r"Le dernier dossier complet du Gardien)[^\n]*$", re.MULTILINE)


def question_breve(texte: str) -> str:
    """Dernière question du texte si elle est très courte, sinon la question de secours."""
    phrases = re.split(r"(?<=[.!?…])\s+|\n", texte or "")
    q = next((x.strip() for x in reversed(phrases) if x.strip().endswith("?")), "")
    return q if 0 < len(q) <= QUESTION_MAX else QUESTION_SECOURS


def commentaire_court(renvoi: str, texte: str) -> str:
    return f"{renvoi}\n{question_breve(texte)}" if renvoi else question_breve(texte)


def commentaire_a_jour(texte: str) -> str:
    """Un ancien commentaire de renvoi passe au format court ; tout autre commentaire reste tel quel."""
    m = LIGNE_RENVOI.search(texte or "")
    if not m:
        return texte
    renvoi = RENVOI_AUTRE if re.search(r"dernier dossier|nos vidéos", m.group(0), re.IGNORECASE) else RENVOI
    return commentaire_court(renvoi, LIGNE_RENVOI.sub("", texte))


def hashtag_longue(sujet: str) -> str:
    texte = re.split(r"[:,(—–]", str(sujet or ""))[0].replace("œ", "oe").replace("Œ", "Oe")
    texte = "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))
    mots = re.findall(r"[A-Za-z0-9]+", texte)[:5]
    while mots and mots[-1].lower() in ("de", "du", "des", "d", "le", "la", "les", "l", "et", "a", "au", "aux", "en"):
        mots.pop()
    return "#FaitsCaches" + "".join(m[0].upper() + m[1:] for m in mots) if mots else ""


def remplacer_renvoi(yt, video_id: str, chaine_id: str, texte: str) -> bool:
    """Remplace NOTRE commentaire de renvoi sous une vidéo (essai sur une seule vidéo, ou correction)."""
    for f in yt.fils_video(video_id):
        if f["auteur_id"] == chaine_id and LIGNE_RENVOI.search(f["texte"]):
            return yt.modifier_commentaire(f["id"], texte)
    return False


def poser_hashtags(yt, histo: list[dict]) -> list[str]:
    """Ajoute son hashtag à la description des longues en ligne qui ne l'ont pas. Renvoie les ID en échec."""
    rate = []
    for h in histo:
        if (h.get("type") != "longue" or h.get("hashtag") or h.get("verrouillee") or not h.get("video_id")
                or h.get("statut") not in ("publiee", "programmee")):
            continue
        tag = hashtag_longue(h.get("sujet"))
        try:
            ok = bool(tag) and yt.corriger_textes(h["video_id"], [], ajouter=tag)
        except Exception as e:  # noqa: BLE001
            log(f"  ! hashtag {h['video_id']} : {str(e)[:150]}")
            ok = False
        if ok:
            h["hashtag"] = tag
        else:
            rate.append(h["video_id"])
    return rate


def corriger_liens_commentaires(yt, histo: list[dict], chaine_id: str) -> list[dict]:
    """Réécrit nos commentaires déjà en ligne sous les Shorts. Compte rendu avec l'ancien texte."""
    rapport = []
    for h in histo:
        if h.get("type") != "short" or not h.get("video_id") or h.get("statut") not in ("publiee", "programmee"):
            continue
        try:
            for f in yt.fils_video(h["video_id"]):
                nouveau = commentaire_a_jour(f["texte"]).replace("Dis-le moi", "Dis-le-moi")
                if f["auteur_id"] != chaine_id or nouveau == f["texte"]:
                    continue
                rapport.append({"video_id": h["video_id"], "titre": h.get("titre"), "avant": f["texte"],
                                "apres": nouveau, "ok": yt.modifier_commentaire(f["id"], nouveau)})
        except Exception as e:  # noqa: BLE001  (ex. commentaires désactivés : on passe au Short suivant)
            rapport.append({"video_id": h["video_id"], "titre": h.get("titre"), "ok": False, "erreur": str(e)[:200]})
    return rapport


def liens_longue(cfg: dict, histo: list[dict], serie_nom: str) -> str:
    """Bas de description d'une nouvelle vidéo longue : dossier précédent (de la même série si possible) + playlist."""
    if not (_conf(cfg).get("aiguilleur") or {}).get("actif", True):
        return ""
    lignes = []
    h = derniere_longue(histo)
    if h:
        maintenant = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        meme = next((x for x in reversed(histo) if x.get("type") == "longue" and x.get("serie") == serie_nom
                     and x.get("video_id") not in (None, "TEST_VIDEO_ID") and x.get("statut") in ("publiee", "programmee")
                     and not x.get("verrouillee")
                     and (x.get("publication") or "") <= maintenant), None) or h
        lignes.append(f"▶ Le dossier précédent : {meme.get('titre', '')} https://youtu.be/{meme['video_id']}")
    try:
        pl = json.loads((DATA / "playlists.json").read_text(encoding="utf-8"))
        pid = pl.get(f"{serie_nom} | Faits Cachés")
        if pid:
            lignes.append(f"▶ Tous les dossiers « {serie_nom} » : https://www.youtube.com/playlist?list={pid}")
    except Exception:  # noqa: BLE001
        pass
    return "\n".join(lignes)


# ---------------------------------------------------------------------------------------------- traducteur
def traduire(orch, video_id: str, meta: dict, longue: bool) -> bool:
    """Titres et descriptions localisés (anglais, espagnol). 1 requête Gemini, facultative."""
    c = _conf(orch.cfg).get("traducteur") or {}
    if not c.get("actif", True) or (not longue and not c.get("shorts", False)) or not video_id:
        return False
    langues = c.get("langues", ["en", "es"])
    try:
        r = orch._ask("traducteur", f"Langues : {', '.join(langues)}\nTitre : {meta.get('titre')}\n\nDescription :\n"
                      f"{meta.get('description', '')[:4500]}")
    except Exception as e:  # noqa: BLE001
        log(f"  ! traducteur : {str(e)[:100]}")
        return False
    loc = {}
    for x in r.get("langues") or []:
        if isinstance(x, dict) and x.get("langue") in langues and x.get("titre"):
            loc[x["langue"]] = {"title": str(x["titre"]).strip()[:100],
                                "description": str(x.get("description") or "").strip()[:4900]}
    if not loc:
        return False
    if mock_mode() or not orch.yt:
        log(f"  [test] traductions simulées : {', '.join(loc)}")
        return True
    return orch.yt.localiser(video_id, loc)


# ---------------------------------------------------------------------------------------------- séries
def programmer_series(cfg: dict, g, histo: list[dict], strategie: dict) -> dict:
    """Bilan du lundi : les 3 prochains épisodes de vidéos longues (mar/jeu/sam), en séries qui donnent envie de
    revenir. Écrit dans strategie['calendrier_series'] ; le veilleur et le programmateur des longues le lisent."""
    jours = cfg["longue"].get("jours", [1, 3, 5])
    auj = dt.date.today()
    dates = [auj + dt.timedelta(days=d) for d in range(1, 9) if (auj + dt.timedelta(days=d)).weekday() in jours][:3]
    formats = "\n".join(f"- {f['id']} (série « {f.get('serie', '')} ») : {f.get('description', '')[:160]}"
                        for f in cfg["longue"].get("formats", []))
    deja = "\n".join(f"- {h.get('date')} [{h.get('serie', '')}] {h.get('sujet') or h.get('titre', '')}"
                     for h in histo if h.get("type") == "longue")[-1500:] or "(aucune vidéo longue encore)"
    try:
        r = g.ask_json("programmateur_series", prompt("programmateur_series"),
                       "Créneaux : " + ", ".join(f"{JOURS_FR[d.weekday()]} {d.isoformat()}" for d in dates)
                       + f"\n\n# Formats et séries\n{formats}\n\n# Vidéos longues déjà faites\n{deja}\n\n"
                       f"# Stratégie de la semaine\n{json.dumps({k: strategie.get(k) for k in ('constats', 'sujets_porteurs', 'a_eviter', 'formats_prioritaires_longue')}, ensure_ascii=False)[:3000]}",
                       temperature=0.6)
    except Exception as e:  # noqa: BLE001
        log(f"  ! programmateur de séries : {str(e)[:120]}")
        return {}
    episodes = [e for e in r.get("episodes") or [] if isinstance(e, dict) and e.get("sujet")][:3]
    for e, d in zip(episodes, dates):
        e["date"] = d.isoformat()
        e["jour"] = JOURS_FR[d.weekday()]
    # audit 06/12 : « La Tour Eiffel » était planifiée un mardi alors qu'un Short (exclu des analyses) la traitait déjà ;
    # un sujet ne sert qu'une fois (Anthony, 30/11) → les doublons sont retirés ICI, la date de chaque épisode est gardée
    from . import doublons

    episodes = doublons.filtrer(episodes, histo, log=log)
    log(f"  programmateur de séries : {len(episodes)} épisode(s) planifié(s)")
    return {"episodes": episodes, "fil_rouge": r.get("fil_rouge", "")}


def episode_du_jour(strategie: dict) -> dict | None:
    auj = dt.date.today().isoformat()
    cal = (strategie or {}).get("calendrier_series") or {}
    return next((e for e in cal.get("episodes") or [] if isinstance(e, dict) and e.get("date") == auj), None)


def texte_episode(strategie: dict) -> str:
    e = episode_du_jour(strategie)
    if not e:
        return ""
    return (f"\n\n# Épisode prévu aujourd'hui par le programmateur de séries\nSérie « {e.get('serie', '')} » — "
            f"{e.get('sujet')} (angle : {e.get('angle', '')}). Propose-le parmi tes idées ; il est préféré, sauf si "
            "une actualité du jour promet nettement plus d'heures regardées et d'abonnés.")

