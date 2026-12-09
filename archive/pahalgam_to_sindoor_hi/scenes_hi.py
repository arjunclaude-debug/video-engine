"""Hindi version, per India's official account. Reuses the English documentary's drawing helpers."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "/home/claude/sindoor")
import engine, mapviz
import scenes as S0
from engine import Frame, clamp, ease, ease_io, mix, scale, fade, wrap
from mapviz import Cam, cam_path, W, H

# ------------------------------------------------------------------ Hindi fonts (RAQM shaping)
HF = "/home/claude/sindoor_hi/fonts/NotoSansDevanagari.ttf"
SF = "/home/claude/veda/fonts/NotoSerifDevanagari.ttf"
_hc = {}
def hfont(kind, size, w=None):
    k = (kind, size, w)
    if k in _hc: return _hc[k]
    serif = kind in ("serif", "italic")
    f = ImageFont.truetype(SF if serif else HF, size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([w or 500, 100])
    _hc[k] = f
    return f
S0.efont = hfont

def _has_deva(s): return any("ऀ" <= ch <= "ॿ" for ch in s)
_put = engine.put
def put(F, text, fnt, col, xy, a=1.0, anchor="l", glow=0.0, spacing=0, dy=0.0):
    _put(F, text, fnt, col, xy, a, anchor, glow, 0 if _has_deva(text) else spacing, dy)
S0.put = put

def T(size, w=600): return hfont("sans", size, w)
def TS(size, w=500): return hfont("serif", size, w)

# ------------------------------------------------------------------ India point-of-view map (Natural Earth, 10m, decimated)
def _load_ind():
    import shapefile
    r = shapefile.Reader("/home/claude/sindoor_hi/data/ind")
    out = []
    for sr in r.iterShapeRecords():
        name = sr.record["NAME"]
        shp = sr.shape
        bb = shp.bbox
        if bb[2] < 40 or bb[0] > 110 or bb[3] < 0 or bb[1] > 50: continue
        parts = list(shp.parts) + [len(shp.points)]
        rings = []
        for a, b in zip(parts, parts[1:]):
            pts = shp.points[a:b]
            if len(pts) < 4: continue
            keep = [pts[0]]
            for p in pts[1:]:
                if abs(p[0] - keep[-1][0]) + abs(p[1] - keep[-1][1]) > 0.04: keep.append(p)
            if len(keep) >= 4: rings.append(np.array(keep))
        if rings: out.append((name, rings))
    return out
mapviz.COUNTRIES = _load_ind()

BG = S0.BG; WHITE = S0.WHITE; MUTED = S0.MUTED; AMBER = S0.AMBER; RED = S0.RED; VERM = S0.VERM
CANDLE = S0.CANDLE; BLUE = S0.BLUE; TEAL = S0.TEAL
SAFFRON = (255, 153, 51); IGREEN = (19, 136, 8)
map_frame, finish, marker, card, clock, stamp, counter = S0.map_frame, S0.finish, S0.marker, S0.card, S0.clock, S0.stamp, S0.counter

def kicker(F, t, s, col, x=110, y=100, start=0.0):
    put(F, s, T(30, 700), col, (x, y), fade(t, start, 0.6))

def caption(F, t, kick, line, start, end=None, x=110, y=890, kcol=AMBER, width=1300):
    a = fade(t, start, 0.6, end)
    if a <= 0: return
    F.d.rectangle((x - 30, y - 56, x - 24, y + 80), fill=scale(kcol, a))
    put(F, kick, T(28, 700), kcol, (x, y - 58), a)
    yy = y - 8
    for ln in wrap(line, T(40, 500), width):
        put(F, ln, T(40, 500), WHITE, (x, yy), a, dy=(1 - a) * 8); yy += 56

def datecard(F, t, s, start, end=None):
    a = fade(t, start, 0.6, end)
    if a <= 0: return
    put(F, s, T(32, 700), WHITE, (1810, 90), a, anchor="r")
    F.d.rectangle((1810 - 6, 150, 1810, 156), fill=scale(SAFFRON, a))

def disclaimer(F, a=1.0):
    put(F, "मानचित्र: भारत के आधिकारिक दृष्टिकोण के अनुसार (सांकेतिक)", T(20, 500), (110, 116, 130), (1810, 1032), a * 0.9, anchor="r")

def tricolor(F, a, y=1072):
    if a <= 0: return
    for i, c in enumerate((SAFFRON, (235, 235, 235), IGREEN)):
        F.d.rectangle((i * W / 3, y, (i + 1) * W / 3, H), fill=scale(c, a * 0.85))

# ------------------------------------------------------------------ scenes
def s_meadow(t, S, E, dur):
    F = S0.meadow(t, drift=t * 0.6)
    put(F, "बैसरन घाटी · पहलगाम", T(40, 700), WHITE, (110, 90), fade(t, 1.0, 1.0))
    put(F, "जम्मू-कश्मीर, भारत", TS(36, 500), MUTED, (110, 150), fade(t, 1.6, 1.0))
    datecard(F, t, "22 अप्रैल 2025", S[1] + 0.5)
    return finish(F)

def s_title(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    put(F, "पहलगाम से", T(110, 700), WHITE, (W / 2, 290), fade(t, 0.3, 1.0), anchor="c", glow=3)
    put(F, "ऑपरेशन सिंदूर", T(140, 800), VERM, (W / 2, 450), fade(t, 1.0, 1.0), anchor="c", glow=5)
    F.d.line((W / 2 - 260, 690, W / 2 + 260, 690), fill=scale(SAFFRON, fade(t, 1.6, 1)), width=3)
    put(F, "हमला, भारत का जवाब, और चार दिन का संघर्ष", TS(44, 500), MUTED, (W / 2, 720), fade(t, 2.0, 1.0), anchor="c")
    tricolor(F, fade(t, 1.6, 1))
    return finish(F)

def s_context(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(76, 26.5, 34)), (S[0] + 5, Cam(76, 26.5, 34)), (S[1] - 0.5, Cam(74.9, 34.2, 120)), (S[1] + 5, Cam(75.0, 34.2, 210))])
    F = map_frame(cam, loc=fade(t, S[0] + 6, 1.2), t=t)
    za = 1 - fade(t, S[0] + 5, 1.0)
    for name, lon, lat in (("भारत", 79, 22), ("पाकिस्तान", 69, 28.5), ("चीन", 88, 33), ("अफ़ग़ानिस्तान", 65.5, 33.5)):
        x, y = cam.xy(lon, lat)
        put(F, name, T(34, 700), MUTED, (x, y), za, anchor="c")
    ka = fade(t, 1.5, 1.0, S[1] + 4)
    x, y = cam.xy(76.2, 35.6)
    put(F, "जम्मू और कश्मीर", T(38, 700), SAFFRON, (x, y - 10), ka, anchor="c")
    put(F, "भारत का अभिन्न अंग", TS(34, 600), WHITE, (x, y + 46), ka * fade(t, 2.5, 1), anchor="c")
    pa = fade(t, S[0] + 6.5, 0.8)
    if pa > 0:
        x, y = cam.xy(73.6, 35.6)
        put(F, "पीओजेके", T(32, 700), RED, (x, y - 10), pa, anchor="c")
        put(F, "पाक-अधिकृत जम्मू-कश्मीर", T(22, 600), MUTED, (x, y + 34), pa, anchor="c")
    la = fade(t, S[1] + 1.2, 0.8)
    if la > 0:
        x, y = cam.xy(73.95, 34.3)
        put(F, "नियंत्रण रेखा (LoC)", T(24, 700), AMBER, (x - 20, y), la, anchor="r")
    marker(F, cam, 74.80, 34.08, "श्रीनगर", fade(t, S[1] + 2.5, 0.6), MUTED, 5, lsize=24)
    marker(F, cam, 75.315, 34.016, "पहलगाम", fade(t, S[1] + 3.5, 0.6), CANDLE, 8, pulse=1, t=t, lsize=30)
    disclaimer(F, fade(t, S[0], 1))
    return finish(F)

def s_attack(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(75.0, 34.2, 210)), (6, Cam(75.25, 34.02, 900))])
    F = map_frame(cam, loc=1, dim=1 - 0.6 * fade(t, S[1], 1.5), t=t)
    mk = 1 - fade(t, S[1], 0.8)
    marker(F, cam, 75.315, 34.016, "पहलगाम", fade(t, 0.2, 0.6) * mk, MUTED, 6, lsize=26)
    marker(F, cam, 75.34, 34.04, "बैसरन", fade(t, 2.0, 0.8) * mk, CANDLE, 9, pulse=1, t=t, lab_dy=-30, lsize=30)
    datecard(F, t, "22 अप्रैल 2025 · दोपहर ~2:50", 0.5)
    ma = fade(t, S[1] + 0.3, 1.0)
    if ma > 0:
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
        put(F, f"{n}", T(120, 700), WHITE, (cx, 180), ma, anchor="c", glow=6)
        put(F, "निर्दोष जानें गईं", T(34, 700), CANDLE, (cx, 340), ma, anchor="c")
        put(F, "25 पर्यटक · 1 स्थानीय घोड़ा चालक", TS(40, 500), MUTED, (cx, 670), fade(t, S[1] + 3, 1), anchor="c")
    caption(F, t, "आतंकी हमला", "जंगल से निकले आतंकियों ने पर्यटकों पर गोलियाँ चलाईं", S[0] + 0.5, S[1] - 0.2)
    caption(F, t, "25 वर्षों में सबसे भीषण", "कश्मीर में नागरिकों पर सन 2000 के बाद का सबसे घातक हमला", S[1] + 5, kcol=CANDLE)
    return finish(F)

def s_claim(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "ज़िम्मेदार कौन?", SAFFRON)
    card(F, 110, 190, 820, 270, "22 अप्रैल", "ज़िम्मेदारी ली", "द रेज़िस्टेंस फ्रंट (TRF), जिसे भारत लश्कर-ए-तैयबा का मुखौटा मानता है, हमले की ज़िम्मेदारी लेता है।", fade(t, 0.6, 0.7), RED)
    card(F, 990, 190, 820, 270, "कुछ दिन बाद", "दावे से मुकरा", "TRF ने बाद में हमले में किसी भी भूमिका से इनकार किया।", fade(t, S[0] + 5.0, 0.7), MUTED)
    card(F, 110, 520, 820, 270, "भारत", "सीमा पार से जुड़े तार", "भारत के अनुसार, हमले के पीछे पाकिस्तान समर्थित आतंकी नेटवर्क है।", fade(t, S[1] + 0.2, 0.7), SAFFRON)
    card(F, 990, 520, 820, 270, "पाकिस्तान", "आरोपों से इनकार", "पाकिस्तान ने हमले में किसी भी भूमिका से इनकार किया।", fade(t, S[1] + 4.5, 0.7), TEAL)
    return finish(F)

def s_measures(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(72.8, 30.6, 92)), (dur, Cam(73.0, 30.8, 100))])
    ra = fade(t, S[0] + 2.0, 1.5)
    F = map_frame(cam, rivers=ra, loc=1, dim=0.75, t=t)
    marker(F, cam, 74.57, 31.60, "अटारी–वाघा", fade(t, S[0] + 6.0, 0.6), RED, 7, pulse=1, t=t, lsize=26)
    if ra > 0:
        for lab, lon, lat in (("सिंधु", 70.6, 28.9), ("चिनाब", 72.6, 31.9), ("सतलुज", 73.2, 29.8)):
            put(F, lab, T(26, 700), (120, 170, 230), cam.xy(lon, lat), ra, anchor="c")
    put(F, "भारत · 23 अप्रैल", T(30, 700), SAFFRON, (110, 90), fade(t, S[0], 0.6))
    items_i = [("सिंधु जल संधि (1960)", "स्थगित"), ("अटारी सीमा", "बंद"), ("पाकिस्तानी नागरिकों के वीज़ा", "रद्द"), ("पाक सैन्य सलाहकार", "देश छोड़ने का आदेश")]
    for i, (a_, b_) in enumerate(items_i):
        al = fade(t, S[0] + 1.5 + i * 3.0, 0.6)
        if al <= 0: continue
        y = 160 + i * 100
        F.d.rounded_rectangle((100, y, 660, y + 86), 10, fill=scale((20, 24, 34), al * 0.95))
        F.d.rectangle((100, y + 10, 104, y + 76), fill=scale(SAFFRON, al))
        put(F, a_, T(30, 700), WHITE, (124, y + 2), al)
        put(F, b_, T(26, 500), SAFFRON, (124, y + 44), al)
    put(F, "पाकिस्तान · 24 अप्रैल", T(30, 700), TEAL, (1810, 90), fade(t, S[1], 0.6), anchor="r")
    for i, (a_, b_) in enumerate([("हवाई क्षेत्र", "भारतीय विमानों के लिए बंद"), ("व्यापार", "रोका गया")]):
        al = fade(t, S[1] + 1.0 + i * 2.0, 0.6)
        if al <= 0: continue
        y = 160 + i * 100
        F.d.rounded_rectangle((1260, y, 1820, y + 86), 10, fill=scale((20, 24, 34), al * 0.95))
        F.d.rectangle((1816, y + 10, 1820, y + 76), fill=scale(TEAL, al))
        put(F, a_, T(30, 700), WHITE, (1796, y + 2), al, anchor="r")
        put(F, b_, T(26, 500), TEAL, (1796, y + 44), al, anchor="r")
    qa = fade(t, S[1] + 6.0, 0.8)
    if qa > 0:
        F.d.rounded_rectangle((1160, 420, 1820, 620), 14, fill=scale((26, 20, 14), qa), outline=scale(SAFFRON, qa), width=2)
        put(F, "“खून और पानी", TS(46, 700), WHITE, (1490, 440), qa, anchor="c")
        put(F, "एक साथ नहीं बह सकते”", TS(46, 700), WHITE, (1490, 500), qa, anchor="c")
        put(F, "— प्रधानमंत्री नरेंद्र मोदी, 12 मई 2025", T(22, 600), SAFFRON, (1490, 570), qa, anchor="c")
    disclaimer(F)
    return finish(F)

_pm = Image.new("L", (W, H), 0)
ImageDraw.Draw(_pm).text((W / 2, 460), "सिंदूर", font=hfont("sans", 300, 800), fill=255, anchor="mm")
_ys, _xs = np.nonzero(np.asarray(_pm)[::5, ::5] > 128)
_rng = np.random.default_rng(3)
_TARG = np.stack([_xs * 5, _ys * 5], 1).astype(float)
_TARG = _TARG[_rng.permutation(len(_TARG))][:2800]
_START = np.stack([_rng.uniform(-300, W + 300, len(_TARG)), _rng.uniform(H * 0.6, H + 400, len(_TARG))], 1)
_PH = _rng.uniform(0, 6.28, len(_TARG))
def s_name(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), (12, 6, 8)))
    k = np.clip((t - 0.8 - (_PH / 6.28) * 1.8) / 3.0, 0, 1); k = 1 - (1 - k) ** 3
    sw = np.sin(t * 1.3 + _PH)[:, None] * np.array([40.0, 20.0])
    P = _START * (1 - k[:, None]) + _TARG * k[:, None] + sw * (1 - k[:, None])
    for i in range(len(P)):
        x, y = P[i]
        F.d.ellipse((x - 2.6, y - 2.6, x + 2.6, y + 2.6), fill=scale(VERM, 0.6 + 0.4 * k[i]))
        if i % 3 == 0: F.gdot(x, y, 12, scale((200, 30, 30), 0.35))
    put(F, "ऑपरेशन", T(44, 700), WHITE, (W / 2, 190), fade(t, 0.4, 1.0), anchor="c")
    put(F, "सिंदूर: सुहाग का प्रतीक", TS(46, 600), (235, 220, 210), (W / 2, 660), fade(t, S[0] + 5.0, 1.0), anchor="c")
    put(F, "पहलगाम में उजड़े सुहाग को समर्पित · नाम प्रधानमंत्री मोदी ने चुना", T(30, 500), MUTED, (W / 2, 740), fade(t, S[0] + 8.0, 1.0), anchor="c")
    return finish(F, bloom=1.2)

TARGETS = [("सवाई नाला, मुज़फ़्फ़राबाद", 73.50, 34.40, "K", (-1, -24)), ("सैयदना बिलाल, मुज़फ़्फ़राबाद", 73.44, 34.33, "K", (1, 16)),
           ("गुलपुर, कोटली", 73.95, 33.48, "K", (1, 12)), ("अब्बास, कोटली", 73.88, 33.53, "K", (1, -22)), ("बरनाला, भिंबर", 74.06, 32.95, "K", (-1, 14)),
           ("सरजाल, नारोवाल", 75.03, 32.30, "P", (1, 0)), ("महमूना जोया, सियालकोट", 74.50, 32.55, "P", (-1, -8)),
           ("मुरीदके · लश्कर का मरकज़", 74.26, 31.80, "P", (-1, 12)), ("बहावलपुर · जैश मुख्यालय", 71.68, 29.39, "P", (1, 0))]
def s_strikes(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(73.4, 32.6, 170)), (S[1] + 6, Cam(73.2, 31.6, 150)), (S[1] + 9, Cam(73.0, 31.2, 125))])
    F = map_frame(cam, loc=1, dim=0.85, t=t)
    datecard(F, t, "7 मई 2025 · रात 1:05–1:30", 0.4)
    put(F, "थलसेना · वायुसेना · नौसेना", T(26, 700), SAFFRON, (1810, 165), fade(t, S[0] + 3, 0.6), anchor="r")
    for i, (n, lon, lat, side, (sd, dy)) in enumerate(TARGETS):
        st = S[0] + 2.0 + i * 0.55 if i < 5 else S[1] + 4.5 + (i - 5) * 0.9
        a = fade(t, st, 0.4)
        if a <= 0: continue
        fl = clamp(1 - (t - st) / 0.8)
        x, y = cam.xy(lon, lat)
        if fl > 0: F.gdot(x, y, 60 + 120 * (1 - fl), scale((255, 220, 150), fl))
        marker(F, cam, lon, lat, None, a, RED, 7, pulse=0.6, t=t)
        show = fade(t, st + 0.3, 0.5) * (fade(t, S[1] + 0.2, 0.5) if side == "K" else 1)
        if show > 0:
            put(F, n, T(22, 600), WHITE, (x + 16 * sd, y + dy - 18), show, anchor="l" if sd > 0 else "r")
    ka = fade(t, S[1] + 0.2, 0.6)
    put(F, "5", T(80, 700), RED, (110, 120), ka); put(F, "पीओजेके में", T(28, 700), WHITE, (180, 150), ka)
    pa = fade(t, S[1] + 4.5, 0.6)
    put(F, "4", T(80, 700), RED, (110, 220), pa); put(F, "पाकिस्तान के पंजाब में", T(28, 700), WHITE, (180, 250), pa)
    for j, (who, txt, col, st) in enumerate([("सेना के अनुसार", "100+ आतंकी ढेर", SAFFRON, S[2] + 0.3),
                                             ("प्रमुख नाम", "यूसुफ़ अज़हर · अब्दुल मलिक रऊफ़ · मुदस्सर अहमद", SAFFRON, S[2] + 3.0)]):
        al = fade(t, st, 0.6)
        if al <= 0: continue
        x = 110 + j * 760
        wbox = 720 if j == 0 else 940
        F.d.rounded_rectangle((x, 850, x + wbox, 1000), 12, fill=scale((18, 22, 32), al))
        F.d.rectangle((x, 862, x + 5, 988), fill=scale(col, al))
        put(F, who, T(24, 700), col, (x + 28, 858), al)
        put(F, txt, T(40 if j == 0 else 32, 700), WHITE, (x + 28, 902), al)
    na = fade(t, S[2] + 9.0, 0.6)
    put(F, "किसी पाकिस्तानी सैन्य ठिकाने को निशाना नहीं बनाया गया", T(26, 600), MUTED, (110, 800), na)
    disclaimer(F)
    return finish(F)

AIRBASES = [("नूर ख़ान", 73.10, 33.62), ("मुरीद", 72.83, 32.91), ("सरगोधा", 72.67, 32.05), ("रफ़ीक़ी", 72.28, 30.76),
            ("सियालकोट", 74.36, 32.54), ("पसरूर", 74.66, 32.27), ("चुनियाँ", 73.98, 30.97), ("सुक्कुर", 68.79, 27.72),
            ("जैकबाबाद", 68.45, 28.28), ("भोलारी", 68.00, 25.24), ("स्कर्दू", 75.54, 35.34)]
def s_escalation(t, S, E, dur):
    cam = cam_path(t, [(0, Cam(74.2, 33.4, 230)), (S[1] - 0.5, Cam(74.0, 33.2, 200)), (S[1] + 2.0, Cam(72.5, 30.6, 82)), (S[2] - 0.5, Cam(72.5, 30.6, 82)), (S[2] + 2, Cam(71.8, 30.3, 78))])
    F = map_frame(cam, loc=1, dim=0.85, t=t)
    sa = fade(t, S[0] + 1.0, 0.8, S[1] + 1)
    if sa > 0:
        run = mapviz.LOC_RUNS[0]
        for k in range(0, len(run), 3):
            ph = (t * 1.3 + k * 0.37) % 1
            x, y = cam.xy(*run[k])
            F.gdot(x, y, 20 + 40 * ph, scale((255, 140, 70), sa * (1 - ph) * 0.8))
        marker(F, cam, 74.09, 33.77, "पुंछ", fade(t, S[0] + 4.0, 0.6) * sa, CANDLE, 8, pulse=1, t=t, lsize=32)
        put(F, "पाकिस्तानी गोलाबारी", T(36, 700), (255, 150, 90), (110, 100), sa)
    da = fade(t, S[1] + 0.5, 0.6, S[2] - 0.2)
    if da > 0:
        for k in range(22):
            ph = ((t * 0.5) + k / 22) % 1
            lat = 24.5 + (k * 0.53) % 10.5
            lon0 = 69.5 + (k % 4) * 0.6
            lon = lon0 + 4.6 * ph
            x, y = cam.xy(lon, lat); x2, y2 = cam.xy(lon - 0.5, lat)
            if ph < 0.72:
                F.d.line((x2, y2, x, y), fill=scale((255, 120, 70), da), width=2)
                F.gdot(x, y, 9, scale((255, 120, 70), da * 0.8))
            else:
                fl = 1 - (ph - 0.72) / 0.28
                F.gdot(x, y, 50 * (1 - fl) + 10, scale((140, 200, 255), da * fl))
        put(F, "8–9 मई · 36 जगहें · 300–400 ड्रोन", T(36, 700), WHITE, (110, 100), da)
        put(F, "भारत के अनुसार: S-400 · आकाश · बराक-8 ने नाकाम किए", T(28, 600), (140, 200, 255), (110, 156), da)
    for i, (n, lon, lat) in enumerate(AIRBASES):
        st = S[2] + 2.5 + i * 0.45
        a = fade(t, st, 0.4)
        fl = clamp(1 - (t - st) / 0.8)
        if a > 0:
            x, y = cam.xy(lon, lat)
            if fl > 0: F.gdot(x, y, 50 + 80 * (1 - fl), scale((255, 220, 150), fl))
            marker(F, cam, lon, lat, n, a, RED, 6, lsize=22)
    ba = fade(t, S[2] + 1.0, 0.6)
    put(F, "10 मई · 11 पाकिस्तानी एयरबेस पर प्रहार", T(36, 700), WHITE, (110, 100), ba)
    put(F, "भारतीय वायुसेना के अनुसार", T(26, 600), SAFFRON, (110, 156), ba)
    datecard(F, t, "7–10 मई 2025", 0.4)
    disclaimer(F)
    return finish(F)

def s_airwar(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "हवाई मोर्चा · भारत का पक्ष", SAFFRON)
    a = fade(t, 0.5, 0.7)
    F.d.rounded_rectangle((110, 180, 1010, 800), 16, fill=scale((20, 24, 34), a), outline=scale((48, 54, 68), a), width=2)
    F.d.rectangle((110, 196, 116, 784), fill=scale(SAFFRON, a))
    put(F, "एयर चीफ़ मार्शल ए. पी. सिंह · 9 अगस्त 2025", T(26, 700), SAFFRON, (150, 210), a)
    c1 = fade(t, S[0] + 4.0, 0.6); c2 = fade(t, S[0] + 6.5, 0.6); c3 = fade(t, S[0] + 9.5, 0.6)
    put(F, "5", T(150, 800), WHITE, (310, 300), c1, anchor="c", glow=5); put(F, "पाकिस्तानी लड़ाकू विमान", T(30, 600), MUTED, (310, 500), c1, anchor="c")
    put(F, "+1", T(150, 800), WHITE, (610, 300), c2, anchor="c", glow=5); put(F, "बड़ा निगरानी विमान", T(30, 600), MUTED, (610, 500), c2, anchor="c")
    put(F, "~300", T(110, 800), SAFFRON, (870, 320), c3, anchor="c", glow=5); put(F, "किमी दूर से", T(30, 600), MUTED, (870, 500), c3, anchor="c")
    put(F, "S-400 वायु रक्षा प्रणाली द्वारा मार गिराए गए", T(32, 600), WHITE, (560, 640), fade(t, S[0] + 11, 0.6), anchor="c")
    b = fade(t, S[1] + 0.3, 0.7)
    if b > 0:
        F.d.rounded_rectangle((1070, 180, 1810, 800), 16, fill=scale((20, 24, 34), b), outline=scale((48, 54, 68), b), width=2)
        F.d.rectangle((1070, 196, 1076, 784), fill=scale(BLUE, b))
        put(F, "सीडीएस जनरल अनिल चौहान", T(28, 700), BLUE, (1110, 210), b)
        yy = 300
        for k, ln in enumerate(["शुरुआती दौर में कुछ नुकसान स्वीकार किया", "पाकिस्तान का ‘छह भारतीय विमान गिराने’ का दावा", "“पूरी तरह गलत”"]):
            la = fade(t, S[1] + 1.0 + k * 2.2, 0.6)
            for w_ in wrap(ln, T(38, 600), 660):
                put(F, w_, T(38 if k < 2 else 52, 600 if k < 2 else 800), WHITE if k < 2 else SAFFRON, (1110, yy), la); yy += 60 if k < 2 else 80
            yy += 30
    return finish(F)

def s_ceasefire(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "संघर्ष विराम · 10 मई 2025", SAFFRON)
    p = ease_io(clamp((t - S[0] - 2.0) / 6.0))
    total = 15 * 60 + 35 + p * 85
    hh, mm = int(total // 60), total % 60
    a = fade(t, 0.3, 0.8)
    clock(F, 520, 520, 250, hh, mm, a)
    put(F, f"{hh:02d}:{int(mm):02d}", T(64, 700), WHITE, (520, 810), a, anchor="c")
    ev = [(S[0] + 1.0, "15:35", "पाक डीजीएमओ ने भारत के डीजीएमओ को फ़ोन किया, गोलीबारी रोकने का अनुरोध", WHITE),
          (S[0] + 8.0, "17:00", "गोलीबारी और सैन्य कार्रवाई रुकी", SAFFRON),
          (S[1] + 0.3, "भारत", "दोनों सेनाओं के बीच सीधी सहमति, किसी तीसरे पक्ष की मध्यस्थता नहीं", SAFFRON)]
    for k, (st, tag, txt, col) in enumerate(ev):
        al = fade(t, st, 0.6)
        y = 250 + k * 190
        put(F, tag, T(44, 700), col, (900, y), al)
        for j, ln in enumerate(wrap(txt, T(36, 500), 740)):
            put(F, ln, T(36, 500), WHITE, (1080, y + 2 + j * 54), al)
    return finish(F)

def s_toll(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    kicker(F, t, "भारत के अनुसार · परिणाम", SAFFRON)
    def cnt(st, n): return int(round(n * ease(clamp((t - st) / 1.2))))
    counter(F, 330, 220, cnt(S[0] + 0.3, 26), "पहलगाम में मारे गए", "22 अप्रैल", fade(t, S[0] + 0.3, 0.6), CANDLE)
    counter(F, 760, 220, f"{cnt(S[0] + 0.3, 100)}+", "आतंकी ढेर", "7 मई, सेना के अनुसार", fade(t, S[0] + 0.3, 0.6), SAFFRON)
    counter(F, 1170, 220, "35–40", "पाक सैनिक मारे गए", "एलओसी पर, डीजीएमओ के अनुसार", fade(t, S[0] + 3.5, 0.6), TEAL)
    counter(F, 1580, 220, cnt(S[0] + 8.5, 5), "भारतीय जवान शहीद", "सर्वोच्च बलिदान", fade(t, S[0] + 8.5, 0.6), WHITE)
    a1 = fade(t, S[1] + 0.2, 0.6)
    card(F, 560, 640, 800, 240, "जुलाई 2025", "ऑपरेशन महादेव", "पहलगाम हमले से जुड़े तीन आतंकियों को सुरक्षा बलों ने मार गिराया।", a1, SAFFRON)
    return finish(F)

def s_doctrine(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), (14, 10, 8)))
    kicker(F, t, "प्रधानमंत्री का राष्ट्र के नाम संबोधन · 12 मई 2025", SAFFRON)
    a = fade(t, 0.6, 1.0)
    put(F, "“ऑपरेशन सिंदूर, आतंक के ख़िलाफ़", TS(62, 700), WHITE, (W / 2, 190), a, anchor="c", glow=4)
    put(F, "भारत की नीति है”", TS(62, 700), WHITE, (W / 2, 280), a, anchor="c", glow=4)
    put(F, "एक नया सामान्य", T(40, 700), SAFFRON, (W / 2, 390), fade(t, S[0] + 6.0, 0.8), anchor="c")
    pillars = [("1", "आतंकी हमले का जवाब,", "अपनी शर्तों पर"), ("2", "परमाणु ब्लैकमेल", "बर्दाश्त नहीं"), ("3", "आतंक और बातचीत", "एक साथ नहीं")]
    for i, (n, l1, l2) in enumerate(pillars):
        pa = fade(t, S[1] + 0.2 + i * 2.2, 0.6)
        if pa <= 0: continue
        x = 150 + i * 560
        F.d.rounded_rectangle((x, 520, x + 500, 800), 16, fill=scale((30, 22, 16), pa), outline=scale(SAFFRON, pa * 0.8), width=2)
        put(F, n, T(70, 800), SAFFRON, (x + 250, 530), pa, anchor="c")
        put(F, l1, T(38, 700), WHITE, (x + 250, 640), pa, anchor="c")
        put(F, l2, T(38, 700), WHITE, (x + 250, 700), pa, anchor="c")
    tricolor(F, a)
    return finish(F)

def s_close(t, S, E, dur):
    F = S0.meadow(t, dawn=True, drift=t * 0.4)
    a = fade(t, 0.8, 1.2, S[1] - 0.6)
    put(F, "चार दिन: सामर्थ्य भी, संयम भी", TS(64, 700), WHITE, (W / 2, 260), a, anchor="c", glow=4)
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
    put(F, "उन 26 की याद में", TS(68, 700), WHITE, (cx, 230), b, anchor="c", glow=4)
    put(F, "बैसरन · 22 अप्रैल 2025", T(30, 700), CANDLE, (cx, 340), fade(t, S[1] + 1.6, 1), anchor="c")
    return finish(F)

def s_end(t, S, E, dur):
    F = Frame(Image.new("RGB", (W, H), BG))
    a = fade(t, 0.3, 0.8)
    put(F, "यह वीडियो भारत सरकार और भारतीय सशस्त्र बलों के आधिकारिक बयानों पर आधारित है।", T(34, 600), WHITE, (W / 2, 300), a, anchor="c")
    put(F, "पाकिस्तान इनमें से कई दावों को नकारता है, और कई आँकड़ों की स्वतंत्र पुष्टि नहीं हुई है।", T(30, 500), MUTED, (W / 2, 370), a, anchor="c")
    for i, ln in enumerate(["स्रोत: PIB · PMO (12 मई 2025) · DGMO ब्रीफ़िंग (11 मई 2025) · MEA ब्रीफ़िंग",
                            "वायुसेना प्रमुख का बयान (9 अगस्त 2025) · CDS (31 मई 2025) · Tribune · Business Standard · Outlook",
                            "मानचित्र: Natural Earth (भारत का दृष्टिकोण) · आवाज़: कृत्रिम (synthetic)"]):
        put(F, ln, T(26, 500), MUTED, (W / 2, 480 + i * 56), fade(t, 0.7 + i * 0.3, 0.8), anchor="c")
    tricolor(F, a)
    return finish(F)

SCENE_FN = {"meadow": s_meadow, "title": s_title, "context": s_context, "attack": s_attack, "claim": s_claim,
            "measures": s_measures, "name": s_name, "strikes": s_strikes, "escalation": s_escalation,
            "airwar": s_airwar, "ceasefire": s_ceasefire, "toll": s_toll, "doctrine": s_doctrine,
            "close": s_close, "end": s_end}
