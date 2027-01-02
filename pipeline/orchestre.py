"""Chef d'orchestre : fait travailler les 12 agents, de la veille d'actualité à la publication YouTube."""
from __future__ import annotations

import datetime as dt
import json
import random
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

import threading

from . import calendrier, cloudflare, doublons, exigences, faits, medias, modeles, montage, musique, rattrapage, reparation, reprise, securite, sensibles, tendances, voix
from .config import (DATA, CleRefusee, Compteur, QuotaEpuise, log, mock_mode, nb_mots, prompt, secret)
from .gemini import Gemini
from . import terrain
from .identite import algorithme_texte, contexte_agents, formats_prioritaires, lecons_retour, serie
from .youtube import YouTube

PARIS = ZoneInfo("Europe/Paris")
# 19/12 : la fiche d'une longue fait ~7 000 caractères ; coupée à 3 000, le vérificateur de la bande-annonce ne voyait que
# la moitié de ses faits (points, extraits) et les jugeait « non sourcés » : 11 appels au vérificateur pour un Short
CONTEXTE_LONGUE = 9000
HISTO = DATA / "historique.json"
HISTO_SIMU = DATA.parent / "sortie" / "simulation" / "historique.json"


def chemin_historique():
    """En simulation, on n'écrit JAMAIS dans le vrai historique (leçon du 29/11 : un test interrompu l'avait vidé)."""
    return HISTO_SIMU if mock_mode() else HISTO


def charger_historique() -> list[dict]:
    f = chemin_historique()
    if not f.exists() and mock_mode():
        f = HISTO  # lecture seule du vrai historique pour une simulation réaliste
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def sauver_historique(h: list[dict]) -> None:
    f = chemin_historique()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8")


def _entier(x, defaut: int) -> int:
    """« 3 », 3, 3.0 → 3 ; « 3a », None → défaut (audit 30/11 : un int() sur une réponse d'IA peut planter)."""
    m = re.match(r"\s*(\d+)", str(x)) if x is not None else None
    return int(m.group(1)) if m else defaut


def notifier(texte: str) -> None:
    """Message Telegram facultatif (seulement si TELEGRAM_BOT_TOKEN et TELEGRAM_CHAT_ID existent)."""
    tok, chat = secret("TELEGRAM_BOT_TOKEN", False), secret("TELEGRAM_CHAT_ID", False)
    if mock_mode() or not tok or not chat:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", data={"chat_id": chat, "text": texte[:4000]},
                      timeout=30)
    except Exception:  # noqa: BLE001
        pass


def _fiche_satellite(fiche: dict, total: int = 6000) -> str:
    """Fiche d'une longue pour un satellite (audit 30/11) : promesse, chapitres et le texte de CHAQUE chapitre (fin
    comprise, pour que le résumé évite la révélation finale), chaque texte raccourci pour tenir dans `total`."""
    pts = [str(p) for p in (fiche.get("points") or fiche.get("extraits") or [])]
    court = {"promesse": fiche.get("promesse"), "chapitres": fiche.get("chapitres"), "points": []}
    reste = total - len(json.dumps(court, ensure_ascii=False)) - 12 * len(pts)
    per = max(200, reste // max(len(pts), 1))
    # début ET fin de chaque chapitre (la fin du dernier = la révélation que le résumé doit garder pour la longue)
    court["points"] = [p if len(p) <= per else p[:per // 2] + " … " + p[-(per // 2 - 3):] for p in pts]
    return json.dumps(court, ensure_ascii=False)[:total]


def poster_commentaires(yt, histo: list, maintenant: dt.datetime | None = None) -> int:
    """Poste le 1er commentaire des vidéos dont l'heure de publication est passée (workflow premier_commentaire.yml,
    et en secours à chaque production). Un envoi refusé reste en attente et est retenté pendant 48 h."""
    maintenant = maintenant or dt.datetime.now(dt.timezone.utc)
    postes = 0
    for h in histo:
        if not (h.get("commentaire_en_attente") and h.get("video_id") and h.get("publication")):
            continue
        pub = dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00"))
        if pub > maintenant or h.get("statut") == "reserve":
            continue
        h["statut"] = "publiee"
        if yt.commenter(h["video_id"], h["commentaire_en_attente"]):
            del h["commentaire_en_attente"]
            postes += 1
            log(f"  ✓ premier commentaire posté : {h.get('titre')}")
        elif maintenant - pub > dt.timedelta(hours=48):
            del h["commentaire_en_attente"]
            notifier(f"⚠️ Premier commentaire jamais posté : {h.get('titre')} ({h.get('url')})")
    return postes


# agents sans contexte complet : à quelle consigne de la semaine ils sont rattachés
FEUILLE = {"directeur_voix": "directeur_voix", "directeur_voix_long": "directeur_voix",
           "directeur_artistique": "directeur_artistique", "documentaliste": "documentaliste", "monteur": "monteur",
           "programmateur_satellite": "programmateur_satellite"}


def credits_par_plan(montage_final: dict, imgs: list[dict]) -> None:
    """29/12 (retouche du Short chariot) : un plan de Short ne portait pas le crédit de sa photo, la retouche ne savait
    donc pas quelles lignes « Images : » retirer de la description."""
    for p in montage_final.get("plans") or []:
        p.pop("credit", None)
        credit = imgs[p["image"]].get("credit")
        if credit:
            p["credit"] = str(credit)[:200]


class Pilote:
    """Équipe des Shorts (la classe PiloteLong, dans longue.py, en hérite pour les vidéos longues)."""
    type_video = "short"

    def __init__(self, cfg: dict, dossier: Path, forcer: bool = False):
        self.cfg = cfg
        self.dossier = dossier.resolve()
        self.dossier.mkdir(parents=True, exist_ok=True)
        self.forcer = forcer
        self.jour_cible = dt.datetime.now(PARIS).date()  # jour de sortie de la vidéo (voir calendrier.py)
        self.histo = charger_historique()
        # budget Cloudflare partagé sur la journée (remis à zéro à minuit UTC) entre vidéo longue et Shorts
        self.jour_utc = dt.datetime.now(dt.timezone.utc).date().isoformat()
        deja = sum(float(h.get("neurones", 0) or 0) for h in self.histo if h.get("jour_utc") == self.jour_utc)
        plafond = min(self.plafond_neurones(), cfg["garde_fous"]["neurones_jour"] - deja - self.reserve_neurones())
        self.compteur = Compteur(max(0.0, plafond))
        if deja:
            log(f"  budget images du jour : {deja:.0f} neurones déjà utilisés, {max(0.0, plafond):.0f} disponibles")
        self.gemini = Gemini(cfg, self.compteur)
        if exigences.depannage(cfg) or exigences.plan_b_claude(DATA / "sujets_forces.json",
                                                              type_video=self.type_video):
            self.gemini.depannage = True
            self.gemini.morts.add("gemini-4-hydrogen")  # 14/12 : 2 × 300 s sans réponse, l'heure presse
        self.creneau_courant = 0
        self.faits: dict = {}  # état de la vérification des faits (07/12)
        self.alertes: list[str] = []  # 11/12 : contrôles qui n'ont pas pu tourner = vidéo bloquée avant l'envoi
        self._src: dict = {}
        self.chronos: dict[str, float] = {}
        self.yt = None
        if mock_mode():
            self.yt = YouTube()
        else:
            try:
                self.yt = YouTube()
            except CleRefusee as e:
                if cfg["publication"]["publier"]:
                    raise
                log(f"  (YouTube non configuré : {e} — fabrication seule)")

    # ------------------------------------------------------------------ outils
    def plafond_neurones(self) -> float:
        return self.cfg["garde_fous"]["neurones_max_par_video"]

    def reserve_neurones(self) -> float:
        """Neurones à laisser à une autre vidéo du jour (0 pour un Short ; la vidéo longue garde celui du Short)."""
        return 0.0

    @property
    def mes_videos(self) -> list[dict]:
        # sans les vidéos exclues des analyses (Anthony 30/11 : ancien modèle)
        return [h for h in self.histo if h.get("type", "short") == self.type_video and not h.get("ignorer")]

    @contextmanager
    def etape(self, nom: str):
        log(f"▶ {nom}")
        t = time.time()
        yield
        self.chronos[nom] = round(time.time() - t, 1)

    def _sauve(self, nom: str, data) -> None:
        (self.dossier / f"{nom}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _ask(self, agent: str, user: str, **kw) -> dict:
        r = self.gemini.ask_json(agent, prompt(agent), user + self._feuille(agent), **kw)  # toujours un dict
        terrain.noter(agent, r, getattr(self, "type_video", "short"))
        return r

    def _feuille(self, agent: str) -> str:
        """Consigne de la semaine pour les agents qui ne reçoivent pas le contexte complet (_ctx) : voix, images,
        montage des Shorts, Short satellite, et points de vigilance des contrôles (Anthony, 07/12). Plus les leçons des
        vidéos passées (28/12)."""
        pour = "controles" if agent in terrain.CONTROLES else FEUILLE.get(agent)
        if not pour:
            return ""
        c = algorithme_texte(self.cfg, pour)
        if c and pour == "controles":
            c = ("Points de vigilance de la semaine : ils S'AJOUTENT à tes règles et ne les assouplissent jamais.\n" + c)
        # 28/12 : les retours des vidéos passées (carnet de leçons) vont aussi aux agents d'images et aux contrôles
        morceaux = [x for x in (lecons_retour(agent, agent in terrain.CONTROLES), c) if x]
        return "\n\n" + "\n\n".join(morceaux) if morceaux else ""

    def _ctx(self, pour: str = "tous") -> str:
        """Identité de la chaîne, carnet de leçons, stratégie de la semaine et savoir accumulé."""
        try:
            c = contexte_agents(self.cfg, pour)
        except Exception:  # noqa: BLE001
            c = ""
        # audit 30/11 n°2 : les actions du Statisticien (avant production) vont à l'agent qu'elles visent
        from .identite import ALIAS

        proches = {pour, "tous", *ALIAS.get(pour, ())}
        acts = [x for x in getattr(self, "actions_stat", []) if isinstance(x, dict)
                and (pour == "tous" or str(x.get("agent", "tous")) in proches)]
        if acts:
            c += "\n\nActions du Statisticien pour CETTE vidéo (chiffres du jour) :\n" + "\n".join(
                f"- {x.get('action')} (preuve : {x.get('preuve', '')})" for x in acts[:5])
        jour = getattr(self, "jour_cible", None)
        if jour and (jour - dt.datetime.now(PARIS).date()).days >= 1:
            c += (f"\n\n# Vidéo préparée à l'avance : elle sortira le {jour:%d/%m/%Y}\n"
                  "- N'écris jamais « aujourd'hui », « hier », « cette semaine » ni « en ce moment ».\n"
                  "- Pas d'actualité ni d'anniversaire du jour : sujet et formulations encore justes ce jour-là.")
        return f"\n\n# Ligne de la chaîne, leçons et stratégie\n{c}" if c else ""

    @property
    def formats(self) -> list[dict]:
        return self._intemporels(self.cfg["strategie"]["formats"])

    def _intemporels(self, formats: list[dict]) -> list[dict]:
        """Une vidéo préparée à l'avance n'utilise jamais un format lié à l'actualité."""
        jour = getattr(self, "jour_cible", None)
        if not jour or (jour - dt.datetime.now(PARIS).date()).days < 1:
            return formats
        exclus = set(calendrier.reglages(self.cfg).get("formats_exclus") or [])
        return [f for f in formats if f.get("id") not in exclus] or formats

    def _deja(self) -> list[str]:
        # Shorts ET longues publiés (pas les essais ni les outils) : un sujet ne sert qu'une fois, tous formats confondus
        return [h.get("sujet") or h.get("titre", "") for h in doublons.traites(self.histo)][-80:]

    def _sans_sensibles(self, liste: list[dict]) -> list[dict]:
        """Remplacement de dernière minute : pas un 2e sujet qui serait retenu pour contrôle."""
        if not getattr(self, "remplacement", False):
            return liste
        return [i for i in liste if not sensibles.detecter(self.cfg, i)] or liste

    def _idees_sans_doublon(self, agent: str, demande: str) -> list[dict]:
        """Anti-doublon par le CODE (Anthony, 30/11) : les idées qui reprennent un sujet déjà traité sont écartées ;
        si toutes le sont, le veilleur est relancé (2 fois au plus) avec la liste des sujets interdits."""
        from . import popularite, securite, viralite

        refus: list[str] = []
        a_risque: list[str] = []  # Anthony, 06/12 : sujets au point focal non monétisable, écartés par le CODE
        peu_cherches: list[dict] = []  # Anthony, 01/12 : sujets trop peu recherchés écartés par le CODE
        for essai in range(3):
            extra = ""
            if refus:
                extra = ("\n\n# INTERDIT (déjà traités sur la chaîne, en Short ou en vidéo longue, même avec un autre "
                         "angle)\n" + doublons.liste_interdits(self.histo)
                         + "\nCes idées précédentes étaient des doublons : " + " ; ".join(refus[-12:])
                         + "\nPropose des sujets complètement différents.")
            if a_risque:
                extra += securite.consigne_interdits(a_risque)
            if peu_cherches:
                extra += popularite.consigne(peu_cherches, self.cfg)
            idees = self._ask(agent, demande + extra)
            self._sauve("idees" if not essai else f"idees_relance{essai}", idees)
            brutes = [i for i in (idees.get("idees") or []) if isinstance(i, dict)]
            if not brutes:
                raise RuntimeError("le veilleur n'a proposé aucune idée")
            liste = doublons.filtrer(brutes, self.histo, log)
            refus += [str(i.get("sujet")) for i in brutes if i not in liste]
            liste, risquees = securite.filtrer_sujets(liste, log)
            a_risque += [str(i.get("sujet")) for i in risquees]
            ecartees: list[dict] = []
            if liste:
                liste, ecartees = popularite.filtrer(liste, self.cfg, log, yt=self.yt)
            if agent == "veilleur":  # Shorts : le potentiel de partage passe avant le volume de recherche
                liste = viralite.classer(liste, self.cfg, log)
            pauvres = [i for i in liste if not medias.assez_de_photos(i, agent.endswith("_long"))]
            liste = [i for i in liste if i not in pauvres]
            refus += [str(i.get("sujet")) for i in pauvres]
            peu_cherches += ecartees
            self._sauve("popularite" if not essai else f"popularite_relance{essai}",
                        {"retenues": liste, "ecartees": ecartees})
            if liste:
                return Pilote._sans_sensibles(self, liste)
            if essai < 2:
                log(f"  ! aucune idée neuve, sûre ET assez recherchée → veilleur relancé ({essai + 1}/2)")
        meilleure = popularite.secours(peu_cherches)
        if meilleure and not doublons.doublon_de(meilleure, self.histo) \
                and medias.assez_de_photos(meilleure, agent.endswith("_long")):
            log(f"  ! dernier recours : « {meilleure.get('sujet')} » (la plus recherchée des idées refusées)")
            return [meilleure]
        raise RuntimeError("le veilleur ne propose aucun sujet neuf, sûr et assez recherché")

    def _verifier_choix(self, sujet: dict, liste: list[dict], base: dict) -> dict:
        """Le programmateur peut réécrire le sujet : on revérifie le sujet final (doublon, popularité, sécurité YouTube)."""
        from . import securite

        sujet = Pilote._verifier_doublon(self, sujet, liste, base)  # appel de classe : fonctionne aussi avec un faux pilote de test
        r = securite.risque_sujet(sujet)
        if r["niveau"] == "bloque":
            log(f"  ! le sujet choisi est à risque YouTube ({', '.join(r['categories'])}) → on garde une idée sûre du veilleur")
            for i in [base] + [x for x in liste if x is not base]:
                if securite.risque_sujet(i)["niveau"] != "bloque" and not doublons.doublon_de(i, self.histo):
                    sujet = {**i, **{k: sujet[k] for k in ("format", "theme", "modele") if sujet.get(k)}}
                    r = securite.risque_sujet(sujet)
                    break
            else:
                raise RuntimeError("aucun sujet sûr disponible")
        sujet.pop("sensibilite", None)
        if r["niveau"] == "cadre":
            sujet["sensibilite"] = r  # consigne de cadre éducatif donnée au contrôle monétisation
        return sujet

    def _verifier_doublon(self, sujet: dict, liste: list[dict], base: dict) -> dict:
        sujet = dict(sujet)
        sujet.pop("wiki", None)  # jamais une clé venue de l'IA ; celle de l'idée seulement si le texte est le même
        if base.get("wiki") and str(sujet.get("sujet") or "").strip() == str(base.get("sujet") or "").strip():
            sujet["wiki"] = base["wiki"]
        from . import popularite

        reecrit = str(sujet.get("sujet") or "").strip() != str(base.get("sujet") or "").strip()
        if reecrit and not doublons.doublon_de(sujet, self.histo) and not popularite.assez_recherche(sujet, self.cfg, yt=self.yt):
            log("  ! le sujet réécrit par le programmateur est trop peu recherché → on garde l'idée du veilleur")
            sujet = {**base, **{k: sujet[k] for k in ("format", "theme", "modele") if sujet.get(k)}}
        if not reecrit:
            sujet["popularite"] = base.get("popularite")  # mesure du code, jamais une valeur recopiée par l'IA
        if not doublons.doublon_de(sujet, self.histo):
            return sujet
        log("  ! le sujet réécrit par le programmateur est un doublon → on garde l'idée du veilleur")
        for i in [base] + [x for x in liste if x is not base]:
            if not doublons.doublon_de(i, self.histo):
                return {**i, **{k: sujet[k] for k in ("format", "theme", "modele") if sujet.get(k)}}
        raise RuntimeError("aucun sujet non traité disponible")

    # ------------------------------------------------------------------ 0. tâches en attente
    def taches_en_attente(self) -> None:
        if not self.yt or mock_mode():
            return
        maintenant = dt.datetime.now(dt.timezone.utc)
        a_verifier = []
        poster_commentaires(self.yt, self.histo, maintenant)
        horodate = maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")
        for h in self.histo:  # dossiers des vidéos d'avance : inutiles une fois la vidéo en ligne
            if h.get("dossier_avance") and str(h.get("publication") or "9") <= horodate:
                shutil.rmtree(DATA / "controle_claude" / str(h.get("video_id")), ignore_errors=True)
                h.pop("dossier_avance")
        for h in self.histo:
            if not (h.get("video_id") and h.get("publication")):
                continue
            pub = dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00"))
            if pub > maintenant:
                continue
            if not h.get("en_ligne_verifie") and maintenant - pub > dt.timedelta(minutes=20) \
                    and maintenant - pub < dt.timedelta(days=3):
                a_verifier.append(h)
        try:
            self.relancer_videos()
        except Exception as e:  # noqa: BLE001
            log(f"  ! relanceur : {str(e)[:150]}")
        # la vidéo est-elle vraiment publique à son heure ? (sinon YouTube bloque les envois par programme)
        try:
            vis = self.yt.stats([h["video_id"] for h in a_verifier])
        except Exception as e:  # noqa: BLE001
            log(f"  ! vérification de mise en ligne impossible : {str(e)[:120]}")
            vis = {}
        for h in a_verifier:
            v = vis.get(h["video_id"], {}).get("visibilite")
            if v == "public":
                h["en_ligne_verifie"] = True
            elif v == "private" and not h.get("verrouillee"):
                h["verrouillee"] = True
                notifier(f"⚠️ YouTube a gardé en privé : {h.get('titre')} ({h.get('url')}).\n"
                         "Les envois par programme semblent bloqués : il faut demander l'audit de l'API "
                         "(formulaire gratuit, voir INSTALL_CLAUDE.md, étape « audit »).")

    def relancer_videos(self) -> None:
        """Le Relanceur : une vidéo longue qui décolle mal après 72 h (jamais avant : règle d'Anthony) reçoit un nouveau titre et la miniature B.
        Une seule fois par vidéo ; la comparaison se fait en vues par heure avec les autres vidéos longues.
        02/12 : ce sont des vues PUBLIQUES des deux côtés (même mesure, donc comparaison juste) ; on ne passe pas aux
        vues engagées ici : l'API Analytics a 1 à 2 jours de retard, la vidéo cible (72-120 h) serait sous-comptée
        face à des vidéos plus anciennes complètes, et Anthony veut le Relanceur inchangé (01/12)."""
        r_cfg = self.cfg.get("relance") or {}
        if not r_cfg.get("actif") or not self.yt:
            return
        maintenant = dt.datetime.now(dt.timezone.utc)

        def age_h(h: dict) -> float:
            return max((maintenant - dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00"))).total_seconds()
                       / 3600, 1)

        longues = [h for h in self.histo if h.get("type") == "longue" and h.get("video_id")
                   and h["video_id"] != "TEST_VIDEO_ID" and h.get("publication") and h.get("statut") != "echec"
                   and h["publication"] <= maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")]
        cibles = [h for h in longues if not h.get("relancee")
                  and r_cfg.get("apres_heures", 72) <= age_h(h) <= r_cfg.get("avant_heures", 120)]
        if not cibles:
            return
        vues = {v["id"]: v["vues"] for v in self.yt.details([h["video_id"] for h in longues[-15:]])}
        autres = sorted(vues[h["video_id"]] / age_h(h) for h in longues
                        if h["video_id"] in vues and h not in cibles and age_h(h) >= 48)
        reference = autres[len(autres) // 2] if len(autres) >= 2 else None
        for h in cibles:
            if h["video_id"] not in vues:
                continue
            vph = vues[h["video_id"]] / age_h(h)
            seuil = r_cfg.get("ratio", 0.6) * reference if reference else r_cfg.get("vues_min_48h", 150) / 48
            if vph >= seuil:
                continue
            log(f"  Relanceur : « {h.get('titre')} » décolle mal ({vph:.1f} vues publiques/h, seuil {seuil:.1f})")
            r = self._ask("relanceur", f"Ancien titre : {h.get('titre')}\nSujet : {h.get('sujet')}\nFiche : "
                          f"{json.dumps(h.get('fiche') or {}, ensure_ascii=False)[:1500]}\nStatistiques : "
                          f"{vues[h['video_id']]} vues en {age_h(h):.0f} h" + self._ctx("community_manager"))
            titre = re.sub(r"#\w+", "", r.get("titre") or "").strip()
            from .agents_plus import mot_de_promesse

            ancien = str(h.get("titre") or "")
            if (mot_de_promesse(titre) and not mot_de_promesse(ancien)) or (
                    set(sensibles.detecter(self.cfg, titre)) - set(sensibles.detecter(self.cfg, ancien))):
                log(f"  Relanceur : titre écarté (promesse ou mot sensible ajouté) : « {titre} »")
                titre = ""
            fait = []
            if titre and titre != h.get("titre") and self.yt.changer_titre(h["video_id"], titre):
                fait.append("titre")
            mini = DATA.parent / h["miniature_b"] if h.get("miniature_b") else None
            if mini and mini.exists() and self.yt.miniature(h["video_id"], mini):
                fait.append("miniature")
            h["relancee"] = {"le": maintenant.isoformat(timespec="minutes"), "ancien_titre": h.get("titre"),
                             "vues_avant": vues[h["video_id"]], "fait": fait}
            if "titre" in fait:
                h["titre"] = titre
            notifier(f"🔁 Relance : « {h['relancee']['ancien_titre']} » décollait mal "
                     f"({vues[h['video_id']]} vues en {age_h(h):.0f} h).\nTitre : {h.get('titre')}"
                     + (" + miniature B" if "miniature" in fait else "") + f"\n{h.get('url', '')}")

    def creneau(self) -> int | None:
        """Choisit le jour de sortie à remplir (self.jour_cible) : la prochaine vidéo d'abord, puis, avec le rab des
        quotas, les jours suivants jusqu'à une semaine d'avance (Anthony, 07/12). None = rien à faire."""
        maintenant = dt.datetime.now(PARIS)
        auj = maintenant.date()
        if self.forcer:  # demande explicite : aujourd'hui, ou le premier jour libre si aujourd'hui est déjà pris
            self.jour_cible = auj
            if calendrier.rempli(self.histo, self.type_video, auj):  # jamais une 2e vidéo le même jour
                jours = self.cfg["longue"].get("jours", []) if self.type_video == "longue" else range(7)
                self.jour_cible = next(j for j in (auj + dt.timedelta(days=i) for i in range(1, 60))
                                       if j.weekday() in jours and not calendrier.rempli(self.histo, self.type_video, j))
            return 0
        choix = calendrier.a_produire(self.cfg, self.histo, maintenant, self.type_video)
        if choix is None:
            return None
        if Gemini.forts_epuises(self.cfg, getattr(getattr(self, "gemini", None), "morts", set())) \
                and not getattr(getattr(self, "gemini", None), "depannage", False) \
                and not reprise.sujet(self.type_video, doublons.traites(self.histo)):
            # 17/12 : un texte déjà vérifié se fabrique sans vérificateur (les autres agents forts passent en lite)
            # 12/12 : sans aucun modèle fort, la vidéo échouerait à coup sûr, et ces échecs à répétition arrêtaient
            # ensuite la production pour la journée. Rien n'est lancé : on reprend aux quotas de 9 h.
            log("  plus aucun modèle fort libre aujourd'hui : rien n'est lancé (quotas neufs à 9 h)")
            return None
        self.jour_cible = choix[1]
        self.remplacement = self.jour_cible == auj and calendrier.remplacement(self.histo, self.type_video, maintenant)
        log(f"  → vidéo pour le {self.jour_cible:%d/%m}")
        return 0

    # ------------------------------------------------------------------ 1. chiffres + format (07/12 : plus d'IA ici)
    def choisir_format(self) -> dict:
        """Chiffres frais relus sur YouTube, puis format choisi par le CODE : format prioritaire du bilan du dimanche,
        ou, en tour d'exploration (et sans bilan), le format le moins essayé. L'agent Analyste a été supprimé le 07/12 ;
        le Statisticien ne passe plus ici que si statistiques.avant_production est remis à true."""
        a = self._format_par_le_code()
        if (self.cfg.get("statistiques") or {}).get("avant_production", False):
            try:
                from . import statisticien

                s = statisticien.avant_production(self.cfg, self.gemini, self.yt, self.histo, self.type_video)
            except Exception as e:  # noqa: BLE001
                log(f"  ! statisticien : {str(e)[:150]}")
                s = {}
            if s:
                self.actions_stat = [x for x in s.get("actions") or [] if isinstance(x, dict)]
                a["statisticien"] = {k: s.get(k) for k in ("constats", "actions", "experiences")}
                log(f"  statisticien : {len(s.get('actions') or [])} action(s) pour cette vidéo")
        return a

    def _format_par_le_code(self) -> dict:
        ids = [h["video_id"] for h in self.histo if h.get("video_id") and h["video_id"] != "TEST_VIDEO_ID"]
        if self.yt and ids:
            try:
                stats = self.yt.stats(ids[-150:])
                retention = self.yt.retention(ids[-150:])
                for h in self.histo:
                    if h.get("video_id") in stats:
                        h.update(stats[h["video_id"]])
                        frais = retention.get(h["video_id"])
                        if frais:  # audit 02/12 : jamais un ancien « vues_engagees » avec des abonnés tout frais
                            for k in ("duree_moy_s", "retention_pct", "abonnes_gagnes", "vues_engagees",
                                      "minutes_regardees"):
                                h.pop(k, None)
                            h.update(frais)
                        h["stats_le"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
            except Exception as e:  # noqa: BLE001
                log(f"  ! statistiques YouTube indisponibles : {str(e)[:120]}")
        ids_formats = [f["id"] for f in self.formats]
        # le format mis en avant par le bilan de la semaine passe en premier, sauf en tour d'exploration
        # (les 4 premiers Shorts POV de l'ancien modèle ne comptent plus : Anthony 30/11)
        prio = [f for f in formats_prioritaires(self.type_video == "longue") if f in ids_formats]
        explorer = random.random() < self.cfg["strategie"]["part_exploration"]
        if prio and not explorer:
            return {"format_conseille": random.choice(prio), "explorer": False,
                    "resume": "Format prioritaire du bilan de la semaine."}
        # un Short satellite écrit dans un style (POV, avant/après…) compte pour ce style
        essais = {f: sum(1 for h in self.mes_videos if (h.get("style") or h.get("format")) == f) for f in ids_formats}
        moins = min(essais.values())
        return {"format_conseille": random.choice([f for f, n in essais.items() if n == moins]), "explorer": True,
                "resume": "Format le moins essayé (test)."}

    # ------------------------------------------------------------------ 2-3. veille + programmation
    def teaser(self) -> dict | None:
        """Le Short devient la bande-annonce de la dernière vidéo longue (si elle est en ligne à son heure)."""
        if not self.cfg.get("teaser", {}).get("actif"):
            return None
        deja = {h.get("teaser_de") for h in self.histo if h.get("teaser_de")
                and h.get("statut") in ("publiee", "programmee", "fabriquee")}
        rates: dict[str, int] = {}
        for h in self.histo:
            if h.get("teaser_de") and h.get("statut") in ("echec", "bloquee"):
                rates[h["teaser_de"]] = rates.get(h["teaser_de"], 0) + 1
        deja |= {v for v, n in rates.items() if n >= 2}  # 2 bandes-annonces ratées : on passe aux satellites
        maintenant = dt.datetime.now(dt.timezone.utc)
        quand = self.horaire(self.creneau_courant)
        sortie_short = dt.datetime.fromisoformat(quand.replace("Z", "+00:00")) if quand else maintenant
        for h in reversed(self.histo):
            if h.get("type") != "longue" or not h.get("video_id") or h["video_id"] == "TEST_VIDEO_ID" \
                    or not h.get("publication") or h["video_id"] in deja or h.get("verrouillee"):
                continue
            pub = dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00"))
            if sortie_short - pub > dt.timedelta(days=3) or sortie_short < pub + dt.timedelta(minutes=30):
                continue
            fiche = h.get("fiche") or {}
            log(f"  → Short bande-annonce de : {h.get('titre')}")
            return {"format": "teaser", "theme": h.get("theme"), "sujet": f"Bande-annonce : {h.get('titre')}",
                    "angle": "Le moment le plus fort de la vidéo longue, raconté en 35 à 45 s sans dévoiler la chute",
                    "signal": f"vidéo longue de la chaîne : {h.get('titre')}", "accroche": "", "titre_ecran": "",
                    "teaser_de": h["video_id"], "lien": h.get("url"), "modele": "teaser",
                    "contexte": json.dumps(fiche, ensure_ascii=False)[:CONTEXTE_LONGUE]}
        return None

    def satellite(self) -> dict | None:
        """Short satellite d'une vidéo longue récente (Anthony, 30/11 : « adapter les Shorts à propos des longues, en
        complément ou en résumé »). Après la bande-annonce, les Shorts suivants partent de la dernière longue : résumé
        d'UN point fort ou complément inédit, toujours avec renvoi vers la longue. 1 requête au lieu de 2.
        Audit 30/11 : chaque satellite est écrit dans un STYLE imposé par le code (formats prioritaires du bilan :
        POV / avant-après), à tour de rôle, pour que le test des styles continue (expérience styles_short)."""
        c = self.cfg.get("satellites") or {}
        if not c.get("actif"):
            return None
        maintenant = dt.datetime.now(dt.timezone.utc)
        quand = self.horaire(getattr(self, "creneau_courant", 0))
        sortie_short = dt.datetime.fromisoformat(quand.replace("Z", "+00:00")) if quand else maintenant
        faits: dict[str, list[dict]] = {}
        echecs: dict[str, int] = {}
        for h in self.histo:
            if h.get("satellite_de") and h.get("statut") in ("publiee", "programmee", "fabriquee"):
                faits.setdefault(h["satellite_de"], []).append(h)
            elif h.get("satellite_de") and h.get("statut") in ("echec", "bloquee"):
                echecs[h["satellite_de"]] = echecs.get(h["satellite_de"], 0) + 1
        styles = {f["id"]: f["description"] for f in self.formats}
        prio = ([f for f in formats_prioritaires(False) if f in styles]
                or [f for f in ("pov_immersif", "avant_apres") if f in styles] or list(styles)[:1])
        n_style = {f: sum(1 for v in faits.values() for x in v if x.get("style") == f) for f in prio}
        style = min(prio, key=lambda f: n_style[f])  # le style le moins fait (à égalité : l'ordre du bilan)
        for h in reversed(self.histo):
            if h.get("type") != "longue" or not h.get("video_id") or h["video_id"] == "TEST_VIDEO_ID" \
                    or not h.get("publication") or h.get("verrouillee") \
                    or h.get("statut") not in ("publiee", "programmee"):
                continue
            pub = dt.datetime.fromisoformat(h["publication"].replace("Z", "+00:00"))
            if sortie_short - pub > dt.timedelta(days=c.get("fenetre_jours", 6)) \
                    or sortie_short < pub + dt.timedelta(minutes=30):
                continue
            deja = faits.get(h["video_id"], [])
            if len(deja) >= c.get("par_longue", 2) or echecs.get(h["video_id"], 0) >= 2:
                continue  # (2 satellites ratés pour cette longue : on n'insiste plus, Short tendance)
            types = c.get("types") or ["resume", "complement"]
            # les 2 types alternent sur toute la chaîne (expérience shorts_satellites), jamais 2 fois le même par longue ;
            # décalage d'une semaine sur l'autre : le même jour de la semaine n'a pas toujours le même type (audit 30/11)
            n_total = sum(len(v) for v in faits.values()) + sortie_short.isocalendar()[1]
            voulu = types[n_total % len(types)]
            if voulu in {x.get("satellite_type") for x in deja}:
                voulu = next((t for t in types if t not in {x.get("satellite_type") for x in deja}), voulu)
            fiche = _fiche_satellite(h.get("fiche") or {})
            ba = [x for x in self.histo if x.get("teaser_de") == h["video_id"]
                  and x.get("statut") in ("publiee", "programmee", "fabriquee")]
            # anti-doublon : un satellite peut reprendre SA longue, jamais le sujet d'une autre vidéo
            autres = [x for x in self.histo if x.get("video_id") != h["video_id"]
                      and x.get("satellite_de") != h["video_id"]]
            r, refus = {}, []
            for _ in range(2):
                try:
                    r = self._ask("programmateur_satellite",
                                  f"Vidéo longue : {h.get('titre')}\nFiche :\n{fiche}"
                                  + (("\n\nBande-annonce déjà faite (ne reprends pas son moment) : "
                                      + " / ".join(str(x.get(k)) for x in ba for k in ("titre_ecran", "titre")
                                                   if x.get(k))) if ba else "")
                                  + "\n\nSatellites déjà faits à partir d'elle :\n"
                                  + ("\n".join(f"- [{x.get('satellite_type')}] {x.get('sujet')}" for x in deja) or "(aucun)")
                                  + f"\n\nType demandé : {voulu}\nStyle imposé : {style} — {styles[style]}"
                                  + f"\n\n# Modèles\n{modeles.liste_texte(self.cfg)}"
                                  + (("\n\n# INTERDIT (sujets déjà traités par d'autres vidéos de la chaîne)\n- "
                                      + "\n- ".join(refus)) if refus else "")
                                  + self._ctx("veilleur"))
                except Exception as e:  # noqa: BLE001
                    log(f"  ! satellite impossible ({str(e)[:100]}) : Short tendance à la place")
                    return None
                r = r if isinstance(r, dict) else {}
                r.pop("wiki", None)  # la clé Wikipédia est calculée par le code, jamais reprise de l'IA
                autre = doublons.doublon_de(r, autres) if str(r.get("sujet") or "").strip() else None
                if not autre:
                    break
                log(f"  ✗ satellite écarté (doublon de « {autre.get('sujet') or autre.get('titre')} »)")
                refus.append(str(autre.get("sujet") or autre.get("titre")))
                r = {}
            if not str(r.get("sujet") or "").strip():
                log("  ! satellite : aucun sujet utilisable, Short tendance à la place")
                return None
            sujet = {"format": "satellite", "theme": r.get("theme") or h.get("theme"), "sujet": str(r["sujet"]).strip(),
                     "angle": r.get("angle", ""), "accroche": r.get("accroche", ""),
                     "titre_ecran": r.get("titre_ecran", ""),
                     "signal": f"vidéo longue de la chaîne : {h.get('titre')}", "satellite_de": h["video_id"],
                     # type et style imposés par le code (alternances mesurées : shorts_satellites, styles_short)
                     "satellite_type": voulu, "style": style, "lien": h.get("url"), "modele": r.get("modele"),
                     "contexte": fiche,
                     **({"wiki": r["wiki"]} if r.get("wiki") else {})}
            sujet["modele"] = modeles.choisir(self.cfg, sujet)["id"]
            log(f"  → Short satellite ({sujet['satellite_type']}, style {sujet['style']}) de « {h.get('titre')} » : "
                f"{sujet['sujet']}")
            return sujet
        return None

    def sujet_force(self) -> dict | None:
        """13/12 (Anthony : « corrige le short Miss France et sors-le ») : sujet demandé, data/sujets_forces.json.
        Il passe avant le veilleur jusqu'à `jusqu_au`, tant qu'aucune vidéo de ce sujet n'est faite."""
        fichier = DATA / "sujets_forces.json"
        if mock_mode() or not fichier.exists():
            return None
        s = json.loads(fichier.read_text(encoding="utf-8")).get(self.type_video)
        if not s or str(s.get("jusqu_au", "")) < dt.datetime.now(PARIS).date().isoformat() \
                or any(h.get("sujet") == s["sujet"] and h.get("type", "short") == self.type_video
                       for h in doublons.traites(self.histo)):  # même nom = déjà fait (« Miss France » : mots trop communs)
            return None
        sujet = {k: v for k, v in s.items() if k != "jusqu_au"}
        self.modele = modeles.choisir(self.cfg, sujet)
        sujet["modele"] = self.modele["id"]
        if not medias.assez_de_photos(sujet, self.type_video == "longue"):
            # 29/12 : un texte écrit et vérifié par Claude a été remplacé EN SILENCE par une idée du veilleur. Il sera
            # relu de toute façon : les images se retouchent à la relecture.
            if not sujet.get("script_claude"):
                return None
            log("  ! texte de Claude gardé malgré le peu de photos libres : images à revoir à la relecture")
        log(f"  → sujet demandé [{sujet['format']}] {sujet['sujet']}")
        return sujet

    def choisir_sujet(self, analyse: dict) -> dict:
        force = self.sujet_force()
        if force:
            return force
        garde = reprise.sujet(self.type_video, doublons.traites(self.histo))
        if garde:
            log(f"  → reprise du sujet d'un essai interrompu : {garde['sujet']}")
            self.modele = modeles.choisir(self.cfg, garde)
            return garde
        t = self.teaser() or self.satellite()
        if t:
            return t
        signaux = tendances.collecter(self.yt)
        self._sauve("signaux", signaux)
        bloc = "\n\n".join(f"## {k}\n" + "\n".join(f"- {x}" for x in v[:25]) for k, v in signaux.items() if v)
        formats = "\n".join(f"- {f['id']} : {f['description']}" for f in self.formats)
        deja = "\n".join(f"- {s}" for s in self._deja())
        today = dt.datetime.now(PARIS).strftime("%A %d %B %Y")
        impose = analyse.get("format_conseille") if analyse.get("explorer") is False else None
        consigne = (f"\n\n# FORMAT IMPOSÉ\nToutes les idées doivent être au format « {impose} » (celui qui marche "
                    "le mieux sur la chaîne).") if impose else ""
        liste = self._idees_sans_doublon("veilleur", f"Nous sommes le {today}.\n\n# Signaux\n{bloc}\n\n# Formats\n"
                                         f"{formats}\n\n# Format conseillé\n{json.dumps(analyse, ensure_ascii=False)}\n\n"
                                         f"# Déjà traités (INTERDITS, même avec un autre angle)\n{deja}"
                                         + consigne + self._ctx("veilleur"))
        if impose:
            liste = [i for i in liste if i.get("format") == impose] or liste
        choix = self._ask("programmateur", "Idées (index à partir de 0) :\n" + json.dumps(doublons.sans_cle(liste), ensure_ascii=False)
                          + "\n\n# Modèles (classe le sujet choisi dans UN modèle selon sa nature)\n"
                          + modeles.liste_texte(self.cfg)
                          + f"\n\nFormat conseillé : {json.dumps(analyse, ensure_ascii=False)}\n\nDéjà traités :\n{deja}"
                          + self._ctx("veilleur"))
        idx = choix.get("choix", 0)
        base = liste[idx] if isinstance(idx, int) and 0 <= idx < len(liste) else liste[0]
        sujet = self._verifier_choix({**base, **{k: v for k, v in choix.items() if v}}, liste, base)
        if impose or sujet.get("format") not in [f["id"] for f in self.formats]:
            sujet["format"] = impose or analyse["format_conseille"]
        if sujet.get("sujet") != base.get("sujet") and not medias.assez_de_photos(sujet, False):
            sujet = {**base, "format": sujet["format"]}  # sujet réécrit sans photos : l'idée vérifiée
        sujet["modele"] = modeles.choisir(self.cfg, sujet)["id"]
        log(f"  → [{sujet['format']} / modèle {sujet['modele']}] {sujet.get('sujet')}")
        return sujet

    # ------------------------------------------------------------------ 4-5. script + vérification
    def _sources(self, sujet: dict) -> dict:
        """11/12 (audit) : une seule base de faits (Wikipédia : article exact + passages de l'angle) pour le scénariste,
        le vérificateur et le contrôle déterministe des chiffres ; enregistrée pour la relecture (sources.json)."""
        cle = str(sujet.get("sujet")) + "|" + str(sujet.get("angle"))
        if self._src.get("cle") != cle:
            src = tendances.sources_sujet(sujet)
            src["complet"] = (src.get("complet") or "") + self._actus_recentes(sujet)
            self._src = {"cle": cle, **src}
            self._sauve("sources", {"titre": src.get("titre"), "llm": src.get("llm", "")[:20000]})
        return self._src

    def _mots_maxi(self) -> int:
        """12/12 : compté avec le débit RÉEL de la voix (2,7 mots/s), pas le débit visé (3,0) : 126 mots « permis »
        ont donné 53 s, 26 plans et les mêmes portraits répétés."""
        v = self.cfg["voix"]
        return int(v.get("debit_reel", v["debit_cible"]) * self.cfg["format"]["duree_max"] * 0.95)

    def _raccourcir(self, script: dict, sujet: str = "") -> dict:
        """Audit 02/12 : plus aucun contrôle ne bloquait un Short trop long après les 2 tours de corrections (ancien
        réflexe de 12-15 phrases → plus de 45 s, voire plus de 60 s, ce qui fausserait l'expérience shorts_duree).
        On retire alors, parmi les phrases du MILIEU (l'accroche et les 2 dernières, chute + appel, restent), la plus
        longue, jusqu'à rentrer dans le format. Retirer une phrase déjà vérifiée n'ajoute aucun fait faux."""
        f = self.cfg["format"]
        maxi = self._mots_maxi()
        mini = int(self.cfg["voix"]["debit_cible"] * f.get("duree_min", 30) * 0.97)
        ph = list(script.get("phrases") or [])
        total = sum(nb_mots(p) for p in ph)
        avant = (len(ph), total)
        while (len(ph) > f["phrases_max"] or total > maxi) and len(ph) > 4:
            # la plus longue parmi celles dont le retrait laisse le texte au-dessus du minimum
            noms = faits.noms_du_sujet(sujet)  # 25/12 : jamais la seule phrase qui nomme le sujet
            nommees = [k for k, p in enumerate(ph) if faits.nomme(p, noms)]
            retirables = [k for k in range(1, len(ph) - 2) if total - nb_mots(ph[k]) >= mini and nommees != [k]]
            if len(ph) - 1 < f["phrases_min"] or not retirables:
                break  # on préfère un Short un peu long à un Short trop court
            i = max(retirables, key=lambda k: nb_mots(ph[k]))
            total -= nb_mots(ph[i])
            del ph[i]
        if (len(ph), total) != avant:
            log(f"  ! texte trop long après vérification ({avant[0]} phrases, {avant[1]} mots) → {len(ph)} phrases, "
                f"{total} mots (phrases du milieu retirées)")
            script["phrases"] = ph
        return script

    def completer(self, sujet: dict, script: dict) -> dict:
        """Audit 30/11 : le vérificateur peut retirer des phrases fausses → le Short repasserait sous la durée minimale.
        Dans ce cas seulement (1 requête de plus), le scénariste complète sans toucher aux phrases vérifiées.
        Audit 02/12 : et s'il est trop long (plus de phrases_max ou de mots que la durée maximale n'en permet),
        on retire les phrases les plus longues du milieu (`_raccourcir`)."""
        f = self.cfg["format"]
        mini = int(self.cfg["voix"]["debit_cible"] * f.get("duree_min", 30) * 0.97)
        script = self._raccourcir(script, str(sujet.get("sujet") or ""))
        ph = script.get("phrases") or []
        total = sum(nb_mots(p) for p in ph)
        if total >= mini and len(ph) >= f["phrases_min"]:
            return script
        log(f"  ! après vérification : {total} mots, {len(ph)} phrases → le scénariste complète")
        try:
            r = self._ask("scenariste", f"Sujet : {sujet.get('sujet')}\nVoici un script VÉRIFIÉ, trop court ({total} mots, "
                          f"il en faut au moins {mini}, et {f['phrases_min']} à {f['phrases_max']} phrases). Ajoute "
                          "1 à 3 phrases de développement VRAIES et sûres (aucun chiffre ni date douteux) avant "
                          "l'avant-dernière phrase, sans modifier les autres. Au plus "
                          f"{self._mots_maxi()} mots au total. Renvoie le script complet au même format.\n\n"
                          + "\n".join(f"{i}. {p}" for i, p in enumerate(ph, 1)))
            nouv = [p for p in r.get("phrases") or [] if isinstance(p, str) and p.strip()]
            if len(nouv) > len(ph) and sum(nb_mots(p) for p in nouv) > total and all(p in nouv for p in ph[-2:]):
                script["phrases"] = nouv
                log(f"  script complété : {sum(nb_mots(p) for p in nouv)} mots, {len(nouv)} phrases")
        except Exception as e:  # noqa: BLE001
            log(f"  ! complément impossible ({str(e)[:100]}) : la voix ira moins vite pour tenir la durée minimale")
        return script

    def _defauts(self, s: dict) -> list[str]:
        f, ph = self.cfg["format"], s.get("phrases") or []
        d = []
        if not f["phrases_min"] <= len(ph) <= f["phrases_max"]:
            d.append(f"il faut entre {f['phrases_min']} et {f['phrases_max']} phrases (tu en as {len(ph)})")
        for i, p in enumerate(ph, 1):
            n = nb_mots(p)
            if n > 18 or n < 4:
                d.append(f"phrase {i} : {n} mots, il en faut 4 à 18")
        if ph and nb_mots(ph[0]) > 12:
            d.append("l'accroche (phrase 1) doit faire 12 mots maximum")
        total = sum(nb_mots(p) for p in ph)
        maxi = self._mots_maxi()
        if total > maxi:
            d.append(f"texte trop long ({total} mots), {maxi} maximum")
        mini = int(self.cfg["voix"]["debit_cible"] * f.get("duree_min", 30) * 0.97)
        if total < mini:
            d.append(f"texte trop court ({total} mots), {mini} minimum : le Short doit durer au moins "
                     f"{f.get('duree_min', 30)} secondes")
        return d

    def ecrire_script(self, sujet: dict, analyse: dict) -> dict:
        if sujet["format"] == "teaser":
            fmt = {"id": "teaser", "description": self.cfg["teaser"]["description"]}
        elif sujet["format"] == "satellite":
            st = next((f for f in self.formats if f["id"] == sujet.get("style")), None)
            fmt = {"id": "satellite", "description": (self.cfg.get("satellites") or {}).get("description", "")
                   + (f" STYLE IMPOSÉ : {st['id']} — {st['description']}." if st else "")}
        else:
            fmt = next((f for f in self.formats if f["id"] == sujet["format"]), self.formats[0])
        demande = (f"Format : {fmt['id']} — {fmt['description']}\nSujet : {sujet.get('sujet')}\nAngle : "
                   f"{sujet.get('angle', '')}\nSignal d'actualité : {sujet.get('signal', '')}\nAccroche proposée : "
                   f"{sujet.get('accroche', '')}\nTitre écran proposé : {sujet.get('titre_ecran', '')}\n"
                   + self._ctx("scenariste"))
        from . import securite

        demande += securite.texte_cadre(sujet)  # sujet de guerre / nazisme : cadre éducatif (audit 06/12)
        # 08/12 : écrit sans sources, le texte était vidé par le vérificateur (Versailles : 6 phrases sur 8 creuses)
        sources = self._sources(sujet).get("llm", "")
        if sources:
            demande += ("\n\nSources (chaque phrase apporte un fait précis et DIFFÉRENT tiré d'elles : date, chiffre, "
                        "nom, scène ; aucune généralité, aucune redite, rien d'inventé) :\n" + sources)
        if sujet["format"] != "teaser":
            demande += modeles.consigne(modeles.choisir(self.cfg, sujet), False)
        if sujet["format"] == "teaser":
            demande += ("\n\nContenu de la vidéo longue (fiche) :\n" + sujet.get("contexte", "")
                        + "\n\nRègle spéciale bande-annonce : raconte le moment le plus fort en gardant le mystère, et "
                        "la DERNIÈRE phrase renvoie vers la vidéo complète sur la chaîne (au lieu de l'appel à l'abonnement), "
                        "par exemple « La suite de l'histoire est dans la vidéo complète sur la chaîne. » "
                        "Le « titre_ecran » ne pose pas une question à laquelle seule la vidéo longue répond.")
        if sujet["format"] == "satellite":
            genre = ("RÉSUMÉ d'un point fort de la vidéo (raconte-le autrement, sans dévoiler sa révélation finale)"
                     if sujet.get("satellite_type") == "resume" else
                     "COMPLÉMENT : un fait vrai lié au sujet que la vidéo ne raconte pas (vérifiable, rien d'inventé)")
            demande += ("\n\nContenu de la vidéo longue dont part ce Short (fiche) :\n" + sujet.get("contexte", "")
                        + f"\n\nRègle spéciale Short satellite — {genre}. Le Short est une histoire COMPLÈTE qui tient "
                        "seule (pas une bande-annonce). La DERNIÈRE phrase, courte, DOIT contenir le renvoi vers la "
                        "vidéo complète du Gardien sur la chaîne ET l'appel à l'abonnement du modèle (le but des "
                        "Shorts = des abonnés), par exemple « Le dossier complet est sur la chaîne : abonne-toi pour "
                        "ne rien rater. »")
        script = self._ask("scenariste", demande)
        for _ in range(2):
            d = self._defauts(script)
            if not d:
                break
            log(f"  scénariste : {len(d)} correction(s) demandée(s)")
            script = self._ask("scenariste", demande + "\n\nTa version :\n" + json.dumps(script, ensure_ascii=False)
                               + "\n\nCorrige et renvoie le JSON complet :\n- " + "\n- ".join(d))
        script["phrases"] = [p.strip() for p in script.get("phrases") or [] if isinstance(p, str) and p.strip()]
        if not script["phrases"]:
            raise RuntimeError("le scénariste n'a renvoyé aucune phrase")
        return script

    @staticmethod
    def _actus_recentes(sujet: dict) -> str:
        """Titres Google Actualités sur le sujet : la référence pour les faits récents (sans recherche web Gemini)."""
        if mock_mode():
            return ""
        titres: list[str] = []
        for q in (sujet.get("signal"), sujet.get("sujet")):
            if q and not titres:
                try:
                    titres = tendances.google_actus(q[:120], 10)
                except Exception:  # noqa: BLE001
                    titres = []
        return ("\n\nActualités récentes (Google Actualités, titres du jour) :\n" + "\n".join(f"- {t}" for t in titres)) if titres else ""

    def verifier(self, sujet: dict, script: dict, contexte: str | None = None, nom: str = "verification",
                 minimum: int | None = None) -> dict:
        """11/12 (audit, directive 18) : FERMÉ par défaut. Un verdict par phrase est exigé (sinon on redemande une fois),
        une panne ou une réponse invalide à N'IMPORTE QUEL tour = vérification impossible, et les corrections du
        dernier tour ne sont jamais gardées sans relecture : la phrase encore douteuse est retirée."""
        if contexte is None:
            contexte = self._sources(sujet).get("llm", "")
        contexte = (contexte or "") + self._actus_recentes(sujet)
        minimum_phrases = minimum if minimum is not None else self.cfg["format"]["phrases_min"] - 1
        tours = self.cfg["garde_fous"]["tours_verification"]
        for tour in range(tours + 1):
            script["phrases"] = [p for p in script.get("phrases") or [] if isinstance(p, str) and p.strip()]
            n = len(script["phrases"])
            texte = "\n".join(f"{i}. {p}" for i, p in enumerate(script["phrases"], 1))
            demande = (f"Sujet : {sujet.get('sujet')}\n\nScript :\n{texte}\n\nSources de référence :\n"
                       f"{contexte or '(aucune)'}" + tendances.bloc_croise(self._sources(sujet), script["phrases"])
                       + f"\n\nDonne exactement {n} verdicts, un par phrase (1 à {n}).")
            titre = str(script.get("titre_ecran") or "") if sujet.get("format") != "teaser" else ""
            if titre:
                demande += (f"\n\nTitre à l'écran : « {titre} ». C'est une promesse : réponds aussi « titre_tenu » "
                            "et, si false, « manque ».")
                if script["phrases"] and script["phrases"][0].rstrip().endswith("?"):
                    # 29/12 (Short Canette : « servait uniquement à ouvrir ? » jamais répondu)
                    demande += (" L'accroche (phrase 1) pose une question : elle est aussi une promesse ; si aucune "
                                "phrase n'y répond, « titre_tenu » = false.")
            v = None
            for essai in range(2):
                try:
                    v = self._ask("verificateur", demande if not essai else demande + "\n\nATTENTION : ta réponse "
                                  f"précédente ne donnait pas un verdict pour CHACUNE des {n} phrases.",
                                  web=True, temperature=0.2)
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    log(f"  ! vérificateur indisponible ({str(e)[:100]})")
                    self.faits["cause_panne"] = str(e)[-250:]
                    v = None
                    break
                vus = {_entier(x.get("phrase"), 0) for x in v.get("verdicts") or [] if isinstance(x, dict)}
                if isinstance(v.get("verdicts"), list) and set(range(1, n + 1)) <= vus:
                    break
                log(f"  ! vérificateur : verdicts incomplets ({len(vus & set(range(1, n + 1)))}/{n})")
                v = {**v, "incomplet": True}
            if v is None or v.get("incomplet"):
                self.faits["impossible"] = True
                break
            self._sauve(f"{nom}_{tour + 1}", v)
            if str(v.get("premisse_confirmee")).lower() == "false":
                self.faits["premisse_douteuse"] = True
                self._detail_premisse(nom, tour, v, script["phrases"])
            elif self.faits.get("premisse_detail"):
                self.faits["premisse_detail"][-1]["confirmee_ensuite"] = True
            self.faits.pop("titre_non_tenu", None)  # seul le dernier avis compte
            if titre and str(v.get("titre_tenu")).strip().lower() in ("false", "non", "faux"):
                self.faits["titre_non_tenu"] = str(v.get("manque") or "aucune phrase n'y répond")[:200]
            elif titre and v.get("titre_tenu") is None:
                log("  ! vérificateur : pas d'avis sur le titre à l'écran (le contrôle final juge)")
            pb = [x for x in v.get("verdicts") or [] if isinstance(x, dict) and x.get("verdict") in ("imprecis", "faux")]
            if not pb:
                log(f"  ✓ faits vérifiés (tour {tour + 1})")
                break
            log(f"  vérificateur : {len(pb)} phrase(s) à corriger (tour {tour + 1})")
            if not tour and minimum is None and 2 * len(pb) >= n:
                self.faits["texte_vide"] = True
            for x in pb:
                i = _entier(x.get("phrase"), 0) - 1
                if 0 <= i < n:
                    if tour < tours and x.get("correction"):
                        script["phrases"][i] = str(x["correction"]).strip()
                    else:  # faux sans correction, ou dernier tour : la correction ne serait jamais relue
                        self.faits.setdefault("retirees", []).append(
                            f"[{x.get('verdict')}] {script['phrases'][i][:90]} — {str(x.get('source') or '')[:60]}")
                        script["phrases"][i] = ""
            script["phrases"] = [p for p in script["phrases"] if p]
        if self.faits.get("impossible"):
            raise RuntimeError("vérification des faits impossible (vérificateur en panne ou réponse incomplète) : "
                               + str(self.faits.get("cause_panne") or "verdicts incomplets"))
        if len(script["phrases"]) < minimum_phrases:
            from .config import noter_echec

            noter_echec("short", {"sujet": sujet.get("sujet"), "raison": "faits impossibles à valider",
                                  "phrases_restantes": len(script["phrases"]), "minimum": minimum_phrases,
                                  "retirees": self.faits.get("retirees", [])[:12]})
            raise RuntimeError("faits impossibles à valider : sujet abandonné par prudence")
        script["phrases"], reste = exigences.retirer_preuves(script["phrases"], minimum_phrases)
        if reste:
            self.faits["preuve_inventee"] = True
        return script

    def _detail_premisse(self, passe: str, tour: int, v: dict, phrases: list[str]) -> None:
        """29/12 (Shorts Caddie et Canette refusés « premisse_douteuse » sans que personne puisse dire pourquoi : le
        journal ne le dit pas et l'artefact n'est pas lisible à distance) : ce que le vérificateur a contesté."""
        contestees = []
        for x in v.get("verdicts") or []:
            if isinstance(x, dict) and x.get("verdict") in ("imprecis", "faux"):
                k = _entier(x.get("phrase"), 0) - 1
                texte = str(phrases[k])[:120] if 0 <= k < len(phrases) else ""
                contestees.append(f"[{x.get('verdict')}] {texte} — {str(x.get('source') or '')[:100]}")
        self.faits.setdefault("premisse_detail", []).append(
            {"passe": passe, "tour": tour + 1, "risque": str(v.get("risque") or "")[:300],
             "accroche": " ".join(str(p) for p in phrases[:2])[:240], "contestees": contestees[:8]})

    def _noter_premisse(self, genre: str, nom_sujet: str) -> None:
        """Refus « fait central non confirmé » : gardé dans data/echecs_detail.json pour le contrôle de Claude."""
        from . import popularite
        from .config import noter_echec

        noter_echec(genre, {"sujet": nom_sujet, "raison": "premisse_douteuse",
                            "article": (getattr(self, "_src", None) or {}).get("titre"),
                            "reserve_libre": popularite.reserve_libre(getattr(self, "histo", []) or []),
                            "premisse": (self.faits.get("premisse_detail") or [])[:4]})

    def reecrire(self, sujet: dict, script: dict, defauts: list[str]) -> dict:
        """11/12 : le scénariste corrige les phrases que le contrôle DÉTERMINISTE refuse (nombre absent des sources,
        phrase sans fait, scène inventée, doublon), avec les sources sous les yeux."""
        ph = script.get("phrases") or []
        r = self._ask("scenariste", f"Sujet : {sujet.get('sujet')}\nAngle : {sujet.get('angle', '')}\n\nTon script :\n"
                      + "\n".join(f"{i}. {p}" for i, p in enumerate(ph, 1))
                      + "\n\nCes phrases sont REFUSÉES par le contrôle des faits :\n- " + "\n- ".join(defauts)
                      + "\n\nRéécris SEULEMENT ces phrases, les autres restent mot pour mot. Règles : un nombre absent "
                        "des sources est remplacé par le nombre EXACT de la source (même unité) ou retiré ; une phrase "
                        "sans fait reçoit un fait précis TIRÉ DES SOURCES (date, nom propre, chiffre) ; une scène "
                        "inventée ou un « selon certains » devient un fait sourcé ; une phrase répétée est remplacée par "
                        "un fait nouveau. Garde l'accroche (phrase 1) et la dernière phrase. Même nombre de phrases, "
                        "même format JSON."
                      + f"\nTitre à l'écran actuel : « {script.get('titre_ecran', '')} ». S'il est refusé : remplace une "
                        "phrase du milieu par la réponse tirée des sources ; si elles ne la donnent pas, écris un "
                        "autre « titre_ecran » que le texte tient."
                      + ("\nShort satellite : ne dévoile pas la révélation de la vidéo longue, change plutôt le titre."
                         if sujet.get("format") == "satellite" else "")
                      + f"\nAu plus {self._mots_maxi()} mots au total."
                      + f"\n\nSources (seule base autorisée) :\n{self._sources(sujet).get('llm', '')}")
        nouv = [p.strip() for p in r.get("phrases") or [] if isinstance(p, str) and p.strip()]
        if len(nouv) < self.cfg["format"]["phrases_min"] - 1:
            raise RuntimeError("le scénariste n'a pas renvoyé de script corrigé")
        titre = str(r.get("titre_ecran") or "").strip() or script.get("titre_ecran")
        return {**script, "phrases": nouv, "titre_ecran": titre}

    def _corriger_avant_verif(self, sujet: dict, script: dict, nom_sujet: str) -> dict:
        """21/12 (refonte) : un défaut que le CODE voit déjà (chiffre absent des sources, phrase vague, chronologie, référent
        orphelin…) est réécrit AVANT le vérificateur LLM : celui-ci ne relit pas un texte condamné (−2 à −6 appels forts par
        échec, quota Gemini épuisé presque chaque jour). Une réécriture au plus ; si elle échoue, le texte passe tel quel."""
        src = self._sources(sujet).get("complet", "")
        defauts = faits.defauts_texte(script["phrases"], src, nom_sujet)
        if not defauts:
            return script
        log(f"  ! le code voit {len(defauts)} défaut(s) avant le vérificateur : réécriture d'abord — {defauts[0][:100]}")
        try:
            nouveau = self.reecrire(sujet, script, defauts)
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  réécriture avant vérification impossible ({str(e)[:100]}) : le texte passe tel quel")
            return script
        self._sauve("controle_texte_avant_verif", {"avant": script["phrases"], "defauts": defauts, "apres": nouveau["phrases"]})
        return nouveau

    @staticmethod
    def _titre_neutre(sujet: dict) -> str:
        """Titre à l'écran sans promesse : le nom du sujet, jamais coupé (un satellite a une phrase pour sujet)."""
        nom = str(sujet.get("sujet") or "").split(" : ")[0].strip()
        return nom if nom and len(nom.split()) <= 7 else "Faits Cachés"

    def texte_fiable(self, sujet: dict, analyse: dict) -> dict:
        """11/12 (directive 18) : texte écrit, vérifié, complété, puis contrôlé par le CODE (`faits.defauts_texte`).
        Au plus 2 réécritures, chacune revérifiée ; sinon le Short est abandonné AVANT voix, images et envoi."""
        self.faits = {}
        ecrit = sujet.get("script_claude")  # 14/12 : texte écrit et vérifié par Claude (data/sujets_forces.json)
        if ecrit:  # 14/12 : tout jour ; la vidéo attend alors la relecture de Claude (voir la publication)
            log("  texte fourni par Claude : ni scénariste ni vérificateur")
            return {**ecrit, "phrases": list(ecrit["phrases"])}
        deja = reprise.contenu(self.type_video, sujet.get("sujet"))
        if deja:
            return deja["script"]
        if not (self._sources(sujet).get("complet") or "").strip():  # audit 11/12 : rien pour vérifier = rien n'est écrit
            raise RuntimeError("aucune source (Wikipédia, actualités) pour vérifier le texte : sujet abandonné")
        nom_sujet = str(sujet.get("sujet") or "")
        script = reprise.brouillon(self.type_video, nom_sujet)  # 21/12 : brouillon déjà écrit, panne avant la vérification
        if not script:
            pauvre = faits.source_pauvre(self._sources(sujet).get("complet", ""))  # 21/12 : pré-vol gratuit
            if pauvre:
                raise RuntimeError(f"sujet abandonné avant tout appel fort : {pauvre}")
            script = self.ecrire_script(sujet, analyse)
            reprise.garder_brouillon(self.type_video, sujet, script)
        try:
            return self._texte_verifie(sujet, script, nom_sujet)
        except RuntimeError as e:  # refus sur le FOND : jamais repris ; panne ou quota : le brouillon reste
            if any(k in str(e) for k in ("texte non conforme", "texte refusé", "faits impossibles", "titre écran")):
                reprise.retirer_brouillon(self.type_video, nom_sujet)
            raise

    def _texte_verifie(self, sujet: dict, script: dict, nom_sujet: str) -> dict:
        titres_refuses: set[str] = set()
        for essai in range(3):
            self._brouillon = script
            script = self._raccourcir(script, nom_sujet)  # 12/12 : avant la vérification, pour ne rien retirer après
            script = self._corriger_avant_verif(sujet, script, nom_sujet)  # 21/12 : le code d'abord, les appels forts ensuite
            script = self.verifier(sujet, script, nom=f"verification_{essai + 1}")
            avant = list(script["phrases"])
            script = self.completer(sujet, script)
            if script["phrases"] != avant:  # ajout OU retrait (le retrait peut ôter la réponse au titre) : revérifié
                script = self.verifier(sujet, script, nom=f"verification_complement_{essai + 1}")
            souple = exigences.reparer_au_lieu_de_bloquer(self.cfg)
            bloquants = [k for k in ("premisse_douteuse", "texte_vide", "preuve_inventee")
                         if self.faits.get(k) and not (souple and k == "texte_vide")]
            if bloquants and (self.cfg.get("controle_publication") or {}).get("bloquer_avant_envoi", True):
                if "premisse_douteuse" in bloquants:
                    self._noter_premisse("short", nom_sujet)
                raise RuntimeError(f"texte refusé avant fabrication : {', '.join(bloquants)}")
            script = {**script, "phrases": [faits.corriger_accords(str(p)) for p in script["phrases"]]}  # 20/12
            defauts = faits.defauts_texte(script["phrases"], self._sources(sujet).get("complet", ""), nom_sujet)
            promis = (faits.compte_non_tenu(str(script.get("titre_ecran") or ""), script["phrases"])  # 27/12
                      or faits.chiffre_du_titre_absent(str(script.get("titre_ecran") or ""), script["phrases"], nom_sujet))
            if promis:
                self.faits.setdefault("titre_non_tenu", promis)
            if self.faits.get("titre_non_tenu"):  # 12/12 : vu seulement au contrôle final, voix et images perdues
                titres_refuses.add(str(script.get("titre_ecran") or ""))
                if essai == 2 and not defauts:  # seul le titre reste : titre sans promesse plutôt qu'un Short perdu
                    log(f"  titre « {script.get('titre_ecran')} » jamais tenu → titre neutre")
                    script = {**script, "titre_ecran": self._titre_neutre(sujet)}
                    self.faits.pop("titre_non_tenu")
                else:
                    defauts.append(f"titre à l'écran « {script.get('titre_ecran')} » : promesse non tenue "
                                   f"({self.faits['titre_non_tenu']})")
            self._sauve(f"controle_texte_{essai + 1}", {"phrases": script["phrases"], "defauts": defauts})
            if defauts and essai == 2 and souple:
                # 13/12 : réparer plutôt que jeter — la phrase encore refusée est retirée, s'il en reste assez
                propres = list(script["phrases"])
                for _ in range(3):
                    d2 = faits.defauts_texte(propres, self._sources(sujet).get("complet", ""), nom_sujet)
                    n = {int(x) for d in d2 for x in re.findall(r"\d+", d.split(":")[0])[-1:]}
                    if not n:
                        break
                    propres = [p for i, p in enumerate(propres, 1) if i not in n]
                if not faits.defauts_texte(propres, self._sources(sujet).get("complet", ""), nom_sujet) \
                        and len(propres) >= self.cfg["format"]["phrases_min"] - 1:
                    log(f"  réparation du texte : {len(script['phrases']) - len(propres)} phrase(s) retirée(s)")
                    script, defauts = {**script, "phrases": propres}, []
            if not defauts:
                log(f"  ✓ contrôle du texte par le code : chaque chiffre sourcé, un fait par phrase")
                src = self._sources(sujet).get("complet", "")
                te = str(script.get("titre_ecran") or "")
                if te and faits.nombres_absents([te], src):  # 2e audit 11/12 : le titre à l'écran aussi
                    alt = str(sujet.get("titre_ecran") or "")
                    if alt in titres_refuses:  # jamais de retour à un titre déjà refusé
                        alt = self._titre_neutre(sujet)
                    if not alt or faits.nombres_absents([alt], src):
                        raise RuntimeError(f"titre écran avec un chiffre absent des sources : « {te} »")
                    log(f"  titre écran « {te} » remplacé par « {alt} » (chiffre non sourcé)")
                    script = {**script, "titre_ecran": alt}
                # 01/01 : dernier filet (phrase retirée par la réparation ci-dessus, ou titre de remplacement)
                if faits.chiffre_du_titre_absent(str(script.get("titre_ecran") or ""), script["phrases"], nom_sujet):
                    log(f"  titre écran « {script.get('titre_ecran')} » : chiffre jamais dit → titre neutre")
                    script = {**script, "titre_ecran": self._titre_neutre(sujet)}
                reprise.garder(self.type_video, sujet, {"script": script})
                return script
            log(f"  ! contrôle du texte par le code : {len(defauts)} défaut(s) — {defauts[0][:120]}")
            if essai == 2:
                raise RuntimeError(f"texte non conforme après 2 réécritures : {defauts[0][:200]}")
            script = self.reecrire(sujet, script, defauts)
        return script

    # ------------------------------------------------------------------ 6-7. voix
    def branche_voix(self, sujet: dict, script: dict) -> dict:
        phrases = script["phrases"]
        casting = "\n".join(f"- {k} : {v}" for k, v in self.cfg["voix"]["casting"].items())
        direction = self._ask("directeur_voix", f"Format : {sujet['format']}\nSujet : {sujet.get('sujet')}\n"
                              + (f"Ton du modèle : {modeles.choisir(self.cfg, sujet).get('ton', '')}\n"
                                 if sujet["format"] != "teaser" else "")
                              + f"Voix signature : {self.cfg['voix']['signature']}\nVoix disponibles :\n{casting}\n\n"
                              "Script :\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(phrases, 1)))
        self._sauve("direction_voix", direction)
        meilleur = None
        for prise in range(2):
            brut, moteur = voix.synthetiser(self.cfg, self.gemini, direction, phrases, self.dossier)
            wav, tempo = voix.preparer(self.cfg, brut, phrases, self.dossier / f"voix_prise{prise + 1}.wav")
            qa = {"ok": True, "note": 7}
            if moteur.startswith("Gemini") or mock_mode():
                mp3 = wav.with_suffix(".mp3")
                voix.run(["ffmpeg", "-y", "-i", str(wav), "-b:a", "96k", str(mp3)])
                try:
                    qa = self._ask("controle_voix", "Texte attendu :\n" + "\n".join(phrases), fichiers=[mp3])
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    log(f"  ! contrôle voix impossible ({str(e)[:100]}) : vidéo bloquée avant l'envoi")
                    if "contrôle de la voix impossible" not in self.alertes:  # 11/12 (directive 18)
                        self.alertes.append("contrôle de la voix impossible")
            log(f"  voix {moteur} : note {qa.get('note')}/10 {qa.get('problemes') or ''}")
            if meilleur is None or _entier(qa.get("note"), 0) > _entier(meilleur[2].get("note"), 0):
                meilleur = (wav, moteur, qa, tempo)
            if qa.get("ok"):
                break
            if prise == 0:
                direction["consigne"] = (str(direction.get("consigne") or "") + " " + str(qa.get("conseil") or "")).strip()
                log("  ↻ nouvelle prise de voix")
        wav, moteur, qa, tempo = meilleur
        # 11/12 (audit, directive 18) : une voix refusée deux fois ne part plus « faute de mieux »
        controlee = moteur.startswith("Gemini") or mock_mode()
        if controlee and qa.get("ok") is not True and "contrôle de la voix impossible" not in self.alertes:
            self.alertes.append(f"voix refusée par le contrôle ({qa.get('note')}/10)")
        final = self.dossier / "voix.wav"
        shutil.copy(wav, final)
        mots, score = voix.horodater(self.cfg, self.compteur, final, phrases, score=True)
        if 0 <= score < 0.6 and not moteur.startswith("Edge"):
            log("  ✋ voix incomplète ou déformée : nouvelle voix (secours)")
            brut, moteur = voix.synthetiser(self.cfg, self.gemini, {**direction, "forcer_edge": True}, phrases,
                                            self.dossier, nom="voix_secours")
            wav, _ = voix.preparer(self.cfg, brut, phrases, self.dossier / "voix_prise3.wav")
            shutil.copy(wav, final)
            mots, score = voix.horodater(self.cfg, self.compteur, final, phrases, score=True)
            controlee = False
        if 0 <= score < 0.6:
            self.alertes.append(f"voix incomplète ou déformée ({score:.0%} des mots entendus)")
        elif score < 0:  # transcription indisponible : contrôle par le débit (une voix coupée a un débit absurde)
            debit = sum(nb_mots(p) for p in phrases) / max(voix.duree(final), 0.1)
            if not 1.6 <= debit <= 3.6:
                self.alertes.append(f"voix non transcrite et débit anormal ({debit:.1f} mots/s)")
        return {"wav": final, "moteur": moteur, "qa": qa, "mots": mots, "duree": voix.duree(final),
                "voix": direction.get("voix")}

    # ------------------------------------------------------------------ 8-9. images
    def branche_images(self, sujet: dict, script: dict) -> list[dict]:
        from . import securite

        phrases = script["phrases"]
        # audit 06/12 : sujet d'époque = jamais de vidéo de stock pour une scène datée (la banque est moderne) ;
        # 10/12 : ni aucune image IA (voir gen_historique) ; 11/12 : de même pour un fait réel daté récent (archives_seules)
        # (jamais moins strict qu'avant : un sujet d'époque au sens d'est_historique le reste)
        historique = (securite.est_historique(sujet.get("sujet"), script.get("epoque_lieu"))
                      or securite.archives_seules(sujet.get("sujet"), sujet.get("angle"), script.get("epoque_lieu"),
                                                  script.get("titre_ecran")))
        demande_da = (f"Format : {sujet['format']}\nÉpoque/lieu : {script.get('epoque_lieu', '')}\nScript :\n"
                      + "\n".join(f"{i}. {p}" for i, p in enumerate(phrases, 1))
                      + ("\n\nSUJET HISTORIQUE (époque ou fait réel daté) : photos d'archive Wikimedia Commons d'abord. "
                         "Donne « commons » (recherche avec un nom propre lié à la phrase) pour CHAQUE image ; « stock » "
                         "vide. « prompt » (image IA si la photo manque) : lieu, objet ou ambiance fidèle à l'époque, "
                         "JAMAIS la personne réelle."
                         if historique else ""))

        def avec_visuel(x) -> bool:
            return isinstance(x, dict) and bool(x.get("prompt") or (historique and x.get("commons")))

        da = self._ask("directeur_artistique", demande_da)
        imgs = [x for x in da.get("images", []) if avec_visuel(x)]
        if len(imgs) < len(phrases):
            log("  ! directeur artistique : pas assez d'images, je redemande")
            # audit 30/11 : on redonne tout le contexte (format, époque/lieu), sinon risque d'anachronisme
            da = self._ask("directeur_artistique", f"Il faut EXACTEMENT 2 images par phrase ({2 * len(phrases)} au "
                           f"total).\n{demande_da}")
            imgs = [x for x in da.get("images", []) if avec_visuel(x)]
        imgs = imgs[: 2 * len(phrases)]
        style = da.get("style", "")
        self._sauve("direction_artistique", da)
        for k, x in enumerate(imgs):
            x["index"] = k
            x["phrase"] = max(0, min(_entier(x.get("phrase"), 1) - 1, len(phrases) - 1))
            x["prompt"] = str(x.get("prompt") or x.get("commons") or "")
            if historique:
                x["prompt"] = securite.prompt_sans_personne(x["prompt"], sujet.get("sujet"))
            if style and style[:25].lower() not in x["prompt"].lower():
                x["prompt"] = f"{x['prompt']}. {style}"
        if securite.visuels_sans_bouton(imgs, phrases):
            log("  phrase d'abonnement : visuels du sujet (jamais un bouton « subscribe »)")

        verrou = threading.Lock()
        utilises: set[str] = set()
        empreintes: list[int] = []  # 21/12 : photos déjà gardées (contrôle local : unie, floue, doublon)

        def nom_fichier(x: dict, prefixe: str) -> Path:
            # jamais le même nom deux fois : une image reprise ailleurs ne doit pas être écrasée par un nouvel essai
            x["essais"] = x.get("essais", 0) + 1
            return self.dossier / f"{prefixe}_{x['index']:02d}_{x['essais']}"

        def poser(x: dict, **infos) -> None:
            for cle in ("media_id", "credit", "archive", "archive_requete"):
                x.pop(cle, None)
            x.update(infos)

        def gen_ia(x: dict) -> dict:
            try:
                f = cloudflare.generer_image(self.cfg, self.compteur, x["prompt"], nom_fichier(x, "image"))
                poser(x, fichier=f, genre="ia", vignette=f)
            except QuotaEpuise as e:
                log(f"  ! {e}")
                x["fichier"] = None
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                log(f"  ! image {x['index']} : {str(e)[:120]}")
                x["fichier"] = None
            return x

        def prendre(x: dict, candidats: list[dict], **infos) -> bool:
            for c in candidats:
                with verrou:
                    if c["id"] in utilises:
                        continue
                    utilises.add(c["id"])
                dest = nom_fichier(x, "media")
                f = medias.telecharger(c, dest, empreintes=empreintes)
                if f:
                    poser(x, fichier=f, genre="video" if c["genre"] == "video" else "photo", media_id=c["id"],
                          vignette=montage.vignette(f, dest.with_name(dest.name + "_vignette.jpg")), **infos)
                    if c.get("credit"):
                        x["credit"] = c["credit"]
                    return True
            return False

        def stock(x: dict, requete: str) -> bool:
            return prendre(x, medias.chercher(requete, "stock", "portrait", 3))

        # 07/12 (Short « Concorde » bloqué) : quota IA épuisé → vraies photos du SUJET (Wikimedia Commons), jamais
        # une recherche faite avec les premiers mots de la consigne anglaise (mots de style = photos hors sujet)
        # d'abord l'événement ou l'objet précis du directeur artistique (« Seconde Guerre mondiale » est trop large)
        # 28/12 : nom anglais de l'article (les fichiers de Commons), seulement pour les photos d'un fait daté
        anglais = medias.nom_anglais(sujet.get("sujet"), sujet.get("wiki")) if historique else ""
        noms = [" ".join(re.sub(r"[()]", " ", str(n or "")).split())
                for n in (da.get("archive"), sujet.get("wiki"), sujet.get("sujet"), anglais)]
        noms = list(dict.fromkeys(n for n in noms if n))
        verrou_archive = threading.Lock()
        archives: list[list[dict]] = []
        lies_lus: list[bool] = []

        def ajouter_lies(trouves: dict[str, dict]) -> None:
            """01/01 (Short Canette : Commons « trop occupé » 10 min, 4 fichiers pour 12 plans ; déjà vu sur les
            longues) : fichiers LIÉS au sujet (article, catégorie), lus sans le moteur de recherche. Une seule fois."""
            lies_lus.append(True)
            articles = [str(sujet.get("wiki") or ""), *(getattr(self, "sources_wiki", None) or [])[:4]]
            for c in medias.reservoir(str(sujet.get("sujet") or ""), anglais, n=len(imgs), exclus=set(trouves),
                                      wiki="|".join(a for a in articles if a and a != "-")):
                trouves.setdefault(c["id"], c)

        def archive(x: dict) -> bool:
            with verrou_archive:
                if not archives:  # article Wikipédia d'abord (sans homonyme), puis le nom du sujet s'il en manque
                    trouves: dict[str, dict] = {}
                    for nom in noms:
                        for c in medias.chercher(nom, "archive", "portrait", 2 * len(phrases), commons_seul=True,
                                                 ancre=ancre):
                            trouves.setdefault(c["id"], c)
                        if len(trouves) >= (len(imgs) if historique else len(phrases)):
                            break
                    if len(trouves) < len(imgs):
                        ajouter_lies(trouves)
                    archives.append(list(trouves.values()))
            if prendre(x, archives[0], archive=True):
                return True
            # 02/01 (Short Lego : réserve suffisante au départ, vidée par les refus du contrôle image → les mêmes photos
            # sur la moitié des plans) : les fichiers liés viennent aussi APRÈS, quand plus rien n'est libre
            with verrou_archive:
                if not lies_lus:
                    trouves = {c["id"]: c for c in archives[0]}
                    ajouter_lies(trouves)
                    archives[0][:] = list(trouves.values())
            return prendre(x, archives[0], archive=True)

        # noms complets acceptés (medias.pertinent) : le nom anglais exact du directeur artistique, l'article, le sujet
        ancre = f"{da.get('archive') or ''} | {sujet.get('wiki') or ''} | {sujet.get('sujet') or ''} | {anglais}"

        def archive_precise(x: dict) -> bool:
            """Photo Commons cherchée pour CE plan (« commons » du directeur artistique, avec un nom propre)."""
            q = " ".join(str(x.get("commons") or "").split())
            if not q:
                return False
            return prendre(x, medias.chercher(q, "archive", "portrait", 3, commons_seul=True, ancre=ancre),
                           archive=True, archive_requete=q)

        def gen_historique(x: dict) -> dict:
            """Sujet d'époque ou fait réel daté : la photo d'archive Wikimedia du plan, sinon une photo du sujet, sinon
            une image IA SANS personne réelle (13/12, Anthony). Jamais de vidéo de banque."""
            for essai in (archive_precise, archive):
                try:
                    if essai(x):
                        return x
                except Exception as e:  # noqa: BLE001
                    log(f"  ! photo d'archive {x['index']} : {str(e)[:100]}")
            if securite.objet_reel_nomme(sujet.get("sujet")):  # 21/12 : une 205 dessinée par l'IA n'est pas une 205
                poser(x, fichier=None, genre="photo", vignette=None)  # le plan reprendra la photo réelle la plus proche
                return x
            x["prompt"] = securite.prompt_sans_personne(x["prompt"], sujet.get("sujet"))  # aussi « prompt_corrige »
            gen_ia(x)
            if not x.get("fichier"):
                poser(x, fichier=None, genre="photo", vignette=None)
            return x

        def gen(x: dict) -> dict:
            if historique:
                return gen_historique(x)
            requete = (x.get("stock") or "").strip()
            if requete and not x.get("forcer_ia"):
                try:
                    if stock(x, requete):
                        return x
                except Exception as e:  # noqa: BLE001
                    log(f"  ! vraie vidéo {x['index']} : {str(e)[:100]}")
            gen_ia(x)
            if not x.get("fichier"):  # IA impossible : photo du sujet, sinon la requête du directeur artistique
                try:
                    if not archive(x) and requete:
                        stock(x, requete)
                except Exception as e:  # noqa: BLE001
                    log(f"  ! photo de secours {x['index']} : {str(e)[:100]}")
            return x

        def completer(liste: list[dict]) -> None:
            """Plan resté sans image : reprise de l'image du sujet la plus proche, jamais du remplissage."""
            bons = [x for x in liste if x.get("fichier")]
            for x in liste:
                if not x.get("fichier") and bons:
                    q = min(bons, key=lambda y: abs(y["index"] - x["index"]))
                    poser(x, **{k: q[k] for k in ("fichier", "genre", "vignette", "media_id", "credit", "archive",
                                                  "archive_requete", "stock") if k in q})

        with ThreadPoolExecutor(max_workers=self.cfg["images"]["paralleles"]) as ex:
            imgs = list(ex.map(gen, imgs))
        distinctes = sum(1 for x in imgs if x.get("fichier"))
        if distinctes < max(4, len(phrases) // 2):
            raise RuntimeError(f"trop peu d'images ({distinctes})")
        completer(imgs)
        imgs = [x for x in imgs if x.get("fichier")]
        log(f"  visuels : {sum(1 for x in imgs if x['genre'] == 'video')} vraies vidéos, "
            f"{sum(1 for x in imgs if x['genre'] == 'photo')} photos, {sum(1 for x in imgs if x['genre'] == 'ia')} IA")

        tours = self.cfg["garde_fous"]["tours_controle_image"]
        for tour in range(tours + 1):  # le dernier passage ne fait que vérifier les images refaites (07/12)
            planche = montage.planche_images([x["vignette"] for x in imgs], self.dossier / f"planche_images_{tour}.jpg")
            def voulu(x: dict) -> str:
                if x.get("archive") and x.get("archive_requete"):
                    return (f"photo réelle « {x['archive_requete']} » (archive Wikimedia), sujet « {sujet.get('sujet')} » : "
                            "accepte-la seulement si elle montre bien cela ET appartient à ce sujet (rejette un autre "
                            "avion, navire, lieu, monument ou une autre personne, ou un objet moderne)")
                if x.get("archive"):
                    return (f"photo réelle du sujet « {sujet.get('sujet')} » (archive Wikimedia) : accepte-la si "
                            "elle montre bien ce sujet")
                if x["genre"] != "ia":
                    return f"vraie vidéo « {x.get('stock') or x['prompt'][:160]} »"
                return x["prompt"][:160]

            attendu = "\n".join(f"{k} : phrase « {phrases[x['phrase']]} » — {voulu(x)}" for k, x in enumerate(imgs))
            try:
                qa = self._ask("controle_image", f"Ce que chaque image doit montrer :\n{attendu}", fichiers=[planche],
                               temperature=0.1)
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                log(f"  ! contrôle image impossible ({str(e)[:100]}) : vidéo bloquée avant l'envoi")
                self.alertes.append("contrôle des images impossible")  # 11/12 : jamais d'images non contrôlées
                break
            if not isinstance(qa.get("rejets"), list):  # 3e audit 11/12 : réponse vide ou illisible ≠ « aucun rejet »
                log("  ! contrôle image : réponse sans liste de rejets : vidéo bloquée avant l'envoi")
                self.alertes.append("contrôle des images impossible")
                break
            rejets = [r for r in qa.get("rejets") or [] if isinstance(r, dict)
                      and str(r.get("index", "")).isdigit() and int(r["index"]) < len(imgs)]
            log(f"  contrôle image (tour {tour + 1}) : {len(rejets)} rejet(s)")
            if not rejets:
                break
            for r in rejets:
                x = imgs[int(r["index"])]
                x["prompt"] = r.get("prompt_corrige") or x["prompt"]
                x["rejetee"] = True
                if x["genre"] != "ia":
                    x["forcer_ia"] = True  # vraie vidéo refusée : remplacée par une image IA
            mauvaises = {str(x["fichier"]) for x in imgs if x.get("rejetee")}
            if tour == tours:  # encore refusée : plus de nouvel essai, une image déjà validée à sa place
                bons = [x for x in imgs if str(x["fichier"]) not in mauvaises]
                if historique and not bons:  # 10/12 : jamais une photo refusée à l'écran faute de mieux
                    raise RuntimeError("toutes les photos d'archive refusées par le contrôle image")
                if bons:
                    for x in imgs:
                        if str(x["fichier"]) in mauvaises:
                            x["fichier"] = None
                    completer(imgs)
                for x in imgs:
                    x.pop("rejetee", None)
                break
            for x in imgs:  # une image refusée est retirée de TOUS les plans qui la reprennent
                if str(x["fichier"]) in mauvaises:
                    x["rejetee"] = True
                    x["forcer_ia"] = x["genre"] != "ia" or x.get("forcer_ia", False)
            a_refaire = [x for x in imgs if x.pop("rejetee", False)]
            with ThreadPoolExecutor(max_workers=self.cfg["images"]["paralleles"]) as ex:
                list(ex.map(gen, a_refaire))
            completer(imgs)
            imgs = [x for x in imgs if x.get("fichier")]
            if historique and not imgs:  # 10/12 (audit n° 2) : message clair plutôt qu'une erreur ffmpeg
                raise RuntimeError("toutes les photos d'archive refusées par le contrôle image")
        if historique:  # 10/12 (audit) : après les refus du contrôle, assez de photos DIFFÉRENTES, sinon échec franc
            differentes = len({str(x["fichier"]) for x in imgs if x.get("fichier")})
            if differentes < 6:  # 13/12 : l'IA complète les photos ; la répétition est traitée par montage.sans_repetition
                raise RuntimeError(f"trop peu d'images différentes après contrôle ({differentes})")
        self.sujet_date = historique
        if sujet.get("format") == "teaser":  # la bande-annonce se termine sur le Gardien qui referme le dossier
            from . import gardien

            g = gardien.image("cloture", paysage=False)
            if g:
                for x in imgs:
                    if x["phrase"] == len(phrases) - 1:
                        poser(x, fichier=g, genre="photo", vignette=g)
        return imgs

    # ------------------------------------------------------------------ 10. monteur
    def monteur(self, script: dict, v: dict, imgs: list[dict]) -> dict:
        mots = v["mots"]
        liste_mots = "\n".join(f"{i} | {m['debut']:.2f}s | phrase {m['phrase'] + 1} | {m['mot']}"
                               for i, m in enumerate(mots))
        liste_imgs = "\n".join(f"{k} | phrase {x['phrase'] + 1} | {(x.get('archive_requete') or x['prompt'])[:110]}"
                               for k, x in enumerate(imgs))
        try:
            edl = self._ask("monteur", f"Durée totale : {v['duree']:.2f} s\nMots forts suggérés par le scénariste : "
                            f"{script.get('mots_forts', [])}\n\nMots (numéro | début | phrase | mot) :\n{liste_mots}\n\n"
                            f"Images (numéro | phrase | description) :\n{liste_imgs}\n\n"
                            f"Mouvements : {', '.join(montage.MOUVEMENTS)}\nTransitions : {', '.join(montage.TRANSITIONS)}\n"
                            "Bruitages : auto, impact, riser, whoosh, glitch, aucun")
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001  (07/12 : quota épuisé ≠ Short perdu, le code sait monter seul)
            log(f"  ! monteur indisponible ({str(e)[:100]}) : montage de secours")
            edl = {}
        self._sauve("montage_ia", edl)
        propre = montage.normaliser(edl, mots, [x["phrase"] for x in imgs], v["duree"] + 0.45, self.cfg)
        credits_par_plan(propre, imgs)
        self._sauve("montage_final", propre)
        return propre

    # ------------------------------------------------------------------ 11-12. contrôles + textes
    def controle_final(self, video: Path, total: float, script: dict, temps: list[float] | None = None) -> dict:
        inf = montage.infos(video)
        if (inf["largeur"], inf["hauteur"]) != (1080, 1920) or max(abs(inf["duree"] - total),
                                                                  abs(inf["duree_image"] - total)) > 0.3:
            raise RuntimeError(f"vidéo hors format : {inf}")
        temps = temps or montage.temps_planche(total)
        # 11/12 (audit) : une capture par PLAN (et non plus 6 instants sur ~21 plans)
        planche = montage.planche_numerotee(video, temps, self.dossier / "planche_video.jpg")
        try:
            qa = self._ask("controle_final", f"Nombre de captures : {len(temps)} (numérotées de 1 à {len(temps)}, "
                           f"une par plan, dans l'ordre du temps)\nTitre écran : {script.get('titre_ecran')}\nTexte :\n"
                           + "\n".join(script["phrases"]), fichiers=[planche])
            if qa.get("publier") is None:  # 07/12 : pas d'avis = contrôle non rendu
                qa["ia_impossible"] = True
            qa["publier"] = exigences.avis_publier(qa)
            qa = exigences.durcir_controle(qa, len(temps), max(1, len(temps) // 6))
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001  (contrôles techniques déjà passés ci-dessus)
            log(f"  ! contrôle final IA impossible ({str(e)[:100]}) : vidéo retenue jusqu'au contrôle de Claude")
            qa = {"publier": True, "ia_impossible": True, "note": None, "problemes": ["contrôle IA impossible (quota)"]}
        qa["technique"] = inf
        return qa

    def textes(self, sujet: dict, script: dict, analyse: dict, credit: str, imgs: list[dict] | None = None) -> dict:
        try:  # audit n°6 : le Short est déjà rendu, il ne doit pas être perdu faute de community manager
            demande = (f"Format : {sujet['format']}"
                       + (f" (style {sujet['style']})" if sujet.get("style") else "") + f"\nSujet : {sujet.get('sujet')}\nSignal : "
                       f"{sujet.get('signal')}\nTitre écran : {script.get('titre_ecran')}\nTexte :\n"
                       + "\n".join(script["phrases"])
                       + self._ctx("community_manager") + exigences.consigne_variete(self.histo, "short"))
            t = self._titre_varie("community_manager", demande, self._ask("community_manager", demande), "short")
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  ! community manager indisponible ({str(e)[:100]}) : textes de secours")
            t = {}
        t["description"] = str(t.get("description") or "")
        t["commentaire"] = str(t.get("commentaire") or "")
        # 21/12 (plan B, Short Champagne) : le community manager « lite » avait titré « les bulles n'étaient pas prévues », à l'inverse
        # du texte vérifié par Claude. Un texte écrit par Claude peut porter son titre et le début de sa description : ils priment.
        if str(script.get("titre_youtube") or "").strip():
            t["titre"] = str(script["titre_youtube"]).strip()
        if str(script.get("description_youtube") or "").strip():
            t["description"] = str(script["description_youtube"]).strip()
        else:  # 23/12 : « le cacao s'achetait avec des fèves » (l'inverse du texte) : la description vient du texte vérifié
            t["description"] = description_du_texte(script, t["description"])
        if str(script.get("commentaire_youtube") or "").strip():  # 27/12 : question fausse du plan B (Harry Potter)
            t["commentaire"] = str(script["commentaire_youtube"]).strip()
        titre = str(t.get("titre") or script.get("titre_ecran") or sujet.get("sujet") or "").strip()
        nom = str(sujet.get("sujet") or "")
        if faits.chiffre_du_titre_absent(titre_short(titre), script.get("phrases") or [], nom):  # 01/01
            ecran = str(script.get("titre_ecran") or "")
            titre = ecran if ecran and not faits.chiffre_du_titre_absent(ecran, script.get("phrases") or [], nom) \
                else self._titre_neutre(sujet)
            log(f"  titre YouTube avec un chiffre jamais dit → « {titre} »")
        t["titre"] = titre_short(titre)
        de_banque = [x for x in imgs or [] if str(x.get("media_id") or "").startswith(("pexels", "pixabay"))]
        banque = imgs is None or bool(de_banque)
        # 10/12 (Short Jean Gabin) : « Vidéos : Pexels… » écrit sans aucune vidéo ; « certaines images générées par
        # IA » écrit pour un Short tout en archives. La mention dit ce qui est vraiment à l'écran.
        genres = {x.get("genre") for x in de_banque}
        genre_banque = ("Vidéos" if imgs is None or genres == {"video"} else
                        "Vidéos et photos" if "video" in genres else "Photos")
        ia = imgs is None or sujet.get("format") == "teaser" or any(x.get("genre") == "ia" for x in imgs)
        t["description"] = (description_short(t.get("description", "")) + "\n\n" + (credit + "\n" if credit else "")
                            + (f"{genre_banque} : Pexels et Pixabay (licences libres). " if banque else "")
                            + ("Voix et certaines images générées par IA." if ia else "Voix générée par IA.")).strip()
        t["tags"] = [str(x)[:30] for x in (t.get("tags") if isinstance(t.get("tags"), list) else [])][:15]
        nom_serie = serie(self.cfg, sujet.get("style") or sujet.get("format", ""), False)  # satellite : série du style
        if nom_serie:
            t["description"] += f"\n\n📁 Série « {nom_serie} » — Faits Cachés, présenté par le Gardien (personnage fictif)."
        from .agents_plus import RENVOI, RENVOI_AUTRE, commentaire_court, derniere_longue

        renvoi = ""
        if sujet.get("lien"):
            t["description"] = lien_apres_accroche(t["description"], f"▶ La vidéo complète : {sujet['lien']}")
            renvoi = RENVOI
        elif derniere_longue(self.histo):  # 07/12 (Anthony) : jamais de lien vers une longue d'un AUTRE sujet
            renvoi = RENVOI_AUTRE
        t["commentaire"] = commentaire_court(renvoi, t["commentaire"])  # 07/12 : une ligne + une question brève
        # photos Wikimedia (07/12) : auteur et licence dus pour chacune (CC BY, CC BY-SA)
        credits_images = list(dict.fromkeys(str(x["credit"])[:200] for x in imgs or [] if x.get("credit")))
        if credits_images:
            bloc = "\n\nImages :"
            for c in credits_images:
                if len(t["description"]) + len(bloc) + len(c) + 3 > 4900:
                    break
                bloc += f"\n- {c}"
            t["description"] += bloc
        return t

    def _raison_titre(self, titre: str, recents: list[str]) -> str | None:
        """Titre à refaire : même moule que les précédents (07/12), ou chiffre absent des sources (2e audit 11/12 :
        un titre « 800 ans » ou « 20 ans » non sourcé est une promesse fausse)."""
        r = exigences.titre_repete(titre, recents)
        src = str((getattr(self, "_src", None) or {}).get("complet") or "")
        if not r and src.strip():
            faux = faits.nombres_absents([titre], src)
            if faux:
                r = "chiffre absent des sources : " + faux[0].split(" : ", 1)[-1]
        return r

    def _titre_varie(self, agent: str, demande: str, t: dict, type_: str) -> dict:
        """Un 2e essai si le titre sort du même moule que les précédents (07/12, « contenu répétitif ») ou porte un
        chiffre non sourcé ; un chiffre encore faux au 2e essai BLOQUE la vidéo (alerte)."""
        recents = exigences.titres_recents(self.histo, type_)
        raison = self._raison_titre(str(t.get("titre") or ""), recents)
        if not raison:
            return t
        log(f"  titre refusé ({raison}) : « {t.get('titre')} »")
        try:
            autre = self._ask(agent, demande + f"\n\nTitre REFUSÉ : « {t.get('titre')} » ({raison}). "
                              "Propose une autre construction, avec seulement des chiffres présents dans le texte.")
            if autre.get("titre") and not self._raison_titre(str(autre["titre"]), recents):
                return autre
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  ! second titre impossible : {str(e)[:100]}")
        if raison.startswith("chiffre absent"):
            self.alertes.append(f"titre : {raison}")
        return t

    def horaire(self, creneau: int) -> str | None:
        """Heure de mise en ligne (UTC) du jour de sortie visé, ou None pour une publication immédiate."""
        maintenant = dt.datetime.now(PARIS)
        return calendrier.heure_sortie(self.cfg, self.type_video, getattr(self, "jour_cible", maintenant.date()),
                                       maintenant)

    def dossier_avance(self, entree: dict, **contenu) -> None:
        """De quoi relire chaque vidéo avant sa sortie (data/controle_claude/<id>/, effacé ensuite). 08/12 : celles du
        jour aussi (« parfaite ou on ne la sort pas » : Claude doit pouvoir la voir)."""
        try:
            sensibles.ecrire_dossier(entree, [], **contenu)
            entree["dossier_avance"] = f"data/controle_claude/{entree.get('video_id')}"
        except Exception as e:  # noqa: BLE001
            log(f"  ! dossier de relecture non écrit : {str(e)[:120]}")

    def resume_calendrier(self, entree: dict) -> str:
        """Ligne Telegram : jour de sortie de la vidéo et avance disponible."""
        maintenant = dt.datetime.now(PARIS)
        quand = entree.get("publication") or entree.get("heure_prevue")
        jour = (dt.datetime.fromisoformat(quand.replace("Z", "+00:00")).astimezone(PARIS).date()
                if quand else self.jour_cible)
        return (f"Jour de sortie : {jour:%d/%m}\n"
                + calendrier.texte_avance([*self.histo, entree], maintenant))

    # ------------------------------------------------------------------ lancement
    def lancer(self) -> dict:
        t0 = time.time()
        entree: dict = {"type": self.type_video, "date": dt.datetime.now(PARIS).date().isoformat(),
                        "heure": dt.datetime.now(PARIS).strftime("%H:%M"), "statut": "echec", "jour_utc": self.jour_utc}
        try:
            self.taches_en_attente()
            creneau = self.creneau()
            if creneau is None:
                arret = calendrier.raison_arret(self.cfg, self.histo, dt.datetime.now(PARIS))
                log("Rien à fabriquer : " + (arret or "la prochaine vidéo est prête et il n'y a pas de rab (ou une semaine d'avance)."))
                sauver_historique(self.histo)
                return {"statut": "rien_a_faire"}
            self.creneau_courant = creneau
            entree["pour"] = self.jour_cible.isoformat()
            with self.etape("1/9 Chiffres et format"):
                analyse = self.choisir_format()
                self._sauve("analyse", analyse)
                log(f"  → format conseillé : {analyse['format_conseille']} — {analyse.get('resume', '')}")
            with self.etape("2/9 Veilleur tendances + programmateur"):
                sujet = self.choisir_sujet(analyse)
                self._sauve("sujet", sujet)
                entree.update(format=sujet["format"], theme=sujet.get("theme"), sujet=sujet.get("sujet"),
                              signal=sujet.get("signal"), serie=serie(self.cfg, sujet.get("style") or sujet["format"], False) or None,
                              modele=sujet.get("modele"))
                if sujet.get("wiki"):  # anti-doublon : article Wikipédia du sujet
                    entree["wiki"] = sujet["wiki"]
                if sujet.get("teaser_de"):
                    entree["teaser_de"] = sujet["teaser_de"]
                if sujet.get("satellite_de"):  # Short satellite d'une longue (30/11)
                    entree.update(satellite_de=sujet["satellite_de"], satellite_type=sujet.get("satellite_type"),
                                  style=sujet.get("style"))
            with self.etape("3/9 Scénariste + vérificateur"):
                try:
                    script = self.texte_fiable(sujet, analyse)
                except RuntimeError as e:
                    if rattrapage.cause_quota(e):  # 15/12 : plus de quota Gemini = rattrapage par Claude, pas une vidéo jetée
                        rattrapage.demander(self.type_video, sujet, str(e), getattr(self, "_brouillon", None))
                    raise
                self._sauve("script", script)
                entree["titre_ecran"] = script.get("titre_ecran")
            with self.etape("4/9 Voix (directeur + contrôle) ∥ images (directeur artistique + contrôle)"):
                with ThreadPoolExecutor(max_workers=2) as ex:
                    fv = ex.submit(self.branche_voix, sujet, script)
                    fi = ex.submit(self.branche_images, sujet, script)
                    v, imgs = fv.result(), fi.result()
                self._sauve("mots", v["mots"])
                entree.update(voix=v["moteur"], note_voix=v["qa"].get("note"), images=len(imgs),
                              vraies_videos=sum(1 for x in imgs if x.get("genre") == "video"))
            with self.etape("5/9 Monteur"):
                edl = self.monteur(script, v, imgs)
            with self.etape("6/9 Musique + rendu"):
                deja = [h.get("musique") for h in self.histo if h.get("musique")]
                piste, credit = musique.choisir(script.get("ambiance", "dynamique"), deja, self.dossier)
                entree["musique"] = credit.split("«")[1].split("»")[0].strip() if "«" in credit else None
                total = round(v["duree"] + 0.45, 3)
                fichiers = [x["fichier"] for x in imgs]
                montage.sans_repetition(edl, fichiers, total)
                video = montage.monter([x["fichier"] for x in imgs], edl, v["mots"], script.get("titre_ecran", ""),
                                       v["wav"], piste, total, self.cfg, self.dossier)
                entree.update(duree=total, plans=len(edl["plans"]))
            with self.etape("7/9 Contrôle final"):
                temps = montage.temps_plans(edl["plans"], total)
                qa = reparation.nettoyer(self.controle_final(video, total, script, temps))
                log(f"  contrôle final : {qa.get('note')}/10 {qa.get('problemes') or ''}")
                refusees: set[str] = set()  # 23/12 : les refus s'ADDITIONNENT d'un tour à l'autre
                for _ in range(2 if exigences.reparer_au_lieu_de_bloquer(self.cfg) else 1):  # 13/12 : 2 réparations
                    mauvaises = reparation.images_fautives(edl, temps, qa, fichiers)
                    if not (reparation.a_retoucher(qa) and reparation.reparer_short(edl, temps, qa)):
                        break
                    refusees |= mauvaises
                    montage.sans_repetition(edl, fichiers, total, exclus=refusees)  # l'image refusée ne revient pas
                    temps = montage.temps_plans(edl["plans"], total)
                    log("  🔧 image refusée remplacée : nouveau montage et nouveau contrôle")
                    video = montage.monter([x["fichier"] for x in imgs], edl, v["mots"], script.get("titre_ecran", ""),
                                           v["wav"], piste, total, self.cfg, self.dossier)
                    qa = {**reparation.nettoyer(self.controle_final(video, total, script, temps)), "repare": True}
                    log(f"  contrôle final après réparation : {qa.get('note')}/10 {qa.get('problemes') or ''}")
                self._sauve("controle_final", qa)
                # 30/12 (Short Emmental : crédits perdus à la retouche) : répétitions supprimées et images réparées
                # APRÈS le 1er enregistrement ; montage_final doit décrire la vidéo rendue (la retouche s'y fie)
                credits_par_plan(edl, imgs)
                self._sauve("montage_final", edl)
            with self.etape("8/9 Community manager"):
                montrees = [imgs[i] for i in sorted({p["image"] for p in edl["plans"]})]  # crédits : images à l'écran seulement
                meta = self.textes(sujet, script, analyse, credit, montrees)
                meta["categorie"] = self.cfg["publication"]["categorie_youtube"]
                self._sauve("textes", meta)
                entree["titre"] = meta["titre"]
            with self.etape("9/9 Publication YouTube"):
                final = self.dossier / f"{entree['date']}_{entree['format']}.mp4"
                shutil.move(video, final)
                # 11/12 (directive 18) : un contrôle en panne ou imparfait BLOQUE avant l'envoi (plus de « motif »)
                bloque = exigences.motifs_bloquants(self.cfg, qa, None, self.faits, longue=False,
                                                    phrases=script.get("phrases"), alertes=self.alertes)
                bloque = bloque + exigences.images_repetees([str(fichiers[p["image"]]) for p in edl["plans"]])  # 25/12
                a_corriger = not qa.get("publier", True) or bool(bloque)
                if a_corriger:
                    entree["raison"] = "; ".join(bloque + [str(x) for x in qa.get("problemes") or []])[:300]
                # 16/12 (Anthony) : un Short fabriqué n'est plus jeté : envoyé en privé, Claude le corrige et le valide
                if a_corriger and not exigences.confier_a_claude(self.cfg, self.yt):
                    entree["statut"] = "bloquee"
                    log(f"  ✋ vidéo bloquée avant l'envoi, non publiée : {entree['raison']}")
                elif not self.cfg["publication"]["publier"] or not self.yt:
                    entree["statut"] = "fabriquee"
                else:
                    quand = self.horaire(creneau)
                    # 06/12 (Anthony) : sujet sensible = contrôle de Claude OBLIGATOIRE avant toute mise en ligne
                    # 07/12 : et un contrôle qui n'a pas tourné n'est pas un feu vert
                    motifs = sensibles.detecter(self.cfg, entree.get("sujet"), meta, script) + exigences.motifs_retenue(
                        self.cfg, entree["pour"], qa, None, self.faits, longue=False,
                        phrases=script.get("phrases"))
                    if a_corriger:
                        motifs.insert(0, f"à corriger par Claude : {entree['raison'] or 'avis défavorable du contrôle final'}")
                    motifs += exigences.motifs_lite(self.gemini)
                    if self.gemini.depannage:
                        motifs.append("plan B (modèles légers) : relecture de Claude obligatoire")
                    if sujet.get("script_claude"):
                        motifs.append("texte fourni par Claude : relecture")
                    if getattr(self, "sujet_date", False) and any(x.get("genre") == "ia" for x in montrees):
                        motifs.append(securite.MOTIF_IA_FAIT_REEL)
                    garde = bool(motifs)
                    vid = self.yt.televerser(final, meta, None if garde else quand, garder_prive=garde)
                    reprise.oublier(self.type_video)
                    rattrapage.effacer(self.type_video)
                    if self.yt.verrou:
                        entree["verrouillee"] = True
                        notifier(f"⚠️ YouTube a gardé en privé : {meta['titre']}. Audit de l'API à demander "
                                 "(voir INSTALL_CLAUDE.md, étape « audit »).")
                    entree.update(video_id=vid, url=f"https://youtube.com/shorts/{vid}",
                                  publication=quand or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                  statut="fabriquee" if garde else ("programmee" if quand else "publiee"))
                    if garde:
                        if quand:
                            entree["heure_prevue"] = quand
                        sensibles.mettre_en_attente(self.cfg, entree, motifs, meta=meta, voix_off=script, video=final)
                        notifier(sensibles.message_attente(meta.get("titre", ""), motifs, entree.get("url")))
                    else:
                        self.dossier_avance(entree, meta=meta, voix_off=script, video=final)
                    if entree.get("serie"):
                        self.yt.ajouter_a_serie(vid, f"{entree['serie']} | Faits Cachés",
                                                "Une série de Shorts Faits Cachés, présentée par le Gardien.")
                    if garde or quand or not self.yt.commenter(vid, meta.get("commentaire")):
                        entree["commentaire_en_attente"] = meta.get("commentaire")
                    if mock_mode():
                        entree["statut"] = "test"
            entree["temps_s"] = round(time.time() - t0)
            notifier(f"✅ {entree.get('titre')}\n{entree['statut']} {entree.get('url', '')}\n"
                     f"{self.resume_calendrier(entree)}\n"
                     f"Fabriquée en {entree['temps_s']} s — {self.compteur.resume()}")
            return entree
        except Exception as e:
            entree["raison"] = f"{type(e).__name__}: {str(e)[:300]}"
            notifier(f"⚠️ Vidéo non publiée : {entree['raison']}")
            raise
        finally:
            entree["temps_s"] = round(time.time() - t0)
            entree["neurones"] = round(self.compteur.neurones)
            # 21/12 (refonte) : budget réel de la tentative (le bilan et `calendrier.forts_restants` s'y appuient)
            entree["appels_llm"] = sum(v for k, v in self.compteur.appels.items() if k.startswith("Gemini ") and k != "Gemini voix")
            entree["appels_par_modele"] = {k[len("modèle "):]: v for k, v in sorted(self.compteur.appels.items())
                                           if k.startswith("modèle ")}
            if entree.get("statut") != "test" and (entree.get("sujet") or entree.get("pour") or entree["statut"] != "echec"):
                self.histo.append(entree)
            sauver_historique(self.histo)
            self._sauve("resume", {**entree, "chronos": self.chronos, "consommation": self.compteur.resume()})
            log("⏱ " + " | ".join(f"{k.split(' ')[0]} {v}s" for k, v in self.chronos.items())
                + f" | TOTAL {entree['temps_s']}s")
            log(f"💰 {self.compteur.resume()}")


# --- Référencement des Shorts (recherche 01/12/2026, claude/referencement-youtube.md) ---------------------------
# Officiel : > 60 hashtags = tous ignorés ; tags « pas importants » ; le titre et la 1re phrase de la description
# portent la pertinence en recherche. Constaté (vidIQ) : titres de Shorts les plus efficaces ≈ 20-40 caractères.
_HASHTAG = re.compile(r"(?<![\w&])#[\wÀ-ÿ]+", re.UNICODE)


def titre_short(titre: str) -> str:
    """Titre sans hashtag (YouTube reconnaît un Short à son format ; #Shorts gâchait ~8 caractères visibles)."""
    t = re.sub(r"\s{2,}", " ", _HASHTAG.sub("", titre or "")).strip(" -–|·")
    return (t or "Faits Cachés")[:100]


def description_short(description: str, maxi: int = 5) -> str:
    """Garde au plus `maxi` hashtags (dont #shorts), regroupés sur la dernière ligne, sans doublon."""
    texte = (description or "").strip()
    vus, tags = set(), []
    for h in _HASHTAG.findall(texte):
        if h.lower() not in vus:
            vus.add(h.lower())
            tags.append(h)
    corps = re.sub(r"[ \t]{2,}", " ", _HASHTAG.sub("", texte))
    corps = "\n".join(l.rstrip() for l in corps.splitlines()).strip()
    shorts = [h for h in tags if h.lower() == "#shorts"]
    autres = [h for h in tags if h.lower() != "#shorts"][: maxi - 1]
    ligne = " ".join(autres + (shorts[:1] or ["#shorts"]))
    return (corps + "\n\n" + ligne).strip()


def description_du_texte(script: dict, proposee: str) -> str:
    """Titre écran + 2e et 3e phrases de la voix off vérifiée, hashtags du community manager. Ses phrases à lui ne sont
    plus publiées : 2 contresens en 3 jours (champagne le 21/12, « le cacao s'achetait avec des fèves » le 23/12)."""
    phrases = [str(p).strip() for p in script.get("phrases") or [] if str(p).strip()]
    if len(phrases) < 4:  # pas assez de texte : on garde la proposition
        return proposee
    titre = str(script.get("titre_ecran") or "").strip()
    if titre and titre[-1] not in "?!.…":
        titre += "."
    return (f"{titre} {phrases[1]} {phrases[2]}".strip() + "\n\n" + " ".join(_HASHTAG.findall(proposee or ""))).strip()


def lien_apres_accroche(description: str, lien: str) -> str:
    """Le lien passe APRÈS le 1er paragraphe : la 1re ligne (mots-clés) reste celle que lit la recherche."""
    morceaux = (description or "").split("\n\n", 1)
    if len(morceaux) == 1:
        return (morceaux[0] + "\n\n" + lien).strip()
    return morceaux[0] + "\n\n" + lien + "\n\n" + morceaux[1]

