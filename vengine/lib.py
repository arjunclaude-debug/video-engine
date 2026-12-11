"""Shared drawing library for 'After the Collision': bilingual text, anti-aliased layers,
landscapes, plants, animal silhouettes, relief map of South Asia, globe glue."""
import json, math, os, sys
from .paths import FONTS, DATA
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

from . import core as E
from .core import W, H, FPS, clamp, ease, ease_io, mix, scale, Frame

LANG = os.environ.get("LANG_V", "en")

# ------------------------------------------------------------------ colours
INK = (6, 9, 16)
WHITE = (244, 246, 250)
CREAM = (250, 238, 214)
MUTED = (168, 178, 196)
AMBER = (245, 166, 35)
GOLD = (255, 205, 110)
TEAL = (70, 215, 175)
BLUE = (100, 170, 255)
RED = (250, 90, 70)
GREEN = (120, 210, 120)
PURPLE = (170, 110, 240)

# ------------------------------------------------------------------ fonts
IDIR = str(FONTS) + "/"
HF = str(FONTS / "NotoSansDevanagari.ttf")
SF = str(FONTS / "NotoSerifDevanagari.ttf")
_fc = {}
def fnt(size, w=600, disp=False, lang=None):
    lang = lang or LANG
    k = (size, w, disp, lang)
    if k in _fc: return _fc[k]
    if lang == "hi":
        f = ImageFont.truetype(SF if disp else HF, size, layout_engine=ImageFont.Layout.RAQM)
        f.set_variation_by_axes([w, 100])
    else:
        nm = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}[w]
        f = ImageFont.truetype(IDIR + ("InterDisplay-" if disp else "Inter-") + nm + ".otf", size)
    _fc[k] = f
    return f

def T(pair):
    """pair = (english, hindi) or plain str."""
    if isinstance(pair, str): return pair
    return pair[0] if LANG == "en" else pair[1]

def put(F, text, size, col, xy, a=1.0, anchor="l", w=600, disp=False, glow=0.0, dy=0.0, track=0):
    text = T(text)
    f = fnt(size, w, disp)
    sp = track if LANG == "en" else 0       # never letter-space Devanagari
    E.put(F, text, f, col, xy, a, anchor, glow, sp, dy)

def tw(text, size, w=600, disp=False):
    return ImageDraw.Draw(Image.new("L", (1, 1))).textlength(T(text), font=fnt(size, w, disp))

def wrap(text, size, width, w=600, disp=False):
    return E.wrap(T(text), fnt(size, w, disp), width)

def fade(t, s, d=0.8, e=None, o=0.6): return E.fade(t, s, d, e, o)

def kicker_title(F, t, kick, title, sub=None, x=110, y=110, t0=0.0, t1=None, col=AMBER, tsize=66, width=760):
    a = fade(t, t0, 0.8, t1)
    if a <= 0: return y
    put(F, kick, 25 if LANG == "en" else 29, col, (x, y), a, w=700, track=4, dy=(1 - a) * 10)
    y += 52
    lh = int(tsize * (1.18 if LANG == "en" else 1.32))
    for ln in wrap(title, tsize, width, 700, True):
        put(F, ln, tsize, WHITE, (x, y), a, w=700, disp=True, dy=(1 - a) * 16); y += lh
    if sub:
        y += 8
        for ln in wrap(sub, 31, width, 500):
            put(F, ln, 31, MUTED, (x, y), fade(t, t0 + 0.4, 0.8, t1), w=500); y += 46
    return y

def tag(F, t, text, xy, t0, t1=None, col=WHITE, size=26, anchor="c", sub=None, box=True):
    """A pill label. Returns alpha."""
    a = fade(t, t0, 0.6, t1)
    if a <= 0: return 0
    x, y = xy
    wdt = max(tw(text, size, 700), tw(sub, size - 6, 500) if sub else 0) + 36
    hgt = size * 1.9 + ((size - 6) * 1.5 if sub else 0)
    x0 = x - wdt / 2 if anchor == "c" else (x if anchor == "l" else x - wdt)
    if box:
        ov = Image.new("RGBA", (int(wdt), int(hgt)), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle((0, 0, wdt - 1, hgt - 1), 14, fill=(8, 12, 20, int(190 * a)),
                                             outline=col + (int(140 * a),), width=2)
        F.img.paste(ov, (int(x0), int(y - hgt / 2)), ov)
    cy = y - hgt / 2 + size * 0.32
    put(F, text, size, col, (x0 + wdt / 2, cy - 6), a, "c", 700)
    if sub: put(F, sub, size - 6, MUTED, (x0 + wdt / 2, cy + size * 1.25), a, "c", 500)
    return a

def leader(F, p0, p1, col, a, width=2):
    if a <= 0: return
    F.d.line((p0, p1), fill=mix(INK, col, a), width=width)
    F.dot(p0[0], p0[1], 5, mix(INK, col, a))

# ------------------------------------------------------------------ anti-aliased layers
class AA:
    """Draw shapes at 2x into an L mask and composite one colour; supports alpha."""
    S = 2
    def __init__(self, F, col, alpha=1.0):
        self.F, self.col, self.alpha = F, col, alpha
        self.m = Image.new("L", (W * 2, H * 2), 0)
        self.d = ImageDraw.Draw(self.m)
        self.mx = None
    def _p(self, pts):
        if self.mx is None: return [(x * 2, y * 2) for x, y in pts]
        return [((2 * self.mx - x) * 2, y * 2) for x, y in pts]
    def poly(self, pts, v=255): self.d.polygon(self._p(pts), fill=v); return self
    def ell(self, x, y, rx, ry=None, v=255):
        ry = rx if ry is None else ry
        if self.mx is not None: x = 2 * self.mx - x
        self.d.ellipse((2 * (x - rx), 2 * (y - ry), 2 * (x + rx), 2 * (y + ry)), fill=v); return self
    def line(self, pts, w, v=255):
        P = self._p(pts)
        self.d.line(P, fill=v, width=max(1, int(w * 2)), joint="curve")
        r = w
        for x, y in (P[0], P[-1]): self.d.ellipse((x - r, y - r, x + r, y + r), fill=v)
        return self
    def done(self):
        if self.alpha <= 0.003: return
        bb = self.m.getbbox()
        if not bb: return
        x0, y0, x1, y1 = (bb[0] // 2) * 2, (bb[1] // 2) * 2, min(W * 2, (bb[2] // 2 + 1) * 2), min(H * 2, (bb[3] // 2 + 1) * 2)
        m = self.m.crop((x0, y0, x1, y1)).reduce(2)
        if self.alpha < 0.999: m = m.point(lambda v: int(v * self.alpha))
        self.F.img.paste(self.col, (x0 // 2, y0 // 2, x0 // 2 + m.width, y0 // 2 + m.height), m)

def taper(pts, w0, w1):
    """polyline -> polygon with linearly varying width."""
    pts = np.array(pts, float); n = len(pts)
    L, R = [], []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        dx, dy = b - a; ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = (w0 + (w1 - w0) * i / max(n - 1, 1)) / 2
        L.append((pts[i][0] + nx * w, pts[i][1] + ny * w)); R.append((pts[i][0] - nx * w, pts[i][1] - ny * w))
    return L + R[::-1]

def bez(p0, p1, p2, n=12):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = map(np.array, (p0, p1, p2))
    return [tuple(p) for p in ((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2)]

def ellpts(cx, cy, rx, ry, n=28, rot=0.0):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return out

# ------------------------------------------------------------------ skies, haze, noise
_cache = {}
def sky(top, mid, bot, horizon=0.62):
    k = ("sky", top, mid, bot, horizon)
    if k in _cache: return _cache[k]
    y = np.linspace(0, 1, H)[:, None]
    t, m, b = (np.array(c, np.float32) for c in (top, mid, bot))
    f1 = np.clip(y / horizon, 0, 1); f2 = np.clip((y - horizon) / (1 - horizon), 0, 1)
    col = np.where(y < horizon, t + (m - t) * f1 ** 1.4, m + (b - m) * f2)
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).reshape(H, W, 3).clip(0, 255).astype(np.uint8))
    _cache[k] = img
    return img

def noise_strip(seed, w=W * 2, h=260, blur=18):
    k = ("ns", seed, w, h)
    if k in _cache: return _cache[k]
    r = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    for o, amp in ((6, 1), (14, .5), (32, .25)):
        n = r.random((max(2, h * o // 400), o * w // 400)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    yy = np.linspace(-1, 1, h)[:, None]
    acc *= np.exp(-yy ** 2 * 3)
    m = Image.fromarray((acc * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    _cache[k] = m
    return m

def mist(F, y, col, a, t, speed=8, seed=1, h=260):
    if a <= 0: return
    m = noise_strip(seed, h=h)
    off = int(t * speed) % W
    crop = m.crop((off, 0, off + W, h)).point(lambda v: int(v * a))
    F.img.paste(col, (0, int(y - h / 2), W, int(y - h / 2) + h), crop)

def rays(F, x, y, a, t, col=(255, 230, 170), n=7):
    if a <= 0: return
    ov = Image.new("L", (W // 2, H // 2), 0); d = ImageDraw.Draw(ov)
    for k in range(n):
        ang = math.radians(100 + k * 9 + math.sin(t * 0.3 + k) * 2)
        wdt = 0.035 + 0.02 * math.sin(k * 1.7)
        p0 = (x / 2, y / 2)
        p1 = (x / 2 + math.cos(ang - wdt) * 1400, y / 2 + math.sin(ang - wdt) * 1400)
        p2 = (x / 2 + math.cos(ang + wdt) * 1400, y / 2 + math.sin(ang + wdt) * 1400)
        d.polygon([p0, p1, p2], fill=int(40 + 20 * math.sin(t * 0.5 + k * 2)))
    ov = ov.filter(ImageFilter.GaussianBlur(12)).resize((W, H)).point(lambda v: int(v * a))
    F.img.paste(col, (0, 0, W, H), ov)

def ridge(seed, base, amp, rough=0.5, n=9, w=W + 400):
    """Return xs, ys arrays of a mountain/hill profile."""
    k = ("ridge", seed, base, amp, rough, n)
    if k in _cache: return _cache[k]
    r = np.random.default_rng(seed)
    xs = np.linspace(-200, w - 200, 400)
    ys = np.zeros_like(xs)
    for o in range(n):
        f = 2 ** o; ph = r.uniform(0, 6.28); ph2 = r.uniform(0, 6.28)
        ys += (rough ** o) * (np.abs(np.sin(xs / w * math.pi * f * 1.3 + ph)) * 0.7 + 0.3 * np.sin(xs / w * 7 * f + ph2))
    ys = (ys - ys.min()) / (ys.max() - ys.min())
    ys = base - ys * amp
    _cache[k] = (xs, ys)
    return xs, ys

def draw_ridge(F, seed, base, amp, col, rise=1.0, shift=0.0, rough=0.5, snow=None, snow_a=1.0):
    xs, ys = ridge(seed, base, amp, rough)
    ys2 = base - (base - ys) * rise
    pts = [(x + shift, y) for x, y in zip(xs, ys2)] + [(W + 300, H + 10), (-300, H + 10)]
    L = AA(F, col); L.poly(pts); L.done()
    if snow is not None and rise > 0.55:
        lim = base - amp * rise * 0.62
        S = AA(F, snow, snow_a * clamp((rise - 0.55) / 0.3))
        seg = []
        for x, y in zip(xs, ys2):
            if y < lim: seg.append((x + shift, y))
            elif seg:
                if len(seg) > 1:
                    top = seg; bot = [(px, min(lim, py + 26 + 12 * math.sin(px * 0.07))) for px, py in seg[::-1]]
                    S.poly(top + bot)
                seg = []
        S.done()

# ------------------------------------------------------------------ plants
def fern(L, x, y, s, sway=0.0):
    for k in range(7):
        ang = math.radians(-90 + (k - 3) * 24 + sway * 6)
        ln = s * (0.8 + 0.25 * math.cos(k))
        tip = (x + math.cos(ang) * ln, y + math.sin(ang) * ln)
        mid = (x + math.cos(ang) * ln * 0.5 + 6 * math.sin(ang), y + math.sin(ang) * ln * 0.5 - s * 0.12)
        L.poly(taper(bez((x, y), mid, tip, 10), s * 0.09, 1))

def cycad(L, x, y, s, sway=0.0):
    L.poly([(x - s * 0.08, y), (x - s * 0.06, y - s * 0.45), (x + s * 0.06, y - s * 0.45), (x + s * 0.08, y)])
    tx, ty = x, y - s * 0.45
    for k in range(9):
        ang = math.radians(-170 + k * 20 + sway * 5)
        ln = s * 0.55
        tip = (tx + math.cos(ang) * ln, ty + math.sin(ang) * ln * 0.6 + s * 0.12)
        mid = (tx + math.cos(ang) * ln * 0.5, ty + math.sin(ang) * ln * 0.5 - s * 0.1)
        L.poly(taper(bez((tx, ty), mid, tip, 10), s * 0.07, 1))

def araucaria(L, x, y, s, sway=0.0):
    L.poly(taper([(x, y), (x + sway * 3, y - s)], s * 0.05, s * 0.02))
    for k in range(7):
        yy = y - s * (0.35 + k * 0.1)
        wdt = s * (0.32 - k * 0.035)
        L.poly([(x + sway * 3 * (k / 7) - wdt, yy + s * 0.03), (x + sway * 3 * (k / 7), yy - s * 0.06), (x + sway * 3 * (k / 7) + wdt, yy + s * 0.03)])
        L.ell(x + sway * 3 * (k / 7) - wdt, yy + s * 0.02, s * 0.03, s * 0.025)
        L.ell(x + sway * 3 * (k / 7) + wdt, yy + s * 0.02, s * 0.03, s * 0.025)

def dipterocarp(L, x, y, s, seed=0, sway=0.0):
    r = np.random.default_rng(seed)
    top = y - s
    L.poly(taper([(x, y + 4), (x + sway * 2, top + s * 0.1)], s * 0.055, s * 0.03))
    # buttress roots
    L.poly([(x - s * 0.09, y + 4), (x - s * 0.02, y - s * 0.12), (x, y + 4)])
    L.poly([(x + s * 0.09, y + 4), (x + s * 0.02, y - s * 0.12), (x, y + 4)])
    for k in range(9):
        cx = x + sway * 2 + r.uniform(-0.22, 0.22) * s
        cy = top + r.uniform(-0.04, 0.08) * s
        L.ell(cx, cy, s * r.uniform(0.1, 0.16), s * r.uniform(0.05, 0.08))
    for k in (-1, 1):
        L.poly(taper([(x + sway * 2, top + s * 0.18), (x + sway * 2 + k * s * 0.15, top + s * 0.03)], s * 0.02, s * 0.01))

def broadleaf(L, x, y, s, seed=0, sway=0.0):
    r = np.random.default_rng(seed)
    L.poly(taper([(x, y + 4), (x + sway * 2, y - s * 0.55)], s * 0.07, s * 0.04))
    for k in range(8):
        L.ell(x + sway * 2 + r.uniform(-0.28, 0.28) * s, y - s * r.uniform(0.55, 0.95), s * r.uniform(0.15, 0.24), s * r.uniform(0.12, 0.18))

def acacia(L, x, y, s, seed=0, sway=0.0):
    r = np.random.default_rng(seed)
    L.poly(taper([(x, y + 4), (x + s * 0.04, y - s * 0.5)], s * 0.05, s * 0.03))
    for k in (-1, 1):
        L.poly(taper([(x + s * 0.03, y - s * 0.4), (x + k * s * 0.25, y - s * 0.62)], s * 0.03, s * 0.015))
    for k in range(6):
        L.ell(x + sway * 2 + r.uniform(-0.35, 0.35) * s, y - s * r.uniform(0.62, 0.72), s * r.uniform(0.14, 0.2), s * 0.05)

def palm(L, x, y, s, sway=0.0):
    tip = (x + s * 0.12 + sway * 3, y - s)
    L.poly(taper(bez((x, y), (x + s * 0.02, y - s * 0.5), tip, 10), s * 0.05, s * 0.03))
    for k in range(8):
        ang = math.radians(-180 + k * 26 + sway * 4)
        ln = s * 0.42
        end = (tip[0] + math.cos(ang) * ln, tip[1] + math.sin(ang) * ln * 0.5 + s * 0.18)
        mid = (tip[0] + math.cos(ang) * ln * 0.5, tip[1] + math.sin(ang) * ln * 0.3 - s * 0.05)
        L.poly(taper(bez(tip, mid, end, 10), s * 0.06, 1))

def grass(L, x0, x1, y, h, t, dens=1.0, seed=3, grow=1.0):
    if grow <= 0: return
    r = np.random.default_rng(seed)
    n = int((x1 - x0) / 7 * dens)
    xs = r.uniform(x0, x1, n); hs = r.uniform(0.5, 1.0, n) * h * grow; ph = r.uniform(0, 6.28, n)
    for x, hh, p in zip(xs, hs, ph):
        bend = math.sin(t * 1.3 + p + x * 0.01) * hh * 0.18 + hh * 0.08
        L.poly(taper(bez((x, y), (x + bend * 0.3, y - hh * 0.5), (x + bend, y - hh), 6), 4, 0.5))

# ------------------------------------------------------------------ animals (side view, facing right; x,y = ground under body centre)
def legs(L, pts, length, w, phase, amp=0.35, front_w=None):
    for i, (hx, hy) in enumerate(pts):
        ph = phase + (0 if i in (0, 3) else math.pi)
        sw = math.sin(ph) * amp
        kx = hx + math.sin(sw) * length * 0.5
        ky = hy + length * 0.5
        lift = max(0, math.cos(ph)) * length * 0.08
        fx = hx + math.sin(sw * 1.4) * length * 0.55
        fy = hy + length - lift
        L.line([(hx, hy), (kx, ky), (fx, fy)], w if not front_w or i < 2 else front_w)

def titanosaur(L, x, y, s, phase=0.0):
    by = y - s * 0.62
    L.poly(ellpts(x, by, s * 0.42, s * 0.2))
    nb = (x + s * 0.32, by - s * 0.08)
    head = (x + s * 0.78, by - s * 0.78 + math.sin(phase * 0.5) * s * 0.02)
    L.poly(taper(bez(nb, (x + s * 0.6, by - s * 0.1), head, 16), s * 0.17, s * 0.06))
    L.poly(ellpts(head[0] + s * 0.05, head[1] + s * 0.01, s * 0.08, s * 0.04, rot=0.15))
    tail = bez((x - s * 0.35, by - s * 0.02), (x - s * 0.75, by + s * 0.05), (x - s * 1.15, by + s * 0.32), 16)
    L.poly(taper(tail, s * 0.18, s * 0.015))
    legs(L, [(x + s * 0.25, by + s * 0.05), (x - s * 0.25, by + s * 0.05), (x + s * 0.18, by + s * 0.08), (x - s * 0.3, by + s * 0.08)],
         s * 0.55, s * 0.12, phase, 0.22)

def rajasaurus(L, x, y, s, phase=0.0, lean=0.0):
    by = y - s * 0.62
    L.poly(ellpts(x, by, s * 0.3, s * 0.16, rot=lean))
    tail = bez((x - s * 0.2, by - s * 0.02), (x - s * 0.6, by - s * 0.08), (x - s * 1.0, by - s * 0.02), 14)
    L.poly(taper(tail, s * 0.22, s * 0.02))
    neck = (x + s * 0.3, by - s * 0.12)
    hx, hy = x + s * 0.5, by - s * 0.24
    L.poly(taper([(x + s * 0.15, by - s * 0.02), neck, (hx, hy)], s * 0.18, s * 0.14))
    jaw = math.sin(phase * 0.7) * 0.06
    L.poly([(hx - s * 0.06, hy - s * 0.08), (hx + s * 0.22, hy - s * 0.04), (hx + s * 0.24, hy + s * 0.02), (hx - s * 0.04, hy + s * 0.05)])
    L.poly([(hx - s * 0.04, hy + s * 0.03), (hx + s * 0.2, hy + s * 0.04 + jaw * s), (hx - s * 0.02, hy + s * 0.09)])
    L.poly([(hx + s * 0.02, hy - s * 0.07), (hx + s * 0.06, hy - s * 0.14), (hx + s * 0.09, hy - s * 0.06)])  # horn
    L.line([(x + s * 0.22, by + s * 0.05), (x + s * 0.3, by + s * 0.12)], s * 0.025)
    for i, ph in enumerate((phase, phase + math.pi)):
        hx2, hy2 = x - s * 0.02 + i * s * 0.03, by + s * 0.05
        sw = math.sin(ph) * 0.4
        L.line([(hx2, hy2), (hx2 + s * 0.14 + math.sin(sw) * s * 0.08, hy2 + s * 0.28),
                (hx2 + math.sin(sw) * s * 0.2, y - max(0, math.cos(ph)) * s * 0.04)], s * 0.09 if i else s * 0.11)

def quad(L, x, y, s, phase, body=(0.32, 0.13), leg=0.42, legw=0.05, neck=((0.28, -0.1), (0.4, -0.2)),
         head=(0.13, 0.06, 0.3), tail=((-0.3, -0.05), (-0.45, 0.0), (-0.55, 0.12)), tailw=(0.04, 0.01), amp=0.35, extra=None):
    by = y - s * (leg + body[1] * 0.6)
    L.poly(ellpts(x, by, s * body[0], s * body[1]))
    n0 = (x + s * neck[0][0], by + s * neck[0][1]); n1 = (x + s * neck[1][0], by + s * neck[1][1])
    L.poly(taper([n0, n1], s * body[1] * 1.3, s * head[1] * 1.6))
    L.poly(ellpts(n1[0] + s * head[0] * 0.6, n1[1] + s * head[1] * 0.3, s * head[0], s * head[1], rot=head[2]))
    T_ = [(x + s * a, by + s * b) for a, b in tail]
    L.poly(taper(bez(*T_, 10), s * tailw[0], s * tailw[1]))
    hip = [(x + s * body[0] * 0.65, by + s * body[1] * 0.4), (x - s * body[0] * 0.65, by + s * body[1] * 0.4),
           (x + s * body[0] * 0.55, by + s * body[1] * 0.5), (x - s * body[0] * 0.75, by + s * body[1] * 0.5)]
    legs(L, hip, s * (leg + body[1] * 0.1), s * legw, phase, amp)
    if extra: extra(L, x, by, s, n1)
    return by, n1

def cambaytherium(L, x, y, s, phase=0.0):
    return quad(L, x, y, s, phase, body=(0.33, 0.15), leg=0.34, legw=0.06, neck=((0.25, -0.08), (0.38, -0.16)),
                head=(0.12, 0.065, 0.45), tail=((-0.3, -0.06), (-0.36, 0.02), (-0.38, 0.08)), tailw=(0.04, 0.015))

def indohyus(L, x, y, s, phase=0.0, crouch=0.0):
    return quad(L, x, y, s, phase, body=(0.3, 0.1), leg=0.45 - crouch * 0.15, legw=0.03, neck=((0.25, -0.05), (0.36, -0.16)),
                head=(0.11, 0.045, 0.35), tail=((-0.28, -0.04), (-0.5, -0.02), (-0.7, 0.1)), tailw=(0.04, 0.01))

def pakicetus(L, x, y, s, phase=0.0):
    return quad(L, x, y, s, phase, body=(0.33, 0.11), leg=0.33, legw=0.045, neck=((0.28, -0.06), (0.4, -0.12)),
                head=(0.17, 0.05, 0.12), tail=((-0.3, -0.04), (-0.55, -0.02), (-0.75, 0.08)), tailw=(0.06, 0.01))

def ambulocetus(L, x, y, s, phase=0.0):
    by = y
    L.poly(ellpts(x, by, s * 0.4, s * 0.09))
    L.poly(taper(bez((x - s * 0.35, by), (x - s * 0.6, by + s * 0.01), (x - s * 0.85, by - s * 0.04 + math.sin(phase) * s * 0.04), 10), s * 0.12, s * 0.02))
    L.poly([(x + s * 0.3, by - s * 0.07), (x + s * 0.72, by - s * 0.02), (x + s * 0.72, by + s * 0.02), (x + s * 0.3, by + s * 0.06)])
    for k, xx in enumerate((x + s * 0.22, x - s * 0.25)):
        ph = phase + k * math.pi
        L.line([(xx, by + s * 0.05), (xx + math.sin(ph) * s * 0.08, by + s * 0.16), (xx + s * 0.08 + math.sin(ph) * s * 0.1, by + s * 0.2)], s * 0.045)

def whale(L, x, y, s, phase=0.0):
    flex = math.sin(phase) * 0.08
    body = [(x + s * 0.5, y)]
    top = bez((x + s * 0.5, y), (x + s * 0.1, y - s * 0.2), (x - s * 0.55, y - s * 0.03 + flex * s), 16)
    bot = bez((x - s * 0.55, y + s * 0.01 + flex * s), (x + s * 0.05, y + s * 0.18), (x + s * 0.5, y + s * 0.02), 16)
    L.poly(top + bot)
    tx, ty = x - s * 0.55, y - s * 0.01 + flex * s
    L.poly([(tx, ty), (tx - s * 0.12, ty - s * 0.12 - flex * s), (tx - s * 0.06, ty), (tx - s * 0.12, ty + s * 0.12 - flex * s)])
    L.poly([(x - s * 0.02, y - s * 0.1), (x - s * 0.1, y - s * 0.16), (x - s * 0.1, y - s * 0.08)])
    L.poly([(x + s * 0.2, y + s * 0.08), (x + s * 0.06, y + s * 0.2), (x + s * 0.12, y + s * 0.07)])

def horse(L, x, y, s, phase=0.0):
    return quad(L, x, y, s, phase, body=(0.3, 0.12), leg=0.42, legw=0.035, neck=((0.22, -0.08), (0.36, -0.3)),
                head=(0.12, 0.05, 0.9), tail=((-0.28, -0.06), (-0.36, 0.02), (-0.38, 0.2)), tailw=(0.06, 0.03))

def rhino(L, x, y, s, phase=0.0):
    def horn(L, x, by, s, n1):
        hx, hy = n1[0] + s * 0.2, n1[1] + s * 0.02
        L.poly([(hx - s * 0.04, hy), (hx + s * 0.02, hy - s * 0.12), (hx + s * 0.03, hy)])
    return quad(L, x, y, s, phase, body=(0.36, 0.17), leg=0.22, legw=0.07, neck=((0.3, -0.04), (0.42, 0.02)),
                head=(0.15, 0.08, 0.35), tail=((-0.34, -0.08), (-0.38, 0.0), (-0.39, 0.06)), tailw=(0.03, 0.01), extra=horn)

def tapir(L, x, y, s, phase=0.0):
    def trunk(L, x, by, s, n1):
        L.poly(taper([(n1[0] + s * 0.2, n1[1] + s * 0.04), (n1[0] + s * 0.27, n1[1] + s * 0.12)], s * 0.05, s * 0.02))
    return quad(L, x, y, s, phase, body=(0.34, 0.16), leg=0.26, legw=0.055, neck=((0.28, -0.04), (0.4, 0.0)),
                head=(0.14, 0.07, 0.35), tail=((-0.33, -0.06), (-0.35, 0.0), (-0.35, 0.02)), tailw=(0.03, 0.01), extra=trunk)

def stegodon(L, x, y, s, phase=0.0):
    by = y - s * 0.62
    L.poly(ellpts(x, by - s * 0.05, s * 0.38, s * 0.26))
    hx, hy = x + s * 0.36, by - s * 0.18
    L.poly(ellpts(hx, hy, s * 0.15, s * 0.17))
    L.poly(ellpts(hx - s * 0.06, hy + s * 0.02, s * 0.1, s * 0.13))  # ear
    sw = math.sin(phase * 0.6) * s * 0.05
    L.poly(taper(bez((hx + s * 0.08, hy + s * 0.05), (hx + s * 0.2, hy + s * 0.3), (hx + s * 0.16 + sw, hy + s * 0.58), 12), s * 0.11, s * 0.04))
    legs(L, [(x + s * 0.24, by + s * 0.12), (x - s * 0.24, by + s * 0.12), (x + s * 0.18, by + s * 0.14), (x - s * 0.3, by + s * 0.14)],
         s * 0.5, s * 0.13, phase, 0.2)
    L.poly(taper([(x - s * 0.36, by - s * 0.1), (x - s * 0.42, by + s * 0.15)], s * 0.03, s * 0.01))

def stegodon_tusks(L, x, y, s):
    by = y - s * 0.62; hx, hy = x + s * 0.36, by - s * 0.18
    L.poly(taper(bez((hx + s * 0.08, hy + s * 0.12), (hx + s * 0.42, hy + s * 0.3), (hx + s * 0.62, hy + s * 0.2), 12), s * 0.06, s * 0.025))

def sivatherium(L, x, y, s, phase=0.0):
    def oss(L, x, by, s, n1):
        hx, hy = n1[0] + s * 0.02, n1[1] - s * 0.04
        L.poly(taper([(hx, hy), (hx - s * 0.04, hy - s * 0.12), (hx - s * 0.12, hy - s * 0.16)], s * 0.035, s * 0.05))
        L.poly(taper([(hx + s * 0.03, hy), (hx + s * 0.08, hy - s * 0.12)], s * 0.03, s * 0.02))
    return quad(L, x, y, s, phase, body=(0.32, 0.15), leg=0.45, legw=0.05, neck=((0.24, -0.12), (0.38, -0.36)),
                head=(0.12, 0.06, 0.7), tail=((-0.3, -0.08), (-0.34, 0.0), (-0.35, 0.08)), tailw=(0.03, 0.01), extra=oss)

def pig(L, x, y, s, phase=0.0):
    return quad(L, x, y, s, phase, body=(0.32, 0.15), leg=0.18, legw=0.05, neck=((0.28, -0.02), (0.38, 0.0)),
                head=(0.13, 0.07, 0.4), tail=((-0.31, -0.08), (-0.35, -0.06), (-0.36, -0.02)), tailw=(0.02, 0.01))

def ape(L, x, y, s, t):
    """Sivapithecus hanging under/sitting on a branch at (x, y) = hand point on branch."""
    sw = math.sin(t * 1.4) * 0.12
    bx, by = x + math.sin(sw) * s * 0.3, y + s * 0.42
    L.line([(x - s * 0.05, y), (bx - s * 0.06, by - s * 0.18)], s * 0.06)
    L.line([(x + s * 0.15, y), (bx + s * 0.06, by - s * 0.18)], s * 0.06)
    L.poly(ellpts(bx, by, s * 0.13, s * 0.2))
    L.poly(ellpts(bx + s * 0.02, by - s * 0.26, s * 0.085, s * 0.09))
    L.poly(ellpts(bx + s * 0.08, by - s * 0.23, s * 0.05, s * 0.04))
    L.line([(bx - s * 0.05, by + s * 0.15), (bx - s * 0.12, by + s * 0.32), (bx - s * 0.02, by + s * 0.4)], s * 0.055)
    L.line([(bx + s * 0.05, by + s * 0.15), (bx + s * 0.14, by + s * 0.3), (bx + s * 0.06, by + s * 0.4)], s * 0.055)

def insect(L, x, y, s, rot=0.3):
    for k, (dx, r) in enumerate(((0.0, 0.16), (0.26, 0.11), (-0.32, 0.22))):
        L.poly(ellpts(x + dx * s * math.cos(rot), y + dx * s * math.sin(rot), s * r, s * r * 0.7, rot=rot))
    for k in range(3):
        a = rot + 1.2 + k * 0.35
        L.line([(x, y), (x + math.cos(a) * s * 0.45, y + math.sin(a) * s * 0.45)], s * 0.03)
        L.line([(x, y), (x + math.cos(a + 2.2) * s * 0.45, y + math.sin(a + 2.2) * s * 0.45)], s * 0.03)
    L.poly(ellpts(x - s * 0.1, y - s * 0.3, s * 0.4, s * 0.12, rot=-0.5), v=150)

# ------------------------------------------------------------------ relief map of South Asia
MLON, MLAT, MPPD = 81.0, 21.5, 33.0
COSM = math.cos(math.radians(22))
def mxy(lon, lat, cam=None):
    lon0, lat0, ppd = cam or (MLON, MLAT, MPPD)
    return (W / 2 + 290 + (lon - lon0) * ppd * COSM, H / 2 - (lat - lat0) * ppd)
def marr(a, cam=None):
    lon0, lat0, ppd = cam or (MLON, MLAT, MPPD)
    return np.stack([W / 2 + 290 + (a[:, 0] - lon0) * ppd * COSM, H / 2 - (a[:, 1] - lat0) * ppd], 1)

_D = str(DATA) + "/"
def _land_rings():
    c = json.load(open(_D + "ne_50m_admin_0_countries.geojson"))
    out = []
    for f in c["features"]:
        g = f["geometry"]
        for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            a = np.array(p[0])
            if a[:, 0].max() < 30 or a[:, 0].min() > 125 or a[:, 1].max() < -10 or a[:, 1].min() > 55: continue
            out.append((f["properties"]["NAME"], a))
    return out
LAND = _land_rings()
def _rivers():
    r = json.load(open(_D + "ne_50m_rivers_lake_centerlines.geojson"))
    want = {"Indus": "indus", "Chenab": "indus", "Sutlej": "indus", "Ganges": "ganga", "Yamuna": "ganga",
            "Brahmaputra": "brahma", "Dihang": "brahma", "Yarlung": "brahma", "Narmada": "narmada"}
    out = []
    for f in r["features"]:
        n = f["properties"].get("name")
        if n not in want or not f["geometry"]: continue
        g = f["geometry"]
        for c in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
            a = np.array(c)
            if len(a) > 1: out.append((want[n], n, a))
    return out
RIVERS = _rivers()

HIMA = [(70.5, 36.2), (73.5, 36.4), (76.5, 35.6), (78.5, 33.0), (80.0, 31.0), (82.0, 29.8), (84.5, 28.6),
        (86.9, 27.95), (89.0, 27.9), (92.0, 27.8), (94.5, 28.6), (96.5, 28.4)]
TIBET = [(78.5, 35.5), (80, 32.2), (84, 30.2), (88, 29.0), (92, 29.0), (96, 29.8), (100, 31), (101, 34), (97, 36.5),
         (90, 37), (82, 36.2)]

def _poly_mask(pts, ppd_cam=None, blur=0):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([mxy(*p) for p in pts], fill=255)
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(m, np.float32) / 255

def _dist_to_poly(px, py, line):
    L = np.array([mxy(*p) for p in line])
    d = np.full(px.shape, 1e9, np.float32)
    for (x0, y0), (x1, y1) in zip(L, L[1:]):
        dx, dy = x1 - x0, y1 - y0
        tt = np.clip(((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(px - (x0 + tt * dx), py - (y0 + tt * dy)))
    return d

def map_layers():
    """Cached: land mask, elevation (0..1 for 'today'), noise."""
    key = ("map", MLON, MLAT, MPPD)
    if key in _cache: return _cache[key]
    S = 2
    m = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(m)
    for n, a in LAND:
        P = marr(a) * S
        d.polygon([tuple(p) for p in P], fill=255)
    land = np.asarray(m.reduce(S), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dh = _dist_to_poly(xx, yy, HIMA)
    r = np.random.default_rng(5)
    nz = np.zeros((H, W), np.float32)
    for o, amp in ((8, 1), (20, .5), (50, .3), (120, .15)):
        n = r.random((max(2, H * o // W), o)).astype(np.float32)
        nz += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    nz = (nz - nz.min()) / (nz.max() - nz.min())
    def octn(seed, octs):
        rr = np.random.default_rng(seed); acc = np.zeros((H, W), np.float32); tot = 0
        for o, amp in octs:
            n = rr.random((max(2, H * o // W), o)).astype(np.float32)
            acc += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255; tot += amp
        return acc / tot
    rn = octn(9, ((40, 1), (80, .6), (160, .4), (320, .25)))
    ridged = (1 - np.abs(2 * rn - 1)) ** 2.2
    hima = np.exp(-(dh / 30) ** 2) + 0.6 * np.exp(-(dh / 60) ** 2)
    tib = _poly_mask(TIBET, blur=30)
    ghats = np.exp(-(_dist_to_poly(xx, yy, [(73.3, 21), (73.8, 17), (75, 13), (76.8, 9)]) / 14) ** 2) * 0.3
    deccan = _poly_mask([(73, 23), (82, 23.5), (86, 21), (80, 13), (77, 11), (74, 15)], blur=40) * 0.14
    other = np.exp(-(_dist_to_poly(xx, yy, [(48, 37), (52, 33), (56, 29), (58, 27)]) / 40) ** 2) * 0.5 \
        + np.exp(-(_dist_to_poly(xx, yy, [(96.5, 28.4), (94.5, 25), (93.5, 22), (94.5, 18)]) / 22) ** 2) * 0.3 \
        + np.exp(-(_dist_to_poly(xx, yy, [(66.5, 25.5), (67.5, 29), (69.5, 32), (70.5, 34.5)]) / 22) ** 2) * 0.4 \
        + np.exp(-(_dist_to_poly(xx, yy, [(98.5, 28), (98.5, 22), (99, 16)]) / 28) ** 2) * 0.35
    elev_h = np.clip(np.maximum(hima * (0.35 + 0.75 * ridged), tib * (0.5 + 0.22 * ridged)) * (0.85 + 0.3 * nz), 0, 1.15)
    elev_b = np.clip(ghats * (0.6 + 0.8 * ridged) + deccan * (0.9 + 0.2 * rn) + other * (0.3 + 0.7 * ridged) + 0.012 * rn, 0, 0.6)
    plain = _poly_mask([(67.5, 24.5), (70, 30), (74, 32.2), (78, 30.2), (81, 28.6), (84.5, 27.4), (88, 26.6), (90, 26.2),
                        (92, 26.5), (91, 24.8), (89, 22.3), (87, 23.4), (84, 25), (80, 25.5), (76, 27), (73, 27), (70, 24)], blur=10)
    arid = np.clip(_poly_mask([(30, 10), (60, 12), (62, 25), (69, 23.5), (72.5, 24.5), (75.5, 28.5), (73, 31), (68, 34),
                               (60, 38), (40, 40)], blur=45) + tib * 0.8, 0, 1)
    _cache[key] = (land, elev_h, elev_b, plain, nz, arid)
    return _cache[key]

def relief(rise=1.0, green=0.0, dry=0.0, plains=0.0, plains_col=(110, 150, 70)):
    """Return RGB image of the subcontinent; rise scales the Himalaya/Tibet relief."""
    land, eh, eb, plain, nz, arid = map_layers()
    e = eh * rise + eb
    # hillshade from gradient
    gy, gx = np.gradient(e * 140)
    sh = np.clip(0.82 + (-gx - gy) * 0.55, 0.3, 1.5)
    ar = np.clip(arid + dry * 0.6, 0, 1)[..., None]
    low = np.array((64, 100, 58), np.float32)[None, None] * (1 - ar) + np.array((168, 148, 104), np.float32)[None, None] * ar
    if green: low = low * (1 - green) + np.array((50, 150, 70), np.float32) * green
    mid = np.array((128, 112, 82), np.float32); high = np.array((108, 92, 80), np.float32); snow = np.array((226, 232, 242), np.float32)
    c = low + (mid - low) * np.clip(e / 0.4, 0, 1)[..., None]
    c = c + (high - c) * np.clip((e - 0.4) / 0.3, 0, 1)[..., None]
    c = c + (snow - c) * np.clip((e - 0.72) / 0.18, 0, 1)[..., None] * (0.85 + 0.3 * nz[..., None])
    if plains > 0:
        pc = np.array(plains_col, np.float32)
        f = (plain * plains)[..., None] * (1 - np.clip(e / 0.25, 0, 1))[..., None]
        c = c * (1 - f) + pc * f
    c = c * sh[..., None] * (0.92 + 0.16 * nz[..., None])
    yy = np.linspace(0, 1, H)[:, None]
    ocean = np.stack([np.full((H, W), 10), 24 + 10 * (1 - yy).repeat(W, 1), 44 + 16 * (1 - yy).repeat(W, 1)], -1).astype(np.float32)
    out = ocean * (1 - land[..., None]) + c * land[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def coast(F, col=(150, 175, 200), a=0.22):
    L = AA(F, col, a)
    for n, arr in LAND:
        P = marr(arr)
        if P[:, 0].max() < -50 or P[:, 0].min() > W + 50: continue
        L.d.line([tuple(p * 2) for p in P] + [tuple(P[0] * 2)], fill=255, width=2)
    L.done()

def river_path(key, prog, F, col, width=3.0, a=1.0):
    L = AA(F, col, a)
    for k, n, arr in RIVERS:
        if k != key: continue
        P = marr(arr)
        m = max(2, int(len(P) * prog))
        if prog <= 0: continue
        # rivers in NE data run source->mouth; draw from source
        L.line([tuple(p) for p in P[:m]], width)
    L.done()

def left_shade(F, w=900, a=0.85):
    k = ("ls", w)
    if k not in _cache:
        x = np.linspace(0, 1, W)[None, :]
        v = np.clip(1 - x * W / w, 0, 1) ** 1.3
        _cache[k] = Image.fromarray((np.repeat(v, H, 0) * 255).astype(np.uint8))
    F.img.paste(INK, (0, 0, W, H), _cache[k].point(lambda v: int(v * a)))

def bottom_shade(F, h=320, a=0.8):
    k = ("bs", h)
    if k not in _cache:
        y = np.linspace(0, 1, H)[:, None]
        v = np.clip((y * H - (H - h)) / h, 0, 1) ** 1.2
        _cache[k] = Image.fromarray((np.repeat(v, W, 1) * 255).astype(np.uint8))
    F.img.paste(INK, (0, 0, W, H), _cache[k].point(lambda v: int(v * a)))

# ------------------------------------------------------------------ time counter
def age_badge(F, t, ma, xy=(1830, 70), a=1.0):
    if a <= 0: return
    if LANG == "en":
        s = "Today" if ma < 0.05 else (f"{ma:.0f} million years ago" if ma >= 1 else f"{ma*1000:.0f},000 years ago")
    else:
        if ma < 0.05: s = "आज"
        elif ma >= 10: s = f"{ma/10:.1f} करोड़ साल पहले".replace(".0 ", " ")
        elif ma >= 1: s = f"{ma*10:.0f} लाख साल पहले"
        else: s = f"{ma*1000:.0f} हज़ार साल पहले"
    put(F, s, 30, GOLD, xy, a, "r", 700)

_gd = {}
def glow_disc(F, x, y, r, col, a=1.0, power=2.0):
    """Soft radial haze blended into the image (not additive bloom)."""
    if a <= 0.003 or r < 2: return
    r = int(r)
    if r not in _gd:
        yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
        d = np.sqrt(xx ** 2 + yy ** 2) / r
        _gd[r] = np.clip(1 - d, 0, 1) ** power
    m = Image.fromarray((_gd[r] * 255 * min(1, a)).astype(np.uint8))
    F.img.paste(col, (int(x - r), int(y - r), int(x - r) + 2 * r, int(y - r) + 2 * r), m)

def sun(F, x, y, r, a=1.0, col=(255, 236, 200), halo=(255, 170, 100)):
    glow_disc(F, x, y, r * 6, halo, 0.55 * a, 1.6)
    glow_disc(F, x, y, r * 2.2, col, 0.6 * a, 1.5)
    L = AA(F, col, a); L.ell(x, y, r); L.done()


# ------------------------------------------------------------------ map camera, shelf / sea level
def set_map_cam(lon, lat, ppd):
    """Point the relief map at another region/zoom. Cached layers are kept per camera."""
    global MLON, MLAT, MPPD
    MLON, MLAT, MPPD = float(lon), float(lat), float(ppd)

def shelf_depth():
    """0..1 per ocean pixel: 0 at today's coast, 1 at the 200 m isobath; -1 on land; 2 in deep water.
    Natural Earth's K_200 polygons mark water deeper than 200 m."""
    key = ("shelf", MLON, MLAT, MPPD)
    if key in _cache: return _cache[key]
    from scipy.ndimage import distance_transform_edt
    land = map_layers()[0] > 0.5
    deep = Image.new("L", (W, H), 0); d = ImageDraw.Draw(deep)
    g = json.load(open(_D + "ne_10m_bathymetry_K_200.geojson"))
    for f in g["features"]:
        geom = f["geometry"]
        for poly in (geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]):
            outer = np.array(poly[0])
            if outer[:, 0].max() < MLON - 60 or outer[:, 0].min() > MLON + 60: continue
            d.polygon([tuple(p) for p in marr(outer)], fill=255)
            for hole in poly[1:]:
                d.polygon([tuple(p) for p in marr(np.array(hole))], fill=0)
    deep = np.asarray(deep) > 127
    shelf = ~land & ~deep
    d_coast = distance_transform_edt(~land)            # distance from land
    d_deep = distance_transform_edt(~deep)             # distance from deep water
    rel = d_coast / np.maximum(d_coast + d_deep, 1e-6)
    out = np.where(land, -1.0, np.where(deep, 2.0, rel)).astype(np.float32)
    _cache[key] = out
    return out

def sea_level_overlay(img, drop, col=(150, 140, 100)):
    """Paint exposed continental shelf for a sea-level drop of `drop` (0 = today, 1 = 200 m).
    Last Glacial Maximum is about 0.6 (120 m)."""
    if drop <= 0: return img
    rel = shelf_depth()
    exposed = ((rel >= 0) & (rel <= 1) & (rel < drop)).astype(np.float32)
    edge = np.clip(1 - np.abs(rel - drop) * 40, 0, 1) * (rel >= 0) * (rel <= 1)
    m = Image.fromarray((exposed * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    base = img.copy()
    lowland = Image.new("RGB", (W, H), col)
    base.paste(lowland, (0, 0), m)
    e = Image.fromarray((edge * 160).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    base.paste((225, 235, 240), (0, 0), e)
    return base

# ------------------------------------------------------------------ gentle camera drift on a finished background
def ken_burns(img, t, dur, z0=1.0, z1=1.06, cx=0.5, cy=0.5, dx=0.0, dy=0.0):
    p = ease_io(clamp(t / max(dur, 0.01)))
    z = z0 + (z1 - z0) * p
    if abs(z - 1) < 1e-3 and not dx and not dy: return img
    w, h = W / z, H / z
    x0 = clamp(cx * W - w / 2 + dx * p * W, 0, W - w); y0 = clamp(cy * H - h / 2 + dy * p * H, 0, H - h)
    return img.transform((W, H), Image.AFFINE, (w / W, 0, x0, 0, h / H, y0), resample=Image.BILINEAR)

# ------------------------------------------------------------------ people and settlements (stylized silhouettes)
def person(L, x, y, s, phase=0.0, walk=1.0, carry=None, face=1, crouch=0.0, arm_up=0.0):
    """Human silhouette; (x, y) = feet, s = standing height. carry: 'spear', 'bow', 'basket', 'sickle'.
    crouch 0..1 folds the legs (squatting at 1); arm_up 0..1 swings the front arm forward/up."""
    f = face
    sw = math.sin(phase) * 0.35 * walk * (1 - crouch)
    hip = (x - f * s * 0.06 * crouch, y - s * (0.50 - 0.30 * crouch))
    lean = f * s * 0.10 * crouch
    sh = (hip[0] + f * s * 0.03 + lean, hip[1] - s * 0.30)
    L.ell(sh[0] + f * s * 0.03, sh[1] - s * 0.11, s * 0.075, s * 0.085)                # head
    L.poly(taper([hip, sh], s * 0.13, s * 0.15))                                       # torso
    for k, ph in enumerate((sw, -sw)):                                                 # legs
        if crouch > 0.05:
            kx = hip[0] + f * s * (0.22 * crouch) + (k - 0.5) * s * 0.05
            ky = hip[1] + s * 0.20 * (1 - 0.55 * crouch) - s * 0.08 * crouch
            fx = hip[0] + f * s * (0.10 * crouch) + (k - 0.5) * s * 0.08
        else:
            kx = hip[0] + math.sin(ph) * s * 0.16; ky = hip[1] + s * 0.24
            fx = hip[0] + math.sin(ph * 1.3) * s * 0.24
        fy = y - max(0, math.cos(phase + k * math.pi)) * s * 0.03 * walk * (1 - crouch)
        L.line([hip, (kx, ky), (fx, fy)], s * 0.055)
        L.poly([(fx - f * s * 0.02, fy), (fx + f * s * 0.07, fy), (fx + f * s * 0.05, fy - s * 0.03)])  # foot
    a1 = -sw * 0.8 + arm_up * 1.6                                                       # front arm
    L.line([sh, (sh[0] + f * math.sin(a1) * s * 0.16, sh[1] + math.cos(a1) * s * 0.16),
            (sh[0] + f * math.sin(a1 * 1.25) * s * 0.30, sh[1] + math.cos(a1 * 1.25) * s * 0.30)], s * 0.045)
    hx, hy = sh[0] + f * math.sin(sw * 0.8) * s * 0.28, sh[1] + math.cos(sw * 0.8) * s * 0.28
    L.line([sh, (sh[0] + f * math.sin(sw * 0.8) * s * 0.14, sh[1] + s * 0.15), (hx, hy)], s * 0.045)
    if carry == "spear":
        L.line([(hx - f * s * 0.1, hy + s * 0.25), (hx + f * s * 0.15, hy - s * 0.75)], s * 0.022)
        L.poly([(hx + f * s * 0.13, hy - s * 0.72), (hx + f * s * 0.18, hy - s * 0.86), (hx + f * s * 0.17, hy - s * 0.7)])
    elif carry == "bow":
        L.d.arc([2 * (hx - s * 0.12), 2 * (hy - s * 0.35), 2 * (hx + s * 0.12), 2 * (hy + s * 0.35)],
                -80 if f > 0 else 100, 80 if f > 0 else 260, fill=255, width=max(2, int(s * 0.045)))
    elif carry == "basket":
        L.ell(sh[0], sh[1] - s * 0.25, s * 0.11, s * 0.065)
    elif carry == "sickle":
        L.d.arc([2 * (hx - s * 0.08), 2 * (hy - s * 0.1), 2 * (hx + s * 0.08), 2 * (hy + s * 0.06)], 180, 360, fill=255,
                width=max(2, int(s * 0.035)))

def flame(F, x, y, s, t, a=1.0):
    """Flickering campfire: layered tongues with a soft glow."""
    fl = 0.78 + 0.22 * math.sin(t * 9.1) * math.sin(t * 5.3 + 1)
    glow_disc(F, x, y - s * 0.3, s * 4.2, (255, 150, 70), 0.30 * fl * a, 1.4)
    for col, sc in (((230, 90, 30), 1.0), ((255, 170, 60), 0.72), ((255, 235, 160), 0.42)):
        L = AA(F, col, a)
        pts = [(x - s * 0.5 * sc, y)]
        for k in range(5):
            q = (k + 0.5) / 5
            hgt = s * sc * (0.9 + 0.5 * math.sin(t * (7 + k) + k * 2)) * (1 - abs(q - 0.5) * 1.2)
            pts += [(x - s * 0.5 * sc + s * sc * q, y - hgt), (x - s * 0.5 * sc + s * sc * (q + 0.1), y - hgt * 0.45)]
        pts.append((x + s * 0.5 * sc, y))
        L.poly(pts); L.done()
    lg = AA(F, (60, 36, 24), a); lg.line([(x - s * 0.6, y + 4), (x + s * 0.5, y - 6)], s * 0.12); lg.line([(x + s * 0.6, y + 4), (x - s * 0.5, y - 6)], s * 0.12); lg.done()

def hut(L, x, y, s):
    L.poly([(x - s * 0.5, y), (x - s * 0.5, y - s * 0.45), (x + s * 0.5, y - s * 0.45), (x + s * 0.5, y)])
    L.poly([(x - s * 0.62, y - s * 0.42), (x, y - s * 0.8), (x + s * 0.62, y - s * 0.42)])

def mudhouse(L, x, y, w, h):
    L.poly([(x, y), (x, y - h), (x + w, y - h), (x + w, y)])

def stone_tool(F, cx, cy, s, a=1.0, col=(176, 160, 136), dark=(120, 108, 92)):
    """A Levallois-style point: a leaf-shaped flake with facet lines."""
    out = [(cx, cy - s), (cx + s * 0.38, cy - s * 0.35), (cx + s * 0.42, cy + s * 0.35), (cx + s * 0.18, cy + s * 0.75),
           (cx - s * 0.2, cy + s * 0.78), (cx - s * 0.44, cy + s * 0.3), (cx - s * 0.36, cy - s * 0.38)]
    L = AA(F, col, a); L.poly(out); L.done()
    sh = AA(F, dark, a * 0.6)
    sh.poly([(cx, cy - s), (cx + s * 0.38, cy - s * 0.35), (cx + s * 0.06, cy + s * 0.1)])
    sh.poly([(cx - s * 0.44, cy + s * 0.3), (cx - s * 0.2, cy + s * 0.78), (cx - s * 0.04, cy + s * 0.2)])
    sh.done()
    ln = AA(F, (90, 80, 70), a)
    for p0, p1 in (((cx, cy - s), (cx - s * 0.04, cy + s * 0.2)), ((cx + s * 0.38, cy - s * 0.35), (cx + s * 0.06, cy + s * 0.1)),
                   ((cx - s * 0.36, cy - s * 0.38), (cx - s * 0.04, cy + s * 0.2)), ((cx + s * 0.42, cy + s * 0.35), (cx + s * 0.04, cy + s * 0.3))):
        ln.line([p0, p1], 1.6)
    ln.done()

def particles(F, t, n, col, a, area=(0, 0, W, H), speed=(20, 60), size=(1.5, 3.5), seed=1, drift=8.0):
    """Falling flakes (ash, snow, dust): deterministic in t."""
    if a <= 0: return
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = area
    xs = r.uniform(x0, x1, n); ys = r.uniform(y0, y1, n); vs = r.uniform(*speed, n); ss = r.uniform(*size, n); ph = r.uniform(0, 6.28, n)
    L = AA(F, col, a)
    for x, y, v, sz, p in zip(xs, ys, vs, ss, ph):
        yy = y0 + ((y - y0) + v * t) % (y1 - y0)
        xx = x + math.sin(t * 0.7 + p) * drift
        L.ell(xx, yy, sz)
    L.done()
