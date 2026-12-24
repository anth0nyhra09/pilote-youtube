"""Signaux d'actualité gratuits : Google Trends, Google Actualités, éphémérides Wikipédia, tendances YouTube France."""
from __future__ import annotations

import datetime as dt
import json
import re
import xml.etree.ElementTree as ET

import requests

from . import exigences
from .config import ROOT, log, mock_mode

UA = {"User-Agent": "PiloteYouTube/2.1 (https://github.com/anth0nyhra09/pilote-youtube; contact via GitHub issues)"}
HT = "{https://trends.google.com/trending/rss}"


def _rss(url: str, n: int) -> list[ET.Element]:
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    return ET.fromstring(r.content).findall(".//item")[:n]


def google_trends() -> list[str]:
    out = []
    for it in _rss("https://trends.google.com/trending/rss?geo=FR", 20):
        titre = it.findtext("title", "")
        trafic = it.findtext(f"{HT}approx_traffic", "")
        news = [x.findtext(f"{HT}news_item_title", "") for x in it.findall(f"{HT}news_item")][:2]
        out.append(f"{titre} ({trafic} recherches) — " + " / ".join(n for n in news if n))
    return out


def google_actus(requete: str | None = None, n: int = 15) -> list[str]:
    if requete:
        url = f"https://news.google.com/rss/search?q={requests.utils.quote(requete)}&hl=fr&gl=FR&ceid=FR:fr"
    else:
        url = "https://news.google.com/rss?hl=fr&gl=FR&ceid=FR:fr"
    return [it.findtext("title", "") for it in _rss(url, n)]


def ephemerides(jours: int = 3) -> list[str]:
    out = []
    today = dt.date.today()
    for k in range(jours):
        d = today + dt.timedelta(days=k)
        r = requests.get(f"https://api.wikimedia.org/feed/v1/wikipedia/fr/onthisday/selected/{d:%m}/{d:%d}",
                         headers=UA, timeout=20)
        if r.status_code != 200:
            continue
        for e in (r.json().get("selected") or [])[:8]:
            out.append(f"{d:%d/%m} {e.get('year')} : {e.get('text')}")
    return out


_MOTS_VIDES = {"les", "des", "une", "que", "qui", "quoi", "sur", "sous", "dans", "pour", "par", "avec", "sans", "est", "son",
               "ses", "aux", "pas", "plus", "tout", "tous", "vrai", "vraie", "verite", "secret", "secrets", "cache",
               "caches", "histoire", "mort", "vie", "fin", "jour", "dernier", "derniere", "premier", "premiere"}


def _mots_cles(texte: str) -> set[str]:
    import re
    import unicodedata

    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return {m for m in re.findall(r"[a-z0-9]+", t) if len(m) >= 3 and m not in _MOTS_VIDES}


def wiki_pertinentes(sujet: str, titres: list[str]) -> list[str]:
    """09/12 : la recherche Wikipédia renvoie parfois des pages sans lien (Orsay → Bazaine, Isis…). Seules les pages
    dont le titre partage un mot significatif avec le sujet vont dans « Pour aller plus loin »."""
    def mots(t: str) -> set[str]:
        # 24/12 (« Il Post », journal italien, cité comme source du Post-it) : un mot composé compte d'un seul bloc
        return _mots_cles(re.sub(r"(?<=\w)[-‐‑](?=\w)", "", t))

    voulus = mots(sujet)
    return [t for t in titres if voulus & mots(t)]


def wikipedia_contexte(requete: str, n: int = 2) -> str:
    """Résumés Wikipédia du sujet : base de vérification en plus de la recherche Google."""
    if mock_mode():
        return ""
    try:
        r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
            "action": "query", "list": "search", "srsearch": requete, "srlimit": n, "format": "json"})
        titres = [x["title"] for x in r.json()["query"]["search"]]
        if not titres:
            return ""
        r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
            "action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "titles": "|".join(titres),
            "format": "json"})
        pages = r.json()["query"]["pages"].values()
        return "\n\n".join(f"[Wikipédia — {p['title']}]\n{p.get('extract', '')[:1800]}" for p in pages)
    except Exception as e:  # noqa: BLE001
        log(f"  ! Wikipédia indisponible : {str(e)[:100]}")
        return ""


def wikipedia_passages(requete: str, maxi: int = 9000) -> str:
    """Passages de l'article principal qui parlent du fait (07/12 : les introductions ne suffisaient pas à vérifier)."""
    if mock_mode():
        return ""
    try:
        r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
            "action": "query", "list": "search", "srsearch": requete, "srlimit": 1, "format": "json"})
        titres = [x["title"] for x in r.json()["query"]["search"]]
        if not titres:
            return ""
        r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
            "action": "query", "prop": "extracts", "explaintext": 1, "titles": titres[0], "format": "json"})
        page = next(iter(r.json()["query"]["pages"].values()))
        texte = exigences.passages_utiles(page.get("extract", ""), requete, maxi)
        return f"\n\n[Passages de l'article « {titres[0]} »]\n{texte}" if texte else ""
    except Exception as e:  # noqa: BLE001
        log(f"  ! Wikipédia (passages) indisponible : {str(e)[:100]}")
        return ""


def _article(requete: str, voulu: str | None = None) -> tuple[str, str]:
    """(titre, texte complet) de l'article Wikipédia du sujet. 11/12 (audit) : on visait le 1er résultat d'une
    recherche sur le seul nom ; l'article exact du sujet (`sujet["wiki"]`) passe désormais en premier."""
    r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
        "action": "query", "list": "search", "srsearch": voulu or requete, "srlimit": 5, "format": "json"})
    titres = [x["title"] for x in r.json()["query"]["search"]]
    if not titres and voulu:
        return _article(requete)
    if not titres:
        return "", ""
    cle = exigences._plat(voulu or "").strip()
    titre = next((t for t in titres if exigences._plat(t).strip() == cle), titres[0])
    r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=30, params={
        "action": "query", "prop": "extracts", "explaintext": 1, "titles": titre, "format": "json", "redirects": 1})
    page = next(iter(r.json()["query"]["pages"].values()))
    return page.get("title", titre), page.get("extract", "") or ""


def _article_anglais(titre_fr: str) -> str:
    """14/12 (Tour de Pise) : texte de l'article Wikipédia ANGLAIS lié à l'article français (2e source gratuite)."""
    if not titre_fr:
        return ""
    r = requests.get("https://fr.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
        "action": "query", "prop": "langlinks", "lllang": "en", "titles": titre_fr, "format": "json", "redirects": 1})
    liens = next(iter(r.json()["query"]["pages"].values())).get("langlinks") or []
    if not liens:
        return ""
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=30, params={
        "action": "query", "prop": "extracts", "explaintext": 1, "titles": liens[0]["*"], "format": "json",
        "redirects": 1})
    return next(iter(r.json()["query"]["pages"].values())).get("extract", "") or ""


def bloc_croise(src: dict, phrases: list[str], maxi: int = 8000) -> str:
    """14/12 : un vérificateur qui n'a qu'une source confirme ses erreurs. Passages de l'article anglais qui parlent
    du script, avec la règle en cas de désaccord. N'entre PAS dans « complet » : ne valide aucun chiffre."""
    texte = str(src.get("anglais") or "")
    passages = exigences.passages_utiles(texte, f"{src.get('titre', '')} " + " ".join(phrases), maxi) if texte else ""
    if not passages:
        return ""
    return ("\n\n[SECONDE SOURCE — Wikipédia anglais, à confronter avec les sources françaises]\n" + passages
            + "\n\nRÈGLE des deux sources : si elles se contredisent (chiffre, quantité, méthode, matériau, cause : deux valeurs "
              "DIFFÉRENTES), la phrase est « imprecis » même si la source française la confirme ; le SILENCE de l'article anglais "
              "(il ne mentionne pas le détail) n'est PAS un désaccord et ne retire rien (21/12 : 3 retraits à tort le 19/12) ; la correction RETIRE le détail contesté (ne choisis "
              "aucune des deux valeurs, n'ajoute aucun chiffre venu de l'anglais). Une conversion d'unité ou un arrondi "
              "n'est pas un désaccord.")


def wiki_coherent(nom: str, wiki: str) -> str:
    """13/12 (« miss univers » pour Miss France, « peugeot » pour Peugeot 205 : vérification faite sur le mauvais
    article) : la clé d'article ne sert que si elle couvre le nom du sujet, ou en est un extrait d'au moins 2 mots."""
    def mots(t: str) -> set[str]:
        return {m for m in re.findall(r"\w+", t.lower()) if len(m) > 2}

    n, w = mots(nom), mots(wiki)
    return wiki if w and (n <= w or (len(w) > 1 and w <= n)) else ""


def sources_sujet(sujet: dict, maxi: int = 9000) -> dict:
    """11/12 (audit, directive 18) : UNE seule base de faits pour le scénariste, le vérificateur et le contrôle
    déterministe des chiffres (`pipeline/faits.py`).
    - "llm" : introductions pertinentes + passages de l'article qui parlent de l'ANGLE (pas seulement du nom : le
      paragraphe « retiré en 2003 » manquait au Short Concorde) ;
    - "complet" : introductions + article ENTIER + fiche de la longue (satellites) : sert à vérifier chaque nombre."""
    if mock_mode():
        from .mock import fake_sources

        txt = fake_sources()
        return {"llm": txt, "complet": txt, "titre": "Notre-Dame de Paris"}
    nom = str(sujet.get("sujet") or "")
    requete = " ".join(str(sujet.get(k) or "") for k in ("sujet", "angle", "titre_ecran", "accroche", "promesse"))
    blocs = [b.strip() for b in re.split(r"(?=\[Wikipédia — )", wikipedia_contexte(nom)) if b.strip()]
    titres = [m.group(1) for b in blocs for m in [re.match(r"\[Wikipédia — ([^\]]+)\]", b)] if m]
    gardes = set(wiki_pertinentes(nom, titres))  # 11/12 : introductions sans rapport écartées (déjà le cas des longues)
    intros = "\n\n".join(b for b in blocs if (re.match(r"\[Wikipédia — ([^\]]+)\]", b) or [None, ""])[1] in gardes)
    titre, texte = "", ""
    try:
        wiki = wiki_coherent(nom, str(sujet.get("wiki") or "").strip())
        titre, texte = _article(nom, wiki if len(wiki) > 1 else None)  # « - » = aucun article (doublons.AUCUN)
    except Exception as e:  # noqa: BLE001
        log(f"  ! Wikipédia (article) indisponible : {str(e)[:100]}")
    passages = exigences.passages_utiles(texte, requete, maxi) if texte else ""
    anglais = ""
    try:
        anglais = _article_anglais(titre)
    except Exception as e:  # noqa: BLE001
        log(f"  ! Wikipédia anglais (2e source) indisponible : {str(e)[:100]}")
    fiche = str(sujet.get("contexte") or "")
    from . import popularite

    verifies = popularite.faits_reserve(nom)  # 23/12 : faits de la réserve virale
    if verifies:
        intros = f"{verifies}\n\n{intros}"
    llm = intros + (f"\n\n[Passages de l'article « {titre} »]\n{passages}" if passages else "") \
        + (f"\n\n[Fiche de la vidéo longue]\n{fiche}" if fiche else "")
    complet = intros + (f"\n\n[Article « {titre} »]\n{texte}" if texte else "") \
        + (f"\n\n[Fiche de la vidéo longue]\n{fiche}" if fiche else "")
    return {"llm": llm.strip(), "complet": complet.strip(), "titre": titre, "anglais": anglais}


def collecter(youtube=None) -> dict:
    if mock_mode():
        from .mock import fake_tendances

        return fake_tendances()
    from . import popularite  # Anthony, 01/12 : partir des TOP recherches du moment

    def vidiq():  # analyse faite par Claude (vidIQ) avant la production, data/vidiq_sujets.json
        d = json.loads((ROOT / "data" / "vidiq_sujets.json").read_text(encoding="utf-8"))
        if (dt.date.today() - dt.date.fromisoformat(d["date"])).days > 4:
            return []
        return [f"{e['sujet']} ({e.get('volume_mensuel_fr')} recherches/mois en France)" for e in d.get("sujets", [])]

    sources = {
        "reserve_virale": lambda: [f"{e['sujet']} — {e.get('question')} ({e.get('source')})" for e in popularite.sujets_viraux()],
        "recherches_youtube_france_vidiq": vidiq,
        "les_plus_lus_wikipedia_fr_hier": popularite.top_wikipedia_jour,
        "les_plus_lus_wikipedia_fr_mois_dernier": popularite.top_wikipedia_mois,
        "recherches_google_du_jour": google_trends,
        "titres_actualite": lambda: google_actus(),
        "actualite_insolite_science_histoire": lambda: google_actus(
            "découverte OR archéologie OR insolite OR mystère OR record when:3d"),
        "ephemerides_3_jours": ephemerides,
    }
    if youtube is not None:
        sources["videos_tendance_youtube_fr"] = youtube.tendances_fr
    signaux = {}
    for nom, fn in sources.items():
        try:
            signaux[nom] = fn()
        except Exception as e:  # noqa: BLE001
            log(f"  ! source {nom} indisponible : {str(e)[:120]}")
            signaux[nom] = []
    log("  signaux : " + ", ".join(f"{k} {len(v)}" for k, v in signaux.items()))
    return signaux
