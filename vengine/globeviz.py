"""India's Great Journey: 5-minute animated explainer. 1920x1080 @30fps."""
import math, os, subprocess, sys
from .paths import FONTS
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .globe import load_blocks, Camera, ll2v, v2ll, slerp
from .tracks import TRACKS

W, H, FPS = 1920, 1080, 30
BG = (9, 13, 22)
PANEL = (16, 23, 36)
WHITE = (241, 245, 249)
MUTED = (160, 174, 192)
DIM = (71, 85, 105)
OCEAN = (17, 42, 74)
GRID = (28, 58, 94)
AMBER = (245, 158, 11)
TEAL = (52, 211, 153)
BLUE = (96, 165, 250)
VIOLET = (167, 139, 250)
RED = (239, 68, 68)
LAVA = (220, 60, 40)
STONE = (148, 163, 184)
COL = {"india": AMBER, "madagascar": TEAL, "africa": (150, 140, 120), "antarctica": (214, 222, 232),
       "australia": VIOLET, "samerica": BLUE, "namerica": (92, 104, 124), "eurasia": (104, 114, 134)}
FD = str(FONTS) + "/"
_fc = {}
def F(size, w="Bold", disp=False):
    k = (size, w, disp)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + ("InterDisplay-" if disp else "Inter-") + w + ".otf", size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def mix(c1, c2, a): return tuple(int(c1[i] * (1 - a) + c2[i] * a) for i in range(3))
def ap(t, s, d=0.6): return ease((t - s) / d)

BLOCKS = load_blocks()

# ------------------------------------------------------------------ text helpers
def wrap(d, s, font, width):
    words, lines, cur = s.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=font) > width and cur:
            lines.append(cur); cur = w
        else: cur = test
    if cur: lines.append(cur)
    return lines

def txt(d, xy, s, font, col, a=1.0, bg=BG, anchor="la", slide=0):
    if a <= 0: return
    d.text((xy[0], xy[1] + (1 - a) * slide), s, font=font, fill=mix(bg, col, a), anchor=anchor)

def panel(d, t, kicker, kcol, heading, paras, x=110, y=150, width=640, hsize=58, bg=BG):
    """paras: list of (start_time, text, colour). Heading appears at 0.2s."""
    txt(d, (x, y), kicker, F(26, "SemiBold"), kcol, ap(t, 0.0), bg=bg, slide=10)
    y += 56
    hf = F(hsize, "Bold", True)
    ha = ap(t, 0.2)
    for ln in wrap(d, heading, hf, width):
        txt(d, (x, y), ln, hf, WHITE, ha, bg=bg, slide=20); y += int(hsize * 1.18)
    y += 26
    bf = F(32, "Medium")
    for st, s, col in paras:
        a = ap(t, st)
        for ln in wrap(d, s, bf, width):
            txt(d, (x, y), ln, bf, col, a, bg=bg, slide=14); y += 46
        y += 24

# ------------------------------------------------------------------ globe
def seychelles(age):
    a = TRACKS["india"].matrix(age) @ ll2v(16.5, 69.5)
    b = TRACKS["africa"].matrix(age) @ ll2v(-4.6, 55.5)
    f = clamp((64 - age) / 4)
    return slerp(a, b, smooth(f))

REUNION = ll2v(-21.1, 55.5)

def draw_globe(img, cam, age, opts=None):
    """Draws the globe into img (RGB, full frame) using 2x supersampling of the globe bbox."""
    opts = opts or {}
    S = 2
    pad = 20
    bx0, by0 = int(cam.cx - cam.R - pad), int(cam.cy - cam.R - pad)
    bw = bh = int(2 * cam.R + 2 * pad)
    layer = img.crop((bx0, by0, bx0 + bw, by0 + bh)).resize((bw * S, bh * S))
    d = ImageDraw.Draw(layer)
    c2 = Camera(cam.lat, cam.lon, cam.R * S, (cam.cx - bx0) * S, (cam.cy - by0) * S)
    d.ellipse((c2.cx - c2.R - 6, c2.cy - c2.R - 6, c2.cx + c2.R + 6, c2.cy + c2.R + 6), fill=(24, 40, 64))
    d.ellipse((c2.cx - c2.R, c2.cy - c2.R, c2.cx + c2.R, c2.cy + c2.R), fill=OCEAN)
    lons = np.linspace(-180, 180, 241)
    for lat in range(-60, 90, 30):
        P, z = c2.project(ll2v(np.full_like(lons, lat), lons), clamp=False)
        seg = []
        for p, zz in zip(P, z):
            if zz > 0: seg.append(tuple(p))
            else:
                if len(seg) > 1: d.line(seg, fill=GRID, width=2)
                seg = []
        if len(seg) > 1: d.line(seg, fill=GRID, width=2)
    tint = opts.get("tint", {})
    mats = {}
    for name, rings in BLOCKS.items():
        M = TRACKS[name].matrix(age); mats[name] = M
        col = tint.get(name, COL[name])
        for V in rings:
            P, z = c2.project(V @ M.T)
            if np.all(z < 0): continue
            d.polygon([tuple(p) for p in P], fill=col)
    # hotspot trail (Réunion) drawn on the Indian/African plates
    if opts.get("trail"):
        a0, a1 = 66, age
        if a1 < a0:
            pts = []
            for a in np.linspace(a0, max(a1, 0), 40):
                plate = "india" if a > 45 else "africa"
                Minv = TRACKS["india"].matrix(a).T
                p_local = Minv @ REUNION
                pts.append(TRACKS["india"].matrix(age) @ p_local)
            P, z = c2.project(np.array(pts), clamp=False)
            for k in range(len(P)):
                if z[k] > 0:
                    r = 9
                    d.ellipse((P[k][0] - r, P[k][1] - r, P[k][0] + r, P[k][1] + r), fill=(250, 120, 60))
    if opts.get("deccan", 0) > 0:
        a = opts["deccan"]
        M = mats["india"]
        ring = []
        for k in range(48):
            th = 2 * math.pi * k / 48
            rr = 4.5 + 0.8 * math.sin(3 * th) + 0.5 * math.cos(5 * th)
            ring.append(ll2v(19.5 + rr * math.sin(th) * 0.95, 75.5 + rr * math.cos(th) * 1.1))
        P, z = c2.project(np.array(ring) @ M.T)
        if np.any(z > 0):
            d.polygon([tuple(p) for p in P], fill=mix(AMBER, LAVA, a))
    if opts.get("seychelles"):
        P, z = c2.project(seychelles(age)[None, :], clamp=False)
        if z[0] > 0:
            d.ellipse((P[0][0] - 12, P[0][1] - 12, P[0][0] + 12, P[0][1] + 12), fill=TEAL)
    for (v, col, r) in opts.get("dots", []):
        P, z = c2.project(v[None, :], clamp=False)
        if z[0] > 0:
            d.ellipse((P[0][0] - r * S, P[0][1] - r * S, P[0][0] + r * S, P[0][1] + r * S), fill=col)
    for (v, col, r, w) in opts.get("rings", []):
        P, z = c2.project(v[None, :], clamp=False)
        if z[0] > 0:
            d.ellipse((P[0][0] - r * S, P[0][1] - r * S, P[0][0] + r * S, P[0][1] + r * S), outline=col, width=w * S)
    for (v1, v2, col, w) in opts.get("arrows", []):
        P, z = c2.project(np.array([v1, v2]), clamp=False)
        if z.min() > 0:
            (x1, y1), (x2, y2) = P
            d.line((x1, y1, x2, y2), fill=col, width=w * S)
            ang = math.atan2(y2 - y1, x2 - x1)
            hl = 26 * S
            d.polygon([(x2 + math.cos(ang) * 10, y2 + math.sin(ang) * 10),
                       (x2 - hl * math.cos(ang - 0.5), y2 - hl * math.sin(ang - 0.5)),
                       (x2 - hl * math.cos(ang + 0.5), y2 - hl * math.sin(ang + 0.5))], fill=col)
    # rim shading
    d.ellipse((c2.cx - c2.R, c2.cy - c2.R, c2.cx + c2.R, c2.cy + c2.R), outline=(40, 70, 110), width=4)
    layer = layer.reduce(S)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).ellipse((pad - 4, pad - 4, bw - pad + 4, bh - pad + 4), fill=255)
    img.paste(layer, (bx0, by0), mask)
    return mats

def label(d, cam, v, s, col, a=1.0, size=26, dy=0, w="Bold"):
    if a <= 0: return
    P, z = cam.project(v[None, :], clamp=False)
    if z[0] < 0.15: return
    x, y = P[0]
    f = F(size, w)
    tw = d.textlength(s, font=f)
    d.rounded_rectangle((x - tw / 2 - 12, y + dy - size * 0.75, x + tw / 2 + 12, y + dy + size * 0.75),
                        8, fill=mix(OCEAN, (8, 12, 20), a * 0.85))
    d.text((x, y + dy), s, font=f, fill=mix(OCEAN, col, a), anchor="mm")

def block_pt(age, name, ll):
    return TRACKS[name].matrix(age) @ ll2v(*ll)

def timeline(d, age, a=1.0):
    if a <= 0: return
    x0, x1, y = 110, 1810, 1010
    d.line((x0, y, x1, y), fill=mix(BG, DIM, a), width=4)
    for m in (200, 150, 100, 50, 0):
        x = x1 - (x1 - x0) * m / 200
        d.line((x, y - 10, x, y + 10), fill=mix(BG, DIM, a), width=3)
        lab = "Today" if m == 0 else f"{m} Ma"
        d.text((x, y + 34), lab, font=F(22, "Medium"), fill=mix(BG, MUTED, a), anchor="mm")
    x = x1 - (x1 - x0) * age / 200
    d.line((x1 - (x1 - x0), y, x, y), fill=mix(BG, AMBER, a), width=4)
    d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=mix(BG, AMBER, a))
    s = "Today" if age < 0.5 else f"{age:.0f} million years ago"
    d.text((min(max(x, 260), 1690), y - 34), s, font=F(26, "Bold"), fill=mix(BG, WHITE, a), anchor="mm")

GLOBE_CX, GLOBE_CY, GLOBE_R = 1330, 495, 430
def cam(lat, lon, R=GLOBE_R, cx=GLOBE_CX, cy=GLOBE_CY): return Camera(lat, lon, R, cx, cy)
def cam_path(t, keys):
    """keys: list of (time, Camera). Smooth interpolation."""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, c0), (t1, c1) in zip(keys, keys[1:]):
        if t <= t1: return c0.lerp(c1, smooth((t - t0) / (t1 - t0)))
    return keys[-1][1]
def age_path(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a0), (t1, a1) in zip(keys, keys[1:]):
        if t <= t1: return a0 + (a1 - a0) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]

# ------------------------------------------------------------------ scenes
