"""Soft ambient pad under the narration: slow chord changes, detuned sines, long fades."""
import wave
import numpy as np

SR = 44100
CHORDS = [[45, 52, 57, 60, 64], [41, 48, 53, 57, 64], [48, 55, 60, 64, 67], [43, 50, 55, 59, 62]]

def make_pad(seconds, out_path, seg=12.0):
    n = int(SR * seconds)
    sig = np.zeros(n)
    midi = lambda m: 440 * 2 ** ((m - 69) / 12)
    for i in range(int(seconds / seg) + 2):
        ch = CHORDS[i % len(CHORDS)]
        start = i * seg - 3
        a, b = max(0, int(start * SR)), min(n, int((start + seg + 6) * SR))
        if b <= a: continue
        t = np.arange(a, b) / SR
        env = (np.clip((t - start) / 4, 0, 1) * np.clip((start + seg + 6 - t) / 5, 0, 1)) ** 1.5
        part = np.zeros(b - a)
        for k, m in enumerate(ch):
            f = midi(m); amp = 0.16 / (1 + 0.35 * k)
            for det in (-0.12, 0.12):
                part += amp * np.sin(2 * np.pi * (f + det) * t + k)
            part += amp * 0.12 * np.sin(2 * np.pi * 2 * f * t)
        sig[a:b] += env * part
    t = np.arange(n) / SR
    sig *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t)
    sig *= np.clip(t / 3, 0, 1) * np.clip((seconds - t) / 4, 0, 1)
    sig = sig / (np.abs(sig).max() or 1) * 0.22
    pcm = (sig * 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.stack([pcm, pcm], 1).tobytes())
