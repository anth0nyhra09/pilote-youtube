"""Banques gratuites de vraies images et vidéos : Pexels, Pixabay (licences libres, sans crédit obligatoire)
et Wikimedia Commons (archives, photos historiques, cartes : crédits ajoutés automatiquement)."""
from __future__ import annotations

import html
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from . import securite
from .config import FONTS, log, mock_mode, panne, secret

UA = {"User-Agent": "PiloteYouTube/2.1 (https://github.com/anth0nyhra09/pilote-youtube; contact via GitHub issues)"}
LICENCES_OK = ("public domain", "pd", "cc0", "cc by", "cc-by", "attribution")

# 06/12 (crash test Débarquement 1944) : Pixabay répondait « 429 » (limite : 100 requêtes par minute) → peu de
# candidats → plans génériques. Cadence minimale entre deux requêtes Pixabay, tous threads confondus.
_PIX_VERROU = threading.Lock()
_PIX_DERNIERE = [0.0]
PIX_INTERVALLE_S = 0.7


def _cadence_pixabay() -> None:
    with _PIX_VERROU:
        attente = _PIX_DERNIERE[0] + PIX_INTERVALLE_S - time.monotonic()
        if attente > 0:
            time.sleep(attente)
        _PIX_DERNIERE[0] = time.monotonic()


def _get(url: str, **kw) -> dict:
    """GET JSON ; en cas de limitation (429/503), attend comme demandé puis réessaie (3 fois max)."""
    for essai in range(4):
        if "pixabay.com" in url:
            _cadence_pixabay()
        r = requests.get(url, timeout=25, **kw)
        if r.status_code == 429 and "pexels.com" in url and not r.headers.get("Retry-After"):
            break  # audit n°9 : quota horaire Pexels (200/h) atteint → banque suivante tout de suite, sans attendre
        if r.status_code in (429, 503) and essai < 3:
            try:
                pause = min(float(r.headers.get("Retry-After", "")), 20.0)
            except ValueError:
                pause = 4.0 * (essai + 1)
            time.sleep(max(pause, 2.0))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------- recherche
_PIMENT = re.compile(r"\b(?:(?:dried|red|hot) )*(?:(?:chil+i(?:es)?|chile(?= pepper))(?: peppers?)?|piments?)\b|\bhot peppers?\b", re.I)


def precise_piment(requete: str) -> str:
    """Les banques d'images rendent pour « chili peppers » un saladier de gros piments qu'on prend pour des
    poivrons (Short Chocolat du 22/12) : on demande toujours le petit piment rouge séché."""
    return _PIMENT.sub("dried red chili", requete or "")


def pexels(requete: str, genre: str, orientation: str, n: int = 4) -> list[dict]:
    cle = secret("PEXELS_API_KEY", False)
    if not cle:
        return []
    h = {"Authorization": cle, **UA}
    out = []
    if genre == "video":
        j = _get("https://api.pexels.com/videos/search", headers=h, params={
            "query": requete, "orientation": orientation, "per_page": n + 2, "size": "medium"})
        for v in j.get("videos", []):
            fichiers = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
            cote = (lambda f: f["width"]) if orientation == "landscape" else (lambda f: f["height"])
            bons = sorted([f for f in fichiers if cote(f) >= 1080], key=cote) or sorted(fichiers, key=cote,
                                                                                         reverse=True)
            if bons and v.get("duration", 0) >= 3:
                out.append({"id": f"pexels-v{v['id']}", "genre": "video", "apercu": v.get("image"),
                            "url": bons[0]["link"], "duree": v.get("duration", 0), "credit": None,
                            "tags": str(v.get("url") or "").rstrip("/").rsplit("/", 1)[-1].replace("-", " ")})
    else:
        j = _get("https://api.pexels.com/v1/search", headers=h, params={
            "query": requete, "orientation": orientation, "per_page": n + 2})
        for p in j.get("photos", []):
            out.append({"id": f"pexels-p{p['id']}", "genre": "image", "apercu": p["src"].get("medium"),
                        "url": p["src"].get("large2x") or p["src"].get("original"), "credit": None,
                        "tags": p.get("alt") or ""})
    return [c for c in out if not securite.suspect(c)][:n]


def pixabay(requete: str, genre: str, orientation: str, n: int = 4) -> list[dict]:
    cle = secret("PIXABAY_API_KEY", False)
    if not cle:
        return []
    out = []
    if genre == "video":
        j = _get("https://pixabay.com/api/videos/", headers=UA, params={
            "key": cle, "q": requete[:100], "per_page": max(3, n + 8), "safesearch": "true"})
        for v in j.get("hits", []):
            fichiers = v.get("videos", {})
            # 4K inutile (plus lourd à télécharger et à décoder) : « large » seulement s'il ne dépasse pas la HD
            grand = fichiers.get("large") or {}
            f = grand if grand.get("url") and max(grand.get("width", 0), grand.get("height", 0)) <= 1920 \
                else (fichiers.get("medium") if (fichiers.get("medium") or {}).get("url") else grand)
            if not f or not f.get("url"):
                continue
            paysage = f.get("width", 16) >= f.get("height", 9)
            if (orientation == "landscape") != paysage:
                continue
            out.append({"id": f"pixabay-v{v['id']}", "genre": "video",
                        "apercu": (fichiers.get("medium") or {}).get("thumbnail") or f.get("thumbnail"),
                        "url": f["url"], "duree": v.get("duration", 0), "credit": None, "tags": v.get("tags") or ""})
    else:
        j = _get("https://pixabay.com/api/", headers=UA, params={
            "key": cle, "q": requete[:100], "image_type": "photo", "per_page": max(3, n + 8), "safesearch": "true",
            "orientation": "horizontal" if orientation == "landscape" else "vertical"})
        for p in j.get("hits", []):
            out.append({"id": f"pixabay-p{p['id']}", "genre": "image", "apercu": p.get("webformatURL"),
                        "url": p.get("largeImageURL"), "credit": None, "tags": p.get("tags") or ""})
    return [c for c in out if c.get("apercu") and not securite.suspect(c)][:n]


# 17/12 (Short de Gaulle : 5 photos pour 19 plans) : les plans sont cherchés en parallèle, Commons recevait ses requêtes
# d'un coup et répondait « recherche trop occupée » → plans sans photo, puis les mêmes portraits partout.
# Une seule recherche Commons à la fois, espacée, et de vraies pauses avant d'abandonner.
_COMMONS_VERROU = threading.Lock()
_COMMONS_DERNIERE = [0.0]
COMMONS_INTERVALLE_S = 1.2
COMMONS_PAUSES_S = (5.0, 10.0, 20.0, 30.0)


# 19/12 (le même « trop occupé » est revenu : Short Peugeot 205 perdu, 132 requêtes en pause de 65 s dans le run) :
# quand Commons reste occupé après toutes les pauses, les requêtes suivantes ne tentent qu'UNE fois pendant 10 min
# (au lieu de 65 s chacune) et la recherche se replie sur les fichiers dont le NOM commence par la requête
# (liste `allimages`, base de données et non moteur de recherche plein texte).
_COMMONS_OCCUPE_JUSQUA = [0.0]
COMMONS_OCCUPE_S = 600.0


def _commons_get(params: dict) -> dict:
    j: dict = {}
    with _COMMONS_VERROU:  # gardé pendant les pauses : les autres plans attendent au lieu d'aggraver
        occupe = time.monotonic() < _COMMONS_OCCUPE_JUSQUA[0]
        essais = 1 if occupe else len(COMMONS_PAUSES_S) + 1
        for essai in range(essais):
            attente = _COMMONS_DERNIERE[0] + COMMONS_INTERVALLE_S - time.monotonic()
            if attente > 0:
                time.sleep(attente)
            j = _get("https://commons.wikimedia.org/w/api.php", headers=UA, params=params)
            _COMMONS_DERNIERE[0] = time.monotonic()
            # 15/12 : HTTP 200 avec une erreur ou un avertissement et aucune page = panne, pas « aucune image libre »
            if not ("error" in j or "warnings" in j) or (j.get("query") or {}).get("pages"):
                _COMMONS_OCCUPE_JUSQUA[0] = 0.0
                break
            log(f"  ! Commons : {str(j.get('error') or j.get('warnings'))[:160]} (essai {essai + 1}/{essais})")
            if essai < essais - 1:
                time.sleep(COMMONS_PAUSES_S[essai])
        else:
            if not occupe:
                _COMMONS_OCCUPE_JUSQUA[0] = time.monotonic() + COMMONS_OCCUPE_S
                log("  ! Commons reste occupé : recherche par nom de fichier pendant 10 min")
    return j


def _commons_par_nom(requete: str, n: int, base: dict) -> dict:
    """Repli sans moteur de recherche : fichiers dont le titre COMMENCE par les 3 puis 2 premiers mots de la requête
    (1 mot seulement si la requête n'en a qu'un : « Landlord's » ramenait « Landlord's Hill », un paysage anglais,
    pour « Landlord's Game » — vu sur le Short Monopoly du 19/12)."""
    mots = re.findall(r"\S+", requete or "")
    vus: dict = {}
    for k in (3, 2, 1):
        if k > len(mots) or (k == 1 and len(mots) > 1):
            continue
        prefixe = " ".join(mots[:k])
        if len(prefixe) < 4:
            continue
        params = {"action": "query", "format": "json", "generator": "allimages", "gaisort": "name",
                  "gaiprefix": prefixe[:1].upper() + prefixe[1:].replace(" ", "_"), "gailimit": min(50, n * 5),
                  "prop": "imageinfo", "iiprop": base["iiprop"], "iiurlwidth": base["iiurlwidth"],
                  "iiextmetadatafilter": base["iiextmetadatafilter"]}
        with _COMMONS_VERROU:
            attente = _COMMONS_DERNIERE[0] + COMMONS_INTERVALLE_S - time.monotonic()
            if attente > 0:
                time.sleep(attente)
            j = _get("https://commons.wikimedia.org/w/api.php", headers=UA, params=params)
            _COMMONS_DERNIERE[0] = time.monotonic()
        for pid, page in ((j.get("query") or {}).get("pages") or {}).items():
            vus.setdefault(pid, page)
        if len(vus) >= n:
            break
    if vus:
        log(f"  ↪ Commons par nom de fichier : {len(vus)} fichier(s) pour « {requete[:50]} »")
    return {"query": {"pages": vus}} if vus else {}


def _nettoie(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


# 08/12 : la recherche plein texte de Commons renvoie n'importe quel fichier qui contient les mots (« floor plan late
# 1970s » = dossiers Epstein ; « photographers » = photo de mariage). Une archive doit NOMMER ce qui est cherché.
_GENERIQUES = set("""gare station train trains railway museum musee tour tower hotel building buildings architecture
architectural plan plans floor map drawing sketch blueprint document documents letter photo photos photograph
photography picture pictures image images view interior exterior inside outside hall vintage old antique ancient
historic historical history archive archives archival century year years french france art painting paintings
portrait people crowd man men woman women worker workers work construction demolition newspaper press office meeting
president minister government official original detailed signed rare famous first grand great large small modern aerial
panoramic close wide city street place black white color colour early late the and des les with for from near over
under saint sainte mont""".split())


def _mots(texte: str) -> list[str]:
    plat = unicodedata.normalize("NFKD", str(texte or "")).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", plat)


def _trouve(reperes: set[str], texte: str) -> bool:
    presents = set(_mots(texte))
    # même mot au singulier ou au pluriel (« pyramids » / « pyramid »), ou dans une autre langue (« Michel » / « Michelangelo »)
    return any(r in presents or (len(r) >= 5 and any(len(p) >= 5 and (p.startswith(r) or r.startswith(p))
                                                     for p in presents)) for r in reperes)


def _nomme(mots: list[str], texte: str) -> bool:
    """Tous les mots du nom (« michel », « ange ») dans le texte, ou le nom soudé en tête d'un mot (« Michelangelo »)."""
    presents = set(_mots(texte))
    if all(_trouve({m}, texte) for m in mots):
        return True
    soude = "".join(mots)
    return len(mots) > 1 and len(soude) >= 6 and any(p.startswith(soude) for p in presents)


_HOMONYMES_CHOCOLAT = re.compile(r"footit|clown|cirque|circus|cimetiere|charles gir|chocolat dansant")


def _plat_homonyme(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")


def pertinent(texte: str, requete: str, ancre: str = "", principal: str | None = None) -> bool:
    """Le fichier (titre, description, catégories, auteur) nomme-t-il un nom propre de la requête ou le sujet ?
    11/12 (audit) : un seul mot commun suffisait (« Seneca Lake…, Geneva, New York » passait pour Sissi via « Geneva »,
    « Tupolev Tu-144 Sinsheim » pour « Concorde Sinsheim »). Quand le SUJET (`ancre`) est connu, son nom doit figurer
    dans le TITRE ou la DESCRIPTION du fichier (`principal`), pas seulement dans une catégorie ; le mot entre
    parenthèses d'un article Wikipédia (« Concorde (avion) ») ne compte pas."""
    def precis(mots):
        return {m for m in mots if len(m) >= 3 and not re.fullmatch(r"\d+s?", m) and m not in _GENERIQUES}

    # 11/12 (2e audit) : un seul mot du sujet suffisait encore (« Mont-Saint-Michel » pour Michel-Ange, « Louis XIV »
    # pour Louis XVI, « Jean Jaurès » pour Jean Gabin). `ancre` = un ou plusieurs NOMS séparés par « | » (l'ancre du
    # documentaliste, le sujet) : le titre ou la description du fichier doit nommer l'un d'eux EN ENTIER.
    noms = []
    for alt in (ancre or "").split("|"):
        alt = re.sub(r"\([^)]*\)", " ", alt).split(":")[0]  # « Concorde (avion) », « Michel-Ange : les secrets… »
        # 21/12 : un numéro de modèle de 2 à 4 chiffres (hors années) fait partie du nom : « Peugeot 405 SRi » n'est pas une 205
        mots = [m for m in _mots(alt) if (len(m) >= 3 or (m.isdigit() and 2 <= len(m)))
                and (not re.fullmatch(r"\d+s?", m) or (m.isdigit() and 2 <= len(m) <= 4 and not 1000 <= int(m) <= 2099))
                and m not in _GENERIQUES]
        if mots:
            noms.append(mots)
    if noms and principal is not None and not any(_nomme(n, principal) for n in noms):
        return False
    # 14/12 : un rocher d'Antarctique s'appelle « Tour de Pise » (photo de manchots posée sur le Short) : homonyme écarté
    polaire = r"(?i)antarcti|terre ad[eé]lie|penguin|manchot"
    if re.search(polaire, texte or "") and not re.search(polaire, f"{requete} {ancre}"):
        return False
    # 22/12 (longue Chocolat) : Wikimedia confondait l'aliment avec le clown « Chocolat » (affiches de cirque,
    # croquis caricaturaux) et une tombe : homonymes écartés sauf si le sujet les demande
    if "chocolat" in _plat_homonyme(f"{requete} {ancre}"):
        intrus = _HOMONYMES_CHOCOLAT.search(_plat_homonyme(texte))
        if intrus and intrus.group(0) not in _plat_homonyme(f"{requete} {ancre}"):
            return False
    # 25/12 (Short Jeans) : « Levi Strauss portrait » rendait Claude Lévi-Strauss, l'anthropologue, posé sur « avec
    # l'appui financier de Levi Strauss » : homonyme écarté dès que le sujet parle de jeans
    if re.search(r"(?i)\bjeans?\b|\blevi", f"{requete} {ancre}") and re.search(r"(?i)\bl[eé]vi-strauss|\b(claude|raymond|david) l[eé]vi", texte or ""):
        return False
    sujet = {m for n in noms for m in n}
    propres = " ".join(w for w in re.findall(r"[^\W\d_][\w'’-]*", requete or "") if w[0].isupper())
    reperes = precis(_mots(propres)) | sujet or precis(_mots(requete))
    if not reperes:
        return True
    return _trouve(reperes, texte)


# 20/12 (longue Chocolat) : devantures et marques actuelles posées sur « le papier aluminium » ou « la vérité sous le
# moule » : Hotel Chocolat (x2), Amazon Go, pain au chocolat d'une boulangerie (x3). Écartés sauf si la requête les nomme.
_COMMERCE = re.compile(r"(?i)\b(storefront|shopfront|shop front|store front|bakery|boulangerie|amazon go|hotel chocolat|"
                       r"pain au chocolat|vending machine|food court)\b")


def vitrine_commerciale(texte: str, requete: str = "") -> bool:
    demande = (requete or "").lower()
    return any(m.group(1).lower() not in demande for m in _COMMERCE.finditer(texte or ""))


# 25/12 (longue Hunger Games) : 60 plans sur 109 étaient des photos de conférence (Comic-Con, dont son présentateur), de tapis
# rouge, de tournée promotionnelle ou de cosplay : hors sujet. Écartées sauf si la demande les nomme.
_EVENEMENT = re.compile(r"(?i)\b(sdcc|comic[- ]?con|wondercon|dragon ?con|fan ?expo|japan expo|cosplay\w*|mall tour|"
                        r"red carpet|tapis rouge|press conference|world premiere|film premiere|premiere of)\b")


def photo_d_evenement(texte: str, demande: str = "") -> bool:
    voulu = (demande or "").lower()
    return any(m.group(1).lower() not in voulu for m in _EVENEMENT.finditer(texte or ""))


def court(texte: str, n: int) -> str:
    """Coupe au dernier mot entier avec « … » (09/12 : crédits d'images coupés en plein mot dans la description :
    « Duples », « costum », « Pari »)."""
    texte = (texte or "").strip()
    if len(texte) <= n:
        return texte
    morceau = texte[:n]
    coupe = morceau.rsplit(" ", 1)[0] if " " in morceau else morceau
    return coupe.rstrip(" ,;:-—–(.") + "…"


def titre_sans_donnees(titre: str) -> str:
    """30/12 (Short Emmental) : Commons colle au titre d'une œuvre ses champs « title QS:… label QS:… »."""
    return re.split(r"(?:title|label)\s*QS:", titre or "")[0].strip()


_INFOS = {"prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1280,
          "iiextmetadatafilter": "LicenseShortName|Artist|ObjectName|ImageDescription|Categories"}


def commons(requete: str, n: int = 4, exige: str = "", ancre: str = "", offset: int = 0,
            vertical: bool = False) -> list[dict]:
    """Archives et photos libres de Wikimedia Commons (licences domaine public, CC0, CC BY, CC BY-SA)."""
    requete = precise_piment(requete)
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{requete} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": min(50, n * 5), **_INFOS, **({"gsroffset": offset} if offset else {})}
    j = _commons_get(params)
    if not (j.get("query") or {}).get("pages") and ("error" in j or "warnings" in j):  # moteur de recherche occupé
        j = _commons_par_nom(requete, n, params) or j
    pages = sorted((j.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    return _retenus(pages, requete, n, exige, ancre, vertical)


def commons_fichier(nom: str) -> list[dict]:
    """30/12 (retouche de la longue Rubik refusée : « Rubik's Cube wooden » = 6 images moteur occupé, 0 moteur libre) :
    UN fichier Commons désigné par son nom exact (« File:… »), sans recherche ni rang. Licences et filtres inchangés."""
    params = {"action": "query", "format": "json", "titles": nom.strip(), **_INFOS}
    pages = list(((_commons_get(params).get("query") or {}).get("pages") or {}).values())
    return _retenus(pages, nom, 1, "", "", False, nommer=False)


# 29/12 (Short chariot : chariots jetés au fossé, dans la rivière, dans l'herbe) : un objet au rebut n'illustre pas son
# usage. Un LIEU abandonné (gare, village, mine…) reste un sujet à part entière.
REBUT = re.compile(r"abandon|dumped|discarded|\bditch\b", re.I)
LIEU_ABANDONNE = re.compile(r"\b(gare|station|village|ville|town|house|maison|ch[âa]teau|castle|mine|usine|factory|h[ôo]pital"
                            r"|hospital|h[ôo]tel|building|b[âa]timent|church|[ée]glise|railway|quarry|fort)\b", re.I)


def objet_au_rebut(titre: str, demande: str) -> bool:
    return bool(REBUT.search(titre)) and not REBUT.search(demande) and not LIEU_ABANDONNE.search(titre)


def _retenus(pages: list[dict], requete: str, n: int, exige: str, ancre: str, vertical: bool = False,
             nommer: bool = True, reperes: set[str] | None = None, surs: set[str] | None = None) -> list[dict]:
    """Pages Commons → candidats libres et sûrs. nommer=False : fichiers liés au sujet par un article ou une catégorie,
    sans obligation de le nommer (le contrôle médias les regarde de toute façon)."""
    out, larges = [], []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = _nettoie((meta.get("LicenseShortName") or {}).get("value", ""))
        lw = lic.lower()
        if not lw.startswith(LICENCES_OK) or "nc" in lw.split() or "-nc" in lw or "nd" in lw.replace("-", " ").split():
            continue
        if ii.get("mime") not in ("image/jpeg", "image/png") or ii.get("width", 0) < 640:
            continue
        url = ii.get("thumburl") or ii.get("url")
        apercu = re.sub(r"/\d+px-", "/330px-", url) if "/thumb/" in url else url
        auteur = court(_nettoie((meta.get("Artist") or {}).get("value", "")), 80) or "auteur inconnu"
        titre = (titre_sans_donnees(_nettoie((meta.get("ObjectName") or {}).get("value", "")))
                 or p.get("title", "").replace("File:", ""))
        description = _nettoie((meta.get("ImageDescription") or {}).get("value", ""))
        tout = " ".join([p.get("title", ""), titre, auteur, description,
                         _nettoie((meta.get("Categories") or {}).get("value", ""))])
        if securite.fichier_interdit(tout):
            log(f"  ! archive interdite écartée : {titre[:70]}")
            continue
        if vitrine_commerciale(tout, f"{exige} {requete}") or photo_d_evenement(tout, f"{exige} {requete}"):
            continue
        if objet_au_rebut(f"{p.get('title', '')} {titre}", f"{exige} {requete} {ancre}"):
            continue
        if securite.photo_de_drame(tout, f"{exige} {requete} {ancre}"):
            log(f"  ! photo d'attentat ou d'émeute écartée : {titre[:70]}")
            continue
        if reperes and p.get("title") not in (surs or ()) and not _trouve(reperes, tout):
            continue  # 26/12 : la catégorie « King cakes » mettait des boutiques de La Nouvelle-Orléans à Versailles
        if nommer and not pertinent(tout, exige or requete, ancre,
                                    principal=" ".join([p.get("title", ""), titre, description])):
            continue
        out.append({"id": f"commons-{p.get('pageid')}", "genre": "image", "apercu": apercu, "url": url,
                    "titre": titre[:90], "fichier": p.get("title", ""),
                    "credit": f"{court(titre, 70)} — {auteur} ({lic}), Wikimedia Commons"})
        larges.append(ii.get("width", 0) > 1.2 * (ii.get("height") or ii.get("width", 0)))
        if len(out) >= n and not vertical:
            break
    if vertical:  # 14/12 : un Short recadre au centre ; « cathédrale + tour » en large perdait la tour
        out = [c for _, c in sorted(zip(larges, out), key=lambda x: x[0])]
    return out[:n]


def chercher(requete: str, source: str, orientation: str = "landscape", n: int = 3,
             commons_seul: bool = False, historique: bool = False, ancre: str = "") -> list[dict]:
    """source = stock (vidéos d'abord) ou archive (Wikimedia d'abord). Renvoie jusqu'à n candidats.
    commons_seul (06/12) : archive = Wikimedia Commons UNIQUEMENT, jamais les photos de banque d'images (Pixabay)
    qui remplissaient la liste avec des images hors sujet (crash test du 06/12 : London Eye de Noël, tampon
    « BEST QUALITY », char jouet dans la neige sur une vidéo du Débarquement).
    historique (sujet d'époque, pipeline/securite.py) : même effet que commons_seul, avec en plus un 2e essai sur la
    requête raccourcie (audit 06/12 : le repli sur Pexels/Pixabay mettait des photos MODERNES à la place des archives)."""
    requete = precise_piment(requete)
    if mock_mode():
        from .mock import fake_candidats

        if panne("medias"):
            return []
        return fake_candidats(requete, source, n, orientation)
    cadre = {"vertical": True} if orientation == "portrait" else {}
    if source == "archive" and (commons_seul or historique):
        mots = requete.split()
        ordre = [lambda: commons(requete, n, requete, ancre, **cadre)] + (
            [lambda: commons(" ".join(mots[:3]), n, requete, ancre, **cadre)] if len(mots) > 3 else [])
    elif source == "archive":
        ordre = [lambda: commons(requete, n, requete, ancre, **cadre), lambda: pexels(requete, "image", orientation, n),
                 lambda: pixabay(requete, "image", orientation, n)]
    else:
        # 01/12 : Pexels ne délivre plus de nouvelle clé (pas de PEXELS_API_KEY) → Pixabay images en dernier recours
        ordre = [lambda: pexels(requete, "video", orientation, n), lambda: pixabay(requete, "video", orientation, n),
                 lambda: pexels(requete, "image", orientation, n), lambda: pixabay(requete, "image", orientation, n)]
    vus: list[dict] = []
    for fn in ordre:
        try:  # sans doublon : la requête raccourcie retrouve souvent les mêmes fichiers
            deja = {c["id"] for c in vus}
            vus += [c for c in fn() if c["id"] not in deja]
        except Exception as e:  # noqa: BLE001
            log(f"  ! banque d'images ({requete[:40]}) : {str(e)[:100]}")
        if len(vus) >= n:
            break
    return vus[:n]


def assez_de_photos(sujet: dict, longue: bool) -> bool:
    """13/12 (Short Miss France : 4 photos pour 13 plans, découvert APRÈS le texte et la voix) : un sujet illustré par
    les seules archives est compté AVANT de dépenser le quota Gemini. Recherche Commons, gratuite."""
    if not securite.archives_seules(sujet.get("sujet"), sujet.get("angle"), sujet.get("accroche"),
                                    sujet.get("titre_ecran")):
        return True
    nom, mini = str(sujet.get("sujet") or ""), 15 if longue else 4  # 13/12 : l'IA complète, il faut des photos du sujet
    wiki = str(sujet.get("wiki") or "").strip()
    wiki = "" if wiki == "-" else wiki
    # 29/12 (« Chariot de supermarché » écarté avec 1 photo) : compter comme la fabrication cherche, c'est-à-dire avec le
    # nom anglais (les fichiers de Commons) et les images de l'article (sans moteur de recherche, souvent « trop occupé »)
    n = len(reservoir(nom, nom_anglais(nom, wiki) or wiki, mini, wiki=wiki or nom))
    if n < mini:
        log(f"  ! « {nom} » écarté : {n} photos libres, il en faut {mini}")
    return n >= mini


def _lecture(url: str, params: dict) -> dict:
    """Lecture en base (pas de moteur de recherche) : espacée comme les autres, sans toucher au drapeau « occupé »."""
    with _COMMONS_VERROU:
        attente = _COMMONS_DERNIERE[0] + COMMONS_INTERVALLE_S - time.monotonic()
        if attente > 0:
            time.sleep(attente)
        try:
            return _get(url, headers=UA, params={"format": "json", **params})
        except Exception as e:  # noqa: BLE001
            log(f"  ! fichiers liés ({url.split('/')[2]}) : {str(e)[:100]}")
            return {}
        finally:
            _COMMONS_DERNIERE[0] = time.monotonic()


def nom_anglais(*noms: str) -> str:
    """28/12 (Short Micro-ondes : aucune photo libre, 18 images IA fausses) : les fichiers de Commons sont nommés en
    anglais, « Four à micro-ondes » n'en trouvait aucun. Titre de l'article anglais lié, sinon rien."""
    if mock_mode():
        return ""
    for nom in dict.fromkeys(x for x in noms if x):
        j = _lecture("https://fr.wikipedia.org/w/api.php",
                     {"action": "query", "titles": nom, "redirects": 1, "prop": "langlinks", "lllang": "en"})
        for page in ((j.get("query") or {}).get("pages") or {}).values():
            for lien in page.get("langlinks") or []:
                return str(lien.get("*") or "")
    return ""


def _commons_lies(noms: list[str]) -> tuple[list[str], set[str]]:
    """26/12 (longue Galette des rois : « recherche trop occupée », 32 plans réutilisés) : fichiers LIÉS au sujet, sans
    moteur de recherche : images des articles Wikipédia (FR puis EN) et catégorie Commons donnée par Wikidata (P373),
    avec 8 sous-catégories au plus."""
    fichiers: dict[str, None] = {}
    surs: set[str] = set()  # images de l'article français lui-même : choisies à la main, elles passent sans nommer le sujet
    categories: dict[str, None] = {}
    for nom in noms:
        attente = [("fr", nom)]
        while attente:
            langue, titre = attente.pop(0)
            j = _lecture(f"https://{langue}.wikipedia.org/w/api.php", {
                "action": "query", "titles": titre, "redirects": 1, "prop": "images|langlinks|pageprops",
                "imlimit": 200, "lllang": "en", "ppprop": "wikibase_item"})
            for page in ((j.get("query") or {}).get("pages") or {}).values():
                for im in page.get("images") or []:
                    fichiers["File:" + im["title"].split(":", 1)[-1]] = None
                    if langue == "fr":
                        surs.add("File:" + im["title"].split(":", 1)[-1])
                if langue != "fr":
                    continue
                attente += [("en", x["*"]) for x in page.get("langlinks") or []]
                qid = (page.get("pageprops") or {}).get("wikibase_item")
                if not qid:
                    continue
                w = _lecture("https://www.wikidata.org/w/api.php",
                             {"action": "wbgetclaims", "entity": qid, "property": "P373"})
                for c in (w.get("claims") or {}).get("P373") or []:
                    v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                    if v:
                        categories[f"Category:{v}"] = None
    sous: list[str] = []

    def membres(categorie: str) -> list[dict]:
        j = _lecture("https://commons.wikimedia.org/w/api.php", {
            "action": "query", "list": "categorymembers", "cmtitle": categorie, "cmtype": "file|subcat", "cmlimit": 200})
        return (j.get("query") or {}).get("categorymembers") or []

    for categorie in categories:
        for m in membres(categorie):
            if m.get("ns") == 14:
                sous.append(m["title"])
            else:
                fichiers[m["title"]] = None
    for categorie in sous[:8]:
        fichiers.update({m["title"]: None for m in membres(categorie) if m.get("ns") == 6})
    return [t for t in fichiers if t.lower().endswith((".jpg", ".jpeg", ".png"))], surs


def _candidats_lies(noms: list[str], contexte: str, n: int, exclus: set[str]) -> list[dict]:
    (titres, surs), out = _commons_lies(noms), []
    reperes = {m for nom in noms for m in _mots(nom) if len(m) >= 4}
    for i in range(0, len(titres), 50):
        j = _lecture("https://commons.wikimedia.org/w/api.php",
                     {"action": "query", "titles": "|".join(titres[i:i + 50]), **_INFOS})
        trouves = {p.get("title"): p for p in ((j.get("query") or {}).get("pages") or {}).values()}
        pages = [trouves[t] for t in titres[i:i + 50] if t in trouves] or list(trouves.values())
        out += [c for c in _retenus(pages, contexte, 50, "", contexte, nommer=False, reperes=reperes, surs=surs)
                if c["id"] not in exclus]
        if len(out) >= n:
            break
    if out:
        log(f"  ↪ fichiers liés au sujet (articles et catégorie) : {len(out[:n])}")
    return out[:n]


def reservoir(sujet: str, ancre: str, n: int = 150, exclus: set[str] | None = None, wiki: str = "") -> list[dict]:
    """12/12 (longue Marie Curie : 30 fichiers différents pour 143 plans, les mêmes résultats proposés à tous les
    plans) : toutes les archives Commons qui NOMMENT le sujet, page après page, pour les plans restés sans image.
    Avec `wiki` (26/12 : articles Wikipédia séparés par « | »), leurs fichiers liés passent d'abord.
    Ces candidats repassent au contrôle médias : rien n'est pris sans avoir été regardé."""
    vus = set(exclus or ())
    if mock_mode():
        from .mock import fake_candidats

        if panne("medias"):
            return []
        return [c for c in fake_candidats(f"réserve {sujet}", "archive", n, "landscape") if c["id"] not in vus]
    noms = [re.sub(r"\([^)]*\)", " ", x or "").split(":")[0].strip() for x in (sujet, ancre)]
    out: list[dict] = []
    articles = list(dict.fromkeys(x.strip() for x in wiki.split("|") if x.strip()))[:8]
    if articles:
        out = _candidats_lies(articles, f"{ancre} | {sujet}", n, vus)
        vus.update(c["id"] for c in out)
        if len(out) >= n:
            return out
    for nom in dict.fromkeys(x for x in noms if x):
        vides = 0
        for page in range(5):
            try:
                lot = commons(nom, 50, nom, f"{ancre} | {sujet}", offset=page * 50)
            except Exception as e:  # noqa: BLE001
                log(f"  ! réserve d'archives ({nom[:40]}) : {str(e)[:100]}")
                break
            vides = 0 if lot else vides + 1
            if vides >= 2:  # le filtre peut vider une page sans que la recherche soit finie
                break
            for c in lot:
                if c["id"] not in vus:
                    vus.add(c["id"])
                    out.append(c)
            if len(out) >= n:
                return out[:n]
    return out


# ---------------------------------------------------------------------- contrôle local des photos (21/12)
# Refonte du 21/12 : un plan flou, une image vide ou la MÊME photo deux fois (Short Peugeot 205 du 20/12 : plan flouté à
# 12,6 s) sont refusés par le CODE, gratuitement, avant le montage — sans appel Gemini. Seuils volontairement larges :
# une vieille photo d'archive douce passe, seule une image quasi illisible est écartée.
FLOU_MAX = 6.0         # variance du laplacien (image réduite à 256 px) : photo nette 50-500, scan doux 10-40, flou franc < 5
UNIE_MAX = 6.0         # écart-type des gris : au-dessous, image vide ou unie
DOUBLON_BITS = 5       # distance de Hamming (sur 64 bits) au-dessous de laquelle deux photos sont « la même »
_EMPREINTES_VERROU = threading.Lock()


def _gris(chemin, cote: int = 256):
    import numpy as np
    from PIL import Image

    with Image.open(chemin) as im:
        im = im.convert("L")
        im.thumbnail((cote, cote))
        return np.asarray(im, dtype="float64")


def empreinte(chemin) -> int | None:
    """dHash 64 bits : survit au redimensionnement et à la recompression JPEG."""
    try:
        from PIL import Image

        with Image.open(chemin) as im:
            g = im.convert("L").resize((9, 8))
        px = list(g.getdata())
        bits = 0
        for y in range(8):
            for x in range(8):
                bits = (bits << 1) | (1 if px[y * 9 + x] > px[y * 9 + x + 1] else 0)
        return bits
    except Exception:  # noqa: BLE001
        return None


def defaut_image(chemin) -> str | None:
    """« image unie » ou « image floue » ; None si la photo est exploitable (ou illisible : le reste du code juge)."""
    try:
        g = _gris(chemin)
    except Exception:  # noqa: BLE001
        return None
    if g.shape[0] < 8 or g.shape[1] < 8:
        return None
    if float(g.std()) < UNIE_MAX:
        return "image unie ou vide"
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    if float(lap.var()) < FLOU_MAX:
        return "image floue"
    return None


def controle_local(chemin, empreintes: list[int]) -> str | None:
    """Défaut de la photo (unie, floue, doublon d'une déjà gardée) ou None ; l'empreinte d'une photo acceptée est ajoutée."""
    d = defaut_image(chemin)
    if d:
        return d
    h = empreinte(chemin)
    if h is None:
        return None
    with _EMPREINTES_VERROU:
        if any(bin(h ^ autre).count("1") <= DOUBLON_BITS for autre in empreintes):
            return "photo déjà utilisée dans cette vidéo"
        empreintes.append(h)
    return None


# ---------------------------------------------------------------------- téléchargement
def telecharger(c: dict, dest: Path, max_mo: int = 90, empreintes: list[int] | None = None) -> Path | None:
    """`empreintes` (liste partagée par la vidéo en cours) active le contrôle local d'une PHOTO : unie, floue ou doublon
    = refusée (None), le candidat suivant est alors essayé par l'appelant."""
    if mock_mode():
        from .mock import fake_media

        return fake_media(c, dest)
    ext = ".mp4" if c["genre"] == "video" else ".jpg"
    out = dest.with_suffix(ext)
    try:
        with requests.get(c["url"], headers=UA, stream=True, timeout=(15, 60)) as r:
            r.raise_for_status()
            taille = 0
            with open(out, "wb") as f:
                for bloc in r.iter_content(1 << 16):
                    taille += len(bloc)
                    if taille > max_mo << 20:
                        raise RuntimeError("fichier trop lourd")
                    f.write(bloc)
        if out.stat().st_size <= 10_000:
            return None
        if empreintes is not None and c["genre"] != "video":
            defaut = controle_local(out, empreintes)
            if defaut:
                log(f"  ✗ {c['id']} écartée : {defaut}")
                out.unlink(missing_ok=True)
                return None
        return out
    except Exception as e:  # noqa: BLE001
        log(f"  ! téléchargement {c['id']} : {str(e)[:100]}")
        out.unlink(missing_ok=True)
        return None


def apercus(candidats: list[dict], dossier: Path) -> None:
    """Télécharge les petites vignettes (pour la planche du contrôle médias)."""
    dossier.mkdir(exist_ok=True)

    def un(c: dict) -> None:
        dest = dossier / f"{re.sub(r'[^a-zA-Z0-9-]', '_', c['id'])}.jpg"
        if mock_mode():
            from .mock import fake_apercu

            c["apercu_fichier"] = fake_apercu(c, dest)
            return
        try:
            r = requests.get(c["apercu"], headers=UA, timeout=20)
            r.raise_for_status()
            dest.write_bytes(r.content)
            c["apercu_fichier"] = dest
        except Exception:  # noqa: BLE001
            c["apercu_fichier"] = None

    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(un, candidats))


def planche_candidats(groupes: list[tuple[str, list[dict]]], dest: Path) -> Path:
    """Une ligne par plan (étiquette), jusqu'à 3 vignettes a/b/c. Pour un seul contrôle visuel par chapitre."""
    from PIL import Image, ImageDraw, ImageFont

    tw, th, marge = 320, 180, 6
    police = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), 30)
    planche = Image.new("RGB", (90 + 3 * (tw + marge), max(1, len(groupes)) * (th + marge)), (20, 20, 20))
    d = ImageDraw.Draw(planche)
    for r, (etiquette, cands) in enumerate(groupes):
        y = r * (th + marge)
        d.text((8, y + th // 2 - 18), etiquette, font=police, fill=(255, 212, 0))
        for k, c in enumerate(cands[:3]):
            x = 90 + k * (tw + marge)
            try:
                im = Image.open(c["apercu_fichier"]).convert("RGB")
                im = _couvrir(im, tw, th)
            except Exception:  # noqa: BLE001
                im = Image.new("RGB", (tw, th), (60, 0, 0))
            planche.paste(im, (x, y))
            lettre = "abc"[k] + (" ▶" if c["genre"] == "video" else "")
            d.text((x + 8, y + 4), lettre, font=police, fill=(255, 212, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    planche.save(dest, quality=85)
    return dest


def _couvrir(im, w: int, h: int):
    r = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * r)), max(h, round(im.height * r))))
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))
