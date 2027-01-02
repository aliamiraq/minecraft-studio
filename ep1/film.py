# EP1 "WRONG CAT" v2 - the 22 s vertical (9:16) short REBUILT WITH THE EP3 LOOK, 100% code (Blender bpy).
# Same story, shot timing, acting and cameras as short2/film.py (v1); now at a REAL 60 fps (1320 frames, 1080x1920, 16 spp +
# OIDN); 16x16 pixel textures on every block/prop and 64x64 pixel skin atlases for Steve, Nether Steve and the raider
# (shared/pixtex.py), textured tabby cat, EP3 grade (AgX base contrast, cool lift / warm gain, readable night, no crushed
# blacks, no gamma lift). Audio = the v1 mix (short2/audio.py) true-peak limited -> ep1/ep1_audio.wav (remux only).
# Usage: blender -b -P ep1/film.py -- --mode qa|full --shard 0 --shards 12 --out out [--frames 1,2]
# Reuses the helper library (math, keyframes, materials, mesh builder, character rig) from survivor/film.py.
import bpy, bmesh, math, random, sys, os, argparse
from mathutils import Vector, Quaternion, Euler, Matrix
import numpy as np

_HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1])) if '-P' in sys.argv else os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, '..', 'shared'))
import pixtex as PT
_LIB = open(os.path.join(_HERE, '..', 'survivor', 'film.py')).read()
_LIB = _LIB.rsplit('\nmain()', 1)[0]   # every helper, without running the old film
exec(compile(_LIB, 'survivor_lib', 'exec'), globals())

# write_keys that also works when the curve already has keys (merges instead of bulk-setting)
_write_keys_bulk = write_keys
def write_keys(idblock, path, index, frames, values, interp='LINEAR'):
    ad = idblock.animation_data
    fc = None
    if ad and ad.action:
        fc = ad.action.fcurves.find(path, index=max(0, index))
    if fc is None or len(fc.keyframe_points) == 0:
        return _write_keys_bulk(idblock, path, index, frames, values, interp)
    for f, v in zip(frames, values):
        k = fc.keyframe_points.insert(float(f), float(v), options={'FAST'})
        k.interpolation = interp
    fc.update()

# ------------------------------------------------------------------ EP3 look helpers: mesh builder v3 + pixel materials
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
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.location = loc
        if parent: ob.parent = parent
        return ob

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
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'; it.extension = 'REPEAT'; it.name = 'PXTEX'
    if uv:
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.name = 'PXUV'; L.new(uvn.outputs['UV'], it.inputs['Vector'])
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

# ------------------------------------------------------------------ timing
FPS = 60                        # v2: real 60 fps (v1 was 30)
BPM = 130.0
BEAT = 60.0 / BPM
DROP = 8.0
DURATION = 22.0
NFRAMES = int(DURATION * FPS)
BLACK = [(20.2, 22.0)]          # end card is composited in post
STEP_TIMES = [DROP + k * BEAT for k in range(14, 23)]   # 14.46 ... 18.15 : stomps land on the beat

# ------------------------------------------------------------------ palettes / poses for this film
PAL['steve'] = dict(skin=srgb('#d29c72'), shirt=srgb('#0891b2'), pants=srgb('#1e3a8a'), hair=srgb('#3f2818'),
                    eye=(0.85, 0.85, 0.88), iris=(0.18, 0.12, 0.55), mouth=(0.28, 0.15, 0.09), nose=(0.42, 0.24, 0.15),
                    shoes=(0.18, 0.18, 0.2), emissive_eyes=None)
PAL['nether'] = dict(skin=srgb('#9a5a3e'), shirt=srgb('#120707'), pants=srgb('#0c0d1a'), hair=srgb('#140a06'),
                     eye=None, iris=None, mouth=(0.12, 0.03, 0.02), nose=(0.3, 0.12, 0.07),
                     shoes=(0.05, 0.03, 0.03), emissive_eyes=(1.0, 0.62, 0.05))
PAL['raider'] = dict(skin=srgb('#c69a74'), shirt=srgb('#262b38'), pants=srgb('#101218'), hair=srgb('#0b0b0f'),
                     eye=None, iris=None, mouth=(0.05, 0.02, 0.02), nose=(0.5, 0.3, 0.2),
                     shoes=(0.06, 0.06, 0.07), emissive_eyes=(1.0, 0.38, 0.02))
POSES.update({
    'smug': dict(armR_x=-12, out=14, armL_x=8, lean=-6, headp=10),
    'fists': dict(armL_x=18, armR_x=18, out=12, lean=6, headp=-6),
    'power': dict(armL_x=-20, armR_x=-20, out=32, lean=-8, headp=-4),
    'raise': dict(armR_x=170, out=10, lean=-10, headp=14),
    'backoff': dict(lean=-16, armL_x=60, armR_x=60, out=22, headp=6),
    'sit': dict(hipz=-0.62, legR_x=82, legL_x=86, lean=-22, armL_x=-35, armR_x=-35, out=20, headp=20),
})
TALK = {}

# ------------------------------------------------------------------ EP3 look: pixel materials for the set
def PXM(name, tile=None, arr=None, **kw):
    return mat_px(name, tile, arr, **kw)
def metal(m, v=0.75):
    _principled(m).inputs['Metallic'].default_value = v; return m

ATLAS_OF = {'steve': ('steve', ['#a8744e', '#bd8860', '#d29c72', '#dcaa80']),
            'nether': ('nether_steve', ['#5e3020', '#74402a', '#8a4e34', '#9a5a3e']),
            'raider': ('raider', ['#9a704e', '#b0845e', '#c69a74', '#d2a882'])}

def skin_material(kind):
    """UV atlas material; Steve's has a keyable skin-only red flush (mask from the atlas skin ramp)"""
    key, skin_cols = ATLAS_OF[kind]
    arr = PT.ATLASES[key]()
    m = mat_px('skin_' + kind, arr=arr, rough=0.6, bump=0.08, uv=True)
    if kind == 'steve':
        nt = m.node_tree; L = nt.links; b = _principled(m)
        it = nt.nodes['PXTEX']
        mk = nt.nodes.new('ShaderNodeTexImage'); mk.image = img_from('mask_steve', PT.skin_mask(arr, skin_cols)); mk.interpolation = 'Closest'
        L.new(nt.nodes['PXUV'].outputs['UV'], mk.inputs['Vector'])
        amt = nt.nodes.new('ShaderNodeMath'); amt.name = 'FLUSH'; amt.operation = 'MULTIPLY'; amt.inputs[1].default_value = 0.0
        L.new(mk.outputs['Color'], amt.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
        L.new(amt.outputs[0], mx.inputs[0]); L.new(it.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (0.62, 0.06, 0.04, 1)
        L.new(mx.outputs[2], b.inputs['Base Color'])
    return m

def build_char(ch):
    """survivor rig (same pivots / channels as v1) with 64x64 pixel-atlas UV boxes instead of flat-colour boxes"""
    p = PAL[ch.kind]
    SK = skin_material(ch.kind)
    R = lambda part: PT.face_rects(part)
    root = empty(ch.name + "_root")
    root.scale = (ch.scale,) * 3
    body = empty(ch.name + "_body", (0, 0, 0.75), root)
    legL = empty(ch.name + "_legL", (-0.125, 0, 0.75), root)
    legR = empty(ch.name + "_legR", (0.125, 0, 0.75), root)
    armL = empty(ch.name + "_armL", (-0.375, 0, 0.65), body)
    armR = empty(ch.name + "_armR", (0.375, 0, 0.65), body)
    head = empty(ch.name + "_head", (0, 0, 0.75), body)
    m = MB(); m.ubox(0, 0, 0.375, 0.5, 0.25, 0.75, SK, R('body')); m.build(ch.name + "_torso", body)
    for side, piv in ((-1, legL), (1, legR)):
        m = MB(); m.ubox(0, 0, -0.375, 0.25, 0.25, 0.75, SK, R('leg')); m.build(ch.name + "_leg%d" % side, piv)
    for side, piv in ((-1, armL), (1, armR)):
        m = MB(); m.ubox(0, 0, -0.275, 0.25, 0.25, 0.75, SK, R('arm')); m.build(ch.name + "_arm%d" % side, piv)
    m = MB(); m.ubox(0, 0, 0.25, 0.5, 0.5, 0.5, SK, R('head'))
    P_ = 0.0625; fy = 0.25 + 0.004
    def px(x0, x1, row, mat, rows=1):
        m.box((x0 + x1) / 2 * P_, fy, 0.5 - (row + rows / 2) * P_, (x1 - x0) * P_, 0.012, rows * P_, mat)
    if p['emissive_eyes']:
        ee = mat_emit(f"{ch.kind}_eyes", p['emissive_eyes'], 28)
        px(-3, -1, 4, ee); px(1, 3, 4, ee)
    m.build(ch.name + "_headmesh", head)
    mo = MB(); mo.box(0, 0, 0, 4 * P_, 0.014, P_, mat_block('mouth_open', (0.02, 0.005, 0.005), var=0.0, rough=1.0))
    ch.mouth = mo.build(ch.name + "_mouth", head, loc=(0, fy + 0.004, 0.5 - 6.0 * P_))
    ch.obj = dict(root=root, body=body, legL=legL, legR=legR, armL=armL, armR=armR, head=head)
    if p['emissive_eyes']:
        el = light(ch.name + "_eyeglow", 'POINT', (0, 0.45, 0.22), 6 * ch.scale, p['emissive_eyes'], 0.05)
        el.parent = head
    return ch

# ------------------------------------------------------------------ extra materials
def mat_color_key(mat, frames, colors):
    """key the base colour (Mix node input 6) of a mat_block material"""
    for i in range(3):
        write_keys(mat.node_tree, 'nodes["Mix"].inputs[6].default_value', i, frames, [c[i] for c in colors])

def emit_box(name, size, loc, color, strength, parent=None):
    m = MB(); m.box(0, 0, 0, size[0], size[1], size[2], mat_emit(name, color, strength))
    return m.build(name, parent, loc)

# ------------------------------------------------------------------ face extras
P = 0.0625
FY = 0.25 + 0.004

def face_px(m, x0, x1, row, mat, rows=1, depth=0.012, fy=FY):
    m.box((x0 + x1) / 2 * P, fy, 0.5 - (row + rows / 2) * P, (x1 - x0) * P, depth, rows * P, mat)

def add_brows(ch, color):
    """two brow pivots on the head; inner ends tilt down for anger"""
    head = ch.obj['head']
    br = []
    for side in (-1, 1):
        piv = empty(f"{ch.name}_brow{side}", (side * 2.0 * P, FY + 0.01, 0.5 - 3.5 * P), head)
        m = MB(); m.box(0, 0, 0, 2.6 * P, 0.014, 0.75 * P, mat_block(f'brow_{ch.kind}', color, var=0.05))
        m.build(f"{ch.name}_browmesh{side}", piv)
        br.append(piv)
    ch.brows = br
    return br

def key_brows(ch, keys):
    """keys: list of (t, anger 0..1)"""
    tr = Track([(t, a, 'e') for t, a in keys])
    fr = ch.frames
    for side, piv in zip((-1, 1), ch.brows):
        rot = [math.radians(side * -24 * tr(T(f))) for f in fr]
        zz = [0.5 - 3.5 * P - 0.022 * tr(T(f)) for f in fr]
        write_keys(piv, 'rotation_euler', 1, fr, rot)
        write_keys(piv, 'location', 2, fr, zz)

def add_raider_mouths(ch, t_drop0, t_drop1):
    """grin until t_drop0, then an O-mouth; sweat drop from t_drop0"""
    head = ch.obj['head']
    blk = mat_block('mouth_black', (0.015, 0.004, 0.004), var=0.0, rough=1.0)
    teeth = mat_block('teeth', (0.85, 0.83, 0.74), var=0.04, rough=0.4)
    g = MB()
    face_px(g, -3, 3, 6, blk, rows=2, depth=0.016, fy=FY + 0.003)
    face_px(g, -3, 3, 6, teeth, rows=1, depth=0.018, fy=FY + 0.006)
    face_px(g, -4, -3, 5, blk, depth=0.016, fy=FY + 0.003)
    face_px(g, 3, 4, 5, blk, depth=0.016, fy=FY + 0.003)
    grin = g.build(ch.name + "_grin", head)
    o = MB(); face_px(o, -1, 1, 6, blk, rows=2, depth=0.016, fy=FY + 0.003)
    om = o.build(ch.name + "_omouth", head)
    sweat = emit_box(ch.name + "_sweat", (0.05, 0.05, 0.08), (0.27, 0.12, 0.42), (0.35, 0.65, 1.0), 3.0, head)
    key_hide(grin, ch.t_on, t_drop0)
    key_hide(om, t_drop0 + 0.12, ch.t_off)
    key_hide(sweat, t_drop1, ch.t_off)
    # sweat slides down
    fr = list(range(F(t_drop1), F(ch.t_off)))
    write_keys(sweat, 'location', 2, fr, [0.42 - 0.12 * clamp((T(f) - t_drop1) / 1.5) for f in fr])

def add_lava_cracks(ch):
    body = ch.obj['body']
    lava = mat_emit('lava_crack', (1.0, 0.35, 0.03), 9.0)
    m = MB()
    for (x, z, w, h) in ((-0.12, 0.55, 0.05, 0.22), (-0.08, 0.42, 0.14, 0.04), (0.1, 0.32, 0.05, 0.25),
                         (0.04, 0.2, 0.12, 0.04), (-0.15, 0.15, 0.04, 0.12), (0.16, 0.62, 0.1, 0.035)):
        m.box(x, 0.128, z, w, 0.01, h, lava)
        m.box(-x, -0.128, z + 0.05, w, 0.01, h, lava)
    m.build(ch.name + "_cracks", body)
    aura = light(ch.name + "_aura", 'POINT', (0, 0.95, 1.3), 45, (1.0, 0.35, 0.05), 0.4)
    aura.parent = ch.obj['root']

# ------------------------------------------------------------------ cat (custom rig)
class Cat:
    def __init__(self, loc, heading):
        self.loc, self.heading = loc, heading
    def build(self):
        fur = mat_px('cat_fur', rough=0.85, bump=0.2, scale=2.0)
        stripe = mat_px('cat_stripe', arr=PT.rgba(PT.cat_fur(23)[..., :3] * 0.62), rough=0.85, bump=0.2, scale=2.0)
        white = mat_px('cat_white', rough=0.85, bump=0.1, scale=2.0)
        eye = mat_px('cat_eye', rough=0.3, bump=0.0, scale=6.0, emit=2.2)
        pupil = mat_block('cat_pupil', (0.01, 0.01, 0.01), var=0.0)
        nose = mat_px('cat_nose', rough=0.5, bump=0.05, scale=6.0)
        root = empty('cat_root', self.loc); root.rotation_euler[2] = math.radians(self.heading)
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
        h.box(-0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye); h.box(0.065, 0.162, 0.08, 0.05, 0.01, 0.045, eye)
        h.box(-0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil); h.box(0.065, 0.168, 0.08, 0.018, 0.01, 0.045, pupil)
        h.box(0, 0.166, 0.03, 0.04, 0.01, 0.025, nose)
        h.box(0, 0.165, 0.0, 0.11, 0.01, 0.04, white)
        h.build('cat_headmesh', head)
        tail = empty('cat_tail', (0, -0.3, 0.3), root)
        t = MB(); t.box(0, -0.16, 0.0, 0.06, 0.32, 0.06, fur); t.box(0, -0.3, 0.0, 0.065, 0.06, 0.065, stripe)
        t.build('cat_tailmesh', tail)
        self.root, self.head, self.tail = root, head, tail
    def animate(self):
        fr = list(range(1, NFRAMES + 1))
        # tail sway, faster when scared; head: down & sad -> looks up at Steve (13.6) -> hopeful tilt
        pitch = Track([(0, -18), (13.5, -18), (13.9, 22, 'o'), (20.4, 18), (21.8, -18)])
        yaw = Track([(0, 0), (2.0, 25), (2.8, -10), (13.5, -10), (13.9, -28), (20.4, -28), (21.8, 0)])
        roll = Track([(0, 0), (14.0, 0), (14.3, 12), (21.0, 12), (21.75, 0)])
        write_keys(self.head, 'rotation_euler', 0, fr, [math.radians(pitch(T(f))) for f in fr])
        write_keys(self.head, 'rotation_euler', 2, fr, [math.radians(yaw(T(f))) for f in fr])
        write_keys(self.head, 'rotation_euler', 1, fr, [math.radians(roll(T(f))) for f in fr])
        sw = [math.radians(25 * math.sin(T(f) * (2.0 if T(f) < 13.6 else 5.5)) * (1 - smoother((T(f) - 21.0) / 0.75))) for f in fr]
        write_keys(self.tail, 'rotation_euler', 2, fr, sw)
        write_keys(self.tail, 'rotation_euler', 0, fr, [math.radians(15 + (35 * (1 - smoother((T(f) - 21.0) / 0.75)) if T(f) > 13.6 else 0)) for f in fr])
    def head_pt(self):
        return Vector((self.loc[0], self.loc[1] - 0.3, 0.4))

# ------------------------------------------------------------------ SET: village edge at night
CAGE = (1.25, 0.7)
BED = (-1.7, -0.4)

def oak(mb, x, y, h, log, leaf):
    for z in range(h): mb.box(x, y, z + 0.5, 1, 1, 1, log, top=MATS.get('oak_logtop'), bottom=MATS.get('oak_logtop'))
    for z, r in ((h - 1, 2), (h, 2), (h + 1, 1), (h + 2, 1)):
        mb.box(x, y, z + 0.5, 2 * r + 1, 2 * r + 1, 1, leaf)

def build_set(opts):
    rnd = random.Random(21)
    grass = PXM('grass', 'grass_top', rough=0.8, bump=0.35)
    gside = PXM('grass_side', rough=0.85, bump=0.35)
    grass2 = PXM('grass_dark', arr=PT.rgba(PT.grass_top(31)[..., :3] * 0.8), rough=0.85, bump=0.35)
    dirt = PXM('dirt', rough=0.85, bump=0.4)
    path = PXM('dirt_path', 'path_top', rough=0.8, bump=0.35)
    log = PXM('oak_log', 'log_side', rough=0.8, bump=0.5)
    logtop = PXM('oak_logtop', 'log_top', rough=0.75, bump=0.3)
    leaf = PXM('oak_leaf', 'leaves', rough=0.65, bump=0.3, alpha=True)
    plank = PXM('oak_plank', 'oak_planks', rough=0.75, bump=0.35)
    cobble = PXM('cobble', 'cobblestone', rough=0.8, bump=0.6)
    iron = metal(PXM('iron_bar', arr=PT.iron(17, 1.01), rough=0.35, bump=0.25, spec=0.6, scale=6.0), 0.75)   # few rust flecks (read as blood at ECU)
    wool = PXM('red_wool', 'wool_red', rough=0.95, bump=0.3, scale=2.0)
    glass = PXM('window_warm', 'glow_window', rough=0.5, bump=0.0, emit=5.0)
    lantern = PXM('lantern', 'lantern', rough=0.5, bump=0.0, scale=4.0, emit=8.0)
    mb = MB()
    ground(mb, -70, 70, -70, 70, 0, grass)
    for i in range(260):
        x, y = rnd.randint(-30, 30), rnd.randint(-40, 25)
        if rnd.random() < 0.7: mb.box(x + 0.5, y + 0.5, -0.495, 1, 1, 1, gside, top=grass2, bottom=dirt)
        else: mb.box(x + 0.5, y + 0.5, -0.495, 1, 1, 1, dirt)
    for i in range(400):   # short grass tufts
        x, y = rnd.uniform(-20, 20), rnd.uniform(-30, 15)
        if math.hypot(x - CAGE[0], y - CAGE[1]) < 1.5 or abs(x) < 1.1: continue
        mb.box(x, y, 0.08, 0.06, 0.06, 0.16 * rnd.uniform(0.6, 1.4), grass2)
    mb.box(0, -10, 0.006, 2.0, 40, 0.012, path)
    # house (left, behind pen)
    hx, hy = -7.0, 5.0
    for z in range(4):
        for dx in range(-3, 4):
            for dy in (-2, 2):
                mb.box(hx + dx, hy + dy, z + 0.5, 1, 1, 1, cobble if z == 0 else plank)
        for dy in range(-1, 2):
            for dx in (-3, 3):
                mb.box(hx + dx, hy + dy, z + 0.5, 1, 1, 1, cobble if z == 0 else plank)
    mb.box(hx, hy, 4.5, 8, 6, 1, log, top=logtop)
    mb.box(hx, hy, 5.5, 6, 4, 1, log, top=logtop)
    mb.box(hx + 1, hy - 2.0, 2.0, 1, 1.02, 1, glass)
    mb.box(hx - 1.5, hy - 2.0, 2.0, 1, 1.02, 1, glass)
    # fence pen around the cat bed, one segment smashed
    for i in range(-4, 3):
        if i in (-1, 0): continue
        mb.box(-1.7 + i * 0.7, -2.2, 0.75, 0.25, 0.25, 1.5, plank)
        mb.box(-1.7 + i * 0.7 + 0.35, -2.2, 1.05, 0.7, 0.12, 0.12, plank)
        mb.box(-1.7 + i * 0.7 + 0.35, -2.2, 0.6, 0.7, 0.12, 0.12, plank)
    for y in (-1.5, -0.8, 0.0, 0.8):
        mb.box(-4.5, y, 0.75, 0.25, 0.25, 1.5, plank)
    # cat bed (red wool) + bowl, now empty
    mb.box(BED[0], BED[1], 0.12, 0.9, 0.9, 0.24, wool)
    mb.box(BED[0], BED[1], 0.25, 0.6, 0.6, 0.04, PXM('wool_dent', arr=PT.rgba(PT.wool()[..., :3] * 0.7), rough=0.95, bump=0.3, scale=2.0))
    mb.box(BED[0] + 0.9, BED[1] - 0.2, 0.06, 0.3, 0.3, 0.12, iron)
    # dropped fish item
    fish = PXM('fish', rough=0.35, bump=0.15, scale=5.0); fin = PXM('fish_fin', 'fin', rough=0.5, bump=0.1, scale=5.0)
    mb.box(BED[0] + 0.6, BED[1] - 0.9, 0.04, 0.32, 0.12, 0.06, fish)
    mb.box(BED[0] + 0.8, BED[1] - 0.9, 0.04, 0.08, 0.18, 0.06, fin)
    # stump the raider stands next to
    mb.box(3.6, 1.6, 0.35, 0.9, 0.9, 0.7, log, top=logtop)
    # trees
    for x, y, h in ((-12, 12, 5), (9, 10, 6), (14, -2, 5), (-15, -6, 6), (6, 22, 5), (-4, 20, 6), (17, 16, 6), (-20, 4, 5)):
        oak(mb, x, y, h, log, leaf)
    mb.build('set')
    # smashed fence pieces lying around the bed
    pieces = MB()
    for i, (x, y, rz) in enumerate(((-2.4, -2.5, 30), (-1.2, -2.9, -60), (-0.9, -1.8, 80))):
        pc = MB(); pc.box(0, 0, 0, 0.7, 0.12, 0.12, plank)
        ob = pc.build('fence_piece%d' % i, loc=(x, y, 0.06)); ob.rotation_euler[2] = math.radians(rz)
    # iron cage around the cat
    cage = MB()
    cx, cy = CAGE
    for k in range(6):
        a = -0.45 + k * 0.18
        for (x, y) in ((cx + a, cy - 0.45), (cx + a, cy + 0.45), (cx - 0.45, cy + a), (cx + 0.45, cy + a)):
            cage.box(x, y, 0.5, 0.045, 0.045, 1.0, iron)
    cage.box(cx, cy, 1.0, 0.98, 0.98, 0.06, iron)
    cage.box(cx, cy, 0.02, 0.98, 0.98, 0.04, iron)
    cage.build('cage')
    # lanterns on fence posts + house door light
    for (x, y) in ((-4.5, 0.8), (0.4, -2.2)):
        lb = MB(); lb.box(0, 0, 0, 0.22, 0.22, 0.26, lantern); lb.build('lantern_%d' % int(x * 10), loc=(x, y, 1.65))
        light('lantern_light_%d' % int(x * 10), 'POINT', (x, y, 1.75), 35, (1.0, 0.62, 0.3), 0.15)
    light('window_light', 'POINT', (hx, hy - 3.0, 2.0), 80, (1.0, 0.6, 0.25), 0.6)
    # moon: big emissive square far behind the field (visible in low-angle hero shots)
    moon = emit_box('moon', (9, 0.5, 9), (2, -110, 34), (0.9, 0.95, 1.0), 6.0)
    moon.rotation_euler[0] = math.radians(18)
    moon2 = emit_box('moon_b', (9, 0.5, 9), (-10, 130, 30), (0.9, 0.95, 1.0), 6.0)
    # night sky stars
    st = MB(); sm = mat_emit('star', (1, 1, 1), 4.0)
    for i in range(220):
        a = rnd.uniform(0, 6.283); el = rnd.uniform(0.18, 1.2); r = 150
        st.box(r * math.cos(a) * math.cos(el), r * math.sin(a) * math.cos(el), r * math.sin(el), 0.35, 0.35, 0.35, sm)
    st.build('stars')
    if opts.volume:
        mv = MB(); mv.box(0, -5, 6, 60, 70, 12, mat_volume('night_haze', (0.6, 0.7, 0.95), 0.007))
        mv.build('haze')

# ------------------------------------------------------------------ CHARACTERS & ACTING
ST_POS = (0.0, -12.0, 0)
RD_POS = (2.6, 1.0, 0)

def make_characters():
    C = {}
    C['st'] = Char('steve', 'steve', 1.0, 0.0, DROP,
        path=[(0, (0.0, -13.6, 0)), (5.8, (0.0, -13.6, 0), 'e'), (7.6, ST_POS, 'h'), (8.0, ST_POS)],
        heading=[(0, -8.0)],
        head=[(0, (0, 0, 0)), (4.3, (0, 0, 0)), (4.6, (-6, -4, 0)), (7.2, (0, 4, 0)), (8.0, (0, 6, 0))],
        poses=[(5.8, 8.0, 'fists', 0.5, 0.1)])
    walk = [(0, ST_POS), (STEP_TIMES[0] - 0.15, ST_POS, 'l')]
    end = (2.25, -0.2, 0)
    n = len(STEP_TIMES)
    for k, t in enumerate(STEP_TIMES):
        u = (k + 1) / n
        walk.append((t + 0.2, (lerp(ST_POS[0], end[0], u), lerp(ST_POS[1], end[1], u), 0), 'l'))
    walk.append((20.2, end))
    C['ns'] = Char('nether', 'nether', 1.06, DROP, DURATION, path=walk,
        heading=[(0, -8.0), (STEP_TIMES[0], -8.0), (STEP_TIMES[-1], -10.0)],
        head=[(0, (0, 0, 0)), (8.0, (0, -8, 0)), (8.6, (0, 2, 0)), (18.6, (0, 4, 0)), (19.2, (0, -14, 0))],
        poses=[(8.0, 14.3, 'power', 0.25, 0.3), (18.7, 22.0, 'raise', 0.35, 0.1)])
    C['rd'] = Char('raider', 'raider', 1.0, 0.0, DURATION,
        path=[(0, RD_POS), (17.0, RD_POS, 'o'), (17.9, (3.1, 2.7, 0), 'i'), (18.3, (3.2, 3.1, -0.05)), (22, (3.2, 3.1, -0.05))],
        heading=[(0, 186.0), (12.6, 186.0), (13.0, 192.0)],
        head=[(0, (-30, 8, 0)), (2.6, (-30, 8, 0)), (3.0, (0, 10, 8)), (4.2, (0, 10, 8)), (11.0, (0, 6, 6)),
              (12.6, (0, 6, 6)), (12.8, (0, -4, 0)), (18.6, (0, 18, 0))],
        poses=[(0, 12.6, 'smug', 0.0, 0.3), (12.8, 17.9, 'backoff', 0.3, 0.2), (17.9, 22.0, 'sit', 0.25, 0.1)])
    return C

def build_cast(C):
    for ch in C.values():
        build_char(ch)
    st, ns, rd = C['st'], C['ns'], C['rd']
    add_brows(st, PAL['steve']['hair']); key_brows(st, [(0, 0.0), (7.25, 0.0), (7.7, 1.0), (8.0, 1.0)])
    add_brows(ns, (0.06, 0.02, 0.01)); key_brows(ns, [(0, 1.0), (22, 1.0)])
    add_brows(rd, (0.03, 0.03, 0.03)); key_brows(rd, [(0, 0.35), (12.6, 0.35), (12.8, -0.8), (22, -0.8)])
    add_raider_mouths(rd, 12.75, 12.95)
    add_lava_cracks(ns)
    for ch in C.values():          # animate last so visibility keys cover brows, mouths, cracks and aura
        animate_char(ch)
    # Steve's face flushes red during the eye close-up
    skin = MATS['skin_steve']
    write_keys(skin.node_tree, 'nodes["FLUSH"].inputs[1].default_value', -1, [1, F(7.3), F(7.9), NFRAMES], [0.0, 0.0, 0.88, 0.88])
    # nether eyes: ignite from dark to blazing over 0.25 s after the drop
    em = MATS['nether_eyes'].node_tree.nodes['EM']
    write_keys(MATS['nether_eyes'].node_tree, 'nodes["EM"].inputs[1].default_value', -1,
               [F(DROP), F(DROP + 0.08), F(DROP + 0.3)], [0.0, 80.0, 30.0])

def embers(center_char, t0, t1, n=70, seed=9):
    """glowing particles rising around Nether Steve"""
    rnd = random.Random(seed)
    mt = mat_emit('ember', (1.0, 0.45, 0.06), 14.0)
    for i in range(n):
        m = MB(); s = rnd.uniform(0.03, 0.07); m.box(0, 0, 0, s, s, s, mt)
        ob = m.build('ember_%d' % i)
        ph = rnd.uniform(0, 3.0); per = rnd.uniform(1.6, 3.0)
        ox, oy = rnd.uniform(-0.9, 0.9), rnd.uniform(-0.7, 0.7)
        fr = list(range(F(t0), F(t1)))
        X, Y, Z, S = [], [], [], []
        for f in fr:
            t = T(f); u = ((t - t0 + ph) % per) / per
            p = center_char.pos(t)
            X.append(p[0] + ox + 0.15 * math.sin(t * 3 + i)); Y.append(p[1] + oy); Z.append(0.1 + u * 3.2)
            S.append(math.sin(u * math.pi))
        for k, arr in enumerate((X, Y, Z)): write_keys(ob, 'location', k, fr, arr)
        for k in range(3): write_keys(ob, 'scale', k, fr, S)
        key_hide(ob, t0, t1)

def stomp_fx(C):
    PXM('dust', arr=PT.rgba(PT.dirt(9)[..., :3] * 1.1), rough=1.0, bump=0.2, scale=8.0)
    crack = PXM('dirt_chunk', rough=0.85, bump=0.4, scale=4.0)
    grass = PXM('grass_chunk', arr=PT.grass_side(5), rough=0.85, bump=0.35, scale=4.0)
    for k, t in enumerate(STEP_TIMES):
        p = C['ns'].pos(t + 0.05)
        dust_burst('stomp%d' % k, (p[0], p[1], 0.05), t, n=14, radius=1.2, seed=40 + k, color=(0.45, 0.38, 0.3), dur=1.0, rise=0.5)
        blocks = [(p[0] + dx * 0.3, p[1] + dy * 0.3, 0.12) for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1), (1, 1))]
        flying_blocks('chunk%d' % k, blocks, t, (p[0], p[1], 0), crack if k % 2 else grass, power=1.6, up=2.2, seed=60 + k, floor=0.0, dur=1.2, size=0.18, spread=0.4)
    # transformation shockwave at the drop
    p = ST_POS
    ring = [(p[0] + 1.6 * math.cos(a), p[1] + 1.6 * math.sin(a), 0.1) for a in [i * 0.4 for i in range(16)]]
    flying_blocks('shock', ring, DROP, p, grass, power=5.0, up=4.0, seed=3, floor=0.0, dur=2.0, size=0.3, spread=0.6)
    dust_burst('shockdust', (p[0], p[1], 0.1), DROP, n=40, radius=3.0, seed=5, color=(0.6, 0.35, 0.15), dur=1.4, rise=1.6)
    # debris only exists from the moment it breaks loose
    for ob in bpy.data.objects:
        if ob.name.startswith('shock_'): key_hide(ob, DROP, DURATION)
        elif ob.name.startswith('chunk'):
            k = int(ob.name[5:].split('_')[0]); key_hide(ob, STEP_TIMES[k], DURATION)

# ------------------------------------------------------------------ CAMERAS / SHOTS (9:16)
# (t0, t1, cam path, target path, lens0, lens1, shake, roll_deg)
CX, CY = CAGE
SHOTS = [
    (0.0, 1.0, [('a', CX + 0.12, CY - 0.95, 0.40), ('a', CX + 0.07, CY - 0.78, 0.41)], [('a', CX, CY - 0.2, 0.40)], 38, 46, 0.012, -11),   # HOOK: POV from inside the cage, lock slams + red flash
    (1.0, 3.0, [('a', 1.4, -2.6, 1.15), ('a', 1.5, -2.35, 1.15)], [('a', 1.95, 0.9, 0.85)], 26, 26, 0.012, 0),
    (3.0, 4.2, [('c', 'rd', 0.25, 2.1, 1.25), ('c', 'rd', 0.2, 1.85, 1.28)], [('h', 'rd', 0, 0.26, -0.12)], 40, 44, 0.008, 6),
    (4.2, 5.8, [('c', 'st', 0.5, -1.4, 1.78), ('c', 'st', 0.45, -1.1, 1.76)], [('a', 2.0, 1.0, 0.9)], 40, 48, 0.012, 0),
    (5.8, 7.2, [('c', 'st', 0.25, 2.6, 0.4), ('c', 'st', 0.2, 2.25, 0.45)], [('c', 'st', 0, 0, 1.6)], 22, 22, 0.02, -5),
    (7.2, 8.0, [('h', 'st', 0, 1.9, 0.02), ('h', 'st', 0, 1.6, 0.02)], [('h', 'st', 0, 0.26, 0.0)], 70, 75, 0.006, 0),
    (8.0, 8.6, [('h', 'ns', 0, 2.0, -0.1), ('h', 'ns', 0, 1.7, -0.1)], [('h', 'ns', 0, 0.26, -0.08)], 45, 45, 0.16, 3),
    (8.6, 11.0, [('c', 'ns', 0.55, 2.9, 0.6), ('c', 'ns', 0.45, 2.55, 0.7)], [('c', 'ns', 0, 0, 1.45)], 26, 26, 0.03, 4),
    (11.0, 12.6, [('c', 'rd', -0.3, 2.2, 1.45), ('c', 'rd', -0.25, 2.05, 1.47)], [('h', 'rd', 0, 0.26, -0.08)], 45, 45, 0.006, -6),
    (12.6, 13.4, [('c', 'rd', -0.05, 2.2, 1.7), ('c', 'rd', -0.04, 1.6, 1.72)], [('h', 'rd', 0, 0.26, -0.05)], 55, 60, 0.01, 0),
    (13.4, 14.4, [('a', CX + 0.15, CY - 1.15, 0.42), ('a', CX + 0.12, CY - 1.0, 0.42)], [('a', CX, CY - 0.25, 0.42)], 50, 50, 0.006, 0),
    (14.4, 17.0, [('c', 'ns', 0.35, 3.1, 0.85), ('c', 'ns', 0.3, 2.6, 0.95)], [('c', 'ns', 0, 0, 1.35)], 24, 24, 0.09, 3),
    (17.0, 18.6, [('a', 5.6, -1.2, 1.3), ('a', 5.4, -0.9, 1.25)], [('c', 'rd', 0, 0, 0.8)], 26, 26, 0.05, 0),
    (18.6, 20.2, [('a', 4.7, 3.4, 0.8), ('a', 4.6, 3.25, 0.75)], [('h', 'ns', 0, 0, 0.1)], 24, 24, 0.04, 10),
    (20.2, 22.0, [('a', CX + 0.03, CY - 0.70, 0.41), ('a', CX + 0.12, CY - 0.95, 0.40)], [('a', CX, CY - 0.2, 0.40)], 50, 38, 0.012, -11),   # LOOP: back to the caged cat, ends on frame 1's framing
]

def eval_pt2(spec, t, C):
    return eval_pt(spec, t, C)

def look_quat(p, q, roll):
    d = q - p
    quat = d.to_track_quat('-Z', 'Y')
    if roll:
        quat = quat @ Quaternion((0, 0, 1), math.radians(roll))
    return quat

def build_cameras(C, scene):
    cams = []
    for i, (t0, t1, cpath, tpath, l0, l1, shake, roll) in enumerate(SHOTS):
        cd = bpy.data.cameras.new('CAM%02d' % (i + 1))
        cd.clip_start, cd.clip_end = 0.02, 600
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.sensor_width = 36
        cam = bpy.data.objects.new('CAM%02d' % (i + 1), cd)
        scene.collection.objects.link(cam)
        cam.rotation_mode = 'QUATERNION'
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = 2.0 if max(l0, l1) >= 45 else 4.0
        f0, f1 = F(t0), F(t1)
        fr = list(range(f0 - 1, f1 + 2))
        LOC = [[], [], []]; ROT = [[], [], [], []]; LN = []; FD = []
        prev = None
        for f in fr:
            t = T(f)
            u = clamp((t - t0) / max(1e-6, (t1 - t0)))
            p = eval_path(cpath, u, t, C)
            q = eval_path(tpath, u, t, C)
            d = (q - p).length
            k = max(1.0, d * 0.25)
            # LOOP shot: drive its handheld shake with the HOOK's noise, time-shifted by the film length, so the last frame
            # is exactly the frame before frame 1 (no aim jump at the loop seam)
            ni, nt = (0, t - DURATION) if i == len(SHOTS) - 1 else (i, t)
            q2 = q + Vector((noise1(nt, ni * 7 + 1, (1.1, 2.7, 7.3)), noise1(nt, ni * 7 + 2, (1.3, 3.1, 6.7)),
                             0.7 * noise1(nt, ni * 7 + 3, (0.9, 2.3, 8.1)))) * shake * k
            # stomps & drop kick the camera
            kick = 0.0
            for st in STEP_TIMES + [DROP]:
                if 0 <= t - st < 0.25:
                    kick += (0.06 if st == DROP else 0.025) * math.exp(-(t - st) * 18) * math.sin((t - st) * 90)
            q2.z += kick * k
            qt = look_quat(p, q2, roll + 3 * kick * 20)
            if prev is not None and prev.dot(qt) < 0: qt.negate()
            prev = qt
            for j in range(3): LOC[j].append(p[j])
            for j in range(4): ROT[j].append(qt[j])
            LN.append(lerp(l0, l1, smoother(u)))
            FD.append(d)
        for j in range(3): write_keys(cam, 'location', j, fr, LOC[j])
        for j in range(4): write_keys(cam, 'rotation_quaternion', j, fr, ROT[j])
        write_keys(cd, 'lens', -1, fr, LN)
        write_keys(cd, 'dof.focus_distance', -1, fr, FD)
        fl = light('FILL%02d' % (i + 1), 'POINT', (0.4, 0.3, 0.1), 30, (0.6, 0.7, 1.0), 0.5)
        fl.parent = cam
        key_hide(fl, t0, t1)
        m = scene.timeline_markers.new('S%02d' % (i + 1), frame=f0)
        m.camera = cam
        cams.append((cam, t0, t1))
    scene.camera = cams[0][0]
    return cams

# ------------------------------------------------------------------ world / lights / compositor
def setup_world(scene):
    w = bpy.data.worlds.new('World'); scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.03, 0.045, 0.095, 1)
    bg.inputs[1].default_value = 1.0
    sky = light('sky_fill', 'AREA', (1.0, -5.0, 16.0), 7000.0, (0.55, 0.66, 1.0), 40.0); aim(sky, (1.0, -5.0, 0.0))
    moon = light('moonlight', 'SUN', (0, 0, 50), 2.2, (0.62, 0.72, 1.0))
    moon.rotation_euler = (math.radians(50), 0, math.radians(165))
    moon.data.angle = math.radians(2)
    # after the drop the world turns hotter: warm rim from the nether aura direction + red sky tint
    # LOOP shot (hard cut at 20.2 s) goes back to the cool pre-drop sky so the last frame matches frame 1
    fr = [1, F(DROP) - 1, F(DROP), F(20.2) - 1, F(20.2), NFRAMES]
    for i, (a, b) in enumerate(zip((0.03, 0.045, 0.095), (0.07, 0.025, 0.03))):
        write_keys(w.node_tree, 'nodes["Background"].inputs[0].default_value', i, fr, [a, a, b, b, a, a], 'CONSTANT')
    w.mist_settings.falloff = 'QUADRATIC'; w.mist_settings.start = 10; w.mist_settings.depth = 70

def setup_compositor(scene):
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    fog = nt.nodes.new('CompositorNodeRGB'); fog.outputs[0].default_value = (0.03, 0.045, 0.09, 1)
    mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.25
    mix = nt.nodes.new('CompositorNodeMixRGB')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 1.0; gl.size = 8; gl.mix = -0.6
    cb = nt.nodes.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.985, 1.0, 1.05); cb.gamma = (1.0, 1.0, 1.02); cb.gain = (1.06, 1.0, 0.93)     # EP3: cool shadows, warm highlights
    cc = nt.nodes.new('CompositorNodeColorCorrection')
    cc.master_saturation = 1.12; cc.master_contrast = 1.03
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.004
    out = nt.nodes.new('CompositorNodeComposite')
    L = nt.links
    L.new(rl.outputs['Mist'], mul.inputs[0])
    L.new(mul.outputs[0], mix.inputs[0]); L.new(rl.outputs['Image'], mix.inputs[1]); L.new(fog.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], gl.inputs['Image']); L.new(gl.outputs[0], cb.inputs['Image']); L.new(cb.outputs['Image'], cc.inputs['Image'])
    L.new(cc.outputs['Image'], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])

def setup_render(scene, opts):
    r = scene.render
    r.engine = 'CYCLES'
    cy = scene.cycles
    cy.device = 'CPU'
    q = {'qa': (1080, 1920, 16), 'preview': (540, 960, 32), 'draft': (360, 640, 16), 'full': (1080, 1920, 16), 'native': (1080, 1920, 16)}[opts.mode]
    r.resolution_x, r.resolution_y, cy.samples = q
    if opts.samples: cy.samples = opts.samples
    r.resolution_percentage = 100
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    for k_, v_ in (('denoising_input_passes', 'RGB_ALBEDO_NORMAL'), ('denoising_prefilter', 'ACCURATE')):
        try: setattr(cy, k_, v_)
        except Exception: pass
    try: cy.light_tree = True
    except Exception: pass
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2
    cy.volume_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.volume_step_rate = 4.0; cy.volume_max_steps = 64
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5
    r.fps = FPS
    r.use_persistent_data = True
    scene.frame_start, scene.frame_end = 1, NFRAMES
    scene.view_layers[0].use_pass_mist = True
    vs = scene.view_settings
    try:
        vs.view_transform = 'AgX'; vs.look = 'AgX - Base Contrast'
    except Exception:
        try: vs.view_transform = 'Filmic'; vs.look = 'Medium High Contrast'
        except Exception: pass
    vs.exposure = 1.25 + opts.exposure
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'


def hook_fx():
    """cold open: padlock slams shut on the cage, red Minecraft-style flash"""
    cx, cy = CAGE
    iron = MATS.get('iron_bar') or mat_block('lock_iron', (0.3, 0.3, 0.32), var=0.05, metallic=0.85)
    m = MB(); m.box(0, 0, -0.08, 0.06, 0.16, 0.18, iron); m.box(0, 0, 0.06, 0.04, 0.12, 0.1, iron)
    lock = m.build('padlock', loc=(cx + 0.2, cy - 0.5, 0.55))
    FF = lambda L: [(f - 1) * 2 + 1 if f < 660 else NFRAMES for f in L]        # v1 frame numbers (30 fps) -> 60 fps
    write_keys(lock, 'rotation_euler', 0, FF([1, 4, 6, 8, 10, 640, 646, 652, 660]), [math.radians(-70), math.radians(-60), 0.0, math.radians(8), 0.0, 0.0, math.radians(-85), math.radians(-66), math.radians(-70)])
    write_keys(lock, 'location', 2, FF([1, 5, 6, 8, 640, 646, 652, 660]), [0.75, 0.62, 0.55, 0.56, 0.56, 0.82, 0.74, 0.75])
    fl = light('lock_flash', 'POINT', (cx - 0.35, cy - 0.9, 0.7), 0, (1.0, 0.04, 0.03), 0.3)
    write_keys(fl.data, 'energy', -1, FF([1, 5, 6, 9, 13, 14, 17, 30, 644, 646, 650, 660]), [0, 0, 110, 0, 0, 50, 0, 0, 0, 90, 0, 0])

# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='preview')
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=1)
    ap.add_argument('--out', default='out')
    ap.add_argument('--volume', type=int, default=1)
    ap.add_argument('--frames', default='')
    ap.add_argument('--half', default='all')
    ap.add_argument('--samples', type=int, default=0)
    ap.add_argument('--exposure', type=float, default=0.0)
    opts = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build_set(opts)
    C = make_characters()
    build_cast(C)
    cat = Cat((CAGE[0], CAGE[1], 0.04), 180.0); cat.build(); cat.animate()
    stomp_fx(C)
    embers(C['ns'], DROP, 20.2)
    hook_fx()
    build_cameras(C, scene)
    setup_world(scene)
    scene.render.engine = 'CYCLES'
    scene.view_layers[0].use_pass_mist = True
    setup_compositor(scene)
    setup_render(scene, opts)
    os.makedirs(opts.out, exist_ok=True)
    outdir = os.path.abspath(opts.out)
    cam_objs = [bpy.data.objects['CAM%02d' % (i + 1)] for i in range(len(SHOTS))]
    starts = [(F(sh[0]), i) for i, sh in enumerate(SHOTS)]
    def cam_for(f):
        best = 0
        for f0, i in starts:
            if f0 <= f: best = i
        return cam_objs[best]
    def is_black(f): return any(a <= T(f) < b for a, b in BLACK)
    names = {}
    if opts.frames:
        allf = [int(x) for x in opts.frames.split(',')]
        mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'qa':
        for i, s in enumerate(SHOTS):
            a_, b_ = F(s[0]), min(NFRAMES, F(s[1]) - 1)
            for tag, f_ in (('a', a_), ('b', (a_ + b_) // 2), ('c', b_)): names[f_] = 'S%02d_%s' % (i + 1, tag)
        allf = sorted(names); mine = allf[opts.shard::opts.shards]
    elif opts.mode == 'preview':
        allf = []
        for s in SHOTS:
            allf += [F(s[0] + 0.15), F((s[0] + s[1]) / 2)]
        mine = allf[opts.shard::opts.shards]
    else:
        allf = [f for f in range(1, NFRAMES + 1) if not is_black(f)]
        if opts.half in ('0', '1'):
            h = len(allf) // 2
            allf = allf[:h] if opts.half == '0' else allf[h:]
        elif opts.half == '2':
            allf = [f for f in range(1, NFRAMES + 1) if is_black(f)]
        # contiguous chunks so each shard encodes one segment
        n = len(allf); a = n * opts.shard // opts.shards; b = n * (opts.shard + 1) // opts.shards
        mine = allf[a:b]
    print("SHARD", opts.shard, "frames", len(mine), mine[:2], mine[-2:], flush=True)
    import time
    for f in mine:
        t0 = time.time()
        scene.frame_set(f)
        scene.camera = cam_for(f)
        scene.render.filepath = os.path.join(outdir, ('f_%05d_%s.png' % (f, names[f])) if f in names else 'f_%05d.png' % f)
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, "%.1fs" % (time.time() - t0), flush=True)
    # missing / empty frame check for this shard
    bad = [f for f in mine if not any(n.startswith('f_%05d' % f) and os.path.getsize(os.path.join(outdir, n)) > 1024 for n in os.listdir(outdir))]
    print("CHECK shard", opts.shard, "expected", len(mine), "bad", bad, flush=True)
    if bad:
        raise SystemExit("missing/empty frames: %s" % bad)

main()
