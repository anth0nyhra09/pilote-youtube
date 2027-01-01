"""Chef d'orchestre des VIDÉOS LONGUES (16:9, 8-12 min) : veille → plan → rédaction chapitre par chapitre →
vérification → voix par blocs → documentaliste (vraies vidéos, archives, IA en dernier recours) → contrôle médias →
monteur → rendu → contrôle final → miniature → textes, chapitres, sous-titres → publication YouTube."""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import calendrier, cloudflare, doublons, exigences, faits, medias, modeles, montage, montage_long, musique, rattrapage, reparation, reprise, securite, sensibles, tendances, voix
from .config import DATA, CleRefusee, casse_titre, log, mock_mode, nb_mots
from .identite import serie
from .orchestre import PARIS, Pilote, notifier, sauver_historique

BLOC_MOTS = 520  # mots par appel de synthèse vocale (≈ 3 min d'audio)


def _mmss(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def _probleme(qa: dict) -> bool:
    """« probleme » réellement signalé par le contrôle de miniature (« aucun », « RAS », « - » ne comptent pas)."""
    t = str((qa or {}).get("probleme") or "").strip().lower().strip(".!")
    return t not in ("", "aucun", "aucune", "rien", "non", "none", "ras", "-", "null", "n/a", "aucun probleme",
                     "aucun problème")


def repartir_reserve(stock: list[dict], phrases: list[str], sujet: str, par_plan: int = 3) -> list[list[dict]]:
    """31/12 (longue Nutella : la capsule d'Artemis II montrée sur le procès de 2012, le café de Chicago sur l'usine de
    Sydney) : la réserve était distribuée au hasard. Un fichier dont le nom porte un nom propre d'une phrase va d'abord
    au plan de cette phrase ; le reste est distribué comme avant (chacun un 1er candidat, puis un 2e, un 3e)."""
    def plat(texte: str) -> str:
        return unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode().lower()

    def mots(texte: str) -> set[str]:
        return set(re.findall(r"[a-z]{4,}", plat(texte)))

    propres = []
    for phrase in phrases:  # nom propre = majuscule ailleurs qu'en tête de phrase
        suite = re.findall(r"[^\W\d_]+", str(phrase))[1:]
        propres.append(mots(" ".join(m for m in suite if m[0].isupper())) - mots(sujet))
    lots: list[list[dict]] = [[] for _ in phrases]
    reste = []
    for x in stock:
        titre = mots(x.get("titre"))
        notes = [(len(titre & noms), -len(lot), -i) for i, (noms, lot) in enumerate(zip(propres, lots))]
        meilleur = max(notes, default=(0, 0, 0))
        if meilleur[0] and -meilleur[1] < par_plan:
            lots[-meilleur[2]].append(x)
        else:
            reste.append(x)
    for tour in range(par_plan):
        for lot in lots:
            if len(lot) == tour and reste:
                lot.append(reste.pop(0))
    return lots


class PiloteLong(Pilote):
    type_video = "longue"
    essai = False  # crash test (jours sans vidéo longue) : tout est fabriqué, rien n'est publié

    @property
    def L(self) -> dict:
        return self.cfg["longue"]

    @property
    def formats(self) -> list[dict]:
        return self._intemporels(self.L["formats"])

    def plafond_neurones(self) -> float:
        return self.cfg["longue"]["neurones_max"]

    def reserve_neurones(self) -> float:
        """Audit n°4 : un rattrapage de longue ne doit pas manger le budget images du Short du jour."""
        short_fait = calendrier.rempli(self.histo, "short", dt.datetime.now(PARIS).date())
        return 0.0 if short_fait else float(self.cfg["garde_fous"].get("neurones_max_par_video", 4500))

    # ------------------------------------------------------------------ 2. veille + programmation
    def choisir_sujet(self, analyse: dict) -> dict:
        force = self.sujet_force()
        if force:
            return force
        garde = reprise.sujet(self.type_video, doublons.traites(self.histo))
        if garde:
            log(f"  → reprise du sujet d'un essai interrompu : {garde['sujet']}")
            self.modele = modeles.choisir(self.cfg, garde)
            return garde
        signaux = tendances.collecter(self.yt)
        self._sauve("signaux", signaux)
        bloc = "\n\n".join(f"## {k}\n" + "\n".join(f"- {x}" for x in v[:25]) for k, v in signaux.items() if v)
        formats = "\n".join(f"- {f['id']} : {f['description']}" for f in self.formats)
        deja = "\n".join(f"- {s}" for s in self._deja())
        today = dt.datetime.now(PARIS).strftime("%A %d %B %Y")
        liste = self._idees_sans_doublon("veilleur_long", f"Nous sommes le {today}.\n\n# Signaux\n{bloc}\n\n# Formats\n"
                                         f"{formats}\n\n# Format conseillé\n{json.dumps(analyse, ensure_ascii=False)}\n\n"
                                         f"# Déjà traités (Shorts ET longues : INTERDITS, même avec un autre angle)\n{deja}"
                                         + self._ctx("veilleur"))
        choix = self._ask("programmateur_long", "Idées (index à partir de 0) :\n" + json.dumps(doublons.sans_cle(liste), ensure_ascii=False)
                          + "\n\n# Modèles (classe le sujet choisi dans UN modèle selon sa nature)\n"
                          + modeles.liste_texte(self.cfg)
                          + f"\n\nFormat conseillé : {json.dumps(analyse, ensure_ascii=False)}\n\nDéjà traités :\n{deja}"
                          + self._ctx("veilleur"))
        idx = choix.get("choix", 0)
        base = liste[idx] if isinstance(idx, int) and 0 <= idx < len(liste) else liste[0]
        sujet = self._verifier_choix({**base, **{k: v for k, v in choix.items() if v}}, liste, base)
        if sujet.get("format") not in [f["id"] for f in self.formats]:
            sujet["format"] = analyse["format_conseille"]
        if sujet.get("sujet") != base.get("sujet") and not medias.assez_de_photos(sujet, True):
            sujet = {**base, "format": sujet["format"]}
        self.modele = modeles.choisir(self.cfg, sujet)
        sujet["modele"] = self.modele["id"]
        log(f"  → [{sujet['format']} / modèle {sujet['modele']}] {sujet.get('sujet')}")
        return sujet

    # ------------------------------------------------------------------ 3. plan + rédaction + vérification
    def _consigne_modele(self, chapitre_abonnement: bool) -> str:
        """Audit n°4 : le modèle du sujet (ton, appel à l'abonnement) doit arriver au texte dit, pas seulement au plan.
        L'appel à l'abonnement du modèle n'est donné qu'au chapitre qui le porte (une seule fois par vidéo)."""
        m = getattr(self, "modele", {"id": "libre"}) or {"id": "libre"}
        if m.get("id") == "libre":
            return ""
        if chapitre_abonnement:
            return "\n" + modeles.consigne(m, True).strip() + "\n"
        return f"\nTon du modèle « {m['id']} » : {m.get('ton', '')}\n"

    def _teasing(self) -> str:
        """Dernier chapitre : donner envie d'ouvrir un autre dossier (l'API ne permet pas les écrans de fin)."""
        return ("Renvoi vers le dossier suivant : avant la question au public, UNE phrase qui donne envie d'ouvrir un "
                "autre dossier de la chaîne (sans promettre de date ni de sujet précis).\n")

    def mots_vises(self) -> int:
        # audit 30/11 : la voix Gemini parle à ≈ 2,8 mots/s (crash test) → calcul sur le débit réel, pas la cible
        return int(self.L["minutes_cible"] * 60 * self.L.get("debit_reel", self.L["debit_cible"]))

    def structure(self) -> dict:
        """Une structure de récit différente des 3 dernières vidéos longues (pas deux vidéos construites pareil)."""
        recentes = [h.get("structure") for h in self.mes_videos if h.get("structure")][-3:]
        return modeles.structure(self.cfg, getattr(self, "modele", {}), recentes)

    def plan(self, sujet: dict, analyse: dict) -> dict:
        n_min, n_max = self.L["chapitres"]
        fmt = next((f for f in self.formats if f["id"] == sujet["format"]), self.formats[0])
        self.structure_choisie = sujet.get("structure_imposee") or self.structure()
        demande = (f"Format : {fmt['id']} — {fmt['description']}\nSujet : {sujet.get('sujet')}\nAngle : "
                   f"{sujet.get('angle', '')}\nPromesse : {sujet.get('promesse', '')}\nSignal : {sujet.get('signal', '')}\n"
                   f"Matière (faits forts trouvés par le veilleur) : {sujet.get('matiere', '')}\n"
                   f"Durée visée : {self.L['minutes_cible']} minutes (≈ {self.mots_vises()} mots)\n"
                   f"Chapitres : une introduction (chapitre 0) puis {n_min} à {n_max} chapitres\n"
                   f"Structure de récit imposée : {self.structure_choisie['id']} — {self.structure_choisie['description']}\n"
                   + modeles.consigne(getattr(self, "modele", {"id": "libre"}), True) + self._ctx("architecte")
                   + securite.texte_cadre(sujet))
        self.cadre_txt = securite.texte_cadre(sujet)  # donné aussi au rédacteur et au miniaturiste (audit 06/12)
        # 12/12 (longue Marie Curie : 76 phrases sur 133 non confirmées) : le plan était fait SANS les sources, avec des
        # chapitres qu'elles ne couvrent peut-être pas, que le rédacteur devait alors remplir de mémoire
        sources = self._sources_longue(sujet).get("llm", "")
        if sources:
            demande += ("\n\nSources disponibles (chaque chapitre doit pouvoir être raconté avec elles seules : aucun "
                        "chapitre sur un épisode dont elles ne parlent pas) :\n" + sources)
        plan = self._ask("architecte", demande)
        for _ in range(2):
            ch = [c for c in plan.get("chapitres", []) if isinstance(c, dict) and c.get("titre")]
            if len(ch) >= n_min:
                break
            log("  architecte : plan trop court, je redemande")
            plan = self._ask("architecte", demande + f"\n\nTon plan n'a que {len(ch)} chapitres : il en faut "
                             f"{n_min + 1} à {n_max + 1} (introduction comprise). Renvoie le JSON complet.")
        plan["chapitres"] = [c for c in plan.get("chapitres", []) if isinstance(c, dict) and c.get("titre")][:n_max + 1]
        if len(plan["chapitres"]) < 3:
            raise RuntimeError("plan de vidéo inutilisable")
        for c in plan["chapitres"]:  # 20/12 : « L'élixir amère des Aztèques » sur la carte de chapitre et dans la description
            c["titre"] = faits.corriger_accords(str(c["titre"]))
        log(f"  plan : {len(plan['chapitres'])} chapitres — " + " | ".join(c["titre"] for c in plan["chapitres"]))
        return plan

    MOMENTS = {
        # 07/12 : plus de formule toute faite (4 longues ouvraient et fermaient pareil = « contenu répétitif ») et
        # plus d'ordre de « montrer une preuve » (le personnage fictif en inventait)
        "ouverture": ("le Gardien ouvre l'enquête avec une phrase NEUVE, liée à ce sujet précis (il peut se nommer, "
                      "jamais avec la même formule d'une vidéo à l'autre)", "ouverture", None),
        "abonnement": ("le Gardien coupe son montage un instant pour inviter, en une phrase brève et naturelle, à "
                       "s'abonner pour les prochains dossiers", "abonnement", None),
        "enquete": ("le Gardien fait le point : il relie les indices déjà racontés, souligne un détail réel et annonce "
                    "la suite", None, None),
        "montage": ("le Gardien glisse un commentaire de monteur (pause, retour en arrière, question au spectateur) "
                    "sans jamais présenter une image comme une preuve", None, None),
        "cloture": ("le Gardien conclut avec une phrase NEUVE liée à ce sujet, donne envie de la prochaine enquête, "
                    "puis pose la question au public", None, "cloture"),
    }

    def apparitions_gardien(self, n: int, abo: int, flash: bool = False) -> dict[int, str]:
        """Chapitre → moment d'intervention du Gardien à la fin de ce chapitre (il « présente et monte » la vidéo)."""
        if not (self.cfg.get("identite", {}).get("gardien", {}).get("apparitions_longue")):
            return {}
        from . import gardien

        if not gardien.image("ouverture", True):
            return {}
        # 06/12 : si l'appel à l'abonnement est un flash dans l'introduction, le Gardien du chapitre « abonnement »
        # fait le point de l'enquête (il reste une apparition à mi-parcours, sans second appel)
        a = {0: "ouverture", abo: "enquete" if flash else "abonnement", n - 1: "cloture"}
        milieu = max(abo + 1, round(n * 0.65))
        if milieu < n - 1:
            a[milieu] = "montage" if flash else "enquete"
        if abo + 1 < milieu:
            a[abo + 1 + (milieu - abo - 1) // 2] = "enquete" if flash else "montage"
        return a

    def consigne_gardien(self, i: int, n: int) -> str:
        from . import gardien

        moment = getattr(self, "apparitions", {}).get(i)
        if not moment:
            return ""
        texte, debut, fin = self.MOMENTS[moment]
        dispo = gardien.disponibles(self.cfg, True)
        deja = getattr(self, "poses_utilisees", set())
        bib = "\n".join(f"  - {k} : {v.get('usage', '')}" + (" (déjà utilisée dans cette vidéo)" if k in deja else "")
                        for k, v in dispo.items())
        qui = "les 2 dernières phrases" if moment == "cloture" else "la ou les 2 dernières phrases"
        regle = (f" La 1re posture doit être « {debut} »." if debut else "") + (
            f" La dernière posture doit être « {fin} »." if fin else "")
        return (f"\nIntervention du Gardien à l'écran : {qui} de ce chapitre sont dites par le Gardien à la première "
                f"personne — {texte}. Courtes (8 à 20 mots), naturelles, utiles à l'histoire, jamais identiques d'une "
                "vidéo à l'autre. Il n'invente AUCUNE preuve : jamais « mes registres », « mes dossiers prouvent », "
                "« j'ai retrouvé ».\nChoisis 2 postures DIFFÉRENTES du Gardien qui illustrent exactement ce qu'il dit, "
                f"dans l'ordre où elles apparaissent, sans reprendre une posture déjà utilisée.{regle}\nPostures :\n{bib}"
                "\nAjoute au JSON : \"gardien_poses\": [\"<id>\", \"<id>\"]")

    PREFERENCES = {
        "ouverture": ["tiroir", "couloir", "lecture", "loupe"],
        "abonnement": ["montage", "ecran"],
        "enquete": ["enquete", "revelation", "loupe", "carte", "tiroir"],
        "montage": ["montage", "ecran", "couloir", "lecture", "loupe"],
        "cloture": ["lecture", "revelation", "couloir"],
    }

    def poses_valides(self, moment: str, proposees) -> list[str]:
        """2 postures pour une intervention : existantes, différentes, adaptées au moment (« ouverture » seulement
        à l'ouverture, « cloture » seulement à la clôture), si possible pas encore vues dans la vidéo."""
        from . import gardien

        dispo = set(gardien.disponibles(self.cfg, True))
        deja = getattr(self, "poses_utilisees", set())
        _, debut, fin = self.MOMENTS[moment]
        interdit = {"ouverture", "cloture"} - {debut, fin}
        ok = [x for x in dict.fromkeys(proposees or []) if isinstance(x, str) and x in dispo and x not in interdit]
        if debut and debut in dispo:
            ok = [debut] + [x for x in ok if x != debut]
        if fin and fin in dispo:
            ok = [x for x in ok if x != fin]
        besoin = 2 - (1 if fin and fin in dispo else 0)
        ok = ok[:besoin]
        candidats = [x for x in dict.fromkeys(self.PREFERENCES.get(moment, []) + sorted(dispo))
                     if x in dispo and x not in interdit and x not in ok and x != fin]
        for x in sorted(candidats, key=lambda x: x in deja):  # d'abord les postures pas encore vues
            if len(ok) >= besoin:
                break
            ok.append(x)
        if fin and fin in dispo:
            ok.append(fin)
        self.poses_utilisees = deja | set(ok)
        return ok

    def rediger(self, plan: dict) -> list[list[str]]:
        chapitres = plan["chapitres"]
        total = self.mots_vises()
        intro = min(170, total // 8)
        par_chapitre = (total - intro) // max(1, len(chapitres) - 1)
        abo = plan.get("abonnement_apres_chapitre")
        if not isinstance(abo, int) or not 1 <= abo < len(chapitres) - 1:
            abo = max(1, round(len(chapitres) * 0.35))
            plan["abonnement_apres_chapitre"] = abo
        flash = bool((self.L.get("flash_abonnement") or {}).get("actif") and (self.L.get("flash_abonnement") or {}).get("phrases"))
        self.apparitions = self.apparitions_gardien(len(chapitres), abo, flash)
        self.poses_gardien: dict[int, list[str]] = {}
        self.poses_utilisees: set[str] = set()
        ctx = self._ctx("redacteur")
        # 11/12 (audit) : le rédacteur écrivait SANS source (scène « il est minuit… », « pièges tendus aux experts »)
        sources = self._sources_longue(self.sujet_courant).get("llm", "") if getattr(self, "sujet_courant", None) else ""
        ctx += ("\n\nSources (SEULE base autorisée : chaque date, chiffre, nom et événement vient d'elles ; rien "
                "d'inventé, aucune scène imaginée, aucun « selon certains ») :\n" + sources) if sources else ""
        textes: list[list[str]] = []
        resume_plan = json.dumps({"titre": plan.get("titre_travail"), "promesse": plan.get("promesse"),
                                  "chapitres": [{"n": i, "titre": c["titre"], "points": c.get("points")}
                                                for i, c in enumerate(chapitres)]}, ensure_ascii=False)
        manque = 0  # crash test 30/11 soir : le modèle « lite » écrit 65 à 80 % des mots → le déficit passe au suivant
        for i, ch in enumerate(chapitres):
            cible = intro if i == 0 else min(round(par_chapitre * 1.3), par_chapitre + max(0, manque))
            precedent = " ".join(textes[-1][-3:]) if textes else "(début de la vidéo)"
            demande = (f"Plan de la vidéo :\n{resume_plan}\n\nChapitre à écrire : {i} — « {ch['titre']} »"
                       f"{' (INTRODUCTION)' if i == 0 else ''}\nObjectif : {ch.get('objectif', '')}\n"
                       f"Points : {ch.get('points', [])}\nRelance de fin : {ch.get('relance', '')}\n"
                       f"Dernier chapitre : {'oui' if i == len(chapitres) - 1 else 'non'}\n"
                       f"Appel à l'abonnement à la fin de ce chapitre : {'oui' if abo == i and not flash else 'non'}\n"
                       f"Fin du chapitre précédent (pour l'enchaînement ; ne JAMAIS la recopier ni la répéter) : "
                       f"{precedent}\nMots visés : {cible}\n"
                       + (self._teasing() if i == len(chapitres) - 1 else "")
                       + self._consigne_modele(abo == i and not flash)
                       + self.consigne_gardien(i, len(chapitres)) + ctx + getattr(self, "cadre_txt", ""))
            phrases: list[str] = []
            proposees = None
            meilleur: tuple | None = None  # audit 30/11 n°3 : on garde la version la plus proche de la cible
            for essai in range(2):
                try:
                    r = self._ask("redacteur", demande if essai == 0 else demande + f"\n\nTa version faisait "
                                  f"{sum(nb_mots(p) for p in phrases)} mots : respecte {cible} mots (± 10 %).")
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    if meilleur is None:
                        raise
                    log(f"  ! rédacteur, 2e essai impossible ({str(e)[:80]}) : 1re version gardée")
                    break
                ph = [p.strip() for p in r.get("phrases") or [] if isinstance(p, str) and nb_mots(p) >= 2]
                ecart = abs(sum(nb_mots(p) for p in ph) - cible) if len(ph) >= 3 else 10 ** 9
                if meilleur is None or ecart < meilleur[0]:
                    meilleur = (ecart, ph, r.get("gardien_poses"))
                phrases = ph
                if 0.85 * cible <= sum(nb_mots(p) for p in ph) <= 1.35 * cible:
                    break
            if meilleur is None or len(meilleur[1]) < 3:  # 01/12 : « chapitre 2 vide » (modèle lite) → 3e essai cadré
                try:
                    r = self._ask("redacteur", demande + "\n\nATTENTION : ta réponse précédente était vide ou illisible. "
                                  f"Réponds UNIQUEMENT en JSON avec la clé \"phrases\" : une liste d'au moins 10 phrases "
                                  f"(≈ {cible} mots au total).")
                    ph = [p.strip() for p in r.get("phrases") or [] if isinstance(p, str) and nb_mots(p) >= 2]
                    if len(ph) >= 3:
                        meilleur = (abs(sum(nb_mots(p) for p in ph) - cible), ph, r.get("gardien_poses"))
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    log(f"  ! rédacteur, essai de secours impossible ({str(e)[:80]})")
            phrases, proposees = (meilleur[1], meilleur[2]) if meilleur else ([], None)
            if len(phrases) < 3:
                raise RuntimeError(f"chapitre {i} vide")
            textes.append(phrases)
            if i > 0:
                manque = cible - sum(nb_mots(p) for p in phrases)
            if i in self.apparitions:
                self.poses_gardien[i] = self.poses_valides(self.apparitions[i], proposees)
                log(f"  Gardien ({self.apparitions[i]}) : {' → '.join(self.poses_gardien[i])}")
            log(f"  chapitre {i} « {ch['titre']} » : {len(phrases)} phrases, {sum(nb_mots(p) for p in phrases)} mots")
        return textes

    def inserer_flash(self, textes: list[list[str]]) -> list[list[str]]:
        """06/12 (Anthony : « une annonce flash du Gardien, 2 ou 3 s, avant le départ massif des spectateurs »).
        L'appel à l'abonnement n'est plus au milieu de la vidéo (vers 25-40 %, donc après la chute de 0:36 constatée
        sur le Mont-Saint-Michel) mais une phrase brève du Gardien insérée par le CODE dans l'introduction, vers
        0:25 : jamais oubliée ni rallongée par l'IA, une seule fois par vidéo, variée d'une vidéo à l'autre."""
        cfg = self.L.get("flash_abonnement") or {}
        self.flash_phrase = None
        if not cfg.get("actif") or not cfg.get("phrases") or not textes or len(textes[0]) < 4:
            return textes
        phrase = cfg["phrases"][len(self.mes_videos) % len(cfg["phrases"])]
        intro = list(textes[0])
        # 06/12 (crash test 21 h 32) : le débit de l'introduction, pauses entre phrases comprises, est de ≈ 2,4 mots/s
        # (mesuré sur mots.json : 82 mots en 34,7 s) ; avec le débit moyen de la vidéo (2,9) le flash tombait à 34,7 s
        # au lieu de 25 s, juste avant la chute de 0:36
        debit = float(cfg.get("debit_mots_s", 2.4))
        cible_mots, cumul, pos = float(cfg.get("vers_s", 25)) * debit, 0, None
        for k, p in enumerate(intro):
            cumul += nb_mots(p)
            if cumul >= cible_mots:
                pos = k + 1
                break
        if pos is None:
            pos = len(intro) - 2
        pos = max(2, min(pos, len(intro) - 2))  # 2 phrases d'accroche avant ; les 2 dernières restent à l'ouverture du Gardien
        intro.insert(pos, phrase)
        self.flash_phrase = phrase
        log(f"  flash d'abonnement inséré après la phrase {pos} de l'introduction (≈ {sum(nb_mots(x) for x in intro[:pos]) / debit:.0f} s) : « {phrase} »")
        return [intro] + [list(c) for c in textes[1:]]

    def _sources_longue(self, sujet: dict) -> dict:
        """11/12 (audit) : une seule base de faits (introductions pertinentes + passages de l'article exact + actualités)
        pour le rédacteur, le vérificateur et le contrôle déterministe des chiffres."""
        cle = str(sujet.get("sujet")) + "|" + str(sujet.get("angle"))
        if self._src.get("cle") != cle:
            src = tendances.sources_sujet(sujet, maxi=14000)
            src["complet"] = (src.get("complet") or "") + self._actus_recentes(sujet)
            self._src = {"cle": cle, **src}
            self.sources_wiki = tendances.wiki_pertinentes(
                sujet.get("sujet", ""), re.findall(r"\[Wikipédia — ([^\]]+)\]", src.get("llm") or ""))
            if src.get("titre") and src["titre"] not in self.sources_wiki:
                self.sources_wiki = [src["titre"]] + list(self.sources_wiki)
            self._sauve("sources", {"titre": src.get("titre"), "llm": (src.get("llm") or "")[:30000]})
        return self._src

    def verifier_tout(self, sujet: dict, textes: list[list[str]]) -> list[list[str]]:
        """Audit 30/11 : UN appel pour tout le script, puis un tour de contrôle sur les phrases corrigées.
        11/12 (audit, directive 18) : FERMÉ par défaut. Un verdict par phrase (sinon on redemande une fois), une panne à
        n'importe quel tour = vérification impossible = arrêt AVANT la voix ; une correction du dernier tour n'est
        jamais gardée sans relecture (phrase retirée) ; puis contrôle par le CODE (`faits.defauts_texte`) : nombre
        absent des sources, scène inventée, phrase en double (longue Michel-Ange) → phrase retirée ; trop de phrases
        retirées = texte non fiable = arrêt."""
        src = self._sources_longue(sujet)
        if not (src.get("complet") or "").strip():  # audit 11/12 : sans source, rien ne peut être vérifié
            self.faits = {"impossible": True}
            raise RuntimeError("aucune source (Wikipédia, actualités) pour vérifier le texte : sujet abandonné")
        contexte = (src.get("llm") or "") + self._actus_recentes(sujet)
        self.faits = {}
        textes = [list(ch) for ch in textes]
        n_depart = sum(len(ch) for ch in textes)
        a_verifier = [(c, j) for c, ch in enumerate(textes) for j in range(len(ch))]
        tours = self.cfg["garde_fous"]["tours_verification"]
        for tour in range(tours + 1):
            if not a_verifier:
                break
            n = len(a_verifier)
            inventees = [k for k, (c, j) in enumerate(a_verifier, 1) if exigences.preuve_inventee(textes[c][j])]

            def faire_demande(numeros: list[int], essai: int) -> str:
                """19/12 : au 2e et 3e essai, SEULEMENT les phrases sans verdict (réponse coupée = Chocolat, 09 h 16)."""
                lignes = "\n".join(f"{k}. {textes[c][j]}" for k, (c, j) in enumerate(a_verifier, 1) if k in numeros)
                invent = [str(k) for k in inventees if k in numeros]
                d = (f"Sujet : {sujet.get('sujet')}\n\nScript long ({n} phrases) :\n{lignes}\n\n"
                     f"Sources de référence :\n{contexte or '(aucune)'}"
                     + tendances.bloc_croise(src, [textes[c][j] for c, j in a_verifier], 12000) + "\n\n"
                     + (f"À RÉÉCRIRE d'office (le narrateur fictif prétend détenir une preuve), verdict "
                        f"« imprecis » : phrases {', '.join(invent)}.\n" if invent else "")
                     + "VIDÉO LONGUE : une phrase de transition ou de relance sans fait (« Sauf que… », « Et ce "
                       "n'est que le début. ») est « ok » si elle n'invente rien. « imprecis » ou « faux » seulement "
                       "pour un fait inexact ou absent des sources, une scène ou une sensation inventée, une "
                       "citation inventée.\n")
                if not essai:
                    return d + f"Donne exactement {n} verdicts, un par phrase (1 à {n}), y compris les phrases « ok »."
                return (d + f"ATTENTION : ta réponse précédente était incomplète. Donne UNIQUEMENT un verdict pour "
                        f"chacune des {len(numeros)} phrases listées ci-dessus, avec leur numéro d'origine "
                        f"({', '.join(str(k) for k in numeros[:60])}). Réponse COURTE : champs « source » et "
                        "« correction » seulement pour une phrase « imprecis » ou « faux ».")

            v, base, acquis = None, None, {}
            for essai in range(3):
                manque = [k for k in range(1, n + 1) if k not in acquis]
                try:
                    r = self._ask("verificateur", faire_demande(manque, essai), web=True, temperature=0.2,
                                  tronque_ok=True)
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    log(f"  ! vérification impossible ({str(e)[:100]})")
                    self.faits["cause_panne"] = str(e)[-250:]
                    acquis = {}
                    break
                base = base or r
                avant = len(acquis)
                for x in r.get("verdicts") or []:
                    if isinstance(x, dict) and str(x.get("phrase", "")).strip().isdigit():
                        k = int(str(x["phrase"]).strip())
                        if 1 <= k <= n and k not in acquis and x.get("verdict"):
                            acquis[k] = x
                if len(acquis) >= n:
                    break
                log(f"  ! vérificateur : verdicts incomplets ({len(acquis)}/{n})"
                    + (" — réponse coupée" if r.get("tronque") else ""))
                if len(acquis) == avant and essai:  # aucun progrès au 2e essai : inutile d'insister
                    break
            if acquis and len(acquis) >= n:
                v = {**(base or {}), "verdicts": [acquis[k] for k in sorted(acquis)]}
            elif acquis:
                v = {**(base or {}), "verdicts": list(acquis.values()), "incomplet": True}
            if v is None or v.get("incomplet"):
                self.faits["impossible"] = True
                break
            self._sauve(f"verification_{tour + 1}", v)
            if not tour and str(v.get("premisse_confirmee")).lower() == "false":
                self.faits["premisse_douteuse"] = True
                self._detail_premisse("longue", tour, v, [textes[c][j] for c, j in a_verifier])
            pb = [x for x in v.get("verdicts") or [] if isinstance(x, dict) and x.get("verdict") in ("imprecis", "faux")
                  and str(x.get("phrase", "")).strip().isdigit()]
            if not pb:
                log(f"  ✓ faits vérifiés (tour {tour + 1})")
                break
            if not tour and 4 * len(pb) >= n_depart:  # 12/12 : dire LESQUELLES, pour corriger la cause
                for x in pb[:8]:
                    k = int(str(x["phrase"]).strip()) - 1
                    if 0 <= k < len(a_verifier):
                        c, j = a_verifier[k]
                        log(f"    ({x.get('verdict')}) chapitre {c} : « {textes[c][j][:110]} »")
            corrigees = []
            for x in pb:
                k = int(str(x["phrase"]).strip()) - 1
                if 0 <= k < len(a_verifier):
                    c, j = a_verifier[k]
                    if tour < tours and (x.get("correction") or "").strip():
                        textes[c][j] = x["correction"].strip()
                        corrigees.append((c, j))
                    else:  # faux sans correction, ou dernier tour : une correction jamais relue n'est pas gardée
                        textes[c][j] = ""
            log(f"  vérificateur : {len(pb)} phrase(s) corrigée(s) (tour {tour + 1})")
            if not tour and 4 * len(pb) >= n_depart:  # 11/12 : 23 phrases sur 89 réécrites (Michel-Ange) = texte suspect
                self.faits["texte_vide"] = True
            a_verifier = corrigees  # le tour suivant ne relit que les phrases corrigées
        if self.faits.get("impossible"):
            raise RuntimeError("vérification des faits impossible (vérificateur en panne ou réponse incomplète) : "
                               + str(self.faits.get("cause_panne") or "verdicts incomplets"))
        if exigences.reparer_au_lieu_de_bloquer(self.cfg):
            self.faits.pop("texte_vide", None)  # 13/12 : les phrases fausses sont corrigées ou retirées (plus bas)
        if self.faits.get("premisse_douteuse") or self.faits.get("texte_vide"):
            if self.faits.get("premisse_douteuse"):
                self._noter_premisse("longue", str(sujet.get("sujet") or ""))
            raise RuntimeError("texte refusé avant fabrication : " + ", ".join(
                k for k in ("premisse_douteuse", "texte_vide") if self.faits.get(k)))
        # contrôle par le code : chiffres sourcés, aucune scène inventée, aucune phrase en double
        plates = [(c, j) for c, ch in enumerate(textes) for j in range(len(ch)) if textes[c][j]]
        phrases = [textes[c][j] for c, j in plates]
        phrases = [faits.corriger_accords(p) for p in phrases]  # 20/12 : « breuvage amère » dit à la voix
        for (c, j), p in zip(plates, phrases):
            textes[c][j] = p
        defauts = faits.defauts_texte(phrases, src.get("complet") or "", str(sujet.get("sujet") or ""), sans_fait=False)
        # 20/12 : récap de la longue Chocolat : « Il s'associe en 1879 avec Henri Nestlé » (le fait était celui de Peter)
        debut_recap = next((k for k, (c, _) in enumerate(plates) if c == len(textes) - 1), len(plates))
        defauts += faits.recap_pronoms(phrases[debut_recap:], debut_recap)
        self._sauve("controle_texte", {"defauts": defauts})
        fautives = sorted({int(n) for d in defauts for n in re.findall(r"\d+", d.split(":")[0])[-1:]})
        if defauts:
            log(f"  ! contrôle du texte par le code : {len(defauts)} défaut(s), phrase(s) retirée(s) {fautives[:12]} — "
                f"{defauts[0][:100]}")
        for n in fautives:
            if 1 <= n <= len(plates):
                c, j = plates[n - 1]
                textes[c][j] = ""
        textes = [[p for p in ch if p] for ch in textes]
        retirees = n_depart - sum(len(ch) for ch in textes)
        if retirees > 0.15 * n_depart:
            raise RuntimeError(f"texte non fiable : {retirees} phrases sur {n_depart} retirées (faits faux, non sourcés "
                               f"ou répétés)")
        if any(len(ch) < 3 for ch in textes):
            raise RuntimeError("faits impossibles à valider : sujet abandonné par prudence")
        for c, ch in enumerate(textes):
            textes[c], reste = exigences.retirer_preuves(ch, 3)
            if reste:
                self.faits["preuve_inventee"] = True
        if self.faits.get("preuve_inventee"):
            raise RuntimeError("preuve inventée restée dans le texte")
        return textes

    # ------------------------------------------------------------------ 4. voix (par blocs)
    def voix_longue(self, sujet: dict, textes: list[list[str]]) -> dict:
        phrases = [p for ch in textes for p in ch]
        casting = "\n".join(f"- {k} : {v}" for k, v in self.cfg["voix"]["casting"].items())
        direction = self._ask("directeur_voix_long", f"Format : {sujet['format']}\nSujet : {sujet.get('sujet')}\n"
                              f"Ton du modèle « {getattr(self, 'modele', {}).get('id', 'libre')} » : "
                              f"{getattr(self, 'modele', {}).get('ton', 'libre')}\n"
                              f"Voix signature : {self.cfg['voix']['signature']}\nVoix disponibles :\n{casting}\n\n"
                              "Texte (début et mots difficiles) :\n" + " ".join(phrases)[:6000])
        direction.setdefault("vitesse_edge", "+6%")
        self._sauve("direction_voix", direction)
        pr = direction.get("prononciations")
        prononce = {k: v for k, v in (pr if isinstance(pr, dict) else {}).items()
                    if isinstance(k, str) and isinstance(v, str) and k.strip() and len(k) < 40}

        def dit(p: str) -> str:
            for mot, son in prononce.items():
                p = re.sub(rf"(?<!\w){re.escape(mot)}(?!\w)", son, p)
            return p

        # blocs de ≤ 520 mots, coupés entre deux chapitres si possible
        blocs: list[list[int]] = [[]]
        for c, ch in enumerate(textes):
            debut = sum(len(x) for x in textes[:c])
            n_ch = sum(nb_mots(p) for p in ch)
            n_bloc = sum(nb_mots(phrases[i]) for i in blocs[-1])
            if blocs[-1] and n_bloc + n_ch > BLOC_MOTS:
                blocs.append([])
            for j in range(len(ch)):
                if blocs[-1] and sum(nb_mots(phrases[i]) for i in blocs[-1]) + nb_mots(ch[j]) > BLOC_MOTS * 1.25:
                    blocs.append([])
                blocs[-1].append(debut + j)
        reglages = {k: self.L[k] for k in ("debit_cible", "tempo_max", "pause_max", "pause_gardee")}
        reglages["duree_max"] = 10_000
        reglages["duree_min"] = 0
        dossier = self.dossier / "voix"
        dossier.mkdir(exist_ok=True)

        def synthese(b: int, idx: list[int], d: dict, suffixe: str = "") -> tuple[Path, str, float]:
            sous = dossier / f"bloc_{b:02d}{suffixe}"  # audit n°5 : une nouvelle prise n'écrase pas l'ancienne
            sous.mkdir(exist_ok=True)
            ph = [phrases[i] for i in idx]
            dd = {**d, "texte_dit": [dit(p) for p in ph]}
            brut, moteur = voix.synthetiser(self.cfg, self.gemini, dd, ph, sous, nom="brut")
            wav, tempo = voix.preparer(self.cfg, brut, ph, sous / "voix.wav", reglages)
            return wav, moteur, tempo

        resultats = []
        qa = {"ok": True, "note": 7}
        for b, idx in enumerate(blocs):
            wav, moteur, tempo = synthese(b, idx, direction)
            if b == 0 and (moteur.startswith("Gemini") or mock_mode()):
                for prise in range(2):
                    mp3 = wav.with_name("controle.mp3")
                    voix.run(["ffmpeg", "-y", "-i", str(wav), "-t", "150", "-b:a", "96k", str(mp3)])
                    try:
                        # audit 30/11 : l'audio est coupé à 150 s → seulement le texte de ces 150 s (≈ 2,8 mots/s)
                        attendu, n = [], 0
                        for i in idx:
                            n += nb_mots(phrases[i])
                            if attendu and n > 380:
                                break
                            attendu.append(phrases[i])
                        qa = self._ask("controle_voix", "VIDÉO LONGUE (documentaire) : rythme attendu POSÉ, pas rapide.\n"
                                       f"Consigne de jeu : {direction.get('consigne', '')}\n"
                                       "Audio coupé à 150 s : juge seulement ce passage (la fin du texte peut manquer).\n"
                                       "Texte attendu (début) :\n" + "\n".join(attendu), fichiers=[mp3])
                    except CleRefusee:
                        raise
                    except Exception as e:  # noqa: BLE001
                        log(f"  ! contrôle voix impossible ({str(e)[:100]}) : vidéo bloquée avant l'envoi")
                        self.alertes.append("contrôle de la voix impossible")  # 11/12 (directive 18)
                        qa = {"ok": True, "note": None}
                    log(f"  voix {moteur} : note {qa.get('note')}/10 {qa.get('problemes') or ''}")
                    if qa.get("ok") is True or prise == 1:  # une réponse vide n'est pas un « ok »
                        break
                    direction["consigne"] = (str(direction.get("consigne") or "") + " "
                                             + str(qa.get("conseil") or "")).strip()
                    log("  ↻ nouvelle prise de voix")
                    wav, moteur, tempo = synthese(b, idx, direction)
                if qa.get("ok") is not True:  # 11/12 (directive 18) : refusée deux fois = bloquée avant l'envoi
                    self.alertes.append(f"voix refusée par le contrôle ({qa.get('note')}/10)")
            resultats.append((wav, moteur))
        # une seule et même voix du début à la fin : si Gemini a lâché en route, tout passe en voix de secours
        if len({m.split()[0] for _, m in resultats}) > 1:
            log("  ! voix mélangées (quota Gemini atteint en route) : toute la vidéo passe en voix de secours")
            direction["forcer_edge"] = True
            resultats = [synthese(b, idx, direction)[:2] for b, idx in enumerate(blocs)]

        # horodatage mot à mot de chaque bloc, puis collage avec une courte respiration
        mots, morceaux, t = [], [], 0.0
        silence = dossier / "respiration.wav"
        voix.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.35", str(silence)])
        for b, (idx, (wav, moteur)) in enumerate(zip(blocs, resultats)):
            ph = [phrases[i] for i in idx]
            mots_bloc, score = voix.horodater(self.cfg, self.compteur, wav, ph, score=True)
            if 0 <= score < 0.65 and not moteur.startswith("Edge"):
                log(f"  ✋ bloc de voix {b + 1} incomplet ou déformé : nouvelle prise")
                wav2, moteur2, _ = synthese(b, idx, direction, "_b")
                mots2, score2 = voix.horodater(self.cfg, self.compteur, wav2, ph, score=True)
                if score2 > score and moteur2.split()[0] == moteur.split()[0]:
                    wav, mots_bloc, score = wav2, mots2, score2
            if 0 <= score < 0.65:  # 11/12 (directive 18) : jamais un bloc de voix déformé envoyé
                self.alertes.append(f"bloc de voix {b + 1} incomplet ou déformé ({score:.0%} des mots entendus)")
            elif score < 0:  # sans transcription : contrôle par le débit (bloc coupé = débit absurde)
                debit = sum(nb_mots(p) for p in ph) / max(voix.duree(wav), 0.1)
                if not 1.5 <= debit <= 3.6:
                    self.alertes.append(f"bloc de voix {b + 1} non transcrit, débit anormal ({debit:.1f} mots/s)")
            for m in mots_bloc:
                mots.append({**m, "phrase": idx[m["phrase"]], "debut": round(m["debut"] + t, 3),
                             "fin": round(m["fin"] + t, 3)})
            morceaux.append(wav)
            t += voix.duree(wav)
            if b < len(blocs) - 1:
                morceaux.append(silence)
                t += voix.duree(silence)
        liste = dossier / "liste.txt"
        liste.write_text("".join(f"file '{m.resolve()}'\n" for m in morceaux), encoding="utf-8")
        final = self.dossier / "voix.wav"
        voix.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(liste), "-ar", "44100", "-ac", "1",
                  str(final)])
        duree = voix.duree(final)
        log(f"  voix complète : {duree / 60:.1f} min, {len(blocs)} bloc(s), {resultats[0][1]}")
        return {"wav": final, "mots": mots, "duree": duree, "moteur": resultats[0][1], "qa": qa,
                "voix": direction.get("voix"), "phrases": phrases}

    # ------------------------------------------------------------------ 5. documentaliste + contrôle médias
    def visuels(self, sujet: dict, plan: dict, textes: list[list[str]], v: dict) -> list[dict]:
        phrases = v["phrases"]
        chap_de = [c for c, ch in enumerate(textes) for _ in ch]
        total = v["duree"] + 0.6
        # 06/12 (crash test Débarquement 1944, bloqué à 3/10) : sur un sujet d'époque, jamais de vidéo de stock pour une
        # scène datée (banque = moderne, jouets, décors de Noël) ; un plan non contrôlé n'est pas gardé
        historique = securite.est_historique(sujet.get("sujet"), sujet.get("angle"), plan.get("epoque_lieu")) \
            or securite.archives_seules(sujet.get("sujet"), sujet.get("angle"), plan.get("epoque_lieu"),
                                        plan.get("titre_travail"))
        self.historique = historique
        # 12/12 : archives seules = beaucoup moins d'images qu'en banque → plans un peu plus longs après la 1re minute
        rythme = {**self.L, **((self.L.get("plan_archives") or {}) if historique else {})}
        plans = montage_long.decouper(v["mots"], len(phrases), total, rythme["plan_min"], rythme["plan_max"],
                                      intro=self.L.get("plan_intro"))
        for k, p in enumerate(plans):
            p["k"], p["chapitre"] = k, chap_de[p["phrase"]]
        self.placer_gardien(plans, textes)
        log(f"  {len(plans)} plans à illustrer ({total / max(1, len(plans)):.1f} s en moyenne)")
        ia_restantes = [self.L["images_ia_max"]]
        secours_ia = [self.L.get("images_ia_secours", 8)]  # en plus, si aucune vraie image n'est trouvée
        utilises: set[str] = set()
        empreintes: list[int] = []  # 21/12 : photos déjà gardées (contrôle local : unie, floue, doublon)
        proposes: set[str] = set()  # 12/12 : un fichier n'est proposé qu'à UN plan (sinon tous prenaient les mêmes)
        relais: list[dict] = []      # archives trouvées pour des plans refusés : passent par le contrôle avant usage
        reserve_en_cours = [False]
        verrou = threading.Lock()
        if historique:
            # 11/12 (longue Michel-Ange : Colisée et église de Munich) : jamais de vidéo de banque sur un sujet daté.
            # 13/12 (Anthony) : images IA rétablies, sans personne réelle ; la vidéo passe alors par la relecture
            log("  sujet historique ou daté : archives Wikimedia et images IA sans personne réelle, jamais de banque")
        dossier = self.dossier / "medias"
        dossier.mkdir(exist_ok=True)

        def chapitre(c: int) -> None:
            mes = [p for p in plans if p["chapitre"] == c and not p.get("fichier")]
            if not mes:
                return
            lignes = "\n".join(f"{p['k']} | {p['fin'] - p['debut']:.1f} s | « {phrases[p['phrase']]} »" for p in mes)
            with verrou:
                quota = ia_restantes[0]
            doc = docs.get(c)
            if doc is None or not any(isinstance(d, dict) and str(d.get("k")) in {str(p["k"]) for p in mes}
                                      for d in doc.get("plans") or []):
                try:
                    doc = self._ask("documentaliste", f"Subject: {sujet.get('sujet')}\nEra/place: "
                                    f"{plan.get('epoque_lieu')}\nChapter {c}: « {plan['chapitres'][c]['titre']} »\n"
                                    f"AI images still allowed: {quota}\n\nShots (number | duration | narration):\n{lignes}")
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    # 11/12 (directive 18) : sans documentaliste, chaque plan cherchait « l'époque et le lieu » en banque
                    # d'images (Colisée et église de Munich pour Michel-Ange) → échec franc, le pilote refera la vidéo
                    raise RuntimeError(f"documentaliste chapitre {c} impossible : {str(e)[:100]}") from e
            mes_k = {p["k"] for p in mes}  # le lot du documentaliste couvre 3 chapitres : on ne garde que celui-ci
            par_k = {int(d["k"]): d for d in doc.get("plans") or [] if isinstance(d, dict) and str(d.get("k")).isdigit()
                     and int(d["k"]) in mes_k}
            secours_chapitre = next((d.get("secours") for d in par_k.values() if d.get("secours")), "")
            # 01/12 : « ancre » = le sujet en mots d'archive (Wikimedia) pour remplacer un plan refusé hors sujet
            ancre = str((doc.get("ancre") if isinstance(doc, dict) else "") or "").strip() or next(
                (str(d.get("requete")).strip() for d in par_k.values()
                 if d.get("source") == "archive" and str(d.get("requete") or "").strip()), "")
            for p in mes:
                p["ancre"] = ancre or str(sujet.get("sujet") or plan.get("epoque_lieu") or "").strip()
                # 08/12 : une archive doit nommer le sujet ; 11/12 : en entier, l'ancre OU le sujet (medias.pertinent)
                p["repere"] = f"{p['ancre']} | {sujet.get('sujet') or ''}"
                d = par_k.get(p["k"], {})
                src = d.get("source") if d.get("source") in ("stock", "archive", "ia") else "stock"
                with verrou:
                    if src == "ia" and ia_restantes[0] <= 0:
                        src = "stock"
                    if src == "ia":
                        ia_restantes[0] -= 1
                p.update(source=src, requete=str(d.get("requete") or "").strip(),
                         prompt_ia=str(d.get("prompt_ia") or "").strip(), intention=str(d.get("intention") or ""),
                         secours=str(d.get("secours") or secours_chapitre or plan.get("epoque_lieu") or "").strip())
                if src == "ia" and not p["prompt_ia"]:
                    p["source"] = "stock"
                if p["source"] != "ia" and not p["requete"]:
                    p["requete"] = p["secours"] or "cinematic landscape"
                if historique and p["source"] == "stock":
                    p["source"] = "archive"
                    p["requete"] = p["requete"] or p["ancre"]
            securite.forcer_archive(mes, historique)
            # recherche des candidats
            for p in mes:
                if p["source"] == "ia":
                    p["candidats"] = []
                    continue
                cands = medias.chercher(p["requete"], p["source"], "landscape", 12 if historique else 3,
                                        historique=historique, ancre=p["repere"])
                if len(cands) < 2 and historique:
                    # sujet d'époque : le renfort vient de l'archive du SUJET (Wikimedia seul), jamais d'un plan de stock
                    cands += medias.chercher(p.get("ancre") or p["secours"], "archive", "landscape", 3 - len(cands),
                                             historique=True, ancre=p["repere"])
                elif len(cands) < 2 and p["secours"]:
                    cands += medias.chercher(p["secours"], "stock", "landscape", 3 - len(cands))
                with verrou:
                    p["candidats"] = [x for x in cands if x["id"] not in utilises
                                      and not (historique and x["id"] in proposes)][:3]
                    proposes.update(x["id"] for x in p["candidats"])
            preparer(c, mes, f"planche_ch{c:02d}.jpg")

        # 17/12 (longue Peugeot 205 : 39 plans remontrés sur 86 alors que Commons a des centaines de 205) : les trous
        # étaient rejugés contre leur phrase, donc refusés une 2e fois. Ils demandent seulement une vue du sujet.
        remplissage = (f"« {sujet.get('sujet')} » — PLAN DE REMPLISSAGE, aucune phrase à illustrer : accepte toute photo "
                       "authentique, nette et correcte qui montre ce sujet lui-même ; « aucun » si ce n'est pas lui ou si c'est "
                       "une variante (autre forme, taille ou modèle)")

        def preparer(c: int, mes: list[dict], fichier_planche: str) -> None:
            etat[c] = {"mes": mes}
            medias.apercus([x for p in mes for x in p["candidats"]], dossier / "apercus")
            for p in mes:  # 12/12 : vignette non chargée = le contrôle ne la voit pas = jamais proposée
                p["candidats"] = [x for x in p["candidats"] if x.get("apercu_fichier")]
            groupes = [(str(p["k"]), p["candidats"]) for p in mes if p["candidats"]]
            if groupes:
                etat[c]["planche"] = medias.planche_candidats(groupes, dossier / fichier_planche)
                # 08/12 : le contrôle d'images voit aussi le NOM des fichiers d'archive (la vignette seule ne dit pas
                # qu'un plan vient d'une affaire criminelle ou d'un autre lieu)
                def noms(p):
                    n = " ; ".join(f"{l}) {x['titre']}" for l, x in zip("abc", p["candidats"]) if x.get("titre"))
                    return f" — fichiers : {n}" if n else ""

                etat[c]["lignes"] = "\n".join(
                    f"{p['k']} : " + (remplissage if p.get("remplissage") else
                                      f"« {phrases[p['phrase']]} » — intention : {p.get('intention', '')}") + noms(p)
                    for p in mes if p["candidats"])

        # audit 30/11 n°2 : contrôle médias sur 3 chapitres par appel (3 planches dans la même requête)
        etat: dict[int, dict] = {}
        choix: dict[int, str] = {}

        def interroger(cs: list[int], oublies: list[int] | None = None) -> None:
            suite = ("\n\nATTENTION : tu as oublié ces plans, donne un verdict pour CHACUN d'eux : "
                     + ", ".join(str(k) for k in oublies)) if oublies else ""
            qa = self._ask("controle_medias", f"Sujet : {sujet.get('sujet')}\nÉpoque/lieu : "
                           f"{plan.get('epoque_lieu')}\n{len(cs)} planche(s), dans l'ordre : chapitres {cs}.\n\n"
                           + "\n\n".join(f"Planche {i + 1} — plans :\n{etat[c]['lignes']}" for i, c in enumerate(cs))
                           + suite, fichiers=[etat[c]["planche"] for c in cs], temperature=0.1)
            # 12/12 : un verdict ne vaut que pour un plan montré sur les planches de CET appel
            montres = {p["k"] for c in cs for p in etat[c]["mes"] if p.get("candidats")}
            with verrou:
                # audit 11/12 : choix absent, « Aucun », « none » ou inconnu = AUCUN (jamais le 1er candidat par défaut)
                for x in qa.get("choix") or []:
                    if isinstance(x, dict) and str(x.get("k")).strip().isdigit() and int(str(x["k"]).strip()) in montres:
                        l = str(x.get("choix") or "").strip().lower().strip(")").strip()
                        choix[int(str(x["k"]).strip())] = l if l in ("a", "b", "c") else "aucun"

        def controle(cs: list[int]) -> None:
            cs = [c for c in cs if etat.get(c, {}).get("planche")]
            if not cs:
                return
            try:
                interroger(cs)
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                # 11/12 (directive 18) : garder le 1er choix sans contrôle = Michel-Ange illustré par le Colisée
                raise RuntimeError(f"contrôle médias chapitres {cs} impossible : {str(e)[:100]}") from e
            # 06/12 : un plan sans verdict était accepté tel quel (premier choix, jamais regardé) → UN nouvel appel par
            # chapitre qui en a, avec la liste des plans oubliés
            for c in cs:
                oublies = [p["k"] for p in etat[c]["mes"] if p.get("candidats") and p["source"] != "ia"
                           and p["k"] not in choix]
                if not oublies:
                    continue
                try:
                    interroger([c], oublies)
                except CleRefusee:
                    raise
                except Exception as e:  # noqa: BLE001
                    log(f"  ! contrôle médias chapitre {c} (plans oubliés {oublies[:6]}) : {str(e)[:100]}")

        def telecharger_ch(c: int) -> None:
            mes = (etat.get(c) or {}).get("mes") or []
            # téléchargement du choix (ou du suivant si déjà pris / en échec)
            for p in mes:
                if p["source"] == "ia":
                    continue
                lettre = choix.get(p["k"], "a")
                p["verdict"] = lettre if p["k"] in choix else ("sans" if p["candidats"] else "aucun")
                # sujet d'époque : un plan de stock que le contrôle n'a pas validé (contrôle en panne, ou plan oublié
                # dans sa réponse) est traité comme refusé
                if p["k"] not in choix and p["candidats"]:  # 11/12 : tout plan non contrôlé est refusé
                    lettre = "aucun"
                ordre = list(p["candidats"])
                if lettre in ("a", "b", "c") and "abc".index(lettre) >= len(ordre):
                    lettre = "aucun"  # lettre sans candidat : jamais un autre candidat non choisi
                if lettre in ("a", "b", "c"):
                    ordre = [ordre["abc".index(lettre)]]  # SEUL le plan validé (les autres n'ont pas été choisis)
                elif lettre == "aucun":
                    # 01/12 : plus jamais de plan de stock générique non contrôlé à la place d'un plan refusé.
                    # 28/12 (longue Hublot : un module lunaire Apollo en 1re image ET en miniature) : la photo Commons de
                    # rechange était prise SANS avoir été regardée hors sujets d'époque → plus jamais. Sujet d'époque :
                    # elle passe au contrôle par `relais` ; sinon reconstitution IA (contrôlée) ou plan déjà validé.
                    ordre = []
                    if historique and not reserve_en_cours[0]:
                        refuses = {y["id"] for y in p["candidats"]}
                        trouves = medias.chercher(p.get("ancre") or p["secours"], "archive", "landscape", 6,
                                                  commons_seul=True, ancre=p["repere"])
                        with verrou:  # 12/12 : sujet d'époque = rien n'est pris sans avoir été regardé
                            relais.extend(x for x in trouves if x["id"] not in refuses)
                for cand in ordre:
                    with verrou:
                        if cand["id"] in utilises:
                            continue
                        utilises.add(cand["id"])
                    f = medias.telecharger(cand, dossier / f"plan_{p['k']:03d}", empreintes=empreintes)
                    if f:
                        p.update(fichier=f, est_video=cand["genre"] == "video", credit=cand.get("credit"),
                                 media=cand["id"], depart=0.6 if cand.get("duree", 0) >= 6 else 0.0)
                        if lettre == "aucun":
                            p["remplace_par"] = "archive"
                        break
                if not p.get("fichier"):
                    with verrou:
                        ok = ia_restantes[0] > 0 or secours_ia[0] > 0
                        if ia_restantes[0] > 0:
                            ia_restantes[0] -= 1
                        elif ok:
                            secours_ia[0] -= 1
                    if ok:
                        p["source"] = "ia"
                        p["prompt_ia"] = (f"{p.get('intention') or p['requete']}, {plan.get('epoque_lieu', '')}, "
                                          "documentary 35mm film still, natural light, film grain, 16:9")

        # audit 30/11 : le documentaliste reçoit 3 chapitres par appel (3 appels au lieu de 7 à 9) ; un chapitre
        # oublié dans la réponse est redemandé seul
        docs: dict[int, dict] = {}
        tous = sorted({p["chapitre"] for p in plans})

        def pre(cs: list[int]) -> None:
            blocs = []
            for c in cs:
                mes = [p for p in plans if p["chapitre"] == c and not p.get("fichier")]
                if mes:
                    blocs.append(f"## Chapter {c}: « {plan['chapitres'][c]['titre']} »\n" + "\n".join(
                        f"{p['k']} | {p['fin'] - p['debut']:.1f} s | « {phrases[p['phrase']]} »" for p in mes))
            if not blocs:
                return
            try:
                d = self._ask("documentaliste", f"Subject: {sujet.get('sujet')}\nEra/place: {plan.get('epoque_lieu')}\n"
                              "AI images still allowed for these chapters: "
                              f"{max(1, self.L['images_ia_max'] * len(cs) // max(1, len(tous)))}\n\n"
                              "Shots (number | duration | narration), several chapters:\n\n" + "\n\n".join(blocs))
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                log(f"  ! documentaliste chapitres {cs} : {str(e)[:100]} — chapitre par chapitre")
                return
            for c in cs:
                docs[c] = d

        with ThreadPoolExecutor(max_workers=2) as ex:
            list(ex.map(pre, [tous[i:i + 3] for i in range(0, len(tous), 3)]))
        with ThreadPoolExecutor(max_workers=2) as ex:
            list(ex.map(chapitre, tous))
        with ThreadPoolExecutor(max_workers=2) as ex:
            list(ex.map(controle, [tous[i:i + 3] for i in range(0, len(tous), 3)]))
        with ThreadPoolExecutor(max_workers=2) as ex:
            list(ex.map(telecharger_ch, tous))

        # images IA (reconstitutions) en parallèle
        def ia(p: dict) -> None:
            try:
                if historique:
                    p["prompt_ia"] = securite.prompt_sans_personne(p["prompt_ia"], sujet.get("sujet"))
                f = cloudflare.generer_image(self.cfg, self.compteur, p["prompt_ia"], dossier / f"ia_{p['k']:03d}",
                                             paysage=True)
                p.update(fichier=f, est_video=False, credit=None, media="ia")
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                log(f"  ! image IA plan {p['k']} : {str(e)[:100]}")

        a_generer = [p for p in plans if p["source"] == "ia" and not p.get("fichier")]
        with ThreadPoolExecutor(max_workers=self.cfg["images"]["paralleles"]) as ex:
            list(ex.map(ia, a_generer))
        faites = [p for p in a_generer if p.get("fichier")]
        # 2e audit 11/12 : une image IA refaite est RECONTRÔLÉE ; refusée deux fois = retirée (le plan reprend un
        # visuel validé du chapitre), jamais gardée sans contrôle
        for tour in range(2):
            if not faites:
                break
            planche = montage.planche_images([p["fichier"] for p in faites],
                                             self.dossier / f"planche_ia{'_bis' if tour else ''}.jpg", 384, 216)
            try:
                qa = self._ask("controle_image", "Ce que chaque image doit montrer :\n" + "\n".join(
                    f"{k} : « {phrases[p['phrase']]} » — {p['prompt_ia'][:150]}" for k, p in enumerate(faites)),
                    fichiers=[planche])
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                raise RuntimeError(f"contrôle des images IA impossible : {str(e)[:100]}") from e  # 11/12
            if not isinstance(qa.get("rejets"), list):  # 3e audit 11/12 : réponse vide ≠ « aucun rejet »
                raise RuntimeError("contrôle des images IA illisible (pas de liste de rejets)")
            for r in qa["rejets"]:
                if isinstance(r, dict) and str(r.get("index")).strip().isdigit() and int(r["index"]) < len(faites):
                    p = faites[int(r["index"])]
                    p["prompt_ia"] = r.get("prompt_corrige") or p["prompt_ia"]
                    p.pop("fichier", None)
            refaire = [p for p in faites if not p.get("fichier")]
            if not refaire:
                break
            if tour == 1:
                log(f"  contrôle image : {len(refaire)} image(s) IA refusée(s) deux fois, retirée(s)")
                for p in refaire:
                    p["source"] = "stock"  # ne sera pas régénérée : bouchée par un visuel validé
                break
            log(f"  contrôle image : {len(refaire)} image(s) IA refaite(s), puis recontrôlée(s)")
            with ThreadPoolExecutor(max_workers=self.cfg["images"]["paralleles"]) as ex:
                list(ex.map(ia, refaire))
            faites = [p for p in refaire if p.get("fichier")]

        # 12/12 (longue Marie Curie : 98 plans réutilisés sur 143) : les plans d'époque restés sans image reçoivent des
        # fichiers NOUVEAUX (archives qui nomment le sujet), contrôlés comme les autres. 2 tours au plus, seulement tant
        # qu'il manque plus d'un plan sur dix (le contrôle coûte du quota)
        for tour in range(2 if historique else 0):
            manquants = [p for p in plans if not p.get("fichier")]
            if len(manquants) <= 0.1 * len(plans):
                break
            ancres = [p["ancre"] for p in manquants if p.get("ancre")]
            stock, vus = [], set(utilises) | proposes
            for x in relais + medias.reservoir(str(sujet.get("sujet") or ""),
                                               max(set(ancres), key=ancres.count) if ancres else "",
                                               n=3 * len(manquants), exclus=utilises | proposes,
                                               wiki="|".join([str(sujet.get("wiki") or ""),
                                                              *(sujet.get("wiki_liees") or []),
                                                              *(getattr(self, "sources_wiki", None) or [])[:4]])):
                if x["id"] not in vus:
                    vus.add(x["id"])
                    stock.append(x)
            relais.clear()
            if not stock:
                break
            log(f"  réserve d'archives (tour {tour + 1}) : {len(stock)} fichiers nouveaux pour {len(manquants)} plans")
            lots = repartir_reserve(stock, [phrases[p["phrase"]] for p in manquants], str(sujet.get("sujet") or ""))
            for p, lot in zip(manquants, lots):
                p["source"], p["candidats"] = "archive", lot
                p["remplissage"] = True
                proposes.update(x["id"] for x in p["candidats"])
                choix.pop(p["k"], None)
            etat.clear()
            concernes = sorted({p["chapitre"] for p in manquants if p["candidats"]})
            for c in concernes:
                preparer(c, [p for p in manquants if p["chapitre"] == c], f"planche_reserve{tour}_ch{c:02d}.jpg")
            reserve_en_cours[0] = True
            with ThreadPoolExecutor(max_workers=2) as ex:  # contrôle en panne = vidéo bloquée (directive 18)
                list(ex.map(controle, [concernes[i:i + 3] for i in range(0, len(concernes), 3)]))
            with ThreadPoolExecutor(max_workers=2) as ex:
                list(ex.map(telecharger_ch, concernes))

        # trous éventuels : on reprend le visuel le plus proche du même chapitre (autre passage / autre cadrage)
        def visuel(q: dict) -> bool:  # 11/12 : le Gardien ne bouche jamais un trou (Michel-Ange : la moitié de la vidéo)
            return bool(q.get("fichier")) and not q.get("mouvement_force") and q.get("source") != "gardien"

        for p in plans:
            if p.get("fichier"):
                continue
            voisins = sorted((q for q in plans if visuel(q) and q["chapitre"] == p["chapitre"]),
                             key=lambda q: abs(q["k"] - p["k"])) or sorted(
                (q for q in plans if visuel(q)), key=lambda q: abs(q["k"] - p["k"]))
            if not voisins:
                raise RuntimeError("aucun visuel trouvé pour la vidéo")
            q = voisins[0]
            p.update(fichier=q["fichier"], est_video=q["est_video"], credit=q.get("credit"), media=q.get("media"),
                     depart=q.get("depart", 0.6) + 4.0, source="reprise")
        # 06/12 : journal du contrôle médias (pour mesurer, au prochain test, ce qu'il laisse passer)
        verdicts = {}
        for p in plans:
            if p.get("verdict"):
                verdicts[p["verdict"]] = verdicts.get(p["verdict"], 0) + 1
        if verdicts:
            refuses = [p for p in plans if p.get("verdict") == "aucun"]
            par_commons = sum(1 for p in refuses if p.get("remplace_par") == "archive" and p.get("source") != "reprise")
            par_ia = sum(1 for p in refuses if p.get("media") == "ia" and p.get("source") != "reprise")
            par_reprise = sum(1 for p in refuses if p.get("source") == "reprise")
            log("  contrôle médias : " + ", ".join(f"{k} {v}" for k, v in sorted(verdicts.items()))
                + f" | refusés remplacés : {par_commons} par une archive Commons, {par_ia} par l'IA, "
                  f"{par_reprise} par un plan déjà validé")
        # 11/12 (audit, directive 18) : longue Michel-Ange = 120 plans réutilisés sur 132 (3 vidéos de banque + le
        # Gardien). Trop peu de visuels différents ou trop de reprises = échec franc, jamais une vidéo en boucle.
        plans = montage_long.fondre_reprises(plans)  # 13/12 : plan plus long plutôt que visuel remontré
        propres = [p for p in plans if visuel(p)]
        differents = len({str(p["fichier"]) for p in propres})
        reprises = sum(1 for p in plans if p.get("source") == "reprise")
        mini = max(20, len(plans) // 5)
        if differents < mini or reprises > 0.2 * len(plans):
            from .config import noter_echec

            par_chap: dict = {}
            for p in plans:
                c = par_chap.setdefault(p["chapitre"], {"plans": 0, "reprises": 0})
                c["plans"] += 1
                c["reprises"] += p.get("source") == "reprise"
            noter_echec("longue", {"sujet": sujet.get("sujet"), "raison": "visuels insuffisants",
                                   "differents": differents, "mini": mini, "reprises": reprises, "plans": len(plans),
                                   "verdicts": verdicts, "par_chapitre": par_chap})
            raise RuntimeError(f"visuels insuffisants : {differents} fichiers différents (il en faut {mini}), "
                               f"{reprises} plans réutilisés sur {len(plans)}")
        n_vid = sum(1 for p in plans if p["est_video"])
        n_rep = sum(1 for p in plans if p.get("source") == "reprise")
        n_ia = sum(1 for p in plans if p.get("media") == "ia" and p.get("source") != "reprise")
        self.ia_sur_fait_reel = bool(historique and any(p.get("media") == "ia" for p in plans))
        n_photo = sum(1 for p in plans if not p["est_video"] and p.get("media") != "ia" and p.get("source") != "reprise")
        log(f"  visuels : {n_vid} plans en vraie vidéo ({100 * n_vid // len(plans)} %), {n_photo} photos/archives, "
            f"{n_ia} images IA" + (f", {n_rep} plans réutilisés (autre passage)" if n_rep else ""))
        return plans

    def placer_gardien(self, plans: list[dict], textes: list[list[str]]) -> None:
        """Le Gardien apparaît sur ses phrases (fin des chapitres prévus) : ses postures s'enchaînent d'un plan à
        l'autre, avec un mouvement de caméra, pour donner l'impression qu'il bouge."""
        from . import gardien

        fin_chap, n = [], 0
        for ch in textes:
            n += len(ch)
            fin_chap.append(n - 1)
        total = 0
        for c, moment in sorted(getattr(self, "apparitions", {}).items()):
            poses = [x for x in getattr(self, "poses_gardien", {}).get(c, []) if gardien.image(x, True)]
            if not poses or c >= len(fin_chap):
                continue
            nb_ph = 2 if moment == "cloture" or len(poses) > 1 else 1
            debut_ph = max(fin_chap[c] - nb_ph + 1, (fin_chap[c - 1] + 1) if c else 0)
            # 30/12 (longue Rubik : la même image du Gardien sur deux plans de suite) : une posture = un seul plan
            mes = [q for q in plans if debut_ph <= q["phrase"] <= fin_chap[c]][:len(poses)]
            if not mes:
                continue
            for j, p in enumerate(mes):
                pose = poses[j]
                p.update(fichier=gardien.image(pose, True), est_video=False, credit=None, media=f"gardien_{pose}",
                         source="gardien", depart=0.0, mouvement_force="lent_avant" if j % 2 == 0 else "lent_arriere")
                total += 1
        if total:
            log(f"  le Gardien apparaît sur {total} plans")

    # ------------------------------------------------------------------ 6. monteur
    def monteur_long(self, plan: dict, plans: list[dict], phrases: list[str]) -> list[dict]:
        callouts = []

        # audit 30/11 : 4 chapitres par appel (2 appels au lieu de 7 à 9) pour ménager le quota Gemini
        def groupe(cs: list[int]) -> list[dict]:
            blocs = []
            for c in cs:
                mes = [p for p in plans if p["chapitre"] == c]
                blocs.append(f"## Chapitre {c} « {plan['chapitres'][c]['titre']} »\n" + "\n".join(
                    f"{p['k']} | {p['debut']:.1f}s | {p['fin'] - p['debut']:.1f}s | "
                    f"{'vraie vidéo' if p['est_video'] else 'image fixe'} | {p.get('intention') or p.get('requete', '')} | "
                    f"« {phrases[p['phrase']]} »" for p in mes))
            try:
                r = self._ask("monteur_long", "Plans (numéro | début | durée | type | ce qu'on voit | phrase dite)\n\n"
                              + "\n\n".join(blocs) + self._ctx("monteur_long"))
            except Exception as e:  # noqa: BLE001
                log(f"  ! monteur chapitres {cs} : {str(e)[:100]} — montage par défaut")
                r = {}
            par_k = {int(d["k"]): d for d in r.get("plans") or [] if isinstance(d, dict) and str(d.get("k")).isdigit()}
            textes = [t for t in r.get("textes") or []
                      if isinstance(t, dict) and str(t.get("k")).isdigit() and str(t.get("texte", "")).strip()]
            out = []
            for c in cs:
                mes = [p for p in plans if p["chapitre"] == c]
                montage_long.normaliser(mes, [par_k.get(p["k"], {}) for p in mes], [p["est_video"] for p in mes])
                mes[0]["transition"] = "cut"
                n = 0
                for t in textes:
                    q = next((q for q in mes if q["k"] == int(t["k"])), None)
                    if q and n < 3 and q["debut"] - mes[0]["debut"] > 3.0:  # pas par-dessus le carton du chapitre
                        out.append({"texte": str(t["texte"]).strip()[:34], "debut": q["debut"] + 0.25,
                                    "fin": min(q["fin"], q["debut"] + 2.6)})
                        n += 1
            return out

        chapitres = sorted({p["chapitre"] for p in plans})
        groupes = [chapitres[i:i + 4] for i in range(0, len(chapitres), 4)]
        with ThreadPoolExecutor(max_workers=2) as ex:
            for liste in ex.map(groupe, groupes):
                callouts += liste
        self._sauve("montage_final", [{k: (str(v) if isinstance(v, Path) else v) for k, v in p.items()
                                       if k != "candidats"} for p in plans])
        return callouts

    # ------------------------------------------------------------------ 7. musique + rendu
    def musiques(self, plan: dict, debuts: list[float], total: float) -> tuple[list, list[str]]:
        segments: list[list] = []
        for c, ch in enumerate(plan["chapitres"][:len(debuts)]):
            amb = ch.get("ambiance") if ch.get("ambiance") in musique.AMBIANCES else "mysterieux"
            if segments and segments[-1][0] == amb:
                segments[-1][2] = debuts[c + 1] if c + 1 < len(debuts) else total
            else:
                segments.append([amb, debuts[c], debuts[c + 1] if c + 1 < len(debuts) else total])
        while len(segments) > 3:  # 3 morceaux au maximum : on fusionne le plus court avec son voisin
            k = min(range(len(segments)), key=lambda i: segments[i][2] - segments[i][1])
            j = k - 1 if k > 0 else k + 1
            a, b = sorted((k, j))
            segments[a:b + 1] = [[segments[a][0] if segments[a][2] - segments[a][1] >= segments[b][2] - segments[b][1]
                                  else segments[b][0], segments[a][1], segments[b][2]]]
        deja = [h.get("musique") for h in self.histo if h.get("musique")]
        pistes, credits = [], []
        for i, (amb, t0, t1) in enumerate(segments):
            piste, credit = musique.choisir(amb, deja, self.dossier, nom=f"musique_{i}", duree_min=90)
            if piste:
                pistes.append((piste, t0, t1))
                credits.append(credit)
                if "«" in credit:
                    deja.append(credit.split("«")[1].split("»")[0].strip())
        return pistes, credits

    def rendu(self, plan: dict, plans: list[dict], callouts: list[dict], v: dict, textes: list[list[str]],
              pistes: list) -> tuple[Path, float, list[dict], Path]:
        total = round(v["duree"] + 0.6, 3)
        debuts_ph = montage_long.phrases_debuts(v["mots"], len(v["phrases"]))
        premiere = [sum(len(x) for x in textes[:c]) for c in range(len(textes))]
        debuts_ch = [0.0] + [debuts_ph[i] for i in premiere[1:]]
        chapitres = [{"numero": c, "titre": plan["chapitres"][c]["titre"], "debut": debuts_ch[c]}
                     for c in range(len(textes))]
        # rappel d'abonnement : sur la phrase qui en parle (sinon fin du chapitre prévu, sinon à 30 %),
        # jamais par-dessus un carton de chapitre
        phrases = v["phrases"]
        abo = plan.get("abonnement_apres_chapitre")
        # audit 30/11 n°3 : l'invitation (« abonne-toi », « abonnez-vous »), pas un simple « 300 abonnés » dans le récit ;
        # cherchée d'abord dans le chapitre prévu pour l'abonnement
        invite = re.compile(r"abonne[-\s]?toi|abonnez|t'abonner|vous abonner|abonnement", re.I)
        zone = range(premiere[abo], premiere[abo] + len(textes[abo])) \
            if isinstance(abo, int) and 0 <= abo < len(textes) else range(len(phrases))
        flash = getattr(self, "flash_phrase", None)
        i_abo = next((i for i, ph in enumerate(phrases) if flash and ph.strip() == flash.strip()), None)
        if i_abo is None:
            i_abo = next((i for i in zone if i < len(phrases) and invite.search(phrases[i])), None)
        if i_abo is None:
            i_abo = next((i for i, ph in enumerate(phrases) if invite.search(ph)), None)
        if i_abo is None and isinstance(abo, int) and 0 <= abo < len(textes):
            i_abo = premiere[abo] + len(textes[abo]) - 1
        t_abo = debuts_ph[i_abo] if i_abo is not None else total * 0.3
        suivants = [c["debut"] for c in chapitres if c["debut"] > t_abo + 0.5]
        fin_abo = min(t_abo + 3.8, (suivants[0] - 0.3) if suivants else total - 0.5)
        if fin_abo - t_abo < 1.8:
            t_abo = max(0.0, fin_abo - 3.0)
        self.t_abonnement = t_abo
        sous_titres = montage_long.segments_sous_titres(v["mots"], total)
        srt = montage_long.ecrire_srt(sous_titres, self.dossier / "sous_titres.srt")
        ass = montage_long.ecrire_ass(chapitres, callouts, (t_abo, fin_abo), total,
                                      sous_titres if self.L.get("sous_titres_incrustes") else None,
                                      self.dossier / "habillage.ass")
        bruitages = [("whoosh", ch["debut"]) for ch in chapitres[1:]] + [("pop", t_abo)]
        bruitages += [("impact", c["debut"]) for c in callouts[:12]]
        bruitages += [(p["sfx"], p["debut"]) for p in plans if p.get("sfx") not in (None, "aucun")]
        bruitages.sort(key=lambda x: x[1])
        espaces, dernier = [], -9.0
        for nom, t in bruitages:  # jamais deux bruitages à moins de 1,2 s
            if t - dernier >= 1.2:
                espaces.append((nom, t))
                dernier = t
        audio = montage_long.mixer_long(v["wav"], pistes, espaces, total, self.L["musique_sous_voix_db"],
                                        self.dossier / "mix.wav")
        # 22/12 : après réparation aussi (retoucher d'une longue) ; default=str : des chemins sont imbriqués
        self._sauve("montage_final", json.loads(json.dumps(plans, ensure_ascii=False, default=str)))
        corps = montage_long.rendre_corps(plans, debuts_ch, total, self.dossier)
        video = montage_long.finaliser(corps, audio, ass, total, self.dossier)
        return video, total, chapitres, srt

    # ------------------------------------------------------------------ 8. contrôle final + miniature + textes
    def controle_final_long(self, video: Path, total: float, titre: str, chapitres: list[dict],
                            plans: list[dict] | None = None) -> dict:
        """11/12 (2e audit) : 9 captures pour ~130 plans laissaient passer le Colisée et une église de Munich pour la
        chapelle Sixtine. Désormais une capture au milieu de chaque plan (au plus 60), numérotées, sur des planches
        de 30 ; `qa["temps"]` donne l'instant de chaque numéro (pour remplacer les captures fautives)."""
        inf = montage_long.infos(video)
        if (inf["largeur"], inf["hauteur"]) != (1920, 1080) or max(abs(inf["duree"] - total),
                                                                    abs(inf["duree_image"] - total)) > 0.5:
            raise RuntimeError(f"vidéo hors format : {inf}")
        temps = montage.temps_plans(plans, total, maxi=60) if plans else montage_long.temps_planche(total)
        planches = [montage.planche_numerotee(video, temps[i:i + 30], self.dossier / f"planche_controle_{i // 30 + 1}.jpg",
                                              colonnes=6, premier=i + 1, taille=(256, 144))
                    for i in range(0, len(temps), 30)]
        try:
            qa = self._ask("controle_final_long", f"Titre : {titre}\nChapitres : "
                           + " | ".join(f"{_mmss(c['debut'])} {c['titre']}" for c in chapitres)
                           + f"\nNombre de captures : {len(temps)} (une par plan, numérotées en jaune de 1 à "
                           f"{len(temps)}, sur {len(planches)} planche(s)). Donne une entrée « par_capture » pour "
                           "CHACUNE.", fichiers=planches, temperature=0.1)
            if qa.get("publier") is None:  # 07/12 : pas d'avis = contrôle non rendu
                qa["ia_impossible"] = True
            qa["publier"] = exigences.avis_publier(qa)
            qa = exigences.durcir_controle(qa, len(temps), max(1, len(temps) // 4))
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001  (audit 30/11 : ne pas perdre une vidéo finie faute de quota)
            log(f"  ! contrôle final IA impossible ({str(e)[:100]}) : vidéo retenue jusqu'au contrôle de Claude")
            qa = {"note": None, "publier": True, "ia_impossible": True,
                  "problemes": ["contrôle IA impossible (quota)"]}
        qa["technique"] = inf
        qa["temps"] = temps
        return qa

    def miniature(self, plan: dict, textes: list[list[str]], plans: list[dict], titre: str) -> Path | None:
        try:
            r = self._ask("miniaturiste", f"Titre : {titre}\nPromesse : {plan.get('promesse')}\nÉpoque/lieu : "
                          f"{plan.get('epoque_lieu')}\nStyle de miniature du modèle « {getattr(self, 'modele', {}).get('id', 'libre')} » : "
                          f"{getattr(self, 'modele', {}).get('miniature', 'libre')}\nRésumé : "
                          + " ".join(textes[0])[:1500] + self._ctx("miniaturiste") + getattr(self, "cadre_txt", ""))
        except Exception as e:  # noqa: BLE001
            log(f"  ! miniaturiste : {str(e)[:100]}")
            r = {}
        concepts = [c for c in r.get("concepts", []) if isinstance(c, dict) and c.get("prompt")][:2]
        voix_off = " ".join(x for t in textes for x in t)
        for c in concepts:  # 25/12 « SANS FOND VERT », 26/12 « INTERDIT PAR LA LOI » : jamais sans preuve
            if faits.promesse_sans_preuve(str(c.get("texte") or ""), voix_off):
                c["texte"], c["mot_couleur"] = "", ""
        faites = []
        # 11/12 (audit) : sujet d'époque ou daté = jamais de fond IA (fausse Sissi) : une archive du sujet
        for i, c in enumerate([] if getattr(self, "historique", False) else concepts):
            try:
                img = cloudflare.generer_image(self.cfg, self.compteur, c["prompt"], self.dossier / f"mini_fond_{i}",
                                               paysage=True, prioritaire=True)
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                log(f"  ! fond de miniature {i} : {str(e)[:100]}")
                continue
            faites.append(montage_long.miniature(img, str(c.get("texte") or ""), str(c.get("mot_couleur") or ""),
                                                 self.dossier / f"miniature_{'AB'[i]}.jpg"))
        if not faites:  # secours : une vraie image DU SUJET (jamais le Gardien, jamais un lac quelconque)
            nom = str(getattr(self, "sujet_courant", {}).get("sujet") or titre)
            reperes = {m for m in re.findall(r"\w{4,}", exigences._plat(nom))}
            fixes = [p for p in plans if p.get("fichier") and not p["est_video"] and p.get("source") != "gardien"
                     and not p.get("mouvement_force") and p.get("media") != "ia"]
            source = next((p for p in fixes if reperes & set(re.findall(r"\w{4,}", exigences._plat(p.get("credit"))))),
                          None)
            if source is None:  # 11/12 : lac Seneca pour Sissi, Gardien pour Michel-Ange → vidéo bloquée
                self.alertes.append("miniature sans image du sujet")
                source = fixes[0] if fixes else None
            image = source["fichier"] if source else montage.vignette(
                Path(plans[len(plans) // 3]["fichier"]), self.dossier / "mini_fond_video.jpg")
            # jamais le titre coupé (« MICHEL-ANGE : LES ») : le texte du concept, sinon le nom du sujet
            mots = (concepts[0].get("texte") if concepts else "") or nom.split(":")[0].strip()[:28]
            faites = [montage_long.miniature(Path(image), mots, "", self.dossier / "miniature.jpg")]
        if len(faites) == 1:
            try:  # 11/12 : une miniature unique est contrôlée aussi
                qa = self._ask("controle_miniature", f"Titre : {titre}\nUNE seule miniature (A). Le sujet du titre "
                               "est-il visible et reconnaissable ? Sinon, décris le problème dans « probleme ».",
                               fichiers=[faites[0]])
                if _probleme(qa):
                    log(f"  ! miniature : {str(qa.get('probleme'))[:120]}")
                    self.alertes.append(f"miniature refusée : {str(qa.get('probleme'))[:80]}")
            except CleRefusee:
                raise
            except Exception as e:  # noqa: BLE001
                self.alertes.append("contrôle de la miniature impossible")
                log(f"  ! contrôle miniature impossible : {str(e)[:100]}")
            return faites[0]
        from PIL import Image

        duo = Image.new("RGB", (2 * 1280 + 40, 720), (255, 255, 255))
        duo.paste(Image.open(faites[0]), (0, 0))
        duo.paste(Image.open(faites[1]), (1320, 0))
        duo = duo.resize((1300, 360))
        duo.save(self.dossier / "miniatures_AB.jpg", quality=85)
        try:
            qa = self._ask("controle_miniature", f"Titre : {titre}", fichiers=[self.dossier / "miniatures_AB.jpg"])
            choix = 1 if str(qa.get("choix", "A")).strip().upper().startswith("B") else 0
            # 07/12 : défaut signalé → pas de miniature de rechange pour le Relanceur
            self.miniature_b = None if _probleme(qa) else faites[1 - choix]
            if _probleme(qa):  # 2e audit 11/12 : un défaut signalé bloque aussi quand il y avait deux propositions
                self.alertes.append(f"miniature refusée : {str(qa.get('probleme'))[:80]}")
            log(f"  miniature {'AB'[choix]} retenue ({qa.get('note')}/10)")
        except CleRefusee:
            raise
        except Exception:  # noqa: BLE001
            choix = 0
            self.alertes.append("contrôle de la miniature impossible")
        return faites[choix]

    def textes_long(self, sujet: dict, plan: dict, textes: list[list[str]], analyse: dict, chapitres: list[dict],
                    plans: list[dict], credits_musique: list[str]) -> dict:
        try:
            t = self._cm_long(sujet, plan, textes, analyse, chapitres)
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001  (audit 30/11 : titre de secours plutôt que vidéo perdue)
            log(f"  ! community manager impossible ({str(e)[:100]}) : titre provisoire et description minimale")
            t = {}
        ecrit = sujet.get("script_claude") or {}  # 22/12 : titre et description fixés par Claude, comme pour un Short
        if str(ecrit.get("titre_youtube") or "").strip():
            t["titre"] = str(ecrit["titre_youtube"]).strip()
        if str(ecrit.get("description_youtube") or "").strip():
            t["description"] = str(ecrit["description_youtube"]).strip()
        titre = re.sub(r"#\w+", "", (t.get("titre") or sujet.get("titre_provisoire") or plan.get("titre_travail", ""))
                       ).strip()[:100]
        titre = casse_titre(titre, [plan.get("titre_travail") or "", str(sujet.get("sujet") or ""),
                                    " ".join(c["titre"] for c in chapitres)] + [" ".join(x) for x in textes])
        dites, nom = [x for t_ in textes for x in t_], str(sujet.get("sujet") or "")
        if faits.chiffre_du_titre_absent(titre, dites, nom):  # 01/01 (d33) : un chiffre du titre est dit par la voix
            secours = [str(sujet.get("titre_provisoire") or ""), str(plan.get("titre_travail") or ""), nom]
            titre = next((s for s in secours if s and not faits.chiffre_du_titre_absent(s, dites, nom)), nom)[:100]
            log(f"  titre avec un chiffre jamais dit → « {titre} »")
        return self._textes_suite(t, titre, sujet, chapitres, plans, credits_musique)

    def _cm_long(self, sujet: dict, plan: dict, textes: list[list[str]], analyse: dict, chapitres: list[dict]) -> dict:
        demande = (f"Format : {sujet['format']}\nSujet : {sujet.get('sujet')}\n"
                         f"Promesse : {plan.get('promesse')}\nTitre provisoire : {sujet.get('titre_provisoire')}\n"
                         f"Mots-clés recherchés : {plan.get('mots_cles_seo', [])}\nChapitres : "
                         + " | ".join(c["titre"] for c in chapitres)
                         + "\nDébut du texte : " + " ".join(textes[0])[:1200]
                         + self._ctx("community_manager")
                         + exigences.consigne_variete(self.histo, "longue"))
        return self._titre_varie("community_manager_long", demande, self._ask("community_manager_long", demande),
                                 "longue")

    def _textes_suite(self, t: dict, titre: str, sujet: dict, chapitres: list[dict], plans: list[dict],
                      credits_musique: list[str]) -> dict:
        # chapitres YouTube : 00:00 en premier, au moins 10 s chacun
        lignes, dernier = [], -99.0
        for c in chapitres:
            if c["debut"] - dernier >= 10 or not lignes:
                lignes.append(f"{_mmss(0 if not lignes else c['debut'])} {c['titre']}")
                dernier = 0 if len(lignes) == 1 else c["debut"]
        credits_images = []
        for p in plans:
            if p.get("credit") and p["credit"] not in credits_images:
                credits_images.append(p["credit"])
        # audit n°4 : YouTube limite la description à 5 000 OCTETS (accents et emoji comptent double ou plus).
        # Mentions obligatoires (IA, musique) AVANT les archives ; les crédits d'archives qui ne tiennent pas vont
        # dans le commentaire épinglé (l'attribution reste publiée).
        banque = any(str(p.get("media") or "").startswith(("pexels", "pixabay")) for p in plans)
        sources = (["Voix off et certaines illustrations générées par IA. Le Gardien des Faits Cachés est un "
                    "personnage fictif."] + (["Vidéos : Pexels et Pixabay (licences libres)"] if banque else [])
                   + list(credits_musique))
        wiki = getattr(self, "sources_wiki", [])
        if wiki:
            sources.insert(0, "Pour aller plus loin :\n" + "\n".join(
                f"- Wikipédia — {w} : https://fr.wikipedia.org/wiki/{w.replace(' ', '_')}" for w in wiki[:4]))
        nom_serie = serie(self.cfg, sujet.get("format", ""), True)
        entete = f"📁 {nom_serie} — un dossier du Gardien des Faits Cachés\n\n" if nom_serie else ""
        corps = str(t.get("description") or "").strip()
        while len(corps.encode()) > 1800:  # texte du community manager : jamais au détriment des mentions
            corps = corps[: int(len(corps) * 0.9)].rsplit(" ", 1)[0] + "…"
        from .agents_plus import hashtag_longue

        tag = hashtag_longue(sujet.get("sujet"))  # 07/12 : c'est lui que les commentaires des Shorts font cliquer
        description = (entete + corps + (f"\n\n{tag}" if tag else "") + "\n\n⏱ Chapitres\n" + "\n".join(lignes)
                       + "\n\nSources et crédits\n" + "\n".join(sources))
        self.credits_reste = []
        if credits_images:
            description += "\nArchives (Wikimedia Commons) :"
            for c in credits_images:
                ligne = f"\n- {c[:200]}"
                if len((description + ligne).encode()) <= 3300:  # marge : aiguilleur (≈ 250) + précision monétisation (≤ 600 car.) + mention IA
                    description += ligne
                else:
                    self.credits_reste.append(c)
            if self.credits_reste:
                description += "\n- (suite des crédits d'archives dans le commentaire épinglé)"
        tags, longueur = [], 0
        for x in (t.get("tags") if isinstance(t.get("tags"), list) else []):
            x = str(x).strip()[:30]
            if x and longueur + len(x) + 3 < 480:
                tags.append(x)
                longueur += len(x) + 3
        commentaire = str(t.get("commentaire") or "")
        if self.credits_reste:
            commentaire = (commentaire + "\n\nCrédits d'archives (Wikimedia Commons) :\n"
                           + "\n".join(f"- {c[:200]}" for c in self.credits_reste))[:9000]
        return {"titre": titre, "description": description, "tags": tags, "commentaire": commentaire,
                "categorie": self.L["categorie_youtube"]}

    def texte_long(self, sujet: dict, analyse: dict, entree: dict) -> tuple[dict, list[list[str]]]:
        """Plan et texte vérifié ; repris tels quels d'un essai interrompu après la vérification (14/12, reprise.py)."""
        self.sujet_courant = sujet
        deja = None if self.essai else reprise.contenu("longue", sujet.get("sujet"))
        if deja:
            e = deja["etat"]
            self.structure_choisie, self.cadre_txt, self.flash_phrase = e["structure"], e["cadre"], e["flash"]
            self.apparitions = {int(k): x for k, x in e["apparitions"].items()}
            self.poses_gardien = {int(k): x for k, x in e["poses"].items()}
            self.faits = e["faits"]
            self._sources_longue(sujet)  # sources gratuites (Wikipédia), utiles à la description
            entree["structure"] = self.structure_choisie["id"]
            self._sauve("plan", deja["plan"])
            self._sauve("script", {"chapitres": [{"titre": c.get("titre"), "phrases": t}
                                                 for c, t in zip(deja["plan"].get("chapitres") or [], deja["textes"])]})
            return deja["plan"], deja["textes"]
        ecrit = sujet.get("script_claude")  # 22/12 : même plan B que le Short (texte écrit et vérifié par Claude)
        if ecrit:
            log("  texte fourni par Claude : ni architecte, ni rédacteur, ni vérificateur")
            plan, textes = self.texte_claude(sujet, ecrit)
            entree["structure"] = self.structure_choisie["id"]
            return plan, textes
        with self.etape("3/12 Architecte + rédacteur"):
            plan = self.plan(sujet, analyse)
            entree["structure"] = self.structure_choisie["id"]
            self._sauve("plan", plan)
            textes = self.rediger(plan)
        with self.etape("4/12 Vérificateur"):
            textes = self.verifier_tout(sujet, textes)
            faits.titres_prudents(plan["chapitres"], self._sources_longue(sujet).get("complet") or "")
            textes = self.inserer_flash(textes)
            self._sauve("script", {"chapitres": [{"titre": c["titre"], "phrases": t}
                                                 for c, t in zip(plan["chapitres"], textes)]})
        if not self.essai:
            reprise.garder("longue", sujet, {"plan": plan, "textes": textes, "etat": {
                "structure": self.structure_choisie, "cadre": getattr(self, "cadre_txt", ""),
                "flash": getattr(self, "flash_phrase", None), "apparitions": getattr(self, "apparitions", {}),
                "poses": getattr(self, "poses_gardien", {}), "faits": self.faits}})
        return plan, textes

    def texte_claude(self, sujet: dict, ecrit: dict) -> tuple[dict, list[list[str]]]:
        """Plan B : plan et phrases viennent de `script_claude` ; le code place le Gardien et le flash comme d'habitude."""
        plan = {k: v for k, v in ecrit.items() if k != "textes"}
        plan["chapitres"] = [dict(c) for c in ecrit["chapitres"]]
        textes = [list(ch) for ch in ecrit["textes"]]
        if len(plan["chapitres"]) != len(textes) or len(textes) < 3 or any(len(ch) < 3 for ch in textes):
            raise RuntimeError("script_claude de longue incomplet : un texte d'au moins 3 phrases par chapitre")
        self.structure_choisie = self.structure()
        self.cadre_txt, self.faits = securite.texte_cadre(sujet), {}
        abo = max(1, round(len(textes) * 0.35))
        plan["abonnement_apres_chapitre"] = abo
        self.apparitions = self.apparitions_gardien(len(textes), abo, True)
        self.poses_gardien = {i: self.poses_valides(m, None) for i, m in self.apparitions.items()}
        self._sources_longue(sujet)  # sources gratuites (Wikipédia), utiles à la description
        textes = self.inserer_flash(textes)
        self._sauve("plan", plan)
        self._sauve("script", {"chapitres": [{"titre": c["titre"], "phrases": t}
                                             for c, t in zip(plan["chapitres"], textes)]})
        return plan, textes

    # ------------------------------------------------------------------ lancement
    def lancer(self) -> dict:
        t0 = time.time()
        entree: dict = {"type": "essai_longue" if self.essai else "longue", "date": dt.datetime.now(PARIS).date().isoformat(),
                        "heure": dt.datetime.now(PARIS).strftime("%H:%M"), "statut": "echec", "jour_utc": self.jour_utc}
        try:
            self.taches_en_attente()
            if self.creneau() is None:
                log("Pas de vidéo longue à fabriquer maintenant (prête, en avance, ou pas de rab).")
                sauver_historique(self.histo)
                return {"statut": "rien_a_faire"}
            entree["pour"] = self.jour_cible.isoformat()
            with self.etape("1/12 Chiffres et format"):
                analyse = self.choisir_format()
                self._sauve("analyse", analyse)
                log(f"  → format conseillé : {analyse['format_conseille']} — {analyse.get('resume', '')}")
            with self.etape("2/12 Veilleur + programmateur"):
                sujet = self.choisir_sujet(analyse)
                self._sauve("sujet", sujet)
                entree.update(format=sujet["format"], theme=sujet.get("theme"), sujet=sujet.get("sujet"),
                              signal=sujet.get("signal"), serie=serie(self.cfg, sujet["format"], True) or None,
                              modele=sujet.get("modele"))
                if sujet.get("wiki"):  # anti-doublon : article Wikipédia du sujet
                    entree["wiki"] = sujet["wiki"]
            try:
                plan, textes = self.texte_long(sujet, analyse, entree)
            except RuntimeError as e:
                if rattrapage.cause_quota(e):  # 15/12 : plus de quota = la longue attend Claude, elle n'est pas jetée
                    rattrapage.demander("longue", sujet, str(e))
                raise
            with self.etape("5/12 Voix off"):
                v = self.voix_longue(sujet, textes)
                self._sauve("mots", v["mots"])
                entree.update(voix=v["moteur"], note_voix=v["qa"].get("note"))
            with self.etape("6/12 Documentaliste + contrôle médias"):
                plans = self.visuels(sujet, plan, textes, v)
            with self.etape("7/12 Monteur"):
                callouts = self.monteur_long(plan, plans, v["phrases"])
            with self.etape("8/12 Musique + rendu"):
                total0 = v["duree"] + 0.6
                debuts_ph = montage_long.phrases_debuts(v["mots"], len(v["phrases"]))
                premiere = [sum(len(x) for x in textes[:c]) for c in range(len(textes))]
                pistes, credits = self.musiques(plan, [0.0] + [debuts_ph[i] for i in premiere[1:]], total0)
                entree["musique"] = ", ".join(c.split("«")[1].split("»")[0].strip() for c in credits if "«" in c) or None
                video, total, chapitres, srt = self.rendu(plan, plans, callouts, v, textes, pistes)
                entree.update(flash_abonnement_s=round(self.t_abonnement, 1) if getattr(self, "flash_phrase", None) else None,
                              duree=total, plans=len(plans), chapitres=len(chapitres),
                              chapitres_debuts=[{"t": round(c["debut"]), "titre": c["titre"]} for c in chapitres],
                              vraies_videos=sum(1 for p in plans if p["est_video"]))
            with self.etape("9/12 Contrôle final"):
                titre_prov = sujet.get("titre_provisoire") or plan.get("titre_travail", "")
                qa = reparation.nettoyer(self.controle_final_long(video, total, titre_prov, chapitres, plans))
                log(f"  contrôle final : {qa.get('note')}/10 {qa.get('problemes') or ''}")
                if reparation.a_retoucher(qa) and reparation.reparer_long(
                        plans, qa.get("temps") or montage_long.temps_planche(total), qa):
                    log("  🔧 image refusée remplacée : nouveau montage et nouveau contrôle")
                    video, total, chapitres, srt = self.rendu(plan, plans, callouts, v, textes, pistes)
                    qa = {**reparation.nettoyer(self.controle_final_long(video, total, titre_prov, chapitres, plans)),
                          "repare": True}
                    log(f"  contrôle final après réparation : {qa.get('note')}/10 {qa.get('problemes') or ''}")
                self._sauve("controle_final", qa)
            with self.etape("10/12 Community manager"):
                meta = self.textes_long(sujet, plan, textes, analyse, chapitres, plans, credits)
                from .agents_plus import controle_monetisation, liens_longue

                liens = liens_longue(self.cfg, self.histo, entree.get("serie", ""))  # aiguilleur (30/11)
                if liens:
                    meta["description"] = meta["description"].replace(
                        "\n\n⏱ Chapitres", "\n\n" + liens + "\n\n⏱ Chapitres", 1)[:4900]
                monet = controle_monetisation(self, sujet, plan, textes, meta, plans)
                entree["monetisation"] = {k: monet.get(k) for k in ("note", "constats") if k in monet}
                self._sauve("textes", meta)
                entree["titre"] = meta["titre"]
            with self.etape("11/12 Miniature"):
                mini = self.miniature(plan, textes, plans, meta["titre"])
            with self.etape("12/12 Publication YouTube"):
                final = self.dossier / f"{entree['date']}_longue_{entree['format']}.mp4"
                shutil.move(video, final)
                entree["fiche"] = {"promesse": plan.get("promesse"),
                                   "chapitres": [c["titre"] for c in plan["chapitres"]],
                                   "extraits": [" ".join(t[:2]) for t in textes],
                                   # Shorts satellites (30/11) : le texte de chaque chapitre (résumé, complément)
                                   "points": [(lambda x: x if len(x) <= 700 else x[:350] + " … " + x[-340:])(" ".join(t))
                                              for t in textes]}
                # 11/12 (directive 18) : contrôle en panne ou imparfait = BLOQUÉE avant l'envoi (plus de « motif »)
                bloque = exigences.motifs_bloquants(self.cfg, qa, monet, self.faits, longue=True,
                                                    phrases=[p for ch in textes for p in ch], alertes=self.alertes)
                a_corriger = []
                refus = bool(bloque) or not qa.get("publier", True)
                if refus and exigences.confier_a_claude(self.cfg, self.yt):  # 22/12 (d33) : comme un Short, Claude corrige
                    quoi = "; ".join(bloque + [str(x) for x in qa.get("problemes") or []]) or "avis défavorable"
                    prefixe = "miniature à remplacer" if exigences.miniature_seule(bloque) else "à corriger"
                    a_corriger, bloque = [f"{prefixe} par Claude : {quoi}"[:300]], []
                if (bloque or (not qa.get("publier", True) and not a_corriger)) and not self.essai:
                    entree["statut"] = "bloquee"
                    entree["raison"] = "; ".join(bloque + [str(x) for x in qa.get("problemes") or []])[:300]
                    log(f"  ✋ vidéo bloquée avant l'envoi, non publiée : {entree['raison']}")
                elif monet.get("bloquer") and not self.essai:
                    entree["statut"] = "bloquee"
                    entree["raison"] = "contrôle monétisation : " + "; ".join(
                        str(x.get("detail", "")) for x in monet.get("risques", [])[:3])[:280]
                    log("  ✋ vidéo bloquée par le contrôle monétisation, non publiée")
                elif self.essai:
                    entree["statut"] = "essai"
                    log("  🧪 crash test : vidéo fabriquée, non publiée")
                elif not self.cfg["publication"]["publier"] or not self.yt:
                    entree["statut"] = "fabriquee"
                else:
                    quand = self.horaire(0)
                    # 06/12 (Anthony) : sujet sensible = contrôle de Claude OBLIGATOIRE avant toute mise en ligne
                    # 07/12 : et un contrôle qui n'a pas tourné n'est pas un feu vert
                    motifs = sensibles.detecter(self.cfg, sujet, entree.get("sujet"), meta, plan, textes) + (
                        exigences.motifs_retenue(self.cfg, entree["pour"], qa, monet, self.faits, longue=True,
                                         phrases=[p for ch in textes for p in ch]))
                    motifs += a_corriger + exigences.motifs_lite(self.gemini)
                    if self.gemini.depannage:
                        motifs.append("plan B (modèles légers) : relecture de Claude obligatoire")
                    if sujet.get("script_claude"):
                        motifs.append("texte fourni par Claude : relecture")
                    if getattr(self, "ia_sur_fait_reel", False):
                        motifs.append(securite.MOTIF_IA_FAIT_REEL)
                    garde = bool(motifs)
                    vid = self.yt.televerser(final, meta, None if garde else quand, garder_prive=garde)
                    reprise.oublier(self.type_video)
                    rattrapage.effacer(self.type_video)
                    if self.yt.verrou:
                        entree["verrouillee"] = True
                        notifier(f"⚠️ YouTube a gardé en privé : {meta['titre']}. Audit de l'API à demander "
                                 "(voir INSTALL_CLAUDE.md, étape « audit »).")
                    entree.update(video_id=vid, url=f"https://youtu.be/{vid}",
                                  publication=quand or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                  statut="fabriquee" if garde else ("programmee" if quand else "publiee"))
                    from .agents_plus import hashtag_longue

                    tag = hashtag_longue(entree.get("sujet"))
                    if tag and tag in meta.get("description", ""):
                        entree["hashtag"] = tag
                    if not garde:
                        self.dossier_avance(entree, meta=meta, video=final, miniature=mini,
                                            voix_off={"promesse": plan.get("promesse"),
                                                      "chapitres": [{"titre": c.get("titre"), "texte": " ".join(t)}
                                                                    for c, t in zip(plan.get("chapitres") or [], textes)]})
                    if garde:
                        if quand:
                            entree["heure_prevue"] = quand
                        sensibles.mettre_en_attente(
                            self.cfg, entree, motifs, meta=meta, video=final, miniature=mini,
                            voix_off={"promesse": plan.get("promesse"),
                                      "chapitres": [{"titre": c.get("titre"), "texte": " ".join(t)}
                                                    for c, t in zip(plan.get("chapitres") or [], textes)]})
                        notifier(sensibles.message_attente(meta.get("titre", ""), motifs, entree.get("url")))
                    if mini:
                        entree["miniature"] = self.yt.miniature(vid, mini)
                    if getattr(self, "miniature_b", None) and vid != "TEST_VIDEO_ID":
                        (DATA / "miniatures").mkdir(parents=True, exist_ok=True)
                        shutil.copy(self.miniature_b, DATA / "miniatures" / f"{vid}_B.jpg")
                        entree["miniature_b"] = f"data/miniatures/{vid}_B.jpg"
                    if entree.get("serie"):
                        self.yt.ajouter_a_serie(vid, f"{entree['serie']} | Faits Cachés",
                                                f"Les dossiers « {entree['serie']} » du Gardien des Faits Cachés.")
                    entree["sous_titres"] = self.yt.sous_titres(vid, srt)
                    if garde or quand or not self.yt.commenter(vid, meta.get("commentaire")):
                        entree["commentaire_en_attente"] = meta.get("commentaire")
                    if mock_mode():
                        entree["statut"] = "test"
            entree["temps_s"] = round(time.time() - t0)
            notifier(f"{'🧪 Crash test vidéo longue' if self.essai else '🎬 Vidéo longue'} : {entree.get('titre')}\n"
                     f"{entree['statut']} {entree.get('url', '')}\n"
                     + ("" if self.essai else self.resume_calendrier(entree) + "\n") +
                     f"{total / 60:.1f} min, fabriquée en {entree['temps_s'] // 60} min — {self.compteur.resume()}")
            return entree
        except Exception as e:
            entree["raison"] = f"{type(e).__name__}: {str(e)[:300]}"
            notifier(f"⚠️ {'Crash test vidéo longue' if self.essai else 'Vidéo longue non publiée'} : {entree['raison']}")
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
