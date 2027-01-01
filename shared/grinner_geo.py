# GRINNER v8 (EP3: gaunt skull, deep sockets, uneven toothy grin with optional gape, pronounced ribs; v7 below) - geometry + skeleton + poses, pure Python (no bpy) so it can be checked outside Blender.
# Original code model; creature inspired by SCP-096 by Dr Dan (scpwiki.com/scp-096), CC BY-SA 3.0. Colour, silhouette
# and finish studied from the user's reference video (no 1:1 copy).
# v7: SMOOTH organic creature (film.py adds subdivision + smooth shading): large bald egg skull taller than wide, thin
# neck, two round dark hollow sockets inside raised skin rings with tiny pale eyes, a huge CLOSED ear-to-ear grin of
# even off-white teeth between lips with the cheeks pushed up, gaunt torso with soft rib ridges, very long thin arms
# and long fingers. Mustard / khaki yellow-olive waxy skin (material in film.py). Blood on it = blocky cubes only
# (kept as separate unsmoothed objects by film.py).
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
    'mouth': ('head', (0, -0.145, -0.032)),
    'chin': ('jaw', (0, -0.115, -0.13)),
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

# ------------------------------------------------------------------ smooth-surface helpers (v7: subdivided, smooth shaded)
def _v_add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _v_sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _v_mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _v_dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _v_cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _v_nrm(a):
    l = math.sqrt(_v_dot(a, a)) or 1.0; return _v_mul(a, 1 / l)

class SMesh(Mesh):
    """Mesh with clean closed primitives that subdivide into smooth organic shapes (no jitter, pole caps)"""
    def sloft(self, j, rings, mat, n=16, phase=0.0):
        """smooth elliptical loft along Z closed with pole caps; rings: (z, cx, cy, rx, ry)"""
        V, F = [], []
        z0r, z1r = rings[0], rings[-1]
        V.append((z0r[1], z0r[2], z0r[0] - 0.25 * min(z0r[3], z0r[4])))          # bottom pole (rounded)
        for (z, cx, cy, rx, ry) in rings:
            for k in range(n):
                a = 2 * math.pi * k / n + phase
                V.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
        V.append((z1r[1], z1r[2], z1r[0] + 0.25 * min(z1r[3], z1r[4])))          # top pole
        top = len(V) - 1
        for k in range(n): F.append((0, 1 + (k + 1) % n, 1 + k))
        for i in range(len(rings) - 1):
            for k in range(n):
                a0, a1 = 1 + i * n + k, 1 + i * n + (k + 1) % n
                F.append((a0, a1, a1 + n, a0 + n))
        o = 1 + (len(rings) - 1) * n
        for k in range(n): F.append((o + k, o + (k + 1) % n, top))
        self.add(j, V, F, mat)
    def stube(self, j, pts, radii, mat, n=8):
        """smooth tube along a polyline with rounded (pole) ends; radii per point (r or (ra, rb))"""
        T = []
        for i in range(len(pts)):
            T.append(_v_nrm(_v_sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)])))
        ref = (0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0)
        u = _v_nrm(_v_cross(T[0], ref)); V = []
        r0 = radii[0] if isinstance(radii, (list, tuple)) else radii
        r1 = radii[-1] if isinstance(radii, (list, tuple)) else radii
        r0 = r0 if not isinstance(r0, tuple) else min(r0); r1 = r1 if not isinstance(r1, tuple) else min(r1)
        V.append(_v_sub(pts[0], _v_mul(T[0], r0 * 0.8)))
        for i, p in enumerate(pts):
            if i > 0: u = _v_nrm(_v_sub(u, _v_mul(T[i], _v_dot(u, T[i]))))
            v = _v_cross(T[i], u)
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            ra, rb = (r if isinstance(r, tuple) else (r, r))
            for k in range(n):
                a = 2 * math.pi * k / n
                V.append(_v_add(p, _v_add(_v_mul(u, ra * math.cos(a)), _v_mul(v, rb * math.sin(a)))))
        V.append(_v_add(pts[-1], _v_mul(T[-1], r1 * 0.8))); top = len(V) - 1
        F = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        for i in range(len(pts) - 1):
            for k in range(n):
                a0, a1 = 1 + i * n + k, 1 + i * n + (k + 1) % n
                F.append((a0, a0 + n, a1 + n, a1))
        o = 1 + (len(pts) - 1) * n
        F += [(o + k, top, o + (k + 1) % n) for k in range(n)]
        self.add(j, V, F, mat)
    def blob(self, j, c, r, mat, nu=10, nv=6, rot=(0, 0, 0)):
        """ellipsoid; r = (rx, ry, rz)"""
        R = m_eul(rot); V = [None]; F = []
        V[0] = None
        V = []
        V.append(m_ap(R, (0, 0, -r[2])))
        for i in range(1, nv):
            th = math.pi * i / nv - math.pi / 2
            for k in range(nu):
                ph = 2 * math.pi * k / nu
                V.append(m_ap(R, (r[0] * math.cos(th) * math.cos(ph), r[1] * math.cos(th) * math.sin(ph), r[2] * math.sin(th))))
        V.append(m_ap(R, (0, 0, r[2]))); top = len(V) - 1
        V = [(c[0] + p[0], c[1] + p[1], c[2] + p[2]) for p in V]
        for k in range(nu): F.append((0, 1 + (k + 1) % nu, 1 + k))
        for i in range(nv - 2):
            for k in range(nu):
                a0, a1 = 1 + i * nu + k, 1 + i * nu + (k + 1) % nu
                F.append((a0, a1, a1 + nu, a0 + nu))
        o = 1 + (nv - 2) * nu
        for k in range(nu): F.append((o + k, o + (k + 1) % nu, top))
        self.add(j, V, F, mat)
    def torus(self, j, c, nrm, R, r, mat, nu=16, nv=6, sq=1.0):
        n_ = _v_nrm(nrm); ref = (0, 0, 1) if abs(n_[2]) < 0.9 else (1, 0, 0)
        u = _v_nrm(_v_cross(n_, ref)); w = _v_cross(n_, u); V, F = [], []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            d = _v_add(_v_mul(u, math.cos(a)), _v_mul(w, math.sin(a) * sq))
            ctr = _v_add(c, _v_mul(d, R))
            for k in range(nv):
                b = 2 * math.pi * k / nv
                V.append(_v_add(ctr, _v_add(_v_mul(d, r * math.cos(b)), _v_mul(n_, r * math.sin(b)))))
        for i in range(nu):
            for k in range(nv):
                a0 = i * nv + k; a1 = i * nv + (k + 1) % nv; b0 = ((i + 1) % nu) * nv + k; b1 = ((i + 1) % nu) * nv + (k + 1) % nv
                F.append((a0, b0, b1, a1))
        self.add(j, V, F, mat)

# ------------------------------------------------------------------ the head: v8 GAUNT skull (head joint frame, face at -Y)
# v8: narrower, longer skull; hollow cheeks under high cheekbones, pinched temples, long narrow chin (was a round egg)
HEAD_RINGS = [  # z, cx, cy, rx, ry
    (-0.132, 0, -0.050, 0.024, 0.026),
    (-0.118, 0, -0.046, 0.048, 0.052),
    (-0.090, 0, -0.040, 0.066, 0.078),
    (-0.055, 0, -0.033, 0.080, 0.096),
    (-0.015, 0, -0.027, 0.088, 0.106),
    (0.035, 0, -0.021, 0.101, 0.117),
    (0.075, 0, -0.016, 0.111, 0.124),
    (0.120, 0, -0.010, 0.114, 0.130),
    (0.168, 0, -0.005, 0.106, 0.130),
    (0.212, 0, 0.000, 0.109, 0.126),
    (0.252, 0, 0.004, 0.097, 0.110),
    (0.283, 0, 0.006, 0.073, 0.084),
    (0.303, 0, 0.007, 0.043, 0.050),
    (0.313, 0, 0.007, 0.014, 0.016),
]
def head_ring(z):
    rs = HEAD_RINGS
    if z <= rs[0][0]: return rs[0]
    for a, b in zip(rs, rs[1:]):
        if z <= b[0]:
            u = (z - a[0]) / (b[0] - a[0]); return tuple(x + (y - x) * u for x, y in zip(a, b))
    return rs[-1]
def head_surf(z, ang, push=0.0):
    """point on the egg at height z, angle ang (0 = front centre, + = creature's left/+X); push outwards along the normal"""
    _, cx, cy, rx, ry = head_ring(z)
    x = cx + rx * math.sin(ang); y = cy - ry * math.cos(ang)
    nx, ny = math.sin(ang) / rx, -math.cos(ang) / ry; l = math.hypot(nx, ny); nx, ny = nx / l, ny / l
    return (x + nx * push, y + ny * push, z), (nx, ny, 0.0)

HEAD_AMAX = 1.46
def _g(x, s): return math.exp(-(x / s) ** 2)
def head_disp(z, ang):
    """v8 sculpt as a displacement of the skull surface (m, + = outward): deep eye sockets, brow ridge, high cheekbones,
    hollow cheeks, pinched temples, a groove the grin sits in"""
    d = 0.0
    for sx, dz in ((1, 0.0), (-1, 0.005)):
        d -= 0.032 * _g(z - (0.1 + dz), 0.026) * _g(ang - sx * 0.43, 0.17)                     # eye sockets
        d += 0.007 * _g(z - 0.07, 0.016) * _g(ang - sx * 0.98, 0.2)                            # cheekbones
        d -= 0.009 * _g(z - 0.012, 0.02) * _g(ang - sx * 1.05, 0.22)                           # hollow cheeks
        d -= 0.006 * _g(z - 0.175, 0.03) * _g(ang - sx * 1.45, 0.25)                           # temples
    d += 0.007 * _g(z - 0.142, 0.012) * _g(ang, 0.62)                                          # brow ridge
    d += 0.006 * _g(z - 0.058, 0.02) * _g(ang, 0.09)                                           # nose ridge
    d -= 0.004 * _g(z - 0.046, 0.005) * (_g(ang - 0.075, 0.03) + _g(ang + 0.075, 0.03))         # nostril slits
    if abs(ang) < HEAD_AMAX:                                                                   # the grin groove
        k = ang / HEAD_AMAX; mzv = -0.03 + 0.064 * k * k
        d -= 0.007 * _g(z - mzv, 0.03) * (1 - k ** 8)
    return d
def head_socket(z, ang):
    return max(_g(z - (0.1 + dz), 0.024) * _g(ang - sx * 0.43, 0.16) for sx, dz in ((1, 0.0), (-1, 0.005)))
def head_grid(M, nang=56, nz=46):
    zs = [HEAD_RINGS[0][0] + (HEAD_RINGS[-1][0] - HEAD_RINGS[0][0]) * i / (nz - 1) for i in range(nz)]
    V, F, Mm = [], [], []
    bot = HEAD_RINGS[0]; top = HEAD_RINGS[-1]
    V.append((bot[1], bot[2], bot[0] - 0.006))
    for z in zs:
        for k in range(nang):
            ang = -math.pi + 2 * math.pi * k / nang
            V.append(head_surf(z, ang, head_disp(z, ang))[0])
    V.append((top[1], top[2], top[0] + 0.004)); tp = len(V) - 1
    for k in range(nang): F.append((0, 1 + (k + 1) % nang, 1 + k)); Mm.append('skin')
    for i in range(nz - 1):
        for k in range(nang):
            a0, a1 = 1 + i * nang + k, 1 + i * nang + (k + 1) % nang
            F.append((a0, a1, a1 + nang, a0 + nang))
            zc = (zs[i] + zs[i + 1]) / 2; ac = -math.pi + 2 * math.pi * (k + 0.5) / nang
            Mm.append('socket' if head_socket(zc, ac) > 0.9 else 'skin')      # v8c: core only; soft darkness is painted (film.py 'paint')
    o = 1 + (nz - 1) * nang
    for k in range(nang): F.append((o + k, o + (k + 1) % nang, tp)); Mm.append('skin')
    P = M._p('head'); b = len(P['v']); P['v'] += V
    for f, m in zip(F, Mm): P['f'].append(tuple(b + q for q in f)); P['m'].append(m)

GAPE = [0.0]
def build(seed=6, blood=True, gape=0.0):
    GAPE[0] = gape
    M = SMesh(seed); r = random.Random(seed + 1)
    S = 'skin'
    # ---------------- pelvis / belly / gaunt rib cage (smooth lofts)
    M.sloft('hips', [(-0.12, 0, 0.0, 0.07, 0.05), (-0.08, 0, 0.0, 0.118, 0.075), (0.0, 0, 0.004, 0.14, 0.085), (0.07, 0, 0.0, 0.122, 0.075), (0.115, 0, 0.004, 0.102, 0.066)], S, n=16)
    for sx in (-1, 1): M.blob('hips', (sx * 0.112, -0.045, 0.05), (0.03, 0.022, 0.02), S, rot=(0, 0, sx * -25))          # soft hip bones
    M.sloft('spine1', [(-0.02, 0, 0.004, 0.102, 0.066), (0.06, 0, 0.016, 0.082, 0.05), (0.13, 0, 0.024, 0.07, 0.042), (0.2, 0, 0.012, 0.096, 0.06), (0.28, 0, 0.0, 0.12, 0.078)], S, n=16)
    M.sloft('spine2', [(-0.01, 0, 0.0, 0.112, 0.072), (0.08, 0, -0.004, 0.134, 0.088), (0.18, 0, -0.006, 0.142, 0.094), (0.28, 0, -0.003, 0.138, 0.089),
                       (0.35, 0, 0.004, 0.122, 0.08), (0.40, 0, 0.008, 0.088, 0.062), (0.44, 0, 0.0, 0.05, 0.045)], S, n=18)
    # soft rib ridges: thin tubes half sunk into the rib cage, wrapping from the back round to the sternum
    for i in range(7):     # v8: seven pronounced ribs standing out of a gaunter cage
        z0 = 0.33 - i * 0.045
        sc = 1.0 + 0.05 * math.sin(i / 6 * math.pi)
        rx = 0.138 * sc + 0.001; ry = 0.091 * sc + 0.001
        for sx in (-1, 1):
            pts = []
            for kk in range(9):
                u = kk / 8.0
                a = math.radians(80 - 150 * u)
                pts.append((sx * rx * math.cos(a), ry * -math.sin(a), z0 - 0.065 * u * u - 0.008 * i * u))
            pts = [(p[0], -p[1], p[2]) for p in pts]
            M.stube('spine2', pts, [0.007, 0.0105, 0.012, 0.012, 0.0118, 0.011, 0.0095, 0.008, 0.005], S, n=6)
    M.stube('spine2', [(0, -0.096, 0.38), (0, -0.104, 0.28), (0, -0.1, 0.18)], [0.01, 0.009, 0.006], S, n=6)                # sternum
    for sx in (-1, 1):
        M.stube('spine2', [(sx * 0.02, -0.072, 0.412), (sx * 0.09, -0.078, 0.418), (sx * 0.165, -0.04, 0.392)], [0.014, 0.0145, 0.016], S, n=6)   # collarbones
        M.blob('spine2', (sx * 0.092, 0.075, 0.3), (0.06, 0.022, 0.075), S)                                                                   # shoulder blades
        M.blob('spine2', (sx * 0.165, 0.01, 0.37), (0.04, 0.04, 0.034), S)                                                                    # bony shoulders
    for i in range(9): M.blob('spine2', (0, 0.093, 0.42 - i * 0.05), (0.014, 0.012, 0.016), S)                                             # spine bumps
    for i in range(6): M.blob('spine1', (0, 0.06, 0.25 - i * 0.05), (0.015, 0.012, 0.016), S)
    # ---------------- neck: long and thin, soft tendons
    M.sloft('neck', [(-0.03, 0, 0.0, 0.05, 0.046), (0.04, 0, 0.0, 0.034, 0.034), (0.11, 0, 0.0, 0.033, 0.034), (0.2, 0, 0.0, 0.038, 0.04)], S, n=12)
    for sx in (-1, 1): M.stube('neck', [(sx * 0.04, -0.03, -0.01), (sx * 0.026, -0.026, 0.07), (sx * 0.026, -0.004, 0.16)], [0.009, 0.008, 0.007], S, n=6)
    M.blob('neck', (0, -0.033, 0.07), (0.012, 0.01, 0.016), S)
    # ---------------- head: large smooth egg skull, taller than wide
    head_grid(M)      # v8 face sculpted into the skull surface by head_disp() (no stuck-on shells)
    for sx, dz in ((1, 0.0), (-1, 0.005)):      # pin-prick glints deep in the sockets
        e, _ = head_surf(0.1 + dz - 0.004, sx * 0.43 * 0.97, head_disp(0.1 + dz - 0.004, sx * 0.43 * 0.97) + 0.001)
        M.blob('head', e, (0.003, 0.0022, 0.003), 'pupil', nu=8, nv=4)
    AMAX = 1.46
    def mz(a): k = a / AMAX; return -0.03 + 0.064 * k * k
    G = GAPE[0]
    line = [head_surf(mz(a) - 0.012 * G * (1 - (a / AMAX) ** 2), a, -0.011)[0] for a in [AMAX * (-1 + 2 * i / 30) for i in range(31)]]
    M.stube('head', line, [0.005] + [(0.012, 0.012 + 0.018 * G)] * 29 + [0.005], 'mouth', n=8)
    for row, sgn in ((0, 1), (1, -1)):
        NT = 24; skip = {r.randint(3, NT - 4), r.randint(3, NT - 4)} if row == 0 else {r.randint(2, NT - 3)}
        low = 0.0 if row == 0 else -0.026 * G
        # gums behind the row
        gp = [head_surf(mz(a) + sgn * 0.029 * (1 - 0.3 * (a / AMAX) ** 2) + low * (1 - (a / AMAX) ** 2), a, -0.007)[0] for a in [AMAX * 0.95 * (-1 + 2 * i / 20) for i in range(21)]]
        M.stube('head', gp, [0.003] + [0.0065] * 19 + [0.003], 'gum', n=6)
        for i in range(NT):
            if i in skip: continue
            a = AMAX * 0.93 * (-1 + 2 * (i + 0.5) / NT); k = abs(a) / AMAX
            hgt = 0.03 * (1 - 0.3 * k) * r.uniform(0.75, 1.25)
            z = mz(a) + sgn * (0.0145 * (1 - 0.3 * k) + r.uniform(-0.0015, 0.0015)) + low * (1 - k * k)
            p, nn = head_surf(z, a, head_disp(z, a) - 0.002 + r.uniform(-0.0015, 0.001))
            w = 2 * AMAX * 0.93 / NT * head_ring(z)[3] * r.uniform(0.82, 1.05)
            M.box('head', p, (w, 0.016, hgt), 'tooth%d' % r.randint(0, 4),
                  rot=(r.uniform(-4, 4), r.uniform(-6, 6), math.degrees(math.atan2(nn[0], -nn[1]))))
    for dzr, rad, lowk in ((0.038, 0.0055, 0.0), (-0.037, 0.006, 1.0)):     # thin lips pulled back off the teeth
        pts, rr_ = [], []
        for i in range(23):
            a = AMAX * (-1 + 2 * i / 22); k = abs(a) / AMAX
            zz = mz(a) + dzr * (1 - 0.9 * k ** 3) - lowk * 0.028 * G * (1 - k * k); pts.append(head_surf(zz, a, head_disp(zz, a) + 0.001)[0]); rr_.append(rad * (1 - 0.5 * k ** 2))
        M.stube('head', pts, rr_, S, n=8)
    # ---------------- arms: very long and thin, soft knobby elbows, long fingers
    for s, sx in (('L', 1), ('R', -1)):
        M.sloft('sh' + s, [(0.03, 0, 0, 0.04, 0.04), (-0.05, 0, 0, 0.036, 0.038), (-0.22, 0, 0, 0.027, 0.03), (-0.43, 0, 0, 0.024, 0.026), (-0.55, 0, 0, 0.03, 0.03)], S, n=12)
        M.blob('el' + s, (0, 0.012, 0), (0.034, 0.038, 0.036), S)
        M.blob('el' + s, (0, 0.03, 0.004), (0.016, 0.016, 0.018), S)
        M.sloft('el' + s, [(-0.02, 0, 0, 0.029, 0.029), (-0.12, 0, 0, 0.025, 0.027), (-0.36, 0, 0, 0.019, 0.021), (-0.53, 0, 0, 0.02, 0.02)], S, n=12)
        M.blob('wr' + s, (0, 0, 0), (0.026, 0.021, 0.024), S)
        M.sloft('wr' + s, [(-0.005, 0, 0, 0.03, 0.013), (-0.06, 0, -0.003, 0.04, 0.015), (-0.105, 0, -0.007, 0.041, 0.013)], S, n=12)
        for fi in range(4):
            x0 = sx * (-0.03 + fi * 0.02); ln = 0.085 * (1.0 - 0.1 * abs(fi - 1.5))
            spread = sx * (-0.012 + fi * 0.008)
            p0 = (x0, -0.008, -0.1)
            p1 = (x0 + spread, -0.018, p0[2] - ln)
            p2 = (x0 + spread * 2, -0.036, p1[2] - ln * 0.9)
            p3 = (x0 + spread * 2.6, -0.064, p2[2] - ln * 0.7)
            M.stube('wr' + s, [p0, p1, p2, p3], [0.0078, 0.0068, 0.0058, 0.004], S, n=6)
            for kp in (p1, p2): M.blob('wr' + s, kp, (0.0082, 0.0082, 0.0085), S, nu=8, nv=5)
        M.stube('wr' + s, [(sx * 0.038, -0.01, -0.03), (sx * 0.058, -0.03, -0.08), (sx * 0.064, -0.05, -0.13)], [0.0085, 0.0068, 0.004], S, n=6)
    # ---------------- legs: thin, soft knees, long feet with toes
    for s, sx in (('L', 1), ('R', -1)):
        M.sloft('th' + s, [(0.04, 0, 0, 0.056, 0.056), (-0.06, 0, 0, 0.047, 0.05), (-0.3, 0, 0.004, 0.034, 0.038), (-0.46, 0, 0, 0.033, 0.036)], S, n=12)
        M.blob('kn' + s, (0, -0.014, 0), (0.038, 0.04, 0.042), S)
        M.sloft('kn' + s, [(-0.03, 0, 0, 0.032, 0.034), (-0.15, 0, 0.004, 0.028, 0.032), (-0.4, 0, 0, 0.021, 0.023), (-0.47, 0, 0, 0.023, 0.023)], S, n=12)
        M.blob('an' + s, (0, 0.005, 0), (0.032, 0.028, 0.028), S)
        M.blob('an' + s, (0, 0.025, -0.045), (0.032, 0.04, 0.026), S)
        for ti in range(4):
            x0 = sx * (-0.025 + ti * 0.017)
            pts = [(x0, -0.0, -0.045), (x0 * 1.1, -0.1, -0.055), (x0 * 1.25, -0.17, -0.06), (x0 * 1.35, -0.212, -0.064)]
            M.stube('an' + s, pts, [0.011, 0.0085, 0.0068, 0.0045], S, n=6)
    # ---------------- blocky blood (separate unsmoothed cubes; same amount as v4): chin, drool strings, lips, finger tips
    if blood:
        chin_c, _ = head_surf(-0.06, 0.0, 0.0)
        for i in range(5):
            a = r.uniform(-0.5, 0.5); z = r.uniform(-0.08, -0.045)
            p, _ = head_surf(z, a, 0.005)
            M.box('head', p, (0.014, 0.012, 0.014), r.choice(['blood', 'blood_dk']))
        for (a, k) in ((0.25, 4),):          # blood strings hanging from the lower lip
            p, _ = head_surf(mz(a) - 0.025, a, 0.006)
            for i in range(k):
                M.box('head', (p[0] + r.uniform(-0.002, 0.002), p[1] - 0.003, p[2] - i * 0.017), (0.009, 0.008, 0.012), 'blood' if i % 2 else 'blood_dk')
        for i in range(6):
            a = r.uniform(-0.9, 0.9); p, _ = head_surf(mz(a) + 0.03, a, 0.006)
            M.box('head', p, (0.01, 0.01, 0.01), 'blood')
        for s, sx in (('L', 1), ('R', -1)):
            for fi in range(4):
                if s == 'L' and fi % 2: continue
                x0 = sx * (-0.03 + fi * 0.02) + sx * (-0.012 + fi * 0.008) * 2.3
                M.box('wr' + s, (x0, -0.052, -0.29), (0.016, 0.016, 0.03), 'blood' if fi % 2 else 'blood_dk')
            M.box('wr' + s, (0, -0.014, -0.08), (0.03, 0.02, 0.025), 'blood_dk')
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
