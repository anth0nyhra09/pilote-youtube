"""Sécurité des sujets et des images (Anthony, 06/12/2026 : « corrige tout pour que cela ne se reproduise jamais »).

Crash test du 06/12 (longue « Débarquement 1944 : la vraie raison du piège d'Hitler ») : bloquée par le contrôle final
(3/10). Le SUJET n'était pas en cause : le contrôle monétisation donnait 9/10 sans aucun risque, et YouTube admet
l'histoire de la guerre dans un cadre éducatif ou documentaire. La vraie cause : 117 plans sur 162 venaient de vidéos de
banque d'images Pixabay trop génériques pour une scène de 1944 (grande roue de Noël pour « Londres 1940 », char jouet dans
la neige, tampon « BEST QUALITY », champ de blé) et le contrôle IA des images les avait laissées passer.

Trois barrières de CODE (gratuites, sans IA), en plus de celles de l'IA :
1. suspect() : écarte à la source les vidéos/photos de banque dont les mots-clés sont saisonniers, jouets, tampons, logos…
2. forcer_archive() : pour un sujet historique, une scène d'époque ne vient JAMAIS d'une vidéo de stock (moderne) :
   archive Wikimedia (puis reconstitution IA contrôlée), jamais un plan de banque générique.
3. risque_sujet() / filtrer_sujets() : les sujets dont le point focal n'est pas monétisable (fabrication d'armes, drogue,
   terrorisme, suicide, sexe, torture, négationnisme) sont écartés AVANT le choix ; les sujets « à cadre » (guerre,
   nazisme, génocide, armes dans l'histoire) sont gardés, avec une consigne de cadre éducatif/documentaire.
   On n'interdit PAS Hitler ni la Seconde Guerre mondiale : ce sont des sujets très recherchés et admis en documentaire.
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata

from .config import log as _log


# 24/12 (longue Post-it : mémorial de l'attentat de Stockholm et murs des émeutes de Londres et Manchester, jusqu'à la
# miniature) : une photo de drame n'illustre jamais un sujet qui n'en parle pas.
_DRAME = re.compile(r"\b(attentats?|terror\w*|attack\w*|riots?|emeutes?|shootings?|bombing\w*|massacre\w*)\b")


def photo_de_drame(texte: str, demande: str = "") -> bool:
    """Le fichier montre un attentat ou une émeute alors que ni la requête ni le sujet n'en parlent."""
    voulu = set(_DRAME.findall(_norm(demande)))
    return any(m not in voulu for m in _DRAME.findall(_norm(texte)))


def _norm(*textes) -> str:
    t = " ".join(str(x or "") for x in textes)
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'")  # audit 06/12 : « d’otages » (apostrophe courbe)
    # 02/01 (Short Lego : « Billund (1949‑2022) » lu « 19492022 » : sujet non daté, 18 images IA, 0 photo) : tirets typographiques
    t = re.sub("[\u2010-\u2015\u2212]", "-", t)
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t)


# ---------------------------------------------------------------------------------------------- sujets
# Point focal non monétisable : le sujet est écarté avant le choix (le veilleur est relancé avec la liste).
BLOQUES: dict[str, re.Pattern] = {
    "armes_mode_emploi": re.compile(
        r"\b(?:comment (?:faire|fabriquer|construire|assembler|synthetiser)|tutoriel|tuto|mode d'emploi|recette|"
        r"synthese)\b.{0,40}\b(bombes?|explosifs?|armes?|pistolets?|fusils?|grenades?|poisons?|napalm|"
        r"methamphetamine|drogues?)\b|\b(?:fabriquer|fabrication|construire)\b.{0,25}\b(?:bombes?|explosifs?|"
        r"armes?|pistolets?|grenades?)\s+(?:artisanal\w*|improvis\w*|maison)\b|"
        r"\b(bombes?|explosifs?|armes?)\s+(?:artisanal\w*|improvis\w*|maison)\b"),
    "drogue": re.compile(
        r"\b(drogues?|narcotrafic\w*|narcos?|cocaine|heroine|fentanyl|methamphetamine|meth|ecstasy|mdma|lsd|"
        r"overdoses?|dealers?|stupefiants?|cartel de (?:medellin|cali|sinaloa|la drogue))\b"),
    "terrorisme": re.compile(
        r"\b(terroristes?|terrorisme|daech|etat islamique|al[- ]?qaida|ben laden|jihad\w*|bataclan|charlie hebdo|"
        r"11 septembre 2001|attentats? du 11 septembre|prises? d'otages?)\b"),
    "suicide": re.compile(r"\b(suicid\w*|automutilation|se donner la mort)\b"),
    "sexuel": re.compile(r"\b(porno\w*|pedophil\w*|viols?|violeurs?|inceste|prostitu\w*|esclavage sexuel)\b"),
    "violence_graphique": re.compile(
        r"\b(torture\w*|tortionnaires?|mutilation\w*|snuff|decapit\w*|cannibal\w*|tueurs? en serie|serial killers?|"
        r"ted bundy)\b"),
    "haine": re.compile(r"\b(negationnis\w*|revisionnis\w*|apologie du|supremacis\w*|ku klux klan|neonazis?)\b"),
}

# « attentat » : bloqué seulement pour un sujet RÉCENT (un attentat contre Hitler en 1944 ou contre de Gaulle en 1962 est de l'histoire).
BLOQUES_RECENTS: dict[str, re.Pattern] = {
    "attentat_recent": re.compile(r"\battentats?\b"),
}

# Sujet admis en documentaire, gardé AVEC un cadre éducatif imposé (consigne donnée au contrôle monétisation).
CADRES: dict[str, re.Pattern] = {
    "guerre_nazisme": re.compile(
        r"\b(hitler|mein kampf|nazi\w*|iiie reich|troisieme reich|reich|ss|gestapo|wehrmacht|luftwaffe|holocauste|shoah|"
        r"genocides?|camps? de concentration|camps? d'extermination|auschwitz|petain|vichy)\b"),
    "guerre_armes": re.compile(
        r"\b(guerres?|batailles?|debarquement|bombardements?|bombe atomique|hiroshima|nagasaki|fusils?|canons?|"
        r"chars? d'assaut|tranchees|gaz moutarde|armes? chimiques?|massacres?|dictateurs?|staline|mussolini|pol pot)\b"),
}

CONSIGNE_CADRE = (
    "cadre éducatif et documentaire dès les 30 premières secondes (on explique, on ne glorifie jamais) ; aucun symbole "
    "haineux en vedette (croix gammée, runes SS), titre et miniature compris ; aucun cadavre, sang ni blessure à "
    "l'image ; aucune arme braquée vers le spectateur ; ton factuel, sources d'archive, pas de musique triomphale sur "
    "des violences.")


def _texte_idee(i) -> tuple[str, str]:
    """(texte pour les sujets bloqués, texte pour les cadres). Pour une idée : sujet, titre, promesse, angle, thème
    d'un côté ; la matière (faits forts) seulement pour les cadres, qui ne bloquent rien."""
    if isinstance(i, dict):
        focal = _norm(i.get("sujet"), i.get("titre_provisoire"), i.get("titre"), i.get("promesse"), i.get("angle"),
                      i.get("theme"))
        return focal, _norm(focal, i.get("matiere"), i.get("signal"))
    t = _norm(i)
    return t, t


def risque_sujet(idee) -> dict:
    """{"niveau": "ok" | "cadre" | "bloque", "categories": [...]}. Pur code, 0 requête."""
    focal, large = _texte_idee(idee)
    bloques = [k for k, rx in BLOQUES.items() if rx.search(focal)]
    if not est_historique(focal):
        bloques += [k for k, rx in BLOQUES_RECENTS.items() if rx.search(focal)]
    if bloques:
        return {"niveau": "bloque", "categories": bloques}
    cadres = [k for k, rx in CADRES.items() if rx.search(large)]
    if cadres:
        return {"niveau": "cadre", "categories": cadres, "consigne": CONSIGNE_CADRE}
    return {"niveau": "ok", "categories": []}


def filtrer_sujets(idees: list[dict], log=_log) -> tuple[list[dict], list[dict]]:
    """Écarte les idées au point focal non monétisable ; marque les idées « à cadre » (clé `sensibilite`)."""
    gardees: list[dict] = []
    ecartees: list[dict] = []
    for i in idees:
        r = risque_sujet(i)
        if r["niveau"] == "bloque":
            log(f"  ✗ sujet écarté (risque YouTube : {', '.join(r['categories'])}) : {i.get('sujet')}")
            ecartees.append(i)
            continue
        if r["niveau"] == "cadre":
            i["sensibilite"] = r
        gardees.append(i)
    return gardees, ecartees


def consigne_interdits(sujets: list[str]) -> str:
    return ("\n\n# INTERDIT (point focal non monétisable sur YouTube : fabrication ou usage d'armes, drogue, terrorisme, "
            "suicide, sexe, torture, négationnisme). Idées écartées : " + " ; ".join(sujets[-12:])
            + "\nPropose uniquement des sujets sûrs. (L'histoire de la guerre et du nazisme reste admise dans un cadre "
              "documentaire : explique, ne glorifie pas.)")


# ---------------------------------------------------------------------------------------------- époque
# une année (1000-1989) ne compte pas quand elle quantifie : « 1500 morts », « 1200 ouvriers » (audit 06/12)
_ANNEE = re.compile(r"(?<![\d,.])(1[0-9]{3})\b(?!\s*(?:morts?|ouvriers?|soldats?|personnes?|euros?|francs?|km|metres?|"
                    r"m\b|tonnes?|victimes?|hommes|habitants|blesses|disparus|prisonniers|navires|avions|chars|"
                    r"kilos?|litres?|marches|pieds|dollars?))")
_EPOQUE = re.compile(
    r"\b(antiquite|antique|moyen age|medieval\w*|renaissance|romains?|rome antique|pharaons?|egypte|grece|vikings?|"
    r"templiers?|croisades?|gaulois|pompei|prehistoire|napoleon\w*|revolution francaise|ancien regime|belle epoque|"
    r"guerres? mondiales?|guerre froide|mur de berlin|ww1|ww2|wwii|grande guerre|seconde guerre|premiere guerre|"
    r"louis x\w+|(?:x|xi|xii|xiii|xiv|xv|xvi|xvii|xviii|xix|xx)e siecle|annees (?:20|30|40|50|60|70|80))\b")


def est_historique(*textes) -> bool:
    """Sujet d'une époque où une vidéo de stock (moderne) ne peut pas montrer la scène : année ≤ 1989 ou mot d'époque."""
    t = _norm(*textes)
    if any(int(a) <= 1989 for a in _ANNEE.findall(t)):
        return True
    return bool(_EPOQUE.search(t))


# même règle que _ANNEE (une année qui quantifie ne compte pas), pour les années 1000-2099
# (audit 11/12 : quantités en plus, propres à cette règle : « 2000 kg », « il y a 2000 ans », « 2000 spectateurs »)
_ANNEE_RECENTE = re.compile(_ANNEE.pattern.replace("(1[0-9]{3})", "((?:1[0-9]|20)[0-9]{2})", 1)
                            .replace(r"(?!\s*(?:", r"(?!\s*(?:kg\b|m3\b|ans\b|spectateurs?|points?\b|fois\b|%|\$|", 1))
_DECENNIE_RECENTE = re.compile(r"\bannees (?:90|2000|2010|2020)\b")


# 21/12 (audit images) : « photos seules » ne se décidait que par une ANNÉE ou une époque. « Peugeot 205 : le design secret »
# n'a ni l'une ni l'autre : 17 plans = 17 voitures inventées par l'IA (LDlMmoupXIw). Un OBJET RÉEL NOMMÉ (marque + numéro de
# modèle : Peugeot 205, Boeing 747, Apollo 11) ne se dessine jamais : photos réelles seulement, sinon le sujet est écarté
# avant la fabrication (medias.assez_de_photos). Les années (1000-2099) et les quantités ne comptent pas.
_OBJET_REEL = re.compile(r"\b[A-ZÀ-Ý][\wÀ-ÿ'’-]{2,}\s+(\d{2,4})\b(?!\s*(?:%|ans\b|euros?\b|francs?\b|km\b|kg\b|m\b|heures?\b|"
                         r"jours?\b|fois\b|millions?\b|milliards?\b|exemplaires?\b|personnes?\b|morts?\b|points?\b))")


def objet_reel_nomme(sujet) -> bool:
    return any(not 1000 <= int(m.group(1)) <= 2099 for m in _OBJET_REEL.finditer(str(sujet or "")))


def archives_seules(*textes) -> bool:
    """Short illustré UNIQUEMENT par des photos d'archive Wikimedia (jamais d'image IA ni de banque) : sujet d'époque
    OU fait réel DATÉ jusqu'à aujourd'hui (une année dans le sujet ou l'époque/lieu). 11/12 : Short Florence Arthaud
    (naufrage de 2011) refusé avec une fausse Florence Arthaud dessinée par l'IA ; Concorde (2000) et Jean Gabin avant
    lui. Fonction distincte d'est_historique, qui décide aussi quels sujets récents sont bloqués (risque_sujet)."""
    if textes and objet_reel_nomme(textes[0]):  # 21/12 : le 1er argument est toujours le sujet
        return True
    t = _norm(*(str(x or "").replace("€", " euros") for x in textes))
    if _EPOQUE.search(t) or _DECENNIE_RECENTE.search(t):
        return True
    return any(int(a) <= dt.date.today().year for a in _ANNEE_RECENTE.findall(t))


# Mots de requête de stock qui désignent une scène d'ÉPOQUE : la banque ne montre que du moderne, des jouets, des
# figurants ou des décors de Noël (crash test du 06/12 : « vintage london street », « military tanks parked »).
_STOCK_DATE = re.compile(
    r"\b(ww1|ww2|wwii|world war\w*|19[0-8]\d|1[0-8]\d\d|\d{4}s|vintage|retro|soldiers?|troops?|army|armies|military|"
    r"tanks?|panzers?|german\w*|nazi\w*|hitler|berghof|abwehr|enigma|battles?|battlefield|trenches|bombers?|"
    r"warplanes?|fighter planes?|infantry|paratroop\w*|commando\w*|uniforms?|wartime|war|wars|allied|allies|d-?day|"
    r"invasion|landing craft|occupation|resistance|spy|spies|espionage|portrait|archival|digital|smartphone|laptop|"
    r"computer|keyboard|monitor|screen|medieval|knights?|ancient|"
    r"roman|legion\w*|gladiators?|historical|reenact\w*|period costume|old (?:town|city|street|village|photograph))\b",
    re.I)


def texte_cadre(sujet) -> str:
    """Consigne de cadre éducatif à donner aux agents qui ÉCRIVENT (architecte, rédacteur, scénariste), pour un sujet
    « à cadre » ; vide sinon. Audit 06/12 : elle n'arrivait qu'au contrôleur final, après 60 minutes de fabrication."""
    s = sujet.get("sensibilite") if isinstance(sujet, dict) else None
    if not s:
        s = risque_sujet(sujet)
    if s.get("niveau") != "cadre":
        return ""
    return f"\n\n# SUJET SENSIBLE ({', '.join(s.get('categories') or [])}) : {CONSIGNE_CADRE}\n"


def requete_datee(requete: str) -> bool:
    return bool(_STOCK_DATE.search(requete or ""))


# 13/12 (Anthony : « il faut remettre les images IA, elles sont OK du moment qu'elles sont correctes ») : sur un sujet
# daté, l'IA complète les plans sans photo, mais ne dessine JAMAIS une personne réelle (faux Louis XVI, faux Gabin).
IA_SANS_PERSONNE = (". No recognizable real person, no face of any named, famous or historical individual, "
                    "no text, no logo")
# 19/12 (Short Monopoly : un faux portrait « Lizzie Magie » dessiné par l'IA, déjà vu avec un faux Louis XVI et un faux
# Gabin) : un modèle d'images ignore « no face of a real person ». Un prompt qui décrit une personne est remplacé par une
# nature morte SANS personne ; l'ajout de consigne seul ne suffit pas.
_PERSONNE = re.compile(r"\b(wom[ae]n|m[ae]n|girl|boy|lady|ladies|gentlem[ae]n|person|people|portrait|face|faces|figure|"
                       r"figures|inventor|designer|worker|workers|president|king|queen|emperor|soldiers?|scientist|"
                       r"she|he|her|his|hands?|child|children|crowd|couple|players?|businessm[ae]n|merchant|"
                       r"femme|homme|visage|personnage|inventrice|inventeur)\b", re.I)


_NATURE_MORTE = "nobody in the frame, no human figure at all"
# « hands holding cocoa beans », « merchant counting coins » : on retire le porteur et le geste, l'objet du plan reste
_GESTE = re.compile(r"(?:^|(?<=[,.;]))[^,.;]*?\b(?:hands?|merchants?|workers?|m[ae]n|wom[ae]n|people|person|child(?:ren)?|boy|girl)\b"
                    r"[^,.;]*?\b(?:holding|pouring|grinding|counting|writing|placing|lifting|sorting|stirring|measuring|"
                    r"examining|picking|breaking|cutting|wrapping|opening|touching|carrying)\s+", re.I)


def prompt_sans_personne(prompt: str, sujet: str = "") -> str:
    """Prompt d'image IA d'un sujet daté : jamais une personne ; un prompt qui en décrit une garde ses objets.
    23/12 (Short Chocolat : 14 images IA, toutes la même « table, vieux papiers, couteau ») : la règle passe deux fois
    (direction artistique, puis dessin) et nos propres consignes disent « person », « face », « figure » : au 2e passage
    TOUTE image devenait la même nature morte. Elles sont retirées avant l'examen (appliquer deux fois = une fois)."""
    p = str(prompt or "").replace(IA_SANS_PERSONNE, "")
    if _PERSONNE.search(p.replace(_NATURE_MORTE, "")):
        morceaux = [m.strip() for m in re.split(r"[,.;]", _GESTE.sub("", p.replace(_NATURE_MORTE, ""))) if m.strip()]
        gardes = [m for m in morceaux if not _PERSONNE.search(m)]
        if not (morceaux and morceaux[0] in gardes):  # le sujet de l'image était la personne : l'objet de la vidéo
            quoi = f"Still life of objects only, close-up of « {str(sujet)[:60]} » itself" if sujet else "Still life of period objects"
            gardes = [quoi, *gardes]
        p = ", ".join([*gardes, _NATURE_MORTE])
    return p.strip().rstrip(".") + IA_SANS_PERSONNE


MOTIF_IA_FAIT_REEL = "images IA sur un fait réel : relecture de Claude (13/12)"


def forcer_archive(plans: list[dict], historique: bool, log=_log) -> int:
    """Sujet historique : un plan « stock » dont la requête décrit une scène d'époque passe en « archive » (Wikimedia),
    jamais en vidéo de banque. Renvoie le nombre de plans changés."""
    if not historique:
        return 0
    n = 0
    for p in plans:
        if p.get("source") == "stock" and requete_datee(p.get("requete", "")):
            p["source"] = "archive"
            n += 1
    if n:
        log(f"  sujet historique : {n} plans d'époque passés de la vidéo de stock à l'archive (Wikimedia)")
    return n


# ---------------------------------------------------------------------------------------------- images de banque
# Mots-clés (tags Pixabay, texte des photos Pexels) qui disqualifient un plan documentaire, quel que soit le sujet.
_SUSPECTS = re.compile(
    r"\b(christmas|xmas|noel|santa|snow ?globe|new year|toys?|lego|figurines?|miniatures?|diorama|models?|stamps?|"
    r"stamped|labels?|badges?|stickers?|quality|guarantee|sale|discount|promo\w*|logo|watermark|template|"
    r"green ?screen|motion graphics?|animation|animated|cartoon|3d|render\w*|clipart|vector|illustration|wallpaper|"
    r"loop|intro|countdown|ferris wheel|carnival|fireworks|subscri\w*|(?:like|follow) button|notification bell)\b", re.I)


def suspect(c: dict) -> bool:
    """Candidat de banque d'images à écarter d'après ses mots-clés (saisonnier, jouet, tampon, logo, animation…)."""
    return bool(_SUSPECTS.search(str(c.get("tags") or "")))


# 23/12 (Short Papier bulle : un téléphone « SUBSCRIBE » en anglais dès la 3e seconde) : la phrase d'abonnement montre le
# sujet, jamais un bouton ; et aucune image ne demande un bouton d'application.
_APPEL = re.compile(r"\babonne", re.I)
_BOUTON = re.compile(r"\b(subscri\w*|(?:like|follow) button|notification bell|abonne\w*)\b", re.I)


def visuels_sans_bouton(imgs: list[dict], phrases: list[str]) -> int:
    """Remplace ces visuels par ceux du début de la vidéo (le sujet lui-même). Renvoie le nombre remplacé."""
    def fautif(x: dict) -> bool:
        return bool(_BOUTON.search(" ".join(str(x.get(k) or "") for k in ("stock", "commons", "prompt"))))

    appel = {i for i, p in enumerate(phrases) if _APPEL.search(str(p))}
    sains = [x for x in imgs if x.get("phrase") not in appel and not fautif(x)]
    mauvais = [x for x in imgs if x.get("phrase") in appel or fautif(x)]
    if not sains:
        return 0
    for k, x in enumerate(mauvais):
        modele = sains[k % len(sains)]
        x["stock"], x["commons"] = modele.get("stock") or "", modele.get("commons") or ""
        x["prompt"] = f"{modele.get('prompt') or ''}, extreme close-up from another angle"
    return len(mauvais)


# ---------------------------------------------------------------------------------------------- fichiers d'archive
# 08/12 (longue Orsay refusée) : Wikimedia Commons avait renvoyé un plan des dossiers Epstein (« EFTA00001488 », FBI)
# comme « croquis » d'un projet parisien. Ces fichiers ne sont jamais montrés, quel que soit le sujet.
_FICHIERS_INTERDITS = re.compile(
    r"efta\d{4,}|\bepstein\b|\bghislaine\b|\bfbi raid\b|trial evidence|evidence exhibit|government exhibit|"
    r"crime[ -]scene|scene de crime|\bmug ?shots?\b|\bautops\w*|\bcorpses?\b|\bcadavres?\b|dead bod\w+|"
    r"\bnudes?\b|\bnaked\b|\bnudity\b|\berotic\w*|\berotiques?\b|\bpornograph\w*|origine du monde|"
    r"origin of the world|\bswastikas?\b|croix gammee|\bhakenkreuz")


def fichier_interdit(*textes) -> bool:
    """Titre, description ou catégories d'un fichier qui ne doit jamais apparaître dans une vidéo."""
    return bool(_FICHIERS_INTERDITS.search(_norm(*textes)))
