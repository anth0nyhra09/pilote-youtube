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
print("OK affirmations")
