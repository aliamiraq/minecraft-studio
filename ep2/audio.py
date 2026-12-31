# EP2 "THE CAT CAME BACK" v5 (30 s) - sound design + score, 100% synthesized (numpy/scipy) + CC0 SFX (sfx-library branch).
# Seamless loop: everything is rendered on a circular timeline (tails past 22 s wrap onto the start, drones use
# frequencies that are whole multiples of 1/22 Hz) and the master dynamics run on the tiled signal.
# Usage: python3 ep2/audio.py out.wav [--sfx assets/sfx]   (sfx dir = assets/sfx from branch sfx-library)
import numpy as np, subprocess, sys, os, argparse
from scipy import signal

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--sfx', default='assets/sfx')
ap.add_argument('--lufs', type=float, default=-11.0)
A = ap.parse_args()
SR = 48000; DUR = 30.0; N = int(SR * DUR); PAD = int(SR * 4)
L = np.zeros(N + PAD); R = np.zeros(N + PAD)
rng = np.random.default_rng(2)
DROP, MORNING = 8.0, 13.5          # source-time (v4 timeline) constants
# v5: same time map as ep2/film.py (output tau -> source s). v4 FX are written in source time and placed through M(s).
TMAP = [(0.0, 0.0), (1.0, 1.0), (3.9, 3.45), (5.0, 3.5), (5.9, 3.78), (6.04, 3.92), (6.3, 4.16), (7.0, 5.0), (8.0, 6.0), (11.0, 6.0),
        (12.0, 7.2), (12.4, 7.2), (12.7, 7.5), (13.5, 8.0), (14.0, 8.5), (15.0, 9.2), (15.7, 9.8), (15.9, 9.95), (17.6, 10.9), (18.6, 11.3),
        (21.2, 11.3), (21.8, 12.0), (23.0, 13.5), (25.5, 17.0), (28.5, 20.0), (30.0, 22.0)]
def M(sv):
    if sv <= 0: return sv
    for (t0, s0), (t1, s1) in zip(TMAP, TMAP[1:]):
        if s0 <= sv <= s1 and s1 > s0: return t0 + (t1 - t0) * (sv - s0) / (s1 - s0)
    return TMAP[-1][0] + (sv - TMAP[-1][1])
SRC_T = [False]                    # when True, add() takes source times
CUTS = [1.0, 3.5, 5.0, 6.5, 7.2, 8.0, 8.5, 9.2, 9.8, 10.5, 12.0, 13.5, 17.0, 20.0]
HIT0 = 6 / 30.0 - 1 / 30.0     # frame 6 of the hook

def tt(d): return np.arange(int(d * SR)) / SR
def qf(f): return round(f * DUR) / DUR          # loop-periodic frequency
def add(sig, t, g=1.0, pan=0.0, wrap=True):
    """place mono or (2,n) stereo signal at time t (s); negative t / tails wrap around the loop"""
    if SRC_T[0]: t = M(t)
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

# =================================================================== BEDS (full-length, loop periodic)
T_ = np.arange(N) / SR
# 1) sub-bass drone: 36 Hz family, slow beating, swells into the drop, lighter (higher, softer) in the morning
f0 = qf(36.0)
sub = (np.sin(2 * np.pi * f0 * T_) + 0.5 * np.sin(2 * np.pi * qf(f0 * 1.5 + 0.1) * T_) + 0.35 * np.sin(2 * np.pi * qf(f0 * 2.01) * T_)
       + 0.25 * np.sin(2 * np.pi * qf(54.5) * T_ + 1.3 * np.sin(2 * np.pi * qf(0.27) * T_)))
sub = np.tanh(1.4 * sub) * (0.75 + 0.25 * np.sin(2 * np.pi * qf(0.18) * T_))
g_sub = curve([(0, .55), (1.0, .32), (5.0, .38), (7.0, .45), (9.0, .5), (10.6, .66), (11.0, .07), (12.0, .1), (13.45, .75), (13.5, 1.0), (18.0, .8),
               (19.3, .95), (21.2, .8), (22.9, .7), (23.0, .1), (25.5, .12), (28.4, .25), (29.2, .55), (30, .55)])
add(sub * g_sub * 0.7, 0)
# dark pad: detuned saws (minor 2nd cluster), lowpassed - tension that climbs to the drop
pad = np.zeros(N)
for f, ph in ((qf(73.4), 0), (qf(77.8), 1), (qf(110.0), 2), (qf(116.5), 3), (qf(146.8), 4)):
    pad += osc(f * (1 + 0.003 * np.sin(2 * np.pi * qf(0.13) * T_ + ph)), DUR, 'saw', ph)
pad_dark = lp(pad, 380); pad_open = lp(pad, 1500)
g_pad = curve([(0, .0), (1.0, .05), (5.0, .1), (7.0, .16), (9.0, .2), (10.9, .26), (11.0, .0), (12.0, .03), (13.48, .34), (13.5, 0), (17.6, 0),
               (17.7, .1), (22.9, .14), (23.0, 0), (30, 0)])
g_open = curve([(0, 0), (7.0, 0), (13.48, 1.0), (13.5, 0), (30, 0)])
add(pad_dark * g_pad * (1 - g_open) * 0.12 + pad_open * g_pad * g_open * 0.10, 0, pan=0)
# 2) rain bed: muffled indoors, opens at the window shot and when the door is gone; none in the morning
rn = noise(DUR)
rain_open = hp(lp(rn, 2200, 4), 250) * 0.5   # v2: darker rain, no high hiss band
rain_muff = lp(rn, 650, 4) * 1.8
# droplet ticks on the roof/glass
for i in range(500):
    t = rng.uniform(0, 22.9)
    k = np.exp(-tt(0.02) * 300) * np.sin(2 * np.pi * rng.uniform(1800, 4500) * tt(0.02))
    j = int(t * SR); rain_open[j:j + len(k)] += k * rng.uniform(0.02, 0.08) * (j + len(k) < N)
g_muff = curve([(0, 0), (0.2, .55), (1.0, .5), (4.9, .5), (5.1, .35), (7.0, .45), (8.4, .38), (10.9, .35), (11.05, .06), (12.0, .1), (13.5, .2), (13.51, .1),
                 (22.95, .1), (23.0, 0), (30, 0)])
g_ropen = curve([(0, 0), (0.25, 0.05), (4.9, .04), (5.1, .32), (6.9, .3), (7.1, .05), (8.3, .05), (8.6, .2), (10.4, .18), (10.9, .05), (13.49, .03), (13.5, .55),
                 (14.0, .4), (17.6, .4), (21.8, .3), (22.95, .3), (23.0, 0), (30, 0)])
rs = np.vstack([rain_open, np.roll(rain_open, 1777)])
add(np.vstack([rain_muff * g_muff + rs[0] * g_ropen * 0.35, np.roll(rain_muff, 911) * g_muff + rs[1] * g_ropen * 0.35]) * 0.22, 0)
# 3) candle crackle (1.0 - 8.0), louder in the candle close-up
g_cand = curve([(0, .3), (1.0, .55), (10.9, .55), (11.0, .7), (12.0, .5), (13.48, .7), (13.5, 0), (30, 0)])
cr = np.zeros(N)
for i in range(200):
    t = rng.uniform(0.05, 13.48); j = int(t * SR); d = rng.uniform(0.002, 0.012)
    k = noise(d) * np.exp(-tt(d) * rng.uniform(300, 900)); cr[j:j + len(k)] += k * rng.uniform(0.1, 1.0) ** 2
cr = bp(cr, 700, 3500)   # + soft flame flutter
add(cr * g_cand * 0.14, 0, pan=0.25)
# 4) morning: warm air + birds
air = bp(noise(DUR), 120, 600) * 0.5
g_air = curve([(0, 0), (22.99, 0), (23.4, .55), (28.3, .5), (29.4, .1), (30, 0)])
add(np.vstack([air, np.roll(air, 3001)]) * g_air * 0.12, 0)
def bird(t, pan, base, n=4):
    for k in range(n):
        d = rng.uniform(0.05, 0.11); x = tt(d)
        f = base * (1 + 0.5 * np.sin(np.pi * x / d)) * rng.uniform(0.9, 1.1) + 300 * np.sin(2 * np.pi * 38 * x)
        add(osc(f, d) * np.sin(np.pi * x / d) ** 2 * 0.09, t + k * rng.uniform(0.09, 0.15), pan=pan)
for t in np.arange(23.3, 29.2, 0.5):
    if rng.random() < 0.75: bird(t + rng.uniform(0, 0.3), rng.uniform(-0.8, 0.8), rng.uniform(2600, 4200), rng.integers(2, 6))

# =================================================================== MUSIC: music-box motif for the cat (v4 times = source, mapped by M)
SRC_T[0] = True
def mbox(freq, d=1.6, g=1.0):
    x = tt(d); s = np.zeros(len(x))
    for h, a, dec in ((1, 1, 3.5), (2.76, .35, 7), (5.4, .2, 12), (8.93, .1, 18)):
        s += a * np.sin(2 * np.pi * freq * h * x) * np.exp(-x * dec)
    s[:96] *= np.linspace(0, 1, 96)
    return s * g
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
motif = [(81, 0.0), (84, 0.36), (88, 0.72), (87, 1.08), (84, 1.62), (80, 1.98)]     # A5 C6 E6 D#6 C6 G#5 (eerie)
mb_dry = np.zeros(int(4 * SR))
for m, dt in motif:
    s = mbox(NOTE(m)); j = int(dt * SR); mb_dry[j:j + len(s)] += s[:len(mb_dry) - j]
mb = verb(mb_dry * 0.11, 'big', 0.45)
add(mb * 0.85, 1.15)                            # cabin, the sleeping cat
add(verb(mb_dry[:int(2.5 * SR)] * 0.08, 'big', 0.6) * 0.8, 14.3)     # morning, distant, slower feel
detuned = np.zeros(int(4 * SR))
for m, dt in motif[:4]:
    s = mbox(NOTE(m) * 0.997, 2.0); j = int(dt * 1.15 * SR); detuned[j:j + len(s)] += s[:len(detuned) - j]
add(verb(detuned * 0.12, 'big', 0.5), 17.6)     # roof cat, detuned
# glint chime at 18.45 (cat eyes) + low tone
x = tt(2.5)
chime = sum(np.sin(2 * np.pi * NOTE(96) * h * x) * np.exp(-x * (4 + 3 * h)) / h for h in (1, 2.01, 3.03))
add(verb(chime * 0.12, 'big', 0.55), 18.42, pan=0.1)
low = np.sin(2 * np.pi * 55 * x) * np.minimum(1, x * 2) * np.exp(-np.maximum(0, x - 1.0) * 2)
add(low * 0.25, 18.45)

# =================================================================== FX
def whoosh(t, d=0.32, g=1.0, pan=0.0, up=True):
    x = tt(d); n = noise(d)
    fc = np.where(x < d * 0.6, 400 + 5000 * (x / (d * 0.6)) ** 2, 5400 - 4000 * (x - d * 0.6) / (d * 0.4)) if up else 3000 * np.exp(-x * 8) + 300
    y = np.zeros(len(n)); blk = 480
    for b in range(0, len(n), blk):
        f = max(200, min(15000, fc[b])); seg = n[max(0, b - 256): b + blk]
        y[b:b + blk] = bp(seg, f * 0.6, min(f * 1.6, 20000))[-len(y[b:b + blk]):]
    e = np.sin(np.pi * x / d) ** 1.5
    add(np.vstack([y * e, np.roll(y, 211) * e]) * 0.5 * g, t - d * 0.6, pan=pan)
for c in CUTS:
    if c not in (3.5, 8.0, 13.5, 17.0): continue   # v2: whoosh only on the big cuts
    g = {8.0: 0.6, 13.5: 0.3, 3.5: 0.25, 17.0: 0.25}.get(c, 0.3)
    whoosh(c, 0.3 if c not in (13.5,) else 0.5, g, pan=rng.uniform(-0.4, 0.4))

def boom(t, g=1.0, f_hi=110, f_lo=28, d=2.2, space='big'):
    x = tt(d); f = f_lo + (f_hi - f_lo) * np.exp(-x * 9)
    b = np.tanh(2.5 * osc(f, d)) * env_ar(len(x), 0.002, 2.2)
    click = hp(noise(0.04), 1500) * np.exp(-tt(0.04) * 120)
    body = lp(noise(0.6), 900) * np.exp(-tt(0.6) * 9)
    m = np.zeros(len(x)); m += b; m[:len(click)] += click * 0.7; m[:len(body)] += body * 0.8
    add(verb(m, space, 0.25) * g, t)
def screech(t, d=0.7, g=1.0, f0=1300, rise=1.6, pan=0.0):
    x = tt(d); f = f0 * (1 + (rise - 1) * (x / d) ** 0.7) * (1 + 0.04 * np.sin(2 * np.pi * 31 * x))
    s = osc(f, d, 'saw') + 0.6 * osc(f * 1.507, d, 'saw') + 0.5 * osc(f * 0.5 * (1 + 0.01 * np.sin(2 * np.pi * 7 * x)), d, 'sq')
    s = bp(s, 900, 5000) + bp(noise(d), 2000, 5000) * 0.12
    s = np.tanh(2.0 * s) * env_ar(len(x), 0.01, 3.0 / d)
    add(verb(s, 'cabin', 0.35) * g * 0.35, t, pan=pan)
def heartbeat(t, g=1.0):
    for k, (dt, a) in enumerate(((0, 1.0), (0.17, 0.7))):
        x = tt(0.25); s = np.sin(2 * np.pi * (48 + 30 * np.exp(-x * 30)) * x) * np.exp(-x * 18)
        add(lp(s, 200) * a * g * 0.9, t + dt)
def sfx(rel, t, g=1.0, speed=1.0, pan=0.0, space=None, wet=0.3, lpf=None, rev=False):
    x = load(rel, speed)
    if rev: x = x[::-1]
    if lpf: x = lp(x, lpf)
    add(verb(x, space, wet) * g if space else x * g, t, pan=pan)

# --- blood: wet, blocky-cartoon splats (filtered noise burst + low thump + short squelch), drips
def splat(t, g=1.0, pan=0.0, lpf=None, big=False):
    d = 0.22 if big else 0.13; x = tt(d)
    n_ = bp(noise(d), 250, 2600 if not big else 1800) * np.exp(-x * (22 if big else 38))
    th = np.sin(2 * np.pi * (140 * np.exp(-x * 10) + 55) * x) * np.exp(-x * 26)
    sq = np.sin(2 * np.pi * (700 - 450 * x / d) * x) * np.exp(-x * 30) * 0.35
    y = n_ * 0.9 + th * (0.8 if big else 0.5) + sq
    if lpf: y = lp(y, lpf)
    add(verb(y, 'cabin', 0.22) * g * 0.45, t, pan=pan)
def drip(t, g=1.0, pan=0.0):
    x = tt(0.11); dr = np.sin(2 * np.pi * (1100 - 650 * x / 0.11) * x) * np.exp(-x * 48)
    tick = bp(noise(0.02), 1200, 5000) * np.exp(-tt(0.02) * 220)
    y = dr.copy(); y[:len(tick)] += tick * 0.25
    add(verb(y * 0.22 * g, 'cabin', 0.35), t, pan=pan)

# --- HOOK (0.0 - 1.0): wet drip + SPLAT on the book (f3), whip-up whoosh, HIT on f6 + screech stab
drip(0.012, 0.8, pan=0.05)
splat(2 / 30.0, 1.0, pan=0.05)
whoosh(0.16, 0.13, 0.35, pan=-0.1)
for tb_ in (0.637, 0.798, 0.957): splat(tb_, 0.42, pan=0.05)
boom(HIT0, 1.35, 130, 30, 2.6)
screech(HIT0, 0.55, 1.1, 1500, 1.25, pan=-0.1)
sfx('creature/roar_01.ogg', HIT0 + 0.01, 0.55, speed=1.35, space='cabin', wet=0.3)
sfx('impact/impactwood_heavy_000.ogg', HIT0, 0.7, speed=0.7, space='cabin')
# a breath right before the hit (inside the swell)
br = bp(noise(0.35), 400, 2500) * np.sin(np.pi * tt(0.35) / 0.35) ** 2
add(br * 0.18, HIT0 - 0.36, pan=0.2)
# --- cabin: creaks, page turn, cat purr
sfx('wood_metal/wood_squeak_01.ogg', 1.6, 0.22, speed=0.6, pan=-0.5, space='cabin', wet=0.45)
sfx('rpg/book_01.ogg' if os.path.exists(os.path.join(A.sfx, 'rpg/book_01.ogg')) else 'rpg/item_wood_01.ogg', 2.55, 0.18, pan=0.4, space='cabin')
purr = lp(noise(2.2), 300) * (0.5 + 0.5 * np.sin(2 * np.pi * 26 * tt(2.2))) * np.sin(np.pi * tt(2.2) / 2.2)
add(purr * 0.14, 1.2, pan=0.5)
sfx('wood_metal/wood_squeak_02.ogg', 3.05, 0.16, speed=0.5, pan=0.6, space='cabin', wet=0.5)
# --- window: the grinner rises into the glass - wet breath on the pane, palm SLAP (3.92), squeaky bloody smear down (4.16-5.0)
sfx('creature/monster_04.ogg', 3.62, 0.3, speed=0.7, pan=-0.3, space='out', wet=0.5, lpf=1800)
sfx('break_fall_hit/bfh1_glass_hit_01.ogg', 3.92, 0.5, speed=0.75, pan=0.25, space='cabin', wet=0.35)
splat(3.925, 0.35, pan=0.25, lpf=2200)
x = tt(0.84); fq = 1400 + 500 * np.sin(2 * np.pi * 2.3 * x) + 120 * np.sin(2 * np.pi * 37 * x)
squeak = bp(osc(fq, 0.84, 'saw'), 900, 3200) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 5.5 * x))) * np.sin(np.pi * x / 0.84) ** 0.6
add(verb(squeak * 0.035, 'cabin', 0.3), 4.16, pan=0.25)
x = tt(1.6); tone = (np.sin(2 * np.pi * 622 * x) + np.sin(2 * np.pi * 659 * x)) * np.sin(np.pi * x / 1.6) ** 2
add(verb(tone * 0.05, 'big', 0.6), 3.6)
# --- Nova push: heartbeat (slow), cat ears (soft chirp)
for k in range(4): heartbeat(5.05 + k * 0.72, 0.8 + 0.1 * k)
sfx('cat/cat_meows_-_tiny_tito.ogg', 5.5, 0.12, speed=0.85, pan=0.4, space='cabin', wet=0.5)
# --- near silence: single creak, flame flutter (in crackle bed), handle squeal + rising sweep
sfx('wood_metal/wood_cracking_01.ogg', 6.75, 0.25, speed=0.55, pan=0.6, space='cabin', wet=0.5)
# TWIST: the cat leaps off the crate (paw thump + soft whoosh), CLANKS onto the lever, hangs and pulls it down (squeal), latch clack
sfx('impact/footstep_wood_002.ogg', 7.22, 0.35, speed=1.6, pan=0.35, space='cabin', wet=0.3)
whoosh(7.36, 0.2, 0.22, pan=0.5)
sfx('cat/cat_meows_-_tiny_tito.ogg', 7.26, 0.1, speed=1.15, pan=0.4, space='cabin', wet=0.4)
sfx('rpg/lock_01.ogg', 7.46, 0.6, speed=0.7, pan=0.55, space='cabin', wet=0.25)
sfx('rpg/metalclick_01.ogg' if os.path.exists(os.path.join(A.sfx, 'rpg/metalclick_01.ogg')) else 'rpg/lock_01.ogg', 7.47, 0.35, speed=0.5, pan=0.55, space='cabin', wet=0.3)
x = tt(0.34); sq = bp(osc(900 + 500 * x / 0.34 + 30 * np.sin(2 * np.pi * 11 * x), 0.34, 'saw'), 700, 4000) * np.sin(np.pi * x / 0.34)
add(verb(sq * 0.06, 'cabin', 0.3), 7.5, pan=0.55)
sfx('rpg/lock_01.ogg', 7.82, 0.5, speed=0.45, pan=0.55, space='cabin', wet=0.3)
x = tt(0.8); sw = bp(noise(0.8), 300, 9000) * (x / 0.8) ** 3
sweep = osc(200 * 2 ** (4 * (x / 0.8) ** 2), 0.8, 'saw') * (x / 0.8) ** 2
add(verb(sw * 0.4 + bp(sweep, 200, 6000) * 0.15, 'big', 0.3), 7.2)
br = bp(noise(0.6), 300, 2000) * np.sin(np.pi * tt(0.6) / 0.6) ** 2
add(br * 0.1, 7.35, pan=0.6)
# --- DROP 8.0: door smash + huge hit + screech + candle out
boom(DROP, 1.6, 140, 26, 3.0)
sfx('wood_metal/wood_slam_01.ogg', DROP, 1.0, speed=0.75, pan=0.5, space='cabin', wet=0.3)
sfx('wood_metal/wood_breaking_01.ogg', DROP + 0.02, 0.8, speed=0.8, pan=0.4, space='cabin', wet=0.3)
sfx('break_fall_hit/bfh1_wood_breaking_02.ogg', DROP + 0.05, 0.6, pan=0.2, space='cabin')
for k, tt_ in enumerate((0.25, 0.42, 0.6, 0.85)):
    sfx('wood_metal/wood_falling_0%d.ogg' % (k + 1), DROP + tt_, 0.3, pan=rng.uniform(-0.6, 0.6), space='cabin')
screech(DROP + 0.05, 0.9, 1.4, 1200, 1.9, pan=0.3)
sfx('creature/roar_02.ogg', DROP + 0.1, 0.6, speed=1.2, space='cabin', wet=0.35, pan=0.3)
x = tt(0.35); puff = bp(noise(0.35), 200, 2000) * np.exp(-x * 9)
add(puff * 0.25, DROP + 0.02, pan=-0.2)              # candle blown out
# blood burst sprays across the wall: one big wet hit + a spatter of small splats landing over ~0.35 s
splat(DROP + 0.12, 1.1, pan=-0.45, big=True)
for k in range(14): splat(DROP + 0.15 + k * 0.022 + rng.uniform(0, 0.015), rng.uniform(0.18, 0.4), pan=rng.uniform(-0.7, 0.3))
# claws scrabbling across planks during the crawl (8.0-10.0) and the exit (11.5-13.5, muffled from under the table)
def claws(t0, t1, g, lpf=None, pan0=0.3, pan1=-0.3, rate=0.09):
    t = t0
    while t < t1:
        u = (t - t0) / (t1 - t0)
        sfx('impact/footstep_wood_00%d.ogg' % rng.integers(0, 5), t, g * rng.uniform(0.6, 1.0), speed=rng.uniform(1.4, 1.9),
            pan=pan0 + (pan1 - pan0) * u, space='cabin', wet=0.25, lpf=lpf)
        t += rate * rng.uniform(0.7, 1.3)
claws(8.1, 10.0, 0.42)
# --- quick cuts: Lily's scream (synth stab, no voice), grin screech, pounce impact
x = tt(0.75); f = 880 * (1 + 0.25 * np.sin(np.pi * x / 0.75)) * (1 + 0.03 * np.sin(2 * np.pi * 7 * x))
scr = sum(bp(osc(f * h, 0.75, 'saw'), 700 * h, 3200 * h) / h for h in (1, 1.5, 2))
scr = np.tanh(2.2 * scr) * env_ar(len(x), 0.03, 2.5) + bp(noise(0.75), 1500, 4000) * 0.06 * env_ar(len(x), 0.02, 4)
add(verb(scr * 0.2, 'cabin', 0.35), 8.5, pan=-0.35)
boom(8.5, 0.6, 90, 32, 1.2, 'cabin')
screech(9.2, 0.6, 1.2, 1700, 1.35, pan=0.15)
sfx('creature/attack_02.ogg', 9.25, 0.5, speed=0.9, space='cabin', pan=0.1)
for tb_ in np.arange(8.6, 9.8, 0.13): drip(tb_ + 0.3, 0.35, pan=rng.uniform(-0.3, 0.3))     # blood dripping off the teeth
# the DRAG: yanked off her feet (body slam on the boards), scream pulled away into the dark, body scraping the floor
boom(9.86, 0.9, 120, 30, 1.6, 'cabin')
sfx('creature/attack_04.ogg', 9.82, 0.6, speed=0.85, space='cabin', pan=-0.4)
sfx('impact/impactwood_heavy_002.ogg', 9.9, 0.8, speed=0.8, space='cabin', pan=-0.4)
splat(9.95, 0.55, pan=-0.3, big=True)
d_ = 3.4; x = tt(d_)
fsc = 760 * (1 + 0.22 * np.sin(np.pi * np.minimum(1, x / 0.9))) * (1 - 0.18 * x / d_) * (1 + 0.035 * np.sin(2 * np.pi * 8 * x))
scr2 = sum(bp(osc(fsc * h, d_, 'saw'), 600 * h, 3000 * h) / h for h in (1, 1.5, 2))
scr2 = np.tanh(2.0 * scr2) * np.exp(-x * 0.9) * np.minimum(1, x / 0.03)
cut = 4200 * np.exp(-x * 0.9) + 450
y = np.zeros(len(scr2)); blk = 2400
for b in range(0, len(scr2), blk): y[b:b + blk] = lp(scr2[max(0, b - 2400):b + blk], cut[b])[-len(y[b:b + blk]):]
yy = verb(y * 0.17, 'cabin', 0.3)
pan_ = np.linspace(-0.35, 0.75, yy.shape[1]); add(np.vstack([yy[0] * np.cos((pan_ + 1) * np.pi / 4) * 1.41, yy[1] * np.sin((pan_ + 1) * np.pi / 4) * 1.41]), 9.88)
x = tt(3.5); sc = bp(noise(3.5), 180, 1400) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 9 * x + 2 * np.sin(2 * np.pi * 0.7 * x))))
spd = np.interp(x, [0, 0.05, 0.2, 0.65, 2.1, 3.0, 3.5], [0, 1.0, 0.9, 0.55, 0.6, 0.35, 0])
add(verb(sc * spd * 0.16, 'cabin', 0.3), 9.88, pan=0.2)
# --- hiding: fast heartbeat, held breath, muffled claws, blood drips
for k in range(7): heartbeat(10.6 + k * 0.42, 1.0)
br = bp(noise(1.4), 250, 1600) * np.sin(np.pi * tt(1.4) / 1.4) ** 3
add(br * 0.07, 10.7, pan=0.05)
claws(11.5, 13.4, 0.3, lpf=2500, pan0=-0.6, pan1=0.7, rate=0.12)
sfx('creature/misc_05.ogg', 12.3, 0.35, speed=0.7, space='cabin', wet=0.4, lpf=3000, pan=0.2)
for td in (10.802, 10.992, 11.182, 11.372, 11.562, 11.752, 11.942, 12.132, 12.322, 12.512, 12.702, 12.892, 13.082, 13.272, 13.462):
    drip(td, 0.8, pan=rng.uniform(-0.25, 0.25))        # blood dripping off the table edge in front of Nova
# --- morning: door creaks on its broken hinge
sfx('wood_metal/wood_squeak_01.ogg', 14.4, 0.28, speed=0.45, pan=0.5, space='morning', wet=0.35)
sfx('rpg/dooropen_1.ogg', 15.8, 0.2, speed=0.6, pan=0.55, space='morning', wet=0.35)
# roof: the cat licks its bloody paw (soft wet licks, 3.2 per second), then the glint
for k in range(4):
    t_l = 17.0 + (k + 0.1) / 3.2
    x = tt(0.09); lk = bp(noise(0.09), 900, 3200) * np.sin(np.pi * x / 0.09) ** 2 + np.sin(2 * np.pi * (520 - 200 * x / 0.09) * x) * np.exp(-x * 40) * 0.3
    add(verb(lk * 0.06, 'out', 0.25), t_l, pan=0.0)
sfx('cat/cat_meows_-_food_time_11.ogg', 18.3, 0.1, speed=0.75, pan=0.0, space='out', wet=0.5)
SRC_T[0] = False
# =================================================================== v5 NEW SFX (output time)
# Lily walks to the window: three soft wooden steps + a floor creak, a breath at the glass
for k, ts in enumerate((8.18, 8.4, 8.6)):
    sfx('impact/footstep_wood_00%d.ogg' % (k + 1), ts, 0.28, speed=0.9, pan=-0.45, space='cabin', wet=0.3)
sfx('wood_metal/wood_squeak_02.ogg', 8.65, 0.14, speed=0.55, pan=-0.4, space='cabin', wet=0.5)
br = bp(noise(0.5), 300, 1800) * np.sin(np.pi * tt(0.5) / 0.5) ** 2; add(br * 0.08, 8.7, pan=-0.4)
# glass SCRATCH: three long nail strokes on the pane before the slap (5.25-5.9), glassy squeal + grit
for k, (t0_, d_) in enumerate(((5.22, 0.26), (5.5, 0.22), (5.72, 0.17))):
    x = tt(d_); f = (2600 + 900 * k) * (1 - 0.25 * x / d_) * (1 + 0.02 * np.sin(2 * np.pi * 47 * x)) + rng.normal(0, 60, len(x))
    sc_ = bp(osc(f, d_, 'saw'), 1500, 6500) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * x)))
    sc_ += bp(noise(d_), 2500, 7000) * 0.25
    sc_ *= np.sin(np.pi * x / d_) ** 0.5
    add(verb(sc_ * 0.07, 'cabin', 0.3), t0_, pan=0.25)
# the CAT-GRINNER LOOK (9-11): rising glassy cluster + sub swell, the cat's low growl, a wet breath on the glass,
# and a sharp sting on the red slit flash (10.65)
x = tt(2.0); cl = sum(np.sin(2 * np.pi * f_ * x) for f_ in (311.1, 329.6, 349.2)) * (x / 2.0) ** 2
add(verb(cl * 0.045, 'big', 0.6), 9.0, pan=-0.1)
add(np.sin(2 * np.pi * 41.2 * x) * (x / 2.0) ** 1.5 * 0.35, 9.0)
x = tt(1.4); growl = lp(noise(1.4), 260) * (0.55 + 0.45 * np.sin(2 * np.pi * 27 * x)) * np.sin(np.pi * x / 1.4) ** 1.5
add(growl * 0.55, 9.15, pan=0.3)
sfx('creature/monster_04.ogg', 9.75, 0.25, speed=0.6, pan=-0.3, space='out', wet=0.5, lpf=1500)
x = tt(1.8)
sting = sum(np.sin(2 * np.pi * NOTE(91) * h * x) * np.exp(-x * (5 + 3 * h)) / h for h in (1, 2.02, 2.99))
add(verb(sting * 0.16, 'big', 0.5), 10.65, pan=0.1)
boom(10.65, 0.55, 95, 30, 1.4)
# candle gutters (11-12): three flame flutters / near-outs
for tg_ in (11.17, 11.52, 11.86):
    x = tt(0.25); fl_ = bp(noise(0.25), 150, 1200) * np.exp(-x * 9); add(fl_ * 0.2, tg_, pan=-0.1)
# cat crouch (12-12.4): low growl + tail swish
x = tt(0.45); add(lp(noise(0.45), 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * x)) * np.sin(np.pi * x / 0.45) * 0.4, 12.0, pan=0.4)
whoosh(12.3, 0.18, 0.15, pan=0.45)
# UNDER-TABLE PEEK (18.6-21.2): fast scuttle to the table, table creak, close wet breathing, the face lowers into view
# (sub drop + wet squelch of the grin), a hard hit on the over-the-shoulder cut, held-breath heartbeat, scuttle away
claws(18.62, 19.15, 0.5, pan0=0.6, pan1=0.0, rate=0.05)
sfx('wood_metal/wood_squeak_01.ogg', 19.15, 0.3, speed=0.7, pan=0.0, space='cabin', wet=0.35)
for k in range(5):
    br = bp(noise(0.4), 250, 1500) * np.sin(np.pi * tt(0.4) / 0.4) ** 2
    add(br * 0.12, 19.25 + k * 0.38, pan=0.05)
x = tt(1.2); drop_ = np.sin(2 * np.pi * (70 * np.exp(-x * 2) + 28) * x) * np.exp(-x * 1.6)
add(drop_ * 0.7, 19.3)
splat(19.35, 0.35, pan=0.0, lpf=1600)
boom(19.6, 1.0, 120, 28, 1.8, 'cabin')
screech(19.62, 0.4, 0.6, 1500, 1.2, pan=-0.1)
for k in range(6): heartbeat(19.8 + k * 0.33, 1.1)
claws(20.85, 21.25, 0.4, pan0=0.0, pan1=0.7, rate=0.05)
whoosh(9.0, 0.22, 0.18, pan=0.2); whoosh(18.6, 0.25, 0.3, pan=-0.2)
# --- loop tail: reverse swell (reversed hit + noise riser) that resolves exactly into the HIT on the hook (frame-6 time)
T_SW = M(20.35)
d = DUR - T_SW + HIT0
x = tt(d); riser = bp(noise(d), 150, 2500) * (x / d) ** 4 * 0.4
revhit = load('impact/impactwood_heavy_000.ogg', 0.7); revhit = verb(revhit, 'big', 0.7)[0][::-1]
sw = osc(60 * 2 ** (3.5 * (x / d) ** 3), d, 'saw') * (x / d) ** 3
swell = riser * 0.5 + bp(sw, 60, 3000) * 0.18
swell[-len(revhit):] += revhit[-len(swell):] * 0.8 if len(revhit) <= len(swell) else revhit[-len(swell):] * 0.8
swell[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR))
add(swell, T_SW, g=0.9)
ssub = np.sin(2 * np.pi * 36 * x) * (x / d) ** 2
add(ssub * 0.25, T_SW)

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
Y = Y * dk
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
