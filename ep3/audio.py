# EP3 "FOLLOW THE PAWS" (30 s) - sound design + score, synthesized (numpy/scipy) + CC0 SFX (sfx-library branch).
# Seamless loop: circular timeline (tails past 30 s wrap onto the start, drones use loop-periodic frequencies), master
# dynamics on the tiled signal. Dense mix, constant sub-bass, hard hit on the reveal (15.2 s), no constant hiss.
# Usage: python3 ep3/audio.py out.wav [--sfx assets/sfx]   (sfx dir = assets/sfx from branch sfx-library)
import numpy as np, subprocess, sys, os, argparse
from scipy import signal

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--sfx', default='assets/sfx')
ap.add_argument('--lufs', type=float, default=-11.0)
A = ap.parse_args()
SR = 48000; DUR = 30.0; N = int(SR * DUR); PAD = int(SR * 4)
L = np.zeros(N + PAD); R = np.zeros(N + PAD)
rng = np.random.default_rng(3)
HIT = 15.2; LIGHTNING = 7.0; BREATH0 = 22.9; TITLE = 26.8; DROP_LAND = 29.55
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


# =================================================================== BEDS (full length, loop periodic)
T_ = np.arange(N) / SR
# 1) sub-bass drone (never silent), swells into the hit, heavier in the lair, thins under the breathing
f0 = qf(34.0)
sub = (np.sin(2 * np.pi * f0 * T_) + 0.5 * np.sin(2 * np.pi * qf(f0 * 1.5) * T_) + 0.3 * np.sin(2 * np.pi * qf(f0 * 2.0) * T_)
       + 0.25 * np.sin(2 * np.pi * qf(51.0) * T_ + 1.2 * np.sin(2 * np.pi * qf(0.2) * T_)))
sub = np.tanh(1.4 * sub) * (0.78 + 0.22 * np.sin(2 * np.pi * qf(0.2) * T_))
g_sub = curve([(0, .5), (1.5, .45), (5.4, .5), (9.6, .55), (11.4, .62), (13.0, .7), (14.55, .85), (14.6, .12), (15.18, .15), (15.2, 1.0), (17.6, .8),
               (22.5, .7), (22.6, .2), (24.5, .3), (26.8, .75), (28.5, .5), (30, .5)])
add(sub * g_sub * 0.72, 0)
# dark pad cluster (minor 2nds), climbs to the hit, opens after it
pad = np.zeros(N)
for f, ph in ((qf(69.3), 0), (qf(73.4), 1), (qf(103.8), 2), (qf(110.0), 3), (qf(138.6), 4)):
    pad += osc(f * (1 + 0.003 * np.sin(2 * np.pi * qf(0.13) * T_ + ph)), DUR, 'saw', ph)
pad_dark = lp(pad, 360); pad_open = lp(pad, 1700)
g_pad = curve([(0, .06), (5.4, .1), (11.4, .18), (14.55, .3), (14.6, 0), (15.2, .34), (22.5, .22), (22.6, .0), (24.0, .05), (26.8, .2), (28.6, .08), (30, .06)])
g_open = curve([(0, 0), (15.19, 0), (15.2, 1.0), (22.5, .6), (22.6, 0), (30, 0)])
add(pad_dark * g_pad * (1 - g_open) * 0.13 + pad_open * g_pad * g_open * 0.1, 0)
# 2) rain bed: full outdoor rain (darker band, no high hiss) + drops on leaves; a touch quieter in the lair
rn = noise(DUR)
rain_b = hp(lp(rn, 2400, 4), 220) * 0.55 + lp(rn, 500, 2) * 0.8
for i in range(900):
    t = rng.uniform(0, DUR); k = np.exp(-tt(0.02) * 300) * np.sin(2 * np.pi * rng.uniform(1500, 4200) * tt(0.02))
    j = int(t * SR); rain_b[j:j + len(k)] += k * rng.uniform(0.02, 0.07) * (j + len(k) < N)
g_rain = curve([(0, .5), (13.0, .48), (14.6, .3), (15.2, .42), (22.6, .3), (28.6, .45), (30, .5)])
rs = np.vstack([rain_b, np.roll(rain_b, 2311)])
add(rs * g_rain * 0.2, 0)
# 3) wind through the trees (slow swells)
wind = bp(noise(DUR), 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * qf(0.11) * T_) ** 2)
add(np.vstack([wind, np.roll(wind, 5003)]) * curve([(0, .12), (13, .14), (15.2, .06), (30, .12)]) * 0.5, 0)

# =================================================================== MUSIC: music-box motif (the cat) - detuned, eerie
def mbox(freq, d=1.6, g=1.0):
    x = tt(d); s = np.zeros(len(x))
    for h, a, dec in ((1, 1, 3.5), (2.76, .35, 7), (5.4, .2, 12), (8.93, .1, 18)):
        s += a * np.sin(2 * np.pi * freq * h * x) * np.exp(-x * dec)
    s[:96] *= np.linspace(0, 1, 96); return s * g
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
motif = [(81, 0.0), (84, 0.36), (88, 0.72), (87, 1.08), (84, 1.62), (80, 1.98)]
mb_dry = np.zeros(int(4 * SR))
for m, dt in motif:
    s = mbox(NOTE(m) * 0.996); j = int(dt * SR); mb_dry[j:j + len(s)] += s[:len(mb_dry) - j]
add(verb(mb_dry * 0.09, 'big', 0.5) * 0.9, 1.6)
add(verb(mb_dry[:int(2.6 * SR)] * 0.07, 'big', 0.65) * 0.8, 18.0)
# title sting
x = tt(2.5); sting = sum(np.sin(2 * np.pi * NOTE(93) * h * x) * np.exp(-x * (4 + 3 * h)) / h for h in (1, 2.01, 3.03))
add(verb(sting * 0.14, 'big', 0.55), TITLE)
add(np.sin(2 * np.pi * 55 * x) * np.minimum(1, x * 3) * np.exp(-np.maximum(0, x - 0.8) * 2) * 0.3, TITLE)

# =================================================================== FX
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
    add(verb(dr * 0.22 * g, 'cabin', 0.35), t, pan=pan)
def creak(t, d=0.9, g=1.0, f0=420, pan=0.0, space='big'):
    """rusty chain / cage hinge creak: stick-slip pulses through a metal resonance"""
    x = tt(d); rate = 35 + 25 * np.sin(np.pi * x / d)
    ph = np.cumsum(rate) / SR; pulses = (np.sin(2 * np.pi * ph) > 0.92).astype(float)
    y = np.zeros(len(x))
    for fr, q in ((f0, 1.0), (f0 * 2.7, 0.5), (f0 * 4.1, 0.3)):
        y += bp(pulses, fr * 0.97, fr * 1.03) * q
    y = np.tanh(y * 6) * np.sin(np.pi * x / d) ** 0.7
    add(verb(y * 0.2 * g, space, 0.45), t, pan=pan)
def steps(t0, t1, g, rate=0.44, kind='grass', pan=0.0):
    t = t0; k = 0
    while t < t1:
        sfx('impact/footstep_%s_00%d.ogg' % (kind, rng.integers(0, 5)), t, g * rng.uniform(0.75, 1.0), speed=rng.uniform(0.85, 1.05), pan=pan, space='out', wet=0.25)
        x = tt(0.06); sq = bp(noise(0.06), 300, 2000) * np.exp(-x * 60)        # wet squelch under each step
        add(sq * 0.05 * g, t + 0.01, pan=pan); t += rate * rng.uniform(0.92, 1.08); k += 1

# --- HOOK (0-1.5): rain close, a drip lands, low heartbeat; loop seam: the last shot's drop SPLAT lands at 29.55
for k in range(3): heartbeat(0.25 + k * 0.62, 0.7)
drip(0.6, 0.6, pan=0.2)
# --- Nova looks down (1.5-3.2): breath, cloth
br = bp(noise(0.7), 300, 1800) * np.sin(np.pi * tt(0.7) / 0.7) ** 2; add(br * 0.1, 2.3, pan=-0.05)
# --- the trail: flashlight click, footsteps on wet grass, thunder at the lightning
sfx('rpg/metalclick_01.ogg' if os.path.exists(os.path.join(A.sfx, 'rpg/metalclick_01.ogg')) else 'rpg/lock_01.ogg', 3.2, 0.2, speed=1.3, pan=0.2)
steps(5.5, 12.9, 0.34)
boom(LIGHTNING + 0.05, 0.9, 80, 26, 3.5, 'out')
x = tt(3.2); thunder = lp(noise(3.2), 400) * np.exp(-x * 1.1) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3 * x)))
add(verb(thunder * 0.55, 'out', 0.5), LIGHTNING + 0.12)
whoosh(5.4, 0.3, 0.2, pan=0.3)
# --- bushes: wet leaf rustle (9.6-11.4)
x = tt(1.6); rus = bp(noise(1.6), 900, 5000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 4.2 * x))) * np.sin(np.pi * x / 1.6)
add(np.vstack([rus, np.roll(rus, 97)]) * 0.12, 9.75)
# --- distant creaks getting closer, the entrance, a held breath
creak(10.8, 1.1, 0.35, 380, pan=0.4, space='big')
creak(12.4, 1.0, 0.5, 400, pan=0.1)
creak(13.9, 0.9, 0.65, 420, pan=0.0)
for k in range(4): heartbeat(12.2 + k * 0.5, 0.9)
br = bp(noise(1.0), 250, 1600) * np.sin(np.pi * tt(1.0) / 1.0) ** 3; add(br * 0.07, 13.2)
# riser into the hit, then DEAD AIR 14.6-15.2
x = tt(1.4); rise = bp(noise(1.4), 300, 7000) * (x / 1.4) ** 3; swp = osc(150 * 2 ** (4 * (x / 1.4) ** 2), 1.4, 'saw') * (x / 1.4) ** 2
ry = verb(rise * 0.35 + bp(swp, 200, 5000) * 0.12, 'big', 0.25); ry[:, int(1.38 * SR):] = 0; add(ry, 13.2)
# --- HIT 15.2: huge boom + metal clang + chains rattle + creature screech sweep
boom(HIT, 1.7, 150, 26, 3.4)
sfx('impact/impactmetal_heavy_000.ogg', HIT, 0.9, speed=0.7, space='big', wet=0.35)
sfx('break_fall_hit/bfh1_metal_hit_03.ogg', HIT + 0.02, 0.7, speed=0.6, space='big', wet=0.4, pan=-0.3)
for k in range(10): sfx('break_fall_hit/bfh1_metal_hit_0%d.ogg' % (1 + k % 6), HIT + 0.12 + k * 0.06 + rng.uniform(0, 0.03), 0.18, speed=rng.uniform(1.2, 1.8), space='big', wet=0.4, pan=rng.uniform(-0.8, 0.8))
x = tt(1.0); f = 1200 * (1 + 0.8 * (x / 1.0) ** 0.6) * (1 + 0.04 * np.sin(2 * np.pi * 31 * x))
scr = osc(f, 1.0, 'saw') + 0.6 * osc(f * 1.507, 1.0, 'saw'); scr = np.tanh(2.0 * bp(scr, 900, 5000)) * env_ar(len(x), 0.01, 3.0)
add(verb(scr * 0.28, 'big', 0.4), HIT + 0.03, pan=0.1)
whoosh(HIT, 0.45, 0.6)
# --- the swinging cage: a creak on every swing (period 2.75 s -> a creak each half-swing)
for k in range(12):
    t = 15.6 + k * 1.375
    if t < 22.5: creak(t, 0.55, 0.45 if 17.6 <= t < 19.2 else 0.28, 450 + 30 * (k % 2), pan=0.35)
for k in range(8): drip(17.7 + k * 0.19, 0.6, pan=0.3)
# --- reaction: step back on stone, heartbeat fast
sfx('impact/footstep_concrete_002.ogg', 19.7, 0.35, speed=0.9, space='big', wet=0.3)
for k in range(7): heartbeat(19.4 + k * 0.42, 1.0)
whoosh(20.8, 0.3, 0.2, pan=-0.4)
# --- 22.6: silence... then BREATHING behind her (wet, close, right side), teeth click, low growl
for k in range(5):
    t = BREATH0 + 0.2 + k * 0.78
    x = tt(0.6); inh = bp(noise(0.6), 250, 1400) * np.sin(np.pi * x / 0.6) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * x))
    add(inh * (0.14 + 0.03 * k), t, pan=0.55)
sfx('creature/breath.ogg', 23.4, 0.35, speed=0.75, pan=0.5, space='cabin', wet=0.2)
sfx('creature/breath_02.ogg', 24.6, 0.35, speed=0.7, pan=0.5, space='cabin', wet=0.2)
x = tt(0.03); click = bp(noise(0.03), 2500, 7000) * np.exp(-x * 150)
for t in (25.05, 25.18, 25.26): add(click * 0.25, t, pan=0.45)
x = tt(1.8); growl = lp(noise(1.8), 240) * (0.55 + 0.45 * np.sin(2 * np.pi * 26 * x)) * np.sin(np.pi * x / 1.8) ** 1.5
add(growl * 0.6, 25.0, pan=0.4)
boom(25.0, 0.7, 90, 30, 1.6, 'cabin')
sfx('creature/monster_04.ogg', 26.4, 0.3, speed=0.6, pan=0.4, space='cabin', wet=0.3, lpf=1800)
# --- loop: the drop falls (whistle-less), SPLATS by the shoe at 29.55, reverse swell resolves into frame 1
x = tt(0.13); n_ = bp(noise(0.13), 250, 2600) * np.exp(-x * 38); th = np.sin(2 * np.pi * (140 * np.exp(-x * 10) + 55) * x) * np.exp(-x * 26)
add(verb((n_ * 0.9 + th * 0.5) * 0.5, 'out', 0.2), DROP_LAND)
d = DUR - 28.4; x = tt(d); riser = bp(noise(d), 150, 2500) * (x / d) ** 4 * 0.35
revhit = verb(load('impact/impactmetal_heavy_000.ogg', 0.7), 'big', 0.7)[0][::-1]
swell = riser.copy(); m_ = min(len(revhit), len(swell)); swell[-m_:] += revhit[-m_:] * 0.5
swell[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR))
add(swell, 28.4, g=0.8)
whoosh(28.6, 0.25, 0.15)
# =================================================================== fold the tail back to the start (seamless loop)
L[:PAD] += L[N:N + PAD]; R[:PAD] += R[N:N + PAD]
X = np.vstack([L[:N], R[:N]])
X3 = np.concatenate([X, X, X], 1)      # filter circularly so the loop point has no filter start-up step
X3 = hp(X3, 22, 2)
X3 = lp(X3, 9000, 4)   # v2: tame the hiss on top
X = X3[:, N:2 * N]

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
