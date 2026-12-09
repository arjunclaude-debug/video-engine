"""Narration voices. English: Kokoro (am_michael). Hindi: AI4Bharat Indic-TTS FastPitch + HiFi-GAN (male).
Every segment is trimmed, loudness-matched and written at 24 kHz, and durations go to manifest.json."""
import json, os
import numpy as np
import soundfile as sf
from .paths import MODELS

SR = 24000

def _finish(w, sr):
    w = np.asarray(w, np.float32)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(SR, sr); w = resample_poly(w, SR // g, sr // g).astype(np.float32)
    a = np.abs(w); thr = a.max() * 0.02
    idx = np.where(a > thr)[0]
    w = w[max(0, idx[0] - 1200): idx[-1] + 2400]
    act = w[np.abs(w) > thr]
    w = w * (0.08 / np.sqrt((act ** 2).mean()))           # same speech loudness for every segment
    w = np.clip(w, -0.98, 0.98)
    w[:240] *= np.linspace(0, 1, 240); w[-480:] *= np.linspace(1, 0, 480)
    return w

class English:
    def __init__(self, voice="am_michael", speed=1.06):
        from kokoro_onnx import Kokoro
        d = MODELS / "kokoro"
        self.k = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))
        self.voice, self.speed = voice, speed
    def say(self, text):
        s, sr = self.k.create(text, voice=self.voice, speed=self.speed, lang="en-us")
        return _finish(s, sr)

class Hindi:
    def __init__(self, speaker="male"):
        import torch
        from TTS.utils.synthesizer import Synthesizer
        torch.set_num_threads(max(1, (os.cpu_count() or 2) - 1))
        d = MODELS / "indic_hi" / "hi"
        cfg = d / "fastpitch" / "config.json"
        c = json.load(open(cfg, encoding="utf-8"))
        spk = str(d / "fastpitch" / "speakers.pth")
        if c.get("speakers_file") != spk:                   # the shipped config points at a training path
            c["speakers_file"] = spk; c.get("model_args", {})["speakers_file"] = spk
            json.dump(c, open(cfg, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        self.s = Synthesizer(tts_checkpoint=str(d / "fastpitch" / "best_model.pth"), tts_config_path=str(cfg),
                             tts_speakers_file=spk, vocoder_checkpoint=str(d / "hifigan" / "best_model.pth"),
                             vocoder_config=str(d / "hifigan" / "config.json"), use_cuda=torch.cuda.is_available())
        self.speaker = speaker
    def say(self, text):
        w = self.s.tts(text.replace("।", "."), speaker_name=self.speaker)   # the model's vocabulary has '.' not '।'
        return _finish(w, 22050)

def voice_script(scenes, lang, out_dir):
    """scenes: [(name, [segment, ...]), ...]. Skips segments already voiced; returns the manifest."""
    os.makedirs(out_dir, exist_ok=True)
    engine = None
    man = {}
    for name, segs in scenes:
        man[name] = []
        for i, text in enumerate(segs):
            p = os.path.join(out_dir, f"{name}_{i}.wav")
            if not os.path.exists(p):
                engine = engine or (English() if lang == "en" else Hindi())
                sf.write(p, engine.say(text), SR)
            x, sr = sf.read(p)
            man[name].append(round(len(x) / sr, 3))
            print("voiced", lang, name, i, man[name][-1], flush=True)
    json.dump(man, open(os.path.join(out_dir, "manifest.json"), "w"), indent=1)
    return man
