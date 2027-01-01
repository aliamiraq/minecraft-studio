# EP4 "IT KNOWS HER NAME" (30 s) - sound design + score, synthesized (numpy/scipy: whispered "Nova" from formant-filtered noise,
# breath, creaks, pulses, booms) + CC0 SFX (sfx-library branch). Seamless loop: circular timeline, tails wrap onto the start.
# Dense mix, constant sub-bass, no constant hiss, hard hit frame-locked to the reveal (11.6 s), ~ -11 LUFS, TP <= -1 dBTP after AAC.
# Usage: python3 ep4/audio.py ep4/ep4_audio.wav --sfx assets/sfx   (sfx dir = assets/sfx from branch sfx-library)
import numpy as np, subprocess, sys, os, argparse
from scipy import signal

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--sfx', default='assets/sfx')
ap.add_argument('--lufs', type=float, default=-11.0)
A = ap.parse_args()
SR = 48000; DUR = 30.0; N = int(SR * DUR); PAD = int(SR * 4)
L = np.zeros(N + PAD); R = np.zeros(N + PAD)
rng = np.random.default_rng(3)
HIT = 11.6; TITLE = 26.7          # HIT = frame 697 (the upside-down grin), TITLE = post.sh title in
def tt(d): return np.arange(int(d * SR)) / SR
def qf(f): return round(f * DUR) / DUR          # loop-periodic frequency
def add(sig, t, g=1.0, pan=0.0, wrap=True):
    """place mono or (2,n) stereo signal at time t (s); negative t / tails wrap around the loop"""
    i = int(round(t * SR))
    st = sig if sig.ndim == 2 else np.vstack([sig, sig])
    if st is sig: l, r = st[0] * g, st[1] * g
    else:
        gl, gr = np.cos((pan + 1) * np.pi / 4) * 1.4142, np.sin((pan + 1) * np.pi / 4) * 1.4142
        l, r = sig * g * gl, sig * g * gr
    for ch, s in ((L, l), (R, r)):
        idx = (np.arange(len(s)) + i) % N if wrap else np.arange(len(s)) + i
        np.add.at(ch, idx, s)
def env_ar(n, a, r, sus=0.0):
    a_ = max(1, int(a * SR)); e = np.ones(n)
    e[:a_] = np.linspace(0, 1, a_) ** 2 if a_ < n else np.linspace(0, 1, n)[:n]
    tail = np.arange(n - a_) / SR
    e[a_:] = np.exp(-tail * r) * (1 - sus) + sus
    return e
def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def lp(x, f, order=2):
    sos = signal.butter(order, f, 'lowpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def hp(x, f, order=2):
    sos = signal.butter(order, f, 'highpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def noise(d): return rng.standard_normal(int(d * SR))
def osc(freq, d, kind='sin', ph=0.0):
    f = np.broadcast_to(freq, (int(d * SR),)) if np.ndim(freq) == 0 else freq
    p = 2 * np.pi * np.cumsum(f) / SR + ph
    if kind == 'sin': return np.sin(p)
    if kind == 'saw': return 2 * ((p / (2 * np.pi)) % 1.0) - 1
    if kind == 'sq': return np.sign(np.sin(p))
    if kind == 'tri': return 2 * np.abs(2 * ((p / (2 * np.pi)) % 1.0) - 1) - 1
_IR = {}
def ir(name, dur, decay, bright):
    if name not in _IR:
        n = int(dur * SR); t = np.arange(n) / SR; import zlib; r2 = np.random.default_rng(zlib.crc32(name.encode()) % 1000)
        irs = []
        for c in range(2):
            x = r2.standard_normal(n) * np.exp(-t * decay)
            x = lp(x, bright); x[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
            irs.append(x / np.sqrt(np.sum(x ** 2)))
        _IR[name] = irs
    return _IR[name]
def verb(x, space='cabin', wet=0.3):
    """mono in -> stereo out with a synthetic room"""
    spec = {'cabin': (0.9, 7.5, 5500), 'out': (2.2, 3.2, 7000), 'big': (3.5, 2.0, 6000), 'morning': (1.2, 5.0, 8000)}[space]
    il, irr = ir(space, *spec)
    yl = signal.fftconvolve(x, il)[:len(x) + len(il) - 1]; yr = signal.fftconvolve(x, irr)[:len(x) + len(irr) - 1]
    d = np.zeros(len(yl)); d[:len(x)] = x
    return np.vstack([d * (1 - wet) + yl * wet, d * (1 - wet) + yr * wet])
def load(rel, speed=1.0):
    p = os.path.join(A.sfx, rel)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(int(SR / speed)), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return x / (np.max(np.abs(x)) + 1e-9)
def curve(keys, n=N):
    """piecewise-linear automation (t, value) over the loop"""
    ts = np.arange(n) / SR; k = np.array(keys, float)
    return np.interp(ts, k[:, 0], k[:, 1])




# =================================================================== EP4 timeline (must match ep4/film.py)
CUTS = [1.0, 2.6, 4.0, 5.4, 6.8, 8.2, 9.8, 11.6, 13.2, 14.5, 15.15, 16.8, 18.2, 19.4, 20.8, 22.0, 23.6, 24.8, 26.4, 28.4]
WHISPERS = [(0.08, 1.3, 0.0), (7.0, 1.45, 0.0), (10.4, 0.95, 0.15)]      # (t, gain, pan) "Nova..."
LIGHT2 = 4.9; TORCH_OFF = 11.25; DROP0 = 15.85; LAND = 16.4; BANGS = (25.1, 25.5, 25.9); DOOR0 = 28.6; BLACK = 29.75
RUN1 = (1.0, 4.7); RUN2 = (15.45, 24.5)
T_ = np.arange(N) / SR

# ------------------------------------------------------------------- synthesized WHISPER "No-va": noise through formants
def formant_noise(d, formants, seed):
    """unvoiced (whispered) vowel: white noise through parallel band-passes at the formant frequencies"""
    r2 = np.random.default_rng(seed); n = r2.standard_normal(int(d * SR)); y = np.zeros(len(n))
    for f, bw, g in formants: y += bp(n, max(60, f - bw / 2), f + bw / 2, 2) * g
    return y
def whisper_nova(seed=0, slow=1.0):
    segs = []
    # n (nasal murmur, whispered = low breathy band), o -> u glide, v (soft fricative), a (long, fading)
    segs.append((formant_noise(0.11 * slow, [(280, 120, 0.7), (1100, 200, 0.15), (2300, 300, 0.1)], seed + 1), 0.55))
    for k, (f1, f2) in enumerate(((520, 900), (460, 820), (400, 760))):
        segs.append((formant_noise(0.11 * slow, [(f1, 110, 1.0), (f2, 130, 0.75), (2450, 220, 0.35), (3300, 300, 0.15)], seed + 2 + k), 1.0))
    v = formant_noise(0.09 * slow, [(3800, 2400, 0.45), (900, 300, 0.12)], seed + 6)
    segs.append((v, 0.6))
    for k, (f1, f2) in enumerate(((680, 1150), (700, 1180), (690, 1160), (660, 1120))):
        segs.append((formant_noise(0.13 * slow, [(f1, 130, 1.0), (f2, 150, 0.7), (2600, 240, 0.3), (3500, 320, 0.12)], seed + 7 + k), 1.0 - 0.18 * k))
    # crossfade the segments (8 ms) into one breath
    xf = int(0.012 * SR); out = np.zeros(sum(len(s) for s, _ in segs) + xf); pos = 0
    for s, g in segs:
        e = np.ones(len(s)); e[:xf] = np.linspace(0, 1, xf); e[-xf:] = np.linspace(1, 0, xf)
        out[pos:pos + len(s)] += s * e * g; pos += len(s) - xf
    out = out[:pos + xf]
    env = np.minimum(1, np.arange(len(out)) / (0.05 * SR)) * np.exp(-np.maximum(0, np.arange(len(out)) / SR - 0.55 * slow) * 3.0)
    out = hp(out * env, 180)
    return out / (np.max(np.abs(out)) + 1e-9)
def place_whisper(t, g, pan):
    w = whisper_nova(int(t * 10), 1.15)
    low = signal.resample(w, int(len(w) / 0.82))                  # pitched-down double underneath (menace)
    dbl = np.zeros(len(low)); dbl[:len(w)] += w * 0.9; dbl += low * 0.45
    add(verb(dbl * 0.42 * g, 'out', 0.42), t, pan=pan)
    add(verb(w[::-1][-int(0.25 * SR):] * 0.08 * g, 'big', 0.7), t - 0.22, pan=-pan)   # a short reversed breath leading in
for t, g, p in WHISPERS: place_whisper(t, g, p)

# ------------------------------------------------------------------- BEDS
# sub drone: never silent, swells into the hit, pumps during the chase, drops out for the empty-forest title
f0 = qf(36.0)
sub = (np.sin(2 * np.pi * f0 * T_) + 0.5 * np.sin(2 * np.pi * qf(f0 * 1.5) * T_) + 0.3 * np.sin(2 * np.pi * qf(f0 * 2.0) * T_)
       + 0.25 * np.sin(2 * np.pi * qf(49.0) * T_ + 1.2 * np.sin(2 * np.pi * qf(0.2) * T_)))
sub = np.tanh(1.4 * sub)
g_sub = curve([(0, .55), (1.0, .6), (4.7, .55), (6.8, .45), (7.0, .6), (9.8, .7), (11.2, .9), (11.25, .12), (11.58, .12), (11.6, 1.0),
               (13.2, .75), (15.1, .8), (16.4, .95), (24.5, .85), (24.8, .6), (26.4, .2), (28.4, .35), (28.6, .6), (29.75, .7), (30, .55)])
add(sub * g_sub * 0.7, 0)
# dark pad cluster (minor 2nds), opens at the hit
pad = np.zeros(N)
for f, ph in ((qf(65.4), 0), (qf(69.3), 1), (qf(98.0), 2), (qf(103.8), 3), (qf(130.8), 4)):
    pad += osc(f * (1 + 0.003 * np.sin(2 * np.pi * qf(0.13) * T_ + ph)), DUR, 'saw', ph)
pad_dark = lp(pad, 380); pad_open = lp(pad, 1800)
g_pad = curve([(0, .1), (4.7, .12), (8.2, .2), (11.2, .3), (11.25, 0), (11.6, .34), (15.1, .25), (26.4, .1), (28.4, .14), (30, .1)])
g_open = curve([(0, 0), (11.59, 0), (11.6, 1.0), (15.1, .5), (16.4, .3), (30, 0)])
add(pad_dark * g_pad * (1 - g_open) * 0.13 + pad_open * g_pad * g_open * 0.1, 0)
# rain (dark band, no top hiss) + close leaf drops; thinner under the dead air, heavier in the empty forest
rn = noise(DUR)
rain_b = hp(lp(rn, 2400, 4), 220) * 0.55 + lp(rn, 500, 2) * 0.8
for i in range(1100):
    t = rng.uniform(0, DUR); k = np.exp(-tt(0.02) * 300) * np.sin(2 * np.pi * rng.uniform(1500, 4200) * tt(0.02))
    j = int(t * SR); rain_b[j:j + len(k)] += k * rng.uniform(0.02, 0.07) * (j + len(k) < N)
g_rain = curve([(0, .45), (11.2, .4), (11.25, .22), (11.6, .45), (16.4, .35), (24.8, .45), (26.4, .6), (28.4, .5), (29.75, .35), (30, .45)])
add(np.vstack([rain_b, np.roll(rain_b, 2311)]) * g_rain * 0.2, 0)
wind = bp(noise(DUR), 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * qf(0.11) * T_) ** 2)
add(np.vstack([wind, np.roll(wind, 5003)]) * curve([(0, .12), (11.6, .14), (16.4, .08), (26.4, .18), (30, .12)]) * 0.5, 0)

# ------------------------------------------------------------------- MUSIC
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
def kick(t, g=1.0):
    x = tt(0.35); k = np.sin(2 * np.pi * (45 + 110 * np.exp(-x * 30)) * x) * np.exp(-x * 9)
    add(np.tanh(2.2 * k) * 0.55 * g, t)
def pluck(m, t, d=0.22, g=1.0, cut=900):
    x = tt(d); s = osc(NOTE(m), d, 'saw') + 0.5 * osc(NOTE(m) * 1.005, d, 'saw')
    add(lp(s, cut) * np.exp(-x * 14) * 0.16 * g, t)
# run 1 (1.0-4.7): pulse of 8ths at 150 bpm, A minor / Bb tension
bt = 60 / 150.0
t = RUN1[0]; k = 0
while t < RUN1[1] - 0.05:
    pluck((45, 45, 46, 45)[k // 2 % 4], t, 0.2, 0.8, 700); pluck(57, t + bt / 2, 0.12, 0.35, 1400)
    if k % 2 == 0: kick(t, 0.8)
    t += bt / 2; k += 1
# the chase (16.4-24.8): 16ths at 150 bpm, rising sequence, kick on every beat, snare-ish noise on 2 and 4
t = LAND; k = 0
seq = [45, 45, 57, 45, 46, 45, 57, 46, 48, 45, 57, 48, 46, 45, 58, 46]
while t < 24.75:
    pluck(seq[k % 16] + (2 if t > 20.8 else 0), t, 0.12, 1.0, 900 + 90 * (t - LAND))
    if k % 4 == 0: kick(t, 1.0)
    if k % 8 == 4:
        x = tt(0.18); sn = bp(noise(0.18), 900, 6000) * np.exp(-x * 22); add(np.vstack([sn, np.roll(sn, 37)]) * 0.18, t)
    t += bt / 4; k += 1
# title sting (26.7) and a low bell toll under the door
x = tt(2.5); sting = sum(np.sin(2 * np.pi * NOTE(93) * h * x) * np.exp(-x * (4 + 3 * h)) / h for h in (1, 2.01, 3.03))
add(verb(sting * 0.14, 'big', 0.55), TITLE)
add(np.sin(2 * np.pi * 55 * x) * np.minimum(1, x * 3) * np.exp(-np.maximum(0, x - 0.8) * 2) * 0.3, TITLE)

# ------------------------------------------------------------------- FX helpers (from ep3) + new ones
def whoosh(t, d=0.32, g=1.0, pan=0.0):
    x = tt(d); n = noise(d)
    fc = np.where(x < d * 0.6, 400 + 5000 * (x / (d * 0.6)) ** 2, 5400 - 4000 * (x - d * 0.6) / (d * 0.4))
    y = np.zeros(len(n)); blk = 480
    for b in range(0, len(n), blk):
        f = max(200, min(15000, fc[b])); seg = n[max(0, b - 256): b + blk]
        y[b:b + blk] = bp(seg, f * 0.6, min(f * 1.6, 20000))[-len(y[b:b + blk]):]
    e = np.sin(np.pi * x / d) ** 1.5
    add(np.vstack([y * e, np.roll(y, 211) * e]) * 0.5 * g, t - d * 0.6, pan=pan)
def boom(t, g=1.0, f_hi=110, f_lo=28, d=2.2, space='big'):
    x = tt(d); f = f_lo + (f_hi - f_lo) * np.exp(-x * 9)
    b = np.tanh(2.5 * osc(f, d)) * env_ar(len(x), 0.002, 2.2)
    click = hp(noise(0.04), 1500) * np.exp(-tt(0.04) * 120)
    body = lp(noise(0.6), 900) * np.exp(-tt(0.6) * 9)
    m = np.zeros(len(x)); m += b; m[:len(click)] += click * 0.7; m[:len(body)] += body * 0.8
    add(verb(m, space, 0.25) * g, t)
def heartbeat(t, g=1.0):
    for dt, a in ((0, 1.0), (0.17, 0.7)):
        x = tt(0.25); s = np.sin(2 * np.pi * (48 + 30 * np.exp(-x * 30)) * x) * np.exp(-x * 18)
        add(lp(s, 200) * a * g * 0.9, t + dt)
def sfx(rel, t, g=1.0, speed=1.0, pan=0.0, space=None, wet=0.3, lpf=None, rev=False):
    x = load(rel, speed)
    if rev: x = x[::-1]
    if lpf: x = lp(x, lpf)
    add(verb(x, space, wet) * g if space else x * g, t, pan=pan)
def drip(t, g=1.0, pan=0.0):
    x = tt(0.11); dr = np.sin(2 * np.pi * (1100 - 650 * x / 0.11) * x) * np.exp(-x * 48)
    add(verb(dr * 0.22 * g, 'out', 0.35), t, pan=pan)
def wood_creak(t, d=1.0, g=1.0, f0=170, pan=0.0, space='out'):
    """wood stick-slip creak (branch / door hinge): slow pulses through low wooden resonances"""
    x = tt(d); rate = 14 + 22 * np.sin(np.pi * x / d) ** 2
    ph = np.cumsum(rate) / SR; pulses = (np.sin(2 * np.pi * ph) > 0.9).astype(float)
    y = np.zeros(len(x))
    for fr, q in ((f0, 1.0), (f0 * 2.3, 0.6), (f0 * 3.9, 0.35), (f0 * 6.1, 0.2)):
        y += bp(pulses, fr * 0.95, fr * 1.05) * q
    y = np.tanh(y * 5) * np.sin(np.pi * x / d) ** 0.6
    add(verb(y * 0.25 * g, space, 0.4), t, pan=pan)
def pant(t0, t1, rate, g, pan=0.0):
    """Nova's breath: quick in/out pairs, breathy 'h' band (no tone)"""
    t = t0
    while t < t1:
        for k, (d, lo, hi, a) in enumerate(((0.16, 500, 2600, 0.8), (0.2, 350, 1900, 1.0))):
            x = tt(d); b = bp(noise(d), lo, hi) * np.sin(np.pi * x / d) ** 2
            add(b * a * g, t + k * 0.5 / rate, pan=pan)
        t += 1.0 / rate * rng.uniform(0.92, 1.08)
def steps(t0, t1, g, rate, kind='grass', pan=0.0):
    t = t0
    while t < t1:
        sfx('impact/footstep_%s_00%d.ogg' % (kind, rng.integers(0, 5)), t, g * rng.uniform(0.75, 1.0), speed=rng.uniform(0.9, 1.1), pan=pan, space='out', wet=0.2)
        x = tt(0.06); sq = bp(noise(0.06), 300, 2000) * np.exp(-x * 60); add(sq * 0.06 * g, t + 0.01, pan=pan)
        t += rate * rng.uniform(0.94, 1.06)
def skitter(t0, t1, g, pan=0.0):
    """the creature on all fours: fast irregular hand/foot thumps + claw clicks on the wet ground"""
    t = t0
    while t < t1:
        x = tt(0.09); th = lp(noise(0.09), 260) * np.exp(-x * 40); add(th * 0.5 * g, t, pan=pan)
        x = tt(0.02); cl = bp(noise(0.02), 2500, 7000) * np.exp(-x * 200); add(cl * 0.22 * g, t + rng.uniform(0, 0.03), pan=pan + rng.uniform(-0.2, 0.2))
        t += rng.choice((0.07, 0.09, 0.16, 0.11))
def bone_crack(t, g=1.0, pan=0.0):
    for k in range(rng.integers(3, 6)):
        x = tt(0.03); c = bp(noise(0.03), 1200, 5000) * np.exp(-x * 160); add(c * 0.35 * g, t + k * rng.uniform(0.02, 0.05), pan=pan)

# ------------------------------------------------------------------- HOOK 0-1.0 (whisper placed above), heartbeat, drip
for k in range(2): heartbeat(0.3 + k * 0.55, 0.8)
drip(0.7, 0.5, pan=0.2)
# ------------------------------------------------------------------- RUN 1 (1.0-4.7)
whoosh(1.0, 0.3, 0.5); sfx('rpg/cloth1.ogg', 1.02, 0.35, pan=-0.1)
steps(1.05, 4.6, 0.42, 0.24, pan=0.0)
pant(1.2, 4.6, 2.6, 0.09, pan=0.05)
for c in (2.6, 4.0): whoosh(c, 0.28, 0.35, pan=-0.3 if c == 2.6 else 0.3)
# ------------------------------------------------------------------- stop + look back (4.0-6.8): panting slows, thunder
pant(4.7, 6.75, 1.7, 0.11)
boom(LIGHT2 + 0.05, 0.8, 80, 26, 3.5, 'out')
x = tt(3.0); thunder = lp(noise(3.0), 400) * np.exp(-x * 1.1) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3 * x)))
add(verb(thunder * 0.5, 'out', 0.5), LIGHT2 + 0.15)
x = tt(0.9); sweep = bp(noise(0.9), 600, 3000) * np.sin(np.pi * x / 0.9) ** 2; add(np.vstack([sweep, np.roll(sweep, 53)]) * 0.04, 5.5)
# ------------------------------------------------------------------- whisper at 7.0: she FREEZES - breath held
whoosh(6.8, 0.25, 0.2)
for k in range(5): heartbeat(7.6 + k * 0.62, 0.9)
br = bp(noise(0.5), 300, 1500) * np.sin(np.pi * tt(0.5) / 0.5) ** 2; add(br * 0.12, 7.25)      # sharp held inhale
wood_creak(8.9, 1.2, 0.6, 160, pan=0.3)                      # the branch above takes weight
wood_creak(10.2, 0.9, 0.5, 150, pan=0.15)
# riser into the hit; flashlight dies at 11.25 (click + buzz), DEAD AIR 11.3-11.6
x = tt(1.4); rise = bp(noise(1.4), 300, 7000) * (x / 1.4) ** 3; swp = osc(150 * 2 ** (4 * (x / 1.4) ** 2), 1.4, 'saw') * (x / 1.4) ** 2
ry = verb(rise * 0.35 + bp(swp, 200, 5000) * 0.12, 'big', 0.25); ry[:, int((TORCH_OFF - 9.85) * SR):] = 0; add(ry, 9.85)
x = tt(0.02); clk = bp(noise(0.02), 1500, 6000) * np.exp(-x * 250)
for dt in (0.0, 0.07): add(clk * 0.3, TORCH_OFF + dt, pan=0.2)
x = tt(0.12); buzz = osc(120, 0.12, 'sq') * np.exp(-x * 25); add(bp(buzz, 200, 3000) * 0.06, TORCH_OFF + 0.02, pan=0.2)
# ------------------------------------------------------------------- HIT 11.6: frame 697 - boom, string stab, screech, thunder crack
boom(HIT, 1.8, 160, 26, 3.4)
sfx('impact/impactmetal_heavy_001.ogg', HIT, 0.55, speed=0.55, space='big', wet=0.35)
x = tt(1.6); stab = sum(osc(NOTE(m) * (1 + 0.004 * i), 1.6, 'saw') for i, m in enumerate((57, 58, 64, 69, 70)))
add(verb(lp(stab, 3000) * env_ar(len(x), 0.005, 2.6) * 0.09, 'big', 0.35), HIT)
x = tt(1.1); f = 1300 * (1 + 0.7 * (x / 1.1) ** 0.6) * (1 + 0.05 * np.sin(2 * np.pi * 29 * x))
scr = osc(f, 1.1, 'saw') + 0.6 * osc(f * 1.507, 1.1, 'saw'); scr = np.tanh(2.0 * bp(scr, 900, 5000)) * env_ar(len(x), 0.01, 2.8)
add(verb(scr * 0.26, 'big', 0.4), HIT + 0.03, pan=-0.1)
x = tt(0.25); crack = hp(noise(0.25), 800) * np.exp(-x * 14); add(verb(crack * 0.45, 'out', 0.5), HIT + 0.01)
whoosh(HIT, 0.45, 0.6)
# the hanging thing: wet jaw, joint cracks as the head tilts, blood drops land by her feet
sfx('creature/slime_03.ogg', 12.3, 0.25, speed=0.7, pan=0.0, space='out', wet=0.2)
bone_crack(12.5, 0.8, pan=-0.05); bone_crack(13.55, 0.9, pan=0.05)
for tl in (13.17, 13.87, 14.62): drip(tl, 0.9, pan=0.05)
x = tt(2.2); growl = lp(noise(2.2), 240) * (0.55 + 0.45 * np.sin(2 * np.pi * 24 * x)) * np.sin(np.pi * x / 2.2) ** 1.5
add(growl * 0.45, 12.6, pan=0.0)
for k in range(5): heartbeat(12.4 + k * 0.44, 1.0)
# ------------------------------------------------------------------- 14.55 her gasp, 15.15 she turns and runs, it DROPS 15.85, lands 16.4
x = tt(0.35); gasp = bp(noise(0.35), 700, 3200) * np.sin(np.pi * x / 0.35) ** 0.5 * np.exp(-x * 3); add(gasp * 0.35, 14.56)
whoosh(14.5, 0.25, 0.3); whoosh(15.15, 0.3, 0.4, pan=0.3)
whoosh(15.7, 0.35, 0.9, pan=-0.4)                             # the WHIP pan
sfx('break_fall_hit/bfh1_wood_breaking_01.ogg', DROP0, 0.5, speed=0.8, space='out', wet=0.3, pan=-0.3)   # branch snaps
boom(LAND, 1.0, 90, 28, 1.6, 'out')
sfx('creature/roar_03.ogg', LAND + 0.05, 0.35, speed=0.75, space='out', wet=0.3, lpf=2600, pan=-0.2)
# ------------------------------------------------------------------- CHASE 15.45-24.5
steps(15.5, 24.45, 0.42, 0.25, pan=0.0)
pant(15.6, 24.5, 2.8, 0.1, pan=0.05)
skitter(16.6, 24.85, 0.7, pan=-0.15)
for c in CUTS:
    if 16.0 < c < 24.9: whoosh(c, 0.28, 0.45, pan=rng.uniform(-0.5, 0.5))
for k, tl in enumerate(np.arange(18.6, 19.2, 0.25)):         # puddle splashes
    x = tt(0.22); spl = bp(noise(0.22), 400, 4500) * np.exp(-x * 16); add(np.vstack([spl, np.roll(spl, 29)]) * 0.35, tl)
sfx('creature/monster_07.ogg', 19.6, 0.3, speed=0.7, space='out', wet=0.25, lpf=2400, pan=-0.3)
sfx('creature/breath_02.ogg', 23.7, 0.45, speed=0.75, space='out', wet=0.15)      # creature POV: its wet breath right on the lens
# ------------------------------------------------------------------- DOOR: three bangs, then the empty forest
for tb in BANGS:
    sfx('impact/impactwood_heavy_00%d.ogg' % rng.integers(0, 5), tb, 0.9, speed=0.85, space='out', wet=0.15)
    x = tt(0.3); th = lp(noise(0.3), 180) * np.exp(-x * 14); add(th * 0.6, tb)
pant(24.9, 26.3, 2.2, 0.09)
pant(26.4, 28.4, 1.2, 0.06)
# ------------------------------------------------------------------- 28.6 the door CREAKS open onto darkness -> 29.75 cut to black
wood_creak(DOOR0, 1.15, 1.0, 190, pan=0.0, space='out')
wood_creak(DOOR0 + 0.35, 0.8, 0.6, 260, pan=0.05, space='out')
sfx('wood_metal/door_open_01.ogg', DOOR0, 0.45, speed=0.8, space='out', wet=0.2)
x = tt(0.6); air = lp(noise(0.6), 300) * np.sin(np.pi * x / 0.6) ** 2; add(air * 0.2, 29.0)      # cold air from the dark room
boom(BLACK, 0.7, 70, 30, 1.4, 'big')                          # the cut to black (its tail wraps into the hook)

# =================================================================== fold the tail back to the start (seamless loop)
L[:PAD] += L[N:N + PAD]; R[:PAD] += R[N:N + PAD]
X = np.vstack([L[:N], R[:N]])
X3 = np.concatenate([X, X, X], 1)      # filter circularly so the loop point has no filter start-up step
X3 = hp(X3, 22, 2)
X3 = lp(X3, 9000, 4)   # v2: tame the hiss on top
X = X3[:, N:2 * N]
# DEAD AIR before the hit: the whole mix sinks to -15 dB for 0.3 s (flashlight dead), the hit at 11.6 s lands on silence
X = X * curve([(0, 1), (11.26, 1), (11.32, 0.18), (11.598, 0.18), (11.6, 1), (30, 1)])[None, :]

# =================================================================== master: glue compressor + true-peak limiter (circular)
def lufs(x):
    import tempfile, re
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        wav(f.name, x)
        out = subprocess.run(['ffmpeg', '-nostats', '-i', f.name, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1])
    return I, tp
def wav(path, x):
    import wave
    y = np.clip(x, -1, 1); y = (y.T * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
def smooth_env(e, att, rel):
    # one-pole attack/release follower (block-vectorised via scipy lfilter on a max-hold)
    a = np.exp(-1 / (att * SR)); r = np.exp(-1 / (rel * SR))
    y = signal.lfilter([1 - r], [1, -r], e)            # release smoothing
    return np.maximum(e, y)
def compress(x, thr_db=-18, ratio=2.5, att=0.01, rel=0.15):
    lvl = np.sqrt(signal.lfilter([1 - np.exp(-1 / (0.01 * SR))], [1, -np.exp(-1 / (0.01 * SR))], np.mean(x ** 2, 0)) + 1e-12)
    db = 20 * np.log10(lvl); over = np.maximum(0, db - thr_db); gr = over * (1 - 1 / ratio)
    g = 10 ** (-smooth_env(gr, att, rel) / 20)
    return x * g
def limiter(x, ceil_db=-1.3, look=0.004, rel=0.06):
    c = 10 ** (ceil_db / 20)
    up = signal.resample_poly(x, 4, 1, axis=1)
    pk = np.max(np.abs(up), 0).reshape(-1, 4).max(1)[:x.shape[1]]
    need = np.maximum(1.0, pk / c)
    w = int(look * SR)
    from numpy.lib.stride_tricks import sliding_window_view
    padd = np.concatenate([need, np.ones(w)])
    hold = sliding_window_view(padd, w + 1).max(1)[:len(need)]
    gr = smooth_env(hold, look, rel)
    k = np.ones(w) / w; gr = np.maximum(np.convolve(gr, k, 'same'), hold)   # smooth attack inside the lookahead
    return x / gr
def master(x, gain):
    t3 = np.concatenate([x, x, x], 1) * gain        # circular processing so the loop point stays seamless
    t3 = compress(t3, -16, 1.8, 0.02, 0.25)
    t3 = np.tanh(t3 * 1.15) / 1.15                  # gentle saturation
    for _ in range(2): t3 = limiter(t3, -2.9)
    return t3[:, N:2 * N]
g = 1.0
for it in range(10):
    Y = master(X, g); I, tp = lufs(Y)
    print('iter', it, 'gain %.3f' % g, 'I %.2f LUFS' % I, 'TP %.2f dBTP' % tp, flush=True)
    if abs(I - A.lufs) < 0.3 and tp <= -2.6: break
    g *= 10 ** ((A.lufs - I) / 20 * 1.15)
# AAC encoders overshoot on a hard transient at sample 0 (no pre-roll); a 40 ms soft duck at the very start keeps the
# encoded true peak under -1 dBTP while the loop seam stays inaudible
dk = np.ones(Y.shape[1]); nd = int(0.04 * SR); dk[:nd] = 0.55 + 0.45 * np.sin(np.linspace(0, np.pi / 2, nd)) ** 2
# EP3: no start duck (keeps the loop seam continuous); the AAC-safe pass below handles peaks
# AAC-safe pass: encode -> decode -> find blocks whose decoded true peak exceeds -1.3 dBTP -> local smooth gain dip -> repeat
def aac_peaks(x):
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        wav(td + '/a.wav', x)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', td + '/a.wav', '-c:a', 'aac', '-b:a', '256k', td + '/a.m4a'], check=True)
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', td + '/a.m4a', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    d = np.frombuffer(raw, np.float32).reshape(-1, 2)[:x.shape[1]]
    up = signal.resample_poly(d, 4, 1, axis=0); pk = np.abs(up).max(1).reshape(-1, 4).max(1)
    out = np.zeros(x.shape[1]); out[:len(pk)] = pk[:x.shape[1]]; return out
for it in range(6):
    pk = aac_peaks(Y); lim = 10 ** (-1.3 / 20)
    print('aac pass', it, 'decoded TP %.2f dBTP' % (20 * np.log10(pk.max() + 1e-9)), flush=True)
    if pk.max() <= lim: break
    need = np.maximum(1.0, pk / lim * 1.02)
    blk = int(0.01 * SR); nb = len(need) // blk
    bm = np.concatenate([need[:nb * blk].reshape(nb, blk).max(1), [need[nb * blk:].max() if len(need) > nb * blk else 1.0]])
    env = np.repeat(bm, blk)[:len(need)]
    env = np.maximum(env, np.convolve(env, np.ones(int(0.03 * SR)) / int(0.03 * SR), 'same'))
    env = np.convolve(env, np.hanning(int(0.012 * SR)) / np.hanning(int(0.012 * SR)).sum(), 'same')
    Y = Y / np.maximum(1.0, env)
wav(A.out, Y)
print('wrote', A.out, 'I=%.2f LUFS TP=%.2f dBTP' % (I, tp))
