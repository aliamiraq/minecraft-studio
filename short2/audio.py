# WRONG CAT - synthesized sound design + phonk score (no samples). Usage: python3 short2/audio.py out.wav
import numpy as np, wave, sys
SR = 44100
DUR = 22.0
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
BPM = 130.0; BEAT = 60 / BPM; DROP = 8.0
STEP_TIMES = [DROP + k * BEAT for k in range(14, 23)]
CUTS = [1.0, 3.0, 4.2, 5.8, 7.2, 8.0, 8.6, 11.0, 12.6, 13.4, 14.4, 17.0, 18.6, 20.2]

def tt(d): return np.arange(int(d * SR)) / SR
def add(sig, t, g=1.0, pan=0.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if j <= i or i < 0: return
    s = sig[:j - i] * g
    L[i:j] += s * min(1, 1 - pan); R[i:j] += s * min(1, 1 + pan)
def env(d, a=0.003, r=6.0):
    t = tt(d); e = np.exp(-t * r); k = max(1, int(a * SR)); e[:k] *= np.linspace(0, 1, k); return e
def lp(x, k):
    if k <= 1: return x
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(k - 1)])
def hp(x, k): return x - lp(x, k)
def noise(d): return rng.standard_normal(int(d * SR))
def sweep(f, d):
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def reverb(x, g=0.35):
    y = x.copy()
    for d, a in ((0.029, .6), (0.043, .5), (0.067, .45), (0.109, .35), (0.161, .3), (0.233, .22), (0.347, .15), (0.51, .1)):
        k = int(d * SR); y[k:] += x[:-k] * a * g * 2
    return y
def sq(f, d): return np.sign(np.sin(2 * np.pi * f * tt(d)))

# ---------------- instruments
def kick(d=0.45):
    t = tt(d); f = 140 * np.exp(-t * 28) + 45
    return np.tanh(2.2 * sweep(f, d) * env(d, 0.001, 7))
def bass808(note_hz, d=0.9, glide_from=None):
    t = tt(d)
    f = np.full(len(t), note_hz)
    if glide_from: f = note_hz + (glide_from - note_hz) * np.exp(-t * 18)
    s = sweep(f, d) * env(d, 0.002, 2.2)
    return np.tanh(3.0 * s) * 0.8
def clap(d=0.25):
    n = hp(noise(d), 6) * env(d, 0.001, 22)
    return reverb(n, 0.3) * 0.6
def hat(d=0.06, open_=False):
    return hp(noise(d), 2) * env(d, 0.0005, 18 if open_ else 70) * 0.35
def cowbell(f, d=0.28):
    s = 0.6 * sq(f, d) + 0.4 * sq(f * 1.48, d)
    s = lp(hp(s, 12), 3)
    return reverb(s * env(d, 0.001, 11), 0.25) * 0.32
def meow(d=0.7, pitch=1.0):
    t = tt(d)
    f0 = pitch * (520 + 380 * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t))
    s = sum(np.sin(2 * np.pi * np.cumsum(f0 * h) / SR) / h ** 1.3 for h in range(1, 7))
    form = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.5
    return reverb(s * form * 0.25, 0.2)
def impact(d=1.6, f0=95, g=1.0, bright=0.7):
    t = tt(d); f = f0 * np.exp(-t * 5) + 28
    s = sweep(f, d) * env(d, 0.002, 2.5)
    s += bright * lp(noise(d), 5) * env(d, 0.001, 14)
    return reverb(s, 0.4) * g
def whoosh(d=0.35, g=0.35):
    t = tt(d); e = np.sin(np.pi * t / d) ** 2
    return lp(noise(d), 9) * e * g
def stomp():
    a = impact(0.7, 70, 0.9, 0.9); b = 0.4 * lp(noise(0.3), 3) * env(0.3, 0.001, 25)
    a[:len(b)] += b
    return a
def riser(d):
    t = tt(d); u = t / d
    s = lp(noise(d), max(2, 30)) * u ** 2 * 0.5
    f = 180 + 900 * u ** 2
    s += 0.25 * np.sin(2 * np.pi * np.cumsum(f) / SR) * u ** 2
    return s
def pad(d, freqs, g=0.12):
    t = tt(d); s = np.zeros(len(t))
    for f in freqs:
        for det in (-0.4, 0.4):
            ph = (f + det) * t
            s += 2 * (ph % 1) - 1
    s = lp(s, 40)
    e = np.minimum(1, t / 1.2) * np.minimum(1, (d - t) / 0.8)
    return s * e * g / len(freqs)

# ---------------- intro (0 - 8 s): eerie night
add(lp(noise(8.0), 60) * 0.3, 0.0)                                  # wind
for k in range(40):                                                  # crickets
    t0 = rng.uniform(0, 7.5)
    c = np.sin(2 * np.pi * 4300 * tt(0.08)) * env(0.08, 0.002, 40) * 0.05
    add(c, t0, pan=rng.uniform(-0.8, 0.8))
add(pad(8.0, [87.3, 103.8, 130.8], 0.4), 0.0)                      # F minor drone
def clank(d=0.9):
    t = tt(d)
    s = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((523, .5), (1187, .35), (1913, .25), (2741, .18), (3529, .12)))
    return reverb(s * env(d, 0.0005, 9) + hp(noise(d), 2) * env(d, 0.0005, 60) * 0.6, 0.35) * 0.7
add(clank(), 0.17, 1.0); add(impact(0.7, 70, 0.9, 0.4), 0.17)        # padlock SLAMS (hook)
add(hp(noise(0.5), 3) * env(0.5, 0.02, 5) * 0.35, 0.3, pan=-0.2)      # cat hiss
add(clank(0.5) * 0.4, 0.45, pan=0.3)                                  # rattle
add(meow(0.6, 1.15), 2.1, 0.75, pan=0.3)                             # caged cat
for k in range(4):                                                   # cage rattle
    add(hp(noise(0.05), 2) * env(0.05, 0.001, 50) * 0.35, 1.9 + k * 0.07)
add(lp(np.sin(2 * np.pi * 55 * tt(1.2)), 2) * env(1.2, 0.2, 1.0) * 0.3, 3.0)  # raider hum
for k in range(6):                                                   # heartbeat 4.2 - 7.2
    t0 = 4.3 + k * 0.55
    add(impact(0.25, 60, 0.45, 0.0), t0); add(impact(0.22, 55, 0.3, 0.0), t0 + 0.16)
add(riser(2.0), 5.8, 0.9)
# silence gap 7.87-8.0 before the drop
gap = (int(7.87 * SR), int(8.0 * SR))
L[gap[0]:gap[1]] *= 0.05; R[gap[0]:gap[1]] *= 0.05

# ---------------- DROP (8 s): transformation
add(impact(2.4, 110, 1.6, 1.0), DROP)
add(bass808(43.65, 2.0, glide_from=90), DROP, 1.0)
add(lp(noise(1.5), 2) * env(1.5, 0.001, 3) * 0.4, DROP)              # fire crackle burst

# ---------------- phonk groove 8 - 20.2
F_MIN = [349.2, 415.3, 523.3, 622.3, 523.3, 415.3, 466.2, 392.0]     # cowbell line (F minor)
bass_notes = [43.65, 43.65, 51.91, 38.89]
t = DROP; bar = 0
while t < 20.2 - 1e-6:
    for b in range(4):
        tb = t + b * BEAT
        if tb >= 20.2: break
        if b in (0, 2) and not (bar == 0 and b == 0): add(kick(), tb, 0.65)
        if b in (1, 3): add(clap(), tb, 0.55)
        for s16 in range(4):
            th = tb + s16 * BEAT / 4
            if th < 20.2: add(hat(open_=(s16 == 2)), th, 0.8, pan=0.25)
        for e8 in range(2):
            idx = (b * 2 + e8)
            tc = tb + e8 * BEAT / 2
            if tc < 20.2 and t >= 8.6: add(cowbell(F_MIN[idx]), tc, 0.9, pan=-0.2)
    add(bass808(bass_notes[bar % 4], 4 * BEAT * 0.95), t + (BEAT * 0.02 if bar else 1.0), 0.42)
    t += 4 * BEAT; bar += 1

# ---------------- story hits
add(meow(0.5, 1.3), 13.55, 0.8)                                        # hopeful meow
add(np.sin(2 * np.pi * np.cumsum(np.linspace(900, 200, int(0.25 * SR))) / SR) * env(0.25, 0.001, 8) * 0.35, 12.75)  # scratch stab
for st in STEP_TIMES: add(stomp(), st, 0.85)
add(whoosh(0.5, 0.5), 17.0); add(impact(0.6, 80, 0.7, 0.5), 18.2)       # raider falls
add(riser(1.4), 18.8, 0.7)
add(impact(1.2, 60, 1.0, 0.3), 20.15)                                  # hard cut
for c in CUTS: add(whoosh(0.3, 0.28), max(0, c - 0.18), pan=rng.uniform(-0.4, 0.4))
# loop tail 20.2-22: back to the night at the cage, swell lands on the loop's padlock slam
i0, i1 = int(20.35 * SR), int(22.0 * SR)
L[i0:i1] *= 0.15; R[i0:i1] *= 0.15
add(lp(noise(1.8), 60) * 0.25, 20.2)                                  # wind returns
add(pad(1.8, [87.3, 103.8, 130.8], 0.35), 20.2)                       # F minor drone (same as the intro)
add(clank(0.6) * 0.6, 21.53)                                          # padlock bursts open
sw = riser(0.8); add(sw * np.linspace(0.2, 1, len(sw)), 21.2, 0.6)   # swell into the loop
add(impact(0.5, 50, 0.6, 0.0), 20.4); add(impact(0.5, 50, 0.6, 0.0), 20.9)  # text hits
add(meow(0.55, 1.2), 21.35, 0.9)                                        # loop back to shot 1

# ---------------- master: loud & compressed (aim ~ -15 dB mean, peak ~0)
x = np.stack([L, R])
x /= np.max(np.abs(x)) + 1e-9
lev = lp(np.max(np.abs(x), axis=0), 900) + 1e-6           # ~20 ms envelope
thr = 0.12
gain = np.where(lev > thr, (thr / lev) ** 0.75, 1.0)       # 4:1 compressor
gain = lp(gain, 400)
x = x * gain
x /= np.max(np.abs(x)) + 1e-9
x = np.tanh(x * 1.8) / np.tanh(1.8)
x /= np.max(np.abs(x)) + 1e-9
x *= 0.98
out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
pcm = (x.T * 32767).astype('<i2')
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('wrote', out, 'rms_db %.1f' % (20 * np.log10(np.sqrt(np.mean(x ** 2)))))
