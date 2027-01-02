# SHARED copy (shared/pixtex.py) of ep3/pixtex.py for the EP1/EP2 rebuilds (ep1/, ep2r/), plus new tiles
# (crate, wax, leather, paper, jar glass, twig, flowers, hair, rug, blanket, fish, dark metal) and atlases (lily, raider).
# EP3 procedural pixel textures - 100% code (numpy), 16x16 block tiles and 64x64 character skin atlases.
# No Mojang files, no AI images: every pixel is painted here by hand-written rules (palette ramps, value noise,
# bevels, mortar lines, grain). Arrays are float sRGB RGBA in [0, 1], row 0 = TOP of the image (film.py flips for bpy).
# Usage outside Blender:  python3 ep3/pixtex.py out_dir   -> writes every tile/atlas as PNG + a contact sheet.
import numpy as np

def rgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])

def ramp(cols, t):
    """map t in [0,1] through a list of hex colours (piecewise linear)"""
    C = np.array([rgb(c) for c in cols]); t = np.clip(t, 0, 1) * (len(C) - 1)
    i = np.minimum(np.floor(t).astype(int), len(C) - 2); f = (t - i)[..., None]
    return C[i] * (1 - f) + C[i + 1] * f

def vnoise(n, cell, seed):
    """tileable value noise, n x n, with cell size in px"""
    r = np.random.default_rng(seed); k = max(1, n // cell)
    g = r.random((k, k)); y, x = np.mgrid[0:n, 0:n] / cell
    x0 = np.floor(x).astype(int) % k; y0 = np.floor(y).astype(int) % k; fx = x - np.floor(x); fy = y - np.floor(y)
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0, x0]; b = g[y0, (x0 + 1) % k]; c = g[(y0 + 1) % k, x0]; d = g[(y0 + 1) % k, (x0 + 1) % k]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy

def white(n, seed, m=None): return np.random.default_rng(seed).random((n, m or n))
def rgba(c, a=None):
    a = np.ones(c.shape[:2]) if a is None else a
    return np.concatenate([np.clip(c, 0, 1), a[..., None]], -1)

# ---------------------------------------------------------------- block tiles (16 x 16)
N = 16
def grass_top(seed=1):
    t = 0.55 * vnoise(N, 4, seed) + 0.45 * white(N, seed + 1)
    t = np.round(t * 5) / 5
    return rgba(ramp(['#2e5a1c', '#3f7326', '#4f8a2e', '#62a038', '#79b548'], t))

def dirt(seed=2):
    t = 0.5 * vnoise(N, 4, seed) + 0.5 * white(N, seed + 1); t = np.round(t * 4) / 4
    c = ramp(['#4a3120', '#5f4029', '#755034', '#8a6342'], t)
    w = white(N, seed + 2); c[w > 0.93] = rgb('#a68a6a'); c[w < 0.05] = rgb('#3a2616')     # pebbles / pits
    return rgba(c)

def grass_side(seed=3):
    d = dirt(seed)[..., :3].copy(); g = grass_top(seed + 7)[..., :3]
    r = np.random.default_rng(seed); depth = 3 + r.integers(0, 3, N)
    for x in range(N):
        d[:depth[x], x] = g[:depth[x], x]
        if r.random() < 0.35: d[depth[x], x] = g[depth[x] % N, x] * 0.8     # ragged drips
    d[0, :] *= 1.08
    return rgba(d)

def path_top(seed=4):     # trodden dirt path (darker, flatter, wet at night)
    t = 0.6 * vnoise(N, 5, seed) + 0.4 * white(N, seed + 1); t = np.round(t * 4) / 4
    c = ramp(['#3f2c1d', '#4f3826', '#5e4430', '#6d5039'], t)
    c[white(N, seed + 3) > 0.94] = rgb('#7c6a55')
    return rgba(c)

def oak_planks(seed=5, base=('#6b4a2a', '#8a6236', '#a37a45', '#b88d52')):
    r = np.random.default_rng(seed); c = np.zeros((N, N, 3))
    for b in range(4):                      # four boards, 4 px tall
        y0 = b * 4; tone = r.uniform(-0.12, 0.12)
        grain = vnoise(N, 3, seed + b)[:4] * 0.5 + 0.5 * np.repeat(white(1, seed + 10 + b, N), 4, 0)
        t = np.clip(0.55 + tone + 0.35 * (grain - 0.5), 0, 1)
        c[y0:y0 + 4] = ramp(list(base), np.round(t * 6) / 6)
        c[y0 + 3] = ramp(list(base), np.full(N, 0.05))                    # dark seam under each board
        c[y0] *= 1.06                                                      # lit top edge
        j = r.integers(2, 14)                                              # butt joint
        c[y0:y0 + 3, j] = ramp(list(base), np.full(3, 0.1))
        for k in range(2):                                                 # grain streaks
            yy = y0 + r.integers(0, 3); xs = r.integers(0, 12); c[yy, xs:xs + r.integers(2, 5)] *= 0.86
    return rgba(c)

def dark_planks(seed=6): return oak_planks(seed, ('#2c1c10', '#3e2817', '#52361f', '#654427'))

def log_side(seed=7):
    r = np.random.default_rng(seed); c = np.zeros((N, N, 3))
    col = white(1, seed, N)[0]
    for x in range(N):
        base = 0.35 + 0.45 * col[x]
        if x % 4 == 0: base = 0.12                                          # deep bark furrows
        v = base + 0.15 * (white(N, seed + x, 1)[:, 0] - 0.5)
        c[:, x] = ramp(['#2a1c10', '#3e2a18', '#574026', '#6b5232'], np.clip(v, 0, 1))
    for k in range(4):                                                      # horizontal bark breaks
        y, x = r.integers(0, N), r.integers(0, N - 3); c[y, x:x + 3] *= 0.7
    return rgba(c)

def log_top(seed=8):
    y, x = np.mgrid[0:N, 0:N] + 0.5; d = np.maximum(abs(x - 8), abs(y - 8)) + 0.3 * white(N, seed)
    c = ramp(['#8a6236', '#a37a45', '#b88d52'], (np.sin(d * 1.7) * 0.5 + 0.5))
    c[d > 6.8] = rgb('#3e2a18')
    return rgba(c)

def stone_bricks(seed=9):
    t = 0.5 * vnoise(N, 4, seed) + 0.5 * white(N, seed + 1); t = np.round(t * 4) / 4
    c = ramp(['#6b6b6b', '#7b7b7b', '#8a8a8a', '#979797'], t)
    y, x = np.mgrid[0:N, 0:N]
    row = y // 8; xo = (x + row * 4) % 16 if False else (x + (row % 2) * 8) % 16
    mortar = (y % 8 == 7) | (xo % 16 == 15)
    hi = ((y % 8 == 0) | (xo == 0)) & ~mortar
    lo = ((y % 8 == 6) | (xo == 14)) & ~mortar
    c[hi] = c[hi] * 1.18; c[lo] = c[lo] * 0.78; c[mortar] = rgb('#3c3c3e')
    w = white(N, seed + 4); c[(w > 0.95) & ~mortar] *= 0.7                   # cracks / pits
    return rgba(c)

def mossy(c, seed):
    m = (vnoise(N, 4, seed) > 0.62); c = c.copy(); c[m, :3] = c[m, :3] * 0.6 + rgb('#3f6a2a') * 0.4; return c

def brick(seed=10):
    c = np.zeros((N, N, 3)); r = np.random.default_rng(seed); y, x = np.mgrid[0:N, 0:N]
    row = y // 4; xo = (x + (row % 2) * 4) % 16
    bid = row * 4 + xo // 8
    tone = r.uniform(-0.1, 0.1, 32)[bid]
    t = np.clip(0.55 + tone + 0.25 * (white(N, seed) - 0.5), 0, 1)
    c[:] = ramp(['#6e2a1c', '#8e3a26', '#a44a30', '#b65a3c'], np.round(t * 5) / 5)
    mortar = (y % 4 == 3) | (xo % 8 == 7)
    c[(y % 4 == 0) & ~mortar] *= 1.12
    c[mortar] = ramp(['#8d857a', '#a39b8e'], white(N, seed + 1))[mortar]
    return rgba(c)

def cobblestone(seed=11):
    r = np.random.default_rng(seed); pts = r.random((9, 2)) * N
    y, x = np.mgrid[0:N, 0:N] + 0.5; best = np.full((N, N), 1e9); second = np.full((N, N), 1e9); lab = np.zeros((N, N), int)
    for i, (px, py) in enumerate(pts):
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                d = np.hypot(x - px - ox, y - py - oy)
                m = d < best; second = np.where(m, best, np.minimum(second, d)); lab = np.where(m, i, lab); best = np.where(m, d, best)
    edge = (second - best) < 1.1
    tone = r.uniform(0.25, 0.85, 9)[lab]
    t = np.clip(tone + 0.25 * (white(N, seed + 1) - 0.5) - 0.02 * best, 0, 1)
    c = ramp(['#4e4e50', '#6a6a6c', '#838385', '#9c9c9e'], np.round(t * 5) / 5)
    c[edge] = rgb('#2f2f31')
    return rgba(c)

def glass(seed=12):
    c = np.ones((N, N, 3)) * rgb('#cfe3ea'); a = np.full((N, N), 0.06)
    a[0, :] = a[-1, :] = a[:, 0] = a[:, -1] = 0.95; c[0, :] = c[:, 0] = rgb('#eef7fa'); c[-1, :] = c[:, -1] = rgb('#9ab4bc')
    for (y0, x0) in ((3, 3), (4, 4), (5, 5), (3, 10), (4, 11)):              # streak highlights
        c[y0, x0] = rgb('#ffffff'); a[y0, x0] = 0.7
    return rgba(c, a)

def leaves(seed=13):
    t = 0.45 * vnoise(N, 3, seed) + 0.55 * white(N, seed + 1); t = np.round(t * 5) / 5
    c = ramp(['#173d12', '#235a18', '#2f7020', '#3f862a', '#55a03a'], t)
    a = (white(N, seed + 2) > 0.16).astype(float)                           # cut-out holes
    return rgba(c, a)

def wool(base=('#5a0e10', '#7e1416', '#9c1c1c', '#b42622'), seed=14):
    y, x = np.mgrid[0:N, 0:N]
    weave = ((x + y) % 4 == 0) * -0.12 + ((x - y) % 4 == 0) * 0.08
    t = np.clip(0.55 + weave + 0.3 * (vnoise(N, 4, seed) - 0.5) + 0.15 * (white(N, seed) - 0.5), 0, 1)
    return rgba(ramp(list(base), np.round(t * 5) / 5))

def cushion(seed=15): return wool(('#1c2a2a', '#263838', '#304848', '#3c5858'), seed)

def door(seed=16):
    c = dark_planks(seed)[..., :3].copy(); y, x = np.mgrid[0:N, 0:N]
    frame = (x < 2) | (x > 13) | (y < 2) | (y > 13) | ((y > 6) & (y < 9))
    c[~frame] *= 0.72
    c[(x == 2) | (y == 2) | (y == 9)] *= 0.6
    c[(y == 6) & (x > 1) & (x < 14)] *= 1.25
    c[7:9, 11:13] = rgb('#8e9090')                                          # latch plate
    return rgba(c)

def iron(seed=17, rust=0.9):
    t = 0.5 * white(N, seed) + 0.5 * vnoise(N, 4, seed + 1)
    c = ramp(['#3c3d40', '#55565a', '#6e6f73', '#8c8d91'], np.round(t * 4) / 4)
    c[white(N, seed + 2) > rust] = rgb('#6a3a22')                          # rust flecks
    return rgba(c)

def bookshelf(seed=18):
    c = oak_planks(seed)[..., :3].copy(); r = np.random.default_rng(seed)
    cols = ['#6e1f1f', '#1f3e6e', '#2f5a2a', '#6e5a1f', '#4a2a5a', '#7a4a2a']
    for row, y0 in ((0, 1), (1, 9)):
        x = 1
        while x < 15:
            w = r.integers(1, 3); cc = rgb(cols[r.integers(0, len(cols))]) * r.uniform(0.75, 1.1)
            c[y0:y0 + 6, x:x + w] = cc; c[y0, x:x + w] *= 1.2; c[y0 + 5, x:x + w] *= 0.7; x += w
    c[7:9] = c[7:9] * 0.5
    return rgba(c)

def cat_fur(seed=19):
    """orange tabby (32 px per metre in film.py): rows of stripes with ragged edges, cream belly speckle"""
    t = 0.5 * vnoise(N, 4, seed) + 0.5 * white(N, seed + 1)
    c = ramp(['#c06a1c', '#d8822a', '#e89a3c', '#f2b05a'], np.round(t * 4) / 4)
    y, x = np.mgrid[0:N, 0:N]; r = np.random.default_rng(seed)
    wob = r.integers(-1, 2, N)
    stripe = ((y + wob[x]) % 5 < 2)
    c[stripe] = ramp(['#7a3a10', '#8e4816', '#a0561c'], white(N, seed + 3))[stripe]
    return rgba(c)

def cat_white(seed=20):
    t = white(N, seed); return rgba(ramp(['#d8cfc2', '#ece4d8', '#f6f0e6'], np.round(t * 3) / 3))

# ---------------------------------------------------------------- Nova's red high-top sneaker (hook / loop ECU), 16 x 16
def shoe_canvas(seed=41, cols=('#6e0b10', '#8a1016', '#a3141b', '#b81a20', '#cc2628', '#dc3a34')):
    """red cotton canvas: twill weave (diagonal ribs), warp threads, value noise + a few worn/lighter threads"""
    y, x = np.mgrid[0:N, 0:N]
    weave = ((x + y) % 3 == 0) * -0.16 + ((x + 2 * y) % 5 == 0) * 0.08 + (x % 2) * 0.04
    t = 0.55 + weave + 0.28 * (vnoise(N, 4, seed) - 0.5) + 0.16 * (white(N, seed + 1) - 0.5)
    t[white(N, seed + 2) > 0.93] += 0.2                                   # worn light threads
    return rgba(ramp(list(cols), np.round(np.clip(t, 0, 1) * 6) / 6))
def shoe_canvas_tongue(seed=42): return shoe_canvas(seed, ('#7a0c12', '#961218', '#ae171e', '#c21f24', '#d42e2c', '#e2443a'))
def shoe_rubber(seed=43):
    """off-white vulcanised rubber: faint vertical ribs, grey dirt speckle, a mud band at the bottom rows"""
    y, x = np.mgrid[0:N, 0:N]
    t = 0.62 + (x % 4 == 0) * -0.08 + 0.2 * (vnoise(N, 5, seed) - 0.5) + 0.12 * (white(N, seed + 1) - 0.5)
    t[white(N, seed + 2) > 0.94] -= 0.3                                   # dirt flecks
    c = ramp(['#8d887c', '#b6b0a2', '#d2ccbd', '#e4dfd2', '#f0ece2'], np.round(np.clip(t, 0, 1) * 5) / 5)
    return rgba(c)
def shoe_outsole(seed=44):
    """dark gum rubber outsole edge: horizontal tread grooves + wet mud"""
    y, x = np.mgrid[0:N, 0:N]
    t = 0.5 + (y % 3 == 0) * -0.22 + ((x // 2 + y) % 4 == 0) * 0.08 + 0.2 * (vnoise(N, 4, seed) - 0.5) + 0.1 * (white(N, seed + 1) - 0.5)
    return rgba(ramp(['#14110f', '#231d19', '#332a23', '#46392e', '#5a4a3b'], np.round(np.clip(t, 0, 1) * 5) / 5))
def shoe_lace(seed=45):
    """white flat cotton lace: cross-hatched braid"""
    y, x = np.mgrid[0:N, 0:N]
    t = 0.7 + (((x + y) % 2) * -0.12) + ((x - y) % 4 == 0) * -0.1 + 0.15 * (white(N, seed) - 0.5)
    return rgba(ramp(['#9c978c', '#c8c3b6', '#e6e2d8', '#f6f3ec'], np.round(np.clip(t, 0, 1) * 4) / 4))
def shoe_lining(seed=46):
    """cream collar lining / padded edge"""
    t = 0.55 + 0.3 * (vnoise(N, 3, seed) - 0.5) + 0.2 * (white(N, seed + 1) - 0.5)
    return rgba(ramp(['#a89f8a', '#c9c1ac', '#ddd6c2', '#ebe5d4'], np.round(np.clip(t, 0, 1) * 4) / 4))

def pants_cargo(seed=47):
    """Nova's black cargo pants up close: charcoal twill with diagonal ribs, a darker seam column, light stitch dots"""
    y, x = np.mgrid[0:N, 0:N]
    t = 0.5 + ((x + y) % 3 == 0) * -0.14 + ((x + y) % 3 == 1) * 0.06 + 0.3 * (vnoise(N, 4, seed) - 0.5) + 0.16 * (white(N, seed + 1) - 0.5)
    c = ramp(['#0a0a0c', '#131317', '#1c1c22', '#26262e', '#32323c', '#40404a'], np.round(np.clip(t, 0, 1) * 5) / 5)
    c[:, 7] *= 0.6                                                          # side seam
    c[::3, 8] = rgb('#5a5a62')                                                   # stitch dots beside it
    return rgba(c)

TILES = dict(grass_top=grass_top, grass_side=grass_side, dirt=dirt, path_top=path_top, oak_planks=oak_planks, dark_planks=dark_planks,
             log_side=log_side, log_top=log_top, stone_bricks=stone_bricks, brick=brick, cobblestone=cobblestone, glass=glass,
             leaves=leaves, wool_red=wool, cushion=cushion, door=door, iron=iron, bookshelf=bookshelf, cat_fur=cat_fur, cat_white=cat_white,
             shoe_canvas=shoe_canvas, shoe_canvas_tongue=shoe_canvas_tongue, shoe_rubber=shoe_rubber, shoe_outsole=shoe_outsole,
             shoe_lace=shoe_lace, shoe_lining=shoe_lining, pants_cargo=pants_cargo)
def tile(name):
    if name == 'mossy_cobble': return mossy(cobblestone(21), 22)
    if name == 'mossy_stone_bricks': return mossy(stone_bricks(23), 24)
    return TILES[name]()

# ---------------------------------------------------------------- 64x64 skin atlases (Minecraft-like layout, own paint)
# part boxes in pixels (w, h, d) and atlas origin (u, v); face rectangles follow the usual cross layout:
#   top (u+d, v, w, d)   bottom (u+d+w, v, w, d)
#   right (u, v+d, d, h) front (u+d, v+d, w, h) left (u+d+w, v+d, d, h) back (u+2d+w, v+d, w, h)
# 'right' = the character's right side. Characters face +Y in film.py, so right = +X.
PARTS = {'head': ((8, 8, 8), (0, 0)), 'body': ((8, 12, 4), (16, 16)), 'arm': ((4, 12, 4), (40, 16)), 'leg': ((4, 12, 4), (0, 16)),
         'arm_slim': ((3, 12, 4), (40, 32))}
def face_rects(part):
    (w, h, d), (u, v) = PARTS[part]
    return {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'right': (u, v + d, d, h), 'front': (u + d, v + d, w, h),
            'left': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}

class Atlas:
    def __init__(self, seed):
        self.c = np.zeros((64, 64, 3)); self.a = np.zeros((64, 64)); self.seed = seed
    def fill(self, part, faces, cols, cell=3, var=0.5, dither=0.35):
        R = face_rects(part)
        for fn in faces:
            u, v, w, h = R[fn]
            s = self.seed + hash((part, fn)) % 997
            t = 0.5 + var * (0.55 * (vnoise(16, cell, s)[:h, :w] - 0.5) + dither * (white(16, s + 1)[:h, :w] - 0.5))
            self.c[v:v + h, u:u + w] = ramp(cols, np.round(np.clip(t, 0, 1) * 5) / 5); self.a[v:v + h, u:u + w] = 1
    def px(self, part, face, x, y, col, k=1.0):
        u, v, w, h = face_rects(part)[face]
        xs = x if isinstance(x, range) else [x]; ys = y if isinstance(y, range) else [y]
        for yy in ys:
            for xx in xs:
                if 0 <= xx < w and 0 <= yy < h: self.c[v + yy, u + xx] = (rgb(col) if isinstance(col, str) else col) * k
    def shade_face(self, part, face, top=1.06, bottom=0.82):
        u, v, w, h = face_rects(part)[face]
        g = np.linspace(top, bottom, h)[:, None, None]; self.c[v:v + h, u:u + w] *= g
    def rgba(self): return rgba(self.c, self.a)

SIDES = ('right', 'front', 'left', 'back')
def nova_atlas():
    A = Atlas(31)
    SK = ['#8e5a38', '#a56b45', '#b57a52', '#c48a60']
    HR = ['#050b0b', '#0a1717', '#102424', '#163232', '#1f4444']
    A.fill('head', ('front', 'right', 'left', 'bottom'), SK, var=0.25)
    A.fill('head', ('top', 'back'), HR, cell=2, var=0.8)
    for fc in ('right', 'left'):
        A.fill('head', (fc,), SK, var=0.25)
        A.px('head', fc, range(0, 8), range(0, 3), np.array([0.05, 0.1, 0.1]))
        for x in range(8):
            for y in range(3, 7 if x > 3 else 5): A.px('head', fc, x, y, ramp(HR, np.array([0.3 + 0.1 * ((x + y) % 3)]))[0])
        A.px('head', fc, range(1, 3) if fc == 'right' else range(5, 7), 4, SK[1])     # ear
    # face (front, 8x8): fringe, side locks, thick brows, amber eyes, soft blush, small mouth
    for x in range(8): A.px('head', 'front', x, 0, ramp(HR, np.array([0.35 + 0.15 * (x % 3)]))[0])
    for x in range(8): A.px('head', 'front', x, 1, ramp(HR, np.array([0.5 if x in (0, 1, 2, 5, 6, 7) else 0.62]))[0])   # full fringe
    for y in range(2, 6): A.px('head', 'front', 0, y, HR[2]); A.px('head', 'front', 7, y, HR[2])
    A.px('head', 'front', range(1, 3), 2, '#1a0e08'); A.px('head', 'front', range(5, 7), 2, '#1a0e08')   # brows
    A.px('head', 'front', 1, 3, '#f0ece4'); A.px('head', 'front', 2, 3, '#c98a1c')                    # eyes
    A.px('head', 'front', 5, 3, '#c98a1c'); A.px('head', 'front', 6, 3, '#f0ece4')
    A.px('head', 'front', 2, 4, '#7a4a20'); A.px('head', 'front', 5, 4, '#7a4a20')                    # lower iris shade
    A.px('head', 'front', 3, 4, '#9a5f3c'); A.px('head', 'front', 4, 4, '#a0643f')                    # nose shade
    A.px('head', 'front', 1, 5, '#c07a5e'); A.px('head', 'front', 6, 5, '#c07a5e')                    # blush
    A.px('head', 'front', range(3, 5), 6, '#5e2a22')                                                  # mouth
    A.px('head', 'front', range(1, 7), 7, SK[0])
    # body: charcoal tank, open olive jacket edges with zip line, chest pocket, black belt + silver buckle
    A.fill('body', SIDES + ('top', 'bottom'), ['#2a2c30', '#33363a', '#3d4046', '#474a50'], var=0.4)
    OL = ['#3a4020', '#4a5228', '#5b6331', '#6b743b', '#7c8446']
    for fc in ('right', 'left', 'back'): A.fill('body', (fc,), OL, var=0.6)
    for y in range(12):
        for x in (0, 1, 6, 7): A.px('body', 'front', x, y, ramp(OL, np.array([0.45 + 0.1 * ((x * 3 + y) % 3)]))[0])
        A.px('body', 'front', 2, y, '#2a2e18'); A.px('body', 'front', 5, y, '#2a2e18')
    A.px('body', 'front', range(0, 2), 3, '#3a4020'); A.px('body', 'front', 1, 4, '#8a8f5a')                 # pocket flap + button
    A.px('body', 'front', range(3, 5), 0, '#b57a52')                                                          # neckline skin
    for fc in SIDES: A.px('body', fc, range(0, 8), 10, '#0e0e0f')
    A.px('body', 'front', range(3, 5), 10, '#b8bcc2')                                                         # buckle
    for fc in SIDES: A.px('body', fc, range(0, 8), 11, '#18181b')
    for fc in SIDES: A.shade_face('body', fc)
    # slim arms: rolled olive sleeve, cuff, skin forearm, fingerless black gloves
    A.fill('arm_slim', SIDES + ('top',), OL, var=0.6)
    A.fill('arm_slim', ('bottom',), SK, var=0.2)
    for fc in SIDES:
        A.px('arm_slim', fc, range(0, 4), 5, '#7c8446'); A.px('arm_slim', fc, range(0, 4), 6, '#6b743b')
        for y in range(7, 10): A.px('arm_slim', fc, range(0, 4), y, SK[2] if y % 2 else SK[1])
        A.px('arm_slim', fc, range(0, 4), 10, '#0d0d0d'); A.px('arm_slim', fc, range(0, 4), 11, '#151515')
        A.px('arm_slim', fc, 1, 11, SK[1]); A.shade_face('arm_slim', fc, 1.05, 0.85)
    # legs: black cargo pants with side pocket, red high-tops with white soles and laces
    A.fill('leg', SIDES + ('top',), ['#0e0e10', '#151518', '#1c1c20', '#25252a'], var=0.5)
    A.fill('leg', ('bottom',), ['#d8d8d2', '#eeeee8'], var=0.3)
    for fc in ('right', 'left'):
        A.px('leg', fc, range(0, 4), 4, '#2a2a30'); A.px('leg', fc, range(0, 4), range(5, 7), '#1f1f24')
    for fc in SIDES:
        A.px('leg', fc, range(0, 4), 8, '#8e0f14')
        for y in (9, 10): A.px('leg', fc, range(0, 4), y, '#b3141b' if y == 9 else '#c21a20')
        A.px('leg', fc, range(0, 4), 11, '#eeeee8')
    A.px('leg', 'front', 1, 9, '#f4f4f0'); A.px('leg', 'front', 2, 10, '#f4f4f0')
    return A.rgba()

def steve_atlas(nether=True):
    A = Atlas(41 if nether else 42)
    if nether:
        SK = ['#5e3020', '#74402a', '#8a4e34', '#9a5a3e']; HR = ['#080403', '#100806', '#180c08', '#22120c']
        SH = ['#080404', '#0e0606', '#140808', '#1c0b0a']; PN = ['#06070e', '#0a0c16', '#0e1020', '#14172a']; SHOE = '#0d0a0a'
    else:
        SK = ['#a8744e', '#bd8860', '#d29c72', '#dcaa80']; HR = ['#24170c', '#312014', '#3f2818', '#4d3220']
        SH = ['#05606e', '#06788c', '#0891b2', '#1aa2c0']; PN = ['#15285e', '#1a3170', '#1e3a8a', '#28489c']; SHOE = '#2a2a30'
    A.fill('head', ('front', 'right', 'left', 'bottom'), SK, var=0.25)
    A.fill('head', ('top', 'back'), HR, cell=2, var=0.7)
    for fc in ('right', 'left'):
        A.px('head', fc, range(0, 8), range(0, 2), HR[2]); A.px('head', fc, range(0, 3) if fc == 'left' else range(5, 8), 2, HR[1])
        A.px('head', fc, range(3, 5), range(3, 5), SK[1])
    for x in range(8): A.px('head', 'front', x, 0, HR[1 + (x % 2)]); A.px('head', 'front', x, 1, HR[2] if x in (0, 7) else SK[3])
    A.px('head', 'front', 0, 2, HR[1]); A.px('head', 'front', 7, 2, HR[1])
    if nether:
        A.px('head', 'front', range(1, 3), 3, '#1a0806'); A.px('head', 'front', range(5, 7), 3, '#1a0806')   # heavy angry brows
        A.px('head', 'front', range(1, 3), 4, '#200a06'); A.px('head', 'front', range(5, 7), 4, '#200a06')   # eye sockets (glow boxes sit on top)
        A.px('head', 'front', 0, 5, '#4a2014'); A.px('head', 'front', 7, 5, '#4a2014')                      # cracks
        A.px('head', 'front', 2, 6, '#3a120a'); A.px('head', 'front', 6, 2, '#3a120a')
    else:
        A.px('head', 'front', 1, 4, '#f2f2f4'); A.px('head', 'front', 2, 4, '#3a2a8c')
        A.px('head', 'front', 5, 4, '#3a2a8c'); A.px('head', 'front', 6, 4, '#f2f2f4')
    A.px('head', 'front', range(3, 5), 5, SK[0])                                                          # nose
    A.px('head', 'front', range(2, 6), 6, HR[3] if not nether else '#2a0e08')                             # mouth / beard
    A.px('head', 'front', range(3, 5), 7, HR[2])
    A.fill('body', SIDES + ('top', 'bottom'), SH, var=0.45)
    A.px('body', 'front', range(2, 6), 0, SK[2]); A.px('body', 'front', range(3, 5), 1, SK[2])
    if nether:   # faint ember cracks on the dark shirt
        for (x, y) in ((1, 3), (2, 4), (2, 5), (6, 6), (5, 7), (5, 8), (3, 9)): A.px('body', 'front', x, y, '#5a140a')
    for fc in SIDES: A.px('body', fc, range(0, 8), 11, PN[1]); A.shade_face('body', fc)
    A.fill('arm', SIDES + ('top',), SH, var=0.45); A.fill('arm', ('bottom',), SK, var=0.2)
    for fc in SIDES:
        for y in range(4, 12): A.px('arm', fc, range(0, 4), y, SK[1 + (y % 2)] if not nether else SK[1 + (y % 3 == 0)])
        A.px('arm', fc, range(0, 4), 4, SH[0]); A.shade_face('arm', fc, 1.05, 0.85)
    A.fill('leg', SIDES + ('top',), PN, var=0.45); A.fill('leg', ('bottom',), [SHOE, SHOE], var=0.1)
    for fc in SIDES: A.px('leg', fc, range(0, 4), range(10, 12), SHOE); A.shade_face('leg', fc, 1.04, 0.85)
    return A.rgba()

ATLASES = {'nova': nova_atlas, 'nether_steve': lambda: steve_atlas(True), 'steve': lambda: steve_atlas(False)}

# ---------------------------------------------------------------- EP1/EP2 rebuild: extra tiles (16 x 16)
def crate(seed=50):
    c = oak_planks(seed, ('#5e4226', '#7a5733', '#8f6a3e', '#a27b48'))[..., :3].copy(); y, x = np.mgrid[0:N, 0:N]
    frame = (x < 2) | (x > 13) | (y < 2) | (y > 13)
    c[frame] = ramp(['#4a3119', '#5e4024', '#70502e'], white(N, seed + 1))[frame]
    diag = (abs(x - y) <= 1) & ~frame
    c[diag] = ramp(['#4a3119', '#5e4024', '#70502e'], white(N, seed + 2))[diag]
    c[(x == 2) | (y == 2)] *= 0.75; c[(x == 13) | (y == 13)] *= 1.1
    for (yy, xx) in ((1, 1), (1, 14), (14, 1), (14, 14)): c[yy, xx] = rgb('#8e9090')      # nail heads
    return rgba(c)

def wax(seed=51):
    t = 0.6 + 0.25 * (vnoise(N, 4, seed) - 0.5) + 0.12 * (white(N, seed + 1) - 0.5)
    y, x = np.mgrid[0:N, 0:N]; t = t + (y > 11) * -0.06 + ((x * 5 + y) % 11 == 0) * 0.06     # soft drips, melt streaks
    return rgba(ramp(['#b9a882', '#d6c8a6', '#e8dcc0', '#f3ead4'], np.round(np.clip(t, 0, 1) * 4) / 4))

def leather(seed=52, cols=('#3e0f0f', '#521414', '#6a1d1d', '#7e2624')):
    t = 0.5 + 0.35 * (vnoise(N, 3, seed) - 0.5) + 0.25 * (white(N, seed + 1) - 0.5)
    c = ramp(list(cols), np.round(np.clip(t, 0, 1) * 4) / 4); y, x = np.mgrid[0:N, 0:N]
    c[(x == 1) | (x == 14) | (y == 1) | (y == 14)] = rgb('#b08a3a') * 0.8          # gilt border line
    return rgba(c)

def paper(seed=53):
    t = 0.65 + 0.15 * (vnoise(N, 5, seed) - 0.5) + 0.1 * (white(N, seed + 1) - 0.5)
    c = ramp(['#b8ab8a', '#d2c6a6', '#e2d8bc', '#eee6d0'], np.round(np.clip(t, 0, 1) * 4) / 4)
    r = np.random.default_rng(seed)
    for yy in range(2, 15, 2):                                                      # lines of 'text'
        x = 1
        while x < 15:
            w = r.integers(1, 4)
            if r.random() < 0.82: c[yy, x:min(15, x + w)] = ramp(['#4a3e30', '#5e5140'], white(1, seed + yy + x, min(15, x + w) - x)[0])
            x += w + 1
    return rgba(c)

def jar_glass(seed=54, tint='#4a7a3a'):
    base = rgb(tint); t = 0.5 + 0.3 * (vnoise(N, 4, seed) - 0.5) + 0.15 * (white(N, seed + 1) - 0.5)
    c = np.clip(base[None, None, :] * (0.7 + 0.6 * t[..., None]), 0, 1); y, x = np.mgrid[0:N, 0:N]
    c[(x == 3) & (y > 2) & (y < 12)] = np.clip(base * 1.9 + 0.2, 0, 1)                   # glass highlight streak
    c[y < 3] = ramp(['#5a3e22', '#7a5530'], white(N, seed + 2))[y < 3]                   # cork / lid
    return rgba(c)

def twig(seed=55):
    t = 0.5 + 0.4 * (white(N, seed) - 0.5) + 0.2 * (vnoise(N, 2, seed + 1) - 0.5)
    return rgba(ramp(['#2a180a', '#3c2410', '#4a2e14', '#5e3c1c'], np.round(np.clip(t, 0, 1) * 4) / 4))

def cornflower(seed=56):
    y, x = np.mgrid[0:N, 0:N] + 0.5; d = np.hypot(x - 8, y - 8); a = np.arctan2(y - 8, x - 8)
    petal = 0.5 + 0.5 * np.cos(a * 7)
    t = np.clip(0.35 + 0.5 * petal - 0.03 * d + 0.15 * (white(N, seed) - 0.5), 0, 1)
    c = ramp(['#1a3a8e', '#2a52bc', '#3b6fe0', '#6a94f0'], np.round(t * 4) / 4)
    c[d < 2.5] = ramp(['#1a1a4a', '#2a2a6e'], white(N, seed + 1))[d < 2.5]             # dark centre
    return rgba(c)

def berry(seed=57):
    y, x = np.mgrid[0:N, 0:N] + 0.5; d = np.hypot(x - 7, y - 7)
    t = np.clip(0.9 - d / 11 + 0.1 * (white(N, seed) - 0.5), 0, 1)
    c = ramp(['#5a0508', '#8a0a10', '#c0121c', '#e0343a'], np.round(t * 4) / 4)
    c[(abs(x - 5.5) < 1) & (abs(y - 5.5) < 1)] = rgb('#f4a0a0')                           # glint
    return rgba(c)

def hair(seed=58, cols=('#4a1d0a', '#6e2c10', '#8a3a16', '#9a4318', '#b05424', '#c0602a'), streak=True):
    y, x = np.mgrid[0:N, 0:N]
    t = 0.5 + 0.55 * (vnoise(N, 2, seed) - 0.5) + 0.4 * (white(N, seed + 1) - 0.5)
    if streak: t = t + 0.12 * np.sin(x * 1.7 + 0.4 * y)                                  # strand direction
    return rgba(ramp(list(cols), np.round(np.clip(t, 0, 1) * 5) / 5))
def hair_auburn(seed=58): return hair(seed)
def hair_auburn_lt(seed=59): return hair(seed, ('#7a3010', '#9a4318', '#b05424', '#c0602a', '#d07438', '#de8a4a'))
def hair_tealblack(seed=77): return hair(seed, ('#050b0b', '#0a1717', '#102424', '#163232', '#1f4444'), streak=False)
def hair_black(seed=60): return hair(seed, ('#050506', '#0b0b0f', '#121217', '#1a1a20'), streak=False)

def rug(seed=61):
    y, x = np.mgrid[0:N, 0:N]; a = rgb('#6e1f1f'); b = rgb('#3a2a1e'); cr = rgb('#c8b48a')
    s = ((x // 4) % 2) + ((y // 4) % 2)
    c = np.where((s == 0)[..., None], a, np.where((s == 2)[..., None], b, (a + b) / 2))
    c = c * (0.88 + 0.2 * white(N, seed))[..., None]
    c[(x % 8 == 2) | (y % 8 == 2)] = cr * 0.85                                           # thin cream weft lines
    return rgba(c)

def blanket(seed=62):
    y, x = np.mgrid[0:N, 0:N]; a = rgb('#2a4a7a'); b = rgb('#d8d0b8')
    s = ((x // 3) % 2) + ((y // 3) % 2)
    c = np.where((s == 0)[..., None], a, np.where((s == 2)[..., None], b, (a + b) / 2))
    return rgba(c * (0.88 + 0.2 * white(N, seed))[..., None])

def fish(seed=63):
    y, x = np.mgrid[0:N, 0:N]
    t = 0.55 + 0.2 * ((x + y) % 3 == 0) - 0.15 * ((x - y) % 4 == 0) + 0.15 * (white(N, seed) - 0.5)
    c = ramp(['#2e5a78', '#4a82a6', '#6aa7c9', '#9ccbe0'], np.round(np.clip(t, 0, 1) * 4) / 4)
    c[y > 11] = ramp(['#c8d8d8', '#e0ece8'], white(N, seed + 1))[y > 11]                 # pale belly
    return rgba(c)

def fin(seed=64):
    t = 0.5 + 0.35 * (white(N, seed) - 0.5) + 0.2 * np.sin(np.mgrid[0:N, 0:N][1] * 1.3)
    return rgba(ramp(['#a8581e', '#c8702a', '#d98c3e', '#eaa85a'], np.round(np.clip(t, 0, 1) * 4) / 4))

def dark_metal(seed=65):
    t = 0.5 * white(N, seed) + 0.5 * vnoise(N, 4, seed + 1); y, x = np.mgrid[0:N, 0:N]
    c = ramp(['#121214', '#1c1c20', '#26262b', '#333338'], np.round(t * 4) / 4)
    c[(y % 4 == 0)] *= 1.35                                                               # knurled grip rings
    return rgba(c)

def glow_window(seed=66):
    """warm lit window pane (emissive): 4 panes, a cross frame, uneven warm light"""
    y, x = np.mgrid[0:N, 0:N]; t = 0.55 + 0.35 * (vnoise(N, 5, seed) - 0.5) + 0.1 * (white(N, seed + 1) - 0.5)
    c = ramp(['#d0782a', '#f09a3e', '#ffbe64', '#ffd68a'], np.round(np.clip(t, 0, 1) * 4) / 4)
    c[(x == 0) | (x == 15) | (y == 0) | (y == 15) | (x == 7) | (x == 8) | (y == 7)] = rgb('#3a2616')
    return rgba(c)

def lantern(seed=67):
    y, x = np.mgrid[0:N, 0:N]; t = 0.6 + 0.3 * (vnoise(N, 4, seed) - 0.5)
    c = ramp(['#e08a30', '#ffb050', '#ffd080', '#fff0c0'], np.round(np.clip(t, 0, 1) * 4) / 4)
    c[(x < 2) | (x > 13) | (y < 2) | (y > 13)] = rgb('#2a2a2e')                        # iron cage frame
    c[(x == 7) | (x == 8)] *= 0.55
    return rgba(c)

def skin_tile(seed=68, cols=('#c98e6c', '#dba27e', '#e8b896', '#f0c8a8')):
    t = 0.5 + 0.25 * (vnoise(N, 3, seed) - 0.5) + 0.15 * (white(N, seed + 1) - 0.5)
    return rgba(ramp(list(cols), np.round(np.clip(t, 0, 1) * 4) / 4))

def dirt_chunk(seed=69): return dirt(seed)

TILES.update(crate=crate, wax=wax, leather=leather, paper=paper, jar_green=lambda: jar_glass(54, '#4a7a3a'),
             jar_amber=lambda: jar_glass(70, '#8a5a2a'), jar_blue=lambda: jar_glass(71, '#3a5a8a'), jar_red=lambda: jar_glass(72, '#7a2a2a'),
             twig=twig, cornflower=cornflower, berry=berry, hair_auburn=hair_auburn, hair_auburn_lt=hair_auburn_lt,
             hair_tealblack=hair_tealblack, hair_black=hair_black, rug=rug, blanket=blanket, fish=fish, fin=fin, dark_metal=dark_metal,
             glow_window=glow_window, lantern=lantern, skin_lily=skin_tile, dirt_chunk=dirt_chunk,
             skin_nova=lambda: skin_tile(73, ('#8e5a38', '#a56b45', '#b57a52', '#c48a60')))

def cat_eye(seed=74):
    """glowing green cat iris: radial ramp, darker rim, one bright glint pixel (emissive in film.py)"""
    y, x = np.mgrid[0:N, 0:N] + 0.5; d = np.hypot(x - 8, y - 8) / 8
    t = np.clip(0.95 - 0.7 * d + 0.12 * (white(N, seed) - 0.5) + 0.06 * np.sin(np.arctan2(y - 8, x - 8) * 9), 0, 1)
    c = ramp(['#0e3a12', '#1f6e22', '#3fae36', '#7ee05a', '#c4f58a'], np.round(t * 5) / 5)
    c[(abs(x - 5) < 1.5) & (abs(y - 5) < 1.5)] = rgb('#f4ffe8')
    return rgba(c)
def cat_nose(seed=75):
    t = 0.55 + 0.3 * (vnoise(N, 4, seed) - 0.5) + 0.15 * (white(N, seed + 1) - 0.5)
    c = ramp(['#a8506a', '#c86a84', '#e88aa0', '#f4a8b8'], np.round(np.clip(t, 0, 1) * 4) / 4)
    y, x = np.mgrid[0:N, 0:N]; c[(y > 9) & ((x < 5) | (x > 10))] = rgb('#5a2030')     # nostrils
    return rgba(c)
TILES.update(cat_eye=cat_eye, cat_nose=cat_nose)

# ---------------------------------------------------------------- LILY (EP2 victim): auburn side braid over the RIGHT shoulder (3D, film.py),
# teal hoodie with cream plaid sleeves, ripped grey jeans, brown boots, freckles, green eyes. Face layout matches ep2 overlays
# (brows row 3, eyes row 4, freckles row 5, mouth row 6).
def lily_atlas():
    A = Atlas(51)
    SK = ['#c98e6c', '#dba27e', '#e8b896', '#f0c8a8']
    HR = ['#4a1d0a', '#6e2c10', '#8a3a16', '#9a4318', '#b05424', '#c0602a']
    A.fill('head', ('front', 'right', 'left', 'bottom'), SK, var=0.22)
    A.fill('head', ('top', 'back'), HR, cell=2, var=0.8)
    for fc in ('right', 'left'):
        for x in range(8):
            for y in range(0, 6 if x > 2 else 3): A.px('head', fc, x, y, ramp(HR, np.array([0.3 + 0.12 * ((x + 2 * y) % 4)]))[0])
        A.px('head', fc, range(1, 3) if fc == 'right' else range(5, 7), 4, SK[1])                 # ear
    for y in range(6, 8):                                                                         # hair falls behind the ears
        for x in range(4, 8): A.px('head', 'left', x, y, ramp(HR, np.array([0.35 + 0.1 * ((x + y) % 3)]))[0])
        for x in range(0, 4): A.px('head', 'right', x, y, ramp(HR, np.array([0.35 + 0.1 * ((x + y) % 3)]))[0])
    for x in range(8): A.px('head', 'front', x, 0, ramp(HR, np.array([0.3 + 0.15 * (x % 3)]))[0])
    for x in range(5): A.px('head', 'front', x, 1, ramp(HR, np.array([0.45 + 0.12 * ((x + 1) % 3)]))[0])   # side-swept fringe
    A.px('head', 'front', 5, 1, HR[2]); A.px('head', 'front', 0, 2, HR[3]); A.px('head', 'front', 0, 3, HR[2]); A.px('head', 'front', 7, 2, HR[2])
    A.px('head', 'front', range(1, 3), 3, '#5a240d'); A.px('head', 'front', range(5, 7), 3, '#5a240d')     # brows
    A.px('head', 'front', 1, 4, '#f2efe8'); A.px('head', 'front', 2, 4, '#2f8f4e')                          # green eyes
    A.px('head', 'front', 5, 4, '#2f8f4e'); A.px('head', 'front', 6, 4, '#f2efe8')
    for x in (0, 1, 6, 7): A.px('head', 'front', x, 5, '#b07a55')                                           # freckles
    A.px('head', 'front', 2, 5, '#c98a68'); A.px('head', 'front', 5, 5, '#d69a78')
    A.px('head', 'front', range(3, 5), 5, SK[1])                                                             # nose
    A.px('head', 'front', range(3, 5), 6, '#9c4a44')                                                         # mouth
    A.px('head', 'front', range(1, 7), 7, SK[1])
    HD = ['#0b5c59', '#0e716d', '#118a85', '#1a9c96', '#28aea6']
    A.fill('body', SIDES + ('top', 'bottom'), HD, var=0.45)
    A.px('body', 'front', range(2, 6), 0, '#0b5c59'); A.px('body', 'front', range(3, 5), 0, SK[2])           # neckline
    for y in range(1, 4): A.px('body', 'front', 3, y, '#efe3c4'); A.px('body', 'front', 4, y, '#efe3c4')     # drawstrings
    A.px('body', 'front', 3, 4, '#c8b894'); A.px('body', 'front', 4, 4, '#c8b894')
    for y in range(6, 10):
        for x in range(1, 7): A.px('body', 'front', x, y, ramp(HD, np.array([0.2 + 0.1 * ((x + y) % 2)]))[0])  # kangaroo pocket
    A.px('body', 'front', range(1, 7), 6, '#1a9c96')
    for fc in SIDES: A.px('body', fc, range(0, 8), 11, '#0a4e4b'); A.shade_face('body', fc)
    for x in range(8): A.px('body', 'back', x, 0, '#0a4e4b'); A.px('body', 'back', x, 1, '#0b5c59')        # hood fold
    # slim arms: cream/teal plaid sleeves, teal cuff, skin hands
    u0, v0, w0, h0 = 0, 0, 0, 0
    for fc in SIDES + ('top',):
        u, v, w, h = face_rects('arm_slim')[fc]
        for yy in range(h):
            for xx in range(w):
                s_ = ((xx + (1 if fc in ('front', 'back') else 0)) // 1 % 2) + ((yy // 2) % 2)
                col = rgb('#118a85') if s_ == 0 else (rgb('#efe3c4') if s_ == 2 else (rgb('#118a85') + rgb('#efe3c4')) / 2)
                A.c[v + yy, u + xx] = col * (0.9 + 0.15 * ((xx * 7 + yy * 3) % 5) / 5); A.a[v + yy, u + xx] = 1
    A.fill('arm_slim', ('bottom',), SK, var=0.2)
    for fc in SIDES:
        A.px('arm_slim', fc, range(0, 4), 7, '#0b5c59')
        for y in range(8, 12): A.px('arm_slim', fc, range(0, 4), y, SK[2] if y % 2 else SK[1])
        A.shade_face('arm_slim', fc, 1.05, 0.86)
    # legs: ripped grey jeans + brown lace-up boots
    JG = ['#5e6670', '#6e7680', '#808892', '#9aa3ad', '#adb5be']
    A.fill('leg', SIDES + ('top',), JG, var=0.55)
    A.fill('leg', ('bottom',), ['#1e120a', '#2a180c'], var=0.2)
    for fc in ('right', 'left'): A.px('leg', fc, 1, range(0, 9), '#5e6670')                                  # outer seam
    A.px('leg', 'front', range(1, 3), 5, SK[2]); A.px('leg', 'front', 1, 4, '#e8e8e8'); A.px('leg', 'front', 2, 6, '#e8e8e8')   # knee rip
    A.px('leg', 'front', 2, 7, SK[1]); A.px('leg', 'front', 3, 2, '#c4ccd4')                                  # thigh fray
    BT = ['#3a2210', '#4a2c15', '#5a3519', '#6e4422']
    for fc in SIDES:
        for y in range(9, 12):
            for x in range(4): A.px('leg', fc, x, y, ramp(BT, np.array([0.3 + 0.2 * ((x + y) % 3)]))[0])
        A.px('leg', fc, range(0, 4), 9, '#6e4422'); A.px('leg', fc, range(0, 4), 11, '#1e120a')
        A.shade_face('leg', fc, 1.04, 0.86)
    A.px('leg', 'front', 1, 9, '#c8b894'); A.px('leg', 'front', 2, 10, '#c8b894')                            # laces
    return A.rgba()

# ---------------------------------------------------------------- RAIDER (EP1 villain, original design): black hood, dark visor band
# (emissive eye boxes sit on it in film.py), stubbled jaw, slate jacket with a leather bandolier, dark cargo pants, boots.
def raider_atlas():
    A = Atlas(61)
    SK = ['#9a704e', '#b0845e', '#c69a74', '#d2a882']
    HD = ['#07070a', '#0b0b0f', '#121217', '#1a1a21']
    A.fill('head', ('front', 'right', 'left', 'bottom'), SK, var=0.25)
    A.fill('head', ('top', 'back'), HD, cell=2, var=0.7)
    for fc in ('right', 'left'):
        A.fill('head', (fc,), HD, cell=2, var=0.7)
        A.px('head', fc, range(5, 8) if fc == 'right' else range(0, 3), range(3, 8), SK[1])
    for x in range(8):
        A.px('head', 'front', x, 0, HD[1 + x % 2]); A.px('head', 'front', x, 1, HD[2])
    A.px('head', 'front', 0, 2, HD[2]); A.px('head', 'front', 7, 2, HD[2])
    for x in range(8): A.px('head', 'front', x, 3, '#1c1d22'); A.px('head', 'front', x, 4, '#16171b')      # visor band
    A.px('head', 'front', 0, 3, '#2a2b32'); A.px('head', 'front', 7, 4, '#2a2b32')
    A.px('head', 'front', range(3, 5), 5, SK[0])                                                             # nose
    for (x, y) in ((1, 6), (6, 6), (1, 7), (2, 7), (5, 7), (6, 7), (3, 7), (4, 7)): A.px('head', 'front', x, y, '#6e5038')   # stubble
    A.px('head', 'front', 6, 5, '#8a3a2a')                                                                   # scar
    JK = ['#1a1e28', '#20252f', '#262b38', '#303645', '#3a4152']
    A.fill('body', SIDES + ('top', 'bottom'), JK, var=0.5)
    for y in range(12):                                                                                      # bandolier (diagonal)
        x = int(round(1 + y * 0.5))
        for dx in (0, 1): A.px('body', 'front', x + dx, y, '#4a2e18' if (y % 3) else '#8a8c90')
    A.px('body', 'front', range(0, 8), 10, '#0e0f12'); A.px('body', 'front', range(3, 5), 10, '#8a8c90')
    A.px('body', 'front', range(5, 7), range(8, 10), '#3a2a1a')                                              # pouch
    for fc in ('right', 'left', 'back'): A.px('body', fc, range(0, 8), 10, '#0e0f12')
    for fc in SIDES: A.shade_face('body', fc)
    A.fill('arm', SIDES + ('top',), JK, var=0.5); A.fill('arm', ('bottom',), ['#0e0e10', '#141416'], var=0.2)
    for fc in SIDES:
        A.px('arm', fc, range(0, 4), 7, '#151920')
        for y in (8, 9): A.px('arm', fc, range(0, 4), y, SK[1 + (y % 2)])
        for y in (10, 11): A.px('arm', fc, range(0, 4), y, '#121214' if y == 10 else '#0c0c0e')              # gloves
        A.shade_face('arm', fc, 1.05, 0.85)
    PN = ['#0a0b10', '#101218', '#171a22', '#1e222c']
    A.fill('leg', SIDES + ('top',), PN, var=0.5); A.fill('leg', ('bottom',), ['#0a0a0b', '#111113'], var=0.2)
    for fc in ('front',): A.px('leg', fc, range(0, 4), range(5, 7), '#2a2d36')                             # knee pads
    for fc in ('right', 'left'): A.px('leg', fc, range(0, 4), range(3, 5), '#1e222c')                       # cargo pocket
    for fc in SIDES:
        A.px('leg', fc, range(0, 4), range(9, 12), '#15120f'); A.px('leg', fc, range(0, 4), 11, '#080706')
        A.shade_face('leg', fc, 1.04, 0.85)
    return A.rgba()

ATLASES.update(lily=lily_atlas, raider=raider_atlas)

def skin_mask(arr, cols, tol=0.035):
    """1 where an atlas pixel lies on the skin colour ramp (used to flush only the skin red)"""
    samp = ramp(list(cols), np.linspace(0, 1, 201))
    c = arr[..., :3]; d = np.min(np.linalg.norm(c[:, :, None, :] - samp[None, None], axis=-1), axis=-1)
    m = (d < tol) & (arr[..., 3] > 0.5)
    return rgba(np.repeat(m[..., None].astype(float), 3, -1))

# ---------------------------------------------------------------- contact sheet (sandbox check)
if __name__ == '__main__':
    import sys, os
    from PIL import Image
    out = sys.argv[1] if len(sys.argv) > 1 else 'tex_out'; os.makedirs(out, exist_ok=True)
    names = list(TILES) + ['mossy_cobble', 'mossy_stone_bricks']
    ims = []
    for n in names:
        a = tile(n); bg = np.ones((16, 16, 3)) * 0.2
        rgb_ = a[..., :3] * a[..., 3:] + bg * (1 - a[..., 3:])
        im = Image.fromarray((rgb_ * 255).astype(np.uint8)).resize((128, 128), Image.NEAREST); im.save(os.path.join(out, n + '.png')); ims.append(im)
    for n, f in ATLASES.items():
        a = f(); bg = np.ones((64, 64, 3)) * 0.3; rgb_ = a[..., :3] * a[..., 3:] + bg * (1 - a[..., 3:])
        im = Image.fromarray((rgb_ * 255).astype(np.uint8)).resize((256, 256), Image.NEAREST); im.save(os.path.join(out, 'skin_' + n + '.png'))
    cols = 6; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 132, rows * 132), (10, 10, 10))
    for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 132 + 2, (i // cols) * 132 + 2))
    sheet.save(os.path.join(out, 'tiles_sheet.png'))
    sk = Image.new('RGB', (len(ATLASES) * 260, 260), (10, 10, 10))
    for i, n in enumerate(ATLASES): sk.paste(Image.open(os.path.join(out, 'skin_' + n + '.png')), (i * 260 + 2, 2))
    sk.save(os.path.join(out, 'skins_sheet.png'))
    print('wrote', out)
