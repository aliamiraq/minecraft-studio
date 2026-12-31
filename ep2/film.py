# EPISODE 2 - "THE CAT CAME BACK" - 22 s vertical (9:16) Minecraft-style horror short, 100% code (Blender bpy).
# Usage: blender -b -P ep2/film.py -- --mode preview|draft|full|native --shard 0 --shards 6 --out out [--frames 1,2] [--half all|0|1]
# Reuses the EP2 look-dev library (ep2/lookdev.py: pixel textures, materials, humanoid rig, LILY / NOVA / ROTWALKER
# extras, blocky blood decals, the GRINNER build) and the cat from EP1 (short2/film.py), re-built here so the
# film can animate them. Creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0.
import bpy, math, random, sys, os, argparse, time
from mathutils import Vector, Quaternion, Euler, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--mode', default='preview'); ap.add_argument('--shard', type=int, default=0)
ap.add_argument('--shards', type=int, default=1); ap.add_argument('--out', default='out')
ap.add_argument('--frames', default=''); ap.add_argument('--half', default='all')
ap.add_argument('--exposure', type=float, default=0.0)
opts = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
RND = random.Random(7)
P = 1 / 16.0
FPS = 30
DURATION = 22.0
NF = int(DURATION * FPS)          # 660
DROP = 8.0
MORNING = 13.5
PARK = (0.0, 0.0, -80.0)

def F(t): return int(round(t * FPS)) + 1
def T(f): return (f - 1) / FPS
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def mix(a, b, u):
    if isinstance(a, (tuple, list)): return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u

class Tr:
    """keys (t, value[, ease]); ease of the segment starting at that key: s smooth, l linear, o ease-out, i ease-in, c hold"""
    def __init__(self, keys): self.k = sorted(keys, key=lambda k: k[0])
    def __call__(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1]
        for i in range(len(k) - 1):
            a, b = k[i], k[i + 1]
            if t < b[0]:
                e = a[2] if len(a) > 2 else 's'
                if e == 'c' or b[0] == a[0]: return a[1]
                u = (t - a[0]) / (b[0] - a[0])
                u = {'s': smooth(u), 'l': u, 'o': 1 - (1 - u) ** 3, 'i': u ** 3}[e]
                return mix(a[1], b[1], u)
        return k[-1][1]

def noise1(t, seed, freqs=(1.3, 2.9, 6.1)):
    r = random.Random(seed); s = 0.0
    for i, fq in enumerate(freqs): s += math.sin(t * fq * 2 * math.pi + r.random() * 6.28) / (i + 1)
    return s / 1.8

ALLF = list(range(1, NF + 1))
def bake(idb, path, idx, fn, interp='LINEAR', frames=None):
    """write one key per frame from fn(t)"""
    frames = frames or ALLF
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None: ad.action = bpy.data.actions.new(idb.name + '_act')
    fc = ad.action.fcurves.find(path, index=max(0, idx))
    if fc is None: fc = ad.action.fcurves.new(path, index=max(0, idx))
    n0 = len(fc.keyframe_points)
    fc.keyframe_points.add(len(frames))
    co = []
    for f in frames: co += [float(f), float(fn(T(f)))]
    kps = fc.keyframe_points
    for j, f in enumerate(frames):
        kp = kps[n0 + j]; kp.co = (co[2 * j], co[2 * j + 1]); kp.interpolation = interp
    fc.update()

def bake_vec(ob, path, fn, n=3, interp='LINEAR', frames=None, deg=False):
    cache = {}
    def comp(i):
        def g(t):
            if t not in cache: cache[t] = fn(t)
            v = cache[t][i]
            return math.radians(v) if deg else v
        return g
    for i in range(n): bake(ob, path, i, comp(i), interp, frames)

def hide_when(ob, visible_fn):
    bake(ob, 'hide_render', 0, lambda t: 0.0 if visible_fn(t) else 1.0, 'CONSTANT')
    bake(ob, 'hide_viewport', 0, lambda t: 0.0 if visible_fn(t) else 1.0, 'CONSTANT')

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

# ------------------------------------------------------------ procedural 16px textures (from ep2/lookdev.py)
def make_img(name, n, fn):
    img = bpy.data.images.new(name, n, n, alpha=True); px = []
    for y in range(n):
        for x in range(n):
            c = fn(x, y); px += [c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0]
    img.pixels = px; return img
def shade(c, k): return tuple(min(1.0, v * k) for v in c)
def tex_noise(base, var=0.18, seed=1, dark=None, dark_p=0.0, light_p=0.0):
    rr = random.Random(seed)
    def f(x, y):
        k = 1 + rr.uniform(-var, var)
        if dark and rr.random() < dark_p: return shade(dark, rr.uniform(0.85, 1.1))
        if rr.random() < light_p: k *= 1.35
        return shade(base, k)
    return f
def tex_planks(base_hex='#9c7446', seed=5):
    rr = random.Random(seed); base = srgb(base_hex); off = [rr.randint(0, 15) for _ in range(4)]
    def f(x, y):
        board = y // 4
        if y % 4 == 3: return shade(base, 0.45)
        if (x + off[board]) % 16 == 0: return shade(base, 0.55)
        return shade(base, rr.uniform(0.82, 1.08) * (0.92 if (x + y * 3) % 7 == 0 else 1))
    return f
def tex_logside(seed=9):
    rr = random.Random(seed); base = srgb('#7a5a3c')
    def f(x, y):
        k = rr.uniform(0.8, 1.08)
        if x % 4 == 0: k *= 0.62
        return shade(base, k)
    return f
def tex_grass(seed=8):
    rr = random.Random(seed); g = srgb('#4f8a2b')
    return lambda x, y: shade(g, rr.choice([0.7, 0.82, 0.95, 1.05, 1.2]))
def tex_plaid(a, b, seed=2):
    rr = random.Random(seed)
    def f(x, y):
        s = ((x // 3) % 2) + ((y // 3) % 2)
        c = a if s == 0 else (b if s == 2 else tuple((p + q) / 2 for p, q in zip(a, b)))
        return shade(c, rr.uniform(0.92, 1.05))
    return f
def tex_jeans(base, seed=4):
    rr = random.Random(seed)
    def f(x, y):
        k = rr.uniform(0.85, 1.1)
        if rr.random() < 0.12: k = 1.3
        if x in (0, 15): k *= 0.7
        return shade(base, k)
    return f
def tex_splat(n=48, seed=1, smear=False):
    rr = random.Random(seed); blobs = [(n / 2, n / 2, n * 0.22)]
    for _ in range(14):
        a = rr.uniform(0, 6.28); d = rr.uniform(n * 0.18, n * 0.46)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(1.0, 3.2)))
    for _ in range(5):
        a = rr.uniform(0, 6.28); d = rr.uniform(0, n * 0.2)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(4, 7)))
    if smear:   # long drag streak (stylised, blocky)
        for i in range(10): blobs.append((n * 0.1 + i * n * 0.08, n / 2 + rr.uniform(-2, 2), rr.uniform(3, 5)))
    red, dk = srgb('#8a0b0b'), srgb('#420404')
    def f(x, y):
        for (bx, by, r) in blobs:
            if (x + .5 - bx) ** 2 + (y + .5 - by) ** 2 < r * r:
                c = dk if (x * 7 + y * 3) % 5 == 0 else red
                return (*shade(c, rr.uniform(0.9, 1.1)), 1.0)
        return (0, 0, 0, 0.0)
    return f

MATS = {}
def mat_tex(name, fn, rough=0.8, bump=0.25, metallic=0.0, emit=None, es=0.0, scale=1.0):
    if name in MATS: return MATS[name]
    img = make_img('img_' + name, 16, fn)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'
    it.projection = 'BOX'; it.projection_blend = 0.0; it.extension = 'REPEAT'
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], it.inputs['Vector'])
    L.new(it.outputs['Color'], b.inputs['Base Color'])
    if bump > 0:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
        L.new(it.outputs['Color'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metallic
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    MATS[name] = m; return m

def flat(name, col, rough=0.7, emit=0.0, metallic=0.0, alpha=1.0, spec=0.5):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic; b.inputs['Alpha'].default_value = alpha
    try: b.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

def bake_emission(mat, fn):
    b = mat.node_tree.nodes['Principled BSDF']
    try: idx = [i.name for i in b.inputs].index('Emission Strength')
    except ValueError: idx = 27
    bake(mat.node_tree, 'nodes["Principled BSDF"].inputs[%d].default_value' % idx, 0, fn)

# ------------------------------------------------------------ mesh helpers
class MB:
    def __init__(self): self.v, self.f, self.mi, self.mats = [], [], [], []
    def box(self, cx, cy, cz, sx, sy, sz, m):
        if m not in self.mats: self.mats.append(m)
        i = self.mats.index(m); hx, hy, hz = sx / 2, sy / 2, sz / 2; b = len(self.v)
        for dx, dy, dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)):
            self.v.append((cx + dx * hx, cy + dy * hy, cz + dz * hz))
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.f.append(tuple(b + j for j in q)); self.mi.append(i)
    def build(self, name, parent=None, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        for m in self.mats: me.materials.append(m)
        if self.mi: me.polygons.foreach_set('material_index', self.mi)
        ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); ob.location = loc
        if parent: ob.parent = parent
        return ob

def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); scene.collection.objects.link(e); e.location = loc
    e.rotation_euler = [math.radians(a) for a in rot]
    if parent: e.parent = parent
    return e

def light(name, kind, loc, energy, color=(1, 1, 1), size=0.2):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob); ob.location = loc
    try: ob.visible_camera = False
    except Exception: pass
    return ob

def aim(ob, target):
    d = Vector(target) - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def face(m, x0, x1, row, mat, rows=1, d=0.012, fy=0.254):
    """pixel on the head's front (+Y) face; head is 8x8 px, origin at neck"""
    m.box((x0 + x1) / 2 * P, fy, 0.5 - (row + rows / 2) * P, (x1 - x0) * P, d, rows * P, mat)

# ------------------------------------------------------------ humanoid (Minecraft proportions), animatable
def humanoid(name, M, slim=False, extras=None):
    aw = 3 * P if slim else 4 * P
    root = empty(name, PARK)
    body = empty(name + '_body', (0, 0, 0.75), root)
    t = MB(); t.box(0, 0, 0.375, 0.5, 0.25, 0.75, M['torso'])
    parts = {'root': root, 'body': body, 'torso': t}
    for side in (-1, 1):
        lg = empty(name + '_leg%d' % side, (side * 0.125, 0, 0.75), root)
        m = MB(); m.box(0, 0, -0.32, 0.25, 0.25, 0.64, M['legs']); m.box(0, 0, -0.69, 0.252, 0.252, 0.12, M['shoes'])
        parts['legm%d' % side] = m; parts['leg%d' % side] = lg
        ar = empty(name + '_arm%d' % side, (side * (0.25 + aw / 2), 0, 0.65), body)
        a = MB(); a.box(0, 0, -0.17, aw, 0.25, 0.4, M['sleeve']); a.box(0, 0, -0.52, aw - 0.002, 0.248, 0.3, M['hand'])
        parts['armm%d' % side] = a; parts['arm%d' % side] = ar
    hd = empty(name + '_head', (0, 0, 0.75), body)
    h = MB(); h.box(0, 0, 0.25, 0.5, 0.5, 0.5, M['skin'])
    parts['head'] = hd; parts['headm'] = h
    if extras: extras(parts)
    for k in list(parts):
        if k.startswith(('legm', 'armm')):
            parts[k].build(name + '_' + k, parts[k.replace('m', '', 1)])
    h.build(name + '_headmesh', hd)
    t.build(name + '_torso', body)
    return parts

def animate_humanoid(p, tr):
    """tr: dict of Tr; loc (x,y,z), rotz, body (x,y,z), head, arm1, arm-1 (x,y,z), leg1, leg-1 (x)"""
    bake_vec(p['root'], 'location', tr['loc'])
    bake(p['root'], 'rotation_euler', 2, lambda t: math.radians(tr['rotz'](t)))
    bake_vec(p['body'], 'rotation_euler', tr['body'], deg=True)
    bake_vec(p['head'], 'rotation_euler', tr['head'], deg=True)
    for s in (-1, 1):
        bake_vec(p['arm%d' % s], 'rotation_euler', tr['arm%d' % s], deg=True)
        bake(p['leg%d' % s], 'rotation_euler', 0, (lambda s_: lambda t: math.radians(tr['leg%d' % s_](t)))(s))

# ------------------------------------------------------------ character materials (from ep2/lookdev.py)
SKIN_L = mat_tex('lily_skin', tex_noise(srgb('#e8b896'), 0.05, 11, light_p=0.04), rough=0.55, bump=0.05)
SKIN_N = mat_tex('nova_skin', tex_noise(srgb('#b57a52'), 0.05, 12, light_p=0.04), rough=0.5, bump=0.05)
AUBURN = mat_tex('auburn', tex_noise(srgb('#9a4318'), 0.2, 13, dark=srgb('#4a1d0a'), dark_p=0.2), rough=0.5, bump=0.35)
AUBURN_LT = mat_tex('auburn_lt', tex_noise(srgb('#c0602a'), 0.15, 41, dark=srgb('#7a3010'), dark_p=0.25), rough=0.5, bump=0.35)
TEALBK = mat_tex('tealblack', tex_noise(srgb('#14302f'), 0.25, 14, dark=srgb('#060e0e'), dark_p=0.25, light_p=0.05), rough=0.6, bump=0.35)
HOODIE = mat_tex('hoodie', tex_noise(srgb('#118a85'), 0.1, 15, dark=srgb('#0b5c59'), dark_p=0.12), rough=0.9, bump=0.3)
PLAID = mat_tex('plaid', tex_plaid(srgb('#118a85'), srgb('#efe3c4')), rough=0.9, bump=0.25)
JEANS_G = mat_tex('jeans_grey', tex_jeans(srgb('#9aa3ad')), rough=0.85, bump=0.3)
BOOTS = mat_tex('boots', tex_noise(srgb('#5a3519'), 0.12, 16), rough=0.6, bump=0.3)
TANK = mat_tex('tank', tex_noise(srgb('#33363a'), 0.08, 17), rough=0.85, bump=0.2)
OLIVE = mat_tex('olive', tex_noise(srgb('#5b6331'), 0.14, 18, dark=srgb('#3a4020'), dark_p=0.15), rough=0.85, bump=0.35)
CARGO = mat_tex('cargo', tex_noise(srgb('#18181b'), 0.12, 19, light_p=0.03), rough=0.8, bump=0.3)
RED_HI = mat_tex('redhigh', lambda x, y: srgb('#f4f4f0') if y > 12 else shade(srgb('#b3141b'), RND.uniform(0.9, 1.08)), rough=0.5, bump=0.2)
GLOVE = flat('glove', srgb('#0d0d0d'), 0.5)
SILVER = flat('silver', (0.55, 0.56, 0.58), 0.55, metallic=0.4)     # toned down (was a hot rim on the buns)
CREAM = flat('cream', srgb('#efe3c4'), 0.7)
WHITE = flat('eyew', (0.85, 0.85, 0.85), 0.3)
GREEN_E = flat('green_e', srgb('#2f8f4e'), 0.25)
AMBER_E = flat('amber_e', srgb('#c98a1c'), 0.25)
FRECK = flat('freckle', srgb('#b07a55'), 0.6)
MOUTH = flat('mouthp', srgb('#9c4a44'), 0.5)
BROW_A = flat('brow_a', srgb('#5a240d'), 0.6)
BROW_N = flat('brow_n', srgb('#0a1414'), 0.6)
BLUEF = flat('cornflower', srgb('#3b6fe0'), 0.5); BERRY = flat('berry', srgb('#c0121c'), 0.25); TWIG = flat('twig', srgb('#4a2e14'), 0.8)
BLOOD = flat('blood', srgb('#7a0a0a'), 0.15); BLOOD_DK = flat('blood_dk', srgb('#3d0404'), 0.18)
HOLE = flat('hole', (0.008, 0.006, 0.005), 1.0, spec=0.0)

def crown(m, z0=0.5, y_front=0.25):
    """twig crown with cornflowers + berries around the head (front and sides)"""
    for k, x in enumerate(range(-4, 4)):
        m.box((x + 0.5) * P, y_front, z0 + 0.03, P, 0.04, 0.03, TWIG)
        if k % 2 == 0: m.box((x + 0.5) * P, y_front + 0.015, z0 + 0.055, P * 0.9, 0.03, P * 0.9, BLUEF)
        elif k % 3 == 1: m.box((x + 0.5) * P, y_front + 0.018, z0 + 0.045, P * 0.6, 0.03, P * 0.6, BERRY)
    for s in (-1, 1):
        for k, y in enumerate(range(-4, 4)):
            m.box(s * 0.262, (y + 0.5) * P, z0 + 0.03, 0.03, P, 0.03, TWIG)
            if k % 3 == 0: m.box(s * 0.272, (y + 0.5) * P, z0 + 0.05, 0.03, P * 0.9, P * 0.9, BLUEF)
            elif k % 3 == 2: m.box(s * 0.274, (y + 0.5) * P, z0 + 0.045, 0.03, P * 0.6, P * 0.6, BERRY)

# ------------------------------------------------------------ LILY (clean - this episode starts before the attack)
def lily_extras(p):
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.52, 0.52, 0.065, AUBURN)
    h.box(0, -0.258, 0.27, 0.52, 0.02, 0.48, AUBURN)
    for s in (-1, 1): h.box(s * 0.258, -0.06, 0.33, 0.02, 0.4, 0.34, AUBURN)
    face(h, -4, 4, 0, AUBURN); face(h, -4, 1, 1, AUBURN); face(h, -4, -3, 2, AUBURN, 2)
    # thick woven side braid over the RIGHT shoulder, in front of the hoodie, two-tone so it reads clearly
    for i in range(10):
        w = 0.15 - i * 0.006
        h.box(0.19 + 0.006 * i, 0.13 + 0.004 * i, 0.06 - i * 0.07, w, 0.12, 0.072, AUBURN if i % 2 == 0 else AUBURN_LT)
    h.box(0.245, 0.18, -0.66, 0.08, 0.08, 0.05, TWIG)                      # tie
    h.box(0.245, 0.2, -0.66, P * 1.2, 0.03, P * 1.2, BLUEF)                  # cornflower on the tie
    h.box(0.245, 0.17, -0.74, 0.06, 0.06, 0.09, AUBURN_LT)                   # tuft
    crown(h)
    face(h, -3, -2, 4, WHITE); face(h, -2, -1, 4, GREEN_E); face(h, 1, 2, 4, GREEN_E); face(h, 2, 3, 4, WHITE)
    face(h, -3, -1, 3, BROW_A); face(h, 1, 3, 3, BROW_A)
    face(h, -3, -2, 5, FRECK); face(h, 2, 3, 5, FRECK); face(h, -4, -3, 5, FRECK); face(h, 3, 4, 5, FRECK)
    face(h, -1, 1, 6, MOUTH)
    t = p['torso']
    t.box(0, -0.15, 0.7, 0.44, 0.08, 0.12, HOODIE)
    for s in (-1, 1): t.box(s * 0.05, 0.13, 0.6, 0.02, 0.01, 0.16, CREAM)
    t.box(0, 0.131, 0.18, 0.3, 0.008, 0.14, flat('hood_dk', srgb('#0b5c59'), 0.9))
    for s in (-1, 1): p['legm%d' % s].box(0, 0.126, -0.36, 0.12, 0.01, 0.08, SKIN_L)   # knee rips
LILY_M = dict(torso=HOODIE, legs=JEANS_G, shoes=BOOTS, sleeve=PLAID, hand=SKIN_L, skin=SKIN_L)

# ------------------------------------------------------------ NOVA (separate iris objects so her eyes can slide)
def nova_extras(p):
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.52, 0.52, 0.065, TEALBK); h.box(0, -0.258, 0.3, 0.52, 0.02, 0.42, TEALBK)
    for s in (-1, 1):
        h.box(s * 0.258, -0.04, 0.36, 0.02, 0.44, 0.28, TEALBK)
        h.box(s * 0.16, -0.02, 0.62, 0.2, 0.2, 0.18, TEALBK)
        h.box(s * 0.16, -0.02, 0.715, 0.025, 0.24, 0.025, SILVER)
    face(h, -4, 4, 0, TEALBK); face(h, -4, -1, 1, TEALBK); face(h, 1, 4, 1, TEALBK); face(h, -1, 1, 1, TEALBK, 1)
    face(h, -3, -1, 4, WHITE); face(h, 1, 3, 4, WHITE)
    face(h, -3, -1, 3, BROW_N, d=0.016); face(h, 1, 3, 3, BROW_N, d=0.016)
    face(h, -3, -2, 2, BROW_N); face(h, 2, 3, 2, BROW_N)
    face(h, -1, 1, 6, flat('mouth_o', srgb('#3a1410'), 0.5))
    t = p['torso']
    for s in (-1, 1):
        t.box(s * 0.18, 0.0, 0.375, 0.15, 0.27, 0.76, OLIVE)
        t.box(s * 0.18, 0.138, 0.55, 0.09, 0.008, 0.08, flat('olive_dk', srgb('#3a4020'), 0.85))
    t.box(0, -0.13, 0.375, 0.5, 0.012, 0.76, OLIVE)
    t.box(0, 0.0, 0.0, 0.52, 0.27, 0.05, flat('belt', (0.03, 0.03, 0.03), 0.5)); t.box(0, 0.14, 0.0, 0.07, 0.01, 0.045, SILVER)
    t.box(0.2, 0.15, -0.03, 0.06, 0.06, 0.12, flat('torch', (0.08, 0.08, 0.09), 0.4, metallic=0.6))
    for s in (-1, 1):
        p['armm%d' % s].box(0, 0, -0.33, 3 * P + 0.01, 0.26, 0.06, OLIVE)
        p['armm%d' % s].box(0, 0, -0.62, 3 * P + 0.004, 0.252, 0.1, GLOVE)
        p['legm%d' % s].box(s * 0.128, 0, -0.32, 0.01, 0.14, 0.14, CARGO)
    p['armm1'].box(0, 0.0, -0.74, 0.07, 0.07, 0.16, flat('torch2', (0.1, 0.1, 0.11), 0.35, metallic=0.6))
NOVA_M = dict(torso=TANK, legs=CARGO, shoes=RED_HI, sleeve=OLIVE, hand=SKIN_N, skin=SKIN_N)

# ------------------------------------------------------------ ROTWALKER (both eyes glow - seen through the window)
Z_SKIN = mat_tex('z_skin', tex_noise(srgb('#56663f'), 0.16, 21, dark=srgb('#2f3a22'), dark_p=0.22, light_p=0.05), rough=0.55, bump=0.45)
Z_SHIRT = mat_tex('z_shirt', tex_noise(srgb('#7c3a1d'), 0.2, 22, dark=srgb('#331509'), dark_p=0.2), rough=0.9, bump=0.4)
Z_PANTS = mat_tex('z_pants', tex_jeans(srgb('#2a2c38'), 23), rough=0.9, bump=0.35)
BONE = flat('bone', srgb('#d8d2bc'), 0.5)
EYE_Y = flat('z_eye', (1.0, 0.82, 0.15), 0.3, emit=90)
Z_DK = flat('z_dk', srgb('#2f3a22'), 0.7)
def z_extras(p):
    h = p['headm']
    face(h, -3, -1, 4, EYE_Y); face(h, 1, 3, 4, EYE_Y)
    face(h, -3, -1, 3, Z_DK, d=0.016); face(h, 1, 3, 3, Z_DK, d=0.016); face(h, -1, 1, 5, Z_DK)
    face(h, -3, 3, 6, HOLE); face(h, -2, -1, 6, BONE); face(h, 1, 2, 6, BONE)
    face(h, -2, 3, 7, BLOOD, d=0.016); face(h, 2, 3, 2, BLOOD, d=0.014)
    t = p['torso']
    for (x, z, w, hh, mt) in [(-0.12, 0.55, 0.12, 0.12, HOLE), (0.04, 0.62, 0.18, 0.08, BLOOD), (0.08, 0.5, P, 0.16, BLOOD)]:
        t.box(x, 0.13, z, w, 0.01, hh, mt)
    for s in (-1, 1): p['armm%d' % s].box(0, 0, -0.68, 0.256, 0.256, 0.05, BLOOD)
Z_M = dict(torso=Z_SHIRT, legs=Z_PANTS, shoes=flat('z_shoe', (0.05, 0.05, 0.05)), sleeve=Z_SHIRT, hand=Z_SKIN, skin=Z_SKIN)

# ------------------------------------------------------------ SET: the cabin
LOGM = mat_tex('log', tex_logside(), rough=0.7, bump=0.5)
PLANK_W = mat_tex('plank_wall', tex_planks('#a37650', 5), rough=0.7, bump=0.35)
PLANK_F = mat_tex('plank_floor', tex_planks('#a8794a', 6), rough=0.55, bump=0.35)
PLANK_T = mat_tex('plank_table', tex_planks('#a27b48', 7), rough=0.5, bump=0.3)
ROOF = mat_tex('roof', tex_planks('#7a5536', 8), rough=0.75, bump=0.4)
CRATE = mat_tex('crate', lambda x, y: shade(srgb('#8a6a3e'), 0.5 if x in (0, 15) or y in (0, 15) or x == y else RND.uniform(0.85, 1.05)), rough=0.7, bump=0.3)
GRASS = mat_tex('grass', tex_grass(), rough=0.7, bump=0.3)
DIRT = mat_tex('dirt', tex_noise(srgb('#6b4a2f'), 0.2, 31), rough=0.8, bump=0.35)
LEAF = mat_tex('leaf', tex_noise(srgb('#2f6a1e'), 0.3, 34, dark=srgb('#173a10'), dark_p=0.35), rough=0.6, bump=0.4)
STONE = mat_tex('stone', tex_noise(srgb('#77777a'), 0.25, 35, dark=srgb('#4a4a4d'), dark_p=0.25), rough=0.8, bump=0.5)
IRON = flat('iron', srgb('#5a5a60'), 0.4, metallic=0.8)
HANDLE_M = flat('handle_m', srgb('#a8a8b0'), 0.28, metallic=0.75)   # lever reads against the planks
GLASS = flat('glass', (0.55, 0.7, 0.9), 0.05, alpha=0.06)
WAX = flat('wax', srgb('#efe6cf'), 0.45)
FLAME = flat('flame', (1.0, 0.62, 0.22), 0.5, emit=60)
BOOKC = flat('book', srgb('#6a1d1d'), 0.6); PAGE = flat('page', srgb('#e8dfc6'), 0.8)
RUG = mat_tex('rug', tex_plaid(srgb('#6e1f1f'), srgb('#3a2a1e'), 9), rough=0.95, bump=0.2)

TABLE = (0.0, 1.3); TOP_Z = 0.9
CANDLE = (-0.3, 1.12)
FLAME_P = (CANDLE[0], CANDLE[1], TOP_Z + 0.2)
DOOR_HINGE = (3.06, 0.0)
CRATE_P = (2.3, 2.05)
CAT_ROOF = (0.0, -3.6, 8.0)

def build_set():
    mb = MB()
    # ground outside (top just under the floor)
    mb.box(0, 0, -0.505, 70, 70, 1, GRASS)
    rr = random.Random(3)
    for i in range(120):
        x, y = rr.randint(-20, 20), rr.randint(-20, 20)
        if -5 < x < 5 and -5 < y < 6: continue
        mb.box(x + 0.5, y + 0.5, -0.5, 1.002, 1.002, 1.0, DIRT if rr.random() < 0.3 else GRASS)
    # floor + rug
    mb.box(0, 0.5, -0.1, 6, 7, 0.2, PLANK_F)
    mb.box(0.1, 1.4, 0.004, 2.8, 2.2, 0.008, RUG)
    # walls: log corner posts + plank walls, height 3 (cells z 0.5,1.5,2.5)
    for z in (0.5, 1.5, 2.5):
        for x in (-3.5, 3.5):
            for y in (-3.5, 4.5): mb.box(x, y, z, 1, 1, 1, LOGM)
        for xc in range(-3, 3):
            x = xc + 0.5
            # back wall (y=4.5) with a 2-wide window at x[-2,0], z[1,2]
            if not (z == 1.5 and 0 < x < 2): mb.box(x, 4.5, z, 1, 1, 1, PLANK_W)
            mb.box(x, -3.5, z, 1, 1, 1, PLANK_W)
        for yc in range(-3, 4):
            y = yc + 0.5
            mb.box(-3.5, y, z, 1, 1, 1, PLANK_W)
            if not (z < 2 and 0 < y < 1): mb.box(3.5, y, z, 1, 1, 1, PLANK_W)   # door gap y[0,1] z[0,2]
    # log beams along the walls (interior detail)
    for y in (-2.9, 3.9): mb.box(0, y, 2.85, 6, 0.2, 0.3, LOGM)
    for x in (-2.9, 2.9): mb.box(x, 0.5, 2.85, 0.2, 7, 0.3, LOGM)
    # window frame + muntins
    mb.box(1, 4.0, 0.97, 2.1, 0.14, 0.06, LOGM); mb.box(1, 4.0, 2.03, 2.1, 0.14, 0.06, LOGM)
    mb.box(1, 4.02, 1.5, 0.06, 0.08, 1.0, LOGM); mb.box(1, 4.02, 1.5, 2.0, 0.08, 0.05, LOGM)
    # door frame
    mb.box(3.0, -0.03, 1.0, 0.1, 0.06, 2.0, LOGM); mb.box(3.0, 1.03, 1.0, 0.1, 0.06, 2.0, LOGM); mb.box(3.0, 0.5, 2.03, 0.1, 1.1, 0.06, LOGM)
    # roof: stepped gable, ridge along Y, top at z=8
    for k in range(5):
        hw = 4.5 - k
        mb.box(0, 0.5, 3.5 + k, 2 * hw if k < 4 else 1.0, 10, 1, ROOF)
    # gable walls (front/back triangles in planks)
    # table
    mb.box(TABLE[0], TABLE[1], TOP_Z - 0.04, 1.5, 1.0, 0.08, PLANK_T)
    for dx in (-0.65, 0.65):
        for dy in (-0.4, 0.4): mb.box(TABLE[0] + dx, TABLE[1] + dy, (TOP_Z - 0.08) / 2, 0.1, 0.1, TOP_Z - 0.08, LOGM)
    # chair for Nova
    CH = (1.0, 1.3)
    mb.box(CH[0], CH[1], 0.42, 0.55, 0.55, 0.06, PLANK_T)
    for dx in (-0.22, 0.22):
        for dy in (-0.22, 0.22): mb.box(CH[0] + dx, CH[1] + dy, 0.2, 0.06, 0.06, 0.4, LOGM)
    mb.box(CH[0] + 0.26, CH[1], 0.75, 0.06, 0.55, 0.6, PLANK_T)
    # candle (stick + holder), book
    mb.box(CANDLE[0], CANDLE[1], TOP_Z + 0.015, 0.14, 0.14, 0.03, IRON)
    mb.box(CANDLE[0], CANDLE[1], TOP_Z + 0.09, 0.06, 0.06, 0.15, WAX)
    mb.box(CANDLE[0] + 0.02, CANDLE[1], TOP_Z + 0.06, 0.068, 0.02, 0.05, WAX)   # drip
    # crate (cat bed) + barrel-ish stack, shelf with jars
    mb.box(CRATE_P[0], CRATE_P[1], 0.4, 0.8, 0.8, 0.8, CRATE)
    mb.box(CRATE_P[0] + 0.05, CRATE_P[1] + 0.95, 0.35, 0.7, 0.7, 0.7, CRATE)
    mb.box(-2.3, 3.3, 0.4, 0.8, 0.8, 0.8, CRATE)
    mb.box(-2.85, 0.5, 1.9, 0.3, 1.6, 0.06, PLANK_T)
    for i, c in enumerate(('#4a7a3a', '#8a5a2a', '#3a5a8a', '#7a2a2a')):
        mb.box(-2.85, -0.1 + i * 0.38, 2.05, 0.14, 0.14, 0.24, flat('jar%d' % i, srgb(c), 0.3))
    # bed (left back corner)
    mb.box(-2.4, -1.6, 0.3, 1.0, 1.9, 0.6, flat('bedframe', srgb('#5a3a20'), 0.8))
    mb.box(-2.4, -1.6, 0.65, 0.95, 1.85, 0.12, mat_tex('blanket', tex_plaid(srgb('#2a4a7a'), srgb('#d8d0b8'), 3), rough=0.95, bump=0.2))
    # trees outside
    for (x, y, hh) in [(-8, 8, 6), (7, 10, 7), (-10, -4, 6), (9, -6, 5), (-4, 14, 7), (4, -14, 6), (-6, -12, 7), (12, 3, 6)]:
        for z in range(hh): mb.box(x, y, 0.5 + z, 1, 1, 1, LOGM)
        for dz, r in ((hh - 1, 2), (hh, 2), (hh + 1, 1), (hh + 2, 0)):
            mb.box(x, y, dz + 0.5, 2 * r + 1, 2 * r + 1, 1, LEAF)
    # stone path to the door
    for i in range(6): mb.box(4.5 + i, 0.5, -0.49, 1.0, 1.0, 1.0, STONE)
    mb.build('cabin')
    # window glass + rain drops on glass
    g = MB(); g.box(1, 4.04, 1.5, 2.0, 0.02, 1.0, GLASS); g.build('glass')
    dr = MB(); dm = flat('glassdrop', (0.7, 0.82, 1.0), 0.05, emit=0.4)
    for i in range(70):
        x = rr.uniform(0.05, 1.95); z = rr.uniform(1.03, 1.97)
        dr.box(x, 4.025, z, 0.012, 0.006, rr.uniform(0.015, 0.06), dm)
    dr.build('glass_drops')
    # book (open) on the table
    b = MB(); b.box(0, 0, 0, 0.36, 0.26, 0.03, BOOKC); b.box(0, 0, 0.02, 0.33, 0.24, 0.015, PAGE); b.box(0, 0, 0.03, 0.01, 0.24, 0.01, BOOKC)
    book = b.build('book', loc=(0.45, 1.3, TOP_Z + 0.015)); book.rotation_euler = (0, 0, math.radians(80))
    # a page that Nova turns at ~1.7 s (pivot on the spine, flips right half onto the left)
    pp = empty('page_pivot', (0, 0, 0.031), book)
    pg = MB(); pg.box(0.082, 0, 0, 0.16, 0.23, 0.004, PAGE); pg.build('page_turn', pp)
    turn = Tr([(0, 0), (1.55, 0, 'o'), (1.75, -60, 's'), (2.15, -180), (22, -180)])
    bake(pp, 'rotation_euler', 1, lambda t: math.radians(turn(t) + (12 * math.sin((t - 1.75) * 9) * math.exp(-(t - 1.75) * 3) if 1.75 < t < 2.15 else 0)))

def build_door():
    piv = empty('door_pivot', (DOOR_HINGE[0], DOOR_HINGE[1], 0))
    d = MB()
    d.box(0, 0.5, 1.0, 0.12, 0.98, 1.98, PLANK_T)
    for z in (0.35, 1.0, 1.65): d.box(-0.065, 0.5, z, 0.02, 0.96, 0.12, LOGM)
    d.box(-0.065, 0.5, 1.0, 0.02, 0.1, 1.9, LOGM)
    for z in (0.3, 1.7): d.box(-0.07, 0.15, z, 0.02, 0.28, 0.06, IRON)    # hinges
    d.build('door', piv)
    hp = empty('handle_pivot', (-0.09, 0.84, 1.0), piv)
    h = MB(); h.box(0, 0, 0, 0.05, 0.05, 0.05, HANDLE_M); h.box(-0.035, -0.08, 0, 0.035, 0.18, 0.035, HANDLE_M)
    h.build('handle', hp)
    plate = MB(); plate.box(-0.075, 0.84, 1.0, 0.01, 0.06, 0.16, IRON); plate.build('handle_plate', piv)
    # cold moonlight leaking under the closed door
    strip = MB(); strip.box(2.96, 0.5, 0.004, 0.25, 0.95, 0.004, flat('underdoor', (0.45, 0.6, 1.0), 0.5, emit=3.0)); s = strip.build('under_door')
    hide_when(s, lambda t: t < DROP)
    # door: still -> handle turns -> bursts open (bounce) -> morning: hanging off one hinge
    rz = Tr([(0, 0, 'c'), (DROP - 0.02, 0, 'o'), (DROP + 0.1, 112, 's'), (DROP + 0.25, 94, 's'), (DROP + 0.5, 100, 'c'),
             (MORNING, 74, 'c'), (22, 74)])
    rx = Tr([(0, 0, 'c'), (MORNING, 11, 'c'), (22, 11)])
    def rzm(t):
        if t < MORNING: return rz(t)
        u = t - MORNING   # hanging door creaks: slow pendulum swing that keeps going through the shot
        return rz(t) + 9.0 * math.sin(u * 2 * math.pi / 2.4 + 0.6) * (0.75 + 0.25 * math.cos(u * 1.3))
    bake(piv, 'rotation_euler', 2, lambda t: math.radians(rzm(t)))
    bake(piv, 'rotation_euler', 0, lambda t: math.radians(rx(t) + (1.5 * math.sin((t - MORNING) * 2.6) if t >= MORNING else 0)))
    bake(piv, 'location', 2, lambda t: -0.1 if t >= MORNING else 0.0, 'CONSTANT')
    hr = Tr([(0, 0, 'c'), (7.25, 0, 'l'), (7.95, -48, 'c'), (DROP, 0, 'c'), (22, 0)])
    bake(hp, 'rotation_euler', 0, lambda t: math.radians(hr(t) + (1.5 * math.sin(t * 50) if 7.3 < t < 7.95 else 0)))
    return piv

def splinters():
    rng = random.Random(55); obs = []
    for i in range(16):
        m = MB(); m.box(0, 0, 0, 0.06, rng.uniform(0.12, 0.4), 0.06, PLANK_T if i % 3 else LOGM)
        ob = m.build('splinter%d' % i)
        p0 = Vector((3.0, rng.uniform(0.1, 0.9), rng.uniform(0.3, 1.8)))
        v = Vector((-rng.uniform(2.5, 6.0), rng.uniform(-1.6, 1.6), rng.uniform(0.5, 3.0)))
        spin = Vector((rng.uniform(-15, 15), rng.uniform(-15, 15), rng.uniform(-15, 15)))
        def pos(t, p0=p0, v=v):
            if t < DROP: return PARK
            dt = min(t - DROP, 1.2)
            p = p0 + v * dt + Vector((0, 0, -4.9 * dt * dt))
            if p.z < 0.03:
                # settle on the floor
                tl = (v.z + math.sqrt(max(0, v.z * v.z + 4 * 4.9 * (p0.z - 0.03)))) / 9.8
                p = p0 + v * tl + Vector((0, 0, -4.9 * tl * tl)); p.z = 0.03
            return tuple(p) if t < MORNING else (p.x, p.y, 0.03)
        bake_vec(ob, 'location', pos)
        bake_vec(ob, 'rotation_euler', lambda t, s=spin: tuple(s * min(max(t - DROP, 0), 0.9)))
        obs.append(ob)

def decal(name, loc, size, seed, rotz=0.0, smear=False, visible=None):
    img = make_img('splat_' + name, 48, tex_splat(48, seed, smear))
    m = bpy.data.materials.new('splat_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'
    nt.links.new(it.outputs['Color'], b.inputs['Base Color']); nt.links.new(it.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.12
    me = bpy.data.meshes.new(name); s = size / 2
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new()
    for li, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (0, 0, rotz)
    if visible: hide_when(ob, visible)
    return ob

def rain():
    """rain streaks only OUTSIDE the cabin (seen through the window / open door); gone in the morning"""
    mat = bpy.data.materials.new('rain'); mat.use_nodes = True; rb = mat.node_tree.nodes['Principled BSDF']
    rb.inputs['Base Color'].default_value = (0.6, 0.75, 1.0, 1); rb.inputs['Emission Color'].default_value = (0.55, 0.7, 1.0, 1)
    rb.inputs['Emission Strength'].default_value = 0.6; rb.inputs['Alpha'].default_value = 0.35; rb.inputs['Roughness'].default_value = 0.1
    rr = random.Random(12); rn = MB(); n = 0
    while n < 3200:
        x, y = rr.uniform(-7, 11), rr.uniform(-5, 12)
        if -4.2 < x < 4.2 and -4.2 < y < 5.2: continue
        for k in range(2): rn.box(x, y, rr.uniform(0, 12), 0.006, 0.006, rr.uniform(0.18, 0.35), mat)
        n += 1
    ob = rn.build('rain')
    bake(ob, 'location', 2, lambda t: -((t * 9.0) % 6.0) if t < MORNING else -200.0)
    spl = MB(); sm = flat('splash', (0.7, 0.8, 1.0), 0.1, emit=0.8)
    for i in range(260):
        x, y = rr.uniform(-6, 9), rr.uniform(-4, 10)
        if -4.2 < x < 4.2 and -4.2 < y < 5.2: continue
        spl.box(x, y, 0.004, P, P, 0.004, sm)
    s = spl.build('splashes'); hide_when(s, lambda t: t < MORNING)

# ------------------------------------------------------------ CAT (EP1 model from short2/film.py, rebuilt with pixel mats)
class Cat:
    def build(self):
        fur = mat_tex('cat_fur', tex_noise(srgb('#e8a24a'), 0.18, 51), rough=0.8, bump=0.2)
        stripe = mat_tex('cat_stripe', tex_noise(srgb('#9a5a1c'), 0.12, 52), rough=0.8, bump=0.2)
        white = mat_tex('cat_white', tex_noise((0.85, 0.82, 0.78), 0.06, 53), rough=0.8, bump=0.1)
        self.eye = eye = flat('cat_eye', (0.35, 1.0, 0.3), 0.3, emit=2.2)
        pupil = flat('cat_pupil', (0.0, 0.0, 0.0), 1.0, spec=0.0)
        nose = flat('cat_nose', srgb('#e88aa0'), 0.5)
        root = empty('cat_root', PARK)
        b = MB()
        b.box(0, -0.05, 0.24, 0.26, 0.5, 0.22, fur)
        for y in (-0.2, -0.05, 0.1): b.box(0, y, 0.355, 0.262, 0.05, 0.012, stripe)
        b.box(0, 0.05, 0.15, 0.2, 0.3, 0.04, white)
        for x in (-0.08, 0.08):
            for y in (-0.22, 0.14): b.box(x, y, 0.07, 0.08, 0.08, 0.14, fur)
        b.build('cat_body', root)
        head = empty('cat_head', (0, 0.24, 0.32), root)
        h = MB()
        h.box(0, 0.06, 0.06, 0.26, 0.2, 0.2, fur)
        h.box(-0.08, 0.04, 0.19, 0.06, 0.06, 0.07, fur); h.box(0.08, 0.04, 0.19, 0.06, 0.06, 0.07, fur)
        h.box(-0.08, 0.071, 0.19, 0.03, 0.004, 0.04, nose)   # inner ears
        h.box(0.08, 0.071, 0.19, 0.03, 0.004, 0.04, nose)
        h.box(-0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye); h.box(0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye)
        h.box(-0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil); h.box(0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil)
        h.box(0, 0.166, 0.03, 0.04, 0.01, 0.025, nose)
        h.box(0, 0.165, 0.0, 0.11, 0.01, 0.04, white)
        h.build('cat_headmesh', head)
        lids = MB()
        for x in (-0.065, 0.065): lids.box(x, 0.175, 0.08, 0.056, 0.01, 0.05, fur); lids.box(x, 0.181, 0.07, 0.05, 0.004, 0.008, stripe)
        self.lids = lids.build('cat_lids', head)
        tail = empty('cat_tail', (0, -0.3, 0.3), root)
        t = MB(); t.box(0, -0.16, 0.0, 0.06, 0.32, 0.06, fur); t.box(0, -0.3, 0.0, 0.065, 0.06, 0.065, stripe)
        t.build('cat_tailmesh', tail)
        self.root, self.head, self.tail = root, head, tail
    def animate(self):
        def loc(t):
            if t < DROP: return (CRATE_P[0], CRATE_P[1], 0.8)
            if t < 17.0: return PARK
            return CAT_ROOF
        bake_vec(self.root, 'location', loc, interp='CONSTANT')
        bake(self.root, 'rotation_euler', 2, lambda t: math.radians(150 if t < DROP else 180), 'CONSTANT')
        pitch = Tr([(0, -32), (5.2, -32, 'o'), (5.55, 14), (8, 14, 'c'), (17, 0), (22, 0)])
        yaw = Tr([(0, 0), (5.2, 0, 'o'), (5.6, -38), (7.4, -38, 'o'), (7.7, 40), (8, 40, 'c'),
                  (17.0, 75), (17.9, 75, 'o'), (18.3, 0), (22, 0)])
        roll = Tr([(0, 0), (18.3, 0, 'o'), (18.6, -8), (19.6, -8), (20.0, 0), (22, 0)])
        bake(self.head, 'rotation_euler', 0, lambda t: math.radians(pitch(t)))
        bake(self.head, 'rotation_euler', 2, lambda t: math.radians(yaw(t)))
        bake(self.head, 'rotation_euler', 1, lambda t: math.radians(roll(t)))
        def flick(t):   # two sharp flicks while the girls are at the table
            return sum(55 * math.exp(-((t - c) / 0.09) ** 2) * math.sin((t - c) * 30 + 1.2) for c in (1.85, 2.95))
        bake(self.tail, 'rotation_euler', 2, lambda t: math.radians(20 * math.sin(t * (1.2 if t < 5.2 else 3.5)) + flick(t)))
        bake(self.tail, 'rotation_euler', 0, lambda t: math.radians((-10 + 25 * (math.exp(-((t - 1.85) / 0.15) ** 2) + math.exp(-((t - 2.95) / 0.15) ** 2))) if t < 5.2 else 30))
        hide_when(self.lids, lambda t: t < 5.25)
        glint = Tr([(0, 2.2), (5.2, 2.2, 'o'), (5.45, 9), (6.2, 3), (17, 3), (18.25, 3, 'o'), (18.45, 40), (19.2, 8), (22, 8)])
        bake_emission(self.eye, glint)

# ------------------------------------------------------------ GRINNER (lookdev v5 build, split into animatable groups)
def skin_mat():
    m = bpy.data.materials.new('g_skin'); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; L_ = nt.links
    bs = N_['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.48
    tc = N_.new('ShaderNodeTexCoord'); nz = N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 6
    cr_ = N_.new('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].color = (*srgb('#6b5a24'), 1); cr_.color_ramp.elements[1].color = (*srgb('#ad9a4e'), 1)
    cr_.color_ramp.elements[0].position = 0.35; cr_.color_ramp.elements[1].position = 0.65
    bp = N_.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12
    L_.new(tc.outputs['Object'], nz.inputs['Vector']); L_.new(nz.outputs['Fac'], cr_.inputs['Fac']); L_.new(cr_.outputs['Color'], bs.inputs['Base Color'])
    L_.new(nz.outputs['Fac'], bp.inputs['Height']); L_.new(bp.outputs['Normal'], bs.inputs['Normal']); return m

def build_grinner():
    before = set(bpy.data.objects.keys())
    C_BONE = skin_mat()
    C_LIP = flat('g_lip', srgb('#5a0a0c'), 0.35)
    C_WHITE = flat('g_white', srgb('#f2f0ea'), 0.3)
    C_PUP = flat('g_pupil', srgb('#000000'), 0.2)
    def _fin(ob, mat, sm=True):
        ob.data.materials.append(mat)
        if sm:
            for pl in ob.data.polygons: pl.use_smooth = True
        return ob
    def cyl(name, a, b, r, mat, r2=None):
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r, radius2=r2 if r2 else r * 0.75, depth=d.length + r, location=(a + b) / 2)
        ob = bpy.context.active_object; ob.name = name; ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return _fin(ob, mat)
    def ball(name, c, r, mat, sc=(1, 1, 1), seg=24):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=c)
        ob = bpy.context.active_object; ob.name = name; ob.scale = sc; return _fin(ob, mat)
    def tbox(name, c, sz, rz, mat):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); ob = bpy.context.active_object; ob.name = name
        ob.scale = sz; ob.rotation_euler = (0, 0, rz); return _fin(ob, mat, False)
    X0 = 0.0
    def mx(p): return (2 * X0 - p[0], p[1], p[2])
    HIP, SHO = (X0, 1.45, 0.5), (X0, 0.6, 0.6)
    cyl('g_spine', HIP, SHO, 0.06, C_BONE, r2=0.06)
    ball('g_chest', (X0, 0.8, 0.6), 0.19, C_BONE, sc=(1.1, 1.55, 0.72))
    ball('g_waist', (X0, 1.08, 0.53), 0.13, C_BONE, sc=(0.9, 1.6, 0.62))
    ball('g_belly', (X0, 1.28, 0.5), 0.12, C_BONE, sc=(1.0, 1.3, 0.62))
    ball('g_pelvis', (X0, HIP[1], HIP[2]), 0.13, C_BONE, sc=(1.2, 0.95, 0.75))
    for sx in (-1, 1):
        ball('g_blade%d' % sx, (X0 + sx * 0.11, 0.76, 0.72), 0.09, C_BONE, sc=(0.85, 1.3, 0.5))
        ball('g_shld%d' % sx, (X0 + sx * 0.2, 0.64, 0.66), 0.075, C_BONE, sc=(1, 1.1, 0.9))
        cyl('g_clav%d' % sx, (X0, 0.55, 0.62), (X0 + sx * 0.18, 0.6, 0.66), 0.02, C_BONE)
    for i in range(6):
        y = 0.7 + i * 0.07
        for sx in (-1, 1): cyl('g_rib%d%d' % (i, sx), (X0 + sx * 0.17, y, 0.66), (X0 + sx * 0.2, y + 0.02, 0.52), 0.014, C_BONE)
    cyl('g_neck', (X0, 0.6, 0.66), (X0, 0.14, 0.73), 0.034, C_BONE, r2=0.03)
    ball('g_adam', (X0, 0.3, 0.66), 0.025, C_BONE)
    HC = Vector((X0, 0.06, 0.78)); RR = 0.14
    ball('gh_skull', HC + Vector((0, 0.035, 0.015)), RR, C_BONE, sc=(0.93, 1.18, 1.02), seg=40)
    ball('gh_brow', HC + Vector((0, -0.095, 0.055)), 0.07, C_BONE, sc=(1.25, 0.5, 0.4))
    for sx in (-1, 1): ball('gh_cheek%d' % sx, HC + Vector((sx * 0.075, -0.09, -0.035)), 0.042, C_BONE, sc=(1, 0.75, 1.05))
    ball('gh_jaw', HC + Vector((0, -0.055, -0.085)), 0.1, C_BONE, sc=(1.02, 0.95, 0.68))
    for sx in (-1, 1):
        e = HC + Vector((sx * 0.05, -0.138, 0.035))
        tbox('gh_eyew%d' % sx, e, (0.052, 0.026, 0.07), 0, C_WHITE)
        tbox('gh_eyep%d' % sx, e + Vector((-0.013, -0.011, -0.004)), (0.02, 0.008, 0.034), 0, C_PUP)
    rnd = random.Random(96); N = 27
    TC = [flat('g_t%d' % i, srgb(c), 0.35) for i, c in enumerate(('#d8cda8', '#cbbd8f', '#e2d9bb', '#b9a877'))]
    for i in range(N):
        ang = math.radians(-66 + 132 * i / (N - 1)); k = (i - (N - 1) / 2) / ((N - 1) / 2)
        rr = 0.136; cx = HC.x + math.sin(ang) * rr * 0.92; cy = HC.y - 0.028 - math.cos(ang) * rr; cz = HC.z - 0.072 + 0.042 * k * k
        tbox('gh_gum%d' % i, (cx, cy + 0.006, cz), (0.018, 0.012, 0.07 - 0.02 * abs(k)), -ang, C_LIP)
        for row, dz in (('u', 1), ('l', -1)):
            h = rnd.uniform(0.018, 0.028) * (1 - 0.35 * abs(k)); w = rnd.uniform(0.009, 0.0125)
            tb = tbox('gh_t%s%d' % (row, i), (cx + rnd.uniform(-0.002, 0.002), cy - 0.003 + rnd.uniform(-0.002, 0.002), cz + dz * (0.004 + h / 2)), (w, 0.009, h), -ang + rnd.uniform(-0.15, 0.15), rnd.choice(TC))
            tb.rotation_euler = (0, rnd.uniform(-0.12, 0.12), tb.rotation_euler[2])
    for sx in (-1, 1):
        cyl('gh_crease%d' % sx, HC + Vector((sx * 0.12, -0.085, -0.06)), HC + Vector((sx * 0.105, -0.1, -0.005)), 0.007, C_LIP)
    def limb(tag, pts, r):
        for i in range(len(pts) - 1): cyl('g_%s%d' % (tag, i), pts[i], pts[i + 1], r * (1 - 0.25 * i), C_BONE)
        for p_ in pts[1:-1]: ball('g_%sj' % tag, p_, r * 1.08, C_BONE, seg=12)
    ARM = [(X0 - 0.19, 0.62, 0.64), (X0 - 0.6, 0.3, 0.42), (X0 - 0.82, -0.5, 0.03)]
    LEG = [(X0 - 0.11, 1.45, 0.48), (X0 - 0.65, 1.2, 0.4), (X0 - 0.8, 0.65, 0.03)]
    for side, f in (('L', lambda p: p), ('R', mx)):
        a_ = [f(p) for p in ARM]; l_ = [f(p) for p in LEG]
        limb('arm' + side, a_, 0.04); limb('leg' + side, l_, 0.048)
        h_ = Vector(a_[-1]); d = (h_ - Vector(a_[-2])).normalized(); d.z = 0; d.normalize()
        ball('g_arm%spalm' % side, h_, 0.04, C_BONE, sc=(1.1, 1.4, 0.4), seg=12)
        side_v = Vector((-d.y, d.x, 0))
        for k in range(4):
            o = side_v * (-0.045 + k * 0.03); mid = h_ + d * 0.12 + o * 1.4; tip = h_ + d * 0.25 + o * 1.8
            mid.z = 0.025; tip.z = 0.008
            cyl('g_arm%sf%da' % (side, k), h_ + o * 0.5, mid, 0.01, C_BONE); cyl('g_arm%sf%db' % (side, k), mid, tip, 0.008, C_BONE, r2=0.001)
            if side == 'R' or k % 2 == 0:   # blocky blood on the claws only
                bb = MB(); bb.box(tip.x, tip.y, 0.02, 0.03, 0.05, 0.02, BLOOD if k % 2 else BLOOD_DK); bb.build('g_arm%sblood%d' % (side, k))
        ft = Vector(l_[-1]); df = (ft - Vector(l_[-2])).normalized(); df.z = 0; df.normalize()
        cyl('g_leg%sfoot' % side, ft, ft + df * 0.22 + Vector((0, 0, -0.02)), 0.03, C_BONE, r2=0.004)
    bpy.context.view_layer.update()
    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    CEN = Vector((0, 0.8, 0))
    root = empty('grinner', PARK)
    piv = {
        'head': empty('g_headpiv', Vector((0, 0.14, 0.73)) - CEN, root),
        'armL': empty('g_armLpiv', Vector(ARM[0]) - CEN, root), 'armR': empty('g_armRpiv', Vector(mx(ARM[0])) - CEN, root),
        'legL': empty('g_legLpiv', Vector(LEG[0]) - CEN, root), 'legR': empty('g_legRpiv', Vector(mx(LEG[0])) - CEN, root),
    }
    for ob in new:
        n = ob.name
        grp = 'head' if n.startswith('gh_') else ('armL' if n.startswith('g_armL') else 'armR' if n.startswith('g_armR') else
               'legL' if n.startswith('g_legL') else 'legR' if n.startswith('g_legR') else None)
        wl = ob.matrix_world.copy()
        if grp:
            pv = piv[grp]; ob.parent = pv
            ob.matrix_parent_inverse = Matrix.Identity(4)
            ob.matrix_basis = Matrix.Translation(-(Vector(pv.location) + CEN)) @ wl
        else:
            ob.parent = root; ob.matrix_parent_inverse = Matrix.Identity(4)
            ob.matrix_basis = Matrix.Translation(-CEN) @ wl
    return root, piv

HC_LOCAL = Vector((0, 0.06 - 0.8, 0.78))    # grinner face centre relative to its root
G_KEYS = [  # (t, (x, y), heading_deg) ; heading 0 = facing -Y
    (0.0, (-0.5, 0.05), 0.0), (0.2, (-0.5, -0.5), 0.0), (1.0, (-0.5, -0.52), 0.0),
    (DROP, (4.4, 0.5), -90.0), (DROP + 0.5, (2.0, 0.5), -90.0), (9.3, (1.6, 2.5), -170.0), (10.0, (0.43, 2.93), -110.0),
    (10.5, (0.45, 2.95), -110.0), (11.4, (-1.8, 2.5), -60.0), (12.0, (-1.4, 0.3), 60.0), (MORNING, (3.9, 0.3), 90.0),
]
def g_active(t): return t < 1.0 or (DROP <= t < MORNING)
def g_pos2(t):
    k = G_KEYS
    if t < 1.0: seg = k[0:3]
    else: seg = k[3:]
    if t <= seg[0][0]: return seg[0][1], seg[0][2]
    for a, b in zip(seg, seg[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            ue = 1 - (1 - u) ** 3 if a[0] == 0.0 else (u if a[0] in (DROP,) else smooth(u))
            return mix(a[1], b[1], ue), mix(a[2], b[2], smooth(u))
    return seg[-1][1], seg[-1][2]
def g_state(t):
    """root (x, y, z), heading deg, pitch deg"""
    (x, y), hd = g_pos2(t)
    z = 0.0; pitch = 0.0
    if 9.85 < t < 10.5:   # pounce: rears up onto Lily
        u = smooth((t - 9.85) / 0.2) * (1 - smooth((t - 10.3) / 0.2)); z = 0.55 * u; pitch = -30 * u
    if t < 1.0: z = 0.1 * (1 - smooth(t / 0.2))
    return (x, y, z), hd, pitch
def g_head_world(t):
    (x, y, z), hd, pitch = g_state(t)
    v = Euler((math.radians(pitch), 0, math.radians(hd)), 'XYZ').to_matrix() @ HC_LOCAL
    return Vector((x, y, z)) + v
def g_fwd(t):
    _, hd, _ = g_state(t); a = math.radians(hd)
    return Vector((math.sin(a), -math.cos(a), 0))

def animate_grinner(root, piv):
    def loc(t):
        if not g_active(t): return PARK
        (x, y, z), _, _ = g_state(t)
        bob = 0.025 * math.sin(t * 22) if (DROP <= t < MORNING) else 0.0
        return (x, y, z + bob)
    bake_vec(root, 'location', loc)
    bake(root, 'rotation_euler', 2, lambda t: math.radians(g_state(t)[1]))
    bake(root, 'rotation_euler', 0, lambda t: math.radians(g_state(t)[2]))
    # gait from travelled distance
    def speed(t):
        a, b = Vector(g_state(t)[0]), Vector(g_state(t + 1 / FPS)[0])
        return min((b - a).length * FPS, 6.0)
    phase = {}; acc = 0.0
    for f in ALLF:
        t = T(f); acc += speed(t) / FPS * 2 * math.pi / 0.9; phase[t] = acc
    def amp(t): return clamp(speed(t) / 2.0) if g_active(t) and t >= DROP else 0.0
    for nm, sgn, off in (('armL', 1, 0.0), ('armR', -1, math.pi), ('legL', -1, math.pi), ('legR', 1, 0.0)):
        p = piv[nm]
        bake(p, 'rotation_euler', 2, lambda t, s=sgn, o=off: math.radians(22 * amp(t) * math.sin(phase[t] + o) * s))
        bake(p, 'rotation_euler', 0, lambda t, o=off: math.radians(10 * amp(t) * max(0, math.sin(phase[t] + o + 1.2))))
    hx = Tr([(0, 18), (0.17, 18, 'o'), (0.26, -6), (1.0, -4), (DROP, -4), (9.2, -8), (9.5, 14, 'o'), (9.8, 6), (22, 6)])
    hy = Tr([(0, 25), (0.15, 25, 'o'), (0.25, -6), (0.6, -10), (1.0, -12), (DROP, 0), (9.2, 0, 'o'), (9.45, 32), (9.8, 20), (10.5, 0), (22, 0)])
    hz = Tr([(0, -15), (0.2, -15, 'o'), (0.3, 4), (1.0, 0), (22, 0)])
    jit = lambda t, s: (3.5 * noise1(t * 3, s) if t < MORNING else 0)
    bake(piv['head'], 'rotation_euler', 0, lambda t: math.radians(hx(t) + jit(t, 1)))
    bake(piv['head'], 'rotation_euler', 1, lambda t: math.radians(hy(t) + jit(t, 2)))
    bake(piv['head'], 'rotation_euler', 2, lambda t: math.radians(hz(t) + jit(t, 3)))

# ------------------------------------------------------------ cast acting
def V3(*a): return tuple(a)
NOVA_SIT = (0.95, 1.3, -0.18)
NOVA_PRONE = (0.0, 2.0, -0.62)
LILY_P = (-0.6, 3.3, 0.0)
Z_IN = (1.0, 5.45, 0.0)
LILY_ROT = 167.0

def build_cast():
    lily = humanoid('lily', LILY_M, slim=True, extras=lily_extras)
    sm = MB(); face(sm, -2, 2, 5.6, HOLE, rows=2.4, d=0.02)
    face(sm, -2, 2, 5.6, flat('teeth', srgb('#ece6d6'), 0.4), rows=0.5, d=0.024)
    face(sm, -3, -1, 2, BROW_A, d=0.02); face(sm, 1, 3, 2, BROW_A, d=0.02)
    face(sm, -3, -1, 3, WHITE, d=0.018); face(sm, 1, 3, 3, WHITE, d=0.018)
    scream = sm.build('lily_scream', lily['head']); hide_when(scream, lambda t: 8.35 < t < 10.6)
    nova = humanoid('nova', NOVA_M, slim=True, extras=nova_extras)
    # irises as separate objects (eyes slide to the window in shot 4)
    irisL = MB(); face(irisL, -2, -1, 4, AMBER_E, d=0.016); irisL = irisL.build('nova_irisL', nova['head'])
    irisR = MB(); face(irisR, 1, 2, 4, AMBER_E, d=0.016); irisR = irisR.build('nova_irisR', nova['head'])
    slide = Tr([(0, 0), (5.35, 0, 'o'), (5.6, 1.0), (8.0, 1.0), (8.2, 0), (22, 0)])
    bake(irisL, 'location', 0, lambda t: slide(t) * P * 0.9)
    bake(irisR, 'location', 0, lambda t: slide(t) * P * 0.9)
    # flashlight beam (on while hiding)
    beam = light('nova_torch', 'SPOT', (0, 0, -0.8), 0, (1.0, 0.92, 0.75), 0.03)
    beam.parent = nova['arm1']; beam.data.spot_size = math.radians(60); beam.data.spot_blend = 0.5
    bake(beam.data, 'energy', 0, lambda t: 320.0 if 9.8 <= t < MORNING else 0.0, 'CONSTANT')
    torch_glow = MB(); torch_glow.box(0, 0, -0.825, 0.05, 0.05, 0.01, flat('torch_lens', (1.0, 0.95, 0.8), 0.2, emit=30))
    tg = torch_glow.build('torch_lens', nova['arm1']); hide_when(tg, lambda t: 9.8 <= t < MORNING)
    zom = humanoid('zombie', Z_M, slim=False, extras=z_extras)
    zl = light('z_eyeglow', 'POINT', (0, 0.4, 0.22), 8, (1.0, 0.8, 0.2), 0.05); zl.parent = zom['head']

    # ---- LILY
    def lily_vis(t): return t < 10.5
    animate_humanoid(lily, dict(
        loc=lambda t: (LILY_P[0] + (0.05 * math.sin(t * 2.1) if t < DROP else 0), LILY_P[1], LILY_P[2]) if lily_vis(t) else PARK,
        rotz=Tr([(0, LILY_ROT), (DROP, LILY_ROT, 'o'), (DROP + 0.25, LILY_ROT + 65), (9.4, LILY_ROT + 65), (9.75, LILY_ROT + 80), (22, LILY_ROT + 80)]),
        body=Tr([(0, (0, 0, 0)), (1.45, (0, 2, -4)), (2.05, (-4, -3, 48)), (2.95, (-4, -2, 52)), (3.45, (0, 0, 0)), (DROP, (0, 0, 0), 'o'), (DROP + 0.3, (8, 0, 0)), (9.85, (8, 0, 0), 'o'), (10.1, (26, 0, 6)), (22, (26, 0, 6))]),
        head=Tr([(0, (-4, 0, -48)), (1.5, (-6, 0, -44)), (2.1, (6, 4, 62)), (2.95, (8, 4, 66)), (3.45, (-4, 0, -58)), (3.6, (-4, 0, -60)), (5.6, (-4, 0, -60)), (6.2, (0, 0, -20)), (DROP, (0, 0, -20), 'o'),
                 (DROP + 0.15, (8, 0, 0)), (9.2, (10, 6, 0)), (22, (10, 6, 0))]),
        arm1=Tr([(0, (-4, 0, 4)), (1.5, (-4, 0, 4)), (2.1, (28, 0, 10)), (2.95, (30, 0, 12)), (3.45, (-4, 0, 4)), (DROP + 0.1, (-4, 0, 4), 'o'), (DROP + 0.45, (150, 0, -32)), (9.85, (150, 0, -32)), (10.1, (168, 0, -18)), (22, (168, 0, -18))]),
        **{'arm-1': Tr([(0, (20, 0, -6)), (DROP + 0.1, (20, 0, -6), 'o'), (DROP + 0.45, (146, 0, 32)), (9.85, (146, 0, 32)), (10.1, (165, 0, 18)), (22, (165, 0, 18))])},
        leg1=Tr([(0, 0), (DROP, 0, 'o'), (DROP + 0.3, -10), (22, -10)]),
        **{'leg-1': Tr([(0, 0), (DROP, 0, 'o'), (DROP + 0.3, 12), (22, 12)])}))

    NH1 = Tr([(0, (-18, 0, 0)), (1.5, (-20, 0, 4)), (2.3, (-20, 0, 4), 'o'), (2.6, (-2, 0, -8)), (3.2, (0, 0, -12)), (3.5, (-14, 0, 0)), (5.15, (-18, 0, 0), 'o'), (5.45, (-4, 0, -6)), (5.9, (-2, 0, -10)), (6.4, (0, 0, -26)),
              (DROP, (0, 0, -26), 'o'), (DROP + 0.2, (6, 0, 30)), (9.8, (6, 0, 30))])
    NH2 = Tr([(9.8, (78, 0, 0)), (11.6, (78, 0, -6)), (12.2, (80, 0, 14)), (13.5, (80, 0, 18))])
    # ---- NOVA: reading (sitting) -> eyes to the window -> jolt -> prone under the table -> gone in the morning
    PT = Tr([(0, (70, 0, 12)), (1.3, (70, 0, 12)), (1.6, (84, 0, 26)), (1.8, (88, 0, 18)), (2.15, (84, 0, -14)), (2.5, (70, 0, 12)), (22, (70, 0, 12))])   # page turn
    def nloc(t):
        if t < 9.8: return NOVA_SIT if t < DROP + 0.15 else mix(NOVA_SIT, (NOVA_SIT[0], NOVA_SIT[1], -0.12), smooth((t - DROP - 0.15) / 0.2))
        if t < MORNING: return NOVA_PRONE
        return PARK
    animate_humanoid(nova, dict(
        loc=nloc,
        rotz=lambda t: 90.0 if t < 9.8 else 180.0,
        body=lambda t: ((-8, 0, 0) if t < DROP else mix((-8, 0, 0), (10, 0, -10), smooth((t - DROP) / 0.25))) if t < 9.8 else (-85, 0, 0),
        head=lambda t: (NH1(t) if t < 9.8 else NH2(t)),
        arm1=lambda t: (PT(t) if t < DROP else mix((70, 0, 12), (105, 0, 20), smooth((t - DROP) / 0.25))) if t < 9.8 else (164, 0, 6),
        **{'arm-1': lambda t: ((66, 0, -12) if t < DROP else mix((66, 0, -12), (110, 0, -20), smooth((t - DROP) / 0.25))) if t < 9.8 else (170, 0, -14)},
        leg1=lambda t: 88.0 if t < 9.8 else -84.0,
        **{'leg-1': lambda t: 88.0 if t < 9.8 else -86.0}))

    # ---- ROTWALKER at the window
    def zloc(t):
        if t < 3.5 or t >= DROP: return PARK
        return mix((3.2, 6.1, 0.0), Z_IN, 1 - (1 - clamp((t - 3.5) / 0.9)) ** 3)
    animate_humanoid(zom, dict(
        loc=zloc, rotz=lambda t: 180.0,
        body=lambda t: (-10, 0, 0),
        head=Tr([(0, (-6, 12, -10)), (4.4, (-6, 12, -10), 'o'), (4.9, (-4, -6, 4)), (8, (-4, -6, 4))]),
        arm1=lambda t: (34, 0, -4), **{'arm-1': lambda t: (26, 0, 6)},
        leg1=lambda t: 8.0, **{'leg-1': lambda t: -6.0}))
    return lily, nova, zom

SUN_DIR = Vector((-0.86, 0.05, -0.5)).normalized()
def morning_air():
    """dust motes drifting in the sunbeam from the door + a faint light shaft (morning only)"""
    rr = random.Random(81)
    mote = flat('mote', (1.0, 0.9, 0.7), 0.5, emit=6.0)
    groups = []
    for g in range(4):
        m = MB()
        for i in range(70):
            y0 = rr.uniform(0.05, 0.95); z0 = rr.uniform(0.15, 1.95)
            d = rr.uniform(0.2, z0 / 0.5 * 0.95)
            p = Vector((3.0, y0, z0)) + SUN_DIR * d
            if p.x < -2.6: continue
            sz = rr.uniform(0.008, 0.016)
            m.box(p.x, p.y, p.z, sz, sz, sz, mote)
        ob = m.build('motes%d' % g); groups.append(ob)
        ph = rr.uniform(0, 6.28); sp = rr.uniform(0.04, 0.09)
        bake_vec(ob, 'location', lambda t, ph=ph, sp=sp, g=g: (0.05 * math.sin(t * 0.7 + ph), 0.06 * math.sin(t * 0.5 + ph * 2) + (t - MORNING) * 0.02 * (1 if g % 2 else -1),
                                                              sp * math.sin(t * 0.9 + ph) - (t - MORNING) * 0.03) if t >= MORNING else PARK)
    # light shaft: door opening extruded along the sun direction, faint additive haze
    sm = bpy.data.materials.new('shaft'); sm.use_nodes = True; nt = sm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.88, 0.68, 1); em.inputs['Strength'].default_value = 1.0
    ad = nt.nodes.new('ShaderNodeAddShader'); lp = nt.nodes.new('ShaderNodeLightPath')
    mx_ = nt.nodes.new('ShaderNodeMixShader'); mx_.inputs['Fac'].default_value = 0.08
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(tr.outputs[0], mx_.inputs[1]); nt.links.new(ad.outputs[0], mx_.inputs[2])
    sw = nt.nodes.new('ShaderNodeMixShader')   # only camera rays see the haze; it never blocks/lights anything
    nt.links.new(lp.outputs['Is Camera Ray'], sw.inputs['Fac']); nt.links.new(tr.outputs[0], sw.inputs[1]); nt.links.new(mx_.outputs[0], sw.inputs[2])
    nt.links.new(sw.outputs[0], out.inputs['Surface'])
    try: sm.blend_method = 'BLEND'
    except Exception: pass
    a = [Vector((2.98, y, z)) for (y, z) in ((0.08, 0.05), (0.92, 0.05), (0.92, 1.95), (0.08, 1.95))]
    L_ = 4.2; b = [v + SUN_DIR * L_ for v in a]
    me = bpy.data.meshes.new('shaft'); me.from_pydata([tuple(v) for v in a + b], [], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    me.materials.append(sm); ob = bpy.data.objects.new('shaft', me); scene.collection.objects.link(ob)
    try: ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False
    except Exception: pass
    hide_when(ob, lambda t: MORNING <= t < 17.0)

def floor_crown():
    m = MB(); crown(m, z0=0.0, y_front=0.25)
    ob = m.build('crown_floor', loc=(1.55, 0.05, -0.025)); ob.rotation_euler = (0, 0, math.radians(35))
    hide_when(ob, lambda t: t >= MORNING)

# ------------------------------------------------------------ lights / world
def lights_world():
    w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    night, day = (0.014, 0.022, 0.055), (0.42, 0.62, 1.0)
    for i in range(3): bake(w.node_tree, 'nodes["Background"].inputs[0].default_value', i, lambda t, i=i: night[i] if t < MORNING else day[i], 'CONSTANT')
    bake(w.node_tree, 'nodes["Background"].inputs[1].default_value', 0, lambda t: 1.0 if t < MORNING else 1.4, 'CONSTANT')
    night_on = lambda t: t < MORNING
    # candle: warm key, flickers, shivers before the door, dies at the drop
    cl = light('candle', 'POINT', (FLAME_P[0], FLAME_P[1], FLAME_P[2] + 0.04), 40, (1.0, 0.58, 0.26), 0.12)
    def cflick(t):
        if t >= DROP: return 0.0
        base = 3.0 if t < 1.0 else 240.0
        sh = 0.55 if 6.5 < t < 8.0 else 0.16
        return base * (1 + sh * noise1(t * 2.2, 5, (3.1, 7.7, 13.3)))
    bake(cl.data, 'energy', 0, cflick)
    fl = MB(); fl.box(0, 0, 0.0, 0.03, 0.03, 0.07, FLAME); fl.box(0, 0, -0.02, 0.02, 0.02, 0.03, flat('flame_core', (1.0, 0.9, 0.6), 0.5, emit=80))
    flame = fl.build('flame', loc=FLAME_P)
    hide_when(flame, lambda t: t < DROP)
    bake(flame, 'scale', 2, lambda t: 1 + (0.5 if 6.5 < t < 8 else 0.15) * noise1(t * 3, 9, (5.1, 9.3, 17.0)))
    bake(flame, 'rotation_euler', 1, lambda t: math.radians((14 if 6.5 < t < 8 else 3) * noise1(t * 3, 10, (4.1, 8.3, 15.0))))
    # warm bounce from the candle onto the table area
    cb = light('candle_bounce', 'AREA', (0.0, 1.3, 2.6), 0, (1.0, 0.6, 0.3), 3.0); aim(cb, (0.0, 1.3, 0))
    bake(cb.data, 'energy', 0, lambda t: 380.0 if 1.0 <= t < DROP else 0.0, 'CONSTANT')
    # warm wall wash so the cabin interior never reads as a black void (candle 'bounce' off the walls)
    ww = light('warm_wash', 'AREA', (-0.5, 0.2, 2.55), 0, (1.0, 0.7, 0.45), 5.5); aim(ww, (-0.5, 0.2, 0))
    bake(ww.data, 'energy', 0, lambda t: 170.0 if 1.0 <= t < DROP else 0.0, 'CONSTANT')
    na = light('night_amb', 'AREA', (0.0, 0.5, 2.7), 0, (0.5, 0.62, 1.0), 6.0); aim(na, (0.0, 0.5, 0))
    bake(na.data, 'energy', 0, lambda t: (60.0 if t < 1.0 else 0.0) if t < 1.0 or t >= MORNING else (220.0 if t < DROP else 420.0), 'CONSTANT')
    # cool moon rim from the window side onto the characters (back light, separates heads from the walls)
    rim = light('moon_rim', 'AREA', (0.2, 3.7, 2.3), 0, (0.55, 0.7, 1.0), 1.2); aim(rim, (0.4, 1.4, 1.2))
    bake(rim.data, 'energy', 0, lambda t: 0.0 if t < 1.0 or t >= MORNING else 160.0, 'CONSTANT')
    # 3: spill from the cabin onto the Rotwalker's face at the window (else it is a backlit silhouette)
    zf = light('z_face', 'POINT', (1.0, 4.45, 1.55), 0, (1.0, 0.75, 0.5), 0.25)
    bake(zf.data, 'energy', 0, lambda t: 22.0 if 3.5 <= t < 5.0 else 0.0, 'CONSTANT')
    # 5b: rim light on the door lever so the turning handle reads
    hrim = light('handle_rim', 'SPOT', (2.45, 1.45, 1.55), 0, (0.75, 0.85, 1.0), 0.08); aim(hrim, (2.97, 0.82, 1.0))
    hrim.data.spot_size = math.radians(35); hrim.data.spot_blend = 0.4
    bake(hrim.data, 'energy', 0, lambda t: 90.0 if 7.2 <= t < DROP else 0.0, 'CONSTANT')
    hwarm = light('handle_warm', 'POINT', (2.55, 0.35, 0.75), 0, (1.0, 0.6, 0.3), 0.15)
    bake(hwarm.data, 'energy', 0, lambda t: 12.0 if 7.2 <= t < DROP else 0.0, 'CONSTANT')
    # 8a: soft cool bounce under the table onto Nova's face
    ut = light('under_table', 'POINT', (0.3, 0.55, 0.32), 0, (0.6, 0.72, 1.0), 0.3)
    bake(ut.data, 'energy', 0, lambda t: 14.0 if 10.5 <= t < 12.0 else 0.0, 'CONSTANT')
    # 8b: moonlit floor pool in the open doorway (the creature's legs silhouette against it)
    dp = light('door_pool', 'SPOT', (4.4, 0.5, 2.2), 0, (0.5, 0.65, 1.0), 0.3); aim(dp, (2.4, 0.45, 0.0))
    dp.data.spot_size = math.radians(70); dp.data.spot_blend = 0.6
    bake(dp.data, 'energy', 0, lambda t: 900.0 if 12.0 <= t < MORNING else 0.0, 'CONSTANT')
    # moonlight: cold area light outside the window + through the door after the drop
    mw = light('moon_window', 'AREA', (1.0, 6.6, 2.7), 0, (0.45, 0.62, 1.0), 2.4); aim(mw, (0.4, 1.6, 0.6))
    bake(mw.data, 'energy', 0, lambda t: 1400.0 if night_on(t) else 0.0, 'CONSTANT')
    md = light('moon_door', 'AREA', (5.8, 0.4, 2.4), 0, (0.45, 0.62, 1.0), 1.6); aim(md, (0.5, 1.2, 0.3))
    bake(md.data, 'energy', 0, lambda t: 2600.0 if night_on(t) else 0.0, 'CONSTANT')
    moon = light('moon_sun', 'SUN', (0, 0, 30), 0.6, (0.5, 0.65, 1.0)); moon.rotation_euler = (math.radians(50), 0, math.radians(200))
    bake(moon.data, 'energy', 0, lambda t: 0.6 if night_on(t) else 0.0, 'CONSTANT')
    # red flash at the drop (door) - more in post
    rf = light('red_flash', 'POINT', (2.0, 0.4, 1.6), 0, (1.0, 0.05, 0.03), 0.4)
    bake(rf.data, 'energy', 0, lambda t: (400.0 if DROP <= t < DROP + 0.1 else (250.0 if 8.5 <= t < 8.6 else 0.0)), 'CONSTANT')
    # morning sun through the door/window + soft sky fill
    sun = light('sun', 'SUN', (0, 0, 30), 0, (1.0, 0.9, 0.75)); sun.data.angle = math.radians(1.5)
    sun.rotation_euler = Vector((-0.86, 0.05, -0.5)).to_track_quat('-Z', 'Y').to_euler()
    bake(sun.data, 'energy', 0, lambda t: 0.0 if night_on(t) else 5.5, 'CONSTANT')
    dfill = light('day_fill', 'AREA', (0.0, 0.5, 2.7), 0, (1.0, 0.92, 0.8), 5.0); aim(dfill, (0.0, 0.5, 0.0))
    bake(dfill.data, 'energy', 0, lambda t: 0.0 if night_on(t) else 900.0, 'CONSTANT')
    # morning roof shot: warm bounce from below/front so the cat and the roof edge read against the sky
    rf2 = light('roof_fill', 'AREA', (0.6, -6.0, 7.2), 0, (1.0, 0.85, 0.7), 2.5); aim(rf2, (0.0, -3.7, 8.3))
    bake(rf2.data, 'energy', 0, lambda t: 260.0 if t >= 17.0 else 0.0, 'CONSTANT')
    # HOOK: candle-from-below flicker on the face, red flash on f6
    hk = light('hook_key', 'POINT', (-0.3, -1.72, 0.48), 0, (1.0, 0.5, 0.2), 0.05)
    def hook_e(t):
        if t >= 1.0: return 0.0
        u = clamp((t - 0.03) / 0.12)
        return 16.0 * u * (1 + 0.35 * noise1(t * 4, 77, (6.1, 11.3, 17.9)))
    bake(hk.data, 'energy', 0, hook_e)
    hr = light('hook_red', 'POINT', (-0.75, -1.55, 0.95), 0, (1.0, 0.03, 0.02), 0.2)
    bake(hr.data, 'energy', 0, lambda t: 60.0 if F(t) in (6, 7) else (20.0 if F(t) == 8 else 0.0), 'CONSTANT')

# ------------------------------------------------------------ cameras: one per shot (t0, t1, cam fn, target fn, lens, roll, shake, still, fill)
def L2(a, b, e='s'):
    a, b = Vector(a), Vector(b)
    def f(u, t):
        k = {'s': smooth(u), 'l': u, 'o': 1 - (1 - u) ** 3, 'i': u ** 3}[e]
        return a.lerp(b, k)
    return f

def nova_face(t):
    # head centre of seated Nova (faces -X)
    return Vector((NOVA_SIT[0], NOVA_SIT[1], NOVA_SIT[2] + 1.5 + 0.25))

LILY_HEAD = Vector((LILY_P[0], LILY_P[1], 1.75))
STILL_8B = 12.6
_ld = math.radians(LILY_ROT + 65); LILY_FWD = Vector((-math.sin(_ld), math.cos(_ld), 0))
CAT_EYE = Vector((CAT_ROOF[0] - 0.065, CAT_ROOF[1] - 0.24 - 0.168, CAT_ROOF[2] + 0.32 + 0.08))

def grin_cam(off_fwd, off_side, off_up):
    def f(u, t):
        h = g_head_world(t); fw = g_fwd(t); sd = Vector((-fw.y, fw.x, 0))
        c = h + fw * off_fwd + sd * off_side + Vector((0, 0, off_up))
        c.x = clamp(c.x, -2.8, 2.8); c.y = clamp(c.y, -2.8, 3.8)       # stay inside the cabin walls
        return c
    return f
def grin_tgt(u, t): return g_head_world(t) + Vector((0, 0, -0.02))

SHOTS = [
    # 1 HOOK: grin snaps in out of darkness inches from the lens
    dict(n='01_hook', t0=0.0, t1=1.0, cam=L2((-0.47, -1.78, 0.80), (-0.48, -1.74, 0.79)), tgt=L2((-0.5, -1.25, 0.76), (-0.5, -1.25, 0.77)),
         lens=(24, 27), roll=-6, shake=0.004, still=0.4, fill=(3.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 2 cabin master: Nova reading by the candle (right), Lily at the window (back left), cat asleep on the crate
    dict(n='02_cabin', t0=1.0, t1=3.5, cam=L2((-1.7, -1.3, 1.5), (-1.55, -1.08, 1.45)), tgt=L2((0.55, 2.3, 1.2), (0.55, 2.3, 1.2)),
         lens=(21, 22), roll=0, shake=0.003, still=2.0, fill=(80.0, (0.55, 0.65, 1.0)), fstop=5.6),
    # 3 window: rain behind the glass, two glowing eyes slide in (the muntin splits them)
    dict(n='03_window', t0=3.5, t1=5.0, cam=L2((1.25, 2.15, 1.6), (1.2, 2.5, 1.62)), tgt=L2((1.0, 5.7, 1.7), (1.0, 5.7, 1.72)),
         lens=(28, 32), roll=2, shake=0.003, still=4.6, fill=(22.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 4 slow push on Nova's face, eyes slide to the window, the cat wakes behind her (ears up)
    dict(n='04_nova_push', t0=5.0, t1=6.5, cam=L2((-0.78, 0.72, 1.62), (-0.36, 0.86, 1.6), 'l'), tgt=L2((0.76, 1.3, 1.45), (0.76, 1.3, 1.48)),
         lens=(32, 36), roll=0, shake=0.002, still=6.0, fill=(26.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 5a candle flame shivers (near silence)
    dict(n='05a_candle', t0=6.5, t1=7.2, cam=L2((-0.85, 0.55, 1.18), (-0.8, 0.62, 1.17)), tgt=L2((CANDLE[0], CANDLE[1], TOP_Z + 0.16), (CANDLE[0], CANDLE[1], TOP_Z + 0.17)),
         lens=(48, 52), roll=0, shake=0.001, still=6.9, fill=(0.0, (0.55, 0.65, 1.0)), fstop=2.0),
    # 5b door handle slowly turns
    dict(n='05b_handle', t0=7.2, t1=8.0, cam=L2((2.25, 0.35, 1.05), (2.4, 0.42, 1.03), 'l'), tgt=L2((2.97, 0.8, 0.95), (2.97, 0.8, 0.96)),
         lens=(30, 34), roll=-3, shake=0.002, still=7.75, fill=(50.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 6 DROP: door bursts, grinner crawls in low and fast
    dict(n='06_drop', t0=8.0, t1=8.5, cam=L2((0.9, 0.05, 0.32), (0.75, 0.05, 0.3)), tgt=L2((3.0, 0.55, 0.62), (2.6, 0.5, 0.5)),
         lens=(17, 17), roll=4, shake=0.05, still=8.32, fill=(30.0, (0.55, 0.65, 1.0)), fstop=5.6),
    # 7a Lily screams (close-up)
    dict(n='07a_lily_scream', t0=8.5, t1=9.2, cam=L2(LILY_HEAD + LILY_FWD * 1.35 + Vector((0, 0, -0.05)), LILY_HEAD + LILY_FWD * 1.15 + Vector((0, 0, -0.04))),
         tgt=L2(LILY_HEAD + Vector((0, 0, -0.08)), LILY_HEAD + Vector((0, 0, -0.08))), lens=(32, 34), roll=5, shake=0.02, still=8.85, fill=(30.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 7b grin close-up while it charges
    dict(n='07b_grin_cu', t0=9.2, t1=9.8, cam=grin_cam(0.5, -0.42, 0.1), tgt=grin_tgt, lens=(30, 30), roll=-12, shake=0.02, still=9.5, fill=(22.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 7c dutch wide: the pounce, Nova already under the table
    dict(n='07c_dutch', t0=9.8, t1=10.5, cam=L2((2.5, -1.3, 2.3), (2.35, -1.15, 2.25)), tgt=L2((0.2, 2.6, 0.8), (0.15, 2.65, 0.78)),
         lens=(18, 19), roll=-18, shake=0.04, still=10.15, fill=(90.0, (0.55, 0.65, 1.0)), fstop=5.6),
    # 8a Nova hides under the table, flashlight, peeking
    dict(n='08a_hide', t0=10.5, t1=12.0, cam=L2((0.15, -0.75, 0.42), (0.12, -0.55, 0.42), 'l'), tgt=L2((0.0, 1.05, 0.42), (0.0, 1.05, 0.42)),
         lens=(30, 33), roll=0, shake=0.004, still=11.3, fill=(70.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 8b its legs pass by the table, blood drops on the floor
    # (low floor-level by Nova's chair, looking at the moonlit open door: the legs pass and it walks out - no black frames)
    dict(n='08b_legs', t0=12.0, t1=13.5, cam=L2((1.5, 1.62, 0.26), (1.55, 1.55, 0.28)), tgt=L2((2.3, 0.3, 0.38), (3.3, 0.5, 0.6)),
         lens=(19, 21), roll=0, shake=0.006, still=STILL_8B, fill=(35.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 9 morning: sunlit, door hanging, empty, smears, crown on the floor
    # crane/arc: starts low on the crown + smears, rises and swings to the creaking door in the sunbeam
    dict(n='09_morning', t0=13.5, t1=17.0, cam=lambda u, t: Vector((-1.95, -0.25, 0.7)).lerp(Vector((-1.35, 1.05, 1.6)), 1 - (1 - u) ** 2) + Vector((0.35 * math.sin(u * math.pi), 0, 0)),
         tgt=lambda u, t: Vector((1.55, 0.1, 0.05)).lerp(Vector((2.9, 0.55, 0.95)), smooth(u)),
         lens=(18, 23), roll=0, shake=0.002, still=15.0, fill=(0.0, (1.0, 0.9, 0.8)), fstop=5.6),
    # 10 exterior: the cat on the roof turns to camera, eyes glint
    dict(n='10_roof_cat', t0=17.0, t1=20.0, cam=L2((0.75, -5.5, 7.65), (0.55, -5.15, 7.85)), tgt=L2((0.0, -3.8, 8.25), (0.0, -3.82, 8.3)),
         lens=(46, 52), roll=0, shake=0.002, still=18.8, fill=(60.0, (1.0, 0.9, 0.8)), fstop=4.0),
    # 11 loop tail: push into the cat's eye -> pupil -> black (matches the dark opening of shot 1)
    dict(n='11_loop', t0=20.0, t1=22.0, cam=L2((CAT_EYE.x + 0.12, CAT_EYE.y - 0.75, CAT_EYE.z + 0.05), (CAT_EYE.x, CAT_EYE.y - 0.045, CAT_EYE.z), 'i'),
         tgt=L2(CAT_EYE + Vector((0, 0, 0.0)), CAT_EYE), lens=(40, 70), roll=0, shake=0.0015, still=21.0, fill=(6.0, (1.0, 0.9, 0.8)), fstop=2.8),
]

def build_cameras():
    cams = []
    for i, s in enumerate(SHOTS):
        cd = bpy.data.cameras.new('CAM_' + s['n']); cd.clip_start = 0.004; cd.clip_end = 300
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36
        cam = bpy.data.objects.new('CAM_' + s['n'], cd); scene.collection.objects.link(cam); cam.rotation_mode = 'QUATERNION'
        cd.dof.use_dof = True; cd.dof.aperture_fstop = s['fstop']
        f0, f1 = F(s['t0']), F(s['t1'])
        fr = list(range(max(1, f0 - 1), min(NF, f1 + 1) + 1))
        prev = [None]; cache = {}
        def state(t, s=s, i=i):
            if t in cache: return cache[t]
            u = clamp((t - s['t0']) / (s['t1'] - s['t0']))
            p = s['cam'](u, t); q = s['tgt'](u, t)
            d = (q - p).length; k = max(0.3, d * 0.3)
            sh = s['shake']
            if s['n'] in ('06_drop',) and t < DROP + 0.3: sh *= 1 + 3 * math.exp(-(t - DROP) * 12)
            q2 = q + Vector((noise1(t, i * 7 + 1, (1.1, 2.7, 7.3)), noise1(t, i * 7 + 2, (1.3, 3.1, 6.7)), 0.7 * noise1(t, i * 7 + 3, (0.9, 2.3, 8.1)))) * sh * k * 4
            quat = (q2 - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(s['roll']))
            if prev[0] is not None and prev[0].dot(quat) < 0: quat.negate()
            prev[0] = quat
            lens = s['lens'][0] + (s['lens'][1] - s['lens'][0]) * (u ** 3 if s['n'] == '11_loop' else smooth(u))
            cache[t] = (p, quat, lens, d); return cache[t]
        for f in fr: state(T(f))
        for j in range(3): bake(cam, 'location', j, lambda t, j=j: cache[t][0][j], frames=fr)
        for j in range(4): bake(cam, 'rotation_quaternion', j, lambda t, j=j: cache[t][1][j], frames=fr)
        bake(cd, 'lens', 0, lambda t: cache[t][2], frames=fr)
        bake(cd, 'dof.focus_distance', 0, lambda t: cache[t][3], frames=fr)
        e, col = s['fill']
        fl = light('FILL_' + s['n'], 'POINT', (0.25, 0.3, 0.05), 0, col, 0.4); fl.parent = cam
        bake(fl.data, 'energy', 0, lambda t, s=s, e=e: e if s['t0'] <= t < s['t1'] else 0.0, 'CONSTANT')
        m = scene.timeline_markers.new('S_' + s['n'], frame=f0); m.camera = cam
        cams.append(cam)
    scene.camera = cams[0]
    return cams

# ------------------------------------------------------------ compositor / render
def setup_compositor():
    scene.use_nodes = True; nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 0.9; gl.size = 8; gl.mix = -0.55
    cc = nt.nodes.new('CompositorNodeColorCorrection'); cc.master_saturation = 1.12; cc.master_contrast = 1.05
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.006
    out = nt.nodes.new('CompositorNodeComposite'); L = nt.links
    L.new(rl.outputs['Image'], gl.inputs['Image']); L.new(gl.outputs[0], cc.inputs['Image'])
    L.new(cc.outputs['Image'], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])

def setup_render():
    r = scene.render; r.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'
    q = {'preview': (540, 960, 48), 'draft': (360, 640, 16), 'full': (720, 1280, 40), 'native': (1080, 1920, 48)}[opts.mode]
    r.resolution_x, r.resolution_y, cy.samples = q; r.resolution_percentage = 100
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 5; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 12
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.light_tree = True
    r.use_motion_blur = opts.mode != 'preview'; r.motion_blur_shutter = 0.5
    r.fps = FPS; r.use_persistent_data = True
    scene.frame_start, scene.frame_end = 1, NF
    vs = scene.view_settings
    try: vs.view_transform = 'AgX'
    except Exception: pass
    for lk in ('AgX - Base Contrast', 'Medium Contrast', 'None'):   # softer toe than Medium High: no crushed blacks
        try: vs.look = lk; break
        except Exception: pass
    # per-shot exposure (night interior is lifted, morning held back)
    EXPO = {'01_hook': 1.1, '02_cabin': 0.75, '03_window': 0.2, '04_nova_push': 0.45, '05a_candle': -1.4, '05b_handle': 0.7, '06_drop': -0.5,
            '07a_lily_scream': 0.6, '07b_grin_cu': 0.5, '07c_dutch': 0.9, '08a_hide': 1.0, '08b_legs': 0.6, '09_morning': 0.8,
            '10_roof_cat': 0.1, '11_loop': 0.0}
    def ex(t):
        cur = SHOTS[0]
        for s in SHOTS:
            if s['t0'] <= t: cur = s
        return EXPO.get(cur['n'], 1.0) + opts.exposure
    bake(scene, 'view_settings.exposure', 0, ex, 'CONSTANT')
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'

# ------------------------------------------------------------ main
def main():
    build_set(); build_door(); splinters(); rain()
    # blocky blood: drops along the creature's exit path (from 11 s), smears + drag in the morning
    decal('drop1', (0.2, 0.25, 0.006), 0.35, 11, 0.4, visible=lambda t: t >= 11.6)
    decal('drop2', (0.9, 0.3, 0.006), 0.28, 12, 1.2, visible=lambda t: t >= 12.2)
    decal('drop3', (1.6, 0.35, 0.006), 0.4, 13, 2.2, visible=lambda t: t >= 12.8)
    decal('smear1', (-0.1, 3.0, 0.007), 1.3, 14, 0.6, visible=lambda t: t >= MORNING)
    decal('smear2', (-1.3, 1.2, 0.007), 1.2, 15, 1.9, smear=True, visible=lambda t: t >= MORNING)
    decal('smear3', (2.3, 0.45, 0.007), 1.2, 16, 0.1, smear=True, visible=lambda t: t >= MORNING)
    decal('smear_wall', (2.99, 1.55, 1.15), 0.7, 17, 0.0, visible=lambda t: t >= MORNING).rotation_euler = (0, math.radians(-90), 0)
    floor_crown(); morning_air()
    lily, nova, zom = build_cast()
    groot, gpiv = build_grinner(); animate_grinner(groot, gpiv)
    cat = Cat(); cat.build(); cat.animate()
    lights_world()
    cams = build_cameras()
    setup_compositor(); setup_render()
    os.makedirs(opts.out, exist_ok=True); outdir = os.path.abspath(opts.out)
    def cam_for(f):
        t = T(f); best = 0
        for i, s in enumerate(SHOTS):
            if s['t0'] <= t + 1e-6: best = i
        return cams[best]
    if opts.frames:
        allf = [int(x) for x in opts.frames.split(',')]; mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'preview':
        allf = [F(s['still']) for s in SHOTS]; mine = allf[opts.shard::opts.shards]
    else:
        allf = list(ALLF)
        if opts.half in ('0', '1'):
            h = len(allf) // 2; allf = allf[:h] if opts.half == '0' else allf[h:]
        n = len(allf); a = n * opts.shard // opts.shards; b = n * (opts.shard + 1) // opts.shards
        mine = allf[a:b]
    print('SHARD', opts.shard, 'frames', len(mine), mine[:3], mine[-2:], flush=True)
    names = {F(s['still']): s['n'] for s in SHOTS}
    for f in mine:
        t0 = time.time(); scene.frame_set(f); scene.camera = cam_for(f)
        fn = ('f_%05d_%s.png' % (f, names.get(f, ''))) if opts.mode == 'preview' and not opts.frames else 'f_%05d.png' % f
        scene.render.filepath = os.path.join(outdir, fn)
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, scene.camera.name, '%.1fs' % (time.time() - t0), flush=True)
    bad = [f for f in mine if not any(n.startswith('f_%05d' % f) and os.path.getsize(os.path.join(outdir, n)) > 1024 for n in os.listdir(outdir))]
    print('CHECK shard', opts.shard, 'expected', len(mine), 'bad', bad, flush=True)
    if bad: raise SystemExit('missing/empty frames: %s' % bad)

main()
