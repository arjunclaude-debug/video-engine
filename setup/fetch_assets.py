"""Download fonts, map data and voice models into assets/ (about 2 GB, mostly the Hindi voice).
    python setup/fetch_assets.py            everything
    python setup/fetch_assets.py --no-hindi skip the 1.5 GB Hindi voice model"""
import io, os, sys, urllib.request, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vengine.paths import FONTS, DATA, MODELS

GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
FILES = [
    (FONTS / "NotoSansDevanagari.ttf", GF + "notosansdevanagari/NotoSansDevanagari%5Bwdth,wght%5D.ttf"),
    (FONTS / "NotoSerifDevanagari.ttf", GF + "notoserifdevanagari/NotoSerifDevanagari%5Bwdth,wght%5D.ttf"),
    (FONTS / "Cinzel.ttf", GF + "cinzel/Cinzel%5Bwght%5D.ttf"),
    (FONTS / "CormorantGaramond.ttf", GF + "cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf"),
    (FONTS / "CormorantGaramond-Italic.ttf", GF + "cormorantgaramond/CormorantGaramond-Italic%5Bwght%5D.ttf"),
    (DATA / "ne_110m_admin_0_countries.geojson", NE + "ne_110m_admin_0_countries.geojson"),
    (DATA / "ne_50m_admin_0_countries.geojson", NE + "ne_50m_admin_0_countries.geojson"),
    (DATA / "ne_50m_rivers_lake_centerlines.geojson", NE + "ne_50m_rivers_lake_centerlines.geojson"),
    (DATA / "ne_10m_bathymetry_K_200.geojson", NE + "ne_10m_bathymetry_K_200.geojson"),
    (MODELS / "kokoro" / "kokoro-v1.0.onnx", "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"),
    (MODELS / "kokoro" / "voices-v1.0.bin", "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"),
]
INTER = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
HINDI = "https://github.com/AI4Bharat/Indic-TTS/releases/download/v1-checkpoints-release/hi.zip"

def get(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print("have", dest.name); return
    print("download", dest.name, flush=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    os.replace(tmp, dest)

def main():
    for dest, url in FILES: get(url, dest)
    if not (FONTS / "Inter-SemiBold.otf").exists():
        print("download Inter fonts", flush=True)
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(INTER).read()))
        for n in z.namelist():
            base = n.rsplit("/", 1)[-1]
            if n.startswith("extras/otf/") and base.endswith(".otf") and "Italic" not in base:
                (FONTS / base).write_bytes(z.read(n))
    if "--no-hindi" not in sys.argv and not (MODELS / "indic_hi" / "hi" / "hifigan" / "best_model.pth").exists():
        z = MODELS / "indic_hi.zip"
        get(HINDI, z)
        print("unzip Hindi voice", flush=True)
        zipfile.ZipFile(z).extractall(MODELS / "indic_hi"); z.unlink()
    print("assets ready in", FONTS.parent)

if __name__ == "__main__":
    main()
