import json, os, sys, torch, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from TTS.utils.synthesizer import Synthesizer
sys.path.insert(0, "/home/claude/after"); import script_hi as SC
torch.set_num_threads(2)
S = Synthesizer(tts_checkpoint="hi/fastpitch/best_model.pth", tts_config_path="hi/fastpitch/config.json",
                tts_speakers_file="hi/fastpitch/speakers.pth", vocoder_checkpoint="hi/hifigan/best_model.pth",
                vocoder_config="hi/hifigan/config.json", use_cuda=False)
D = "/home/claude/after/vo_hi2"; os.makedirs(D, exist_ok=True)
man = {}
for name, segs in SC.SCENES:
    man[name] = []
    for i, text in enumerate(segs):
        p = f"{D}/{name}_{i}.wav"
        if not os.path.exists(p):
            w = np.array(S.tts(text.replace("।", "."), speaker_name="male"), np.float32)
            w = resample_poly(w, 160, 147)                      # 22050 -> 24000
            a = np.abs(w); thr = a.max() * 0.02
            idx = np.where(a > thr)[0]; w = w[max(0, idx[0] - 1200): idx[-1] + 2400]
            # consistent loudness across segments (speech-active RMS)
            act = w[np.abs(w) > thr]; w = w * (0.08 / np.sqrt((act ** 2).mean()))
            w = np.clip(w, -0.98, 0.98)
            fi = np.linspace(0, 1, 240); w[:240] *= fi; w[-480:] *= np.linspace(1, 0, 480)
            sf.write(p, w, 24000)
        x, sr = sf.read(p); man[name].append(round(len(x) / sr, 3)); print(name, i, man[name][-1], flush=True)
json.dump(man, open(D + "/manifest.json", "w"), indent=1)
print("DONE")
