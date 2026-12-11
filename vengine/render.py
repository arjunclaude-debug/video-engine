"""Render a video project in one language.

    python -m vengine.render PROJECT_DIR LANG COMMAND [args] [--jobs N]

COMMAND
    plan                 scene durations from the voiced narration
    voice                voice every narration segment (skips ones already done)
    stills NAME:T ...    save frames, e.g. stills rise:12 monsoon:30
    render [NAMES]       render scenes (all if none named) to one MP4 each
    mix                  join scenes, lay narration over a music pad, write the final MP4 + upload metadata
    all                  voice, render, mix

A project folder holds project.json, scenes.py (SCENE_FN dict) and script_<lang>.py (SCENES list).
"""
import importlib, json, os, subprocess, sys, time
from multiprocessing import get_context
from pathlib import Path

LEAD, GAP, TAIL = 0.9, 0.55, 1.4

class Project:
    def __init__(self, folder, lang):
        os.environ["LANG_V"] = lang                 # read by vengine.lib at import
        self.dir = Path(folder).resolve()
        self.lang = lang
        self.meta = json.load(open(self.dir / "project.json", encoding="utf-8"))
        if str(self.dir) not in sys.path: sys.path.insert(0, str(self.dir))
        self.script = importlib.import_module("script_" + lang).SCENES
        from .paths import OUT
        self.out = OUT / self.meta["slug"] / lang
        self.vo = self.out / "vo"
        self.out.mkdir(parents=True, exist_ok=True)
        self._scenes = None

    @property
    def scene_fn(self):
        if self._scenes is None:
            self._scenes = importlib.import_module("scenes").SCENE_FN
        return self._scenes

    def timings(self):
        man_p = self.vo / "manifest.json"
        man = json.load(open(man_p)) if man_p.exists() else {}
        plan = []
        for name, segs in self.script:
            durs = list(man.get(name) or [])
            durs += [len(s.split()) / 2.4 for s in segs[len(durs):]]   # rough guess until voiced
            S, E, cur = [], [], LEAD
            for d in durs:
                S.append(cur); E.append(cur + d); cur += d + GAP
            tail = TAIL + self.meta.get("extra_tail", {}).get(name, 0)
            plan.append((name, round((E[-1] + tail) * 30) / 30, S, E))
        plan.append(("end", float(self.meta.get("end_card_seconds", 8.0)), [0.0], [0.0]))
        return plan

    def frame(self, plan, idx, t):
        from PIL import Image
        from .lib import W, H, ease_io, clamp
        name, dur, S, E = plan[idx]
        img = self.scene_fn[name](t, S, E, dur)
        last = idx == len(plan) - 1
        if self.meta.get("dissolve") and not last and plan[idx + 1][0] != "end":
            # dissolve into the next scene's first frame instead of dipping to black
            D = float(self.meta.get("dissolve_seconds", 0.7))
            fi = clamp(t / 1.2) if idx == 0 else 1.0
            if t > dur - D:
                nxt = self._first_frame(plan, idx + 1)
                img = Image.blend(img, nxt, ease_io((t - (dur - D)) / D))
            if fi < 1: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, ease_io(fi))
            return img
        prev_dissolves = self.meta.get("dissolve") and idx > 0 and name != "end"
        fi = 1.0 if prev_dissolves else clamp(t / (1.2 if idx == 0 else 0.5))
        fo = clamp((dur - t) / (1.5 if name == "end" else 0.5))
        f = min(fi, fo)
        if f < 1: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, ease_io(f))
        return img

    _ff = {}
    def _first_frame(self, plan, idx):
        if idx not in self._ff:
            name, dur, S, E = plan[idx]
            self._ff[idx] = self.scene_fn[name](0.0, S, E, dur)
        return self._ff[idx]

    def render_scene(self, plan, idx):
        from .lib import W, H, FPS
        name, dur, S, E = plan[idx]
        out = self.out / f"{idx:02d}_{name}.mp4"
        tmp = self.out / f"{idx:02d}_{name}.tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19",
                              "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), str(tmp)],
                             stdin=subprocess.PIPE)
        for k in range(round(dur * FPS)):
            p.stdin.write(self.frame(plan, idx, k / FPS).tobytes())
        p.stdin.close()
        if p.wait() != 0: raise RuntimeError("ffmpeg failed on " + name)
        os.replace(tmp, out)
        return name

# --------------------------------------------------------------- parallel workers
_P = None
def _init(folder, lang):
    global _P
    _P = Project(folder, lang)
def _work(idx):
    t0 = time.time(); name = _P.render_scene(_P.timings(), idx)
    return f"rendered {_P.lang} {name} in {time.time() - t0:.0f}s"

def render(proj, names=None, jobs=1):
    plan = proj.timings(); allnames = [p[0] for p in plan]
    todo = [allnames.index(n) for n in (names or allnames)]
    todo.sort(key=lambda i: -plan[i][1])          # longest first keeps workers busy
    if jobs <= 1:
        for i in todo: print("rendered", proj.lang, proj.render_scene(plan, i), flush=True)
        return
    with get_context("spawn").Pool(jobs, _init, (str(proj.dir), proj.lang)) as pool:
        for msg in pool.imap_unordered(_work, todo): print(msg, flush=True)

def voice(proj):
    from .tts import voice_script
    voice_script(proj.script, proj.lang, str(proj.vo))

def mix(proj):
    import numpy as np
    import soundfile as sf
    from .music import make_pad
    plan = proj.timings()
    total = sum(p[1] for p in plan)
    sr = 24000
    track = np.zeros(int(total * sr) + sr); off = 0.0
    for name, dur, S, E in plan:
        if name != "end":
            for i, s in enumerate(S):
                x, _ = sf.read(proj.vo / f"{name}_{i}.wav")
                a = int((off + s) * sr); track[a:a + len(x)] += x
        off += dur
    track = track / (np.abs(track).max() or 1) * 0.9
    sf.write(proj.out / "voice.wav", track[: int(total * sr)], sr)
    make_pad(total + 1, proj.out / "pad.wav")
    files = [proj.out / f"{i:02d}_{p[0]}.mp4" for i, p in enumerate(plan)]
    missing = [f.name for f in files if not f.exists()]
    if missing: raise SystemExit("not rendered yet: " + ", ".join(missing))
    lst = proj.out / "list.txt"
    lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(proj.out / "video.mp4")], check=True)
    yt = proj.meta["youtube"][proj.lang]
    final = proj.out / (yt["file_name"] + ".mp4")
    fc = ("[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,asplit[v1][v2];"
          "[2:a]aresample=44100,volume=0.55,lowpass=f=3000[m];"
          "[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];"
          "[md][v2]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(proj.out / "video.mp4"), "-i", str(proj.out / "voice.wav"),
                    "-i", str(proj.out / "pad.wav"), "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    meta = {"file": final.name, "title": yt["title"], "description": yt["description"], "tags": yt.get("tags", []),
            "language": proj.lang, "privacy_status": "private", "made_for_kids": False, "notify_subscribers": False}
    json.dump(meta, open(proj.out / (yt["file_name"] + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"final {final}  ({total:.1f} s)")
    pub = os.environ.get("VENGINE_PUBLISH_DIR")        # e.g. a Google Drive folder synced by Drive for desktop
    if pub:
        import shutil
        Path(pub).mkdir(parents=True, exist_ok=True)
        shutil.copy2(proj.out / (yt["file_name"] + ".json"), Path(pub) / (yt["file_name"] + ".json"))
        shutil.copy2(final, Path(pub) / final.name)      # video last, so a watcher sees the metadata first
        print("published to", pub)

def main(argv):
    jobs = 1
    if "--jobs" in argv:
        i = argv.index("--jobs"); jobs = int(argv[i + 1]); del argv[i:i + 2]
    if len(argv) < 3: raise SystemExit(__doc__)
    folder, lang, cmd, rest = argv[0], argv[1], argv[2], argv[3:]
    proj = Project(folder, lang)
    if cmd == "plan":
        tot = 0
        for n, d, S, E in proj.timings(): print(f"{n:12s} {d:6.1f}s"); tot += d
        print(f"TOTAL {tot:.1f}s")
    elif cmd == "voice": voice(proj)
    elif cmd == "stills":
        plan = proj.timings(); names = [p[0] for p in plan]
        for spec in rest:
            n, t = spec.split(":")
            p = proj.out / f"still_{n}_{t}.png"
            proj.frame(plan, names.index(n), float(t)).save(p); print(p)
    elif cmd == "render": render(proj, rest or None, jobs)
    elif cmd == "mix": mix(proj)
    elif cmd == "all":
        voice(proj); render(proj, None, jobs); mix(proj)
    else: raise SystemExit(__doc__)

if __name__ == "__main__":
    main(sys.argv[1:])
