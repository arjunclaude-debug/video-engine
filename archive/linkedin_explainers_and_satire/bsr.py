"""BSR companion explainer, reusing the MJE renderer's look and engine."""
import os, subprocess, sys
import render as R
from render import (F, text, rich, rrect, appear, kicker, mix, ease, W, H, BG, CARD,
                    WHITE, MUTED, DIM, BLUE, VIOLET, AMBER, TEAL, RED, GRAY)

R.SCENES.clear()
scene = R.scene

@scene("hook", 5.5)
def s_hook(d, t):
    kicker(d, "BALANCE SHEET RECONCILIATION  ·  MONTH-END", TEAL, appear(t, 0.1))
    f = F(96); y0 = 430
    text(d, (90, y0), "Reconciliations", f, WHITE, appear(t, 0.3))
    text(d, (90, y0 + 118), "still mean", f, WHITE, appear(t, 0.6))
    text(d, (90, y0 + 236), "chasing open", f, AMBER, appear(t, 0.9))
    text(d, (90, y0 + 354), "items by hand.", f, AMBER, appear(t, 1.05))
    text(d, (90, y0 + 520), "What if they explained themselves?", F(48, "Medium"), MUTED, appear(t, 2.6))

@scene("problem", 8.0)
def s_problem(d, t):
    kicker(d, "THE PROBLEM", RED, appear(t, 0.0))
    text(d, (90, 200), "Where the hours go", F(80), WHITE, appear(t, 0.15))
    rows = ["ERP balances pulled by hand",
            "Line-by-line matching in Excel",
            "Open items with no explanation",
            "Aged items rolled month to month"]
    for i, s in enumerate(rows):
        a = appear(t, 0.9 + i * 0.7)
        y = 420 + i * 175
        rrect(d, (90, y, W - 90, y + 140), 22, CARD, a)
        cx, cy = 165, y + 70
        if a > 0:
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=mix(CARD, (60, 30, 38), a))
            k = 11; col = mix(CARD, RED, a)
            d.line((cx - k, cy - k, cx + k, cy + k), fill=col, width=6)
            d.line((cx - k, cy + k, cx + k, cy - k), fill=col, width=6)
        text(d, (230, y + 70), s, F(40, "SemiBold", False), WHITE, a, bg=CARD, slide=0, anchor="lm")

@scene("framework", 8.0)
def s_framework(d, t):
    kicker(d, "THE APPROACH", TEAL, appear(t, 0.0))
    text(d, (90, 200), "Split the work", F(80), WHITE, appear(t, 0.15))
    text(d, (90, 300), "by what each does best", F(80), WHITE, appear(t, 0.3))
    items = [("Automation", "for structure", BLUE, "Pull balances, match, prepare"),
             ("AI", "for intelligence", VIOLET, "Explain open items and variances"),
             ("Humans", "for judgment", AMBER, "Resolve, certify, escalate")]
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
    text(d, (90, 200), "One account, end to end", F(72), WHITE, appear(t, 0.15))
    nodes = [("Oracle ERP", "GL and sub-ledger balances", GRAY, "1"),
             ("RPA bot  ·  UiPath", "Pulls balances, auto-matches items", BLUE, "2"),
             ("AI layer", "Explains open items, flags risky ones", VIOLET, "3"),
             ("Preparer & reviewer", "Resolve, certify and sign off", AMBER, "4"),
             ("Certified reconciliation", "Complete, with a full audit trail", TEAL, "5")]
    top, nh, gap = 330, 140, 46
    starts = [0.8 + i * 0.75 for i in range(len(nodes))]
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
    t0 = starts[-1] + 0.7
    if t > t0:
        cycle = 4.2
        p = ((t - t0) % cycle) / cycle
        seg = p * (len(nodes) - 1)
        i = min(int(seg), len(nodes) - 2)
        f = ease(seg - i)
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
    cards = [("Open-item", "explanations", "Plain-English notes on why each item is open"),
             ("Variance", "flags", "Spots unusual swings against last month"),
             ("Aging", "alerts", "Raises items that have sat too long"),
             ("Ask in", "plain English", "Query balances and open items in chat")]
    cw, ch, g = (W - 180 - 36) // 2, 360, 36
    fs = F(28, "Medium", False)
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
        lines, cur = [], ""
        for w_ in sub.split():
            test = (cur + " " + w_).strip()
            if d.textlength(test, font=fs) > cw - 72:
                lines.append(cur); cur = w_
            else: cur = test
        lines.append(cur)
        for j, ln in enumerate(lines):
            text(d, (x + 36, y + 260 + j * 38), ln, fs, MUTED, a, bg=CARD, slide=0)

@scene("outcome", 7.0)
def s_outcome(d, t):
    kicker(d, "THE RESULT", TEAL, appear(t, 0.0))
    f = F(84); y0 = 380
    rich(d, (90, y0), [("Bots", BLUE), (" do the", WHITE)], f, appear(t, 0.3))
    text(d, (90, y0 + 100), "matching.", f, WHITE, appear(t, 0.45))
    rich(d, (90, y0 + 240), [("AI", VIOLET), (" explains", WHITE)], f, appear(t, 1.2))
    text(d, (90, y0 + 340), "the gaps.", f, WHITE, appear(t, 1.35))
    rich(d, (90, y0 + 480), [("People", AMBER), (" certify", WHITE)], f, appear(t, 2.1))
    text(d, (90, y0 + 580), "the balance.", f, WHITE, appear(t, 2.25))

@scene("cta", 6.0)
def s_cta(d, t):
    text(d, (90, 420), "How does your team", F(84), WHITE, appear(t, 0.2))
    text(d, (90, 520), "clear its", F(84), WHITE, appear(t, 0.35))
    text(d, (90, 620), "open items?", F(84), TEAL, appear(t, 0.5))
    a = appear(t, 1.4)
    rrect(d, (90, 800, 560, 890), 45, CARD, a, outline=TEAL, width=2)
    text(d, (325, 845), "Tell me in the comments", F(32, "SemiBold", False), WHITE, a, bg=CARD, slide=0, anchor="mm")

R.TOTAL = sum(s[1] for s in R.SCENES)
OUT = "out_bsr"

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "stills":
        from PIL import Image
        ims = []
        for idx, (name, dur, fn) in enumerate(R.SCENES):
            t = dur - R.FADE - 0.05 if name != "pipeline" else 9.5
            ims.append(R.frame(idx, t, R.offset(idx) + t).resize((360, 450)))
        sheet = Image.new("RGB", (1440, 900))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 4) * 360, (i // 4) * 450))
        sheet.save(f"{OUT}/contact.png")
    else:
        for idx, (name, _, _) in enumerate(R.SCENES):
            R.render_scene(idx, f"{OUT}/{idx:02d}_{name}.mp4")
        with open(f"{OUT}/list.txt", "w") as fh:
            for idx, (name, _, _) in enumerate(R.SCENES):
                fh.write(f"file '{idx:02d}_{name}.mp4'\n")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                               "-i", f"{OUT}/list.txt", "-c", "copy", "-movflags", "+faststart",
                               f"{OUT}/BSR Automation Explainer.mp4"])
        print("done", R.TOTAL)
