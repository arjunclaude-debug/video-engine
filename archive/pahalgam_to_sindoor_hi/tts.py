"""Voice every segment with Kokoro (am_michael) and write a timing manifest."""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
sys.path.insert(0, "/home/claude/sindoor_hi")
from script import SCENES

os.makedirs("/home/claude/sindoor_hi/vo", exist_ok=True)
k = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
man = {}
for name, segs in SCENES:
    man[name] = []
    for i, text in enumerate(segs):
        path = f"/home/claude/sindoor_hi/vo/{name}_{i}.wav"
        if not os.path.exists(path):
            s, sr = k.create(text, voice="hm_omega", speed=1.0, lang="hi")
            sf.write(path, s, sr)
        x, sr = sf.read(path)
        man[name].append(round(len(x) / sr, 3))
        print(name, i, man[name][-1], flush=True)
    json.dump(man, open("/home/claude/sindoor_hi/vo/manifest.json", "w"), indent=1)
print("DONE")
