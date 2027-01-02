# EPISODE 2 - "HE LET IT IN" v6 = v5 REBUILT WITH THE EP3 LOOK (ep2r/): same story, time map, acting, cameras and audio;
# new: GRINNER v8 (shared/grinner_geo.py, painted matte skin with baked cavity dirt), 64x64 pixel skin atlases for LILY and NOVA
# (shared/pixtex.py), 16x16 pixel textures on every block / prop (no flat surfaces bigger than one pixel), Nova's modelled
# textured red high-tops, textured cat, EP3 grade (AgX base contrast, cool lift / warm gain, no crushed blacks, no gamma lift).
# v5 header: EPISODE 2 - "THE CAT CAME BACK" v5 - 30 s vertical (9:16) at a REAL 60 fps, Minecraft-style horror short, 100% code (Blender bpy).
# v5: the v4 22 s story timeline ("source time" s) is re-timed onto 30 s of output time (tau) by the TMAP time map; new
# beats (cat watching, Lily at the window, the cat-grinner look, the cat's crouch, the grinner peering under the table)
# are holds in source time with their own motion driven by the real clock RT(). Rain, shake, drips, flicker and exposure
# run on the real clock so nothing reads as accidental slow motion. Creature = GRINNER v7 (smooth mustard, subdivided).
# Usage: blender -b -P ep2/film.py -- --mode preview|draft|full|native --shard 0 --shards 6 --out out [--frames 1,2] [--half all|0|1]
# v4: ONE monster (the GRINNER v6, ep2/grinner_geo.py: faceted emaciated olive-green humanoid on a joint rig),
# blocky-cube blood pass, the cat opens the door. --mode lookdev renders the creature alone (4 stills).
# Reuses the EP2 look-dev library (pixel textures, materials, humanoid rig, LILY / NOVA, blocky blood decals)
# and the cat from EP1. Creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0.
import bpy, bmesh, math, random, sys, os, argparse, time
from mathutils import Vector, Quaternion, Euler, Matrix
_HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1])) if '-P' in sys.argv else os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, '..', 'shared'))
import grinner_geo as GG          # GRINNER v8 (shared copy of ep3/grinner_geo.py)
import pixtex as PT               # shared pixel textures + skin atlases
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--mode', default='preview'); ap.add_argument('--shard', type=int, default=0)
ap.add_argument('--shards', type=int, default=1); ap.add_argument('--out', default='out')
ap.add_argument('--frames', default=''); ap.add_argument('--half', default='all')
ap.add_argument('--exposure', type=float, default=0.0)
ap.add_argument('--samples', type=int, default=0)
opts = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
RND = random.Random(7)
P = 1 / 16.0
FPS = 60
DURATION = 30.0
NF = int(DURATION * FPS)          # 1800 (real 60 fps)
DROP = 8.0                        # source-time constants (v4 timeline)
MORNING = 13.5
# ---- time map: output time tau (s) -> source time s (v4 timeline). Flat segments are holds (new beats).
TMAP = [(0.0, 0.0), (1.0, 1.0), (3.9, 3.45), (5.0, 3.5), (5.9, 3.78), (6.04, 3.92), (6.3, 4.16), (7.0, 5.0), (8.0, 6.0), (11.0, 6.0),
        (12.0, 7.2), (12.4, 7.2), (12.7, 7.5), (13.5, 8.0), (14.0, 8.5), (15.0, 9.2), (15.7, 9.8), (15.9, 9.95), (17.6, 10.9), (18.6, 11.3),
        (21.2, 11.3), (21.8, 12.0), (23.0, 13.5), (25.5, 17.0), (28.5, 20.0), (30.0, 22.0)]
def SRC(tau):
    if tau <= 0: return 0.0
    for (t0, s0), (t1, s1) in zip(TMAP, TMAP[1:]):
        if tau < t1: return s0 + (s1 - s0) * (tau - t0) / (t1 - t0)
    return TMAP[-1][1] + (tau - TMAP[-1][0])
def TAU_OF(sv):
    """first output time at which source time reaches sv"""
    if sv <= 0: return sv
    for (t0, s0), (t1, s1) in zip(TMAP, TMAP[1:]):
        if s0 <= sv <= s1 and s1 > s0: return t0 + (t1 - t0) * (sv - s0) / (s1 - s0)
    return TMAP[-1][0] + (sv - TMAP[-1][1])
CTX = {'tau': 0.0, 'f': None}
def RT(): return CTX['tau']                        # real (output) clock of the frame being baked
def since(sv): return max(0.0, RT() - TAU_OF(sv))  # real seconds since source time sv was reached
BEATS = [('catwatch', 3.9, 5.0), ('lilywin', 8.0, 9.0), ('look', 9.0, 11.0), ('crouch', 12.0, 12.4), ('peer', 18.6, 21.2)]
def BEAT(tau=None):
    tau = RT() if tau is None else tau
    for n_, a_, b_ in BEATS:
        if a_ <= tau < b_: return n_
    return None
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
def bake(idb, path, idx, fn, interp='LINEAR', frames=None, real=False):
    """write one key per output frame from fn(source time) (fn(real time) with real=True); CTX holds the real clock"""
    frames = frames or ALLF
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None: ad.action = bpy.data.actions.new(idb.name + '_act')
    fc = ad.action.fcurves.find(path, index=max(0, idx))
    if fc is None: fc = ad.action.fcurves.new(path, index=max(0, idx))
    n0 = len(fc.keyframe_points)
    fc.keyframe_points.add(len(frames))
    co = []
    for f in frames:
        CTX['tau'] = T(f); CTX['f'] = f
        co += [float(f), float(fn(T(f) if real else SRC(T(f))))]
    CTX['f'] = None
    kps = fc.keyframe_points
    for j, f in enumerate(frames):
        kp = kps[n0 + j]; kp.co = (co[2 * j], co[2 * j + 1]); kp.interpolation = interp
    fc.update()

def bake_vec(ob, path, fn, n=3, interp='LINEAR', frames=None, deg=False, real=False):
    cache = {}
    def comp(i):
        def g(t):
            k = CTX['f']
            if k not in cache: cache[k] = fn(t)
            v = cache[k][i]
            return math.radians(v) if deg else v
        return g
    for i in range(n): bake(ob, path, i, comp(i), interp, frames, real)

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
def tex_splat(n=48, seed=1, smear=False, deep=False):
    rr = random.Random(seed); blobs = [(n / 2, n / 2, n * 0.22)]
    for _ in range(14):
        a = rr.uniform(0, 6.28); d = rr.uniform(n * 0.18, n * 0.46)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(1.0, 3.2)))
    for _ in range(5):
        a = rr.uniform(0, 6.28); d = rr.uniform(0, n * 0.2)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(4, 7)))
    if smear:   # long drag streak (stylised, blocky)
        for i in range(10): blobs.append((n * 0.1 + i * n * 0.08, n / 2 + rr.uniform(-2, 2), rr.uniform(3, 5)))
    red, dk = (srgb('#7e0000'), srgb('#330000')) if deep else (srgb('#8a0b0b'), srgb('#420404'))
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

IMGS = {}
def img_from(name, arr):
    if name in IMGS: return IMGS[name]
    h, w = arr.shape[:2]
    img = bpy.data.images.new('px_' + name, w, h, alpha=True)
    try: img.colorspace_settings.name = 'sRGB'
    except Exception: pass
    img.pixels.foreach_set(np.ascontiguousarray(np.flipud(arr), dtype=np.float32).ravel())
    img.pack(); IMGS[name] = img; return img

def _principled(m):
    return m.node_tree.nodes['Principled BSDF']
def mat_px(name, tilename=None, arr=None, rough=0.8, bump=0.3, scale=1.0, alpha=False, wet=0.0, spec=0.45, uv=False, emit=0.0):
    """pixel material: box projection in object coordinates, 1 tile per 1/scale m (16 px per m at scale 1 = Minecraft
    density), closest filtering. wet lowers roughness (rainy night). uv=True maps by the mesh UVs (skin atlases)."""
    if name in MATS: return MATS[name]
    img = img_from(tilename or name, arr if arr is not None else PT.tile(tilename or name))
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = _principled(m)
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'; it.extension = 'REPEAT'
    if uv:
        uvn = nt.nodes.new('ShaderNodeUVMap'); L.new(uvn.outputs['UV'], it.inputs['Vector'])
    else:
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
        it.projection = 'BOX'; it.projection_blend = 0.0
        L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], it.inputs['Vector'])
    L.new(it.outputs['Color'], b.inputs['Base Color'])
    if alpha: L.new(it.outputs['Alpha'], b.inputs['Alpha'])
    if bump > 0:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); L.new(it.outputs['Color'], bw.inputs['Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        L.new(bw.outputs['Val'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = max(0.05, rough - wet)
    try: b.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if emit:
        L.new(it.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

def bake_emission(mat, fn):
    b = mat.node_tree.nodes['Principled BSDF']
    try: idx = [i.name for i in b.inputs].index('Emission Strength')
    except ValueError: idx = 27
    bake(mat.node_tree, 'nodes["Principled BSDF"].inputs[%d].default_value' % idx, 0, fn)

# ------------------------------------------------------------ mesh helpers
class MB:
    def __init__(self): self.v, self.f, self.mi, self.mats, self.uv = [], [], [], [], []
    def _mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def box(self, cx, cy, cz, sx, sy, sz, m, top=None, bottom=None):
        """axis box; m for the sides, optional top/bottom materials (grass block)"""
        hx, hy, hz = sx / 2, sy / 2, sz / 2; b = len(self.v)
        for dx, dy, dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)):
            self.v.append((cx + dx * hx, cy + dy * hy, cz + dz * hz))
        for k, q in enumerate(((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))):
            mm = bottom if (k == 0 and bottom) else top if (k == 1 and top) else m
            self.f.append(tuple(b + j for j in q)); self.mi.append(self._mat(mm)); self.uv.append(None)
    def rbox(self, c, s, m, rot=(0, 0, 0)):
        """rotated box (Euler XYZ deg) about its centre"""
        R = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix() if hasattr(Euler, 'to_matrix') else None
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2; b = len(self.v)
        for dx, dy, dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)):
            p = Vector((dx * hx, dy * hy, dz * hz))
            if R is not None: p = R @ p
            self.v.append((c[0] + p[0], c[1] + p[1], c[2] + p[2]))
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.f.append(tuple(b + j for j in q)); self.mi.append(self._mat(m)); self.uv.append(None)
    def ubox(self, cx, cy, cz, sx, sy, sz, m, rects, tex=64):
        """box whose six faces are UV-mapped to rectangles (u, v, w, h in px, top-left origin) of a tex x tex atlas.
        Faces: front +Y, back -Y, right +X, left -X, top +Z, bottom -Z (characters face +Y, their right is +X)."""
        FACES = {'front': ((0, 1, 0), (0, 0, 1)), 'back': ((0, -1, 0), (0, 0, 1)), 'right': ((1, 0, 0), (0, 0, 1)),
                 'left': ((-1, 0, 0), (0, 0, 1)), 'top': ((0, 0, 1), (0, -1, 0)), 'bottom': ((0, 0, -1), (0, -1, 0))}
        h = (sx / 2, sy / 2, sz / 2); mi = self._mat(m)
        for fn, (n, up) in FACES.items():
            r = (up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0])   # viewer right = up x n
            hn = sum(abs(n[i]) * h[i] for i in range(3)); hr = sum(abs(r[i]) * h[i] for i in range(3)); hu = sum(abs(up[i]) * h[i] for i in range(3))
            b = len(self.v); corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            for (a, c) in corners:
                self.v.append(tuple((cx, cy, cz)[i] + n[i] * hn + r[i] * a * hr + up[i] * c * hu for i in range(3)))
            u, v, w, hh = rects[fn]
            uvs = [((u + (a + 1) / 2 * w) / tex, 1 - (v + (1 - (c + 1) / 2) * hh) / tex) for (a, c) in corners]
            self.f.append((b, b + 1, b + 2, b + 3)); self.mi.append(mi); self.uv.append(uvs)
    def build(self, name, parent=None, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        for m in self.mats: me.materials.append(m)
        if self.mi: me.polygons.foreach_set('material_index', self.mi)
        if any(u is not None for u in self.uv):
            ul = me.uv_layers.new(name='UVMap'); flat_uv = []
            for f, u in zip(self.f, self.uv):
                flat_uv += [c for p in (u if u is not None else [(0, 0)] * len(f)) for c in p]
            ul.data.foreach_set('uv', flat_uv)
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
def humanoid(name, atlas_arr, slim=False, extras=None):
    SK = mat_px('skin_' + name, arr=atlas_arr, rough=0.6, bump=0.08, uv=True)
    R = lambda part: PT.face_rects(part)
    aw = 3 * P if slim else 4 * P
    root = empty(name, PARK)
    body = empty(name + '_body', (0, 0, 0.75), root)
    t = MB(); t.ubox(0, 0, 0.375, 0.5, 0.25, 0.75, SK, R('body'))
    parts = {'root': root, 'body': body, 'torso': t, 'skin': SK}
    for side in (-1, 1):
        lg = empty(name + '_leg%d' % side, (side * 0.125, 0, 0.75), root)
        m = MB(); m.ubox(0, 0, -0.375, 0.25, 0.25, 0.75, SK, R('leg'))
        parts['legm%d' % side] = m; parts['leg%d' % side] = lg
        ar = empty(name + '_arm%d' % side, (side * (0.25 + aw / 2), 0, 0.65), body)
        a = MB(); a.ubox(0, 0, -0.275, aw, 0.25, 0.75, SK, R('arm_slim' if slim else 'arm'))
        parts['armm%d' % side] = a; parts['arm%d' % side] = ar
    hd = empty(name + '_head', (0, 0, 0.75), body)
    h = MB(); h.ubox(0, 0, 0.25, 0.5, 0.5, 0.5, SK, R('head'))
    parts['head'] = hd; parts['headm'] = h
    if extras: extras(parts)
    obs = []
    for k in list(parts):
        if k.startswith(('legm', 'armm')):
            obs.append(parts[k].build(name + '_' + k, parts[k.replace('m', '', 1)]))
    obs.append(h.build(name + '_headmesh', hd)); obs.append(t.build(name + '_torso', body))
    parts['objs'] = obs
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
# EP3 look: every surface bigger than one skin pixel is a 16x16 pixel tile (shared/pixtex.py); single-pixel face
# features (eyes, brows, freckles, scream mouth) stay one-colour pixels, exactly as on a skin.
# (skin lives in the 64x64 atlases: no separate skin tile materials, so the 'skin_<name>' atlas names stay unique)
AUBURN = mat_px('hair_auburn', rough=0.5, bump=0.35)
AUBURN_LT = mat_px('hair_auburn_lt', rough=0.5, bump=0.35)
TEALBK = mat_px('hair_tealblack', rough=0.55, bump=0.3)
HAIR_N = TEALBK
HOODIE = mat_px('hoodie_px', arr=PT.hair(80, ('#0b5c59', '#0e716d', '#118a85', '#1a9c96'), streak=False), rough=0.9, bump=0.3)
OLIVE = mat_px('olive_px', arr=PT.hair(81, ('#3a4020', '#4a5228', '#5b6331', '#6b743b'), streak=False), rough=0.85, bump=0.35)
DKMETAL = mat_px('dark_metal', rough=0.35, bump=0.25, scale=6.0)
_principled(DKMETAL).inputs['Metallic'].default_value = 0.6
GLOVE = flat('glove', srgb('#0d0d0d'), 0.5)
SILVER = flat('silver', (0.55, 0.56, 0.58), 0.55, metallic=0.4)     # 1-pixel pins
CREAM = flat('cream', srgb('#efe3c4'), 0.7)
WHITE = flat('eyew', (0.85, 0.85, 0.85), 0.3)
GREEN_E = flat('green_e', srgb('#2f8f4e'), 0.25)
AMBER_E = flat('amber_e', srgb('#c98a1c'), 0.25)
FRECK = flat('freckle', srgb('#b07a55'), 0.6)
MOUTH = flat('mouthp', srgb('#9c4a44'), 0.5)
BROW_A = flat('brow_a', srgb('#5a240d'), 0.6)
BROW_N = flat('brow_n', srgb('#0a1414'), 0.6)
BLUEF = mat_px('cornflower', rough=0.5, bump=0.1, scale=6.0); BERRY = mat_px('berry', rough=0.25, bump=0.05, scale=6.0)
TWIG = mat_px('twig', rough=0.8, bump=0.3, scale=4.0)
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
    # thick woven side braid over the RIGHT shoulder, in front of the hoodie, two-tone so it reads clearly
    for i in range(10):
        w = 0.15 - i * 0.006
        h.box(0.19 + 0.006 * i, 0.13 + 0.004 * i, 0.06 - i * 0.07, w, 0.12, 0.072, AUBURN if i % 2 == 0 else AUBURN_LT)
    h.box(0.245, 0.18, -0.66, 0.08, 0.08, 0.05, TWIG)                      # tie
    h.box(0.245, 0.2, -0.66, P * 1.2, 0.03, P * 1.2, BLUEF)                  # cornflower on the tie
    h.box(0.245, 0.17, -0.74, 0.06, 0.06, 0.09, AUBURN_LT)                   # tuft
    t = p['torso']
    t.box(0, -0.15, 0.7, 0.44, 0.08, 0.12, HOODIE)                         # hood folded on the back
LILY_M = PT.lily_atlas()

# ------------------------------------------------------------ NOVA (64x64 atlas + EP3 hair volume; separate iris objects so her eyes can slide)
U = 1 / 64.0
SH_CANVAS = mat_px('shoe_canvas', rough=0.78, bump=0.35, scale=4.0, wet=0.0)
SH_TONGUE = mat_px('shoe_canvas_tongue', rough=0.78, bump=0.3, scale=4.0, wet=0.0)
SH_RUBBER = mat_px('shoe_rubber', rough=0.5, bump=0.25, scale=4.0, wet=0.0, spec=0.5)
SH_SOLE = mat_px('shoe_outsole', rough=0.55, bump=0.5, scale=4.0, wet=0.0)
SH_LACE = mat_px('shoe_lace', rough=0.8, bump=0.3, scale=8.0)
SH_LINING = mat_px('shoe_lining', rough=0.85, bump=0.2, scale=4.0)
SH_PANTS = mat_px('pants_cargo', rough=0.85, bump=0.35, scale=4.0, wet=0.0)
def sneaker(mb, s):
    """one high-top in leg-local space; s = +1 right foot (outer side +X), -1 left. Units: U = 1/64 m, h from the ground.
    The leg box is 16 x 16 U (y -8..8, front +Y): shaft wraps it (y -9.6..9.6), vamp + toe run forward to y 19.5."""
    G = -0.75
    def B(x0, x1, y0, y1, h0, h1, m):
        xa, xb = sorted((s * x0 * U, s * x1 * U))
        mb.box((xa + xb) / 2, (y0 + y1) / 2 * U, G + (h0 + h1) / 2 * U, xb - xa, (y1 - y0) * U, (h1 - h0) * U, m)
    B(-9.5, 9.5, -10.5, 19.5, 0.0, 1.2, SH_SOLE)          # outsole (gum tread)
    B(-9.4, 9.4, -10.4, 19.4, 1.2, 3.6, SH_RUBBER)        # white midsole wall
    B(-9.55, 9.55, -10.55, 19.55, 2.5, 2.9, SH_SOLE)      # thin dark pin stripe round the sole
    B(-9.2, 9.2, 15.5, 19.2, 3.6, 5.6, SH_RUBBER)         # rubber toe cap
    B(-8.0, 8.0, 16.0, 18.6, 5.6, 6.0, SH_RUBBER)         # toe-cap top step (rounded look)
    B(-9.0, 9.0, 9.0, 17.4, 3.6, 6.6, SH_CANVAS)          # vamp (flat top at 6.6 U)
    B(-9.0, 9.0, -9.6, 9.6, 3.6, 16.4, SH_CANVAS)         # quarters / shaft around the leg
    B(-9.25, 9.25, -10.35, -9.5, 3.6, 6.4, SH_RUBBER)     # heel counter strip
    B(-1.6, 1.6, -10.7, -9.5, 11.0, 17.2, SH_SOLE)        # heel pull tab
    for k in (-1, 1):                                     # eyelet facings either side of the tongue
        B(k * 3.2, k * 8.6, 9.6, 10.3, 6.6, 16.2, SH_CANVAS)
    B(-3.0, 3.0, 9.0, 10.0, 6.6, 18.6, SH_TONGUE)         # tongue, standing proud of the collar
    B(-3.2, 3.2, 9.3, 10.05, 17.4, 18.8, SH_LINING)       # tongue top edge (cream)
    # padded collar ring (front open for the tongue) + cream lining edge
    B(-9.7, 9.7, -10.2, -8.3, 16.4, 18.0, SH_CANVAS)
    for k in (-1, 1):
        B(k * 8.1, k * 9.7, -10.2, 9.8, 16.4, 18.0, SH_CANVAS)
        B(k * 8.0, k * 8.4, -10.0, 9.6, 17.9, 18.3, SH_LINING)
    B(-8.4, 8.4, -10.0, -9.6, 17.9, 18.3, SH_LINING)
    # ankle patch (inner side): a plain stepped cream disc, no logo
    xi = -9.0
    for (w, hh) in ((3.0, 1.6), (1.8, 2.8)):
        B(xi - 0.25, xi, -1.0 - w / 2, -1.0 + w / 2, 12.5 - hh / 2, 12.5 + hh / 2, SH_LINING)
    # eyelets (metal) + criss-cross flat laces on the front of the throat
    rows = (7.6, 9.6, 11.6, 13.6, 15.6)
    for h in rows:
        for k in (-1, 1): B(k * 4.9, k * 6.3, 10.3, 10.7, h - 0.7, h + 0.7, IRON_M)
        if h == rows[0]: B(-5.6, 5.6, 10.55, 11.05, h - 0.35, h + 0.35, SH_LACE)   # straight bar only at the bottom
    for a, b in zip(rows[:-1], rows[1:]):
        L = math.hypot(11.2, b - a); ang = math.degrees(math.atan2(b - a, 11.2))
        for k in (-1, 1):
            mb.rbox((0, (10.9 + 0.25 * (k + 1)) * U, G + (a + b) / 2 * U), (L * U, 0.4 * U, 0.55 * U), SH_LACE, rot=(0, k * ang, 0))
    # bow: two flat loops + tails on top
    for k in (-1, 1):
        mb.rbox((k * 2.2 * U, 11.6 * U, G + 16.8 * U), (3.2 * U, 0.5 * U, 1.4 * U), SH_LACE, rot=(0, k * 22, 0))
        mb.rbox((k * 1.6 * U, 11.3 * U, G + 14.2 * U), (0.7 * U, 0.5 * U, 3.6 * U), SH_LACE, rot=(0, -k * 12, 0))
    B(-0.8, 0.8, 11.0, 11.9, 16.0, 17.2, SH_LACE)        # knot
    # lower pant leg at the same pixel density (the atlas leg is 4 px wide = a flat dark slab this close): a sleeve over
    # the leg box up to the hip, a rolled cuff resting on the collar, a cargo pocket + flap on the outer side
    B(-8.25, 8.25, -8.25, 8.25, 18.0, 47.5, SH_PANTS)
    B(-8.9, 8.9, -8.9, 8.9, 18.3, 21.0, SH_PANTS)       # rolled cuff
    B(-8.6, 8.6, -8.6, 8.6, 21.0, 21.5, SH_PANTS)       # cuff edge step
    B(8.25, 9.0, -4.5, 4.5, 26.0, 35.0, SH_PANTS)       # cargo pocket (outer side)
    B(8.25, 9.35, -4.9, 4.9, 34.5, 36.5, SH_PANTS)      # pocket flap
    B(9.0, 9.45, -0.6, 0.6, 34.9, 35.7, IRON_M)         # snap button

def nova_extras(p):
    """3D hair volume over the atlas head: cap, back, side locks, two space buns with silver pins (EP3), belt flashlight
    holster, flashlight in her right hand (arm1), modelled red high-tops on both feet"""
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.53, 0.53, 0.06, HAIR_N); h.box(0, -0.262, 0.3, 0.53, 0.025, 0.42, HAIR_N)
    for s in (-1, 1):
        h.box(s * 0.262, -0.05, 0.36, 0.025, 0.42, 0.3, HAIR_N)
        h.box(s * 0.16, -0.02, 0.63, 0.2, 0.2, 0.18, HAIR_N)
        h.box(s * 0.16, -0.02, 0.725, 0.025, 0.24, 0.025, SILVER)
    h.box(0, 0.256, 0.47, 0.5, 0.014, 0.06, HAIR_N)           # fringe lip
    t = p['torso']
    t.box(0.2, 0.15, -0.03, 0.06, 0.06, 0.12, DKMETAL)         # belt flashlight holster
    p['armm1'].box(0, 0.0, -0.72, 0.08, 0.08, 0.2, DKMETAL)   # flashlight body
    for s in (-1, 1):
        sneaker(p['legm%d' % s], s)
NOVA_M = PT.nova_atlas()

# ------------------------------------------------------------ SET: the cabin
LOGM = mat_px('log_side', rough=0.7, bump=0.5)
LOGTOP = mat_px('log_top', rough=0.7, bump=0.3)
PLANK_W = mat_px('plank_wall', arr=PT.oak_planks(5), rough=0.7, bump=0.35)
PLANK_F = mat_px('plank_floor', arr=PT.oak_planks(6), rough=0.55, bump=0.35)
PLANK_T = mat_px('plank_table', arr=PT.oak_planks(7), rough=0.5, bump=0.3)
ROOF = mat_px('roof', arr=PT.dark_planks(8), rough=0.75, bump=0.4)
CRATE = mat_px('crate', rough=0.7, bump=0.35, scale=1.25)
GRASS = mat_px('grass_top', rough=0.7, bump=0.3)
GRASS_S = mat_px('grass_side', rough=0.8, bump=0.3)
DIRT = mat_px('dirt', rough=0.8, bump=0.35)
LEAF = mat_px('leaves', rough=0.6, bump=0.3, alpha=True)
STONE = mat_px('cobblestone', rough=0.8, bump=0.5)
IRON = mat_px('iron', rough=0.4, bump=0.25, spec=0.6, scale=6.0)
_principled(IRON).inputs['Metallic'].default_value = 0.75
IRON_M = IRON
HANDLE_M = mat_px('iron_handle', arr=PT.iron(18), rough=0.28, bump=0.15, spec=0.6, scale=8.0)   # lever reads against the planks
_principled(HANDLE_M).inputs['Metallic'].default_value = 0.6
GLASS = flat('glass', (0.55, 0.7, 0.9), 0.0, alpha=0.025, spec=0.15)
WAX = mat_px('wax', rough=0.45, bump=0.15, scale=6.0)
FLAME = flat('flame', (1.0, 0.62, 0.22), 0.5, emit=60)
BOOKC = mat_px('leather', rough=0.6, bump=0.25, scale=3.0); PAGE = mat_px('paper', rough=0.8, bump=0.05, scale=6.0)
RUG = mat_px('rug', rough=0.95, bump=0.2)
BEDFRAME = mat_px('bedframe', arr=PT.dark_planks(9), rough=0.8, bump=0.35)
BLANKET = mat_px('blanket', rough=0.95, bump=0.2, scale=1.5)
JARS = [mat_px(n_, rough=0.3, bump=0.1, scale=5.0) for n_ in ('jar_green', 'jar_amber', 'jar_blue', 'jar_red')]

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
        mb.box(x + 0.5, y + 0.5, -0.5, 1.002, 1.002, 1.0, DIRT) if rr.random() < 0.3 else mb.box(x + 0.5, y + 0.5, -0.5, 1.002, 1.002, 1.0, GRASS_S, top=GRASS, bottom=DIRT)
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
    for i in range(4):
        mb.box(-2.85, -0.1 + i * 0.38, 2.05, 0.14, 0.14, 0.24, JARS[i])
    # bed (left back corner)
    mb.box(-2.4, -1.6, 0.3, 1.0, 1.9, 0.6, BEDFRAME)
    mb.box(-2.4, -1.6, 0.65, 0.95, 1.85, 0.12, BLANKET)
    # trees outside
    for (x, y, hh) in [(-8, 8, 6), (7, 10, 7), (-10, -4, 6), (9, -6, 5), (-4, 14, 7), (4, -14, 6), (-6, -12, 7), (12, 3, 6)]:
        for z in range(hh): mb.box(x, y, 0.5 + z, 1, 1, 1, LOGM, top=LOGTOP, bottom=LOGTOP)
        for dz, r in ((hh - 1, 2), (hh, 2), (hh + 1, 1), (hh + 2, 0)):
            mb.box(x, y, dz + 0.5, 2 * r + 1, 2 * r + 1, 1, LEAF)
    # stone path to the door
    for i in range(6): mb.box(4.5 + i, 0.5, -0.49, 1.0, 1.0, 1.0, STONE)
    mb.build('cabin')
    # window glass + rain drops on glass
    g = MB(); g.box(1, 4.04, 1.5, 2.0, 0.02, 1.0, GLASS); g.build('glass')
    dr = MB(); dm = flat('glassdrop', (0.7, 0.82, 1.0), 0.05, emit=0.15)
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
        u = since(MORNING)   # hanging door creaks (real clock): slow pendulum swing that keeps going through the shot
        return rz(t) + 9.0 * math.sin(u * 2 * math.pi / 2.4 + 0.6) * (0.75 + 0.25 * math.cos(u * 1.3))
    bake(piv, 'rotation_euler', 2, lambda t: math.radians(rzm(t)))
    bake(piv, 'rotation_euler', 0, lambda t: math.radians(rx(t) + (1.5 * math.sin(since(MORNING) * 2.6) if t >= MORNING else 0)))
    bake(piv, 'location', 2, lambda t: -0.1 if t >= MORNING else 0.0, 'CONSTANT')
    hr = Tr([(0, 0, 'c'), (7.46, 0, 'o'), (7.52, 8), (7.82, 52, 'c'), (DROP, 0, 'c'), (22, 0)])
    bake(hp, 'rotation_euler', 0, lambda t: math.radians(hr(t) + (2.0 * math.sin(t * 50) if 7.5 < t < 7.95 else 0)))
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
            dt = min(since(DROP), 1.2)
            p = p0 + v * dt + Vector((0, 0, -4.9 * dt * dt))
            if p.z < 0.03:
                # settle on the floor
                tl = (v.z + math.sqrt(max(0, v.z * v.z + 4 * 4.9 * (p0.z - 0.03)))) / 9.8
                p = p0 + v * tl + Vector((0, 0, -4.9 * tl * tl)); p.z = 0.03
            return tuple(p) if t < MORNING else (p.x, p.y, 0.03)
        bake_vec(ob, 'location', pos)
        bake_vec(ob, 'rotation_euler', lambda t, s=spin: tuple(s * (min(since(DROP), 0.9) if t >= DROP else 0.0)))
        obs.append(ob)

def decal(name, loc, size, seed, rotz=0.0, smear=False, visible=None, deep=False):
    img = make_img('splat_' + name, 48, tex_splat(48, seed, smear, deep))
    m = bpy.data.materials.new('splat_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'
    nt.links.new(it.outputs['Color'], b.inputs['Base Color']); nt.links.new(it.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.32 if deep else 0.12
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
    bake(ob, 'location', 2, lambda t: -((RT() * 9.0) % 6.0) if t < MORNING else -200.0)
    spl = MB(); sm = flat('splash', (0.7, 0.8, 1.0), 0.1, emit=0.8)
    for i in range(260):
        x, y = rr.uniform(-6, 9), rr.uniform(-4, 10)
        if -4.2 < x < 4.2 and -4.2 < y < 5.2: continue
        spl.box(x, y, 0.004, P, P, 0.004, sm)
    s = spl.build('splashes'); hide_when(s, lambda t: t < MORNING)

# ------------------------------------------------------------ CAT (EP1 model from short2/film.py, rebuilt with pixel mats)
class Cat:
    def build(self):
        fur = mat_px('cat_fur', rough=0.85, bump=0.2, scale=2.0)
        stripe = mat_px('cat_stripe', arr=PT.rgba(PT.cat_fur(23)[..., :3] * 0.62), rough=0.85, bump=0.2, scale=2.0)
        white = mat_px('cat_white', rough=0.85, bump=0.1, scale=2.0)
        self.eye = eye = mat_px('cat_eye', rough=0.3, bump=0.0, scale=6.0, emit=2.2)
        pupil = flat('cat_pupil', (0.0, 0.0, 0.0), 1.0, spec=0.0)
        nose = mat_px('cat_nose', rough=0.5, bump=0.05, scale=8.0)
        # head at twice the body's pixel density (04e is an ECU), muzzle / nose at 8 so no patch reads as a flat slab
        fur_h = mat_px('cat_fur_head', 'cat_fur', rough=0.85, bump=0.2, scale=4.0)
        white_m = mat_px('cat_white_muzzle', 'cat_white', rough=0.85, bump=0.1, scale=8.0)
        root = empty('cat_root', PARK)
        b = MB()
        b.box(0, -0.05, 0.24, 0.26, 0.5, 0.22, fur)
        for y in (-0.2, -0.05, 0.1): b.box(0, y, 0.355, 0.262, 0.05, 0.012, stripe)
        b.box(0, 0.05, 0.15, 0.2, 0.3, 0.04, white)
        for x, y in ((-0.08, -0.22), (0.08, -0.22)): b.box(x, y, 0.07, 0.08, 0.08, 0.14, fur)
        b.build('cat_body', root)
        # front-right paw on its own pivot (hangs on the lever, licked on the roof) + blocky blood on it
        self.paw = empty('cat_paw', (0.08, 0.14, 0.14), root)
        pw = MB(); pw.box(0, 0, -0.07, 0.08, 0.08, 0.14, fur); pw.box(0, 0.005, -0.13, 0.084, 0.084, 0.03, white); pw.build('cat_pawmesh', self.paw)
        pb = MB(); rb = random.Random(4)
        for (x, y, z) in ((0.0, 0.03, -0.12), (0.025, 0.035, -0.1), (-0.02, 0.03, -0.135), (0.01, 0.04, -0.08), (0.03, 0.0, -0.14), (-0.03, 0.02, -0.06)):
            pb.box(x, y + 0.012, z, 0.03, 0.03, 0.03, BLOOD if rb.random() < 0.6 else BLOOD_DK)
        self.pawblood = pb.build('cat_pawblood', self.paw)
        self.paw2 = empty('cat_paw2', (-0.08, 0.14, 0.14), root)
        pw2 = MB(); pw2.box(0, 0, -0.07, 0.08, 0.08, 0.14, fur); pw2.box(0, 0.005, -0.13, 0.084, 0.084, 0.03, white); pw2.build('cat_paw2mesh', self.paw2)
        head = empty('cat_head', (0, 0.24, 0.32), root)
        h = MB()
        h.box(0, 0.06, 0.06, 0.26, 0.2, 0.2, fur_h)
        h.box(-0.08, 0.04, 0.19, 0.06, 0.06, 0.07, fur_h); h.box(0.08, 0.04, 0.19, 0.06, 0.06, 0.07, fur_h)
        h.box(-0.08, 0.071, 0.19, 0.03, 0.004, 0.04, nose)   # inner ears
        h.box(0.08, 0.071, 0.19, 0.03, 0.004, 0.04, nose)
        h.box(-0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye); h.box(0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye)
        h.box(-0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil); h.box(0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil)
        h.box(0, 0.166, 0.03, 0.04, 0.01, 0.025, nose)
        h.box(0, 0.165, 0.0, 0.11, 0.01, 0.04, white_m)
        h.build('cat_headmesh', head)
        tg = MB(); tg.box(0, 0.175, -0.012, 0.04, 0.04, 0.012, flat('cat_tongue', srgb('#e0607a'), 0.35)); self.tongue = tg.build('cat_tongue', head)
        rs = MB(); rm = flat('cat_red', (1.0, 0.06, 0.03), 0.3, emit=25.0)
        for x in (-0.065, 0.065): rs.box(x, 0.1745, 0.08, 0.012, 0.004, 0.04, rm)
        self.redslit = rs.build('cat_redslit', head)
        bb = MB()
        for (x, z) in ((0.03, 0.0), (-0.02, -0.005), (0.0, 0.01)): bb.box(x, 0.168, z, 0.02, 0.008, 0.016, BLOOD)
        self.mouthblood = bb.build('cat_mouthblood', head)
        lids = MB()
        for x in (-0.065, 0.065): lids.box(x, 0.175, 0.08, 0.056, 0.01, 0.05, fur); lids.box(x, 0.181, 0.07, 0.05, 0.004, 0.008, stripe)
        self.lids = lids.build('cat_lids', head)
        tail = empty('cat_tail', (0, -0.3, 0.3), root)
        t = MB(); t.box(0, -0.16, 0.0, 0.06, 0.32, 0.06, fur); t.box(0, -0.3, 0.0, 0.065, 0.06, 0.065, stripe)
        t.build('cat_tailmesh', tail)
        self.root, self.head, self.tail = root, head, tail
    def animate(self):
        CR = Vector((CRATE_P[0], CRATE_P[1], 0.8)); HANG = Vector((3.0, 0.78, 0.69))
        J0, J1, PULL0, PULL1 = 7.22, 7.46, 7.5, 7.82
        def crouch():   # anticipation before the leap (crouch beat)
            return smooth((RT() - 12.0) / 0.25) * (1 - smooth((RT() - 12.38) / 0.06))
        def loc(t):
            if t < J0: return tuple(CR + Vector((0.03, 0.0, -0.035)) * crouch())
            if t < J1:   # leap from the crate up to the door lever
                u = (t - J0) / (J1 - J0); p = CR.lerp(HANG, u); p.z += 0.42 * 4 * u * (1 - u); return tuple(p)
            if t < DROP:
                return tuple(HANG + Vector((0, 0, -0.11 * smooth((t - PULL0) / (PULL1 - PULL0)) + 0.012 * math.sin(t * 38) * (PULL0 < t < PULL1))))
            if t < 17.0: return PARK
            return CAT_ROOF
        bake_vec(self.root, 'location', loc)
        def look_w():   # the cat turns on the crate to face the window (look beat)
            return smooth((RT() - 9.0) / 0.3) * (1 - smooth((RT() - 11.0) / 0.3))
        self.look_w = look_w
        def rot(t):
            if t < J0: return (-6 * crouch(), 0, 150 - 90 * look_w() + 14 * crouch())
            if t < J1: u = smooth((t - J0) / (J1 - J0)); return (90 * u, 0, mix(150, 270, u))
            if t < DROP: return (90, 0, 270 + 6 * math.sin(t * 11))
            return (0, 0, 180)
        bake_vec(self.root, 'rotation_euler', rot, deg=True)
        # v5: awake from the first frame, watching the girls (no sleeping), small real-clock head tracking
        pitch = Tr([(0, 12), (J0 - 0.12, 14, 'o'), (J0, -10), (J1, 20), (DROP, 20, 'c'), (17, -30), (18.25, -30, 'o'), (18.5, 0), (22, 0)])
        yaw = Tr([(0, -38), (J0 - 0.15, -38, 'o'), (J0, 10), (J1, -55), (DROP, -55, 'c'), (17.0, 0), (22, 0)])
        roll = Tr([(0, 0), (18.3, 0, 'o'), (18.6, -8), (19.6, -8), (20.0, 0), (22, 0)])
        lick = lambda t: (7 * math.sin(since(17.0) * 2 * math.pi * 3.2) if 17.0 <= t < 18.2 else 0.0)
        track = lambda t: (4 * noise1(RT() * 0.45, 91) if t < J0 else 0.0)
        bake(self.head, 'rotation_euler', 0, lambda t: math.radians(pitch(t) + lick(t) + 0.5 * track(t) + 10 * crouch()))
        bake(self.head, 'rotation_euler', 2, lambda t: math.radians(yaw(t) + track(t) + 11 * look_w()))
        bake(self.head, 'rotation_euler', 1, lambda t: math.radians(roll(t)))
        # paw: reaches up for the lever on the leap, licked on the roof
        # v5: bloody paw raised higher on the roof so it clears the roof edge
        paw = Tr([(0, 0), (J0, 0, 'o'), (J1, 88), (DROP, 88, 'c'), (17.0, 142), (18.2, 142, 'o'), (18.45, 0), (22, 0)])
        bake(self.paw, 'rotation_euler', 0, lambda t: math.radians(paw(t) + (4 * math.sin(since(17.0) * 20) if 17 <= t < 18.2 else 0)))
        paw2 = Tr([(0, 0), (J0, 0, 'o'), (J1, 92), (DROP, 92, 'c'), (17.0, 0), (22, 0)])
        bake(self.paw2, 'rotation_euler', 0, lambda t: math.radians(paw2(t)))
        bake(self.paw, 'rotation_euler', 2, lambda t: math.radians(-25 if 17.0 <= t < 18.45 else 0))
        hide_when(self.pawblood, lambda t: t >= 17.0)
        hide_when(self.mouthblood, lambda t: t >= 17.0)
        hide_when(self.tongue, lambda t: 17.0 <= t < 18.2 and math.sin(since(17.0) * 2 * math.pi * 3.2) > 0.1)
        hide_when(self.redslit, lambda t: 18.4 <= t < 19.85 or 10.65 <= RT() < 10.8)      # + short red slit flash at the look
        def flick(t):   # two sharp flicks while the girls are at the table
            return sum(55 * math.exp(-((t - c) / 0.09) ** 2) * math.sin((t - c) * 30 + 1.2) for c in (1.85, 2.95))
        lash = lambda: 1.0 + 1.8 * look_w() + 2.5 * crouch()
        bake(self.tail, 'rotation_euler', 2, lambda t: math.radians(20 * lash() * math.sin(RT() * (1.4 if t < 5.2 else 3.5)) + flick(t)))
        bake(self.tail, 'rotation_euler', 0, lambda t: math.radians((-10 + 25 * (math.exp(-((t - 1.85) / 0.15) ** 2) + math.exp(-((t - 2.95) / 0.15) ** 2))) if t < 5.2 else 30))
        BLINKS = (2.6, 6.85, 10.25, 24.2)
        hide_when(self.lids, lambda t: any(abs(RT() - b) < 0.05 for b in BLINKS))
        glint = Tr([(0, 3.0), (17, 3), (18.25, 3, 'o'), (18.45, 16), (19.2, 6), (22, 6)])
        bake_emission(self.eye, lambda t: glint(t) + 5.0 * look_w() + (12.0 if 10.65 <= RT() < 10.8 else 0.0))

# ------------------------------------------------------------ GRINNER v8 (shared/grinner_geo.py, EP3 painted skin)
def g_skin_mat():
    """v8 skin: mustard/khaki, MATTE (less glossy, less doll-like). Base albedo from two noise ramps (lit ~#907025, mid
    ~#7a5d24), grime blotches + fine dark speckle, cavity dirt from the 'dirt' vertex colours (baked after subdivision:
    creases between ribs, under collarbones, around the sockets and the grin go dark ~#2d2414), convex ridges a touch
    lighter (wear), AO floor so nothing crushes to black, wrinkle + pore bump."""
    m = bpy.data.materials.new('g_skin8'); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; L_ = nt.links
    bs = _principled(m); tc = N_.new('ShaderNodeTexCoord')
    def noise(scale, detail=3.0, rough=0.55):
        n = N_.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; L_.new(tc.outputs['Object'], n.inputs['Vector']); return n
    def cramp(inp, stops):
        r = N_.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1); e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for pos, col in stops[1:-1]: x = e.new(pos); x.color = (*col, 1)
        L_.new(inp, r.inputs['Fac']); return r
    def mixc(a, b, fac, mode='MIX', fv=None):
        mx = N_.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = mode
        if fac is not None: L_.new(fac, mx.inputs[0])
        else: mx.inputs[0].default_value = fv
        L_.new(a, mx.inputs[6]); L_.new(b, mx.inputs[7]); return mx.outputs[2]
    n1 = noise(6.0, 4.0)
    base = cramp(n1.outputs['Fac'], [(0.3, srgb('#5a4a12')), (0.5, srgb('#6c5a16')), (0.72, srgb('#816d1c'))]).outputs['Color']
    n2 = noise(2.2, 3.0)
    grime_col = N_.new('ShaderNodeRGB'); grime_col.outputs[0].default_value = (*srgb('#3a2e14'), 1)
    gm = cramp(n2.outputs['Fac'], [(0.45, (0, 0, 0)), (0.72, (0.9, 0.9, 0.9))])
    bw = N_.new('ShaderNodeRGBToBW'); L_.new(gm.outputs['Color'], bw.inputs['Color'])
    col = mixc(base, grime_col.outputs[0], bw.outputs['Val'])
    vor = N_.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 140.0; L_.new(tc.outputs['Object'], vor.inputs['Vector'])
    sp = cramp(vor.outputs['Distance'], [(0.0, (0.55, 0.5, 0.42)), (0.12, (1, 1, 1))])
    col = mixc(col, sp.outputs['Color'], None, 'MULTIPLY', 1.0)
    at = N_.new('ShaderNodeAttribute'); at.attribute_name = 'dirt'
    dirt = cramp(at.outputs['Fac'], [(0.0, (1.15, 1.1, 1.0)), (0.5, (1, 1, 1)), (0.6, (0.5, 0.45, 0.36)), (0.8, (0.26, 0.22, 0.16))])
    col = mixc(col, dirt.outputs['Color'], None, 'MULTIPLY', 1.0)
    pa = N_.new('ShaderNodeAttribute'); pa.attribute_name = 'paint'       # soft painted socket darkness (head)
    sock = N_.new('ShaderNodeRGB'); sock.outputs[0].default_value = (*srgb('#140d05'), 1)
    col = mixc(col, sock.outputs[0], pa.outputs['Fac'])
    n4 = noise(24.0, 2.0)
    fv = cramp(n4.outputs['Fac'], [(0.3, (0.86, 0.84, 0.8)), (0.7, (1.08, 1.06, 1.0))])
    col = mixc(col, fv.outputs['Color'], None, 'MULTIPLY', 1.0)
    ao = N_.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.06; ao.samples = 8
    aor = cramp(ao.outputs['AO'], [(0.0, (0.45, 0.38, 0.28)), (0.85, (1, 1, 1))])
    col = mixc(col, aor.outputs['Color'], None, 'MULTIPLY', 1.0)
    L_.new(col, bs.inputs['Base Color'])
    rr_ = N_.new('ShaderNodeMapRange'); rr_.inputs['To Min'].default_value = 0.52; rr_.inputs['To Max'].default_value = 0.78
    L_.new(n2.outputs['Fac'], rr_.inputs['Value']); L_.new(rr_.outputs['Result'], bs.inputs['Roughness'])
    # wrinkles (distorted bands) + pores
    wv = N_.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 38.0; wv.inputs['Distortion'].default_value = 9.0
    wv.inputs['Detail'].default_value = 3.0; L_.new(tc.outputs['Object'], wv.inputs['Vector'])
    n3 = noise(95.0, 2.0)
    hsum = N_.new('ShaderNodeMath'); hsum.operation = 'ADD'; L_.new(wv.outputs['Fac'], hsum.inputs[0]); L_.new(n3.outputs['Fac'], hsum.inputs[1])
    bp = N_.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.14; bp.inputs['Distance'].default_value = 0.002
    L_.new(hsum.outputs[0], bp.inputs['Height']); L_.new(bp.outputs['Normal'], bs.inputs['Normal'])
    for k, v in (('Subsurface Weight', 0.05), ('Subsurface Scale', 0.02), ('Specular IOR Level', 0.32), ('Coat Weight', 0.0)):
        try: bs.inputs[k].default_value = v
        except Exception: pass
    return m

def g_tooth_mat(name, hexc, seed):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; L_ = nt.links; bs = _principled(m)
    tc = N_.new('ShaderNodeTexCoord'); nz = N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40 + seed * 7; nz.inputs['Detail'].default_value = 2
    cr = N_.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb('#a89060'), 1); cr.color_ramp.elements[0].position = 0.3
    cr.color_ramp.elements[1].color = (*srgb(hexc), 1); cr.color_ramp.elements[1].position = 0.62
    L_.new(tc.outputs['Object'], nz.inputs['Vector']); L_.new(nz.outputs['Fac'], cr.inputs['Fac']); L_.new(cr.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.35
    return m

def g_materials():
    M = {'skin': g_skin_mat(),
         'mouth': flat('g_mouth', (0.02, 0.008, 0.006), 0.8, spec=0.1),
         'gum': flat('g_gum', srgb('#5a1a14'), 0.35),
         'socket': flat('g_socket', srgb('#1a1208'), 0.85, spec=0.05),
         'pupil': flat('g_pupil8', (0.8, 0.75, 0.55), 0.3, emit=0.35),
         'nail': flat('g_nail', srgb('#3a2c14'), 0.4),
         'blood': BLOOD, 'blood_dk': BLOOD_DK}
    for i, c in enumerate(('#e6dcc0', '#d8cba8', '#ece4cc', '#c9b98e', '#ddd2b4')): M['tooth%d' % i] = g_tooth_mat('g_tooth%d' % i, c, i)
    return M

def bake_dirt(ob, levels=2, blur=3, head=False):
    """apply the subdivision, then write per-vertex cavity ('dirt' colour attribute: 0.5 flat, >0.5 crease, <0.5 ridge)"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me2
    for pl in me2.polygons: pl.use_smooth = True
    n = len(me2.vertices)
    if n == 0: return
    co = np.empty(n * 3); me2.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(n * 3); me2.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    ed = np.empty(len(me2.edges) * 2, dtype=np.int64); me2.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    acc = np.zeros((n, 3)); cnt = np.zeros(n); ln = np.zeros(n)
    d = co[ed[:, 1]] - co[ed[:, 0]]; el = np.linalg.norm(d, axis=1)
    np.add.at(acc, ed[:, 0], d); np.add.at(acc, ed[:, 1], -d); np.add.at(cnt, ed[:, 0], 1); np.add.at(cnt, ed[:, 1], 1)
    np.add.at(ln, ed[:, 0], el); np.add.at(ln, ed[:, 1], el)
    cnt = np.maximum(cnt, 1); avg = acc / cnt[:, None]; ln = np.maximum(ln / cnt, 1e-6)
    cav = (avg * no).sum(1) / ln                  # >0: neighbours stand in front of the surface -> crease
    for _ in range(blur):
        s = np.zeros(n); np.add.at(s, ed[:, 0], cav[ed[:, 1]]); np.add.at(s, ed[:, 1], cav[ed[:, 0]]); cav = 0.5 * cav + 0.5 * s / cnt
    v = np.clip(0.5 + cav * 4.0, 0, 1)
    at = me2.color_attributes.new('dirt', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.repeat(v, 4).astype(np.float32))
    pw = np.zeros(n)
    if head:
        for i in range(n):
            x, y, z = co[i]; _, cx, cy, rx, ry = GG.head_ring(z)
            ang = math.atan2((x - cx) / rx, -(y - cy) / ry)
            pw[i] = clamp((GG.head_socket(z, ang) - 0.08) / 0.5) ** 1.2 * 0.98
    pa = me2.color_attributes.new('paint', 'FLOAT_COLOR', 'POINT')
    pa.data.foreach_set('color', np.repeat(pw, 4).astype(np.float32))

class Grinner:
    def __init__(self, name='grinner', gape=0.35):
        self.name = name
        geo = GG.build(gape=gape)
        mats = g_materials()
        self.J = {}
        for jn, par, off in GG.JOINTS:
            e = empty(name + '_' + jn, PARK if jn == 'root' else off, self.J.get(par)); e.rotation_mode = 'XYZ'
            self.J[jn] = e
        self.meshes = []
        for jn, Pp in geo.parts.items():
            groups = {'body': [], 'blood': []}
            for fi, nm in enumerate(Pp['m']): groups['blood' if nm.startswith(('blood', 'tooth')) else 'body'].append(fi)   # teeth stay crisp (no subdivision)
            for gname, fids in groups.items():
                if not fids: continue
                used = sorted({v for fi in fids for v in Pp['f'][fi]}); remap = {v: k for k, v in enumerate(used)}
                me = bpy.data.meshes.new(name + '_m_' + jn + '_' + gname)
                me.from_pydata([Pp['v'][v] for v in used], [], [tuple(remap[v] for v in Pp['f'][fi]) for fi in fids]); me.update()
                names = sorted({Pp['m'][fi] for fi in fids})
                for nm in names: me.materials.append(mats[nm])
                me.polygons.foreach_set('material_index', [names.index(Pp['m'][fi]) for fi in fids])
                bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
                for pl in me.polygons: pl.use_smooth = (gname == 'body')
                ob = bpy.data.objects.new(name + '_' + jn + '_' + gname, me); scene.collection.objects.link(ob)
                if gname == 'body':
                    sd = ob.modifiers.new('subd', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
                    try: sd.boundary_smooth = 'ALL'
                    except Exception: pass
                    bake_dirt(ob, head=(jn == 'head'))
                ob.parent = self.J[jn]; self.meshes.append(ob)
    def set_pose(self, root_loc, root_rot, pose):
        self.J['root'].location = root_loc; self.J['root'].rotation_euler = [math.radians(a) for a in root_rot]
        for jn, _, _ in GG.JOINTS:
            if jn != 'root': self.J[jn].rotation_euler = [math.radians(a) for a in pose.get(jn, (0, 0, 0))]
    def bake(self, state_fn):
        cache = {}
        def st(t):
            k = CTX['f']
            if k not in cache: cache[k] = state_fn(t)
            return cache[k]
        bake_vec(self.J['root'], 'location', lambda t: st(t)[0])
        bake_vec(self.J['root'], 'rotation_euler', lambda t: st(t)[1], deg=True)
        for jn, _, _ in GG.JOINTS:
            if jn == 'root': continue
            if jn == 'jaw':   # v7: the grin stays CLOSED (only a faint jaw twitch survives from the v4 poses)
                bake_vec(self.J[jn], 'rotation_euler', lambda t: (min(3.0, 0.06 * st(t)[2].get('jaw', (0, 0, 0))[0]), 0, 0), deg=True)
            else:
                bake_vec(self.J[jn], 'rotation_euler', (lambda j: lambda t: st(t)[2].get(j, (0, 0, 0)))(jn), deg=True)

# ---- grinner timeline: (root_loc, root_rot_deg, pose) per time
def hd_of(d):   # heading (deg) that makes the creature face direction d (rest faces -Y)
    return math.degrees(math.atan2(d[0], -d[1]))

def unwrap(a, ref):
    while a - ref > 180: a -= 360
    while a - ref < -180: a += 360
    return a

LILY_FEET = Tr([(9.8, (-0.6, 3.3), 'i'), (9.84, (-0.58, 3.28), 'o'), (10.05, (0.0, 2.62)), (10.5, (0.5, 2.3), 'l'), (12.0, (1.9, 1.2), 'l'),
                (12.9, (3.0, 0.55), 'i'), (13.5, (4.8, 0.5))])
def lily_drag_dir(t):
    a = Vector(LILY_FEET(t - 0.06) + (0,)); b = Vector(LILY_FEET(t + 0.06) + (0,))
    d = b - a
    if d.length < 1e-4: d = Vector((0.81, -0.58, 0))
    return d.normalized()
_ld_cache = {}
def lily_dir_s(t):   # smoothed drag direction (no snapping on holds)
    k = round(t * 240)
    if k not in _ld_cache:
        acc = Vector((0, 0, 0))
        for j in range(-6, 7): acc += lily_drag_dir(max(9.8, min(13.5, t + j / 30.0)))
        _ld_cache[k] = acc.normalized()
    return _ld_cache[k]

G_PATH = Tr([(DROP, (4.3, 0.5)), (DROP + 0.12, (4.0, 0.5), 'i'), (DROP + 0.5, (2.0, 0.62), 's'), (9.2, (1.1, 1.85), 's'), (9.8, (0.45, 2.42))])
G_HEAD = Tr([(DROP, -90.0), (DROP + 0.5, -95.0), (8.75, -143.0), (9.6, -125.0), (9.8, -125.0)])
G_STRIDE = 0.75

def g_twitch(t, amp=1.0):
    """jerky micro-stutters + a few hard snaps of the head (uncanny)"""
    snaps = sum(a * math.exp(-((t - c) / 0.05) ** 2) for c, a in ((0.42, 22), (3.95, -18), (4.6, 14), (9.45, 26), (11.0, 0), (12.6, -20)))
    q = math.floor(t * 12) / 12.0                       # stepped noise = micro-stutter
    return (amp * 4 * noise1(q * 2, 31), amp * 3 * noise1(q * 2, 32), amp * 6 * noise1(q * 2, 33) + snaps)

def g_gait(pose, phase, amp, back=False):
    s = math.sin(phase); c = math.cos(phase); s2 = math.sin(phase + math.pi)
    d = {'shL': (28 * s * amp, 0, 0), 'shR': (28 * s2 * amp, 0, 0), 'elL': (-30 * max(0, c) * amp, 0, 0), 'elR': (-30 * max(0, -c) * amp, 0, 0),
         'thL': (24 * s2 * amp, 0, 0), 'thR': (24 * s * amp, 0, 0), 'knL': (26 * max(0, -c) * amp, 0, 0), 'knR': (26 * max(0, c) * amp, 0, 0),
         'spine2': (0, 0, 7 * s * amp), 'spine1': (0, 0, -4 * s * amp), 'neck': (0, 0, -6 * s * amp)}
    return GG.pose_add(pose, d)

def g_ground(pose, xy, rot, lift=0.0):
    W = GG.fk(pose, (xy[0], xy[1], 0.0), rot)
    gz = GG.ground_z(W)
    return (xy[0], xy[1], -gz + lift)

_g_phase = []
G_PH_H = 1 / 120.0
def g_phase_at(t):
    """gait phase from travelled distance (forward positive, backward negative), interpolated in source time"""
    if not _g_phase:
        acc = 0.0; prev = None
        for i in range(int((MORNING - DROP) / G_PH_H) + 3):
            pos = g_xy(DROP + i * G_PH_H)
            if prev is not None and pos is not None:
                d = Vector((pos[0][0] - prev[0][0], pos[0][1] - prev[0][1], 0))
                fwd = Vector((math.sin(math.radians(pos[1])), -math.cos(math.radians(pos[1])), 0))
                acc += d.dot(fwd) / G_STRIDE * 2 * math.pi
            _g_phase.append(acc); prev = pos
    x = (t - DROP) / G_PH_H
    if x <= 0: return _g_phase[0]
    i = int(x)
    if i >= len(_g_phase) - 1: return _g_phase[-1]
    u = x - i; return _g_phase[i] * (1 - u) + _g_phase[i + 1] * u

def g_xy(t):
    """(xy, heading) for the crawling part (DROP..MORNING), else None"""
    if t < DROP or t >= MORNING: return None
    if t < 9.8: return G_PATH(t), G_HEAD(t)
    d = lily_dir_s(t); f = LILY_FEET(t)
    xy = (f[0] + d.x * 1.55, f[1] + d.y * 1.55)
    return xy, unwrap(hd_of((-d.x, -d.y)), -125.0)

CEIL_Z = 2.98
WIN_HEAD = Tr([(3.5, (0.78, 4.24, 1.05)), (3.85, (0.75, 4.2, 1.72), 'o'), (4.4, (0.73, 4.19, 1.74)), (5.0, (0.71, 4.185, 1.72))])
WIN_HAND = Tr([(3.5, (1.16, 4.3, 1.2)), (3.78, (1.16, 4.3, 1.2), 'o'), (3.92, (1.16, 4.075, 1.8)), (4.15, (1.17, 4.075, 1.79), 's'), (5.0, (1.2, 4.075, 1.25))])
_ik_warm = {}

def _g_state_raw(t):
    tw = g_twitch(t)
    # ---- HOOK: upside down on the ceiling above the table, head cranked round, staring down at the book
    if t < 1.0:
        pose = GG.pose_add(GG.POSES['ceil'], {'head': (tw[0], tw[1], tw[2]), 'jaw': (14 * smooth((t - 0.15) / 0.06), 0, 0),
                                              'shL': (6 * noise1(t, 41), 0, 0), 'thR': (5 * noise1(t, 42), 0, 0)})
        rot = (0.0, 180.0, 0.0)
        W = GG.fk(pose, (0, 0, 0), rot)
        top = max(GG.point(W, n)[2] for n in ('toeL', 'toeR', 'tipL', 'tipR', 'kneeL', 'kneeR'))
        hc = GG.point(W, 'head_c')
        creep = 0.06 * smooth(t / 1.0)
        return (0.42 - hc[0], 1.22 - hc[1] - creep, CEIL_Z - top), rot, pose
    # ---- WINDOW: rises into the glass, grin pressed on it, palm slaps the pane and smears down
    if 3.5 <= t < 5.0:
        pose = GG.pose_add(GG.POSES['window'], {'head': (tw[0] * 0.6, tw[1] * 0.6, tw[2] * 0.7), 'jaw': (10 * math.sin(t * 3.1) ** 2, 0, 0)})
        W = GG.fk(pose, (0, 0, 0), (0, 0, 0)); hc = GG.point(W, 'head_c'); tgt = WIN_HEAD(t)
        rl = (tgt[0] - hc[0], tgt[1] - hc[1], tgt[2] - hc[2])
        W = GG.fk(pose, rl, (0, 0, 0))
        prev = _ik_warm.get('win')
        if prev: pose = dict(pose, shL=prev[0], elL=prev[1])
        pose, _ = GG.ik_arm(pose, W, 'L', WIN_HAND(t), seeds=prev is None)
        _ik_warm['win'] = (pose['shL'], pose['elL'])
        return rl, (0, 0, 0), pose
    # ---- CRAWL: bursts in, lunges at Lily, drags her by the ankle out of the door (backing away, grinning at her)
    st = g_xy(t)
    if st is not None:
        xy, hd = st
        base = GG.POSES['crawl']
        if 9.8 <= t:   # reaching forward with the right hand that holds Lily's ankle
            base = GG.pose_add(base, {'spine2': (-6, 0, 0), 'neck': (4, 0, 0), 'head': (8, 0, 0)})
        sp = 0.0
        a, b = g_xy(t), g_xy(t + 1 / FPS)
        if b: sp = math.hypot(b[0][0] - a[0][0], b[0][1] - a[0][1]) * FPS
        amp = clamp(sp / 2.2)
        pose = g_gait(base, g_phase_at(t), amp)
        pose = GG.pose_add(pose, {'head': (tw[0], tw[1], tw[2]), 'jaw': (8 * noise1(t * 2, 51), 0, 0)})
        if 9.8 <= t < 9.9: pose = GG.pose_add(pose, {'spine2': (14 * (1 - (t - 9.8) / 0.1), 0, 0)})
        rot = (0.0, 0.0, hd)
        loc = g_ground(pose, xy, rot, 0.02 * abs(math.sin(g_phase_at(t))) * amp)
        if t < DROP + 0.32:   # ref beat: it PEEKS in at head height as the door flies open, then drops into the spider crawl
            pk = GG.pose_add(GG.POSES['window'], {'head': (tw[0] - 10, tw[1], tw[2] + 18), 'jaw': (14, 0, 0), 'shL': (-40, 0, 0), 'elL': (30, 0, 0)})
            prot = (0.0, 0.0, -90.0)
            Wp = GG.fk(pk, (0, 0, 0), prot); hcp = GG.point(Wp, 'head_c')
            ploc = (3.3 - hcp[0], 0.42 - hcp[1], 1.62 - hcp[2])
            u = smooth((t - DROP - 0.1) / 0.22)
            pose = GG.pose_lerp(pk, pose, u); loc = tuple(a + (b - a) * u for a, b in zip(ploc, loc)); rot = prot
        if 9.8 <= t:
            W = GG.fk(pose, loc, rot)
            f = LILY_FEET(t); ank = (f[0], f[1], 0.16)
            prev = _ik_warm.get('drag')
            if prev: pose = dict(pose, shR=prev[0], elR=prev[1])
            pose, _ = GG.ik_arm(pose, W, 'R', ank, seeds=prev is None)
            _ik_warm['drag'] = (pose['shR'], pose['elR'])
        return loc, rot, pose
    return PARK, (0, 0, 0), GG.POSES['crawl']

G_ST = {}; G_SRC = {}; _G_BUSY = [False]
def _raw_iso(t):
    """raw state at an arbitrary source time without disturbing the sequential IK warm starts"""
    saved = dict(_ik_warm); _ik_warm.clear()
    r_ = _g_state_raw(t)
    _ik_warm.clear(); _ik_warm.update(saved); return r_
_look_base = []
def _g_look_base():
    if not _look_base: _look_base.append(_raw_iso(4.75))      # pressed on the glass, hand low on the pane
    return _look_base[0]
PEER_HEAD = (0.05, 0.55)       # head centre just outside the table's front edge (y 0.8), below the top (z 0.86)
def _peer_pose(extra):
    pose = GG.pose_add(GG.POSES['crawl'], extra); rot = (0.0, 0.0, 180.0)
    W = GG.fk(pose, (0, 0, 0), rot); hc = GG.point(W, 'head_c')
    return g_ground(pose, (PEER_HEAD[0] - hc[0], PEER_HEAD[1] - hc[1]), rot), rot, pose
def _g_peer(tau, A):
    """leaves Lily, scuttles to the table, lowers its face under the edge to peer at Nova, head tilting; then back"""
    lower = smooth((tau - 19.1) / 0.6)
    tilt = 38 * smooth((tau - 19.3) / 0.9)
    tw = g_twitch(tau + 5.0, 0.6)
    P_ = _peer_pose({'neck': (65 * lower, 0, 0), 'head': (-40 * lower + tw[0], tilt + tw[1], tw[2])})
    w = smooth((tau - 18.6) / 0.5) * (1 - smooth((tau - 20.8) / 0.4))
    if w >= 0.999: return P_
    (la, ra, pa), (lp_, rp, pp) = A, P_
    pose = g_gait(GG.pose_lerp(pa, pp, w), (tau - 18.6) * 15.0, 0.9 * math.sin(math.pi * w))
    # heading: turn to face the direction of travel first (keeps its head clear of the table), then face the table
    ht = unwrap(hd_of((lp_[0] - la[0], lp_[1] - la[1])), ra[2])
    hp = unwrap(rp[2], ht)
    if w < 0.3: hd = ra[2] + (ht - ra[2]) * smooth(w / 0.3)
    elif w < 0.7: hd = ht
    else: hd = ht + (hp - ht) * smooth((w - 0.7) / 0.3)
    rot = (0.0, 0.0, hd)
    xy = (la[0] + (lp_[0] - la[0]) * w, la[1] + (lp_[1] - la[1]) * w)
    return g_ground(pose, xy, rot), rot, pose
def g_beat_state(tau, sv, st):
    b = BEAT(tau)
    if b == 'look':     # back at the glass, staring at the cat; slow curious head tilt + twitches
        loc, rot, pose = _g_look_base()
        tw = g_twitch(tau + 3.0, 0.5)
        pose = GG.pose_add(pose, {'head': (tw[0], 22 * smooth((tau - 9.4) / 0.8) + tw[1], 16 * smooth((tau - 9.2) / 0.5) + tw[2])})
        return loc, rot, pose
    if b == 'peer': return _g_peer(tau, st)
    return st
def _g_precompute():
    if G_ST or _G_BUSY[0]: return
    _G_BUSY[0] = True
    for f in range(1, NF + 2):
        tau = T(f); sv = SRC(min(tau, DURATION)); k = round(sv, 6)
        if k not in G_SRC: G_SRC[k] = _g_state_raw(sv)
        G_ST[f] = g_beat_state(tau, sv, G_SRC[k])
    _G_BUSY[0] = False
def g_state_src(t):
    _g_precompute()
    k = round(t, 6)
    if k not in G_SRC: G_SRC[k] = _raw_iso(t)
    return G_SRC[k]
def _ctx_frame(t):
    f = CTX.get('f')
    if f is not None and abs(SRC(T(f)) - t) < 1e-7: return f
    return None
def g_state(t):
    """state at source time t; inside a bake (CTX frame matches t) the per-frame state incl. beat overrides"""
    _g_precompute()
    f = _ctx_frame(t)
    if f is not None and f in G_ST: return G_ST[f]
    return g_state_src(t)

_gw = {}
def g_world(t):
    f = _ctx_frame(t); key = ('f', f) if f is not None else ('s', round(t, 6))
    if key not in _gw:
        loc, rot, pose = g_state(t)
        _gw[key] = GG.fk(pose, loc, rot)
    return _gw[key]
def g_head_world(t): return Vector(GG.point(g_world(t), 'head_c'))
def g_pt(t, name): return Vector(GG.point(g_world(t), name))
def g_fwd(t):
    _, rot, _ = g_state(t); a = math.radians(rot[2])
    return Vector((math.sin(a), -math.cos(a), 0))
def g_visible(t): return t < 1.0 or (3.5 <= t < 5.0) or (DROP <= t < MORNING) or BEAT() == 'look'

# ------------------------------------------------------------ cast acting
def V3(*a): return tuple(a)
NOVA_SIT = (0.95, 1.3, -0.18)
NOVA_PRONE = (0.0, 2.0, -0.62)
LILY_P = (-0.6, 3.3, 0.0)
LILY_ROT = 167.0

def build_cast():
    lily = humanoid('lily', LILY_M, slim=True, extras=lily_extras)
    sm = MB(); face(sm, -2, 2, 5.6, HOLE, rows=2.4, d=0.02)
    face(sm, -2, 2, 5.6, flat('teeth', srgb('#ece6d6'), 0.4), rows=0.5, d=0.024)
    face(sm, -3, -1, 2, BROW_A, d=0.02); face(sm, 1, 3, 2, BROW_A, d=0.02)
    face(sm, -3, -1, 3, WHITE, d=0.018); face(sm, 1, 3, 3, WHITE, d=0.018)
    scream = sm.build('lily_scream', lily['head']); hide_when(scream, lambda t: 8.35 < t < 13.6)
    # crown on her head (falls off when she is yanked down at 9.85)
    cm = MB(); crown(cm); cr_ = cm.build('lily_crown', lily['head']); hide_when(cr_, lambda t: t < 9.88)
    # blocky blood cubes on her cheek / brow after the spray at the drop
    bl = MB(); rb = random.Random(19)
    for (x0, x1, row) in ((2, 4, 5), (3, 4, 6), (2, 3, 4), (-4, -3, 6), (1, 2, 7)):
        face(bl, x0, x1, row, BLOOD if rb.random() < 0.6 else BLOOD_DK, d=0.026)
    bl.box(0.255, 0.12, 0.2, 0.012, 0.06, 0.06, BLOOD)                     # side of the face
    for i in range(4): bl.box(0.18 - i * 0.012, 0.262, 0.24 - i * 0.05, P * 0.8, 0.012, P * 0.9, BLOOD_DK if i % 2 else BLOOD)   # drip line
    cb = bl.build('lily_blood', lily['head']); hide_when(cb, lambda t: t >= DROP + 0.15)
    nova = humanoid('nova', NOVA_M, slim=True, extras=nova_extras)
    # irises as separate objects (eyes slide to the window in shot 4)
    sc = MB(); face(sc, -3, -1, 3, WHITE, d=0.012); face(sc, 1, 3, 3, WHITE, d=0.012); sc.build('nova_sclera', nova['head'])
    irisL = MB(); face(irisL, -2, -1, 3, AMBER_E, d=0.016); irisL = irisL.build('nova_irisL', nova['head'])
    irisR = MB(); face(irisR, 1, 2, 3, AMBER_E, d=0.016); irisR = irisR.build('nova_irisR', nova['head'])
    slide = Tr([(0, 0), (5.35, 0, 'o'), (5.6, 1.0), (8.0, 1.0), (8.2, 0), (22, 0)])
    bake(irisL, 'location', 0, lambda t: slide(t) * P * 0.9)
    bake(irisR, 'location', 0, lambda t: slide(t) * P * 0.9)
    # flashlight beam (on while hiding)
    beam = light('nova_torch', 'SPOT', (0, 0, -0.83), 0, (1.0, 0.92, 0.75), 0.03)
    beam.parent = nova['arm1']; beam.data.spot_size = math.radians(60); beam.data.spot_blend = 0.5
    bake(beam.data, 'energy', 0, lambda t: 320.0 if 9.8 <= t < MORNING else 0.0, 'CONSTANT')
    torch_glow = MB(); torch_glow.box(0, 0, -0.823, 0.06, 0.06, 0.008, flat('torch_lens', (1.0, 0.95, 0.8), 0.2, emit=30))
    tg = torch_glow.build('torch_lens', nova['arm1']); hide_when(tg, lambda t: 9.8 <= t < MORNING)

    # ---- LILY
    def lily_vis(t): return t < 13.5
    rz_stand = Tr([(0, LILY_ROT), (DROP, LILY_ROT, 'o'), (DROP + 0.25, LILY_ROT + 65), (9.4, LILY_ROT + 65), (9.75, LILY_ROT + 80), (22, LILY_ROT + 80)])
    def rz_drag(t):
        d = lily_dir_s(t); return unwrap(math.degrees(math.atan2(-d.x, d.y)), LILY_ROT + 80)
    FALL0, FALL1 = 9.8, 9.93
    LILY_WIN = (0.05, 3.62)
    def lily_walk():
        """(position weight, turn weight, leg swing, head yaw, lean) for the walk to the window (tau 8-9.9) or None"""
        tau = RT()
        if not (8.0 <= tau < 9.9): return None
        wp = smooth((tau - 8.12) / 0.45) * (1 - smooth((tau - 9.05) / 0.6))
        turn = smooth((tau - 8.0) / 0.22) * (1 - smooth((tau - 9.6) / 0.25))
        walking = (8.12 <= tau < 8.6) or (9.05 <= tau < 9.65)
        leg = 30 * math.sin((tau - 8.12) * 2 * math.pi * 2.4) if walking else 0.0
        look = 34 * math.sin((tau - 8.6) / 0.42 * 2 * math.pi) if 8.6 <= tau < 9.02 else 0.0
        lean = 9 * smooth((tau - 8.55) / 0.15) * (1 - smooth((tau - 9.0) / 0.15))
        return wp, turn, leg, look, lean
    def lily_loc(t):
        if not lily_vis(t): return PARK
        lw = lily_walk()
        if lw and t < DROP:
            x, y = mix(LILY_P[0], LILY_WIN[0], lw[0]), mix(LILY_P[1], LILY_WIN[1], lw[0])
            return (x, y, LILY_P[2] + 0.015 * abs(math.sin(lw[2] / 30 * 1.57)))
        if t < FALL0: return (LILY_P[0] + (0.05 * math.sin(RT() * 2.1) if t < DROP else 0), LILY_P[1], LILY_P[2])
        f = LILY_FEET(t); u = smooth((t - FALL0) / (FALL1 - FALL0))
        return (f[0], f[1], 0.13 * u + 0.01 * math.sin(t * 40) * u)
    def lily_rz(t):
        lw = lily_walk()
        if lw and t < DROP: return rz_stand(t) + 176 * lw[1]
        if t < FALL0: return rz_stand(t)
        u = smooth((t - FALL0) / (FALL1 - FALL0)); return mix(rz_stand(FALL0), rz_drag(t), u)
    def _lw_add(fn, kind):
        def g(t):
            v = fn(t); lw = lily_walk()
            if not lw or t >= DROP: return v
            if kind == 'body': return (v[0] + lw[4], v[1], v[2])
            if kind == 'head': return (v[0], v[1], v[2] + lw[3])
            return v + (lw[2] if kind == 'leg1' else -lw[2])
        return g
    LB = dict(
        body=Tr([(0, (0, 0, 0)), (1.45, (0, 2, -4)), (2.05, (-4, -3, 48)), (2.95, (-4, -2, 52)), (3.45, (0, 0, 0)), (DROP, (0, 0, 0), 'o'), (DROP + 0.3, (8, 0, 0)), (9.85, (8, 0, 0), 'o'), (10.1, (26, 0, 6)), (22, (26, 0, 6))]),
        head=Tr([(0, (-4, 0, -48)), (1.5, (-6, 0, -44)), (2.1, (6, 4, 62)), (2.95, (8, 4, 66)), (3.45, (-4, 0, -58)), (3.6, (-4, 0, -60)), (5.6, (-4, 0, -60)), (6.2, (0, 0, -20)), (DROP, (0, 0, -20), 'o'),
                 (DROP + 0.15, (8, 0, 0)), (9.2, (10, 6, 0)), (22, (10, 6, 0))]),
        arm1=Tr([(0, (-4, 0, 4)), (1.5, (-4, 0, 4)), (2.1, (28, 0, 10)), (2.95, (30, 0, 12)), (3.45, (-4, 0, 4)), (DROP + 0.1, (-4, 0, 4), 'o'), (DROP + 0.45, (150, 0, -32)), (9.85, (150, 0, -32)), (10.1, (168, 0, -18)), (22, (168, 0, -18))]),
        **{'arm-1': Tr([(0, (20, 0, -6)), (DROP + 0.1, (20, 0, -6), 'o'), (DROP + 0.45, (146, 0, 32)), (9.85, (146, 0, 32)), (10.1, (165, 0, 18)), (22, (165, 0, 18))])},
        leg1=Tr([(0, 0), (DROP, 0, 'o'), (DROP + 0.3, -10), (22, -10)]),
        **{'leg-1': Tr([(0, 0), (DROP, 0, 'o'), (DROP + 0.3, 12), (22, 12)])})
    animate_humanoid(lily, dict(loc=lily_loc, rotz=lily_rz, body=_lw_add(LB['body'], 'body'), head=_lw_add(LB['head'], 'head'),
                                arm1=LB['arm1'], **{'arm-1': LB['arm-1']}, leg1=_lw_add(LB['leg1'], 'leg1'), **{'leg-1': _lw_add(LB['leg-1'], 'leg-1')}))
    # yanked off her feet onto her back (root pivots on the feet), then dragged; arms flail
    bake(lily['root'], 'rotation_euler', 0, lambda t: math.radians(0.0 if t < FALL0 else 90.0 * smooth((t - FALL0) / (FALL1 - FALL0))))
    for s_ in (-1, 1):
        ar = lily['arm%d' % s_]
        fc = ar.animation_data.action.fcurves
        for kp_i, f in enumerate(ALLF):
            t = SRC(T(f)); tr_ = T(f)
            if t >= 9.9:
                for ax in range(3):
                    cv = fc.find('rotation_euler', index=ax)
                    kp = cv.keyframe_points[kp_i]; co = kp.co
                    kp.co = (co[0], co[1] + math.radians((26 * noise1(tr_ * 3, 60 + ax + s_ * 5)) if ax != 1 else 0))

    NH1 = Tr([(0, (-18, 0, 0)), (1.5, (-20, 0, 4)), (2.3, (-20, 0, 4), 'o'), (2.6, (-2, 0, -8)), (3.2, (0, 0, -12)), (3.5, (-14, 0, 0)), (5.15, (-18, 0, 0), 'o'), (5.45, (-4, 0, -6)), (5.9, (-2, 0, -10)), (6.4, (0, 0, -26)),
              (DROP, (0, 0, -26), 'o'), (DROP + 0.2, (6, 0, 30)), (9.8, (6, 0, 30))])
    NH2 = Tr([(9.8, (78, 0, 0)), (11.6, (78, 0, -6)), (12.2, (80, 0, 14)), (13.5, (80, 0, 18))])
    # ---- NOVA: reading (sitting) -> eyes to the window -> jolt -> prone under the table -> gone in the morning
    PT = Tr([(0, (70, 0, 12)), (1.3, (70, 0, 12)), (1.6, (84, 0, 26)), (1.8, (88, 0, 18)), (2.15, (84, 0, -14)), (2.5, (70, 0, 12)), (22, (70, 0, 12))])   # page turn
    def nloc(t):
        if t < 1.0: return PARK      # the hook is a flash-forward: the book alone on the table
        if t < 9.8: return NOVA_SIT if t < DROP + 0.15 else mix(NOVA_SIT, (NOVA_SIT[0], NOVA_SIT[1], -0.12), smooth((t - DROP - 0.15) / 0.2))
        if t < MORNING: return NOVA_PRONE
        return PARK
    animate_humanoid(nova, dict(
        loc=nloc,
        rotz=lambda t: 90.0 if t < 9.8 else 180.0,
        body=lambda t: ((-8, 0, 0) if t < DROP else mix((-8, 0, 0), (10, 0, -10), smooth((t - DROP) / 0.25))) if t < 9.8 else (-85, 0, 0),
        head=lambda t: (NH1(t) if t < 9.8 else tuple(a + b for a, b in zip(NH2(t), (2.5 * noise1(RT() * 4, 301), 0, 3 * noise1(RT() * 3, 302))))),
        arm1=lambda t: (PT(t) if t < DROP else mix((70, 0, 12), (105, 0, 20), smooth((t - DROP) / 0.25))) if t < 9.8 else (164, 0, 6),
        **{'arm-1': lambda t: ((66, 0, -12) if t < DROP else mix((66, 0, -12), (110, 0, -20), smooth((t - DROP) / 0.25))) if t < 9.8 else (170, 0, -14)},
        leg1=lambda t: 88.0 if t < 9.8 else -84.0,
        **{'leg-1': lambda t: 88.0 if t < 9.8 else -86.0}))

    return lily, nova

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
        bake_vec(ob, 'location', lambda t, ph=ph, sp=sp, g=g: (0.05 * math.sin(RT() * 0.7 + ph), 0.06 * math.sin(RT() * 0.5 + ph * 2) + since(MORNING) * 0.02 * (1 if g % 2 else -1),
                                                              sp * math.sin(RT() * 0.9 + ph) - since(MORNING) * 0.03) if t >= MORNING else PARK)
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

# ------------------------------------------------------------ BLOOD FX (blocky cubes only, never realistic gore)
CROWN_C0 = Vector((-0.62, 3.25, 1.95)); CROWN_V = Vector((0.25, 0.5, 1.2)); CROWN_T0 = 9.88
CROWN_TL = (CROWN_V.z + math.sqrt(CROWN_V.z ** 2 + 4 * 4.9 * (CROWN_C0.z - 0.03))) / 9.8
CROWN_END = CROWN_C0 + Vector((CROWN_V.x, CROWN_V.y, 0)) * CROWN_TL
G9 = 9.8
def cube_ob(name, size, mat):
    m = MB(); m.box(0, 0, 0, size[0], size[1], size[2], mat); return m.build(name)

def falling_cube(name, t_birth, p0, v0, size, mat, floor=0.0, life=1.2, stick=True, flat_on_floor=True, until=99.0):
    """one blood cube: born at t_birth at p0 with velocity v0, falls, lands as a flat square (stays) or vanishes"""
    ob = cube_ob(name, size, mat); p0 = Vector(p0); v0 = Vector(v0)
    tl = None
    a, b, c = -4.9, v0.z, p0.z - floor - size[2] / 2
    disc = b * b - 4 * a * c
    if disc >= 0: tl = (-b - math.sqrt(disc)) / (2 * a)
    def pos(t):
        if t < t_birth or t >= until: return PARK
        dt = since(t_birth)
        if tl is not None and dt >= tl:
            if not stick or dt > life + tl and not stick: return PARK
            q = p0 + v0 * tl; return (q.x, q.y, floor + 0.004)
        q = p0 + v0 * dt + Vector((0, 0, -4.9 * dt * dt)); return tuple(q)
    bake_vec(ob, 'location', pos)
    if flat_on_floor and tl is not None:
        bake_vec(ob, 'scale', lambda t: (1.6, 1.6, 0.18) if (t >= t_birth and since(t_birth) >= tl) else (1.0, 1.0, 1.25 if t >= t_birth else 1.0), interp='CONSTANT')
    if not stick and tl is not None:
        hide_when(ob, lambda t: t_birth <= t and since(t_birth) < tl)
    return ob, (t_birth + tl if tl is not None else None), (p0 + v0 * tl if tl is not None else None)

def cube_burst(name, t0, origin, n, direction, spread, speed, seed, planes, size=(0.025, 0.06), until=99.0):
    """spray of blood cubes; each sticks to the first plane it hits. planes: list of (axis 0/1/2, value, sign of approach)"""
    rr = random.Random(seed); direction = Vector(direction).normalized()
    for i in range(n):
        s_ = rr.uniform(*size)
        d = (direction + Vector((rr.gauss(0, spread), rr.gauss(0, spread), rr.gauss(0, spread)))).normalized()
        v = d * speed * rr.uniform(0.6, 1.3); p0 = Vector(origin) + Vector((rr.gauss(0, 0.05), rr.gauss(0, 0.05), rr.gauss(0, 0.05)))
        hit_t, hit_p, hit_ax = None, None, None
        for k in range(1, 200):   # march to the first hit
            dt = k * 0.01; p = p0 + v * dt + Vector((0, 0, -4.9 * dt * dt))
            for (ax, val, sg) in planes:
                if (p[ax] - val) * sg >= 0:
                    hit_t, hit_p, hit_ax = dt, p.copy(), ax; hit_p[ax] = val - sg * 0.004; break
            if hit_t: break
        ob = cube_ob('%s_%d' % (name, i), (s_, s_, s_), BLOOD if rr.random() < 0.65 else BLOOD_DK)
        sq = [1.0, 1.0, 1.0]
        if hit_ax is not None: sq[hit_ax] = 0.2; sq = [c * (1.5 if j != hit_ax else 1) for j, c in enumerate(sq)]
        def pos(t, p0=p0, v=v, ht=hit_t, hp=hit_p):
            if t < t0 or t >= until: return PARK
            dt = since(t0)
            if ht is not None and dt >= ht: return tuple(hp)
            return tuple(p0 + v * dt + Vector((0, 0, -4.9 * dt * dt)))
        bake_vec(ob, 'location', pos)
        bake_vec(ob, 'scale', lambda t, ht=hit_t, sq=tuple(sq): sq if (ht is not None and t >= t0 and since(t0) >= ht) else (1, 1, 1), interp='CONSTANT')

def blood_fx(cast):
    lily, nova = cast
    # --- HOOK: drops from the creature's mouth onto Nova's open book; the first SPLATS on the page on frame 3
    PAGE_Z = TOP_Z + 0.015 + 0.0275
    BOOKP = Vector((0.45, 1.3, PAGE_Z))
    hits = [(0.0667, BOOKP + Vector((0.02, 0.01, 0)), 0.2)]
    falling_cube('bk_drop0', -0.2, BOOKP + Vector((0.02, 0.01, 0.0)) + Vector((0, 0, 4.9 * (0.2 + 0.0667) ** 2)), (0, 0, 0), (0.028, 0.028, 0.04), BLOOD, floor=PAGE_Z, stick=True, until=1.0)
    for k, tb in enumerate((0.2, 0.36, 0.52)):
        m = g_pt(tb, 'mouth')
        _, tl_, pl_ = falling_cube('bk_drop%d' % (k + 1), tb, m + Vector((0, 0, -0.06)), (0, 0, -0.3), (0.024, 0.024, 0.035), BLOOD_DK if k % 2 else BLOOD, floor=PAGE_Z, stick=True, until=1.0)
        if tl_ is not None: hits.append((tl_, pl_, 0.13))
    # page splat decals pop in at each impact, plus little cubes bouncing off the page
    for k, (tt_, pp, sz) in enumerate(hits):
        d = decal('page_splat%d' % k, (pp.x, pp.y, PAGE_Z + 0.002 + k * 0.0004), sz, 40 + k, 0.5 * k,
                  visible=lambda t, tt_=tt_: tt_ - 0.001 <= t < 1.0)
        bake_vec(d, 'scale', lambda t, tt_=tt_: (1,) * 3 if t > tt_ + 0.07 else tuple([0.4 + 0.6 * clamp((t - tt_) / 0.07)] * 3))
    cube_burst('bk_splash', 0.0667, BOOKP + Vector((0.02, 0.01, 0.02)), 10, (0, 0, 1), 0.9, 1.2, 77, [(2, PAGE_Z, -1)], size=(0.008, 0.016), until=1.0)
    # --- WINDOW: bloody blocky handprint pressed on the glass, smearing down with the palm (stays till morning)
    hp = MB(); rb = random.Random(5)
    px = 0.018
    for (gx, gz) in [(x, z) for x in range(-2, 3) for z in range(-2, 3) if abs(x) + abs(z) < 4] + [(f, 3 + k) for f in (-2, -1, 0, 1) for k in range(2 + (f in (-1, 0)))] + [(3, 0), (3, 1)]:
        hp.box(gx * px, 0, gz * px, px * 1.02, 0.003, px * 1.02, BLOOD if rb.random() < 0.7 else BLOOD_DK)
    hand_ob = hp.build('glass_hand', loc=(1.16, 4.054, 1.79))
    hide_when(hand_ob, lambda t: t >= 3.92)
    sm = MB()
    for i in range(14):
        for gx in range(-2, 3):
            if rb.random() < 0.82: sm.box(gx * px + rb.uniform(-0.002, 0.002), 0, -i * px * 1.0, px, 0.003, px * rb.uniform(0.9, 1.6), BLOOD if rb.random() < 0.6 else BLOOD_DK)
    smear = sm.build('glass_smear', loc=(1.18, 4.0535, 1.76))
    hide_when(smear, lambda t: t >= 4.16)
    bake(smear, 'scale', 2, lambda t: clamp((t - 4.16) / 0.84) * 2.2 if t < 5.0 else 2.2)
    for i in range(5):   # drips running down from the smear
        dob = cube_ob('glass_drip%d' % i, (0.012, 0.003, 0.03), BLOOD)
        x = 1.13 + i * 0.02; t_ = 4.4 + i * 0.1
        bake_vec(dob, 'location', lambda t, x=x, t_=t_: (x, 4.053, 1.5 - 0.35 * clamp((t - t_) / 1.2)) if t >= t_ else PARK)
    # --- DROP: the burst of blood cubes sprays across the door wall (Lily is hit off-screen, frame left)
    cube_burst('spray', DROP + 0.12, (2.25, 1.75, 1.35), 70, (1.0, -0.35, 0.05), 0.28, 6.5, 81, [(0, 2.99, 1), (2, 0.0, -1), (1, 0.03, -1)])
    cube_burst('spray2', DROP + 0.16, (2.0, 2.2, 1.25), 40, (1.0, 0.1, 0.2), 0.35, 5.0, 82, [(0, 2.99, 1), (2, 0.0, -1), (1, 3.99, 1)])
    # --- 7a/7b: drips from the grin's teeth / chin and the claws while it charges
    for k, tb in enumerate([8.45 + 0.13 * i for i in range(10)]):
        c = g_pt(tb, 'chin')
        falling_cube('chin_drip%d' % k, tb, c + Vector((0.01 * (k % 3 - 1), 0, -0.02)), (0, 0, -0.2), (0.02, 0.02, 0.03), BLOOD if k % 2 else BLOOD_DK, floor=0.0, stick=True)
    for k, tb in enumerate([9.25 + 0.17 * i for i in range(6)]):
        c = g_pt(tb, 'tipR' if k % 2 else 'tipL')
        falling_cube('claw_drip%d' % k, tb, c + Vector((0, 0, 0.03)), (0, 0, 0), (0.02, 0.02, 0.025), BLOOD, floor=0.0, stick=True)
    # --- the drag: a long blocky blood trail smeared on the floorboards behind Lily (stays till morning)
    tr = random.Random(13); buckets = {}
    t = 9.9
    while t < 13.35:
        f = Vector(LILY_FEET(t) + (0.0,)); d = lily_dir_s(t); side = Vector((-d.y, d.x, 0))
        hip = f - d * 0.85
        for j in range(2):
            p = hip + side * tr.gauss(0, 0.09) - d * tr.uniform(-0.1, 0.25)
            if -2.9 < p.x < 2.98 and -2.9 < p.y < 3.95 or p.x > 3.0:
                key = round(t * 10)
                buckets.setdefault(key, []).append((p, tr.uniform(0.05, 0.12), tr.uniform(0.04, 0.09), tr.random() < 0.65))
        t += 1 / 60
    for key, items in buckets.items():
        m = MB()
        for (p, w, l, light_) in items:
            m.box(p.x, p.y, 0.004, w, l, 0.006, BLOOD if light_ else BLOOD_DK)
        ob = m.build('trail_%d' % key); hide_when(ob, lambda t, k=key: t >= k / 10.0 + 0.05)
    # --- crown flies off as she is yanked down; lands on the floor and stays (morning clue)
    cm = MB(); crown(cm, z0=0.0, y_front=0.25); cob = cm.build('crown_fall')
    c0, cv, CR0, tl = CROWN_C0, CROWN_V, CROWN_T0, CROWN_TL
    def cpos(t):
        if t < CR0: return PARK
        dt = min(since(CR0), tl); p = c0 + cv * dt + Vector((0, 0, -4.9 * dt * dt))
        if dt >= tl: p.z = -0.02
        return tuple(p)
    bake_vec(cob, 'location', cpos)
    bake_vec(cob, 'rotation_euler', lambda t: (0, 0, 0) if t < CR0 else ((0.0, 0.0, 2.5) if since(CR0) >= tl else (8 * since(CR0), 5 * since(CR0), 12 * since(CR0))))
    # --- table: blood pooled on the top edge drips down in front of Nova under the table
    te = MB()
    for i in range(9):
        x = -0.35 + i * 0.07 + tr.uniform(-0.02, 0.02)
        te.box(x, 0.805, TOP_Z - 0.02 - tr.uniform(0, 0.05), 0.03, 0.012, tr.uniform(0.03, 0.09), BLOOD if i % 3 else BLOOD_DK)
        te.box(x, 0.86, TOP_Z + 0.003, 0.06, 0.12, 0.006, BLOOD_DK if i % 2 else BLOOD)
    tob = te.build('table_blood'); hide_when(tob, lambda t: t >= 10.3)
    for k, tb in enumerate([10.4 + 0.19 * i for i in range(17)]):
        x = (-0.2, 0.12, -0.05, 0.2)[k % 4]
        falling_cube('table_drip%d' % k, tb, (x, 0.8, TOP_Z - 0.09), (0, 0, 0), (0.022, 0.022, 0.035), BLOOD if k % 2 else BLOOD_DK, floor=0.0, stick=True)
    return CROWN_END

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
        gut = 11.0 <= RT() < 13.5                     # candle gutters (11-12) and keeps shivering until the drop
        sh = 0.55 if (gut or 6.5 < t < 8.0) else 0.16
        e = base * (1 + sh * noise1(RT() * 2.2, 5, (3.1, 7.7, 13.3)))
        if 11.0 <= RT() < 12.0: e *= 1 - 0.55 * max(0.0, math.sin((RT() - 11.0) * 9.0)) ** 4   # near-outs (guttering)
        return e
    bake(cl.data, 'energy', 0, cflick)
    fl = MB(); fl.box(0, 0, 0.0, 0.03, 0.03, 0.07, FLAME); fl.box(0, 0, -0.02, 0.02, 0.02, 0.03, flat('flame_core', (1.0, 0.9, 0.6), 0.5, emit=80))
    flame = fl.build('flame', loc=FLAME_P)
    hide_when(flame, lambda t: t < DROP)
    gutf = lambda t: 6.5 < t < 8 or 11.0 <= RT() < 13.5
    bake(flame, 'scale', 2, lambda t: max(0.25, 1 + (0.5 if gutf(t) else 0.15) * noise1(RT() * 3, 9, (5.1, 9.3, 17.0))
                                         - (0.6 * max(0.0, math.sin((RT() - 11.0) * 9.0)) ** 4 if 11.0 <= RT() < 12.0 else 0.0)))
    bake(flame, 'rotation_euler', 1, lambda t: math.radians((14 if gutf(t) else 3) * noise1(RT() * 3, 10, (4.1, 8.3, 15.0))))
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
    # 3: candle spill from inside onto the grinner's face at the glass (+ the moon behind it gives the rim)
    zf = light('g_face', 'POINT', (0.85, 3.62, 1.62), 0, (1.0, 0.72, 0.45), 0.2)
    bake(zf.data, 'energy', 0, lambda t: 70.0 if (3.5 <= t < 5.0 or BEAT() == 'look') else 0.0, 'CONSTANT')
    zr = light('g_winrim', 'POINT', (0.2, 4.75, 2.05), 0, (0.45, 0.75, 1.0), 0.1)
    bake(zr.data, 'energy', 0, lambda t: 30.0 if (3.5 <= t < 5.0 or BEAT() == 'look') else 0.0, 'CONSTANT')
    # look beat: soft moon key on the cat's face from the window side
    ck = light('cat_look_key', 'POINT', (1.7, 2.75, 1.45), 0, (0.6, 0.72, 1.0), 0.2)
    bake(ck.data, 'energy', 0, lambda t: 9.0 if BEAT() in ('look', 'catwatch') else 0.0, 'CONSTANT')
    # 5b: rim light on the door lever so the turning handle reads
    hrim = light('handle_rim', 'SPOT', (2.45, 1.45, 1.55), 0, (0.75, 0.85, 1.0), 0.08); aim(hrim, (2.97, 0.82, 1.0))
    hrim.data.spot_size = math.radians(60); hrim.data.spot_blend = 0.5
    bake(hrim.data, 'energy', 0, lambda t: 110.0 if 7.2 <= t < DROP else 0.0, 'CONSTANT')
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
    bake(rf.data, 'energy', 0, lambda t: (300.0 if DROP <= t < DROP + 0.05 else (150.0 if 8.5 <= t < 8.54 else 0.0)), 'CONSTANT')   # v5: shorter flashes
    # v5: more light on the creature at the drop (peek + crawl-in): cool key from inside the room towards the door
    dk = light('drop_key', 'AREA', (1.7, -0.6, 1.5), 0, (0.75, 0.85, 1.0), 1.2); aim(dk, (3.1, 0.5, 0.9))
    bake(dk.data, 'energy', 0, lambda t: 260.0 if DROP <= t < 8.75 else 0.0, 'CONSTANT')
    # peer beat: Nova's side of the table lights the face that lowers under the edge
    pk = light('peer_face', 'POINT', (0.3, 1.0, 0.3), 0, (0.85, 0.85, 1.0), 0.15)
    bake(pk.data, 'energy', 0, lambda t: 22.0 if BEAT() == 'peer' else 0.0, 'CONSTANT')
    # morning sun through the door/window + soft sky fill
    sun = light('sun', 'SUN', (0, 0, 30), 0, (1.0, 0.9, 0.75)); sun.data.angle = math.radians(1.5)
    sun.rotation_euler = Vector((-0.86, 0.05, -0.5)).to_track_quat('-Z', 'Y').to_euler()
    bake(sun.data, 'energy', 0, lambda t: 0.0 if night_on(t) else 5.5, 'CONSTANT')
    dfill = light('day_fill', 'AREA', (0.0, 0.5, 2.7), 0, (1.0, 0.92, 0.8), 5.0); aim(dfill, (0.0, 0.5, 0.0))
    bake(dfill.data, 'energy', 0, lambda t: 0.0 if night_on(t) else 900.0, 'CONSTANT')
    # morning roof shot: warm bounce from below/front so the cat and the roof edge read against the sky
    rf2 = light('roof_fill', 'AREA', (0.6, -6.0, 7.2), 0, (1.0, 0.85, 0.7), 2.5); aim(rf2, (0.0, -3.7, 8.3))
    bake(rf2.data, 'energy', 0, lambda t: 260.0 if t >= 17.0 else 0.0, 'CONSTANT')
    # HOOK: warm candle glow on the open book, then the candle light from below on the face on the ceiling, red flash f6
    hk = light('hook_key', 'POINT', (0.36, 1.14, 1.17), 0, (1.0, 0.6, 0.3), 0.08)
    def hook_e(t):
        if t >= 1.0: return 0.0
        u = clamp((t + 0.02) / 0.08)
        return 64.0 * u * (1 + 0.25 * noise1(t * 4, 77, (6.1, 11.3, 17.9)))
    bake(hk.data, 'energy', 0, hook_e)
    hc0 = g_head_world(0.5)
    hu = light('hook_up', 'POINT', (hc0.x + 0.05, hc0.y - 0.25, hc0.z - 0.55), 0, (1.0, 0.55, 0.25), 0.1)
    bake(hu.data, 'energy', 0, lambda t: (30.0 * (1 + 0.3 * noise1(t * 4, 78, (6.1, 11.3, 17.9)))) if 0.1 <= t < 1.0 else 0.0)
    hrim = light('hook_rim', 'POINT', (hc0.x - 0.4, hc0.y + 0.6, hc0.z + 0.35), 0, (0.45, 0.75, 1.0), 0.1)
    bake(hrim.data, 'energy', 0, lambda t: 40.0 if 0.1 <= t < 1.0 else 0.0, 'CONSTANT')
    hr = light('hook_red', 'POINT', (hc0.x + 0.3, hc0.y - 0.4, hc0.z - 0.1), 0, (1.0, 0.03, 0.02), 0.2)
    bake(hr.data, 'energy', 0, lambda t: 60.0 if 0.1667 <= t < 0.2 else (22.0 if 0.2 <= t < 0.2167 else 0.0), 'CONSTANT')   # short red flash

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

# cat head positions for the new cat shots (crate CR = (2.3, 2.05, 0.8); head pivot (0, 0.24, 0.32) in the cat frame)
CAT_WATCH_EYE = Vector((2.02, 1.78, 1.2)); CAT_WATCH_DIR = Vector((-0.927, -0.375, 0.0))        # root 150 deg, head yaw -38
CAT_LOOK_EYE = Vector((2.0, 2.31, 1.2)); CAT_LOOK_DIR = Vector((-0.545, 0.839, 0.0))           # root 60 deg, head yaw -27
WIN_FACE = Vector((0.73, 4.12, 1.7))
NOVA_FACE = Vector((0.0, 1.05, 0.42))
def ots_cam(u, t):   # over the grinner's shoulder / back of its head, looking under the table at Nova
    h = g_head_world(t); fw = g_fwd(t); sd = Vector((-fw.y, fw.x, 0))
    return h - fw * (0.42 - 0.06 * smooth(u)) + sd * 0.24 + Vector((0, 0, 0.12))

# Shots in OUTPUT time (tau). cam/tgt get (u, s): u = progress through the shot (real clock), s = source time.
SHOTS = [
    # 1 HOOK (0-1): ECU on the open book, a blood cube splats on the page (closer + lit), whip up to the grinner on the ceiling
    dict(n='01_hook', t0=0.0, t1=1.0, cam=lambda u, t: Vector((0.3, 1.08, 1.15)).lerp(Vector((0.24, 1.05, 1.36)), smooth(clamp((t - 0.2) / 0.8))),
         tgt=lambda u, t: Vector((0.46, 1.3, 0.945)).lerp(g_head_world(t) + Vector((0, 0, -0.03)), 1 - (1 - clamp((t - 0.085) / 0.1)) ** 2 if t > 0.085 else 0.0),
         lens=(32, 34), roll=-4, shake=0.004, still=0.45, fill=(4.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 2 (1-3.9) cabin master: Nova reading by the candle, Lily by the window, the cat awake on the crate by the door
    dict(n='02_cabin', t0=1.0, t1=3.9, cam=L2((-1.7, -1.3, 1.5), (-1.5, -1.02, 1.45)), tgt=L2((0.55, 2.3, 1.2), (0.6, 2.25, 1.2)),
         lens=(21, 22), roll=0, shake=0.003, still=2.0, fill=(80.0, (0.55, 0.65, 1.0)), fstop=5.6),
    # 2b (3.9-5) over the cat's shoulder: the cat by the door watches the girls (new)
    dict(n='02b_catwatch', t0=3.9, t1=5.0, cam=L2(CAT_WATCH_EYE - CAT_WATCH_DIR * 0.62 + Vector((0.375, -0.927, 0)) * -0.22 + Vector((0, 0, 0.08)),
                                                  CAT_WATCH_EYE - CAT_WATCH_DIR * 0.5 + Vector((0.375, -0.927, 0)) * -0.2 + Vector((0, 0, 0.06)), 'l'),
         tgt=L2(CAT_WATCH_EYE + CAT_WATCH_DIR * 0.9 + Vector((0, 0, -0.1)), CAT_WATCH_EYE + CAT_WATCH_DIR * 0.9 + Vector((0, 0, -0.08))),
         lens=(30, 33), roll=2, shake=0.002, still=4.4, fill=(20.0, (0.6, 0.7, 1.0)), fstop=4.0, focus=lambda u, t, p: (p - CAT_WATCH_EYE).length),
    # 3 (5-7) window: the grinner rises into the glass, SCRATCHES / slaps the pane, the bloody palm smears down
    dict(n='03_window', t0=5.0, t1=7.0, cam=L2((0.95, 3.15, 1.7), (0.93, 3.34, 1.72)), tgt=L2((0.94, 4.1, 1.66), (0.92, 4.1, 1.68)),
         lens=(20, 23), roll=2, shake=0.003, still=6.4, fill=(18.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 4 (7-8) slow push on Nova's face, eyes slide to the window
    dict(n='04_nova_push', t0=7.0, t1=8.0, cam=L2((-0.78, 0.72, 1.62), (-0.42, 0.84, 1.6), 'l'), tgt=L2((0.76, 1.3, 1.45), (0.76, 1.3, 1.48)),
         lens=(32, 36), roll=0, shake=0.002, still=7.6, fill=(26.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 4b (8-9) Lily walks to the window, leans in, looks left and right: nothing but rain (new)
    dict(n='04b_lily_window', t0=8.0, t1=9.0, cam=L2((-0.3, 2.25, 1.6), (0.0, 2.75, 1.62)), tgt=L2((0.1, 3.6, 1.5), (0.75, 4.05, 1.55)),
         lens=(24, 28), roll=0, shake=0.003, still=8.7, fill=(40.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 4c (9-9.7) the cat turns on the crate towards the window (new)
    dict(n='04c_cat_look', t0=9.0, t1=9.7, cam=L2(CAT_LOOK_EYE + CAT_LOOK_DIR * 0.58 + Vector((-0.1, -0.065, 0.04)), CAT_LOOK_EYE + CAT_LOOK_DIR * 0.44 + Vector((-0.08, -0.05, 0.03))),
         tgt=L2(CAT_LOOK_EYE + Vector((0, 0, -0.02)), CAT_LOOK_EYE), lens=(40, 46), roll=0, shake=0.002, still=9.5, fill=(10.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 4d (9.7-10.45) over the cat: the grinner's face pressed on the glass, staring back at the cat (new)
    dict(n='04d_grin_glass', t0=9.7, t1=10.45, cam=L2(CAT_LOOK_EYE - CAT_LOOK_DIR * 0.42 + Vector((0.12, -0.08, 0.1)), CAT_LOOK_EYE - CAT_LOOK_DIR * 0.3 + Vector((0.1, -0.06, 0.1))),
         tgt=L2(WIN_FACE, WIN_FACE + Vector((0, 0, 0.01))), lens=(32, 40), roll=-2, shake=0.002, still=10.2, fill=(8.0, (0.6, 0.7, 1.0)), fstop=4.0),
    # 4e (10.45-11) cat eye close-up, a short red slit flash (new)
    dict(n='04e_cat_eye', t0=10.45, t1=11.0, cam=L2(CAT_LOOK_EYE + CAT_LOOK_DIR * 0.28 + Vector((-0.03, 0, 0.01)), CAT_LOOK_EYE + CAT_LOOK_DIR * 0.21 + Vector((-0.025, 0, 0.01))),
         tgt=L2(CAT_LOOK_EYE, CAT_LOOK_EYE), lens=(50, 58), roll=0, shake=0.0015, still=10.7, fill=(5.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 5a (11-12) the candle gutters
    dict(n='05a_candle', t0=11.0, t1=12.0, cam=L2((-0.85, 0.55, 1.18), (-0.8, 0.62, 1.17)), tgt=L2((CANDLE[0], CANDLE[1], TOP_Z + 0.16), (CANDLE[0], CANDLE[1], TOP_Z + 0.17)),
         lens=(48, 52), roll=0, shake=0.001, still=11.5, fill=(0.0, (0.55, 0.65, 1.0)), fstop=2.0),
    # 5b (12-13.5) TWIST: the cat crouches, leaps, hangs on the door lever and pulls it down
    dict(n='05b_cat_lever', t0=12.0, t1=13.5, cam=L2((2.12, -0.6, 1.2), (2.22, -0.42, 1.14), 'l'), tgt=lambda u, t: Vector((2.55, 1.55, 0.98)).lerp(Vector((2.86, 0.78, 0.9)), smooth(clamp((t - 7.22) / 0.3))),
         lens=(22, 25), roll=-3, shake=0.002, still=13.0, fill=(55.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 6 (13.5-14) DROP: door bursts, the grinner peeks in at head height, then drops into the spider crawl
    dict(n='06_drop', t0=13.5, t1=14.0, cam=L2((0.9, 0.05, 0.32), (0.75, 0.05, 0.3)), tgt=L2((3.0, 0.55, 0.62), (2.6, 0.5, 0.5)),
         lens=(17, 17), roll=4, shake=0.05, still=13.72, fill=(90.0, (0.6, 0.7, 1.0)), fstop=5.6),
    # 7a (14-15) Lily screams
    dict(n='07a_lily_scream', t0=14.0, t1=15.0, cam=L2(LILY_HEAD + LILY_FWD * 1.35 + Vector((0, 0, -0.05)), LILY_HEAD + LILY_FWD * 1.12 + Vector((0, 0, -0.04))),
         tgt=L2(LILY_HEAD + Vector((0, 0, -0.08)), LILY_HEAD + Vector((0, 0, -0.08))), lens=(32, 34), roll=5, shake=0.02, still=14.5, fill=(30.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 7b (15-15.7) grin close-up while it charges
    dict(n='07b_grin_cu', t0=15.0, t1=15.7, cam=grin_cam(0.5, -0.42, 0.1), tgt=grin_tgt, lens=(30, 30), roll=-12, shake=0.02, still=15.4, fill=(30.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 7c (15.7-17.6) dutch wide: Lily yanked off her feet and DRAGGED by the ankle, blood trail, crown flies off
    dict(n='07c_dutch', t0=15.7, t1=17.6, cam=L2((-1.55, 0.45, 2.4), (-1.3, 0.4, 2.3)), tgt=L2((-0.1, 2.75, 0.2), (0.85, 1.95, 0.12)),
         lens=(18, 19), roll=-18, shake=0.04, still=16.3, fill=(110.0, (0.55, 0.65, 1.0)), fstop=5.6),
    # 8a (17.6-18.6) Nova under the table with her flashlight, blood dripping off the edge
    dict(n='08a_hide', t0=17.6, t1=18.6, cam=L2((0.15, -0.75, 0.42), (0.12, -0.6, 0.42), 'l'), tgt=L2((0.0, 1.05, 0.42), (0.0, 1.05, 0.42)),
         lens=(30, 33), roll=0, shake=0.004, still=18.1, fill=(70.0, (0.55, 0.65, 1.0)), fstop=2.8),
    # 8p1 (18.6-19.6) from beside Nova's head: the grinner scuttles up and lowers its face under the table edge (new)
    dict(n='08p1_peer', t0=18.6, t1=19.6, cam=L2((0.42, 1.2, 0.3), (0.38, 1.12, 0.31)), tgt=L2((0.0, 0.3, 0.38), (0.03, 0.4, 0.42)),
         lens=(24, 28), roll=3, shake=0.004, still=19.45, fill=(25.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 8p2 (19.6-20.6) over the shoulder: the back of its egg head, Nova's terrified face beyond it (new)
    dict(n='08p2_ots', t0=19.6, t1=20.6, cam=ots_cam, tgt=lambda u, t: NOVA_FACE, lens=(28, 32), roll=-4, shake=0.003, still=20.1, fill=(18.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 8a2 (20.6-21.8) side two-shot under the table: Nova frozen, the grin withdraws and it crawls away (new)
    dict(n='08a2_side', t0=20.6, t1=21.8, cam=L2((-0.62, 0.8, 0.3), (-0.55, 0.85, 0.31)), tgt=L2((0.02, 0.95, 0.4), (0.05, 0.95, 0.4)),
         lens=(26, 28), roll=0, shake=0.003, still=20.75, fill=(45.0, (0.6, 0.7, 1.0)), fstop=2.8),
    # 8b (21.8-23) floor level: its legs pass the table and it backs out through the moonlit doorway dragging Lily
    dict(n='08b_legs', t0=21.8, t1=23.0, cam=L2((1.5, 1.62, 0.26), (1.55, 1.55, 0.28)), tgt=L2((2.3, 0.3, 0.38), (3.3, 0.5, 0.6)),
         lens=(19, 21), roll=0, shake=0.006, still=22.4, fill=(35.0, (0.55, 0.65, 1.0)), fstop=4.0),
    # 9 (23-25.5) morning crane: starts on the fallen crown (now framed higher) + the blood trail, rises to the creaking door
    dict(n='09_morning', t0=23.0, t1=25.5, cam=lambda u, t: Vector((-1.75, 1.85, 0.55)).lerp(Vector((-1.4, 1.15, 1.65)), 1 - (1 - u) ** 2) + Vector((0.3 * math.sin(u * math.pi), 0, 0)),
         tgt=lambda u, t: (CROWN_END + Vector((0, 0, -0.3))).lerp(Vector((2.9, 0.55, 0.95)), smooth(u)),
         lens=(18, 23), roll=0, shake=0.002, still=23.6, fill=(0.0, (1.0, 0.9, 0.8)), fstop=5.6),
    # 10 (25.5-28.5) roof: the cat licks its bloody paw (raised above the roof edge), looks into the lens, red slit; title
    dict(n='10_roof_cat', t0=25.5, t1=28.5, cam=L2((0.75, -5.5, 8.05), (0.55, -5.15, 8.15)), tgt=L2((0.0, -3.8, 8.3), (0.0, -3.82, 8.33)),
         lens=(46, 52), roll=0, shake=0.002, still=26.2, fill=(60.0, (1.0, 0.9, 0.8)), fstop=4.0),
    # 11 (28.5-30) loop tail: push into the cat's eye -> pupil -> black (matches the dark opening of shot 1)
    dict(n='11_loop', t0=28.5, t1=30.0, cam=L2((CAT_EYE.x + 0.12, CAT_EYE.y - 0.75, CAT_EYE.z + 0.05), (CAT_EYE.x, CAT_EYE.y - 0.045, CAT_EYE.z), 'i'),
         tgt=L2(CAT_EYE + Vector((0, 0, 0.0)), CAT_EYE), lens=(40, 70), roll=0, shake=0.0015, still=29.4, fill=(6.0, (1.0, 0.9, 0.8)), fstop=2.8),
]
def shot_at_tau(tau):
    cur = SHOTS[0]
    for s_ in SHOTS:
        if s_['t0'] <= tau + 1e-9: cur = s_
    return cur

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
        def state(f, s=s, i=i):
            if f in cache: return cache[f]
            tau = T(f); CTX['tau'] = tau; CTX['f'] = f; t = SRC(tau)
            u = clamp((tau - s['t0']) / (s['t1'] - s['t0']))
            p = s['cam'](u, t); q = s['tgt'](u, t)
            d = (q - p).length; k = max(0.3, d * 0.3)
            if 'focus' in s: d = s['focus'](u, t, p)
            sh = s['shake']
            if s['n'] in ('06_drop',) and t < DROP + 0.3: sh *= 1 + 3 * math.exp(-(t - DROP) * 12)
            if s['n'] == '01_hook' and 0.15 < t < 0.4: sh *= 1 + 5 * math.exp(-(t - 0.167) * 18)
            if s['n'] == '07c_dutch' and t < 10.1: sh *= 1 + 2 * math.exp(-(t - 9.85) * 10)
            q2 = q + Vector((noise1(tau, i * 7 + 1, (1.1, 2.7, 7.3)), noise1(tau, i * 7 + 2, (1.3, 3.1, 6.7)), 0.7 * noise1(tau, i * 7 + 3, (0.9, 2.3, 8.1)))) * sh * k * 4
            quat = (q2 - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(s['roll']))
            if prev[0] is not None and prev[0].dot(quat) < 0: quat.negate()
            prev[0] = quat
            lens = s['lens'][0] + (s['lens'][1] - s['lens'][0]) * (u ** 3 if s['n'] == '11_loop' else smooth(u))
            cache[f] = (p, quat, lens, d); return cache[f]
        for f in fr: state(f)
        CTX['f'] = None
        for j in range(3): bake(cam, 'location', j, lambda t, j=j: cache[CTX['f']][0][j], frames=fr)
        for j in range(4): bake(cam, 'rotation_quaternion', j, lambda t, j=j: cache[CTX['f']][1][j], frames=fr)
        bake(cd, 'lens', 0, lambda t: cache[CTX['f']][2], frames=fr)
        bake(cd, 'dof.focus_distance', 0, lambda t: cache[CTX['f']][3], frames=fr)
        e, col = s['fill']
        fl = light('FILL_' + s['n'], 'POINT', (0.25, 0.3, 0.05), 0, col, 0.4); fl.parent = cam
        bake(fl.data, 'energy', 0, lambda t, s=s, e=e: e if s['t0'] <= t < s['t1'] else 0.0, 'CONSTANT', real=True)
        m = scene.timeline_markers.new('S_' + s['n'], frame=f0); m.camera = cam
        cams.append(cam)
    scene.camera = cams[0]
    return cams

# ------------------------------------------------------------ compositor / render
def setup_compositor():
    scene.use_nodes = True; nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 1.0; gl.size = 8; gl.mix = -0.6
    cb = nt.nodes.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.985, 1.0, 1.05); cb.gamma = (1.0, 1.0, 1.02); cb.gain = (1.06, 1.0, 0.93)     # cool shadows, warm highlights
    cc = nt.nodes.new('CompositorNodeColorCorrection'); cc.master_saturation = 1.08; cc.master_contrast = 1.03
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.004
    out = nt.nodes.new('CompositorNodeComposite'); L = nt.links
    L.new(rl.outputs['Image'], gl.inputs['Image']); L.new(gl.outputs[0], cb.inputs['Image']); L.new(cb.outputs['Image'], cc.inputs['Image'])
    L.new(cc.outputs['Image'], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])

def setup_render():
    r = scene.render; r.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'
    # v5: full = native 1080x1920 at 60 fps; 16 adaptive samples + OpenImageDenoise (albedo/normal guided) keeps the
    # look clean and fits 100-frame shards under ~4 h on GitHub runners
    q = {'qa': (1080, 1920, 16), 'preview': (540, 960, 48), 'lookdev': (540, 960, 96), 'draft': (360, 640, 16), 'full': (1080, 1920, 16), 'native': (1080, 1920, 16)}[opts.mode]
    r.resolution_x, r.resolution_y, cy.samples = q; r.resolution_percentage = 100
    if opts.samples: cy.samples = opts.samples
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    for k_, v_ in (('denoising_input_passes', 'RGB_ALBEDO_NORMAL'), ('denoising_prefilter', 'ACCURATE')):
        try: setattr(cy, k_, v_)
        except Exception: pass
    cy.max_bounces = 5; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 12
    cy.caustics_reflective = False; cy.caustics_refractive = False
    try: cy.light_tree = True
    except Exception: pass
    r.use_motion_blur = opts.mode not in ('preview',); r.motion_blur_shutter = 0.5
    r.fps = FPS; r.use_persistent_data = True
    scene.frame_start, scene.frame_end = 1, NF
    vs = scene.view_settings
    try: vs.view_transform = 'AgX'
    except Exception: pass
    for lk in ('AgX - Base Contrast', 'Medium Contrast', 'None'):   # softer toe than Medium High: no crushed blacks
        try: vs.look = lk; break
        except Exception: pass
    # per-shot exposure (night interior is lifted, morning held back)
    # QA r1 (2027-01-02): v6 stills were 1.5-4 stops hot -> measured per-shot deltas applied
    EXPO = {'01_hook': 1.49, '02_cabin': -2.29, '02b_catwatch': -0.65, '03_window': -1.55, '04_nova_push': -1.64, '04b_lily_window': -1.76, '04c_cat_look': -1.29, '04d_grin_glass': -0.34, '04e_cat_eye': -1.43, '05a_candle': -3.3, '05b_cat_lever': -1.45, '06_drop': -2.99, '07a_lily_scream': -2.04, '07b_grin_cu': -1.28, '07c_dutch': -2.76, '08a_hide': -1.41, '08p1_peer': -1.76, '08p2_ots': -0.46, '08a2_side': -1.51, '08b_legs': -2.56, '09_morning': -1.54, '10_roof_cat': -1.32, '11_loop': -1.15}
    def ex(tau):   # real clock
        cur = shot_at_tau(tau)
        e = EXPO.get(cur['n'], 1.0) + opts.exposure
        if tau >= 29.25: e -= 8.0 * smooth((tau - 29.25) / 0.68)
        if tau < 2 / 30.0: e -= 2.5 * (1 - tau / (2 / 30.0))       # rise out of black (loop seam)
        return e
    bake(scene, 'view_settings.exposure', 0, ex, 'CONSTANT', real=True)
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'

# ------------------------------------------------------------ grinner rim light (always behind it relative to the camera)
def grinner_rim():
    rl = light('g_rim', 'POINT', PARK, 0, (0.5, 0.78, 1.0), 0.15)
    cache = {}
    def st(t):
        kf = CTX['f']
        if kf in cache: return cache[kf]
        if not g_visible(t) or t < 1.0 or 3.5 <= t < 5.0 or BEAT() == 'look': cache[kf] = (PARK, 0.0); return cache[kf]
        tau = RT(); s_ = shot_at_tau(tau); u = clamp((tau - s_['t0']) / (s_['t1'] - s_['t0']))
        cam = Vector(s_['cam'](u, t)); c = g_pt(t, 'chest'); d = c - cam; d.z = 0
        d = d.normalized() if d.length > 1e-3 else Vector((0, 1, 0))
        p = c + d * 0.85 + Vector((0, 0, 0.65)); p.x = clamp(p.x, -2.85, 4.5); p.y = clamp(p.y, -2.85, 3.9); p.z = min(p.z, 2.8)
        cache[kf] = (tuple(p), 95.0 if DROP <= t < 8.75 else 55.0); return cache[kf]
    bake_vec(rl, 'location', lambda t: st(t)[0], interp='CONSTANT')
    bake(rl.data, 'energy', 0, lambda t: st(t)[1], 'CONSTANT')

# ------------------------------------------------------------ LOOKDEV: the creature alone (front 3/4, side, face CU, crawl)
def lookdev_main():
    mb = MB(); mb.box(0, 0, -0.1, 8, 8, 0.2, PLANK_F); mb.box(0, 2.2, 1.5, 8, 0.4, 3.2, PLANK_W); mb.box(-2.6, 0, 1.5, 0.4, 8, 3.2, LOGM); mb.build('ld_set')
    w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.016, 0.024, 0.055, 1)
    key = light('ld_key', 'AREA', (-1.6, -2.2, 2.2), 110, (1.0, 0.62, 0.35), 1.2); aim(key, (0, -0.3, 1.0))
    rim = light('ld_rim', 'AREA', (1.4, 1.6, 2.4), 420, (0.4, 0.78, 1.0), 1.0); aim(rim, (0, -0.3, 1.0))
    rim2 = light('ld_rim2', 'AREA', (-1.5, 1.4, 1.6), 220, (0.4, 0.78, 1.0), 0.8); aim(rim2, (0, -0.3, 0.8))
    amb = light('ld_amb', 'AREA', (0, -0.5, 3.0), 60, (0.55, 0.65, 1.0), 4.0); aim(amb, (0, -0.5, 0))
    g = Grinner('ld')
    setup_compositor(); setup_render()
    scene.view_settings.exposure = 0.35 + opts.exposure
    scene.cycles.samples = 96
    os.makedirs(opts.out, exist_ok=True); outdir = os.path.abspath(opts.out)
    def place(pose_name, hd=-20.0, extra=None):
        pose = dict(GG.POSES[pose_name]); pose = GG.pose_add(pose, extra or {})
        rot = (0, 0, hd); loc = g_ground(pose, (0.0, 0.0), rot)
        g.set_pose(loc, rot, pose); bpy.context.view_layer.update()
        return GG.fk(pose, loc, rot)
    cd = bpy.data.cameras.new('ld_cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36; cd.dof.use_dof = True
    cam = bpy.data.objects.new('ld_cam', cd); scene.collection.objects.link(cam); scene.camera = cam
    camfill = light('ld_camfill', 'POINT', (0, 0, 0), 0, (0.75, 0.82, 1.0), 0.4); camfill.parent = cam; camfill.location = (0.3, 0.35, 0.0)
    def shoot(k, nm, eye, tgt, lens, fstop, fill):
        cam.location = eye; aim(cam, tgt); cd.lens = lens; cd.dof.focus_distance = (Vector(eye) - Vector(tgt)).length; cd.dof.aperture_fstop = fstop
        camfill.data.energy = fill
        scene.render.filepath = os.path.join(outdir, 'f_%05d_%s.png' % (k, nm)); bpy.ops.render.render(write_still=True)
        print('LOOKDEV', nm, flush=True)
    W = place('hunch', -20.0)
    ch = Vector(GG.point(W, 'chest')); hc = Vector(GG.point(W, 'head_c'))
    mid = (ch + hc) / 2 + Vector((0, 0, -0.25))
    shoot(1, 'front34', mid + Vector((1.25, -2.6, 0.15)), mid, 30, 5.6, 40)
    shoot(2, 'side', mid + Vector((2.9, 0.35, 0.1)), mid, 30, 5.6, 60)
    hm = W['head']; fwd = Vector(GG.m_ap(hm, (0, -1, 0))) - Vector(GG.m_ap(hm, (0, 0, 0)))
    shoot(3, 'face', hc + fwd.normalized() * 0.78 + Vector((0.14, 0, 0.0)), hc + Vector((0, 0, -0.06)), 55, 4.0, 12)
    W = place('crawl', -30.0)
    hc = Vector(GG.point(W, 'head_c'))
    shoot(4, 'crawl', Vector((1.3, -2.6, 0.75)), Vector((0.0, -0.35, 0.45)), 28, 5.6, 40)

# ------------------------------------------------------------ main
EXTRA_STILLS = [(0.0667, '01_hook_splat'), (13.57, '06_peek'), (12.9, '05b_cat_hang'), (16.0, '07c_drag'), (22.7, '08b_exit'), (29.95, '11_end')]
def main():
    if opts.mode == 'lookdev':
        lookdev_main(); return
    build_set(); build_door(); splinters(); rain()
    # blocky blood that is there in the morning: pooled where Lily was hit, smears on the walls
    decal('smear1', (-0.35, 3.15, 0.007), 1.1, 14, 0.6, visible=lambda t: t >= MORNING, deep=True)
    decal('smear_wall', (2.99, 1.55, 1.4), 0.8, 17, 0.0, visible=lambda t: t >= MORNING, deep=True).rotation_euler = (0, math.radians(-90), 0)
    decal('smear_wall2', (-0.9, 3.99, 1.55), 0.9, 18, 0.0, visible=lambda t: t >= MORNING, deep=True).rotation_euler = (math.radians(90), 0, 0)
    morning_air()
    cast = build_cast()
    grinner = Grinner('grinner', gape=0.35); grinner.bake(g_state)
    blood_fx(cast)
    cat = Cat(); cat.build(); cat.animate()
    lights_world()
    cams = build_cameras(); grinner_rim()
    setup_compositor(); setup_render()
    os.makedirs(opts.out, exist_ok=True); outdir = os.path.abspath(opts.out)
    def cam_for(f):
        t = T(f); best = 0
        for i, s in enumerate(SHOTS):
            if s['t0'] <= t + 1e-6: best = i
        return cams[best]
    names = {F(s['still']): s['n'] for s in SHOTS}
    for t_, n_ in EXTRA_STILLS: names[F(t_)] = n_
    if opts.frames:
        allf = [int(x) for x in opts.frames.split(',')]; mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'preview':
        allf = sorted(names); mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'qa':
        names = {}
        for s in SHOTS:
            a_, b_ = F(s['t0']), min(NF, F(s['t1']) - 1)
            for tag, f_ in (('a', a_), ('b', (a_ + b_) // 2), ('c', b_)): names[f_] = s['n'] + '_' + tag
        allf = sorted(names); mine = allf[opts.shard::opts.shards]
    else:
        allf = list(ALLF)
        if opts.half in ('0', '1'):
            h = len(allf) // 2; allf = allf[:h] if opts.half == '0' else allf[h:]
        n = len(allf); a = n * opts.shard // opts.shards; b = n * (opts.shard + 1) // opts.shards
        mine = allf[a:b]
    print('SHARD', opts.shard, 'frames', len(mine), mine[:3], mine[-2:], flush=True)
    for f in mine:
        t0 = time.time(); scene.frame_set(f); scene.camera = cam_for(f)
        fn = ('f_%05d_%s.png' % (f, names.get(f, ''))) if opts.mode in ('preview', 'qa') and not opts.frames else 'f_%05d.png' % f
        scene.render.filepath = os.path.join(outdir, fn)
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, scene.camera.name, '%.1fs' % (time.time() - t0), flush=True)
    bad = [f for f in mine if not any(n.startswith('f_%05d' % f) and os.path.getsize(os.path.join(outdir, n)) > 1024 for n in os.listdir(outdir))]
    print('CHECK shard', opts.shard, 'expected', len(mine), 'bad', bad, flush=True)
    if bad: raise SystemExit('missing/empty frames: %s' % bad)

main()
