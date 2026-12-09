import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from globe import load_blocks, Camera, ll2v
from tracks import TRACKS

COL = {"india": (245, 158, 11), "madagascar": (52, 211, 153), "africa": (148, 163, 184), "antarctica": (203, 213, 225),
       "australia": (167, 139, 250), "samerica": (96, 165, 250), "namerica": (100, 116, 139), "eurasia": (120, 130, 150)}
B = load_blocks()

def draw(age, cam, size=(1000, 1000)):
    S = 2
    img = Image.new("RGB", (size[0] * S, size[1] * S), (10, 14, 24))
    d = ImageDraw.Draw(img)
    c2 = Camera(cam.lat, cam.lon, cam.R * S, cam.cx * S, cam.cy * S)
    d.ellipse((c2.cx - c2.R, c2.cy - c2.R, c2.cx + c2.R, c2.cy + c2.R), fill=(18, 44, 78))
    for lat in range(-60, 90, 30):
        lons = np.linspace(-180, 180, 181)
        P, z = c2.project(ll2v(np.full_like(lons, lat), lons), clamp=False)
        pts = [tuple(p) for p, zz in zip(P, z) if zz > 0]
        if len(pts) > 1: d.line(pts, fill=(30, 60, 98), width=2)
    for name, rings in B.items():
        M = TRACKS[name].matrix(age)
        for V in rings:
            P, z = c2.project(V @ M.T)
            if np.all(z < 0): continue
            d.polygon([tuple(p) for p in P], fill=COL[name])
    img = img.reduce(S)
    ImageDraw.Draw(img).text((20, 20), f"{age} Ma", fill="white", font=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 40))
    return img

if __name__ == "__main__":
    ages = [int(a) for a in sys.argv[1].split(",")]
    lat, lon = float(sys.argv[2]), float(sys.argv[3])
    cam = Camera(lat, lon, 470, 500, 500)
    ims = [draw(a, cam).resize((500, 500)) for a in ages]
    sheet = Image.new("RGB", (500 * min(3, len(ims)), 500 * math.ceil(len(ims) / 3)))
    for i, im in enumerate(ims): sheet.paste(im, ((i % 3) * 500, (i // 3) * 500))
    sheet.save(sys.argv[4])
