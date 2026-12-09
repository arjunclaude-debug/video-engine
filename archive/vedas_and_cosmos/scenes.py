"""Scene drawing functions. Each fn(t, S, E, dur) -> PIL Image. S/E: narration segment start/end times."""
import math
import numpy as np
from PIL import Image, ImageDraw
from engine import *

STARS = Stars(900, seed=1)
STARS2 = Stars(500, seed=7, spread=1.6)

def base(t, kind="violet", bright=1.0, zoff=0.0, star_a=1.0, rot=0.0, streak=0.0):
    F = Frame(background(t, kind, bright=bright))
    STARS.draw(F, t, zoff=zoff, a=star_a, rot=rot, streak=streak)
    return F

def out(F, bloom=1.0, vig=True):
    img = F.finish(bloom)
    return apply_vignette(img) if vig else img

def ring_line(F, cx, cy, r, col, width=2, a0=0, a1=360, glow=None):
    F.d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=col, width=width)
    if glow:
        g = F.g; s = GS
        g.arc((cx / s - r / s, cy / s - r / s, cx / s + r / s, cy / s + r / s), a0, a1, fill=glow, width=max(1, int(width * 1.5 / s) + 1))

# ------------------------------------------------------------------ 1 open
def s_open(t, S, E, dur):
    F = base(t, "violet", 0.9, zoff=t * 0.10)
    a = fade(t, 0.8, 2.0) * (1 - fade(t, S[1] - 0.2, 1.0))
    put(F, "Where did all of this come from?", font("italic", 64), CREAM, (W / 2, 470), a * fade(t, S[0] + 3.2, 1.2), anchor="c", glow=6)
    ta = fade(t, S[1] + 0.3, 1.6)
    
    put(F, "THE VEDAS", font("cinzel", 132, 700), GOLD, (W / 2, 330), ta, anchor="c", glow=14, spacing=10, dy=(1 - ta) * 20)
    put(F, "& THE COSMOS", font("cinzel", 72, 600), CREAM, (W / 2, 500), fade(t, S[1] + 0.9, 1.6), anchor="c", glow=8, spacing=12)
    put(F, "ANCIENT QUESTIONS  ·  MODERN ASTROPHYSICS", font("inter", 26, 600), MUTED, (W / 2, 640), fade(t, S[1] + 2.2, 1.2), anchor="c", spacing=4)
    # central star that brightens behind the title
    b = 0.4 + 0.6 * ta
    F.gdot(W / 2, 400, 520 * b, scale(GOLD, 0.025 * b)); F.gdot(W / 2, 400, 330 * b, scale(GOLD, 0.04 * b)); F.gdot(W / 2, 400, 170 * b, scale(GOLD, 0.06 * b))
    return out(F)

# ------------------------------------------------------------------ 2 rig veda
RV1 = ["अग्निम्", "ईळे", "पुरोहितम्", "यज्ञस्य", "देवम्", "ऋत्विजम्", "होतारम्", "रत्नधातमम्"]
def s_rigveda(t, S, E, dur):
    F = base(t, "gold", 0.8, zoff=t * 0.03)
    cx, cy = W / 2, 430
    # sound rings (oral tradition)
    for k in range(6):
        ph = ((t * 0.45) + k / 6) % 1
        r = 140 + ph * 620
        al = (1 - ph) ** 1.6 * fade(t, 0.3, 1.5)
        if al > 0.02:
            ring_line(F, cx, cy, r, scale(GOLD, 0.45 * al), 2, glow=scale(SAFFRON, 0.6 * al))
    F.gdot(cx, cy, 420, scale(SAFFRON, 0.08 * fade(t, 0.2, 2)))
    put(F, "ऋग्वेद", font("deva", 150, 700), GOLD, (cx, cy - 135), fade(t, 0.4, 1.4), anchor="c", glow=12)
    # orbiting words from RV 1.1.1
    for i, w in enumerate(RV1):
        ang = t * 0.12 + i * 2 * math.pi / len(RV1)
        x = cx + math.cos(ang) * 420; y = cy + math.sin(ang) * 230
        depth = 0.55 + 0.45 * math.sin(ang)
        put(F, w, font("deva", 34, 500), CREAM, (x, y - 26), fade(t, 1.0 + i * 0.25, 1.0) * depth * 0.85, anchor="c")
    # teacher -> student chain
    ca = fade(t, S[1] + 0.2, 1.0)
    if ca > 0:
        n = 8; y0 = 760
        F.d.line((380, y0, 1540, y0), fill=scale(GOLD, 0.25 * ca), width=2)
        pulse = ((t - S[1]) * 0.35) % 1.15
        for i in range(n):
            x = 380 + i * (1160 / (n - 1))
            lit = clamp(1 - abs(pulse - i / (n - 1)) * 6)
            F.dot(x, y0, 9, scale(CREAM, ca * (0.45 + 0.55 * lit)))
            F.gdot(x, y0, 40 + 40 * lit, scale(GOLD, ca * (0.25 + 0.6 * lit)))
    lower_third(F, t, "THE RIG VEDA", "Composed c. 1500–1000 BCE, the oldest of the four Vedas", S[0] + 1.0, S[1] - 0.3)
    lower_third(F, t, "AN ORAL TRADITION", "10,552 verses, memorised and passed from teacher to student", S[1] + 0.6)
    return out(F)

# ------------------------------------------------------------------ 3 nasadiya
def s_nasadiya(t, S, E, dur):
    void = fade(t, S[1] - 0.3, 1.8)
    F = base(t, "violet", 0.9 - 0.7 * void, zoff=t * 0.02, star_a=1 - 0.75 * void)
    # slow dust swirl in the void
    if void > 0:
        for i in range(140):
            ang = i * 2.399 + t * 0.05 * (1 + (i % 5) * 0.2)
            r = 60 + (i * 37) % 620
            x = W / 2 + math.cos(ang) * r * 1.5; y = H / 2 + math.sin(ang) * r * 0.7
            F.gdot(x, y, 10, scale(VIOLET, 0.10 * void))
    a0 = fade(t, 0.3, 1.2, S[1] - 0.6)
    put(F, "नासदीय सूक्त", font("deva", 130, 700), GOLD, (W / 2, 300), a0, anchor="c", glow=12)
    put(F, "THE HYMN OF CREATION", font("cinzel", 50, 600), CREAM, (W / 2, 520), a0 * fade(t, 1.2, 1.0), anchor="c", spacing=8, glow=5)
    put(F, "RIG VEDA 10.129", font("inter", 26, 600), MUTED, (W / 2, 620), a0 * fade(t, 1.8, 1.0), anchor="c", spacing=4)
    fi = font("italic", 60, 500)
    v1 = ["Then was not non-existent nor existent:", "there was no realm of air, no sky beyond it."]
    for i, ln in enumerate(v1):
        put(F, ln, fi, CREAM, (W / 2, 400 + i * 84), fade(t, S[1] + 0.3 + i * 2.6, 1.4, S[2] - 0.6), anchor="c", glow=4)
    v7 = ["He, the first origin of this creation, whether he formed it all or did not form it,",
          "whose eye controls this world in highest heaven,"]
    fs = font("italic", 46, 500)
    for i, ln in enumerate(v7):
        put(F, ln, fs, CREAM, (W / 2, 330 + i * 70), fade(t, S[2] + 1.2 + i * 1.6, 1.2, S[3] - 0.5), anchor="c")
    put(F, "he verily knows it, or perhaps he knows not.", font("italic", 68, 600), GOLD, (W / 2, 500),
        fade(t, S[2] + 4.6, 1.4, S[3] - 0.5), anchor="c", glow=10)
    put(F, "RIG VEDA 10.129  ·  TRANS. R. T. H. GRIFFITH (1896)", font("inter", 22, 600), MUTED, (W / 2, 640),
        fade(t, S[1] + 0.8, 1.0, S[3] - 0.5), anchor="c", spacing=3)
    # point of light for the modern puzzle
    pa = fade(t, S[3] + 0.2, 1.6)
    if pa > 0:
        p = 0.8 + 0.2 * math.sin(t * 3)
        F.gdot(W / 2, 470, 200 * pa * p, scale(CREAM, 0.35 * pa))
        F.gdot(W / 2, 470, 60 * pa, scale(WHITE, 0.9 * pa))
        F.dot(W / 2, 470, 5 * pa, WHITE)
    lower_third(F, t, "THE MODERN PUZZLE", "What, if anything, came before the Big Bang?", S[3] + 1.0)
    return out(F)

# ------------------------------------------------------------------ 4 golden egg
def egg(F, cx, cy, rx, ry, bright, t):
    steps = 26
    for k in range(steps, 0, -1):
        f = k / steps
        col = mix((255, 245, 210), (150, 80, 10), f ** 0.8)
        col = scale(col, 0.8 + 0.25 * bright)
        ox = -rx * 0.18 * (1 - f); oy = -ry * 0.22 * (1 - f)
        F.d.ellipse((cx - rx * f + ox, cy - ry * f + oy, cx + rx * f + ox, cy + ry * f + oy), fill=col)
    F.gdot(cx, cy, rx * 2.4, scale(GOLD, 0.16 + 0.22 * bright))
    F.gdot(cx, cy, rx * 1.3, scale(SAFFRON, 0.2 + 0.3 * bright))

def s_egg(t, S, E, dur):
    F = base(t, "gold", 0.75, zoff=t * 0.02, star_a=0.8)
    cx, cy = W / 2, 430 + 10 * math.sin(t * 0.8)
    # cosmic waters with reflections
    for i in range(90):
        y = 690 + (i ** 1.35) * 0.9
        if y > H: break
        w = 120 + (i * 53) % 420
        x = (i * 211 + t * 25 * (1 + i % 3)) % (W + 400) - 200
        sh = 0.4 + 0.6 * math.sin(t * 2 + i)
        F.d.line((x, y, x + w, y), fill=scale((60, 50, 40), sh), width=2)
        if abs(x + w / 2 - W / 2) < 260:
            F.d.line((x, y, x + w, y), fill=scale(GOLD, 0.35 * sh * (1 - (y - 690) / 400)), width=2)
    bright = fade(t, S[1], (E[1] - S[1]))
    # orbiting motes (behind)
    motes = []
    for i in range(70):
        ang = t * (0.35 + (i % 7) * 0.05) + i * 0.7
        motes.append((math.cos(ang) * (240 + (i % 9) * 12), math.sin(ang) * 60 + ((i % 5) - 2) * 14, math.sin(ang)))
    for mx, my, dz in motes:
        if dz < 0:
            F.dot(cx + mx, cy + my, 2.2, scale(GOLD, 0.6)); F.gdot(cx + mx, cy + my, 10, scale(GOLD, 0.4))
    ea = fade(t, 0.2, 2.0)
    egg(F, cx, cy, 150 * (0.85 + 0.15 * ea), 200 * (0.85 + 0.15 * ea), bright, t)
    # rays as it awakens
    if bright > 0.2:
        for k in range(24):
            ang = k * 2 * math.pi / 24 + t * 0.15
            L = (180 + 260 * bright) * (0.7 + 0.3 * math.sin(t * 3 + k))
            x1 = cx + math.cos(ang) * 210; y1 = cy + math.sin(ang) * 250
            x2 = cx + math.cos(ang) * (210 + L); y2 = cy + math.sin(ang) * (250 + L)
            F.g.line((x1 / GS, y1 / GS, x2 / GS, y2 / GS), fill=scale(GOLD, 0.7 * (bright - 0.2)), width=2)
    for mx, my, dz in motes:
        if dz >= 0:
            F.dot(cx + mx, cy + my, 3, scale(CREAM, 0.9)); F.gdot(cx + mx, cy + my, 14, scale(GOLD, 0.6))
    put(F, "हिरण्यगर्भ", font("deva", 76, 700), GOLD, (W / 2, 20), fade(t, 0.6, 1.2), anchor="c", glow=8)
    lower_third(F, t, "RIG VEDA 10.121", "Hiranyagarbha: the ‘golden womb’, or cosmic egg", S[0] + 1.0, S[1] - 0.3)
    lower_third(F, t, "POETRY, NOT PHYSICS", "Everything unfolding from a single, brilliant source", S[1] + 0.6, dur - 1.6)
    img = out(F, bloom=1.0 + bright * 0.25)
    fl = clamp((t - (dur - 1.3)) / 1.1)
    if fl > 0:
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 250, 235)), ease_io(fl))
    return img

# ------------------------------------------------------------------ 5 big bang
_rng = np.random.default_rng(42)
NP = 2600
PD = _rng.normal(size=(NP, 3)); PD /= np.linalg.norm(PD, axis=1)[:, None]
PS = _rng.uniform(0.25, 1.0, NP) ** 0.6
GAL = [(-520, -170, 0.9, 0.3), (380, -230, 0.7, 1.4), (-120, 160, 0.6, 2.2), (620, 170, 0.8, 0.9),
       (-700, 230, 0.55, 2.8), (120, -330, 0.5, 4.0)]

def galaxy(F, x, y, s, rot, a, t):
    for arm in range(2):
        for k in range(60):
            u = k / 60
            ang = rot + arm * math.pi + u * 4.2 + t * 0.15
            r = 10 + u * 120 * s
            px = x + math.cos(ang) * r; py = y + math.sin(ang) * r * 0.45
            c = scale(mix(CREAM, BLUE, u), a * (1 - u * 0.6))
            F.d.point((px, py), fill=c)
            if k % 3 == 0: F.gdot(px, py, 10 * s, scale(mix(GOLD, VIOLET, u), 0.5 * a * (1 - u)))
    F.gdot(x, y, 40 * s, scale(CREAM, 0.8 * a)); F.dot(x, y, 3 * s, scale(WHITE, a))

def s_bigbang(t, S, E, dur):
    F = base(t, "blue", 0.6 * fade(t, 4, 4), zoff=t * 0.02, star_a=fade(t, 5, 4))
    cx, cy = W / 2, 440
    # expanding particles
    ex = 1 - math.exp(-t / 2.2)
    temp = clamp(t / 9)
    R = 900 * ex
    pa = 1 - fade(t, 9, 5) * 0.75
    proj = PD[:, :2] * (PS[:, None] * R) * np.array([1.2, 0.75])
    size = 1.0 + 2.5 * (1 - temp)
    cols = [mix(WHITE, GOLD, clamp(temp * 2)), mix(GOLD, SAFFRON, clamp(temp * 2 - 0.5)), mix(SAFFRON, BLUE, clamp(temp * 2 - 1))]
    col = cols[0] if temp < 0.35 else cols[1] if temp < 0.65 else cols[2]
    for i in range(0, NP, 1):
        x = cx + proj[i, 0]; y = cy + proj[i, 1]
        if -10 < x < W + 10 and -10 < y < H + 10:
            c = scale(col, pa * (0.5 + 0.5 * PS[i]))
            F.d.point((x, y), fill=c) if size < 1.6 else F.dot(x, y, size * 0.6, c)
            if i % 4 == 0: F.gdot(x, y, 6 + 10 * (1 - temp), scale(col, 0.35 * pa))
    core = 1 - fade(t, 0.5, 4)
    F.gdot(cx, cy, 500 * core + 40, scale(WHITE, core))
    # galaxies condense
    for i, (gx, gy, s, rot) in enumerate(GAL):
        ga = fade(t, 6.5 + i * 0.6, 2.5)
        if ga > 0:
            k = 0.85 + 0.15 * fade(t, 6.5, dur)
            galaxy(F, cx + gx * k, cy + gy * k, s, rot, ga, t)
    # big number
    na = fade(t, S[0] + 3.5, 1.2, S[1] - 0.4)
    put(F, "13.8", font("cinzel", 170, 700), GOLD, (W / 2, 330), na, anchor="c", glow=14)
    put(F, "BILLION YEARS AGO", font("inter", 30, 600), CREAM, (W / 2, 540), na, anchor="c", spacing=6)
    # timeline
    tl = fade(t, S[0] + 5.0, 1.2)
    if tl > 0:
        x0, x1, y = 240, 1680, 975
        F.d.line((x0, y, x1, y), fill=scale(MUTED, 0.6 * tl), width=3)
        prog = ease(clamp((t - S[0] - 5) / 4))
        F.d.line((x0, y, x0 + (x1 - x0) * prog, y), fill=scale(GOLD, tl), width=4)
        F.dot(x0, y, 9, scale(WHITE, tl)); F.gdot(x0, y, 40, scale(GOLD, 0.6 * tl))
        put(F, "BIG BANG", font("inter", 22, 700), CREAM, (x0, y + 22), tl, anchor="c", spacing=3)
        put(F, "TODAY", font("inter", 22, 700), CREAM, (x1, y + 22), tl, anchor="c", spacing=3)
        ea = fade(t, S[1] + 2.5, 1.0)
        xe = x0 + (x1 - x0) * (13.8 - 4.54) / 13.8
        if ea > 0:
            F.dot(xe, y, 8, scale(BLUE, ea)); F.gdot(xe, y, 30, scale(BLUE, 0.6 * ea))
            put(F, "EARTH FORMS", font("inter", 22, 700), BLUE, (xe, y + 22), ea, anchor="c", spacing=3)
    # Earth
    ea = fade(t, S[1] + 2.0, 1.4)
    if ea > 0:
        ex_, ey_ = 1460, 470
        F.gdot(ex_, ey_, 190, scale(BLUE, 0.45 * ea))
        for k in range(18, 0, -1):
            f = k / 18
            F.d.ellipse((ex_ - 90 * f - 20 * (1 - f), ey_ - 90 * f - 25 * (1 - f), ex_ + 90 * f - 20 * (1 - f), ey_ + 90 * f - 25 * (1 - f)),
                        fill=scale(mix((150, 210, 255), (20, 60, 150), f), ea))
        put(F, "EARTH  ·  4.54 BILLION YEARS", font("inter", 26, 700), CREAM, (ex_, ey_ + 120), ea, anchor="c", spacing=3)
    lower_third(F, t, "MODERN COSMOLOGY", "A hot, dense beginning about 13.8 billion years ago", S[0] + 1.2, S[1] - 0.3, y=860)
    img = out(F)
    fl = 1 - clamp(t / 1.4)
    if fl > 0:
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 250, 235)), ease_io(fl))
    return img

# ------------------------------------------------------------------ 6 cycles of time
YUGAS = [("SATYA", 4, GOLD), ("TRETA", 3, SAFFRON), ("DVAPARA", 2, VIOLET), ("KALI", 1, BLUE)]
def s_cycles(t, S, E, dur):
    F = base(t, "violet", 0.8, zoff=t * 0.02, star_a=0.7)
    cx, cy = W / 2, 450
    spin = 1 + 3 * fade(t, S[2] + 4, 3)
    # outer: day/night of Brahma
    a3 = fade(t, S[0] + 1.6, 1.5)
    rot3 = t * 4 * spin
    sweep = 360 * ease(clamp((t - S[0] - 1.6) / 2.5))
    if a3 > 0:
        dn = fade(t, S[2] + 0.2, 1.0)
        F.d.arc((cx - 345, cy - 345, cx + 345, cy + 345), rot3, rot3 + min(sweep, 180), fill=scale(GOLD, a3 * (0.5 + 0.5 * dn)), width=22)
        if sweep > 180:
            F.d.arc((cx - 345, cy - 345, cx + 345, cy + 345), rot3 + 180, rot3 + sweep, fill=scale((60, 60, 140), a3), width=22)
        if dn > 0:
            F.g.arc(((cx - 345) / GS, (cy - 345) / GS, (cx + 345) / GS, (cy + 345) / GS), rot3, rot3 + 180, fill=scale(GOLD, 0.7 * dn), width=4)
    # middle: 1000 cycles
    a2 = fade(t, S[0] + 1.0, 1.5)
    if a2 > 0:
        rot2 = -t * 9 * spin
        n = 180
        for k in range(int(n * ease(clamp((t - S[0] - 1.0) / 2.5)))):
            ang = math.radians(rot2 + k * 360 / n)
            r1, r2 = 262, 290 if k % 10 == 0 else 278
            F.d.line((cx + math.cos(ang) * r1, cy + math.sin(ang) * r1, cx + math.cos(ang) * r2, cy + math.sin(ang) * r2),
                     fill=scale(CREAM, a2 * (0.9 if k % 10 == 0 else 0.45)), width=2)
    # inner: yugas
    a1 = fade(t, S[0] + 0.4, 1.5)
    hl = fade(t, S[1] + 0.2, 1.0)
    rot1 = t * 14 * spin
    start = rot1
    tot = sum(y[1] for y in YUGAS)
    for name, w, col in YUGAS:
        ext = 360 * w / tot * ease(clamp((t - S[0] - 0.4) / 2.0))
        F.d.arc((cx - 215, cy - 215, cx + 215, cy + 215), start + 1.5, start + ext - 1.5, fill=scale(col, a1 * (0.55 + 0.45 * hl)), width=46)
        if hl > 0:
            F.g.arc(((cx - 215) / GS, (cy - 215) / GS, (cx + 215) / GS, (cy + 215) / GS), start, start + ext, fill=scale(col, 0.5 * hl), width=5)
        mid = math.radians(start + ext / 2)
        put(F, name, font("inter", 20, 700), WHITE, (cx + math.cos(mid) * 150, cy + math.sin(mid) * 150 - 12), a1 * hl, anchor="c", spacing=2)
        start += 360 * w / tot
    F.gdot(cx, cy, 120, scale(GOLD, 0.4 * a1)); F.dot(cx, cy, 8, scale(WHITE, a1))
    # side numbers
    l = fade(t, S[1] + 0.8, 1.0)
    put(F, "4 YUGAS", font("inter", 24, 700), GOLD, (110, 330), l, spacing=4)
    put(F, "4.32 million", font("cinzel", 58, 700), CREAM, (110, 370), l, glow=4)
    put(F, "years · one great cycle", font("serif", 38, 500), MUTED, (110, 450), l)
    r = fade(t, S[1] + 5.0, 1.0)
    put(F, "× 1,000  =  ONE KALPA", font("inter", 24, 700), GOLD, (1810, 330), r, anchor="r", spacing=4)
    put(F, "4.32 billion", font("cinzel", 58, 700), CREAM, (1810, 370), r, anchor="r", glow=6)
    put(F, "years · a day of Brahma", font("serif", 38, 500), MUTED, (1810, 450), r, anchor="r")
    n_ = fade(t, S[2] + 0.4, 1.0)
    put(F, "+ A NIGHT OF EQUAL LENGTH", font("inter", 24, 700), (150, 150, 255), (1810, 560), n_, anchor="r", spacing=4)
    put(F, "8.64 billion years", font("serif", 38, 600), CREAM, (1810, 600), n_, anchor="r")
    b = fade(t, S[2] + 4.5, 1.0)
    put(F, "LIFE OF BRAHMA", font("inter", 24, 700), GOLD, (110, 560), b, spacing=4)
    put(F, "≈ 311 trillion years", font("serif", 38, 600), CREAM, (110, 600), b)
    lower_third(F, t, "THE WHEEL OF TIME", "Puranas & Surya Siddhanta: time as a cycle, not a line", S[0] + 0.8, S[1] - 0.3, y=935)
    return out(F)

# ------------------------------------------------------------------ 7 sagan
BARS = [("Age of the Earth", 4.54, BLUE), ("Day of Brahma (one kalpa)", 4.32, GOLD),
        ("Day + night of Brahma", 8.64, SAFFRON), ("Age of the universe", 13.8, VIOLET)]
def s_sagan(t, S, E, dur):
    F = base(t, "blue", 0.75, zoff=t * 0.02, star_a=0.7)
    q = fade(t, 0.4, 1.2, S[1] - 0.4)
    put(F, "“…time scales correspond to those of", font("italic", 70, 500), CREAM, (W / 2, 330), q, anchor="c", glow=5)
    put(F, "modern scientific cosmology.”", font("italic", 70, 500), CREAM, (W / 2, 420), q, anchor="c", glow=5)
    put(F, "CARL SAGAN  ·  COSMOS (1980)", font("inter", 26, 700), GOLD, (W / 2, 560), q * fade(t, 2.0, 1), anchor="c", spacing=5)
    ba = fade(t, S[1] + 0.2, 1.0)
    if ba > 0:
        put(F, "BILLIONS OF YEARS", font("inter", 22, 700), MUTED, (180, 200), ba, spacing=4)
        x0, maxw = 640, 820
        for i, (lab, v, col) in enumerate(BARS):
            y = 270 + i * 120
            g = ease(clamp((t - S[1] - 0.6 - i * 1.2) / 1.6))
            put(F, lab, font("serif", 40, 600), CREAM, (180, y + 6), ba * fade(t, S[1] + 0.4 + i * 1.2, 0.6))
            w = maxw * v / 14 * g
            if g > 0:
                F.d.rounded_rectangle((x0, y + 8, x0 + max(w, 8), y + 54), 10, fill=scale(col, ba))
                F.g.rectangle((x0 / GS, (y + 8) / GS, (x0 + w) / GS, (y + 54) / GS), fill=scale(col, 0.45 * ba))
                put(F, f"{v:g}", font("cinzel", 40, 700), col, (x0 + w + 20, y + 4), g * ba)
    c = fade(t, S[2] + 0.2, 1.0)
    if c > 0:
        # Penrose aeons sketch at right
        bx, by = 1640, 760
        for k in range(3):
            yy = by - k * 0
            x = bx - 330 + k * 165
            F.d.polygon([(x, by), (x + 150, by - 70), (x + 150, by + 70)], outline=scale(VIOLET, c), fill=scale((40, 30, 80), c))
            F.gdot(x, by, 24, scale(VIOLET, 0.6 * c))
        put(F, "CYCLIC MODELS: SPECULATIVE", font("inter", 20, 700), VIOLET, (bx - 90, by + 100), c, anchor="c", spacing=3)
    lower_third(F, t, "A COINCIDENCE OF SCALE", "Striking, but not a measurement", S[2] + 0.6, y=900, width=900)
    return out(F)

# ------------------------------------------------------------------ 8 jyotisha
NAK = ["Ashvini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
       "Magha", "P. Phalguni", "U. Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
       "Mula", "P. Ashadha", "U. Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "P. Bhadrapada", "U. Bhadrapada", "Revati"]
_nr = np.random.default_rng(5)
NSTARS = [[(_nr.uniform(0.2, 0.8), _nr.uniform(-14, 14)) for _ in range(_nr.integers(2, 5))] for _ in range(27)]
def s_jyotisha(t, S, E, dur):
    F = base(t, "teal", 0.8, zoff=t * 0.015, star_a=0.6)
    cx, cy, R = W / 2, 455, 330
    ra = fade(t, 0.4, 1.6)
    rot = -90 + t * 1.5
    ring_line(F, cx, cy, R + 40, scale(CREAM, 0.35 * ra), 2)
    ring_line(F, cx, cy, R - 40, scale(CREAM, 0.35 * ra), 2)
    # moon position
    mt = max(0, t - S[1])
    mang = rot + mt * 40  # degrees
    mseg = int(((mang - rot) % 360) / (360 / 27))
    na = fade(t, S[2] + 0.2, 1.0)
    for k in range(27):
        a0 = rot + k * 360 / 27
        ang = math.radians(a0)
        F.d.line((cx + math.cos(ang) * (R - 40), cy + math.sin(ang) * (R - 40), cx + math.cos(ang) * (R + 40), cy + math.sin(ang) * (R + 40)),
                 fill=scale(CREAM, 0.4 * ra), width=2)
        lit = 1.0 if (k == mseg and t > S[1]) else 0.0
        mid = math.radians(a0 + 360 / 54)
        for (fr, off) in NSTARS[k]:
            aa = math.radians(a0 + fr * 360 / 27)
            rr = R + off
            x, y = cx + math.cos(aa) * rr, cy + math.sin(aa) * rr
            F.dot(x, y, 2.5 + 1.5 * lit, scale(CREAM, ra * (0.6 + 0.4 * lit)))
            F.gdot(x, y, 12 + 20 * lit, scale(TEAL if not lit else GOLD, ra * (0.35 + 0.5 * lit)))
        if lit:
            F.g.arc(((cx - R) / GS, (cy - R) / GS, (cx + R) / GS, (cy + R) / GS), a0, a0 + 360 / 27, fill=scale(GOLD, 0.8), width=10)
        if na > 0:
            rr2 = 74 + (24 if k % 2 else 0) * clamp(1 - abs(math.sin(mid)) * 0 + (1 if math.sin(mid) < -0.8 else 0)) ; lx, ly = cx + math.cos(mid) * (R + rr2 + 4), cy + math.sin(mid) * (R + rr2)
            put(F, NAK[k], font("inter", 17, 600), GOLD if lit else MUTED, (lx, ly - 11), na * fade(t, S[2] + 0.2 + k * 0.08, 0.5), anchor="c")
    # earth center
    F.gdot(cx, cy, 55, scale(BLUE, 0.35 * ra))
    for k in range(10, 0, -1):
        f = k / 10
        F.d.ellipse((cx - 34 * f, cy - 34 * f, cx + 34 * f, cy + 34 * f), fill=scale(mix((160, 210, 255), (30, 70, 160), f), ra))
    # moon & sun
    ma = fade(t, S[1] + 0.2, 1.0)
    if ma > 0:
        a = math.radians(mang)
        mx, my = cx + math.cos(a) * 200, cy + math.sin(a) * 200
        F.d.ellipse((cx - 200, cy - 200, cx + 200, cy + 200), outline=scale(MUTED, 0.25 * ma), width=1)
        F.dot(mx, my, 12, scale(CREAM, ma)); F.gdot(mx, my, 32, scale(CREAM, 0.45 * ma))
        sa = math.radians(rot + mt * 40 / 13.4 + 30)
        sx, sy = cx + math.cos(sa) * 120, cy + math.sin(sa) * 120
        F.d.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), outline=scale(SAFFRON, 0.25 * ma), width=1)
        F.dot(sx, sy, 15, scale(GOLD, ma)); F.gdot(sx, sy, 45, scale(SAFFRON, 0.6 * ma))
    put(F, "ज्योतिष", font("deva", 72, 700), GOLD, (230, 60), fade(t, 0.6, 1.2), anchor="c", glow=8)
    lower_third(F, t, "JYOTISHA · A LIMB OF THE VEDAS", "The study of the heavenly lights: one of six Vedic disciplines", S[0] + 0.8, S[1] - 0.3, y=935, width=1600)
    lower_third(F, t, "VEDANGA JYOTISHA", "A calendar balancing the Sun and the Moon", S[1] + 0.6, S[2] - 0.3, y=935, width=1600)
    lower_third(F, t, "27 NAKSHATRAS", "About one lunar mansion a day · a sidereal month of ≈ 27.3 days", S[2] + 1.0, y=935, width=1600)
    return out(F)

# ------------------------------------------------------------------ 9 aryabhata
def globe(F, cx, cy, r, t, a=1.0):
    F.gdot(cx, cy, r * 1.25, scale(BLUE, 0.22 * a))
    for k in range(22, 0, -1):
        f = k / 22
        F.d.ellipse((cx - r * f - r * 0.25 * (1 - f), cy - r * f - r * 0.25 * (1 - f), cx + r * f - r * 0.25 * (1 - f), cy + r * f - r * 0.25 * (1 - f)),
                    fill=scale(mix((140, 200, 255), (15, 45, 120), f), a))
    for k in range(12):
        ph = (t * 0.35 + k / 12 * math.pi) % math.pi
        w = r * math.cos(ph)
        if w > 0:
            F.d.arc((cx - w, cy - r, cx + w, cy + r), -90, 90, fill=scale((160, 210, 255), 0.35 * a), width=2)
        else:
            F.d.arc((cx + w, cy - r, cx - w, cy + r), 90, 270, fill=scale((160, 210, 255), 0.18 * a), width=2)
    for lat in (-0.5, 0, 0.5):
        y = cy + lat * r; w = r * math.sqrt(1 - lat ** 2)
        F.d.line((cx - w, y, cx + w, y), fill=scale((160, 210, 255), 0.25 * a), width=1)
    # night side
    F.d.chord((cx - r, cy - r, cx + r, cy + r), -70, 70, fill=None)

def s_aryabhata(t, S, E, dur):
    F = base(t, "blue", 0.75, zoff=0.0, star_a=0.9)
    ta = fade(t, 0.3, 1.2, S[1] - 0.5)
    put(F, "आर्यभटीय", font("deva", 90, 700), GOLD, (W / 2, 250), ta, anchor="c", glow=10)
    put(F, "ARYABHATA", font("cinzel", 120, 700), CREAM, (W / 2, 390), ta, anchor="c", glow=10, spacing=12)
    put(F, "THE ĀRYABHAṬĪYA  ·  c. 499 CE  ·  KUSUMAPURA (PATNA)", font("inter", 26, 700), MUTED, (W / 2, 560), ta * fade(t, 1.5, 1), anchor="c", spacing=4)
    ga = fade(t, S[1] + 0.2, 1.2, S[2] - 0.4)
    if ga > 0:
        globe(F, 620, 450, 220, t, ga)
        # rotation arrow
        F.d.arc((620 - 280, 450 - 70, 620 + 280, 450 + 70), 20, 160, fill=scale(GOLD, ga), width=4)
        ax, ay = 620 - 280 * math.cos(math.radians(20)) * -1, 450 + 70 * math.sin(math.radians(20))
        put(F, "ONE TURN: 23 h 56 m 4.1 s", font("inter", 26, 700), GOLD, (620, 720), ga, anchor="c", spacing=3)
        # boat analogy
        bx, by = 1420, 560 + 6 * math.sin(t * 2)
        shore = (t * 90) % 260
        for k in range(-1, 6):
            x = 1060 + k * 260 - shore
            if 1040 < x < 1800:
                F.d.polygon([(x, 470), (x + 30, 400), (x + 60, 470)], fill=scale((40, 90, 70), ga))
                F.d.rectangle((x + 26, 470, x + 34, 490), fill=scale((90, 60, 40), ga))
        F.d.rectangle((1040, 490, 1800, 500), fill=scale((60, 80, 60), ga))
        for i in range(10):
            yy = 600 + i * 9
            F.d.line((1040, yy, 1800, yy), fill=scale((40, 70, 120), ga * (0.6 - i * 0.05)), width=2)
        F.d.polygon([(bx - 120, by), (bx + 120, by), (bx + 85, by + 40), (bx - 85, by + 40)], fill=scale((150, 100, 60), ga))
        F.d.line((bx, by, bx, by - 130), fill=scale(CREAM, ga), width=4)
        F.d.polygon([(bx + 4, by - 125), (bx + 90, by - 20), (bx + 4, by - 20)], fill=scale(CREAM, ga * 0.9))
        put(F, "SHORE SEEMS TO DRIFT BACKWARD", font("inter", 22, 700), CREAM, (1420, 720), ga, anchor="c", spacing=3)
        x1 = 1500; F.d.line((x1, 440, x1 - 140, 440), fill=scale(GOLD, ga), width=3)
        F.d.polygon([(x1 - 150, 440), (x1 - 132, 430), (x1 - 132, 450)], fill=scale(GOLD, ga))
    ea = fade(t, S[2] + 0.2, 1.2)
    if ea > 0:
        sx, sy = 230, 450
        F.gdot(sx, sy, 200, scale(SAFFRON, 0.35 * ea)); F.gdot(sx, sy, 110, scale(GOLD, 0.6 * ea))
        F.dot(sx, sy, 75, scale((255, 225, 150), ea))
        ex, ey = 980, 450
        F.d.polygon([(ex, ey - 70), (ex, ey + 70), (1700, ey)], fill=scale((14, 14, 30), ea))
        F.d.polygon([(sx, sy - 110), (ex, ey - 70), (ex, ey + 70), (sx, sy + 110)], fill=None, outline=scale(GOLD, 0.15 * ea))
        globe(F, ex, ey, 70, t, ea)
        p = ease(clamp((t - S[2] - 1.0) / 6))
        mx = 1550 - 180 * p; my = 260 + 190 * p
        inside = clamp(1 - abs(my - ey) / 60)
        mc = mix((235, 235, 225), (170, 60, 40), inside)
        F.dot(mx, my, 34, scale(mc, ea)); F.gdot(mx, my, 70, scale(mc, 0.5 * ea))
        put(F, "THE MOON IN EARTH’S SHADOW", font("inter", 24, 700), CREAM, (1370, 620), ea * fade(t, S[2] + 4, 1), anchor="c", spacing=3)
        k = fade(t, S[2] + 5.5, 0.8)
        put(F, "Not Rahu and Ketu", font("italic", 46, 600), MUTED, (1370, 690), k, anchor="c")
        if k > 0:
            F.d.line((1210, 715, 1210 + 320 * k, 715), fill=scale(RED, k), width=4)
    lower_third(F, t, "EARTH ROTATES", "The stars only seem to move west: Earth spins on its axis", S[1] + 1.2, S[2] - 0.3, y=920, width=1600)
    lower_third(F, t, "ECLIPSES EXPLAINED", "Shadows, and a Moon lit by reflected sunlight", S[2] + 1.0, y=920, width=1600)
    return out(F)

# ------------------------------------------------------------------ 10 speed of light
def s_light(t, S, E, dur):
    F = base(t, "blue", 0.8, zoff=t * 0.03, star_a=0.8)
    va = fade(t, 0.4, 1.4, S[1] - 0.4)
    put(F, "योजनानां सहस्रे द्वे द्वे शते द्वे च योजने", font("deva", 58, 600), GOLD, (W / 2, 230), va, anchor="c", glow=8)
    put(F, "एकेन निमिषार्धेन क्रममाण नमोऽस्तु ते", font("deva", 58, 600), GOLD, (W / 2, 330), va * fade(t, 1.2, 1.2), anchor="c", glow=8)
    put(F, "“Salutations to you, who cross 2,202 yojanas in half a nimesha.”", font("italic", 50, 500), CREAM, (W / 2, 500), va * fade(t, 3.0, 1.2), anchor="c")
    put(F, "SAYANA  ·  COMMENTARY ON THE RIG VEDA  ·  14TH CENTURY", font("inter", 22, 700), MUTED, (W / 2, 590), va * fade(t, 3.6, 1), anchor="c", spacing=3)
    la = fade(t, S[1] + 0.1, 0.8)
    if la > 0:
        for k in range(3):
            ph = ((t - S[1]) * 0.7 + k / 3) % 1
            x = -300 + ph * (W + 600)
            y = 300 + k * 140
            F.d.line((x - 420, y, x, y), fill=scale(CREAM, la * 0.9), width=3)
            F.g.line(((x - 420) / GS, y / GS, x / GS, y / GS), fill=scale(GOLD, la), width=3)
            F.gdot(x, y, 50, scale(WHITE, la))
        put(F, "2,202 yojanas  ÷  ½ nimesha", font("cinzel", 56, 600), CREAM, (W / 2, 640), la * fade(t, S[1] + 0.6, 1, S[2] + 6), anchor="c", glow=4)
        put(F, "≈ the speed of light?", font("italic", 58, 600), GOLD, (W / 2, 730), la * fade(t, S[1] + 1.6, 1, S[2] + 6), anchor="c", glow=6)
    ca = fade(t, S[2] + 0.3, 1.0)
    if ca > 0:
        put(F, "1 YOJANA", font("inter", 24, 700), GOLD, (300, 200), ca, spacing=4)
        put(F, "anywhere from ~4 to 9 miles", font("serif", 44, 600), CREAM, (300, 236), ca)
        put(F, "FIRST MEASURED", font("inter", 24, 700), GOLD, (1620, 200), fade(t, S[2] + 4.5, 1), anchor="r", spacing=4)
        put(F, "Ole Rømer, 1676", font("serif", 44, 600), CREAM, (1620, 236), fade(t, S[2] + 4.5, 1), anchor="r")
    lower_third(F, t, "AN INTRIGUING COINCIDENCE", "Historians doubt it records a real measurement", S[2] + 2.0, y=930)
    return out(F)

# ------------------------------------------------------------------ 11 nataraja
TR = np.random.default_rng(9)
TRACKS = [(TR.uniform(0, 6.28), TR.choice([-1, 1]) * TR.uniform(0.18, 0.32), TR.uniform(0, 4), TR.uniform(0.7, 1.3)) for _ in range(14)]
def s_nataraja(t, S, E, dur):
    F = base(t, "red", 0.75, zoff=t * 0.02, star_a=0.6)
    cx, cy, R = W / 2, 450, 330
    ra = fade(t, 0.3, 1.8)
    rot = t * 0.25
    n = 72
    for k in range(n):
        ang = rot + k * 2 * math.pi / n
        fl = 26 + 22 * (0.5 + 0.5 * math.sin(t * 6 + k * 1.7)) + 10 * math.sin(t * 3.1 + k)
        bx, by = cx + math.cos(ang) * R, cy + math.sin(ang) * R
        tx, ty = cx + math.cos(ang) * (R + fl), cy + math.sin(ang) * (R + fl)
        px, py = -math.sin(ang) * 10, math.cos(ang) * 10
        F.d.polygon([(bx + px, by + py), (tx, ty), (bx - px, by - py)], fill=scale(mix(SAFFRON, GOLD, 0.5 + 0.5 * math.sin(k)), ra))
        F.gdot(tx, ty, 18, scale(SAFFRON, 0.7 * ra))
    ring_line(F, cx, cy, R, scale(GOLD, ra), 6, glow=scale(SAFFRON, ra))
    # particle tracks: spirals born at the centre
    for (a0, b, t0, s) in TRACKS:
        life = ((t - t0) * 0.45) % 1.6
        if life > 1: continue
        pts = []
        steps = int(60 * ease(life))
        for j in range(steps):
            th = j * 0.12
            r = 8 + 260 * s * (1 - math.exp(-th * 0.35))
            ang = a0 + b * th * 6
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        al = ra * (1 - life) ** 0.7
        if len(pts) > 1:
            F.d.line(pts, fill=scale(CREAM, al), width=2)
            F.g.line([(x / GS, y / GS) for x, y in pts], fill=scale(GOLD, 0.6 * al), width=1)
    p = 0.85 + 0.15 * math.sin(t * 4)
    F.gdot(cx, cy, 140 * p, scale(GOLD, 0.6 * ra)); F.dot(cx, cy, 7, WHITE)
    put(F, "नटराज", font("deva", 60, 700), GOLD, (W / 2, 15), fade(t, 0.6, 1.2), anchor="c", glow=8)
    ca = fade(t, S[2] + 0.3, 1.2)
    lower_third(F, t, "CERN, GENEVA  ·  18 JUNE 2004", "A statue of Shiva Nataraja, the Lord of Dance, gifted by India", S[0] + 1.0, S[1] - 0.3, y=935, width=1600)
    lower_third(F, t, "FRITJOF CAPRA  ·  THE TAO OF PHYSICS (1975)", "The cosmic dance as a metaphor for subatomic particles", S[1] + 0.6, S[2] - 0.3, y=935, width=1600)
    put(F, "THE COSMIC DANCE", font("cinzel", 64, 700), CREAM, (W / 2, 885), ca, anchor="c", glow=8, spacing=10)
    put(F, "A METAPHOR, NOT A THEORY", font("inter", 22, 700), MUTED, (W / 2, 985), ca * fade(t, S[2] + 1.2, 1), anchor="c", spacing=5)
    return out(F)

# ------------------------------------------------------------------ 12 close
def s_close(t, S, E, dur):
    F = base(t, "violet", 0.85, zoff=-t * 0.06, star_a=1.0, rot=t * 0.01)
    a = fade(t, 0.3, 1.2, S[1] - 0.4)
    put(F, "DID THE VEDAS PREDICT", font("cinzel", 72, 700), CREAM, (W / 2, 330), a, anchor="c", glow=8, spacing=6)
    put(F, "MODERN ASTROPHYSICS?", font("cinzel", 72, 700), GOLD, (W / 2, 430), a, anchor="c", glow=10, spacing=6)
    put(F, "Not in the way a scientific theory does.", font("italic", 54, 500), CREAM, (W / 2, 590), a * fade(t, S[0] + 3.0, 1), anchor="c")
    b = fade(t, S[1] + 0.2, 1.0, S[2] - 0.4)
    items = ["Bold questions", "Vast ideas of time", "Watching the sky"]
    for i, s in enumerate(items):
        x = 420 + i * 540
        ia = b * fade(t, S[1] + 0.8 + i * 1.6, 0.8)
        F.gdot(x, 400, 120, scale(GOLD, 0.35 * ia))
        put(F, s, font("serif", 54, 600), CREAM, (x, 380), ia, anchor="c", glow=4)
    ma = b * fade(t, S[1] + 6.0, 1.0)
    put(F, "↓", font("inter", 50, 600), GOLD, (W / 2, 470), ma, anchor="c")
    put(F, "MATHEMATICAL ASTRONOMY", font("cinzel", 56, 700), GOLD, (W / 2, 560), ma, anchor="c", glow=10, spacing=6)
    c = fade(t, S[2] + 1.0, 1.6)
    put(F, "“…he verily knows it,", font("italic", 82, 600), CREAM, (W / 2, 360), c, anchor="c", glow=6)
    put(F, "or perhaps he knows not.”", font("italic", 82, 600), GOLD, (W / 2, 470), c * fade(t, S[2] + 2.2, 1.6), anchor="c", glow=12)
    put(F, "RIG VEDA 10.129", font("inter", 24, 700), MUTED, (W / 2, 620), c * fade(t, S[2] + 3.2, 1.2), anchor="c", spacing=5)
    return out(F)

def s_end(t, S, E, dur):
    F = base(t, "violet", 0.5, zoff=t * 0.03, star_a=0.6)
    a = fade(t, 0.3, 1.0)
    put(F, "Dates for ancient texts are approximate and debated.", font("serif", 44, 600), CREAM, (W / 2, 330), a, anchor="c")
    lines = ["Rig Veda trans. R. T. H. Griffith (1896)  ·  Vedanga Jyotisha & Aryabhata: Britannica, Wikipedia",
             "S. Kak, ‘The Speed of Light and Purāṇic Cosmology’ (arXiv)  ·  CERN Bulletin (2004)",
             "Carl Sagan, Cosmos (1980)  ·  Age of universe: Planck  ·  Narration: synthetic voice"]
    for i, ln in enumerate(lines):
        put(F, ln, font("inter", 26, 500), MUTED, (W / 2, 450 + i * 52), fade(t, 0.8 + i * 0.3, 1.0), anchor="c")
    return out(F)

SCENE_FN = {"open": s_open, "rigveda": s_rigveda, "nasadiya": s_nasadiya, "egg": s_egg, "bigbang": s_bigbang,
            "cycles": s_cycles, "sagan": s_sagan, "jyotisha": s_jyotisha, "aryabhata": s_aryabhata,
            "light": s_light, "nataraja": s_nataraja, "close": s_close, "end": s_end}
