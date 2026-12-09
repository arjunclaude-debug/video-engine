"""India's Great Journey: 5-minute animated explainer. 1920x1080 @30fps."""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from globe import load_blocks, Camera, ll2v, v2ll, slerp
from tracks import TRACKS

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
FD = "/usr/share/fonts/opentype/inter/"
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
SCENES = []
def scene(name, dur):
    def deco(fn): SCENES.append((name, dur, fn)); return fn
    return deco

def trilobite(d, x, y, s, col):
    d.ellipse((x - 22 * s, y - 30 * s, x + 22 * s, y + 30 * s), fill=col)
    d.ellipse((x - 18 * s, y - 34 * s, x + 18 * s, y - 14 * s), fill=col)
    for k in range(-2, 3):
        d.line((x - 22 * s, y + k * 9 * s, x + 22 * s, y + k * 9 * s), fill=mix(col, (60, 50, 40), 0.4), width=2)
    d.line((x, y - 30 * s, x, y + 30 * s), fill=mix(col, (60, 50, 40), 0.4), width=2)

def crinoid(d, x, y, s, col):
    d.line((x, y + 40 * s, x, y - 10 * s), fill=col, width=max(2, int(5 * s)))
    for k in range(5):
        ang = -math.pi / 2 + (k - 2) * 0.35
        d.line((x, y - 10 * s, x + math.cos(ang) * 38 * s, y - 10 * s + math.sin(ang) * 38 * s), fill=col, width=max(2, int(4 * s)))

def everest(d, t, rise=1.0, x0=980, base=900):
    peaks = [(x0, base), (x0 + 120, base - 260), (x0 + 210, base - 190), (x0 + 380, base - 560), (x0 + 470, base - 430),
             (x0 + 560, base - 480), (x0 + 700, base - 250), (x0 + 820, base - 330), (x0 + 940, base)]
    pts = [(x, base - (base - y) * rise) for x, y in peaks]
    d.polygon(pts, fill=(52, 62, 82))
    # rock bands
    sx, sy = pts[3]
    band = [(sx - 70, sy + 70 * rise), (sx, sy), (sx + 60, sy + 55 * rise), (sx + 85, sy + 120 * rise), (sx - 120, sy + 130 * rise)]
    d.polygon(band, fill=(196, 186, 160))
    yb = [(sx - 120, sy + 130 * rise), (sx + 85, sy + 120 * rise), (sx + 110, sy + 175 * rise), (sx - 160, sy + 190 * rise)]
    d.polygon(yb, fill=(200, 160, 70))
    # snow
    d.polygon([(sx - 40, sy + 40 * rise), (sx, sy), (sx + 35, sy + 32 * rise), (sx + 10, sy + 50 * rise)], fill=(240, 244, 250))
    return pts[3]

@scene("cold_open", 16.0)
def s_open(d, t, img):
    panel(d, t, "MOUNT EVEREST  ·  8,849 m", AMBER, "The top of the world is made of seafloor.",
          [(1.4, "The rock at Everest's summit is marine limestone, the Qomolangma Formation.", MUTED),
           (4.0, "Inside it are fragments of trilobites, crinoids (sea lilies) and other sea creatures.", MUTED),
           (8.0, "So how did an ancient ocean floor end up nearly 9 km in the sky?", WHITE)])
    a = ap(t, 0.3, 1.2)
    sx, sy = everest(d, t, rise=0.6 + 0.4 * a)
    fa = ap(t, 4.6)
    if fa > 0:
        d.line((sx + 20, sy + 60, sx + 230, sy - 30), fill=mix(BG, MUTED, fa), width=3)
        r = 120
        cx, cy = sx + 330, sy - 70
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mix(BG, (196, 186, 160), fa), outline=mix(BG, WHITE, fa), width=4)
        trilobite(d, cx - 40, cy + 5, 1.1, mix((196, 186, 160), (110, 90, 60), fa))
        crinoid(d, cx + 50, cy + 10, 1.2, mix((196, 186, 160), (110, 90, 60), fa))
        txt(d, (cx, cy + r + 40), "Summit limestone, up close", F(26, "SemiBold"), MUTED, fa, anchor="mm")

@scene("title", 8.0)
def s_title(d, t, img):
    a = ap(t, 0.2, 0.9)
    txt(d, (W / 2, 380), "INDIA'S GREAT JOURNEY", F(30, "SemiBold"), AMBER, ap(t, 0.0), anchor="mm")
    txt(d, (W / 2, 500), "From Gondwana", F(110, "Bold", True), WHITE, a, anchor="mm", slide=20)
    txt(d, (W / 2, 630), "to the Himalayas", F(110, "Bold", True), WHITE, ap(t, 0.5, 0.9), anchor="mm", slide=20)
    txt(d, (W / 2, 760), "A 200-million-year trip across the planet", F(36, "Medium"), MUTED, ap(t, 1.6), anchor="mm")

@scene("pangaea", 28.0)
def s_pangaea(d, t, img):
    c = cam_path(t, [(0, cam(20, 0, 300, 1330, 540)), (3.0, cam(15, 10)), (16, cam(5, 15)), (22, cam(-25, 35))])
    age = 200
    draw_globe(img, c, age)
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "~200 MILLION YEARS AGO", AMBER, "One giant landmass: Pangaea",
          [(1.5, "Almost all land was joined in a single supercontinent.", MUTED),
           (6.5, "Its northern half was Laurasia. Its southern half was Gondwana. Between them, on the east, lay the Tethys Ocean.", MUTED),
           (15.0, "India sat deep in the south, wedged between Africa, Madagascar, Antarctica and Australia.", WHITE),
           (20.0, "Fun fact: \"Gondwana\" is named after the land of the Gond people of central India.", AMBER)])
    label(d2, c, block_pt(age, "eurasia", (50, 40)), "LAURASIA", WHITE, ap(t, 7.0))
    label(d2, c, block_pt(age, "africa", (-5, 15)), "GONDWANA", WHITE, ap(t, 8.0))
    label(d2, c, ll2v(12, 55), "TETHYS OCEAN", BLUE, ap(t, 9.0), w="SemiBold")
    label(d2, c, block_pt(age, "india", (20, 77)), "INDIA", AMBER, ap(t, 15.0))
    timeline(d2, age, ap(t, 0.5))

@scene("evidence", 28.0)
def s_evidence(d, t, img):
    c = cam_path(t, [(0, cam(-25, 35)), (4, cam(-38, 40))])
    age = 200
    gl = ap(t, 3.5, 1.0); ly = ap(t, 10.5, 1.0)
    dots = []
    G = [("samerica", (-28, -52)), ("samerica", (-15, -45)), ("africa", (-25, 25)), ("africa", (-10, 30)),
         ("india", (22, 78)), ("india", (15, 76)), ("antarctica", (-78, 40)), ("antarctica", (-80, 100)),
         ("australia", (-28, 135)), ("australia", (-22, 125))]
    if gl > 0:
        for nm, ll in G: dots.append((block_pt(age, nm, ll), mix(OCEAN, (34, 197, 94), gl), 11))
    L = [("africa", (-30, 26)), ("india", (23, 83)), ("antarctica", (-84, 160)), ("antarctica", (-84, 10))]
    if ly > 0:
        for nm, ll in L: dots.append((block_pt(age, nm, ll), mix(OCEAN, (244, 114, 182), ly), 9))
    draw_globe(img, c, age, {"dots": dots})
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "HOW DO WE KNOW?", TEAL, "Matching fossils on far-apart continents",
          [(1.5, "Glossopteris, a seed-bearing tree, is found in South America, Africa, India, Antarctica and Australia.", (134, 239, 172)),
           (9.0, "Lystrosaurus, a reptile, turns up only in Antarctica, India and South Africa.", (249, 168, 212)),
           (15.5, "Alfred Wegener used clues like these to propose continental drift in 1912. Plate tectonics later explained how.", MUTED)])
    timeline(d2, age)

@scene("breakup", 29.0)
def s_breakup(d, t, img):
    c = cam_path(t, [(0, cam(-38, 40)), (14, cam(-38, 50))])
    age = age_path(t, [(0, 200), (9, 170), (14, 160), (22, 120), (28, 118)])
    seam = TRACKS["india"].matrix(age) @ ll2v(14, 84)
    pa = ap(t, 15.0) * (0.6 + 0.4 * math.sin(t * 4))
    rings = [(seam, mix(OCEAN, (250, 120, 60), ap(t, 15.0)), 26 + 8 * math.sin(t * 4), 4)] if t > 15 else []
    draw_globe(img, c, age, {"rings": rings})
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "~180 MILLION YEARS AGO", AMBER, "Gondwana starts to tear apart",
          [(1.5, "East Gondwana (India, Madagascar, Antarctica and Australia) begins pulling away from Africa.", MUTED),
           (12.5, "By ~130 million years ago, India and Madagascar start splitting from Antarctica and Australia.", MUTED),
           (18.0, "Hot mantle plumes like Kerguelen helped crack the crust. Their lavas include the Rajmahal Traps of eastern India.", (253, 186, 116))])
    label(d2, c, block_pt(age, "india", (20, 77)), "INDIA", AMBER, ap(t, 1.0))
    label(d2, c, block_pt(age, "madagascar", (-19, 47)), "MADAGASCAR", TEAL, ap(t, 1.3), size=22)
    label(d2, c, block_pt(age, "antarctica", (-80, 60)), "ANTARCTICA", (226, 232, 240), ap(t, 1.6), size=22)
    label(d2, c, block_pt(age, "australia", (-25, 134)), "AUSTRALIA", VIOLET, ap(t, 1.9), size=22)
    label(d2, c, block_pt(age, "africa", (5, 20)), "AFRICA", (214, 204, 184), ap(t, 2.2), size=22)
    timeline(d2, age)

@scene("island", 24.0)
def s_island(d, t, img):
    c = cam_path(t, [(0, cam(-38, 50)), (12, cam(-30, 52))])
    age = age_path(t, [(0, 118), (6, 92), (12, 86), (24, 72)])
    seam = TRACKS["madagascar"].matrix(age) @ ll2v(-20, 50)
    rings = [(seam, mix(OCEAN, (250, 120, 60), ap(t, 5.0) * (1 - ap(t, 13.0))), 24 + 6 * math.sin(t * 4), 4)]
    draw_globe(img, c, age, {"rings": rings})
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "~88 MILLION YEARS AGO", AMBER, "India sets off alone",
          [(1.5, "India breaks away from Madagascar, which stays behind near Africa.", MUTED),
           (8.0, "India becomes an island continent, carrying its own plants and animals north across the open ocean.", WHITE),
           (15.5, "About 80 million years ago, it was still roughly 6,400 km south of Asia.", MUTED)])
    label(d2, c, block_pt(age, "india", (20, 77)), "INDIA", AMBER)
    label(d2, c, block_pt(age, "madagascar", (-19, 47)), "MADAGASCAR", TEAL, size=22)
    timeline(d2, age)

@scene("deccan", 29.0)
def s_deccan(d, t, img):
    c = cam_path(t, [(0, cam(-30, 52)), (8, cam(-22, 58, 470)), (20, cam(-15, 62, 470))])
    age = age_path(t, [(0, 72), (6, 66), (12, 66), (18, 63), (28, 54)])
    hot = ap(t, 1.5) * (0.7 + 0.3 * math.sin(t * 5))
    deccan = ap(t, 6.0, 2.0)
    opts = {"deccan": deccan, "seychelles": True, "trail": t > 12,
            "rings": [(REUNION, mix(OCEAN, (250, 120, 60), ap(t, 1.5)), 22 + 6 * math.sin(t * 5), 4)],
            "dots": [(REUNION, mix(OCEAN, (250, 120, 60), hot), 9)]}
    draw_globe(img, c, age, opts)
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "~66 MILLION YEARS AGO", RED, "India rides over a hotspot",
          [(1.5, "Beneath the ocean sat the Réunion plume, a column of hot rock rising from deep in the mantle.", MUTED),
           (6.0, "As India passed over it, huge eruptions flooded western India with lava: the Deccan Traps.", (252, 165, 165)),
           (10.5, "This happened around the time the dinosaurs died out.", WHITE),
           (15.0, "The Seychelles split off India's west coast, and the plume left a trail of volcanic islands as India moved on.", MUTED)])
    label(d2, c, REUNION, "Réunion plume", (253, 186, 116), ap(t, 2.0), size=22, dy=50)
    label(d2, c, TRACKS["india"].matrix(age) @ ll2v(19.5, 75.5), "Deccan Traps", (254, 202, 202), ap(t, 7.0), size=22, dy=-60)
    label(d2, c, seychelles(age), "Seychelles", TEAL, ap(t, 15.5), size=20, dy=-36)
    timeline(d2, age)

@scene("speed", 28.0)
def s_speed(d, t, img):
    panel(d, t, "THE FASTEST CONTINENT", AMBER, "India raced north",
          [(1.5, "After 66 million years ago, India sped up to roughly 18–20 cm a year, about as fast as hair grows.", MUTED),
           (13.0, "Why so fast? A 2007 study found India's plate is only about 100 km thick, roughly half that of its old neighbours.", MUTED),
           (20.5, "A thin keel means less drag. The mantle plume that split Gondwana may have melted it away.", WHITE)])
    # bar chart
    x0, y0 = 1000, 210
    txt(d, (x0, y0), "Drift speed (cm per year)", F(28, "SemiBold"), MUTED, ap(t, 1.5))
    bars = [("India", 19, AMBER), ("Africa", 3, (214, 204, 184)), ("Australia", 3, VIOLET), ("Antarctica", 0.3, (226, 232, 240))]
    for i, (nm, v, col) in enumerate(bars):
        a = ap(t, 2.5 + i * 0.6)
        y = y0 + 60 + i * 74
        txt(d, (x0, y + 22), nm, F(28, "SemiBold"), WHITE, a, anchor="lm")
        grow = ease((t - 3.0 - i * 0.6) / 2.5)
        w = 640 * v / 20 * grow
        if a > 0: d.rounded_rectangle((x0 + 180, y + 4, x0 + 180 + max(w, 6), y + 40), 8, fill=mix(BG, col, a))
        lab = "18–20" if nm == "India" else ("2–4" if nm in ("Africa", "Australia") else "almost still")
        txt(d, (x0 + 196 + max(w, 6), y + 22), lab, F(26, "Bold"), col, a * grow if nm != "Antarctica" else a, anchor="lm")
    # lithosphere thickness
    y1 = 620
    txt(d, (x0, y1 - 50), "Plate thickness (km)", F(28, "SemiBold"), MUTED, ap(t, 13.5))
    cols = [("India", 100, AMBER), ("Africa", 240, (214, 204, 184)), ("Australia", 240, VIOLET), ("Antarctica", 240, (226, 232, 240))]
    for i, (nm, v, col) in enumerate(cols):
        a = ap(t, 14.0 + i * 0.4)
        x = x0 + i * 200
        grow = ease((t - 14.5 - i * 0.4) / 2.0)
        h = 300 * v / 300 * grow
        if a > 0:
            d.rectangle((x, y1 + 50, x + 150, y1 + 64), fill=mix(BG, (90, 100, 116), a))
            d.rectangle((x + 10, y1 + 64, x + 140, y1 + 64 + h), fill=mix(BG, col, a * 0.85))
        txt(d, (x + 75, y1 + 64 + h + 26), "~100" if nm == "India" else "180–300", F(24, "Bold"), col, a * grow, anchor="mm")
        txt(d, (x + 75, y1 + 30), nm, F(24, "SemiBold"), WHITE, a, anchor="mm")

def xsection(d, p, mountain=0.0, sed_up=0.0, a=1.0, quake=0.0):
    """Schematic cross-section. p in [0,1]: India approach; mountain in [0,1]."""
    top = 520
    # mantle
    d.rectangle((840, top + 60, 1840, 980), fill=mix(BG, (60, 28, 24), a))
    d.rectangle((840, top + 20, 1840, top + 60), fill=mix(BG, (58, 80, 110), a))
    d.rectangle((840, top - 260, 1840, top + 0), fill=mix(BG, (14, 22, 38), a))
    # ocean water
    d.rectangle((840, top - 40, 1840, top + 20), fill=mix(BG, (23, 60, 104), a))
    trench = 1440
    ix = 900 + (trench + 40 - 900) * p          # India's leading edge
    # oceanic slab between India edge and trench, diving under Asia
    slab = [(ix, top + 10), (trench, top + 15), (trench + 260, top + 160), (trench + 360, top + 360),
            (trench + 330, top + 380), (trench + 230, top + 180), (trench, top + 50), (ix, top + 50)]
    if ix < trench - 20:
        d.polygon(slab, fill=mix(BG, (58, 80, 110), a))
    else:
        d.polygon(slab[2:6], fill=mix(BG, (58, 80, 110), a))
    # India continental block
    d.polygon([(840, top - 20), (ix, top - 20), (ix + 30, top + 40), (ix, top + 130), (840, top + 130)], fill=mix(BG, AMBER, a))
    # sediment layers on leading edge
    sy = top - 20 - 60 * sed_up * mountain
    for k in range(4):
        col = [(196, 186, 160), (170, 160, 135), (196, 186, 160), (150, 140, 120)][k]
        d.rectangle((ix - 140, sy - 12 * (k + 1), ix + 20, sy - 12 * k), fill=mix(BG, col, a))
    # Asia block
    d.polygon([(trench, top - 30), (1840, top - 60), (1840, top + 160), (trench + 60, top + 150)], fill=mix(BG, (112, 120, 140), a))
    # arc volcanoes
    if p < 0.95:
        for vx in (1560, 1660):
            d.polygon([(vx - 40, top - 34), (vx, top - 100), (vx + 40, top - 38)], fill=mix(BG, (130, 90, 80), a))
            d.ellipse((vx - 7, top - 112, vx + 7, top - 98), fill=mix(BG, LAVA, a))
    # mountains
    if mountain > 0:
        mx = trench - 60
        hh = 320 * mountain
        d.polygon([(mx - 340, top - 20), (mx - 220, top - 20 - hh * 0.5), (mx - 120, top - 20 - hh * 0.8), (mx - 40, top - 20 - hh),
                   (mx + 40, top - 20 - hh * 0.85), (mx + 160, top - 20 - hh * 0.7), (mx + 420, top - 20 - hh * 0.62),
                   (1840, top - 20 - hh * 0.6), (1840, top - 20), (mx + 60, top - 20)], fill=mix(BG, (82, 92, 112), a))
        # summit limestone cap
        d.polygon([(mx - 90, top - 20 - hh * 0.86), (mx - 40, top - 20 - hh), (mx + 20, top - 20 - hh * 0.9),
                   (mx + 5, top - 20 - hh * 0.82)], fill=mix(BG, (196, 186, 160), a * sed_up))
        # crustal root
        d.polygon([(mx - 240, top + 130), (mx + 300, top + 150), (mx + 120, top + 130 + 140 * mountain), (mx - 140, top + 130 + 110 * mountain)],
                  fill=mix(BG, (150, 110, 40), a))
    if quake > 0:
        qx, qy = trench - 80, top + 40
        for k in range(3):
            r = 30 + ((quake * 3 + k / 3) % 1) * 140
            al = 1 - ((quake * 3 + k / 3) % 1)
            d.ellipse((qx - r, qy - r * 0.6, qx + r, qy + r * 0.6), outline=mix(BG, RED, al * a), width=4)
    return ix, trench, top

@scene("tethys", 22.0)
def s_tethys(d, t, img):
    panel(d, t, "~80–50 MILLION YEARS AGO", BLUE, "An ocean disappears",
          [(1.5, "Ahead of India lay the Neo-Tethys Ocean.", MUTED),
           (5.0, "Its seafloor dived beneath Asia at a subduction zone, much like the Andes today, feeding a line of volcanoes.", MUTED),
           (13.0, "Sediments that had settled on India's northern margin for hundreds of millions of years rode along at the front.", WHITE)])
    a = ap(t, 0.5, 1.0)
    p = 0.15 + 0.6 * smooth(t / 22)
    ix, trench, top = xsection(d, p, a=a)
    txt(d, ((ix + 840) / 2, top + 70), "INDIA", F(30, "Bold"), (60, 35, 5), a, bg=AMBER, anchor="mm")
    txt(d, (1700, top + 60), "ASIA", F(30, "Bold"), (30, 34, 44), a, bg=(112, 120, 140), anchor="mm")
    txt(d, ((ix + trench) / 2 + 40, top - 12), "Tethys Ocean", F(24, "SemiBold"), BLUE, ap(t, 5.0), anchor="mm")
    txt(d, (trench + 330, top + 420), "Subducting slab", F(24, "SemiBold"), MUTED, ap(t, 6.0), anchor="mm")
    txt(d, (1610, top - 150), "Volcanic arc", F(24, "SemiBold"), (252, 165, 165), ap(t, 7.0), anchor="mm")
    txt(d, (ix - 60, top - 100), "Seafloor sediments", F(24, "SemiBold"), (214, 204, 184), ap(t, 13.5), anchor="mm")
    txt(d, (1340, 1010), "Schematic cross-section, not to scale", F(22, "Medium"), DIM, a, anchor="mm")

@scene("collision", 28.0)
def s_collision(d, t, img):
    if t < 13:
        c = cam_path(t, [(0, cam(-15, 62, 470)), (6, cam(15, 72, 460))])
        age = age_path(t, [(0, 60), (8, 50), (13, 46)])
        draw_globe(img, c, age, {"seychelles": True})
        d2 = ImageDraw.Draw(img)
        label(d2, c, block_pt(age, "india", (20, 77)), "INDIA", AMBER)
        label(d2, c, block_pt(age, "eurasia", (40, 90)), "ASIA", (203, 213, 225))
        flash = ap(t, 8.0, 0.3) * (1 - ap(t, 9.0, 1.2))
        if flash > 0:
            fx, fy = c.project((TRACKS["india"].matrix(age) @ ll2v(30, 80))[None, :], clamp=False)[0][0]
            for k in range(3):
                r = 30 + k * 30 + flash * 40
                d2.ellipse((fx - r, fy - r, fx + r, fy + r), outline=mix(BG, (255, 220, 120), flash), width=5)
        timeline(d2, age)
    else:
        d2 = d
        tt = t - 13
        a = ap(tt, 0.0, 0.8)
        mountain = smooth((tt - 2.5) / 10)
        ix, trench, top = xsection(d2, 1.0, mountain=mountain, sed_up=mountain, a=a)
        txt(d2, (1000, top + 70), "INDIA", F(30, "Bold"), (60, 35, 5), a, bg=AMBER, anchor="mm")
        txt(d2, (1700, top + 60), "ASIA", F(30, "Bold"), (30, 34, 44), a, bg=(112, 120, 140), anchor="mm")
        txt(d2, (1340, 1010), "Schematic cross-section, not to scale", F(22, "Medium"), DIM, a, anchor="mm")
    panel(d2, t, "~50 MILLION YEARS AGO", RED, "Impact",
          [(1.5, "India's leading edge meets Asia. Estimates range from about 60 to 40 million years ago, and India may have hit chains of islands first.", MUTED),
           (13.5, "Continental crust is too light to sink like seafloor, so instead it crumples, thickens and stacks up.", WHITE),
           (20.5, "The crash slows India to about 4–6 cm a year, but it never stops pushing.", MUTED)])

@scene("himalaya", 24.0)
def s_himalaya(d, t, img):
    panel(d, t, "THE ROOF OF THE WORLD", AMBER, "The Himalayas rise",
          [(1.5, "Stacked, thickened crust builds the Himalayas and lifts the vast Tibetan Plateau behind them.", MUTED),
           (8.5, "Limestone laid down on a tropical seafloor about 450 million years ago, long before the collision, is carried to the top.", WHITE),
           (16.5, "That's why trilobite fragments sit on the summit of Everest today.", AMBER)])
    sx, sy = everest(d, t, rise=0.3 + 0.7 * smooth(t / 9), x0=930, base=900)
    a = ap(t, 9.0)
    if a > 0:
        trilobite(d, sx - 10, sy + 85, 0.6, mix((196, 186, 160), (110, 90, 60), a))
        txt(d, (sx + 160, sy + 20), "Ordovician marine limestone", F(26, "SemiBold"), (214, 204, 184), a, anchor="lm")
        d.line((sx + 50, sy + 50, sx + 150, sy + 22), fill=mix(BG, (214, 204, 184), a), width=3)
    ea = ap(t, 4.0)
    txt(d, (sx, sy - 40), "Everest", F(30, "Bold"), WHITE, ea, anchor="mm")
    txt(d, (1700, 820), "Tibetan Plateau →", F(26, "SemiBold"), MUTED, ap(t, 5.0), anchor="mm")

@scene("today", 24.0)
def s_today(d, t, img):
    c = cam_path(t, [(0, cam(15, 72, 460)), (5, cam(22, 80, 500, cy=540))])
    age = 0
    pulse = (t * 0.7) % 1
    rings = [(ll2v(28.2, 84.7), mix(OCEAN, RED, (1 - pulse) * ap(t, 9.0)), 16 + pulse * 60, 4)]
    arrows = [(ll2v(14, 77), ll2v(26, 80), mix(OCEAN, WHITE, ap(t, 2.0)), 6)]
    draw_globe(img, c, age, {"rings": rings, "arrows": arrows, "dots": [(ll2v(28.2, 84.7), mix(OCEAN, RED, ap(t, 9.0)), 8)]})
    d2 = ImageDraw.Draw(img)
    panel(d2, t, "TODAY", TEAL, "The collision isn't over",
          [(1.5, "India still pushes north into Asia by a few centimetres every year.", MUTED),
           (6.0, "The Himalaya keeps rising by millimetres a year, while erosion wears it down.", MUTED),
           (9.5, "The built-up strain is released in earthquakes, like the 2015 Gorkha earthquake in Nepal.", (252, 165, 165)),
           (15.5, "New research even suggests the Indian plate may be peeling apart, or delaminating, beneath Tibet.", WHITE)])
    label(d2, c, ll2v(16, 76), "INDIA", AMBER, ap(t, 1.0), dy=50)
    label(d2, c, ll2v(38, 92), "TIBETAN PLATEAU", (203, 213, 225), ap(t, 6.5), size=22)
    label(d2, c, ll2v(28.2, 84.7), "Nepal 2015", (252, 165, 165), ap(t, 9.5), size=20, dy=42)

@scene("recap", 18.0)
def s_recap(d, t, img):
    txt(d, (W / 2, 150), "THE JOURNEY IN ONE LINE", F(28, "SemiBold"), AMBER, ap(t, 0.0), anchor="mm")
    txt(d, (W / 2, 220), "200 million years, about 6,000+ km", F(56, "Bold", True), WHITE, ap(t, 0.3), anchor="mm")
    steps = [("~200 Ma", "Part of Gondwana"), ("~180 Ma", "Gondwana starts to split"), ("~130 Ma", "Splits from Antarctica"),
             ("~88 Ma", "Leaves Madagascar"), ("~66 Ma", "Deccan Traps erupt"), ("~50 Ma", "Collides with Asia"),
             ("Today", "Himalayas still rising")]
    x0, x1, y = 160, 1760, 560
    prog = smooth((t - 1.0) / 12)
    d.line((x0, y, x1, y), fill=DIM, width=4)
    d.line((x0, y, x0 + (x1 - x0) * prog, y), fill=AMBER, width=6)
    for i, (age_s, s) in enumerate(steps):
        x = x0 + (x1 - x0) * i / (len(steps) - 1)
        a = ap(t, 1.0 + i * 12 / 6 * 0.95)
        r = 16
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix(BG, AMBER if a > 0.5 else DIM, max(a, 0.4)))
        up = i % 2 == 0
        yy = y - 110 if up else y + 70
        txt(d, (x, yy), age_s, F(32, "Bold"), AMBER, a, anchor="mm")
        for j, ln in enumerate(wrap(d, s, F(26, "Medium"), 220)):
            txt(d, (x, yy + 44 + j * 34), ln, F(26, "Medium"), WHITE, a, anchor="mm")

@scene("end", 7.0)
def s_end(d, t, img):
    a = ap(t, 0.2)
    txt(d, (W / 2, 380), "Dates are approximate, and some are still debated.", F(40, "SemiBold"), WHITE, a, anchor="mm")
    txt(d, (W / 2, 440), "Continent motions are simplified for illustration.", F(32, "Medium"), MUTED, a, anchor="mm")
    txt(d, (W / 2, 560), "Sources: USGS · Geological Society of London · Nature (Kumar et al., 2007)", F(26, "Medium"), MUTED, ap(t, 0.8), anchor="mm")
    txt(d, (W / 2, 600), "IUGS Geoheritage · Natural Earth coastline data", F(26, "Medium"), MUTED, ap(t, 0.9), anchor="mm")

TOTAL = sum(s[1] for s in SCENES)
FADE = 0.5

def frame(idx, t):
    name, dur, fn = SCENES[idx]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fn(d, t, img)
    fa = min(clamp(t / FADE) if idx > 0 else clamp(t / 1.0), clamp((dur - t) / FADE))
    if fa < 1:
        img = Image.blend(Image.new("RGB", (W, H), BG), img, fa)
    return img

def render_scene(idx, out):
    name, dur, fn = SCENES[idx]
    n = round(dur * FPS)
    tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for k in range(n):
        p.stdin.write(frame(idx, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit(f"ffmpeg failed: {name}")
    os.replace(tmp, out)

if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "stills":
        spec = sys.argv[2:]  # name:time
        for sp in spec:
            nm, tt = sp.split(":")
            idx = [s[0] for s in SCENES].index(nm)
            frame(idx, float(tt)).save(f"out/still_{nm}_{tt}.png")
    elif cmd == "scenes":
        for nm in sys.argv[2:]:
            idx = [s[0] for s in SCENES].index(nm)
            render_scene(idx, f"out/{idx:02d}_{nm}.mp4")
            print("rendered", nm, flush=True)
    elif cmd == "total":
        print(TOTAL, [s[0] for s in SCENES])
