"""Anti-doublon de sujets (Anthony, 30/11 : « corrige impérativement »).

Constat : le veilleur long avait reçu le Short « Tunnel sous la Manche » dans « Déjà traités » et l'a quand même
choisi. Une consigne à l'IA ne suffit pas : ce contrôle est fait par le CODE, pour les Shorts ET les vidéos longues,
toutes vidéos confondues (un sujet déjà traité en Short est interdit en longue, et inversement).

Exceptions voulues : la bande-annonce d'une longue (format teaser) et ses Shorts satellites, qui peuvent reprendre
LEUR longue (un satellite est quand même comparé à toutes les autres vidéos, voir Pilote.satellite).
Audit 30/11 (soir) : un doublon exige un NOM PROPRE commun (mot écrit avec une majuscule dans les deux sujets, hors
noms de lieux génériques comme « Canal », « Tour », « Pont ») : « tunnel du Fréjus » n'est pas « Tunnel sous la Manche ».
"""
from __future__ import annotations

import re
import unicodedata

import requests

from .config import log as _log
from .config import mock_mode

# mots trop généraux pour distinguer deux sujets
GENERIQUES = set("""
avant apres pendant depuis entre contre comme quand dans sous sur vers chez sans pour avec leur leurs cette ces
histoire histoires secret secrets secrete cache caches cachee fait faits verite vraie vrai incroyable fou folle
mystere mysteres enfer defi epopee legende legendaire jamais toujours personne monde france francais francaise
premier premiere dernier derniere grand grande grands petit petite jour jours annee annees siecle siecles
seconde guerre mondiale moment minute minutes heure heures fin debut sujet video dossier gardien shorts short
pov immersif immersion revelation revele etait etre avoir fait faire font sont plus moins tres tout tous toute
comment pourquoi ceux celle celui quel quelle quels quelles vous votre tes ton nous notre elle elles
calvaire chaos drame tragedie catastrophe incroyable inconnue inconnu oublie oubliee oublies
mais voici voila ainsi alors enfin puis ensuite aujourd antique
face faux fausse fake derriere raconte raconter impossible destin symbole mythique pire film films serie series
emission tournage chantier chantiers construction construire construit construi invention inventeur origine origines
affaire enigme mort morts nuit ville village homme hommes femme femmes enfant enfants gens saint sainte saints
""".split())
# noms communs souvent écrits avec une majuscule dans un nom de lieu : ils ne font pas un « nom propre commun »
LIEUX_GENERIQUES = set("""
canal tour pont mont lac golfe place gare chateau palais musee cathedrale eglise abbaye port baie ile iles
boulevard avenue fort tunnel phare route nationale barrage mer ocean vallee foret grotte viaduc statue arc
""".split())
_LIAISONS = set("de du des d sous sur la le les l en a au aux".split())


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# noms propres trop courants pour désigner UN sujet à eux seuls (villes, régions, pays, mers, prénoms…)
NOMS_COURANTS = set("""
notredame napoleon bretagne normandie provence alsace lorraine bourgogne auvergne savoie corse versailles marseille
bordeaux toulouse strasbourg nantes montpellier londres berlin chicago newyork moscou venise amerique afrique asie
angleterre allemagne espagne italie russie chine egypte canada mexique bresil australie inde japon pologne belgique
suisse grece turquie europe manche seine loire rhone alpes pyrenees atlantique pacifique mediterranee ocean
charles philippe francois jacques antoine pierre guillaume victor henri louis marie jean vincent nicolas michel
paris rome lyon revolution resistance occupation liberation moyen age epoque belle prehistoire antiquite empire
commune apresguerre exposition coupe republique royaume
""".split())
NOMS_COURANTS |= {m[:-1] for m in NOMS_COURANTS if m.endswith("s") and len(m) > 4}  # comme les jetons (« versaille »)
# mots de 3 lettres écrits avec une majuscule qui ne sont pas des noms (début de titre)
_STOP3 = set("les une des son ses qui que mon ton tes nos vos pov top dix six ces sur par pas est ont aux ils toi moi lui oui non car".split())
_ROMAIN = re.compile(r"\b([A-ZÀ-Ý][\wÀ-ÿ]{2,})\s+([IVX]{1,5})\b")
_COLLES = [(re.compile(r"\b(mont)[ -](saint)[ -](?=\w)", re.I), r"\1-\2-"),  # même tout en minuscules
           (re.compile(r"\b([Mm]ont|[Ss]ainte?|[Ss]aint)[ -](?=[A-ZÀ-Ý])"), r"\1-"),
           (re.compile(r"\b(notre)[ -](dame)\b", re.I), r"\1-\2"),
           (re.compile(r"\b(tour) de (france)\b", re.I), r"\1-de-\2"),
           (re.compile(r"\b(coupe) du (monde)\b", re.I), r"\1-du-\2")]
_SEPARATEURS = re.compile(r"\s*(?::|,|;|\?|!| - | — | – |\()\s*")


def _recoller(texte: str) -> str:
    """Noms composés écrits en plusieurs mots → un seul mot (« Louis XVI », « mont Saint-Michel », « Notre Dame »)."""
    texte = texte or ""
    for rx, rep in _COLLES:
        texte = rx.sub(rep, texte)
    return _ROMAIN.sub(r"\1-\2", texte)


def _jeton(m: str, maj: bool = False) -> str | None:
    if m in GENERIQUES:
        return None
    if m.isdigit():
        return m if len(m) == 4 else None
    if len(m) == 3 and maj and m not in _STOP3:  # « Mur de Berlin » : le mot court écrit en majuscule compte
        return m
    if len(m) >= 4:
        m = m[:-1] if m.endswith("s") and len(m) > 4 else m
        return None if m in GENERIQUES else m  # « construis » → « construi » : générique aussi
    return None


def _liste(texte: str) -> list[tuple[str, bool, str, bool]]:
    """Mots caractéristiques DANS L'ORDRE : (mot, nom propre ?, mot brut, en tête de phrase ?). Un nom composé
    (« Notre-Dame », « Louis XVI », « mont Saint-Michel », « Tour de France ») compte pour UN mot, sans ses morceaux.
    Nom propre = mot écrit avec une majuscule ; texte tout en minuscules → tous ses mots comptent."""
    out = []
    texte = _recoller(texte)
    sans_maj = not any(c.isupper() for c in texte)
    trouves = list(re.finditer(r"[^\W_]+(?:-[^\W_]+)*", texte))
    bruts = [t.group(0) for t in trouves]
    for i, brut in enumerate(bruts):
        avant = texte[trouves[i - 1].end():trouves[i].start()] if i else ""
        debut = i == 0 or bool(re.search(r"[:.!?]", avant))
        # lieu + nom = UN nom propre en plus de ses morceaux (« Tunnel sous la Manche » → tunnelmanche,
        # « canal de Suez » → canalsuez ≠ « Canal du Midi », « château de Versailles » ≠ « traité de Versailles »)
        if "-" not in brut and _plat(brut) in LIEUX_GENERIQUES:
            suite = [w for w in bruts[i + 1:i + 5] if _plat(w) not in _LIAISONS][:1]
            if suite and (sans_maj or suite[0][:1].isupper()):
                n = _plat(suite[0]).replace("-", "")
                if len(n) >= 3 and n not in GENERIQUES and n not in LIEUX_GENERIQUES and not n.isdigit():
                    out.append((_plat(brut) + n, True, f"{brut} {suite[0]}", debut))
        maj = sans_maj or any(p[:1].isupper() for p in brut.split("-"))
        if "-" in brut:
            comp = _plat(brut).replace("-", "")
            if len(comp) >= 6:
                out.append((comp, maj, brut, debut))
                continue
            mot = brut.replace("-", "")  # « Pile-1 » : trop court pour un nom composé, gardé comme mot simple
        else:
            mot = brut
        # « Mondial 98 », « Mai 68 », « Été 98 » : année à 2 chiffres juste après un nom (pas « en 64 », « 40 km »)
        if mot.isdigit() and len(mot) == 2 and i and bruts[i - 1][:1].isupper() and not avant.strip():
            j = ("19" if mot >= "30" else "20") + mot
            # « France 98 » : « France » est générique, le couple nom + année est un nom propre (france1998)
            out.append((_plat(bruts[i - 1]).replace("-", "") + j, True, f"{bruts[i - 1]} {mot}", debut))
        else:
            j = _jeton(_plat(mot), mot[:1].isupper())
        if j:
            out.append((j, (maj or j.isdigit()) and j not in LIEUX_GENERIQUES, brut, debut))
    return out


def _analyse(texte: str, tete_douteuse: bool = False) -> tuple[set[str], set[str]]:
    """(mots caractéristiques, noms propres parmi eux) d'UN texte. tete_douteuse : le mot en tête de phrase n'est
    pas compté comme nom propre (titres : « Traverser la Manche : Avant vs Après »)."""
    l = _liste(texte)
    return {m for m, _, _, _ in l}, {m for m, p, _, d in l if p and not (tete_douteuse and d)}


def _tete(x: dict) -> set[str]:
    """Le cœur du sujet : ses 2 premiers mots caractéristiques avant toute ponctuation (« Le Lusitania, le Titanic
    oublié » → lusitania ; « Titanic : le Carpathia… » → titanic ; « Le vol de la Joconde » → joconde)."""
    t = _PREFIXES.sub("", str(x.get("sujet") or x.get("titre") or ""))
    t = _SEPARATEURS.split(_recoller(t).strip(), maxsplit=1)[0]
    # le lieu seul ne dit pas le sujet (« Le barrage de Malpasset » → barragemalpasset, malpasset)
    return set([m for m, _, _, _ in _liste(t) if m not in LIEUX_GENERIQUES][:2])


def _paires(x: dict) -> set[tuple[str, str]]:
    """Noms propres qui se suivent (« Gustave Eiffel », « Black Friday ») : une seule personne / chose."""
    out = set()
    for k in ("sujet", "titre", "titre_provisoire", "titre_ecran", "mots_cles"):
        l = [(m, p) for m, p, _, _ in _liste(str(x.get(k) or ""))]
        out |= {(a, b) for (a, pa), (b, pb) in zip(l, l[1:]) if pa and pb and not a.isdigit() and not b.isdigit()}
    return out


def _groupes(commun: set[str], paires: set[tuple[str, str]]) -> int:
    """Nombre de mots communs, les noms propres qui se suivent comptant pour un seul (« Gustave Eiffel » = 1)."""
    chef = {m: m for m in commun}

    def racine(m: str) -> str:
        while chef[m] != m:
            m = chef[m]
        return m
    for u, v in paires:
        if u in chef and v in chef:
            chef[racine(u)] = racine(v)
    return len({racine(m) for m in commun})


def _analyse_x(x: dict) -> tuple[set[str], set[str]]:
    """Champ par champ (audit 30/11) : un sujet écrit en minuscules garde ses noms propres même si son titre écran
    commence par une majuscule."""
    base = "sujet" if x.get("sujet") else "titre"
    out, propres = set(), set()
    for k in (base, "mots_cles"):
        o, p = _analyse(str(x.get(k) or ""))
        out |= o
        propres |= p
    # titres : le 1er mot d'une phrase n'est un nom propre que s'il l'est aussi dans le sujet (audit 30/11)
    for k in ("titre", "titre_provisoire", "titre_ecran"):
        if k == base:
            continue
        o, p = _analyse(str(x.get(k) or ""), tete_douteuse=True)
        out |= o
        propres |= p
    return out, propres


def _distinctif(m: str) -> bool:
    return not m.isdigit() and len(m) >= 6 and m not in NOMS_COURANTS


def _rare(m: str) -> bool:
    return not m.isdigit() and m not in NOMS_COURANTS


def mots(texte: str) -> set[str]:
    """Mots qui caractérisent un sujet : noms propres, lieux, objets, années (4 chiffres)."""
    return _analyse(texte)[0]


# 2e filet (30/11, soir) : le même sujet dit avec d'autres mots (« Eurotunnel » / « jonction franco-anglaise sous la
# mer ») échappe aux mots-clés. On demande à Wikipédia (gratuit, 0 requête Gemini) l'article qui correspond au sujet :
# même article = même sujet. Articles trop larges ignorés (deux sujets différents peuvent y tomber).
UA = {"User-Agent": "PiloteYouTube/2.1 (https://github.com/anth0nyhra09/pilote-youtube; contact via GitHub issues)"}
WIKI_TROP_LARGES = {"seconde guerre mondiale", "premiere guerre mondiale", "france", "paris", "histoire de france",
                    "moyen age", "antiquite", "rome antique", "histoire", "europe", "etats-unis", "royaume-uni",
                    "revolution francaise", "guerre froide", "empire romain", "egypte antique", "londres", "rome",
                    "allemagne", "italie", "espagne", "marseille", "lyon", "louis xiv", "napoleon ier",
                    "charles de gaulle", "jules cesar", "premier empire", "ancien regime", "belle epoque"}
_DEBUTS_LARGES = re.compile(r"^(liste|chronologie|histoire|annees?\b|siecle|\d)", re.I)
_CACHE: dict[str, str | None] = {}
_PREFIXES = re.compile(r"^\s*(pov|bande-annonce|teaser)\s*:\s*", re.I)
_ETAT = {"hors_service": False}
_SESSION = requests.Session()
AUCUN = "-"  # recherche faite, aucun article utilisable (gardé pour ne pas redemander)


def _requetes(texte: str) -> list[str]:
    """Requêtes Wikipédia, de la plus sûre à la plus large : d'abord les noms propres seuls, puis les mots
    caractéristiques (la recherche exige tous les mots : une phrase entière échoue)."""
    l = _liste(_PREFIXES.sub("", (texte or "").strip()))  # noms composés recollés (« Tour de France 1903 »)
    def mots_uniques(bs: list[str], n: int) -> str:
        vus: list[str] = []
        for w in " ".join(bs).split():
            if w.lower() not in [v.lower() for v in vus]:
                vus.append(w)
        return " ".join(vus[:n])

    out = []
    for r in (mots_uniques([b for _, p, b, _ in l if p], 6), mots_uniques([b for _, _, b, _ in l], 8)):
        if r and r not in out:
            out.append(r)
    nom, tete = _compose(texte)
    if nom and out and _plat(out[0]) == _plat(tete):
        out.insert(0, nom)  # « Papier bulle » avant « Papier »
    return out


def _compose(texte: str) -> tuple[str, str]:
    """23/12 : (nom complet, 1er mot) d'un nom commun composé (« Papier bulle », « Balle de golf »), dont le 1er mot n'a
    sa majuscule que parce qu'il ouvre la phrase ; sinon ('', '')."""
    nu = _PREFIXES.sub("", (texte or "").strip())
    m = nu.split()
    if 2 <= len(m) <= 5 and ":" not in nu and m[0][:1].isupper() and m[1][:1].islower():
        return nu, m[0]
    return "", ""


def _trop_court(titre: str, texte: str) -> bool:
    """L'article « Papier » ne désigne pas « Papier bulle »."""
    tete = _compose(texte)[1]
    return bool(tete) and _requetes(texte)[0] == _compose(texte)[0] and _plat(titre).strip() == _plat(tete).strip()


def _requete(texte: str) -> str:
    r = _requetes(texte)
    return r[0] if r else ""


def _chercher(q: str) -> str | None:
    """Titre du 1er article ('' si aucun) ; None si Wikipédia ne répond pas (coupe-circuit pour tout le lancement)."""
    if q not in _CACHE:
        try:
            r = _SESSION.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=(3, 5), params={
                "action": "query", "list": "search", "srsearch": q, "srlimit": 1, "format": "json"})
            res = r.json()["query"]["search"]
            _CACHE[q] = res[0]["title"] if res else ""
        except Exception as e:  # noqa: BLE001
            _ETAT["hors_service"] = True
            _log(f"  ! anti-doublon : Wikipédia indisponible ({str(e)[:80]}), mots-clés seuls pour ce lancement")
            return None
    return _CACHE[q]


def cle_wiki(texte: str) -> str | None:
    """Titre normalisé de l'article Wikipédia (fr) du sujet ; AUCUN si pas d'article utilisable ; None si Wikipédia
    ne répond pas (rien n'est gardé, et plus aucun appel pendant ce lancement : coupe-circuit)."""
    qs = _requetes(texte)
    if not qs or mock_mode() or _ETAT["hors_service"]:
        return None
    for q in qs:
        t = _chercher(q)
        if t is None:
            return None
        n = re.sub(r"\s+", " ", _plat(t)).strip()
        # audit 30/11 : un article fourre-tout ou sans rapport (« 1998 en France », « Liste de… ») ne prouve rien
        if n and n not in WIKI_TROP_LARGES and not _DEBUTS_LARGES.match(n) and (mots(t) & mots(texte)) \
                and not _trop_court(t, texte):
            return n
    return AUCUN


def _wiki(x: dict) -> str | None:
    """Clé gardée dans l'idée / l'entrée d'historique (évite de redemander). Panne → rien de gardé."""
    if not x.get("wiki"):
        w = cle_wiki(str(x.get("sujet") or x.get("titre") or ""))
        if w:
            x["wiki"] = w
    w = x.get("wiki")
    return None if w == AUCUN else w


def _texte(x: dict) -> str:
    return " ".join(str(x.get(k) or "") for k in ("sujet", "titre", "titre_provisoire", "titre_ecran"))


def traites(histo: list[dict]) -> list[dict]:
    """Vidéos qui comptent comme « déjà traitées » : tout ce qui a été publié ou programmé (Shorts, longues, même
    les Shorts exclus des analyses). Pas les essais (rien n'est publié) ni les lignes d'outils."""
    return [h for h in histo
            if h.get("type") not in ("outil", "essai_longue", "essai") and h.get("video_id")
            and h.get("video_id") != "TEST_VIDEO_ID" and h.get("format") != "teaser" and _texte(h).strip()
            # 08/12 : refusée par Claude et jamais mise en ligne = sujet toujours libre
            and not ((h.get("controle_claude") or {}).get("etat") == "refuse" and not h.get("publication"))]


def doublon_de(idee: dict, histo: list[dict]) -> dict | None:
    """Vidéo déjà faite dont l'idée est un doublon, ou None.
    Doublon = un nom propre commun ET (au moins 2 mots caractéristiques communs couvrant ≥ 40 % du plus court,
    ou tous les mots du plus court dans l'autre : « Le Titanic » contre « Naufrage du Titanic »,
    ou ce nom propre, distinctif, est le seul de l'un des deux sujets : « Titanic : le Carpathia arrive trop tard »),
    ou bien les deux sujets mènent au même article Wikipédia (même sujet dit avec d'autres mots).
    (« Tunnel sous la Manche, jonction 1990 » contre « Traversée de la Manche avant/après le Tunnel, 1990 »)."""
    a, pa = _analyse_x(idee)
    pa = {m for m in pa if not m.isdigit()}
    paires = _paires(idee)
    passes = traites(histo)
    for h in passes:
        b, pb = _analyse_x(h)
        pb = {m for m in pb if not m.isdigit()}
        if not a or not b:
            continue
        commun = a & b
        noms = pa & pb & commun  # un nom propre commun obligatoire (une année ou des noms communs ne suffisent jamais)
        if not noms:
            continue
        petit = min(len(a), len(b))
        # 2 mots communs suffisent avec un nom propre peu courant (Malpasset, Midi) ; avec un nom courant seul
        # (Manche, Versailles) il en faut 3 (« La traversée de la Manche à la nage » ≠ le Short Tunnel)
        # « Gustave Eiffel » en commun = UN mot (sinon le prénom et le nom suffiraient à faire un doublon)
        n = _groupes(commun, paires)
        if n >= 2 and n / petit >= 0.4 and (any(_rare(m) for m in noms) or n >= 3):
            return h
        # tout le plus court est dans l'autre : « Le Titanic » / « Naufrage du Titanic » (un seul mot : distinctif)
        if len(commun) == petit and (petit >= 2 or any(_distinctif(m) for m in commun)):
            return h
        # même sujet, autre angle (audit 30/11) : le nom propre distinctif qui EST le sujet des deux vidéos — le seul
        # nom propre de l'une, et dans la tête de l'autre (« Le naufrage du Titanic » / « Titanic : le Carpathia
        # arrive trop tard ») ; pas un nom cité au passage (« Le viaduc de Garabit, chef-d'œuvre d'Eiffel »)
        if any(_distinctif(m) and ((pa == {m} and m in _tete(h)) or (pb == {m} and m in _tete(idee))) for m in noms):
            return h
    w = _wiki(idee)
    if w:
        for h in passes:
            if _wiki(h) == w:
                return h
    return None


def filtrer(idees: list[dict], histo: list[dict], log=_log) -> list[dict]:
    """Retire les idées qui reprennent un sujet déjà traité (en le disant dans le journal)."""
    gardees = []
    for i in idees:
        if not isinstance(i, dict):
            continue
        h = doublon_de(i, histo)
        if h:
            log(f"  ✗ doublon écarté : « {i.get('sujet')} » (déjà traité : « {h.get('sujet') or h.get('titre')} »)")
        else:
            gardees.append(i)
    return gardees


def sans_cle(idees: list[dict]) -> list[dict]:
    """Idées à montrer à l'IA : sans la clé Wikipédia interne (bruit, et l'IA pourrait la recopier)."""
    out = []
    for i in idees:
        x = {k: v for k, v in i.items() if k not in ("wiki", "popularite", "sensibilite")}
        if isinstance(i.get("popularite"), dict) and i["popularite"].get("vues_30j") is not None:
            x["lectures_wikipedia_30j"] = i["popularite"]["vues_30j"]  # 01/12 : aide le programmateur à choisir
        out.append(x)
    return out


def liste_interdits(histo: list[dict]) -> str:
    return "\n".join(f"- {h.get('sujet') or h.get('titre')}" for h in traites(histo))
