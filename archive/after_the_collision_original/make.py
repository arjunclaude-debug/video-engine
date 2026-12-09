"""LANG_V=en|hi python3 make.py plan|stills name:t ...|render names...|voice|mix"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/claude/after")
L = os.environ.get("LANG_V", "en")
SCRIPT = __import__("script_" + L).SCENES
from lib import W, H, FPS, ease_io, clamp
from scenes import SCENE_FN

LEAD, GAP, TAIL = 0.9, 0.55, 1.4
VO = f"/home/claude/after/vo_{L}"
OUT = f"/home/claude/after/out_{L}"

def timings():
    man = json.load(open(VO + "/manifest.json")) if os.path.exists(VO + "/manifest.json") else {}
    plan = []
    for name, segs in SCRIPT:
        durs = man.get(name) or []
        if len(durs) < len(segs): durs = list(durs) + [len(s.split()) / 2.4 for s in segs[len(durs):]]
        S, E, cur = [], [], LEAD
        for d in durs: S.append(cur); E.append(cur + d); cur += d + GAP
        tail = TAIL + (1.0 if name in ("title", "close") else 0)
        plan.append((name, round((E[-1] + tail) * FPS) / FPS, S, E))
    plan.append(("end", 8.0, [0.0], [0.0]))
    return plan

def frame(plan, idx, t):
    name, dur, S, E = plan[idx]
    img = SCENE_FN[name](t, S, E, dur)
    fi = clamp(t / (1.2 if idx == 0 else 0.5))
    fo = clamp((dur - t) / (1.5 if name == "end" else 0.5))
    f = min(fi, fo)
    if f < 1: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, ease_io(f))
    return img

def render(plan, idx):
    name, dur, S, E = plan[idx]
    out = f"{OUT}/{idx:02d}_{name}.mp4"; tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for k in range(round(dur * FPS)):
        p.stdin.write(frame(plan, idx, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit("ffmpeg failed " + name)
    os.replace(tmp, out)
    print("rendered", L, name, dur, flush=True)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    plan = timings(); names = [p[0] for p in plan]
    cmd = sys.argv[1]
    if cmd == "plan":
        tot = 0
        for n, d, S, E in plan: print(n, d, [round(s, 1) for s in S]); tot += d
        print("TOTAL", round(tot, 1))
    elif cmd == "stills":
        for spec in sys.argv[2:]:
            n, tt = spec.split(":"); i = names.index(n)
            frame(plan, i, float(tt)).save(f"{OUT}/still_{n}_{tt}.png")
    elif cmd == "render":
        todo = sys.argv[2:] or names
        for n in todo: render(plan, names.index(n))
    elif cmd == "voice":
        import soundfile as sf
        sr = 24000; total = sum(p[1] for p in plan)
        track = np.zeros(int(total * sr) + sr); off = 0.0
        for name, dur, S, E in plan:
            for i, s in enumerate(S if name != "end" else []):
                x, r = sf.read(f"{VO}/{name}_{i}.wav"); a = int((off + s) * sr); track[a:a + len(x)] += x
            off += dur
        track = track / np.abs(track).max() * 0.9
        sf.write(f"{OUT}/voice.wav", track[: int(total * sr)], sr); print("voice", total)
