# EPISODE 4 - "IT KNOWS HER NAME" - 30 s vertical (9:16, 1080x1920) at a REAL 60 fps, Minecraft-style horror Short, 100% code
# (Blender bpy). Series ep 4 of 6. Story: Nova flees the grinner's lair (Ep3) through the rainy night forest; a whisper says
# her name; she stops, looks up - the grinner hangs UPSIDE DOWN from a branch, grin half-lit by her flashlight (MUSIC HIT
# 11.6 s = frame 697); it drops and chases her on all fours; she bangs on Steve's wooden door; it creaks open onto darkness ->
# cut to black (29.75 s) -> loops to frame 1 (same face framing). Title IT KNOWS HER NAME. (post.sh, 26.7-28.3 s).
# Nether Steve / Steve's face are NOT shown (Ep5/Ep6).
# Built on ep3/film.py (helpers, pixel textures ep4/pixtex.py, GRINNER v8 ep4/grinner_geo.py, Nova skin atlas, the modelled
# red high-top from the Ep3 shoe fix v3b 0be8294).
# Usage: blender -b -P ep4/film.py -- --mode preview|draft|full|check --samples N --shard 0 --shards 16 --out out [--frames 1,2]
#        [--timing 1] [--exposure 0]      (check = print where Nova / the grinner land in every shot's frame, no render)
# Creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0.
import bpy, bmesh, math, random, sys, os, argparse, time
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

# ------------------------------------------------------------ shared builders copied from ep3/film.py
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

def wall_block(mb, x, y, z, rr):
    c = rr.random()
    m = STONEB if c < 0.42 else MSTONEB if c < 0.62 else COBBLE if c < 0.85 else MCOBBLE
    mb.box(x, y, z, 1, 1, 1, m)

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

def euler_pointing(d):
    """XYZ Euler (deg) whose rotation maps local -Z onto direction d (y-rotation 0)"""
    d = Vector(d).normalized(); a = math.acos(clamp(-d.z, -1, 1)); c = math.atan2(-d.x, d.y) if math.sin(a) > 1e-5 else 0.0
    return (math.degrees(a), 0.0, math.degrees(c))


# =====================================================================================================================
# EP4 "IT KNOWS HER NAME" - everything below is new for episode 4 (helpers above come from ep3/film.py; sneaker = EP3 shoe v3b 0be8294)
# =====================================================================================================================
HIT = 11.6                        # MUSIC HIT = the upside-down grin reveal, frame F(11.6) = 697
TITLE_T = 26.7                    # title IT KNOWS HER NAME. (post.sh, 26.7-28.3 s)
BLACK_T = 29.75                   # post.sh cuts to black on the opening door (29.75-30.0), loop -> frame 1
PATH_X = 0.5
DOOR_Y = 12.0                     # outer face of Steve's door (south wall of the house, x 0..1)
NOVA_DOOR_Y = 11.25
START_Y = -42.5
HANG_XY = (PATH_X - 0.1, -26.9)   # the creature hangs from a branch over the trail, behind the spot where she stops
BRANCH_Z = 4.5                    # branch log centre (0.55 m thick)
STOP_Y = -24.6

# ------------------------------------------------------------ Nova's modelled red high-tops (EP3 shoe v3b, 0be8294)
SH_CANVAS = mat_px('shoe_canvas', rough=0.78, bump=0.35, scale=4.0, wet=0.15)
SH_TONGUE = mat_px('shoe_canvas_tongue', rough=0.78, bump=0.3, scale=4.0, wet=0.15)
SH_RUBBER = mat_px('shoe_rubber', rough=0.5, bump=0.25, scale=4.0, wet=0.15, spec=0.5)
SH_SOLE = mat_px('shoe_outsole', rough=0.55, bump=0.5, scale=4.0, wet=0.2)
SH_LACE = mat_px('shoe_lace', rough=0.8, bump=0.3, scale=8.0)
SH_LINING = mat_px('shoe_lining', rough=0.85, bump=0.2, scale=4.0)
U = 1 / 64.0
def blood_gloss(name, hexcol, rough=0.1, coat=1.0):
    m = flat(name, srgb(hexcol), rough, spec=0.6); b = _principled(m)
    for k, v in (('Coat Weight', coat), ('Coat Roughness', 0.03), ('Coat IOR', 1.5)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    return m
BLOOD_S = blood_gloss('blood_shoe', '#4c030a', 0.12)
BLOOD_S_DK = blood_gloss('blood_shoe_dk', '#360206', 0.14)
BLOOD_S_HI = blood_gloss('blood_shoe_hi', '#760812', 0.05)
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


# ------------------------------------------------------------ extra materials
BARK = mat_px('bark_dark', rough=0.7, bump=0.55, wet=WET * 0.6)
WIN = mat_px('glass_warm', rough=0.2, bump=0.05, emit=3.0)
DOOR_M = mat_px('door', rough=0.7, bump=0.35, wet=WET * 0.3)
ROOF = DPLANK

# ------------------------------------------------------------ Nova: position, heading (real clock)
NOVA_Y = Tr([(0, START_Y), (1.0, START_Y, 'i'), (1.5, START_Y + 1.3, 'l'), (4.0, STOP_Y - 0.9, 'o'), (4.8, STOP_Y), (14.55, STOP_Y, 'o'),
             (15.15, STOP_Y + 0.45), (15.45, STOP_Y + 0.45, 'i'), (16.1, STOP_Y + 1.9, 'l'), (24.45, NOVA_DOOR_Y - 0.25, 'o'),
             (24.9, NOVA_DOOR_Y), (30, NOVA_DOOR_Y)])
def nova_xy(t):
    y = NOVA_Y(t); x = PATH_X + (0.08 * math.sin(y * 0.55) if START_Y + 1 < y < NOVA_DOOR_Y - 1.5 else 0.0)
    return x, y
def nova_speed(t): return (NOVA_Y(t + 1 / 120) - NOVA_Y(t - 1 / 120)) * 60
def nova_dist(t): return NOVA_Y(t) - START_Y + (0.0 if t < 14.5 else 2 * (min(t, 15.45) - 14.5))
STRIDE = 2.1                     # sprint stride cycle (m)
def run_amt(t): return clamp(abs(nova_speed(t)) / 3.0)
def nova_rotz(t):
    """0 = facing +Y (toward the house). She turns to look back at 4.5-5.3, turns to run at 15.15-15.5, spins at the
    door to face the forest (25.95-26.35) and back to the door (28.25-28.55). Value at 30 = value at 0 (loop)."""
    wob = 3 * math.sin(t * 5.3) * run_amt(t)
    return Tr([(0, 0.0), (4.5, 0.0), (5.3, 178.0), (15.15, 178.0, 'i'), (15.5, 360.0), (25.95, 360.0), (26.35, 540.0 - 12.0),
               (28.25, 540.0 - 12.0), (28.55, 720.0), (30, 720.0)])(t) + wob
def nrel(t, v):
    """point in Nova's own frame (x = her right, y = forward, z up) -> world"""
    x, y = nova_xy(t); r = math.radians(nova_rotz(t)); c, sn = math.cos(r), math.sin(r)
    return Vector((x + v[0] * c - v[1] * sn, y + v[0] * sn + v[1] * c, v[2]))
def nface(t): return nrel(t, (0.0, 0.2, 1.72))

# ------------------------------------------------------------ the GRINNER: hanging upside down, then the chase
HANG = {'spine1': (-6, 0, 0), 'spine2': (-8, 0, 0), 'neck': (-14, 0, 0), 'head': (-30, 0, 0), 'jaw': (40, 0, 0),
        'thL': (0, 0, -6), 'knL': (95, 0, 0), 'anL': (-20, 0, 0), 'thR': (0, 0, 6), 'knR': (100, 0, 0), 'anR': (-20, 0, 0),
        'shL': (212, 0, 14), 'elL': (-18, 0, 0), 'wrL': (-10, 0, 0), 'shR': (208, 0, -12), 'elR': (-22, 0, 0), 'wrR': (-12, 0, 0)}
HANG_ROT = (180, 0, 0)          # upside down, face toward +Y (toward Nova, who stops south of it)
CHASE_ROT = (360, 0, 180)       # after the forward flip: on all fours facing +Y (360 keeps the rotation curve continuous)
_W0 = GG.fk(HANG, (0, 0, 0), HANG_ROT)
_KN = GG.point(_W0, 'kneeL')
HANG_ROOT = (HANG_XY[0] - _KN[0], HANG_XY[1] - _KN[1], BRANCH_Z + 0.33 - _KN[2])      # knees hooked over the branch top
CRAWL = GG.POSES['crawl']
DROP0, DROP1 = 15.85, 16.4        # falls off the branch, flips, lands on all fours
G_LAND_Y = HANG_XY[1] + 0.2
G_SPEED = 4.2
G_GONE = 24.85                    # slips off into the trees (never seen at the door)
def g_chase_y(t):
    d = max(0.0, t - DROP1 - 0.15); return G_LAND_Y + 5.4 * min(d, 1.6) + 4.0 * max(0.0, d - 1.6)      # lunge, then keeps ~4 m behind her
def hang_pose(t):
    sway = math.sin(t * 2 * math.pi * 0.33)
    tw = 2.0 * noise1(t * 1.7, 501) + 5.0 * math.exp(-((t - 12.55) / 0.05) ** 2) - 4.0 * math.exp(-((t - 13.6) / 0.06) ** 2)
    tilt = -18.0 * smooth((t - 12.0) / 0.9) + 10.0 * smooth((t - 13.9) / 0.5)          # slow inverted head tilt
    reach = smooth((t - 13.3) / 1.2)                                                    # fingers reach down toward her
    return GG.pose_add(HANG, {'head': (tw, 0, tilt), 'neck': (1.5 * sway, 0, 0), 'spine2': (2.0 * sway, 0, 0),
                              'shL': (-14 * reach + 3 * sway, 0, 0), 'shR': (-10 * reach - 3 * sway, 0, 0),
                              'elL': (-8 * reach, 0, 0), 'wrL': (6 * math.sin(t * 9.0), 0, 0), 'wrR': (6 * math.sin(t * 8.1 + 1), 0, 0),
                              'jaw': (4 * smooth((t - 12.3) / 0.8), 0, 0)})
def crawl_pose(t):
    d = max(0.0, g_chase_y(t) - G_LAND_Y); ph = 2 * math.pi * d / 1.5
    s, c = math.sin(ph), math.cos(ph)
    return GG.pose_add(CRAWL, {'shL': (24 * s, 0, 0), 'shR': (-24 * s, 0, 0), 'elL': (14 * max(0, c), 0, 0), 'elR': (14 * max(0, -c), 0, 0),
                               'thL': (-20 * s, 0, 0), 'thR': (20 * s, 0, 0), 'knL': (10 * max(0, -c), 0, 0), 'knR': (10 * max(0, c), 0, 0),
                               'spine2': (0, 0, 7 * s), 'spine1': (3 * c, 0, 0),
                               'head': (3 * noise1(t * 2.0, 511), 0, 6 * noise1(t * 1.3, 512) + 4 * s)})
def g_visible(t): return HIT <= t < G_GONE       # hidden (never parked far away: no motion-blur streak on the HIT frame)
def g_state(t):
    if t < DROP0: return (HANG_ROOT, HANG_ROT, hang_pose(max(t, HIT)))
    if t < DROP1:
        u = clamp((t - DROP0) / (DROP1 - DROP0)); ue = u * u
        pose = GG.pose_lerp(hang_pose(DROP0), CRAWL, smooth(u))
        rot = (180.0 + 180.0 * smooth(u), 0.0, 180.0 * smooth(u))
        land = g_ground(CRAWL, (HANG_XY[0] + 0.05, G_LAND_Y), CHASE_ROT)
        x = mix(HANG_ROOT[0], land[0], u); y = mix(HANG_ROOT[1], land[1], u)
        z = mix(HANG_ROOT[2], land[2], ue) + 0.35 * math.sin(math.pi * u) * (1 - u)
        return ((x, y, z), rot, pose)
    pose = crawl_pose(t)
    sq = math.exp(-(t - DROP1) * 14.0)                                              # landing squash, fades into the gait
    pose = GG.pose_add(pose, {'hips': (-8 * sq, 0, 0), 'shL': (10 * sq, 0, 0), 'shR': (10 * sq, 0, 0)})
    x = HANG_XY[0] + 0.05 + 0.12 * math.sin((g_chase_y(t) - G_LAND_Y) * 0.5)
    loc = g_ground(pose, (x, g_chase_y(t)), CHASE_ROT)
    return ((loc[0], loc[1], loc[2] - 0.08 * sq), CHASE_ROT, pose)
def g_pt(t, name, t_clamp=None):
    st = g_state(t if t_clamp is None else t_clamp)
    W = GG.fk(st[2], st[0], st[1]); return Vector(GG.point(W, name))
def g_head_hang(t): return g_pt(t, 'head_c', min(max(t, HIT), DROP0 - 0.01))
def g_head_chase(t): return g_pt(t, 'head_c', max(t, DROP1 + 0.2))
G_HEAD0 = Vector(GG.point(GG.fk(HANG, HANG_ROOT, HANG_ROT), 'head_c'))

def mouth_drops():
    """blocky blood drops fall from the inverted grin and splat on the trail by her feet (cubes only)"""
    mouth = Vector(GG.point(GG.fk(HANG, HANG_ROOT, HANG_ROT), 'mouth'))
    for k, (t0, dx, dy) in enumerate(((12.35, 0.02, -0.05), (13.05, -0.04, -0.02), (13.8, 0.05, -0.08))):
        m = MB(); m.box(0, 0, 0, 0.022, 0.022, 0.034, BLOOD_W); d = m.build('gdrop%d' % k)
        fall = math.sqrt(2 * mouth.z / 9.81)
        def pos(t, t0=t0, dx=dx, dy=dy, fall=fall):
            u = clamp(t - t0, 0.0, fall); return (mouth.x + dx, mouth.y + dy, max(0.01, mouth.z - 0.5 * 9.81 * u * u))
        bake_vec(d, 'location', pos); hide_when(d, lambda t, t0=t0, fall=fall: t0 <= t < t0 + fall)
        sm = MB(); rr = random.Random(90 + k); c = (mouth.x + dx, mouth.y + dy)
        sm.box(c[0], c[1], 0.004, 0.05, 0.045, 0.006, BLOOD_W)
        for j in range(4): sm.box(c[0] + rr.uniform(-0.06, 0.06), c[1] + rr.uniform(-0.06, 0.06), 0.004, 0.016, 0.016, 0.006, BLOOD)
        ob = sm.build('gsplat%d' % k); hide_when(ob, lambda t, t1=t0 + fall: t1 <= t < 24.0)

# ------------------------------------------------------------ SET
def near_path(x, y, m=1.6): return START_Y - 4 < y < DOOR_Y and abs(x - PATH_X) < m
def in_house(x, y, m=0.0): return -3.0 - m < x < 4.0 + m and DOOR_Y - m < y < 18.0 + m
def in_clearing(x, y): return -7.5 < x < 8.5 and 5.0 < y < 20.0
def in_ruin(x, y, m=0.0): return -6.0 - m < x < 7.0 + m and -57.0 - m < y < -45.5 + m
HANG_TREE = (3, -28)              # trunk block (x, y) of the hanging tree (south-east of the branch)

CAM_PTS = []
def cam_points():
    for s in SHOTS:
        for k in range(9):
            t = s['t0'] + (s['t1'] - s['t0']) * k / 8.0; CTX['tau'] = t; CAM_PTS.append(tuple(s['cam'](k / 8.0, t)))
def blocks_cam(x0, x1, y0, y1, z1, m=0.45):
    return any(x0 - m < p[0] < x1 + m and y0 - m < p[1] < y1 + m and p[2] < z1 + m for p in CAM_PTS)
def build_forest():
    rr = random.Random(131); mb = MB()
    mb.box(0, -20, -0.5, 120, 120, 1, GRASS_S, top=GRASS_T)
    for i in range(520):
        x, y = rr.randint(-26, 26), rr.randint(-62, 26)
        if near_path(x + 0.5, y + 0.5, 2.6) or in_clearing(x + 0.5, y + 0.5) or in_ruin(x + 0.5, y + 0.5, 1.5): continue
        h = 1 if rr.random() < 0.75 else 2
        if blocks_cam(x, x + 1, y, y + 1, h): continue
        for z in range(h): mb.box(x + 0.5, y + 0.5, z + 0.5, 1, 1, 1, GRASS_S if z == h - 1 else DIRT, top=GRASS_T if z == h - 1 else DIRT)
    for y in range(int(START_Y) - 4, int(DOOR_Y)):                  # the trodden trail, ragged edges, flush with the grass
        for x in (-1, 0, 1):
            if x != 0 and rr.random() < 0.45: continue
            mb.box(x + 0.5 + (0 if y % 3 else rr.choice((-1, 0, 0))), y + 0.5, -0.5 + 0.004, 1, 1, 1.0, PATH if rr.random() < 0.7 else DIRT)
    # framing trees close to the trail (foreground for the side-tracking + chase shots), then the dense forest
    spots = []
    for y in range(-41, 4, 3):
        if abs(y - HANG_TREE[1]) < 3: continue
        spots.append((-3 if (y // 3) % 2 else -4, y)); spots.append((3 if (y // 3) % 2 == 0 else 4, y + 1))
    for i in range(110):
        x, y = rr.randint(-24, 24), rr.randint(-60, 24)
        if near_path(x + 0.5, y + 0.5, 3.4) or in_clearing(x + 0.5, y + 0.5) or in_ruin(x + 0.5, y + 0.5, 1.0): continue
        if abs(x - HANG_TREE[0]) < 3 and abs(y - HANG_TREE[1]) < 3: continue
        spots.append((x, y))
    for (x, y) in ((-6, 21), (-2, 21), (3, 22), (7, 20), (-8, 16), (9, 15), (-9, 9), (10, 8)):   # behind / beside the house
        spots.append((x, y))
    skipped = 0
    for k, (x, y) in enumerate(spots):
        h = rr.randint(6, 9)
        if blocks_cam(x, x + 1, y, y + 1, h - 2, 0.5): skipped += 1; continue
        oak(mb, x, y, h, rr, spruce=(k % 5 == 3))
    print('TREES', len(spots) - skipped, 'skipped for cameras', skipped, flush=True)
    # mossy boulders + a fallen log by the trail
    for (x, y) in ((-1.4, -38.0), (2.6, -33.5), (-1.7, -19.0), (2.3, -12.6), (-1.6, -5.2), (2.5, 2.0)):
        mb.box(x, y, 0.35, 0.9, 0.8, 0.7, MCOBBLE); mb.box(x + 0.3, y + 0.2, 0.75, 0.5, 0.5, 0.4, COBBLE)
    for k in range(4): mb.box(2.1, -17.0 + k, 0.35, 0.7, 1.0, 0.7, LOG)
    mb.build('forest')
    # THE HANGING TREE: dark wet trunk, a long branch over the trail (the creature hooks its knees over it), crown above
    ht = MB(); tx, ty = HANG_TREE
    for z in range(9): ht.box(tx + 0.5, ty + 0.5, z + 0.5, 1, 1, 1, BARK, top=LOGTOP, bottom=LOGTOP)
    ht.box((tx + HANG_XY[0] - 1.2) / 2 + 0.25, HANG_XY[1], BRANCH_Z, tx + 0.5 - (HANG_XY[0] - 1.2), 0.55, 0.55, BARK)
    ht.box(HANG_XY[0] - 0.9, HANG_XY[1] + 0.35, BRANCH_Z + 0.55, 0.4, 0.9, 0.4, BARK)        # knotty side shoot
    for dz, r in ((6, 3), (7, 3), (8, 2), (9, 2), (10, 1)):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) == r and abs(dy) == r and rr.random() < 0.7: continue
                if dx == 0 and dy == 0 and dz < 9: continue
                ht.box(tx + dx + 0.5, ty + dy + 0.5, dz + 0.5, 1, 1, 1, LEAF)
    for x in range(int(HANG_XY[0]) - 2, tx):                     # leaves over the branch (dark canopy behind the face)
        for y in (-29, -28, -27, -26):
            if rr.random() < 0.55: ht.box(x + 0.5, y + 0.5, 6.5 + rr.choice((0, 1)), 1, 1, 1, LEAF)
    ht.build('hang_tree')
    # puddles (dark glossy, catch the flashlight): one big one where the feet ECU splashes through
    pm = flat('puddle', (0.01, 0.012, 0.018), 0.04, spec=0.8); pd = MB()
    for (x, y, sx, sy) in ((0.6, -37.0, 0.8, 0.5), (0.2, -30.5, 0.6, 0.9), (0.55, -11.6, 1.2, 2.6), (0.3, -2.0, 0.9, 0.6), (0.8, 5.5, 1.0, 0.7)):
        pd.box(x, y, 0.002, sx, sy, 0.004, pm)
    pd.build('puddles')

def build_ruin():
    """the grinner's lair from Ep3, seen from the north as she flees: broken stone walls, the gap she ran out of"""
    rr = random.Random(141); mb = MB()
    x0, x1, y0, y1 = -5.5, 5.5, -56.0, -46.0
    def column(x, y, hmax):
        h = max(1, hmax - (rr.random() < 0.35) - (rr.random() < 0.15))
        for z in range(h): wall_block(mb, x, y, z + 0.5, rr)
    for yc in range(int(y0), int(y1) + 1): column(x0, yc + 0.0, 5); column(x1, yc + 0.0, 5)
    for xc in range(int(x0), int(x1) + 1):
        column(xc + 0.0, y0, 6)
        if not (-0.5 < xc < 1.5): column(xc + 0.0, y1, 4)
    for x in (-1.0, 2.0):
        for z in range(5): mb.box(x, y1, z + 0.5, 1, 1, 1, STONEB)
    mb.box(0.0, y1, 4.5, 1, 1, 1, MSTONEB)
    for y in (-53.5, -51.0, -48.5): mb.box(0, y, 4.85, 11, 0.5, 0.5, LOG)
    mb.build('ruin')
    ch = MB()
    for k, (x, y, z) in enumerate(((-2.0, -48.5, 2.0), (1.2, -51.0, 1.6), (3.0, -48.5, 2.4), (-3.4, -51.0, 2.2))):
        cage('rcage%d' % k, (x, y, z), 0.75, door=60 + 20 * k, rotz=10 * k); chain(ch, x, y, z + 0.75, 4.6)
    ch.build('ruin_chains')

def build_house():
    """Steve's cabin in the clearing: oak plank walls with log corners, two lit windows, stepped dark-plank roof, oak door
    (hinged at x = 0, opens inward). Interior is left unlit: the opening door reveals darkness."""
    rr = random.Random(151); mb = MB()
    xs = [x + 0.5 for x in range(-3, 4)]                 # block centres -2.5 .. 3.5
    ys = [DOOR_Y + 0.5 + k for k in range(6)]            # 12.5 .. 17.5
    for z in range(3):
        for x in xs:
            for y in (ys[0], ys[-1]):
                if y == ys[0] and x == PATH_X and z < 2: continue                       # door opening
                corner = x in (xs[0], xs[-1])
                if y == ys[0] and z == 1 and x in (-1.5, 2.5): mb.box(x, y, z + 0.5, 1, 1, 1, WIN); continue
                mb.box(x, y, z + 0.5, 1, 1, 1, LOG if corner else PLANK, top=LOGTOP if corner else None)
        for y in ys[1:-1]:
            for x in (xs[0], xs[-1]):
                if z == 1 and y == ys[2]: mb.box(x, y, z + 0.5, 1, 1, 1, WIN); continue
                mb.box(x, y, z + 0.5, 1, 1, 1, PLANK)
    for x in xs:                                          # floor (dark planks) + a cobble doorstep outside
        for y in ys: mb.box(x, y, -0.5 + 0.006, 1, 1, 1, DPLANK)
    mb.box(PATH_X, DOOR_Y - 0.5, -0.5 + 0.012, 1, 1, 1, COBBLE)
    for k, z in enumerate((3.5, 4.5, 5.5)):              # stepped roof, 1-block overhang at the eaves, steps in from the sides
        xa, xb = xs[0] - 1 + k, xs[-1] + 1 - k
        x = xa
        while x <= xb + 1e-6:
            for y in [ys[0] - 1] + ys + [ys[-1] + 1]: mb.box(x, y, z, 1, 1, 1, ROOF)
            x += 1.0
    mb.box(2.5, 16.5, 6.5, 1, 1, 1, COBBLE); mb.box(2.5, 16.5, 7.5, 1, 1, 1, COBBLE)      # chimney
    mb.build('house')
    # door: hinge at the west jamb (x = 0), leaf 0.94 wide x 1.96 high x 3 px thick, pixel door texture; slits of light
    hinge = empty('door_hinge', (PATH_X - 0.5 + 0.02, DOOR_Y + 0.1, 0.0))
    d = MB(); d.box(0.47, 0.0, 0.99, 0.94, 3 * P, 1.96, DOOR_M)
    d.box(0.82, -0.11, 0.98, 0.05, 0.03, 0.05, IRON)     # handle (outside)
    d.box(0.82, 0.11, 0.98, 0.05, 0.03, 0.05, IRON)      # handle (inside)
    d.build('door_leaf', hinge)
    def door_ang(t):
        if t < 28.6: return 0.0
        u = clamp((t - 28.6) / 1.05)
        stut = 0.035 * math.sin(u * math.pi * 7) * (1 - u)                              # creaky stick-slip
        return math.radians(78.0 * (smooth(u) + stut))
    bake(hinge, 'rotation_euler', 2, lambda t: door_ang(t) if t < BLACK_T + 0.05 else door_ang(BLACK_T))
    # knock shudder: the closed door jolts on each bang
    def jolt(t):
        s = 0.0
        for tb in BANGS: s += 0.012 * math.exp(-max(0.0, t - tb) * 30) * (1 if t >= tb else 0)
        return DOOR_Y + 0.1 + s
    bake(hinge, 'location', 1, jolt)

# ------------------------------------------------------------ rain (exclusion columns around close-up lenses + the house)
RAIN_EXCLUDE = []
def rain():
    mat = bpy.data.materials.new('rain'); mat.use_nodes = True; rb = _principled(mat)
    rb.inputs['Base Color'].default_value = (0.6, 0.75, 1.0, 1); rb.inputs['Emission Color'].default_value = (0.55, 0.7, 1.0, 1)
    rb.inputs['Emission Strength'].default_value = 0.25; rb.inputs['Alpha'].default_value = 0.22; rb.inputs['Roughness'].default_value = 0.1
    rr = random.Random(112); rn = MB(); kept = 0
    for i in range(14000):
        x, y = rr.uniform(-12, 12), rr.uniform(-50, 17)
        if in_house(x, y, 0.3): continue
        if any((x - ex) ** 2 + (y - ey) ** 2 < er * er for ex, ey, er in RAIN_EXCLUDE): continue
        rn.box(x, y, rr.uniform(0, 18), 0.006, 0.006, rr.uniform(0.18, 0.34), mat); kept += 1
    ob = rn.build('rain')
    bake(ob, 'location', 2, lambda t: -((t * 10.0) % 9.0))
    sm = flat('splash', (0.7, 0.8, 1.0), 0.1, emit=0.7)
    for g in range(3):
        spl = MB()
        for i in range(900):
            x, y = rr.uniform(-8, 8), rr.uniform(-46, 12)
            if in_house(x, y): continue
            spl.box(x, y, 0.006, P * 0.8, P * 0.8, 0.006, sm)
        s = spl.build('splashes%d' % g); hide_when(s, (lambda g_: lambda t: (int(t * FPS) // 3) % 3 == g_)(g))
    print('RAIN streaks', kept, flush=True)

def puddle_splash():
    """S14: her sneakers slap through the big puddle (y -12.9..-10.3) - blocky water cubes fly up and fall, one burst per step"""
    rr = random.Random(161); sm = flat('splash_w', (0.62, 0.72, 0.9), 0.05, emit=0.1)
    t = 17.9; k = 0
    while t < 19.7:
        if -12.9 < NY(t) < -10.3:
            side = 1 if k % 2 else -1; x0, y0 = nova_xy(t)
            for j in range(9):
                m = MB(); m.box(0, 0, 0, 0.018, 0.018, 0.018, sm); ob = m.build('spl_%d_%d' % (k, j))
                vx, vy, vz = rr.uniform(-0.9, 0.9), rr.uniform(-0.4, 1.4), rr.uniform(1.0, 2.2)
                def pos(tt_, t0=t, x0=x0, y0=y0, side=side, vx=vx, vy=vy, vz=vz):
                    u = clamp(tt_ - t0, 0.0, 0.45)
                    return (x0 + side * 0.12 + vx * u, y0 + 0.1 + vy * u, max(0.005, 0.01 + vz * u - 4.9 * u * u))
                bake_vec(ob, 'location', pos); hide_when(ob, lambda tt_, t0=t: t0 <= tt_ < t0 + 0.45)
        t += STRIDE / 2 / 4.04; k += 1

# ------------------------------------------------------------ Nova
TORCH_LOW = (0.3, 0.55, 0.0)      # torch pointing at the ground by her right foot (hook + loop end, lens off camera)
BANGS = (25.1, 25.5, 25.9)
def beam_target(t):
    x, y = nova_xy(t)
    bob = 0.25 * math.sin(2 * math.pi * nova_dist(t) / STRIDE * 2)
    if t < 1.0 or t >= 28.45: return nrel(t, TORCH_LOW)
    if t < 4.3: return Vector((x + 0.2, y + 4.0, 0.3 + bob)).lerp(nrel(t, TORCH_LOW), 1 - smooth((t - 1.0) / 0.4))
    if t < 5.4: return Vector((x + 0.2, y + 4.0, 0.3)).lerp(Vector((x + 2.5, y - 4.0, 1.4)), smooth((t - 4.3) / 1.0))
    if t < 6.8: return Vector((x + 2.5, y - 4.0, 1.4)).lerp(Vector((x - 3.2, y - 4.5, 1.6)), smooth((t - 5.4) / 1.4))
    if t < 8.6: return Vector((x - 3.2, y - 4.5, 1.6)).lerp(Vector((x - 0.8, y - 3.5, 0.9)), smooth((t - 6.8) / 1.2))
    if t < 9.8: return Vector((x - 0.8, y - 3.5, 0.9)).lerp(Vector((HANG_TREE[0] + 0.3, HANG_TREE[1] + 0.2, 1.6)), smooth((t - 8.6) / 1.2))
    if t < HIT: return Vector((HANG_TREE[0] + 0.3, HANG_TREE[1] + 0.2, 1.6)).lerp(Vector((HANG_XY[0] + 0.3, HANG_XY[1], BRANCH_Z + 0.2)), smooth((t - 9.8) / 1.7))
    if t < 15.15:
        tr = 0.06 * noise1(t * 4.0, 601) + (0.12 * math.exp(-(t - HIT) * 6) * math.sin(t * 60))
        return G_HEAD0 + Vector((tr, 0, tr - 0.1))
    if t < 24.45: return Vector((x + 0.15, y + 4.5, 0.25 + bob))
    if t < 25.95: return Vector((PATH_X + 0.35, DOOR_Y, 1.0))
    return nrel(t, (0.6, 5.0, 0.6))                      # facing the forest: beam into the trees
def mouth_open(t): return (14.55 <= t < 15.5) or (20.8 <= t < 22.0)

def build_nova():
    nova = humanoid('nova', PT.nova_atlas(), slim=True, extras=nova_extras)
    aw = 3 * P
    for sd in (1, -1):
        smb = MB(); sneaker(smb, sd)
        if sd == 1: shoe_blood(smb)
        smb.build('sneaker%d' % sd, nova['leg%d' % sd])
    om = MB(); om.box(0, 0.252, 0.5 - 6.5 * P, 2 * P, 0.006, 1.6 * P, flat('mouth_open', (0.06, 0.012, 0.01), 0.6))
    om.box(0, 0.254, 0.5 - 6.0 * P, 1.2 * P, 0.006, 0.35 * P, flat('teeth_n', (0.8, 0.78, 0.72), 0.5))
    mo = om.build('nova_mouth_open', nova['head']); hide_when(mo, mouth_open)
    def loc(t):
        x, y = nova_xy(t); w = run_amt(t)
        breathe = 0.006 * math.sin(t * 2 * math.pi * 0.9) * (1 - w)
        return (x, y, 0.05 * w * abs(math.sin(math.pi * nova_dist(t) / (STRIDE / 2))) + breathe)
    def leg(s):
        def f(t):
            w = run_amt(t); ph = 2 * math.pi * nova_dist(t) / STRIDE
            return s * 42 * w * math.sin(ph)
        return f
    def shoulder_world(t, side=1):
        lx = side * (0.25 + aw / 2)
        return nrel(t, (lx, 0.0, loc(t)[2] + 1.4))
    def arm1(t):   # right arm holds the flashlight and aims it (+ run pump)
        d = beam_target(t) - shoulder_world(t, 1)
        r = -math.radians(nova_rotz(t)); d = Vector((d.x * math.cos(r) - d.y * math.sin(r), d.x * math.sin(r) + d.y * math.cos(r), d.z))
        e = euler_pointing(d)
        w = run_amt(t); ph = 2 * math.pi * nova_dist(t) / STRIDE
        tr_ = 1.2 * noise1(t * 2.0, 88) + (3.0 * noise1(t * 7.0, 89) if 7.0 < t < 15.2 else 0)
        return (e[0] + tr_ - 10 * w * math.sin(ph), e[1], e[2] + tr_)
    def armL(t):
        w = run_amt(t); ph = 2 * math.pi * nova_dist(t) / STRIDE
        base = (55 * w * math.sin(ph) + 6 * (1 - w), 0, -6)
        bang = 0.0
        if 24.75 < t < 26.1:
            bang = 1.0 - smooth((t - 25.95) / 0.15) if t > 25.95 else smooth((t - 24.75) / 0.2)
        lift = 0.0
        for tb in BANGS: lift += 16 * math.exp(-((t - (tb - 0.14)) / 0.07) ** 2)
        cover = smooth((t - 14.55) / 0.2) * (1 - smooth((t - 15.3) / 0.2))                # hand to mouth on the scream
        x_ = base[0] * (1 - bang) + (86 + lift) * bang
        x_ = x_ * (1 - cover) + 125 * cover
        return (x_, 0, base[2] * (1 - cover) + 30 * cover)
    def body(t):
        w = run_amt(t)
        return (12 * w - (6 if 14.6 < t < 15.2 else 0) + 2.0 * math.sin(t * 2 * math.pi * 0.9) * (1 - w), 0, 0)
    head = Tr([(0, (-4, 0, -10)), (0.45, (-4, 0, -10), 'o'), (0.6, (2, 0, 14)), (1.0, (0, 0, 8)), (1.4, (-6, 0, 0)), (4.0, (-8, 0, 0)),
               (4.6, (-4, 0, -20)), (5.4, (0, 0, 0)), (6.8, (-2, 0, 6)), (7.05, (-2, 0, 6), 'o'), (7.25, (6, 0, -10)), (7.9, (14, 0, -4)),
               (8.6, (14, 0, 0)), (9.8, (32, 0, 0)), (HIT, (36, 0, 2), 'o'), (HIT + 0.15, (40, 0, 4)), (14.5, (30, 0, 0)), (14.7, (20, 0, 8)),
               (15.15, (10, 0, 0)), (15.5, (-6, 0, 0)), (20.8, (-6, 0, 0)), (21.1, (0, 0, 62)), (21.7, (0, 0, 58)), (22.0, (-6, 0, 0)),
               (24.5, (-4, 0, 0)), (25.9, (0, 0, 0)), (26.3, (0, 0, 20)), (27.2, (2, 0, -16)), (28.1, (0, 0, 8)), (28.35, (0, 0, 8)),
               (28.6, (-4, 0, -10)), (30, (-4, 0, -10))])
    headn = lambda t: tuple(a + b for a, b in zip(head(t), (1.5 * noise1(t * 0.8, 91) + 4 * run_amt(t) * math.sin(t * 13), 0, 2.0 * noise1(t * 0.6, 92))))
    animate_humanoid(nova, dict(loc=loc, rotz=nova_rotz, body=body, head=headn, arm1=arm1, **{'arm-1': armL}, leg1=leg(1), **{'leg-1': leg(-1)}))
    # FLASHLIGHT: warm spot on the hand along the arm's -Z, lens glow, soft fake beam cone in a few wide shots only
    beam = light('torch', 'SPOT', (0, 0, -0.82), 0, (1.0, 0.86, 0.64), 0.02)
    beam.parent = nova['arm1']; beam.data.spot_size = math.radians(34); beam.data.spot_blend = 0.35
    bake(beam.data, 'energy', 0, lambda t: 190.0 * (1 + 0.04 * noise1(t * 9, 93)) * (0.0 if 11.25 < t < HIT else 1.0) * (1.0 if not (HIT <= t < HIT + 0.05) else 0.2))
    lens = MB(); lens.box(0, 0, -0.805, 0.06, 0.06, 0.01, flat('torch_lens', (1.0, 0.92, 0.75), 0.2, emit=0.8)); lens.build('torch_lens', nova['arm1'])
    cm = bpy.data.materials.new('beam_cone'); cm.use_nodes = True; nt = cm.node_tree; N_ = nt.nodes; L_ = nt.links
    for n_ in list(N_): N_.remove(n_)
    out = N_.new('ShaderNodeOutputMaterial')
    tc = N_.new('ShaderNodeTexCoord'); sep = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sep.inputs['Vector'])
    mr = N_.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 2.25; mr.inputs['From Max'].default_value = -2.25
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
    hide_when(cone, lambda t: shot_at(t)['n'] in CONE_SHOTS and not (11.25 < t < HIT))
    return nova

# ------------------------------------------------------------ lights / world
SUN_DIR = Vector((0.35, 0.55, -0.75)).normalized()
def LIGHTNING(t): return (HIT <= t < HIT + 0.05) or (HIT + 0.12 <= t < HIT + 0.2) or (4.9 <= t < 4.95)
def lights_world():
    w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.03, 0.045, 0.095, 1)
    bake(w.node_tree, 'nodes["Background"].inputs[1].default_value', 0, lambda t: 6.0 if LIGHTNING(t) else 1.0, 'CONSTANT')
    moon = light('moon', 'SUN', (0, 0, 30), 1.1, (0.55, 0.68, 1.0)); moon.data.angle = math.radians(1.0)
    moon.rotation_euler = SUN_DIR.to_track_quat('-Z', 'Y').to_euler()
    bake(moon.data, 'energy', 0, lambda t: 14.0 if LIGHTNING(t) else 1.1, 'CONSTANT')
    trail = light('trail_moon', 'AREA', (PATH_X, -16.0, 9.0), 0, (0.55, 0.68, 1.0), 4.0); trail.data.shape = 'RECTANGLE'; trail.data.size_y = 62.0
    aim(trail, (PATH_X, -16.0, 0.0)); trail.data.energy = 7000.0
    sky = light('sky_fill', 'AREA', (0.0, -16.0, 15.0), 18000.0, (0.55, 0.66, 1.0), 70.0); aim(sky, (0.0, -16.0, 0.0))
    # the hanging creature: cool top-back rim (reads the inverted skull against the canopy) + warm under-key from her torch side
    grim = light('hang_rim', 'POINT', (HANG_XY[0] + 0.9, HANG_XY[1] - 1.3, G_HEAD0.z + 1.0), 0, (0.5, 0.72, 1.0), 0.15)
    bake(grim.data, 'energy', 0, lambda t: 60.0 if HIT <= t < DROP1 else 0.0, 'CONSTANT')
    gkey = light('hang_key', 'POINT', (HANG_XY[0] + 0.25, STOP_Y - 0.9, 1.9), 0, (1.0, 0.8, 0.58), 0.25)
    bake(gkey.data, 'energy', 0, lambda t: 22.0 if HIT <= t < DROP0 else 0.0, 'CONSTANT')
    # house: warm window spill onto the doorstep + her (lamp light behind lit windows; the doorway itself stays dark)
    for k, x in enumerate((-1.5, 2.5)):
        wl = light('win_spill%d' % k, 'AREA', (x, DOOR_Y - 0.15, 1.5), 90.0, (1.0, 0.72, 0.42), 0.8); aim(wl, (x + (1.0 if x < 0 else -1.0), DOOR_Y - 3.0, 0.4))
    porch = light('porch_cool', 'AREA', (PATH_X, DOOR_Y - 3.5, 5.0), 900.0, (0.55, 0.68, 1.0), 3.0); aim(porch, (PATH_X, DOOR_Y - 1.0, 1.0))
    nb = light('nova_bounce', 'POINT', (0, 0, 0), 0, (1.0, 0.82, 0.6), 0.25)
    bake_vec(nb, 'location', lambda t: tuple(nrel(t, (0.05, 0.6, 1.55))))
    bake(nb.data, 'energy', 0, lambda t: 5.0, 'CONSTANT')

# ------------------------------------------------------------ cameras
def L2(a, b, e='s'):
    a, b = Vector(a), Vector(b)
    def f(u, t): return a.lerp(b, {'s': smooth(u), 'l': u, 'o': 1 - (1 - u) ** 3, 'i': u ** 3}[e])
    return f
def NX(t): return nova_xy(t)[0]
def NY(t): return nova_xy(t)[1]
LOOP_D0, LOOP_D1 = 2.0, 1.88     # hook camera push (shot 01) = door camera end (shot 21) -> identical loop framing
def loop_cam(t, d): x, y = nova_xy(t); return Vector((x + 0.03, y + 0.2 + d, 1.70))     # heading fixed (+Y): identical at 0 s and 30 s
def loop_tgt(t): x, y = nova_xy(t); return Vector((x, y + 0.2, 1.68))
def nrel_fixed(xy, rotz, v):
    r = math.radians(rotz); c, sn = math.cos(r), math.sin(r)
    return Vector((xy[0] + v[0] * c - v[1] * sn, xy[1] + v[0] * sn + v[1] * c, v[2]))
DOOR_XY = (PATH_X, NOVA_DOOR_Y)
_DT = Tr([(15.15, (PATH_X, STOP_Y + 0.45, 1.3)), (15.55, (PATH_X, STOP_Y + 1.2, 1.2))])
def DROP_TGT(t):
    """follows her, then WHIPS (15.55-15.85) onto the creature and rides its fall + landing"""
    if t < 15.55: return _DT(t)
    c = g_pt(t, 'chest') + Vector((0, 0, 0.15))
    if t < 15.85: return Vector(_DT(15.55)).lerp(g_pt(15.85, 'chest') + Vector((0, 0, 0.15)), 1 - (1 - (t - 15.55) / 0.3) ** 3)
    return c
COOL = (0.6, 0.72, 1.0); WARM = (1.0, 0.82, 0.6)
SHOTS = [
    dict(n='01_hook_face', t0=0.0, t1=1.0, cam=lambda u, t: loop_cam(t, LOOP_D0 + (LOOP_D1 - LOOP_D0) * u), tgt=lambda u, t: loop_tgt(t),
         lens=(60, 60), roll=0, shake=0.0012, still=0.55, fill=(24.0, WARM), fstop=2.8),
    dict(n='02_run_out', t0=1.0, t1=2.6, cam=lambda u, t: Vector((NX(t) + 0.9, NY(t) + 3.4 - 0.4 * u, 0.55)), tgt=lambda u, t: nrel(t, (0, 0, 1.15)),
         lens=(24, 24), roll=-3, shake=0.004, still=2.1, fill=(60.0, COOL), fstop=4.0),
    dict(n='03_side_track', t0=2.6, t1=4.0, cam=lambda u, t: Vector((NX(t) - 2.3, NY(t) + 0.35, 1.2)), tgt=lambda u, t: Vector((NX(t), NY(t) + 0.35, 1.15)),
         lens=(28, 28), roll=2, shake=0.004, still=3.3, fill=(30.0, COOL), fstop=4.0),
    dict(n='04_stop', t0=4.0, t1=5.4, cam=L2((PATH_X + 0.9, STOP_Y + 1.75, 1.6), (PATH_X + 0.85, STOP_Y + 1.6, 1.6)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.08)),
         lens=(40, 42), roll=0, shake=0.0025, still=4.6, fill=(14.0, WARM), fstop=2.8),
    dict(n='05_pov_back', t0=5.4, t1=6.8, cam=lambda u, t: nrel(t, (0.08, 0.45, 1.66)), tgt=lambda u, t: beam_target(t) + Vector((0, 0, 0.2)),
         lens=(24, 24), roll=0, shake=0.003, still=6.1, fill=(0.0, WARM), fstop=4.0),
    dict(n='06_whisper', t0=6.8, t1=8.2, cam=lambda u, t: nrel(t, (-0.95, 0.3 - 0.05 * u, 1.72)), tgt=lambda u, t: nrel(t, (0.0, 0.16, 1.72)),
         lens=(50, 52), roll=0, shake=0.0015, still=7.6, fill=(12.0, COOL), fstop=2.8),
    dict(n='07_look_up', t0=8.2, t1=9.8, cam=lambda u, t: nrel(t, (0.35, 1.15, 0.95)), tgt=lambda u, t: nrel(t, (0.0, 0.1, 1.78)),
         lens=(30, 32), roll=-4, shake=0.0015, still=9.3, fill=(16.0, WARM), fstop=2.8),
    dict(n='08_pov_up', t0=9.8, t1=HIT, cam=lambda u, t: nrel(t, (0.06, 0.45, 1.70)), tgt=lambda u, t: beam_target(t),
         lens=(28, 28), roll=0, shake=0.002, still=10.7, fill=(0.0, WARM), fstop=4.0),
    dict(n='09_REVEAL', t0=HIT, t1=13.2, cam=L2(G_HEAD0 + Vector((0.12, 1.25, -0.5)), G_HEAD0 + Vector((0.08, 1.0, -0.4)), 'o'),
         tgt=lambda u, t: g_head_hang(t) + Vector((0, 0, 0.02)), lens=(45, 47), roll=0, shake=0.0015, still=12.4, fill=(2.0, WARM), fstop=2.8,
         focus=lambda u, t, p: (g_head_hang(t) - p).length),
    dict(n='10_hang_wide', t0=13.2, t1=14.5, cam=L2((PATH_X + 1.7, STOP_Y + 1.5, 0.35), (PATH_X + 1.6, STOP_Y + 1.3, 0.35)),
         tgt=lambda u, t: (nface(t) + G_HEAD0) * 0.5 + Vector((0, -0.3, 0.1)), lens=(18, 18), roll=5, shake=0.002, still=13.9, fill=(0.0, COOL), fstop=5.6),
    dict(n='11_scream', t0=14.5, t1=15.15, cam=lambda u, t: nrel(t, (0.18, 1.35, 1.6)), tgt=lambda u, t: nrel(t, (0.0, 0.1, 1.68)),
         lens=(45, 45), roll=-8, shake=0.004, still=14.85, fill=(14.0, WARM), fstop=2.8),
    dict(n='12_drop', t0=15.15, t1=16.8, cam=L2((PATH_X + 4.2, STOP_Y - 0.5, 1.8), (PATH_X + 4.1, STOP_Y + 0.2, 1.6)), tgt=lambda u, t: Vector(DROP_TGT(t)),
         lens=(24, 24), roll=0, shake=0.004, still=16.15, fill=(0.0, COOL), fstop=5.6),
    dict(n='13_run_front', t0=16.8, t1=18.2, cam=lambda u, t: Vector((NX(t) + 0.35, NY(t) + 2.6, 1.35)), tgt=lambda u, t: Vector((NX(t), NY(t), 1.3)),
         lens=(32, 32), roll=-6, shake=0.006, still=17.6, fill=(40.0, WARM), fstop=2.8),
    dict(n='14_feet', t0=18.2, t1=19.4, cam=lambda u, t: Vector((NX(t) + 0.75, NY(t) + 0.95, 0.22)), tgt=lambda u, t: Vector((NX(t) + 0.05, NY(t) + 0.25, 0.14)),
         lens=(28, 28), roll=4, shake=0.005, still=18.75, fill=(12.0, WARM), fstop=3.5),
    dict(n='15_chase_behind', t0=19.4, t1=20.8, cam=lambda u, t: g_head_chase(t) + Vector((-0.65, -1.5, 0.25)), tgt=lambda u, t: Vector((NX(t), NY(t), 1.0)),
         lens=(24, 24), roll=5, shake=0.006, still=20.1, fill=(10.0, COOL), fstop=4.0),
    dict(n='16_glance', t0=20.8, t1=22.0, cam=lambda u, t: nrel(t, (0.75, 1.3, 1.7)), tgt=lambda u, t: nface(t) + Vector((0, 0, -0.05)),
         lens=(40, 40), roll=7, shake=0.005, still=21.5, fill=(16.0, WARM), fstop=2.8),
    dict(n='17_house_wide', t0=22.0, t1=23.6, cam=lambda u, t: Vector((NX(t) - 1.3, NY(t) - 3.6, 3.2)), tgt=lambda u, t: Vector((PATH_X, DOOR_Y, 1.6)),
         lens=(22, 22), roll=0, shake=0.004, still=23.0, fill=(0.0, COOL), fstop=5.6),
    dict(n='18_creature_pov', t0=23.6, t1=24.8, cam=lambda u, t: g_head_chase(t) + Vector((0.0, 0.35, 0.05)), tgt=lambda u, t: Vector((NX(t), NY(t), 1.1)),
         lens=(20, 20), roll=8, shake=0.01, still=24.3, fill=(0.0, COOL), fstop=4.0),
    dict(n='19_bang', t0=24.8, t1=26.4, cam=L2((PATH_X + 1.55, NOVA_DOOR_Y - 0.35, 1.6), (PATH_X + 1.45, NOVA_DOOR_Y - 0.3, 1.6)),
         tgt=lambda u, t: Vector((PATH_X + 0.05, NOVA_DOOR_Y + 0.35, 1.5)), lens=(28, 28), roll=0, shake=0.003, still=25.5, fill=(14.0, WARM), fstop=4.0),
    dict(n='20_empty_forest', t0=26.4, t1=28.4, cam=L2(nrel_fixed(DOOR_XY, 168, (-0.32, -0.62, 1.82)), nrel_fixed(DOOR_XY, 168, (-0.3, -0.5, 1.8))),
         tgt=L2(nrel_fixed(DOOR_XY, 168, (0.0, 6.0, 1.2)), nrel_fixed(DOOR_XY, 168, (0.05, 6.0, 1.15))),
         lens=(28, 29), roll=0, shake=0.0015, still=27.4, fill=(6.0, WARM), fstop=4.0),
    dict(n='21_door_opens', t0=28.4, t1=30.0, cam=lambda u, t: loop_cam(t, LOOP_D0 + 0.12 * (1 - min(1.0, (t - 28.4) / (BLACK_T - 28.4)))),
         tgt=lambda u, t: loop_tgt(t), lens=(60, 60), roll=0, shake=0.0012, still=29.3, fill=(24.0, WARM), fstop=2.8),
]
CONE_SHOTS = ('03_side_track', '10_hang_wide', '17_house_wide', '12_drop')
HEAVY_SHAKE = {'09_REVEAL': HIT, '12_drop': DROP1}

def shot_at(tau):
    cur = SHOTS[0]
    for s_ in SHOTS:
        if s_['t0'] <= tau + 1e-9: cur = s_
    return cur

def shake_of(s, t):
    sh = s['shake']
    if s['n'] in HEAVY_SHAKE and t >= HEAVY_SHAKE[s['n']]: sh *= 1 + 5 * math.exp(-(t - HEAVY_SHAKE[s['n']]) * 9)
    if s['n'] == '19_bang':
        for tb in BANGS:
            if t >= tb: sh *= 1 + 2.5 * math.exp(-(t - tb) * 14)
    return sh

def build_cameras():
    cams = []
    for i, s in enumerate(SHOTS):
        cd = bpy.data.cameras.new('CAM_' + s['n']); cd.clip_start = 0.005; cd.clip_end = 300
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36
        cam = bpy.data.objects.new(cd.name, cd); scene.collection.objects.link(cam); cam.rotation_mode = 'QUATERNION'
        cd.dof.use_dof = True; cd.dof.aperture_fstop = s['fstop']
        f0, f1 = F(s['t0']), F(s['t1'])
        fr = list(range(max(1, f0 - 1), min(NF, f1 + 1) + 1))
        prev = [None]; cache = {}
        for f in fr:
            t = T(f); CTX['tau'] = t; CTX['f'] = f
            u = clamp((t - s['t0']) / (s['t1'] - s['t0']))
            p = s['cam'](u, t); q = s['tgt'](u, t)
            d = (q - p).length; k = max(0.3, d * 0.3)
            if 'focus' in s: d = s['focus'](u, t, p)
            sh = shake_of(s, t)
            q2 = q + Vector((noise1(t, i * 7 + 1, (1.1, 2.7, 7.3)), noise1(t, i * 7 + 2, (1.3, 3.1, 6.7)), 0.7 * noise1(t, i * 7 + 3, (0.9, 2.3, 8.1)))) * sh * k * 4
            quat = (q2 - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(s['roll']))
            if prev[0] is not None and prev[0].dot(quat) < 0: quat.negate()
            prev[0] = quat
            ln = s['lens'][0] + (s['lens'][1] - s['lens'][0]) * smooth(u)
            cache[f] = (p, quat, ln, d)
        CTX['f'] = None
        for j in range(3): bake(cam, 'location', j, lambda t, j=j: cache[CTX['f']][0][j], frames=fr)
        for j in range(4): bake(cam, 'rotation_quaternion', j, lambda t, j=j: cache[CTX['f']][1][j], frames=fr)
        bake(cd, 'lens', 0, lambda t: cache[CTX['f']][2], frames=fr)
        bake(cd, 'dof.focus_distance', 0, lambda t: cache[CTX['f']][3], frames=fr)
        e, col = s['fill']
        fl = light('FILL_' + s['n'], 'POINT', (0.25, 0.3, 0.05), 0, col, 0.4); fl.parent = cam
        bake(fl.data, 'energy', 0, lambda t, s=s, e=e: e if s['t0'] <= t < s['t1'] else 0.0, 'CONSTANT')
        cams.append(cam)
    return cams

def rain_exclusions():
    """keep rain streaks out of a 0.45 m column round every close-up lens (no giant blurred streak across a face)"""
    for s in SHOTS:
        if s['lens'][0] < 30 and s['n'] not in ('14_feet',): continue
        for k in range(5):
            t = s['t0'] + (s['t1'] - s['t0']) * k / 4.0; u = k / 4.0
            CTX['tau'] = t; p = s['cam'](u, t); RAIN_EXCLUDE.append((p.x, p.y, 0.45))

# ------------------------------------------------------------ compositor / render
def setup_compositor():
    scene.use_nodes = True; nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 1.0; gl.size = 8; gl.mix = -0.6
    cb = nt.nodes.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.985, 1.0, 1.05); cb.gamma = (1.0, 1.0, 1.02); cb.gain = (1.06, 1.0, 0.93)
    cc = nt.nodes.new('CompositorNodeColorCorrection'); cc.master_saturation = 1.08; cc.master_contrast = 1.03
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.004
    out = nt.nodes.new('CompositorNodeComposite'); L = nt.links
    L.new(rl.outputs['Image'], gl.inputs['Image']); L.new(gl.outputs[0], cb.inputs['Image']); L.new(cb.outputs['Image'], cc.inputs['Image'])
    L.new(cc.outputs['Image'], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])

# preview = delivery resolution + samples (QA stills must show what the full render will show), no motion blur
QUAL = {'preview': (1080, 1920, 16), 'draft': (360, 640, 12), 'full': (1080, 1920, 16)}
def set_quality(mode, samples=0, mblur=None):
    r = scene.render; cy = scene.cycles
    w, h, spp = QUAL[mode]
    r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100
    spp = samples or spp; cy.samples = spp
    cy.adaptive_threshold = 0.03 if spp <= 24 else 0.02
    r.use_motion_blur = (mode in ('full', 'draft')) if mblur is None else mblur

EXPO = {'01_hook_face': 1.15, '02_run_out': 1.45, '03_side_track': 1.4, '04_stop': 1.15, '05_pov_back': 1.3, '06_whisper': 1.15,
        '07_look_up': 1.15, '08_pov_up': 1.25, '09_REVEAL': 1.0, '10_hang_wide': 1.35, '11_scream': 1.1, '12_drop': 1.4,
        '13_run_front': 1.2, '14_feet': 1.25, '15_chase_behind': 1.35, '16_glance': 1.15, '17_house_wide': 1.4, '18_creature_pov': 1.4,
        '19_bang': 1.15, '20_empty_forest': 1.35, '21_door_opens': 1.15}
def setup_render():
    r = scene.render; r.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'
    set_quality(opts.mode, opts.samples)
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
    bake(scene, 'view_settings.exposure', 0, lambda tau: EXPO.get(shot_at(tau)['n'], 1.0) + opts.exposure, 'CONSTANT')
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'

# ------------------------------------------------------------ framing check (pure math, no render): where key points land
def framing_report():
    lines = []
    def proj(cam, tgt, roll, lens, pt):
        f = (tgt - cam).normalized(); up = Vector((0, 0, 1))
        rgt = f.cross(up); rgt = rgt.normalized() if rgt.length > 1e-6 else Vector((1, 0, 0)); upv = rgt.cross(f)
        a = math.radians(roll); rr_ = rgt * math.cos(a) + upv * math.sin(a); uu = upv * math.cos(a) - rgt * math.sin(a)
        d = pt - cam; z = d.dot(f)
        if z <= 0.01: return None
        sx = d.dot(rr_) / z * lens / (36 * 9 / 16) + 0.5; sy = 0.5 - d.dot(uu) / z * lens / 36
        return (round(sx, 2), round(sy, 2), round(z, 2))
    for s, t in [(s, t) for s in SHOTS for t in (s['t0'] + 0.02, s['still'], s['t1'] - 0.02)]:
        u = clamp((t - s['t0']) / (s['t1'] - s['t0'])); CTX['tau'] = t
        p = s['cam'](u, t); q = s['tgt'](u, t); ln = s['lens'][0] + (s['lens'][1] - s['lens'][0]) * smooth(u)
        pts = {'nova_face': nface(t), 'nova_feet': nrel(t, (0, 0, 0.1))}
        st = g_state(t)
        if g_visible(t):
            W = GG.fk(st[2], st[0], st[1]); pts['g_head'] = Vector(GG.point(W, 'head_c')); pts['g_mouth'] = Vector(GG.point(W, 'mouth'))
        lines.append('%-18s t=%5.2f cam=(%.2f,%.2f,%.2f) ' % (s['n'], t, p.x, p.y, p.z) + ' '.join('%s=%s' % (k, proj(p, q, s['roll'], ln, v)) for k, v in pts.items()))
    return lines

# ------------------------------------------------------------ main
EXTRA_STILLS = [(0.0, '01a_first_frame'), (HIT, '09a_HIT_frame'), (HIT + 0.2, '09b_hit_plus'), (15.98, '12a_drop_air'), (25.52, '19a_fist_on_door'),
                (28.5, '21a_door_closed'), (29.0, '21b_door_half'), (BLACK_T - 1 / FPS, '21c_last_visible')]
TIMING_T = [(12.4, 'reveal'), (17.6, 'run')]
def main():
    if opts.mode == 'check':
        for ln in framing_report(): print('FRAME', ln, flush=True)
        return
    rain_exclusions(); cam_points()
    build_forest(); build_ruin(); build_house(); rain(); puddle_splash()
    nova = build_nova()
    grinner = Grinner('grinner', gape=0.35); grinner.bake(g_state)
    for ob in grinner.meshes: hide_when(ob, g_visible)
    mouth_drops(); lights_world()
    cams = build_cameras()
    setup_compositor(); setup_render()
    for ln in framing_report(): print('FRAMING', ln, flush=True)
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
        tdir = os.path.join(outdir, 'timing'); os.makedirs(tdir, exist_ok=True); lines = []
        set_quality('full', 16, mblur=True)
        for (tt_, nm) in TIMING_T:
            f = F(tt_); scene.frame_set(f); scene.camera = cam_for(f)
            scene.render.filepath = os.path.join(tdir, 't_%s_16spp.png' % nm)
            t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
            line = 'TIMING %s 1080x1920 16 spp mblur: %.1f s' % (nm, dt); print(line, flush=True); lines.append(line)
        open(os.path.join(tdir, 'timing.txt'), 'w').write('\n'.join(lines) + '\n')

main()
