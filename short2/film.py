# WRONG CAT - 22 s vertical (9:16) Minecraft-style short, built 100% in code with Blender (bpy).
# Usage: blender -b -P short2/film.py -- --mode preview|draft|full --shard 0 --shards 6 --out out
# Reuses the helper library (math, keyframes, materials, mesh builder, character rig) from survivor/film.py.
import bpy, math, random, sys, os, argparse
from mathutils import Vector, Quaternion

_HERE = os.path.dirname(os.path.abspath(__file__))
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

# ------------------------------------------------------------------ timing
FPS = 30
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
    aura = light(ch.name + "_aura", 'POINT', (0, 0.6, 1.2), 140, (1.0, 0.35, 0.05), 0.4)
    aura.parent = ch.obj['root']

# ------------------------------------------------------------------ cat (custom rig)
class Cat:
    def __init__(self, loc, heading):
        self.loc, self.heading = loc, heading
    def build(self):
        fur = mat_block('cat_fur', srgb('#e8a24a'), var=0.18)
        stripe = mat_block('cat_stripe', srgb('#9a5a1c'), var=0.12)
        white = mat_block('cat_white', (0.85, 0.82, 0.78), var=0.06)
        eye = mat_emit('cat_eye', (0.35, 1.0, 0.3), 2.2)
        pupil = mat_block('cat_pupil', (0.01, 0.01, 0.01), var=0.0)
        nose = mat_block('cat_nose', srgb('#e88aa0'), var=0.05)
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
        roll = Track([(0, 0), (14.0, 0), (14.3, 12), (20, 12)])
        write_keys(self.head, 'rotation_euler', 0, fr, [math.radians(pitch(T(f))) for f in fr])
        write_keys(self.head, 'rotation_euler', 2, fr, [math.radians(yaw(T(f))) for f in fr])
        write_keys(self.head, 'rotation_euler', 1, fr, [math.radians(roll(T(f))) for f in fr])
        sw = [math.radians(25 * math.sin(T(f) * (2.0 if T(f) < 13.6 else 5.5))) for f in fr]
        write_keys(self.tail, 'rotation_euler', 2, fr, sw)
        write_keys(self.tail, 'rotation_euler', 0, fr, [math.radians(15 + (35 if T(f) > 13.6 else 0)) for f in fr])
    def head_pt(self):
        return Vector((self.loc[0], self.loc[1] - 0.3, 0.4))

# ------------------------------------------------------------------ SET: village edge at night
CAGE = (1.25, 0.7)
BED = (-1.7, -0.4)

def oak(mb, x, y, h, log, leaf):
    mb.box(x, y, h / 2, 1, 1, h, log)
    for z, r in ((h - 1, 2), (h, 2), (h + 1, 1), (h + 2, 1)):
        mb.box(x, y, z + 0.5, 2 * r + 1, 2 * r + 1, 1, leaf)

def build_set(opts):
    rnd = random.Random(21)
    grass = mat_block('grass', srgb('#4f8a2b'), var=0.22)
    grass2 = mat_block('grass_dark', srgb('#3d6e22'), var=0.22)
    dirt = mat_block('dirt', srgb('#6b4a2f'), var=0.2)
    path = mat_block('dirt_path', srgb('#8a6a3e'), var=0.18)
    log = mat_block('oak_log', srgb('#6b5032'), var=0.25)
    leaf = mat_block('oak_leaf', srgb('#2f6a1e'), var=0.3)
    plank = mat_block('oak_plank', srgb('#a27b48'), var=0.15)
    cobble = mat_block('cobble', srgb('#77777a'), var=0.3)
    iron = mat_block('iron_bar', srgb('#c9ccd1'), var=0.06, rough=0.35, metallic=0.85)
    wool = mat_block('red_wool', srgb('#a3262a'), var=0.12)
    glass = mat_emit('window_warm', (1.0, 0.62, 0.25), 6.0)
    lantern = mat_emit('lantern', (1.0, 0.7, 0.3), 10.0)
    mb = MB()
    ground(mb, -70, 70, -70, 70, 0, grass)
    for i in range(260):
        x, y = rnd.randint(-30, 30), rnd.randint(-40, 25)
        mb.box(x + 0.5, y + 0.5, -0.495, 1, 1, 1, grass2 if rnd.random() < 0.7 else dirt)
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
    mb.box(hx, hy, 4.5, 8, 6, 1, log)
    mb.box(hx, hy, 5.5, 6, 4, 1, log)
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
    mb.box(BED[0], BED[1], 0.25, 0.6, 0.6, 0.04, mat_block('wool_dent', srgb('#7c1a1e'), var=0.1))
    mb.box(BED[0] + 0.9, BED[1] - 0.2, 0.06, 0.3, 0.3, 0.12, iron)
    # dropped fish item
    fish = mat_block('fish', srgb('#6aa7c9'), var=0.1); fin = mat_block('fish_fin', srgb('#d98c3e'), var=0.1)
    mb.box(BED[0] + 0.6, BED[1] - 0.9, 0.04, 0.32, 0.12, 0.06, fish)
    mb.box(BED[0] + 0.8, BED[1] - 0.9, 0.04, 0.08, 0.18, 0.06, fin)
    # stump the raider stands next to
    mb.box(3.6, 1.6, 0.35, 0.9, 0.9, 0.7, log)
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
        emit_box('lantern_%d' % int(x * 10), (0.22, 0.22, 0.26), (x, y, 1.65), (1.0, 0.7, 0.3), 10.0)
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
        mv = MB(); mv.box(0, -5, 6, 60, 70, 12, mat_volume('night_haze', (0.6, 0.7, 0.95), 0.012))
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
    skin = MATS['steve_skin']
    fr = [1, F(7.3), F(7.9), NFRAMES]
    base = PAL['steve']['skin']; red = (0.62, 0.06, 0.04)
    mat_color_key(skin, fr, [base, base, red, red])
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
    crack = mat_block('dirt_chunk', srgb('#5a3d24'), var=0.2)
    grass = MATS['grass']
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
            q2 = q + Vector((noise1(t, i * 7 + 1, (1.1, 2.7, 7.3)), noise1(t, i * 7 + 2, (1.3, 3.1, 6.7)),
                             0.7 * noise1(t, i * 7 + 3, (0.9, 2.3, 8.1)))) * shake * k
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
    bg.inputs[0].default_value = (0.012, 0.02, 0.06, 1)
    bg.inputs[1].default_value = 1.0
    moon = light('moonlight', 'SUN', (0, 0, 50), 2.2, (0.62, 0.72, 1.0))
    moon.rotation_euler = (math.radians(50), 0, math.radians(165))
    moon.data.angle = math.radians(2)
    # after the drop the world turns hotter: warm rim from the nether aura direction + red sky tint
    fr = [1, F(DROP) - 1, F(DROP), NFRAMES]
    for i, (a, b) in enumerate(zip((0.012, 0.02, 0.06), (0.05, 0.012, 0.02))):
        write_keys(w.node_tree, 'nodes["Background"].inputs[0].default_value', i, fr, [a, a, b, b], 'CONSTANT')
    w.mist_settings.falloff = 'QUADRATIC'; w.mist_settings.start = 10; w.mist_settings.depth = 70

def setup_compositor(scene):
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    fog = nt.nodes.new('CompositorNodeRGB'); fog.outputs[0].default_value = (0.03, 0.045, 0.09, 1)
    mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.55
    mix = nt.nodes.new('CompositorNodeMixRGB')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.threshold = 0.8; gl.size = 8; gl.mix = -0.45
    cc = nt.nodes.new('CompositorNodeColorCorrection')
    cc.master_saturation = 1.25; cc.master_contrast = 1.06
    ld = nt.nodes.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = 0.008
    out = nt.nodes.new('CompositorNodeComposite')
    L = nt.links
    L.new(rl.outputs['Mist'], mul.inputs[0])
    L.new(mul.outputs[0], mix.inputs[0]); L.new(rl.outputs['Image'], mix.inputs[1]); L.new(fog.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], gl.inputs['Image']); L.new(gl.outputs[0], cc.inputs['Image'])
    L.new(cc.outputs['Image'], ld.inputs['Image']); L.new(ld.outputs['Image'], out.inputs['Image'])

def setup_render(scene, opts):
    r = scene.render
    r.engine = 'CYCLES'
    cy = scene.cycles
    cy.device = 'CPU'
    q = {'preview': (540, 960, 32), 'draft': (360, 640, 16), 'full': (720, 1280, 40), 'native': (1080, 1920, 40)}[opts.mode]
    r.resolution_x, r.resolution_y, cy.samples = q
    r.resolution_percentage = 100
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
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
        vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'
    except Exception:
        try: vs.view_transform = 'Filmic'; vs.look = 'Medium High Contrast'
        except Exception: pass
    vs.exposure = 1.25
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'


def hook_fx():
    """cold open: padlock slams shut on the cage, red Minecraft-style flash"""
    cx, cy = CAGE
    iron = MATS.get('iron_bar') or mat_block('lock_iron', (0.3, 0.3, 0.32), var=0.05, metallic=0.85)
    m = MB(); m.box(0, 0, -0.08, 0.06, 0.16, 0.18, iron); m.box(0, 0, 0.06, 0.04, 0.12, 0.1, iron)
    lock = m.build('padlock', loc=(cx + 0.2, cy - 0.5, 0.55))
    write_keys(lock, 'rotation_euler', 0, [1, 4, 6, 8, 10, 640, 646, 652, 660], [math.radians(-70), math.radians(-60), 0.0, math.radians(8), 0.0, 0.0, math.radians(-85), math.radians(-66), math.radians(-70)])
    write_keys(lock, 'location', 2, [1, 5, 6, 8, 640, 646, 652, 660], [0.75, 0.62, 0.55, 0.56, 0.56, 0.82, 0.74, 0.75])
    fl = light('lock_flash', 'POINT', (cx - 0.35, cy - 0.9, 0.7), 0, (1.0, 0.04, 0.03), 0.3)
    write_keys(fl.data, 'energy', -1, [1, 5, 6, 9, 13, 14, 17, 30, 644, 646, 650, 660], [0, 0, 110, 0, 0, 50, 0, 0, 0, 90, 0, 0])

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
    opts = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build_set(opts)
    C = make_characters()
    build_cast(C)
    cat = Cat((CAGE[0], CAGE[1], 0.04), 180.0); cat.build(); cat.animate()
    embers(C['ns'], DROP, 20.2)
    stomp_fx(C)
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
    if opts.frames:
        allf = [int(x) for x in opts.frames.split(',')]
        mine = allf[opts.shard::opts.shards]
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
        scene.render.filepath = os.path.join(outdir, 'f_%05d.png' % f)
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, "%.1fs" % (time.time() - t0), flush=True)
    # missing / empty frame check for this shard
    bad = [f for f in mine if not os.path.exists(os.path.join(outdir, 'f_%05d.png' % f))
           or os.path.getsize(os.path.join(outdir, 'f_%05d.png' % f)) < 1024]
    print("CHECK shard", opts.shard, "expected", len(mine), "bad", bad, flush=True)
    if bad:
        raise SystemExit("missing/empty frames: %s" % bad)

main()
