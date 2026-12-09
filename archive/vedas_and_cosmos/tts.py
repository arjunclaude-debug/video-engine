"""Voice every segment with Kokoro (am_michael) and write a timing manifest."""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
sys.path.insert(0, "/home/claude/veda")
from script import SCENES

os.makedirs("/home/claude/veda/vo", exist_ok=True)
k = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
man = {}
for name, segs in SCENES:
    man[name] = []
    for i, text in enumerate(segs):
        path = f"/home/claude/veda/vo/{name}_{i}.wav"
        if not os.path.exists(path):
            s, sr = k.create(text, voice="am_michael", speed=1.06, lang="en-us")
            sf.write(path, s, sr)
        x, sr = sf.read(path)
        man[name].append(round(len(x) / sr, 3))
        print(name, i, man[name][-1], flush=True)
    json.dump(man, open("/home/claude/veda/vo/manifest.json", "w"), indent=1)
print("DONE")
