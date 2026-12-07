"""YouTube Data API v3 + Analytics (gratuites) : envoi des vidéos, miniature, sous-titres, premier commentaire,
statistiques et rétention, tendances France."""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import requests

from .config import CleRefusee, log, mock_mode, retry, secret

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"


def propre(texte) -> str:
    """YouTube refuse « < » et « > » dans titres, descriptions et tags (HTTP 400) : remplacés (audit n°7)."""
    return str(texte or "").replace("<", "‹").replace(">", "›")


def octets(texte: str, maxi: int = 4900) -> str:
    """Description coupée à `maxi` OCTETS (limite YouTube : 5 000 octets, pas caractères), sur une fin de ligne."""
    texte = texte or ""
    if len(texte.encode()) <= maxi:
        return texte
    coupe = texte.encode()[:maxi].decode("utf-8", "ignore")
    return coupe.rsplit("\n", 1)[0] if "\n" in coupe else coupe


class YouTube:
    def __init__(self):
        self.jeton = None
        self.verrou = False
        self.expire_dans = None  # secondes restantes si Google limite l'autorisation dans le temps
        self.t_jeton = 0.0
        if not mock_mode():
            self.jeton = self._jeton()

    @staticmethod
    def _alerter(texte: str) -> None:
        log(texte)
        try:
            from .orchestre import notifier  # import tardif (orchestre importe ce module)

            notifier(texte)
        except Exception:  # noqa: BLE001
            pass

    def _jeton(self) -> str:
        r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
            "client_id": secret("YT_CLIENT_ID"), "client_secret": secret("YT_CLIENT_SECRET"),
            "refresh_token": secret("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"})
        if r.status_code != 200:
            if "invalid_grant" in r.text:
                self._alerter("⛔ Faits Cachés : l'autorisation YouTube a expiré ou a été retirée. Plus aucune vidéo "
                              "ne peut partir. À refaire : INSTALL_CLAUDE.md, étapes OAuth (Publish app → In "
                              "production, puis nouveau jeton YT_REFRESH_TOKEN). Demande-le à Claude.")
            raise CleRefusee(f"YouTube refuse l'autorisation (HTTP {r.status_code}) : {r.text[:200]}")
        rep = r.json()
        deja_alerte = bool(self.expire_dans)
        self.t_jeton = time.time()
        self.expire_dans = rep.get("refresh_token_expires_in")
        if self.expire_dans and not deja_alerte:
            jours = int(self.expire_dans) / 86400
            self._alerter(f"⚠️ Faits Cachés : l'autorisation YouTube expire dans {jours:.1f} jours (application "
                          "Google en mode « Testing »). Passer l'appli en « In production » puis refaire le jeton "
                          "YT_REFRESH_TOKEN, sinon les vidéos s'arrêtent. Demande-le à Claude.")
        return rep["access_token"]

    def _h(self) -> dict:
        # audit n°8 : le jeton d'accès Google ne dure qu'1 h ; une vidéo longue peut prendre plus → renouvelé à 45 min
        if self.jeton and not mock_mode() and time.time() - self.t_jeton > 45 * 60:
            log("  jeton YouTube renouvelé (plus de 45 min)")
            self.jeton = self._jeton()
        return {"Authorization": f"Bearer {self.jeton}"}

    def _get(self, path: str, **params) -> dict:
        r = requests.get(f"{API}/{path}", headers=self._h(), params=params, timeout=30)
        if r.status_code in (401, 403):
            raise CleRefusee(f"YouTube {path} HTTP {r.status_code} : {r.text[:200]}")
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------------ lecture
    def chaine(self) -> dict:
        if mock_mode():
            return {"id": "UC_test", "titre": "Chaîne de test"}
        it = self._get("channels", part="snippet,statistics", mine="true")["items"][0]
        return {"id": it["id"], "titre": it["snippet"]["title"],
                "abonnes": it["statistics"].get("subscriberCount"), "vues": it["statistics"].get("viewCount")}

    def tendances_fr(self) -> list[str]:
        if mock_mode():
            return []
        items = self._get("videos", part="snippet,statistics", chart="mostPopular", regionCode="FR",
                          maxResults=30)["items"]
        return [f"{v['snippet']['title']} ({int(v['statistics'].get('viewCount', 0)):,} vues)".replace(",", " ")
                for v in items]

    def stats(self, ids: list[str]) -> dict[str, dict]:
        if mock_mode() or not ids:
            return {}
        out = {}
        for k in range(0, len(ids), 50):
            for v in self._get("videos", part="statistics,status", id=",".join(ids[k:k + 50]))["items"]:
                s = v["statistics"]
                out[v["id"]] = {"vues": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                                "commentaires": int(s.get("commentCount", 0)),
                                "visibilite": v["status"].get("privacyStatus"),
                                # réglages vus par YouTube (02/12) : de quoi vérifier « YouTube nous bride-t-il ? »
                                "synthetique": v["status"].get("containsSyntheticMedia"),
                                "pour_enfants": v["status"].get("madeForKids"),
                                "envoi": v["status"].get("uploadStatus"), "rejet": v["status"].get("rejectionReason")}
        return out

    # ------------------------------------------------------------------ publication
    def televerser(self, mp4: Path, meta: dict, publier_a: str | None, garder_prive: bool = False) -> str:
        """garder_prive (06/12) : sujet sensible → vidéo PRIVÉE sans date de sortie, jusqu'au feu vert de Claude
        (pipeline/sensibles.py, outil controle-claude)."""
        if mock_mode():
            log(f"  [test] envoi YouTube simulé : « {meta['titre']} » "
                f"({'privé, en attente de Claude' if garder_prive else publier_a or 'immédiat'})")
            return "TEST_VIDEO_ID"
        status = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
                  "embeddable": True, "license": "youtube"}
        if garder_prive:
            status["privacyStatus"] = "private"  # pas de publishAt : elle ne sortira jamais seule
        elif publier_a:
            status.update(privacyStatus="private", publishAt=publier_a)
        else:
            status["privacyStatus"] = "public"
        corps = {"snippet": {"title": propre(meta["titre"])[:100], "description": octets(propre(meta["description"])),
                             "tags": [propre(x) for x in meta.get("tags", [])[:15]], "categoryId": meta.get("categorie", "27"),
                             "defaultLanguage": "fr", "defaultAudioLanguage": "fr"},
                 "status": status}

        taille = mp4.stat().st_size

        def initier():
            r = requests.post(UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"},
                              headers={**self._h(), "Content-Type": "application/json; charset=UTF-8",
                                       "X-Upload-Content-Type": "video/mp4",
                                       "X-Upload-Content-Length": str(taille)},
                              data=json.dumps(corps), timeout=60)
            if r.status_code in (401, 403):
                raise CleRefusee(f"YouTube refuse l'envoi (HTTP {r.status_code}) : {r.text[:300]}")
            r.raise_for_status()
            return r.headers["Location"]

        # L'initiation peut être relancée sans risque ; l'envoi du fichier NON (une réponse perdue après réception
        # créerait un doublon). En cas de coupure, on demande à YouTube où en est l'envoi et on reprend la session.
        session = retry(initier, tries=3, base=10, what="ouverture envoi YouTube")
        res = None
        debut = 0
        for essai in range(4):
            try:
                with open(mp4, "rb") as f:
                    f.seek(debut)
                    entetes = {"Content-Type": "video/mp4"}
                    if debut:
                        entetes["Content-Range"] = f"bytes {debut}-{taille - 1}/{taille}"
                    up = requests.put(session, data=f, timeout=(30, 1800), headers=entetes)
                if up.status_code in (200, 201):
                    res = up.json()
                    break
                if up.status_code < 500 and up.status_code != 308:
                    up.raise_for_status()
            except requests.RequestException as e:
                if isinstance(e, requests.HTTPError) and e.response is not None and e.response.status_code < 500:
                    raise
                log(f"  ! envoi YouTube coupé ({str(e)[:80]}) : on demande où il en est")
            time.sleep(10 * (essai + 1))
            try:
                etat = requests.put(session, headers={"Content-Range": f"bytes */{taille}"}, timeout=60)
            except requests.RequestException as e:
                log(f"  ! état de l'envoi illisible ({str(e)[:80]})")
                continue
            if etat.status_code in (200, 201):
                res = etat.json()
                break
            if etat.status_code == 308:
                rng = etat.headers.get("Range", "")
                debut = int(rng.split("-")[-1]) + 1 if rng else 0
                continue
            etat.raise_for_status()
        if res is None:
            raise RuntimeError("envoi YouTube inachevé après 4 reprises")
        vid = res["id"]
        st = res.get("status", {})
        if garder_prive:  # attendu : privée et SANS date de sortie
            self.verrou = bool(st.get("privacyStatus") != "private" or st.get("publishAt"))
        else:
            self.verrou = bool((publier_a and not st.get("publishAt")) or (not publier_a and st.get("privacyStatus") != "public"))
        if self.verrou:
            log(f"  ⚠️ YouTube a gardé la vidéo en privé ({st}) : envoi par programme non autorisé (audit requis)")
        log(f"  ✓ YouTube : https://youtu.be/{vid}")
        return vid

    def essai_envoi(self, dossier: Path) -> str:
        """Diagnostic : envoie une vidéo noire de 2 s en non répertorié, lit le statut obtenu, puis la supprime."""
        import subprocess

        mp4 = dossier / "essai_envoi.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x180:d=2",
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2", "-c:v", "libx264", "-c:a", "aac",
                        "-shortest", str(mp4)], check=True)
        corps = {"snippet": {"title": "Essai technique (supprimé automatiquement)", "categoryId": "27"},
                 "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False}}
        r = requests.post(UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"}, timeout=60,
                          headers={**self._h(), "Content-Type": "application/json; charset=UTF-8",
                                   "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(mp4.stat().st_size)},
                          data=json.dumps(corps))
        if r.status_code >= 300:
            raise CleRefusee(f"envoi refusé (HTTP {r.status_code}) : {r.text[:250]}")
        up = requests.put(r.headers["Location"], data=mp4.read_bytes(), headers={"Content-Type": "video/mp4"}, timeout=120)
        up.raise_for_status()
        vid = up.json()["id"]
        import time

        time.sleep(8)
        try:
            vis = self._get("videos", part="status", id=vid)["items"][0]["status"].get("privacyStatus")
        finally:
            requests.delete(f"{API}/videos", params={"id": vid}, headers=self._h(), timeout=30)
        if vis != "unlisted":
            raise RuntimeError(f"YouTube a forcé la vidéo d'essai en « {vis} » : demander l'audit de l'API (voir INSTALL)")
        return "envoi autorisé (vidéo d'essai non répertoriée, supprimée aussitôt)"

    def _commenter_brut(self, video_id: str, texte: str) -> bool:
        if mock_mode() or not texte:
            return True  # rien à poster : ne pas garder en attente
        r = requests.post(f"{API}/commentThreads", params={"part": "snippet"}, headers=self._h(), timeout=30,
                          json={"snippet": {"videoId": video_id,
                                            "topLevelComment": {"snippet": {"textOriginal": texte[:9500]}}}})
        if r.status_code >= 300:
            log(f"  ! premier commentaire non posté ({r.status_code}) : {r.text[:150]}")
        return r.status_code < 300

    # ------------------------------------------------------------------ commentaires des spectateurs
    @staticmethod
    def _com(c: dict, video_id: str = "") -> dict:
        s = c["snippet"]
        return {"id": c["id"], "video_id": s.get("videoId") or video_id, "auteur": s.get("authorDisplayName", ""),
                "auteur_id": (s.get("authorChannelId") or {}).get("value", ""),
                "texte": s.get("textOriginal") or s.get("textDisplay", ""), "date": s.get("publishedAt", ""),
                "likes": s.get("likeCount", 0)}

    def fils_commentaires(self, chaine_id: str, n: int = 50) -> list[dict]:
        """Derniers fils de commentaires de toute la chaîne (1 unité de quota par page) :
        [{id, video_id, auteur, auteur_id, texte, date, likes, reponses: [mêmes champs]}]."""
        if mock_mode():
            from .mock import faux_commentaires

            return faux_commentaires(chaine_id)
        fils, jeton = [], None
        while len(fils) < n:
            p = {"part": "snippet,replies", "allThreadsRelatedToChannelId": chaine_id, "order": "time",
                 "textFormat": "plainText", "maxResults": min(100, n - len(fils))}
            if jeton:
                p["pageToken"] = jeton
            rep = self._get("commentThreads", **p)
            for t in rep.get("items", []):
                vid = t["snippet"].get("videoId", "")
                f = self._com(t["snippet"]["topLevelComment"], vid)
                f["nb_reponses"] = t["snippet"].get("totalReplyCount", 0)
                f["reponses"] = [self._com(c, vid) for c in (t.get("replies") or {}).get("comments", [])]
                fils.append(f)
            jeton = rep.get("nextPageToken")
            if not jeton:
                break
        return fils

    def reponses(self, parent_id: str, video_id: str = "") -> list[dict]:
        """Toutes les réponses d'un fil (commentThreads n'en renvoie que 5)."""
        if mock_mode():
            return []
        rep = self._get("comments", part="snippet", parentId=parent_id, maxResults=100, textFormat="plainText")
        return [self._com(c, video_id) for c in rep.get("items", [])]

    def fils_video(self, video_id: str) -> list[dict]:
        """Commentaires principaux d'une vidéo (1 unité de quota par page)."""
        if mock_mode():
            return []
        fils, p = [], {"part": "snippet", "videoId": video_id, "textFormat": "plainText", "maxResults": 100}
        while True:
            rep = self._get("commentThreads", **p)
            fils += [self._com(t["snippet"]["topLevelComment"], video_id) for t in rep.get("items", [])]
            if not rep.get("nextPageToken"):
                return fils
            p["pageToken"] = rep["nextPageToken"]

    def modifier_commentaire(self, comment_id: str, texte: str) -> bool:
        """Réécrit un de NOS commentaires (50 unités de quota)."""
        if mock_mode():
            return True
        r = requests.put(f"{API}/comments", params={"part": "snippet"}, headers=self._h(), timeout=30,
                         json={"id": comment_id, "snippet": {"textOriginal": texte[:9500]}})
        if r.status_code >= 300:
            log(f"  ! commentaire non modifié ({r.status_code}) : {r.text[:150]}")
        else:  # rendu HTML renvoyé par YouTube : une mention reconnue y apparaît comme un lien <a>
            self.dernier_rendu = (r.json().get("snippet") or {}).get("textDisplay", "")
        return r.status_code < 300

    def repondre(self, parent_id: str, texte: str) -> str | None:
        """Répond dans un fil (50 unités de quota). parent_id = commentaire principal du fil."""
        if mock_mode():
            log(f"  [test] réponse simulée à {parent_id} : {texte[:80]}")
            return f"rep_{parent_id}"
        r = requests.post(f"{API}/comments", params={"part": "snippet"}, headers=self._h(), timeout=30,
                          json={"snippet": {"parentId": parent_id, "textOriginal": texte[:1000]}})
        if r.status_code == 401 or "insufficientPermissions" in r.text or "quotaExceeded" in r.text:
            raise CleRefusee(f"YouTube comments HTTP {r.status_code} : {r.text[:200]}")
        if r.status_code >= 300:  # ex. commentaire supprimé entre-temps : on passe au suivant
            log(f"  ! réponse non postée ({r.status_code}) : {r.text[:150]}")
            return None
        return r.json().get("id")

    def _miniature_brut(self, video_id: str, jpg: Path) -> bool:
        """Miniature personnalisée (la chaîne doit être validée par téléphone une fois)."""
        if mock_mode():
            log(f"  [test] miniature simulée : {jpg.name}")
            return True
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": video_id},
                          headers={**self._h(), "Content-Type": "image/jpeg"}, data=jpg.read_bytes(), timeout=120)
        if r.status_code >= 300:
            log(f"  ! miniature refusée ({r.status_code}) : {r.text[:200]}")
            return False
        log("  ✓ miniature en ligne")
        return True

    def _sous_titres_brut(self, video_id: str, srt: Path) -> bool:
        if mock_mode():
            log(f"  [test] sous-titres simulés : {srt.name}")
            return True
        frontiere = "pilote_shorts_srt"
        meta = json.dumps({"snippet": {"videoId": video_id, "language": "fr", "name": "Français", "isDraft": False}})
        corps = (f"--{frontiere}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                 f"--{frontiere}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + srt.read_bytes() \
            + f"\r\n--{frontiere}--".encode()
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/captions",
                          params={"part": "snippet", "uploadType": "multipart"}, data=corps, timeout=120,
                          headers={**self._h(), "Content-Type": f"multipart/related; boundary={frontiere}"})
        if r.status_code >= 300:
            log(f"  ! sous-titres refusés ({r.status_code}) : {r.text[:200]}")
            return False
        log("  ✓ sous-titres en ligne")
        return True

    # Variantes demandées à l'API Analytics, de la plus complète à la plus ancienne (02/12) : depuis le 24/08/2026 les
    # vues PUBLIQUES (« views ») comptent dès la 1re image, alors que durée moyenne, % regardé, abonnés gagnés et YPP
    # sont en vues ENGAGÉES (« engagedViews »). Si l'API refuse une métrique, on retombe sur la variante suivante.
    METRIQUES_RETENTION = (
        "views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
        "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
        "views,averageViewDuration,averageViewPercentage,subscribersGained",
    )

    @staticmethod
    def ligne_retention(r: dict) -> dict:
        """Une ligne du rapport (colonne → valeur) devient les champs stockés pour la vidéo.
        vues_engagees / minutes_regardees n'existent que si l'API les a données (jamais inventées)."""
        out = {}
        if r.get("averageViewDuration") is not None:  # audit 02/12 : une valeur absente n'est jamais transformée en 0
            out["duree_moy_s"] = round(float(r["averageViewDuration"]))
        if r.get("averageViewPercentage") is not None:
            out["retention_pct"] = round(float(r["averageViewPercentage"]), 1)
        if r.get("subscribersGained") is not None:
            out["abonnes_gagnes"] = int(float(r["subscribersGained"]))
        if r.get("engagedViews") is not None:
            out["vues_engagees"] = int(float(r["engagedViews"]))
        if r.get("estimatedMinutesWatched") is not None:
            out["minutes_regardees"] = round(float(r["estimatedMinutesWatched"]), 1)
        return out

    def retention(self, ids: list[str]) -> dict[str, dict]:
        """Durée moyenne regardée, % moyen regardé, abonnés gagnés, VUES ENGAGÉES et MINUTES réellement regardées
        (YouTube Analytics). Vide si l'autorisation manque."""
        if mock_mode() or not ids:
            return {}
        out = {}
        try:
            for k in range(0, len(ids), 40):
                lignes, dernier = None, ""
                for metrics in self.METRIQUES_RETENTION:
                    r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=self._h(),
                                     timeout=30,
                                     params={"ids": "channel==MINE", "startDate": "2025-01-01",
                                             "endDate": dt.date.today().isoformat(), "metrics": metrics,
                                             "dimensions": "video", "filters": "video==" + ",".join(ids[k:k + 40]),
                                             "maxResults": 200})
                    if r.status_code == 200:
                        j = r.json()
                        noms = [c["name"] for c in j.get("columnHeaders", [])]
                        lignes = [dict(zip(noms, ligne)) for ligne in j.get("rows") or []]
                        break
                    dernier = f"HTTP {r.status_code}"
                    # audit 02/12 : on ne change de variante que si l'API REFUSE une métrique (400) ; une autorisation
                    # absente (401/403), un quota (429) ou une panne (5xx) ne se règlent pas en demandant moins.
                    if r.status_code != 400:
                        break
                    log(f"  (rétention : variante refusée, repli : {r.text[:100]})")
                if lignes is None:
                    log(f"  (rétention indisponible : {dernier})")
                    return out
                for x in lignes:
                    if x.get("video"):
                        out[x["video"]] = self.ligne_retention(x)
        except Exception as e:  # noqa: BLE001
            log(f"  (rétention indisponible : {str(e)[:100]})")
        return out

    # ------------------------------------------------------------------ bilan de la semaine
    def analytics(self, debut: str, fin: str, metrics: str, dimensions: str | None = None,
                  filters: str | None = None, sort: str | None = None, n: int | None = None) -> list[dict]:
        """Rapport YouTube Analytics de la chaîne : liste de lignes {colonne: valeur}."""
        if mock_mode():
            from .mock import fake_analytics

            return fake_analytics(metrics, dimensions)
        params = {"ids": "channel==MINE", "startDate": debut, "endDate": fin, "metrics": metrics}
        for k, v in (("dimensions", dimensions), ("filters", filters), ("sort", sort), ("maxResults", n)):
            if v:
                params[k] = v
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=self._h(), params=params,
                         timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"Analytics HTTP {r.status_code} : {r.text[:200]}")
        j = r.json()
        noms = [c["name"] for c in j.get("columnHeaders", [])]
        return [dict(zip(noms, ligne)) for ligne in j.get("rows") or []]

    @staticmethod
    def _duree_iso(d: str) -> int:
        import re

        m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
        if not m:
            return 0
        j, h, mi, s = (int(x or 0) for x in m.groups())
        return j * 86400 + h * 3600 + mi * 60 + s

    def details(self, ids: list[str]) -> list[dict]:
        """Titre, chaîne, vues, durée et âge de n'importe quelles vidéos publiques (concurrents compris)."""
        if mock_mode():
            from .mock import fake_videos

            return fake_videos(ids)
        out, maintenant = [], dt.datetime.now(dt.timezone.utc)
        for k in range(0, len(ids), 50):
            for v in self._get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k + 50]))["items"]:
                sn, st = v["snippet"], v.get("statistics", {})
                pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
                ecoule_h = max((maintenant - pub).total_seconds() / 3600, 0.0)  # âge RÉEL (02/12 : arrondi à 12 h avant)
                jours = max(ecoule_h / 24, 0.5)  # seulement pour vues_par_jour (pas de taux fou sur une vidéo de 20 min)
                vues = int(st.get("viewCount", 0))
                out.append({"id": v["id"], "titre": sn["title"], "chaine": sn["channelTitle"],
                            "chaine_id": sn["channelId"], "publie": sn["publishedAt"][:10],
                            "publie_iso": sn["publishedAt"],
                            "duree_s": self._duree_iso(v["contentDetails"].get("duration", "")), "vues": vues,
                            "likes": int(st.get("likeCount", 0)), "commentaires": int(st.get("commentCount", 0)),
                            "vues_par_jour": round(vues / max(jours, 1)), "age_h": max(round(ecoule_h, 1), 0.1),  # jamais 0 : une vidéo neuve reste « jeune »
                            "url": f"https://youtu.be/{v['id']}"})
        return out

    def recherche(self, q: str, jours: int = 30, duree: str | None = None, n: int = 15) -> list[dict]:
        """Vidéos francophones les plus vues sur une requête, publiées ces derniers jours (100 unités de quota)."""
        if mock_mode():
            from .mock import fake_videos

            return fake_videos([f"{q}-{i}" for i in range(4)])
        apres = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=jours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        params = {"part": "id", "q": q, "type": "video", "order": "viewCount", "regionCode": "FR",
                  "relevanceLanguage": "fr", "publishedAfter": apres, "maxResults": n}
        if duree:
            params["videoDuration"] = duree
        ids = [it["id"]["videoId"] for it in self._get("search", **params).get("items", [])]
        return self.details(ids)

    def dernieres_videos(self, chaine_id: str, n: int = 10) -> list[dict]:
        """Dernières vidéos d'une chaîne de référence (3 unités de quota)."""
        if mock_mode():
            from .mock import fake_videos

            return fake_videos([f"{chaine_id}-{i}" for i in range(3)])
        it = self._get("channels", part="contentDetails", id=chaine_id).get("items") or []
        if not it:
            return []
        uploads = it[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        items = self._get("playlistItems", part="contentDetails", playlistId=uploads, maxResults=n).get("items", [])
        return self.details([x["contentDetails"]["videoId"] for x in items])

    # ------------------------------------------------------------------ séries = playlists
    def ajouter_a_serie(self, video_id: str, serie: str, description: str = "") -> bool:
        """Range la vidéo dans la playlist de sa série (créée au besoin). Les playlists font enchaîner les vidéos."""
        if mock_mode() or not serie or not video_id:
            return True
        from .config import DATA

        f = DATA / "playlists.json"
        connues = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        try:
            pid = connues.get(serie)
            if not pid:
                for p in self._get("playlists", part="snippet", mine="true", maxResults=50).get("items", []):
                    if p["snippet"]["title"].strip().lower() == serie.lower():
                        pid = p["id"]
                if not pid:
                    r = requests.post(f"{API}/playlists", params={"part": "snippet,status"}, headers=self._h(),
                                      timeout=30, json={"snippet": {"title": serie, "description": octets(description),
                                                                    "defaultLanguage": "fr"},
                                                        "status": {"privacyStatus": "public"}})
                    r.raise_for_status()
                    pid = r.json()["id"]
                    log(f"  ✓ playlist créée : {serie}")
                connues[serie] = pid
                f.write_text(json.dumps(connues, ensure_ascii=False, indent=2), encoding="utf-8")
            r = requests.post(f"{API}/playlistItems", params={"part": "snippet"}, headers=self._h(), timeout=30,
                              json={"snippet": {"playlistId": pid,
                                                "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
            r.raise_for_status()
            log(f"  ✓ ajoutée à la série « {serie} »")
            return True
        except Exception as e:  # noqa: BLE001
            log(f"  ! playlist « {serie} » : {str(e)[:150]}")
            return False

    def corriger_textes(self, video_id: str, remplacements: list, ajouter: str = "", debut: str = "") -> bool:
        """Corrige titre et description d'une vidéo déjà en ligne (Anthony, 01/12 : corriger ses erreurs soi-même).
        remplacements = [[ancien, nouveau], ...]. Renvoie True si la vidéo est à jour (déjà corrigée comprise)."""
        r = requests.get(f"{API}/videos", params={"part": "snippet", "id": video_id}, headers=self._h(), timeout=30)
        r.raise_for_status()
        items = r.json().get("items") or []
        if not items:
            log(f"  ! correction : vidéo {video_id} introuvable")
            return False
        sn = items[0]["snippet"]
        titre, desc = sn.get("title", ""), sn.get("description", "")
        for ancien, nouveau in remplacements:
            titre, desc = titre.replace(ancien, nouveau), desc.replace(ancien, nouveau)
        if ajouter and ajouter not in desc:  # 07/12 : hashtag d'une longue (lien cliquable depuis les Shorts)
            desc = desc.rstrip()[:4900] + "\n\n" + ajouter
        if debut and debut not in desc:  # 07/12 : rectificatif visible quand la vidéo contient une erreur
            desc = (debut + "\n\n" + desc)[:4900]
        if titre == sn.get("title", "") and desc == sn.get("description", ""):
            log(f"  = {video_id} : rien à corriger (déjà fait ?)")
            return True
        corps = {"id": video_id, "snippet": {"title": titre[:100], "description": desc[:5000],
                                             "categoryId": sn.get("categoryId", "27")}}
        for k in ("tags", "defaultLanguage", "defaultAudioLanguage"):
            if sn.get(k):
                corps["snippet"][k] = sn[k]
        r = requests.put(f"{API}/videos", params={"part": "snippet"}, headers=self._h(), timeout=30, json=corps)
        if r.status_code >= 300:
            log(f"  ! correction {video_id} refusée ({r.status_code}) : {r.text[:150]}")
            return False
        log(f"  ✓ {video_id} corrigée")
        return True

    def mettre_en_reserve(self, video_id: str) -> bool:
        """Passe une vidéo en privé et annule sa mise en ligne programmée (01/12 : longue béret remplacée).
        Rien n'est supprimé : la vidéo reste dans Studio, Anthony peut la republier. True si elle est privée."""
        r = requests.get(f"{API}/videos", params={"part": "status", "id": video_id}, headers=self._h(), timeout=30)
        r.raise_for_status()
        items = r.json().get("items") or []
        if not items:
            log(f"  ! réserve : vidéo {video_id} introuvable")
            return False
        st = items[0]["status"]
        if st.get("privacyStatus") == "private" and not st.get("publishAt"):
            log(f"  = {video_id} : déjà privée")
            return True
        statut = {"privacyStatus": "private"}
        for k in ("selfDeclaredMadeForKids", "containsSyntheticMedia", "embeddable", "license", "publicStatsViewable"):
            if k in st:
                statut[k] = st[k]
        # 07/12 : videos.list ne renvoie pas containsSyntheticMedia → sans cette ligne, videos.update effaçait la
        # déclaration « contenu IA » (obligation YouTube)
        statut["containsSyntheticMedia"] = True
        r = requests.put(f"{API}/videos", params={"part": "status"}, headers=self._h(), timeout=30,
                         json={"id": video_id, "status": statut})
        if r.status_code >= 300:
            log(f"  ! réserve {video_id} refusée ({r.status_code}) : {r.text[:150]}")
            return False
        log(f"  ✓ {video_id} passée en privé (mise en ligne programmée annulée)")
        return True

    def mettre_en_ligne(self, video_id: str, publier_a: str | None = None) -> bool:
        """Feu vert de Claude (06/12) : une vidéo gardée en privé sort tout de suite (publier_a vide) ou à l'heure donnée
        (ISO UTC, « 2026-12-09T16:30:00Z »). True si YouTube a accepté."""
        r = requests.get(f"{API}/videos", params={"part": "status", "id": video_id}, headers=self._h(), timeout=30)
        r.raise_for_status()
        items = r.json().get("items") or []
        if not items:
            log(f"  ! mise en ligne : vidéo {video_id} introuvable")
            return False
        st = items[0]["status"]
        statut = {"privacyStatus": "private", "publishAt": publier_a} if publier_a else {"privacyStatus": "public"}
        for k in ("selfDeclaredMadeForKids", "containsSyntheticMedia", "embeddable", "license", "publicStatsViewable"):
            if k in st:
                statut[k] = st[k]
        # 07/12 : videos.list ne renvoie pas containsSyntheticMedia → sans cette ligne, videos.update effaçait la
        # déclaration « contenu IA » (obligation YouTube)
        statut["containsSyntheticMedia"] = True
        r = requests.put(f"{API}/videos", params={"part": "status"}, headers=self._h(), timeout=30,
                         json={"id": video_id, "status": statut})
        if r.status_code >= 300:
            log(f"  ! mise en ligne {video_id} refusée ({r.status_code}) : {r.text[:150]}")
            return False
        log(f"  ✓ {video_id} : {'programmée ' + publier_a if publier_a else 'publiée maintenant'}")
        return True

    # audit 30/11 n°2 : après l'envoi de la vidéo, un délai réseau sur ces appels secondaires ne doit pas faire croire
    # que la vidéo n'est pas publiée (ni faire perdre playlist, traductions et commentaire épinglé)
    def commenter(self, video_id: str, texte: str) -> bool:
        try:
            return self._commenter_brut(video_id, texte)
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  ! premier commentaire non posté : {str(e)[:150]}")
            return False

    def miniature(self, video_id: str, jpg: Path) -> bool:
        try:
            return self._miniature_brut(video_id, jpg)
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  ! miniature non envoyée : {str(e)[:150]}")
            return False

    def sous_titres(self, video_id: str, srt: Path) -> bool:
        try:
            return self._sous_titres_brut(video_id, srt)
        except CleRefusee:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  ! sous-titres non envoyés : {str(e)[:150]}")
            return False

    def localiser(self, video_id: str, loc: dict[str, dict]) -> bool:
        """Titres/descriptions traduits (le Traducteur, 30/11). La langue par défaut (fr) est fixée à l'envoi."""
        try:
            it = self._get("videos", part="snippet,localizations", id=video_id).get("items") or []
            if not it:
                return False
            sn = it[0]["snippet"]
            corps = {"id": video_id,
                     "snippet": {k: sn[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage",
                                                     "defaultAudioLanguage") if k in sn},
                     "localizations": {**(it[0].get("localizations") or {}),
                                       **{k: {**v, "title": propre(v.get("title"))[:100],
                                              "description": octets(propre(v.get("description")))} for k, v in loc.items()}}}
            corps["snippet"].setdefault("defaultLanguage", "fr")
            r = requests.put(f"{API}/videos", params={"part": "snippet,localizations"}, headers=self._h(),
                             json=corps, timeout=30)
            if r.status_code >= 300:
                log(f"  ! traductions refusées ({r.status_code}) : {r.text[:200]}")
                return False
            log(f"  ✓ traductions : {', '.join(loc)}")
            return True
        except Exception as e:  # noqa: BLE001
            log(f"  ! traductions : {str(e)[:150]}")
            return False

    def changer_titre(self, video_id: str, titre: str) -> bool:
        """Nouveau titre (le Relanceur). On renvoie le snippet complet, comme l'exige l'API."""
        if mock_mode():
            log(f"  [test] nouveau titre simulé : {titre}")
            return True
        it = self._get("videos", part="snippet", id=video_id).get("items") or []
        if not it:
            return False
        sn = it[0]["snippet"]
        corps = {"id": video_id, "snippet": {k: sn[k] for k in ("description", "tags", "categoryId", "defaultLanguage",
                                                                 "defaultAudioLanguage") if k in sn}}
        corps["snippet"]["title"] = propre(titre)[:100]
        r = requests.put(f"{API}/videos", params={"part": "snippet"}, headers=self._h(), json=corps, timeout=30)
        if r.status_code >= 300:
            log(f"  ! nouveau titre refusé ({r.status_code}) : {r.text[:200]}")
            return False
        return True
