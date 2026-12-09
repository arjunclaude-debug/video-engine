"""Soft ambient pad: slow chord changes, sine partials with gentle detune and long fades."""
import wave, sys
import numpy as np

SR = 44100
dur = float(sys.argv[1])
out = sys.argv[2]
n = int(SR * dur)
t = np.arange(n) / SR
midi = lambda m: 440 * 2 ** ((m - 69) / 12)
chords = [[45, 52, 57, 60, 64], [41, 48, 53, 57, 64], [48, 55, 60, 64, 67], [43, 50, 55, 59, 62]]
seg = 12.0
sig = np.zeros(n)
for i in range(int(dur / seg) + 2):
    ch = chords[i % len(chords)]
    start = i * seg - 3
    env = np.clip((t - start) / 4, 0, 1) * np.clip((start + seg + 6 - t) / 5, 0, 1)
    env = env ** 1.5
    if env.max() == 0: continue
    for k, m in enumerate(ch):
        f = midi(m)
        amp = 0.16 / (1 + 0.35 * k)
        for det in (-0.12, 0.12):
            sig += amp * env * np.sin(2 * np.pi * (f + det) * t + k)
        sig += amp * 0.12 * env * np.sin(2 * np.pi * 2 * f * t)
# slow tremolo for movement
sig *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t)
fade = np.clip(t / 3, 0, 1) * np.clip((dur - t) / 4, 0, 1)
sig *= fade
sig = sig / np.abs(sig).max() * 0.22
pcm = (sig * 32767).astype(np.int16)
st = np.stack([pcm, pcm], axis=1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print("ok")
