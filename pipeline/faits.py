"""Contrôle DÉTERMINISTE du texte (11/12, Anthony : « à chaque erreur… audit du code et tu corriges tout ; à terme tout
devra être 100 % fiable dès le début »).

Refus de Claude du 09 au 11/12 : chiffres faux (« vingt ans de service » pour 27, « 3 h 20 de combat », « des milliers
de maisons » pour 120), phrases sans aucun fait, scènes inventées, phrases en double entre deux chapitres. Le
vérificateur (un LLM) les laissait passer. Ces règles, en code, ne dépendent d'aucun modèle :
- chaque nombre de la voix off figure dans les SOURCES fournies (article Wikipédia complet + actualités) ; s'il porte une
  unité (ans, heures, mètres, mois de l'année, Mach…), la source porte le même nombre avec la même unité ;
- « des milliers / centaines / millions de » seulement si la source emploie ce mot ;
- hors accroche, question et appel final, chaque phrase porte un fait précis : chiffre, date ou nom propre ;
- aucune scène reconstituée ni attribution vague (« imagine la scène », « il est minuit », « selon certains ») ;
- aucune phrase en double."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

from . import exigences


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or "").replace("’", "'").replace("‑", "-"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


# ---------------------------------------------------------------------------------------------- nombres
_UNITES = {
    "an": "an", "ans": "an", "annee": "an", "annees": "an",
    "h": "h", "heure": "h", "heures": "h",
    "min": "min", "minute": "min", "minutes": "min",
    "seconde": "s", "secondes": "s",
    "m": "m", "metre": "m", "metres": "m", "km": "km", "kilometre": "km", "kilometres": "km", "kmh": "km/h",
    "cm": "cm", "centimetre": "cm", "centimetres": "cm", "mm": "mm",
    "t": "t", "tonne": "t", "tonnes": "t", "kg": "kg", "kilo": "kg", "kilos": "kg", "kilogramme": "kg",
    "kilogrammes": "kg",
    "%": "%", "pourcent": "%",
    "jour": "j", "jours": "j", "semaine": "sem", "semaines": "sem", "siecle": "siecle", "siecles": "siecle",
    "euro": "eur", "euros": "eur", "eur": "eur", "dollar": "usd", "dollars": "usd",
    "degre": "deg", "degres": "deg",
    "pied": "ft", "pieds": "ft", "noeud": "kt", "noeuds": "kt",
}
_MOIS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre",
         "decembre")
for _m in _MOIS:
    _UNITES[_m] = _m

_MOTS_NB = {
    "zero": 0, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
    "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16, "vingt": 20, "vingts": 20,
    "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100, "cents": 100, "mille": 1000,
    "un": 1, "une": 1,
}
_MULT = {"million": 10 ** 6, "millions": 10 ** 6, "milliard": 10 ** 9, "milliards": 10 ** 9}
_VAGUES = ("dizaines", "centaines", "milliers", "millions", "milliards")

# la ponctuation est un jeton : une unité n'est jamais cherchée au-delà (« En 2003, c'est la fin » ≠ « 2003 °C »)
_JETON = re.compile(r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?|%|[a-z]+(?:-[a-z]+)*|[.,;:!?()«»]")
_ROMAINS = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def _romain(r: str) -> int:
    total = 0
    for a, b in zip(r, r[1:] + " "):
        v = _ROMAINS[a]
        total += -v if b != " " and _ROMAINS.get(b, 0) > v else v
    return total


def _canon(v: float) -> str:
    return f"{v:.6f}".rstrip("0").rstrip(".")


def _valeur_chiffres(tok: str) -> float:
    t = re.sub(r"[   ]", "", tok).replace(",", ".")
    return float(t)


def _atomes(tok: str) -> list[str] | None:
    """« vingt-et-un » → [vingt, un] ; None si le jeton n'est pas un nombre écrit en lettres."""
    parties = [p for p in tok.split("-") if p != "et"]
    if not parties or any(p not in _MOTS_NB for p in parties):
        return None
    return parties


def _valeur_atomes(parties: list[str]) -> float:
    """[trois, cents] → 300, [deux, cent, mille] → 200 000, [mille, neuf, cent, soixante, neuf] → 1969,
    [quatre, vingt, dix] → 90."""
    total, courant = 0, 0
    for p in parties:
        n = _MOTS_NB[p]
        if n == 1000:
            total += max(courant, 1) * 1000
            courant = 0
        elif n == 100:
            courant = (courant // 100) * 100 + max(courant % 100, 1) * 100 if courant % 100 else max(courant, 1) * 100
        elif p in ("vingt", "vingts") and courant % 100 == 4:  # quatre-vingt(s)
            courant += 76
        else:
            courant += n
    return float(total + courant)


def _valeur_mots(tok: str) -> float | None:
    """« vingt-sept » → 27, « quatre-vingt-dix » → 90 ; None si ce n'est pas un nombre (« un » seul = article)."""
    a = _atomes(tok)
    if a is None or a in (["un"], ["une"]):
        return None
    return _valeur_atomes(a)


def _jetons(texte: str) -> list[str]:
    t = _plat(texte).replace("km/h", "kmh").replace("pour cent", "pourcent").replace("°", " degres ")
    t = re.sub(r"\b(?:qu|[cdjlmnst])'", " ", t)  # élisions : « c'est », « d'or », « t'imagines » ne sont pas des unités
    # siècles en chiffres romains : « XVIe siècle » = « 16e siècle »
    t = re.sub(r"\b([ivxlc]+)(?:e|eme|er)\b(?=\s+(?:et\s+[ivxlc]+(?:e|eme)\s+)?siecles?)",
               lambda m: m.group(0) if m.group(1) in ("l", "c") else str(_romain(m.group(1))), t)  # « le siècle »
    t = re.sub(r"(\d)(er|e|eme)\b", r"\1", t)  # 1er, 2e
    t = re.sub(r"(\d)\s?h\s?(\d{2})\b", r"\1 h \2", t)
    t = re.sub(r"(\d)(h|m|km|kg|t|cm|mm|min)\b", r"\1 \2", t)
    return _JETON.findall(t)


def _nombres(texte: str) -> list[tuple[str, str | None, int]]:
    """[(valeur canonique, unité ou None, position)] dans l'ordre du texte. « Mach 2,04 » → unité « mach »."""
    toks = _jetons(texte)
    out = []
    i = 0
    while i < len(toks):
        tok = toks[i]
        val = None
        if tok[0].isdigit():
            val = _valeur_chiffres(tok)
            j = i + 1
        else:
            # suite de mots-nombres (« trois cents », « deux cent mille », « trente et un »)
            j, atomes = i, []
            while j < len(toks):
                a = _atomes(toks[j])
                if a is None:
                    if toks[j] == "et" and atomes and j + 1 < len(toks) and _atomes(toks[j + 1]):
                        j += 1
                        continue
                    break
                if not atomes and a in (["un"], ["une"]):
                    break  # article
                atomes += a
                j += 1
            if atomes:
                val = _valeur_atomes(atomes)
        if val is None:
            i += 1
            continue
        if j < len(toks) and toks[j] in _MULT:
            val *= _MULT[toks[j]]
            j += 1
        unite = None
        if i > 0 and toks[i - 1] == "mach":
            unite = "mach"
        else:
            for k in range(j, min(j + 2, len(toks))):  # « 27 ans », « 18 000 metres d'altitude », « 2 mars »
                if toks[k] in _UNITES:
                    unite = _UNITES[toks[k]]
                    break
                if toks[k] not in ("de", "d"):
                    break
        canon = _canon(val)
        if unite == "h" and k + 1 < len(toks) and re.fullmatch(r"[0-5]\d", toks[k + 1]):
            # « 3 h 30 » est UNE durée : « en 3 heures » ne la confirme pas (Short Concorde refusé le 11/12)
            canon, j = f"{canon}:{toks[k + 1]}", k + 2
        out.append((canon, unite, i))
        i = max(j, i + 1)
    return out


def _index_source(sources: str) -> dict[str, set]:
    """valeur → unités vues à côté dans la source (None = nombre seul)."""
    idx: dict[str, set] = {}
    toks = _jetons(sources)
    for val, unite, pos in _nombres(sources):
        s = idx.setdefault(val, set())
        s.add(unite)
        # unité un peu plus loin (« 27 années de service », « 18 300 m (60 000 pieds) »)
        for k in range(pos + 1, min(pos + 6, len(toks))):
            if toks[k] in _UNITES:
                s.add(_UNITES[toks[k]])
    return idx


def nombres_absents(phrases: list[str], sources: str) -> list[str]:
    """Défauts « nombre absent des sources » (liste vide = tout est sourcé)."""
    if not (sources or "").strip():
        return ["aucune source disponible pour vérifier les chiffres"]
    idx = _index_source(sources)
    src = _plat(sources)
    out = []
    annee = datetime.now().year
    for n, p in enumerate(phrases or [], 1):
        plat = _plat(p)
        toks = _jetons(p)
        for mot in _VAGUES:
            if re.search(rf"\bdes {mot} d", plat) and mot not in src:
                out.append(f"phrase {n} : « des {mot} de » ne figure pas dans les sources (donne le chiffre exact)")
        for val, unite, pos in _nombres(p):
            v = float(val.split(":")[0])
            if unite is None and v <= 12 and v == int(v):
                continue  # « deux pilotes », « trois zones » : trop courant pour être vérifié ainsi
            if unite == "an" and toks[max(0, pos - 3):pos] == ["il", "y", "a"] and any(
                    _canon(annee - v + d) in idx for d in (-1, 0)):
                continue  # « il y a 462 ans » : calculé depuis une année des sources
            if val not in idx:
                out.append(f"phrase {n} : le nombre {val}{' ' + unite if unite else ''} n'est pas dans les sources")
            elif unite and unite not in idx[val] and not (1000 <= v <= 2100 and unite in _MOIS):
                out.append(f"phrase {n} : « {val} {unite} » ne figure pas dans les sources (le nombre y est, "
                           f"mais pas avec cette unité)")
    return out


# ------------------------------------------------------------------------------- affirmations sans appui dans les sources
# 17/12 (Anthony : « dès que des phrases ne sont pas exactes ou pertinentes, tu corriges et mets à jour le code ») :
# « six obus par mètre carré » (calcul du modèle, et 6 est trop petit pour le contrôle des nombres), « empêche tout
# patinage », « pour la première fois », « la voiture préférée des indépendantistes corses » : coupées à la main.
_ABSOLUS = {
    "pour la premiere fois": r"premiere fois",
    "totalement": r"totalement",
    "empeche tout": r"empeche",
    "prefere des": r"prefere",
    "preferee des": r"prefere",
    "a son propre compte": r"propre compte",
    "jamais vu": r"jamais vu",
    # 25/12 (Short General Sherman) : « l'organisme le plus imposant » est contesté (champignon Armillaria, Pando) : jamais
    r"(?:organisme|etre vivant)(?: vivant)? le plus (?:imposant|grand|gros|lourd|volumineux)": r"(?!x)x",
    # 26/12 (longue Galette) : « à la guillotine », « condamnation à mort » pour avoir commandé un gâteau
    r"guillotine[esr]{0,2}": r"guillotin",
    r"(?:condamnation|condamnee?s?|punie?s?|peine) (?:a|de) mort":
        r"(?:condamnation|condamne\w*|puni\w*|peine)\s+(?:\w+\s+)?(?:a|de) mort",
}
# 26/12 : « L'historien Tacite rapporte que ce tirage au sort désignait un esclave » : ce qu'on prête à un auteur nommé
# doit se lire près de son nom dans les sources
_AUTEUR = r"(?:l'historien(?:ne)?|le chroniqueur|l'ecrivain|le philosophe|le poete|le naturaliste)"
_NOM = r"([a-z][a-z'-]+(?:\s+[a-z][a-z'-]+){0,2}?)"
_ATTRIBUTIONS = (
    re.compile(rf"\b{_AUTEUR}\s+(?:(?:romaine?|grecque?|latine?|francaise?)\s+)?{_NOM}\s+(?:nous\s+)?"
               r"(?:rapporte|raconte|ecrit|affirme|note|decrit|mentionne|temoigne)\b(.*)"),
    re.compile(rf"\b(?:selon|d'apres)\s+{_AUTEUR}\s+{_NOM}\s*,(.*)"),
)
_VIDES = {"comme", "cette", "leurs", "avait", "etait", "ainsi", "alors", "apres", "avant", "entre", "depui", "penda",
          "chaqu"}
_PAR = re.compile(r"\b(\d+(?:[.,]\d+)?|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze)\s+(?:[a-z'-]+\s+){0,2}?"
                  r"par\s+(metre carre|m2|hectare|kilometre carre|km2|seconde|minute|heure|jour|habitant)\b")
_CHIFFRES = {m: str(i) for i, m in enumerate("deux trois quatre cinq six sept huit neuf dix onze douze".split(), 2)}


def affirmations_sans_appui(phrases: list[str], sources: str) -> list[str]:
    """Ratios calculés par le modèle et formules absolues que les sources ne disent pas. Sans source : rien (déjà bloqué)."""
    if not (sources or "").strip():
        return []

    def ratios(t: str) -> set[tuple[str, str]]:
        return {(_CHIFFRES.get(n, n.replace(",", ".")), {"m2": "metre carre", "km2": "kilometre carre"}.get(u, u))
                for n, u in _PAR.findall(t)}

    src = _plat(sources)
    connus = ratios(src)
    out = []
    for n, p in enumerate(phrases or [], 1):
        plat = _plat(p)
        for val, unite in sorted(ratios(plat) - connus):
            out.append(f"phrase {n} : « {val} par {unite} » ne figure pas dans les sources (aucun calcul : le chiffre "
                       f"de la source ou rien)")
        for formule, appui in _ABSOLUS.items():
            m = re.search(rf"\b(?:{formule})\b", plat)
            if m and not re.search(appui, src):
                out.append(f"phrase {n} : affirmation « {m.group(0)} » que les sources ne disent pas (retire-la)")
        out += _attribution_sans_appui(n, plat, src)
    return out


def _attribution_sans_appui(n: int, plat: str, src: str) -> list[str]:
    """Auteur nommé : au moins la moitié des mots pleins de ce qu'on lui prête se lit près de son nom."""
    for motif in _ATTRIBUTIONS:
        m = motif.search(plat)
        if not m:
            continue
        nom = m.group(1).split()[-1]
        blocs = re.split(r"(?<=[.!?])\s+|\n+", src)
        pres = " ".join(" ".join(blocs[max(0, i - 1):i + 2]) for i, b in enumerate(blocs)
                        if re.search(rf"\b{re.escape(nom)}\b", b))
        mots = {w[:5] for w in re.findall(r"[a-z]{5,}", m.group(2))} - _VIDES
        lus = sum(1 for w in mots if re.search(rf"\b{w}", pres))
        if not pres or 2 * lus < len(mots):
            return [f"phrase {n} : ce qui est prêté à « {nom} » ne se lit pas dans les sources (retire l'auteur et le détail)"]
    return []


def titres_prudents(chapitres: list[dict], sources: str) -> None:
    """26/12 : « Le gâteau de la guillotine » : un titre de chapitre ne promet que ce que les sources disent."""
    for c in chapitres:
        if affirmations_sans_appui([str(c.get("titre") or "")], sources):
            c["titre"] = "La suite de l'histoire"


# ---------------------------------------------------------------------------------------------- phrases sans fait
_DEBUTS = {"le", "la", "les", "un", "une", "des", "il", "elle", "ils", "elles", "on", "ce", "cet", "cette", "ces",
           "mais", "et", "pourtant", "alors", "puis", "ensuite", "aujourd'hui", "aujourd", "en", "a", "au", "aux",
           "dans", "pour", "par", "sur", "sous", "avec", "sans", "son", "sa", "ses", "leur", "leurs", "chaque",
           "tout", "toute", "tous", "toutes", "personne", "rien", "aucun", "aucune", "car", "donc", "ici", "la-bas",
           "derriere", "devant", "apres", "avant", "pendant", "depuis", "quand", "lorsque", "si", "comme", "c'est",
           "c", "d", "l", "qu", "j", "n", "s", "regarde", "imagine", "abonne-toi", "abonne", "voici", "voila",
           "enfin", "finalement", "soudain", "meme", "plus", "moins", "tres", "trop", "ni", "ou", "que", "qui",
           "quoi", "dont", "pas", "jamais", "toujours", "encore", "deja", "vers", "chez", "entre", "contre", "selon"}
_NON_FAITS = {"gardien", "faits", "caches", "dieu", "histoire", "tu", "toi", "je", "nous", "vous"}


def _mots_sujet(sujet: str) -> set[str]:
    return {m for m in re.findall(r"[a-z]+", _plat(sujet)) if len(m) >= 3}


def porte_un_fait(phrase: str, sujet: str = "", sources: str = "") -> bool:
    """Chiffre, date, mois ou nom propre (autre que le sujet lui-même) dans la phrase."""
    if re.search(r"\d", phrase):
        return True
    plat = _plat(phrase)
    if any(re.search(rf"\b{m}\b", plat) for m in _MOIS):
        return True
    if any(_valeur_mots(t) is not None and t not in ("un", "une") for t in re.findall(r"[a-z]+(?:-[a-z]+)*", plat)):
        return True
    sujet_mots = _mots_sujet(sujet)
    mots = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", str(phrase).replace("’", "'"))
    # découpe sur l'apostrophe et le tiret : « d'Europe », « Saint-Exupéry »
    src_maj = set(re.findall(r"(?<=[a-zà-ÿ,;:] )([A-ZÀ-Ö][\wÀ-ÿ-]+)", sources or ""))
    for k, m in enumerate(mots):
        if not m[:1].isupper() or len(m) < 2:
            continue
        pm = _plat(m)
        if pm in _NON_FAITS or pm in sujet_mots or (k == 0 and pm in _DEBUTS):
            continue
        if k == 0 and m not in src_maj:
            continue  # majuscule de début de phrase : nom propre seulement si la source l'écrit ainsi au milieu
        return True
    return False


def phrases_sans_fait(phrases: list[str], sujet: str = "", sources: str = "") -> list[str]:
    """Phrases du milieu (ni la 1re, ni une question, ni la dernière) sans aucun fait précis."""
    out = []
    ph = list(phrases or [])
    for n, p in enumerate(ph, 1):
        if n == 1 or n == len(ph) or str(p).strip().endswith("?"):
            continue
        if not porte_un_fait(p, sujet, sources):
            out.append(f"phrase {n} : aucun fait précis (ni date, ni chiffre, ni nom propre) : « {str(p)[:70]} »")
    return out


# ---------------------------------------------------------------------------------------------- scènes inventées
_INVENTE = (
    r"imagine(?:z)? la scene", r"\bil est minuit\b", r"\ble silence regne\b", r"\bsilence de mort\b",
    r"\bodeur\b", r"\bselon certains\b", r"\bon raconte que\b",
    r"\bon dit que\b", r"\bil se dit que\b", r"\bcertains (?:pensent|disent|affirment)\b",
    r"\bde nombreux (?:experts|historiens|specialistes)\b", r"\bdes recits rapportent\b",
)
# Shorts seulement (directive 16 : « aucun conditionnel flou ») ; une longue peut exposer une hypothèse (directive 8)
_FLOU = (r"\bsoudain(?:ement)?\b", r"\baurai(?:t|ent) pu\b", r"\bse serai(?:t|ent)\b")


def scenes_inventees(phrases: list[str], depuis: int = 2, strict: bool = True) -> list[str]:
    """Scène reconstituée ou attribution vague, à partir de la phrase n° `depuis` (l'accroche peut dire « imagine »)."""
    motifs = _INVENTE + (_FLOU if strict else ())
    out = []
    for n, p in enumerate(phrases or [], 1):
        if n < depuis:
            continue
        plat = _plat(p)
        m = next((x for x in motifs if re.search(x, plat)), None)
        if m:
            out.append(f"phrase {n} : scène inventée ou source vague : « {str(p)[:70]} »")
    return out


# ---------------------------------------------------------------------------------------------- doublons
def doublons(phrases: list[str], seuil: float = 0.85) -> list[str]:
    """Phrases répétées. Deux faits parallèles aux chiffres différents (« la première fois en 1969 » / « la dernière
    fois en 2003 ») ne sont pas un doublon (3e audit 11/12)."""
    ph = [(_plat(p).strip(), n, {v for v, _, _ in _nombres(p)}) for n, p in enumerate(phrases or [], 1)]
    ph = [x for x in ph if len(x[0]) >= 20]
    out = []
    for a in range(len(ph)):
        for b in range(a + 1, len(ph)):
            if ph[a][2] != ph[b][2]:
                continue
            if SequenceMatcher(None, ph[a][0], ph[b][0]).ratio() >= seuil:
                out.append(f"phrases {ph[a][1]} et {ph[b][1]} : la même phrase répétée")
                continue
            # 24/12 (Short AZERTY : « tu réalises près de 59 % des frappes » dit deux fois, fin habillée autrement) : même
            # chiffre ET cinq mots de suite. La redite à retirer est citée en dernier, jamais la phrase d'abonnement.
            ma, mb = (re.findall(r"[a-z0-9]+", ph[i][0]) for i in (a, b))
            if ph[a][2] and SequenceMatcher(None, ma, mb).find_longest_match(0, len(ma), 0, len(mb)).size >= 5:
                i, j = (ph[b][1], ph[a][1]) if "abonne" in ph[b][0] else (ph[a][1], ph[b][1])
                out.append(f"phrases {i} et {j} : la même phrase répétée")
    return out


_MOTS_VIDES = frozenset("dans avec pour cette sont leur leurs plus mais comme sans sous entre apres avant tout tous elle elles "
                        "nous vous ainsi alors aussi donc etait avait avoir etre fait faire ses son ces qui que quoi dont est "
                        "les des une aux par sur".split())


def redites(phrases: list[str], seuil: float = 0.55, partages: int = 3) -> list[str]:
    """18/12 (longue « Appel du 18 juin » : Churchill, les 100 000 francs, le micro de la BBC dits 2 ou 3 fois sous des
    formes voisines) : deux phrases qui disent la même chose avec d'autres mots. Mots rares seulement (le nom du sujet,
    les dates, tout mot présent dans plus de 12 % des phrases sont ignorés) ; au moins `partages` mots communs et
    `seuil` du plus court. C'est la PLUS TARDIVE qui est retirée (le contrôle retire le dernier numéro cité)."""
    from collections import Counter

    jeux = [{w.rstrip("s") if len(w) > 4 else w for w in re.findall(r"[a-z0-9]{4,}", _plat(p)) if w not in _MOTS_VIDES}
            for p in phrases or []]
    freq = Counter(w for j in jeux for w in j)
    limite = max(3, 0.12 * len(jeux))
    rares = [{w for w in j if freq[w] <= limite} for j in jeux]
    # 30/12 (longue Rubik : « résolu en 20 mouvements maximum » dit à la phrase 79 puis redit à la 84) : même chiffre
    # (hors année) et 4 mots rares communs = la même idée, même si la tournure dilue le rapport
    chiffres = [{v for v, _, _ in _nombres(p) if not re.fullmatch(r"(1\d|20)\d\d", str(v))} for p in phrases or []]
    out = []
    for a in range(len(rares)):
        for b in range(a + 1, len(rares)):
            commun = len(rares[a] & rares[b])
            if (commun >= partages and min(len(rares[a]), len(rares[b])) >= 3
                    and commun / min(len(rares[a]), len(rares[b])) >= (min(seuil, 0.4) if b == a + 1 else seuil)) \
                    or (commun >= 4 and chiffres[a] & chiffres[b]):
                out.append(f"phrases {a + 1} et {b + 1} : même idée redite")
    return out


# ---------------------------------------------------------------------------------------------- accords et récapitulatif
# 20/12 (longue Chocolat refusée) : « élixir amère », « breuvage amère » (carte de chapitre à l'écran + voix) et, au
# récapitulatif, « Il s'associe en 1879 avec Henri Nestlé » : le « Il » reprenait Menier alors que le fait concernait
# Daniel Peter (autre personne, trois chapitres plus haut). Le vérificateur ne relit pas un pronom de récap.
_MASC = ("élixir|breuvage|chocolat|cacao|café|thé|sucre|sirop|remède|poison|lait|goût|parfum|arôme|procédé|secret|"
         "mélange|produit|liquide|beurre|moule|bloc|carré|geste|plat|dessert|gâteau")
_FEM_MASC = {"amère": "amer", "épicée": "épicé", "chaude": "chaud", "froide": "froid", "sucrée": "sucré",
             "douce": "doux", "fondante": "fondant", "granuleuse": "granuleux", "sèche": "sec", "noire": "noir",
             "blanche": "blanc", "grasse": "gras", "salée": "salé", "brûlante": "brûlant", "onctueuse": "onctueux",
             "parfumée": "parfumé", "amères": "amers", "épicées": "épicés", "chaudes": "chauds", "froides": "froids",
             "sucrées": "sucrés", "douces": "doux", "fondantes": "fondants", "noires": "noirs", "salées": "salés"}
_ACCORD = re.compile(rf"(?<![\w-])((?:{_MASC})s?)(\s+)({'|'.join(sorted(_FEM_MASC, key=len, reverse=True))})(?![\w-])",
                     re.IGNORECASE)


def corriger_accords(texte: str) -> str:
    """« un élixir amère » → « un élixir amer » : nom masculin suivi, sans rien entre les deux, de l'adjectif au
    féminin. « douce-amère » (trait d'union) et les noms féminins (« une boisson amère ») ne sont pas touchés."""
    def corrige(m: re.Match) -> str:
        adj = _FEM_MASC[m.group(3).lower()]
        return m.group(1) + m.group(2) + (adj.capitalize() if m.group(3)[0].isupper() else adj)

    return _sans_nom_anglais(_ACCORD.sub(corrige, texte or ""))


# 02/01 (Short Lego : « The Lego Group fabrique… » lu tel quel par la voix française, l'article de Wikipédia le nomme ainsi)
_SOCIETE_ANGLAISE = re.compile(r"(\b[Dd]e |\b[Àà] )?\bThe ([A-ZÉ][\w’'-]*) (?:Group|Company)\b")


def _sans_nom_anglais(texte: str) -> str:
    def franc(m: re.Match) -> str:
        avant = (m.group(1) or "").strip().lower()
        mot = {"de": "du", "à": "au"}.get(avant, "le")
        if m.start() == 0:
            mot = mot.capitalize()
        return f"{mot} groupe {m.group(2)}"

    return _SOCIETE_ANGLAISE.sub(franc, texte)


def fautes_accord(phrases: list[str]) -> list[str]:
    return [f"phrase {n} : accord « {m.group(1)} {m.group(3)} »" for n, p in enumerate(phrases or [], 1)
            for m in _ACCORD.finditer(p or "")]


_PRONOM = re.compile(r"^\s*(?:Il|Elle|Ils|Elles)\s")
_ANNEE = re.compile(r"\b(?:1[0-9]{3}|20[0-9]{2})\b")


def recap_pronoms(phrases: list[str], debut: int = 0) -> list[str]:
    """Dernier chapitre (récapitulatif) : une phrase qui commence par « Il/Elle », porte une année ET nomme un
    partenaire (« avec Henri Nestlé ») attribue le fait au dernier sujet nommé, pas forcément au bon. La phrase est retirée ;
    `debut` = n° (base 0) de la 1re phrase du récap dans le texte entier."""
    out = []
    for i, p in enumerate(phrases or [], 1):
        if not (_PRONOM.match(p or "") and _ANNEE.search(p)):
            continue
        if re.search(r"\b(?:avec|et|par|contre|rejoint|épouse|rencontre|affronte|associe à)\s+(?:(?:le|la|l'|les|M\.|Mme)\s*)?"
                     r"[A-ZÉÈÀ]", p):  # un lieu (« à Paris ») ne change pas de personne : seulement un partenaire nommé
            out.append(f"phrase {debut + i} : « {str(p)[:70]} » : pronom + année + nom propre dans le récapitulatif "
                       f"(le fait peut changer de personne ; nomme-la ou retire la phrase)")
    return out


_AN = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")
_RETOUR = re.compile(r"(?i)\b(avant|dès|des|déjà|auparavant|depuis|jusqu'|jadis|à l'origine|plus tôt|précédemment)\b")


def chronologie(phrases: list[str]) -> list[str]:
    """21/12 (audit textes) : le Short Peugeot 205 disait « décembre 1982 », puis « fin 1985 », puis « 24 février 1983 », puis
    « 1984 ». Entre la 2e et l'avant-dernière phrase, une année plus ancienne que la plus récente déjà citée est une faute de
    récit, sauf retour en arrière annoncé (« avant », « dès », « déjà »…, au début de la phrase ou de la précédente).
    Une seule inversion n'est PAS signalée (flash-back voulu, test_ferme) : il en faut deux."""
    out, vu = [], 0
    for n, p in enumerate(phrases or [], 1):
        if n == 1 or n == len(phrases):
            continue
        annees = [int(a) for a in _AN.findall(str(p))]
        if not annees:
            continue
        a = annees[0]
        if vu and a < vu and not _RETOUR.search(str(p)) and not _RETOUR.search(str(phrases[n - 2])):
            out.append(f"phrase {n} : « {str(p)[:70]} » : {a} après {vu} (ordre chronologique : classe ou annonce le retour en arrière)")
        vu = max(vu, a)
    # une seule inversion = souvent un retour en arrière voulu (« 2003 … puis 2000 ») : on ne réécrit qu'à partir de deux
    return out if len(out) >= 2 else []


_LIEUX = ("usine", "ville", "village", "bâtiment", "batiment", "entreprise", "société", "societe", "marque", "équipe", "equipe",
          "école", "ecole", "hôtel", "hotel", "château", "chateau", "pont", "tour", "église", "eglise", "port", "île", "ile",
          "mine", "ferme", "gare", "prison", "ligne", "route")
_CETTE = re.compile(r"^\s*(?:Cette|Ce|Cet|Ces)\s+(\w+)", re.I)


def referents(phrases: list[str]) -> list[str]:
    """21/12 : « Cette usine livre son millionième exemplaire » sans qu'aucune usine soit nommée dans la phrase d'avant.
    Seuls les noms de lieux et d'organisations sont suivis (« Cette fois », « Ce jour-là » ne sont pas concernés)."""
    out = []
    for n, p in enumerate(phrases or [], 1):
        m = _CETTE.match(str(p))
        if not m or n == 1:
            continue
        nom = m.group(1).lower()
        if nom in _LIEUX and _plat(nom)[:4] not in _plat(str(phrases[n - 2])):
            out.append(f"phrase {n} : « {str(p)[:70]} » : « {m.group(0).strip()} » ne renvoie à rien (nomme-le dans cette phrase)")
    return out


# 25/12 (Short General Sherman) : « texte trop long » avait retiré la seule phrase qui nommait l'arbre ; la voix off commençait
# par « Sa plus grosse branche » et ne disait jamais de quoi elle parlait.
_ORPHELIN = re.compile(r"(?i)^\W*(?:(?:sa|son|ses|leur|leurs)\b|(?:il|elle|ils|elles)\b(?!\s+(?:y\s+a|faut|existe|suffit)))")


def noms_du_sujet(sujet: str) -> set[str]:
    """Mots qui désignent le sujet (parenthèse ignorée), au singulier ; « POV : … » ou « Et si : … » gardent leurs mots."""
    nom = re.sub(r"\([^)]*\)", " ", str(sujet or ""))
    return {m.rstrip("s") or m for m in re.findall(r"[a-z0-9]{3,}", _plat(nom)) if m not in _MOTS_VIDES}


def nomme(phrase: str, noms: set[str]) -> bool:
    return bool(noms & {m.rstrip("s") or m for m in re.findall(r"[a-z0-9]{3,}", _plat(phrase))})


def referents_de_tete(phrases: list[str], sujet: str = "") -> list[str]:
    """La voix off d'un Short nomme son sujet, et sa 1re phrase ne renvoie pas à quelque chose qui n'a pas été dit."""
    ph, noms, out = list(phrases or []), noms_du_sujet(sujet), []
    if not ph:
        return out
    if _ORPHELIN.match(str(ph[0])):
        out.append(f"phrase 1 : « {str(ph[0])[:60]} » renvoie à rien (nomme la chose dès la 1re phrase)")
    # un sujet-phrase (satellite, « La forêt de Notre-Dame : 1 300 chênes… ») n'est pas un nom à prononcer : règle des noms courts
    if 0 < len(noms) <= 4 and not any(nomme(p, noms) for p in ph):
        out.append(f"voix off : le sujet « {sujet} » n'est jamais nommé (écris son nom dans la 1re ou la 2e phrase)")
    return out


# « sans fond vert », « sans trucage » : une négation flatteuse qu'aucune source n'établit (miniature Hunger Games du 25/12)
_SANS_PREUVE = re.compile(r"(?i)\bsans (?:abuser (?:du|des) |aucun(?:e)? )?(?:fond vert|effets? (?:speciaux|numeriques)|"
                          r"effets?\b|trucages?|images? de synthese|cgi)")


# 26/12 : « INTERDIT PAR LA LOI » sur la miniature d'une coutume : un mot pénal ne s'affiche que si la voix off le dit
_PENAL = ((r"par la loi|la loi l'interdit|illegal|hors[- ]la[- ]loi", r"\blois?\b|\billegal"),
          (r"\bprison\b", r"\bprison"), (r"guillotine", r"guillotin"),
          (r"peine de mort|condamnee?s? a mort", r"\b(?:a|de) mort\b"))


# 27/12 (Short Harry Potter : « 3 secrets cachés » à l'écran, des faits sans lien) : un nombre de secrets ou de faits
# promis à l'écran doit être annoncé un par un dans le texte (« Premier…, Deuxième…, Troisième… »)
_COMPTE_PROMIS = re.compile(r"\b([2-5]|deux|trois|quatre|cinq)\s+(?:secrets?|faits?|choses?|raisons?|details?|erreurs?|"
                            r"verites?|anecdotes?)\b")
_RANGS = (r"\bpremi(?:er|ere)\b", r"\b(?:deuxieme|second|seconde)\b", r"\btroisieme\b", r"\bquatrieme\b",
          r"\bcinquieme\b")


def compte_non_tenu(titre: str, phrases: list[str]) -> str:
    """Vide si le titre ne promet aucun compte, ou si le texte annonce chaque rang ; sinon le reproche à corriger."""
    m = _COMPTE_PROMIS.search(_plat(titre))
    if not m:
        return ""
    n = int(m[1]) if m[1].isdigit() else {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5}[m[1]]
    texte = _plat(" ".join(str(p) for p in phrases or []))
    if all(re.search(r, texte) for r in _RANGS[:n]):
        return ""
    return f"« {m[0]} » promis à l'écran : annoncer chacun (« Premier…, Deuxième… ») ou changer le titre"


def chiffre_du_titre_absent(titre: str, phrases: list[str], sujet: str = "") -> str:
    """01/01 (Short Canette) : « 670 boîtes pour 1 vélo » gardé à l'écran et sur YouTube alors que le vérificateur avait
    retiré la seule phrase des 670 canettes. Un chiffre du titre doit être DIT par la voix off (« 1 » = « un » ; le numéro
    qui fait partie du nom du sujet, « Apollo 11 », ne compte pas). Vide = titre tenu."""
    dits = {v for v, _, _ in _nombres(" . ".join(str(p) for p in phrases or []))}
    nom = {v for v, _, _ in _nombres(sujet or "")}
    for v, _, _ in _nombres(titre or ""):
        if v != "1" and v not in dits and v not in nom:
            return f"« {v} » promis par le titre : la voix off ne le dit jamais (ajouter la phrase sourcée ou changer de titre)"
    return ""


def promesse_sans_preuve(texte: str, script: str = "") -> bool:
    t, s = _plat(texte), _plat(script)
    return bool(_SANS_PREUVE.search(t)) or any(re.search(m, t) and not re.search(a, s) for m, a in _PENAL)


# ---------------------------------------------------------------------------------------------- tout
def defauts_texte(phrases: list[str], sources: str, sujet: str = "", *, sans_fait: bool = True) -> list[str]:
    """Tous les défauts du texte, dans l'ordre des phrases. Liste vide = texte conforme. `sans_fait` = règles d'un
    Short (un fait par phrase, aucun conditionnel) ; une longue garde les autres règles."""
    d = (nombres_absents(phrases, sources) + affirmations_sans_appui(phrases, sources)
         + scenes_inventees(phrases, strict=sans_fait) + doublons(phrases)
         + (redites(phrases) if not sans_fait else []))
    # phrases creuses (exigences._MOLLES) : vues AVANT la fabrication, plus seulement à l'envoi (audit 11/12)
    molles = set(exigences.phrases_molles(phrases))
    d += [f"phrase {n} : phrase vague « {str(p)[:70]} »" for n, p in enumerate(phrases or [], 1) if p in molles]
    if sans_fait:
        d += phrases_sans_fait(phrases, sujet, sources)
        d += chronologie(phrases) + referents(phrases)  # 21/12 : règles de récit d'un Short (le récap d'une longue est libre)
        d += referents_de_tete(phrases, sujet)  # 25/12
    return d


def source_pauvre(texte: str, mini_car: int = 800, mini_nombres: int = 6) -> str | None:
    """21/12 (refonte, pré-vol) : GRATUIT, avant tout appel fort. Une source sans matière (courte, ou presque sans date ni
    chiffre) ne peut pas porter 8 phrases chacune sourcée : les sujets « abandonnés par prudence » (14, 15, 19, 21/12)
    brûlaient 5-8 appels forts pour rien. Renvoie la raison, ou None si la source suffit. Seuils volontairement bas."""
    import re

    t = texte or ""
    if len(t.strip()) < mini_car:
        return f"source trop courte ({len(t.strip())} caractères, {mini_car} minimum)"
    nombres = set(re.findall(r"\d[\d\s.,]*\d|\d", t))
    if len(nombres) < mini_nombres:
        return f"source sans matière chiffrée ({len(nombres)} nombres ou dates distincts, {mini_nombres} minimum)"
    return None

