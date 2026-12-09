"""python3 tts.py en|hi : voice every segment with Kokoro and write vo_<lang>/manifest.json"""
import json, os, sys
import soundfile as sf
from kokoro_onnx import Kokoro
L = sys.argv[1]
sys.path.insert(0, "/home/claude/after")
SCENES = __import__("script_" + L).SCENES
D = f"/home/claude/after/vo_{L}"; os.makedirs(D, exist_ok=True)
k = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
V = dict(en=("am_michael", 1.06, "en-us"), hi=("hm_omega", 1.0, "hi"))[L]
man = {}
for name, segs in SCENES:
    man[name] = []
    for i, text in enumerate(segs):
        p = f"{D}/{name}_{i}.wav"
        if not os.path.exists(p):
            s, sr = k.create(text, voice=V[0], speed=V[1], lang=V[2]); sf.write(p, s, sr)
        x, sr = sf.read(p); man[name].append(round(len(x) / sr, 3))
        print(name, i, man[name][-1], flush=True)
    json.dump(man, open(f"{D}/manifest.json", "w"), indent=1)
print("DONE")
