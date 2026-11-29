"""YouTube Data API v3 + Analytics (gratuites) : envoi des vidéos, miniature, sous-titres, premier commentaire,
statistiques et rétention, tendances France."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import requests

from .config import CleRefusee, log, mock_mode, retry, secret

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"


class YouTube:
    def __init__(self):
        self.jeton = None
        self.verrou = False
        if not mock_mode():
            self.jeton = self._jeton()

    @staticmethod
    def _jeton() -> str:
        r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
            "client_id": secret("YT_CLIENT_ID"), "client_secret": secret("YT_CLIENT_SECRET"),
            "refresh_token": secret("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"})
        if r.status_code != 200:
            raise CleRefusee(f"YouTube refuse l'autorisation (HTTP {r.status_code}) : {r.text[:200]}")
        return r.json()["access_token"]

    def _h(self) -> dict:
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
                                "visibilite": v["status"].get("privacyStatus")}
        return out

    # ------------------------------------------------------------------ publication
    def televerser(self, mp4: Path, meta: dict, publier_a: str | None) -> str:
        if mock_mode():
            log(f"  [test] envoi YouTube simulé : « {meta['titre']} » ({publier_a or 'immédiat'})")
            return "TEST_VIDEO_ID"
        status = {"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
                  "embeddable": True, "license": "youtube"}
        if publier_a:
            status.update(privacyStatus="private", publishAt=publier_a)
        else:
            status["privacyStatus"] = "public"
        corps = {"snippet": {"title": meta["titre"][:100], "description": meta["description"][:4900],
                             "tags": meta.get("tags", [])[:15], "categoryId": meta.get("categorie", "27"),
                             "defaultLanguage": "fr", "defaultAudioLanguage": "fr"},
                 "status": status}

        def envoi():
            r = requests.post(UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"},
                              headers={**self._h(), "Content-Type": "application/json; charset=UTF-8",
                                       "X-Upload-Content-Type": "video/mp4",
                                       "X-Upload-Content-Length": str(mp4.stat().st_size)},
                              data=json.dumps(corps), timeout=60)
            if r.status_code in (401, 403):
                raise CleRefusee(f"YouTube refuse l'envoi (HTTP {r.status_code}) : {r.text[:300]}")
            r.raise_for_status()
            with open(mp4, "rb") as f:
                up = requests.put(r.headers["Location"], data=f, timeout=(30, 1800),
                                  headers={"Content-Type": "video/mp4"})
            up.raise_for_status()
            return up.json()

        res = retry(envoi, tries=3, base=10, what="envoi YouTube")
        vid = res["id"]
        st = res.get("status", {})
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

    def commenter(self, video_id: str, texte: str) -> None:
        if mock_mode() or not texte:
            return
        r = requests.post(f"{API}/commentThreads", params={"part": "snippet"}, headers=self._h(), timeout=30,
                          json={"snippet": {"videoId": video_id,
                                            "topLevelComment": {"snippet": {"textOriginal": texte[:1000]}}}})
        if r.status_code >= 300:
            log(f"  ! premier commentaire non posté ({r.status_code}) : {r.text[:150]}")

    def miniature(self, video_id: str, jpg: Path) -> bool:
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

    def sous_titres(self, video_id: str, srt: Path) -> bool:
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

    def retention(self, ids: list[str]) -> dict[str, dict]:
        """Durée moyenne regardée et % moyen regardé (YouTube Analytics). Vide si l'autorisation manque."""
        if mock_mode() or not ids:
            return {}
        out = {}
        try:
            for k in range(0, len(ids), 40):
                r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=self._h(), timeout=30,
                                 params={"ids": "channel==MINE", "startDate": "2025-01-01",
                                         "endDate": dt.date.today().isoformat(),
                                         "metrics": "views,averageViewDuration,averageViewPercentage,subscribersGained",
                                         "dimensions": "video", "filters": "video==" + ",".join(ids[k:k + 40]),
                                         "maxResults": 200})
                if r.status_code != 200:
                    log(f"  (rétention indisponible : HTTP {r.status_code})")
                    return out
                for vid, _v, duree, pct, abos in r.json().get("rows") or []:
                    out[vid] = {"duree_moy_s": round(float(duree)), "retention_pct": round(float(pct), 1),
                                "abonnes_gagnes": int(abos)}
        except Exception as e:  # noqa: BLE001
            log(f"  (rétention indisponible : {str(e)[:100]})")
        return out
