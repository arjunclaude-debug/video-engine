"""Small 2D motion-graphics engine on Pillow: bloom layer, 3D starfield, nebula, cached glowing text."""
import math, random
from .paths import FONTS
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1920, 1080, 30
GS = 4  # glow layer downscale
BG = (5, 5, 16)
GOLD = (255, 200, 100)
SAFFRON = (255, 150, 50)
CREAM = (250, 240, 220)
WHITE = (245, 246, 252)
MUTED = (170, 175, 200)
BLUE = (110, 160, 255)
VIOLET = (165, 120, 255)
TEAL = (80, 220, 200)
RED = (255, 90, 70)

FDIR = str(FONTS) + "/"
IDIR = str(FONTS) + "/"
_fc = {}
def font(kind, size, weight=None):
    key = (kind, size, weight)
    if key in _fc: return _fc[key]
    if kind == "cinzel":
        f = ImageFont.truetype(FDIR + "Cinzel.ttf", size); f.set_variation_by_axes([weight or 600])
    elif kind == "serif":
        f = ImageFont.truetype(FDIR + "CormorantGaramond.ttf", size); f.set_variation_by_axes([weight or 500])
    elif kind == "italic":
        f = ImageFont.truetype(FDIR + "CormorantGaramond-Italic.ttf", size); f.set_variation_by_axes([weight or 500])
    elif kind == "deva":
        f = ImageFont.truetype(FDIR + "NotoSerifDevanagari.ttf", size, layout_engine=ImageFont.Layout.RAQM)
        f.set_variation_by_axes([weight or 600, 100])  # axis order is weight, width
    else:  # inter
        names = {None: "Medium", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}
        f = ImageFont.truetype(IDIR + "Inter-" + names[weight] + ".otf", size)
    _fc[key] = f
    return f

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def mix(a, b, f): return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))
def scale(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)
def fade(t, start, dur=0.8, end=None, out=0.6):
    a = ease((t - start) / dur)
    if end is not None: a *= 1 - ease((t - end) / out)
    return a

# ---------------------------------------------------------------- frame with bloom
class Frame:
    def __init__(self, base=None):
        self.img = base.copy() if base is not None else Image.new("RGB", (W, H), BG)
        self.d = ImageDraw.Draw(self.img)
        self.glow = Image.new("RGB", (W // GS, H // GS), (0, 0, 0))
        self.g = ImageDraw.Draw(self.glow)
    def gdot(self, x, y, r, col):
        x, y, r = x / GS, y / GS, max(r / GS, 0.6)
        self.g.ellipse((x - r, y - r, x + r, y + r), fill=col)
    def dot(self, x, y, r, col):
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    def finish(self, bloom=1.0):
        if bloom > 0:
            g1 = self.glow.filter(ImageFilter.GaussianBlur(2.5))
            g2 = self.glow.filter(ImageFilter.GaussianBlur(10))
            g = ImageChops.add(g1, g2)
            if bloom != 1.0:
                g = Image.eval(g, lambda v: int(v * bloom))
            self.img = ImageChops.add(self.img, g.resize((W, H), Image.BILINEAR))
            self.d = ImageDraw.Draw(self.img)
        return self.img

# ---------------------------------------------------------------- nebula backgrounds
_neb = {}
def nebula(kind):
    if kind in _neb: return _neb[kind]
    rng = np.random.default_rng({"violet": 3, "gold": 7, "blue": 11, "red": 5, "teal": 13}[kind])
    BW, BH = 2400, 1400
    acc = np.zeros((BH, BW), np.float32)
    for oct_, amp in ((10, 1.0), (22, 0.5), (48, 0.25)):
        n = rng.random((max(2, BH * oct_ // BW), oct_)).astype(np.float32)
        im = Image.fromarray((n * 255).astype(np.uint8)).resize((BW, BH), Image.BICUBIC)
        acc += amp * np.asarray(im, np.float32) / 255
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    acc = np.clip((acc - 0.45) / 0.55, 0, 1) ** 1.8
    acc2 = np.zeros_like(acc)
    n = rng.random((7, 12)).astype(np.float32)
    acc2 = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((BW, BH), Image.BICUBIC), np.float32) / 255
    pal = {"violet": ((70, 30, 120), (20, 60, 130)), "gold": ((120, 70, 20), (90, 30, 70)),
           "blue": ((20, 50, 120), (30, 90, 110)), "red": ((120, 35, 25), (80, 25, 80)),
           "teal": ((15, 80, 90), (50, 30, 110))}[kind]
    c1, c2 = np.array(pal[0], np.float32), np.array(pal[1], np.float32)
    col = (c1[None, None] * acc2[..., None] + c2[None, None] * (1 - acc2[..., None])) * acc[..., None] * 0.55
    col += np.array(BG, np.float32)
    _neb[kind] = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    return _neb[kind]

def background(t, kind="violet", drift=(12, 5), bright=1.0):
    n = nebula(kind)
    ox = int(240 + math.sin(t * 0.05) * 200 + t * drift[0] * 0.2) % 400
    oy = int(160 + math.cos(t * 0.04) * 120 + t * drift[1] * 0.2) % 300
    img = n.crop((ox, oy, ox + W, oy + H))
    if bright != 1.0:
        img = Image.blend(Image.new("RGB", (W, H), BG), img, bright)
    return img

# ---------------------------------------------------------------- 3D starfield
class Stars:
    def __init__(self, n=900, seed=1, spread=2.2):
        r = np.random.default_rng(seed)
        self.x = r.uniform(-spread, spread, n); self.y = r.uniform(-spread * 0.6, spread * 0.6, n)
        self.z = r.uniform(0.15, 4.0, n); self.ph = r.uniform(0, 6.28, n); self.sp = r.uniform(0.6, 2.5, n)
        self.col = [mix(WHITE, random.Random(int(s * 1e6)).choice([BLUE, GOLD, CREAM, WHITE]), 0.35) for s in r.random(n)]
    def draw(self, F, t, zoff=0.0, a=1.0, cx=W / 2, cy=H / 2, fov=700, rot=0.0, streak=0.0):
        z = (self.z - zoff) % 4.0 + 0.05
        cr, sr = math.cos(rot), math.sin(rot)
        x = self.x * cr - self.y * sr; y = self.x * sr + self.y * cr
        px = cx + x / z * fov; py = cy + y / z * fov
        b = np.clip(1.25 - z / 4.0, 0, 1) * (0.65 + 0.35 * np.sin(t * self.sp + self.ph)) * a
        for i in np.nonzero((px > -20) & (px < W + 20) & (py > -20) & (py < H + 20) & (b > 0.03))[0]:
            c = scale(self.col[i], b[i])
            r = max(0.6, 2.2 / z[i])
            if streak > 0:
                z2 = z[i] + streak
                qx = cx + x[i] / z2 * fov; qy = cy + y[i] / z2 * fov
                F.d.line((qx, qy, px[i], py[i]), fill=c, width=max(1, int(r)))
            if r < 1.2:
                F.d.point((px[i], py[i]), fill=c)
            else:
                F.dot(px[i], py[i], r * 0.8, c)
            if b[i] > 0.55 and z[i] < 1.6:
                F.gdot(px[i], py[i], r * 4, scale(c, 0.5))

# ---------------------------------------------------------------- cached text sprites
_spr = {}
def sprite(text, fnt, col, glow=0.0, spacing=0, key=None):
    k = (text, id(fnt), col, glow, spacing)
    if k in _spr: return _spr[k]
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    if spacing:
        widths = [tmp.textlength(ch, font=fnt) + spacing for ch in text]
        tw = int(sum(widths)) + 4
    else:
        tw = int(tmp.textlength(text, font=fnt)) + 4
    asc, desc = fnt.getmetrics()
    th = asc + desc + 20
    pad = int(glow * 3) + 10 if glow else 10
    im = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), col + (0,))
    m = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(m)
    if spacing:
        x = pad
        for ch, w in zip(text, widths):
            md.text((x, pad + 6), ch, font=fnt, fill=255); x += w
    else:
        md.text((pad, pad + 6), text, font=fnt, fill=255)
    if glow:
        gm = m.filter(ImageFilter.GaussianBlur(glow))
        gm = gm.point(lambda v: min(255, int(v * 1.6)))
        glow_im = Image.new("RGBA", im.size, col + (0,)); glow_im.putalpha(gm)
    else:
        glow_im = None
    im.putalpha(m)
    _spr[k] = (im, glow_im, pad)
    return _spr[k]

def put(F, text, fnt, col, xy, a=1.0, anchor="l", glow=0.0, spacing=0, dy=0.0):
    if a <= 0.01: return
    im, gim, pad = sprite(text, fnt, col, glow, spacing)
    x, y = xy
    if anchor == "c": x -= im.width / 2
    elif anchor == "r": x -= im.width - pad
    else: x -= pad
    y = y - pad + dy
    for layer in ([gim] if gim is not None else []) + [im]:
        if a < 0.999:
            l2 = layer.copy(); l2.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
        else:
            l2 = layer
        F.img.paste(l2, (int(x), int(y)), l2)

def wrap(text, fnt, width):
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    out, cur = [], ""
    for w in text.split():
        t2 = (cur + " " + w).strip()
        if tmp.textlength(t2, font=fnt) > width and cur:
            out.append(cur); cur = w
        else: cur = t2
    if cur: out.append(cur)
    return out

def lower_third(F, t, kicker, line, start, end=None, kcol=GOLD, x=120, y=870, width=1100):
    a = fade(t, start, 0.7, end)
    if a <= 0: return
    put(F, kicker, font("inter", 24, 600), kcol, (x, y - 44), a, spacing=3, dy=(1 - a) * 10)
    yy = y
    for ln in wrap(line, font("serif", 46, 500), width):
        put(F, ln, font("serif", 46, 500), CREAM, (x, yy), a, dy=(1 - a) * 14); yy += 54

def vignette():
    if "v" in _neb: return _neb["v"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    v = np.clip(1.15 - 0.45 * r ** 2, 0.35, 1)
    # darker band at bottom for captions
    v *= np.clip(1 - 0.5 * np.clip((yy - 760) / 320, 0, 1), 0, 1)
    _neb["v"] = Image.fromarray((v * 255).astype(np.uint8))
    return _neb["v"]

def apply_vignette(img):
    v = vignette()
    return Image.composite(img, Image.new("RGB", (W, H), (0, 0, 0)), v)
