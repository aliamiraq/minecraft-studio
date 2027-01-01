# EPISODE 3 - "FOLLOW THE PAWS" - 30 s vertical (9:16) at a REAL 60 fps, Minecraft-style horror short, 100% code (Blender bpy).
# Story (6-part arc, ep3 of 6): hook = a blocky bloody cat paw print on Nova's red high-top; she follows bloody paw prints
# through a rainy night forest; on the music hit (15.2 s) her flashlight reveals the grinner's lair, dozens of EMPTY iron
# cages, one still swinging; ending = something breathes behind her (the grinner's grin half-visible over her shoulder),
# title FOLLOW THE PAWS. (~27 s), last shot = first shot (her shoe) for a seamless loop.
# Quality upgrade over EP2: procedural 16x16 pixel block textures + 64x64 skin atlases (ep3/pixtex.py, numpy, no Mojang
# files), GRINNER v8 (ep3/grinner_geo.py: gaunt skull, deep sockets, uneven toothy grin, pronounced ribs) with a painted
# skin (cavity dirt baked into vertex colours after subdivision, grime, wrinkles, matte), warm/cool grade.
# Two cameras per shot: camera=short (9:16, 1080x1920, primary framing) and camera=long (16:9, 1920x1080, own framing).
# Usage: blender -b -P ep3/film.py -- --mode lookdev|preview|draft|full --camera short|long --samples N --shard 0 --shards 18
#        --out out [--frames 1,2] [--timing 1] [--exposure 0]
# Creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0.
import bpy, bmesh, math, random, sys, os, argparse, time
from mathutils import Vector, Quaternion, Euler, Matrix
_HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1])) if '-P' in sys.argv else os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import grinner_geo as GG
import pixtex as PT
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--mode', default='preview'); ap.add_argument('--shard', type=int, default=0)
ap.add_argument('--shards', type=int, default=1); ap.add_argument('--out', default='out')
ap.add_argument('--frames', default=''); ap.add_argument('--exposure', type=float, default=0.0)
ap.add_argument('--camera', default='short'); ap.add_argument('--samples', type=int, default=0)
ap.add_argument('--timing', type=int, default=0)
opts = ap.parse_args(argv)
LONG = opts.camera == 'long'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
RND = random.Random(7)
P = 1 / 16.0
FPS = 60
DURATION = 30.0
NF = int(DURATION * FPS)          # 1800 (real 60 fps)
HIT = 15.2                        # music hit: the lair reveal
TITLE_T = 26.8
CTX = {'tau': 0.0, 'f': None}
def RT(): return CTX['tau']
def since(t0): return max(0.0, RT() - t0)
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
        co += [float(f), float(fn(T(f)))]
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

# ------------------------------------------------------------ mesh builder v3: per-face materials + UVs (skin atlases)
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

# ------------------------------------------------------------ pixel textures (ep3/pixtex.py arrays -> bpy images)
IMGS = {}
def img_from(name, arr):
    if name in IMGS: return IMGS[name]
    h, w = arr.shape[:2]
    img = bpy.data.images.new('px_' + name, w, h, alpha=True)
    try: img.colorspace_settings.name = 'sRGB'
    except Exception: pass
    img.pixels.foreach_set(np.ascontiguousarray(np.flipud(arr), dtype=np.float32).ravel())
    img.pack(); IMGS[name] = img; return img

MATS = {}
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

def flat(name, col, rough=0.7, emit=0.0, metallic=0.0, alpha=1.0, spec=0.5):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = _principled(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic; b.inputs['Alpha'].default_value = alpha
    try: b.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

def bake_emission(mat, fn):
    b = _principled(mat)
    try: idx = [i.name for i in b.inputs].index('Emission Strength')
    except ValueError: idx = 27
    bake(mat.node_tree, 'nodes["Principled BSDF"].inputs[%d].default_value' % idx, 0, fn)

WET = 0.35     # rainy night: wet blocks
GRASS_T = mat_px('grass_top', rough=0.75, bump=0.35, wet=WET)
GRASS_S = mat_px('grass_side', rough=0.8, bump=0.35, wet=WET)
DIRT = mat_px('dirt', rough=0.8, bump=0.4, wet=WET)
PATH = mat_px('path_top', rough=0.7, bump=0.35, wet=WET + 0.1)
LOG = mat_px('log_side', rough=0.75, bump=0.5, wet=WET * 0.6)
LOGTOP = mat_px('log_top', rough=0.7, bump=0.3)
LEAF = mat_px('leaves', rough=0.6, bump=0.3, alpha=True, wet=0.2)
STONEB = mat_px('stone_bricks', rough=0.75, bump=0.5, wet=WET)
MSTONEB = mat_px('mossy_stone_bricks', rough=0.75, bump=0.5, wet=WET)
COBBLE = mat_px('cobblestone', rough=0.75, bump=0.6, wet=WET)
MCOBBLE = mat_px('mossy_cobble', rough=0.75, bump=0.6, wet=WET)
PLANK = mat_px('oak_planks', rough=0.7, bump=0.35, wet=WET * 0.5)
DPLANK = mat_px('dark_planks', rough=0.7, bump=0.35)
IRON = mat_px('iron', rough=0.45, bump=0.25, spec=0.6, scale=4.0)
IRON_M = MATS['iron']; _principled(IRON_M).inputs['Metallic'].default_value = 0.75
FUR = mat_px('cat_fur', rough=0.85, bump=0.2, scale=2.0)
BLOOD = flat('blood', srgb('#7a0a0a'), 0.12); BLOOD_DK = flat('blood_dk', srgb('#3d0404'), 0.16)
BLOOD_W = flat('blood_wet', srgb('#8e0c0c'), 0.06)

# ------------------------------------------------------------ humanoid with a 64x64 skin atlas (UV boxes)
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
    bake_vec(p['root'], 'location', tr['loc'])
    bake(p['root'], 'rotation_euler', 2, lambda t: math.radians(tr['rotz'](t)))
    bake_vec(p['body'], 'rotation_euler', tr['body'], deg=True)
    bake_vec(p['head'], 'rotation_euler', tr['head'], deg=True)
    for s in (-1, 1):
        bake_vec(p['arm%d' % s], 'rotation_euler', tr['arm%d' % s], deg=True)
        bake(p['leg%d' % s], 'rotation_euler', 0, (lambda s_: lambda t: math.radians(tr['leg%d' % s_](t)))(s))

HAIR_N = mat_px('nova_hair', arr=PT.rgba(PT.ramp(['#050b0b', '#0a1717', '#102424', '#163232', '#1f4444'],
                np.round(np.clip(0.5 + 0.55 * (PT.vnoise(16, 2, 77) - 0.5) + 0.4 * (PT.white(16, 78) - 0.5), 0, 1) * 5) / 5)), rough=0.55, bump=0.3)
SILVER = flat('silver', (0.55, 0.56, 0.58), 0.5, metallic=0.5)
def nova_extras(p):
    """3D hair volume over the atlas head: cap, back, side locks, two space buns with silver pins; flashlight in her
    right hand (arm1)"""
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.53, 0.53, 0.06, HAIR_N); h.box(0, -0.262, 0.3, 0.53, 0.025, 0.42, HAIR_N)
    for s in (-1, 1):
        h.box(s * 0.262, -0.05, 0.36, 0.025, 0.42, 0.3, HAIR_N)
        h.box(s * 0.16, -0.02, 0.63, 0.2, 0.2, 0.18, HAIR_N)
        h.box(s * 0.16, -0.02, 0.725, 0.025, 0.24, 0.025, SILVER)
    h.box(0, 0.256, 0.47, 0.5, 0.014, 0.06, HAIR_N)           # fringe lip
    t = p['torso']
    t.box(0.2, 0.15, -0.03, 0.06, 0.06, 0.12, flat('torch_holster', (0.05, 0.05, 0.06), 0.5))
    p['armm1'].box(0, 0.0, -0.7, 0.08, 0.08, 0.2, flat('torch_body', (0.08, 0.08, 0.09), 0.35, metallic=0.7))
# ------------------------------------------------------------ GRINNER v8 painted skin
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
            bake_vec(self.J[jn], 'rotation_euler', (lambda j: lambda t: st(t)[2].get(j, (0, 0, 0)))(jn), deg=True)

def g_ground(pose, xy, rot, lift=0.0):
    W = GG.fk(pose, (0, 0, 0), rot)
    return (xy[0], xy[1], -GG.ground_z(W) + lift)
# ------------------------------------------------------------ SET: rainy night forest + the grinner's lair (ruined stone pit)
PATH_X = 0.3
LAIR = dict(x0=-5.5, x1=5.5, y0=-0.5, y1=9.5)          # wall centre lines
GAP = (-1.5, 2.5)                                       # entrance gap in the front wall (x)
BEAMS_Y = (2.5, 5.0, 7.5); BEAM_Z = 4.6
SWING = (1.6, 5.0)                                      # the cage that is still swinging (pivot on the y=5 beam)

def in_lair(x, y, m=0.0): return LAIR['x0'] - 0.5 - m < x < LAIR['x1'] + 0.5 + m and LAIR['y0'] - 0.5 - m < y < LAIR['y1'] + 0.5 + m
def near_path(x, y, m=1.6): return y < 0.5 and abs(x - PATH_X) < m

def oak(mb, x, y, h, rr, spruce=False):
    for z in range(h): mb.box(x + 0.5, y + 0.5, z + 0.5, 1, 1, 1, LOG, top=LOGTOP, bottom=LOGTOP)
    if spruce:
        for k, r in enumerate((2, 2, 1, 2, 1, 1, 0)):
            z = h - 4 + k
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if abs(dx) + abs(dy) <= r + (1 if r == 2 else 0) and not (dx == 0 and dy == 0 and z < h):
                        mb.box(x + dx + 0.5, y + dy + 0.5, z + 0.5, 1, 1, 1, LEAF)
        mb.box(x + 0.5, y + 0.5, h + 3.5, 1, 1, 1, LEAF)
        return
    for dz, r in ((h - 2, 2), (h - 1, 2), (h, 1), (h + 1, 1)):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) == r and abs(dy) == r and rr.random() < 0.6: continue
                if dx == 0 and dy == 0 and dz < h: continue
                mb.box(x + dx + 0.5, y + dy + 0.5, dz + 0.5, 1, 1, 1, LEAF)

def build_forest():
    rr = random.Random(31); mb = MB()
    mb.box(0, -6, -0.5, 110, 110, 1, GRASS_S, top=GRASS_T)
    # terrain steps (grass blocks 1-2 high) away from the path and the lair, more of them far away (silhouettes)
    for i in range(420):
        x, y = rr.randint(-26, 26), rr.randint(-34, 22)
        if near_path(x + 0.5, y + 0.5, 2.6) or in_lair(x + 0.5, y + 0.5, 1.5): continue
        h = 1 if rr.random() < 0.75 else 2
        for z in range(h): mb.box(x + 0.5, y + 0.5, z + 0.5, 1, 1, 1, GRASS_S if z == h - 1 else DIRT, top=GRASS_T if z == h - 1 else DIRT)
    # the trodden trail: dirt / path blocks flush with the grass, ragged edges
    for y in range(-30, 0):
        for x in (-1, 0, 1):
            if x != 0 and rr.random() < 0.45: continue
            mb.box(x + 0.5 + (0 if y % 3 else rr.choice((-1, 0, 0))), y + 0.5, -0.5 + 0.004, 1, 1, 1.0, PATH if rr.random() < 0.7 else DIRT)
    # trees: oaks + a few spruces, dense; a couple close to the trail for framing
    spots = [(-5, -14), (4, -12), (-5, -10), (4, -8), (-5, -6), (4, -4), (-5, -19), (4, -17), (-5, -23), (4, -22)]   # framing trees, clear of the moonlit trail
    for i in range(70):
        x, y = rr.randint(-22, 22), rr.randint(-32, 20)
        if near_path(x + 0.5, y + 0.5, 3.6) or in_lair(x + 0.5, y + 0.5, 1.0): continue
        spots.append((x, y))
    for k, (x, y) in enumerate(spots):
        oak(mb, x, y, rr.randint(5, 8), rr, spruce=(k % 5 == 3))
    # mossy boulders + a fallen log by the trail
    for (x, y) in ((-1.6, -11), (2.2, -8.2), (-1.8, -4.2), (2.6, -13.6), (-2.5, -1.4)):
        mb.box(x, y, 0.35, 0.9, 0.8, 0.7, MCOBBLE); mb.box(x + 0.3, y + 0.2, 0.75, 0.5, 0.5, 0.4, COBBLE)
    for k in range(4): mb.box(-1.9, -9.0 + k, 0.35, 0.7, 1.0, 0.7, LOG)
    ob = mb.build('forest')
    # canopy over the lair (gaps let the moon in)
    cm = MB()
    for x in range(-7, 7):
        for y in range(-1, 11):
            if rr.random() < 0.42 or (-5 <= x <= 4 and -1 <= y <= 9): continue
            cm.box(x + 0.5, y + 0.5, 6.5 + rr.choice((0, 0, 1)), 1, 1, 1, LEAF)
    cm.build('canopy')
    # puddles on the trail (dark glossy, catch the flashlight) + one in the lair
    pm = flat('puddle', (0.01, 0.012, 0.018), 0.04, spec=0.8)
    pd = MB()
    for (x, y, sx, sy) in ((0.6, -10.6, 0.8, 0.5), (0.0, -7.9, 0.6, 0.9), (0.5, -3.6, 0.9, 0.6), (-0.6, 3.2, 1.2, 0.8)):
        pd.box(x, y, 0.002, sx, sy, 0.004, pm)
    pd.build('puddles')

def wall_block(mb, x, y, z, rr):
    c = rr.random()
    m = STONEB if c < 0.42 else MSTONEB if c < 0.62 else COBBLE if c < 0.85 else MCOBBLE
    mb.box(x, y, z, 1, 1, 1, m)

def build_lair():
    rr = random.Random(41); mb = MB()
    # floor: cobble / mossy cobble / dirt patches flush with the ground
    for x in range(int(LAIR['x0']), int(LAIR['x1'])):
        for y in range(int(LAIR['y0']) + 1, int(LAIR['y1'])):
            c = rr.random(); m = COBBLE if c < 0.45 else MCOBBLE if c < 0.7 else DIRT
            mb.box(x + 0.5, y + 0.5, -0.5 + 0.003, 1, 1, 1, m)
    # walls with jagged, broken tops
    def column(x, y, hmax):
        h = max(1, hmax - (rr.random() < 0.35) - (rr.random() < 0.15))
        for z in range(h): wall_block(mb, x, y, z + 0.5, rr)
    for yc in range(int(LAIR['y0']), int(LAIR['y1']) + 1):
        column(LAIR['x0'], yc + 0.0, 5); column(LAIR['x1'], yc + 0.0, 5)
    for xc in range(int(LAIR['x0']), int(LAIR['x1']) + 1):
        column(xc + 0.0, LAIR['y1'], 6)
        if not (GAP[0] - 0.5 < xc < GAP[1] + 0.5): column(xc + 0.0, LAIR['y0'], 4)
    # entrance pillars (stone brick, taller) + a lintel fragment
    for x in (GAP[0] - 0.5, GAP[1] + 0.5):
        for z in range(5): mb.box(x, LAIR['y0'], z + 0.5, 1, 1, 1, STONEB)
    for x in (GAP[0] + 0.5, GAP[0] + 1.5): mb.box(x, LAIR['y0'], 4.5, 1, 1, 1, MSTONEB)
    # oak log beams across the pit (the cages hang from them)
    for y in BEAMS_Y: mb.box(0, y, BEAM_Z + 0.25, LAIR['x1'] - LAIR['x0'], 0.5, 0.5, LOG)
    # claw gouges on the back wall (dark 1 px grooves in threes)
    gm = flat('gouge', (0.02, 0.018, 0.016), 0.9)
    for (x0, z0) in ((-3.2, 2.2), (-1.0, 1.4), (2.4, 2.6), (3.8, 1.2)):
        for k in range(3): mb.box(x0 + k * 0.09, LAIR['y1'] - 0.505, z0 - k * 0.04, 0.03, 0.02, 0.7, gm)
    mb.build('lair')

def cage(name, c, size, door=70.0, rotz=0.0, parent=None, fur=False, blood=0, rr=None):
    """iron-bar cage (Ep1 style, lighter gauge): base + top plates, 4 sides of bars, door (front side) swung open by
    `door` degrees on its hinge; optional orange fur tuft + blocky blood inside"""
    rr = rr or random.Random(hash(name) % 1000)
    s = size; hb = s / 2; bar = 0.03
    root = empty(name, c, parent, rot=(0, 0, rotz))
    m = MB()
    m.box(0, 0, 0.02, s, s, 0.04, IRON); m.box(0, 0, s - 0.02, s, s, 0.04, IRON)
    n = max(4, int(s / 0.16))
    for k in range(n + 1):
        a = -hb + k * s / n
        for (x, y, side) in ((a, hb, 'back'), (hb, a, 'r'), (-hb, a, 'l')):
            m.box(x, y, s / 2, bar, bar, s, IRON)
    m.box(0, hb, s * 0.5, s, bar, bar, IRON)
    if fur:
        for k in range(5): m.box(rr.uniform(-0.15, 0.15), rr.uniform(-0.1, 0.2), 0.05 + 0.02 * k, 0.05, 0.05, 0.03, FUR)
    for k in range(blood):
        m.box(rr.uniform(-hb + 0.08, hb - 0.08), rr.uniform(-hb + 0.08, hb - 0.08), 0.043, rr.uniform(0.04, 0.09), rr.uniform(0.04, 0.09), 0.006, BLOOD_DK if k % 2 else BLOOD)
    m.build(name + '_bars', root)
    hinge = empty(name + '_hinge', (-hb, -hb, 0), root, rot=(0, 0, -door))
    d = MB()
    for k in range(n + 1): d.box(k * s / n, 0, s / 2, bar, bar, s * 0.96, IRON)
    d.box(s / 2, 0, 0.04, s, bar * 1.2, 0.04, IRON); d.box(s / 2, 0, s - 0.04, s, bar * 1.2, 0.04, IRON)
    d.build(name + '_door', hinge)
    return root

def chain(mb, x, y, z0, z1):
    z = z1
    k = 0
    while z > z0:
        mb.box(x, y, z - 0.05, 0.035 if k % 2 else 0.012, 0.012 if k % 2 else 0.035, 0.1, IRON); z -= 0.085; k += 1

def build_cages():
    rr = random.Random(51); ch = MB(); n = 0
    # hanging cages from the three beams
    for y in BEAMS_Y:
        for x in (-3.9, -2.0, 0.0, 3.4):
            if (x, y) == (0.0, 5.0): continue
            s = rr.uniform(0.6, 0.85); zb = rr.uniform(1.4, 2.6)
            cage('hcage%d' % n, (x + rr.uniform(-0.3, 0.3), y, zb), s, door=rr.uniform(40, 120), rotz=rr.uniform(-25, 25), fur=(n % 4 == 1), blood=rr.randint(0, 3), rr=rr)
            chain(ch, x, y, zb + s, BEAM_Z); n += 1
    # stacked cages along the side and back walls (2-3 high)
    for (x, y0, y1, rz) in ((-4.6, 1.0, 8.6, 90), (4.6, 1.0, 8.6, -90)):
        y = y0
        while y < y1:
            s = rr.uniform(0.75, 0.95); z = 0.0
            for k in range(rr.randint(1, 3)):
                cage('scage%d' % n, (x, y, z), s, door=rr.uniform(20, 110), rotz=rz + rr.uniform(-8, 8), fur=(n % 5 == 2), blood=rr.randint(0, 4), rr=rr)
                z += s; n += 1; s *= rr.uniform(0.85, 1.0)
            y += 1.05
    for x in (-3.4, -2.3, 2.4, 3.5):
        s = rr.uniform(0.75, 0.9); cage('bcage%d' % n, (x, 8.7, 0.0), s, door=rr.uniform(30, 110), rotz=180 + rr.uniform(-10, 10), blood=2, rr=rr); n += 1
        if rr.random() < 0.6: cage('bcage%d' % n, (x, 8.7, s), s * 0.9, door=rr.uniform(30, 110), rotz=180, rr=rr); n += 1
    ch.build('chains')
    # the one that is STILL SWINGING: pivot on the beam, damped pendulum (swing in y, a little twist)
    piv = empty('swing_pivot', (SWING[0], SWING[1], BEAM_Z))
    c2 = MB(); chain(c2, 0, 0, -1.6, 0.0); c2.build('swing_chain', piv)
    cage('swing_cage', (0, 0, -1.6 - 0.8), 0.8, door=95, rotz=12, parent=piv, fur=True, blood=3)
    w = 2 * math.pi / 2.75
    bake(piv, 'rotation_euler', 0, lambda t: math.radians(13.0 * math.exp(-t * 0.018) * math.sin(w * t + 0.4)))
    bake(piv, 'rotation_euler', 2, lambda t: math.radians(6.0 * math.sin(w * 0.5 * t)))
    print('CAGES', n + 1, flush=True)
    return n + 1

# ------------------------------------------------------------ blocky blood: cat paw prints, drips, splats
def paw_print(mb, x, y, rotz, s=1.0, mat=None, z=0.004):
    """a cat paw print made of cubes: one pad + four toes in an arc (toes point along +Y before rotz)"""
    c, sn = math.cos(math.radians(rotz)), math.sin(math.radians(rotz))
    def put(dx, dy, w, h):
        px, py = x + (dx * c - dy * sn) * s, y + (dx * sn + dy * c) * s
        mb.rbox((px, py, z), (w * s, h * s, 0.008), mat or BLOOD_W, rot=(0, 0, rotz))
    put(0, 0, 0.075, 0.06)
    for (dx, dy) in ((-0.052, 0.045), (-0.018, 0.07), (0.018, 0.07), (0.052, 0.045)): put(dx, dy, 0.026, 0.026)

def build_prints():
    rr = random.Random(61); mb = MB(); pts = []
    y = -13.6; k = 0
    while y < -0.8:                                   # forest trail, toward the lair (+Y)
        x = PATH_X + 0.05 + (0.055 if k % 2 else -0.055) + 0.12 * math.sin(y * 0.7)
        paw_print(mb, x, y, rr.uniform(-10, 10), rr.uniform(0.95, 1.1), BLOOD_W if rr.random() < 0.6 else BLOOD)
        pts.append((x, y)); y += rr.uniform(0.24, 0.32); k += 1
    y = -0.6
    while y < 4.6:                                    # on into the lair, curving toward the swinging cage
        u = (y + 0.6) / 5.2; x = PATH_X + (SWING[0] - PATH_X) * u + (0.05 if k % 2 else -0.05)
        paw_print(mb, x, y, math.degrees(math.atan2(-(SWING[0] - PATH_X), 5.2)) + rr.uniform(-8, 8), 1.0, BLOOD if rr.random() < 0.5 else BLOOD_DK)
        y += rr.uniform(0.26, 0.34); k += 1
    # splats under the hanging cages + a trail of drips
    for i in range(70):
        x, y = rr.uniform(-4.5, 4.5), rr.uniform(0.5, 8.5)
        s_ = rr.uniform(0.03, 0.09); mb.box(x, y, 0.004, s_, s_ * rr.uniform(0.7, 1.4), 0.006, BLOOD if rr.random() < 0.55 else BLOOD_DK)
    mb.build('prints')
    return pts

# ------------------------------------------------------------ rain (everywhere: the lair is roofless), splashes, lightning
def rain():
    mat = bpy.data.materials.new('rain'); mat.use_nodes = True; rb = _principled(mat)
    rb.inputs['Base Color'].default_value = (0.6, 0.75, 1.0, 1); rb.inputs['Emission Color'].default_value = (0.55, 0.7, 1.0, 1)
    rb.inputs['Emission Strength'].default_value = 0.25; rb.inputs['Alpha'].default_value = 0.22; rb.inputs['Roughness'].default_value = 0.1
    rr = random.Random(12); rn = MB()
    for i in range(6500):
        x, y = rr.uniform(-12, 12), rr.uniform(-22, 11)
        if any(abs(x - PATH_X - 0.5) < 0.9 and abs(y - yy) < 1.1 for yy in (-11.4, -1.7)): continue   # keep streaks off the shoe-shot lenses
        rn.box(x, y, rr.uniform(0, 18), 0.006, 0.006, rr.uniform(0.18, 0.34), mat)
    ob = rn.build('rain')
    bake(ob, 'location', 2, lambda t: -((t * 10.0) % 9.0))
    sm = flat('splash', (0.7, 0.8, 1.0), 0.1, emit=0.7)
    for g in range(3):
        spl = MB()
        for i in range(700):
            x, y = rr.uniform(-8, 8), rr.uniform(-16, 9)
            spl.box(x, y, 0.006, P * 0.8, P * 0.8, 0.006, sm)
        s = spl.build('splashes%d' % g); hide_when(s, (lambda g_: lambda t: (int(t * FPS) // 3) % 3 == g_ and not in_shoe_shot(t))(g))

def shoe_splashes(center, tag):
    """a few drops landing right by the shoe (hook / loop shot): small cubes that pop and vanish"""
    rr = random.Random(71); sm = flat('splash_b', (0.75, 0.85, 1.0), 0.05, emit=0.15)
    for i in range(10):
        m = MB(); m.box(0, 0, 0, 0.006, 0.006, 0.01, sm); ob = m.build('shoe_drop_%s%d' % (tag, i))
        x = center[0] + rr.uniform(-0.25, 0.3); y = center[1] + rr.uniform(-0.2, 0.2); ph = rr.uniform(0, 0.6)
        def pos(t, x=x, y=y, ph=ph):
            u = ((t + ph) % 0.6) / 0.6
            return (x, y, 0.35 * (1 - u) + 0.006) if u < 0.9 else (x, y, 0.006)
        bake_vec(ob, 'location', pos)
        bake_vec(ob, 'scale', lambda t, ph=ph: (1, 1, 6) if ((t + ph) % 0.6) / 0.6 < 0.9 else (2.5, 2.5, 0.4), interp='CONSTANT')
def shoe_rain():
    """rain streaks falling between the lens and the shoe in the pulled-back hook / loop framing (the global rain is kept
    off these lenses): one streak field in Nova's own frame, built for the hook spot and the loop spot, each visible only
    in its shot; period 1.2 m at 8 m/s, so t = 0 and t = 30 land on the same phase (seamless loop)"""
    mat = bpy.data.materials['rain']; rr = random.Random(91); m = MB()
    cams = [Vector((SHOE_REL[0] + SHOE_CAM[0] * k, 0.08 + SHOE_CAM[1] * k, 0.12 + SHOE_CAM[2] * k)) for k in (0.9, 1.0, 1.1)]
    n = 0
    while n < 70:
        x, y, z = rr.uniform(-0.8, 1.3), rr.uniform(-1.6, 1.3), rr.uniform(0.0, 1.2)
        if min((Vector((x, y, 0.5)) - Vector((c.x, c.y, 0.5))).length for c in cams) < 0.32: continue   # never on the lens
        if abs(x - SHOE_REL[0]) < 0.2 and -0.2 < y < 0.36: continue                                          # not through the shoe
        L = rr.uniform(0.08, 0.14)
        for zz in (z, z + 1.2): m.box(x, y, zz, 0.004, 0.004, L, mat)
        n += 1
    for (nm, tt) in (('shoe_rain_hook', 0.0), ('shoe_rain_loop', 30.0)):
        ob = MB(); ob.v, ob.f, ob.mi, ob.mats, ob.uv = list(m.v), list(m.f), list(m.mi), list(m.mats), list(m.uv)
        o = ob.build(nm); c = nova_rel(tt, (0, 0, 0)); o.location = (c.x, c.y, 0.0); o.rotation_euler = (0, 0, math.radians(nova_rotz(tt)))
        bake(o, 'location', 2, lambda t: -((t * 8.0) % 1.2))
        hide_when(o, (lambda nm_: lambda t: shot_at(t)['n'] == ('01_hook_shoe' if nm_ == 'shoe_rain_hook' else '17_loop_shoe'))(nm))
# ------------------------------------------------------------ cast acting: NOVA (real clock, t = seconds)
NOVA_Y = Tr([(0, -12.0), (5.4, -12.0, 'i'), (5.9, -11.6, 'l'), (8.0, -9.1, 'l'), (9.6, -7.15, 'l'), (11.4, -4.95, 'l'), (12.3, -3.6, 'o'),
             (13.0, -2.0), (19.6, -2.0, 'o'), (20.2, -2.3), (30, -2.3)])
END_Y = -2.3; START_Y = -12.0
SHOE_REL = (0.125, 0.0)         # right foot (leg1 at +X)
def nova_xy(t):
    y = NOVA_Y(t); x = PATH_X + (0.06 * math.sin(y * 0.9) if -11.9 < y < -2.1 else 0.0)
    return x, y
def nova_speed(t):
    return (NOVA_Y(t + 1 / 120) - NOVA_Y(t - 1 / 120)) * 60
def nova_dist(t):
    """distance walked (for the stride phase)"""
    return NOVA_Y(t) - START_Y
STRIDE = 1.15
def walk_amt(t): return clamp(nova_speed(t) / 1.0)

REVEAL_SWEEP = Tr([(HIT, (0.2, 5.0, 2.3)), (HIT + 0.9, (-2.6, 6.0, 2.6)), (17.0, (-0.6, 4.6, 2.0)), (17.6, (1.3, 5.0, 2.4))])
def beam_target(t):
    x, y = nova_xy(t)
    if t < 1.5: return Vector((0.5, -11.45, 0.0))
    if t < 3.2: return Vector((0.35, -11.3, 0.0)).lerp(Vector((0.4, -9.4, 0.0)), smooth((t - 2.2) / 1.0))
    if t < 5.4: return Vector((0.4, -9.4, 0.0)).lerp(Vector((0.45, -7.0, 0.0)), smooth((t - 3.2) / 2.2))
    if t < 11.4: return Vector((x + 0.15 * math.sin(t * 0.9), y + 2.6, 0.0))
    if t < 13.0: return Vector((x + 0.1, y + 2.6, 0.0)).lerp(Vector((0.45, 0.6, 0.0)), smooth((t - 11.4) / 1.6))
    if t < HIT: return Vector((0.45, 0.6, 0.0)).lerp(Vector((0.6, 3.0, 0.5)), smooth((t - 13.0) / 2.2))
    if t < 17.6: return Vector(REVEAL_SWEEP(t))
    if t < 19.2: return Vector((SWING[0], SWING[1] + 0.35 * math.sin(2 * math.pi / 2.75 * t + 0.4), 2.6))
    if t < 20.8: return Vector((1.4, 4.6, 2.2)).lerp(Vector((0.8, 4.0, 1.2)), smooth((t - 19.2) / 1.6))
    if t < 22.6: return Vector((0.8, 4.0, 1.2)).lerp(Vector((-4.2, 3.6, 1.0)), smooth((t - 20.8) / 1.4))
    sh = 0.08 * noise1(t * 3.0, 401) if t < 26.4 else 0.04 * noise1(t * 3.0, 402)
    x, y = nova_xy(t)   # frozen: the flashlight sinks toward the ground at her left, off the lens
    return Vector((-4.2, 3.6, 1.0)).lerp(Vector((x + 0.75, y + 0.45, 0.0)), smooth((t - 22.6) / 0.9)) + Vector((sh, 0, sh))

def nova_rotz(t):
    if t < 13.0: return 0.0 + 4 * math.sin(t * 0.7) * walk_amt(t)
    return Tr([(13.0, 0.0), (HIT, 0.0), (HIT + 0.9, 10.0), (17.6, -8.0), (20.8, -4.0), (22.6, 12.0), (30, 12.0)])(t)

def euler_pointing(d):
    """XYZ Euler (deg) whose rotation maps local -Z onto direction d (y-rotation 0)"""
    d = Vector(d).normalized(); a = math.acos(clamp(-d.z, -1, 1)); c = math.atan2(-d.x, d.y) if math.sin(a) > 1e-5 else 0.0
    return (math.degrees(a), 0.0, math.degrees(c))

# ------------------------------------------------------------ Nova's red high-top, modelled for the hook / loop ECU only
# (the 64x64 atlas shoe is 4 px wide = flat bands up close). Built on a 1/64 m pixel grid in the leg's own space (ground
# at z = -0.75, toe +Y), 16x16 pixel-art tiles at 4 tiles per metre (closest filtering), visible only in 01 + 17 so every
# other shot stays identical to the delivered render.
SHOE_SHOTS = ('01_hook_shoe', '17_loop_shoe')
def in_shoe_shot(t): return shot_at(t)['n'] in SHOE_SHOTS
U = 1 / 64.0
SH_CANVAS = mat_px('shoe_canvas', rough=0.78, bump=0.35, scale=4.0, wet=0.15)
SH_TONGUE = mat_px('shoe_canvas_tongue', rough=0.78, bump=0.3, scale=4.0, wet=0.15)
SH_RUBBER = mat_px('shoe_rubber', rough=0.5, bump=0.25, scale=4.0, wet=0.15, spec=0.5)
SH_SOLE = mat_px('shoe_outsole', rough=0.55, bump=0.5, scale=4.0, wet=0.2)
SH_LACE = mat_px('shoe_lace', rough=0.8, bump=0.3, scale=8.0)
SH_LINING = mat_px('shoe_lining', rough=0.85, bump=0.2, scale=4.0)
SH_PANTS = mat_px('pants_cargo', rough=0.85, bump=0.35, scale=4.0, wet=0.1)
def blood_gloss(name, hexcol, rough=0.1, coat=1.0):
    """stylised wet blood: deep crimson / maroon, glossy clear coat (reads darker + wetter than the bright red canvas)"""
    m = flat(name, srgb(hexcol), rough, spec=0.6); b = _principled(m)
    for k, v in (('Coat Weight', coat), ('Coat Roughness', 0.03), ('Coat IOR', 1.5)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    return m
BLOOD_S = blood_gloss('blood_shoe', '#4c030a', 0.12)         # main pad / toes
BLOOD_S_DK = blood_gloss('blood_shoe_dk', '#360206', 0.14)   # clotted edges, older specks
BLOOD_S_HI = blood_gloss('blood_shoe_hi', '#760812', 0.05)   # fresh wet core (still far darker than the canvas)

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

def shoe_blood(mb):
    """the bloody CAT PAW PRINT on the right toe (vamp top) + drips over the toe cap + spatter: blocky cubes only"""
    G = -0.75; top = G + 6.6 * U
    cx, cy = 0.5 * U, 11.8 * U
    def cube(x, y, z, sx, sy, sz, m): mb.box(x, y, z, sx, sy, sz, m)
    # pad (3 stacked layers: dark clotted rim, main, wet core) and 4 toes
    cube(cx, cy, top + 0.35 * U, 5.2 * U, 4.0 * U, 0.7 * U, BLOOD_S_DK)
    cube(cx, cy + 0.15 * U, top + 0.75 * U, 4.2 * U, 3.2 * U, 0.7 * U, BLOOD_S)
    cube(cx - 0.3 * U, cy + 0.4 * U, top + 1.1 * U, 2.0 * U, 1.6 * U, 0.5 * U, BLOOD_S_HI)
    for (dx, dy) in ((-3.4, 3.2), (-1.2, 4.6), (1.2, 4.6), (3.4, 3.2)):
        cube(cx + dx * U, cy + dy * U, top + 0.35 * U, 1.9 * U, 1.9 * U, 0.7 * U, BLOOD_S_DK)
        cube(cx + dx * U, cy + (dy + 0.1) * U, top + 0.8 * U, 1.3 * U, 1.3 * U, 0.6 * U, BLOOD_S)
    # a drip running off the print: over the vamp nose, down its front face, pooling on the toe-cap step
    cube(2.2 * U, 16.75 * U, top + 0.3 * U, 1.0 * U, 1.3 * U, 0.6 * U, BLOOD_S)
    cube(2.2 * U, 17.6 * U, G + 6.3 * U, 1.0 * U, 0.4 * U, 0.9 * U, BLOOD_S)
    cube(2.2 * U, 18.1 * U, G + 6.25 * U, 1.8 * U, 1.2 * U, 0.5 * U, BLOOD_S_HI)
    cube(-4.0 * U, 19.35 * U, G + 4.7 * U, 1.0 * U, 0.4 * U, 1.4 * U, BLOOD_S_DK)    # a second run down the toe-cap front
    cube(-4.0 * U, 19.6 * U, G + 3.0 * U, 0.8 * U, 0.4 * U, 0.9 * U, BLOOD_S)
    # spatter on the outer (+X) side and the toe-cap step
    rr = random.Random(57)
    for (y, h, w) in ((14.5, 4.6, 1.0), (12.0, 10.5, 0.8), (6.0, 8.0, 0.7), (17.0, 2.2, 0.8), (8.5, 13.2, 0.6)):
        xf = 9.4 if h < 3.6 else (9.2 if y > 15.5 else 9.0)
        cube((xf + 0.2) * U, y * U, G + h * U, 0.4 * U, w * U, w * U, BLOOD_S if rr.random() < 0.5 else BLOOD_S_HI)
    for (x, y) in ((-6.0, 18.0), (5.5, 18.2)):
        cube(x * U, y * U, G + 6.15 * U, 0.9 * U, 0.9 * U, 0.3 * U, BLOOD_S_DK)

def shoe_shot_blood_tint():
    """the trail paw prints / splats seen behind the shoe use the same dark glossy blood as the shoe in shots 01 + 17
    (keyed per frame on the shared materials, so every other shot keeps its delivered look)"""
    for (m, dark) in ((BLOOD_W, '#4c030a'), (BLOOD, '#3d0207')):
        base = tuple(_principled(m).inputs['Base Color'].default_value)[:3]; dk = srgb(dark)
        for c in range(3):
            bake(m.node_tree, 'nodes["Principled BSDF"].inputs[0].default_value', c,
                 (lambda c_: lambda t: dk[c_] if in_shoe_shot(t) else base[c_])(c), 'CONSTANT')

def build_nova():
    nova = humanoid('nova', PT.nova_atlas(), slim=True, extras=nova_extras)
    aw = 3 * P
    # blocky bloody PAW PRINT on the toe of her right red high-top (hook + loop shot)
    bm = MB(); paw_print(bm, 0.0, 0.0, 0.0, 0.85, BLOOD_W, z=0.0); pob = bm.build('boot_print')
    pob.parent = nova['leg1']; pob.location = (0.0, 0.128, -0.64); pob.rotation_euler = (math.radians(90), 0, 0)
    bm2 = MB()
    for (x, z) in ((0.07, -0.6), (-0.08, -0.7), (0.09, -0.72)): bm2.box(x, 0.129, z, 0.02, 0.006, 0.02, BLOOD_DK)
    bsp = bm2.build('boot_specks', nova['leg1'])
    for ob_ in (pob, bsp): hide_when(ob_, lambda t: not in_shoe_shot(t))
    for sd in (1, -1):
        smb = MB(); sneaker(smb, sd)
        if sd == 1: shoe_blood(smb)
        sob = smb.build('sneaker%d' % sd, nova['leg%d' % sd]); hide_when(sob, in_shoe_shot)
    def loc(t):
        x, y = nova_xy(t); w = walk_amt(t)
        return (x, y, 0.025 * w * abs(math.sin(math.pi * nova_dist(t) / (STRIDE / 2) * 0.5)))
    def leg(s):
        def f(t):
            w = walk_amt(t); ph = 2 * math.pi * nova_dist(t) / STRIDE
            return s * 28 * w * math.sin(ph) + (s * 4 if 19.6 < t < 20.3 else 0)
        return f
    def shoulder_world(t, side=1):
        x, y = nova_xy(t); r = math.radians(nova_rotz(t))
        lx = side * (0.25 + aw / 2)
        return Vector((x + lx * math.cos(r), y + lx * math.sin(r), loc(t)[2] + 1.4))
    def arm1(t):   # right arm holds the flashlight and aims it
        d = beam_target(t) - shoulder_world(t, 1)
        r = -math.radians(nova_rotz(t)); d = Vector((d.x * math.cos(r) - d.y * math.sin(r), d.x * math.sin(r) + d.y * math.cos(r), d.z))
        e = euler_pointing(d)
        tr_ = 1.2 * noise1(t * 2.0, 88) + (2.5 * noise1(t * 7.0, 89) if 22.6 < t < 28.6 else 0)   # hand tremble (fear later); steady again in 17 like the hook, so the torch pool does not jitter and the loop matches
        return (e[0] + tr_, e[1], e[2] + tr_)
    def armL(t):
        w = walk_amt(t); ph = 2 * math.pi * nova_dist(t) / STRIDE
        base = (22 * w * math.sin(ph), 0, -4)
        push = smooth((t - 9.55) / 0.3) * (1 - smooth((t - 11.1) / 0.3))          # pushes the wet leaves aside
        return (base[0] * (1 - push) + 80 * push, 0, base[2] * (1 - push) + 28 * push)
    body = lambda t: (4 * walk_amt(t) - (5 if 19.6 < t < 20.5 else 0), 0, 0)
    head = Tr([(0, (-34, 0, 4)), (1.5, (-36, 0, 4)), (2.4, (-34, 0, 2), 'o'), (2.9, (-14, 0, -4)), (5.4, (-14, 0, 0)), (8.0, (-18, 0, 10)), (9.6, (-12, 0, -10)),
               (11.4, (-8, 0, 0)), (13.0, (0, 0, 0)), (HIT, (2, 0, 0), 'o'), (HIT + 0.35, (14, 0, 4)), (17.6, (10, 0, -8)), (19.2, (6, 0, 6)),
               (20.8, (4, 0, 2)), (22.6, (2, 0, 0)), (23.4, (2, 0, 0), 'o'), (24.1, (-2, 0, -14)), (26.4, (-3, 0, -16)), (30, (-3, 0, -16))])
    headn = lambda t: tuple(a + b for a, b in zip(head(t), (1.5 * noise1(t * 0.8, 91), 0, 2.5 * noise1(t * 0.6, 92))))
    animate_humanoid(nova, dict(loc=loc, rotz=nova_rotz, body=body, head=headn, arm1=arm1, **{'arm-1': armL}, leg1=leg(1), **{'leg-1': leg(-1)}))
    # FLASHLIGHT: spot on the hand along the arm's -Z, warm; lens glow; soft fake beam cone
    beam = light('torch', 'SPOT', (0, 0, -0.82), 0, (1.0, 0.86, 0.64), 0.02)
    beam.parent = nova['arm1']; beam.data.spot_size = math.radians(34); beam.data.spot_blend = 0.35
    def torch_e(t):
        e = 90.0 if (t < 12.0 or t >= 28.6) else 90.0 + 110.0 * smooth((t - 12.0) / 1.0)   # 17 matches the hook
        if 0.0 <= t < 0.02: e *= 1.0
        return e * (1 + 0.04 * noise1(t * 9, 93))
    bake(beam.data, 'energy', 0, torch_e)
    lens = MB(); lens.box(0, 0, -0.805, 0.06, 0.06, 0.01, flat('torch_lens', (1.0, 0.92, 0.75), 0.2, emit=0.8)); lens.build('torch_lens', nova['arm1'])
    # fake volumetric cone (transparent + faint emission fading along its length)
    cm = bpy.data.materials.new('beam_cone'); cm.use_nodes = True; nt = cm.node_tree; N_ = nt.nodes; L_ = nt.links
    for n_ in list(N_): N_.remove(n_)
    out = N_.new('ShaderNodeOutputMaterial')
    tc = N_.new('ShaderNodeTexCoord'); sep = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sep.inputs['Vector'])
    mr = N_.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = -4.5
    mr.inputs['To Min'].default_value = 0.04; mr.inputs['To Max'].default_value = 0.0; L_.new(sep.outputs['Z'], mr.inputs['Value'])
    lw = N_.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    mul = N_.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L_.new(mr.outputs['Result'], mul.inputs[0])
    inv = N_.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L_.new(lw.outputs['Facing'], inv.inputs[1])
    L_.new(inv.outputs[0], mul.inputs[1])
    em = N_.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.88, 0.68, 1); em.inputs['Strength'].default_value = 1.0
    tr = N_.new('ShaderNodeBsdfTransparent'); ms = N_.new('ShaderNodeMixShader')
    L_.new(mul.outputs[0], ms.inputs[0]); L_.new(tr.outputs[0], ms.inputs[1]); L_.new(em.outputs[0], ms.inputs[2]); L_.new(ms.outputs[0], out.inputs['Surface'])
    bme = bmesh.new(); bmesh.ops.create_cone(bme, cap_ends=False, cap_tris=False, segments=24, radius1=0.03, radius2=1.35, depth=4.5)
    me = bpy.data.meshes.new('beam_cone'); bme.to_mesh(me); bme.free(); me.materials.append(cm)
    for pl in me.polygons: pl.use_smooth = True
    cone = bpy.data.objects.new('beam_cone', me); scene.collection.objects.link(cone); cone.parent = nova['arm1']; cone.location = (0, 0, -0.82 - 2.25)
    try: cone.visible_shadow = False
    except Exception: pass
    hide_when(cone, lambda t: shot_at(t)['n'] in ('04_forest_wide', '07_entrance', '13_cage_rows', '10_REVEAL'))   # never from inside the cone
    return nova

# ------------------------------------------------------------ the GRINNER: unseen until the end, then behind her shoulder
LURK = GG.pose_add(GG.POSES['hunch'], {'hips': (-14, 0, 0), 'spine1': (-8, 0, 0), 'spine2': (-6, 0, 0), 'neck': (10, 0, 0), 'head': (30, 0, -12),
                                        'shL': (40, 0, 6), 'elL': (-40, 0, 0), 'shR': (44, 0, -6), 'elR': (-44, 0, 0)})
LOW = GG.pose_add(LURK, {'hips': (18, 0, 0), 'spine1': (10, 0, 0), 'neck': (-12, 0, 0), 'head': (-18, 0, 6)})
G_FINAL = (PATH_X + 0.4, END_Y - 0.82)        # root: head ends ~0.35 m behind her right shoulder
G_START = (PATH_X + 0.55, END_Y - 1.5)
G_ROT = (0, 0, 180)
def g_state(t):
    if t < 22.9: return (PARK, G_ROT, LURK)
    u = smooth((t - 23.0) / 2.0)
    pose = GG.pose_lerp(LOW, LURK, u)
    tw = 1.2 * noise1(t * 1.3, 301) + (3.0 * math.exp(-((t - 24.2) / 0.05) ** 2))          # micro-stutter + one twitch
    tilt = 16 * smooth((t - 25.2) / 0.5)
    pose = GG.pose_add(pose, {'head': (tw, 0, tilt + 0.6 * tw), 'spine2': (1.2 * math.sin(t * 2 * math.pi * 0.45), 0, 0),
                              'neck': (0.8 * math.sin(t * 2 * math.pi * 0.45 + 1), 0, 0)})
    xy = (mix(G_START[0], G_FINAL[0], u), mix(G_START[1], G_FINAL[1], u))
    return (g_ground(pose, xy, G_ROT, 0.0), G_ROT, pose)
def g_head_world(t):
    st = g_state(max(t, 23.0)); W = GG.fk(st[2], st[0], st[1]); return Vector(GG.point(W, 'head_c'))
def g_pt(t, name):
    st = g_state(max(t, 23.0)); W = GG.fk(st[2], st[0], st[1]); return Vector(GG.point(W, name))

def end_drop():
    """S17: one blood drop from the grin lands next to her shoe; the same splat sits by her shoe in the hook (same spot in
    HER frame, same cube layout), so the loop matches. Old world-placed hook_splat kept for every other shot."""
    hook = (PATH_X + 0.32, START_Y + 0.05)
    SPLAT_REL = (0.40, 0.16, 0.0)
    T0, T1 = 29.2, 29.55
    land = nova_rel(T1, SPLAT_REL)
    m = MB(); m.box(0, 0, 0, 0.022, 0.022, 0.03, BLOOD_S_HI); d = m.build('end_drop')
    def pos(t):
        if t < T0: return PARK
        if t < T1: u = (t - T0) / (T1 - T0); return (land[0], land[1], 1.45 * (1 - u * u) + 0.01)
        return PARK
    bake_vec(d, 'location', pos)
    sm = MB(); rr = random.Random(5)
    sm.box(0, 0, 0.004, 0.05, 0.045, 0.006, BLOOD_W)
    for k in range(5): sm.box(rr.uniform(-0.06, 0.06), rr.uniform(-0.06, 0.06), 0.004, 0.016, 0.016, 0.006, BLOOD)
    ob = sm.build('hook_splat', loc=(hook[0], hook[1], 0.0)); hide_when(ob, lambda t: not in_shoe_shot(t))
    # the shoe-shot splat: dark glossy maroon cubes, layered (clotted rim, body, wet core) + satellite drops
    rr = random.Random(5)
    def splat_mesh(nm):
        q = MB()
        q.box(0, 0, 0.003, 0.075, 0.062, 0.006, BLOOD_S_DK)
        q.box(0.004, -0.002, 0.007, 0.056, 0.046, 0.006, BLOOD_S)
        q.box(-0.006, 0.004, 0.0105, 0.026, 0.02, 0.004, BLOOD_S_HI)
        r2 = random.Random(9)
        for k in range(7):
            a = r2.uniform(0, 2 * math.pi); dd = r2.uniform(0.055, 0.11); w = r2.uniform(0.01, 0.02)
            q.box(dd * math.cos(a), dd * math.sin(a), 0.004, w, w, 0.007, BLOOD_S if k % 2 else BLOOD_S_DK)
        return q
    for (nm, tt, vis) in (('hook_splat_s', 0.0, lambda t: shot_at(t)['n'] == '01_hook_shoe'), ('end_splat', T1, lambda t: t >= T1)):
        c = nova_rel(tt, SPLAT_REL); ob = splat_mesh(nm).build(nm, loc=(c[0], c[1], 0.0))
        ob.rotation_euler = (0, 0, math.radians(nova_rotz(tt))); hide_when(ob, vis)
# ------------------------------------------------------------ wet bushes she pushes through (S06)
def bushes():
    rr = random.Random(81)
    for k, (x, y) in enumerate(((-0.55, -5.7), (1.25, -5.55), (-0.9, -5.1), (1.6, -6.2))):
        piv = empty('bush%d' % k, (x, y, 0.0)); m = MB()
        h = 2 if k != 4 else 1
        for z in range(h):
            for dx in (-0.5, 0.0, 0.5):
                if rr.random() < 0.75: m.box(dx, rr.uniform(-0.2, 0.2), z * 0.55 + 0.4, 0.8, 0.8, 0.8, LEAF)
        m.build('bushm%d' % k, piv)
        sg = 1 if x > PATH_X else -1
        def wob(t, sg=sg, k=k):
            a = math.exp(-max(0.0, t - 9.9 - 0.15 * k) * 2.5) * math.sin((t - 9.9) * 11) if t > 9.9 else 0.0
            return math.radians(9 * a * sg)
        bake(piv, 'rotation_euler', 1, wob)

# ------------------------------------------------------------ lights / world
SUN_DIR = Vector((0.35, 0.55, -0.75)).normalized()
def lights_world():
    w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.03, 0.045, 0.095, 1)
    LIGHTNING = lambda t: (6.98 <= t < 7.03) or (7.09 <= t < 7.16)
    bake(w.node_tree, 'nodes["Background"].inputs[1].default_value', 0, lambda t: 6.0 if LIGHTNING(t) else 1.0, 'CONSTANT')
    moon = light('moon', 'SUN', (0, 0, 30), 1.1, (0.55, 0.68, 1.0)); moon.data.angle = math.radians(1.0)
    moon.rotation_euler = SUN_DIR.to_track_quat('-Z', 'Y').to_euler()
    bake(moon.data, 'energy', 0, lambda t: 14.0 if LIGHTNING(t) else 1.1, 'CONSTANT')
    trail = light('trail_moon', 'AREA', (PATH_X, -9.0, 9.0), 0, (0.55, 0.68, 1.0), 4.0); trail.data.shape = 'RECTANGLE'; trail.data.size_y = 22.0
    aim(trail, (PATH_X, -9.0, 0.0)); bake(trail.data, 'energy', 0, lambda t: 2600.0 if (t < 13.0 or t >= 28.6) else 0.0, 'CONSTANT')   # 17 = hook light
    sky = light('sky_fill', 'AREA', (0.0, -6.0, 15.0), 6000.0, (0.55, 0.66, 1.0), 40.0); aim(sky, (0.0, -6.0, 0.0))
    top = light('lair_top', 'SPOT', (0.3, 4.5, 12.0), 0, (0.55, 0.68, 1.0), 1.0); aim(top, (0.3, 4.5, 0.0))
    top.data.spot_size = math.radians(55); top.data.spot_blend = 0.6
    bake(top.data, 'energy', 0, lambda t: 4500.0 if t >= 11.4 else 0.0, 'CONSTANT')
    wash = light('reveal_wash', 'AREA', (0.35, -1.75, 1.6), 0, (1.0, 0.82, 0.6), 1.2); aim(wash, (0.0, 5.0, 2.2))
    bake(wash.data, 'energy', 0, lambda t: 0.0 if t < HIT else 1500.0 * smooth((t - HIT) / 0.07) * (1 - 0.35 * smooth((t - HIT - 0.3) / 1.5)))
    grim = light('grin_rim', 'POINT', (PATH_X + 1.2, END_Y - 1.75, 2.2), 0, (0.5, 0.72, 1.0), 0.15)
    bake(grim.data, 'energy', 0, lambda t: 40.0 if t >= 22.9 else 0.0, 'CONSTANT')
    gkey = light('grin_key', 'POINT', (PATH_X + 0.95, END_Y + 0.3, 1.5), 0, (1.0, 0.78, 0.55), 0.2)
    bake(gkey.data, 'energy', 0, lambda t: 7.0 if t >= 22.9 else 0.0, 'CONSTANT')
    nb = light('nova_bounce', 'POINT', (PATH_X + 0.05, END_Y + 0.6, 1.55), 0, (1.0, 0.82, 0.6), 0.25)
    bake(nb.data, 'energy', 0, lambda t: 6.0 if t >= 13.0 else 0.0, 'CONSTANT')

# ------------------------------------------------------------ cameras: (t0, t1, cam fn, target fn, lens, roll, shake, still, fill, fstop)
def L2(a, b, e='s'):
    a, b = Vector(a), Vector(b)
    def f(u, t): return a.lerp(b, {'s': smooth(u), 'l': u, 'o': 1 - (1 - u) ** 3, 'i': u ** 3}[e])
    return f
def nface(t):
    x, y = nova_xy(t); return Vector((x, y + 0.2, 1.72))
def nova_rel(t, v):
    """a point given in Nova's own frame (x = her right, y = forward) -> world, following her position AND heading, so the
    hook (t=0, heading 0) and the loop end (t=30, heading 12 deg) frame the shoe identically for the seamless loop"""
    x, y = nova_xy(t); r = math.radians(nova_rotz(t)); c, sn = math.cos(r), math.sin(r)
    return Vector((x + v[0] * c - v[1] * sn, y + v[0] * sn + v[1] * c, v[2]))
def shoe(t):
    return nova_rel(t, (SHOE_REL[0], 0.08, 0.12))          # centre of the modelled right high-top
SHOE_CAM = (0.62, 0.80, 0.80)                               # pulled back + 3/4 from above (was 0.2, 0.55, 0.13): toe-to-heel silhouette and the print on the vamp read
def shoe_cam(t, k): return nova_rel(t, (SHOE_REL[0] + SHOE_CAM[0] * k, 0.08 + SHOE_CAM[1] * k, 0.12 + SHOE_CAM[2] * k))
def shoe_tgt(t): return nova_rel(t, (SHOE_REL[0] - 0.06, 0.04, 0.16))
COOL = (0.6, 0.72, 1.0); WARM = (1.0, 0.82, 0.6)
SHOTS = [
    dict(n='01_hook_shoe', t0=0.0, t1=1.5, cam=lambda u, t: shoe_cam(0, 1.0 - 0.1 * smooth(u)), tgt=lambda u, t: shoe_tgt(0),
         lens=(40, 40), roll=0, shake=0.0015, still=0.6, fill=(4.0, WARM), fstop=5.6),
    dict(n='02_nova_cu', t0=1.5, t1=3.2, cam=lambda u, t: nface(t) + Vector((0.3, 1.7 - 0.2 * smooth(u), -0.18)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.1)),
         lens=(45, 45), roll=-2, shake=0.002, still=2.6, fill=(14.0, WARM), fstop=2.8),
    dict(n='03_pov_prints', t0=3.2, t1=5.4, cam=L2((0.12, -11.35, 0.32), (0.15, -10.2, 0.36)), tgt=L2((0.38, -8.6, 0.0), (0.42, -6.8, 0.05)),
         lens=(24, 24), roll=0, shake=0.002, still=4.3, fill=(0.0, WARM), fstop=4.0),
    dict(n='04_forest_wide', t0=5.4, t1=8.0, cam=L2((1.9, -4.4, 1.65), (1.8, -4.8, 1.6)), tgt=lambda u, t: Vector((nova_xy(t)[0], nova_xy(t)[1], 1.5)),
         lens=(22, 23), roll=0, shake=0.0015, still=7.0, fill=(0.0, COOL), fstop=5.6),
    dict(n='05_feet_track', t0=8.0, t1=9.6, cam=lambda u, t: Vector((nova_xy(t)[0] + 0.7, nova_xy(t)[1] + 0.95, 0.24)),
         tgt=lambda u, t: Vector((nova_xy(t)[0] + 0.05, nova_xy(t)[1] + 0.3, 0.1)), lens=(28, 28), roll=4, shake=0.003, still=8.8, fill=(6.0, WARM), fstop=3.5),
    dict(n='06_bushes', t0=9.6, t1=11.4, cam=L2((0.55, -3.55, 1.75), (0.5, -3.45, 1.75)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.1)),
         lens=(38, 40), roll=0, shake=0.0025, still=10.9, fill=(12.0, COOL), fstop=3.2),
    dict(n='07_entrance', t0=11.4, t1=13.0, cam=L2((-0.6, -6.6, 2.6), (-0.45, -6.0, 2.45)), tgt=L2((0.45, 0.5, 1.7), (0.45, 0.5, 1.6)),
         lens=(24, 25), roll=0, shake=0.0015, still=12.6, fill=(0.0, COOL), fstop=5.6),
    dict(n='08_nova_listen', t0=13.0, t1=14.6, cam=L2((0.75, -0.25, 1.62), (0.7, -0.45, 1.62)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.03)),
         lens=(45, 48), roll=3, shake=0.002, still=14.0, fill=(14.0, WARM), fstop=2.8),
    dict(n='09_pov_dark', t0=14.6, t1=HIT, cam=lambda u, t: nface(t) + Vector((0.08, 0.22, -0.1)), tgt=lambda u, t: beam_target(t) * 0.6 + Vector((0.4, 4.0, 1.0)) * 0.4,
         lens=(24, 24), roll=0, shake=0.002, still=15.0, fill=(0.0, WARM), fstop=4.0),
    dict(n='10_REVEAL', t0=HIT, t1=17.6, cam=L2((0.95, -1.35, 0.95), (0.8, -0.65, 1.2), 'o'), tgt=L2((0.3, 5.0, 2.7), (0.3, 5.0, 2.5)),
         lens=(16, 18), roll=-3, shake=0.0025, still=16.2, fill=(0.0, WARM), fstop=8.0),
    dict(n='11_swing_cage', t0=17.6, t1=19.2, cam=L2((0.5, 2.55, 2.15), (0.6, 2.8, 2.15)), tgt=lambda u, t: Vector((SWING[0], SWING[1], 2.6)),
         lens=(40, 44), roll=2, shake=0.002, still=18.4, fill=(0.0, WARM), fstop=4.0),
    dict(n='12_nova_react', t0=19.2, t1=20.8, cam=L2((0.55, -0.15, 1.62), (0.55, -0.3, 1.6)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.03)),
         lens=(45, 48), roll=-3, shake=0.004, still=20.0, fill=(14.0, WARM), fstop=2.8),
    dict(n='13_cage_rows', t0=20.8, t1=22.6, cam=L2((-3.05, 1.2, 1.1), (-3.05, 3.5, 1.2)), tgt=lambda u, t: Vector((-4.35, 2.4 + 2.3 * smooth(u), 0.9)),
         lens=(28, 28), roll=0, shake=0.0015, still=21.8, fill=(0.0, WARM), fstop=4.0),
    dict(n='14_behind_her', t0=22.6, t1=25.0, cam=L2((PATH_X + 0.22, END_Y + 2.3, 1.64), (PATH_X + 0.2, END_Y + 2.05, 1.64)),
         tgt=lambda u, t: (nface(t) + g_head_world(max(t, 24.6))) * 0.5 + Vector((0, 0, -0.04)), lens=(42, 45), roll=0, shake=0.0015, still=24.6, fill=(8.0, WARM), fstop=2.4),
    dict(n='15_grin', t0=25.0, t1=26.4, cam=L2((PATH_X + 0.3, END_Y + 0.78, 1.58), (PATH_X + 0.32, END_Y + 0.72, 1.58)), tgt=lambda u, t: g_head_world(t) + Vector((0, 0, -0.06)),
         lens=(58, 62), roll=4, shake=0.0015, still=25.9, fill=(0.6, COOL), fstop=2.8, focus=lambda u, t, p: (g_head_world(t) - p).length),
    dict(n='16_title', t0=26.4, t1=28.6, cam=L2((PATH_X + 0.27, END_Y + 2.7, 1.45), (PATH_X + 0.25, END_Y + 2.5, 1.45)),
         tgt=lambda u, t: (nface(t) + g_head_world(t)) * 0.5 + Vector((0, 0, -0.12)), lens=(32, 33), roll=0, shake=0.001, still=27.6, fill=(8.0, WARM), fstop=4.0),
    dict(n='17_loop_shoe', t0=28.6, t1=30.0, cam=lambda u, t: shoe_cam(t, 1.0 + 0.1 * (1 - smooth(u))), tgt=lambda u, t: shoe_tgt(t),
         lens=(40, 40), roll=0, shake=0.0015, still=29.8, fill=(4.0, WARM), fstop=5.6),
]
# beam points back down at the shoe at the end (matches the hook)
_bt = beam_target
def beam_target(t):
    if t >= 28.6:                                            # shot 17: exactly the hook's beam, in her own frame
        return nova_rel(t, (0.2, 0.55, 0.0))
    if t >= 28.3:
        x, y = nova_xy(t); return Vector((x + 0.2, y + 0.55, 0.0)).lerp(_bt(28.3), 1 - smooth((t - 28.3) / 0.35))
    return _bt(t)

def long_view(s):
    """16:9 framing for the long version (own composition, not a crop): wider lens-relative view, subject on the left
    third, same camera path. Per-shot overrides: s['long'] = dict(cam=..., tgt=..., lens=(a, b))."""
    lo = s.get('long', {})
    cam = lo.get('cam', s['cam']); lens = lo.get('lens', (s['lens'][0] * 1.15, s['lens'][1] * 1.15))
    if 'tgt' in lo: return cam, lo['tgt'], lens
    def tgt(u, t, s=s, cam=cam):
        p = cam(u, t); q = s['tgt'](u, t); d = q - p
        side = Vector((d.y, -d.x, 0.0)); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        return q + side * 0.1 * d.length
    return cam, tgt, lens

def shot_at(tau):
    cur = SHOTS[0]
    for s_ in SHOTS:
        if s_['t0'] <= tau + 1e-9: cur = s_
    return cur

def build_cameras(long=False, fills=True):
    cams = []
    for i, s in enumerate(SHOTS):
        camf, tgtf, lens = long_view(s) if long else (s['cam'], s['tgt'], s['lens'])
        cd = bpy.data.cameras.new(('LCAM_' if long else 'CAM_') + s['n']); cd.clip_start = 0.005; cd.clip_end = 300
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 if not long else 20.25; cd.sensor_width = 36
        cam = bpy.data.objects.new(cd.name, cd); scene.collection.objects.link(cam); cam.rotation_mode = 'QUATERNION'
        cd.dof.use_dof = True; cd.dof.aperture_fstop = s['fstop']
        f0, f1 = F(s['t0']), F(s['t1'])
        fr = list(range(max(1, f0 - 1), min(NF, f1 + 1) + 1))
        prev = [None]; cache = {}
        for f in fr:
            t = T(f); CTX['tau'] = t; CTX['f'] = f
            u = clamp((t - s['t0']) / (s['t1'] - s['t0']))
            p = camf(u, t); q = tgtf(u, t)
            d = (q - p).length; k = max(0.3, d * 0.3)
            if 'focus' in s: d = s['focus'](u, t, p)
            sh = s['shake']
            if s['n'] == '10_REVEAL' and t < HIT + 0.4: sh *= 1 + 5 * math.exp(-(t - HIT) * 10)
            q2 = q + Vector((noise1(t, i * 7 + 1, (1.1, 2.7, 7.3)), noise1(t, i * 7 + 2, (1.3, 3.1, 6.7)), 0.7 * noise1(t, i * 7 + 3, (0.9, 2.3, 8.1)))) * sh * k * 4
            quat = (q2 - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(s['roll']))
            if prev[0] is not None and prev[0].dot(quat) < 0: quat.negate()
            prev[0] = quat
            ln = lens[0] + (lens[1] - lens[0]) * smooth(u)
            cache[f] = (p, quat, ln, d)
        CTX['f'] = None
        for j in range(3): bake(cam, 'location', j, lambda t, j=j: cache[CTX['f']][0][j], frames=fr)
        for j in range(4): bake(cam, 'rotation_quaternion', j, lambda t, j=j: cache[CTX['f']][1][j], frames=fr)
        bake(cd, 'lens', 0, lambda t: cache[CTX['f']][2], frames=fr)
        bake(cd, 'dof.focus_distance', 0, lambda t: cache[CTX['f']][3], frames=fr)
        if fills:
            e, col = s['fill']
            fl = light(('LFILL_' if long else 'FILL_') + s['n'], 'POINT', (0.25, 0.3, 0.05), 0, col, 0.4); fl.parent = cam
            bake(fl.data, 'energy', 0, lambda t, s=s, e=e: e if s['t0'] <= t < s['t1'] else 0.0, 'CONSTANT')
        cams.append(cam)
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

QUAL = {'preview': (540, 960, 32), 'lookdev': (540, 960, 64), 'draft': (360, 640, 12), 'full': (1080, 1920, 16)}
def set_quality(mode, long=False, samples=0, mblur=None):
    r = scene.render; cy = scene.cycles
    w, h, spp = QUAL[mode]
    if long: w, h = h, w                     # 16:9 long version: 1920x1080 at full
    r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100
    spp = samples or spp; cy.samples = spp
    cy.adaptive_threshold = 0.03 if spp <= 24 else 0.02
    r.use_motion_blur = (mode in ('full', 'draft')) if mblur is None else mblur

def setup_render():
    r = scene.render; r.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'
    set_quality(opts.mode, LONG, opts.samples)
    cy.use_adaptive_sampling = True; cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    for k_, v_ in (('denoising_input_passes', 'RGB_ALBEDO_NORMAL'), ('denoising_prefilter', 'ACCURATE')):
        try: setattr(cy, k_, v_)
        except Exception: pass
    cy.max_bounces = 5; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 16
    cy.caustics_reflective = False; cy.caustics_refractive = False
    try: cy.light_tree = True
    except Exception: pass
    r.motion_blur_shutter = 0.5; r.fps = FPS; r.use_persistent_data = True
    scene.frame_start, scene.frame_end = 1, NF
    vs = scene.view_settings
    try: vs.view_transform = 'AgX'
    except Exception: pass
    for lk in ('AgX - Base Contrast', 'Medium Contrast', 'None'):
        try: vs.look = lk; break
        except Exception: pass
    EXPO = {'01_hook_shoe': 1.3, '02_nova_cu': 1.1, '03_pov_prints': 1.3, '04_forest_wide': 1.5, '05_feet_track': 1.3, '06_bushes': 1.2,
            '07_entrance': 1.3, '08_nova_listen': 1.1, '09_pov_dark': 0.9, '10_REVEAL': 0.9, '11_swing_cage': 1.0, '12_nova_react': 1.0,
            '13_cage_rows': 1.1, '14_behind_her': 1.0, '15_grin': 1.0, '16_title': 1.0, '17_loop_shoe': 1.3}
    def ex(tau):
        cur = shot_at(tau); return EXPO.get(cur['n'], 1.0) + opts.exposure
    bake(scene, 'view_settings.exposure', 0, ex, 'CONSTANT')
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'

# ------------------------------------------------------------ LOOKDEV: creature v8 + the pixel textures / skins
def lookdev_main():
    rr = random.Random(3)
    mb = MB()
    for x in range(-4, 5):
        for y in range(-4, 6): mb.box(x + 0.5, y + 0.5, -0.5, 1, 1, 1, COBBLE if (x + y) % 3 else MCOBBLE)
    for x in range(-4, 5):
        for z in range(4): mb.box(x + 0.5, 3.5, z + 0.5, 1, 1, 1, STONEB if rr.random() < 0.6 else MSTONEB)
    mb.build('ld_set')
    # texture board (x 12..) : every block tile as 1 m blocks + skins in front
    tb = MB(); names = [GRASS_S, DIRT, PATH, LOG, LEAF, STONEB, MSTONEB, COBBLE, MCOBBLE, PLANK, DPLANK, IRON,
                        mat_px('brick', rough=0.8, bump=0.5), mat_px('glass', rough=0.05, bump=0.0, alpha=True), mat_px('wool_red', rough=0.95, bump=0.2),
                        mat_px('bookshelf', rough=0.8, bump=0.3), mat_px('door', rough=0.7, bump=0.3), FUR]
    for i, m in enumerate(names):
        x, z = 10.5 + (i % 6), 0.5 + (i // 6)
        tb.box(x, 3.5, z, 1, 1, 1, m, top=GRASS_T if m is GRASS_S else None)
    for x in range(9, 18):
        for y in range(-3, 3): tb.box(x + 0.5, y + 0.5, -0.5, 1, 1, 1, GRASS_S, top=GRASS_T)
    tb.build('ld_board')
    nova = humanoid('ldnova', PT.nova_atlas(), slim=True, extras=nova_extras); nova['root'].location = (12.3, 1.2, 0.0)
    nova['root'].rotation_euler = (0, 0, math.radians(-12)); nova['arm1'].rotation_euler = (math.radians(-60), 0, math.radians(8))
    steve = humanoid('ldsteve', PT.steve_atlas(False)); steve['root'].location = (13.9, 1.4, 0.0); steve['root'].rotation_euler = (0, 0, math.radians(14))
    nst = humanoid('ldnether', PT.steve_atlas(True)); nst['root'].location = (15.5, 1.5, 0.0); nst['root'].rotation_euler = (0, 0, math.radians(18))
    eye = flat('nether_eye', (1.0, 0.18, 0.04), 0.3, emit=18.0); em = MB()
    for x in (-0.125 + P / 2 - P * 0.5 + 0.0625 - 0.03125, 0.0):
        pass
    for xs in (-3, 1):   # atlas eye sockets at px columns 1-2 and 5-6, row 4
        em.box((xs + 1) * P, 0.256, 0.5 - 4.5 * P, 2 * P, 0.01, P, eye)
    em.build('ldnether_eyes', nst['head'])
    w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.028, 0.055, 1)
    key = light('ld_key', 'AREA', (-1.6, -2.4, 2.3), 110, (1.0, 0.82, 0.58), 1.2); aim(key, (0, -0.3, 1.1))
    rim = light('ld_rim', 'AREA', (1.5, 1.6, 2.5), 380, (0.45, 0.72, 1.0), 1.0); aim(rim, (0, -0.3, 1.1))
    rim2 = light('ld_rim2', 'AREA', (-1.6, 1.3, 1.6), 180, (0.45, 0.72, 1.0), 0.8); aim(rim2, (0, -0.3, 0.9))
    amb = light('ld_amb', 'AREA', (0, -0.5, 3.2), 70, (0.6, 0.7, 1.0), 4.0); aim(amb, (0, -0.5, 0))
    bk = light('ld_board_key', 'AREA', (12.5, -3.5, 4.0), 900, (1.0, 0.93, 0.85), 4.0); aim(bk, (13.5, 2.0, 1.2))
    bf = light('ld_board_rim', 'AREA', (17.5, 0.0, 3.0), 250, (0.55, 0.7, 1.0), 2.0); aim(bf, (13.5, 1.5, 1.0))
    gA = Grinner('ldA', gape=0.35); gB = Grinner('ldB', gape=0.0); gC = Grinner('ldC', gape=1.0)
    setup_compositor(); setup_render()
    scene.view_settings.exposure = 0.5 + opts.exposure
    os.makedirs(opts.out, exist_ok=True); outdir = os.path.abspath(opts.out)
    def place(g, pose, hd=-20.0, xy=(0.0, 0.0), lift=0.0):
        for o in (gA, gB, gC):
            if o is not g: o.set_pose((0, 0, -50), (0, 0, 0), {})
        rot = (0, 0, hd); loc = g_ground(pose, xy, rot, lift); g.set_pose(loc, rot, pose); bpy.context.view_layer.update()
        return GG.fk(pose, loc, rot)
    cd = bpy.data.cameras.new('ld_cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36; cd.dof.use_dof = True
    cam = bpy.data.objects.new('ld_cam', cd); scene.collection.objects.link(cam); scene.camera = cam
    camfill = light('ld_camfill', 'POINT', (0, 0, 0), 0, (0.8, 0.85, 1.0), 0.4); camfill.parent = cam; camfill.location = (0.3, 0.35, 0.0)
    def shoot(k, nm, eye_, tgt, lens, fstop, fill):
        t0 = time.time()
        cam.location = eye_; aim(cam, tgt); cd.lens = lens; cd.dof.focus_distance = (Vector(eye_) - Vector(tgt)).length; cd.dof.aperture_fstop = fstop
        camfill.data.energy = fill
        scene.render.filepath = os.path.join(outdir, 'f_%05d_%s.png' % (k, nm)); bpy.ops.render.render(write_still=True)
        print('LOOKDEV', nm, '%.1fs' % (time.time() - t0), flush=True)
    W = place(gA, GG.POSES['hunch'], -20.0)
    ch = Vector(GG.point(W, 'chest')); hc = Vector(GG.point(W, 'head_c')); mid = (ch + hc) / 2 + Vector((0, 0, -0.25))
    shoot(1, 'front34', mid + Vector((1.2, -2.6, 0.15)), mid, 30, 5.6, 35)
    shoot(2, 'side', mid + Vector((2.9, 0.35, 0.1)), mid, 30, 5.6, 50)
    for k, (g, nm) in enumerate(((gB, 'face_closed'), (gC, 'face_open'))):
        W = place(g, GG.POSES['window'], -10.0)
        hc = Vector(GG.point(W, 'head_c')); hm = W['head']; fwd = (Vector(GG.m_ap(hm, (0, -1, 0))) - Vector(GG.m_ap(hm, (0, 0, 0)))).normalized()
        shoot(3 + k, nm, hc + fwd * 0.72 + Vector((0.16, 0, 0.02)), hc + Vector((0, 0, -0.05)), 55, 4.0, 10)
    # the ending composition test: grin over a shoulder (Nova stand-in = the board Nova moved here)
    nova['root'].location = (0.0, -0.6, 0.0); nova['root'].rotation_euler = (0, 0, 0)
    W = place(gA, LURK, 180.0, (0.6, -0.6 - 0.94), 0.0)
    nova['arm1'].rotation_euler = (0, 0, 0)
    shoot(5, 'over_shoulder', Vector((0.55, 1.5, 1.64)), Vector((0.28, -0.8, 1.7)), 42, 2.8, 8)
    nova['root'].location = (12.3, 1.2, 0.0); nova['root'].rotation_euler = (0, 0, math.radians(-12))
    place(gA, GG.POSES['hunch'], -20.0, (0, 0), -50)
    shoot(6, 'textures_skins', Vector((13.6, -3.4, 1.55)), Vector((13.6, 2.0, 1.25)), 24, 8.0, 0)

# ------------------------------------------------------------ main
EXTRA_STILLS = [(0.05, '01a_first_frame'), (HIT + 0.03, '10a_hit_frame'), (23.9, '14a_grin_emerges'), (29.98, '17b_last_frame')]
TIMING_T = [(16.2, 'reveal'), (6.5, 'forest')]
def main():
    if opts.mode == 'lookdev':
        lookdev_main(); return
    build_forest(); build_lair(); build_cages(); build_prints(); rain(); bushes()
    shoe_splashes((PATH_X + 0.125, START_Y + 0.1), 'a'); shoe_splashes((PATH_X + 0.125, END_Y + 0.1), 'b')
    nova = build_nova(); shoe_rain(); shoe_shot_blood_tint()
    grinner = Grinner('grinner', gape=0.35); grinner.bake(g_state)
    for ob_ in grinner.meshes: hide_when(ob_, lambda t: shot_at(t)['n'] != '17_loop_shoe')   # loop end must match the hook (no legs behind her)
    end_drop(); lights_world()
    cams_s = build_cameras(False, fills=not LONG)
    cams_l = build_cameras(True, fills=LONG) if (LONG or opts.timing) else None
    setup_compositor(); setup_render()
    os.makedirs(opts.out, exist_ok=True); outdir = os.path.abspath(opts.out)
    def cam_for(f, long=LONG):
        t = T(f); best = 0
        for i, s in enumerate(SHOTS):
            if s['t0'] <= t + 1e-6: best = i
        return (cams_l if long else cams_s)[best]
    names = {F(s['still']): s['n'] for s in SHOTS}
    for t_, n_ in EXTRA_STILLS: names[F(t_)] = n_
    if opts.frames:
        allf = [int(x) for x in opts.frames.split(',')]; mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'preview':
        allf = sorted(names); mine = allf[opts.shard::opts.shards]
    else:
        allf = list(ALLF); n = len(allf); a = n * opts.shard // opts.shards; b = n * (opts.shard + 1) // opts.shards
        mine = allf[a:b]
    print('SHARD', opts.shard, 'frames', len(mine), mine[:3], mine[-2:], flush=True)
    for f in mine:
        t0 = time.time(); scene.frame_set(f); scene.camera = cam_for(f)
        fn = ('f_%05d_%s.png' % (f, names.get(f, ''))) if opts.mode == 'preview' and not opts.frames else 'f_%05d.png' % f
        scene.render.filepath = os.path.join(outdir, fn)
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, scene.camera.name, '%.1fs' % (time.time() - t0), flush=True)
    bad = [f for f in mine if not any(n.startswith('f_%05d' % f) and os.path.getsize(os.path.join(outdir, n)) > 1024 for n in os.listdir(outdir))]
    print('CHECK shard', opts.shard, 'expected', len(mine), 'bad', bad, flush=True)
    if bad: raise SystemExit('missing/empty frames: %s' % bad)
    if opts.timing:
        # real per-frame cost at delivery settings: short = 1080x1920 16 spp + motion blur; long = 1920x1080 48 spp + motion blur
        tdir = os.path.join(outdir, 'timing'); os.makedirs(tdir, exist_ok=True); lines = []
        for (long, spp) in ((False, 16), (True, 48)):
            set_quality('full', long, spp, mblur=True)
            for (tt_, nm) in TIMING_T:
                f = F(tt_); scene.frame_set(f); scene.camera = cam_for(f, long)
                scene.render.filepath = os.path.join(tdir, 't_%s_%s_%dspp.png' % ('long' if long else 'short', nm, spp))
                t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
                line = 'TIMING %s %s %dx%d %d spp mblur: %.1f s' % ('long' if long else 'short', nm, scene.render.resolution_x, scene.render.resolution_y, spp, dt)
                print(line, flush=True); lines.append(line)
        open(os.path.join(tdir, 'timing.txt'), 'w').write('\n'.join(lines) + '\n')

main()
