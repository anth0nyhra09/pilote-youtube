"""17/12 : phrases coupées à la main par Claude (Verdun, Peugeot 205) : le code doit les arrêter avant la fabrication."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.faits import affirmations_sans_appui as f  # noqa: E402

SRC = "La bataille de Verdun dure dix mois. 53 millions d'obus sont tirés. La 205 est produite de 1983 à 1998."
for p in ["Au total, cinquante-trois millions d'obus saturent le sol, soit six par mètre carré.",
          "La transmission aux 4 roues motrices offre une adhérence maximale et empêche tout patinage sur la piste.",
          "Pour la première fois sur ce segment, la motorisation diesel offre des performances équivalentes.",
          "Sur l'île de Beauté, la 205 GTI devient la voiture préférée des indépendantistes corses en cavale.",
          "Welter finit par récupérer ce travail personnel à son propre compte."]:
    assert f([p], SRC), p
# ce que la source dit passe, et les phrases ordinaires aussi
assert not f(["On compte 6 obus par mètre carré."], "Il est tombé six obus par m2.")
assert not f(["Pour la première fois, un avion se pose ici."], "C'est la première fois qu'un avion s'y pose.")
assert not f(["La 205 est produite de 1983 à 1998.", "Verdun dure dix mois."], SRC)
assert not f(["Pour la première fois."], "")
# 26/12 (longue Galette des rois) : détail prêté à un auteur nommé, menace pénale inventée
from pipeline.faits import titres_prudents  # noqa: E402
SRC2 = ("Durant les Saturnales, les Romains tiraient au sort le roi du festin, comme le rapporte Tacite. "
        "La Convention voulut supprimer la fête des rois, rebaptisée fête des sans-culottes.")
for p in ["L'historien Tacite rapporte que ce tirage au sort désignait un esclave comme roi d'un jour.",
          "Selon l'historien Suétone, les empereurs cachaient une fève dans chaque gâteau.",
          "En 1791, le nom même du gâteau aurait pu vous envoyer à la guillotine.",
          "Commander ce dessert par son nom habituel peut devenir une condamnation à mort."]:
    assert f([p], SRC2), p
assert not f(["L'historien Tacite rapporte que les Romains tiraient au sort le roi du festin."], SRC2)
assert not f(["Louis XVI est condamné à mort puis guillotiné."], "Louis XVI, condamné à mort, est guillotiné en 1793.")
ch = [{"titre": "Le gâteau de la guillotine"}, {"titre": "La loterie des esclaves"}]
titres_prudents(ch, SRC2)
assert [c["titre"] for c in ch] == ["La suite de l'histoire", "La loterie des esclaves"], ch
# 27/12 (Short Harry Potter) : « 3 secrets cachés » à l'écran, le texte n'en annonçait aucun
from pipeline.faits import compte_non_tenu  # noqa: E402
TEXTE = ["J. K. Rowling imagine le sorcier dans un train.", "Le tome 3 sort un jeudi.", "Les 8 films sortent au cinéma."]
assert compte_non_tenu("Harry Potter : 3 secrets cachés", TEXTE)
assert compte_non_tenu("Les trois choses sur Rocky", TEXTE)
assert not compte_non_tenu("Harry Potter : 3 secrets du tournage",
                           ["Premier secret : les lentilles.", "Deuxième secret : la chouette.", "Troisième secret : les bougies."])
assert not compte_non_tenu("Les secrets du tournage", TEXTE)
assert not compte_non_tenu("Pourquoi 3 bandes sur ces chaussures ?", TEXTE)
print("OK affirmations")

# 28/12 (longue Hublot, Short Micro-ondes) : série inventée, détail sans source, « rôle unique » contredit, renvoi orphelin
_P = Path(__file__).resolve().parent.parent / "prompts"
for _f, _t in (("redacteur.md", "n'invente ni série"), ("verificateur.md", "Détail ajouté (28/12"),
               ("verificateur.md", "Mot absolu (28/12"), ("verificateur.md", "renvoie à une phrase que tu retires")):
    assert _t in (_P / _f).read_text(encoding="utf-8"), (_f, _t)
print("OK consignes 28/12")
