"""Documentary scenes: Pahalgam attack and Operation Sindoor. fn(t, S, E, dur) -> Image."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import Frame, GS, clamp, ease, ease_io, mix, scale, fade, put, wrap, apply_vignette
from engine import font as efont
from mapviz import Cam, cam_path, draw_map, W, H

BG = (9, 11, 17)
WHITE = (240, 242, 246)
MUTED = (150, 158, 172)
DIMT = (95, 102, 118)
AMBER = (240, 180, 80)
RED = (235, 75, 60)
VERM = (220, 40, 40)
CANDLE = (255, 190, 110)
BLUE = (110, 160, 240)
TEAL = (90, 200, 180)

def F_(kind, size, w=None): return efont(kind, size, w)
def H1(size=64): return F_("inter", size, 700)
def LBL(size=22): return F_("inter", size, 600)
def BODY(size=34): return F_("inter", size, 500)

def kicker(F, t, s, col, x=110, y=110, start=0.0):
    put(F, s, LBL(24), col, (x, y), fade(t, start, 0.6), spacing=4)

def caption(F, t, kick, line, start, end=None, x=110, y=905, kcol=AMBER, width=1300):
    a = fade(t, start, 0.6, end)
    if a <= 0: return
    F.d.rectangle((x - 30, y - 52, x - 24, y + 70), fill=scale(kcol, a))
    put(F, kick, LBL(22), kcol, (x, y - 50), a, spacing=3)
    yy = y - 8
    for ln in wrap(line, BODY(38), width):
        put(F, ln, BODY(38), WHITE, (x, yy), a, dy=(1 - a) * 8); yy += 48

def datecard(F, t, s, start, end=None):
    a = fade(t, start, 0.6, end)
    if a <= 0: return
    put(F, s, F_("inter", 26, 700), WHITE, (1810, 100), a, anchor="r", spacing=3)
    F.d.rectangle((1810 - 6, 138, 1810, 144), fill=scale(AMBER, a))

def marker(F, cam, lon, lat, label, a, col=WHITE, size=7, pulse=0.0, t=0.0, lab_dx=16, lab_dy=-14, lsize=22, anchor="l"):
    if a <= 0: return
    x, y = cam.xy(lon, lat)
    if pulse > 0:
        for k in range(2):
            ph = (t * 0.8 + k * 0.5) % 1
            r = size + ph * 46
            F.d.ellipse((x - r, y - r, x + r, y + r), outline=scale(col, a * pulse * (1 - ph)), width=2)
    F.gdot(x, y, size * 5, scale(col, 0.55 * a))
    F.d.ellipse((x - size, y - size, x + size, y + size), fill=scale(col, a))
    if label:
        put(F, label, LBL(lsize), col, (x + lab_dx, y + lab_dy - lsize * 0.6), a, anchor=anchor)

def map_frame(cam, **kw):
    return Frame(draw_map(cam, **kw))

def finish(F, vig=True, bloom=1.0):
    img = F.finish(bloom)
    return apply_vignette(img) if vig else img

def disclaimer(F, a=1.0):
    put(F, "BOUNDARIES SHOWN ARE DE FACTO AND ILLUSTRATIVE  ·  KASHMIR IS DISPUTED", LBL(16), DIMT, (1810, 1040), a * 0.9, anchor="r", spacing=2)

# ------------------------------------------------------------------ meadow illustration
_mr = random.Random(4)
RIDGES = []
for layer in range(4):
    pts = []
    for x in range(-100, 2300, 40):
        base = 470 + layer * 95
        h = 140 - layer * 25
        y = base - h * (0.5 + 0.5 * math.sin(x / (260 - layer * 40) + layer * 1.7)) - 30 * math.sin(x / 97 + layer)
        pts.append((x, y))
    RIDGES.append(pts)
PINES = [(_mr.uniform(-60, 2100), _mr.uniform(0, 1)) for _ in range(160)]

def meadow(t, dawn=False, drift=0.0):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    top, low = ((40, 46, 80), (230, 150, 110)) if dawn else ((18, 20, 40), (150, 90, 90))
    for y in range(0, 620, 4):
        f = y / 620
        d.rectangle((0, y, W, y + 4), fill=mix(top, low, f ** 1.6))
    F = Frame(img)
    F.gdot(1380 if dawn else 560, 470, 180, scale((255, 200, 140), 0.16))
    cols = [(70, 78, 110), (52, 62, 84), (38, 52, 62), (28, 44, 46)]
    for i, pts in enumerate(RIDGES):
        off = drift * (6 + i * 10)
        P = [(x - off, y) for x, y in pts] + [(W + 200, H), (-200, H)]
        F.d.polygon(P, fill=cols[i] if not dawn else mix(cols[i], (120, 100, 110), 0.25 - i * 0.05))
        if i == 0:
            for x, y in pts[::1]:
                if y < 380: F.d.polygon([(x - off - 18, y + 14), (x - off, y), (x - off + 18, y + 14)], fill=(220, 225, 235))
    # meadow
    my = 800
    F.d.polygon([(-100, my), (W + 100, my - 40), (W + 100, H), (-100, H)], fill=(44, 70, 46) if not dawn else (70, 100, 60))
    for x, fr in PINES:
        x2 = x - drift * 48
        if x2 < -60 or x2 > W + 60: continue
        y = 690 + fr * 120
        if 700 < x2 < 1250 and fr > 0.3: continue   # leave the meadow open
        h = 90 + fr * 110
        c = (18, 34, 28) if not dawn else (28, 50, 38)
        for k in range(3):
            w = h * (0.32 - k * 0.07)
            yy = y - k * h * 0.28
            F.d.polygon([(x2 - w, yy), (x2, yy - h * 0.5), (x2 + w, yy)], fill=c)
    # mist
    for k in range(9):
        x = (k * 300 + t * 18) % (W + 600) - 300
        F.gdot(x, 740 + (k % 3) * 20, 150, (6, 6, 8) if not dawn else (10, 9, 9))
    return F

# ------------------------------------------------------------------ scenes
def s_meadow(t, S, E, dur):
    F = meadow(t, drift=t * 0.6)
    put(F, "BAISARAN MEADOW  ·  PAHALGAM", LBL(26), WHITE, (110, 110), fade(t, 1.0, 1.0), spacing=5)
    put(F, "Indian-administered Kashmir", F_("italic", 40), MUTED, (110, 150), fade(t, 1.6, 1.0))
    datecard(F, t, "22 APRIL 2025", S[1] + 0.5)
    return finish(F)

def s_title(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    a = fade(t, 0.3, 1.0)
    put(F, "PAHALGAM", F_("inter", 120, 700), WHITE, (W / 2, 330), a, anchor="c", spacing=18, glow=6)
    put(F, "TO", LBL(30), AMBER, (W / 2, 490), fade(t, 0.8, 0.8), anchor="c", spacing=10)
    put(F, "SINDOOR", F_("inter", 120, 700), VERM, (W / 2, 540), fade(t, 1.2, 1.0), anchor="c", spacing=18, glow=10)
    put(F, "The attack, the strikes, and four days of conflict", F_("italic", 44), MUTED, (W / 2, 730), fade(t, 2.0, 1.0), anchor="c")
    F.d.line((W / 2 - 220, 700, W / 2 + 220, 700), fill=scale(AMBER, fade(t, 1.6, 1)), width=2)
    return finish(F)

def s_context(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(76, 26.5, 34)), (S[0] + 4, Cam(76, 26.5, 34)), (S[1] - 0.5, Cam(74.6, 33.6, 140)), (S[1] + 5, Cam(74.9, 33.9, 250))])
    F = map_frame(cam, loc=fade(t, S[1] + 0.5, 1.2), t=t)
    za = 1 - fade(t, S[0] + 4, 1.0)
    for name, lon, lat in (("INDIA", 79, 22), ("PAKISTAN", 69, 28.5), ("CHINA", 86, 33), ("AFGHANISTAN", 65.5, 33.5)):
        x, y = cam.xy(lon, lat)
        put(F, name, LBL(26), MUTED, (x, y), za, anchor="c", spacing=6)
    ka = fade(t, 1.5, 1.0, S[1] + 4)
    x, y = cam.xy(75.3, 35.2)
    put(F, "KASHMIR", LBL(30), AMBER, (x, y), ka, anchor="c", spacing=8)
    put(F, "Disputed since 1947", F_("italic", 32), WHITE, (x, y + 40), ka * fade(t, 2.5, 1), anchor="c")
    la = fade(t, S[1] + 1.2, 0.8)
    if la > 0:
        x, y = cam.xy(73.9, 34.6)
        put(F, "LINE OF CONTROL", LBL(20), AMBER, (x - 20, y), la, anchor="r", spacing=3)
        put(F, "PAKISTAN-ADMINISTERED", LBL(18), MUTED, cam.xy(73.2, 35.4), la, anchor="c", spacing=2)
        put(F, "INDIAN-ADMINISTERED", LBL(18), MUTED, cam.xy(75.9, 34.4), la, anchor="c", spacing=2)
    marker(F, cam, 74.80, 34.08, "Srinagar", fade(t, S[1] + 2.5, 0.6), MUTED, 5, lsize=20)
    marker(F, cam, 75.315, 34.016, "Pahalgam", fade(t, S[1] + 3.5, 0.6), CANDLE, 8, pulse=1, t=t, lsize=26)
    disclaimer(F, fade(t, S[1], 1))
    return finish(F)

def s_attack(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(74.9, 33.9, 250)), (6, Cam(75.25, 34.02, 900))])
    F = map_frame(cam, loc=1, dim=1 - 0.6 * fade(t, S[1], 1.5), t=t)
    mk = 1 - fade(t, S[1], 0.8)
    marker(F, cam, 75.315, 34.016, "Pahalgam", fade(t, 0.2, 0.6) * mk, MUTED, 6, lsize=22)
    marker(F, cam, 75.34, 34.04, "Baisaran", fade(t, 2.0, 0.8) * mk, CANDLE, 9, pulse=1, t=t, lab_dy=-30, lsize=26)
    datecard(F, t, "22 APRIL 2025  ·  ~2:50 PM", 0.5)
    # memorial: 26 lights
    ma = fade(t, S[1] + 0.3, 1.0)
    if ma > 0:
        F.d.rectangle((0, 0, W, H), fill=None)
        cx, cy = W / 2, 470
        for i in range(26):
            la = fade(t, S[1] + 0.6 + i * 0.22, 0.6)
            if la <= 0: continue
            row, col = divmod(i, 13)
            x = cx - 6 * 70 - 35 + col * 70 + (35 if row else 0) - 35
            y = cy + row * 90
            fl = 0.85 + 0.15 * math.sin(t * 7 + i * 1.3)
            F.d.rectangle((x - 9, y, x + 9, y + 34), fill=scale((220, 210, 190), la * 0.9))
            F.d.ellipse((x - 5, y - 20 * fl, x + 5, y - 2), fill=scale(CANDLE, la))
            F.gdot(x, y - 10, 18 * fl, scale(CANDLE, 0.45 * la))
        n = min(26, int(max(0, (t - S[1] - 0.6) / 0.22) + 1))
        put(F, f"{n}", F_("inter", 120, 700), WHITE, (cx, 200), ma, anchor="c", glow=6)
        put(F, "LIVES LOST", LBL(26), CANDLE, (cx, 345), ma, anchor="c", spacing=6)
        put(F, "25 tourists  ·  1 local pony operator", F_("italic", 40), MUTED, (cx, 680), fade(t, S[1] + 3, 1), anchor="c")
    caption(F, t, "THE ATTACK", "Gunmen opened fire on visitors in the meadow", S[0] + 0.5, S[1] - 0.2)
    caption(F, t, "DEADLIEST IN 25 YEARS", "The worst attack on civilians in the region since 2000", S[1] + 5, kcol=CANDLE)
    return finish(F)

def card(F, x, y, w, h, kick, title, body, a, col):
    if a <= 0: return
    F.d.rounded_rectangle((x, y, x + w, y + h), 14, fill=scale((22, 26, 36), a), outline=scale((50, 56, 70), a), width=2)
    F.d.rectangle((x, y + 14, x + 6, y + h - 14), fill=scale(col, a))
    put(F, kick, LBL(20), col, (x + 32, y + 22), a, spacing=3)
    put(F, title, F_("inter", 36, 700), WHITE, (x + 32, y + 56), a)
    yy = y + 108
    for ln in wrap(body, BODY(28), w - 64):
        put(F, ln, BODY(28), MUTED, (x + 32, yy), a); yy += 38

def s_claim(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "WHO WAS RESPONSIBLE?", AMBER)
    a1 = fade(t, 0.6, 0.7)
    card(F, 110, 200, 820, 250, "22 APRIL", "Claim posted", "The Resistance Front (TRF) claims the attack. India calls TRF a front for Lashkar-e-Taiba.", a1, RED)
    a2 = fade(t, S[0] + 5.5, 0.7)
    card(F, 990, 200, 820, 250, "DAYS LATER", "Claim withdrawn", "TRF denies any involvement, saying the earlier message was unauthorised.", a2, MUTED)
    a3 = fade(t, S[1] + 0.2, 0.7)
    card(F, 110, 520, 820, 250, "INDIA", "Blames Pakistan", "New Delhi says the attackers were backed from across the border.", a3, AMBER)
    a4 = fade(t, S[1] + 3.5, 0.7)
    card(F, 990, 520, 820, 250, "PAKISTAN", "Denies involvement", "Islamabad rejects the charge and calls for a neutral, international investigation.", a4, TEAL)
    if a2 > 0:
        F.d.line((930, 325, 990, 325), fill=scale(MUTED, a2), width=3)
    return finish(F)

def s_measures(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(72.8, 30.6, 92)), (dur, Cam(73.0, 30.8, 100))])
    ra = fade(t, S[0] + 2.0, 1.5)
    F = map_frame(cam, rivers=ra, loc=1, dim=0.75, t=t)
    marker(F, cam, 74.57, 31.60, "Attari–Wagah", fade(t, S[0] + 5.5, 0.6), RED, 7, pulse=1, t=t, lsize=22)
    if ra > 0:
        x, y = cam.xy(70.6, 28.9)
        put(F, "INDUS", LBL(22), (120, 170, 230), (x, y), ra, anchor="c", spacing=5)
        x, y = cam.xy(72.6, 31.9)
        put(F, "CHENAB", LBL(18), (120, 170, 230), (x, y), ra, anchor="c", spacing=4)
        x, y = cam.xy(73.2, 29.8)
        put(F, "SUTLEJ", LBL(18), (120, 170, 230), (x, y), ra, anchor="c", spacing=4)
    # India column (left)
    put(F, "INDIA  ·  23 APRIL", LBL(24), AMBER, (110, 110), fade(t, S[0], 0.6), spacing=4)
    items_i = [("Indus Waters Treaty (1960)", "held in abeyance"), ("Attari border crossing", "closed"), ("Visas for Pakistanis", "cancelled"), ("Pakistani military advisers", "expelled")]
    for i, (a_, b_) in enumerate(items_i):
        al = fade(t, S[0] + 1.5 + i * 2.6, 0.6)
        if al <= 0: continue
        y = 170 + i * 92
        F.d.rounded_rectangle((100, y, 640, y + 78), 10, fill=scale((20, 24, 34), al * 0.95))
        F.d.rectangle((100, y + 10, 104, y + 68), fill=scale(AMBER, al))
        put(F, a_, F_("inter", 28, 700), WHITE, (124, y + 10), al)
        put(F, b_, BODY(24), AMBER, (124, y + 44), al)
    put(F, "PAKISTAN  ·  24 APRIL", LBL(24), TEAL, (1810, 110), fade(t, S[1], 0.6), anchor="r", spacing=4)
    items_p = [("Airspace", "closed to Indian airlines"), ("Trade with India", "suspended"), ("Simla Agreement (1972)", "may be held in abeyance"), ("Stopping Indus waters", "“an act of war”")]
    for i, (a_, b_) in enumerate(items_p):
        al = fade(t, S[1] + 1.2 + i * 2.4, 0.6)
        if al <= 0: continue
        y = 170 + i * 92
        F.d.rounded_rectangle((1280, y, 1820, y + 78), 10, fill=scale((20, 24, 34), al * 0.95))
        F.d.rectangle((1816, y + 10, 1820, y + 68), fill=scale(TEAL, al))
        put(F, a_, F_("inter", 28, 700), WHITE, (1796, y + 10), al, anchor="r")
        put(F, b_, BODY(24), TEAL, (1796, y + 44), al, anchor="r")
    disclaimer(F)
    return finish(F)

# sindoor particles forming the word
_pm = Image.new("L", (W, H), 0)
ImageDraw.Draw(_pm).text((W / 2, 470), "SINDOOR", font=efont("inter", 230, 700), fill=255, anchor="mm")
_ys, _xs = np.nonzero(np.asarray(_pm)[::5, ::5] > 128)
_TARG = np.stack([_xs * 5, _ys * 5], 1).astype(float)
_rng = np.random.default_rng(3)
_TARG = _TARG[_rng.permutation(len(_TARG))][:2600]
_START = np.stack([_rng.uniform(-300, W + 300, len(_TARG)), _rng.uniform(H * 0.6, H + 400, len(_TARG))], 1)
_PH = _rng.uniform(0, 6.28, len(_TARG))
def s_name(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), (12, 6, 8)))
    k = np.clip((t - 0.8 - (_PH / 6.28) * 1.8) / 3.0, 0, 1)
    k = 1 - (1 - k) ** 3
    sw = np.sin(t * 1.3 + _PH)[:, None] * np.stack([np.ones(len(_PH)) * 40, np.ones(len(_PH)) * 20], 1)
    P = _START * (1 - k[:, None]) + _TARG * k[:, None] + sw * (1 - k[:, None])
    for i in range(len(P)):
        x, y = P[i]
        c = scale(VERM, 0.6 + 0.4 * k[i])
        F.d.ellipse((x - 2.6, y - 2.6, x + 2.6, y + 2.6), fill=c)
        if i % 3 == 0: F.gdot(x, y, 12, scale((200, 30, 30), 0.35))
    put(F, "OPERATION", LBL(30), WHITE, (W / 2, 280), fade(t, 0.4, 1.0), anchor="c", spacing=14)
    put(F, "Sindoor: the red vermilion worn by married Hindu women", F_("italic", 44), CREAM if False else (235, 220, 210), (W / 2, 640), fade(t, S[0] + 4.5, 1.0), anchor="c")
    put(F, "Named, officials said, for the women widowed at Pahalgam", BODY(30), MUTED, (W / 2, 710), fade(t, S[0] + 7.5, 1.0), anchor="c")
    return finish(F, bloom=1.2)

TARGETS = [  # (name, lon, lat, side)
    ("Sawai Nala, Muzaffarabad", 73.50, 34.40, "K"), ("Syedna Bilal, Muzaffarabad", 73.44, 34.33, "K"),
    ("Gulpur, Kotli", 73.95, 33.48, "K"), ("Abbas, Kotli", 73.88, 33.53, "K"), ("Barnala, Bhimber", 74.06, 32.95, "K"),
    ("Sarjal, Narowal", 75.03, 32.30, "P"), ("Mehmoona Joya, Sialkot", 74.50, 32.55, "P"),
    ("Muridke", 74.26, 31.80, "P"), ("Bahawalpur", 71.68, 29.39, "P")]
LABELS_SHOWN = {"Sawai Nala, Muzaffarabad": (-1, -24), "Gulpur, Kotli": (1, 10), "Barnala, Bhimber": (-1, 14),
                "Sarjal, Narowal": (1, 0), "Mehmoona Joya, Sialkot": (-1, -6), "Muridke": (-1, 10), "Bahawalpur": (1, 0),
                "Syedna Bilal, Muzaffarabad": (1, 14), "Abbas, Kotli": (1, -18)}
def s_strikes(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(73.4, 32.6, 170)), (S[1] + 6, Cam(73.2, 31.6, 150)), (S[1] + 9, Cam(73.0, 31.2, 125))])
    F = map_frame(cam, loc=1, dim=0.85, t=t)
    datecard(F, t, "7 MAY 2025  ·  ~1:05–1:30 AM", 0.4)
    for i, (n, lon, lat, side) in enumerate(TARGETS):
        st = S[0] + 2.0 + i * 0.55 if i < 5 else S[1] + 4.0 + (i - 5) * 0.8
        a = fade(t, st, 0.4)
        if a <= 0: continue
        flash = clamp(1 - (t - st) / 0.8)
        x, y = cam.xy(lon, lat)
        if flash > 0:
            F.gdot(x, y, 60 + 120 * (1 - flash), scale((255, 220, 150), flash))
        sd, dy = LABELS_SHOWN.get(n, (1, 0))
        show = fade(t, st + 0.3, 0.5) * (fade(t, S[1] + 0.2, 0.5) if side == "K" else 1)
        marker(F, cam, lon, lat, None, a, RED, 7, pulse=0.6, t=t)
        if show > 0:
            put(F, n, LBL(20), WHITE, (x + 16 * sd, y + dy - 12), show, anchor="l" if sd > 0 else "r")
    # tallies
    ka = fade(t, S[1] + 0.2, 0.6)
    put(F, "5", F_("inter", 80, 700), RED, (110, 150), ka)
    put(F, "IN PAKISTAN-ADMINISTERED KASHMIR", LBL(20), WHITE, (180, 180), ka, spacing=3)
    pa = fade(t, S[1] + 4.0, 0.6)
    put(F, "4", F_("inter", 80, 700), RED, (110, 250), pa)
    put(F, "IN PAKISTAN’S PUNJAB", LBL(20), WHITE, (180, 280), pa, spacing=3)
    # claims
    ca = fade(t, S[2] + 0.2, 0.6)
    if ca > 0:
        for j, (who, txt, col) in enumerate([("INDIA SAYS", "Only militant sites hit; over 100 militants killed", AMBER),
                                              ("PAKISTAN SAYS", "Civilian areas and mosques hit; civilians killed", TEAL)]):
            al = fade(t, S[2] + 0.2 + j * 5.5, 0.6)
            x = 110 + j * 860
            F.d.rounded_rectangle((x, 860, x + 820, 1000), 12, fill=scale((18, 22, 32), al))
            F.d.rectangle((x, 872, x + 5, 988), fill=scale(col, al))
            put(F, who, LBL(20), col, (x + 28, 876), al, spacing=3)
            for k, ln in enumerate(wrap(txt, BODY(30), 760)):
                put(F, ln, BODY(30), WHITE, (x + 28, 914 + k * 38), al)
    disclaimer(F)
    return finish(F)

AIRBASES = [("Nur Khan", 73.10, 33.62), ("Rafiqui", 72.28, 30.76), ("Rahim Yar Khan", 70.28, 28.39),
            ("Sargodha", 72.67, 32.05), ("Bholari", 68.10, 25.20), ("Jacobabad", 68.45, 28.28)]
def s_escalation(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(74.2, 33.4, 230)), (S[1] - 0.5, Cam(74.0, 33.2, 210)), (S[1] + 2.5, Cam(71.8, 29.8, 78))])
    F = map_frame(cam, loc=1, dim=0.85, t=t)
    # shelling along the LoC
    sa = fade(t, S[0] + 1.0, 0.8, S[1] + 2)
    if sa > 0:
        from mapviz import LOC_RUNS
        run = LOC_RUNS[0]
        for k in range(0, len(run), 3):
            ph = (t * 1.3 + k * 0.37) % 1
            x, y = cam.xy(*run[k])
            F.gdot(x, y, 20 + 40 * ph, scale((255, 140, 70), sa * (1 - ph) * 0.8))
        marker(F, cam, 74.09, 33.77, "Poonch", fade(t, S[0] + 4.0, 0.6) * sa / max(sa, 1e-6) if sa > 0 else 0, CANDLE, 8, pulse=1, t=t, lsize=26)
        if t > S[0] + 6:
            x, y = cam.xy(74.09, 33.77)
            put(F, "16 civilians killed in shelling", F_("inter", 30, 700), WHITE, (x + 30, y + 22), fade(t, S[0] + 6.5, 0.6) * sa)
            put(F, "13 of them in Poonch city", BODY(26), MUTED, (x + 30, y + 62), fade(t, S[0] + 7.5, 0.6) * sa)
    # drones / missiles traded (streaks crossing the border)
    da = fade(t, S[1] + 0.5, 0.6, S[2] + 6)
    if da > 0:
        r = random.Random(int(t * 3))
        for k in range(14):
            ph = ((t * 0.6) + k / 14) % 1
            lat = 24.5 + (k * 0.83) % 9.5
            dirn = 1 if k % 2 else -1
            lon0, lon1 = (70.5, 74.8) if dirn > 0 else (75.2, 71.0)
            lon = lon0 + (lon1 - lon0) * ph
            x, y = cam.xy(lon, lat); x2, y2 = cam.xy(lon - (lon1 - lon0) * 0.06, lat)
            col = (255, 140, 80) if dirn < 0 else (120, 170, 255)
            F.d.line((x2, y2, x, y), fill=scale(col, da * (1 - abs(ph - 0.5) * 1.6)), width=2)
            F.gdot(x, y, 10, scale(col, da * 0.8))
    # airbases
    for i, (n, lon, lat) in enumerate(AIRBASES):
        st = S[1] + 4.0 + i * 0.45
        a = fade(t, st, 0.4) * (1 - fade(t, S[2] + 6, 0.8))
        fl = clamp(1 - (t - st) / 0.8)
        if a > 0:
            x, y = cam.xy(lon, lat)
            if fl > 0: F.gdot(x, y, 50 + 80 * (1 - fl), scale((255, 220, 150), fl))
            marker(F, cam, lon, lat, n, a, RED, 6, lsize=20)
    put(F, "INDIA SAYS IT STRUCK PAKISTANI AIR BASES  ·  10 MAY", LBL(22), RED, (110, 110), fade(t, S[1] + 4.0, 0.6, S[2] - 0.2), spacing=3)
    pa = fade(t, S[2] + 0.2, 0.6)
    if pa > 0:
        put(F, "OPERATION BUNYAN-UM-MARSOOS", LBL(24), TEAL, (110, 110), pa, spacing=4)
        put(F, "Pakistan says it hit 26 Indian military targets", F_("inter", 34, 700), WHITE, (110, 150), pa)
        put(F, "India: claims of major damage are false", BODY(30), MUTED, (110, 200), fade(t, S[2] + 4.0, 0.6))
    datecard(F, t, "7–10 MAY 2025", 0.4)
    disclaimer(F)
    return finish(F)

def stamp(F, s, cx, cy, col, a, angle=-10, size=54):
    if a <= 0: return
    f = efont("inter", size, 700)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = int(tmp.textlength(s, font=f)) + 50
    im = Image.new("RGBA", (tw, size + 44), (0, 0, 0, 0))
    sd = ImageDraw.Draw(im)
    sd.rounded_rectangle((3, 3, tw - 3, size + 41), 10, outline=col + (255,), width=6)
    sd.text((tw / 2, (size + 44) / 2), s, font=f, fill=col + (255,), anchor="mm")
    sc = 1 + (1 - a) * 0.8
    im = im.resize((int(im.width * sc), int(im.height * sc))).rotate(angle, expand=True, resample=Image.BICUBIC)
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    F.img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)

def s_contested(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "CONTESTED CLAIMS  ·  THE AIR WAR", AMBER)
    cols = [("PAKISTAN SAYS", ["Shot down five or six Indian jets"], TEAL, S[0] + 1.5),
            ("INDIA SAYS", ["CDS: some aircraft were lost, number not given", "Claim of six “absolutely incorrect”", "Officers: “a few” Pakistani aircraft downed"], AMBER, S[0] + 6.0)]
    for j, (who, lines, col, st) in enumerate(cols):
        x = 110 + j * 860
        a = fade(t, st, 0.7)
        if a <= 0: continue
        F.d.rounded_rectangle((x, 220, x + 820, 760), 16, fill=scale((20, 24, 34), a), outline=scale((48, 54, 68), a), width=2)
        F.d.rectangle((x, 236, x + 6, 744), fill=scale(col, a))
        put(F, who, LBL(26), col, (x + 40, 260), a, spacing=5)
        yy = 330
        for k, ln in enumerate(lines):
            la = fade(t, st + 0.6 + k * 2.2, 0.6)
            for w_ in wrap(ln, F_("inter", 40, 600), 720):
                put(F, w_, F_("inter", 40, 600), WHITE, (x + 40, yy), la); yy += 54
            yy += 30
    stamp(F, "NOT INDEPENDENTLY VERIFIED", W / 2, 880, (230, 90, 80), fade(t, S[1] + 2.5, 0.3))
    return finish(F)

def clock(F, cx, cy, R, hh, mm, a):
    F.d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=scale((22, 26, 36), a), outline=scale(MUTED, a), width=4)
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        r1 = R - 26 if k % 3 == 0 else R - 16
        F.d.line((cx + math.cos(ang) * r1, cy + math.sin(ang) * r1, cx + math.cos(ang) * (R - 6), cy + math.sin(ang) * (R - 6)), fill=scale(WHITE, a), width=4 if k % 3 == 0 else 2)
    ha = math.radians(((hh % 12) + mm / 60) * 30 - 90); ma = math.radians(mm * 6 - 90)
    F.d.line((cx, cy, cx + math.cos(ha) * R * 0.5, cy + math.sin(ha) * R * 0.5), fill=scale(WHITE, a), width=10)
    F.d.line((cx, cy, cx + math.cos(ma) * R * 0.78, cy + math.sin(ma) * R * 0.78), fill=scale(AMBER, a), width=6)
    F.d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=scale(AMBER, a))

def s_ceasefire(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "CEASEFIRE  ·  10 MAY 2025", AMBER)
    p = ease_io(clamp((t - S[0] - 2.0) / 5.0))
    total = 15 * 60 + 35 + p * 85
    hh, mm = int(total // 60), total % 60
    a = fade(t, 0.3, 0.8)
    clock(F, 520, 520, 250, hh, mm, a)
    put(F, f"{hh:02d}:{int(mm):02d}", F_("inter", 64, 700), WHITE, (520, 830), a, anchor="c")
    ev = [(S[0] + 1.0, "15:35", "Pakistan’s DGMO calls India’s DGMO", WHITE),
          (S[0] + 5.5, "17:00", "Firing and military action to stop", AMBER),
          (S[1] + 0.3, "US", "Trump announces it first, credits US mediation", TEAL),
          (S[1] + 4.0, "INDIA", "Says it was agreed directly between the militaries", AMBER)]
    for k, (st, tag, txt, col) in enumerate(ev):
        al = fade(t, st, 0.6)
        y = 270 + k * 150
        put(F, tag, F_("inter", 40, 700), col, (920, y), al)
        for j, ln in enumerate(wrap(txt, BODY(34), 760)):
            put(F, ln, BODY(34), WHITE, (1080, y + 4 + j * 44), al)
    return finish(F)

def counter(F, x, y, val, label, sub, a, col):
    if a <= 0: return
    put(F, str(val), F_("inter", 110, 700), col, (x, y), a, anchor="c", glow=4)
    put(F, label, LBL(22), WHITE, (x, y + 140), a, anchor="c", spacing=3)
    put(F, sub, BODY(22), MUTED, (x, y + 176), a, anchor="c")

def s_toll(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "THE HUMAN COST", CANDLE)
    def cnt(st, n):
        return int(round(n * ease(clamp((t - st) / 1.2))))
    counter(F, 330, 230, cnt(S[0] + 0.5, 26), "KILLED AT PAHALGAM", "22 April", fade(t, S[0] + 0.5, 0.6), CANDLE)
    counter(F, 760, 230, cnt(S[0] + 3.0, 40), "PAKISTANI CIVILIANS", "per Pakistan’s military", fade(t, S[0] + 3.0, 0.6), TEAL)
    counter(F, 1160, 230, cnt(S[0] + 4.2, 11), "PAKISTANI SERVICE MEMBERS", "per Pakistan’s military", fade(t, S[0] + 4.2, 0.6), TEAL)
    counter(F, 1580, 230, cnt(S[0] + 6.5, 5), "INDIAN SOLDIERS", "per India’s military", fade(t, S[0] + 6.5, 0.6), AMBER)
    put(F, "plus civilians killed by shelling in Jammu & Kashmir", F_("italic", 38), MUTED, (W / 2, 560), fade(t, S[0] + 8.0, 0.8), anchor="c")
    a1 = fade(t, S[1] + 0.2, 0.6)
    card(F, 110, 700, 820, 220, "JULY 2025", "Attackers killed, India says", "Indian forces say three men linked to the attack were killed.", a1, AMBER)
    a2 = fade(t, S[1] + 4.0, 0.6)
    card(F, 990, 700, 820, 220, "UNITED STATES", "TRF designated", "Washington lists The Resistance Front as a foreign terrorist organisation.", a2, BLUE)
    return finish(F)

def s_close(t, S, E, dur):
    F = meadow(t, dawn=True, drift=t * 0.4)
    a = fade(t, 0.8, 1.2, S[1] - 0.6)
    put(F, "Four days of the worst fighting", F_("italic", 54), WHITE, (W / 2, 260), a, anchor="c")
    put(F, "between the two neighbours in decades", F_("italic", 54), WHITE, (W / 2, 330), a, anchor="c")
    b = fade(t, S[1] + 0.4, 1.2)
    cx = W / 2
    for i in range(26):
        la = fade(t, S[1] + 0.6 + i * 0.1, 0.6)
        x = cx - 25 * 44 / 2 + i * 44
        y = 560
        fl = 0.85 + 0.15 * math.sin(t * 7 + i)
        F.d.rectangle((x - 6, y, x + 6, y + 26), fill=scale((225, 215, 195), la * 0.9))
        F.d.ellipse((x - 4, y - 16 * fl, x + 4, y - 1), fill=scale(CANDLE, la))
        F.gdot(x, y - 8, 14, scale(CANDLE, 0.4 * la))
    put(F, "In memory of the 26", F_("italic", 64), WHITE, (cx, 250), b, anchor="c", glow=4)
    put(F, "BAISARAN  ·  22 APRIL 2025", LBL(24), CANDLE, (cx, 350), fade(t, S[1] + 1.6, 1), anchor="c", spacing=5)
    return finish(F)

def s_end(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    a = fade(t, 0.3, 0.8)
    put(F, "Figures are as reported by each government or by news outlets, and many remain disputed.", BODY(30), WHITE, (W / 2, 330), a, anchor="c")
    for i, ln in enumerate(["Sources: Al Jazeera · NBC News · Reuters via The Star · Dawn · The Express Tribune · The Wire · Scroll.in",
                            "The Tribune · ThePrint · Business Standard · Deccan Herald · ORF · NPR · Wikipedia",
                            "Map data: Natural Earth (de facto boundaries, illustrative)  ·  Narration: synthetic voice"]):
        put(F, ln, BODY(24), MUTED, (W / 2, 430 + i * 46), fade(t, 0.7 + i * 0.3, 0.8), anchor="c")
    return finish(F)

SCENE_FN = {"meadow": s_meadow, "title": s_title, "context": s_context, "attack": s_attack, "claim": s_claim,
            "measures": s_measures, "name": s_name, "strikes": s_strikes, "escalation": s_escalation,
            "contested": s_contested, "ceasefire": s_ceasefire, "toll": s_toll, "close": s_close, "end": s_end}
