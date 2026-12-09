"""Exigences YouTube (07/12, Anthony : « soyons vigilants sur les exigences YouTube… ne pas être démonétisé »).

Barrières de CODE, gratuites. Les règles officielles sont résumées dans data/connaissances/exigences_youtube.md :
- un contrôle qui n'a pas pu tourner n'est pas un feu vert : la vidéo reste en privé jusqu'au contrôle de Claude ;
- le Gardien, personnage fictif, ne prétend jamais détenir une preuve ;
- les titres ne sortent pas tous du même moule (« contenu répétitif ») ;
- le vérificateur lit le passage de Wikipédia qui parle du fait, pas seulement l'introduction."""
from __future__ import annotations

import re
import unicodedata


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or "").replace("’", "'"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


# ---------------------------------------------------------------------------------------------- retenue avant sortie
def avis_publier(qa: dict) -> bool:
    """« publier » du contrôle final, même écrit en toutes lettres (« false », « non »)."""
    v = (qa or {}).get("publier", True)
    if isinstance(v, str):
        return v.strip().lower() not in ("false", "faux", "non", "no", "0")
    return v is None or bool(v)


# 09/12 (Anthony : le Short Concorde est sorti avec des images sans rapport et un faux avion ; « une raison de ban de la
# chaîne et de décrédibilisation ») : phrases creuses, sans fait vérifiable. Une seule suffit à retenir la vidéo.
_MOLLES = (
    r"peut parfois", r"peuvent parfois", r"peut arriver", r"de maniere exceptionnelle", r"s'est deroule avec succes",
    r"s'est bien deroule", r"on dit que", r"il se dit que", r"certains pensent", r"certains disent", r"beaucoup pensent",
    r"histoire fascinante", r"histoire incroyable", r"incroyable mais vrai", r"tu ne devineras jamais",
    r"un evenement historique", r"un vol d'essai historique", r"vol d'essai supersonique", r"d'une maniere ou d'une autre",
    r"quelque part", r"a un moment donne", r"de nombreux (?:experts|historiens|specialistes)", r"selon certains",
)


def phrases_molles(phrases: list[str] | None) -> list[str]:
    """Phrases vagues qui n'apportent aucun fait (conditionnel mou, « certains disent », « succès » sans rien dire)."""
    out = []
    for p in phrases or []:
        plat = _plat(p)
        if any(re.search(m, plat) for m in _MOLLES):
            out.append(str(p))
    return out


def durcir_controle(qa: dict, nb_captures: int, max_ambiance: int) -> dict:
    """09/12 : le contrôle final doit DÉCRIRE chaque capture (par_capture). Sans description complète, le contrôle n'est
    pas rendu ; une capture « hors_sujet » est remplacée et plafonne la note à 6 ; trop d'images « ambiance » plafonne à 8."""
    qa = dict(qa or {})
    if qa.get("ia_impossible"):
        return qa
    lignes = [x for x in qa.get("par_capture") or [] if isinstance(x, dict)]
    if len(lignes) < nb_captures:
        qa["ia_impossible"] = True
        qa["problemes"] = list(qa.get("problemes") or []) + ["contrôle final sans description de chaque capture"]
        return qa
    hors = [x.get("n") for x in lignes if _plat(x.get("lien_sujet")) .startswith("hors")]
    hors = [n for n in hors if str(n).isdigit()]
    ambiance = sum(1 for x in lignes if _plat(x.get("lien_sujet")).startswith("ambiance"))
    if hors:
        qa["captures_hors_sujet"] = sorted({int(n) for n in hors} | {int(n) for n in captures_hors_sujet(qa) if str(n).isdigit()})
        qa["captures_fautives"] = sorted({int(n) for n in qa["captures_hors_sujet"]}
                                         | {int(n) for n in (qa.get("captures_fautives") or []) if str(n).isdigit()})
        qa["publier"] = False
        qa["note"] = min(float(qa.get("note") or 0), 6)
        qa["problemes"] = list(qa.get("problemes") or []) + [f"capture(s) {hors} sans rapport avec le sujet"]
    if ambiance > max_ambiance:
        qa["note"] = min(float(qa.get("note") or 0), 8)
        qa["problemes"] = list(qa.get("problemes") or []) + [f"trop d'images d'ambiance ({ambiance} sur {nb_captures})"]
    return qa


def captures_hors_sujet(qa: dict | None) -> list:
    """Captures que le contrôle final juge sans rapport avec le sujet (liste vide si aucune)."""
    v = (qa or {}).get("captures_hors_sujet") or []
    return v if isinstance(v, list) else [v]


def motifs_retenue(cfg: dict | None, date_jour: str, qa: dict | None, monet: dict | None, faits: dict | None, *,
                   longue: bool, phrases: list[str] | None = None) -> list[str]:
    """Raisons de garder la vidéo en PRIVÉ jusqu'au contrôle de Claude. Liste vide = elle peut sortir."""
    qa, monet, faits = qa or {}, monet or {}, faits or {}
    motifs = [texte for present, texte in (
        (qa.get("ia_impossible"), "contrôle final IA impossible"),
        (monet.get("impossible"), "contrôle monétisation impossible"),
        (faits.get("impossible"), "vérification des faits impossible"),
        (faits.get("premisse_douteuse"), "événement central non confirmé par les sources"),
        (faits.get("preuve_inventee"), "preuve inventée restée dans le texte"),
        (faits.get("texte_vide"), "texte largement réécrit à la vérification (risque de texte creux)"),
    ) if present]
    note = qa.get("note")  # 08/12 (Anthony) : « parfaite ou on ne la sort pas »
    if isinstance(note, (int, float)) and note < 9:
        motifs.append(f"contrôle final : {note:g}/10, pas assez bon pour sortir sans relecture")
    hors = captures_hors_sujet(qa)
    if hors:
        motifs.append(f"images sans rapport avec le sujet (captures {', '.join(str(x) for x in hors)})")
    molles = phrases_molles(phrases)
    if molles:
        motifs.append(f"phrase(s) vague(s) sans fait : « {molles[0][:60]} »")
    ctl = (cfg or {}).get("controle_publication") or {}
    dates = ctl.get("dates_relecture") or []
    if longue and date_jour in [str(d) for d in dates]:
        motifs.append("relecture demandée avant publication")
    # 09/12 (Anthony) : AUCUNE vidéo ne sort sans la relecture de Claude (images une par une, voix off phrase par phrase)
    if ctl.get("relecture_claude_toutes"):
        motifs.append("relecture de Claude obligatoire avant toute sortie")
    return motifs


# ---------------------------------------------------------------------------------------------- preuves inventées
_DIT = r"[^.!?]*?\b(?:prouv|montr|revel|confirm|attest|demontr|disent|dit\b)"
_PREUVE = re.compile(
    r"\bj'ai (?:retrouve|decouvert|exhume|consulte|depouille|mis la main sur|sorti des archives)"
    r"|\b(?:mes|mon|ma) (?:propres? )?(?:registres?|dossiers?|archives?|documents?|rapports?|preuves?|notes?|releves?)\b"
    + _DIT + r"|\bdans mes (?:archives|dossiers|registres)\b" + _DIT
    # 08/12 : « regarde bien ce croquis officiel » alors que personne ne garantit l'image affichée (longue Orsay :
    # un plan des dossiers Epstein). La voix ne désigne jamais un document à l'écran.
    + r"|\bregard(?:e|ez) (?:bien )?(?:ce|cette|ces) (?:croquis|documents?|photos?|photographies?|cliches?|images?|"
      r"lettres?|cartes?|dessins?|schemas?|rapports?|registres?|signatures?|plans? (?:officiel|original|signe|d'epoque))"
      r"|\bvoici (?:le|la|les|ce|cette|ces) (?:croquis|documents?|photos?|photographies?|cliches?|lettres?|dessins?|"
      r"rapports?|registres?|signatures?)\b")


def preuve_inventee(phrase: str) -> bool:
    """Phrase où le narrateur fictif prétend détenir ou avoir trouvé une preuve."""
    return bool(_PREUVE.search(_plat(phrase)))


def retirer_preuves(phrases: list[str], minimum: int) -> tuple[list[str], bool]:
    """Retire ces phrases tant qu'il en reste assez. Renvoie (phrases, il_en_reste)."""
    propres = [p for p in phrases if not preuve_inventee(p)]
    if len(propres) == len(phrases):
        return phrases, False
    if len(propres) >= minimum:
        return propres, False
    return phrases, True


# ---------------------------------------------------------------------------------------------- titres variés
def _deux_points(titre: str) -> bool:
    return bool(re.match(r"^[^:?!.]{2,45}\s?:\s", titre or ""))


def titres_recents(histo: list[dict], type_: str, n: int = 6) -> list[str]:
    """Derniers titres de ce type, du plus ancien au plus récent."""
    return [h["titre"] for h in histo if h.get("type") == type_ and h.get("titre")
            and h.get("statut") in ("publiee", "programmee", "fabriquee")][-n:]


def titre_repete(titre: str, recents: list[str]) -> str:
    """Pourquoi ce titre ressemble trop aux précédents ; vide s'il est assez différent."""
    from .agents_plus import mot_de_promesse

    derniers = [x for x in recents if x][-3:]
    if _deux_points(titre) and len(derniers) >= 2 and all(_deux_points(x) for x in derniers[-2:]):
        return "même construction « Sujet : accroche » que les deux titres précédents"
    if mot_de_promesse(titre) and any(mot_de_promesse(x) for x in derniers):
        return "mot de révélation (« secret », « caché »…) déjà utilisé dans les derniers titres"
    return ""


def consigne_variete(histo: list[dict], type_: str) -> str:
    recents = titres_recents(histo, type_)
    if not recents:
        return ""
    return ("\n\nDerniers titres de la chaîne (YouTube retire les revenus aux chaînes dont les vidéos sortent du même "
            "moule) :\n" + "\n".join(f"- {t}" for t in recents)
            + "\nLe nouveau titre garde les mots recherchés au début mais change de construction (question, "
              "affirmation, chiffre, date…) : pas la forme « Sujet : accroche » avec deux-points si les deux précédents "
              "l'avaient, et pas « secret » ni « caché » si un des trois derniers les utilisait.")


# ---------------------------------------------------------------------------------------------- sources à relire
def passages_utiles(texte: str, requete: str, maxi: int = 9000) -> str:
    """Introduction + les paragraphes de l'article qui parlent du fait demandé (les mots rares comptent plus)."""
    paras = [p.strip() for p in re.split(r"\n+", texte or "") if p.strip()]
    if not paras:
        return ""
    plats = [_plat(p) for p in paras]
    mots = set(re.findall(r"[a-z]{4,}|\d{3,4}", _plat(requete)))
    freq = {m: sum(1 for q in plats if m in q) for m in mots}

    def score(i: int) -> float:
        return sum((3 if m.isdigit() else 1) / freq[m] for m in mots if freq[m] and m in plats[i])

    intro = paras[0][:1800]
    gardes, total = [], len(intro)
    for i in sorted(range(1, len(paras)), key=lambda i: -score(i)):
        if not score(i):
            break
        if total + len(paras[i]) + 2 <= maxi:
            gardes.append(i)
            total += len(paras[i]) + 2
    return "\n\n".join([intro] + [paras[i] for i in sorted(gardes)])
