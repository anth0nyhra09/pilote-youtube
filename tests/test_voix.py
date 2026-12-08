"""08/12 : voix Gemini anormalement lente (Short de 95 s au lieu de 40) → voix de secours. Sans réseau."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import voix  # noqa: E402

phrases = ["un deux trois quatre cinq six sept huit neuf dix"] * 12  # 120 mots
assert voix.anormale(114.4, phrases), "1,05 mot/s : à refuser"
assert not voix.anormale(45.0, phrases) and not voix.anormale(36.0, phrases), "débit normal accepté"
assert not voix.anormale(20.0, ["Bonjour à tous."]), "texte trop court pour juger"


def wav(secondes):
    d = Path(tempfile.mkdtemp()) / "a.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", str(secondes), str(d)], check=True)
    return d.read_bytes()


class Gemini:
    prises = [wav(115), wav(40)]

    def tts(self, texte, v):
        return self.prises.pop(0)


# une prise lente → 2e essai Gemini avant la voix de secours (sinon toute une longue bascule pour un seul bloc)
cfg = {"voix": {"signature": "X", "casting": ["X"], "consigne_defaut": "Lis"}}
p, moteur = voix.synthetiser(cfg, Gemini(), {}, phrases, Path(tempfile.mkdtemp()))
assert moteur == "Gemini X" and 39 < voix.duree(p) < 41, (moteur, voix.duree(p))
print("OK")
