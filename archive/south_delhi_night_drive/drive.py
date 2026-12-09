"""Stylised open-world night drive: Vasant Kunj -> Nelson Mandela Marg -> Vasant Vihar. 1920x1080, 60 s."""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
sys.path.insert(0, "/home/claude/veda")
from engine import Frame, GS, clamp, ease, ease_io, mix, scale

W, H, FPS = 1920, 1080, 30
DUR = 60.0
NF = int(DUR * FPS)
HOR = 455                      # horizon line
SEG = 200                      # segment length (world units)
ROAD = 2000                    # road half-width
CAM_H = 1150
CAM_DEPTH = 0.84
DRAW = 170
SMOG = (50, 38, 48)
SODIUM = (255, 170, 80)

FA = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
FI = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        path = FA if name == "anton" else FI + name + ".otf"
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def fogc(c, f): return mix(c, SMOG, clamp(f))

# ------------------------------------------------------------------ speed profile & distance
def speed_at(t):
    if t < 4.5: return 0.0
    if t < 8.0: return 1.15 * ease_io((t - 4.5) / 3.5)
    if t < 47: return 1.15 + 0.12 * math.sin(t * 0.4)
    if t < 56.5: return 1.15 * (1 - ease_io((t - 47) / 9.5)) + 0.0
    return 0.0
CAMZ = np.zeros(NF + 1)
for f in range(1, NF + 1):
    CAMZ[f] = CAMZ[f - 1] + speed_at(f / FPS) * SEG
TOTAL_SEGS = int(CAMZ[-1] / SEG) + DRAW + 20
VV_START = int(CAMZ[int(31.5 * FPS)] / SEG) + 30        # where Vasant Vihar zone begins (seg index)
GANTRY = VV_START - 25
MARKET = int(CAMZ[int(46 * FPS)] / SEG) + 20

# ------------------------------------------------------------------ track
class Seg: __slots__ = ("curve", "y1", "y2", "sprites", "light", "kerb", "wall")
rng = random.Random(7)
segs = []
def add_section(n, curve, hill):
    y0 = segs[-1].y2 if segs else 0.0
    for i in range(n):
        s = Seg(); f = i / n
        s.curve = curve * (math.sin(math.pi * f) ** 2) * 1.0
        s.y1 = y0 + hill * ease_io(f); s.y2 = y0 + hill * ease_io((i + 1) / n)
        s.sprites = []; s.light = 0.0; s.kerb = i % 2; s.wall = False
        segs.append(s)
plan = [(60, 0, 0), (120, 2.2, 300), (90, 0, -300), (140, -2.8, 0), (80, 0, 600), (120, 1.6, -600),
        (100, 0, 0), (160, -2.0, 400), (120, 2.6, -400), (100, 0, 0), (140, -1.5, 300), (120, 1.8, -300),
        (200, 0, 0), (160, -1.2, 0), (300, 0, 0)]
for n, c, h in plan: add_section(n, c, h)
while len(segs) < TOTAL_SEGS: add_section(100, 0, 0)

def zone(i):
    if i >= MARKET: return "market"
    if i >= VV_START: return "vv"
    return "vk"

for i, s in enumerate(segs):
    z = zone(i)
    if i % 7 == 0:
        for side in (-1, 1): s.sprites.append((side * 1.12, "lamp", i))
    if z == "vk":
        if i % 9 == 3: s.sprites.append((-(2.3 + rng.random() * 0.6), "flats", i))
        if i % 11 == 6: s.sprites.append(((2.3 + rng.random() * 0.6), "flats", i))
        if i % 4 == 1: s.sprites.append((rng.choice([-1, 1]) * (1.45 + rng.random() * 0.4), "tree", i))
        if i % 23 == 12: s.sprites.append((1.6, "billboard", i))
        if 330 <= i <= 330 and True: s.sprites.append((2.9, "mall", i))
    elif z == "vv":
        s.wall = True
        if i % 3 == 0: s.sprites.append((rng.choice([-1, 1]) * (1.42 + rng.random() * 0.2), "bigtree", i))
        if i % 16 == 8: s.sprites.append((rng.choice([-1, 1]) * 1.95, "bungalow", i))
        if i % 37 == 20: s.sprites.append((1.36, "gate", i))
    else:
        if i % 3 == 0: s.sprites.append((1.5 + rng.random() * 0.2, "stall", i))
        if i % 5 == 2: s.sprites.append((-1.45, "tree", i))
        if i == MARKET + 40: s.sprites.append((2.4, "cinema", i))
        if i % 19 == 7: s.sprites.append((1.8, "foodsign", i))
segs[GANTRY].sprites.append((0, "gantry", GANTRY))
segs[min(330, len(segs) - 1)].sprites.append((2.9, "mall", 330))
for i, s in enumerate(segs):
    if i % 7 == 0:
        for k in range(-4, 5):
            if 0 <= i + k < len(segs):
                segs[i + k].light = max(segs[i + k].light, 1 - abs(k) / 4.5)

# ------------------------------------------------------------------ traffic
VEH = []
vr = random.Random(11)
for k in range(70):
    kind = vr.choices(["auto", "car", "bus"], [5, 6, 2])[0]
    v = {"auto": 0.45, "car": 0.75, "bus": 0.55}[kind] * vr.uniform(0.85, 1.1)
    lane = vr.choice([-0.66, 0.66])
    z0 = vr.uniform(2, TOTAL_SEGS - 40) * SEG
    col = vr.choice([(235, 235, 235), (150, 155, 165), (170, 30, 35), (30, 50, 90), (25, 25, 28)])
    VEH.append((kind, v * SEG, lane, z0, col, vr.random()))

# ------------------------------------------------------------------ backdrop layers
def make_sky():
    a = np.zeros((HOR + 260, W, 3), np.float32)
    top = np.array((12, 10, 28), np.float32); mid = np.array((55, 30, 60), np.float32); low = np.array((150, 80, 70), np.float32)
    for y in range(a.shape[0]):
        f = y / (HOR + 40)
        c = top + (mid - top) * clamp(f * 1.4) if f < 0.7 else mid + (low - mid) * clamp((f - 0.7) / 0.3)
        a[y, :] = c
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img); r = random.Random(3)
    for _ in range(110):
        x, y = r.randrange(W), r.randrange(int(HOR * 0.55))
        d.point((x, y), fill=(200, 190, 210))
    return img
SKY = make_sky()

def make_skyline(seed, h_lo, h_hi, col, win, qutub=False, width=W * 3, hills=False):
    im = Image.new("RGBA", (width, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); r = random.Random(seed)
    base = 420
    if hills:
        pts = [(0, base)]
        for x in range(0, width + 60, 60):
            pts.append((x, base - 60 - 50 * math.sin(x / 400 + seed) - 30 * math.sin(x / 130)))
        pts.append((width, base)); d.polygon(pts, fill=col + (255,))
        return im
    x = 0
    while x < width:
        w = r.randint(50, 160); h = r.randint(h_lo, h_hi)
        d.rectangle((x, base - h, x + w, base), fill=col + (255,))
        for wy in range(base - h + 10, base - 8, 16):
            for wx in range(x + 6, x + w - 6, 12):
                if r.random() < win:
                    d.rectangle((wx, wy, wx + 4, wy + 6), fill=r.choice([(255, 200, 120), (255, 230, 170), (180, 200, 255)]) + (255,))
        if r.random() < 0.15:
            d.line((x + w // 2, base - h, x + w // 2, base - h - 30), fill=col + (255,), width=3)
        x += w + r.randint(0, 30)
    if qutub:
        for qx in (int(width * 0.18), int(width * 0.18) + W):
            for k, (hh, ww) in enumerate([(70, 46), (60, 38), (50, 32), (40, 26), (34, 20)]):
                yb = base - sum(v for v, _ in [(70, 46), (60, 38), (50, 32), (40, 26), (34, 20)][:k])
                d.polygon([(qx - ww / 2, yb), (qx + ww / 2, yb), (qx + ww * 0.42, yb - hh), (qx - ww * 0.42, yb - hh)], fill=col + (255,))
                d.rectangle((qx - ww * 0.55, yb - hh - 4, qx + ww * 0.55, yb - hh), fill=col + (255,))
            d.polygon([(qx - 6, base - 254), (qx + 6, base - 254), (qx, base - 275)], fill=col + (255,))
    return im
SKY_HILLS = make_skyline(1, 0, 0, (28, 22, 36), 0, hills=True)
SKY_FAR = make_skyline(2, 40, 150, (40, 30, 48), 0.05, qutub=True)
SKY_NEAR = make_skyline(3, 60, 220, (24, 20, 30), 0.12)

# ------------------------------------------------------------------ sprite painters (k = px per world unit, f = fog)
def lamp(F, x, y, k, f, side):
    h = 1800 * k; arm = 260 * k * (-side)
    c = fogc((60, 62, 70), f)
    F.d.line((x, y, x, y - h), fill=c, width=max(1, int(40 * k)))
    F.d.line((x, y - h, x + arm, y - h - 40 * k), fill=c, width=max(1, int(30 * k)))
    lx, ly = x + arm, y - h - 20 * k
    F.d.ellipse((lx - 70 * k, ly - 22 * k, lx + 70 * k, ly + 22 * k), fill=fogc((255, 225, 170), f * 0.3))
    F.gdot(lx, ly, min(60, max(4, 260 * k)), scale(SODIUM, 0.42 * (1 - f * 0.6)))
    F.gdot(lx, ly + 500 * k, min(140, 700 * k), scale(SODIUM, 0.07 * (1 - f)))

def tree(F, x, y, k, f, seed, big=False):
    r = random.Random(seed)
    th = (1300 if big else 1000) * k; tw = (110 if big else 80) * k
    F.d.rectangle((x - tw / 2, y - th * 0.55, x + tw / 2, y), fill=fogc((40, 30, 26), f))
    R = (900 if big else 620) * k
    for i in range(7):
        ox = r.uniform(-0.6, 0.6) * R; oy = r.uniform(-0.3, 0.3) * R
        rr = R * r.uniform(0.45, 0.7)
        shade = r.uniform(0.7, 1.1)
        F.d.ellipse((x + ox - rr, y - th + oy - rr, x + ox + rr, y - th + oy + rr), fill=fogc(scale((26, 50, 32), shade), f))
    F.d.ellipse((x - R * 0.5, y - th - R * 0.2, x + R * 0.3, y - th + R * 0.35), fill=fogc((60, 80, 40), f))

def flats(F, x, y, k, f, seed):
    r = random.Random(seed)
    bw = r.randint(2600, 4200) * k; bh = r.randint(3, 5) * 900 * k
    col = r.choice([(150, 120, 95), (165, 140, 110), (130, 110, 100)])
    F.d.rectangle((x - bw / 2, y - bh, x + bw / 2, y), fill=fogc(scale(col, 0.45), f))
    floors = int(bh / (900 * k)) if k > 0 else 0
    for fl in range(floors):
        yy = y - (fl + 1) * 900 * k
        F.d.line((x - bw / 2, yy + 150 * k, x + bw / 2, yy + 150 * k), fill=fogc(scale(col, 0.3), f), width=max(1, int(60 * k)))
        for wi in range(int(bw / (700 * k)) if k > 0 else 0):
            wx = x - bw / 2 + 250 * k + wi * 700 * k
            if r.random() < 0.55:
                wc = r.choice([(255, 205, 130), (255, 230, 180), (190, 220, 255)])
                F.d.rectangle((wx, yy + 300 * k, wx + 320 * k, yy + 700 * k), fill=fogc(wc, f * 0.7))
            else:
                F.d.rectangle((wx, yy + 300 * k, wx + 320 * k, yy + 700 * k), fill=fogc((30, 28, 34), f))
    F.gdot(x, y - bh / 2, bw * 0.5, scale((255, 190, 110), 0.10 * (1 - f)))

_tspr = {}
def text_sprite(s, fnt, col):
    key = (s, id(fnt), col)
    if key not in _tspr:
        tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
        tw = int(tmp.textlength(s, font=fnt)) + 20; th = sum(fnt.getmetrics()) + 20
        m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).text((10, 6), s, font=fnt, fill=255)
        im = Image.new("RGBA", (tw, th), col + (255,)); im.putalpha(m)
        _tspr[key] = im
    return _tspr[key]

def sign_text(F, s, cx, cy, height, col, f, glow=True, fnt=None):
    if height < 6: return
    im = text_sprite(s, fnt or font("anton", 120), col)
    sc = height / im.height
    im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
    if f > 0:
        a = im2.getchannel("A").point(lambda v: int(v * (1 - f * 0.7))); im2.putalpha(a)
    F.img.paste(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)), im2)
    if glow: F.gdot(cx, cy, im2.width * 0.45, scale(col, 0.35 * (1 - f)))

def mall(F, x, y, k, f):
    bw, bh = 9000 * k, 4200 * k
    F.d.rectangle((x - bw / 2, y - bh, x + bw / 2, y), fill=fogc((35, 34, 48), f))
    F.d.rectangle((x - bw / 2, y - bh * 0.62, x + bw / 2, y - bh * 0.58), fill=fogc((120, 220, 255), f * 0.5))
    F.gdot(x, y - bh * 0.6, bw * 0.4, scale((80, 200, 255), 0.35 * (1 - f)))
    for i in range(10):
        gx = x - bw / 2 + (i + 0.5) * bw / 10
        F.d.rectangle((gx - bw / 25, y - bh * 0.5, gx + bw / 25, y - bh * 0.08), fill=fogc((255, 215, 150), f * 0.6))
    sign_text(F, "SHOPPING MALL", x, y - bh * 0.82, bh * 0.22, (255, 90, 170), f)

def billboard(F, x, y, k, f, seed):
    r = random.Random(seed)
    txt, col = r.choice([("MOMOS · 24 HRS", (255, 120, 60)), ("CHAI ADDA", (255, 200, 80)), ("BIG SALE 50%", (255, 70, 90)),
                         ("DELHI DARSHAN TOURS", (120, 200, 255)), ("SHARMA SWEETS", (255, 180, 60))])
    bw, bh = 2600 * k, 1100 * k; top = y - 2600 * k
    F.d.line((x, y, x, top), fill=fogc((50, 50, 56), f), width=max(1, int(70 * k)))
    F.d.rectangle((x - bw / 2, top - bh, x + bw / 2, top), fill=fogc((20, 18, 26), f), outline=fogc(col, f), width=max(1, int(40 * k)))
    sign_text(F, txt, x, top - bh / 2, bh * 0.45, col, f)

def gantry(F, x, y, k, f, roadw):
    h = 2400 * k
    c = fogc((70, 72, 80), f)
    for px in (x - roadw * 1.1, x + roadw * 1.1):
        F.d.rectangle((px - 40 * k, y - h, px + 40 * k, y), fill=c)
    F.d.rectangle((x - roadw * 1.1, y - h - 60 * k, x + roadw * 1.1, y - h), fill=c)
    for j, (l1, l2, arrow) in enumerate([("VASANT VIHAR", "NELSON MANDELA MARG", "↑"), ("AIRPORT", "NH 48", "→")]):
        cx = x + (j - 0.5) * roadw * 1.05
        bw, bh = roadw * 0.95, 1100 * k
        F.d.rectangle((cx - bw / 2, y - h - bh, cx + bw / 2, y - h - 20 * k), fill=fogc((20, 110, 60), f), outline=fogc((235, 240, 235), f), width=max(1, int(30 * k)))
        sign_text(F, l1, cx, y - h - bh * 0.68, bh * 0.32, (245, 245, 240), f, glow=False, fnt=font("Inter-Bold", 120))
        sign_text(F, l2 + "  " + arrow, cx, y - h - bh * 0.32, bh * 0.22, (245, 245, 240), f, glow=False, fnt=font("Inter-SemiBold", 120))
    F.gdot(x, y - h - 500 * k, roadw, scale((90, 255, 160), 0.12 * (1 - f)))

def bungalow(F, x, y, k, f, seed):
    r = random.Random(seed)
    bw, bh = 3400 * k, 1700 * k
    F.d.rectangle((x - bw / 2, y - bh - 500 * k, x + bw / 2, y - 500 * k), fill=fogc((200, 190, 170), f * 0.9 + 0.1))
    F.d.polygon([(x - bw * 0.55, y - bh - 500 * k), (x + bw * 0.55, y - bh - 500 * k), (x + bw * 0.4, y - bh - 1100 * k), (x - bw * 0.4, y - bh - 1100 * k)], fill=fogc((90, 60, 50), f))
    for i in range(4):
        wx = x - bw / 2 + (i + 0.5) * bw / 4
        lit = r.random() < 0.7
        F.d.rectangle((wx - 180 * k, y - bh - 200 * k, wx + 180 * k, y - bh + 400 * k), fill=fogc((255, 210, 140) if lit else (40, 36, 40), f * 0.6))
    F.gdot(x, y - bh, bw * 0.35, scale((255, 200, 130), 0.15 * (1 - f)))

def gate(F, x, y, k, f, seed, t):
    r = random.Random(seed)
    gw, gh = 1300 * k, 900 * k
    F.d.rectangle((x - gw / 2 - 200 * k, y - gh - 300 * k, x - gw / 2, y), fill=fogc((190, 185, 170), f))
    F.d.rectangle((x + gw / 2, y - gh - 300 * k, x + gw / 2 + 200 * k, y), fill=fogc((190, 185, 170), f))
    for i in range(9):
        gx = x - gw / 2 + i * gw / 8
        F.d.line((gx, y, gx, y - gh), fill=fogc((30, 30, 34), f), width=max(1, int(30 * k)))
    F.gdot(x - gw / 2 - 100 * k, y - gh - 380 * k, 300 * k, scale((255, 230, 180), 0.8 * (1 - f)))
    F.gdot(x + gw / 2 + 100 * k, y - gh - 380 * k, 300 * k, scale((255, 230, 180), 0.8 * (1 - f)))
    px = x + gw / 2 + 700 * k
    F.d.line((px, y, px, y - 3200 * k), fill=fogc((200, 200, 205), f), width=max(1, int(30 * k)))
    cols = r.choice([[(200, 40, 40), (250, 250, 250), (30, 90, 170)], [(20, 120, 60), (250, 210, 40), (200, 40, 40)], [(30, 60, 140), (250, 250, 250)]])
    fw, fh = 900 * k, 600 * k
    for j, c in enumerate(cols):
        pts = []
        for s_ in range(9):
            u = s_ / 8
            pts.append((px + u * fw, y - 3200 * k + j * fh / len(cols) + math.sin(t * 5 + u * 5) * 60 * k * u))
        pts2 = [(px2, py2 + fh / len(cols)) for px2, py2 in reversed(pts)]
        F.d.polygon(pts + pts2, fill=fogc(c, f))

def stall(F, x, y, k, f, seed, t):
    r = random.Random(seed)
    sw, sh = 2200 * k, 1500 * k
    awn = r.choice([(200, 50, 50), (40, 120, 200), (240, 160, 30), (40, 150, 90)])
    F.d.rectangle((x - sw / 2, y - sh, x + sw / 2, y), fill=fogc((40, 32, 30), f))
    F.d.rectangle((x - sw / 2 + 60 * k, y - sh * 0.75, x + sw / 2 - 60 * k, y - sh * 0.1), fill=fogc((150, 110, 70), f * 0.6))
    for j in range(3):
        F.d.rectangle((x - sw * 0.4 + j * sw * 0.28, y - sh * 0.5, x - sw * 0.25 + j * sw * 0.28, y - sh * 0.15), fill=fogc(r.choice([(200, 80, 40), (230, 190, 60), (90, 160, 80)]), f))
    F.d.polygon([(x - sw * 0.6, y - sh), (x + sw * 0.6, y - sh), (x + sw * 0.5, y - sh * 1.35), (x - sw * 0.5, y - sh * 1.35)], fill=fogc(awn, f))
    for i in range(10):
        bx = x - sw * 0.6 + i * sw * 1.2 / 9
        by = y - sh * 1.36 + math.sin(i) * 20 * k
        c = [(255, 220, 120), (255, 120, 120), (120, 220, 255)][(i + int(t * 3)) % 3]
        F.d.ellipse((bx - 30 * k, by - 30 * k, bx + 30 * k, by + 30 * k), fill=fogc(c, f * 0.5))
        F.gdot(bx, by, min(14, max(3, 90 * k)), scale(c, 0.6 * (1 - f)))
    F.gdot(x, y - sh * 0.4, min(160, sw * 0.4), scale((255, 190, 110), 0.12 * (1 - f)))

def cinema(F, x, y, k, f, t):
    bw, bh = 6000 * k, 3800 * k
    F.d.rectangle((x - bw / 2, y - bh, x + bw / 2, y), fill=fogc((40, 30, 46), f))
    for i in range(16):
        bx = x - bw / 2 + (i + 0.5) * bw / 16
        on = (i + int(t * 6)) % 4 != 0
        F.d.ellipse((bx - 50 * k, y - bh * 0.55 - 50 * k, bx + 50 * k, y - bh * 0.55 + 50 * k), fill=fogc((255, 230, 140) if on else (90, 70, 50), f * 0.4))
        if on: F.gdot(bx, y - bh * 0.55, 150 * k, scale((255, 200, 100), 0.6 * (1 - f)))
    sign_text(F, "CINEMA", x, y - bh * 0.78, bh * 0.3, (255, 70, 120), f)
    F.d.rectangle((x - bw * 0.4, y - bh * 0.42, x + bw * 0.4, y - bh * 0.05), fill=fogc((255, 220, 170), f * 0.5))

def foodsign(F, x, y, k, f, seed):
    r = random.Random(seed)
    txt, col = r.choice([("CHOLE BHATURE", (255, 170, 40)), ("MOMOS", (90, 230, 255)), ("CHAAT CORNER", (255, 90, 140)), ("KULFI", (180, 255, 120))])
    top = y - 2300 * k
    F.d.line((x, y, x, top), fill=fogc((50, 50, 56), f), width=max(1, int(60 * k)))
    sign_text(F, txt, x, top - 300 * k, 600 * k, col, f)

# vehicles (rear views)
def taillights(F, x1, x2, y, k, col=(255, 40, 40), f=0.0, r=60):
    for xx in (x1, x2):
        F.d.rectangle((xx - r * k, y - 35 * k, xx + r * k, y + 35 * k), fill=fogc(col, f * 0.5))
        F.gdot(xx, y, min(40, max(3, r * 2.2 * k)), scale(col, 0.6 * (1 - f * 0.7)))

def vehicle(F, kind, x, y, k, f, col, seed, t):
    if kind == "auto":
        w, h = 300 * k, 380 * k
        F.d.rounded_rectangle((x - w / 2, y - h, x + w / 2, y - h * 0.45), radius=max(1, int(90 * k)), fill=fogc((230, 190, 40), f))
        F.d.rectangle((x - w / 2, y - h * 0.5, x + w / 2, y - 50 * k), fill=fogc((35, 130, 60), f))
        F.d.rectangle((x - w * 0.3, y - h * 0.85, x + w * 0.3, y - h * 0.55), fill=fogc((20, 20, 24), f))
        for wx in (x - w * 0.42, x + w * 0.42):
            F.d.rectangle((wx - 40 * k, y - 80 * k, wx + 40 * k, y), fill=fogc((15, 15, 15), f))
        taillights(F, x - w * 0.38, x + w * 0.38, y - h * 0.3, k, f=f, r=30)
    elif kind == "bus":
        w, h = 560 * k, 680 * k
        F.d.rectangle((x - w / 2, y - h, x + w / 2, y - 40 * k), fill=fogc((190, 60, 45), f))
        F.d.rectangle((x - w * 0.42, y - h * 0.92, x + w * 0.42, y - h * 0.55), fill=fogc((30, 34, 40), f))
        F.d.rectangle((x - w * 0.25, y - h * 0.98, x + w * 0.25, y - h * 0.92), fill=fogc((20, 20, 20), f))
        sign_text(F, "534", x, y - h * 0.95, h * 0.06, (255, 160, 40), f, glow=True)
        taillights(F, x - w * 0.42, x + w * 0.42, y - h * 0.2, k, f=f, r=40)
        for wx in (x - w * 0.38, x + w * 0.38):
            F.d.rectangle((wx - 60 * k, y - 60 * k, wx + 60 * k, y), fill=fogc((15, 15, 15), f))
    else:
        w, h = 380 * k, 300 * k
        F.d.rounded_rectangle((x - w / 2, y - h * 0.62, x + w / 2, y - 40 * k), radius=max(1, int(40 * k)), fill=fogc(col, f))
        F.d.polygon([(x - w * 0.38, y - h * 0.62), (x + w * 0.38, y - h * 0.62), (x + w * 0.3, y - h), (x - w * 0.3, y - h)], fill=fogc(scale(col, 0.7), f))
        F.d.polygon([(x - w * 0.32, y - h * 0.64), (x + w * 0.32, y - h * 0.64), (x + w * 0.26, y - h * 0.94), (x - w * 0.26, y - h * 0.94)], fill=fogc((25, 28, 36), f))
        taillights(F, x - w * 0.4, x + w * 0.4, y - h * 0.45, k, f=f, r=45)
        F.d.rectangle((x - 60 * k, y - h * 0.32, x + 60 * k, y - h * 0.22), fill=fogc((230, 230, 220), f))
        for wx in (x - w * 0.36, x + w * 0.36):
            F.d.rectangle((wx - 45 * k, y - 60 * k, wx + 45 * k, y), fill=fogc((12, 12, 12), f))

def player_car(F, t, sway, bounce, brake):
    cx = W / 2 + sway; by = 1045 + bounce
    w = 560
    # shadow
    F.d.ellipse((cx - w * 0.62, by - 30, cx + w * 0.62, by + 18), fill=(8, 8, 10))
    # headlight pool on road ahead
    F.g.polygon([((cx - 120) / GS, (by - 260) / GS), ((cx + 120) / GS, (by - 260) / GS), ((cx + 420) / GS, (HOR + 120) / GS), ((cx - 420) / GS, (HOR + 120) / GS)], fill=(26, 25, 22))
    body = (18, 20, 26)
    F.d.rounded_rectangle((cx - w / 2, by - 250, cx + w / 2, by - 40), radius=40, fill=body)
    F.d.polygon([(cx - w * 0.42, by - 250), (cx + w * 0.42, by - 250), (cx + w * 0.34, by - 400), (cx - w * 0.34, by - 400)], fill=(28, 30, 38))
    F.d.polygon([(cx - w * 0.36, by - 258), (cx + w * 0.36, by - 258), (cx + w * 0.29, by - 385), (cx - w * 0.29, by - 385)], fill=(12, 14, 20))
    # reflections of streetlights on rear glass
    ph = (t * 1.7) % 1
    F.d.line((cx - w * 0.3 + ph * w * 0.6, by - 380, cx - w * 0.36 + ph * w * 0.6, by - 262), fill=(70, 60, 50), width=10)
    F.d.rectangle((cx - w / 2, by - 140, cx + w / 2, by - 128), fill=(45, 48, 58))
    tl = (255, 30, 40)
    br = 1.0 + 0.8 * brake
    F.d.rectangle((cx - w / 2 + 14, by - 215, cx - w * 0.2, by - 185), fill=tl)
    F.d.rectangle((cx + w * 0.2, by - 215, cx + w / 2 - 14, by - 185), fill=tl)
    F.d.rectangle((cx - w * 0.2, by - 205, cx + w * 0.2, by - 196), fill=scale(tl, 0.7))
    F.gdot(cx - w * 0.35, by - 200, 45 * br, scale(tl, 0.55)); F.gdot(cx + w * 0.35, by - 200, 45 * br, scale(tl, 0.55))
    F.gdot(cx, by - 230, 120 * br, scale(tl, 0.10 * br))
    F.d.rectangle((cx - 95, by - 118, cx + 95, by - 78), fill=(238, 238, 230))
    F.d.text((cx, by - 98), "DL 3C AB 2024", font=font("Inter-Bold", 22), fill=(20, 20, 30), anchor="mm")
    for wx in (cx - w * 0.4, cx + w * 0.4):
        F.d.rounded_rectangle((wx - 52, by - 70, wx + 52, by + 2), radius=12, fill=(6, 6, 8))

# ------------------------------------------------------------------ HUD
ROUTE = [(0.0, 0.0), (0.15, -0.35), (0.42, -0.55), (0.62, -0.8), (0.9, -1.1), (1.15, -1.55), (1.25, -1.9), (1.45, -2.15)]
def route_point(p):
    L = [math.dist(ROUTE[i], ROUTE[i + 1]) for i in range(len(ROUTE) - 1)]
    d = p * sum(L)
    for i, l in enumerate(L):
        if d <= l or i == len(L) - 1:
            u = clamp(d / l)
            a, b = ROUTE[i], ROUTE[i + 1]
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.atan2(b[1] - a[1], b[0] - a[0])
        d -= l
_mr = random.Random(5)
MAPROADS = [((_mr.uniform(-1, 2.5), _mr.uniform(-3, 1)), _mr.uniform(0, 3.14), _mr.uniform(0.4, 1.6)) for _ in range(60)]

def minimap(F, prog, a=1.0):
    R = 140; cx, cy = 200, 870; sc = 260
    m = Image.new("RGB", (2 * R, 2 * R), (22, 26, 30))
    d = ImageDraw.Draw(m)
    (px, py), hd = route_point(prog)
    def tp(x, y): return (R + (x - px) * sc, R + (y - py) * sc)
    for (ox, oy), ang, ln in MAPROADS:
        x2, y2 = ox + math.cos(ang) * ln, oy + math.sin(ang) * ln
        d.line([tp(ox, oy), tp(x2, y2)], fill=(58, 64, 72), width=5)
    for bx in range(-2, 4):
        for by in range(-4, 2):
            x0, y0 = tp(bx * 0.5 + 0.05, by * 0.5 + 0.05); x1, y1 = tp(bx * 0.5 + 0.2, by * 0.5 + 0.18)
            d.rectangle((x0, y0, x1, y1), fill=(34, 40, 44))
    pts = [tp(*p) for p in ROUTE]
    d.line(pts, fill=(80, 86, 96), width=12)
    done = [tp(*route_point(q)[0]) for q in np.linspace(prog, 1, 30)]
    d.line(done, fill=(200, 120, 255), width=8)
    d.text(tp(-0.15, 0.25), "VASANT KUNJ", font=font("Inter-Bold", 15), fill=(200, 205, 210))
    d.text(tp(1.05, -2.35), "VASANT VIHAR", font=font("Inter-Bold", 15), fill=(200, 205, 210))
    d.text(tp(0.55, -0.95), "NELSON MANDELA MARG", font=font("Inter-SemiBold", 12), fill=(150, 155, 165))
    gx, gy = tp(*ROUTE[-1]); d.ellipse((gx - 9, gy - 9, gx + 9, gy + 9), fill=(255, 200, 60))
    ang = hd
    tri = [(R + math.cos(ang) * 16, R + math.sin(ang) * 16), (R + math.cos(ang + 2.5) * 11, R + math.sin(ang + 2.5) * 11),
           (R + math.cos(ang - 2.5) * 11, R + math.sin(ang - 2.5) * 11)]
    d.polygon(tri, fill=(255, 255, 255))
    mask = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(mask).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=int(235 * a))
    F.img.paste(m, (cx - R, cy - R), mask)
    F.d.ellipse((cx - R - 4, cy - R - 4, cx + R + 4, cy + R + 4), outline=scale((230, 230, 235), a), width=4)
    F.d.text((cx, cy - R + 14), "N", font=font("Inter-Bold", 18), fill=scale((255, 255, 255), a), anchor="mm")

def shear_text(F, s, fnt, col, xy, a, anchor="r", shadow=True):
    if a <= 0: return
    im = text_sprite(s, fnt, col)
    sh = 0.22
    im2 = im.transform((int(im.width + im.height * sh), im.height), Image.AFFINE, (1, sh, -im.height * sh, 0, 1, 0), Image.BICUBIC)
    alpha = im2.getchannel("A").point(lambda v: int(v * a)); im2.putalpha(alpha)
    x, y = xy
    if anchor == "r": x -= im2.width
    elif anchor == "c": x -= im2.width / 2
    if shadow:
        shd = Image.new("RGBA", im2.size, (0, 0, 0, 0)); shd.putalpha(alpha.point(lambda v: int(v * 0.8)))
        shd = shd.filter(ImageFilter.GaussianBlur(4))
        F.img.paste(shd, (int(x + 5), int(y + 6)), shd)
    F.img.paste(im2, (int(x), int(y)), im2)

def hud(F, t, f, spd):
    ha = clamp((t - 6.0) / 0.8) * (1 - clamp((t - 56.6) / 0.6))
    if ha <= 0: return
    prog = clamp(CAMZ[f] / CAMZ[-1])
    minimap(F, prog, ha)
    # speed
    kmh = int(spd / 1.15 * 68) if spd > 0 else 0
    shear_text(F, f"{kmh}", font("anton", 110), (255, 255, 255), (1830, 870), ha, anchor="r")
    shear_text(F, "KM/H", font("Inter-BlackItalic", 28), (255, 200, 80), (1830, 1000), ha, anchor="r", shadow=True)
    for i in range(12):
        on = i < int(12 * clamp(kmh / 80))
        F.d.rectangle((1560 + i * 22, 1035, 1576 + i * 22, 1045), fill=scale((255, 200, 80) if on else (80, 80, 90), ha))
    # clock / weather chip
    mins = 47 + int(t / 20)
    shear_text(F, f"23:{mins:02d}", font("Inter-BlackItalic", 40), (255, 255, 255), (1850, 40), ha, anchor="r")
    shear_text(F, "14°C  ·  AQI 318  ·  HAZY", font("Inter-BoldItalic", 22), (255, 170, 120), (1850, 96), ha, anchor="r")
    # objectives
    obj = None
    if 9 < t < 15.5: obj = ("Drive to ", "Vasant Vihar", ".")
    elif 38 < t < 44: obj = ("Head to the ", "market", " and find parking.")
    if obj:
        oa = clamp((t - (9 if t < 20 else 38)) / 0.4) * clamp(((15.5 if t < 20 else 44) - t) / 0.4)
        fnt = font("Inter-SemiBold", 38)
        full = "".join(obj)
        tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
        x = W / 2 - tmp.textlength(full, font=fnt) / 2; y = 990
        for part, col in zip(obj, [(255, 255, 255), (255, 200, 60), (255, 255, 255)]):
            F.d.text((x + 2, y + 3), part, font=fnt, fill=(0, 0, 0))
            F.d.text((x, y), part, font=fnt, fill=scale(col, oa) if oa < 1 else col)
            x += tmp.textlength(part, font=fnt)
    # location cards
    for (t0, name, sub) in [(7.0, "Vasant Kunj", "SOUTH DELHI"), (31.0, "Vasant Vihar", "SOUTH DELHI")]:
        la = clamp((t - t0) / 0.5) * clamp((t0 + 5.2 - t) / 0.6)
        if la > 0:
            shear_text(F, name, font("anton", 96), (255, 255, 255), (1840, 640), la, anchor="r")
            shear_text(F, sub, font("Inter-BlackItalic", 30), (255, 200, 80), (1830, 770), la, anchor="r")

# ------------------------------------------------------------------ frame
def render_frame(f):
    t = f / FPS
    camZ = CAMZ[f]
    spd = speed_at(t)
    base = int(camZ // SEG); pct = (camZ % SEG) / SEG
    s0 = segs[base]
    camY = s0.y1 + (s0.y2 - s0.y1) * pct + CAM_H
    playerX = 0.0 + 0.06 * math.sin(t * 0.35)
    camX = playerX * ROAD
    # background (parallax with accumulated curvature)
    bgoff = sum(segs[i].curve for i in range(0, base, 4)) * 4 * 6
    img = SKY.crop((0, 0, W, H)).copy() if SKY.height >= H else None
    img = Image.new("RGB", (W, H), SMOG); img.paste(SKY, (0, 0))
    for layer, par, yoff in ((SKY_HILLS, 0.25, -40), (SKY_FAR, 0.45, -10), (SKY_NEAR, 0.8, 30)):
        ox = int(-(bgoff * par) % W) - W
        img.paste(layer, (ox, HOR - 420 + yoff), layer)
    F = Frame(img)
    # plane
    px = (t * 70 + 300) % (W + 400) - 200; py = 120 + px * 0.05
    if int(t * 2) % 2 == 0: F.gdot(px, py, 10, (255, 80, 80))
    F.dot(px, py, 2, (255, 255, 255))
    F.gdot(W * 0.5, HOR + 10, 520, (20, 11, 10))
    # project segments
    proj = []
    x, dx = 0.0, -(s0.curve * pct)
    for n in range(DRAW):
        i = base + n
        if i + 1 >= len(segs): break
        s = segs[i]
        z1 = i * SEG - camZ; z2 = (i + 1) * SEG - camZ
        if z1 < 1: z1 = 1
        sc1 = CAM_DEPTH / z1; sc2 = CAM_DEPTH / z2
        X1 = W / 2 + sc1 * (x - camX) * W / 2; Y1 = HOR - sc1 * (s.y1 - camY) * H / 2; RW1 = sc1 * ROAD * W / 2
        X2 = W / 2 + sc2 * (x + dx - camX) * W / 2; Y2 = HOR - sc2 * (s.y2 - camY) * H / 2; RW2 = sc2 * ROAD * W / 2
        proj.append((i, n, X1, Y1, RW1, X2, Y2, RW2, sc1))
        x += dx; dx += s.curve
    # vehicles bucketed by segment
    vb = {}
    for (kind, v, lane, z0, col, seed) in VEH:
        z = z0 + v * f
        if z > camZ + 60 and z < camZ + DRAW * SEG:
            vb.setdefault(int(z // SEG), []).append((kind, lane, z, col, seed))
    d = F.d
    for (i, n, X1, Y1, RW1, X2, Y2, RW2, sc1) in reversed(proj):
        s = segs[i]
        fog = (n / DRAW) ** 1.15 * 0.95
        if Y2 >= Y1 - 0.01 and n > 2:  # hidden behind hill
            pass
        lit = s.light * (1 - fog)
        side = fogc(mix((18, 18, 20), (60, 46, 34), lit * 0.6), fog)
        d.polygon([(0, Y2), (W, Y2), (W, Y1), (0, Y1)], fill=side)
        foot = fogc(mix((44, 42, 44), (110, 85, 60), lit * 0.6), fog)
        d.polygon([(X1 - RW1 * 1.35, Y1), (X2 - RW2 * 1.35, Y2), (X2 + RW2 * 1.35, Y2), (X1 + RW1 * 1.35, Y1)], fill=foot)
        kc = (230, 200, 40) if s.kerb else (25, 25, 25)
        d.polygon([(X1 - RW1 * 1.08, Y1), (X2 - RW2 * 1.08, Y2), (X2 + RW2 * 1.08, Y2), (X1 + RW1 * 1.08, Y1)], fill=fogc(kc, fog))
        asph = mix((30, 30, 36) if (i // 2) % 2 else (34, 34, 40), (85, 62, 44), lit * 0.55)
        d.polygon([(X1 - RW1, Y1), (X2 - RW2, Y2), (X2 + RW2, Y2), (X1 + RW1, Y1)], fill=fogc(asph, fog))
        if (i // 3) % 2 == 0:
            for lx in (-0.33, 0.33):
                w1, w2 = RW1 * 0.018, RW2 * 0.018
                d.polygon([(X1 + RW1 * lx - w1, Y1), (X2 + RW2 * lx - w2, Y2), (X2 + RW2 * lx + w2, Y2), (X1 + RW1 * lx + w1, Y1)], fill=fogc((200, 200, 190), fog))
        # wet sheen streaks under lamps
        if lit > 0.7 and n < 60:
            for lx in (-1.0, 1.0):
                F.g.line(((X1 + RW1 * lx * 0.8) / GS, Y1 / GS, (X2 + RW2 * lx * 0.8) / GS, Y2 / GS), fill=scale(SODIUM, 0.35 * lit), width=2)
        if s.wall:
            wh1 = sc1 * 480 * W / 2; wh2 = CAM_DEPTH / max(1, (i + 1) * SEG - camZ) * 480 * W / 2
            for sd in (-1, 1):
                xa, xb = X1 + RW1 * 1.38 * sd, X2 + RW2 * 1.38 * sd
                d.polygon([(xa, Y1), (xb, Y2), (xb, Y2 - wh2), (xa, Y1 - wh1)], fill=fogc(mix((78, 72, 64), (140, 110, 80), lit * 0.5), fog))
                d.line([(xa, Y1 - wh1), (xb, Y2 - wh2)], fill=fogc((120, 115, 105), fog), width=max(1, int(sc1 * 60 * W / 2)))
        k = sc1 * W / 2
        if n < 2: continue
        for (off, kind, seed) in s.sprites:
            sx = X1 + RW1 * off
            if kind != "gantry" and (sx < -2500 * k * 3 or sx > W + 2500 * k * 3): continue
            if kind == "lamp": lamp(F, sx, Y1, k, fog, 1 if off > 0 else -1)
            elif kind == "tree": tree(F, sx, Y1, k, fog, seed)
            elif kind == "bigtree": tree(F, sx, Y1, k, fog, seed, big=True)
            elif kind == "flats": flats(F, sx, Y1, k, fog, seed)
            elif kind == "mall": mall(F, sx, Y1, k, fog)
            elif kind == "billboard": billboard(F, sx, Y1, k, fog, seed)
            elif kind == "gantry": gantry(F, X1, Y1, k, fog, RW1)
            elif kind == "bungalow": bungalow(F, sx, Y1, k, fog, seed)
            elif kind == "gate": gate(F, sx, Y1, k, fog, seed, t)
            elif kind == "stall": stall(F, sx, Y1, k, fog, seed, t)
            elif kind == "cinema": cinema(F, sx, Y1, k, fog, t)
            elif kind == "foodsign": foodsign(F, sx, Y1, k, fog, seed)
        for (kind, lane, z, col, seed) in sorted(vb.get(i, []), key=lambda v: -v[2]):
            u = (z % SEG) / SEG
            vx = X1 + (X2 - X1) * u + (RW1 + (RW2 - RW1) * u) * lane
            vy = Y1 + (Y2 - Y1) * u
            kk = CAM_DEPTH / (z - camZ) * W / 2
            vehicle(F, kind, vx, vy, kk, fog, col, seed, t)
    # player car
    cur = segs[base].curve
    sway = -cur * 120 - math.sin(t * 0.35) * 30
    bounce = (math.sin(t * 9) * 2 + math.sin(t * 13.7) * 1.5) * clamp(spd)
    brake = clamp((t - 47) / 1.0) * (1 - clamp((t - 57) / 1)) if t > 47 else 0
    player_car(F, t, sway, bounce, brake)
    hud(F, t, f, spd)
    img = F.finish(1.0)
    from PIL import ImageEnhance
    img = ImageEnhance.Color(ImageEnhance.Contrast(img).enhance(1.18)).enhance(1.12)
    d = ImageDraw.Draw(img)
    # title sequence
    ta = clamp(t / 0.8) * (1 - clamp((t - 5.2) / 0.8))
    if ta > 0:
        dark = Image.new("RGB", (W, H), (0, 0, 0))
        img = Image.blend(img, dark, 0.45 * ta)
        F2 = Frame(img)
        shear_text(F2, "NIGHT DRIVE", font("Inter-BlackItalic", 34), (255, 200, 80), (W / 2, 300), ta, anchor="c")
        shear_text(F2, "SOUTH DELHI", font("anton", 190), (255, 255, 255), (W / 2, 350), ta, anchor="c")
        shear_text(F2, "VASANT KUNJ  ·  VASANT VIHAR", font("Inter-BlackItalic", 40), (255, 140, 170), (W / 2, 600), ta * clamp((t - 0.8) / 0.6), anchor="c")
        img = F2.img
    ea = clamp((t - 56.8) / 0.6)
    if ea > 0:
        img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.5 * ea)
        F2 = Frame(img)
        shear_text(F2, "DESTINATION REACHED", font("anton", 150), (255, 200, 60), (W / 2, 390), ea, anchor="c")
        shear_text(F2, "VASANT VIHAR  ·  NEW DELHI", font("Inter-BlackItalic", 40), (255, 255, 255), (W / 2, 590), ea * clamp((t - 57.4) / 0.5), anchor="c")
        img = F2.img
    fade = min(clamp(t / 0.6), clamp((DUR - t) / 0.8))
    if fade < 1: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, fade)
    return img

if __name__ == "__main__":
    os.makedirs("/home/claude/delhi/out", exist_ok=True)
    if sys.argv[1] == "stills":
        for tt in sys.argv[2:]:
            render_frame(int(float(tt) * FPS)).save(f"/home/claude/delhi/out/s_{tt}.png")
    elif sys.argv[1] == "render":
        a, b = int(sys.argv[2]), int(sys.argv[3])
        out = f"/home/claude/delhi/out/part_{a:04d}.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
        for fr in range(a, b):
            p.stdin.write(render_frame(fr).tobytes())
        p.stdin.close(); p.wait(); os.replace(out + ".tmp.mp4", out); print("done", a, b)
    elif sys.argv[1] == "info":
        print("segs", len(segs), "VV", VV_START, "gantry", GANTRY, "market", MARKET)
