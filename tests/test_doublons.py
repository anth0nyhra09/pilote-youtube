"""Anti-doublon de sujets (30/11) : python tests/test_doublons.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PILOTE_MOCK"] = "1"

from pipeline import doublons  # noqa: E402
from pipeline.orchestre import Pilote  # noqa: E402

HISTO = [
    {"type": "short", "video_id": "a", "format": "avant_apres",
     "sujet": "La traversée de la Manche avant et après le percement du Tunnel sous la Manche en 1990",
     "titre_ecran": "Traverser la Manche : Avant vs Après"},
    {"type": "short", "video_id": "b", "sujet": "La catastrophe du barrage de Malpasset en 1959"},
    {"type": "short", "video_id": "c", "sujet": "Le naufrage du Titanic"},
    {"type": "longue", "video_id": "n", "titre": "Notre-Dame : le chantier qui a duré 800 ans"},
    {"type": "short", "video_id": "m", "sujet": "Le Canal du Midi : 240 km creusés à la main"},
    {"type": "short", "video_id": "s", "sujet": "Saint-Exupéry : sa disparition en mer"},
    {"type": "short", "video_id": "j", "sujet": "La face cachée de la Joconde : le faux du Louvre"},
    {"type": "short", "video_id": "g", "sujet": "POV : tu es gladiateur à Rome", "ignorer": True,
     "mots_cles": "Gladiateur, Colisée, Rome antique, arène"},  # Short exclu des analyses : sujet interdit quand même
    {"type": "short", "video_id": "e", "sujet": "POV : tu as 10 ans en France en 1998", "ignorer": True,
     "mots_cles": "Été 98, Coupe du monde 1998, Mondial 98, France 98"},
    {"type": "essai_longue", "sujet": "Chicago Pile-1, le premier réacteur nucléaire"},  # essai : ne compte pas
    {"type": "outil"},
]
DOUBLONS = ["Le tunnel sous la Manche : l'incroyable défi fou de la jonction de 1990",
            "Malpasset : la nuit où le barrage a cédé", "Titanic", "Le Titanic : ce qu'on ne vous a jamais dit",
            "Le Canal du Midi : Riquet a tout payé",
            # même sujet, autre angle (audit 30/11 soir)
            "Titanic : le Carpathia arrive trop tard", "La Joconde volée en 1911", "Malpasset",
            "POV : tu es gladiateur dans l'arène du Colisée", "le tunnel sous la manche vu par un ouvrier",
            "Malpasset : les ingénieurs savaient", "Le procès de Malpasset",
            "La Coupe du monde 1998 : la finale", "Mondial 98 : la finale France-Brésil", "France 98 : Zidane et la finale"]
LIBRES = ["Chicago Pile-1 : le réacteur nucléaire sous un stade", "Le viaduc de Millau",
          "Le Débarquement en Normandie", "La construction de la tour Eiffel", "Le naufrage du Lusitania",
          "Verdun 1916", "La Somme 1916",
          "Le Sacré-Cœur de Montmartre", "Pile-1 : le réacteur de Chicago", "Le chantier du viaduc de Garabit",
          # faux doublons trouvés par l'audit du 30/11 (soir) : noms communs ou formules de titre en commun
          "Le tunnel du Fréjus : 13 km sous les Alpes", "Le canal de Suez : la folie de Lesseps",
          "Notre-Dame de Reims bombardée en 1914", "Saint-Pierre-et-Miquelon : l'archipel oublié",
          "Les Bronzés : la face cachée du tournage (tout était faux)", "Le Mont-Saint-Michel et ses marées",
          "La mort de Louis XVI", "Le Mur de Berlin", "Le traité de Versailles", "Le grand incendie de Chicago",
          # nom cité au passage ou nom courant seul (audit final 30/11)
          "Le viaduc de Garabit, chef-d'œuvre de Gustave Eiffel", "Le Lusitania, le Titanic oublié",
          "Le Britannic, frère maudit du Titanic", "La traversée de la Manche à la nage", "POV : tu vis à Rome en 64",
          "Traverser la Manche en ballon en 1785", "Rome antique : les égouts", "Coupe du monde 2006 : le coup de tête",
          "Mai 68 : les pavés"]
# même sujet, autres mots : seul Wikipédia peut le voir (réponses simulées)
WIKI = {"Eurotunnel : la jonction franco-anglaise sous la mer": "Tunnel sous la Manche",
        "La traversée de la Manche avant et après le percement du Tunnel sous la Manche en 1990": "Tunnel sous la Manche",
        "POV : tu construis Notre-Dame en 1163": "Cathédrale Notre-Dame de Paris",
        "Saint-Exupéry : l'épave retrouvée en 1998": "Antoine de Saint-Exupéry",
        "Saint-Exupéry : sa disparition en mer": "Antoine de Saint-Exupéry",
        "Notre-Dame : le chantier qui a duré 800 ans": "Cathédrale Notre-Dame de Paris",
        "Le Débarquement en Normandie": "Seconde Guerre mondiale",  # article trop large : ignoré
        "La bataille de Stalingrad": "Seconde Guerre mondiale"}


class Faux:
    """Assez de Pilote pour tester _idees_sans_doublon et _verifier_choix sans rien lancer."""
    _idees_sans_doublon = Pilote._idees_sans_doublon
    _verifier_choix = Pilote._verifier_choix

    def __init__(self, reponses):
        self.histo, self.reponses, self.demandes = HISTO, list(reponses), []
        self.cfg = {"popularite": {"actif": False}}
        self.yt = None  # popularité testée à part (01/12)

    def _ask(self, agent, demande):
        self.demandes.append(demande)
        return {"idees": [{"sujet": s} for s in self.reponses.pop(0)]}

    def _sauve(self, *a):
        pass


class _Rep:
    def __init__(self, titre):
        self.titre = titre

    def json(self):
        return {"query": {"search": [{"title": self.titre}] if self.titre else []}}


def tester_cle_wiki() -> None:
    """La vraie cle_wiki, réseau simulé : articles fourre-tout rejetés, coupe-circuit si Wikipédia ne répond pas."""
    appels = []
    reponses = {}

    def get(url, headers=None, timeout=None, params=None):
        appels.append(params["srsearch"])
        r = reponses.get(params["srsearch"], "")
        if isinstance(r, Exception):
            raise r
        return _Rep(r)

    sauve = (doublons.mock_mode, doublons._SESSION.get, dict(doublons._ETAT), dict(doublons._CACHE))
    doublons.mock_mode = lambda: False
    doublons._SESSION.get = get
    try:
        assert doublons._requete("POV : tu es au Titanic en 1912") == "Titanic 1912"
        for sujet, titre in {"Le naufrage du Titanic en 1912": "Titanic", "La Coupe du monde 1998": "1998 en France",
                             "Malpasset": "Liste de barrages", "Garabit": "Viaduc de Millau"}.items():
            reponses[doublons._requete(sujet)] = titre
        assert doublons.cle_wiki("Le naufrage du Titanic en 1912") == "titanic"
        assert doublons.cle_wiki("La Coupe du monde 1998") == doublons.AUCUN  # « 1998 en France » : fourre-tout
        assert doublons.cle_wiki("Malpasset") == doublons.AUCUN  # « Liste de … »
        assert doublons.cle_wiki("Garabit") == doublons.AUCUN  # article sans un mot du sujet
        n = len(appels)
        assert doublons.cle_wiki("Le naufrage du Titanic en 1912") == "titanic" and len(appels) == n  # cache
        x = {"sujet": "La Coupe du monde 1998"}
        assert doublons._wiki(x) is None and x["wiki"] == doublons.AUCUN  # « rien » gardé, jamais comparé
        reponses[doublons._requete("Verdun 1916")] = TimeoutError("lent")
        assert doublons.cle_wiki("Verdun 1916") is None and doublons._ETAT["hors_service"]
        n = len(appels)
        assert doublons.cle_wiki("Le viaduc de Millau") is None and len(appels) == n  # coupe-circuit : plus d'appel
        y = {"sujet": "Le viaduc de Millau"}
        assert doublons._wiki(y) is None and "wiki" not in y  # panne : rien d'écrit dans l'historique
    finally:
        doublons.mock_mode, doublons._SESSION.get = sauve[0], sauve[1]
        doublons._ETAT.clear(); doublons._ETAT.update(sauve[2])
        doublons._CACHE.clear(); doublons._CACHE.update(sauve[3])


class FauxSat:
    """Assez de Pilote pour tester satellite() sans rien fabriquer."""
    satellite = Pilote.satellite

    def __init__(self, histo, reponses):
        from pipeline.config import load_config
        self.cfg, self.histo, self.reponses, self.demandes = load_config(), histo, list(reponses), []
        self.formats = self.cfg["strategie"]["formats"]

    def horaire(self, _):
        return None

    def _ctx(self, *_):
        return ""

    def _ask(self, agent, demande):
        self.demandes.append(demande)
        return self.reponses.pop(0)


def tester_satellite() -> None:
    import datetime as dt
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=26)).strftime("%Y-%m-%dT%H:%M:%SZ")
    longue = {"type": "longue", "statut": "publiee", "video_id": "L1", "url": "https://youtu.be/L1", "publication": pub,
              "titre": "Le Concorde : l'avion qui allait trop vite", "fiche": {
                  "promesse": "p", "chapitres": ["a", "b"], "extraits": ["x", "y"], "points": ["A" * 5000, "B" * 5000]}}
    histo = HISTO + [longue]
    bon = {"type": "resume", "style": ["pov_immersif"], "sujet": "Le Concorde : le bang qui a fâché New York",
           "modele": ["coulisses"], "wiki": "concorde"}
    # 1) l'IA renvoie style / modele en liste et une clé wiki : rien ne plante, le code impose type, style et clé
    f = FauxSat(histo, [dict(bon)])
    s = f.satellite()
    assert s and s["satellite_de"] == "L1" and s["style"] in ("pov_immersif", "avant_apres"), s
    assert isinstance(s["modele"], str) and s.get("wiki") != "concorde", s
    assert "BBBB" in f.demandes[0], "la fiche doit montrer le texte du DERNIER chapitre (révélation à éviter)"
    # 2) l'IA propose 2 fois un doublon d'une autre vidéo → plus de satellite : Short tendance (None)
    f = FauxSat(histo, [{"type": "resume", "sujet": "Le naufrage du Titanic vu du pont"}] * 2)
    assert f.satellite() is None and len(f.demandes) == 2 and "INTERDIT" in f.demandes[1]
    # 3) styles à tour de rôle : après un satellite POV, le suivant est avant/après
    fait = {"type": "short", "statut": "publiee", "video_id": "S1", "satellite_de": "L1", "satellite_type": "resume",
            "style": "pov_immersif", "format": "satellite", "sujet": "Le Concorde : le dernier vol"}
    f = FauxSat(histo + [fait], [dict(bon, sujet="Le Concorde : le prix du billet en 1976")])
    s = f.satellite()
    assert s["style"] == "avant_apres" and s["satellite_type"] == "complement", s
    # 4) 2 satellites ratés pour cette longue → on n'insiste plus
    rate = {"type": "short", "statut": "echec", "satellite_de": "L1"}
    f = FauxSat(histo + [rate, dict(rate)], [dict(bon)])
    assert f.satellite() is None and not f.demandes


def tester_calendrier() -> None:
    """Bilan 06/12 : « La Tour Eiffel » était planifiée un mardi alors qu'un Short (exclu des analyses) la traitait déjà.
    Le programmateur de séries retire les doublons et garde la date de chaque épisode restant."""
    import datetime as dt

    from pipeline import agents_plus

    class G:
        def ask_json(self, *a, **k):
            return {"episodes": [{"sujet": "La Tour Eiffel", "serie": "s", "format": "recit_documentaire"},
                                 {"sujet": "L'Homme au Masque de Fer", "serie": "s", "format": "recit_documentaire"},
                                 {"sujet": "La prise de la Bastille en 1789", "serie": "s", "format": "recit_documentaire"}],
                    "fil_rouge": "x"}

    cfg = {"longue": {"jours": [0, 1, 2, 3, 4, 5, 6], "formats": [{"id": "recit_documentaire", "serie": "s", "description": "d"}]}}
    histo = HISTO + [{"type": "short", "video_id": "eiffel", "sujet": "POV : tu construis la tour Eiffel en 1888", "ignorer": True}]
    orig = doublons.cle_wiki
    doublons.cle_wiki = lambda t: doublons.AUCUN
    try:
        cal = agents_plus.programmer_series(cfg, G(), histo, {})
    finally:
        doublons.cle_wiki = orig
    sujets = [e["sujet"] for e in cal["episodes"]]
    assert "La Tour Eiffel" not in sujets and len(sujets) == 2, sujets
    demain = dt.date.today() + dt.timedelta(days=1)
    assert cal["episodes"][0]["date"] == (demain + dt.timedelta(days=1)).isoformat()  # la date du 2e créneau, pas celle du 1er


def main() -> None:
    for s in DOUBLONS:
        assert doublons.doublon_de({"sujet": s}, HISTO), f"doublon non vu : {s}"
    for s in LIBRES:
        assert not doublons.doublon_de({"sujet": s}, HISTO), f"faux doublon : {s}"
    histo2 = HISTO + [{"type": "short", "video_id": "v", "sujet": "Le château de Versailles"},
                      {"type": "short", "video_id": "p", "sujet": "Louis Pasteur et la rage"},
                      {"type": "short", "video_id": "t", "sujet": "Le premier Tour de France en 1903"}]
    assert not doublons.doublon_de({"sujet": "Le traité de Versailles"}, histo2)
    assert not doublons.doublon_de({"sujet": "La mort de Louis XVI"}, histo2)
    assert doublons.doublon_de({"sujet": "La Tour de France 1903"}, histo2)
    # sujet en minuscules + titre écran avec majuscule : les noms propres du sujet comptent quand même
    assert doublons.doublon_de({"sujet": "le tunnel sous la manche : la jonction de 1990",
                                "titre_ecran": "Le chantier du siècle"}, HISTO)
    # 2e filet Wikipédia (simulé : pas de réseau en test)
    import copy
    orig = doublons.cle_wiki
    doublons.cle_wiki = lambda t: (lambda w: doublons.AUCUN if not w or doublons._plat(w).strip() in doublons.WIKI_TROP_LARGES
                                   else doublons._plat(w).strip())(WIKI.get(t))
    try:
        h = copy.deepcopy(HISTO)
        assert doublons.doublon_de({"sujet": "Eurotunnel : la jonction franco-anglaise sous la mer"}, h)
        assert not doublons.doublon_de({"sujet": "La bataille de Stalingrad"},
                                       h + [{"type": "longue", "video_id": "d", "sujet": "Le Débarquement en Normandie"}])
        assert h[0].get("wiki") == "tunnel sous la manche"  # clé gardée dans l'historique
        assert doublons.doublon_de({"sujet": "POV : tu construis Notre-Dame en 1163"}, h)
        assert doublons.doublon_de({"sujet": "Saint-Exupéry : l'épave retrouvée en 1998"}, h)
    finally:
        doublons.cle_wiki = orig
    tester_cle_wiki()
    tester_satellite()
    # le programmateur réécrit le sujet : l'ancienne clé Wikipédia ne le suit pas ; même texte : elle est gardée
    base = {"sujet": LIBRES[1], "wiki": "viaduc de millau"}
    f = Faux([])
    assert "wiki" not in f._verifier_choix({**base, "sujet": LIBRES[3]}, [base], base)
    assert f._verifier_choix({**base, "wiki": "faux"}, [base], base)["wiki"] == "viaduc de millau"
    # 1 doublon parmi les idées → écarté
    f = Faux([[DOUBLONS[0], LIBRES[1]]])
    assert [i["sujet"] for i in f._idees_sans_doublon("veilleur_long", "x")] == [LIBRES[1]]
    # que des doublons → relance avec la liste des interdits
    f = Faux([DOUBLONS[:2], [LIBRES[2]]])
    assert [i["sujet"] for i in f._idees_sans_doublon("veilleur_long", "x")] == [LIBRES[2]]
    assert "INTERDIT" in f.demandes[1]
    # toujours des doublons → échec franc (les rattrapages relanceront), jamais un doublon publié
    f = Faux([DOUBLONS[:2]] * 3)
    try:
        f._idees_sans_doublon("veilleur", "x")
        raise AssertionError("aurait dû échouer")
    except RuntimeError:
        pass
    # le programmateur réécrit le sujet en doublon → on revient à l'idée du veilleur
    base = {"sujet": LIBRES[1], "format": "recit_documentaire"}
    s = f._verifier_choix({"sujet": DOUBLONS[0], "format": "recit_documentaire"}, [base], base)
    assert s["sujet"] == LIBRES[1]
    tester_calendrier()
    print("TEST DOUBLONS RÉUSSI")


if __name__ == "__main__":
    main()
