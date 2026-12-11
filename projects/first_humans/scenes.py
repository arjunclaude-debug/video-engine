"""Part 3: From First Humans to First Cities. Each scene: fn(t, S, E, dur) -> PIL RGB image."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from vengine.lib import *
from vengine import lib
from vengine import core as EN
from vengine import globeviz as GV
from vengine.globe import ll2v

SCENE_FN = {}
def scene(name):
    def d(fn): SCENE_FN[name] = fn; return fn
    return d

STARS = EN.Stars(700, seed=9)
NEUTRAL = {k: (128, 146, 104) for k in ("india", "madagascar", "africa", "antarctica", "australia", "samerica", "namerica", "eurasia")}
OCHRE = (176, 66, 40)
BRICK = (178, 120, 84)

# ------------------------------------------------------------------ shared helpers
def years_badge(F, yrs, a=1.0, xy=(1830, 70), bce=False):
    """yrs: years before present (int)."""
    if a <= 0: return
    n = f"{int(round(yrs)):,}"
    if LANG == "en": s = f"~{n} years ago"
    else: s = f"~{n} साल पहले"
    put(F, s, 30, GOLD, xy, a, "r", 700)

def blend(a, b, f):
    if f <= 0: return a
    if f >= 1: return b
    return Image.blend(a, b, f)

def xfade_pick(t, tb, fa, fb, d=0.9):
    """Cross-dissolve between two sub-scenes around time tb."""
    if t < tb - d / 2: return fa(t)
    if t > tb + d / 2: return fb(t)
    return Image.blend(fa(t), fb(t), ease_io((t - tb + d / 2) / d))

def refresh(F):
    F.d = ImageDraw.Draw(F.img)

_rel = {}
def relief_at(cam, **kw):
    key = (cam, tuple(sorted(kw.items())))
    if key not in _rel:
        lib.set_map_cam(*cam)
        _rel[key] = lib.relief(1.0, **kw)
    lib.set_map_cam(*cam)
    return _rel[key].copy()

def gcam(lat, lon, R=440, cx=1250, cy=545): return GV.Camera(lat, lon, R, cx, cy)

def globe_bg(t):
    F = Frame(Image.new("RGB", (W, H), (4, 6, 12)))
    STARS.draw(F, t, zoff=t * 0.02, a=0.8)
    return F

def draw_globe(F, c, opts):
    """Globe without star bloom showing through it."""
    GV.draw_globe(F.img, c, 0, opts); refresh(F)
    gs = W // F.glow.size[0]
    r = (c.R + 6) / gs
    ImageDraw.Draw(F.glow).ellipse((c.cx / gs - r, c.cy / gs - r, c.cx / gs + r, c.cy / gs + r), fill=(0, 0, 0))

def gproj(c, lat, lon):
    P, z = c.project(ll2v(lat, lon)[None, :], clamp=False)
    return (float(P[0][0]), float(P[0][1])), float(z[0])

def dawn_sky(F, warm=1.0, sunxy=(1450, 560)):
    F.img.paste(sky((14, 22, 52), mix((60, 60, 110), (250, 150, 90), warm), (240, 170, 120), 0.62)); refresh(F)
    sun(F, sunxy[0], sunxy[1], 50, warm)

# ------------------------------------------------------------------ 1 recap
@scene("recap")
def s_recap(t, S, E, dur):
    cam = (79.0, 22.5, 34.0)
    F = Frame(relief_at(cam)); coast(F)
    river_path("narmada", 1.0, F, (120, 190, 255), 4.0, fade(t, 0.5, 1.5))
    x, y = mxy(77.4, 22.6)
    pul = 0.5 + 0.5 * math.sin(t * 3)
    glow_disc(F, x, y, 90, (255, 210, 140), 0.35 + 0.2 * pul)
    F.dot(x, y, 6, (255, 240, 200))
    # people appear as small lights across the land in segment 2
    a2 = fade(t, S[1] - 0.3, 1.5)
    if a2 > 0:
        r = np.random.default_rng(4)
        for k in range(70):
            lon, lat = r.uniform(70, 88), r.uniform(9, 30)
            px, py = mxy(lon, lat)
            if lib.map_layers()[0][int(min(H - 1, max(0, py))), int(min(W - 1, max(0, px)))] < 0.5: continue
            ak = a2 * clamp((t - S[1] - k * 0.03) / 0.6)
            if ak > 0: F.dot(px, py, 3, mix((40, 40, 40), (255, 220, 150), ak))
    F.img = ken_burns(F.img, t, dur, 1.0, 1.08, cx=0.62, cy=0.52); refresh(F)
    left_shade(F, 940, 0.9)
    kicker_title(F, t, ("PREVIOUSLY", "पिछली बार"), ("The land took shape", "धरती ने आकार लिया"),
                 ("Mountains, monsoon, rivers and the Narmada skull", "पहाड़, मानसून, नदियाँ और नर्मदा की खोपड़ी"), t0=0.3, width=640)
    tag(F, t, ("Now: the people", "अब: इंसानों की कहानी"), (110, 560), S[1] + 0.2, col=GOLD, anchor="l", size=30)
    return F.finish(0.6)

# ------------------------------------------------------------------ 2 title
def ridges(t, F, warm=1.0, drift=1.0):
    draw_ridge(F, 11, 640, 300, (96, 96, 140), 1.0, shift=-t * 4 * drift, rough=0.55)
    mist(F, 650, (190, 160, 170), 0.45, t, 10, seed=2)
    draw_ridge(F, 12, 760, 250, (62, 62, 98), 1.0, shift=-t * 9 * drift, rough=0.5)
    mist(F, 780, (120, 110, 140), 0.5, t, 18, seed=3)
    draw_ridge(F, 13, 900, 200, (34, 34, 60), 1.0, shift=-t * 16 * drift, rough=0.45)

@scene("title")
def s_title(t, S, E, dur):
    F = Frame(); dawn_sky(F, 1.0, (1500, 600)); ridges(t, F)
    # a band of people walking along the foreground ridge
    G = AA(F, (14, 14, 26)); G.poly([(0, 960)] + [(x, 955 - 18 * math.sin(x * 0.004)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)]); G.done()
    P = AA(F, (14, 14, 26))
    for k, (dx, s, carry) in enumerate(((0, 190, "spear"), (-110, 176, "basket"), (-200, 110, None), (-290, 186, "spear"), (-400, 172, "bow"))):
        x = 420 + t * 42 + dx
        y = 955 - 18 * math.sin(x * 0.004)
        person(P, x, y + 2, s, t * 4.0 + k * 1.3, 1.0, carry)
    P.done()
    put(F, ("PART THREE", "भाग तीन"), 28, GOLD, (W / 2, 300), fade(t, 0.6, 1.2), "c", 700, track=8)
    put(F, ("From First Humans to First Cities", "पहले इंसानों से पहले शहरों तक"), 92 if LANG == "en" else 90, WHITE, (W / 2, 350),
        fade(t, 1.0, 1.4), "c", 700, True, glow=3)
    put(F, ("How a changing climate shaped India's earliest people", "बदलती जलवायु ने कैसे गढ़ी भारत के पहले लोगों की कहानी"),
        36, CREAM, (W / 2, 500), fade(t, 2.0, 1.2), "c", 500)
    return F.finish(0.8)

# ------------------------------------------------------------------ 3 arrival
ROUTE = [(9, 39), (12.6, 43.4), (14.5, 49), (17.5, 55), (22.5, 59.5), (25.2, 62.0), (24.6, 67.0), (22.6, 70.0), (23.2, 76.0), (24.5, 82.0)]
ONWARD = [(24.5, 82.0), (21, 86.5), (16, 82), (12, 80.2), (10, 93), (5, 100), (-2, 108), (-8, 118), (-15, 128)]

def _path_pts(c, pts, n=24):
    out = []
    for (la0, lo0), (la1, lo1) in zip(pts, pts[1:]):
        for k in range(n):
            q = k / n
            v = ll2v(la0 + (la1 - la0) * q, lo0 + (lo1 - lo0) * q)
            P, z = c.project(v[None, :], clamp=False)
            out.append((float(P[0][0]), float(P[0][1]), float(z[0])))
    return out

@scene("arrival")
def s_arrival(t, S, E, dur):
    def globe_part(t):
        F = globe_bg(t)
        c = GV.cam_path(t, [(0, gcam(8, 40, 430)), (S[1], gcam(18, 62, 470)), (S[2], gcam(20, 72, 520))])
        draw_globe(F, c, {"tint": NEUTRAL})
        pts = _path_pts(c, ROUTE)
        g = ease_io(clamp((t - 0.8) / (S[1] + 2 - 0.8)))
        n = max(2, int(len(pts) * g))
        vis = [(x, y) for x, y, z in pts[:n] if z > 0.05]
        if len(vis) > 1:
            D = AA(F, (255, 210, 130))
            for k in range(0, len(vis) - 1, 2): D.line(vis[k:k + 2], 3.2)
            D.done()
            hx, hy = vis[-1]
            glow_disc(F, hx, hy, 46, (255, 200, 120), 0.6)
            for j in range(5):                                   # a small group of walkers at the head of the route
                F.dot(hx - 9 * j + 4 * math.sin(t * 3 + j), hy + 3 * math.cos(t * 2 + j * 2), 3.4, (255, 235, 200))
        oa = fade(t, S[1] + 4.5, 1.5)
        if oa > 0:
            op = _path_pts(c, ONWARD, 18)
            m = max(2, int(len(op) * ease((t - S[1] - 4.5) / 4)))
            vv = [(x, y) for x, y, z in op[:m] if z > 0.05]
            D = AA(F, (200, 190, 170), oa * 0.6)
            for k in range(0, len(vv) - 1, 3): D.line(vv[k:k + 2], 2)
            D.done()
        for lab, (la, lo), t0 in ((("AFRICA", "अफ़्रीका"), (8, 30), 0.6), (("ARABIA", "अरब"), (22, 46), 3.0), (("INDIA", "भारत"), (21, 79), 5.0)):
            (px, py), z = gproj(c, la, lo)
            if z > 0.25: tag(F, t, lab, (px, py), t0, col=(225, 225, 235), size=22)
        left_shade(F, 860, 0.9)
        kicker_title(F, t, ("OUT OF AFRICA", "अफ़्रीका से बाहर"), ("The first modern humans", "पहले आधुनिक इंसान"),
                     ("Small groups following the coasts", "तटों के साथ साथ चलते छोटे समूह"), t0=0.3, t1=S[2] - 0.6, width=640)
        tag(F, t, ("~50,000 years ago", "~50,000 साल पहले"), (110, 560), S[1] + 0.4, S[2] - 0.6, col=GOLD, anchor="l", size=30,
            sub=("one major migration (genetic studies)", "एक बड़ा प्रवास (जेनेटिक अध्ययन)"))
        return F
    def tool_part(t):
        F = Frame()
        F.img.paste(sky((60, 44, 34), (112, 84, 60), (70, 52, 38), 0.5)); refresh(F)
        for k in range(9):                                       # sediment layers of the river bank
            y0 = 560 + k * 58
            L = AA(F, mix((120, 92, 64), (160, 128, 92), (k % 3) / 2)); L.poly([(0, y0 + 10 * math.sin(k)), (1920, y0 - 16), (1920, 1080), (0, 1080)]); L.done()
        dly = AA(F, (196, 188, 176), 0.85); dly.poly([(0, 815), (1920, 785), (1920, 802), (0, 832)]); dly.done()   # Toba ash band
        tt = t - S[2]
        cx, cy = 1260, 430
        glow_disc(F, cx, cy, 330, (255, 220, 170), 0.18)
        s = 210 + 8 * math.sin(tt * 0.8)
        stone_tool(F, cx, cy, s, fade(t, S[2] + 0.3, 0.8))
        tag(F, t, ("Dhaba, Son valley (Madhya Pradesh)", "धाबा, सोन घाटी (मध्य प्रदेश)"), (cx, 720 + 0), S[2] + 1.0, col=CREAM,
            sub=("tools ~80,000–65,000 years old", "औज़ार ~80,000–65,000 साल पुराने"))
        tag(F, t, ("Earlier arrival? Still debated", "पहले आगमन? बहस जारी"), (cx, 860), S[2] + 3.5, col=GOLD, size=26)
        left_shade(F, 720, 0.75)
        kicker_title(F, t, ("THE EVIDENCE IN STONE", "पत्थर में छिपे सबूत"), ("Did they come earlier?", "क्या वे पहले आए थे?"),
                     ("Tools like those made in Africa", "अफ़्रीका जैसे औज़ार"), t0=S[2] + 0.2, width=560)
        return F
    return xfade_pick(t, S[2] - 0.3, lambda u: globe_part(u).finish(0.8), lambda u: tool_part(u).finish(0.8))

# ------------------------------------------------------------------ 4 toba
_ash = {}
def ash_field():
    if "a" in _ash: return _ash["a"]
    r = np.random.default_rng(7)
    acc = np.zeros((270, 480), np.float32)
    for o, amp in ((6, 1), (14, .5), (30, .25)):
        n = r.random((max(2, 270 * o // 480), o)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((480, 270), Image.BICUBIC), np.float32) / 255
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    _ash["a"] = acc
    return acc

@scene("toba")
def s_toba(t, S, E, dur):
    cam = (86.0, 12.0, 22.0)
    def map_part(t):
        F = Frame(relief_at(cam)); coast(F)
        vx, vy = mxy(98.8, 2.6)
        # ash cloud spreading west and north-west over India
        sp = ease((t - 1.8) / (E[0] - 1.8 + 1.0))
        if sp > 0:
            n = ash_field()
            yy, xx = np.mgrid[0:270, 0:480].astype(np.float32)
            dx = (xx * 4 - vx) / 4; dy = (yy * 4 - vy) / 4
            d = np.sqrt((dx * 1.0) ** 2 + (dy * 1.5) ** 2) / 250 - 0.35 * (dx < 0)   # pushed westward by the winds
            m = np.clip((sp * 1.2 - d) * 2.2 + (n - 0.5) * 2.0, 0, 1) * (0.25 + 0.45 * n)
            mi = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
            F.img.paste((138, 130, 122), (0, 0), mi); refresh(F)
        er = ease((t - 1.0) / 2.0)
        if er > 0:
            glow_disc(F, vx, vy, 160 * er, (255, 110, 40), 0.7 * er, 1.3)
            for k in range(8):                                      # rising ash column
                yy = vy - k * 28 * er - (t * 30 % 28)
                glow_disc(F, vx + math.sin(t + k) * 6, yy, (30 + k * 9) * er, (120, 110, 105), 0.55 * er, 1.2)

        tag(F, t, ("Toba, Sumatra", "टोबा, सुमात्रा"), (vx, vy + 70), 1.2, col=(255, 190, 140), size=24,
            sub=("largest eruption in 2 million years", "20 लाख साल का सबसे बड़ा विस्फोट"))
        tag(F, t, ("INDIA", "भारत"), mxy(78, 21), 0.6, col=WHITE, size=22)
        F.img = ken_burns(F.img, t, S[1], 1.0, 1.05, cx=0.6, cy=0.55); refresh(F)
        left_shade(F, 860, 0.9)
        kicker_title(F, t, ("~74,000 YEARS AGO", "~74,000 साल पहले"), ("A supervolcano erupts", "एक महाज्वालामुखी फटता है"),
                     ("Its ash fell across India", "इसकी राख पूरे भारत पर गिरी"), t0=0.3, width=600)
        return F
    def ground_part(t):
        tt = t - S[1]
        F = Frame()
        F.img.paste(sky((60, 56, 60), (150, 120, 96), (90, 76, 66), 0.6)); refresh(F)
        sun(F, 1450, 480, 36, 0.55, col=(255, 220, 180), halo=(200, 140, 90))
        draw_ridge(F, 21, 700, 150, (110, 100, 104), 1.0, -t * 3)
        mist(F, 720, (170, 160, 150), 0.5, t, 8, seed=5)
        G = AA(F, (150, 142, 132)); G.poly([(0, 860)] + [(x, 858 + 10 * math.sin(x * 0.01)) for x in range(0, 1921, 40)] + [(1920, 1080), (0, 1080)]); G.done()
        # fire and toolmakers
        fx, fy = 1180, 880
        flame(F, fx, fy, 46, t)
        P = AA(F, (30, 26, 28))
        person(P, 1000, 885, 210, 0, 0, None, 1, crouch=0.85, arm_up=0.05 + 0.3 * abs(math.sin(t * 5)))
        person(P, 1340, 885, 200, 0, 0, "spear", -1, crouch=0.6)
        person(P, 1480, 885, 230, t * 3, 0.6, "spear", -1)
        P.done()
        particles(F, t, 260, (215, 210, 205), 0.85, area=(0, -20, W, H), speed=(25, 60), size=(1.2, 3.0), seed=3)
        # same tools before and after the ash
        for k, (lab, x) in enumerate(((("before the ash", "राख से पहले"), 1260), (("after the ash", "राख के बाद"), 1600))):
            a = fade(t, S[1] + 2.0 + k * 1.0, 0.8)
            if a <= 0: continue
            bx = AA(F, (16, 14, 18), 0.7 * a); bx.poly([(x - 130, 160), (x + 130, 160), (x + 130, 470), (x - 130, 470)]); bx.done()
            stone_tool(F, x, 300, 100, a)
            put(F, lab, 24, CREAM, (x, 420), a, "c", 600)
        put(F, "=", 64, GOLD, (1430, 270), fade(t, S[1] + 3.2), "c", 700)
        left_shade(F, 760, 0.7)
        kicker_title(F, t, ("DHABA, CENTRAL INDIA", "धाबा, मध्य भारत"), ("Life went on", "जीवन चलता रहा"),
                     ("The same tools before and after the eruption", "विस्फोट से पहले और बाद में एक जैसे औज़ार"), t0=S[1] + 0.2, width=560)
        return F
    return xfade_pick(t, S[1] - 0.3, lambda u: map_part(u).finish(0.6), lambda u: ground_part(u).finish(0.8))

# ------------------------------------------------------------------ 5 ice age (sea level)
@scene("iceage")
def s_iceage(t, S, E, dur):
    cam = (78.0, 15.0, 40.0)
    base = relief_at(cam)
    # sea level: falls in segment 1, stays low in 2, rises in 3
    fall = ease_io(clamp((t - 0.8) / (E[0] - 0.8)))
    rise = ease_io(clamp((t - S[2] - 0.5) / (E[2] - S[2] - 0.5)))
    drop = 0.62 * (fall - rise)
    img = lib.sea_level_overlay(base, drop)
    cool = clamp(fall - rise)
    if cool > 0: img = Image.blend(img, Image.new("RGB", (W, H), (200, 220, 240)), 0.12 * cool)
    F = Frame(img); coast(F, a=0.18)
    # walkers crossing to Sri Lanka in segment 2
    if S[1] < t < S[2] + 1.5 and drop > 0.4:
        p0, p1 = mxy(79.1, 9.6), mxy(80.2, 8.2)
        for k in range(6):
            q = ((t - S[1]) * 0.12 + k * 0.17) % 1
            F.dot(p0[0] + (p1[0] - p0[0]) * q + 3 * math.sin(k), p0[1] + (p1[1] - p0[1]) * q, 3.5, (255, 230, 190))
    sa = fade(t, S[2] + 4.0, 1.2)
    if sa > 0:
        sh = AA(F, (240, 225, 180), sa)
        for k in range(9):
            lo = 79.45 + k * 0.08; la = 9.12 - k * 0.012
            x, y = mxy(lo, la); sh.ell(x, y, 5 - (k % 2), 3)
        sh.done()
    tag(F, t, ("SRI LANKA", "श्रीलंका"), mxy(80.8, 7.6), 1.0, col=WHITE, size=22)
    tag(F, t, ("Joined by land", "ज़मीन से जुड़ा"), mxy(82.6, 10.2), S[1] + 0.8, S[2] + 1.5, col=GOLD, size=24)
    tag(F, t, ("Adam's Bridge / Ram Setu", "एडम्स ब्रिज / राम सेतु"), mxy(83.6, 9.6), S[2] + 4.6, col=(240, 225, 180), size=24,
        sub=("drowned by ~7,000 years ago", "~7,000 साल पहले तक डूबा"))
    # camera: whole peninsula, then close in on the Palk Strait, then ease back a little
    z = 1.0 + 0.45 * ease_io(clamp((t - S[1]) / 3.0)) - 0.15 * ease_io(clamp((t - S[2]) / 3.0))
    px, py = mxy(79.8, 9.0)
    F.img = _zoom(F.img, z, px, py); refresh(F)
    # sea-level gauge
    gx, gy0, gy1 = 160, 560, 960
    a = fade(t, 1.0)
    left_shade(F, 860, 0.9)
    if a > 0:
        bx = AA(F, INK, 0.55 * a); bx.poly([(gx - 70, gy0 - 70), (gx + 230, gy0 - 70), (gx + 230, gy1 + 50), (gx - 70, gy1 + 50)]); bx.done()
        put(F, ("Sea level", "समुद्र तल"), 22, MUTED, (gx - 40, gy0 - 55), a, "l", 600)
        F.d.line((gx, gy0, gx, gy1), fill=mix(INK, MUTED, a), width=2)
        for m in (0, 50, 100, 150):
            y = gy0 + (gy1 - gy0) * m / 150
            F.d.line((gx - 8, y, gx + 8, y), fill=mix(INK, MUTED, a), width=2)
            put(F, f"−{m} m" if m else ("today", "आज"), 18, MUTED, (gx + 18, y - 12), a, "l", 500)
        lvl = drop / 0.62 * 120
        y = gy0 + (gy1 - gy0) * lvl / 150
        wa = AA(F, (90, 160, 230), a); wa.poly([(gx - 6, y), (gx + 6, y), (gx + 6, gy1), (gx - 6, gy1)]); wa.done()
        put(F, f"−{lvl:.0f} m", 26, (150, 200, 255), (gx + 18, y - 14 + (0 if lvl > 12 else 26)), a * clamp(lvl / 10), "l", 700)
    kicker_title(F, t, ("~29,000–19,000 YEARS AGO", "~29,000–19,000 साल पहले"), ("The Ice Age coast", "हिमयुग का तट"),
                 ("So much water froze that the sea fell more than 100 m", "इतना पानी जमा कि समुद्र 100 मीटर से ज़्यादा नीचे गया"),
                 t0=0.3, t1=S[2] - 0.4, width=600)
    kicker_title(F, t, ("THE ICE MELTS", "बर्फ़ पिघलती है"), ("The sea returns", "समुद्र लौट आता है"), t0=S[2] + 0.2, width=600)
    return F.finish(0.5)

def _zoom(img, z, px, py):
    if z <= 1.001: return img
    w, h = W / z, H / z
    x0 = clamp(px - w / 2, 0, W - w); y0 = clamp(py - h / 2, 0, H - h)
    return img.transform((W, H), Image.AFFINE, (w / W, 0, x0, 0, h / H, y0), resample=Image.BILINEAR)

# ------------------------------------------------------------------ 6 thaw
@scene("thaw")
def s_thaw(t, S, E, dur):
    def desert(t):
        g = ease((t - 1.5) / (E[0] - 1.0))
        F = Frame(); F.img.paste(Image.blend(sky((90, 140, 190), (240, 210, 160), (210, 170, 120), 0.6), sky((60, 80, 110), (170, 180, 180), (140, 150, 120), 0.6), 0.6 * g)); refresh(F)
        draw_ridge(F, 31, 700, 120, mix((206, 168, 120), (150, 150, 110), g), 1.0, -t * 3, rough=0.4)
        draw_ridge(F, 32, 820, 110, mix((196, 156, 106), (130, 140, 90), g), 1.0, -t * 6, rough=0.35)
        # clouds and rain
        ca = fade(t, 0.5, 2.0)
        for k in range(6):
            cx = (200 + k * 330 + t * 25) % 2200 - 140
            glow_disc(F, cx, 180 + 40 * math.sin(k), 260, (90, 96, 110), 0.55 * ca, 1.2)
        R = AA(F, (190, 205, 225), 0.45 * ca)
        for k in range(260):
            h = (k * 2654435761) % 1920; v = (k * 40503) % 1080
            y = (v + t * 700) % 900 + 220; x = (h - y * 0.12) % 1920
            R.line([(x, y), (x - 4, y + 22)], 1.2)
        R.done()
        # lake filling in a hollow
        lw = 120 + 520 * g
        lake = AA(F, (70, 130, 170), 0.9); lake.ell(1150, 900, lw, 26 + 30 * g); lake.done()
        sh = AA(F, (190, 220, 235), 0.5 * g); sh.ell(1150 - lw * 0.3, 895, lw * 0.4, 6); sh.done()
        gr = AA(F, (90, 140, 70), g); grass(gr, 400, 1900, 960, 70, t, dens=0.5 + g, grow=g, seed=4); gr.done()
        left_shade(F, 760, 0.7)
        kicker_title(F, t, ("~11,700 YEARS AGO · THE ICE AGE ENDS", "~11,700 साल पहले · हिमयुग का अंत"), ("The monsoon returns", "मानसून लौटता है"),
                     ("Lakes fill parts of the Thar Desert", "थार रेगिस्तान के हिस्सों में झीलें भरती हैं"), t0=0.3, width=600)
        return F
    def valley(t):
        tt = t - S[1]
        F = Frame(); F.img.paste(sky((40, 90, 120), (210, 210, 170), (90, 120, 80), 0.58)); refresh(F)
        sun(F, 1500, 420, 40, 0.7)
        draw_ridge(F, 41, 620, 220, (110, 130, 140), 1.0, -t * 2)
        mist(F, 640, (220, 225, 210), 0.45, t, 6, seed=11)
        L = AA(F, (52, 88, 60))
        for i, x in enumerate(range(-100, 2100, 180)): broadleaf(L, x, 760, 360 + 50 * math.sin(i * 1.4), seed=200 + i, sway=math.sin(t * 0.5 + i))
        L.done()
        G = AA(F, (70, 104, 58)); G.poly([(0, 760), (1920, 740), (1920, 1080), (0, 1080)]); G.done()
        rv = AA(F, (90, 150, 180)); rv.poly([(0, 900), (1920, 860), (1920, 950), (0, 1000)]); rv.done()
        for k in range(8):
            y = 905 + k * 11
            wv = AA(F, (200, 230, 240), 0.35); wv.line([((t * 60 + k * 230) % 2100 - 200, y), ((t * 60 + k * 230) % 2100 - 60, y - 2)], 2); wv.done()
        P = AA(F, (26, 30, 24))
        person(P, 420 + tt * 40, 880, 180, tt * 4, 1.0, "bow", 1)
        person(P, 1240, 915, 170, 0, 0, "spear", -1, crouch=0.35, arm_up=0.3 + 0.3 * max(0, math.sin(tt * 1.6)))
        person(P, 1620 - tt * 25, 860, 160, tt * 3.5, 0.8, "basket", -1)
        P.done()
        tag(F, t, ("hunting", "शिकार"), (420 + tt * 40, 650), S[1] + 0.8, col=CREAM, size=22)
        tag(F, t, ("fishing", "मछली पकड़ना"), (1240, 690), S[1] + 1.6, col=CREAM, size=22)
        tag(F, t, ("gathering", "इकट्ठा करना"), (1620 - tt * 25, 650), S[1] + 2.4, col=CREAM, size=22)
        return F
    return xfade_pick(t, S[1] - 0.3, lambda u: desert(u).finish(0.8), lambda u: valley(u).finish(0.8))

# ------------------------------------------------------------------ 7 painters (Bhimbetka)
def _rock_tex():
    if "rock" in _ash: return _ash["rock"]
    r = np.random.default_rng(12)
    acc = np.zeros((H, W), np.float32)
    for o, amp in ((8, 1), (24, .5), (64, .3), (160, .15)):
        n = r.random((max(2, H * o // W), o)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    yy = np.linspace(0, 1, H)[:, None]
    bands = 0.5 + 0.5 * np.sin(yy * 60 + acc * 4)
    c0 = np.array((120, 82, 58), np.float32); c1 = np.array((176, 128, 92), np.float32)
    img = c0 + (c1 - c0) * (0.6 * acc + 0.4 * bands)[..., None]
    _ash["rock"] = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return _ash["rock"]

def _paintings(F, t, t0, light):
    """Red-ochre figures revealed one by one on the shelter wall."""
    col = mix((60, 30, 20), OCHRE, light)
    items = [("rhino", 700, 400, 170), ("bear", 1060, 360, 120), ("hunt", 1380, 420, 0), ("dance", 900, 640, 0), ("deer", 1500, 640, 110)]
    for k, (kind, x, y, s) in enumerate(items):
        a = fade(t, t0 + k * 1.1, 1.0) * 0.9
        if a <= 0: continue
        L = AA(F, col, a)
        if kind == "rhino": rhino(L, x, y, s, 0)
        elif kind == "bear":
            L.poly(ellpts(x, y - s * 0.45, s * 0.45, s * 0.28)); L.ell(x + s * 0.48, y - s * 0.55, s * 0.16, s * 0.13)
            for dx in (-0.3, -0.1, 0.15, 0.32): L.line([(x + dx * s, y - s * 0.3), (x + dx * s, y)], s * 0.08)
        elif kind == "deer":
            from vengine.lib import indohyus
            indohyus(L, x, y, s * 1.4, 1.0)
            L.line([(x + s * 0.6, y - s * 0.95), (x + s * 0.75, y - s * 1.2), (x + s * 0.9, y - s * 1.25)], 3)
        elif kind == "hunt":
            for j in range(3):
                hx = x + j * 70
                L.ell(hx, y - 92, 9); L.line([(hx, y - 82), (hx, y - 40)], 5)
                L.line([(hx, y - 40), (hx - 16, y)], 4); L.line([(hx, y - 40), (hx + 16, y)], 4)
                L.line([(hx, y - 72), (hx + 24, y - 60)], 4); L.d.arc([2 * (hx + 14), 2 * (y - 100), 2 * (hx + 44), 2 * (y - 30)], -70, 70, fill=255, width=6)
        elif kind == "dance":
            for j in range(5):
                hx = x + j * 56; bob = 6 * math.sin(t * 2 + j)
                L.ell(hx, y - 92 + bob, 9); L.line([(hx, y - 82 + bob), (hx, y - 40)], 5)
                L.line([(hx, y - 40), (hx - 14, y)], 4); L.line([(hx, y - 40), (hx + 14, y)], 4)
                L.line([(hx - 28, y - 64), (hx, y - 74 + bob), (hx + 28, y - 64)], 4)
        L.done()

@scene("painters")
def s_painters(t, S, E, dur):
    F = Frame(_rock_tex().copy())
    fl = 0.78 + 0.22 * math.sin(t * 8.3) * math.sin(t * 3.1 + 1)
    # darkness, lit by the fire from the lower left
    yy, xx = None, None
    dark = Image.new("L", (W // 4, H // 4), 0); dd = ImageDraw.Draw(dark)
    dd.ellipse((-140 + 6 * fl, 120, 380, 560), fill=255)
    dark = dark.filter(ImageFilter.GaussianBlur(60)).resize((W, H), Image.BILINEAR)
    shade = Image.new("RGB", (W, H), (12, 8, 8))
    lit = Image.composite(F.img, shade, dark.point(lambda v: int(70 + v * (0.72 + 0.28 * fl))))
    F.img = Image.blend(lit, F.img, 0.25); refresh(F)
    _paintings(F, t, 1.0, 0.75 + 0.25 * fl)
    # overhang and floor
    top = AA(F, (22, 14, 12)); top.poly([(0, 0), (1920, 0), (1920, 150)] + [(x, 150 + 60 * math.sin(x * 0.004) + 30 * math.sin(x * 0.013)) for x in range(1920, -1, -40)]); top.done()
    fl_ = AA(F, (34, 22, 18)); fl_.poly([(0, 900), (1920, 880), (1920, 1080), (0, 1080)]); fl_.done()
    fx, fy = 260, 930
    flame(F, fx, fy, 70, t)
    particles(F, -t, 40, (255, 200, 120), 0.8, area=(fx - 80, 420, fx + 80, fy), speed=(60, 120), size=(1.2, 2.4), seed=8, drift=14)
    # the painter
    P = AA(F, (16, 10, 10))
    reach = 0.55 + 0.25 * math.sin(t * 1.3)
    person(P, 560, 905, 330, 0, 0, None, 1, arm_up=reach)
    P.done()
    years_badge(F, 10000, fade(t, 1.0))
    bottom_shade(F, 300, 0.7)
    put(F, ("BHIMBETKA, MADHYA PRADESH", "भीमबेटका, मध्य प्रदेश"), 26 if LANG == "en" else 29, AMBER, (110, 930), fade(t, 0.4), "l", 700, track=4)
    put(F, ("Paintings on the shelter walls", "चट्टानों की दीवारों पर चित्र"), 50, WHITE, (110, 975), fade(t, 0.6), "l", 700, True)
    tag(F, t, ("UNESCO World Heritage Site", "यूनेस्को विश्व धरोहर"), (1700, 960), S[1] + 0.4, col=GOLD, size=24,
        sub=("750+ rock shelters", "750 से ज़्यादा चट्टानी आश्रय"))
    return F.finish(0.9)

# ------------------------------------------------------------------ 8 farmers
def _goat(L, x, y, s, ph):
    quad(L, x, y, s, ph, body=(0.3, 0.13), leg=0.3, legw=0.04, neck=((0.24, -0.08), (0.36, -0.2)), head=(0.1, 0.05, 0.6),
         tail=((-0.28, -0.08), (-0.32, -0.12), (-0.33, -0.14)), tailw=(0.03, 0.01))

def _barley(L, x0, x1, y, h, t, seed=5, ripe=1.0):
    r = np.random.default_rng(seed)
    for x in r.uniform(x0, x1, int((x1 - x0) / 6)):
        hh = h * r.uniform(0.7, 1.0); b = math.sin(t * 1.4 + x * 0.013) * hh * 0.12 + hh * 0.05
        tip = (x + b, y - hh)
        L.line([(x, y), (x + b * 0.4, y - hh * 0.5), tip], 1.6)
        L.poly(ellpts(tip[0] + 2, tip[1] - 8, 3.2, 10, rot=0.2 + b * 0.01))

@scene("farmers")
def s_farmers(t, S, E, dur):
    def village(t, n_extra=0.0):
        F = Frame(); F.img.paste(sky((70, 120, 170), (240, 214, 170), (190, 160, 110), 0.58)); refresh(F)
        sun(F, 1550, 380, 44, 0.8)
        draw_ridge(F, 51, 600, 220, (150, 120, 100), 1.0, -t * 2, rough=0.55)
        draw_ridge(F, 52, 700, 120, (170, 140, 104), 1.0, -t * 4, rough=0.45)
        G = AA(F, (176, 150, 100)); G.poly([(0, 720), (1920, 700), (1920, 1080), (0, 1080)]); G.done()
        houses = [(820, 760), (900, 770), (990, 756), (1080, 768), (760, 790), (950, 800), (1140, 790), (1230, 770), (680, 770), (1320, 790),
                  (600, 800), (1400, 772), (1060, 820), (860, 830), (1220, 826), (520, 780), (1480, 800), (700, 836), (1340, 840), (1560, 780)]
        nh = int(6 + n_extra * (len(houses) - 6))
        M = AA(F, (160, 112, 76)); R = AA(F, (120, 84, 58))
        for k, (x, y) in enumerate(sorted(houses[:nh], key=lambda p: p[1])):
            w = 60 + (k * 13) % 30; h = 40 + (k * 7) % 16
            mudhouse(M, x, y, w, h); R.poly([(x - 4, y - h), (x + w + 4, y - h), (x + w, y - h - 8), (x, y - h - 8)])
        M.done(); R.done()
        for k in range(max(2, nh // 4)):                       # cooking smoke
            x, y = houses[k * 3 % nh]
            for j in range(5):
                q = ((t * 0.3 + j * 0.2) % 1)
                glow_disc(F, x + 30 + 20 * q + 6 * math.sin(t + j), y - 50 - 160 * q, 14 + 30 * q, (200, 196, 190), 0.25 * (1 - q), 1.3)
        A = AA(F, (60, 46, 36))
        for k, (x0, y0) in enumerate(((300, 860), (400, 880), (1600, 870), (1700, 890), (1500, 900))):
            _goat(A, x0 + math.sin(t * 0.4 + k) * 30, y0, 90, t * 2 + k)
        A.done()
        B = AA(F, (196, 170, 96)); _barley(B, 0, 1920, 1080, 150, t, ripe=1.0); B.done()
        P = AA(F, (40, 30, 24))
        person(P, 980, 1000, 230, 0, 0, "sickle", -1, crouch=0.45, arm_up=0.2 + 0.25 * abs(math.sin(t * 2)))
        P.done()
        return F
    def paddy(t):
        F = Frame(); F.img.paste(sky((90, 140, 180), (230, 225, 200), (150, 170, 140), 0.5)); refresh(F)
        L = AA(F, (70, 110, 70))
        for i, x in enumerate(range(-100, 2100, 160)): palm(L, x, 560, 260 + 40 * math.sin(i), math.sin(t * 0.6 + i))
        L.done()
        wa = AA(F, (150, 180, 190)); wa.poly([(0, 560), (1920, 560), (1920, 1080), (0, 1080)]); wa.done()
        for row in range(9):
            y = 590 + row ** 1.6 * 9
            s = 0.4 + row * 0.12
            R = AA(F, (70, 140, 60))
            for x in range(-20, 1960, int(46 * s) + 8):
                b = math.sin(t * 1.2 + x * 0.02) * 4 * s
                for dx in (-4, 0, 4):
                    R.line([(x + dx * s, y), (x + dx * s * 2.2 + b, y - 30 * s)], 1.6 * s)
            R.done()
        P = AA(F, (40, 36, 30))
        person(P, 1300, 900, 220, 0, 0, None, -1, crouch=0.8, arm_up=0.1)
        P.done()
        return F
    def labels(F, t):
        left_shade(F, 820, 0.8)
        kicker_title(F, t, ("MEHRGARH, PRESENT-DAY PAKISTAN", "मेहरगढ़, आज का पाकिस्तान"), ("The first farmers", "पहले किसान"),
                     ("Barley, wheat, sheep and goats", "जौ, गेहूँ, भेड़ और बकरियाँ"), t0=0.3, t1=S[1] - 0.5, width=600)
        tag(F, t, ("Often dated ~9,000 years ago", "अक्सर ~9,000 साल पुराना माना जाता है"), (110, 560), 2.0, S[1] - 0.5, col=GOLD, anchor="l", size=26,
            sub=("new tests suggest it may be younger", "नई जाँच: शायद इससे नया"))
        kicker_title(F, t, ("THE GANGA PLAIN", "गंगा का मैदान"), ("Early rice", "शुरुआती चावल"),
                     ("Farmed or gathered wild? Still debated", "खेती या जंगली? बहस जारी"), t0=S[1] + 0.2, t1=S[2] - 0.5, width=600)
        kicker_title(F, t, ("THOUSANDS OF YEARS", "हज़ारों साल"), ("Villages grow", "गाँव बढ़ते हैं"), t0=S[2] + 0.2, width=600)
    def a(t): F = village(t); labels(F, t); return F.finish(0.8)
    def b(t): F = paddy(t); labels(F, t); return F.finish(0.8)
    def c(t): F = village(t, ease_io((t - S[2]) / (E[2] - S[2] + 1))); labels(F, t); return F.finish(0.8)
    if t < S[2] - 0.75: return xfade_pick(t, S[1] - 0.3, a, b)
    return xfade_pick(t, S[2] - 0.3, b, c)

# ------------------------------------------------------------------ 9 cities
CITIES = [(("Mohenjo-daro", "मोहनजोदड़ो"), 68.14, 27.33), (("Harappa", "हड़प्पा"), 72.86, 30.63),
          (("Rakhigarhi", "राखीगढ़ी"), 76.11, 29.29), (("Dholavira", "धोलावीरा"), 70.21, 23.89)]
IVC = [(66, 25), (67.5, 28.5), (69.5, 31.5), (71.5, 33.8), (74.5, 33.0), (77.5, 30.8), (78.2, 28.4), (75.5, 26.6), (73.4, 24.2),
       (73.0, 21.2), (70.3, 21.0), (68.5, 23.0)]
HAKRA = [(77.2, 30.9), (76.2, 30.1), (75.2, 29.65), (74.2, 29.45), (73.2, 29.15), (72.2, 28.8), (71.2, 28.3), (70.4, 27.8), (69.6, 27.0)]

def _sites(n=320, seed=3):
    from matplotlib.path import Path as MP
    r = np.random.default_rng(seed)
    poly = MP(IVC); out = []
    while len(out) < n:
        lo, la = r.uniform(66, 78.5), r.uniform(20.5, 34)
        if poly.contains_point((lo, la)): out.append((lo, la, r.uniform(0, 1)))
    return out
SITES = _sites()
MAPCAM = (73.0, 26.5, 52.0)

def site_map(F, t, grow, fade_west=0.0, east=0.0):
    for lo, la, k in SITES:
        a = clamp((grow - k) * 6)
        if a <= 0: continue
        w = clamp(fade_west * 1.4 - (lo - 66) / 14 * 0.5 - k * 0.3)
        x, y = mxy(lo, la)
        F.dot(x, y, 2.6, mix((40, 30, 20), mix((255, 200, 120), (110, 90, 70), w), a * (1 - 0.7 * w)))
    if east > 0:
        r = np.random.default_rng(9)
        for k in range(120):
            lo, la = r.uniform(76.5, 83), r.uniform(24.5, 30.5)
            a = clamp((east - k / 120) * 5)
            if a > 0:
                x, y = mxy(lo, la); F.dot(x, y, 2.6, mix((40, 30, 20), (150, 230, 150), a))

def _iso(gx, gy, z, ox=1150, oy=300, cw=40, ch=20, hz=1.0):
    return (ox + (gx - gy) * cw, oy + (gx + gy) * ch - z * hz)

def city_iso(F, t, build, water, dry=0.0, decay=0.0):
    """Planned brick city on a grid, built up by `build` 0..1; reservoir filled by `water`."""
    S2 = 2
    img = Image.new("RGBA", (W * S2, H * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    def P(*pts): return [(x * S2, y * S2) for x, y in pts]
    ground = mix((176, 150, 104), (200, 176, 130), dry)
    d.polygon(P(_iso(-2, -2, 0), _iso(16, -2, 0), _iso(16, 14, 0), _iso(-2, 14, 0)), fill=ground + (255,))
    # reservoir (south-east)
    rx0, ry0, rx1, ry1, depth = 12.2, 1, 15.6, 11, 26
    d.polygon(P(_iso(rx0, ry0, 0), _iso(rx1, ry0, 0), _iso(rx1, ry1, 0), _iso(rx0, ry1, 0)), fill=(120, 96, 70, 255))
    d.polygon(P(_iso(rx0, ry0, -depth), _iso(rx1, ry0, -depth), _iso(rx1, ry1, -depth), _iso(rx0, ry1, -depth)), fill=(96, 78, 58, 255))
    if water > 0:
        wl = -depth + depth * 0.85 * water
        d.polygon(P(_iso(rx0, ry0, wl), _iso(rx1, ry0, wl), _iso(rx1, ry1, wl), _iso(rx0, ry1, wl)), fill=(70, 130, 170, 235))
        for k in range(6):
            q = (t * 0.25 + k / 6) % 1
            a0 = _iso(rx0 + 0.3, ry0 + q * (ry1 - ry0), wl); a1 = _iso(rx1 - 0.3, ry0 + q * (ry1 - ry0), wl)
            d.line(P(a0, a1), fill=(200, 230, 245, 90), width=3)
    # streets: main N-S and E-W avenues with drains
    for gx in (3.9, 7.9):
        d.line(P(_iso(gx, -1.5, 0), _iso(gx, 13.5, 0)), fill=(110, 150, 190, int(200 * build * (1 - dry))), width=4)
    for gy in (3.9, 7.9):
        d.line(P(_iso(-1.5, gy, 0), _iso(11.5, gy, 0)), fill=(110, 150, 190, int(200 * build * (1 - dry))), width=4)
    blocks = []
    for bx in range(0, 11, 4):
        for by in range(0, 12, 4):
            for i in range(2):
                for j in range(2):
                    blocks.append((bx + i * 1.75, by + j * 1.75, 1.5, 1.5, 24 + ((bx * 7 + by * 3 + i * 5 + j) % 4) * 8))
    blocks.append((-1.5, -1.5, 3.2, 3.2, 70))      # citadel
    blocks.sort(key=lambda b: b[0] + b[1])
    nb = len(blocks)
    for k, (gx, gy, w, dd_, h) in enumerate(blocks):
        g = clamp(build * nb * 1.1 - (gx + gy) / 20 * nb * 0.9 - k * 0.15)
        if g <= 0: continue
        hh = h * g * (1 - 0.6 * decay * ((k * 37) % 10) / 10)
        base = mix(BRICK, (190, 160, 120), dry)
        top = mix(base, (230, 200, 160), 0.4); left = mix(base, (0, 0, 0), 0.18); right = mix(base, (0, 0, 0), 0.36)
        a, b, c, e = _iso(gx, gy, hh), _iso(gx + w, gy, hh), _iso(gx + w, gy + dd_, hh), _iso(gx, gy + dd_, hh)
        b0, c0, e0 = _iso(gx + w, gy, 0), _iso(gx + w, gy + dd_, 0), _iso(gx, gy + dd_, 0)
        d.polygon(P(e, c, c0, e0), fill=left + (255,))
        d.polygon(P(b, c, c0, b0), fill=right + (255,))
        d.polygon(P(a, b, c, e), fill=top + (255,))
    layer = img.resize((W, H), Image.LANCZOS)
    F.img.paste(layer, (0, 0), layer); refresh(F)

@scene("cities")
def s_cities(t, S, E, dur):
    def map_part(t, hakra=0.0):
        F = Frame(relief_at(MAPCAM)); coast(F)
        river_path("indus", 1.0, F, (120, 180, 240), 3.0)
        g = ease((t - 0.5) / (E[0] - 1.0)) if hakra == 0 else 1.0
        site_map(F, t, g)
        for (nm, lo, la), k in zip(CITIES, range(4)):
            x, y = mxy(lo, la)
            ta = 1.0 + k * 1.8 if hakra == 0 else -1
            a = fade(t, ta)
            if a > 0:
                glow_disc(F, x, y, 40, (255, 220, 150), 0.4 * a); F.dot(x, y, 6, (255, 240, 210))
                tag(F, t, nm, (x + (80 if lo < 75 else -10), y - 34), ta, col=WHITE, size=22)
        if hakra > 0:
            pts = [mxy(lo, la) for lo, la in HAKRA]
            n = max(2, int(len(pts) * hakra))
            Lh = AA(F, (150, 200, 240))
            sm = []
            for i in range(len(pts[:n]) - 1):
                for q in np.linspace(0, 1, 8, endpoint=False): sm.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q))
            for k in range(0, len(sm) - 1, 2): Lh.line(sm[k:k + 2], 4)
            Lh.done()
            tag(F, t, ("Ghaggar-Hakra", "घग्गर-हाकरा"), mxy(74.8, 26.6), S[2] + 1.0, col=(170, 215, 255), size=24,
                sub=("a seasonal river by Harappan times (2017 study)", "हड़प्पा काल तक मौसमी नदी (2017 का अध्ययन)"))
            tag(F, t, ("linked by many with the Sarasvati", "कई लोग इसे सरस्वती से जोड़ते हैं"), mxy(79.6, 32.8), S[2] + 4.5, col=GOLD, size=22)
        left_shade(F, 860, 0.9)
        if hakra == 0:
            kicker_title(F, t, ("~4,600 YEARS AGO", "~4,600 साल पहले"), ("The Indus Valley Civilisation", "सिंधु घाटी सभ्यता"),
                         ("Over 2,600 known sites", "2,600 से ज़्यादा ज्ञात स्थल"), t0=0.3, width=600)
        else:
            kicker_title(F, t, ("RIVERS AND CITIES", "नदियाँ और शहर"), ("A river that changed course", "एक नदी जिसने रास्ता बदला"), t0=S[2] + 0.2, width=600)
        return F
    def city_part(t):
        tt = t - S[1]
        F = Frame(); F.img.paste(sky((80, 130, 180), (235, 215, 180), (200, 170, 120), 0.5)); refresh(F)
        city_iso(F, t, ease_io(tt / 6.0), ease_io((tt - 4.0) / 6.0))
        if 3.5 < tt < 12:
            particles(F, t, 120, (200, 220, 240), 0.5 * clamp((tt - 3.5) / 1.5) * clamp((12 - tt) / 1.5), area=(800, 0, 1920, 700), speed=(500, 700), size=(1, 1.6), seed=21, drift=2)
        tag(F, t, ("Dholavira, Rann of Kutch", "धोलावीरा, कच्छ का रण"), (1500, 900), S[1] + 0.6, col=CREAM, size=26,
            sub=("UNESCO World Heritage (2021)", "यूनेस्को विश्व धरोहर (2021)"))
        tag(F, t, ("reservoir", "जलाशय"), _iso(14, 6, 10), S[1] + 6.0, col=(170, 215, 255), size=22)
        tag(F, t, ("drains along the streets", "सड़कों के साथ नालियाँ"), _iso(3.9, 12.5, 0), S[1] + 2.5, col=(170, 215, 255), size=22)
        left_shade(F, 760, 0.85)
        kicker_title(F, t, ("PLANNED CITIES", "योजनाबद्ध शहर"), ("Every drop of rain saved", "बारिश की हर बूँद बचाई"),
                     ("Grid streets, drains, reservoirs and dams", "सीधी सड़कें, नालियाँ, जलाशय और बाँध"), t0=S[1] + 0.2, width=560)
        return F
    if t < S[2] - 0.75:
        return xfade_pick(t, S[1] - 0.3, lambda u: map_part(u).finish(0.6), lambda u: city_part(u).finish(0.6))
    return xfade_pick(t, S[2] - 0.3, lambda u: city_part(u).finish(0.6),
                      lambda u: map_part(u, ease_io(clamp((u - S[2]) / 4.0))).finish(0.6))

# ------------------------------------------------------------------ 10 decline
@scene("decline")
def s_decline(t, S, E, dur):
    def cave(t):
        F = Frame(Image.new("RGB", (W, H), (14, 12, 14)))
        rock = AA(F, (48, 40, 38)); rock.poly([(0, 0), (1920, 0), (1920, 200)] + [(x, 200 + 50 * math.sin(x * 0.006)) for x in range(1920, -1, -40)]); rock.done()
        fl = AA(F, (44, 36, 34)); fl.poly([(0, 900), (1920, 880), (1920, 1080), (0, 1080)]); fl.done()
        glow_disc(F, 760, 600, 520, (120, 110, 100), 0.25)
        # stalagmite with growth bands
        g = 0.3 + 0.7 * ease((t - 0.3) / 5.0)
        hgt = 520 * g; x0 = 760
        for k in range(int(26 * g)):
            y = 900 - k * 20
            w = 70 * (1 - k / 30) + 10
            c = mix((150, 140, 128), (205, 195, 180), (k % 3) / 2)
            if 13 <= k <= 15: c = (180, 140, 110)
            L = AA(F, c); L.poly([(x0 - w, y), (x0 + w, y), (x0 + w * 0.92, y - 21), (x0 - w * 0.92, y - 21)]); L.done()
        dr = AA(F, (170, 200, 230), 0.8); dr.ell(x0, 900 - hgt - 40 - ((t * 120) % 200), 4, 6); dr.done()
        # monsoon-strength line, 8,000 years ago to today
        ca = fade(t, 2.0, 1.0)
        cx0, cx1, cy0 = 1120, 1820, 520
        if ca > 0:
            F.d.line((cx0, cy0 + 160, cx1, cy0 + 160), fill=mix(INK, MUTED, ca), width=2)
            for yrs in (8000, 6000, 4000, 2000):
                x = cx0 + (cx1 - cx0) * (8000 - yrs) / 8000
                put(F, f"{yrs:,}", 18, MUTED, (x, cy0 + 172), ca, "c", 500)
            put(F, ("years ago", "साल पहले"), 18, MUTED, (cx1, cy0 + 200), ca, "r", 500)
            pts = []
            for i in range(160):
                yrs = 8000 - i * 50
                v = 0.6 - 0.15 * (8000 - yrs) / 8000 + 0.025 * math.sin(i * 0.23) + 0.012 * math.sin(i * 0.71)
                if 4300 > yrs > 3900: v -= 0.28 * math.sin(math.pi * (4300 - yrs) / 400)
                pts.append((cx0 + (cx1 - cx0) * i / 160, cy0 + 150 - v * 220))
            n = max(2, int(len(pts) * ease((t - 2.2) / 4.0)))
            L = AA(F, (120, 190, 255), ca); L.line(pts[:n], 3); L.done()
            xx = cx0 + (cx1 - cx0) * (8000 - 4200) / 8000
            a2 = fade(t, 5.5)
            if a2 > 0:
                F.d.line((xx, cy0 - 60, xx, cy0 + 160), fill=mix(INK, GOLD, a2), width=2)
                tag(F, t, ("4,200 years ago: weaker monsoon", "4,200 साल पहले: कमज़ोर मानसून"), (xx, cy0 - 100), 5.5, col=GOLD, size=22)
            put(F, ("monsoon strength (illustrative)", "मानसून की ताक़त (सांकेतिक)"), 20, MUTED, (cx0, cy0 - 150), ca, "l", 500)
        tag(F, t, ("Mawmluh Cave, Meghalaya", "मावमलुह गुफ़ा, मेघालय"), (760, 990), 1.0, col=CREAM, size=24,
            sub=("its record names the Meghalayan Age", "इसका रिकॉर्ड मेघालयन युग का नाम बना"))
        left_shade(F, 620, 0.7)
        kicker_title(F, t, ("~4,200 YEARS AGO", "~4,200 साल पहले"), ("The climate turns", "जलवायु करवट लेती है"), t0=0.3, width=520)
        return F
    def dry_city(t):
        tt = t - S[1]
        F = Frame(); F.img.paste(sky((150, 150, 140), (230, 200, 150), (210, 170, 120), 0.5)); refresh(F)
        sun(F, 1600, 300, 60, 0.9, col=(255, 240, 210), halo=(255, 190, 120))
        dr = ease_io(tt / 8.0)
        city_iso(F, t, 1.0, 1.0 - dr, dry=dr, decay=dr)
        for k in range(30):                                  # cracks in the ground
            r = np.random.default_rng(k)
            x, y = r.uniform(300, 1900), r.uniform(800, 1060)
            if dr > 0.3:
                C = AA(F, (120, 96, 70), (dr - 0.3) * 1.4)
                C.line([(x, y), (x + r.uniform(-40, 40), y + r.uniform(-10, 10)), (x + r.uniform(-60, 60), y + r.uniform(-14, 14))], 1.6); C.done()
        mist(F, 860, (220, 190, 150), 0.5 * dr, t, 30, seed=14)
        particles(F, t, 90, (230, 200, 160), 0.6 * dr, area=(0, 300, W, H), speed=(5, 15), size=(1, 2.5), seed=31, drift=60)
        left_shade(F, 900, 0.9)
        kicker_title(F, t, ("DROUGHTS", "सूखा"), ("The cities empty", "शहर खाली होने लगे"),
                     ("How much was climate alone? Still debated", "अकेली जलवायु कितनी ज़िम्मेदार? बहस जारी"), t0=S[1] + 0.2, width=560)
        return F
    def move_east(t):
        F = Frame(relief_at(MAPCAM)); coast(F)
        river_path("indus", 1.0, F, (120, 180, 240), 3.0); river_path("ganga", 1.0, F, (120, 180, 240), 3.0)
        p = ease_io(clamp((t - S[2]) / 6.0))
        site_map(F, t, 1.0, fade_west=p, east=p)
        if p > 0.2:
            a0, a1 = mxy(72.5, 28.5), mxy(79.5, 27.8)
            L = AA(F, (150, 230, 150), clamp((p - 0.2) * 2))
            L.line(bez(a0, ((a0[0] + a1[0]) / 2, a0[1] - 80), a1, 20), 5); L.done()
        left_shade(F, 860, 0.9)
        kicker_title(F, t, ("~3,500 YEARS AGO", "~3,500 साल पहले"), ("The urban age ends", "शहरी दौर का अंत"),
                     ("Many people move east, into villages", "बहुत से लोग पूर्व के गाँवों में बसते हैं"), t0=S[2] + 0.2, width=600)
        return F
    if t < S[2] - 0.75:
        return xfade_pick(t, S[1] - 0.3, lambda u: cave(u).finish(0.7), lambda u: dry_city(u).finish(0.6))
    return xfade_pick(t, S[2] - 0.3, lambda u: dry_city(u).finish(0.6), lambda u: move_east(u).finish(0.6))

# ------------------------------------------------------------------ 11 close
@scene("close")
def s_close(t, S, E, dur):
    F = globe_bg(t)
    c = GV.cam_path(t, [(0, gcam(18, 66, 470, cx=1380)), (dur, gcam(22, 80, 500, cx=1400))])
    draw_globe(F, c, {"tint": dict(NEUTRAL, india=(214, 168, 90))})
    left_shade(F, 860, 0.9)
    kicker_title(F, t, ("ICE, SEA AND MONSOON", "बर्फ़, समुद्र और मानसून"), ("Shaped by the land", "धरती ने गढ़ा"), t0=0.3, width=640)
    items = [("Arrived ~50,000+ years ago", "~50,000+ साल पहले आगमन"), ("Survived Toba", "टोबा झेला"),
             ("Walked to Sri Lanka", "पैदल श्रीलंका पहुँचे"), ("Painted Bhimbetka", "भीमबेटका में चित्र"),
             ("Farmed, then built cities", "खेती, फिर शहर"), ("Moved with the monsoon", "मानसून के साथ बदले")]
    for k, txt in enumerate(items):
        tag(F, t, txt, (110 + (k % 2) * 400, 470 + (k // 2) * 84), 1.0 + k * 0.7, S[1] - 0.2, col=(CREAM if k % 2 else GOLD), anchor="l", size=24)
    put(F, ("The story continues.", "यह कहानी जारी है।"), 58, WHITE, (110, 520), fade(t, S[1] + 1.5, 1.2), w=700, disp=True, glow=4)
    return F.finish(0.8)

# ------------------------------------------------------------------ end card
@scene("end")
def s_end(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), INK))
    a = fade(t, 0.2)
    put(F, ("Dates are approximate; several are still debated.", "तारीख़ें अनुमानित हैं; कई पर अब भी बहस जारी है।"), 38, WHITE, (W / 2, 300), a, "c", 600)
    put(F, ("Key sources", "मुख्य स्रोत"), 26, GOLD, (W / 2, 420), a, "c", 700, track=4)
    src = ["Clarkson et al. 2020, Nature Communications (Dhaba)  ·  Kerdoncuff et al. 2025, Cell (Indian genomes)",
           "Dubey et al. 2022, Quaternary Research (Ramasetu region)  ·  UNESCO: Bhimbetka, Dholavira",
           "Mehrgarh: Jarrige; new dating by Mutin & Zazzo  ·  Lahuradewa: Tewari et al.",
           "Singh et al. 2017, Nature Communications (Ghaggar-Hakra)  ·  Giosan et al. 2012, PNAS",
           "Giesche et al. 2019, Climate of the Past  ·  Walker et al. 2018 (Meghalayan Age)"]
    for k, s in enumerate(src):
        EN.put(F, s, fnt(24, 500, lang="en"), MUTED, (W / 2, 470 + k * 42), a, "c")
    put(F, ("Animation is illustrative; people and animals are stylized.", "एनीमेशन सांकेतिक है; लोग और जीव कलात्मक चित्रण हैं।"), 26, MUTED, (W / 2, 740), a, "c", 500)
    return F.finish(0)
