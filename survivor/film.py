# THE LAST SURVIVOR - procedural Minecraft-style short, built 100% in code with Blender (bpy).
# Usage: blender -b -P survivor/film.py -- --mode preview|draft|full --shard 0 --shards 30 --out out
import bpy, math, random, sys, os, argparse
from mathutils import Vector

FPS = 30
DURATION = 135.0
NFRAMES = int(DURATION * FPS)
BLACK = [(73.0, 75.0), (132.5, 135.0)]  # filled in post

def F(t):  # seconds -> frame (1-based)
    return int(round(t * FPS)) + 1

def T(f):
    return (f - 1) / FPS

# ------------------------------------------------------------------ math helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)

def ease(x, mode):
    x = clamp(x)
    if mode == 'e': return smoother(x)
    if mode == 'l': return x
    if mode == 'i': return x * x
    if mode == 'o': return 1 - (1 - x) * (1 - x)
    if mode == 'h': return 0.0
    return smoother(x)

def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))
    return a + (b - a) * k

class Track:
    """keys: list of (t, value, mode) ; mode = easing of segment starting at this key"""
    def __init__(self, keys):
        self.k = sorted(keys, key=lambda x: x[0])
    def __call__(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1]
        if t >= k[-1][0]: return k[-1][1]
        for i in range(len(k) - 1):
            t0, v0, m = k[i][0], k[i][1], (k[i][2] if len(k[i]) > 2 else 'e')
            t1, v1 = k[i + 1][0], k[i + 1][1]
            if t0 <= t <= t1:
                if t1 == t0: return v1
                return lerp(v0, v1, ease((t - t0) / (t1 - t0), m))
        return k[-1][1]

def interp(x, xs, ys):
    if x <= xs[0]: return ys[0]
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[-1]

def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

def noise1(t, seed, freqs=(1.3, 2.9, 6.1)):
    r = random.Random(seed)
    s = 0.0
    for i, fq in enumerate(freqs):
        s += math.sin(t * fq * 2 * math.pi + r.random() * 6.28) / (i + 1)
    return s / 1.8

# ------------------------------------------------------------------ keyframe writer
_INTERP = {'CONSTANT': 'CONSTANT', 'LINEAR': 'LINEAR'}

def write_keys(idblock, path, index, frames, values, interp='LINEAR'):
    ad = idblock.animation_data or idblock.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(idblock.name + "_act")
    act = ad.action
    index = max(0, index)
    fc = act.fcurves.find(path, index=index)
    if fc is None:
        fc = act.fcurves.new(path, index=index)
    n = len(frames)
    if n == 0: return
    kp = fc.keyframe_points
    kp.add(n)
    co = []
    for f, v in zip(frames, values):
        co += [float(f), float(v)]
    kp.foreach_set('co', co)
    for p in kp:
        p.interpolation = interp
    fc.update()

def key_hide(obj, t_on, t_off):
    """visible only inside [t_on, t_off)"""
    fr, vals = [1], [1.0]
    if t_on > 0:
        fr.append(F(t_on)); vals.append(0.0)
    else:
        vals[0] = 0.0
    if t_off < DURATION:
        fr.append(F(t_off)); vals.append(1.0)
    write_keys(obj, 'hide_render', -1, fr, vals, 'CONSTANT')

def key_hide_tree(root, t_on, t_off):
    stack = [root]
    while stack:
        o = stack.pop()
        if o.type in ('MESH', 'LIGHT'):
            key_hide(o, t_on, t_off)
        stack += list(o.children)

# ------------------------------------------------------------------ materials
MATS = {}

def mat_block(name, color, var=0.14, px=16, rough=0.85, emit=None, strength=0.0, metallic=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'
    vm.inputs[1].default_value = (px, px, px)
    fl = nt.nodes.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1 - var
    mr.inputs['To Max'].default_value = 1 + var
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.0
    mix.inputs[6].default_value = (*color, 1)
    L = nt.links
    L.new(tc.outputs['Object'], vm.inputs[0])
    L.new(vm.outputs[0], fl.inputs[0])
    L.new(fl.outputs[0], wn.inputs['Vector'])
    L.new(wn.outputs['Value'], mr.inputs['Value'])
    L.new(mr.outputs['Result'], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    MATS[name] = m
    return m

def mat_emit(name, color, strength):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'EM'
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    MATS[name] = m
    return m

def mat_portal():
    m = bpy.data.materials.new('portal')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.name = 'NZ'
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 2.2
    nz.inputs['Detail'].default_value = 6
    nz.inputs['Distortion'].default_value = 1.5
    cr = nt.nodes.new('ShaderNodeValToRGB')
    e = cr.color_ramp.elements
    e[0].position = 0.3; e[0].color = (0.10, 0.01, 0.30, 1)
    e[1].position = 0.75; e[1].color = (0.85, 0.45, 1.0, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'EM'
    em.inputs['Strength'].default_value = 4
    L = nt.links
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    L.new(cr.outputs['Color'], em.inputs['Color'])
    L.new(em.outputs[0], out.inputs['Surface'])
    return m

def mat_volume(name, color, density):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    v = nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = (*color, 1)
    v.inputs['Density'].default_value = density
    v.inputs['Anisotropy'].default_value = 0.45
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    return m

# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(self):
        self.v, self.f, self.mi = [], [], []
        self.mats = []
    def mat(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def box(self, cx, cy, cz, sx, sy, sz, m):
        i = self.mat(m)
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        b = len(self.v)
        for dx, dy, dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)):
            self.v.append((cx + dx * hx, cy + dy * hy, cz + dz * hz))
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.f.append(tuple(b + j for j in q)); self.mi.append(i)
    def build(self, name, parent=None, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        if parent: ob.parent = parent
        return ob

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent: e.parent = parent
    return e

def light(name, kind, loc, energy, color=(1, 1, 1), size=0.2, rot=None, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    try: ob.visible_camera = False
    except Exception: pass
    if rot: ob.rotation_euler = [math.radians(a) for a in rot]
    return ob

def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ characters
PAL = {
    'steve': dict(skin=srgb('#d29c72'), shirt=srgb('#0891b2'), pants=srgb('#1e3a8a'), hair=srgb('#3f2818'),
                  eye=(0.85, 0.85, 0.88), iris=(0.18, 0.12, 0.55), mouth=(0.28, 0.15, 0.09), nose=(0.42, 0.24, 0.15),
                  shoes=(0.18, 0.18, 0.2), emissive_eyes=None),
    'zombie': dict(skin=srgb('#3f6212'), shirt=srgb('#0f766e'), pants=(0.12, 0.12, 0.42), hair=None,
                   eye=None, iris=None, mouth=(0.08, 0.16, 0.03), nose=(0.12, 0.25, 0.05),
                   shoes=(0.15, 0.15, 0.2), emissive_eyes=(1.0, 0.0, 0.0)),
    'evil': dict(skin=srgb('#7f1d1d'), shirt=srgb('#090d16'), pants=(0.02, 0.02, 0.04), hair=(0.02, 0.01, 0.01),
                 eye=None, iris=None, mouth=(0.12, 0.02, 0.02), nose=(0.2, 0.04, 0.04),
                 shoes=(0.02, 0.02, 0.03), emissive_eyes=(1.0, 0.12, 0.12)),
}

POSES = {
    'kneel': dict(hipz=-0.55, legR_x=88, legL_x=-72, lean=14, armL_x=35, armR_x=35, headp=-38),
    'crouch': dict(hipz=-0.38, legR_x=40, legL_x=30, lean=28, armL_x=-25, armR_x=-25, out=28, headp=10),
    'flinch': dict(lean=-14, armL_x=55, armR_x=55, out=18, headp=8),
    'shout': dict(lean=-10, armL_x=40, armR_x=40, out=75, headp=18),
    'push': dict(armR_x=85, lean=6),
    'brace': dict(armL_x=105, armR_x=95, out=8, lean=-12, headp=-8),
    'pulled': dict(lean=-28, armL_x=-40, armR_x=-40, out=35, legL_x=25, legR_x=10, hipz=-0.1),
    'fall': dict(lean=-35, armL_x=165, armR_x=150, out=40, legL_x=35, legR_x=-20, headp=25),
    'roar': dict(armL_x=140, armR_x=140, out=35, lean=-18, headp=28),
    'slam': dict(armL_x=-15, armR_x=-15, lean=38, headp=-25, hipz=-0.25),
    'swipe': dict(armR_x=20, out=75, lean=8),
    'peer': dict(lean=48, headp=-50, armL_x=60, armR_x=60),
    'scared': dict(lean=-6, armL_x=20, armR_x=20, out=10),
}
CHANNELS = ['hipz', 'lean', 'tilt', 'armL_x', 'armR_x', 'out', 'legL_x', 'legR_x', 'headp']

class Char:
    def __init__(self, name, kind, scale, t_on, t_off, path, heading, head=None, poses=None, idle=True):
        self.name, self.kind, self.scale = name, kind, scale
        self.t_on, self.t_off = t_on, t_off
        self.path = Track(path)
        self.heading = Track(heading)          # degrees
        self.head = Track(head or [(0, (0.0, 0.0, 0.0))])   # yaw, pitch, roll deg
        self.poses = poses or []               # (t0, t1, name, fade_in, fade_out)
        self.idle = idle
        self._pre()

    def _pre(self):
        f0, f1 = max(1, F(self.t_on) - 2), min(NFRAMES, F(self.t_off) + 2)
        self.frames = list(range(f0, f1 + 1))
        self.dist = {}
        d = 0.0
        prev = None
        for f in self.frames:
            p = self.path(T(f))
            if prev is not None:
                d += math.hypot(p[0] - prev[0], p[1] - prev[1])
            self.dist[f] = d
            prev = p

    def pos(self, t): return self.path(t)
    def hrad(self, t): return math.radians(self.heading(t))

    def speed(self, t):
        a, b = self.path(t - 0.5 / FPS), self.path(t + 0.5 / FPS)
        return math.hypot(b[0] - a[0], b[1] - a[1]) * FPS

    def pose_w(self, t):
        out = {}
        for (t0, t1, name, fi, fo) in self.poses:
            if t < t0 - 0.0001 or t > t1 + fo: continue
            w = smoother((t - t0) / fi) if fi > 0 else (1.0 if t >= t0 else 0.0)
            if t > t1: w *= 1 - smoother((t - t1) / fo) if fo > 0 else 0.0
            out[name] = max(out.get(name, 0.0), w)
        return out

    def hipdrop(self, t):
        d = 0.0
        for name, w in self.pose_w(t).items():
            d += POSES[name].get('hipz', 0.0) * w
        return d

    def local(self, t, lx, ly, z):
        p = self.pos(t); h = self.hrad(t)
        return (p[0] + lx * math.cos(h) - ly * math.sin(h), p[1] + lx * math.sin(h) + ly * math.cos(h), p[2] + z)

    def head_world(self, t, lx=0.0, ly=0.0, dz=0.0):
        s = self.scale
        return self.local(t, lx, ly, s * (1.75 + self.hipdrop(t)) + dz)

    def channels(self, f):
        t = T(f)
        s = self.scale
        sp = self.speed(t) / s
        ph = self.dist.get(f, 0.0) / s
        stride = 1.3 + 0.25 * min(sp, 6)
        phase = ph / stride * 2 * math.pi
        c = dict.fromkeys(CHANNELS, 0.0)
        if self.kind == 'zombie':
            amp = interp(sp, [0, 0.4, 1.2, 2.5], [0, 16, 28, 36])
            c['legL_x'] = amp * math.sin(phase); c['legR_x'] = -amp * math.sin(phase)
            c['armL_x'] = 85 + 8 * math.sin(phase + 0.6); c['armR_x'] = 80 - 8 * math.sin(phase)
            c['tilt'] = (amp / 36) * 8 * math.sin(phase)
            c['hipz'] = -(amp / 36) * 0.09 * abs(math.cos(phase))
            c['lean'] = 6 + sp * 3
            c['headp'] = -4 + 3 * math.sin(t * 1.7)
        else:
            amp = 0.0 if sp < 0.05 else interp(sp, [0, 0.6, 1.5, 3, 6], [0, 18, 32, 48, 64])
            c['legL_x'] = amp * math.sin(phase); c['legR_x'] = -amp * math.sin(phase)
            c['armL_x'] = -0.9 * amp * math.sin(phase); c['armR_x'] = 0.9 * amp * math.sin(phase)
            c['hipz'] = -(amp / 64) * 0.07 * (0.5 - 0.5 * math.cos(2 * phase))
            c['lean'] = sp * 2.0
            if self.idle:
                br = math.sin(2 * math.pi * t / 3.2)
                c['hipz'] += 0.004 * br
                c['out'] = 2.0 + 1.5 * br
        for name, w in self.pose_w(t).items():
            for k, v in POSES[name].items():
                if k == 'hipz': c[k] += v * w
                else: c[k] = lerp(c[k], v, w)
        return c

def build_char(ch):
    p = PAL[ch.kind]
    M = lambda n, col, **kw: mat_block(f"{ch.kind}_{n}", col, **kw)
    skin, shirt, pants, shoes = M('skin', p['skin'], var=0.1), M('shirt', p['shirt'], var=0.12), M('pants', p['pants']), M('shoes', p['shoes'])
    root = empty(ch.name + "_root")
    root.scale = (ch.scale,) * 3
    body = empty(ch.name + "_body", (0, 0, 0.75), root)
    legL = empty(ch.name + "_legL", (-0.125, 0, 0.75), root)
    legR = empty(ch.name + "_legR", (0.125, 0, 0.75), root)
    armL = empty(ch.name + "_armL", (-0.375, 0, 0.65), body)
    armR = empty(ch.name + "_armR", (0.375, 0, 0.65), body)
    head = empty(ch.name + "_head", (0, 0, 0.75), body)
    m = MB(); m.box(0, 0, 0.375, 0.5, 0.25, 0.75, shirt); m.build(ch.name + "_torso", body)
    for side, piv in ((-1, legL), (1, legR)):
        m = MB(); m.box(0, 0, -0.32, 0.25, 0.25, 0.64, pants); m.box(0, 0, -0.69, 0.252, 0.252, 0.12, shoes)
        m.build(ch.name + "_leg%d" % side, piv)
    for side, piv in ((-1, armL), (1, armR)):
        m = MB()
        if ch.kind == 'zombie':
            m.box(0, 0, -0.275, 0.25, 0.25, 0.75, skin)
            m.box(0, 0, 0.0, 0.26, 0.26, 0.2, shirt)
        else:
            m.box(0, 0, -0.03, 0.26, 0.26, 0.26, shirt)
            m.box(0, 0, -0.4, 0.25, 0.25, 0.5, skin)
        m.build(ch.name + "_arm%d" % side, piv)
    # head with pixel features on the +Y face
    m = MB()
    m.box(0, 0, 0.25, 0.5, 0.5, 0.5, skin)
    P = 0.0625
    fy = 0.25 + 0.004
    def px(x0, x1, row, mat, rows=1):
        cx = (x0 + x1) / 2 * P
        w = (x1 - x0) * P
        z = 0.5 - (row + rows / 2) * P
        m.box(cx, fy, z, w, 0.012, rows * P, mat)
    if p['hair']:
        hair = M('hair', p['hair'])
        m.box(0, 0, 0.5 - P / 2 + 0.006, 0.512, 0.512, P + 0.012, hair)
        m.box(0, -0.25 - 0.003, 0.30, 0.512, 0.012, 0.40, hair)
        px(-4, 4, 1, hair)
        for sx in (-1, 1):
            m.box(sx * (0.25 + 0.003), -0.0625, 0.375, 0.012, 0.375, 0.25, hair)
    if p['emissive_eyes']:
        ee = mat_emit(f"{ch.kind}_eyes", p['emissive_eyes'], 28)
        px(-3, -1, 4, ee); px(1, 3, 4, ee)
        if ch.kind == 'evil':
            px(-4, -1, 3, M('brow', (0.03, 0.0, 0.0))); px(1, 4, 3, M('brow', (0.03, 0.0, 0.0)))
    else:
        we, ir = M('eyew', p['eye'], var=0.02, rough=0.3), M('iris', p['iris'], var=0.05, rough=0.3)
        px(-3, -2, 4, we); px(-2, -1, 4, ir); px(1, 2, 4, ir); px(2, 3, 4, we)
    px(-1, 1, 5, M('nose', p['nose']))
    px(-2, 2, 6, M('mouth', p['mouth']))
    if ch.kind == 'zombie':
        dk = M('rot', (0.06, 0.14, 0.03))
        px(-4, -3, 2, dk); px(2, 4, 6, dk); px(-4, -2, 7, dk)
    m.build(ch.name + "_headmesh", head)
    mo = MB(); mo.box(0, 0, 0, 4 * P, 0.014, P, mat_block('mouth_open', (0.02, 0.005, 0.005), var=0.0, rough=1.0))
    ch.mouth = mo.build(ch.name + "_mouth", head, loc=(0, fy + 0.004, 0.5 - 6.0 * P))
    ch.obj = dict(root=root, body=body, legL=legL, legR=legR, armL=armL, armR=armR, head=head)
    if p['emissive_eyes']:
        el = light(ch.name + "_eyeglow", 'POINT', (0, 0.45, 0.22), 6 * ch.scale, p['emissive_eyes'], 0.05)
        el.parent = head
    return ch

def _talk(a, line):
    return (a + 0.15, a + 0.15 + min(5.5, 0.45 + 0.3 * len(line.split())))
TALK = {
    'steve_f': [_talk(1, "Okay... Why is it so quiet tonight?"), _talk(8, "Hello? Is someone there?")],
    'steve_v': [_talk(21, "What happened here? Where is everybody?"), _talk(46, "WHAT?! That's not a normal zombie!"), _talk(54, "I need to get out of here!")],
    'steve_c': [_talk(76, "Wait... What is this place?"), _talk(97, "WHO SAID THAT?!")],
    'steve_x': [_talk(106, "Who... are you?")],
    'evil_x': [_talk(115, "I'm the real Steve."), _talk(125, "And you've been living in my world.")],
}

def animate_char(ch):
    o = ch.obj
    fr = ch.frames
    data = {k: [] for k in ('x', 'y', 'z', 'h', 'hipz', 'lean', 'tilt', 'aLx', 'aRx', 'aLy', 'aRy', 'lLx', 'lRx', 'hy', 'hp', 'hr')}
    for f in fr:
        t = T(f)
        p = ch.pos(t)
        c = ch.channels(f)
        hd = ch.head(t)
        data['x'].append(p[0]); data['y'].append(p[1]); data['z'].append(p[2])
        data['h'].append(math.radians(ch.heading(t)))
        data['hipz'].append(0.75 + c['hipz'])
        data['lean'].append(math.radians(-c['lean']))
        data['tilt'].append(math.radians(c['tilt']))
        data['aLx'].append(math.radians(c['armL_x'])); data['aRx'].append(math.radians(c['armR_x']))
        data['aLy'].append(math.radians(c['out'])); data['aRy'].append(math.radians(-c['out']))
        data['lLx'].append(math.radians(c['legL_x'])); data['lRx'].append(math.radians(c['legR_x']))
        data['hy'].append(math.radians(hd[0])); data['hp'].append(math.radians(hd[1] + c['headp']))
        data['hr'].append(math.radians(hd[2]))
    W = write_keys
    W(o['root'], 'location', 0, fr, data['x']); W(o['root'], 'location', 1, fr, data['y']); W(o['root'], 'location', 2, fr, data['z'])
    W(o['root'], 'rotation_euler', 2, fr, data['h'])
    for k in ('body', 'legL', 'legR'):
        W(o[k], 'location', 2, fr, data['hipz'])
    W(o['body'], 'rotation_euler', 0, fr, data['lean']); W(o['body'], 'rotation_euler', 1, fr, data['tilt'])
    W(o['armL'], 'rotation_euler', 0, fr, data['aLx']); W(o['armR'], 'rotation_euler', 0, fr, data['aRx'])
    W(o['armL'], 'rotation_euler', 1, fr, data['aLy']); W(o['armR'], 'rotation_euler', 1, fr, data['aRy'])
    W(o['legL'], 'rotation_euler', 0, fr, data['lLx']); W(o['legR'], 'rotation_euler', 0, fr, data['lRx'])
    W(o['head'], 'rotation_euler', 2, fr, data['hy']); W(o['head'], 'rotation_euler', 0, fr, data['hp'])
    W(o['head'], 'rotation_euler', 1, fr, data['hr'])
    key_hide_tree(o['root'], ch.t_on, ch.t_off)
    # mouth flaps while talking
    fr2, sz = [], []
    talk = TALK.get(ch.name, [])
    for f in fr:
        t = T(f)
        v = 0.0
        for (a0, a1) in talk:
            if a0 <= t <= a1:
                env_ = min(1.0, (t - a0) / 0.08, (a1 - t) / 0.08)
                v = env_ * (0.35 + 0.65 * abs(math.sin((t - a0) * 13.0 + 0.7 * math.sin(t * 5.3))))
        fr2.append(f); sz.append(v)
    write_keys(ch.mouth, 'scale', 2, fr2, sz)

# ------------------------------------------------------------------ debris / particles
def flying_blocks(name, blocks, t_break, origin, mat, power=6.0, up=4.0, seed=1, floor=0.0, dur=3.0, size=1.0, spread=1.0):
    """blocks: list of (x,y,z) centres. They sit still until t_break, then fly away from origin."""
    rnd = random.Random(seed)
    for i, (x, y, z) in enumerate(blocks):
        m = MB(); m.box(0, 0, 0, size, size, size, mat)
        ob = m.build(f"{name}_{i}", loc=(x, y, z))
        d = Vector((x - origin[0], y - origin[1], 0))
        if d.length < 0.01: d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))
        d.normalize()
        v = d * power * rnd.uniform(0.6, 1.3) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * spread
        v.z = up * rnd.uniform(0.5, 1.4)
        w = Vector((rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(-8, 8)))
        fr, X, Y, Z, RX, RY, RZ = [], [], [], [], [], [], []
        f0 = F(t_break)
        fr.append(f0); X.append(x); Y.append(y); Z.append(z); RX.append(0); RY.append(0); RZ.append(0)
        landed = False
        px, py, pz = x, y, z
        for f in range(f0 + 1, F(t_break + dur)):
            dt = (f - f0) / FPS
            if not landed:
                px, py, pz = x + v.x * dt, y + v.y * dt, z + v.z * dt - 4.9 * dt * dt
                if pz < floor + size / 2 and floor > -900:
                    pz = floor + size / 2; landed = True
                rx, ry, rz = w.x * dt, w.y * dt, w.z * dt
            fr.append(f); X.append(px); Y.append(py); Z.append(pz); RX.append(rx); RY.append(ry); RZ.append(rz)
        for idx, arr in enumerate((X, Y, Z)):
            write_keys(ob, 'location', idx, fr, arr)
        for idx, arr in enumerate((RX, RY, RZ)):
            write_keys(ob, 'rotation_euler', idx, fr, arr)

def dust_burst(name, center, t0, n=30, radius=2.5, seed=3, color=(0.5, 0.48, 0.45), dur=1.6, rise=1.0):
    rnd = random.Random(seed)
    mt = mat_block('dust', color, var=0.05, rough=1.0)
    for i in range(n):
        m = MB(); s = rnd.uniform(0.06, 0.16); m.box(0, 0, 0, s, s, s, mt)
        ob = m.build(f"{name}_{i}", loc=center)
        a = rnd.uniform(0, 6.283); r = rnd.uniform(0.4, 1.0) * radius
        tgt = (center[0] + math.cos(a) * r, center[1] + math.sin(a) * r, center[2] + rnd.uniform(-0.2, 1.0) * rise)
        fr = [F(t0) - 1, F(t0), F(t0 + dur * 0.5), F(t0 + dur)]
        for k in range(3):
            write_keys(ob, 'location', k, fr, [center[k], center[k], lerp(center[k], tgt[k], 0.8), tgt[k]])
        for k in range(3):
            write_keys(ob, 'scale', k, fr, [0, 1, 0.7, 0])

# ------------------------------------------------------------------ SETS
def ground(mb, x0, x1, y0, y1, z, mat, th=1.0):
    mb.box((x0 + x1) / 2, (y0 + y1) / 2, z - th / 2, x1 - x0, y1 - y0, th, mat)

def spruce(mb, x, y, h, trunk, leaf):
    mb.box(x, y, h / 2, 1, 1, h, trunk)
    layers = []
    z = 2
    r = 2
    while z < h + 1:
        layers.append((z, r))
        r = 1 if r == 2 else 2
        if z > h - 3: r = 1
        z += 1
    layers.append((h + 1, 0))
    for z, r in layers:
        if r == 0:
            mb.box(x, y, z + 0.5, 1, 1, 1, leaf)
        else:
            mb.box(x, y, z + 0.5, 2 * r + 1, 2 * r - 1, 1, leaf)
            mb.box(x, y, z + 0.5, 2 * r - 1, 2 * r + 1, 1, leaf)

def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px_, py_ = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    k = clamp(((px_ - ax) * dx + (py_ - ay) * dy) / L2) if L2 > 0 else 0
    return math.hypot(px_ - (ax + k * dx), py_ - (ay + k * dy))

def build_forest(opts):
    rnd = random.Random(11)
    moss = mat_block('moss', (0.035, 0.07, 0.035), var=0.25)
    podzol = mat_block('podzol', (0.12, 0.07, 0.035), var=0.25)
    path = mat_block('path', (0.2, 0.13, 0.07), var=0.2)
    trunk = mat_block('spruce_log', (0.09, 0.055, 0.03), var=0.3)
    leaf = mat_block('spruce_leaf', (0.025, 0.07, 0.04), var=0.35)
    mb = MB()
    ground(mb, -80, 80, -80, 80, 0, moss)
    for i in range(160):
        x, y = rnd.randint(-40, 40), rnd.randint(-60, 40)
        if abs(x) < 2: continue
        mb.box(x, y, -0.48, 1, 1, 1, podzol)
    mb.box(0, -10, 0.005, 2.2, 90, 0.02, path)
    corridors = [((-9, -48), (0, -34)), ((0, -22), (7, 9)), ((-5.2, -8), (0.5, -20)), ((-3.5, -16), (0, -22))]
    trees = [(-5.3, -11.9, 9)]
    for i in range(170):
        x, y = rnd.randint(-38, 38), rnd.randint(-62, 38)
        if abs(x) < 4: continue
        if math.hypot(x - 7, y - 9) < 4: continue
        if any(seg_dist((x, y), a, b) < 2.2 for a, b in corridors): continue
        if any(math.hypot(x - tx, y - ty) < 3.2 for tx, ty, _ in trees): continue
        trees.append((x, y, rnd.randint(7, 11)))
    for x, y, h in trees:
        spruce(mb, x, y, h, trunk, leaf)
    mb.build('forest')
    # moon (sun lamp keyed per scene elsewhere) + red mystery light
    red = light('red_glow', 'POINT', (7, 9, 1.6), 300, (1, 0.05, 0.03), 0.3)
    orb = MB(); orb.box(0, 0, 0, 0.35, 0.35, 0.35, mat_emit('red_orb', (1, 0.04, 0.03), 15)); ob = orb.build('red_orb', loc=(7, 9, 1.6))
    fr = list(range(1, F(20.5)))
    vals = []
    for f in fr:
        t = T(f)
        base = 120 if t < 14 else interp(t, [14, 20], [160, 700])
        vals.append(base * (0.75 + 0.25 * math.sin(t * 5.0)) * (0.9 + 0.1 * noise1(t, 5)))
    write_keys(red.data, 'energy', -1, fr, vals)
    if opts.volume:
        mv = MB(); mv.box(0, -14, 7, 46, 84, 14, mat_volume('forest_fog', (0.55, 0.62, 0.8), 0.022))
        vol = mv.build('forest_volume')
        key_hide(vol, 0, 20.0)

CAB = (200.0, 0.0)

def build_village(opts):
    rnd = random.Random(21)
    grass = mat_block('vgrass', (0.04, 0.06, 0.03), var=0.3)
    dirt = mat_block('vdirt', (0.13, 0.09, 0.05), var=0.25)
    cobble = mat_block('cobble', (0.2, 0.2, 0.21), var=0.35)
    plank = mat_block('plank', (0.36, 0.25, 0.13), var=0.22)
    plank_d = mat_block('plank_dark', (0.2, 0.14, 0.08), var=0.25)
    stone = mat_block('stone', (0.22, 0.22, 0.23), var=0.25)
    lantern = mat_block('lantern', (0.06, 0.06, 0.07), var=0.1, rough=0.4, metallic=0.8)
    cx, cy = CAB
    mb = MB()
    ground(mb, 100, 300, -92, 100, 0, grass)
    mb.box(cx, -48, 0.005, 5, 88, 0.02, cobble)
    # ravine walls (pit between y=-92 and y=-112)
    mb.box(cx, -92.5, -25, 80, 1, 50, stone)
    mb.box(cx, -112.5, -25, 80, 1, 50, stone)
    mb.box(cx - 40, -102.5, -25, 1, 20, 50, stone); mb.box(cx + 40, -102.5, -25, 1, 20, 50, stone)
    mb.box(cx, -102.5, -50, 80, 20, 1, stone)
    ground(mb, 100, 300, -200, -113, 0, grass)
    # cabin floor
    mb.box(cx, cy, 0.01, 7, 7, 0.02, plank)
    breach = []
    corner_se = []
    seen = set()
    for z in range(4):
        zc = z + 0.5
        for i in range(-4, 5):
            for (bx, by) in ((cx + i, cy - 4), (cx + i, cy + 4), (cx - 4, cy + i), (cx + 4, cy + i)):
                if by == cy - 4 and bx == cx and z < 2: continue                  # door
                if bx == cx - 4 and by in (cy, cy + 1) and z in (1, 2): continue   # window
                if bx == cx + 4 and -2 <= by - cy <= 1 and z < 4:                  # breach wall
                    breach.append((bx, by, zc)); continue
                if (bx, by, z) in seen: continue
                seen.add((bx, by, z))
                if by == cy - 4 and cx + 1 <= bx <= cx + 4:
                    corner_se.append((bx, by, zc)); continue
                if z == 3 and rnd.random() < 0.25: continue
                mb.box(bx, by, zc, 1, 1, 1, plank if rnd.random() > 0.3 else plank_d)
    for i in range(-4, 5):
        for j in range(-4, 5):
            if i < 1 and rnd.random() < 0.68:
                mb.box(cx + i, cy + j, 4.5, 1, 1, 1, plank_d)
    # extinguished lanterns
    for lx, ly in ((cx - 2, cy + 2), (cx + 2, cy - 1)):
        mb.box(lx, ly, 3.55, 0.05, 0.05, 0.9, lantern)
    mb.build('cabin')
    lan = MB(); lan.box(0, 0, -0.2, 0.3, 0.3, 0.38, lantern); lo = lan.build('lantern_swing', loc=(cx - 2, cy + 2, 3.1))
    fr = list(range(F(42.8), F(47)))
    write_keys(lo, 'rotation_euler', 0, fr, [math.radians(18 * math.exp(-(T(f) - 43.0) * 0.9) * math.sin((T(f) - 43.0) * 5)) if T(f) > 43 else 0 for f in fr])
    # breach wall chunks + corner chunk (zombie exits)
    flying_blocks('breach', list(dict.fromkeys(breach)), 45.05, (cx + 6, cy, 1.5), plank, power=7, up=3, seed=4)
    flying_blocks('corner', list(dict.fromkeys(corner_se)), 50.9, (cx + 4, cy + 1, 1.5), plank, power=5, up=2.5, seed=14)
    dust_burst('corner_dust', (cx + 2.5, cy - 4, 1.5), 50.9, n=24, radius=2.5, seed=15)
    # book
    bm = MB()
    cover = mat_block('book_cover', (0.25, 0.08, 0.04), var=0.1)
    bm.box(0, 0, 0.015, 0.62, 0.42, 0.03, cover)
    bk = bm.build('book', loc=(cx, cy + 1.6, 0.02))
    pg = mat_emit('pages', (0.9, 0.62, 0.32), 0.15)
    for side in (-1, 1):
        pm = MB(); pm.box(side * 0.15, 0, 0, 0.28, 0.38, 0.02, pg)
        p = pm.build('page%d' % side, loc=(cx, cy + 1.6, 0.05))
        p.rotation_euler = (0, math.radians(-side * 8), 0)
    fl = MB(); fl.box(0.13, 0, 0, 0.26, 0.36, 0.01, pg); flip = fl.build('page_flip', loc=(cx, cy + 1.6, 0.06))
    fr = list(range(F(33.5), F(36)))
    write_keys(flip, 'rotation_euler', 1, fr, [math.radians(-180 * smoother((T(f) - 34.2) / 0.9)) for f in fr])
    bl = light('book_light', 'POINT', (cx, cy + 1.55, 0.45), 25, (1, 0.62, 0.3), 0.15)
    fr = [1, F(28.4), F(30.5), F(38.5), F(39.2), F(39.4), F(45)]
    write_keys(bl.data, 'energy', -1, fr, [0, 2.5, 4, 6, 6, 1.5, 1.5])
    write_keys(pg.node_tree, 'nodes["EM"].inputs[1].default_value', -1, fr, [0.08, 0.1, 0.15, 0.22, 0.22, 0.05, 0.05])
    # sparkles from book
    spm = mat_emit('sparkle', (0.7, 0.35, 1.0), 12)
    r2 = random.Random(9)
    for i in range(18):
        m = MB(); m.box(0, 0, 0, 0.035, 0.035, 0.035, spm)
        ob = m.build('spark%d' % i, loc=(cx, cy + 1.6, 0.1))
        a0, sp = r2.uniform(0, 6.28), r2.uniform(0.6, 1.4)
        fr = list(range(F(28), F(39.3), 2))
        xs, ys, zs = [], [], []
        for f in fr:
            t = T(f); u = ((t * 0.35 * sp + i / 18) % 1.0)
            xs.append(cx + math.cos(a0 + t * sp) * 0.25 * (0.4 + u)); ys.append(cy + 1.6 + math.sin(a0 + t * sp) * 0.18 * (0.4 + u)); zs.append(0.08 + u * 0.9)
        write_keys(ob, 'location', 0, fr, xs); write_keys(ob, 'location', 1, fr, ys); write_keys(ob, 'location', 2, fr, zs)
        key_hide(ob, 28.0, 39.3)
    # door hinged at (cx-0.5, cy-3.55)
    hinge = empty('door_hinge', (cx - 0.5, cy - 3.56, 0))
    dm = MB(); dm.box(0.5, 0, 1.0, 1.0, 0.12, 2.0, plank_d); dm.build('door', hinge)
    fr = [1, F(23.2), F(24.4), F(39.1), F(39.22), F(39.32), F(39.42), F(50.25), F(50.45), F(52)]
    vals = [0, 0, 100, 100, 0, 6, 0, 0, -115, -108]
    write_keys(hinge, 'rotation_euler', 2, fr, [math.radians(v) for v in vals])
    dust_burst('door_dust', (cx, cy - 3.4, 1.0), 39.22, n=26, radius=1.6, seed=5)
    dust_burst('breach_dust', (cx + 3.6, cy, 1.5), 45.05, n=40, radius=3.0, seed=6)
    # window moonlight
    wl = light('window_moon', 'SPOT', (cx - 7, cy + 0.5, 4.5), 900, (0.45, 0.55, 1.0), 0.4, spot=35)
    aim(wl, (cx, cy + 0.6, 0.2))
    # street houses (ruined shells)
    smash = []
    hseen = set()
    for k in range(7):
        yy = -14 - k * 12
        for side in (-1, 1):
            hx = cx + side * 7
            for z in range(4):
                for i in range(-2, 3):
                    for (bx, by) in ((hx + i, yy - 2), (hx + i, yy + 2), (hx - 2, yy + i), (hx + 2, yy + i)):
                        if (bx, by, z) in hseen: continue
                        hseen.add((bx, by, z))
                        if k == 4 and side == 1 and bx <= hx - 1 and z < 4 and by <= yy + 1:
                            smash.append((bx, by, z + 0.5)); continue
                        if rnd.random() < 0.12 + 0.12 * z: continue
                        mb2 = None
                        HB.box(bx, by, z + 0.5, 1, 1, 1, plank if rnd.random() > 0.4 else cobble)
    HB.build('houses')
    flying_blocks('smash', list(dict.fromkeys(smash)), 61.0, (cx, -60, 1.5), plank, power=6, up=3.5, seed=8)
    dust_burst('smash_dust', (cx + 4.5, -60, 1.5), 61.0, n=30, radius=3.0, seed=7)
    # crates Steve vaults over
    cr = MB(); crate = mat_block('crate', (0.3, 0.2, 0.1), var=0.3)
    cr.box(cx - 0.6, -55, 0.4, 0.8, 0.8, 0.8, crate); cr.box(cx + 0.6, -55.2, 0.4, 0.8, 0.8, 0.8, crate); cr.box(cx + 1.8, -54.8, 0.4, 0.8, 0.8, 0.8, crate)
    cr.build('crates')
    # ravine lip that collapses under Steve
    lip = []
    for i in range(-2, 3):
        for j in range(3):
            lip.append((cx + i, -92.5 + 0.5 - j - 0.5 - 0.0, -0.5))
    lip = [(x, y - 0.0, z) for (x, y, z) in lip]
    flying_blocks('lip', [(x, -91.5 - j, -0.5) for x in range(int(cx) - 2, int(cx) + 3) for j in range(3)], 69.25,
                  (cx, -80, 0), dirt, power=0.6, up=0.4, seed=12, floor=-999, dur=4.0)
    dust_burst('slam_dust', (cx, -87.5, 0.3), 68.6, n=36, radius=3.5, seed=13)
    # deep violet glow in ravine
    light('ravine_glow', 'POINT', (cx, -103, -48), 2500, (0.55, 0.2, 1.0), 2.0)

HB = None

PORTAL = (400.0, 14.0)

def build_cave(opts):
    rnd = random.Random(31)
    deep = mat_block('deepslate', (0.06, 0.06, 0.075), var=0.3)
    obs = mat_block('obsidian', (0.02, 0.012, 0.04), var=0.35, rough=0.25)
    ox, oy = 400.0, 0.0
    mb = MB()
    mb.box(ox, 2, -0.5, 30, 46, 1, deep)          # floor
    for i in range(60):
        mb.box(ox + rnd.randint(-13, 13), rnd.randint(-18, 22), 0.02, 1, 1, 0.04, obs)
    # walls & ceiling with lumps
    mb.box(ox - 15.5, 2, 8, 1, 46, 16, deep); mb.box(ox + 15.5, 2, 8, 1, 46, 16, deep)
    mb.box(ox, 25.5, 8, 32, 1, 16, deep)
    mb.box(ox - 9, -20.5, 8, 14, 1, 16, deep); mb.box(ox + 9, -20.5, 8, 14, 1, 16, deep); mb.box(ox, -20.5, 10, 4, 1, 12, deep)
    for i in range(-15, 16):
        for j in range(-20, 26):
            if abs(i) <= 1 and abs(j) <= 1: continue           # hole above landing
            mb.box(ox + i, j, 16.5, 1, 1, 1, deep)
    for i in range(140):
        side = rnd.choice(['L', 'R', 'B'])
        z = rnd.uniform(0.5, 15)
        if side == 'L': mb.box(ox - 14.5, rnd.uniform(-19, 24), z, rnd.choice([1, 2]), rnd.choice([1, 2, 3]), rnd.choice([1, 2]), deep)
        elif side == 'R': mb.box(ox + 14.5, rnd.uniform(-19, 24), z, rnd.choice([1, 2]), rnd.choice([1, 2, 3]), rnd.choice([1, 2]), deep)
        else: mb.box(ox + rnd.uniform(-14, 14), 24.5, z, rnd.choice([1, 2, 3]), 1, rnd.choice([1, 2]), deep)
    for i in range(50):   # stalactites
        mb.box(ox + rnd.uniform(-13, 13), rnd.uniform(-18, 23), 16 - 0.5 - rnd.choice([0.5, 1, 1.5]) / 2, 1, 1, rnd.choice([1, 2, 3]), deep)
    # tunnel south
    mb.box(ox - 2.5, -27.5, 2, 1, 14, 4, deep); mb.box(ox + 2.5, -27.5, 2, 1, 14, 4, deep)
    mb.box(ox, -27.5, 4.5, 6, 14, 1, deep); mb.box(ox, -34.5, 2, 6, 1, 4, deep); mb.box(ox, -27.5, -0.5, 6, 14, 1, deep)
    # portal frame
    px_, py_ = PORTAL
    for z in range(6):
        for i in (-2, 2):
            mb.box(px_ + i, py_, z + 0.5, 1, 1, 1, obs)
    for i in range(-2, 3):
        mb.box(px_ + i, py_, 0.5, 1, 1, 1, obs); mb.box(px_ + i, py_, 5.5, 1, 1, 1, obs)
    mb.build('cave')
    pm = MB(); pmat = mat_portal(); pm.box(0, 0, 0, 3, 0.15, 4, pmat); portal = pm.build('portal', loc=(px_, py_, 3.0))
    fr = list(range(F(74), F(106), 3))
    write_keys(pmat.node_tree, 'nodes["NZ"].inputs[1].default_value', -1, fr, [T(f) * 0.35 for f in fr])
    fr2 = [F(74), F(98.6), F(99.6), F(101), F(105)]
    write_keys(pmat.node_tree, 'nodes["EM"].inputs[1].default_value', -1, fr2, [1.6, 1.6, 6, 4, 8])
    al = light('portal_light', 'AREA', (px_, py_ - 0.6, 3.0), 400, (0.6, 0.25, 1.0), 3.0)
    aim(al, (px_, py_ - 10, 1.5))
    write_keys(al.data, 'energy', -1, fr2, [500, 500, 2200, 1400, 2600])
    light('portal_fill', 'POINT', (px_, py_ - 3, 5.5), 200, (0.5, 0.2, 1.0), 1.0)
    light('tunnel_glow', 'POINT', (400, -25, 2.6), 260, (0.7, 0.12, 0.12), 0.5)
    sky = light('cave_skyhole', 'SPOT', (ox, 0, 22), 1500, (0.4, 0.5, 1.0), 0.5, spot=25)
    aim(sky, (ox, 0, 0))
    # spiral particles
    pmt = mat_emit('portal_particle', (0.75, 0.35, 1.0), 20)
    r3 = random.Random(17)
    for i in range(46):
        m = MB(); s = r3.uniform(0.04, 0.09); m.box(0, 0, 0, s, s, s, pmt)
        ob = m.build('pp%d' % i, loc=(px_, py_, 1))
        a0, rr, sp, zs = r3.uniform(0, 6.28), r3.uniform(1.6, 3.2), r3.uniform(0.4, 0.9), r3.uniform(0.25, 0.6)
        fr = list(range(F(75), F(105.5), 2))
        X, Y, Z, S = [], [], [], []
        for f in fr:
            t = T(f)
            boost = 1.0 if t < 98.6 else 2.6
            u = ((t - 75) * zs * boost / 6.0 + i / 46) % 1.0
            a = a0 + (t - 75) * sp * boost
            X.append(px_ + math.cos(a) * rr); Y.append(py_ - 0.8 + math.sin(a) * rr * 0.6); Z.append(0.2 + u * 6.0)
            S.append(math.sin(math.pi * u))
        write_keys(ob, 'location', 0, fr, X); write_keys(ob, 'location', 1, fr, Y); write_keys(ob, 'location', 2, fr, Z)
        for k in range(3): write_keys(ob, 'scale', k, fr, S)
    dust_burst('land_dust', (ox, 0, 0.1), 75.6, n=28, radius=2.2, seed=19, color=(0.15, 0.15, 0.17))

VOID = (600.0, 0.0)

def build_void(opts):
    rnd = random.Random(41)
    obs = mat_block('obsidian', (0.02, 0.012, 0.04), var=0.35, rough=0.25)
    neth = mat_block('netherrack', (0.18, 0.02, 0.02), var=0.35)
    ox, oy = VOID
    mb = MB()
    for i in range(-2, 3):
        for j in range(-8, 9):
            mb.box(ox + i, oy + j, -0.5, 1, 1, 1, obs)
            depth = 1 + int(2.5 * (1 - abs(j) / 9)) + rnd.randint(0, 2)
            for d in range(1, depth):
                if rnd.random() < 0.8: mb.box(ox + i, oy + j, -0.5 - d, 1, 1, 1, obs if rnd.random() > 0.3 else neth)
    # small portal behind Steve
    for z in range(5):
        for i in (-1.5, 1.5): mb.box(ox + i, oy - 8, z + 0.5, 1, 1, 1, obs)
    for i in (-0.5, 0.5): mb.box(ox + i, oy - 8, 4.5, 1, 1, 1, obs)
    mb.build('void_platform')
    pm = MB(); pm.box(0, 0, 0, 2, 0.12, 4, mat_emit('void_portal', (0.6, 0.25, 1.0), 6)); pm.build('void_portal', loc=(ox, oy - 8, 2.0))
    for k in range(34):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(14, 70)
        cx, cy, cz = ox + math.cos(a) * r, oy + math.sin(a) * r, rnd.uniform(-25, 22)
        im = MB()
        n = rnd.randint(3, 14)
        for q in range(n):
            im.box(rnd.randint(-2, 2), rnd.randint(-2, 2), rnd.randint(-2, 1) - q * 0.15, 1, 1, 1, obs if rnd.random() > 0.35 else neth)
        isl = im.build('island%d' % k, loc=(cx, cy, cz))
        fr = list(range(F(104), F(135) + 1, 6))
        ph, sp = rnd.uniform(0, 6.28), rnd.uniform(0.2, 0.5)
        write_keys(isl, 'location', 2, fr, [cz + 0.6 * math.sin(ph + T(f) * sp) for f in fr])
        write_keys(isl, 'rotation_euler', 2, fr, [ph + T(f) * sp * 0.15 for f in fr])
    # crimson lighting
    light('void_under_L', 'POINT', (ox - 1.6, oy + 1.5, 0.15), 120, (1, 0.05, 0.05), 0.2)
    light('void_under_R', 'POINT', (ox + 1.6, oy + 2.2, 0.15), 120, (1, 0.05, 0.05), 0.2)
    rim = light('void_rim', 'SPOT', (ox + 0.5, oy + 7.5, 3.2), 1800, (1, 0.1, 0.08), 0.3, spot=40)
    aim(rim, (ox, oy + 3.4, 1.5))
    k2 = light('void_key_steve', 'SPOT', (ox - 4, oy - 7, 3.5), 350, (0.6, 0.6, 1.0), 0.6, spot=40)
    aim(k2, (ox, oy - 3.5, 1.3))
    light('void_red_low', 'AREA', (ox, oy + 1, -3), 3000, (1, 0.08, 0.05), 6)

# ------------------------------------------------------------------ CHARACTERS & ACTING
def make_characters():
    C = {}
    # FOREST 0-20
    C['sf'] = Char('steve_f', 'steve', 1.0, 0.0, 20.2,
        path=[(0, (0, -34, 0), 'o'), (5.0, (0, -27, 0), 'h'), (7.5, (0, -27, 0), 'e'), (11.0, (0, -21.5, 0), 'h'),
              (14.0, (0, -21.5, 0), 'i'), (15.0, (0.12, -20.5, 0), 'l'), (20.2, (1.0, -13.2, 0))],
        heading=[(0, 0.0), (14.0, 0.0), (15.0, -7.0)],
        head=[(0, (0, 0, 0)), (5.4, (0, 0, 0)), (6.0, (60, 5, 0)), (6.5, (60, 5, 0)), (7.1, (-55, 0, 0)), (7.6, (0, 0, 0)),
              (11.2, (0, 0, 0)), (11.7, (-50, 0, 0)), (12.4, (-50, 0, 0)), (12.9, (40, 3, 0)), (13.4, (-14, 0, 0)), (20, (-10, 0, 0))],
        poses=[(11.1, 14.0, 'scared', 0.6, 0.8)])
    # VILLAGE 20-75
    C['sv'] = Char('steve_v', 'steve', 1.0, 20.0, 74.0,
        path=[(20.0, (200, -11, 0), 'o'), (23.0, (200, -4.9, 0), 'h'), (24.3, (200, -4.9, 0), 'e'), (26.2, (200, 0.0, 0), 'h'),
              (28.4, (200, 0.0, 0), 'e'), (29.5, (200, 0.95, 0), 'h'), (40.5, (200, 0.95, 0), 'e'), (42.5, (200, 1.4, 0), 'h'),
              (45.0, (200, 1.4, 0), 'o'), (45.9, (198.8, 0.5, 0), 'h'), (49.0, (198.8, 0.5, 0), 'i'), (50.3, (200, -3.0, 0), 'l'),
              (51.0, (200, -6.6, 0), 'l'), (59.2, (200, -55.0, 0), 'l'), (59.6, (200, -57.4, 1.25), 'l'), (60.0, (200, -59.8, 0), 'l'),
              (65.4, (200, -88.8, 0), 'o'), (66.3, (200, -92.4, 0), 'h'), (67.2, (200, -92.4, 0), 'e'), (68.6, (200, -93.6, 0), 'h'),
              (69.3, (200, -93.6, 0), 'l'), (71.5, (200, -95.2, -4.0), 'i'), (73.0, (200, -96.5, -15.0))],
        heading=[(20, 0.0), (39.3, 0.0), (40.1, 180.0), (43.0, 180.0), (43.6, 180.0), (44.8, 180.0), (45.3, 270.0),
                 (49.0, 270.0), (49.6, 180.0), (66.4, 180.0), (67.1, 360.0)],
        head=[(20, (0, 0, 0)), (26.4, (0, 0, 0)), (26.9, (-50, 5, 0)), (27.5, (45, 8, 0)), (28.2, (0, 0, 0)),
              (39.3, (0, 0, 0)), (39.45, (70, 0, 0)), (40.2, (0, 0, 0)), (43.15, (0, 0, 0)), (43.45, (80, 5, 0)),
              (44.8, (80, 5, 0)), (45.2, (0, 0, 0)), (62.5, (0, 0, 0)), (62.9, (95, 0, 0)), (63.5, (95, 0, 0)), (63.9, (0, 0, 0)),
              (67.2, (0, 10, 0)), (69.2, (0, 25, 0))],
        poses=[(23.1, 24.2, 'push', 0.3, 0.3), (29.2, 39.3, 'kneel', 0.9, 1.0), (39.2, 39.8, 'flinch', 0.06, 0.6),
               (43.1, 44.9, 'scared', 0.3, 0.3), (45.05, 46.2, 'flinch', 0.08, 0.5), (47.6, 48.8, 'shout', 0.2, 0.3),
               (67.2, 69.2, 'scared', 0.4, 0.2), (69.3, 74.0, 'fall', 0.3, 0.1)])
    C['zv'] = Char('zombie_v', 'zombie', 2.5, 44.9, 74.0,
        path=[(44.9, (206.8, 0.3, 0), 'o'), (45.4, (204.7, 0.3, 0), 'h'), (49.4, (204.7, 0.3, 0), 'e'),
              (51.9, (201.6, -7.0, 0), 'l'), (53.2, (200.6, -12.0, 0), 'l'), (61.0, (200.3, -60.0, 0), 'l'),
              (65.4, (200.0, -84.0, 0), 'o'), (67.8, (200.0, -87.2, 0), 'h'), (69.6, (200.0, -87.2, 0), 'e'),
              (70.6, (200.0, -89.4, 0), 'h')],
        heading=[(44.9, 90.0), (49.4, 90.0), (50.6, 160.0), (52.6, 180.0)],
        head=[(44.9, (0, 0, 0)), (46.4, (-25, 5, 8)), (47.4, (-25, 5, 8)), (48.2, (0, 0, 0))],
        poses=[(45.5, 48.8, 'roar', 0.3, 0.5), (60.7, 61.2, 'swipe', 0.2, 0.3), (68.25, 68.75, 'slam', 0.18, 0.5),
               (70.4, 74.0, 'peer', 0.5, 0.2)], idle=False)
    # CAVE 75-105
    C['sc'] = Char('steve_c', 'steve', 1.0, 75.0, 104.6,
        path=[(75.0, (400, 0, 9.0), 'i'), (75.6, (400, 0, 0), 'h'), (79.5, (400, 0, 0), 'e'), (85.8, (400, 8.8, 0), 'h'),
              (101.0, (400, 8.8, 0), 'i'), (104.6, (400, 14.0, 1.6))],
        heading=[(75, 0.0), (88.6, 0.0), (90.6, 180.0), (98.7, 180.0), (99.3, 360.0)],
        head=[(75, (0, -10, 0)), (77.8, (0, 0, 0)), (78.6, (0, 28, 0)), (80.0, (0, 22, 0)), (84.0, (0, 15, 0)),
              (86.8, (0, 15, 0)), (87.1, (25, 5, 0)), (88.4, (25, 5, 0)), (89.0, (0, 0, 0)), (96.4, (0, 0, 0)), (97.0, (0, 12, 0)), (98.5, (0, 0, 0))],
        poses=[(75.6, 76.6, 'crouch', 0.08, 1.0), (87.0, 96.4, 'scared', 0.25, 0.3), (96.5, 97.9, 'shout', 0.15, 0.3),
               (99.3, 100.9, 'brace', 0.2, 0.4), (101.0, 104.6, 'pulled', 0.4, 0.1)])
    C['ec'] = Char('evil_c', 'evil', 1.05, 90.0, 93.6,
        path=[(90.0, (400, -26.5, 0))], heading=[(90, 0.0)], idle=False)
    # VOID 105-135
    C['sx'] = Char('steve_x', 'steve', 1.0, 105.3, 135.0,
        path=[(105.3, (600, -8.2, 0), 'o'), (108.4, (600, -3.5, 0), 'h'), (124.8, (600, -3.5, 0), 'e'), (125.6, (600, -3.95, 0))],
        heading=[(105, 0.0)],
        head=[(105, (0, 0, 0)), (108.4, (0, 0, 0)), (108.9, (-35, 10, 0)), (109.4, (30, 8, 0)), (109.9, (0, 3, 0)), (125, (0, 5, 0))],
        poses=[(108.4, 135, 'scared', 0.6, 0.1)])
    C['ex'] = Char('evil_x', 'evil', 1.05, 105.0, 135.0,
        path=[(105, (600, 3.6, 0), 'h'), (124.0, (600, 3.6, 0), 'e'), (125.2, (600, 2.5, 0))],
        heading=[(105, 180.0)],
        head=[(105, (0, 0, 0)), (115.0, (0, 0, 0)), (115.1, (0, -4, 22)), (121.0, (0, -4, 22)), (121.08, (0, 0, 0)),
              (125.0, (0, 0, 0)), (126.0, (0, -8, 0))], idle=False)
    return C

# ------------------------------------------------------------------ CAMERAS / SHOTS
# point spec: ('a', x,y,z) absolute | ('c', name, lx, ly, z) rel. to char root (moving) |
# ('cf', name, lx, ly, z, t) rel. to char at fixed time | ('h', name, lx, ly, dz) rel. to char head
SHOTS = [
    # (t0, t1, cam [from,to,...], tgt [from,to,...], lens0, lens1, shake, scene)
    (0.0, 4.0, [('a', -9, -48, 7), ('a', -6.5, -43.5, 5)], [('c', 'sf', 0, 0, 1.2)], 28, 32, 0.02, 'forest'),
    (4.0, 7.0, [('c', 'sf', 0.8, -3.4, 1.7)], [('c', 'sf', 0, 6, 1.4)], 32, 32, 0.035, 'forest'),
    (7.0, 9.0, [('c', 'sf', 0.45, 2.3, 1.7), ('c', 'sf', 0.35, 2.0, 1.7)], [('h', 'sf', 0, 0.26, -0.15)], 50, 50, 0.01, 'forest'),
    (9.0, 11.0, [('c', 'sf', 0.12, 0.2, 1.74), ('c', 'sf', 0.12, 0.6, 1.74)], [('a', 7, 9, 1.6)], 35, 45, 0.02, 'forest'),
    (11.0, 13.0, [('cf', 'sf', -3.2, 1.2, 1.4, 11.0)], [('c', 'sf', 0, 0, 1.4)], 40, 42, 0.01, 'forest'),
    (13.0, 14.5, [('c', 'sf', 0.02, 1.25, 1.72), ('c', 'sf', 0.02, 1.1, 1.72)], [('h', 'sf', 0, 0.26, -0.03)], 85, 85, 0.008, 'forest'),
    (14.5, 17.0, [('a', -5.2, -8.0, 1.3), ('a', -4.9, -7.7, 1.35)], [('c', 'sf', 0, 0, 1.2)], 35, 35, 0.015, 'forest'),
    (17.0, 20.0, [('c', 'sf', -0.6, -3.0, 1.5), ('c', 'sf', -0.5, -2.4, 1.5)], [('c', 'sf', 0.3, 8, 1.3)], 30, 30, 0.03, 'forest'),
    (20.0, 22.5, [('a', 188, -30, 7), ('a', 190, -27, 6)], [('c', 'sv', 0, 0, 1.0)], 24, 28, 0.015, 'village'),
    (22.5, 24.5, [('a', 202.6, -7.2, 1.5), ('a', 202.3, -6.8, 1.5)], [('a', 200, -4.0, 1.4), ('a', 200, -3.6, 1.4)], 35, 35, 0.01, 'village'),
    (24.5, 26.5, [('a', 202.6, 2.8, 3.0), ('a', 202.4, 2.5, 2.9)], [('c', 'sv', 0, 0, 1.2)], 20, 20, 0.01, 'village'),
    (26.5, 28.5, [('a', 200.5, 2.1, 1.6), ('a', 200.4, 1.9, 1.6)], [('h', 'sv', 0, 0.26, -0.15)], 45, 45, 0.008, 'village'),
    (28.5, 30.5, [('a', 200.35, 2.3, 0.55), ('a', 200.2, 2.0, 0.42)], [('a', 200, 1.6, 0.05)], 50, 60, 0.005, 'village'),
    (30.5, 33.5, [('a', 200.75, -0.7, 1.75), ('a', 200.65, -0.4, 1.6)], [('a', 200, 1.6, 0.05)], 32, 38, 0.008, 'village'),
    (33.5, 36.0, [('a', 200.95, 1.75, 0.6), ('a', 200.8, 1.7, 0.5)], [('a', 200, 1.6, 0.05)], 40, 45, 0.004, 'village'),
    (36.0, 38.8, [('a', 200.15, 2.75, 0.7), ('a', 200.12, 2.6, 0.72)], [('h', 'sv', 0, 0.26, -0.03)], 50, 55, 0.006, 'village'),
    (38.8, 39.6, [('a', 200.6, 0.3, 1.3)], [('a', 200, 1.6, 0.2), ('a', 201.8, 0.2, 1.2), ('a', 200, -3.6, 1.2)], 28, 28, 0.03, 'village'),
    (39.6, 41.5, [('a', 200.8, -1.0, 1.3), ('a', 200.7, -1.3, 1.3)], [('a', 200, -3.6, 1.1)], 28, 28, 0.08, 'village'),
    (41.5, 43.0, [('c', 'sv', 0.35, 2.0, 1.6)], [('h', 'sv', 0, 0.26, -0.15)], 45, 45, 0.01, 'village'),
    (43.0, 45.0, [('a', 197.3, -3.0, 2.6), ('a', 197.5, -2.8, 2.5)], [('a', 202, 0.5, 1.6)], 22, 22, 0.03, 'village'),
    (45.0, 46.3, [('a', 198.0, -2.2, 1.5)], [('a', 203, 0.2, 2.2)], 24, 24, 0.25, 'village'),
    (46.3, 47.6, [('a', 201.2, -1.6, 0.35), ('a', 201.0, -1.8, 0.3)], [('h', 'zv', 0, 0, 0)], 18, 18, 0.1, 'village'),
    (47.6, 49.0, [('c', 'sv', 0.3, 2.1, 1.55)], [('h', 'sv', 0, 0.26, -0.2)], 35, 35, 0.08, 'village'),
    (49.0, 50.2, [('h', 'zv', 0.0, 2.6, 0.05), ('h', 'zv', 0.0, 2.3, 0.05)], [('h', 'zv', 0, 0.3, 0.05)], 70, 85, 0.03, 'village'),
    (50.2, 51.5, [('a', 201.8, -8.5, 0.9), ('a', 201.6, -8.8, 0.9)], [('c', 'sv', 0, 0, 1.2)], 24, 24, 0.12, 'village'),
    (51.5, 53.5, [('c', 'sv', 0.3, 5.0, 1.0), ('c', 'sv', 0.3, 4.4, 1.0)], [('c', 'sv', 0, -3, 1.6)], 22, 22, 0.1, 'village'),
    (53.5, 54.8, [('a', 202.4, -17.8, 0.3)], [('c', 'zv', 0, 0.5, 0.4)], 24, 24, 0.2, 'village'),
    (54.8, 56.2, [('c', 'sv', 1.6, 0.2, 0.35)], [('c', 'sv', 0, 0.2, 0.4)], 35, 35, 0.06, 'village'),
    (56.2, 58.0, [('c', 'sv', -0.6, 6.0, 1.6), ('c', 'sv', -0.5, 5.4, 1.8)], [('c', 'sv', 0, -4, 2.0)], 24, 24, 0.12, 'village'),
    (58.0, 59.2, [('c', 'zv', 1.9, -2.4, 5.6)], [('c', 'sv', 0, 0, 1.0)], 28, 28, 0.15, 'village'),
    (59.2, 60.6, [('a', 205.5, -53.0, 1.2), ('a', 205.5, -57.5, 1.2)], [('c', 'sv', 0, 0, 1.0)], 28, 28, 0.05, 'village'),
    (60.6, 62.4, [('a', 196.5, -70, 2.5), ('a', 196.8, -71, 2.4)], [('a', 203.5, -60, 2.5)], 24, 24, 0.1, 'village'),
    (62.4, 64.0, [('c', 'sv', 0.4, 2.3, 1.7)], [('h', 'sv', 0, 0.26, -0.15)], 35, 35, 0.08, 'village'),
    (64.0, 66.6, [('a', 201.5, -106, 2.0), ('a', 201.2, -104.5, 1.6)], [('c', 'sv', 0, 0, 1.0)], 30, 30, 0.02, 'village'),
    (66.6, 68.0, [('a', 199.4, -94.8, 0.6)], [('h', 'zv', 0, 0, -0.5)], 24, 24, 0.04, 'village'),
    (68.0, 69.5, [('a', 210, -90.5, 2.0), ('a', 209.5, -90.5, 2.0)], [('a', 200, -90.5, 1.4)], 28, 28, 0.2, 'village'),
    (69.5, 71.5, [('c', 'sv', 0.9, -3.2, 2.4), ('c', 'sv', 0.8, -3.0, 1.6)], [('c', 'sv', 0, 0, 1.0)], 30, 30, 0.05, 'village'),
    (71.5, 73.0, [('a', 200.6, -98.5, -19), ('a', 200.6, -98.5, -18)], [('c', 'sv', 0, 0, 0.5)], 22, 22, 0.03, 'village'),
    (75.0, 78.0, [('a', 403.5, -4.5, 1.3), ('a', 403.2, -4.2, 1.2)], [('c', 'sc', 0, 0, 0.9)], 24, 24, 0.06, 'cave'),
    (78.0, 81.5, [('a', 400.6, -2.8, 0.6), ('a', 400.8, -3.6, 4.5)], [('a', 400, 0, 1.6), ('a', 400, 14, 5.0)], 24, 24, 0.01, 'cave'),
    (81.5, 83.5, [('c', 'sc', 0.4, 2.2, 1.6), ('c', 'sc', 0.3, 1.9, 1.6)], [('h', 'sc', 0, 0.26, -0.15)], 45, 45, 0.01, 'cave'),
    (83.5, 87.0, ['orbit', (400, 12, 2.8), 8.5, -112, -78, 2.6], [('a', 400, 13, 2.8)], 30, 30, 0.01, 'cave'),
    (87.0, 89.5, [('a', 400.8, 6.4, 2.15), ('a', 400.75, 6.7, 2.15)], [('a', 400, 14, 2.5)], 30, 30, 0.01, 'cave'),
    (89.5, 92.0, [('a', 400.6, 10.5, 1.65), ('a', 400.55, 10.2, 1.65)], [('a', 400, -24, 1.6)], 45, 45, 0.01, 'cave'),
    (92.0, 94.0, [('c', 'sc', 0.35, 2.0, 1.6)], [('h', 'sc', 0, 0.26, -0.15)], 45, 45, 0.02, 'cave'),
    (94.0, 96.5, [('a', 400.2, 4, 1.6), ('a', 400.1, 0, 1.6)], [('a', 400, -26, 1.6)], 40, 40, 0.01, 'cave'),
    (96.5, 98.6, [('c', 'sc', 0.6, 2.4, 1.4)], [('c', 'sc', 0, 0, 1.4)], 32, 32, 0.1, 'cave'),
    (98.6, 101.0, [('a', 406, 2, 3.0), ('a', 405.5, 2.5, 2.8)], [('a', 400, 13, 2.8)], 22, 22, 0.15, 'cave'),
    (101.0, 105.0, [('a', 400.4, 5.0, 1.7), ('a', 400.05, 13.3, 3.0)], [('a', 400, 14, 2.6), ('a', 400, 15, 3.0)], 28, 20, 0.12, 'cave'),
    (105.0, 108.5, [('a', 612, -22, 8), ('a', 610, -19, 6.5)], [('a', 600, -2, 0.8)], 24, 24, 0.01, 'void'),
    (108.5, 111.0, [('a', 608.5, 0, 1.5), ('a', 608.2, 0, 1.5)], [('a', 600, 0, 1.3)], 28, 28, 0.005, 'void'),
    (111.0, 113.5, [('c', 'sx', 0.35, 2.1, 1.62)], [('h', 'sx', 0, 0.26, -0.15)], 45, 45, 0.01, 'void'),
    (113.5, 116.5, [('c', 'ex', 0, 2.6, 1.45), ('c', 'ex', 0, 2.3, 1.45)], [('c', 'ex', 0, 0, 1.55)], 40, 40, 0.004, 'void'),
    (116.5, 119.0, [('c', 'sx', -0.3, 1.8, 1.65)], [('h', 'sx', 0, 0.26, -0.1)], 60, 60, 0.012, 'void'),
    (119.0, 122.0, [('c', 'ex', 0.15, 2.2, 1.8), ('c', 'ex', 0.08, 1.7, 1.8)], [('h', 'ex', 0, 0.26, -0.1)], 60, 60, 0.004, 'void'),
    (122.0, 125.5, [('c', 'sx', 0.5, -1.4, 1.85)], [('h', 'ex', 0, 0.26, 0)], 35, 35, 0.01, 'void'),
    (125.5, 128.5, [('c', 'ex', 0.2, 2.0, 1.8), ('c', 'ex', 0.12, 1.6, 1.78)], [('h', 'ex', 0, 0.26, -0.1)], 55, 55, 0.004, 'void'),
    (128.5, 130.5, [('c', 'sx', 0, 1.15, 1.75)], [('h', 'sx', 0, 0.26, -0.03)], 85, 85, 0.012, 'void'),
    (130.5, 131.9, [('c', 'ex', 0, 2.2, 1.82), ('c', 'ex', 0, 5.5, 1.82)], [('h', 'ex', 0, 0.25, -0.03)], 35, 87.5, 0.004, 'void'),
    (131.9, 132.5, [('c', 'ex', 0, 5.5, 1.82), ('c', 'ex', 0, 0.9, 1.82)], [('h', 'ex', 0, 0.25, -0.03)], 87.5, 87.5, 0.02, 'void'),
]

def eval_pt(spec, t, C):
    k = spec[0]
    if k == 'a': return Vector(spec[1:4])
    if k == 'c': return Vector(C[spec[1]].local(t, spec[2], spec[3], spec[4]))
    if k == 'cf': return Vector(C[spec[1]].local(spec[5], spec[2], spec[3], spec[4]))
    if k == 'h': return Vector(C[spec[1]].head_world(t, spec[2], spec[3], spec[4]))
    raise ValueError(spec)

def eval_path(specs, u, t, C):
    if specs[0] == 'orbit':
        _, c, r, a0, a1, z = specs
        a = math.radians(lerp(a0, a1, smoother(u)))
        return Vector((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))
    if len(specs) == 1: return eval_pt(specs[0], t, C)
    n = len(specs) - 1
    x = smoother(u) * n
    i = min(int(x), n - 1)
    return eval_pt(specs[i], t, C).lerp(eval_pt(specs[i + 1], t, C), x - i)

SCENE_FILL = {'forest': ((0.55, 0.65, 1.0), 70), 'village': ((0.6, 0.65, 1.0), 45), 'cave': ((0.7, 0.55, 1.0), 30), 'void': ((1.0, 0.45, 0.45), 18)}

def build_cameras(C, scene):
    cams = []
    for i, (t0, t1, cpath, tpath, l0, l1, shake, sc) in enumerate(SHOTS):
        cd = bpy.data.cameras.new('CAM%02d' % (i + 1))
        cd.clip_start, cd.clip_end = 0.03, 600
        cd.sensor_width = 36
        cam = bpy.data.objects.new('CAM%02d' % (i + 1), cd)
        scene.collection.objects.link(cam)
        tgt = empty('TGT%02d' % (i + 1))
        con = cam.constraints.new('TRACK_TO'); con.target = tgt
        con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = 2.8 if max(l0, l1) >= 45 else 5.6
        f0, f1 = F(t0), F(t1)
        fr = list(range(f0 - 1, f1 + 2))
        CX, CY, CZ, TX, TY, TZ, LN = [], [], [], [], [], [], []
        for f in fr:
            t = T(f)
            u = clamp((t - t0) / max(1e-6, (t1 - t0)))
            p = eval_path(cpath, u, t, C)
            q = eval_path(tpath, u, t, C)
            d = (q - p).length
            amp = shake * (1.0 + 0.0 * d)
            sx = noise1(t, i * 7 + 1, (1.1, 2.7, 7.3)) * amp
            sy = noise1(t, i * 7 + 2, (1.3, 3.1, 6.7)) * amp
            sz = noise1(t, i * 7 + 3, (0.9, 2.3, 8.1)) * amp * 0.7
            CX.append(p.x); CY.append(p.y); CZ.append(p.z)
            TX.append(q.x + sx * max(1, d * 0.25)); TY.append(q.y + sy * max(1, d * 0.25)); TZ.append(q.z + sz * max(1, d * 0.25))
            if t1 - t0 > 0 and l0 != l1 and i + 1 < len(SHOTS) and SHOTS[i][0] == 130.5:
                # dolly zoom: keep subject size -> lens proportional to distance
                d0 = (eval_path(cpath, 0, t0, C) - eval_path(tpath, 0, t0, C)).length
                LN.append(l0 * d / max(0.1, d0))
            else:
                LN.append(lerp(l0, l1, smoother(u)))
        write_keys(cam, 'location', 0, fr, CX); write_keys(cam, 'location', 1, fr, CY); write_keys(cam, 'location', 2, fr, CZ)
        write_keys(tgt, 'location', 0, fr, TX); write_keys(tgt, 'location', 1, fr, TY); write_keys(tgt, 'location', 2, fr, TZ)
        write_keys(cd, 'lens', -1, fr, LN)
        col, en = SCENE_FILL[sc]
        fl = light('FILL%02d' % (i + 1), 'POINT', (0.4, 0.3, 0.1), en, col, 0.5)
        fl.parent = cam
        key_hide(fl, t0, t1)
        m = scene.timeline_markers.new('S%02d' % (i + 1), frame=f0)
        m.camera = cam
        cams.append((cam, t0, t1))
    scene.camera = cams[0][0]
    return cams

# ------------------------------------------------------------------ world / sun / compositor
SCENE_TIMES = [(0, 'forest'), (20, 'village'), (75, 'cave'), (105, 'void')]
WORLD = {
    'forest': dict(col=(0.008, 0.012, 0.03), sun=1.4, fog=(0.02, 0.032, 0.06), fogamt=0.6, ms=8, md=60),
    'village': dict(col=(0.008, 0.012, 0.028), sun=1.4, fog=(0.02, 0.028, 0.05), fogamt=0.55, ms=10, md=80),
    'cave': dict(col=(0.004, 0.002, 0.008), sun=0.0, fog=(0.03, 0.012, 0.06), fogamt=0.45, ms=8, md=45),
    'void': dict(col=(0.045, 0.002, 0.006), sun=0.0, fog=(0.06, 0.006, 0.01), fogamt=0.5, ms=18, md=100),
}

def setup_world(scene):
    w = bpy.data.worlds.new('World'); scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    sun = light('moon', 'SUN', (0, 0, 50), 0.6, (0.55, 0.65, 1.0))
    sun.rotation_euler = (math.radians(55), 0, math.radians(200))
    sun.data.angle = math.radians(1.5)
    fr = []
    vals = {k: [] for k in ('r', 'g', 'b', 'sun', 'ms', 'md')}
    for t, name in SCENE_TIMES:
        W_ = WORLD[name]
        fr.append(F(t))
        vals['r'].append(W_['col'][0]); vals['g'].append(W_['col'][1]); vals['b'].append(W_['col'][2])
        vals['sun'].append(W_['sun']); vals['ms'].append(W_['ms']); vals['md'].append(W_['md'])
    for i, k in enumerate(('r', 'g', 'b')):
        write_keys(w.node_tree, 'nodes["Background"].inputs[0].default_value', i, fr, vals[k], 'CONSTANT')
    write_keys(sun.data, 'energy', -1, fr, vals['sun'], 'CONSTANT')
    w.mist_settings.falloff = 'QUADRATIC'
    write_keys(w, 'mist_settings.start', -1, fr, vals['ms'], 'CONSTANT')
    write_keys(w, 'mist_settings.depth', -1, fr, vals['md'], 'CONSTANT')
    return fr

def setup_compositor(scene, fr):
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    fog = nt.nodes.new('CompositorNodeRGB'); fog.name = 'FogCol'
    amt = nt.nodes.new('CompositorNodeValue'); amt.name = 'FogAmt'
    mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'
    mix = nt.nodes.new('CompositorNodeMixRGB')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 0.9; gl.size = 8; gl.mix = -0.55
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.012
    out = nt.nodes.new('CompositorNodeComposite')
    L = nt.links
    L.new(rl.outputs['Mist'], mul.inputs[0]); L.new(amt.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], mix.inputs[0]); L.new(rl.outputs['Image'], mix.inputs[1]); L.new(fog.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], gl.inputs['Image']); L.new(gl.outputs[0], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])
    for i in range(3):
        write_keys(nt, 'nodes["FogCol"].outputs[0].default_value', i, fr, [WORLD[n]['fog'][i] for _, n in SCENE_TIMES], 'CONSTANT')
    write_keys(nt, 'nodes["FogAmt"].outputs[0].default_value', -1, fr, [WORLD[n]['fogamt'] for _, n in SCENE_TIMES], 'CONSTANT')

def setup_render(scene, opts):
    r = scene.render
    scene.render.engine = 'CYCLES'
    cy = scene.cycles
    cy.device = 'CPU'
    q = {'preview': (640, 360, 24), 'draft': (640, 360, 12), 'full': (1280, 720, 20)}[opts.mode]
    r.resolution_x, r.resolution_y, cy.samples = q
    r.resolution_percentage = 100
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2
    cy.volume_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.volume_step_rate = 4.0; cy.volume_max_steps = 96
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5
    r.fps = FPS
    r.use_persistent_data = True
    scene.frame_start, scene.frame_end = 1, NFRAMES
    scene.view_layers[0].use_pass_mist = True
    vs = scene.view_settings
    try:
        vs.view_transform = 'AgX'
        vs.look = 'AgX - Medium High Contrast'
    except Exception:
        try: vs.view_transform = 'Filmic'; vs.look = 'Medium High Contrast'
        except Exception: pass
    vs.exposure = 1.1
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.threads_mode = 'AUTO'

# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='preview')
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=1)
    ap.add_argument('--out', default='out')
    ap.add_argument('--volume', type=int, default=1)
    ap.add_argument('--save-blend', default='')
    opts = ap.parse_args(argv)
    global HB
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    HB = MB()
    build_forest(opts); build_village(opts); build_cave(opts); build_void(opts)
    C = make_characters()
    for ch in C.values():
        build_char(ch); animate_char(ch)
    fl = light('fall_rim', 'POINT', (0.0, -2.5, 3.0), 120, (0.55, 0.45, 1.0), 0.6)
    fl.parent = C['sv'].obj['root']
    key_hide(fl, 69.3, 73.0)
    build_cameras(C, scene)
    fr = setup_world(scene)
    scene.render.engine = 'CYCLES'
    scene.view_layers[0].use_pass_mist = True
    setup_compositor(scene, fr)
    setup_render(scene, opts)
    if opts.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opts.save_blend))
    os.makedirs(opts.out, exist_ok=True)
    def is_black(f):
        t = T(f)
        return any(a <= t < b for a, b in BLACK)
    starts = [(F(sh[0]), i) for i, sh in enumerate(SHOTS)]
    cam_objs = [bpy.data.objects['CAM%02d' % (i + 1)] for i in range(len(SHOTS))]
    def cam_for(f):
        best = 0
        for f0, i in starts:
            if f0 <= f: best = i
        return cam_objs[best]
    if opts.mode == 'preview':
        frames = [F((s[0] + s[1]) / 2) for s in SHOTS]
        mine = frames[opts.shard::opts.shards]
    else:
        _cost = {}
        _cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frame_cost.txt')
        if os.path.exists(_cp):
            for _l in open(_cp):
                _p = _l.split()
                if len(_p) == 2: _cost[int(_p[0])] = float(_p[1])
        def wgt(f):
            if f in _cost: return _cost[f]
            if _cost and is_black(f): return 0.5
            t = T(f)
            if is_black(f): return 0.05
            if t < 20: return 3.2
            if 75 <= t < 105: return 2.4
            return 1.0
        allf = list(range(1, NFRAMES + 1))
        tot = sum(wgt(f) for f in allf)
        lo, hi = tot * opts.shard / opts.shards, tot * (opts.shard + 1) / opts.shards
        acc, mine = 0.0, []
        for f in allf:
            mid = acc + wgt(f) / 2
            if lo <= mid < hi: mine.append(f)
            acc += wgt(f)
    print("SHARD", opts.shard, "frames", len(mine), mine[:2], mine[-2:], flush=True)
    import time, shutil
    blk = None
    outdir = os.path.abspath(opts.out)
    for f in mine:
        path = os.path.join(outdir, 'f_%05d.png' % f)
        if opts.mode != 'preview' and is_black(f):
            if blk is None:
                img = bpy.data.images.new('blk', scene.render.resolution_x, scene.render.resolution_y)
                img.filepath_raw = os.path.join(outdir, '_black.png'); img.file_format = 'PNG'; img.save()
                blk = img.filepath_raw
            shutil.copy(blk, path)
            continue
        t0 = time.time()
        scene.frame_set(f)
        scene.camera = cam_for(f)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, "%.1fs" % (time.time() - t0), flush=True)
    if blk and os.path.exists(blk): os.remove(blk)

main()
