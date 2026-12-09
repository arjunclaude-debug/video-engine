"""Where the engine finds fonts, map data and voice models. Override with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(os.environ.get("VENGINE_ASSETS", ROOT / "assets"))
FONTS = ASSETS / "fonts"
DATA = ASSETS / "data"
MODELS = ASSETS / "models"
OUT = Path(os.environ.get("VENGINE_OUT", ROOT / "out"))
