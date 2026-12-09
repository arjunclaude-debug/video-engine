"""The Karaoke Files: a fictional one-minute satire. Reuses the explainer engine."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw
import render as R
from render import (F, text, rich, rrect, appear, kicker, mix, ease, clamp, W, H, BG, CARD,
                    WHITE, MUTED, DIM, BLUE, VIOLET, AMBER, TEAL, RED, GRAY)

R.SCENES.clear()
scene = R.scene
ORANGE = (251, 146, 60)
PINK = (244, 114, 182)
SKIN = (240, 198, 160)
PAPER = (241, 236, 222)
INK = (30, 30, 36)

def chrome(d, gt):
    text(d, (90, H - 92), "SATIRE", F(24, "Bold", False), RED)
    text(d, (90 + d.textlength("SATIRE", font=F(24, "Bold", False)) + 16, H - 92),
         "All characters and organisations are fictional", F(24, "Medium", False), MUTED)
    d.rectangle((0, H - 8, W, H), fill=(26, 35, 52))
    d.rectangle((0, H - 8, int(W * gt / R.TOTAL), H), fill=PINK)
R.chrome = chrome

def stamp(d, s, center, color, t, start, angle=-12, size=64):
    a = appear(t, start, 0.25)
    if a <= 0: return
    f = F(size)
    tw = int(d.textlength(s, font=f)) + 60
    im = Image.new("RGBA", (tw, size + 50), (0, 0, 0, 0))
    sd = ImageDraw.Draw(im)
    sd.rounded_rectangle((4, 4, tw - 4, size + 46), 14, outline=color + (255,), width=7)
    sd.text((tw / 2, (size + 50) / 2), s, font=f, fill=color + (255,), anchor="mm")
    sc = 1 + (1 - a) * 1.2
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)
    alpha = im.split()[3].point(lambda v: int(v * a))
    im.putalpha(alpha)
    d._image.paste(im, (int(center[0] - im.width / 2), int(center[1] - im.height / 2)), im)

def gary(d, cx, cy, s, a, bg=BG, singing=False, t=0):
    if a <= 0: return
    c = lambda col: mix(bg, col, a)
    # hoodie body
    d.rounded_rectangle((cx - 150 * s, cy + 90 * s, cx + 150 * s, cy + 330 * s), int(70 * s), fill=c(ORANGE))
    d.ellipse((cx - 120 * s, cy + 40 * s, cx + 120 * s, cy + 150 * s), fill=c((234, 120, 40)))
    d.line((cx - 25 * s, cy + 150 * s, cx - 30 * s, cy + 230 * s), fill=c((255, 237, 213)), width=max(2, int(6 * s)))
    d.line((cx + 25 * s, cy + 150 * s, cx + 30 * s, cy + 230 * s), fill=c((255, 237, 213)), width=max(2, int(6 * s)))
    # head
    d.ellipse((cx - 95 * s, cy - 110 * s, cx + 95 * s, cy + 90 * s), fill=c(SKIN))
    # hair: spiky
    pts = [(cx - 100 * s, cy - 40 * s)]
    for k in range(9):
        x = cx - 100 * s + k * 25 * s
        pts += [(x + 12 * s, cy - (150 if k % 2 else 125) * s), (x + 25 * s, cy - 95 * s)]
    pts += [(cx + 100 * s, cy - 40 * s), (cx + 90 * s, cy - 90 * s), (cx - 90 * s, cy - 90 * s)]
    d.polygon(pts, fill=c((55, 58, 70)))
    # glasses
    for gx in (-45, 45):
        d.rounded_rectangle((cx + (gx - 33) * s, cy - 30 * s, cx + (gx + 33) * s, cy + 15 * s), int(12 * s),
                            outline=c(INK), width=max(2, int(6 * s)))
    d.line((cx - 12 * s, cy - 10 * s, cx + 12 * s, cy - 10 * s), fill=c(INK), width=max(2, int(5 * s)))
    if singing:
        op = 22 + 10 * math.sin(t * 9)
        d.ellipse((cx - 26 * s, cy + 35 * s, cx + 26 * s, cy + (35 + op * 1.6) * s), fill=c((120, 30, 40)))
        # mic
        d.line((cx + 70 * s, cy + 200 * s, cx + 40 * s, cy + 70 * s), fill=c((90, 95, 110)), width=max(3, int(14 * s)))
        d.ellipse((cx + 20 * s, cy + 40 * s, cx + 62 * s, cy + 82 * s), fill=c((170, 175, 190)))
    else:
        d.arc((cx - 40 * s, cy + 20 * s, cx + 40 * s, cy + 65 * s), 15, 165, fill=c(INK), width=max(2, int(6 * s)))

def note(d, x, y, col, s=1.0):
    d.ellipse((x - 16 * s, y - 11 * s, x + 16 * s, y + 11 * s), fill=col)
    d.line((x + 14 * s, y, x + 14 * s, y - 60 * s), fill=col, width=max(2, int(6 * s)))
    d.line((x + 14 * s, y - 60 * s, x + 38 * s, y - 44 * s), fill=col, width=max(2, int(6 * s)))

def gpu(d, x, y, s, a, bg=BG):
    c = lambda col: mix(bg, col, a)
    d.rounded_rectangle((x, y, x + 300 * s, y + 150 * s), int(18 * s), fill=c((40, 52, 72)), outline=c(TEAL), width=3)
    for k, fx in enumerate((0.27, 0.73)):
        cx, cy, r = x + fx * 300 * s, y + 75 * s, 52 * s
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c((24, 32, 46)), outline=c(DIM), width=3)
        d.ellipse((cx - 12 * s, cy - 12 * s, cx + 12 * s, cy + 12 * s), fill=c(TEAL))

# ---------------------------------------------------------------- scenes
@scene("title", 5.0)
def s_title(d, t):
    kicker(d, "BREAKING  (SORT OF)", PINK, appear(t, 0.1))
    text(d, (90, 420), "The", F(110), WHITE, appear(t, 0.3))
    text(d, (90, 545), "Karaoke", F(150), PINK, appear(t, 0.5))
    text(d, (90, 715), "Files", F(150), WHITE, appear(t, 0.7))
    text(d, (90, 930), "A totally fictional tale of chips,", F(40, "Medium"), MUTED, appear(t, 1.6))
    text(d, (90, 985), "leverage and one very loud ballad.", F(40, "Medium"), MUTED, appear(t, 1.75))

@scene("gary", 8.0)
def s_gary(d, t):
    kicker(d, "MEET THE CEO", ORANGE, appear(t, 0.0))
    a = appear(t, 0.2, 0.7)
    gary(d, 540, 330 + (1 - a) * 40, 0.95, a)
    text(d, (540, 730), "Gigawatt Gary", F(76), WHITE, appear(t, 0.8), anchor="ma")
    text(d, (540, 825), "CEO, Quantachip", F(38, "SemiBold", False), ORANGE, appear(t, 1.0), anchor="ma")
    facts = ["Makes 94% of the world's thinking-sand",
             "The only man who can sell chips abroad",
             "Owns 312 identical orange hoodies"]
    for i, s in enumerate(facts):
        fa = appear(t, 2.0 + i * 1.1)
        y = 925 + i * 92
        rrect(d, (90, y, W - 90, y + 74), 20, CARD, fa)
        text(d, (130, y + 37), s, F(32, "SemiBold", False), WHITE, fa, bg=CARD, slide=0, anchor="lm")

@scene("memo", 8.0)
def s_memo(d, t):
    kicker(d, "MEANWHILE, IN WASHINGTON", BLUE, appear(t, 0.0))
    a = appear(t, 0.3, 0.6)
    x0, y0 = 120, 250 + (1 - a) * 40
    rrect(d, (x0, y0, W - 120, y0 + 820), 18, PAPER, a)
    tb = PAPER
    text(d, (x0 + 60, y0 + 60), "MEMO", F(64), INK, a, bg=tb, slide=0)
    text(d, (x0 + 60, y0 + 140), "Classification: Top Secret-ish", F(30, "Medium", False), (110, 105, 95), a, bg=tb, slide=0)
    if a > 0:
        d.line((x0 + 60, y0 + 200, W - 180, y0 + 200), fill=mix(tb, (190, 182, 165), a), width=3)
    lines = [("Problem:", "Gary decides who gets chips."),
             ("Goal:", "WE decide who gets chips."),
             ("Plan:", "")]
    for i, (k, v) in enumerate(lines):
        la = appear(t, 1.2 + i * 1.0)
        y = y0 + 250 + i * 120
        text(d, (x0 + 60, y), k, F(40), INK, la, bg=tb, slide=0)
        text(d, (x0 + 60, y + 52), v, F(38, "Medium", False), (60, 58, 66), la, bg=tb, slide=0)
    if t > 3.4 and int(t * 2.5) % 2 == 0:
        d.rectangle((x0 + 60, y0 + 250 + 240 + 56, x0 + 82, y0 + 250 + 240 + 100), fill=INK)
    stamp(d, "ASK THE BUREAU", (W / 2, y0 + 690), (200, 40, 40), t, 4.6, angle=-8, size=60)

@scene("bureau", 8.0)
def s_bureau(d, t):
    kicker(d, "ENTER THE PROFESSIONALS", VIOLET, appear(t, 0.0))
    a = appear(t, 0.2)
    rrect(d, (90, 220, W - 90, 560), 26, CARD, a, outline=VIOLET, width=3)
    text(d, (540, 265), "THE BUREAU OF", F(36, "SemiBold", False), MUTED, a, bg=CARD, slide=0, anchor="ma")
    text(d, (540, 320), "Strategic", F(84), WHITE, a, bg=CARD, slide=0, anchor="ma")
    text(d, (540, 415), "Embarrassment", F(84), VIOLET, a, bg=CARD, slide=0, anchor="ma")
    text(d, (540, 620), "“We don't make policy.", F(46, "SemiBold"), WHITE, appear(t, 1.2), anchor="ma")
    text(d, (540, 680), "We make headlines that make policy.”", F(46, "SemiBold"), WHITE, appear(t, 1.4), anchor="ma")
    depts = ["Dept. of Leaks", "Dept. of “Sources Familiar”", "Dept. of Anonymous Officials"]
    ca = appear(t, 2.4, 0.4)
    if ca > 0:
        d.line((540, 770, 540, 810), fill=mix(BG, DIM, ca), width=4)
        d.line((240, 810, 840, 810), fill=mix(BG, DIM, ca), width=4)
    for i, s in enumerate(depts):
        da = appear(t, 2.6 + i * 0.6)
        y = 850 + i * 105
        rrect(d, (170, y, W - 170, y + 82), 20, CARD, da)
        text(d, (540, y + 41), s, F(34, "SemiBold", False), WHITE, da, bg=CARD, slide=0, anchor="mm")

@scene("leak", 10.0)
def s_leak(d, t):
    kicker(d, "FRIDAY, 11:58 PM", PINK, appear(t, 0.0))
    # phone frame
    a = appear(t, 0.2, 0.6)
    px0, py0, px1, py1 = 190, 210, W - 190, 1190
    rrect(d, (px0, py0, px1, py1), 56, (8, 10, 16), a, outline=(60, 70, 90), width=6)
    scr = (250, 250, 252)
    rrect(d, (px0 + 26, py0 + 60, px1 - 26, py1 - 40), 30, scr, a)
    if a > 0:
        d.rounded_rectangle((540 - 60, py0 + 22, 540 + 60, py0 + 40), 9, fill=mix(BG, (40, 44, 56), a))
    text(d, (px0 + 60, py0 + 95), "EXCLUSIVE", F(30, "Bold", False), (220, 38, 38), appear(t, 0.8), bg=scr, slide=0)
    head = "Chip CEO sings 7-minute power ballad to a GPU"
    n = int(clamp((t - 1.1) / 2.2) * len(head))
    shown = head[:n]
    words, lines, cur = shown.split(" "), [], ""
    ff = F(48)
    for w_ in words:
        test = (cur + " " + w_).strip()
        if d.textlength(test, font=ff) > (px1 - px0 - 120): lines.append(cur); cur = w_
        else: cur = test
    lines.append(cur)
    for j, ln in enumerate(lines):
        d.text((px0 + 60, py0 + 145 + j * 60), ln, font=ff, fill=INK)
    # video still: gary singing to a GPU
    va = appear(t, 3.4)
    vx0, vy0, vx1, vy1 = px0 + 60, py0 + 300, px1 - 60, py0 + 640
    rrect(d, (vx0, vy0, vx1, vy1), 20, (18, 22, 34), va, bg=scr)
    if va > 0:
        img = d._image
        sub = Image.new("RGB", (vx1 - vx0, vy1 - vy0), (18, 22, 34))
        sd = ImageDraw.Draw(sub)
        gary(sd, 140, 110, 0.55, 1, bg=(18, 22, 34), singing=True, t=t)
        gpu(sd, 290, 160, 0.75, 1, bg=(18, 22, 34))
        sd.text((390, 70), "♥", font=F(60), fill=PINK, anchor="mm")
        for k in range(3):
            ph = (t * 0.6 + k / 3) % 1
            note(sd, 230 + k * 50 + 15 * math.sin(t * 3 + k), 230 - ph * 170, mix((18, 22, 34), [PINK, AMBER, TEAL][k], 1 - ph), 0.8)
        mask = Image.new("L", sub.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, sub.width, sub.height), 20, fill=int(255 * va))
        img.paste(sub, (vx0, vy0), mask)
    q = appear(t, 5.2)
    text(d, (px0 + 60, py0 + 675), "“He hit the high note.", F(32, "SemiBold", False), (60, 58, 66), q, bg=scr, slide=0)
    text(d, (px0 + 60, py0 + 717), "The GPU did not.” — a source", F(32, "SemiBold", False), (60, 58, 66), q, bg=scr, slide=0)
    tags = appear(t, 6.6)
    text(d, (px0 + 60, py0 + 780), "#KaraokeGate  #GPUlove", F(32, "Bold", False), (37, 99, 235), tags, bg=scr, slide=0)
    stamp(d, "QUANTACHIP ▼ 4%", (540, 1095), (220, 38, 38), t, 7.6, angle=-4, size=46)

@scene("deal", 9.0)
def s_deal(d, t):
    kicker(d, "THE NEXT MORNING", AMBER, appear(t, 0.0))
    # chat bubbles
    b1 = appear(t, 0.3)
    rrect(d, (90, 210, 760, 330), 30, ORANGE, b1)
    text(d, (130, 270), "Please delete the video.", F(40, "SemiBold", False), (40, 20, 5), b1, bg=ORANGE, slide=0, anchor="lm")
    text(d, (90, 345), "GARY", F(24, "Bold", False), ORANGE, b1)
    b2 = appear(t, 1.5)
    rrect(d, (320, 400, W - 90, 520), 30, VIOLET, b2)
    text(d, (360, 460), "Sure. One small thing…", F(40, "SemiBold", False), (25, 15, 50), b2, bg=VIOLET, slide=0, anchor="lm")
    text(d, (W - 90, 535), "THE BUREAU", F(24, "Bold", False), VIOLET, b2, anchor="ra")
    # contract
    ca = appear(t, 2.8, 0.6)
    x0, y0 = 150, 620 + (1 - ca) * 40
    rrect(d, (x0, y0, W - 150, y0 + 520), 16, PAPER, ca)
    text(d, (x0 + 50, y0 + 45), "EXPORT POLICY", F(44), INK, ca, bg=PAPER, slide=0)
    text(d, (x0 + 50, y0 + 100), "TRANSFER AGREEMENT", F(44), INK, ca, bg=PAPER, slide=0)
    for k in range(4):
        if ca > 0:
            w_ = [560, 600, 480, 580][k]
            d.rounded_rectangle((x0 + 50, y0 + 185 + k * 38, x0 + 50 + w_, y0 + 199 + k * 38), 7,
                                fill=mix(PAPER, (205, 198, 182), ca))
    if ca > 0:
        d.line((x0 + 50, y0 + 440, x0 + 450, y0 + 440), fill=mix(PAPER, INK, ca), width=3)
        text(d, (x0 + 50, y0 + 455), "G. Gary, reluctantly", F(24, "Medium", False), (110, 105, 95), ca, bg=PAPER, slide=0)
    # signature squiggle drawn over time
    sp = clamp((t - 4.0) / 1.4)
    if sp > 0:
        pts = []
        N = int(80 * sp)
        for k in range(N + 1):
            u = k / 80
            pts.append((x0 + 70 + u * 360, y0 + 405 - 28 * math.sin(u * 14) * (1 - u * 0.5) - 10 * math.sin(u * 37)))
        if len(pts) > 1: d.line(pts, fill=(30, 60, 160), width=5, joint="curve")
    stamp(d, "APPROVED", (x0 + 560, y0 + 380), (200, 40, 40), t, 6.0, angle=-14, size=56)

@scene("moral", 7.0)
def s_moral(d, t):
    kicker(d, "THE MORAL", TEAL, appear(t, 0.0))
    f = F(86)
    text(d, (90, 400), "Export policy,", f, WHITE, appear(t, 0.3))
    text(d, (90, 500), "now decided by", f, WHITE, appear(t, 0.5))
    text(d, (90, 600), "whoever has", f, PINK, appear(t, 0.9))
    text(d, (90, 700), "the best leaks.", f, PINK, appear(t, 1.05))
    text(d, (90, 880), "Chip controls? Meet narrative controls.", F(44, "Medium"), MUTED, appear(t, 2.4))

@scene("end", 5.0)
def s_end(d, t):
    a = appear(t, 0.2)
    rrect(d, (90, 400, W - 90, 860), 28, CARD, a, outline=RED, width=3)
    text(d, (540, 460), "SATIRE", F(72), RED, a, bg=CARD, slide=0, anchor="ma")
    for i, s in enumerate(["Gigawatt Gary, Quantachip and the Bureau",
                           "of Strategic Embarrassment are invented.",
                           "Any resemblance to a real karaoke night",
                           "is purely coincidental."]):
        text(d, (540, 600 + i * 55), s, F(34, "Medium", False), WHITE if i < 2 else MUTED, appear(t, 0.6 + i * 0.15), bg=CARD, slide=0, anchor="ma")
    text(d, (540, 960), "ARJUN", F(34, "Bold", False), WHITE, appear(t, 1.6), anchor="ma")

R.TOTAL = sum(s[1] for s in R.SCENES)
OUT = "out_satire"

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "stills":
        times = {"title": 4.5, "gary": 7.5, "memo": 7.5, "bureau": 7.5, "leak": 9.5, "deal": 8.5, "moral": 6.5, "end": 4.5}
        for idx, (name, dur, fn) in enumerate(R.SCENES):
            t = times[name]
            R.frame(idx, t, R.offset(idx) + t).save(f"{OUT}/still_{idx}_{name}.png")
    else:
        for idx, (name, _, _) in enumerate(R.SCENES):
            R.render_scene(idx, f"{OUT}/{idx:02d}_{name}.mp4")
        with open(f"{OUT}/list.txt", "w") as fh:
            for idx, (name, _, _) in enumerate(R.SCENES):
                fh.write(f"file '{idx:02d}_{name}.mp4'\n")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                               "-i", f"{OUT}/list.txt", "-c", "copy", "-movflags", "+faststart",
                               f"{OUT}/The Karaoke Files.mp4"])
        print("done", R.TOTAL)
