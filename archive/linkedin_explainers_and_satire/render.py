"""LinkedIn explainer: MJE automation (RPA + AI + human review). 1080x1350, 30fps."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1350, 30
BG = (12, 18, 30)
CARD = (22, 31, 48)
WHITE = (241, 245, 249)
MUTED = (148, 163, 184)
DIM = (71, 85, 105)
BLUE = (96, 165, 250)
VIOLET = (167, 139, 250)
AMBER = (251, 191, 36)
TEAL = (45, 212, 191)
RED = (248, 113, 113)
GRAY = (148, 163, 184)
FD = "/usr/share/fonts/opentype/inter/"

_fc = {}
def F(size, weight="Bold", display=True):
    key = (size, weight, display)
    if key not in _fc:
        name = ("InterDisplay-" if display else "Inter-") + weight + ".otf"
        _fc[key] = ImageFont.truetype(FD + name, size)
    return _fc[key]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def mix(c1, c2, a): return tuple(int(c1[i] * (1 - a) + c2[i] * a) for i in range(3))
def appear(t, start, dur=0.5): return ease((t - start) / dur)

SCENES = []  # (name, duration, fn)
def scene(name, dur):
    def deco(fn):
        SCENES.append((name, dur, fn)); return fn
    return deco
TOTAL = None

def text(d, xy, s, font, color, a=1.0, bg=BG, slide=28, anchor="la"):
    if a <= 0: return
    x, y = xy
    d.text((x, y + (1 - a) * slide), s, font=font, fill=mix(bg, color, a), anchor=anchor)

def rich(d, xy, parts, font, a=1.0, bg=BG, slide=28):
    """parts: list of (text, color) drawn inline."""
    if a <= 0: return
    x, y = xy
    for s, c in parts:
        d.text((x, y + (1 - a) * slide), s, font=font, fill=mix(bg, c, a))
        x += d.textlength(s, font=font)

def rrect(d, box, r, fill, a=1.0, bg=BG, outline=None, width=2):
    if a <= 0: return
    d.rounded_rectangle(box, r, fill=mix(bg, fill, a),
                        outline=mix(bg, outline, a) if outline else None, width=width)

def chrome(d, gt):
    # footer + progress bar, constant across scenes
    text(d, (90, H - 92), "ARJUN", F(24, "Bold", False), WHITE)
    text(d, (90 + d.textlength("ARJUN", font=F(24, "Bold", False)) + 16, H - 92),
         "RPA + AI for Finance & Accounting", F(24, "Medium", False), MUTED)
    d.rectangle((0, H - 8, W, H), fill=(26, 35, 52))
    d.rectangle((0, H - 8, int(W * gt / TOTAL), H), fill=TEAL)

def kicker(d, s, color, a):
    text(d, (90, 130), s, F(26, "SemiBold", False), color, a, slide=10)

# ---------------------------------------------------------------- scenes
@scene("hook", 5.5)
def s_hook(d, t):
    kicker(d, "MANUAL JOURNAL ENTRIES  ·  MONTH-END CLOSE", TEAL, appear(t, 0.1))
    f = F(96)
    y0 = 430
    text(d, (90, y0), "Month-end close", f, WHITE, appear(t, 0.3))
    text(d, (90, y0 + 118), "still runs on", f, WHITE, appear(t, 0.6))
    text(d, (90, y0 + 236), "manual journal", f, AMBER, appear(t, 0.9))
    text(d, (90, y0 + 354), "entries.", f, AMBER, appear(t, 1.05))
    text(d, (90, y0 + 520), "What if it didn't have to?", F(48, "Medium"), MUTED, appear(t, 2.6))

@scene("problem", 8.0)
def s_problem(d, t):
    kicker(d, "THE PROBLEM", RED, appear(t, 0.0))
    text(d, (90, 200), "Where the hours go", F(80), WHITE, appear(t, 0.15))
    rows = ["Data keyed in from spreadsheets",
            "GL codes picked from memory",
            "Errors found after posting",
            "Reviewers buried in volume"]
    for i, s in enumerate(rows):
        a = appear(t, 0.9 + i * 0.7)
        y = 420 + i * 175
        rrect(d, (90, y, W - 90, y + 140), 22, CARD, a)
        cx, cy = 165, y + 70
        if a > 0:
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=mix(CARD, (60, 30, 38), a))
            k = 11
            col = mix(CARD, RED, a)
            d.line((cx - k, cy - k, cx + k, cy + k), fill=col, width=6)
            d.line((cx - k, cy + k, cx + k, cy - k), fill=col, width=6)
        text(d, (230, y + 70), s, F(42, "SemiBold", False), WHITE, a, bg=CARD, slide=0, anchor="lm")

@scene("framework", 8.0)
def s_framework(d, t):
    kicker(d, "THE APPROACH", TEAL, appear(t, 0.0))
    text(d, (90, 200), "Split the work", F(80), WHITE, appear(t, 0.15))
    text(d, (90, 300), "by what each does best", F(80), WHITE, appear(t, 0.3))
    items = [("Automation", "for structure", BLUE, "Rules, steps, volume"),
             ("AI", "for intelligence", VIOLET, "Patterns, context, language"),
             ("Humans", "for judgment", AMBER, "Decisions and sign-off")]
    for i, (a1, a2, col, sub) in enumerate(items):
        a = appear(t, 1.1 + i * 0.9, 0.6)
        y = 480 + i * 230
        rrect(d, (90, y, W - 90, y + 195), 26, CARD, a)
        if a > 0:
            d.rounded_rectangle((90, y, 104, y + 195), 7, fill=mix(CARD, col, a))
        rich(d, (140, y + 38), [(a1 + " ", col), (a2, WHITE)], F(56), a, bg=CARD, slide=0)
        text(d, (140, y + 122), sub, F(34, "Medium", False), MUTED, a, bg=CARD, slide=0)

@scene("pipeline", 13.0)
def s_pipeline(d, t):
    kicker(d, "HOW IT WORKS", TEAL, appear(t, 0.0))
    text(d, (90, 200), "One entry, end to end", F(72), WHITE, appear(t, 0.15))
    nodes = [("Source data", "Spreadsheets, sub-ledgers, requests", GRAY, "1"),
             ("RPA bot  ·  UiPath", "Extracts, validates, builds the entry", BLUE, "2"),
             ("AI layer", "Suggests GL codes, flags anomalies", VIOLET, "3"),
             ("Human reviewer", "Approves, corrects or rejects", AMBER, "4"),
             ("Oracle ERP", "Posted, with a full audit trail", TEAL, "5")]
    top, nh, gap = 330, 140, 46
    starts = [0.8 + i * 0.75 for i in range(len(nodes))]
    # connectors
    for i in range(len(nodes) - 1):
        a = appear(t, starts[i + 1] - 0.2, 0.4)
        y1 = top + i * (nh + gap) + nh
        if a > 0:
            d.line((170, y1, 170, y1 + gap * a), fill=mix(BG, DIM, a), width=4)
    for i, (title, sub, col, num) in enumerate(nodes):
        a = appear(t, starts[i])
        y = top + i * (nh + gap)
        rrect(d, (90, y, W - 90, y + nh), 24, CARD, a, outline=col if a > 0 else None, width=2)
        if a > 0:
            d.ellipse((134, y + nh / 2 - 36, 206, y + nh / 2 + 36), fill=mix(CARD, col, a))
            d.text((170, y + nh / 2), num, font=F(36), fill=mix(CARD, BG, a), anchor="mm")
        text(d, (240, y + 32), title, F(42), WHITE, a, bg=CARD, slide=0)
        text(d, (240, y + 88), sub, F(30, "Medium", False), MUTED, a, bg=CARD, slide=0)
    # travelling token after all nodes appear
    t0 = starts[-1] + 0.7
    if t > t0:
        cycle = 4.2
        p = ((t - t0) % cycle) / cycle
        seg = p * (len(nodes) - 1)
        i = min(int(seg), len(nodes) - 2)
        f = ease(seg - i) if seg - i < 1 else 1
        yA = top + i * (nh + gap) + nh / 2
        yB = top + (i + 1) * (nh + gap) + nh / 2
        y = yA + (yB - yA) * f
        col = mix(nodes[i][2], nodes[i + 1][2], f)
        for r, al in ((30, 0.18), (20, 0.35)):
            d.ellipse((W - 160 - r, y - r, W - 160 + r, y + r), fill=mix(CARD, col, al))
        d.ellipse((W - 172, y - 12, W - 148, y + 12), fill=col)

@scene("ai", 8.5)
def s_ai(d, t):
    kicker(d, "THE AI LAYER", VIOLET, appear(t, 0.0))
    text(d, (90, 200), "What the AI adds", F(80), WHITE, appear(t, 0.15))
    cards = [("GL code", "suggestions", "Proposes the account from past entries"),
             ("Anomaly", "flags", "Spots odd amounts before they post"),
             ("Open-item", "explanations", "Plain-English notes for reconciliations"),
             ("Ask in", "plain English", "Query entries and balances in chat")]
    cw, ch, g = (W - 180 - 36) // 2, 360, 36
    for i, (l1, l2, sub) in enumerate(cards):
        a = appear(t, 0.9 + i * 0.6)
        x = 90 + (i % 2) * (cw + g)
        y = 400 + (i // 2) * (ch + g) + (1 - a) * 30
        rrect(d, (x, y, x + cw, y + ch), 26, CARD, a)
        if a > 0:
            d.rounded_rectangle((x + 36, y + 40, x + 96, y + 100), 16, fill=mix(CARD, (52, 42, 90), a))
            d.ellipse((x + 54, y + 58, x + 78, y + 82), fill=mix(CARD, VIOLET, a))
        text(d, (x + 36, y + 130), l1, F(44), WHITE, a, bg=CARD, slide=0)
        text(d, (x + 36, y + 182), l2, F(44), VIOLET, a, bg=CARD, slide=0)
        # wrap sub into two lines
        words, lines, cur = sub.split(), [], ""
        for w_ in words:
            test = (cur + " " + w_).strip()
            if d.textlength(test, font=F(28, "Medium", False)) > cw - 72:
                lines.append(cur); cur = w_
            else: cur = test
        lines.append(cur)
        for j, ln in enumerate(lines):
            text(d, (x + 36, y + 260 + j * 38), ln, F(28, "Medium", False), MUTED, a, bg=CARD, slide=0)

@scene("outcome", 7.0)
def s_outcome(d, t):
    kicker(d, "THE RESULT", TEAL, appear(t, 0.0))
    f = F(84)
    y0 = 380
    rich(d, (90, y0), [("Bots", BLUE), (" do the", WHITE)], f, appear(t, 0.3))
    text(d, (90, y0 + 100), "busywork.", f, WHITE, appear(t, 0.45))
    rich(d, (90, y0 + 240), [("AI", VIOLET), (" spots", WHITE)], f, appear(t, 1.2))
    text(d, (90, y0 + 340), "what's off.", f, WHITE, appear(t, 1.35))
    rich(d, (90, y0 + 480), [("People", AMBER), (" make", WHITE)], f, appear(t, 2.1))
    text(d, (90, y0 + 580), "the call.", f, WHITE, appear(t, 2.25))

@scene("cta", 6.0)
def s_cta(d, t):
    text(d, (90, 420), "How is your team", F(84), WHITE, appear(t, 0.2))
    text(d, (90, 520), "automating", F(84), WHITE, appear(t, 0.35))
    text(d, (90, 620), "the close?", F(84), TEAL, appear(t, 0.5))
    a = appear(t, 1.4)
    rrect(d, (90, 800, 560, 890), 45, CARD, a, outline=TEAL, width=2)
    text(d, (325, 845), "Tell me in the comments", F(32, "SemiBold", False), WHITE, a, bg=CARD, slide=0, anchor="mm")

TOTAL = sum(s[1] for s in SCENES)
FADE = 0.35

def frame(idx, t, gt):
    name, dur, fn = SCENES[idx]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fn(d, t)
    # fade scene content through background (chrome stays put)
    fa = min(clamp(t / FADE) if idx > 0 else 1.0, clamp((dur - t) / FADE) if idx < len(SCENES) - 1 else 1.0)
    if fa < 1:
        img = Image.blend(Image.new("RGB", (W, H), BG), img, fa)
        d = ImageDraw.Draw(img)
    chrome(d, gt)
    return img

def offset(idx): return sum(s[1] for s in SCENES[:idx])

def render_scene(idx, out):
    name, dur, fn = SCENES[idx]
    n = round(dur * FPS)
    tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                         stdin=subprocess.PIPE)
    for k in range(n):
        t = k / FPS
        p.stdin.write(frame(idx, t, offset(idx) + t).tobytes())
    p.stdin.close()
    if p.wait() != 0: sys.exit(f"ffmpeg failed on {name}")
    os.replace(tmp, out)

if __name__ == "__main__":
    mode = sys.argv[1]
    os.makedirs("out", exist_ok=True)
    if mode == "stills":
        for idx, (name, dur, fn) in enumerate(SCENES):
            t = dur - FADE - 0.05 if name != "pipeline" else 9.5
            frame(idx, t, offset(idx) + t).save(f"out/still_{idx}_{name}.png")
    else:
        for idx, (name, _, _) in enumerate(SCENES):
            render_scene(idx, f"out/{idx:02d}_{name}.mp4")
        with open("out/list.txt", "w") as fh:
            for idx, (name, _, _) in enumerate(SCENES):
                fh.write(f"file '{idx:02d}_{name}.mp4'\n")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                               "-i", "out/list.txt", "-c", "copy", "-movflags", "+faststart",
                               "out/MJE Automation Explainer.mp4"])
        print("done", TOTAL)
