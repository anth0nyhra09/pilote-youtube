"""Identité de la chaîne « Faits Cachés » : séries, Gardien, stratégie de la semaine et savoir accumulé,
résumés pour les agents."""
from __future__ import annotations

import json
import re

from .config import DATA, log, sur_disque

STRATEGIE = DATA / "strategie.json"
SAVOIR = DATA / "connaissances"
LECONS = DATA / "lecons.json"


def _lire(f, defaut):
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else defaut
    except Exception:  # noqa: BLE001
        return defaut


def connaissances_texte(pour: str = "tous") -> str:
    """Principes tirés des succès concurrents par l'Autopsie (pour les agents d'écriture)."""
    lignes = []
    tech = _lire(SAVOIR / "techniques.json", {}).get("analyses", [])[-6:]
    principes = list(dict.fromkeys(p for a in tech for p in a.get("principes", [])))[-12:]
    if principes:
        lignes.append("Techniques observées dans les succès concurrents (principes, à transposer sans copier) :\n- "
                      + "\n- ".join(principes))
    return "\n\n".join(lignes)[:3000]


def strategie_texte() -> str:
    """La stratégie de la semaine, résumée pour les agents (vide s'il n'y en a pas encore)."""
    if not STRATEGIE.exists():
        return ""
    try:
        s = json.loads(STRATEGIE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return ""
    lignes = [f"Stratégie de la semaine du {s.get('semaine', '?')} (bilan des statistiques et des concurrents) :"]
    for cle, nom in (("constats", "Constats"), ("sujets_porteurs", "Sujets qui marchent"),
                     ("a_eviter", "À éviter"), ("lecons_titres", "Titres"), ("lecons_miniatures", "Miniatures"),
                     ("formats_prioritaires_longue", "Formats longs prioritaires"),
                     ("formats_prioritaires_short", "Formats Shorts prioritaires"),
                     ("consignes", "Consignes du bilan Claude"),
                     ("priorites_business", "Priorités du business manager (la chaîne doit devenir rentable)")):
        v = s.get(cle)
        if v:
            lignes.append(f"- {nom} : " + (" ; ".join(map(str, v)) if isinstance(v, list) else str(v)))
    # audit 30/11 : 3 500 caractères coupaient déjà presque les priorités du business manager (en dernier)
    return "\n".join(lignes)[:5000]




ALIAS = {"community_manager": ("community_manager_long",),
         "veilleur": ("veilleur_long", "programmateur", "programmateur_long"),
         "architecte": ("structure",), "redacteur": ("redacteur_long",),
         "monteur_long": ("monteur",), "miniaturiste": ("controle_miniature",)}


def lecons_texte(pour: str = "tous") -> str:
    """Carnet de leçons : règles apprises (statistiques, erreurs corrigées) que les agents ne doivent plus enfreindre."""
    # audit 30/11 : une règle « pour community_manager_long » ou « programmateur » doit arriver à son agent
    proches = {pour, "tous", *ALIAS.get(pour, ())}
    regles = [r for r in _lire(LECONS, {}).get("regles", []) if isinstance(r, dict) and r.get("regle")
              and (pour == "tous" or r.get("pour", "tous") in proches)]
    if not regles:
        return ""
    textes = [r["regle"] for r in regles[-25:]]
    tete = "Carnet de leçons (règles apprises, à respecter absolument) :\n- "
    while len(textes) > 1 and len(tete + "\n- ".join(textes)) > 3000:
        textes.pop(0)  # audit 11/12 : trop long → on retire les plus ANCIENNES, jamais les leçons du jour
    return (tete + "\n- ".join(textes))[:3000]


# 28/12 (Anthony : « ajuster la production en fonction des retours des anciennes vidéos ») : le carnet n'arrivait qu'aux
# agents qui écrivent. Ceux qui choisissent ou contrôlent les images, et le vérificateur, ne recevaient AUCUNE leçon.
AGENTS_IMAGES = {"documentaliste", "directeur_artistique", "monteur", "controle_medias", "controle_image",
                 "controle_final", "controle_final_long", "controle_miniature"}
MOTS_IMAGE = re.compile(r"\b(images?|visuels?|photos?|captures?|archives?|anachroni\w*|vid[ée]o de stock|plans?(?! b\b))", re.I)


def lecons_retour(agent: str, controle: bool = False) -> str:
    """Leçons tirées des vidéos passées, pour un agent qui ne reçoit pas le contexte complet : les siennes, plus, pour les
    agents d'images, les leçons générales qui parlent d'images (et celles marquées « controle » pour leurs contrôles)."""
    images = agent in AGENTS_IMAGES
    siennes = {agent, *ALIAS.get(agent, ())}
    communes = {"tous", "controle"} if images and controle else {"tous"} if images else set()
    textes = [r["regle"] for r in _lire(LECONS, {}).get("regles", []) if isinstance(r, dict) and r.get("regle")
              and (r.get("pour") in siennes
                   or (r.get("pour", "tous") in communes and MOTS_IMAGE.search(r["regle"])))]
    if not textes:
        return ""
    tete = ("Points de vigilance tirés des vidéos passées : ils S'AJOUTENT à tes règles et ne les assouplissent jamais."
            if controle else "Leçons tirées des vidéos passées (à respecter absolument) :")
    while len(textes) > 1 and len(tete + "\n- " + "\n- ".join(textes)) > 2000:
        textes.pop(0)  # trop long : les plus ANCIENNES d'abord
    return (tete + "\n- " + "\n- ".join(textes))[:2000]


AGENTS_SUJETS = {"veilleur", "veilleur_long", "programmateur", "programmateur_long", "programmateur_satellite"}


def gel_sujets(cfg: dict | None = None) -> dict:
    """Cap des sujets figé (Anthony, 01/12 : sujets très connus des Français, pas de niche au début).
    Renvoie la section gel_sujets de config.yaml tant qu'elle est active (jusqu_au inclus), sinon {}."""
    import datetime as dt

    try:
        if cfg is None:
            from .config import load_config

            cfg = load_config()
        g = cfg.get("gel_sujets") or {}
        fin = dt.date.fromisoformat(str(g.get("jusqu_au")))
    except Exception:  # noqa: BLE001
        return {}
    return g if dt.date.today() <= fin else {}


def regle_de_sujet(r: dict) -> bool:
    """Vrai si la règle change le CHOIX des sujets (agent de sujets visé, ou « privilégier / éviter … sujets »)."""
    if str(r.get("pour", "")) in AGENTS_SUJETS:
        return True
    t = str(r.get("regle", "")).lower()
    return bool(re.search(r"(choi\w*|privil[ée]gi\w*|[ée]vit\w*|priorit\w*|favoris\w*|mise?r? sur|cibl\w*)"
                          r"[^.]{0,50}\b(sujets?|th[èe]mes?|niches?|th[ée]matiques?)\b", t)
                or re.search(r"\b(sujets?|th[èe]mes?|niches?)\b[^.]{0,30}(à privilégier|à éviter|porteurs?|"
                             r"qui marchent)", t))


def regle_duree_short(texte: str) -> bool:
    """Vrai si la règle fixe une DURÉE de Short. Anthony décide de cette durée (29/11 : 1 minute ; 02/12 : retour à ~40 s
    après 41, 9 et 0 vue pour les 3 Shorts de 60 s et plus) : un agent ne peut pas l'écrire au carnet (l'autopsie du
    30/11 avait ajouté « viser 35 à 45 s » à partir d'un seul Short de moins de 24 h). Seul le Statisticien tranche, sur
    l'expérience shorts_duree, ou Claude / Anthony (source humaine : filtre non appliqué). Audit 02/12 : « durer » et
    « 1 min » passaient ; une règle sur les vidéos LONGUES (« ne pas dépasser 90 s d'introduction ») est bloquée à tort."""
    t = texte.lower()
    if "longue" in t and "short" not in t:
        return False
    secondes = [int(x) for x in re.findall(r"\b(\d{2})\s*(?:s\b|sec)", t)]
    minutes = bool(re.search(r"\b\d+\s*min(?:ute)?s?\b|\bune minute\b", t))
    parle_short = "short" in t
    parle_duree = bool(re.search(r"dur[ée]e|\bdur(?:e|er|ent|ant)\b|maximum|\bmax\b|dépasser|entre \d", t))
    if minutes and parle_short:
        return True
    return (parle_duree and any(10 <= x <= 99 for x in secondes)) or (parle_short and any(20 <= x <= 99 for x in secondes))


def ajouter_lecons(regles: list, source: str) -> int:
    """Ajoute des règles au carnet (sans doublon). Renvoie le nombre de règles nouvelles."""
    import datetime as dt

    from difflib import SequenceMatcher

    base = _lire(LECONS, {"regles": []})
    connues = {r.get("regle", "").strip().lower() for r in base["regles"]}

    def deja(texte: str) -> bool:  # même règle reformulée à peine (ex. « … 3 premières secondes. » en double)
        t = texte.strip().lower()
        return any(t == c or SequenceMatcher(None, t, c).ratio() >= 0.85 for c in connues)

    n = 0
    humain = any(x in source.lower() for x in ("claude", "anthony"))
    gel = {} if humain else gel_sujets()
    for r in regles or []:
        if isinstance(r, str):
            r = {"regle": r}
        if not isinstance(r, dict) or not r.get("regle") or deja(r["regle"]):
            continue
        # Anthony, 01/12 : cap des sujets figé jusqu'au bilan du 14/12 (sujets très connus, pas de niche) ;
        # seuls Claude ou Anthony peuvent le changer pendant ce temps
        if gel and regle_de_sujet(r):
            log(f"  ↪ règle refusée (choix des sujets figé jusqu'au {gel.get('jusqu_au')}) : {r['regle'][:90]}")
            continue
        # Anthony, 30/11 : « pour le moment on teste 1 min ou plus, après le Statisticien fera ses choix »
        # → seul le Statisticien (verdict sur 3 vidéos assez âgées de chaque côté), Claude ou Anthony décident.
        if not any(x in source.lower() for x in ("statisticien", "claude", "anthony")) and regle_duree_short(r["regle"]):
            log(f"  ↪ règle refusée (durée des Shorts : décision d'Anthony, ~40 s depuis le 02/12) : {r['regle'][:90]}")
            continue
        r.setdefault("pour", "tous")
        r.update(depuis=dt.date.today().isoformat(), source=source)
        base["regles"].append(r)
        connues.add(r["regle"].strip().lower())
        n += 1
    base["regles"] = base["regles"][-60:]
    sur_disque(LECONS).write_text(json.dumps(base, ensure_ascii=False, indent=2), encoding="utf-8")
    return n


def formats_prioritaires(longue: bool) -> list[str]:
    """Formats que le bilan de la semaine met en avant (data/strategie.json)."""
    v = _lire(STRATEGIE, {}).get("formats_prioritaires_longue" if longue else "formats_prioritaires_short") or []
    return [str(x) for x in v] if isinstance(v, list) else [str(v)]


def serie(cfg: dict, format_id: str, longue: bool) -> str:
    formats = cfg["longue"]["formats"] if longue else cfg["strategie"]["formats"]
    return next((f.get("serie", "") for f in formats if f["id"] == format_id), "")


def bloc_identite(cfg: dict) -> str:
    i = cfg.get("identite") or {}
    g = i.get("gardien") or {}
    return (f"Chaîne : {i.get('chaine', '')} — {i.get('promesse', '')}\n{i.get('regard', '')}\n"
            f"Présentateur : {g.get('nom', '')}. {g.get('role', '')}")


def algorithme_texte(cfg: dict, pour: str = "tous") -> str:
    """Consignes de l'Expert algorithme YouTube destinées à cet agent (30/11). Vide si absentes ou périmées."""
    try:
        c = cfg.get("algorithme") or {}
        if not c.get("actif", True) or not c.get("consignes_aux_agents", True):
            return ""
        from .algorithme import consignes_texte

        # les contrôles ne reçoivent QUE leurs points de vigilance, jamais les consignes générales
        proches = {pour} if pour == "controles" else {pour, "tous", *ALIAS.get(pour, ())}
        return consignes_texte(pour, proches, int(c.get("consignes_valables_jours", 14)))
    except Exception:  # noqa: BLE001
        return ""


def contexte_agents(cfg: dict, pour: str = "tous") -> str:
    """Identité + stratégie de la semaine + principes des concurrents + consignes du Stratège sur l'algorithme."""
    morceaux = [bloc_identite(cfg), lecons_texte(pour), strategie_texte(), connaissances_texte(pour),
                algorithme_texte(cfg, pour)]
    return "\n\n".join(m for m in morceaux if m)
