# Procedural sound design for THE LAST SURVIVOR (no samples, all synthesized). Writes survivor_audio.wav
import numpy as np, wave, sys
SR = 44100
T = 135.0
N = int(SR * T)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def idx(t): return int(t * SR)
def add(sig, t, g=1.0, pan=0.0):
    i = idx(t); j = min(N, i + len(sig))
    if j <= i: return
    s = sig[:j - i] * g
    L[i:j] += s * (1 - pan) * 0.5 * 2 ** 0.5 if False else s * min(1, 1 - pan)
    R[i:j] += s * min(1, 1 + pan)
def tt(d): return np.arange(int(d * SR)) / SR
def env(d, a=0.005, r=6.0):
    t = tt(d); e = np.exp(-t * r); k = max(1, int(a * SR)); e[:k] *= np.linspace(0, 1, k); return e
def lp(x, k):  # simple moving-average lowpass, k samples
    if k <= 1: return x
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(k - 1)])
def noise(d): return rng.standard_normal(int(d * SR))
def fade(x, a, b):
    n = len(x); ka, kb = int(a * SR), int(b * SR)
    e = np.ones(n)
    if ka: e[:ka] = np.linspace(0, 1, ka)
    if kb: e[-kb:] = np.linspace(1, 0, kb)
    return x * e
def reverb(x, g=0.35):
    y = x.copy()
    for d, a in ((0.031, .6), (0.047, .5), (0.071, .45), (0.113, .35), (0.167, .3), (0.241, .22), (0.353, .15)):
        k = int(d * SR); y[k:] += x[:-k] * a * g * 2
    return y

def impact(d=1.2, f0=90, g=1.0, bright=0.6):
    t = tt(d); f = f0 * np.exp(-t * 6) + 30
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.002, 4)
    s += bright * lp(noise(d), 6) * env(d, 0.001, 18)
    return reverb(s) * g
def thud(g=0.5, f0=70): return impact(0.35, f0, g, 0.25)
def step(g=0.15): return lp(noise(0.08), 12) * env(0.08, 0.001, 50) * g
def whoosh(d, g=0.5, rise=True):
    n = noise(d); e = np.linspace(0, 1, len(n)) ** 2 if rise else np.sin(np.linspace(0, np.pi, len(n)))
    return lp(n, 18) * e * g * 2
def drone(d, f, g, wob=0.3):
    t = tt(d); s = sum(np.sin(2 * np.pi * f * h * t + wob * np.sin(2 * np.pi * 0.1 * h * t)) / h for h in (1, 2, 3, 5))
    return fade(s, min(2, d / 3), min(2, d / 3)) * g
def crackle(d, g):
    x = np.zeros(int(d * SR)); k = rng.integers(0, len(x), int(d * 40)); x[k] = rng.uniform(-1, 1, len(k)); return lp(x, 3) * g

# ---------- forest 0-20
add(fade(lp(noise(20.5), 40) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * tt(20.5))), 1.5, 1.5), 0, 0.5)
for a, b in ((0.2, 5.0), (7.6, 11.0), (14.1, 20.0)):
    t = a
    while t < b: add(step(0.12), t, pan=0.15 if int(t / 0.55) % 2 else -0.15); t += 0.55
wh = lp(noise(6), 25) * np.abs(np.sin(2 * np.pi * 3.1 * tt(6))) * np.sin(np.linspace(0, np.pi, int(6 * SR)))
add(reverb(wh, 0.6), 8.0, 0.35, pan=-0.6)
add(drone(5.5, 41, 0.0) + np.linspace(0, 1, int(5.5 * SR)) * drone(5.5, 41, 0.55, 0.1), 14.8, 1.0)
# ---------- village 20-45
add(fade(lp(noise(25), 40), 1, 1), 20, 0.28)
for t in (21.0, 21.55, 22.1, 22.65, 24.4, 24.95, 25.5, 26.05): add(step(0.14), t)
for t in (22.4, 25.1, 27.3, 41.7): add(reverb(np.sin(2 * np.pi * (180 + 60 * np.sin(2 * np.pi * 7 * tt(0.6))) * tt(0.6)) * env(0.6, 0.05, 4), 0.6), t, 0.12)
for t in np.arange(29.2, 38.5, 1.35): add(lp(noise(0.25), 3) * env(0.25, 0.01, 14), t, 0.12)
add(np.linspace(0, 1, int(11 * SR)) ** 2 * drone(11, 55, 0.4), 28.2)
add(impact(2.2, 75, 1.4), 39.2)
for t in (40.3, 41.0, 41.7, 42.4): add(thud(0.35, 55), t)
add(impact(1.0, 50, 0.9, 0.2), 43.2); add(impact(1.0, 50, 1.0, 0.2), 44.2)
# ---------- chase 45-73
add(impact(3.0, 60, 1.8, 1.2), 45.05)
add(fade(lp(noise(2.0), 6), 0.05, 1.0) * 0.8, 45.05)
gt = tt(2.6); growl = np.sign(np.sin(2 * np.pi * (60 + 12 * np.sin(2 * np.pi * 5 * gt)) * gt)) * 0.5 + lp(noise(2.6), 30) * 1.2
add(reverb(fade(growl, 0.2, 0.8), 0.5) * 0.45, 46.2)
add(reverb(fade(growl, 0.2, 0.8), 0.5) * 0.3, 49.1)
t = 51.0
while t < 66.3: add(step(0.2), t, pan=0.2 if int(t / 0.27) % 2 else -0.2); t += 0.27
t = 49.5
while t < 67.8: add(thud(0.75, 45), t); t += 0.42
for b in np.arange(50.0, 68.0, 0.5): add(impact(0.25, 120, 0.35, 0.0), b)
for b in np.arange(50.25, 68.0, 0.5): add(lp(noise(0.05), 2) * env(0.05, 0.001, 60), b, 0.15)
add(drone(18, 73.4, 0.18), 50)
add(impact(2.0, 70, 1.2, 1.0), 50.9)
add(impact(2.5, 60, 1.4, 1.1), 61.0)
add(impact(3.0, 40, 2.0, 0.8), 68.5)
add(fade(lp(noise(3.5), 5), 0.1, 1.5) * 0.5, 69.25)
add(whoosh(3.6, 0.6), 69.5)
add(impact(1.5, 45, 1.4, 0.4), 75.6)
# ---------- cave 75-105
r2 = np.random.default_rng(3)
for t in sorted(r2.uniform(76, 100, 14)):
    d = 0.25; f = r2.uniform(900, 1600)
    add(reverb(np.sin(2 * np.pi * f * tt(d) * (1 + 0.6 * np.exp(-tt(d) * 30))) * env(d, 0.001, 25), 0.9), t, 0.12, pan=r2.uniform(-0.7, 0.7))
hum = drone(30, 55, 0.25, 0.6) + drone(30, 82.4, 0.12, 0.8)
hum *= np.linspace(0.4, 1.0, len(hum))
add(hum, 75.5)
ch = drone(9, 110, 0.0)
c_t = tt(9); choir = sum(np.sin(2 * np.pi * f * c_t + 2 * np.sin(2 * np.pi * 0.3 * c_t)) for f in (220, 261.6, 329.6, 392))
choir *= (np.linspace(0, 1, len(c_t)) ** 3); choir[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
add(reverb(choir, 0.8) * 0.09, 87.0)
add(whoosh(2.2, 0.8), 96.4)
rt = tt(2.0); riser = np.sin(2 * np.pi * np.cumsum(200 + 900 * (rt / 2) ** 2) / SR) * (rt / 2) ** 2
add(riser * 0.3, 96.6)
add(impact(3.0, 55, 1.8, 0.9), 98.6)
add(whoosh(4.0, 0.9), 101.0)
add(drone(4, 36, 0.6, 1.5) * np.linspace(0, 1, int(4 * SR)), 101)
# ---------- void 105-135
vt = 27.5
add(fade(lp(noise(vt), 60) * 0.7 + crackle(vt, 0.25), 1.0, 0.1), 105.0, 0.5)
add(drone(27, 32.7, 0.35, 0.2), 105.3)
add(impact(0.6, 300, 0.6, 1.0), 115.0)
mt = tt(9); met = np.sin(2 * np.pi * np.cumsum(80 + 160 * (mt / 9) ** 1.5) / SR) * np.sin(2 * np.pi * 437 * mt) * (mt / 9) ** 2
add(reverb(met, 0.5) * 0.35, 115.2)
add(thud(0.35, 60), 124.2); add(thud(0.35, 60), 124.8)
dz = tt(2.0); add(np.sin(2 * np.pi * np.cumsum(100 + 1400 * (dz / 2) ** 3) / SR) * (dz / 2) ** 2 * 0.35, 130.5)
boom = tt(2.5); bs = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-boom * 1.2) + 25) / SR) * env(2.5, 0.003, 1.3)
add(reverb(bs + lp(noise(2.5), 4) * env(2.5, 0.001, 6) * 0.8, 0.5) * 2.2, 132.5)

mix = np.stack([L, R], 1)
mix /= (np.abs(mix).max() + 1e-9)
mix = np.tanh(mix * 2.2) / np.tanh(2.2)
mix *= 0.92
out = sys.argv[1] if len(sys.argv) > 1 else 'survivor_audio.wav'
w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print('audio ok', out)
