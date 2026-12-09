"""Synth soundtrack for the night drive: synthwave beat + engine + horns + city ambience."""
import math, wave, sys
import numpy as np
sys.path.insert(0, "/home/claude/delhi")

SR = 44100; DUR = 60.0; N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(1)
out = np.zeros(N)
BPM = 100; beat = 60 / BPM
def midi(m): return 440 * 2 ** ((m - 69) / 12)
def env_ad(n, a, d):
    e = np.ones(n); na = int(a * SR); nd = int(d * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / max(1, nd))
    return e
def place(sig, start, gain=1.0):
    s = int(start * SR); e = min(N, s + len(sig))
    if e > s: out[s:e] += sig[: e - s] * gain

def speed(tt):
    if tt < 4.5: return 0
    if tt < 8: return 1.15 * (1 - (1 - (tt - 4.5) / 3.5) ** 2)
    if tt < 47: return 1.15
    if tt < 56.5: return 1.15 * (1 - (tt - 47) / 9.5)
    return 0

beat_on = lambda tt: 5.0 <= tt < 56.5
# drums
k = int(0.35 * SR); kt = np.arange(k) / SR
kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
sn = rng.normal(size=int(0.2 * SR)) * np.exp(-np.arange(int(0.2 * SR)) / SR * 22)
hat = rng.normal(size=int(0.05 * SR)); hat = np.diff(np.concatenate([[0], hat])) * np.exp(-np.arange(len(hat)) / SR * 80)
b = 5.0
while b < 56.5:
    place(kick, b, 0.9)
    for h in range(2): place(hat, b + h * beat / 2, 0.18)
    if int(round((b - 5.0) / beat)) % 2 == 1: place(sn, b, 0.35)
    b += beat
# bass + arp (A minor: Am F C G)
prog = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]
bar = beat * 4
b = 0.0; i = 0
while b < DUR:
    root, chord = prog[i % 4]
    # pad (always)
    n = int(bar * SR) + int(0.5 * SR); pt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * midi(m) * pt + j) + 0.5 * np.sin(2 * np.pi * midi(m) * 1.003 * pt) for j, m in enumerate(chord))
    pe = np.minimum(1, pt / 0.6) * np.minimum(1, (n / SR - pt) / 0.6)
    place(pad * pe, b, 0.05)
    if beat_on(b + 0.01):
        for s8 in range(8):
            nn = int(beat / 2 * SR); nt = np.arange(nn) / SR
            f0 = midi(root - 12 + (12 if s8 % 2 else 0))
            saw = 2 * ((f0 * nt) % 1) - 1
            place(np.convolve(saw, np.ones(12) / 12, "same") * env_ad(nn, 0.005, 0.12), b + s8 * beat / 2, 0.22)
            m = chord[(s8 * 2) % 3] + 12
            sq = np.sign(np.sin(2 * np.pi * midi(m) * nt)) * env_ad(nn, 0.004, 0.06)
            place(sq, b + s8 * beat / 2, 0.035)
    b += bar; i += 1
# engine: low saw whose pitch follows speed
spd = np.array([speed(x) for x in t[::441]]); spd = np.interp(np.arange(N), np.arange(0, N, 441), spd)
freq = 38 + 55 * spd / 1.15
ph = np.cumsum(freq / SR)
eng = (2 * (ph % 1) - 1) + 0.5 * np.sin(2 * np.pi * ph * 2)
eng = np.convolve(eng, np.ones(40) / 40, "same")
out += eng * (0.05 + 0.09 * spd / 1.15) * np.minimum(1, t / 1.5)
# idle rev at start
# city ambience
amb = np.convolve(rng.normal(size=N), np.ones(200) / 200, "same") * 6
out += amb * 0.05
# horns (auto-rickshaw 'pom pom' and car horns)
def horn(f, dur):
    n = int(dur * SR); ht = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * f * ht)) * 0.6 + np.sin(2 * np.pi * f * 1.5 * ht) * 0.4
    return np.convolve(s, np.ones(8) / 8, "same") * np.minimum(1, ht / 0.01) * np.minimum(1, (dur - ht) / 0.02)
for st, f, d in [(10.5, 520, 0.15), (10.75, 520, 0.18), (17.2, 410, 0.35), (24.6, 600, 0.12), (24.8, 600, 0.12), (24.98, 600, 0.2),
                 (33.4, 380, 0.5), (41.2, 520, 0.15), (41.45, 520, 0.18), (49.5, 460, 0.25), (53.0, 600, 0.12), (53.2, 600, 0.2)]:
    place(horn(f, d), st, 0.12)
# brake hiss
n = int(1.2 * SR); place(rng.normal(size=n) * np.exp(-np.arange(n) / SR * 2.5) * 0.08, 47.0)
# master fades
out *= np.minimum(1, t / 0.8) * np.minimum(1, (DUR - t) / 1.5)
out = out / np.abs(out).max() * 0.85
pcm = (out * 32767).astype(np.int16)
with wave.open("/home/claude/delhi/out/music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.stack([pcm, pcm], 1).tobytes())
print("ok")
