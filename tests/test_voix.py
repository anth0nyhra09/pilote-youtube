"""08/12 : voix Gemini anormalement lente (Short de 95 s au lieu de 40) → voix de secours. Sans réseau."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import voix  # noqa: E402

phrases = ["un deux trois quatre cinq six sept huit neuf dix"] * 12  # 120 mots
assert voix.anormale(114.4, phrases), "1,05 mot/s : à refuser"
assert not voix.anormale(45.0, phrases) and not voix.anormale(36.0, phrases), "débit normal accepté"
assert not voix.anormale(20.0, ["Bonjour à tous."]), "texte trop court pour juger"
src = Path(voix.__file__).read_text(encoding="utf-8")
assert "if anormale(duree(p), phrases):" in src, "le contrôle doit être appliqué à la voix Gemini"
print("OK")
