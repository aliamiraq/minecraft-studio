# EP2 look-dev stills: detailed procedural pixel textures, rain, wet ground, blood splatter,
# original characters LILY, NOVA and the ROTWALKER zombie. 100% code (Blender bpy).
# Usage: blender -b -P ep2/lookdev.py -- --out out [--samples 64] [--only wide,lily,nova,zombie]
import bpy, math, random, sys, os, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--out', default='out'); ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--only', default='creature,creature_cu,creature_side')
opts = ap.parse_args(argv)

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
R = random.Random(7)
P = 1 / 16.0

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

# ------------------------------------------------------------ procedural 16px textures
def make_img(name, n, fn):
    img = bpy.data.images.new(name, n, n, alpha=True)
    px = []
    for y in range(n):
        for x in range(n):
            c = fn(x, y)
            px += [c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0]
    img.pixels = px
    return img

def shade(c, k): return tuple(min(1.0, v * k) for v in c)

def tex_noise(base, var=0.18, seed=1, dark=None, dark_p=0.0, light_p=0.0):
    rr = random.Random(seed)
    def f(x, y):
        k = 1 + rr.uniform(-var, var)
        if dark and rr.random() < dark_p: return shade(dark, rr.uniform(0.85, 1.1))
        if rr.random() < light_p: k *= 1.35
        return shade(base, k)
    return f

def tex_cobble(seed=3):
    rr = random.Random(seed); pts = [(rr.uniform(0, 16), rr.uniform(0, 16), rr.uniform(0.7, 1.25)) for _ in range(9)]
    def cell(x, y):
        best = []
        for (px_, py_, k) in pts:
            for ox in (-16, 0, 16):
                for oy in (-16, 0, 16):
                    best.append(((x + .5 - px_ - ox) ** 2 + (y + .5 - py_ - oy) ** 2, k))
        best.sort(); return best
    g = srgb('#7d7d7d')
    def f(x, y):
        b = cell(x, y)
        if b[1][0] - b[0][0] < 9: return shade(g, 0.38)
        return shade(g, b[0][1] * rr.uniform(0.9, 1.08))
    return f

def tex_planks(seed=5):
    rr = random.Random(seed); base = srgb('#9c7446')
    off = [rr.randint(0, 15) for _ in range(4)]
    def f(x, y):
        board = y // 4
        if y % 4 == 3: return shade(base, 0.45)
        if (x + off[board]) % 16 == 0: return shade(base, 0.55)
        return shade(base, rr.uniform(0.82, 1.08) * (0.92 if (x + y * 3) % 7 == 0 else 1))
    return f

def tex_grass(seed=8):
    rr = random.Random(seed); g = srgb('#3d6b2a')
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

def tex_splat(n=48, seed=1):
    rr = random.Random(seed); blobs = [(n / 2, n / 2, n * 0.22)]
    for _ in range(14):
        a = rr.uniform(0, 6.28); d = rr.uniform(n * 0.18, n * 0.46)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(1.0, 3.2)))
    for _ in range(5):
        a = rr.uniform(0, 6.28); d = rr.uniform(0, n * 0.2)
        blobs.append((n / 2 + d * math.cos(a), n / 2 + d * math.sin(a), rr.uniform(4, 7)))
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

def flat(name, col, rough=0.7, emit=0.0, metallic=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m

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
        me.polygons.foreach_set('material_index', self.mi)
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
    d = Vector(target) - ob.matrix_world.translation if ob.parent else Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def face(m, x0, x1, row, mat, rows=1, d=0.012, fy=0.254):
    """pixel on the head's front (+Y) face; head is 8x8 px, origin at neck"""
    m.box((x0 + x1) / 2 * P, fy, 0.5 - (row + rows / 2) * P, (x1 - x0) * P, d, rows * P, mat)

# ------------------------------------------------------------ humanoid (Minecraft proportions, slim arms option)
def humanoid(name, loc, rotz, M, pose, slim=False, extras=None):
    aw = 3 * P if slim else 4 * P
    root = empty(name, loc, rot=(0, 0, rotz))
    body = empty(name + '_body', (0, 0, 0.75), root, rot=(pose.get('lean', 0), 0, pose.get('twist', 0)))
    t = MB(); t.box(0, 0, 0.375, 0.5, 0.25, 0.75, M['torso']); tor = t.build(name + '_torso', body)
    parts = {'root': root, 'body': body, 'torso': t}
    for side in (-1, 1):
        lg = empty(name + '_leg%d' % side, (side * 0.125, 0, 0.75), root, rot=(pose.get('leg%d' % side, 0), 0, 0))
        m = MB(); m.box(0, 0, -0.32, 0.25, 0.25, 0.64, M['legs']); m.box(0, 0, -0.69, 0.252, 0.252, 0.12, M['shoes'])
        parts['legm%d' % side] = m; parts['leg%d' % side] = lg
        ar = empty(name + '_arm%d' % side, (side * (0.25 + aw / 2), 0, 0.65), body,
                   rot=pose.get('arm%d' % side, (0, 0, 0)))
        a = MB(); a.box(0, 0, -0.17, aw, 0.25, 0.4, M['sleeve']); a.box(0, 0, -0.52, aw - 0.002, 0.248, 0.3, M['hand'])
        parts['armm%d' % side] = a; parts['arm%d' % side] = ar
    hd = empty(name + '_head', (0, 0, 0.75), body, rot=pose.get('head', (0, 0, 0)))
    h = MB(); h.box(0, 0, 0.25, 0.5, 0.5, 0.5, M['skin'])
    parts['head'] = hd; parts['headm'] = h
    if extras: extras(parts)
    for k in list(parts):
        if k.startswith(('legm', 'armm')):
            parts[k].build(name + '_' + k, parts[k.replace('m', '', 1)])
    h.build(name + '_headmesh', hd)
    return parts

# ------------------------------------------------------------ materials
SKIN_L = mat_tex('lily_skin', tex_noise(srgb('#e8b896'), 0.05, 11, light_p=0.04), rough=0.55, bump=0.05)
SKIN_N = mat_tex('nova_skin', tex_noise(srgb('#b57a52'), 0.05, 12, light_p=0.04), rough=0.5, bump=0.05)
AUBURN = mat_tex('auburn', tex_noise(srgb('#8a3b18'), 0.2, 13, dark=srgb('#4a1d0a'), dark_p=0.2), rough=0.5, bump=0.35)
TEALBK = mat_tex('tealblack', tex_noise(srgb('#14302f'), 0.25, 14, dark=srgb('#060e0e'), dark_p=0.25, light_p=0.05), rough=0.45, bump=0.35)
HOODIE = mat_tex('hoodie', tex_noise(srgb('#118a85'), 0.1, 15, dark=srgb('#0b5c59'), dark_p=0.12), rough=0.9, bump=0.3)
PLAID = mat_tex('plaid', tex_plaid(srgb('#118a85'), srgb('#efe3c4')), rough=0.9, bump=0.25)
JEANS_G = mat_tex('jeans_grey', tex_jeans(srgb('#9aa3ad')), rough=0.85, bump=0.3)
BOOTS = mat_tex('boots', tex_noise(srgb('#5a3519'), 0.12, 16), rough=0.6, bump=0.3)
TANK = mat_tex('tank', tex_noise(srgb('#33363a'), 0.08, 17), rough=0.85, bump=0.2)
OLIVE = mat_tex('olive', tex_noise(srgb('#5b6331'), 0.14, 18, dark=srgb('#3a4020'), dark_p=0.15), rough=0.85, bump=0.35)
CARGO = mat_tex('cargo', tex_noise(srgb('#18181b'), 0.12, 19, light_p=0.03), rough=0.8, bump=0.3)
RED_HI = mat_tex('redhigh', lambda x, y: srgb('#f4f4f0') if y > 12 else shade(srgb('#b3141b'), R.uniform(0.9, 1.08)), rough=0.5, bump=0.2)
GLOVE = flat('glove', srgb('#0d0d0d'), 0.5)
SILVER = flat('silver', (0.75, 0.76, 0.78), 0.25, metallic=1.0)
CREAM = flat('cream', srgb('#efe3c4'), 0.7)
WHITE = flat('eyew', (0.85, 0.85, 0.85), 0.3)
PUPIL = flat('pupil', (0.01, 0.01, 0.01), 0.2)
GREEN_E = flat('green_e', srgb('#2f8f4e'), 0.25)
AMBER_E = flat('amber_e', srgb('#c98a1c'), 0.25)
FRECK = flat('freckle', srgb('#b07a55'), 0.6)
MOUTH = flat('mouthp', srgb('#9c4a44'), 0.5)
BROW_A = flat('brow_a', srgb('#5a240d'), 0.6)
BROW_N = flat('brow_n', srgb('#0a1414'), 0.6)
BLUEF = flat('cornflower', srgb('#3b6fe0'), 0.5); BERRY = flat('berry', srgb('#c0121c'), 0.25); TWIG = flat('twig', srgb('#4a2e14'), 0.8)
BLOOD = flat('blood', srgb('#7a0a0a'), 0.15); BLOOD_DK = flat('blood_dk', srgb('#3d0404'), 0.18)

# ------------------------------------------------------------ LILY (injured, clutching her side)
def lily_extras(p):
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.52, 0.52, 0.065, AUBURN)            # hair top
    h.box(0, -0.258, 0.27, 0.52, 0.02, 0.48, AUBURN)              # back
    for s in (-1, 1): h.box(s * 0.258, -0.06, 0.33, 0.02, 0.4, 0.34, AUBURN)
    face(h, -4, 4, 0, AUBURN); face(h, -4, 1, 1, AUBURN); face(h, -4, -3, 2, AUBURN, 2)
    for i in range(7):                                              # thick braid over right shoulder
        h.box(0.2 + 0.01 * i, 0.08 + 0.015 * i, 0.02 - i * 0.075, 0.13 - i * 0.006, 0.13, 0.075, AUBURN)
    h.box(0.27, 0.19, -0.5, 0.08, 0.08, 0.05, TWIG)
    for k, x in enumerate(range(-4, 4)):                             # twig crown with cornflowers + berries
        h.box((x + 0.5) * P, 0.25, 0.5 + 0.03, P, 0.04, 0.03, TWIG)
        if k % 2 == 0: h.box((x + 0.5) * P, 0.265, 0.5 + 0.055, P * 0.9, 0.03, P * 0.9, BLUEF)
        elif k % 3 == 1: h.box((x + 0.5) * P, 0.268, 0.5 + 0.045, P * 0.6, 0.03, P * 0.6, BERRY)
    face(h, -3, -2, 4, WHITE); face(h, -2, -1, 4, GREEN_E); face(h, 1, 2, 4, GREEN_E); face(h, 2, 3, 4, WHITE)
    face(h, -3, -1, 3, BROW_A); face(h, 1, 3, 3, BROW_A)
    face(h, -3, -2, 5, FRECK); face(h, 2, 3, 5, FRECK); face(h, -4, -3, 5, FRECK)
    face(h, -1, 1, 6, MOUTH)
    t = p['torso']                                                    # hood, drawstrings, kangaroo pocket, blood
    t.box(0, -0.15, 0.7, 0.44, 0.08, 0.12, HOODIE)
    for s in (-1, 1): t.box(s * 0.05, 0.13, 0.6, 0.02, 0.01, 0.16, CREAM)
    t.box(0, 0.131, 0.18, 0.3, 0.008, 0.14, flat('hood_dk', srgb('#0b5c59'), 0.9))
    for (x, z, w, hh, mt) in [(0.14, 0.28, 0.14, 0.18, BLOOD), (0.18, 0.18, 0.08, 0.1, BLOOD_DK), (0.1, 0.4, 0.06, 0.06, BLOOD),
                              (0.2, 0.08, 0.0625, 0.08, BLOOD)]:
        t.box(x, 0.13, z, w, 0.01, hh, mt)
    t.box(0.252, 0.02, 0.24, 0.01, 0.14, 0.2, BLOOD)
    for s in (-1, 1):                                                 # knee rips (skin showing)
        p['legm%d' % s].box(0, 0.126, -0.36, 0.12, 0.01, 0.08, SKIN_L)
    p['armm1'].box(0, 0.126, -0.5, 0.1, 0.01, 0.14, BLOOD)            # bloody forearm
    p['armm1'].box(0, 0, -0.69, 0.18, 0.25, 0.05, BLOOD_DK)

LILY_M = dict(torso=HOODIE, legs=JEANS_G, shoes=BOOTS, sleeve=PLAID, hand=SKIN_L, skin=SKIN_L)
lily = humanoid('lily', (-0.9, 0.2, 0), 200, LILY_M,
                dict(lean=12, twist=8, leg1=-18, **{'leg-1': 14}, arm1=(55, 0, 40), **{'arm-1': (-10, 0, -12)}, head=(-6, 10, -4)),
                slim=True, extras=lily_extras)

# ------------------------------------------------------------ NOVA (survivor with flashlight)
def nova_extras(p):
    h = p['headm']
    h.box(0, 0, 0.5 + 0.03, 0.52, 0.52, 0.065, TEALBK); h.box(0, -0.258, 0.3, 0.52, 0.02, 0.42, TEALBK)
    for s in (-1, 1):
        h.box(s * 0.258, -0.04, 0.36, 0.02, 0.44, 0.28, TEALBK)
        h.box(s * 0.16, -0.02, 0.62, 0.2, 0.2, 0.18, TEALBK)                 # space buns
        h.box(s * 0.16, -0.02, 0.72, 0.03, 0.26, 0.03, SILVER)               # silver pins
    face(h, -4, 4, 0, TEALBK); face(h, -4, -1, 1, TEALBK); face(h, 1, 4, 1, TEALBK); face(h, -1, 1, 1, TEALBK, 1)
    face(h, -3, -2, 4, WHITE); face(h, -2, -1, 4, AMBER_E); face(h, 1, 2, 4, AMBER_E); face(h, 2, 3, 4, WHITE)
    face(h, -3, -1, 3, BROW_N, d=0.016); face(h, 1, 3, 3, BROW_N, d=0.016)  # worried brows
    face(h, -3, -2, 2, BROW_N); face(h, 2, 3, 2, BROW_N)
    face(h, -1, 1, 6, flat('mouth_o', srgb('#3a1410'), 0.5))
    t = p['torso']                                                           # open olive jacket over tank
    for s in (-1, 1):
        t.box(s * 0.18, 0.0, 0.375, 0.15, 0.27, 0.76, OLIVE)
        t.box(s * 0.18, 0.138, 0.55, 0.09, 0.008, 0.08, flat('olive_dk', srgb('#3a4020'), 0.85))
    t.box(0, -0.13, 0.375, 0.5, 0.012, 0.76, OLIVE)
    t.box(0, 0.0, 0.0, 0.52, 0.27, 0.05, flat('belt', (0.03, 0.03, 0.03), 0.5)); t.box(0, 0.14, 0.0, 0.07, 0.01, 0.045, SILVER)
    t.box(0.2, 0.15, -0.03, 0.06, 0.06, 0.12, flat('torch', (0.08, 0.08, 0.09), 0.4, metallic=0.6))
    for s in (-1, 1):
        p['armm%d' % s].box(0, 0, -0.33, 3 * P + 0.01, 0.26, 0.06, OLIVE)   # rolled cuff
        p['armm%d' % s].box(0, 0, -0.62, 3 * P + 0.004, 0.252, 0.1, GLOVE)
        p['legm%d' % s].box(s * 0.128, 0, -0.32, 0.01, 0.14, 0.14, CARGO)    # side pockets
    p['armm1'].box(0, 0.08, -0.72, 0.06, 0.22, 0.06, flat('torch2', (0.1, 0.1, 0.11), 0.35, metallic=0.6))

NOVA_M = dict(torso=TANK, legs=CARGO, shoes=RED_HI, sleeve=OLIVE, hand=SKIN_N, skin=SKIN_N)
nova = humanoid('nova', (1.35, 2.6, 0), 195, NOVA_M,
                dict(lean=-6, arm1=(70, 0, 8), **{'arm-1': (30, 0, -20)}, head=(8, -6, 0), leg1=6, **{'leg-1': -4}),
                slim=True, extras=nova_extras)
# flashlight beam from her hand
bpy.context.view_layer.update()
beam = light('nova_torch', 'SPOT', (0, 0, 0), 60, (1.0, 0.92, 0.75), 0.03)
beam.parent = nova['arm1']; beam.location = (0, 0.2, -0.72); beam.rotation_euler = (math.radians(90), 0, 0)
beam.data.spot_size = math.radians(32); beam.data.spot_blend = 0.5

# ------------------------------------------------------------ ROTWALKER zombie (textured)
Z_SKIN = mat_tex('z_skin', tex_noise(srgb('#56663f'), 0.16, 21, dark=srgb('#2f3a22'), dark_p=0.22, light_p=0.05), rough=0.55, bump=0.45)
Z_SHIRT = mat_tex('z_shirt', tex_noise(srgb('#7c3a1d'), 0.2, 22, dark=srgb('#331509'), dark_p=0.2), rough=0.9, bump=0.4)
Z_PANTS = mat_tex('z_pants', tex_jeans(srgb('#2a2c38'), 23), rough=0.9, bump=0.35)
HOLE = flat('hole', (0.008, 0.006, 0.005), 1.0); BONE = flat('bone', srgb('#d8d2bc'), 0.5)
EYE_Y = flat('z_eye', (1.0, 0.82, 0.15), 0.3, emit=30)
def z_extras(p):
    h = p['headm']
    face(h, -3, -1, 4, HOLE); face(h, -3, -2, 3, flat('z_dk', srgb('#2f3a22'), 0.7)); face(h, 1, 3, 4, EYE_Y)
    face(h, 1, 4, 3, flat('z_dk', srgb('#2f3a22'), 0.7)); face(h, -1, 1, 5, flat('z_dk', srgb('#2f3a22'), 0.7))
    face(h, -3, 3, 6, HOLE); face(h, -2, -1, 6, BONE); face(h, 1, 2, 6, BONE)
    face(h, -2, 3, 7, BLOOD, d=0.016); face(h, -1, 0, 8, BLOOD, d=0.016); face(h, 2, 3, 2, BLOOD, d=0.014)
    t = p['torso']
    for (x, z, w, hh, mt) in [(-0.12, 0.55, 0.12, 0.12, HOLE), (0.04, 0.62, 0.18, 0.08, BLOOD), (0.08, 0.5, P, 0.16, BLOOD),
                              (0.08, 0.38, P, 0.08, BLOOD_DK), (-0.16, 0.1, 0.14, 0.06, Z_SKIN)]:
        t.box(x, 0.13, z, w, 0.01, hh, mt)
    for s in (-1, 1):
        p['armm%d' % s].box(0, 0, -0.68, 0.256, 0.256, 0.05, BLOOD)
        p['armm%d' % s].box(0, 0.128, -0.58, 0.07, 0.01, 0.12, BLOOD)
    p['armm1'].box(0.129, 0.0, -0.35, 0.01, 0.12, 0.12, BONE)
Z_M = dict(torso=Z_SHIRT, legs=Z_PANTS, shoes=flat('z_shoe', (0.05, 0.05, 0.05)), sleeve=Z_SHIRT, hand=Z_SKIN, skin=Z_SKIN)
zom = humanoid('zombie', (-0.2, 4.2, 0), 186, Z_M,
               dict(lean=8, arm1=(88, 0, -4), **{'arm-1': (80, 0, 6)}, head=(-8, 10, -6), leg1=12, **{'leg-1': -8}),
               slim=False, extras=z_extras)
zl = light('z_eyeglow', 'POINT', (0.1, 0.4, 0.22), 3, (1.0, 0.8, 0.2), 0.05); zl.parent = zom['head']

# ------------------------------------------------------------ set
GRASS = mat_tex('grass', tex_grass(), rough=0.28, bump=0.3)       # wet
DIRT = mat_tex('dirt', tex_noise(srgb('#5a3f28'), 0.2, 31), rough=0.35, bump=0.35)
COBBLE = mat_tex('cobble', tex_cobble(), rough=0.3, bump=0.6)
MOSSY = mat_tex('mossy', lambda x, y: srgb('#3f5a2a') if R.random() < 0.35 else shade(srgb('#7d7d7d'), R.uniform(0.6, 1.0)), rough=0.35, bump=0.5)
PLANK = mat_tex('plank', tex_planks(), rough=0.55, bump=0.35)
LOG = mat_tex('log', tex_noise(srgb('#4a3520'), 0.2, 33, dark=srgb('#2a1d10'), dark_p=0.3), rough=0.6, bump=0.5)
LEAF = mat_tex('leaf', tex_noise(srgb('#1f3a18'), 0.3, 34, dark=srgb('#0c180a'), dark_p=0.35), rough=0.5, bump=0.4)
GLASS_W = flat('window_glow', srgb('#ffb45a'), 0.4, emit=6)
mb = MB()
for x in range(-10, 11):
    for y in range(-6, 22):
        path = abs(x + 0.4) < 1.2 and y < 6
        mb.box(x, y, -0.5, 1, 1, 1, COBBLE if path else (DIRT if R.random() < 0.08 else GRASS))
for x in range(-7, 6):                                   # broken cobble wall behind
    if x in (-1, 0): continue
    hgt = 2 if x % 3 else 1
    for z in range(hgt): mb.box(x + 0.5, 5.5, 0.5 + z, 1, 1, 1, MOSSY if R.random() < 0.4 else COBBLE)
for x in range(2, 7):                                     # plank house on the right
    for z in range(4): mb.box(x + 0.5, 3.5, 0.5 + z, 1, 1, 1, PLANK)
mb.box(2.5, 3.0, 2.2, 0.1, 0.02, 0.1, PLANK)
mb.box(4.0, 2.99, 2.0, 1.2, 0.02, 0.9, GLASS_W)           # lit window
for (x, y, hh) in [(-5, 9, 7), (5, 11, 6), (-8, 14, 8), (1, 16, 9), (8, 18, 7)]:
    for z in range(hh): mb.box(x, y, 0.5 + z, 1, 1, 1, LOG)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1): mb.box(x + dx, y + dy, 0.5 + hh, 1, 1, 1, LEAF)
    mb.box(x, y, 1.5 + hh, 1, 1, 1, LEAF)
mb.build('set')
wl = light('window_light', 'AREA', (4.0, 2.6, 2.0), 40, (1.0, 0.6, 0.25), 1.0); wl.rotation_euler = (math.radians(90), 0, 0)

# blood splatter decals + drip trail (blocky, stylized)
def decal(loc, size, seed, rotz=0.0):
    img = make_img('splat%d' % seed, 48, tex_splat(48, seed))
    m = bpy.data.materials.new('splat%d' % seed); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Closest'
    nt.links.new(it.outputs['Color'], b.inputs['Base Color']); nt.links.new(it.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.1
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=(0, 0, rotz))
    ob = bpy.context.active_object; ob.data.materials.append(m); return ob
decal((-0.8, -0.2, 0.004), 1.4, 1, 0.3); decal((-0.6, 1.2, 0.004), 0.9, 2, 1.1); decal((-0.3, 2.4, 0.004), 0.7, 3, 2.0)
decal((-0.2, 3.7, 0.004), 1.1, 4, 0.7)
dr = MB()
for i in range(40):
    t_ = i / 40; x = lerp = (-0.9) + (-0.2 + 0.9) * t_; y = -0.2 + 4.2 * t_
    if R.random() < 0.7: dr.box(round((x + R.uniform(-0.2, 0.2)) / P) * P, round(y / P) * P, 0.006, P, P, 0.01, BLOOD if i % 3 else BLOOD_DK)
dr.build('drops')

# rain: thin glowing streaks in front of the camera
RAIN = bpy.data.materials.new('rain'); RAIN.use_nodes = True; rb = RAIN.node_tree.nodes['Principled BSDF']
rb.inputs['Base Color'].default_value = (0.6, 0.75, 1.0, 1); rb.inputs['Emission Color'].default_value = (0.55, 0.7, 1.0, 1)
rb.inputs['Emission Strength'].default_value = 0.25; rb.inputs['Alpha'].default_value = 0.22; rb.inputs['Roughness'].default_value = 0.1
rn = MB()
for i in range(2600):
    rn.box(R.uniform(-5, 5), R.uniform(-4, 9), R.uniform(0, 6), 0.0045, 0.0045, R.uniform(0.15, 0.32), RAIN)
rn.build('rain')
ripple = MB()
for i in range(180):
    ripple.box(R.uniform(-4, 4), R.uniform(-3, 6), 0.002, P, P, 0.003, flat('splash', (0.7, 0.8, 1.0), 0.1, emit=0.6))
ripple.build('splashes')


# ------------------------------------------------------------ GRINNER (smooth skeletal crawler, our own code model)
# Inspired by "SCP-096" by Dr Dan, SCP Wiki (https://scpwiki.com/scp-096), CC BY-SA 3.0 - credit in video description.
def skin_mat():
    m = bpy.data.materials.new('g_skin'); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; L_ = nt.links
    bs = N_['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.48
    tc = N_.new('ShaderNodeTexCoord'); nz = N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 6
    cr_ = N_.new('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].color = (*srgb('#6b5a24'), 1); cr_.color_ramp.elements[1].color = (*srgb('#ad9a4e'), 1)
    cr_.color_ramp.elements[0].position = 0.35; cr_.color_ramp.elements[1].position = 0.65
    bp = N_.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12
    L_.new(tc.outputs['Object'], nz.inputs['Vector']); L_.new(nz.outputs['Fac'], cr_.inputs['Fac']); L_.new(cr_.outputs['Color'], bs.inputs['Base Color'])
    L_.new(nz.outputs['Fac'], bp.inputs['Height']); L_.new(bp.outputs['Normal'], bs.inputs['Normal']); return m
C_BONE = skin_mat()
C_LIP = flat('g_lip', srgb('#5a0a0c'), 0.35)
C_TOOTH = flat('g_tooth', srgb('#d9cfb0'), 0.35)
C_WHITE = flat('g_white', srgb('#f2f0ea'), 0.3)
C_PUP = flat('g_pupil', srgb('#000000'), 0.2)
def _fin(ob, mat, smooth=True):
    ob.data.materials.append(mat)
    if smooth:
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
X0 = 0.55
def mx(p): return (2 * X0 - p[0], p[1], p[2])
# low crawl: torso nearly flat, shoulders hunched, long neck thrust forward
HIP, SHO = (X0, 1.45, 0.5), (X0, 0.6, 0.6)
cyl('g_spine', HIP, SHO, 0.06, C_BONE, r2=0.06)
ball('g_chest', (X0, 0.8, 0.6), 0.19, C_BONE, sc=(1.1, 1.55, 0.72))
ball('g_waist', (X0, 1.08, 0.53), 0.13, C_BONE, sc=(0.9, 1.6, 0.62))
ball('g_belly', (X0, 1.28, 0.5), 0.12, C_BONE, sc=(1.0, 1.3, 0.62))
ball('g_pelvis', (X0, HIP[1], HIP[2]), 0.13, C_BONE, sc=(1.2, 0.95, 0.75))
for sx in (-1, 1):
    ball('g_blade%d' % sx, (X0 + sx * 0.11, 0.76, 0.72), 0.09, C_BONE, sc=(0.85, 1.3, 0.5))   # shoulder blades
    ball('g_shld%d' % sx, (X0 + sx * 0.2, 0.64, 0.66), 0.075, C_BONE, sc=(1, 1.1, 0.9))
    cyl('g_clav%d' % sx, (X0, 0.55, 0.62), (X0 + sx * 0.18, 0.6, 0.66), 0.02, C_BONE)
for i in range(6):                                          # ribs showing on the sides
    y = 0.7 + i * 0.07
    for sx in (-1, 1): cyl('g_rib%d%d' % (i, sx), (X0 + sx * 0.17, y, 0.66), (X0 + sx * 0.2, y + 0.02, 0.52), 0.014, C_BONE)
cyl('g_neck', (X0, 0.6, 0.66), (X0, 0.14, 0.73), 0.034, C_BONE, r2=0.03)
ball('g_adam', (X0, 0.3, 0.66), 0.025, C_BONE)
# bald skull, slightly long at the back
HC = Vector((X0, 0.06, 0.78)); R = 0.14
ball('g_skull', HC + Vector((0, 0.035, 0.015)), R, C_BONE, sc=(0.93, 1.18, 1.02), seg=40)
ball('g_brow', HC + Vector((0, -0.095, 0.055)), 0.07, C_BONE, sc=(1.25, 0.5, 0.4))
for sx in (-1, 1): ball('g_cheek%d' % sx, HC + Vector((sx * 0.075, -0.09, -0.035)), 0.042, C_BONE, sc=(1, 0.75, 1.05))
ball('g_jaw', HC + Vector((0, -0.055, -0.085)), 0.1, C_BONE, sc=(1.02, 0.95, 0.68))
for sx in (-1, 1):                                       # boxy bulging eyes, pupils glancing to its right
    e = HC + Vector((sx * 0.05, -0.138, 0.035))
    tbox('g_eyew%d' % sx, e, (0.052, 0.026, 0.07), 0, C_WHITE)
    tbox('g_eyep%d' % sx, e + Vector((-0.013, -0.011, -0.004)), (0.02, 0.008, 0.034), 0, C_PUP)
# clenched grin: narrow, uneven, yellowed teeth over dark gums, corners pulled up to the cheeks
rnd = random.Random(96); N = 27
TC = [flat('g_t%d' % i, srgb(c), 0.35) for i, c in enumerate(('#d8cda8', '#cbbd8f', '#e2d9bb', '#b9a877'))]
for i in range(N):
    ang = math.radians(-66 + 132 * i / (N - 1)); k = (i - (N - 1) / 2) / ((N - 1) / 2)
    rr = 0.136; cx = HC.x + math.sin(ang) * rr * 0.92; cy = HC.y - 0.028 - math.cos(ang) * rr; cz = HC.z - 0.072 + 0.042 * k * k
    tbox('g_gum%d' % i, (cx, cy + 0.006, cz), (0.018, 0.012, 0.07 - 0.02 * abs(k)), -ang, C_LIP)
    for row, dz in (('u', 1), ('l', -1)):
        h = rnd.uniform(0.018, 0.028) * (1 - 0.35 * abs(k)); w = rnd.uniform(0.009, 0.0125)
        tb = tbox('g_t%s%d' % (row, i), (cx + rnd.uniform(-0.002, 0.002), cy - 0.003 + rnd.uniform(-0.002, 0.002), cz + dz * (0.004 + h / 2)), (w, 0.009, h), -ang + rnd.uniform(-0.15, 0.15), rnd.choice(TC))
        tb.rotation_euler.y = rnd.uniform(-0.12, 0.12)
for sx in (-1, 1):                                       # smile creases
    cyl('g_crease%d' % sx, HC + Vector((sx * 0.12, -0.085, -0.06)), HC + Vector((sx * 0.105, -0.1, -0.005)), 0.007, C_LIP)
def limb(tag, pts, r):
    for i in range(len(pts) - 1): cyl('g_%s%d' % (tag, i), pts[i], pts[i + 1], r * (1 - 0.25 * i), C_BONE)
    for p_ in pts[1:-1]: ball('g_%sj' % tag, p_, r * 1.08, C_BONE, seg=12)
ARM = [(X0 - 0.19, 0.62, 0.64), (X0 - 0.6, 0.3, 0.42), (X0 - 0.82, -0.5, 0.03)]
LEG = [(X0 - 0.11, 1.45, 0.48), (X0 - 0.65, 1.2, 0.4), (X0 - 0.8, 0.65, 0.03)]
for side, f in (('L', lambda p: p), ('R', mx)):
    a_ = [f(p) for p in ARM]; l_ = [f(p) for p in LEG]
    limb('arm' + side, a_, 0.04); limb('leg' + side, l_, 0.048)
    h_ = Vector(a_[-1]); d = (h_ - Vector(a_[-2])).normalized(); d.z = 0; d.normalize()
    ball('g_palm' + side, h_, 0.04, C_BONE, sc=(1.1, 1.4, 0.4), seg=12)
    side_v = Vector((-d.y, d.x, 0))
    for k in range(4):                                     # long pointed fingers
        o = side_v * (-0.045 + k * 0.03); mid = h_ + d * 0.12 + o * 1.4; tip = h_ + d * 0.25 + o * 1.8
        mid.z = 0.025; tip.z = 0.008
        cyl('g_f%s%da' % (side, k), h_ + o * 0.5, mid, 0.01, C_BONE); cyl('g_f%s%db' % (side, k), mid, tip, 0.008, C_BONE, r2=0.001)
    ft = Vector(l_[-1]); df = (ft - Vector(l_[-2])).normalized(); df.z = 0; df.normalize()
    cyl('g_foot' + side, ft, ft + df * 0.22 + Vector((0, 0, -0.02)), 0.03, C_BONE, r2=0.004)
bm = MB(); h_ = mx(ARM[-1]); bm.box(h_[0], h_[1] - 0.12, 0.02, 0.12, 0.1, 0.02, BLOOD); bm.build('g_blood')

# ------------------------------------------------------------ world / light / render (crushed blacks, cyan rim)
w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.012, 0.03, 1)
moon = light('moon', 'SUN', (0, 0, 30), 1.2, (0.55, 0.72, 1.0)); moon.rotation_euler = (math.radians(55), 0, math.radians(200))
rim = light('rim', 'AREA', (0.5, 6.5, 3.5), 260, (0.25, 0.85, 1.0), 3.0); aim(rim, (0, 2, 1))
key = light('key', 'AREA', (-2.4, -2.6, 1.6), 140, (0.9, 0.55, 0.35), 1.2); aim(key, (-0.5, 1, 1.2))
fill = light('fill', 'AREA', (1.5, -3.5, 2.2), 90, (0.6, 0.7, 1.0), 2.5); aim(fill, (0, 1.5, 1.4))
r = scene.render; r.engine = 'CYCLES'; scene.cycles.device = 'CPU'
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 50
scene.cycles.samples = opts.samples; scene.cycles.use_denoising = True; scene.cycles.max_bounces = 4
try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - High Contrast'
except Exception: pass
scene.view_settings.exposure = 0.7

def shot(name, loc, target, lens, fstop=2.8, roll=0.0):
    if name not in opts.only.split(','): return
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.dof.use_dof = True
    cd.dof.focus_distance = (Vector(loc) - Vector(target)).length; cd.dof.aperture_fstop = fstop
    c = bpy.data.objects.new(name, cd); scene.collection.objects.link(c); c.location = loc; aim(c, target)
    c.rotation_euler.rotate_axis('Z', math.radians(roll))
    scene.camera = c; os.makedirs(opts.out, exist_ok=True)
    r.filepath = os.path.join(opts.out, 'ld_' + name + '.png'); bpy.ops.render.render(write_still=True)

shot('creature', (1.35, -1.5, 0.28), (0.55, 0.45, 0.5), 26, 4.0, -4)
shot('creature_cu', (0.85, -0.7, 0.72), (0.55, 0.06, 0.75), 55, 2.8, 3)
shot('creature_side', (-1.1, 0.2, 0.5), (0.55, 0.55, 0.55), 30, 4.0, 2)
shot('wide', (-0.3, -4.6, 0.7), (0.0, 2.0, 1.1), 24, 4.0, -3)
shot('lily', (-0.6, -1.9, 1.55), (-0.88, 0.12, 1.5), 45, 2.0, 2)
shot('nova', (1.0, 0.5, 1.6), (1.33, 2.55, 1.55), 45, 2.0, -2)
shot('zombie', (0.1, 2.0, 1.6), (-0.2, 4.1, 1.55), 45, 2.0, 3)
