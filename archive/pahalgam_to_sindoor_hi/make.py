"""Driver: timings from narration, stills, scene renders, voice track and final mix."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/claude/sindoor")
sys.path.insert(0, "/home/claude/sindoor_hi")
from script import SCENES as SCRIPT
from engine import W, H, FPS, ease_io, clamp
from scenes_hi import SCENE_FN

LEAD, GAP, TAIL = 0.9, 0.55, 1.4
OUT = "/home/claude/sindoor_hi/out"

def timings():
    man = {}
    mp = "/home/claude/sindoor_hi/vo/manifest.json"
    if os.path.exists(mp): man = json.load(open(mp))
    plan = []
    for name, segs in SCRIPT:
        durs = man.get(name) or []
        if len(durs) < len(segs):
            durs = list(durs) + [len(s.split()) / 2.2 for s in segs[len(durs):]]
        S, E, cur = [], [], LEAD
        for d in durs:
            S.append(cur); E.append(cur + d); cur += d + GAP
        dur = round((E[-1] + TAIL) * FPS) / FPS
        plan.append((name, dur, S, E))
    plan.append(("end", 7.0, [0.0], [0.0]))
    return plan

NOFADE_OUT = set(); NOFADE_IN = set()
def frame(plan, idx, t):
    name, dur, S, E = plan[idx]
    img = SCENE_FN[name](t, S, E, dur)
    fi = 1.0 if (idx == 0 and False) or name in NOFADE_IN else clamp(t / (1.2 if idx == 0 else 0.5))
    fo = 1.0 if name in NOFADE_OUT else clamp((dur - t) / (1.5 if name == "end" else 0.5))
    f = min(fi, fo)
    if f < 1: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, ease_io(f))
    return img

def render(plan, idx):
    name, dur, S, E = plan[idx]
    out = f"{OUT}/{idx:02d}_{name}.mp4"; tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for k in range(round(dur * FPS)):
        p.stdin.write(frame(plan, idx, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit("ffmpeg failed " + name)
    os.replace(tmp, out)
    print("rendered", name, dur, flush=True)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    plan = timings()
    names = [p[0] for p in plan]
    cmd = sys.argv[1]
    if cmd == "plan":
        tot = 0
        for n, d, S, E in plan: print(n, d, [round(s, 1) for s in S]); tot += d
        print("TOTAL", round(tot, 1))
    elif cmd == "stills":
        for spec in sys.argv[2:]:
            n, tt = spec.split(":")
            i = names.index(n)
            frame(plan, i, float(tt)).save(f"{OUT}/still_{n}_{tt}.png")
    elif cmd == "render":
        for n in sys.argv[2:]: render(plan, names.index(n))
    elif cmd == "voice":
        import soundfile as sf
        sr = 24000
        total = sum(p[1] for p in plan)
        track = np.zeros(int(total * sr) + sr)
        off = 0.0
        for name, dur, S, E in plan:
            for i, s in enumerate(S if name != "end" else []):
                x, r = sf.read(f"/home/claude/sindoor_hi/vo/{name}_{i}.wav")
                a = int((off + s) * sr); track[a:a + len(x)] += x
            off += dur
        track = track / np.abs(track).max() * 0.9
        sf.write(f"{OUT}/voice.wav", track[: int(total * sr)], sr)
        print("voice", total)
