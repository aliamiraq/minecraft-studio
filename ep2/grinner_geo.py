# GRINNER v6 - geometry + skeleton + poses, pure Python (no bpy) so it can be checked outside Blender.
# Original code model; creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0.
# Emaciated olive-green humanoid: small tall narrow skull with hollow cheeks, deep uneven sockets with tiny white
# pupils, jaw hanging open in an ear-to-ear grin of crooked dirty teeth on red-black gums, visible ribs, sharp
# collarbones, spine ridge, sunken belly, very long thin arms with knobby elbows and long bony fingers.
# Low-poly faceted (flat shaded) to sit in the blocky world. Blood on it = blocky cubes only.
#
# Rest pose: standing straight, arms hanging, facing -Y, Z up, feet at z=0. Each part is built in its JOINT's
# local frame (rest rotations are zero, so local axes = world axes). Rotations are Euler XYZ in degrees
# (matrix = Rz @ Ry @ Rx, same as Blender's 'XYZ' mode). For a joint whose child hangs down (-Z), +X swings it
# backward (+Y); for the spine / neck (+Z), +X pitches it forward (-Y).
import math, random

# ------------------------------------------------------------------ skeleton
JOINTS = [  # name, parent, rest offset from parent
    ('root', None, (0, 0, 0)),
    ('hips', 'root', (0, 0, 1.05)),
    ('spine1', 'hips', (0, 0.0, 0.10)),
    ('spine2', 'spine1', (0, 0.0, 0.26)),
    ('neck', 'spine2', (0, -0.01, 0.40)),
    ('head', 'neck', (0, -0.02, 0.15)),
    ('jaw', 'head', (0, 0.025, 0.035)),
]
for _s, _sx in (('L', 1), ('R', -1)):
    JOINTS += [
        ('sh' + _s, 'spine2', (_sx * 0.19, 0.015, 0.345)),
        ('el' + _s, 'sh' + _s, (0, 0, -0.56)),
        ('wr' + _s, 'el' + _s, (0, 0, -0.55)),
        ('th' + _s, 'hips', (_sx * 0.105, 0.0, -0.03)),
        ('kn' + _s, 'th' + _s, (0, 0, -0.48)),
        ('an' + _s, 'kn' + _s, (0, 0, -0.47)),
    ]
JMAP = {j[0]: j for j in JOINTS}
CHILDREN = {}
for _n, _p, _o in JOINTS: CHILDREN.setdefault(_p, []).append(_n)

# ------------------------------------------------------------------ tiny matrix lib (4x4 row-major lists)
def m_mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def m_t(x, y, z): return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]
def m_rx(a): c, s = math.cos(a), math.sin(a); return [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]]
def m_ry(a): c, s = math.cos(a), math.sin(a); return [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]]
def m_rz(a): c, s = math.cos(a), math.sin(a); return [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
def m_eul(r): return m_mul(m_rz(math.radians(r[2])), m_mul(m_ry(math.radians(r[1])), m_rx(math.radians(r[0]))))
def m_ap(m, p): return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3))

def fk(pose, root_loc=(0, 0, 0), root_rot=(0, 0, 0)):
    """pose: {joint: (rx, ry, rz) deg}. returns {joint: 4x4 world matrix}"""
    W = {}
    def walk(n, parent_m):
        _, p, o = JMAP[n]
        if n == 'root': local = m_mul(m_t(*root_loc), m_eul(root_rot))
        else: local = m_mul(m_t(*o), m_eul(pose.get(n, (0, 0, 0))))
        W[n] = m_mul(parent_m, local) if parent_m else local
        for c in CHILDREN.get(n, []): walk(c, W[n])
    walk('root', None)
    return W

# points (joint-local) used for ground contact / camera aiming
POINTS = {
    'head_c': ('head', (0, -0.03, 0.12)),       # face centre (between eyes / nose)
    'mouth': ('head', (0, -0.11, -0.02)),
    'chin': ('jaw', (0, -0.08, -0.24)),
    'tipL': ('wrL', (0, -0.04, -0.33)), 'tipR': ('wrR', (0, -0.04, -0.33)),
    'palmL': ('wrL', (0, 0, -0.07)), 'palmR': ('wrR', (0, 0, -0.07)),
    'toeL': ('anL', (0, -0.21, -0.065)), 'toeR': ('anR', (0, -0.21, -0.065)),
    'heelL': ('anL', (0, 0.04, -0.065)), 'heelR': ('anR', (0, 0.04, -0.065)),
    'kneeL': ('knL', (0, -0.03, 0)), 'kneeR': ('knR', (0, -0.03, 0)),
    'chest': ('spine2', (0, -0.05, 0.2)), 'back': ('spine2', (0, 0.12, 0.25)), 'pelvis': ('hips', (0, 0, 0)),
}
def point(W, name):
    j, p = POINTS[name]; return m_ap(W[j], p)

# ------------------------------------------------------------------ mesh builders
class Mesh:
    def __init__(self, seed=6):
        self.parts = {}            # joint -> {'v': [], 'f': [], 'm': []}
        self.r = random.Random(seed)
    def _p(self, j):
        return self.parts.setdefault(j, {'v': [], 'f': [], 'm': []})
    def add(self, j, verts, faces, mat):
        P = self._p(j); b = len(P['v'])
        P['v'] += [tuple(v) for v in verts]
        for f in faces: P['f'].append(tuple(b + i for i in f)); P['m'].append(mat if isinstance(mat, str) else mat[0])
    # ---- elliptical loft along Z (vertical parts); rings: (z, cx, cy, rx, ry)
    def loft(self, j, rings, mat, n=8, jit=0.06, cap0=None, cap1=None, phase=0.0, sq=1.0):
        V, Fc, M = [], [], []
        for (z, cx, cy, rx, ry) in rings:
            for k in range(n):
                a = 2 * math.pi * k / n + phase
                ca, sa = math.cos(a), math.sin(a)
                if sq != 1.0:   # squarish cross-section (blockier)
                    ca = math.copysign(abs(ca) ** sq, ca); sa = math.copysign(abs(sa) ** sq, sa)
                kk = 1 + self.r.uniform(-jit, jit)
                V.append((cx + rx * ca * kk, cy + ry * sa * kk, z + self.r.uniform(-jit, jit) * 0.01))
        for i in range(len(rings) - 1):
            for k in range(n):
                a0, a1 = i * n + k, i * n + (k + 1) % n
                Fc.append((a0, a1, a1 + n, a0 + n)); M.append(mat)
        P = self._p(j); b = len(P['v']); P['v'] += V
        for f, m in zip(Fc, M): P['f'].append(tuple(b + q for q in f)); P['m'].append(m)
        if cap0:
            P['f'].append(tuple(b + k for k in reversed(range(n)))); P['m'].append(cap0)
        if cap1:
            o = (len(rings) - 1) * n; P['f'].append(tuple(b + o + k for k in range(n))); P['m'].append(cap1)
    # ---- tube along an arbitrary polyline (parallel-transport frames); radii per point (r or (ra, rb))
    def tube(self, j, pts, radii, mat, n=5, cap=True, jit=0.0, tip=False):
        def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
        def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
        def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
        def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
        def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        def nrm(a):
            l = math.sqrt(dot(a, a)) or 1.0; return mul(a, 1 / l)
        T = []
        for i in range(len(pts)):
            d = sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]); T.append(nrm(d))
        ref = (0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0)
        u = nrm(cross(T[0], ref)); V = []
        for i, p in enumerate(pts):
            if i > 0:   # transport u
                u = nrm(sub(u, mul(T[i], dot(u, T[i]))))
            v = cross(T[i], u)
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            ra, rb = (r if isinstance(r, tuple) else (r, r))
            for k in range(n):
                a = 2 * math.pi * k / n
                kk = 1 + self.r.uniform(-jit, jit)
                V.append(add(p, add(mul(u, ra * math.cos(a) * kk), mul(v, rb * math.sin(a) * kk))))
        F = []
        for i in range(len(pts) - 1):
            for k in range(n):
                a0, a1 = i * n + k, i * n + (k + 1) % n
                F.append((a0, a1, a1 + n, a0 + n))
        if cap:
            F.append(tuple(reversed(range(n))))
            o = (len(pts) - 1) * n; F.append(tuple(o + k for k in range(n)))
        self.add(j, V, F, mat)
    def box(self, j, c, s, mat, rot=(0, 0, 0)):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        R = m_eul(rot); V = []
        for dx, dy, dz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            p = m_ap(R, (dx * hx, dy * hy, dz * hz)); V.append((c[0] + p[0], c[1] + p[1], c[2] + p[2]))
        F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(j, V, F, mat)
    def knob(self, j, c, r, mat, sc=(1, 1, 1)):
        """low-poly faceted lump (octahedron-ish, 14 verts)"""
        rr = self.r
        V = [(c[0] + sc[0] * r * x * rr.uniform(0.85, 1.15), c[1] + sc[1] * r * y * rr.uniform(0.85, 1.15), c[2] + sc[2] * r * z * rr.uniform(0.85, 1.15))
             for (x, y, z) in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                               (.6, .6, .6), (-.6, .6, .6), (.6, -.6, .6), (-.6, -.6, .6), (.6, .6, -.6), (-.6, .6, -.6), (.6, -.6, -.6), (-.6, -.6, -.6))]
        # triangles of the cuboctahedral hull: each corner vert (6..13) with its three axis neighbours
        F = []
        corner = {6: (0, 2, 4), 7: (1, 4, 2), 8: (0, 4, 3), 9: (1, 3, 4), 10: (0, 5, 2), 11: (1, 2, 5), 12: (0, 3, 5), 13: (1, 5, 3)}
        for cidx, (a, b, cc) in corner.items():
            F += [(cidx, a, b), (cidx, b, cc), (cidx, cc, a)]
        # fill the faces between corners sharing an axis pair
        F += [(0, 6, 2, 10), (2, 7, 1, 11), (1, 9, 3, 13), (3, 8, 0, 12), (4, 6, 0, 8), (4, 7, 2, 6), (4, 9, 1, 7), (4, 8, 3, 9),
              (5, 10, 2, 11), (5, 11, 1, 13), (5, 13, 3, 12), (5, 12, 0, 10)]
        F = [f for f in F if len(f) == 4]  # quads only (triangles above overlap them; keep the cleaner quad hull)
        self.add(j, V, F, mat)

# ------------------------------------------------------------------ the model
def build(seed=6, blood=True):
    M = Mesh(seed); r = random.Random(seed + 1)
    S = 'skin'
    # ---------------- pelvis (hips joint, z from -0.12 to 0.10)
    M.loft('hips', [(-0.13, 0, 0.0, 0.07, 0.05), (-0.08, 0, 0.0, 0.125, 0.08), (0.0, 0, 0.005, 0.15, 0.09), (0.07, 0, 0.0, 0.13, 0.08), (0.11, 0, 0.005, 0.11, 0.07)],
           S, n=8, jit=0.05, cap0=S, cap1=S)
    for sx in (-1, 1):   # sharp iliac crests sticking out at the front of the hips
        M.box('hips', (sx * 0.12, -0.055, 0.045), (0.05, 0.04, 0.03), S, rot=(0, sx * 25, sx * -20))
    # ---------------- belly (spine1, 0 -> 0.26): sunken, narrow waist, front pulled in
    M.loft('spine1', [(-0.01, 0, 0.005, 0.11, 0.07), (0.06, 0, 0.018, 0.085, 0.052), (0.13, 0, 0.022, 0.08, 0.05), (0.2, 0, 0.012, 0.1, 0.062), (0.27, 0, 0.0, 0.125, 0.08)],
           S, n=8, jit=0.05)
    # ---------------- rib cage (spine2, 0 -> 0.42)
    M.loft('spine2', [(-0.01, 0, 0.0, 0.125, 0.08), (0.08, 0, -0.008, 0.15, 0.1), (0.18, 0, -0.012, 0.158, 0.105), (0.28, 0, -0.005, 0.152, 0.098),
                      (0.35, 0, 0.005, 0.125, 0.082), (0.4, 0, 0.01, 0.088, 0.062), (0.43, 0, 0.0, 0.05, 0.045)], S, n=10, jit=0.04, cap1=S)
    # ribs: thin raised bars wrapping from the spine round the sides to the sternum, sloping down to the front
    for i in range(7):
        z0 = 0.33 - i * 0.045
        sc = 1.0 + 0.04 * math.sin(i / 6 * math.pi)
        rx = 0.148 * sc + 0.006; ry = 0.099 * sc + 0.006
        for sx in (-1, 1):
            pts = []
            for kk in range(8):
                u = kk / 7.0
                a = math.radians(95 - 175 * u)          # 95 deg (back) -> -80 deg (front)
                pts.append((sx * rx * math.cos(a) * (0.98 + 0.04 * math.sin(u * 3)), ry * -math.sin(a) * 1.0 + 0.0, z0 - 0.07 * u * u - 0.01 * i * u))
            # in local terms: y = -ry*sin(a): a=95 -> back (+y)? fix sign so back is +Y
            pts = [(p[0], -p[1], p[2]) for p in pts]
            M.tube('spine2', pts, [0.011] * len(pts), S, n=4)
    # sternum + collarbones (sharp) + shoulder blades + spine ridge
    M.tube('spine2', [(0, -0.1, 0.39), (0, -0.112, 0.28), (0, -0.108, 0.17)], [0.014, 0.012, 0.009], S, n=4)
    for sx in (-1, 1):
        M.tube('spine2', [(sx * 0.02, -0.075, 0.415), (sx * 0.09, -0.08, 0.42), (sx * 0.17, -0.04, 0.395)], [0.016, 0.015, 0.018], S, n=4)
        M.knob('spine2', (sx * 0.095, 0.085, 0.3), 0.06, S, sc=(1.1, 0.45, 1.3))           # shoulder blade
        M.knob('spine2', (sx * 0.16, 0.01, 0.37), 0.036, S, sc=(1.0, 1.0, 0.8))            # small bony shoulder
    for i in range(9):   # vertebrae along the back (spine2)
        z = 0.42 - i * 0.05
        M.box('spine2', (0, 0.09 + 0.012 * math.sin(i * 0.5), z), (0.028, 0.035, 0.03), S, rot=(r.uniform(-8, 8), 0, r.uniform(-6, 6)))
    for i in range(6):   # lumbar vertebrae (spine1) - stick out of the bony back
        M.box('spine1', (0, 0.066 + 0.006 * math.sin(i), 0.25 - i * 0.05), (0.03, 0.035, 0.032), S, rot=(r.uniform(-8, 8), 0, 0))
    for i in range(2):
        M.box('hips', (0, 0.08, 0.08 - i * 0.06), (0.032, 0.03, 0.03), S)
    # ---------------- neck (thin, tendons, Adam's apple)
    M.loft('neck', [(-0.02, 0, 0.0, 0.05, 0.045), (0.06, 0, 0.0, 0.036, 0.036), (0.12, 0, -0.005, 0.038, 0.04), (0.17, 0, -0.005, 0.044, 0.045)], S, n=7, jit=0.06)
    for sx in (-1, 1):
        M.tube('neck', [(sx * 0.045, -0.035, -0.01), (sx * 0.03, -0.03, 0.07), (sx * 0.035, 0.0, 0.15)], [0.012, 0.01, 0.01], S, n=4)
    M.knob('neck', (0, -0.038, 0.07), 0.016, S)
    for i in range(3): M.box('neck', (0, 0.038, 0.02 + i * 0.05), (0.022, 0.02, 0.025), S)
    # ---------------- head: small, narrow, tall skull; hollow cheeks; heavy slanted brow; long hanging jaw
    # cranium + upper jaw (head joint, z from -0.04 to 0.30), face at -Y
    M.loft('head', [(-0.035, 0, 0.0, 0.092, 0.098), (0.0, 0, 0.0, 0.098, 0.103), (0.04, 0, 0.004, 0.072, 0.098),     # hollow cheeks
                    (0.085, 0, 0.0, 0.086, 0.104), (0.135, 0, 0.016, 0.084, 0.116), (0.18, 0, 0.03, 0.08, 0.128),
                    (0.215, 0, 0.042, 0.072, 0.124), (0.24, 0, 0.05, 0.058, 0.106), (0.256, 0, 0.054, 0.034, 0.07), (0.263, 0, 0.055, 0.01, 0.018)],
           S, n=10, jit=0.045, cap0='mouth', phase=math.pi / 10)
    # brow ridge: slanted down towards the middle (angry), overhangs the sockets
    for sx in (-1, 1):
        M.box('head', (sx * 0.04, -0.1, 0.132), (0.062, 0.042, 0.024), S, rot=(14, 0, sx * -15))
        M.knob('head', (sx * 0.066, -0.075, 0.066), 0.022, S, sc=(0.8, 1.0, 0.7))        # sharp cheekbones
        M.box('head', (sx * 0.093, 0.01, 0.06), (0.014, 0.03, 0.05), S, rot=(0, 0, sx * 10))   # ragged ear nub
    # sockets: deep dark recesses, uneven (left one bigger and lower)
    for sx, w, h, dz in ((1, 0.036, 0.03, 0.0), (-1, 0.03, 0.025, 0.008)):
        M.box('head', (sx * 0.04, -0.1, 0.1 + dz), (w, 0.03, h), 'socket', rot=(0, 0, sx * -8))
        # tiny white pupils, not centred (one looks a bit off)
        M.box('head', (sx * 0.04 + (0.004 if sx > 0 else -0.002), -0.1155, 0.1 + dz - 0.002), (0.0045, 0.004, 0.0045), 'pupil')
    # nose: flat bridge + two dark slit nostrils
    M.box('head', (0, -0.108, 0.07), (0.022, 0.03, 0.05), S, rot=(-12, 0, 0))
    for sx in (-1, 1): M.box('head', (sx * 0.008, -0.118, 0.045), (0.006, 0.01, 0.014), 'socket', rot=(0, 0, sx * 20))
    # upper gum arc (ear to ear, corners curling up into the cheeks) + upper teeth hanging from it
    TEETH = ['tooth0', 'tooth1', 'tooth2', 'tooth3', 'tooth4']
    def arc(z0, rx, ry, cy, curl, nn, a_span=104):
        out = []
        for i in range(nn):
            k = -1 + 2 * i / (nn - 1)
            a = math.radians(a_span * k)
            out.append((rx * math.sin(a), cy - ry * math.cos(a), z0 + curl * k * k, a, k))
        return out
    up = arc(-0.004, 0.1, 0.106, 0.0, 0.05, 25)
    for (x, y, z, a, k) in up:
        M.box('head', (x, y, z + 0.006), (0.024, 0.014, 0.012), 'gum', rot=(0, 0, -math.degrees(a)))
        if r.random() < 0.08: continue                                        # a missing tooth
        L = r.uniform(0.022, 0.05) * (1 - 0.3 * abs(k)) * (1.5 if r.random() < 0.12 else 1.0)
        w = r.uniform(0.008, 0.014)
        M.box('head', (x + r.uniform(-0.002, 0.002), y - 0.002, z - L / 2 + 0.002), (w, 0.009, L), r.choice(TEETH),
              rot=(r.uniform(-14, 14), r.uniform(-18, 18), -math.degrees(a) + r.uniform(-15, 15)))
    # mouth interior plate (dark) just behind the teeth so the open grin reads black inside
    M.loft('head', [(-0.06, 0, 0.012, 0.085, 0.085), (-0.005, 0, 0.012, 0.088, 0.088)], 'mouth', n=10, jit=0.0, cap0='mouth')
    # ---------------- jaw (jaw joint near the ears; hangs open with +X): long U-shaped lower jaw + chin
    JZ = -0.04   # jaw top relative to jaw joint
    M.loft('jaw', [(JZ + 0.005, 0, -0.025, 0.098, 0.1), (JZ - 0.05, 0, -0.03, 0.088, 0.094), (JZ - 0.11, 0, -0.036, 0.07, 0.084),
                   (JZ - 0.17, 0, -0.042, 0.05, 0.07), (JZ - 0.205, 0, -0.048, 0.03, 0.05), (JZ - 0.215, 0, -0.05, 0.012, 0.02)], S, n=10, jit=0.05, cap0=S, cap1='mouth', phase=math.pi / 10)
    lo = arc(JZ + 0.004, 0.096, 0.1, -0.025, 0.035, 23, a_span=100)
    for (x, y, z, a, k) in lo:
        M.box('jaw', (x, y, z - 0.004), (0.022, 0.014, 0.011), 'gum', rot=(0, 0, -math.degrees(a)))
        if r.random() < 0.1: continue
        L = r.uniform(0.016, 0.036) * (1 - 0.3 * abs(k)) * (1.45 if r.random() < 0.12 else 1.0)
        w = r.uniform(0.008, 0.013)
        M.box('jaw', (x + r.uniform(-0.002, 0.002), y - 0.002, z + L / 2 - 0.002), (w, 0.009, L), r.choice(TEETH),
              rot=(r.uniform(-14, 14), r.uniform(-18, 18), -math.degrees(a) + r.uniform(-15, 15)))
    # stretched lip corners (thin dark bands running up the cheeks: the grin reaches the ears)
    for sx in (-1, 1):
        M.tube('head', [(sx * 0.085, -0.055, 0.0), (sx * 0.095, -0.025, 0.035), (sx * 0.09, 0.005, 0.055)], [0.008, 0.007, 0.004], 'gum', n=4)
    # ---------------- arms: very long, thin, knobby elbows and wrists, long bony fingers
    for s, sx in (('L', 1), ('R', -1)):
        M.loft('sh' + s, [(0.03, 0, 0, 0.045, 0.045), (-0.04, 0, 0, 0.04, 0.042), (-0.2, 0, 0, 0.03, 0.033), (-0.42, 0, 0, 0.026, 0.028), (-0.54, 0, 0, 0.034, 0.034)],
               S, n=7, jit=0.07, cap0=S, cap1=S)
        M.knob('el' + s, (0, 0.012, 0), 0.042, S, sc=(0.9, 1.1, 1.0))               # knobby elbow
        M.knob('el' + s, (0, 0.035, 0.005), 0.022, S)                               # pointed elbow tip
        M.loft('el' + s, [(-0.02, 0, 0, 0.032, 0.032), (-0.12, 0, 0, 0.026, 0.028), (-0.35, 0, 0, 0.021, 0.024), (-0.53, 0, 0, 0.022, 0.022)], S, n=6, jit=0.07, cap1=S)
        M.tube('el' + s, [(sx * 0.015, 0.01, -0.06), (sx * 0.018, 0.015, -0.3), (sx * 0.012, 0.01, -0.5)], [0.01, 0.009, 0.008], S, n=4)   # second forearm bone
        M.knob('wr' + s, (0, 0, 0), 0.028, S, sc=(1.2, 0.9, 1.0))                   # wrist knob
        # palm (flat, bony)
        M.loft('wr' + s, [(-0.01, 0, 0, 0.034, 0.014), (-0.06, 0, -0.004, 0.042, 0.016), (-0.105, 0, -0.008, 0.044, 0.014)], S, n=6, jit=0.06, cap0=S, cap1=S)
        # 4 long fingers + thumb, 3 segments each with knuckles, slight claw curl forward (-Y), dark nails
        for fi in range(4):
            x0 = sx * (-0.03 + fi * 0.02); ln = (0.075, 0.07, 0.06)[0] * (1.0 - 0.12 * abs(fi - 1.5))
            spread = sx * (-0.012 + fi * 0.008)
            p0 = (x0, -0.008, -0.105)
            p1 = (x0 + spread, -0.018, p0[2] - ln)
            p2 = (x0 + spread * 2, -0.038, p1[2] - ln * 0.9)
            p3 = (x0 + spread * 2.6, -0.068, p2[2] - ln * 0.7)
            M.tube('wr' + s, [p0, p1, p2, p3], [0.0085, 0.0075, 0.0062, 0.002], S, n=4)
            for kp in (p1, p2): M.knob('wr' + s, kp, 0.0095, S)
            M.tube('wr' + s, [p2, (p3[0], p3[1] - 0.004, p3[2] - 0.006)], [0.0045, 0.0012], 'nail', n=4)
        tb = [(sx * 0.04, -0.01, -0.03), (sx * 0.06, -0.03, -0.08), (sx * 0.065, -0.05, -0.13)]
        M.tube('wr' + s, tb, [0.009, 0.007, 0.002], S, n=4)
    # ---------------- legs: thin, knobby knees, long bony feet with toes
    for s, sx in (('L', 1), ('R', -1)):
        M.loft('th' + s, [(0.04, 0, 0, 0.06, 0.06), (-0.06, 0, 0, 0.05, 0.052), (-0.3, 0, 0.005, 0.036, 0.04), (-0.46, 0, 0, 0.035, 0.038)], S, n=7, jit=0.06, cap0=S, cap1=S)
        M.knob('kn' + s, (0, -0.012, 0), 0.042, S, sc=(1.0, 1.0, 1.1))
        M.box('kn' + s, (0, -0.045, 0.0), (0.04, 0.02, 0.05), S, rot=(-10, 0, 0))   # kneecap
        M.loft('kn' + s, [(-0.03, 0, 0, 0.034, 0.036), (-0.15, 0, 0.004, 0.03, 0.034), (-0.4, 0, 0, 0.022, 0.024), (-0.47, 0, 0, 0.024, 0.024)], S, n=6, jit=0.06, cap1=S)
        M.tube('kn' + s, [(0, -0.03, -0.05), (0, -0.034, -0.25), (0, -0.026, -0.42)], [0.012, 0.011, 0.009], S, n=4)   # shin bone ridge
        M.knob('an' + s, (0, 0.005, 0), 0.03, S, sc=(1.2, 1.0, 1.0))
        M.loft('an' + s, [(-0.02, 0.03, 0, 0.03, 0.03), (-0.06, 0.02, 0, 0.04, 0.045)], S, n=6, jit=0.05, cap0=S, cap1=S)   # heel
        for ti in range(4):
            x0 = sx * (-0.025 + ti * 0.017)
            pts = [(x0, -0.0, -0.045), (x0 * 1.1, -0.1, -0.055), (x0 * 1.25, -0.17, -0.06), (x0 * 1.35, -0.215, -0.066)]
            M.tube('an' + s, pts, [0.012, 0.009, 0.007, 0.002], S, n=4)
            M.knob('an' + s, pts[1], 0.011, S)
    # ---------------- blocky blood (cubes only): on the chin, lower teeth, drool chain, finger tips
    if blood:
        for i in range(9):
            M.box('jaw', (r.uniform(-0.05, 0.05), -0.09 - r.uniform(0, 0.02), JZ - r.uniform(0.02, 0.16)), (0.014, 0.012, 0.014), r.choice(['blood', 'blood_dk']))
        for (x, k) in ((0.03, 5), (-0.045, 4)):          # drool / blood strings hanging from the lower lip
            for i in range(k):
                M.box('jaw', (x + r.uniform(-0.002, 0.002), -0.104, JZ - 0.02 - i * 0.017), (0.009, 0.008, 0.012), 'blood' if i % 2 else 'blood_dk')
        for i in range(6):
            M.box('head', (r.uniform(-0.07, 0.07), -0.104, -0.03 - r.uniform(0, 0.01)), (0.01, 0.01, 0.01), 'blood')
        for s, sx in (('L', 1), ('R', -1)):
            for fi in range(4):
                if s == 'L' and fi % 2: continue
                x0 = sx * (-0.03 + fi * 0.02) + sx * (-0.012 + fi * 0.008) * 2.3
                M.box('wr' + s, (x0, -0.055, -0.29), (0.016, 0.016, 0.03), 'blood' if fi % 2 else 'blood_dk')
            M.box('wr' + s, (0, -0.012, -0.08), (0.03, 0.02, 0.025), 'blood_dk')
    return M

# ------------------------------------------------------------------ poses (deg). Derived and checked with fk().
POSES = {
    'rest': {},
    # standing hunched: back curled, head thrust forward, arms dangling to the floor, knees bent, twitchy tilt
    'hunch': {
        'hips': (28, 0, 0), 'spine1': (22, 0, 0), 'spine2': (26, 0, 4), 'neck': (-22, 0, -4), 'head': (-62, 8, 14), 'jaw': (48, 0, 0),
        'shL': (-58, 0, 6), 'elL': (-14, 0, 0), 'wrL': (-10, 0, 0), 'shR': (-66, 0, -4), 'elR': (-20, 0, 0), 'wrR': (-14, 0, 0),
        'thL': (-58, 0, -6), 'knL': (62, 0, 0), 'anL': (-30, 0, 0), 'thR': (-48, 0, 8), 'knR': (54, 0, 0), 'anR': (-34, 0, 0),
    },
    # low fast crawl on all fours, back high, head low and forward looking up, elbows out
    'crawl': {   # spider crawl (ref motion): torso low near the floor, long arms planted far forward, knees bent high
        'hips': (79, 0, 0), 'spine1': (2, 0, 0), 'spine2': (-4, 0, 0), 'neck': (-38, 0, 0), 'head': (-62, 0, 10), 'jaw': (44, 0, 0),
        'shL': (-176, 0, 23), 'elL': (84, 0, 0), 'wrL': (-48, 0, 0), 'shR': (-176, 0, -23), 'elR': (84, 0, 0), 'wrR': (-48, 0, 0),
        'thL': (-204, 0, 25), 'knL': (147, 0, 0), 'anL': (16, 0, 0), 'thR': (-204, 0, -25), 'knR': (147, 0, 0), 'anR': (16, 0, 0),
    },
}

def ground_z(W, names=('toeL', 'toeR', 'heelL', 'heelR', 'tipL', 'tipR', 'kneeL', 'kneeR')):
    return min(point(W, n)[2] for n in names)

def pose_lerp(a, b, u):
    out = {}
    for k in set(a) | set(b):
        pa, pb = a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0))
        out[k] = tuple(x + (y - x) * u for x, y in zip(pa, pb))
    return out
def pose_add(a, d, s=1.0):
    out = dict(a)
    for k, v in d.items():
        p = out.get(k, (0, 0, 0)); out[k] = tuple(x + y * s for x, y in zip(p, v))
    return out

POSES['window'] = pose_add(POSES['hunch'], {'hips': (-6, 0, 0), 'spine1': (-6, 0, -4), 'spine2': (-4, 0, -4), 'neck': (16, 0, 6), 'head': (26, -6, -14), 'jaw': (6, 0, 0)})
# upside down on the ceiling (root rotated 180 about Y): head cranks round to stare straight down
POSES['ceil'] = pose_add(POSES['crawl'], {'neck': (-20, 0, 0), 'head': (-20, 0, 172), 'jaw': (10, 0, 0)})

def arm_palm(W, pose, side, sh, el, pt=(0, 0, -0.07)):
    """world position of a hand point with only the shoulder/elbow angles changed (fast: arm chain only)"""
    o_sh, o_el, o_wr = JMAP['sh' + side][2], JMAP['el' + side][2], JMAP['wr' + side][2]
    m = m_mul(W['spine2'], m_mul(m_t(*o_sh), m_eul(sh)))
    m = m_mul(m, m_mul(m_t(*o_el), m_eul(el)))
    m = m_mul(m, m_mul(m_t(*o_wr), m_eul(pose.get('wr' + side, (0, 0, 0)))))
    return m_ap(m, pt)

def ik_arm(pose, W, side, target, iters=80, pt=(0, 0, -0.07), seeds=True):
    """coordinate descent on shoulder (x, y, z) + elbow (x) so the hand point reaches target; returns (new pose, error m)"""
    def err(sh_, el_):
        p = arm_palm(W, pose, side, sh_, el_, pt); return sum((a - b) ** 2 for a, b in zip(p, target))
    def solve(sh, el):
        e = err(sh, el); step = 16.0
        for _ in range(iters):
            improved = False
            for which, idx in (('s', 0), ('s', 2), ('e', 0), ('s', 1)):
                for d in (step, -step):
                    s2, e2 = list(sh), list(el)
                    (s2 if which == 's' else e2)[idx] += d
                    if which == 'e': e2[0] = max(-5.0, min(150.0, e2[0]))
                    v = err(s2, e2)
                    if v < e: sh, el, e, improved = s2, e2, v, True
            if not improved:
                step *= 0.5
                if step < 0.05: break
        return sh, el, e
    sx = 1 if side == 'L' else -1
    starts = [(list(pose.get('sh' + side, (0, 0, 0))), list(pose.get('el' + side, (0, 0, 0))))]
    if seeds:
        starts += [([-90, 0, 0], [20, 0, 0]), ([-120, 0, 30 * sx], [40, 0, 0]), ([-60, 0, -20 * sx], [30, 0, 0]), ([-150, 0, 0], [60, 0, 0])]
    best = None
    for s0, e0 in starts:
        r_ = solve(s0, e0)
        if best is None or r_[2] < best[2]: best = r_
        if best[2] < 1e-5: break
    out = dict(pose); out['sh' + side] = tuple(best[0]); out['el' + side] = tuple(best[1])
    return out, math.sqrt(best[2])
