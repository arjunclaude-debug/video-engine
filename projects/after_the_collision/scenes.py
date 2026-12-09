"""Scenes for 'After the Collision'. Each scene: fn(t, S, E, dur) -> PIL RGB image."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from vengine.lib import *
from vengine import lib
from vengine import core as EN
from vengine import globeviz as GV
from vengine.globe import ll2v
from vengine.tracks import TRACKS

SCENE_FN = {}
def scene(name):
    def d(fn): SCENE_FN[name] = fn; return fn
    return d

def seg_p(t, S, E, i, a=0.0, b=1.0):
    return clamp((t - S[i]) / max(0.01, (E[i] - S[i])) * 1.0)

STARS = EN.Stars(700, seed=4)

# ------------------------------------------------------------------ globe helpers
def gcam(lat, lon, R=440, cx=1250, cy=545): return GV.Camera(lat, lon, R, cx, cy)

def globe_bg(t):
    F = Frame(Image.new("RGB", (W, H), (4, 6, 12)))
    STARS.draw(F, t, zoff=t * 0.02, a=0.8)
    return F

# ------------------------------------------------------------------ 1 recap
@scene("recap")
def s_recap(t, S, E, dur):
    F = globe_bg(t)
    tc = S[1] + 1.5
    age = GV.age_path(t, [(0, 75), (tc, 50), (dur, 47)])
    c = GV.cam_path(t, [(0, gcam(-5, 68)), (tc, gcam(18, 78, 470)), (dur, gcam(26, 82, 640, cy=600))])
    pulse = ease((t - tc) / 0.4) * (1 - ease((t - tc - 0.4) / 1.6))
    GV.draw_globe(F.img, c, age, {})
    F.d = ImageDraw.Draw(F.img)
    if pulse > 0:
        P, z = c.project((TRACKS["india"].matrix(age) @ ll2v(31, 79))[None, :], clamp=False)
        if z[0] > 0:
            x, y = P[0]
            for k in range(3):
                r = 30 + k * 38 + pulse * 60
                F.d.ellipse((x - r, y - r, x + r, y + r), outline=mix(INK, (255, 220, 130), pulse), width=5)
            glow_disc(F, x, y, 160, (255, 220, 150), 0.6 * pulse)
    for name, ll, txt, col in (("india", (20, 77), ("INDIA", "भारत"), AMBER), ("eurasia", (42, 88), ("ASIA", "एशिया"), (210, 218, 230))):
        P, z = c.project(GV.block_pt(age, name, ll)[None, :], clamp=False)
        if z[0] > 0.2: tag(F, t, txt, tuple(P[0]), 1.0, col=col, size=24)
    left_shade(F, 820, 0.9)
    kicker_title(F, t, ("PREVIOUSLY", "पिछली बार"), ("India's great journey", "भारत की महायात्रा"),
                 ("From Gondwana to a head-on collision with Asia.", "गोंडवाना से निकलकर एशिया से सीधी टक्कर तक।"), t0=0.4)
    tag(F, t, ("Collision · ~50 million years ago", "टक्कर · लगभग 5 करोड़ साल पहले"), (110, 520), tc, col=GOLD, anchor="l", size=28)
    put(F, ("But this was only the beginning…", "लेकिन यह तो बस शुरुआत थी…"), 34, CREAM, (110, 610), fade(t, S[1] + 0.3), w=500)
    age_badge(F, t, age)
    return F.finish(0.8)

# ------------------------------------------------------------------ 2 title
def mountains_bg(t, F, rise=1.0, warm=1.0, drift=1.0):
    F.img.paste(sky((14, 22, 52), mix((60, 60, 110), (250, 150, 90), warm), (240, 170, 120), 0.62))
    sun(F, 1450, 520, 50, warm)
    draw_ridge(F, 11, 640, 340, (96, 96, 140), rise, shift=-t * 4 * drift, rough=0.55, snow=(225, 228, 245), snow_a=0.9)
    mist(F, 650, (190, 160, 170), 0.45, t, 10, seed=2)
    draw_ridge(F, 12, 760, 300, (62, 62, 98), rise, shift=-t * 9 * drift, rough=0.5, snow=(190, 196, 225), snow_a=0.7)
    mist(F, 780, (120, 110, 140), 0.5, t, 18, seed=3)
    draw_ridge(F, 13, 900, 260, (34, 34, 60), rise, shift=-t * 16 * drift, rough=0.45)
    draw_ridge(F, 14, 1040, 160, (16, 16, 30), 1.0, shift=-t * 28 * drift, rough=0.4)

@scene("title")
def s_title(t, S, E, dur):
    F = Frame()
    mountains_bg(t, F, rise=0.75 + 0.25 * ease_io(t / dur))
    a = fade(t, 0.6, 1.2)
    put(F, ("PART TWO", "भाग दो"), 28, GOLD, (W / 2, 330), a, "c", 700, track=8)
    put(F, ("After the Collision", "टक्कर के बाद"), 120 if LANG == "en" else 112, WHITE, (W / 2, 380), fade(t, 1.0, 1.4), "c", 700, True, glow=3)
    put(F, ("How rising mountains reshaped India's climate, land and life", "कैसे उठते पहाड़ों ने भारत की जलवायु, ज़मीन और जीवन को बदला"),
        36, CREAM, (W / 2, 560), fade(t, 2.0, 1.2), "c", 500)
    return F.finish(1.0)

# ------------------------------------------------------------------ 3 ark (Cretaceous)
EGGS = [(-60, 6), (-20, 10), (22, 4), (60, 9), (-40, -14), (0, -10), (40, -16)]
@scene("ark")
def s_ark(t, S, E, dur):
    F = Frame()
    doom = ease((t - S[2]) / 6)
    F.img.paste(Image.blend(sky((40, 32, 70), (232, 128, 76), (70, 44, 46), 0.6), sky((26, 8, 10), (150, 40, 20), (40, 14, 12), 0.6), doom))
    sun(F, 760, 660, 46, 1 - doom)
    # volcano glow on horizon
    if doom > 0:
        for k in range(6):
            x = 1180 + k * 120 + math.sin(k * 3.1) * 40
            fl = 0.7 + 0.3 * math.sin(t * 6 + k)
            glow_disc(F, x, 640, 260, (255, 80, 30), 0.75 * doom * fl, 1.3)
            glow_disc(F, x, 590 - 30 * fl, 70, (255, 200, 120), 0.8 * doom, 1.2)
    draw_ridge(F, 21, 700, 140, mix((92, 70, 96), (60, 20, 22), doom), 1.0, -t * 3)
    mist(F, 710, mix((210, 140, 120), (120, 40, 30), doom), 0.5, t, 8, seed=5)
    # midground plants + titanosaurs
    L = AA(F, mix((52, 38, 54), (34, 12, 14), doom))
    for i, x in enumerate(range(-100, 2100, 230)):
        xx = x - (t * 6) % 230
        (araucaria if i % 2 else cycad)(L, xx, 790, 260 if i % 2 else 150, math.sin(t + i))
    L.done()
    L = AA(F, mix((40, 28, 40), (24, 8, 10), doom))
    p1 = clamp((t - S[1] + 2) / (dur - S[1] + 2))
    for k, (x0, s) in enumerate(((-200, 330), (-560, 280), (-860, 240))):
        x = x0 + (t - 0.5) * 34 + k * 30
        titanosaur(L, x + 300, 830 - k * 10, s, t * 2.4 + k)
    L.done()
    # Rajasaurus enters from right, faces left
    tr = S[1] + 3.0
    if t > tr - 1:
        L = AA(F, (22, 14, 18) if doom < 0.5 else (16, 4, 6))
        rx = 1960 - ease((t - tr + 1) / 7) * 420
        L.mx = rx
        rajasaurus(L, rx, 1000, 360, (t - tr) * 3.2)
        L.done()
    # foreground nest
    G = AA(F, mix((30, 22, 24), (18, 6, 6), doom)); G.poly([(0, 900)] + [(x, 900 + 18 * math.sin(x * 0.006)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)]); G.done()
    N = AA(F, (48, 36, 34)); N.ell(560, 952, 150, 28); N.done()
    egg = AA(F, mix((222, 206, 178), (150, 90, 70), doom * 0.6))
    for dx, dy in EGGS: egg.ell(560 + dx * 1.5, 945 + dy, 20, 17)
    egg.done()
    L = AA(F, mix((20, 14, 16), (12, 4, 4), doom))
    for x, s in ((80, 200), (260, 120), (1050, 140), (1250, 210)):
        fern(L, x, 905, s, math.sin(t * 0.8 + x))
    L.done()
    # ash and asteroid
    ta = S[2] + (E[2] - S[2]) * 0.38
    if t > ta - 1.2:
        p = clamp((t - ta + 1.2) / 1.2)
        x0, y0 = 300 + p * 900, 40 + p * 520
        for k in range(14):
            q = k / 14
            F.gdot(x0 - q * 260, y0 - q * 150, 26 * (1 - q), scale((255, 220, 160), 1 - q))
        F.d.line((x0 - 300, y0 - 175, x0, y0), fill=(255, 230, 190), width=4)
        fl = clamp(1 - (t - ta) / 1.5) if t > ta else 0
        if fl > 0: F.img = Image.blend(F.img, Image.new("RGB", (W, H), (255, 235, 200)), fl * 0.7); F.d = ImageDraw.Draw(F.img)
    if doom > 0:
        mist(F, 260, (30, 20, 20), 0.8 * doom, t, 30, seed=6, h=520)
        for k in range(160):
            r = (k * 7919) % 1000 / 1000
            x = (r * 2400 + t * 40) % 2000 - 40; y = ((k * 131) % 997 / 997 * 1300 + t * 70) % 1100
            F.d.point((x, y), fill=(120, 100, 90))
    left_shade(F, 760, 0.65)
    kicker_title(F, t, ("~70–66 MILLION YEARS AGO", "लगभग 7 – 6.6 करोड़ साल पहले"), ("A dinosaur nursery on the Narmada", "नर्मदा किनारे डायनासोर की नर्सरी"),
                 t0=0.4, t1=S[2] - 0.5, width=700)
    tag(F, t, ("Titanosaur nests", "टाइटनोसॉर के घोंसले"), (560, 870), S[1] + 0.4, S[2], col=CREAM, sub=("Jabalpur to Balasinor · ~1,000 km", "जबलपुर से बालासिनोर तक · ~1,000 किमी"))
    tag(F, t, ("Rajasaurus narmadensis", "राजासॉरस नर्मदेंसिस"), (1600, 560), S[1] + 5.0, S[2], col=AMBER, sub=("horned predator", "सींग वाला शिकारी"))
    kicker_title(F, t, ("66 MILLION YEARS AGO", "6.6 करोड़ साल पहले"), ("The age of dinosaurs ends", "डायनासोर युग का अंत"),
                 ("Deccan eruptions and an asteroid impact", "दक्कन के ज्वालामुखी और क्षुद्रग्रह की टक्कर"), t0=S[2] + 0.3, col=RED, width=700)
    return F.finish(1.0)

# ------------------------------------------------------------------ 4 rainforest
_amb = {}
def amber_disc(r):
    if r in _amb: return _amb[r]
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    d = np.sqrt(xx ** 2 + yy ** 2) / r
    hl = np.sqrt((xx + r * 0.35) ** 2 + (yy + r * 0.4) ** 2) / r
    col = np.stack([255 - 20 * d, 185 - 70 * d, 60 - 30 * d], -1) * (0.75 + 0.35 * np.exp(-hl ** 2 * 6))[..., None]
    a = np.clip((1 - d) * 40, 0, 1) * 255
    im = Image.fromarray(np.dstack([np.clip(col, 0, 255), a]).astype(np.uint8), "RGBA")
    _amb[r] = im
    return im

def forest(t, F, dry=0.0, fg=True, cam_x=0.0):
    F.img.paste(sky((22, 52, 50), (150, 190, 140), (60, 90, 60), 0.55))
    glow_disc(F, 1350, 40, 700, (235, 245, 200), 0.35, 1.5)
    L = AA(F, (70, 110, 90))
    for i, x in enumerate(range(-200, 2300, 170)):
        dipterocarp(L, x - cam_x * 0.2, 760, 560 + 60 * math.sin(i * 1.7), seed=i, sway=math.sin(t * 0.4 + i) * 2)
    L.done()
    mist(F, 620, (170, 210, 180), 0.55, t, 6, seed=8, h=400)
    rays(F, 1350, -80, 0.9, t)
    L = AA(F, (34, 66, 48))
    for i, x in enumerate(range(-150, 2300, 260)):
        dipterocarp(L, x + 60 - cam_x * 0.5, 900, 760 + 80 * math.sin(i * 2.3), seed=40 + i, sway=math.sin(t * 0.5 + i) * 2)
    L.done()
    mist(F, 860, (110, 160, 120), 0.45, t, 12, seed=9)
    if fg:
        L = AA(F, (12, 26, 18))
        L.poly([(0, 960)] + [(x, 955 + 14 * math.sin(x * 0.01)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)])
        for i, x in enumerate((60, 330, 1580, 1830)):
            (palm if i % 2 else fern)(L, x - cam_x, 970, 260 if i % 2 else 220, math.sin(t * 0.9 + i))
        broadleaf(L, 1720 - cam_x, 980, 520, seed=3, sway=math.sin(t * 0.6))
        L.done()

@scene("rainforest")
def s_rainforest(t, S, E, dur):
    def forest_amber(t):
        F = Frame(); forest(t, F, cam_x=t * 8)
        ta = S[0] + 4.5
        a = fade(t, ta, 1.0)
        if a > 0:
            r = int(170 + 20 * ease((t - ta) / 6))
            cx, cy = 1360, 470
            glow_disc(F, cx, cy, int(r * 1.9), (255, 160, 50), 0.45 * a, 1.6)
            disc = amber_disc(r)
            if a < 1:
                disc = disc.copy(); disc.putalpha(disc.getchannel("A").point(lambda v: int(v * a)))
            F.img.paste(disc, (cx - r, cy - r), disc)
            L = AA(F, (70, 34, 8), a * 0.9); insect(L, cx + 10, cy + 10, r * 0.55, rot=0.4 + math.sin(t * 0.3) * 0.05); L.done()
            tag(F, t, ("Cambay amber · Gujarat · ~54 Ma", "कैम्बे अंबर · गुजरात · ~5.4 करोड़ साल"), (cx, cy + r + 60), ta + 0.6, col=GOLD,
                sub=("Oldest evidence of tropical rainforest in Asia", "एशिया में उष्णकटिबंधीय वर्षावन का सबसे पुराना सबूत"))
        left_shade(F, 760, 0.75)
        kicker_title(F, t, ("~54 MILLION YEARS AGO", "लगभग 5.4 करोड़ साल पहले"), ("An island of rainforest", "वर्षावनों का एक द्वीप"),
                     ("India near the equator, still alone at sea", "भूमध्य रेखा के पास, समुद्र में अकेला भारत"), t0=0.3, width=680)
        age_badge(F, t, 54)
        return F
    def globe_out(t):
        F = globe_bg(t)
        tt = t - S[1]
        age = 46 - 2 * clamp(tt / 10)
        c = gcam(10, 88, 520, cx=1240, cy=560)
        GV.draw_globe(F.img, c, age, {"tint": {"india": (70, 150, 80)}})
        F.d = ImageDraw.Draw(F.img)
        p0 = c.project(GV.block_pt(age, "india", (21, 80))[None, :], clamp=False)[0][0]
        for k, dest in enumerate(((5, 104), (14, 101), (-2, 112))):
            p1 = c.project(GV.block_pt(age, "eurasia", dest)[None, :], clamp=False)[0][0]
            g = ease((tt - 1.2 - k * 0.7) / 2.2)
            if g <= 0: continue
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 90)
            pts = bez(tuple(p0), mid, tuple(p1), 30)[: max(2, int(30 * g))]
            L = AA(F, GREEN); L.line(pts, 5); L.done()
            hx, hy = pts[-1]; F.gdot(hx, hy, 24, (40, 110, 50)); F.dot(hx, hy, 8, (200, 255, 200))
        tag(F, t, ("INDIA", "भारत"), (p0[0], p0[1] + 46), S[1] + 0.3, col=GREEN, size=24)
        left_shade(F, 800, 0.9)
        kicker_title(F, t, ("OUT OF INDIA", "भारत से बाहर"), ("Trees that hitched a ride", "पेड़ जो भारत पर सवार होकर आए"),
                     ("Dipterocarps: from Gondwana, via India, into Southeast Asia", "डिप्टेरोकार्प: गोंडवाना से, भारत होते हुए, दक्षिण-पूर्व एशिया तक"), t0=S[1] + 0.2, width=700)
        age_badge(F, t, age)
        return F
    def floor(t):
        F = Frame(); forest(t, F, cam_x=t * 8)
        tt = t - S[2]
        L = AA(F, (16, 22, 14))
        x = 200 + tt * 52
        cambaytherium(L, x, 965, 280, tt * 4.2)
        L.done()
        tag(F, t, ("Cambaytherium", "कैम्बेथेरियम"), (x, 650), S[2] + 0.8, col=GOLD, sub=("Vastan mine, Gujarat · ~54.5 Ma", "वस्तान खदान, गुजरात · ~5.45 करोड़ साल"))
        # family tree
        ox, oy = 1300, 300
        a = fade(t, S[2] + 4.0, 1.0)
        if a > 0:
            bx = AA(F, (8, 14, 10), 0.75 * a); bx.poly([(1080, 120), (1860, 120), (1860, 700), (1080, 700)]); bx.done()
            put(F, ("Relatives today", "आज के रिश्तेदार"), 26, MUTED, (1470, 150), a, "c", 600)
            src = (1170, 410)
            ic = AA(F, CREAM, a); cambaytherium(ic, 1170, 470, 130, 0); ic.done()
            for k, (fn, nm) in enumerate(((horse, ("Horses", "घोड़े")), (rhino, ("Rhinos", "गैंडे")), (tapir, ("Tapirs", "टैपिर")))):
                g = fade(t, S[2] + 5.0 + k * 0.8, 0.8)
                if g <= 0: continue
                y = 250 + k * 170
                L = AA(F, GOLD, g); L.line(bez((1260, 400), (1380, y + 20), (1520, y + 20), 14)[: max(2, int(14 * g))], 3); L.done()
                ic = AA(F, WHITE, g); fn(ic, 1640, y + 60, 130, 0); ic.done()
                put(F, nm, 26, WHITE, (1780, y + 10), g, "l", 600)
        left_shade(F, 700, 0.75)
        kicker_title(F, t, ("VASTAN, GUJARAT", "वस्तान, गुजरात"), ("Born in India?", "क्या भारत में जन्मे?"),
                     ("Ancestors of horses, rhinos and tapirs may have originated here", "घोड़ों, गैंडों और टैपिर के पूर्वज शायद यहीं पैदा हुए"), t0=S[2] + 0.2, width=620)
        return F
    tb1, tb2 = S[1] - 0.25, S[2] - 0.25
    if t < tb1 - 0.4: F = forest_amber(t)
    elif t < tb1 + 0.4:
        f = ease_io((t - tb1 + 0.4) / 0.8); F = forest_amber(t); G = globe_out(t)
        F.img = Image.blend(F.finish(1.0), G.finish(0.8), f); return F.img
    elif t < tb2 - 0.4: F = globe_out(t); return F.finish(0.8)
    elif t < tb2 + 0.4:
        f = ease_io((t - tb2 + 0.4) / 0.8); G = globe_out(t); F = floor(t)
        return Image.blend(G.finish(0.8), F.finish(1.0), f)
    else: F = floor(t)
    return F.finish(1.0)

# ------------------------------------------------------------------ 5 whales
WL = 820    # waterline
def shore(t, F):
    F.img.paste(sky((40, 80, 130), (250, 205, 150), (120, 150, 160), 0.6))
    sun(F, 1500, 600, 50)
    draw_ridge(F, 31, 700, 90, (110, 120, 140), 1.0, -t * 2)
    # sea (right) and land (left)
    sea = AA(F, (40, 110, 140)); sea.poly([(600, WL - 6), (1920, WL - 6), (1920, 1080), (600, 1080)]); sea.done()
    deep = AA(F, (16, 60, 96), 0.9); deep.poly([(1150, WL + 30), (1920, WL + 10), (1920, 1080), (1000, 1080)]); deep.done()
    land = AA(F, (70, 90, 52))
    land.poly([(0, 700)] + [(x, 712 + 8 * math.sin(x * 0.01)) for x in range(0, 760, 40)] + [(760, 760), (980, WL + 4), (1100, 1080), (0, 1080)])
    land.done()
    beach = AA(F, (196, 176, 130)); beach.poly([(700, 770), (980, WL + 4), (1100, 1080), (880, 1080), (760, 900)]); beach.done()
    st = AA(F, (52, 112, 140)); st.poly(taper(bez((120, 750), (330, 800), (520, 820), 14) + bez((540, 822), (700, 830), (790, 880), 10), 16, 60)); st.done()
    L = AA(F, (40, 60, 34))
    for i, x in enumerate((30, 180, 300, 520)):
        broadleaf(L, x, 760, 330 + i * 30, seed=60 + i, sway=math.sin(t * 0.5 + i))
    L.done()
    # wave lines
    wv = AA(F, (190, 230, 240), 0.55)
    for k in range(9):
        y = WL + 14 + k * 26 + (k * k) * 1.5
        ph = t * (0.8 + k * 0.1) + k
        pts = [(x, y + 3 * math.sin(x * 0.02 + ph)) for x in range(int(980 + k * 12), 1921, 30)]
        for j in range(0, len(pts) - 3, 6): wv.line(pts[j:j + 3], 2)
    wv.done()

@scene("whales")
def s_whales(t, S, E, dur):
    F = Frame(); shore(t, F)
    # Indohyus at the stream, then a dive
    t1 = S[1]
    tj = S[1] + (E[1] - S[1]) * 0.62
    if t > S[0] + 1:
        L = AA(F, (26, 30, 20))
        if t < tj:
            x = 360 + clamp((t - S[0] - 1) / (tj - S[0] - 1)) * 300
            indohyus(L, x, 838, 170, t * 3.0); L.done()
        else:
            p = clamp((t - tj) / 1.1)
            x = 660 + p * 200; y = 838 - math.sin(p * math.pi) * 70 + p * 40
            if p < 1:
                L.mx = None
                indohyus(L, x, y, 170 * (1 - 0.2 * p), 0.0, crouch=0.5); L.done()
            rp = clamp((t - tj - 0.9) / 2.5)
            if 0 < rp < 1:
                R = AA(F, (220, 240, 250), 1 - rp)
                for k in range(3):
                    rr = 20 + rp * 120 + k * 22
                    R.d.ellipse((2 * (870 - rr), 2 * (878 - rr * 0.22), 2 * (870 + rr), 2 * (878 + rr * 0.22)), outline=255, width=4)
                R.done()
    # Pakicetus, Ambulocetus, whale
    if t > S[2]:
        tt = t - S[2]
        L = AA(F, (30, 32, 26)); pakicetus(L, 300 + tt * 46, 985, 230, tt * 3.6); L.done()
        A = AA(F, (26, 44, 40)); ambulocetus(A, 1220 + math.sin(tt * 0.6) * 20, WL + 22, 300, tt * 1.4); A.done()
        wa = fade(t, S[2] + 4.5, 1.5)
        Wh = AA(F, (12, 36, 60), wa); whale(Wh, 1650 - tt * 10, 990, 360, tt * 1.5); Wh.done()
        ov = AA(F, (40, 110, 140), 0.55); ov.poly([(990, WL + 12), (1920, WL + 12), (1920, 1080), (1100, 1080)]); ov.done()
    left_shade(F, 720, 0.6)
    kicker_title(F, t, ("~50–47 MILLION YEARS AGO", "लगभग 5 – 4.7 करोड़ साल पहले"), ("Where whales began", "जहाँ व्हेल का जन्म हुआ"),
                 ("On the shores of the vanishing Tethys Sea", "मिटते हुए टेथिस सागर के तटों पर"), t0=0.3, width=640)
    tag(F, t, ("Indohyus", "इंडोहायस"), (520, 640), S[1] + 0.6, S[2], col=GOLD, sub=("Kalakot, Jammu & Kashmir", "कालाकोट, जम्मू-कश्मीर"))
    tag(F, t, ("Pakicetus", "पाकिसीटस"), (420, 690), S[2] + 1.0, col=CREAM, sub=("wolf-sized, on land", "भेड़िए जितना, ज़मीन पर"))
    tag(F, t, ("Ambulocetus", "एम्बुलोसीटस"), (1230, 690), S[2] + 2.6, col=TEAL, sub=("the 'walking whale'", "'चलने वाली व्हेल'"))
    tag(F, t, ("…to today's whales", "…आज की व्हेल तक"), (1650, 880), S[2] + 5.5, col=BLUE)
    return F.finish(1.0)

# ------------------------------------------------------------------ map scenes
_rel = {}
def relief_q(rise=1.0, **kw):
    key = (round(rise * 24) / 24, tuple(sorted(kw.items())))
    if key not in _rel: _rel[key] = lib.relief(key[0], **kw)
    return _rel[key]
def relief_s(rise):
    """smoothly interpolated relief between cached levels"""
    q = clamp(rise) * 24; a = math.floor(q); f = q - a
    im0 = relief_q(a / 24)
    if f < 0.01: return im0.copy()
    return Image.blend(im0, relief_q(min(24, a + 1) / 24), f)

def chart_rise(F, t, p, a):
    if a <= 0: return
    x0, y0, x1, y1 = 120, 860, 700, 560
    bx = AA(F, INK, 0.6 * a); bx.poly([(x0 - 40, y1 - 90), (x1 + 50, y1 - 90), (x1 + 50, y0 + 80), (x0 - 40, y0 + 80)]); bx.done()
    put(F, ("Height of the Tibetan Plateau (rough estimate)", "तिब्बती पठार की ऊँचाई (अनुमानित)"), 22, MUTED, (x0 - 10, y1 - 70), a, w=600)
    F.d.line((x0, y0, x1, y0), fill=mix(INK, MUTED, a), width=2)
    F.d.line((x0, y0, x0, y1), fill=mix(INK, MUTED, a), width=2)
    for km in (2, 4):
        y = y0 - (y0 - y1) * km / 5
        F.d.line((x0, y, x1, y), fill=mix(INK, (50, 60, 80), a), width=1)
        put(F, f"{km} km" if LANG == "en" else f"{km} किमी", 18, MUTED, (x0 - 12, y - 14), a, "r", 500)
    for ma in (50, 40, 30, 20):
        x = x0 + (x1 - x0) * (50 - ma) / 30
        put(F, f"{ma} Ma" if LANG == "en" else f"{ma / 10:g} करोड़", 18, MUTED, (x, y0 + 12), a, "c", 500)
    pts = [(50, 0.6), (45, 1.4), (40, 2.2), (35, 3.0), (30, 3.6), (25, 4.1), (20, 4.5)]
    P = [(x0 + (x1 - x0) * (50 - m) / 30, y0 - (y0 - y1) * h / 5) for m, h in pts]
    sm = []
    for i in range(len(P) - 1):
        for k in range(8): sm.append((P[i][0] + (P[i + 1][0] - P[i][0]) * k / 8, P[i][1] + (P[i + 1][1] - P[i][1]) * k / 8))
    sm.append(P[-1])
    n = max(2, int(len(sm) * p))
    L = AA(F, GOLD, a); L.line(sm[:n], 4); L.done()
    F.gdot(*sm[n - 1], 24, (200, 140, 60))

@scene("rise")
def s_rise(t, S, E, dur):
    p = ease_io(clamp((t - 1.0) / (dur - 2.5)))
    F = Frame(relief_s(0.08 + 0.92 * p))
    coast(F)
    age = 50 - 30 * p
    if p > 0.45: tag(F, t, ("TIBETAN PLATEAU", "तिब्बती पठार"), mxy(88, 33.5), S[0] + (E[0] - S[0]) * 0.6, col=WHITE, size=24)
    tag(F, t, ("HIMALAYA", "हिमालय"), mxy(83.5, 27.2), S[1] + 0.4, col=CREAM, size=24)
    left_shade(F, 1020, 0.9)
    kicker_title(F, t, ("50–20 MILLION YEARS AGO", "5 – 2 करोड़ साल पहले"), ("The roof of the world rises", "दुनिया की छत उठती है"),
                 ("India keeps pushing; the crust thickens and climbs", "भारत धकेलता रहा, ज़मीन मोटी होकर ऊपर उठती गई"), t0=0.3, width=600)
    chart_rise(F, t, p, fade(t, 2.0))
    tag(F, t, ("> 3.5 km by ~30 Ma (parts of Tibet)", "~3 करोड़ साल पहले तक 3.5 किमी से ऊँचा"), (410, 980), S[0] + (E[0] - S[0]) * 0.55, S[1], col=GOLD, size=24)
    tag(F, t, ("A major range by ~20 Ma", "~2 करोड़ साल पहले तक विशाल पर्वतमाला"), (410, 980), S[1] + 0.5, col=GOLD, size=24)
    age_badge(F, t, age, (1880, 1030))
    return F.finish(0.6)

# monsoon wind field
def wind(lon, lat):
    def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
    u0, v0 = 0.85, 0.5                                     # south-westerly
    q = max(0.0, lat - 15)
    u1, v1 = -0.05 - 0.06 * q, 1.0 - 0.045 * q             # Bay of Bengal branch curls north-west
    w = sm((lon - 80) / 9) * sm((lat - 11) / 8)
    u, v = u0 * (1 - w) + u1 * w, v0 * (1 - w) + v1 * w
    if lat > 25.5: v *= max(0.15, 1 - (lat - 25.5) / 2.5)
    return u, v
_paths = {}
def wind_paths(n=520, L=300, seed=2):
    if "w" in _paths: return _paths["w"]
    r = np.random.default_rng(seed)
    out = np.zeros((n, L, 2), np.float32); age = np.zeros((n, L), np.float32)
    for i in range(n):
        lon, lat = r.uniform(50, 96), r.uniform(-4, 12)
        for k in range(L):
            out[i, k] = (lon, lat)
            u, v = wind(lon, lat)
            if lat > 29.5 or (lat > 27.2 and 75 < lon < 96): u, v = u * 0.1, v * 0.05
            lon += u * 0.11; lat += v * 0.11
    _paths["w"] = out
    return out

def wind_draw(F, t, a, col=(210, 235, 255)):
    if a <= 0: return
    P = wind_paths(); n, L, _ = P.shape
    off = (np.arange(n) * 37) % L
    k = ((t * 30).astype(int) if isinstance(t, np.ndarray) else int(t * 30))
    A = AA(F, col, a * 0.75)
    for i in range(n):
        j = (k + off[i]) % L
        if j < 14: continue
        seg = P[i, j - 14:j]
        xy = marr(seg)
        fade_ = min(1, j / 40, (L - j) / 40)
        if fade_ <= 0.1: continue
        A.line([tuple(p) for p in xy], 1.6)
    A.done()

def clouds(F, t, a, spots, col=(235, 240, 248), seed=0):
    if a <= 0: return
    r = np.random.default_rng(seed)
    ov = Image.new("L", (W // 2, H // 2), 0); d = ImageDraw.Draw(ov)
    for (lon, lat, n, spread) in spots:
        for k in range(n):
            x, y = mxy(lon + r.normal(0, spread), lat + r.normal(0, spread * 0.5))
            x += math.sin(t * 0.3 + k) * 8
            rr = r.uniform(14, 34)
            d.ellipse(((x - rr) / 2, (y - rr * 0.7) / 2, (x + rr) / 2, (y + rr * 0.7) / 2), fill=int(150 + r.uniform(0, 100)))
    ov = ov.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR).point(lambda v: int(v * a))
    F.img.paste(col, (0, 0, W, H), ov)

def rain(F, t, a, spots):
    if a <= 0: return
    R = AA(F, (170, 200, 235), a * 0.6)
    for (lon, lat, n, spread) in spots:
        for k in range(n * 2):
            h = (k * 2654435761) % 1000 / 1000; h2 = (k * 40503) % 1000 / 1000
            x, y = mxy(lon + (h - 0.5) * spread * 2.4, lat + (h2 - 0.5) * spread)
            yy = y + ((t * 220 + k * 37) % 50)
            R.line([(x, yy), (x - 4, yy + 14)], 1.2)
    R.done()

MON_SPOTS = [(74.0, 15.5, 24, 2.2), (76.5, 10.5, 14, 1.4), (88.5, 24.5, 22, 2.0), (84.5, 26.8, 18, 2.4), (92.5, 25.5, 14, 1.6), (79.5, 28.6, 12, 2.0)]
@scene("monsoon")
def s_monsoon(t, S, E, dur):
    g = 0.0
    if t > S[2]: g = 0.5 * (0.5 - 0.5 * math.cos((t - S[2]) * 2.2)) * fade(t, S[2], 1)
    base = relief_q(1.0)
    if g > 0: base = Image.blend(base, relief_q(1.0, green=0.6), g)
    F = Frame(base.copy()); coast(F)
    # heated plateau
    ha = fade(t, 1.5, 1.5)
    if ha > 0:
        pu = 0.7 + 0.3 * math.sin(t * 2)
        for lon in range(80, 99, 3):
            x, y = mxy(lon, 33)
            glow_disc(F, x, y, 120, (255, 110, 40), 0.35 * ha * pu, 1.4)
        for k in range(5):
            x, y = mxy(82 + k * 3.5, 33)
            yy = y - ((t * 40 + k * 23) % 70)
            F.d.line((x, yy, x, yy - 22), fill=mix((80, 70, 60), (255, 170, 100), ha), width=3)
    wind_draw(F, t, fade(t, S[0] + 3.5, 2.0))
    ca = fade(t, S[1] - 1.0, 3.0)
    clouds(F, t, ca * 0.85, MON_SPOTS)
    rain(F, t, ca, MON_SPOTS)
    tag(F, t, ("Tibet heats up in summer", "गर्मी में तिब्बत तपता है"), mxy(91, 34.6), 2.0, col=(255, 190, 140), size=24)
    tag(F, t, ("Moist ocean winds", "समुद्र की नमी भरी हवाएँ"), mxy(64, 10), S[0] + 4.5, col=(200, 230, 255), size=24)
    left_shade(F, 1020, 0.9)
    kicker_title(F, t, ("THE BIRTH OF THE MONSOON", "मानसून का जन्म"), ("A wall that makes rain", "एक दीवार जो बारिश बनाती है"),
                 t0=0.3, width=640)
    tag(F, t, ("Strong monsoon by ~13 Ma", "~1.3 करोड़ साल पहले तक मज़बूत मानसून"), (110, 560), S[1] + 0.6, col=GOLD, anchor="l", size=26,
        sub=("exact start still debated", "शुरुआत पर बहस जारी"))
    put(F, ("The heartbeat of the subcontinent", "उपमहाद्वीप की धड़कन"), 40, CREAM, (110, 700), fade(t, S[2] + 0.3), w=600, disp=True)
    return F.finish(0.7)

_rflow = {}
def river_pts(key):
    if key in _rflow: return _rflow[key]
    segs = [marr(a) for k, n, a in RIVERS if k == key]
    _rflow[key] = segs
    return segs

@scene("rivers")
def s_rivers(t, S, E, dur):
    pl = ease((t - S[1] + 0.5) / 5)
    base = relief_q(1.0)
    if pl > 0: base = Image.blend(base, relief_q(1.0, plains=1.0), pl * 0.9)
    F = Frame(base.copy()); coast(F)
    # Bengal fan
    fa = ease((t - S[2] + 0.3) / (E[2] - S[2]))
    if fa > 0:
        ox, oy = mxy(89.8, 21.7)
        R = 30 + 620 * fa
        m = Image.new("L", (W // 2, H // 2), 0); dm = ImageDraw.Draw(m)
        for k in range(9):
            a0 = -0.55 + k * 0.1375 + 0.05 * math.sin(k * 2.3)
            for j in range(16):
                q = (j + 1) / 16
                cx = ox + math.sin(a0) * R * q * 0.7 + 18 * math.sin(q * 6 + k); cy = oy + R * q
                rr = 20 + 70 * q
                dm.ellipse(((cx - rr) / 2, (cy - rr * 0.6) / 2, (cx + rr) / 2, (cy + rr * 0.6) / 2), fill=int(90 + 60 * (1 - q)))
        m = m.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR).point(lambda v: int(min(255, v * 1.3) * 0.8))
        F.img.paste((186, 158, 108), (0, 0, W, H), m.point(lambda v: min(255, int(v * 1.25))))
        ch = AA(F, (226, 206, 160), 0.3)
        for k in range(9):
            a0 = -0.55 + k * 0.1375 + 0.05 * math.sin(k * 2.3)
            ch.line([(ox + math.sin(a0) * R * q * 0.7 + 18 * math.sin(q * 6 + k), oy + R * q) for q in np.linspace(0.02, 0.95, 20)], 1.6)
        ch.done()
    # rivers + sediment
    for key, col in (("indus", (120, 180, 240)), ("ganga", (120, 180, 240)), ("brahma", (120, 180, 240))):
        pr = ease((t - 1.5 - {"indus": 0, "ganga": 1.2, "brahma": 2.4}[key]) / 3.5)
        river_path(key, pr, F, col, 3.2)
        if pr >= 1:
            sa = fade(t, S[0] + 5, 1.5)
            for seg in river_pts(key):
                if len(seg) < 8: continue
                for k in range(0, 14):
                    q = ((t * 0.06 + k / 14) % 1)
                    i = int(q * (len(seg) - 1))
                    x, y = seg[i]
                    F.dot(x, y, 3.2, mix((90, 150, 210), (235, 200, 140), sa))
    tag(F, t, ("Indus", "सिंधु"), mxy(69.5, 27.5), 2.5, col=(170, 210, 255), size=22)
    tag(F, t, ("Ganga", "गंगा"), mxy(82.5, 24.6), 3.7, col=(170, 210, 255), size=22)
    tag(F, t, ("Brahmaputra", "ब्रह्मपुत्र"), mxy(93.5, 27.1), 4.9, col=(170, 210, 255), size=22)
    tag(F, t, ("Indo-Gangetic Plains", "सिंधु-गंगा के मैदान"), mxy(80.5, 27.4), S[1] + 1.5, col=(220, 240, 160), size=26)
    tag(F, t, ("Bengal Fan", "बंगाल फ़ैन"), mxy(93.5, 12.0), S[2] + 3.0, col=(240, 215, 160), size=26,
        sub=("~3,000 km long · up to 16.5 km thick", "~3,000 किमी लंबा · 16.5 किमी तक मोटा"))
    left_shade(F, 1020, 0.9)
    kicker_title(F, t, ("MOUNTAINS INTO PLAINS", "पहाड़ से मैदान तक"), ("Rivers carry the Himalaya south", "नदियाँ हिमालय को दक्षिण ले जाती हैं"),
                 ("Ganga & Brahmaputra still deliver ~1 billion tonnes of sediment a year", "गंगा-ब्रह्मपुत्र आज भी हर साल ~1 अरब टन तलछट बहाती हैं"), t0=0.3, width=600)
    return F.finish(0.6)

# ------------------------------------------------------------------ 9 siwaliks
STRATA = [(196, 170, 130), (170, 140, 104), (210, 186, 146), (150, 118, 90), (186, 158, 118), (160, 128, 96), (204, 178, 138), (140, 112, 86)]
def cliff(t, F, S, E):
    F.img.paste(sky((60, 110, 170), (225, 205, 175), (170, 150, 120), 0.45))
    sun(F, 1500, 300, 40, 0.7)
    draw_ridge(F, 41, 470, 260, (150, 160, 185), 1.0, -t * 1.5, snow=(236, 240, 248))
    mist(F, 480, (220, 215, 210), 0.5, t, 6, seed=14)
    draw_ridge(F, 42, 560, 150, (120, 120, 140), 1.0, -t * 3)
    bg = F.img.copy()
    # tilted strata filling the lower frame
    cam = t * 6
    for k in range(-6, 26):
        y0 = 330 + k * 42
        col = STRATA[k % len(STRATA)]
        col = mix(col, (120, 96, 74), 0.15 * ((k * 7) % 3))
        L = AA(F, col)
        L.poly([(-50, y0 + 150), (1970, y0 - 170), (1970, y0 - 170 + 44), (-50, y0 + 150 + 44)])
        L.done()
    # erode: put sky back above the outcrop profile
    xs, ys = ridge(43, 470, 130, 0.55)
    m = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(m).polygon([(2 * (x - cam * 0.3), 2 * y) for x, y in zip(xs, ys)] + [(4000, -10), (-400, -10)], fill=255)
    F.img.paste(bg, (0, 0), m.reduce(2))
    # scrub on top
    V = AA(F, (78, 96, 56))
    V.line([(x - cam * 0.3, y + 4) for x, y in zip(xs, ys)], 10)
    for i, (x, y) in enumerate(list(zip(xs, ys))[::5]):
        r = 10 + 14 * abs(math.sin(i * 1.7))
        V.ell(x - cam * 0.3, y + 2 - r * 0.4, r * 1.4, r)
    V.done()
    # fossils
    fos = [(420, 700, "bone"), (820, 560, "skull"), (1240, 720, "tusk"), (700, 900, "jaw"), (1120, 940, "bone"), (1580, 640, "skull"), (1700, 880, "jaw")]
    scan = (t - S[0]) * 240 - 100
    for i, (x, y, kind) in enumerate(fos):
        g = clamp(1 - abs(x - scan) / 240) + fade(t, S[0] + 1.0 + i * 0.6, 0.6) * 0.45
        col = mix((140, 118, 92), (255, 244, 214), clamp(g))
        L = AA(F, col)
        if kind == "bone": L.line([(x - 50, y), (x + 50, y - 10)], 10); L.ell(x - 52, y, 13); L.ell(x + 52, y - 10, 13)
        elif kind == "skull": L.poly(ellpts(x, y, 48, 26)); L.poly([(x + 30, y - 10), (x + 90, y + 6), (x + 30, y + 16)])
        elif kind == "tusk": L.poly(taper(bez((x - 70, y), (x, y - 40), (x + 70, y - 10), 14), 18, 4))
        else: L.poly([(x - 60, y), (x + 50, y - 8), (x + 56, y + 10), (x - 58, y + 18)])
        L.done()
        if g > 0.3: glow_disc(F, x, y, 110, (255, 230, 170), 0.35 * clamp(g), 1.6)

def savanna(t, F, dry, p_ape=1.0):
    F.img.paste(Image.blend(sky((40, 90, 130), (190, 200, 160), (90, 110, 70), 0.58), sky((70, 120, 170), (250, 210, 150), (180, 150, 90), 0.58), dry))
    draw_ridge(F, 51, 640, 200, mix((90, 110, 130), (140, 130, 140), dry), 1.0, -t * 2, snow=(230, 232, 240), snow_a=0.8)
    mist(F, 650, (220, 220, 200), 0.4, t, 8, seed=12)
    # ground
    G = AA(F, mix((60, 96, 50), (176, 150, 80), dry)); G.poly([(0, 720)] + [(x, 720 + 10 * math.sin(x * 0.004)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)]); G.done()
    # forest -> acacia
    fa = 1 - ease(dry * 1.3)
    if fa > 0.02:
        L = AA(F, (34, 70, 40), fa)
        for i, x in enumerate(range(-100, 2100, 190)):
            broadleaf(L, x, 760, 380 + 60 * math.sin(i * 1.3), seed=80 + i, sway=math.sin(t * 0.5 + i))
        L.done()
    aa = ease((dry - 0.3) / 0.7)
    if aa > 0:
        L = AA(F, (70, 66, 40), aa)
        for i, x in enumerate((240, 920, 1500, 1820)): acacia(L, x, 740, 300 + i * 20, seed=i, sway=math.sin(t * 0.4 + i))
        L.done()
    gr = AA(F, mix((70, 110, 50), (214, 180, 96), dry))
    grass(gr, 0, 1920, 1000, 40 + 120 * dry, t, dens=0.6 + 1.4 * dry, grow=0.3 + 0.7 * dry, seed=5)
    gr.done()

@scene("siwaliks")
def s_siwaliks(t, S, E, dur):
    def scene_a(t):
        F = Frame(); cliff(t, F, S, E)
        left_shade(F, 900, 0.85)
        kicker_title(F, t, ("THE SIWALIK HILLS", "शिवालिक की पहाड़ियाँ"), ("A 20-million-year photo album", "दो करोड़ साल का फ़ोटो एल्बम"),
                     ("Layer upon layer of river sediment, kilometres thick, packed with fossils", "नदी की तलछट की परत-दर-परत, किलोमीटरों मोटी, जीवाश्मों से भरी"), t0=0.3, width=680)
        return F
    def scene_b(t):
        dry = ease_io((t - S[2] - 0.5) / (E[2] - S[2] - 1.0))
        F = Frame(); savanna(t, F, dry)
        tt = t - S[1]
        # ape on branch (fades with forest)
        fa = 1 - ease(dry * 1.4)
        if fa > 0.02:
            B = AA(F, (30, 40, 26), fa); B.poly(taper([(120, 400), (520, 430)], 26, 12)); B.poly(taper([(0, 380), (140, 400)], 40, 26))
            ape(B, 420, 426, 220, t); B.done()
        L = AA(F, (34, 30, 24))
        stegodon(L, 640 + tt * 30, 900, 360, tt * 2.0)
        sivatherium(L, 1260 + tt * 22, 880, 300, tt * 2.6 + 1)
        pig(L, 1580 + tt * 40, 960, 150, tt * 5)
        pig(L, 1700 + tt * 38, 975, 120, tt * 5 + 1)
        L.done()
        Tu = AA(F, (220, 210, 190)); stegodon_tusks(Tu, 640 + tt * 30, 900, 360); Tu.done()
        tag(F, t, ("Sivapithecus", "शिवापिथेकस"), (440, 700), S[1] + 0.6, S[2] + 3, col=GOLD, sub=("an ape related to the orangutan", "ओरांगउटान से जुड़ा वानर"))
        tag(F, t, ("Stegodon", "स्टेगोडॉन"), (640 + tt * 30, 470), S[1] + 3.0, S[2], col=CREAM, sub=("ancient elephant", "प्राचीन हाथी"))
        tag(F, t, ("Sivatherium", "सिवाथेरियम"), (1260 + tt * 22, 500), S[1] + 4.2, S[2], col=CREAM, sub=("giant giraffe relative", "जिराफ़ का विशाल रिश्तेदार"))
        left_shade(F, 600, 0.45 * (1 - fade(t, S[2], 1.0)))
        kicker_title(F, t, ("~13–9 MILLION YEARS AGO", "लगभग 1.3 करोड़ – 90 लाख साल पहले"), ("Life in the Siwaliks", "शिवालिक का जीवन"), t0=S[1] - 0.2, t1=S[2] - 0.3, width=600)
        if t > S[2]:
            age_badge(F, t, 9 - 3 * dry)
            tag(F, t, ("Grasslands spread · ~8–6 Ma", "घास के मैदान फैले · ~80–60 लाख साल पहले"), (W / 2, 180), S[2] + 1.0, col=(255, 220, 140), size=30,
                sub=("drier, more seasonal monsoon; forests shrink", "सूखा, ज़्यादा मौसमी मानसून; जंगल सिकुड़े"))
        else:
            age_badge(F, t, 12)
        return F
    tb = S[1] - 0.25
    if t < tb - 0.5: return scene_a(t).finish(1.0)
    if t < tb + 0.5:
        f = ease_io((t - tb + 0.5) / 1.0)
        return Image.blend(scene_a(t).finish(1.0), scene_b(t).finish(1.0), f)
    return scene_b(t).finish(1.0)

# ------------------------------------------------------------------ 10 relic (purple frog)
def frog(F, x, y, s, t, a=1.0):
    body = AA(F, (92, 58, 130), a); body.poly(ellpts(x, y, s * 0.5, s * 0.34)); body.poly(ellpts(x + s * 0.42, y + s * 0.06, s * 0.2, s * 0.14, rot=0.25)); body.done()
    hl = AA(F, (140, 100, 180), a * 0.8); hl.poly(ellpts(x - s * 0.08, y - s * 0.14, s * 0.3, s * 0.12)); hl.done()
    sn = AA(F, (150, 150, 170), a); sn.ell(x + s * 0.6, y + s * 0.1, s * 0.05, s * 0.04); sn.done()
    eye = AA(F, (20, 20, 30), a); eye.ell(x + s * 0.32, y - s * 0.04, s * 0.03); eye.done()
    lg = AA(F, (76, 46, 110), a)
    lg.line([(x - s * 0.25, y + s * 0.22), (x - s * 0.42, y + s * 0.34), (x - s * 0.3, y + s * 0.4)], s * 0.08)
    lg.line([(x + s * 0.2, y + s * 0.22), (x + s * 0.3, y + s * 0.38)], s * 0.07)
    lg.done()

@scene("relic")
def s_relic(t, S, E, dur):
    def night(t):
        F = Frame()
        F.img.paste(sky((6, 10, 22), (20, 34, 50), (14, 20, 24), 0.5))
        fl = 0.0
        for tl in (S[0] + 2.0, S[0] + 7.5):
            if tl < t < tl + 0.5: fl = max(fl, 1 - (t - tl) / 0.5)
        draw_ridge(F, 61, 560, 160, mix((22, 32, 40), (80, 90, 110), fl), 1.0, -t * 2)
        L = AA(F, (10, 18, 16))
        for i, x in enumerate(range(-100, 2100, 200)): broadleaf(L, x, 640, 420 + 50 * math.sin(i), seed=100 + i, sway=math.sin(t + i) * 2)
        L.done()
        # soil section
        G = AA(F, (40, 28, 22)); G.poly([(0, 640)] + [(x, 640 + 8 * math.sin(x * 0.01)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)]); G.done()
        for k in range(5):
            ln = AA(F, (52, 38, 30), 0.7); ln.poly(taper([(0, 720 + k * 70), (1920, 700 + k * 74)], 6, 6)); ln.done()
        # burrow + frog rising
        rise = ease_io((t - S[0] - 3.0) / 4.0)
        fx = 1200; fy = 930 - rise * 260
        bur = AA(F, (24, 16, 12), 1 - ease((rise - 0.8) / 0.2)); bur.ell(fx + 20, fy + 10, 190, 125); bur.done()
        if rise > 0.9:
            P = AA(F, (60, 80, 110), 0.45); P.ell(fx + 60, 668, 300, 16); P.done()
        frog(F, fx, fy, 230, t)
        # rain
        R = AA(F, (150, 175, 210), 0.55)
        for k in range(420):
            h = (k * 2654435761) % 1920; v = (k * 40503) % 1080
            y = (v + t * 900) % 1100 - 20; x = (h - y * 0.15) % 1920
            if y > 650 and abs(x - fx) > 400: continue
            R.line([(x, y), (x - 5, y + 30)], 1.3)
        R.done()
        if fl > 0: F.img = Image.blend(F.img, Image.new("RGB", (W, H), (200, 210, 255)), fl * 0.35)
        F.d = ImageDraw.Draw(F.img)
        left_shade(F, 760, 0.7)
        kicker_title(F, t, ("WESTERN GHATS · TODAY", "पश्चिमी घाट · आज"), ("A passenger from Gondwana", "गोंडवाना का एक यात्री"), t0=0.3, width=640)
        tag(F, t, ("Purple frog", "बैंगनी मेंढक"), (fx, 340), S[0] + 6.0, col=(200, 160, 255), sub=("Nasikabatrachus sahyadrensis", "Nasikabatrachus sahyadrensis"))
        return F
    def link(t):
        F = Frame(Image.new("RGB", (W, H), (8, 16, 30)))
        cam = (68.0, 6.0, 26.0)
        L = AA(F, (48, 58, 70))
        for n, arr in LAND:
            P = marr(arr, cam); L.poly([tuple(p) for p in P])
        L.done()
        tt = t - S[1]
        a = mxy(75.0, 12.5, cam); b = mxy(55.5, -4.6, cam)
        g = ease(tt / 2.5)
        pts = bez(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 120), b, 40)
        D = AA(F, (200, 160, 255))
        for k in range(0, int(40 * g) - 1, 2): D.line(pts[k:k + 2], 3)
        D.done()
        for (x, y) in (a, b):
            F.gdot(x, y, 30, (70, 40, 110)); F.dot(x, y, 9, (230, 200, 255))
        tag(F, t, ("Western Ghats", "पश्चिमी घाट"), (a[0] + 120, a[1] - 40), S[1] + 0.3, col=(220, 190, 255), size=24)
        tag(F, t, ("Seychelles", "सेशेल्स"), (b[0], b[1] + 50), S[1] + 1.8, col=(220, 190, 255), size=24, sub=("closest living relatives", "सबसे क़रीबी जीवित रिश्तेदार"))
        frog_a = fade(t, S[1] + 0.5)
        if frog_a > 0: frog(F, a[0] + 60, a[1] + 90, 90, t, frog_a)
        left_shade(F, 720, 0.8)
        kicker_title(F, t, ("A LIVING MEMORY", "एक जीती-जागती याद"), ("Apart since the end of the Cretaceous", "क्रेटेशियस के अंत से अलग"),
                     ("~66 million years of separate evolution", "~6.6 करोड़ साल का अलग विकास"), t0=S[1] + 0.2, width=620, col=PURPLE)
        return F
    tb = S[1] - 0.25
    if t < tb - 0.5: return night(t).finish(1.0)
    if t < tb + 0.5:
        return Image.blend(night(t).finish(1.0), link(t).finish(0.9), ease_io((t - tb + 0.5) / 1.0))
    return link(t).finish(0.9)

# ------------------------------------------------------------------ 11 humans
@scene("humans")
def s_humans(t, S, E, dur):
    F = Frame()
    F.img.paste(sky((30, 30, 60), (240, 150, 90), (60, 50, 60), 0.6))
    sun(F, 1400, 660, 44)
    draw_ridge(F, 71, 660, 110, (80, 64, 84), 1.0, -t * 2)
    # far bank animals
    L = AA(F, (56, 44, 58), fade(t, S[0] + 3.0, 1.5))
    stegodon(L, 300 + t * 8, 690, 120, t * 1.5); horse(L, 640 + t * 10, 690, 80, t * 2.5); L.done()
    rv = AA(F, (190, 120, 90)); rv.poly([(0, 690), (1920, 680), (1920, 800), (0, 830)]); rv.done()
    for k in range(10):
        y = 700 + k * 11
        R = AA(F, (250, 190, 140), 0.25); R.line([(1250 + math.sin(t + k) * 30, y), (1550 + math.cos(t + k) * 30, y)], 2); R.done()
    bank = AA(F, (40, 30, 34)); bank.poly([(0, 820), (1920, 790), (1920, 1080), (0, 1080)]); bank.done()
    L = AA(F, (26, 20, 24))
    for x in (80, 300, 1750): fern(L, x, 840, 160, math.sin(t + x))
    L.done()
    # glowing skull cap
    a = fade(t, S[0] + 1.5, 1.5)
    if a > 0:
        cx, cy = 1050, 520 - 20 * ease((t - S[0] - 1.5) / 3)
        glow_disc(F, cx, cy, 380, (255, 200, 130), 0.45 * a, 1.6)
        # an early human on the bank (illustrative silhouette)
        hx, hy = 1000, 845
        hu = AA(F, (22, 16, 20), a)
        sw = math.sin(t * 0.8) * 0.05
        hu.ell(hx + 8, hy - 330, 34, 40)                              # head
        hu.poly(taper([(hx + 4, hy - 292), (hx, hy - 160)], 70, 60))   # torso
        hu.line([(hx - 10, hy - 260), (hx - 40, hy - 175), (hx - 30, hy - 100)], 20)
        hu.line([(hx + 20, hy - 260), (hx + 50, hy - 180), (hx + 70 + sw * 200, hy - 120)], 20)
        hu.line([(hx - 10, hy - 165), (hx - 30, hy - 80), (hx - 40, hy)], 26)
        hu.line([(hx + 14, hy - 165), (hx + 30, hy - 80), (hx + 40, hy)], 26)
        hu.poly(ellpts(hx + 78 + sw * 200, hy - 100, 16, 26, rot=0.3))  # hand axe
        hu.done()
        # skull-cap card
        cx, cy = 1460, 430
        bx = AA(F, (12, 10, 18), 0.7 * a); bx.poly([(cx - 200, cy - 150), (cx + 200, cy - 150), (cx + 200, cy + 130), (cx - 200, cy + 130)]); bx.done()
        top = bez((cx + 120, cy + 10), (cx + 20, cy - 125), (cx - 130, cy - 10), 26)
        back = bez((cx - 130, cy - 10), (cx - 158, cy + 22), (cx - 120, cy + 42), 10)
        base = [(cx - 80, cy + 40), (cx + 40, cy + 28), (cx + 100, cy + 32), (cx + 140, cy + 22), (cx + 138, cy + 8)]
        sk = AA(F, (232, 216, 186), a); sk.poly(top + back + base); sk.done()
        ln = AA(F, (170, 150, 120), a); ln.line(bez((cx + 110, cy + 6), (cx + 132, cy - 3), (cx + 141, cy + 16), 8), 5); ln.done()
        put(F, ("skull cap (calvarium)", "खोपड़ी का ऊपरी भाग"), 22, MUTED, (cx, cy + 80), a, "c", 500)
    left_shade(F, 760, 0.7)
    kicker_title(F, t, ("HATHNORA, NARMADA VALLEY", "हथनोरा, नर्मदा घाटी"), ("Enter humans", "इंसानों का आगमन"),
                 ("Fossil skull cap found in 1982", "1982 में मिली जीवाश्म खोपड़ी"), t0=0.3, width=620)
    tag(F, t, ("Narmada Human", "नर्मदा मानव"), (1460, 640), S[1] + 0.3, col=GOLD,
        sub=("oldest human fossil found in India · age debated", "भारत का सबसे पुराना मानव जीवाश्म · उम्र पर बहस"))
    return F.finish(1.0)

# ------------------------------------------------------------------ 12 close
@scene("close")
def s_close(t, S, E, dur):
    F = globe_bg(t)
    c = GV.cam_path(t, [(0, gcam(22, 70, 460)), (dur, gcam(26, 84, 520))])
    pu = (t * 0.8) % 1
    arrows = [(ll2v(12, 78), ll2v(14 + 16 * (0.5 + 0.5 * ease(pu)), 79), mix(GV.OCEAN, WHITE, fade(t, S[1])), 9)]
    GV.draw_globe(F.img, c, 0, {"arrows": arrows, "tint": {"india": (230, 160, 50)}})
    F.d = ImageDraw.Draw(F.img)
    left_shade(F, 820, 0.9)
    kicker_title(F, t, ("WHAT THE COLLISION GAVE INDIA", "इस टक्कर ने भारत को क्या दिया"), ("More than mountains", "पहाड़ों से कहीं ज़्यादा"), t0=0.3, width=700)
    items = [(("The monsoon", "मानसून"), BLUE), (("Great rivers & fertile plains", "विशाल नदियाँ और उपजाऊ मैदान"), GREEN),
             (("Life from Gondwana and Asia", "गोंडवाना और एशिया का मिला-जुला जीवन"), PURPLE)]
    for k, (txt, col) in enumerate(items):
        tag(F, t, txt, (110, 470 + k * 90), S[0] + 2.0 + k * 1.6, S[1] - 0.2, col=col, anchor="l", size=30)
    tag(F, t, ("Still moving north · a few cm a year", "अब भी उत्तर की ओर · हर साल कुछ सेंटीमीटर"), (110, 500), S[1] + 0.5, col=GOLD, anchor="l", size=30)
    put(F, ("The journey continues.", "यात्रा जारी है।"), 58, WHITE, (110, 600), fade(t, S[1] + 3.0, 1.2), w=700, disp=True, glow=4)
    return F.finish(0.8)

# ------------------------------------------------------------------ end card
@scene("end")
def s_end(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), INK))
    a = fade(t, 0.2)
    put(F, ("Dates are approximate; several are still debated.", "तारीख़ें अनुमानित हैं; कई पर अब भी बहस जारी है।"), 38, WHITE, (W / 2, 300), a, "c", 600)
    put(F, ("Key sources", "मुख्य स्रोत"), 26, GOLD, (W / 2, 420), a, "c", 700, track=4)
    src = ["Dhiman et al. 2023, PLOS ONE (titanosaur nests)  ·  Wilson et al. 2003 (Rajasaurus)",
           "Rust et al. 2010, PNAS (Cambay amber)  ·  Rose et al. 2014, Nature Communications (Cambaytherium)",
           "Thewissen et al. 2007, Nature (Indohyus)  ·  Thewissen et al. 1994, Science (Ambulocetus)",
           "Biju & Bossuyt 2003, Nature (purple frog)  ·  Patnaik et al. 2009, J. Human Evolution (Narmada)",
           "Siwalik C4 grassland & Bengal Fan studies  ·  Tibetan uplift & monsoon reviews"]
    for k, s in enumerate(src):
        EN.put(F, s, fnt(24, 500, lang="en"), MUTED, (W / 2, 470 + k * 42), a, "c")
    put(F, ("Animation is illustrative; animals are artistic reconstructions.", "एनीमेशन सांकेतिक है; जीव कलात्मक पुनर्रचना हैं।"), 26, MUTED, (W / 2, 740), a, "c", 500)
    return F.finish(0)
