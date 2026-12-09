"""Check that this machine can render: Python packages, ffmpeg, Devanagari text shaping, assets."""
import shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
ok = True
def say(good, msg):
    global ok; ok &= good; print(("OK   " if good else "FAIL ") + msg)
say(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} (3.10+ needed)")
say(shutil.which("ffmpeg") is not None, "ffmpeg on PATH")
try:
    from PIL import features
    say(bool(features.check("raqm")), "Pillow has Raqm (needed for correct Hindi text)")
except Exception as e: say(False, f"Pillow: {e}")
for mod in ("numpy", "soundfile", "scipy", "kokoro_onnx"):
    try: __import__(mod); say(True, mod)
    except Exception as e: say(False, f"{mod}: {e}")
try: __import__("TTS"); say(True, "coqui-tts (Hindi voice)")
except Exception as e: say(False, f"coqui-tts (Hindi voice): {e}")
from vengine.paths import FONTS, DATA, MODELS
for p in (FONTS / "Inter-SemiBold.otf", FONTS / "NotoSansDevanagari.ttf", DATA / "ne_50m_admin_0_countries.geojson",
          MODELS / "kokoro" / "kokoro-v1.0.onnx", MODELS / "indic_hi" / "hi" / "fastpitch" / "best_model.pth"):
    say(p.exists(), f"asset {p.relative_to(FONTS.parent)}")
print("\nReady." if ok else "\nFix the FAIL lines above (see README).")
