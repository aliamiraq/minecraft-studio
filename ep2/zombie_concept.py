# Ep2 zombie concept stills - original blocky undead ("ROTWALKER"), 100% code, Blender bpy.
# Usage: blender -b -P ep2/zombie_concept.py -- --out out
import bpy, math, random, sys, os, argparse
from mathutils import Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = open(os.path.join(_HERE, '..', 'survivor', 'film.py')).read().rsplit('\nmain()', 1)[0]
exec(compile(_LIB, 'survivor_lib', 'exec'), globals())

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--out', default='out'); ap.add_argument('--samples', type=int, default=96)
opts = ap.parse_args(argv)

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
P = 0.0625

# ---------------- palette (original: ash-green rot, torn rust shirt, one dead eye)
SKIN = mat_block('z_skin', srgb('#5d6b4a'), var=0.18)
SKIN_DK = mat_block('z_skin_dk', srgb('#38432b'), var=0.15)
BONE = mat_block('z_bone', srgb('#d8d2bc'), var=0.08, rough=0.6)
SHIRT = mat_block('z_shirt', srgb('#7c3a1d'), var=0.2)
SHIRT_DK = mat_block('z_shirt_dk', srgb('#3a1a0d'), var=0.2)
PANTS = mat_block('z_pants', srgb('#23232b'), var=0.15)
SHOES = mat_block('z_shoes', srgb('#151515'))
HOLE = mat_block('z_hole', (0.01, 0.008, 0.006), var=0.0, rough=1.0)
# blocky blood: wet, glossy, dark crimson (stylized pixels, not realistic gore)
BLOOD = mat_block('z_blood', srgb('#7a0a0a'), var=0.12, rough=0.18)
BLOOD_DK = mat_block('z_blood_dk', srgb('#3d0404'), var=0.1, rough=0.2)
EYE = mat_emit('z_eye', (1.0, 0.82, 0.15), 30)

def face(m, fy, x0, x1, row, mat, rows=1, d=0.012):
    m.box((x0 + x1) / 2 * P, fy, 0.5 - (row + rows / 2) * P, (x1 - x0) * P, d, rows * P, mat)

root = empty('z_root')
# torso (with torn hole + blood stains)
m = MB(); m.box(0, 0, 1.125, 0.5, 0.25, 0.75, SHIRT)
fy = 0.125 + 0.004
for (x, z, w, h, mt) in [(-0.12, 1.30, 0.12, 0.12, HOLE), (0.1, 0.95, 0.1, 0.18, SHIRT_DK), (-0.16, 0.86, 0.14, 0.06, SKIN),
                         (0.04, 1.36, 0.18, 0.08, BLOOD), (0.08, 1.26, 0.0625, 0.14, BLOOD), (0.08, 1.15, 0.0625, 0.08, BLOOD_DK),
                         (-0.02, 1.42, 0.12, 0.06, BLOOD_DK)]:
    m.box(x, fy, z, w, 0.012, h, mt)
m.build('z_torso', root)
# legs (one stiff, one bent)
for side, rx in ((-1, -8), (1, 14)):
    piv = empty('z_leg%d' % side, (side * 0.125, 0, 0.75), root); piv.rotation_euler = (math.radians(rx), 0, 0)
    m = MB(); m.box(0, 0, -0.32, 0.25, 0.25, 0.64, PANTS); m.box(0, 0, -0.69, 0.252, 0.252, 0.12, SHOES)
    m.box(side * 0.02, 0.127, -0.25, 0.12, 0.01, 0.1, HOLE)
    m.build('z_legm%d' % side, piv)
# arms reaching forward, skin forearms, bloody hands
for side, rx, rz in ((-1, -82, 6), (1, -96, -4)):
    piv = empty('z_arm%d' % side, (side * 0.375, 0, 1.4), root); piv.rotation_euler = (math.radians(rx), math.radians(rz * 0.5), math.radians(rz))
    m = MB()
    m.box(0, 0, -0.1, 0.26, 0.26, 0.24, SHIRT)
    m.box(0, 0, -0.42, 0.25, 0.25, 0.42, SKIN)
    m.box(0, 0, -0.64, 0.252, 0.252, 0.06, SKIN_DK)
    m.box(0, 0, -0.69, 0.256, 0.256, 0.06, BLOOD)
    m.box(0.06 * side, 0.128, -0.6, 0.0625, 0.01, 0.12, BLOOD)
    if side == 1: m.box(0.129, 0.0, -0.35, 0.01, 0.12, 0.12, BONE)
    m.build('z_armm%d' % side, piv)
# head: tilted, sunken eye, broken jaw, blood running from mouth to chin
head = empty('z_head', (0, 0, 1.5), root); head.rotation_euler = (math.radians(-8), math.radians(10), math.radians(-6))
m = MB(); m.box(0, 0, 0.25, 0.5, 0.5, 0.5, SKIN)
fy = 0.25 + 0.004
face(m, fy, -4, -2, 1, SKIN_DK); face(m, fy, 2, 4, 0, SKIN_DK, 2); face(m, fy, -4, -3, 6, SKIN_DK, 2)
face(m, fy, -3, -1, 4, HOLE); face(m, fy, -3, -2, 3, SKIN_DK)          # left: dark empty socket
face(m, fy, 1, 3, 4, EYE)                                               # right: single glowing eye
face(m, fy, 1, 4, 3, SKIN_DK)                                           # heavy brow over it
face(m, fy, -1, 1, 5, SKIN_DK)
face(m, fy, -3, 3, 6, HOLE); face(m, fy, -2, -1, 6, BONE); face(m, fy, 1, 2, 6, BONE)  # jaw + teeth
face(m, fy, -2, 3, 7, BLOOD, d=0.016); face(m, fy, -1, 0, 8, BLOOD, d=0.016); face(m, fy, 1, 2, 8, BLOOD_DK, d=0.016)
face(m, fy, 2, 3, 2, BLOOD, d=0.014)                                     # forehead wound
m.box(0.25 + 0.004, 0.06, 0.32, 0.012, 0.12, 0.12, BLOOD_DK)             # side gash
m.build('z_headm', head)
el = light('z_eyeglow', 'POINT', (0.12, 0.45, 0.22), 4, (1.0, 0.8, 0.2), 0.05); el.parent = head
root.rotation_euler = (0, 0, math.radians(180 + 12))   # face toward -Y (camera)
root.location = (0, 0, 0)

# blood drips falling from chin + puddle of pixels on the ground
rnd = random.Random(4)
m = MB()
for i in range(5):
    m.box(rnd.uniform(-0.06, 0.06), -0.33, 1.38 - i * 0.11 - rnd.uniform(0, 0.04), 0.05, 0.05, 0.05, BLOOD)
for i in range(26):
    r = rnd.uniform(0, 0.55); a = rnd.uniform(0, 6.28)
    m.box(round(r * math.cos(a) / P) * P, -0.35 + round(r * math.sin(a) / P) * P, 0.004, P, P, 0.008, BLOOD if i % 3 else BLOOD_DK)
m.build('z_blood_fx')

# ---------------- set: grass/dirt blocks, dead trees, fence, cabin wall behind
GRASS = mat_block('grass', srgb('#2f4a22'), var=0.2); DIRT = mat_block('dirt', srgb('#4a3423'), var=0.2)
LOG = mat_block('log', srgb('#3b2a1a'), var=0.2); PLANK = mat_block('plank', srgb('#6b4a2c'), var=0.18)
LEAF = mat_block('leaf', srgb('#1c2a16'), var=0.25)
mb = MB()
for x in range(-12, 13):
    for y in range(-8, 30):
        h = 0 if abs(x) < 4 and y < 6 else (1 if rnd.random() < 0.08 else 0)
        mb.box(x, y, -0.5 + h, 1, 1, 1, GRASS if rnd.random() > 0.15 else DIRT)
for (x, y, hh) in [(-4, 6, 6), (5, 9, 7), (-7, 14, 8), (8, 16, 6), (-2, 20, 9), (3, 24, 7)]:
    for z in range(hh): mb.box(x, y, 0.5 + z, 1, 1, 1, LOG)
    for dx, dy, dz in [(1, 0, hh - 1), (-1, 0, hh - 2), (0, 1, hh), (1, 1, hh)]: mb.box(x + dx, y + dy, 0.5 + dz, 1, 1, 1, LEAF)
for x in range(-6, 7):
    mb.box(x * 0.5 + 0.0, 4.0, 0.75, 0.25, 0.25, 1.5, PLANK)
mb.box(0, 4.0, 1.2, 6.5, 0.12, 0.18, PLANK)
mb.build('set')

# ---------------- world + light (Hardcore Horror profile: crushed blacks, cyan rim, warm low key)
w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.008, 0.018, 1)
moon = light('moon', 'SUN', (0, 0, 30), 1.4, (0.55, 0.75, 1.0)); moon.rotation_euler = (math.radians(55), 0, math.radians(20)); moon.data.angle = math.radians(1.5)
rim = light('rim', 'AREA', (0.4, 2.2, 2.6), 160, (0.25, 0.85, 1.0), 1.2); aim(rim, (0, 0, 1.4))
key = light('key', 'AREA', (-1.6, -2.4, 0.6), 55, (1.0, 0.45, 0.2), 0.8); aim(key, (0, 0, 1.5))
fill = light('fill', 'POINT', (1.8, -2.0, 2.4), 6, (0.4, 0.5, 0.9), 0.5)

r = scene.render; r.engine = 'CYCLES'; scene.cycles.device = 'CPU'
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 50
scene.cycles.samples = opts.samples; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - High Contrast'
except Exception: pass
scene.view_settings.exposure = 0.6
scene.view_layers[0].use_pass_mist = True
w.mist_settings.start = 4; w.mist_settings.depth = 30

def shot(name, loc, target, lens, roll=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.dof.use_dof = True
    cd.dof.focus_distance = (Vector(loc) - Vector(target)).length; cd.dof.aperture_fstop = 2.0
    c = bpy.data.objects.new(name, cd); scene.collection.objects.link(c); c.location = loc; aim(c, target)
    c.rotation_euler.rotate_axis('Z', math.radians(roll))
    scene.camera = c; os.makedirs(opts.out, exist_ok=True)
    r.filepath = os.path.join(opts.out, name + '.png'); bpy.ops.render.render(write_still=True)

shot('zombie_face', (0.25, -1.6, 1.78), (0.02, -0.05, 1.72), 85, 3)
shot('zombie_full', (0.6, -4.2, 0.45), (0.0, 0, 1.1), 28, -4)
