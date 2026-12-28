"""Contrôle OBLIGATOIRE par Claude des vidéos à sujet sensible (Anthony, 06/12/2026 : « il faut faire super attention
avant ce genre de vidéos, un contrôle par toi avant chaque publication est obligatoire »).

Principe (le CODE décide, pas une IA) :
- avant l'envoi sur YouTube, le texte de la vidéo (sujet, titre, description, tags, voix off, chapitres) est comparé à une
  liste de mots sensibles (config.yaml → controle_sensible) : nazisme et dictateurs, génocides, terrorisme, extrémisme…
- si un mot sort, la vidéo est envoyée en PRIVÉ, SANS date de mise en ligne (elle ne sortira jamais seule), l'historique
  garde `controle_claude.etat = "en_attente"`, un dossier de relecture est écrit dans data/controle_claude/<id>/ et
  Anthony est prévenu sur Telegram ;
- Claude relit le dossier (voix off, titre, description, miniature, planche d'images), puis écrit sa décision dans
  data/controle_claude/decisions.json et lance l'outil `controle-claude` : « valider » (publication tout de suite ou à une
  heure donnée) ou « refuser » (la vidéo reste privée, en réserve).
Un faux positif ne coûte qu'une relecture ; un oubli coûte la chaîne : la liste est donc large.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import unicodedata
from pathlib import Path

from . import calendrier
from .config import DATA, log, mock_mode, sur_disque

DOSSIER = DATA / "controle_claude"

# Mots sans accent, en minuscules. « mot* » = tout mot qui commence ainsi ; sinon mot entier (pluriel simple admis).
MOTS = [
    # nazisme, Seconde Guerre mondiale (côté criminel)
    "hitler", "adolf", "himmler", "goebbels", "goering", "eichmann", "mengele", "gestapo", "nazi*", "neonazi*",
    "troisieme reich", "iiie reich", "reich", "fuhrer", "mein kampf", "croix gammee", "svastika", "swastika",
    "shoah", "holocauste", "camp de concentration", "camps de concentration", "camp d'extermination",
    "camps d'extermination", "auschwitz", "treblinka", "vichy", "petain", "negationnis*", "revisionnis*",
    # dictateurs et régimes
    "mussolini", "staline", "pol pot", "franco", "saddam", "kadhafi", "dictateur*", "dictature*", "totalitar*",
    "fascis*",
    # violences de masse, terrorisme, extrémisme
    "genocid*", "massacre*", "purification ethnique", "attentat*", "terroris*", "djihad*", "daech", "etat islamique",
    "al-qaida", "al qaida", "ben laden", "11 septembre", "extremis*", "radicalis*", "antisemit*", "xenophob*",
    "racis*", "suprematis*", "esclavage", "esclavagis*",
    # politique d'actualité
    "extreme droite", "extreme gauche", "front national", "rassemblement national", "presidentielle",
    # autres sujets à risque pour les annonceurs
    "suicid*", "pedophil*", "pedocriminal*", "viol", "viols", "torture*", "serial killer", "tueur en serie",
    "drogue*", "cocaine", "heroine", "pornograph*",
]
MOTS_MAJ = ["SS"]  # sigle qui se confond avec des syllabes : cherché en majuscules seulement


def conf(cfg: dict | None) -> dict:
    c = {"actif": True, "mots": list(MOTS), "mots_majuscules": list(MOTS_MAJ)}
    voulu = dict((cfg or {}).get("controle_sensible") or {})
    c["mots"] += [str(m) for m in (voulu.pop("mots_en_plus", None) or [])]
    c.update(voulu)
    return c


def _plat(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode("ascii").lower()
    return t.replace("’", "'")


def _motif(mot: str) -> re.Pattern:
    mot = _plat(mot).strip()
    if mot.endswith("*"):
        return re.compile(r"(?<![a-z0-9])" + re.escape(mot[:-1]) + r"[a-z]*")
    return re.compile(r"(?<![a-z0-9])" + re.escape(mot) + r"(?:s|x)?(?![a-z0-9])")


def _texte(*objets) -> str:
    """Tout le texte des objets (chaînes, dicts, listes) en une seule chaîne, quelle que soit leur forme."""
    morceaux = []
    for o in objets:
        if o is None:
            continue
        morceaux.append(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, default=str))
    return "\n".join(morceaux)


def detecter(cfg: dict | None, *objets) -> list[str]:
    """Mots sensibles trouvés dans le texte des objets (liste vide = rien à contrôler)."""
    c = conf(cfg)
    if not c["actif"]:
        return []
    brut = _texte(*objets)
    plat = _plat(brut)
    trouves: list[str] = []
    for mot in c["mots"]:
        if _motif(mot).search(plat):
            trouves.append(str(mot).rstrip("*"))
    for sigle in c["mots_majuscules"]:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(sigle) + r"(?![A-Za-z0-9])", brut):
            trouves.append(sigle)
    return list(dict.fromkeys(trouves))


def extraits(texte: str, motifs: list[str], largeur: int = 90, maxi: int = 12) -> list[str]:
    """Phrases où les mots sensibles apparaissent, pour que la relecture aille droit au but."""
    plat = _plat(texte)
    out: list[str] = []
    for m in motifs:
        for t in (m, m.lower()):
            r = _motif(t).search(plat)
            if r:
                a, b = max(0, r.start() - largeur), min(len(texte), r.end() + largeur)
                out.append(f"[{m}] …{texte[a:b].replace(chr(10), ' ')}…")
                break
        if len(out) >= maxi:
            break
    return out


def numeros_de_plans(plans: list[dict]) -> str:
    """15/12 (retouche du Short guillotine : plans 6, 8, 10 demandés, les 3 voisins remplacés) : le numéro d'un plan ne se
    devine pas sur la planche. Une ligne par plan, avec son instant de début : « plan 7 : 11.4 s »."""
    return "\n".join(f"plan {p.get('numero', k + 1)} : {float(p.get('debut', 0)):.1f} s"
                     for k, p in enumerate(plans or [])) + "\n"


def numeros_de_phrases(script, mots: list[dict] | None = None, coupees=()) -> str:
    """28/12 (longue Hublot : « couper=N » sans liste numérotée des phrases) : « n [mm:ss] phrase », n = numéro à
    donner à la ligne couper= (toujours celui de la vidéo D'ORIGINE ; ✂ = déjà coupée)."""
    if not isinstance(script, dict):
        return ""
    blocs = ([(c.get("titre"), c.get("phrases") or []) for c in script["chapitres"]] if "chapitres" in script
             else [(None, script.get("phrases") or [])])
    debuts: dict[int, float] = {}
    for m in mots or []:
        debuts.setdefault(m["phrase"], m["debut"])
    lignes, n = [], 0
    for titre, phrases in blocs:
        if titre and phrases:
            lignes.append(f"## {titre}")
        for p in phrases:
            n += 1
            t = debuts.get(n - 1)
            heure = "" if t is None else f" [{int(t) // 60:02d}:{int(t) % 60:02d}]"
            lignes.append(f"{n}{' ✂' if n in coupees else ''}{heure} {p}")
    return "\n".join(lignes) + "\n" if n else ""


def ecrire_dossier(entree: dict, motifs: list[str], *, meta: dict, voix_off, video: Path | None,
                   miniature: Path | None = None, plus: dict | None = None, plans: list[dict] | None = None,
                   phrases: str | None = None) -> dict:
    """Dossier de relecture de Claude (data/controle_claude/<video_id>/ : fiche, voix off, miniature, planche)."""
    vid = entree.get("video_id") or "sans_id"
    dossier = sur_disque(DOSSIER / vid / "fiche.json").parent
    texte = _texte(voix_off)
    fiche = {
        "video_id": vid, "url": entree.get("url"), "type": entree.get("type"), "sujet": entree.get("sujet"),
        "titre": meta.get("titre"), "description": meta.get("description"), "tags": meta.get("tags"),
        "commentaire_epingle": meta.get("commentaire"), "motifs": motifs,
        "ou_dans_le_texte": extraits(_texte(entree.get("sujet"), meta, voix_off), motifs),
        "voix_off": voix_off, "cree_le": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "a_verifier": [
            "Le sujet est-il traité de façon factuelle et pédagogique, sans glorification ni propos haineux ?",
            "Aucun symbole interdit (croix gammée, etc.) dans les images, la miniature ni le titre.",
            "Aucune image de personne réelle présentée comme authentique si elle est reconstituée par l'IA.",
            "Titre et miniature tiennent leur promesse (pas de « secret » ou de « caché » sans preuve).",
            "Faits : l'événement central et les chiffres sont-ils confirmés par une source fiable ?",
            "Pas de contenu pouvant être limité par les annonceurs : détails violents, victimes, propos choquants.",
        ],
    }
    if plus:
        fiche.update(plus)
    (dossier / "fiche.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (dossier / "voix_off.txt").write_text(texte, encoding="utf-8")
    try:  # plans.txt : numéro et début de chaque plan, pour la ligne « plan=N » de l'outil retoucher
        if plans is None and video and (Path(video).parent / "montage_final.json").exists():
            brut = json.loads((Path(video).parent / "montage_final.json").read_text(encoding="utf-8"))
            plans = brut.get("plans") if isinstance(brut, dict) else brut  # 16/12 : une longue y écrit une liste
        if plans:
            (dossier / "plans.txt").write_text(numeros_de_plans(plans), encoding="utf-8")
    except (OSError, ValueError, AttributeError, TypeError) as e:
        log(f"  ! numéros de plans non écrits : {str(e)[:100]}")
    try:  # phrases.txt : numéros pour la ligne « couper=N » (le script.json du dossier de fabrication les a)
        if phrases is None:
            source = Path(video).parent if video else None
            lire = lambda nom: json.loads((source / nom).read_text(encoding="utf-8"))  # noqa: E731
            script = lire("script.json") if source and (source / "script.json").exists() else voix_off
            mots = lire("mots.json") if source and (source / "mots.json").exists() else None
            phrases = numeros_de_phrases(script, mots)
        if phrases:
            (dossier / "phrases.txt").write_text(phrases, encoding="utf-8")
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as e:
        log(f"  ! numéros de phrases non écrits : {str(e)[:100]}")
    if miniature and Path(miniature).exists():
        shutil.copy(miniature, dossier / "miniature.jpg")
    if video and Path(video).exists():
        try:  # planche de la vidéo finie : de quoi voir ce qui est montré sans la visionner
            from . import montage

            planche = montage.planche_longue if entree.get("type") == "longue" else montage.planche_video
            planche(Path(video), montage.duree(Path(video)), dossier / "planche.jpg")
            if entree.get("type") == "longue" and plans:  # 22/12 : toutes les images d'une longue aussi
                montage.planche_plans(Path(video), plans, montage.duree(Path(video)), dossier)
            if entree.get("type") != "longue":  # 09/12 : un Short = ~22 plans, la planche n'en montre que 6 → toutes les images
                montage.planche_complete(Path(video), montage.duree(Path(video)), dossier / "planche_complete.jpg")
        except Exception as e:  # noqa: BLE001
            log(f"  ! planche de relecture non faite : {str(e)[:120]}")
    return fiche


def mettre_en_attente(cfg: dict | None, entree: dict, motifs: list[str], *, meta: dict, voix_off, video: Path | None,
                      miniature: Path | None = None, plus: dict | None = None) -> dict:
    """Écrit le dossier de relecture et marque l'entrée de l'historique : la vidéo attend le feu vert de Claude."""
    vid = entree.get("video_id") or "sans_id"
    dossier = sur_disque(DOSSIER / vid / "fiche.json").parent
    fiche = ecrire_dossier(entree, motifs, meta=meta, voix_off=voix_off, video=video, miniature=miniature, plus=plus)
    entree["controle_claude"] = {"etat": "en_attente", "motifs": motifs, "dossier": f"data/controle_claude/{vid}",
                                 "depuis": fiche["cree_le"]}
    entree.pop("publication", None)  # jamais de date de mise en ligne tant que Claude n'a pas validé
    log(f"  🛑 vidéo en PRIVÉ ({', '.join(motifs)}), en attente du contrôle de Claude → {dossier}")
    return fiche


def en_attente(h: dict) -> bool:
    return (h.get("controle_claude") or {}).get("etat") == "en_attente"


def pas_encore_sortie(h: dict, horodate: str) -> bool:
    return h.get("statut") == "programmee" and str(h.get("publication") or "") > horodate


def _a_venir(h: dict, horodate: str) -> bool:
    return h.get("statut") in ("programmee", "fabriquee") and not (h.get("publication") and h["publication"] <= horodate)


def _en_reserve(h: dict, horodate: str, note: str | None) -> None:
    if h.get("statut") == "reserve":
        return  # déjà retirée : ne pas libérer le jour d'une vidéo qui a été en ligne
    en_ligne = h.get("statut") in ("publiee", "programmee") and h.get("publication") and h["publication"] <= horodate
    h["statut"], h["verrouillee"] = "reserve", True
    h.pop("commentaire_en_attente", None)
    if not en_ligne:  # pas encore sortie : son jour redevient libre
        h.pop("publication", None)
        h.setdefault("controle_claude", {}).update(etat="refuse", decide_le=horodate, note=note)


def retirer(histo: list[dict], h: dict, yt, horodate: str, note: str | None = None) -> list[str]:
    """Marque en réserve une vidéo déjà passée en privé sur YouTube. Les Shorts PAS ENCORE SORTIS d'une longue retirée
    sont retirés avec elle (ils renverraient vers une vidéo privée). Renvoie des messages sur ces Shorts."""
    _en_reserve(h, horodate, note)
    messages = []
    for x in histo:
        if x is h or not x.get("video_id") or h.get("video_id") not in (x.get("teaser_de"), x.get("satellite_de")) \
                or not _a_venir(x, horodate):
            continue
        # 09/12 (Anthony) : « corrigeable → corrigée, sinon SUPPRIMÉE tout de suite » : ce Short renvoyait vers une longue
        # qui ne sort plus, il ne sert plus à rien : supprimé, son jour redevient libre.
        if supprimer_definitivement([x], x["video_id"], yt, horodate, "sa vidéo longue a été retirée"):
            messages.append(f"↩️ Short « {x.get('titre')} » supprimé aussi (sa longue ne sort plus).")
        else:
            messages.append(f"⚠️ Short « {x.get('titre')} » : suppression ratée, nouvel essai au prochain passage.")
    return messages


def _supprimer(h: dict, yt, horodate: str) -> bool:
    """Supprime de YouTube une vidéo refusée et le note. La fiche reste dans l'historique (traçabilité)."""
    try:
        if yt is not None and not yt.supprimer(h["video_id"]):
            return False
    except Exception as e:  # noqa: BLE001  (une panne ne doit pas annuler le refus : nouvel essai au prochain passage)
        log(f"  ! suppression de {h['video_id']} : {str(e)[:150]}")
        return False
    h["supprimee"] = horodate
    h.pop("commentaire_en_attente", None)
    return True


def supprimer_definitivement(histo: list[dict], video_id: str, yt, horodate: str, note: str | None = None) -> bool:
    """09/12 (Anthony) : une vidéo est soit CORRIGEABLE (on la corrige avant sa sortie), soit SUPPRIMÉE tout de suite :
    jamais gardée en privé « au cas où » (hors vidéos d'avance du programme). Supprime de YouTube (privée seulement :
    `YouTube.supprimer` refuse une vidéo publique), note la suppression et libère le jour et le sujet d'une vidéo qui n'est
    jamais sortie. Échec : `a_supprimer` reste posé, `supprimer_refusees` réessaie au passage suivant. True si supprimée."""
    h = next((x for x in histo if x.get("video_id") == video_id), None)
    if h is None:  # vidéo hors historique (reste d'une retouche, d'un essai) : on la supprime quand même
        return True if yt is None else bool(yt.supprimer(video_id))
    h["a_supprimer"] = True
    if not _supprimer(h, yt, horodate):
        return False
    sortie_un_jour = bool(h.get("publication")) and h["publication"] <= horodate
    h["statut"], h["verrouillee"] = "reserve", True
    if not sortie_un_jour:  # jamais en ligne : son jour et son sujet redeviennent libres
        h.pop("publication", None)
        h.setdefault("controle_claude", {}).update(etat="refuse", decide_le=horodate, note=note)
    return True


def supprimer_refusees(histo: list[dict], yt=None, maintenant: dt.datetime | None = None) -> tuple[int, list[str]]:
    """Nouvel essai pour les vidéos REFUSÉES par Claude (marque « a_supprimer ») encore sur YouTube. Une simple mise
    en réserve (outil corriger, Short d'une longue retirée) n'est jamais supprimée."""
    horodate = (maintenant or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    messages = [f"🗑 « {h.get('titre')} » supprimée de YouTube (vidéo refusée)." for h in histo
                if h.get("video_id") and h.get("a_supprimer") and not h.get("supprimee")
                and _supprimer(h, yt, horodate)]
    for h in histo:  # 09/12 : anciennes versions d'une retouche dont la suppression avait échoué (restées privées)
        for vid in list(h.get("orphelines") or []):
            if yt is None or yt.supprimer(vid):
                h["orphelines"].remove(vid)
                messages.append(f"🗑 ancienne version {vid} de « {h.get('titre')} » supprimée de YouTube.")
        if not h.get("orphelines"):
            h.pop("orphelines", None)
    return len(messages), messages


def appliquer_decisions(histo: list[dict], decisions: list[dict], yt=None,
                        maintenant: dt.datetime | None = None, cfg: dict | None = None) -> tuple[int, int, list[str]]:
    """Applique les décisions de Claude (data/controle_claude/decisions.json) aux vidéos en attente.
    decision = "valider" (mise en ligne tout de suite, ou à `publier_a` en ISO UTC) ou "refuser" (SUPPRIMÉE de YouTube, définitivement).
    yt = None en simulation (rien n'est envoyé à YouTube). Renvoie (faites, erreurs, messages pour Telegram)."""
    maintenant = maintenant or dt.datetime.now(dt.timezone.utc)
    horodate = maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")
    faites, erreurs, messages = 0, 0, []
    for d in decisions:
        if d.get("fait"):
            continue
        vid, choix = d.get("video_id"), d.get("decision")
        h = next((x for x in histo if x.get("video_id") == vid
                  and (en_attente(x) or (choix == "refuser" and pas_encore_sortie(x, horodate)))), None)
        if choix not in ("valider", "refuser") or h is None:
            d["erreur"] = ("décision inconnue (valider ou refuser)" if choix not in ("valider", "refuser")
                           else "aucune vidéo en attente (ou pas encore sortie) avec cet identifiant")
            erreurs += 1
            log(f"  ! {vid} : {d['erreur']}")
            continue
        quand = d.get("publier_a") or None
        # vidéo préparée à l'avance : sans heure demandée, elle sort à son jour prévu (sauf « maintenant »: true)
        if choix == "valider" and not quand and not d.get("maintenant"):
            if cfg:
                quand = calendrier.apres_validation(cfg, histo, h, maintenant)
            elif str(h.get("heure_prevue") or "") > horodate:
                quand = h["heure_prevue"]
        if choix == "valider":
            ok = True if yt is None else yt.mettre_en_ligne(vid, quand)
            if ok:
                h["publication"] = quand or horodate
                h["statut"] = "programmee" if quand else "publiee"
                h.pop("verrouillee", None)
                h["controle_claude"].update(etat="valide", decide_le=horodate, note=d.get("note"))
                messages.append(f"✅ Contrôle de Claude : « {h.get('titre')} » validée, "
                                f"{'programmée ' + quand if quand else 'publiée maintenant'}.")
        else:
            ok = True if yt is None else yt.mettre_en_reserve(vid)
            if ok:
                suites = retirer(histo, h, yt, horodate, d.get("note"))
                h["a_supprimer"] = True  # refus explicite : à supprimer (jamais une simple réserve)
                sort = "supprimée de YouTube" if _supprimer(h, yt, horodate) else "reste en privé (suppression à refaire)"
                messages.append(f"🚫 Contrôle de Claude : « {h.get('titre')} » refusée, {sort}"
                                f"{' (' + d['note'] + ')' if d.get('note') else ''}.")
                messages.extend(suites)
        if ok:
            d["fait"] = maintenant.date().isoformat()
            d.pop("erreur", None)
            faites += 1
        else:
            d["erreur"] = "YouTube a refusé le changement de visibilité"
            erreurs += 1
    return faites, erreurs, messages


def message_attente(titre: str, motifs: list[str], url: str | None) -> str:
    return (f"🛑 CONTRÔLE DE CLAUDE REQUIS : « {titre} »\nMotifs : {', '.join(motifs)}\n"
            f"La vidéo est en PRIVÉ, sans date de sortie ({url or 'lien à venir'}). Elle ne sortira qu'après "
            "relecture par Claude : ouvre une conversation Claude et écris « contrôle ». Un Short pas relu à 15 h le jour de "
            "sa sortie est remplacé par un autre.")
