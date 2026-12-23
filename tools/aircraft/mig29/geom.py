"""MiG-29 (9-12A), Polish Air Force 4103: geometry of the aircraft.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the radome, Z = 0 on the fuselage axis of the drawings, X = 0 on the
    centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Sources (README "Numbers and sources"): [plan] the two sets of drawings, 322 px/m; [book] the printed
aerodynamics textbook of the type; [photo] photographs of 4103 and its sister aircraft. The upper
body's surface comes from 26 traced sections (sections.py, plan_data.py).
"""

import math

import sections as S
from lib import meshkit as mk
from lib.meshkit import Mesh, lerp, merge
from sections import blend, body_pt, body_x, body_z, pchip

AIRCRAFT_ID = "mig29"
AIRCRAFT_NAME = "MiG-29 (9-12A), Polish Air Force 4103"
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
AFT = (0.0, -1.0, 0.0)

# --- published [book p. 9 to 12] ----------------------------------------------------------------
LENGTH, SPAN, HEIGHT = 17.32, 11.36, 4.73
WING_AREA_REF = 38.056
EMPTY_KG = 10_900.0
MAX_TAKEOFF_KG = 18_480.0
FUEL_KG = 3300.0
CG_PCT_MAC = 27.5

# --- wing [book planform, plan sections] ----------------------------------------------------------
WING_LE0, WING_LE_SLOPE = 6.145, 0.9004  # leading edge s = LE0 + slope * |x| (42 deg)
WING_TE0, WING_TE_SLOPE = 11.545, 0.1787
WING_X0, WING_X1 = 1.50, 5.680
WING_ROOT_X = 1.66
WING_Z = ((1.66, 0.210), (5.68, 0.0))  # middle of the root section and of the tip: -3 deg
WING_TC = [(1.50, 0.050), (2.40, 0.053), (3.60, 0.054), (5.68, 0.050)]
WING_DROOP = [(1.66, 0.008), (3.60, 0.023), (4.90, 0.036)]  # nose below the chord line, of the chord
# rounded tip: leading and trailing edge meet at the end of the span
TIP_LE = [(4.90, 10.557), (5.15, 10.81), (5.35, 11.03), (5.50, 11.27), (5.60, 11.53), (5.65, 11.75), (5.68, 12.02)]
TIP_TE = [(5.40, 12.510), (5.50, 12.515), (5.56, 12.490), (5.61, 12.415), (5.65, 12.27), (5.68, 12.02)]
AF_WARP = math.log(0.30) / math.log(0.40)  # maximum thickness near 40 % chord (6-series like)
LEF_IN_X, LEF_OUT_X = (1.68, 3.59), (3.59, 4.88)
LEF_IN_H = ((1.68, 8.15), (3.59, 9.72))  # hinge line (x, s)
LEF_OUT_H = ((3.59, 9.72), (4.88, 10.80))
FLAP_X, FLAP_H = (1.75, 3.58), ((1.75, 11.00), (3.58, 11.55))
AIL_X, AIL_H = (3.60, 4.88), ((3.60, 11.60), (4.88, 12.00))
GAP = 0.008

# --- tail [book, plan] ---------------------------------------------------------------------------
STAB_X = (1.965, 3.890)
STAB_LE = (12.71, 1.73, 1.1918)  # station, at x, metres aft per metre out (50 deg)
STAB_TE = (15.14, 1.73, 0.519)
STAB_TIP_LE = [(3.62, 14.963), (3.74, 15.14), (3.82, 15.34), (3.87, 15.57), (3.89, 15.85)]
STAB_TIP_TE = [(3.66, 16.142), (3.75, 16.155), (3.82, 16.10), (3.87, 15.99), (3.89, 15.85)]
STAB_Z = 0.045
STAB_ANHEDRAL = 3.5
STAB_AXIS = (2.665, 14.36)  # x, s; the axis is swept 45 deg
STAB_TC = (0.045, 0.035)
STAB_ACROSS = 0.72  # stream-wise share of a turn about the swept axis [book p. 11]
FIN_X, FIN_ZX, FIN_CANT = 1.690, 0.25, 6.0  # middle plane x at the height ZX, leaning outwards
FIN_LE = [(0.19, 10.66), (0.48, 10.66), (0.56, 10.95), (0.83, 11.93), (0.90, 12.003), (1.50, 12.628), (2.20, 13.357), (2.80, 13.982), (2.93, 14.120),
          (2.975, 14.185), (3.00, 14.29)]
FIN_TE = [(0.10, 14.57), (0.62, 14.50), (0.655, 14.50), (1.90, 14.62), (2.70, 14.70), (2.78, 14.66), (2.90, 14.46), (2.97, 14.35),
          (3.00, 14.29)]
RUD_Z, RUD_H = (0.665, 1.90), ((13.94, 0.665), (14.23, 1.90))  # hinge (s, z)
RUD_TE = [(0.665, 14.65), (1.90, 14.70)]

# --- engines [plan; book p. 36] ---------------------------------------------------------------
ENG_X, ENG_Z = 0.85, -0.20  # nozzle axis
FAN_X, FAN_S, FAN_Z, FAN_R = 0.82, 10.40, -0.36, 0.365
NOZ_S = (13.16, 13.60, 14.61)
NOZ_R = (0.562, 0.545, 0.400)  # end of the skirt, hinge of the petals, exit when closed
NOZ_EXIT_OPEN = 0.495
N_PETALS = 18
NOZ_OPEN_DEG = math.degrees(math.asin((NOZ_EXIT_OPEN - NOZ_R[2]) / math.hypot(NOZ_S[2] - NOZ_S[1], NOZ_R[1] - NOZ_R[2])))

# --- undercarriage [plan, book p. 9] --------------------------------------------------------------
MAIN_R, MAIN_W = 0.420, 0.290
NOSE_R, NOSE_W = 0.285, 0.140
TRACK, WHEELBASE = 3.10, 3.645
MAIN_S, NOSE_S = 9.815, 6.170
CONTACT_Z_MAIN, CONTACT_Z_NOSE = -1.750, -1.755
MAIN_TRAVEL, NOSE_TRAVEL = 0.30, 0.26  # ASSUMED from the two printed ground angles
NOSE_STEER_DEG = 31.0
MAIN_HINGE = (1.22, 10.05, -0.02)  # x, s, z
MAIN_STOWED = (1.05, 0.165)  # x, z of the stowed wheel's centre: between the duct and the upper skin
NOSE_BRACE = ((0.0, 5.76, -0.06), 0.62)  # hinge of the folding drag brace, length
NOSE_HINGE = (0.0, 5.92, -0.11)
NOSE_STOWED = (0.0, 7.13, 0.09)
NOSE_BAY = (5.73, 7.50)
MAIN_BAY = (8.05, 10.32)

# --- pilot [plan: head line; book p. 15: 14 deg over the nose] -----------------------------------
EYE = (0.0, -4.42, 1.165)

MUST = {}
NODES = {}
MASS_BUDGET = []
CONTROLS = []
COLLIDERS = []


# ----------------------------------------------------------------------------------------------
# Registry helpers
# ----------------------------------------------------------------------------------------------
def node(name, parent, kind="empty", origin=(0.0, 0.0, 0.0), axes=IDENT, mesh=None, extras=None,
         lod=True, mods=None, hidden=False, keep_normals=False):
    if name in NODES:
        raise ValueError(f"duplicate node name {name}")
    if parent is not None and parent not in NODES:
        raise ValueError(f"node {name}: unknown parent {parent}")
    NODES[name] = dict(parent=parent, kind=kind, origin=tuple(origin), axes=axes, mesh=mesh,
                       extras=extras or {}, lod=lod, mods=mods or [], hidden=hidden,
                       keep_normals=keep_normals)
    return name


def static(name, parent, mesh, **kw):
    return node(name, parent, "mesh", mesh=mesh, **kw)


def pivot(name, parent, origin, mesh, axes=IDENT, hinge_axes=None, extras=None, **kw):
    """Moving part: [<name>_Hinge static frame] -> <name> pivot (identity rest) -> <name>_Mesh."""
    p = parent
    if hinge_axes is not None:
        p = node(name + "_Hinge", parent, origin=origin, axes=hinge_axes)
        axes = hinge_axes
    node(name, p, origin=origin, axes=axes, extras=extras)
    node(name + "_Mesh", name, "mesh", origin=origin, axes=axes, mesh=mesh, **kw)
    return name


def point(name, origin, parent="Aircraft", axes=IDENT, extras=None):
    return node(name, parent, origin=origin, axes=axes, extras=extras)


def hinge_frame(h, t):
    """Frame whose local X is the axis h; +rotation moves the edge lying towards t along h x t."""
    x = mk.vnorm(h)
    y = mk.vmul(t, -1.0)
    y = mk.vnorm(mk.vsub(y, mk.vmul(x, mk.vdot(y, x))))
    return (x, y, mk.vcross(x, y))


def stations(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * k / n for k in range(n + 1)]


def face_normal(m, i):
    pts = [m.v[k] for k in m.f[i]]
    nx = ny = nz = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        nx += (p[1] - q[1]) * (p[2] + q[2])
        ny += (p[2] - q[2]) * (p[0] + q[0])
        nz += (p[0] - q[0]) * (p[1] + q[1])
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / ln, ny / ln, nz / ln)


# ----------------------------------------------------------------------------------------------
# Paint: every outside skin face takes one of three planar maps (textures.py draws them in metres)
# ----------------------------------------------------------------------------------------------
MAP_S = (-0.05, 16.25)  # stations of the top and bottom maps
MAP_X = (-5.75, 5.75)
SIDE_S = (-0.05, 14.75)  # side map: the left side fills the lower half, the right side the upper
SIDE_Z = (-1.05, 1.45)
FIN_S = (10.55, 14.85)  # fin map: columns outer, inner face; rows left (lower), right fin
FIN_MZ = (0.0, 3.10)


def uv_top(p):
    return ((-p[1] - MAP_S[0]) / (MAP_S[1] - MAP_S[0]), (p[0] - MAP_X[0]) / (MAP_X[1] - MAP_X[0]))


def uv_side(p, right):
    v = (p[2] - SIDE_Z[0]) / (SIDE_Z[1] - SIDE_Z[0])
    return ((-p[1] - SIDE_S[0]) / (SIDE_S[1] - SIDE_S[0]), 0.5 * v + (0.5 if right else 0.0))


def uv_fin(p, inner):
    u = (-p[1] - FIN_S[0]) / (FIN_S[1] - FIN_S[0])
    v = (p[2] - FIN_MZ[0]) / (FIN_MZ[1] - FIN_MZ[0])
    return (0.5 * u + (0.5 if inner else 0.0), 0.5 * v + (0.5 if p[0] > 0 else 0.0))


def skin(m, flat=None):
    """Assigns the paint maps by face normal (mesh wound outwards). flat = 'fin' uses the fin map,
    'plan' only the top and bottom maps. Faces that already carry a material keep it."""
    for i in range(len(m.f)):
        if m.fm[i]:
            continue
        n = face_normal(m, i)
        pts = [m.v[k] for k in m.f[i]]
        if flat == "fin":
            m.fm[i] = "Mat_Paint_Fin"
            m.fuv[i] = tuple(uv_fin(p, n[0] * p[0] < 0) for p in pts)
        elif flat is None and abs(n[2]) < 0.55:
            m.fm[i] = "Mat_Paint_Side"
            m.fuv[i] = tuple(uv_side(p, n[0] > 0) for p in pts)
        else:
            m.fm[i] = "Mat_Paint_Top" if n[2] > 0 else "Mat_Paint_Bottom"
            m.fuv[i] = tuple(uv_top(p) for p in pts)
    return m


def outward(m, centre=None):
    """Flips the whole mesh if it is wound inwards (signed volume; only for closed meshes)."""
    vol = 0.0
    for f in m.f:
        a = m.v[f[0]]
        for k in range(1, len(f) - 1):
            vol += mk.vdot(a, mk.vcross(m.v[f[k]], m.v[f[k + 1]]))
    if vol < 0:
        flip(m)
    return m


def flip(m):
    m.f = [tuple(reversed(f)) for f in m.f]
    m.fuv = [tuple(reversed(u)) if u is not None else None for u in m.fuv]
    return m


def two_sides(name, parent, build, **kw):
    """Static part on both sides: build() returns the right-hand mesh without paint."""
    m = build()
    static(name + "_R", parent, skin(m.copy()), **kw)
    static(name + "_L", parent, skin(m.mirrored_x()), **kw)




def compact(m):
    return from_faces(m.v, m.f)


def from_faces(v, faces):
    out = Mesh()
    remap = {}
    for f in faces:
        idx = []
        for k in f:
            if k not in remap:
                remap[k] = len(out.v)
                out.v.append(v[k])
            idx.append(remap[k])
        out.face(idx)
    return out


def _wheel(c, r, w, hub_mat="Mat_Gear_White", holes=10):
    """Tyre with a flat tread, rim with lightening holes."""
    prof = [(r * 0.60, -w * 0.40), (r * 0.68, -w * 0.49), (r * 0.86, -w * 0.50), (r * 0.965, -w * 0.38),
            (r, -w * 0.20), (r, w * 0.20), (r * 0.965, w * 0.38), (r * 0.86, w * 0.50),
            (r * 0.68, w * 0.49), (r * 0.60, w * 0.40), (r * 0.60, -w * 0.40)]
    m = mk.lathe(prof, c, (1, 0, 0), 48, "Mat_Rubber", hint=(0, 0, 1))
    m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
    m.smooth_angle = 40.0
    out = [m]
    for sg in (-1, 1):
        out.append(mk.lathe([(1e-4, sg * w * 0.30), (r * 0.17, sg * w * 0.30), (r * 0.20, sg * w * 0.24),
                             (r * 0.50, sg * w * 0.22), (r * 0.54, sg * w * 0.40), (r * 0.605, sg * w * 0.41)],
                            c, (1, 0, 0), 32, hub_mat, hint=(0, 0, 1)))
        for k in range(holes):
            a = 2 * math.pi * k / holes
            p = (c[0] + sg * w * 0.24, c[1] + r * 0.37 * math.cos(a), c[2] + r * 0.37 * math.sin(a))
            out.append(mk.disc(p, (sg, 0, 0), r * 0.065, 10, "Mat_Black"))
        for k in range(5):  # tread grooves are drawn as dark rings
            pass
    for dx in (-0.22, 0.0, 0.22):
        out.append(mk.torus((c[0] + dx * w * 0.6, c[1], c[2]), (1, 0, 0), r - 0.0012, 0.0022, 48, 4,
                            "Mat_Black"))
    return merge(out)


def _axis_frame(h):
    x = mk.vnorm(h)
    hint = (0.0, 0.0, 1.0) if abs(x[2]) < 0.9 else (0.0, 1.0, 0.0)
    y = mk.vnorm(mk.vcross(hint, x))
    return (x, y, mk.vcross(x, y))


def _shell(m, thick, mat):
    """Closes an open door skin with an inner face `thick` inside it (offset along vertex normals)."""
    vn = [(0.0, 0.0, 0.0)] * len(m.v)
    for i, f in enumerate(m.f):
        n = face_normal(m, i)
        for k in f:
            vn[k] = mk.vadd(vn[k], n)
    out = Mesh()
    off = len(m.v)
    out.v = list(m.v) + [mk.vsub(p, mk.vmul(mk.vnorm(n), thick)) for p, n in zip(m.v, vn)]
    edges = {}
    for i, f in enumerate(m.f):
        out.face(f)
        for a, b in zip(f, f[1:] + f[:1]):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    for f in m.f:
        out.face(tuple(k + off for k in reversed(f)), mat)
    for (a, b) in edges:
        if (b, a) not in edges:
            out.face((b, a, a + off, b + off), mat)
    out.smooth_angle = 30.0
    return out


def _door_extras(deg):
    return {"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": deg, "rest": 0.0, "kind": "door",
                        "positive": "open"}}


def _blade(s0, s1, z0, st0, st1, zt, w=0.024, x=0.0):
    """Swept aerial: root chord s0..s1 at z0, tip chord st0..st1 at zt."""
    def sec(a, b, z, k):
        out = []
        for i in range(12):
            t = 2 * math.pi * i / 12
            out.append((x + w / 2 * k * math.sin(t), -lerp(a, b, (1 - math.cos(t)) / 2), z))
        return out
    m = outward(mk.loft([sec(s0, s1, z0, 1.0), sec(st0, st1, zt, 0.5)], None, cap_start=True, cap_end=True))
    m.smooth_angle = 40.0
    return m


def with_fixed(fixed, grid):
    """Stations of the grid that keep 2 cm clear of the fixed ones, plus the fixed ones."""
    return sorted(fixed + [round(g, 4) for g in grid if all(abs(g - f) > 0.02 for f in fixed)])


def _cs(c0, c1, n=17):
    return [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def _yt(c):
    c = min(max(c, 0.0), 1.0) ** AF_WARP
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1036 * c ** 4)


# ----------------------------------------------------------------------------------------------
# Upper body: nose, spine, root extensions, engine deck as one surface (sections.py)
# ----------------------------------------------------------------------------------------------
COCKPIT = (2.93, 5.87)
CANOPY_GLASS_END = 5.42  # the hood's rear part is sheet metal
KG = S.KS - 2  # column of the glass's lower edge
SHELL = 0.018
N_LOUVRES = 5


def body_ring(s):
    h = S.half(s)
    return [(x, -s, z) for x, z in h] + [(-x, -s, z) for x, z in reversed(h[1:-1])]


def side_column(j):
    """Column segment counted from the top on its own side."""
    n = 2 * S.KB
    return j if j < S.KB else n - 1 - j




def build_fuselage():
    lv = [lerp(*S.LOUVRE_S, k / N_LOUVRES) for k in range(N_LOUVRES + 1)]
    fixed = [0.0, 0.006, 0.018, 0.04, 0.07, 0.11, 0.16, 0.22, S.S_NOSE, *COCKPIT, 2.96, 3.00, 3.077, S.S_END, *NOSE_BAY, *MAIN_BAY, *lv]
    sts = with_fixed(sorted(fixed), stations(0.30, S.S_END, 0.085))
    n = 2 * S.KB
    rings = [body_ring(s) if s > 0 else [(0.0, 0.0, S.ZT[0][1])] * n for s in sts]
    m = mk.loft(rings, None)
    if face_normal(m, (len(sts) // 2) * n)[2] < 0:
        flip(m)
    keep, doors = [], {"Nose_R": [], "Nose_L": [], "Main_R": [], "Main_L": [], "Louvre_R": [], "Louvre_L": []}
    for i, f in enumerate(m.f):
        r, j = divmod(i, n)
        s = (sts[r] + sts[r + 1]) / 2
        k, side = side_column(j), "R" if j < S.KB else "L"
        if COCKPIT[0] < s < COCKPIT[1] and k < S.KS:
            continue
        if NOSE_BAY[0] < s < NOSE_BAY[1] and k >= S.KN2:
            doors["Nose_" + side].append(f)
        elif MAIN_BAY[0] < s < MAIN_BAY[1] and S.KE2 <= k < S.KN1:
            doors["Main_" + side].append(f)
        elif S.LOUVRE_S[0] < s < S.LOUVRE_S[1] and S.KL1 <= k < S.KL2:
            doors["Louvre_" + side].append((int((s - S.LOUVRE_S[0]) / (S.LOUVRE_S[1] - S.LOUVRE_S[0]) * N_LOUVRES), f))
        else:
            keep.append(f)
    body = skin(mk.weld(from_faces(m.v, keep)))
    body.add(_section_cap(S.S_END - 0.004))
    body.smooth_angle = 42.0
    static("Fuselage", "Exterior", body)
    for k in ("Nose_R", "Nose_L", "Main_R", "Main_L"):
        MUST["door_" + k] = from_faces(m.v, doors[k])
    build_louvres(m.v, doors, lv)
    # radome joint and the pitot boom on the nose's tip
    z0 = S.ZT[0][1]
    boom = [mk.lathe([(0.052, -0.13), (0.045, -0.02), (0.036, 0.06), (0.026, 0.20), (0.024, 0.62), (0.017, 0.66), (0.0155, 1.125),
                      (0.011, 1.16), (0.006, 1.165)], (0.0, 0.0, z0), (0.0, 1.165, -0.115), 20, None, hint=(1, 0, 0))]
    for sx in (-1, 1):  # small vanes that swirl the flow off the nose
        boom.append(mk.plate([(0.05, 0.0), (0.34, 0.0), (0.30, 0.045), (0.12, 0.045)], 0.004, None, (sx * 0.020, 0.0, z0 - 0.012),
                             (0, 1, -0.098), (sx, 0, 0)))
    for b in boom:
        b.set_mat("Mat_Steel")
    static("Pitot_Boom", "Exterior", merge(boom))
    MUST["pitot"] = (0.0, 1.158, z0 - 0.114)


def _section_cap(s, x0=0.0):
    """Dark wall across the body's section: quads between its upper and lower line at equal x."""
    m = Mesh("Mat_Black")
    xs = stations(0.0, max(x for x, _ in S.half(s)) - 0.002, 0.05)
    for sx in (1, -1):
        b = len(m.v)
        for x in xs:
            m.v += [(sx * x, -s, body_z(s, x, True) - 0.002), (sx * x, -s, body_z(s, x, False) + 0.002)]
        for k in range(len(xs) - 1):
            q = (b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2)
            m.face(q if sx < 0 else tuple(reversed(q)))
    return m


def build_louvres(v, doors, lv):
    """Five doors on top of each root extension, over a dark plenum; they swing inwards about their
    rear edge when the engines draw air through them (intakes closed, below 200 km/h) [book p. 38]."""
    for side, sx in (("R", 1.0), ("L", -1.0)):
        x0, x1 = S.LOUVRE_X
        s0, s1 = S.LOUVRE_S
        box = []
        for s in stations(s0, s1, 0.19):
            zi, zo = body_z(s, x0) - 0.004, body_z(s, x1) - 0.004
            box.append([(sx * x0, -s, zi), (sx * x0, -s, 0.10), (sx * x1, -s, 0.10), (sx * x1, -s, zo)])
        p = mk.loft(box, "Mat_Black", closed=False)
        for r in (box[0], box[-1]):
            b = len(p.v)
            p.v += r
            p.face((b, b + 1, b + 2, b + 3))
        static(f"Louvre_Plenum_{side}", "Engine_Bay", p, keep_normals=True)
        ribs = [mk.obox(P(sx * x0, s, body_z(s, x0) - 0.03), P(sx * x1, s, body_z(s, x1) - 0.03), 0.012, 0.045, None) for s in lv[1:-1]]
        static(f"Louvre_Ribs_{side}", "Exterior", merge(ribs).set_mat("Mat_Paint_Light"), lod=False)
        for k in range(N_LOUVRES):
            faces = [f for i, f in doors["Louvre_" + side] if i == k]
            skin_ = from_faces(v, faces)
            m = _shell(skin_, 0.010, "Mat_Paint_Light")
            c = lerp(lv[k], lv[k + 1], 0.5)  # a gap of 6 mm all round
            cx = sx * (x0 + x1) / 2
            m.v = [(cx + (q[0] - cx) * 0.985, -c + (q[1] + c) * 0.95, q[2]) for q in m.v]
            s = lv[k + 1] - 0.006
            a, b = P(sx * x0, s, body_z(s, x0)), P(sx * x1, s, body_z(s, x1))
            h, t = mk.vsub(b, a), (0.0, 1.0, 0.0)
            if mk.vcross(h, t)[2] > 0:  # + turns the front edge down, into the duct
                h = mk.vmul(h, -1.0)
            pivot(f"Louvre_{side}_{k + 1}", "Exterior", a, skin(m), hinge_axes=hinge_frame(h, t), lod=False, extras={"control": {
                "axis": "X", "unit": "deg", "min": 0.0, "max": LOUVRE_OPEN_DEG, "rest": 0.0, "kind": "intake_louvre", "positive": "open"}})


LOUVRE_OPEN_DEG = 38.0  # ASSUMED


def P(x, s, z):
    return (x, -s, z)


# ----------------------------------------------------------------------------------------------
# Nacelles: raked intakes, ducts, foreign-object doors
# ----------------------------------------------------------------------------------------------
LIP_TOP, LIP_BOT = (5.60, -0.120), (6.80, -0.870)  # station, height [side view]
WHEEL_DOOR_S, WHEEL_DOOR_J = (8.12, 9.55), 6  # door in the nacelle's outer wall [photo pl4103_nacelle_left]
NAC_JOIN = 7.44  # behind this station the rings are plane
_roof_gap = [(6.45, 0.070), (7.05, -0.080)]  # below the body, then inside it


def _nacelle_point(j, b):
    """Point j of the outline (0 outer top .. bottom .. inner top) on the raked ring b (0 lip, 1 join)."""
    s = lerp(6.2, NAC_JOIN, b)
    for _ in range(4):
        x, z = _outline(s)[j]
        t = min(max((LIP_TOP[1] - z) / (LIP_TOP[1] - LIP_BOT[1]), 0.0), 1.0)
        s = lerp(lerp(LIP_TOP[0], LIP_BOT[0], t), NAC_JOIN, b)
    return (x, -s, z)


_outl = {}


def _outline(s):
    """Nacelle outline with its upper ends led to the intake's roof."""
    k = round(s, 3)
    if k not in _outl:
        pts = S.nacelle_outline(k)
        gap = lerp(_roof_gap[0][1], _roof_gap[1][1], blend(k, _roof_gap[0][0], _roof_gap[1][0]))
        n = S.NAC_N
        out = []
        for i, (x, z) in enumerate(pts):
            e = pts[0] if i <= n else pts[-1]
            roof = body_z(k, min(e[0], 1.10), False) - gap if k < 7.6 else e[1] + 0.06
            if k >= 7.6:
                w = blend(z, e[1] - 0.12, e[1])
            else:
                w = blend(z, -0.62, e[1])
            out.append((x, z + (roof - e[1]) * w))
        _outl[k] = out
    return _outl[k]


def nacelle_ring(b, s, inset=0.0):
    """Closed ring: outline and roof. b < 1: raked ring of the intake; else plane at station s."""
    n = 2 * S.NAC_N + 1
    if b < 1.0:
        r = [_nacelle_point(j, b) for j in range(n)]
    else:
        r = [(x, -s, z) for x, z in _outline(s)]
    a, e = r[-1], r[0]
    r += [mk.vlerp(a, e, k / 9) for k in range(1, 9)]
    if inset:
        cx, cz = sum(p[0] for p in r) / len(r), sum(p[2] for p in r) / len(r)
        x0, x1 = min(p[0] for p in r), max(p[0] for p in r)
        z0, z1 = min(p[2] for p in r), max(p[2] for p in r)
        kx, kz = 1 - 2 * inset / (x1 - x0), 1 - 2 * inset / (z1 - z0)
        r = [(cx + (p[0] - cx) * kx, p[1], cz + (p[2] - cz) * kz) for p in r]
    return r


def build_nacelles():
    def skin_():
        rings = [nacelle_ring(0.0, 0, 0.020), nacelle_ring(-0.004, 0, 0.011), nacelle_ring(-0.002, 0, 0.004), nacelle_ring(0.010, 0)]
        rings += [nacelle_ring(b, 0) for b in stations(0.05, 0.95, 0.07)]
        rings += [nacelle_ring(1.0, s) for s in with_fixed([NAC_JOIN, *WHEEL_DOOR_S, S.S_END + 0.012], stations(NAC_JOIN + 0.1, S.S_END - 0.05, 0.11))]
        m = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
        m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
        n = len(rings[0])
        keep = []
        for i, f in enumerate(m.f):
            s = -sum(m.v[k][1] for k in f) / len(f)
            if i % n < WHEEL_DOOR_J and WHEEL_DOOR_S[0] < s < WHEEL_DOOR_S[1]:
                MUST.setdefault("wheel_door", []).append([m.v[k] for k in f])
            else:
                keep.append(f)
        m = from_faces(m.v, keep)
        for i, f in enumerate(m.f):  # the inner sides carry no numbers: plain paint, not the side map
            if face_normal(m, i)[0] < -0.5:
                m.fm[i] = "Mat_Paint_Light"
            if -sum(m.v[k][1] for k in f) / len(f) > 12.98:  # bare metal strip ahead of the nozzle
                m.fm[i] = "Mat_Steel_Warm"
        m.smooth_angle = 42.0
        return m

    two_sides("Nacelle", "Exterior", skin_)

    # the gap that keeps the body's slow air out of the intake, closed further aft by a wedge
    def wedge():
        rings = []
        for s in stations(6.02, 7.10, 0.12):
            w = blend(s, 5.9, 6.7)
            x0, x1 = lerp(0.66, 0.40, w), lerp(0.70, 1.03, w)
            top = [(x, -s, body_z(s, x, False) + 0.01) for x in (x0, (x0 + x1) / 2, x1)]
            bot = [(x, -s, body_z(s, x, False) - 0.085) for x in (x1, (x0 + x1) / 2, x0)]
            rings.append(top + bot)
        m = outward(mk.loft(rings, "Mat_Paint_Light", cap_start=True, cap_end=True))
        m.smooth_angle = 30.0
        return m

    two_sides("Intake_Diverter", "Exterior", wedge)

    def duct():
        rings = []
        n = 2 * S.NAC_N + 9
        base = nacelle_ring(1.0, NAC_JOIN, 0.030)
        base = [(x, y, min(z, -0.10)) for x, y, z in base]
        ccx, ccz = 0.75, -0.50
        # angles of the outline's points give the matching points of the round fan face
        ang = [math.atan2(p[2] - ccz, p[0] - ccx) for p in base]
        for b in stations(0.0, 1.0, 0.09)[:-1]:
            r = nacelle_ring(b if b < 1 else 0.999, 0, 0.020 + 0.010 * b)
            rings.append([(x, y, min(z, lerp(9.0, -0.10, blend(b, 0.75, 1.0)) if b > 0.75 else 9.0)) for x, y, z in r])
        rings[0] = nacelle_ring(0.0, 0, 0.020)
        for s in stations(NAC_JOIN, FAN_S, 0.16):
            t = blend(s, NAC_JOIN, 8.75)  # round early: the wheels lie beside it
            rings.append([(lerp(p[0], FAN_X + FAN_R * math.cos(a), t), -s, lerp(p[2], FAN_Z + FAN_R * math.sin(a), t))
                          for p, a in zip(base, ang)])
        m = flip(outward(mk.loft(rings, "Mat_Duct", cap_start=True, cap_end=True)))
        m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
        for i, f in enumerate(m.f):  # the depth of the duct gets little light
            s = -sum(m.v[k][1] for k in f) / len(f)
            if s > 7.6:
                m.fm[i] = "Mat_Duct_Dim" if s < 8.8 else "Mat_Duct_Deep"
        m.smooth_angle = 50.0
        assert n == len(rings[0])
        return m

    d = duct()
    static("Intake_Duct_R", "Engine_Bay", d, keep_normals=True)
    static("Intake_Duct_L", "Engine_Bay", d.mirrored_x(), keep_normals=True)
    build_intake_doors()
    for i, (side, sx) in enumerate((("L", -1.0), ("R", 1.0)), 1):
        c = (sx * FAN_X, -FAN_S - 0.02, FAN_Z)
        fan = [mk.lathe([(1e-4, 0.19), (0.045, 0.15), (0.080, 0.06), (0.105, 0.0), (0.105, -0.10)], c, (0, 1, 0), 24, "Mat_Steel_Dark",
                        hint=(0, 0, 1))]
        for k in range(28):
            a = 2 * math.pi * k / 28
            blade = Mesh("Mat_Steel_Dark")
            for r, tw, ch in ((0.10, 25, 0.050), (0.23, 45, 0.058), (0.355, 60, 0.064)):
                for sg in (-1, 1):
                    dx, dy = sg * ch * math.sin(math.radians(tw)), sg * ch * math.cos(math.radians(tw))
                    blade.v.append((c[0] + r * math.sin(a) + dx * math.cos(a), c[1] - 0.05 + dy, c[2] + r * math.cos(a) - dx * math.sin(a)))
            blade.face((0, 1, 3, 2))
            blade.face((2, 3, 5, 4))
            fan.append(blade)
        pivot(f"Fan_{i}", "Engine_Bay", c, merge(fan), keep_normals=True,
              extras={"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin"}})
        static(f"Fan_Case_{i}", "Engine_Bay", mk.disc((c[0], -FAN_S - 0.15, c[2]), (0, 1, 0), FAN_R + 0.02, 40, "Mat_Black"),
               keep_normals=True)


def build_intake_doors():
    """Door against foreign objects: hangs at the intake's roof; closed on the ground with the engines
    running, open (folded up against the roof) above 200 km/h and at rest [book p. 38, photo]."""
    x0, x1 = 0.425, 1.045
    hs, hz = 5.86, -0.215  # hinge
    ang_closed = math.degrees(math.atan2(0.745, 1.20))  # parallel to the lip's rake
    ang_open = 4.0
    ln = 1.13
    outline = [(x0, 0.0), (x1, 0.0), (x1 - 0.005, -ln * 0.9), (x1 - 0.06, -ln), (x0 + 0.08, -ln), (x0 + 0.03, -ln * 0.9)]
    d = mk.plate(outline, 0.022, "Mat_Paint_Light", (0.0, -hs, hz), (1, 0, 0), (0, 1, 0))
    det = []
    for px in (0.52, 0.735, 0.95):  # three perforated panels
        det.append(mk.box((px, -hs - 0.62, hz - 0.0125), (0.155, 0.62, 0.004), "Mat_Steel_Dark"))
    for py in (0.12, 0.45, 0.80, 1.06):
        det.append(mk.box((0.735, -hs - py, hz + 0.016), (0.56, 0.03, 0.02), "Mat_Paint_Light"))
    d.add(merge(det))
    d.rotate((1, 0, 0), ang_open, (0.0, -hs, hz))
    MUST["intake_door_deg"] = ang_closed - ang_open
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a, b = P(sx * x0, hs, hz), P(sx * x1, hs, hz)
        h = mk.vsub(b, a)
        if mk.vcross(h, AFT)[2] > 0:  # + lowers the free edge: closes
            h = mk.vmul(h, -1.0)
        pivot(f"Intake_Door_{side}", "Exterior", a, d if sx > 0 else d.mirrored_x(), hinge_axes=hinge_frame(h, AFT), extras={"control": {
            "axis": "X", "unit": "deg", "min": 0.0, "max": round(ang_closed - ang_open, 3), "rest": 0.0, "kind": "intake_door",
            "positive": "closed"}})


# ----------------------------------------------------------------------------------------------
# Nozzles and afterburners
# ----------------------------------------------------------------------------------------------
def _polar(r, s, deg):
    a = math.radians(deg)
    return (r * math.sin(a), -s, r * math.cos(a))


def build_nozzles():
    s0, s1, s2 = NOZ_S
    r0, r1, r2 = NOZ_R
    ringm = mk.lathe([(r0 - 0.03, -s0 + 0.03), (r0, -s0), (r0 + 0.003, -s0 - 0.15), (r1 + 0.008, -s1), (r1 - 0.025, -s1), (r1 - 0.045, -s0 + 0.03)],
                     (0, 0, 0), (0, 1, 0), 72, "Mat_Nozzle", hint=(0, 0, 1))
    lines = [mk.obox(_polar(r0 + 0.003, s0 + 0.01, a), _polar(r1 + 0.009, s1 - 0.005, a), 0.006, 0.004, "Mat_Black", up=_polar(1.0, 0.0, a))
             for a in [360.0 * k / 36 for k in range(36)]]
    skirt = merge([ringm] + lines)
    petals = []
    for k in range(N_PETALS):
        a = 360.0 * (k + 0.5) / N_PETALS
        lift = 0.004 if k % 2 else 0.0
        half = 180.0 / N_PETALS

        def width(s):  # wide enough to stay overlapped with the nozzle open
            return half * lerp(1.05, 1.30, min(max((s - s1) / (s2 - s1), 0.0), 1.0))
        # profile: outer plate aft to the lip, inner plate back: diverging part, throat, converging part
        out_ = [(s1 - 0.015, r1 - 0.002)] + [(lerp(s1, s2, t), lerp(r1, r2, t) + 0.022 * math.sin(math.pi * t ** 0.8)) for t in
                                              (0.12, 0.25, 0.4, 0.55, 0.7, 0.85, 0.96)] + [(s2, r2 - 0.002)]
        in_ = [(s2 - 0.004, r2 - 0.022), (lerp(s1, s2, 0.80), 0.372), (lerp(s1, s2, 0.58), 0.338), (14.04, 0.310), (13.98, 0.306), (13.90, 0.312), (13.75, 0.355),
               (13.64, 0.395)]
        prof = [(s, r + lift) for s, r in out_] + [(s, r + lift) for s, r in in_]
        rows = [[_polar(r, s, a + width(s) * u) for s, r in prof] for u in (-1, -0.5, 0, 0.5, 1)]
        m = outward(mk.loft(rows, "Mat_Nozzle", cap_start=True, cap_end=True))
        for i, f in enumerate(m.f):  # the inside is burnt lighter
            c = [sum(m.v[q][x] for q in f) / len(f) for x in range(3)]
            rad = _polar(1.0, 0.0, a)
            if mk.vdot(face_normal(m, i), rad) < -0.4:
                m.fm[i] = "Mat_Burnt"
        m.add(mk.obox(_polar(r1 + 0.010 + lift, s1 + 0.02, a), _polar(lerp(r1, r2, 0.45) + 0.026 + lift, lerp(s1, s2, 0.45), a), 0.035, 0.010,
                      "Mat_Nozzle_Light", up=_polar(1.0, 0.0, a)))
        m.smooth_angle = 30.0
        petals.append((_polar(r1, s1, a), m, hinge_frame(mk.vcross(AFT, _polar(1.0, 0.0, a)), AFT)))
    # afterburner: liner, flame holder with radial gutters, turbine exit [photo: nozzles.jpg]
    prof = [(0.385 + (0.004 if i % 2 else 0.0), -lerp(11.9, s1 + 0.12, i / 20)) for i in range(21)]
    liner = flip(outward(mk.lathe(prof, (0, 0, 0), (0, 1, 0), 36, "Mat_Burnt", hint=(0, 0, 1))))
    liner.f, liner.fm, liner.fuv = liner.f[:-2], liner.fm[:-2], liner.fuv[:-2]
    fh = [mk.torus((0, -12.55, 0), (0, 1, 0), 0.27, 0.014, 48, 6, "Mat_Burnt")]
    for k in range(12):
        fh.append(mk.obox(_polar(0.10, 12.50, 30 * k), _polar(0.365, 12.62, 30 * k), 0.026, 0.040, "Mat_Steel_Warm", up=(0, 1, 0)))
    fh.append(mk.lathe([(1e-4, -12.66), (0.05, -12.60), (0.10, -12.50), (0.12, -12.30), (0.15, -12.0)], (0, 0, 0), (0, 1, 0), 24, "Mat_Burnt",
                       hint=(0, 0, 1)))
    fh.append(mk.disc((0, -11.95, 0), (0, -1, 0), 0.386, 40, "Mat_Steel_Dark"))
    holder = merge(fh)
    plume = []
    for ra, rb, length, mat in ((0.40, 0.06, 4.6, "Mat_Flame_Outer"), (0.27, 0.02, 3.0, "Mat_Flame_Core")):
        pr = [(lerp(ra, rb, (i / 14) ** 1.4) * (1 + 0.08 * math.sin(7 * i / 14)), -length * i / 14) for i in range(15)]
        c = mk.lathe(pr, (0, 0, 0), (0, 1, 0), 28, mat, hint=(0, 0, 1))
        c.f, c.fm, c.fuv = c.f[:-2], c.fm[:-2], c.fuv[:-2]
        plume.append(c)
    flame = merge(plume)
    MUST["petals"] = {}
    for i, (side, sx) in enumerate((("L", -1.0), ("R", 1.0)), 1):
        d = (sx * ENG_X, 0.0, ENG_Z)
        static(f"Nozzle_Skirt_{side}", "Exterior", skirt.copy().translate(d))
        names = []
        for k, (o, m, frame) in enumerate(petals):
            name = f"Nozzle_Petal_{side}_{k + 1:02d}"
            pivot(name, "Exterior", mk.vadd(o, d), m.copy().translate(d), hinge_axes=frame, extras={"control": {
                "axis": "X", "unit": "deg", "min": 0.0, "max": round(NOZ_OPEN_DEG, 4), "rest": 0.0, "kind": "nozzle", "positive": "open"}})
            names.append(name)
        MUST["petals"][side] = names
        static(f"Afterburner_Duct_{side}", "Engine_Bay", liner.copy().translate(d), keep_normals=True)
        static(f"Flame_Holder_{side}", "Engine_Bay", holder.copy().translate(d))
        o = (d[0], -14.05, d[2])
        node(f"Afterburner_Flame_{side}", "Exterior", origin=o)
        node(f"Afterburner_Flame_{side}_Mesh", f"Afterburner_Flame_{side}", "mesh", origin=o, mesh=flame.copy().translate(o), hidden=True,
             lod=False, keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Tail beam with the two airbrakes, booms beside the nozzles
# ----------------------------------------------------------------------------------------------
AB_S = (13.18, 14.25)
AB_TE = [(0.0, 13.93), (0.085, 13.94), (0.125, 14.12), (0.16, 14.24), (0.21, 14.25), (0.27, 14.20), (0.325, 14.08)]


def build_beam():
    z1, z0 = body_z(S.S_END, 0.05, True), body_z(S.S_END, 0.05, False)
    core = outward(mk.loft([[(x * w, -s, z) for x, z in ((-1, a), (1, a), (1, b), (-1, b))]
                            for s, w, a, b in ((13.10, 0.31, 0.10, -0.06), (13.93, 0.29, 0.035, -0.035))], "Mat_Steel_Dark", cap_start=True, cap_end=True))
    core.smooth_angle = 20.0
    static("Tail_Beam", "Exterior", core)
    # brake parachute housing between the panels' ends [plan; photo: a dark dome]
    static("Chute_Housing", "Exterior", merge([
        mk.lathe([(0.100, 0.40), (0.100, 0.02)], (0.0, -14.0, 0.0), (0, 1, 0), 28, "Mat_Paint_Light", hint=(0, 0, 1)),
        mk.lathe([(1e-4, -0.078), (0.040, -0.070), (0.072, -0.045), (0.092, -0.005), (0.098, 0.03)], (0.0, -14.0, 0.0), (0, 1, 0), 28, "Mat_Steel_Dark",
                 hint=(0, 0, 1))]))
    build_chute()
    for tag, sg, zr, deg in (("Upper", 1.0, z1, 56.0), ("Lower", -1.0, z0, 60.0)):
        zi = 0.012 * sg

        def col(x):
            te = pchip(abs(x), AB_TE)
            zh = body_z(S.S_END, max(abs(x), 0.02), tag == "Upper")
            out, inn = [], []
            for k in range(9):
                t = k / 8
                s = lerp(AB_S[0], te, t)
                z = lerp(zh, zi + sg * 0.010, ((s - AB_S[0]) / (AB_S[1] - AB_S[0])) ** 1.15)
                out.append((x, -s, z))
                inn.append((x, -s, lerp(z, zi + sg * 0.004, 0.55) if k < 8 else z - sg * 0.006))
            return out + inn[::-1]
        xs = [-0.325, -0.30, -0.27, -0.21, -0.16, -0.125, -0.085, -0.04, 0.0, 0.04, 0.085, 0.125, 0.16, 0.21, 0.27, 0.30, 0.325]
        m = outward(mk.loft([col(x) for x in xs], None, cap_start=True, cap_end=True))
        for i in range(len(m.f)):
            if face_normal(m, i)[2] * sg < -0.5:
                m.fm[i] = "Mat_Primer_Red"  # inside of the panels
        m.smooth_angle = 28.0
        a, b = P(-0.32, AB_S[0], zr), P(0.32, AB_S[0], zr)
        h = mk.vsub(b, a)
        if mk.vcross(h, AFT)[2] * sg < 0:  # + opens
            h = mk.vmul(h, -1.0)
        o = P(0.0, AB_S[0], zr)
        pivot(f"Airbrake_{tag}", "Exterior", o, skin(m, "plan"), hinge_axes=hinge_frame(h, AFT))
        CONTROLS.append(dict(node=f"Airbrake_{tag}", kind="airbrake", surface="Fuselage", positive="open", min_deg=0.0, max_deg=deg,
                             hinge=(a, b), command_sign=1.0))

    def boom():
        rings = []
        for s in stations(13.12, 14.50, 0.12) + [14.56, 14.60, 14.63, 14.645, 14.65]:
            u = max((s - 14.45) / 0.20, 0.0)
            k = math.sqrt(max(1 - u * u, 0.0))
            xo = pchip(s, [(13.1, 1.735), (13.5, 1.820), (14.2, 1.945), (14.65, 1.900)])
            xi = pchip(s, [(13.1, 1.345), (13.5, 1.385), (14.45, 1.425), (14.65, 1.500)])
            zt, zb = pchip(s, [(13.1, 0.196), (13.6, 0.165), (14.65, 0.085)]), pchip(s, [(13.1, 0.006), (13.6, -0.012), (14.65, -0.015)])
            cx, cz = (xo + xi) / 2, (zt + zb) / 2
            hx, hz = (xo - xi) / 2 * (0.35 + 0.65 * k), (zt - zb) / 2 * max(k, 0.02)
            r = []
            for q in range(32):
                a = 2 * math.pi * q / 32
                c, sn = math.cos(a), math.sin(a)
                e = 2 / 5.0
                r.append((cx + hx * math.copysign(abs(c) ** e, c), -s, cz + hz * math.copysign(abs(sn) ** e, sn)))
            rings.append(r)
        m = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
        for i in range(len(m.f)):
            n = face_normal(m, i)
            if abs(n[2]) < 0.55:
                m.fm[i] = "Mat_Paint_Light"
        m.smooth_angle = 40.0
        return m

    two_sides("Tail_Boom", "Exterior", boom)


def build_chute():
    """Brake parachute, cruciform, 17 m2 [book p. 12; photo chute_open.jpg]: hidden until streamed."""
    o = (0.0, -14.05, 0.0)
    dist, half, arm = 13.0, 1.32, 2.82  # five squares of 1.84 m: 17 m2 laid flat
    cloth, lines = [], []

    def cap(a, b):  # a dome over the cross's two bands
        r2 = (a * a + b * b) / (arm * arm)
        return (a * (1 - 0.14 * r2), -14.05 - dist - 1.15 * (1 - r2), b * (1 - 0.14 * r2))
    w = half * 0.70
    for swap in (False, True):
        def fn(u, v, swap=swap):
            a, b = lerp(-arm, arm, u), lerp(-w, w, v)
            return cap(b, a) if swap else cap(a, b)
        band = mk.sheet(fn, 14, 6, "Mat_Chute")
        band.smooth_angle = 60.0
        cloth.append(band)
        for v in (0.0, 0.33, 0.67, 1.0):
            for u in (0.0, 1.0):
                lines.append(mk.tube((0.0, -14.05 - 6.2, 0.0), fn(u, v), 0.006, 4, "Mat_Chute_Line"))
    lines.append(mk.tube((0.0, -14.02, 0.0), (0.0, -14.05 - 6.2, 0.0), 0.016, 6, "Mat_Chute_Line"))
    node("Brake_Chute", "Exterior", origin=o)
    node("Brake_Chute_Mesh", "Brake_Chute", "mesh", origin=o, mesh=merge(cloth + lines), hidden=True, lod=False, keep_normals=True)
    MUST["chute_area_m2"] = 2 * (2 * arm) * (2 * w) - (2 * w) ** 2


# ----------------------------------------------------------------------------------------------
# Wing
# ----------------------------------------------------------------------------------------------
def gross_wing_area():
    """Trapezoid of the book: carried to the centreline, straight to the tip."""
    c0 = WING_TE0 - WING_LE0
    ct = c0 - (WING_LE_SLOPE - WING_TE_SLOPE) * WING_X1
    return WING_X1 * (c0 + ct)


def reference_mac():
    """Mean aerodynamic chord of that trapezoid and the station of its leading edge."""
    c0 = WING_TE0 - WING_LE0
    ct = c0 - (WING_LE_SLOPE - WING_TE_SLOPE) * WING_X1
    k = ct / c0
    y = WING_X1 / 3 * (1 + 2 * k) / (1 + k)
    return 2 / 3 * c0 * (1 + k + k * k) / (1 + k), WING_LE0 + WING_LE_SLOPE * y


def wing_le(x):
    x = abs(x)
    return pchip(x, TIP_LE) if x > TIP_LE[0][0] else WING_LE0 + WING_LE_SLOPE * x


def wing_te(x):
    x = abs(x)
    return pchip(x, TIP_TE) if x > TIP_TE[0][0] else WING_TE0 + WING_TE_SLOPE * x


def wing_mid(x):
    (xa, za), (xb, zb) = WING_Z
    return za + (zb - za) * (abs(x) - xa) / (xb - xa)


def wing_pt(x, c, upper, dz=0.0):
    le = wing_le(x)
    chord = wing_te(x) - le
    zc = -pchip(abs(x), WING_DROOP) * chord * max(1 - c / 0.35, 0.0) ** 2
    zt = pchip(abs(x), WING_TC) * _yt(c) * chord + 0.0012 * min(chord / 0.3, 1.0)
    return (x, -(le + c * chord), wing_mid(x) + zc + (zt if upper else -zt) + dz)


def wing_z(x, s, upper=True, dz=0.0):
    le = wing_le(x)
    return wing_pt(x, min(max((s - le) / (wing_te(x) - le), 0.0), 1.0), upper, dz)[2]


def _c_line(x, line):
    (xa, sa), (xb, sb) = line
    s = lerp(sa, sb, (abs(x) - xa) / (xb - xa))
    le = wing_le(x)
    return (s - le) / (wing_te(x) - le)


def _wing_ring(x, c0, c1, round_front=False, n=17):
    cs = _cs(c0, c1, n)
    up = [wing_pt(x, c, True) for c in cs]
    lo = [wing_pt(x, c, False) for c in reversed(cs)]
    if round_front:  # nose radius of a control surface: pull the first points together
        mid = tuple((up[0][k] + lo[-1][k]) / 2 for k in range(3))
        up[0] = mk.vlerp(up[0], mid, 0.55)
        lo[-1] = mk.vlerp(lo[-1], mid, 0.55)
    return up + lo


def _hinge(line, xa, xb):
    def p(x):
        c = _c_line(x, line)
        a, b = wing_pt(x, c, True), wing_pt(x, c, False)
        return (x, a[1], (a[2] + b[2]) / 2)
    return p(xa), p(xb)


def _pivot_pair(name, right, hinge, kind, lo, hi, surface, positive, sign_l=1.0, sign_r=1.0, fwd=False, flat="plan"):
    """Hinged surface on both sides; + rotation is the same physical sense left and right."""
    a, b = hinge
    t = (0.0, 1.0, 0.0) if fwd else AFT
    for side, sx in (("R", 1.0), ("L", -1.0)):
        pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
        m = skin(right.copy() if sx > 0 else right.mirrored_x(), flat)
        h = mk.vsub(pb, pa)
        if mk.vcross(h, t)[2] > 0:  # + moves the free edge down
            h = mk.vmul(h, -1.0)
        pivot(f"{name}_{side}", "Exterior", pa, m, hinge_axes=hinge_frame(h, t))
        CONTROLS.append(dict(node=f"{name}_{side}", kind=kind, surface=f"{surface}_{side}", positive=positive, min_deg=lo, max_deg=hi,
                             hinge=(pa, pb), command_sign=sign_r if sx > 0 else sign_l))


TIP_XS = [4.90, 5.02, 5.15, 5.27, 5.37, 5.45, 5.52, 5.575, 5.615, 5.642, 5.660, 5.671, 5.677, 5.6795]


def build_wing():
    g = GAP
    edges = (LEF_IN_X, LEF_OUT_X, FLAP_X, AIL_X)
    cuts = {WING_X0, 1.60}
    for a, b in edges:
        cuts |= {a - g, a + g, b - g, b + g}
    cuts = sorted(cuts | {round(v, 3) for v in stations(2.0, 3.35, 0.24) + stations(3.85, 4.65, 0.24)} | set(TIP_XS))
    rings = []
    for x in cuts:
        c0, c1 = 0.0, 1.0
        for (a, b), h in ((LEF_IN_X, LEF_IN_H), (LEF_OUT_X, LEF_OUT_H)):
            if a < x < b:
                c0 = _c_line(x, h) + g * 0.3
        for (a, b), h in ((FLAP_X, FLAP_H), (AIL_X, AIL_H)):
            if a < x < b:
                c1 = _c_line(x, h) - g * 0.3
        rings.append(_wing_ring(x, c0, c1))
    w = mk.weld(outward(mk.loft(rings, None, cap_start=True, cap_end=True)))
    w.smooth_angle = 32.0
    static("Wing_R", "Exterior", skin(w.copy(), "plan"))
    static("Wing_L", "Exterior", skin(w.mirrored_x(), "plan"))

    def panel(xr, line, front):
        xs = stations(xr[0] + 2 * g, xr[1] - 2 * g, 0.24)
        if front:
            r = [_wing_ring(x, 0.0, _c_line(x, line) - g * 0.3) for x in xs]
        else:
            r = [_wing_ring(x, _c_line(x, line) + g * 0.3, 1.0, True) for x in xs]
        m = outward(mk.loft(r, None, cap_start=True, cap_end=True))
        m.smooth_angle = 30.0
        return m, _hinge(line, xs[0], xs[-1])

    for tag, xr, line in (("Inner", LEF_IN_X, LEF_IN_H), ("Outer", LEF_OUT_X, LEF_OUT_H)):
        m, h = panel(xr, line, True)
        _pivot_pair("LEF_" + tag, m, h, "leading_edge_flap", 0.0, 20.0, "Wing", "leading_edge_down", fwd=True)
    m, h = panel(FLAP_X, FLAP_H, False)
    _pivot_pair("Flap", m, h, "flap", 0.0, 25.0, "Wing", "trailing_edge_down")
    m, h = panel(AIL_X, AIL_H, False)
    _pivot_pair("Aileron", m, h, "flaperon", -25.0, 15.0, "Wing", "trailing_edge_down", sign_l=-1.0, sign_r=1.0)

    # three launch rails under each wing [photos of 4103: empty, dark undersides]
    for k, (x, s0, ln) in enumerate(((2.39, 8.55, 1.75), (3.13, 9.20, 1.60), (3.79, 9.75, 1.55)), 1):
        def rail(x=x, s0=s0, ln=ln):
            out = []
            rr = []
            for t, w in ((0.0, 0.10), (0.03, 0.45), (0.10, 0.85), (0.22, 1.0), (0.80, 1.0), (0.93, 0.7), (1.0, 0.25)):
                s = s0 + 0.12 + t * (ln - 0.30)
                top = wing_z(x, max(s, wing_le(x) + 0.05), False) + 0.02
                rr.append([(x + sx * 0.040 * w, -s, z) for sx, z in ((-1, top), (1, top))] +
                          [(x + sx * 0.045 * w, -s, wing_z(x, max(s, wing_le(x) + 0.05), False) - 0.155) for sx in (1, -1)])
            p = outward(mk.loft(rr, "Mat_Paint_Light", cap_start=True, cap_end=True))
            p.smooth_angle = 35.0
            out.append(p)
            z = wing_z(x, s0 + ln / 2, False) - 0.205
            rb = []
            for t, w in ((0.0, 0.15), (0.03, 0.6), (0.09, 1.0), (0.95, 1.0), (1.0, 0.7)):
                s = s0 + t * ln
                rb.append([(x + a * 0.060 * w, -s, z + b * 0.055 * w) for a, b in ((-1, 0.9), (1, 0.9), (1, -0.4), (0.45, -1), (-0.45, -1), (-1, -0.4))])
            b_ = outward(mk.loft(rb, "Mat_Rail_Dark", cap_start=True, cap_end=True))
            b_.smooth_angle = 30.0
            out.append(b_)
            return merge(out)
        two_sides(f"Pylon_{k}", "Exterior", rail)

    # position lights at the tips, sensor blisters, static dischargers [top view]
    for side, sx, mat in (("R", 1.0, "Mat_Lamp_Green"), ("L", -1.0, "Mat_Lamp_Red")):
        static(f"Nav_Light_{side}", "Exterior", mk.sphere((sx * 5.42, -11.20, wing_mid(5.42) - 0.012), 0.030, 12, 8, mat, scale=(1.0, 2.6, 0.55)))
    dis = merge([mk.tube((x, -wing_te(x) + 0.01, wing_mid(x)), (x, -wing_te(x) - 0.10, wing_mid(x)), 0.004, 5, "Mat_Black") for x in (4.95, 5.15, 5.35)])
    static("Static_Dischargers_R", "Exterior", dis)
    static("Static_Dischargers_L", "Exterior", dis.mirrored_x())


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def stab_le(x):
    return pchip(x, STAB_TIP_LE) if x > STAB_TIP_LE[0][0] else STAB_LE[0] + (x - STAB_LE[1]) * STAB_LE[2]


def stab_te(x):
    return pchip(x, STAB_TIP_TE) if x > STAB_TIP_TE[0][0] else STAB_TE[0] + (x - STAB_TE[1]) * STAB_TE[2]


def stab_z(x):
    return STAB_Z - (abs(x) - STAB_X[0]) * math.tan(math.radians(STAB_ANHEDRAL))


def fin_x(z):
    return FIN_X + (z - FIN_ZX) * math.tan(math.radians(FIN_CANT))


def fin_half(z, c, chord):
    """Half thickness: 4.5 % of the chord, at the wide foot no more than the traced stump."""
    t = min(0.045 * chord, lerp(0.165, 0.115, blend(z, 0.25, 0.60)))
    return t * _yt(c) + 0.001 * min(chord / 0.3, 1.0)


def rud_hinge(z):
    (s0, z0), (s1, z1) = RUD_H
    return s0 + (s1 - s0) * (z - z0) / (z1 - z0)


def build_tail():
    x0, x1 = STAB_X
    rings = []
    for x in stations(x0, 3.60, 0.2) + [3.66, 3.72, 3.77, 3.81, 3.84, 3.862, 3.877, 3.885, 3.8893]:
        le, te = stab_le(x), stab_te(x)
        tc = lerp(*STAB_TC, (x - x0) / (x1 - x0))
        cs = _cs(0.0, 1.0, 15)
        row = [(c, tc * _yt(c) * (te - le) + 0.001 * min((te - le) / 0.3, 1.0)) for c in cs]
        rings.append([(x, -(le + c * (te - le)), stab_z(x) + z) for c, z in row] + [(x, -(le + c * (te - le)), stab_z(x) - z) for c, z in reversed(row)])
    m = mk.weld(outward(mk.loft(rings, None, cap_start=True, cap_end=True)))
    m.smooth_angle = 32.0
    # all-moving about an axis swept 45 deg; in the file the turn is stream-wise (README "Tailplane")
    ax, asn = STAB_AXIS
    a, b = ((x, -(asn + (x - ax)), stab_z(x)) for x in (x0, 3.45))
    _pivot_pair("Stab_H", m, (a, b), "elevator", -round(35.0 * STAB_ACROSS, 2), round(15.0 * STAB_ACROSS, 2), "Stab_H", "trailing_edge_down")
    for side, sx in (("R", 1.0), ("L", -1.0)):
        s = asn + (x0 - ax)
        static(f"Stab_Pivot_{side}", "Exterior", mk.tube((sx * 1.86, -s, STAB_Z), (sx * (x0 + 0.01), -s - 0.06, STAB_Z), 0.055, 20, "Mat_Steel"))

    def ring(z, c_from=None, c_to=None, te=None):
        le = pchip(z, FIN_LE)
        end = pchip(z, FIN_TE) if te is None else te
        chord = end - le
        cs = _cs((c_from - le) / chord if c_from else 0.0, (c_to - le) / chord if c_to else 1.0, 17)
        rgt = [(fin_x(z) + fin_half(z, c, chord), -(le + c * chord), z) for c in cs]
        lft = [(2 * fin_x(z) - p[0], p[1], p[2]) for p in reversed(rgt)]
        return rgt + lft

    g = 0.004
    zz = [0.19, 0.30, 0.42, 0.475, 0.50, 0.53, 0.57, 0.62, RUD_Z[0] - g]
    r = [ring(z) for z in zz]
    for z in stations(RUD_Z[0], RUD_Z[1], 0.15):
        te = pchip(z, RUD_TE)
        r.append(ring(z, None, rud_hinge(z) - g, te))
    r += [ring(z) for z in [RUD_Z[1] + g] + stations(2.0, 2.70, 0.17) + [2.76, 2.82, 2.88, 2.93, 2.96, 2.98, 2.993, 2.9995]]
    fin = mk.weld(outward(mk.loft(r, None, cap_start=True, cap_end=True)))
    fin.smooth_angle = 32.0
    static("Stab_V_R", "Exterior", skin(fin.copy(), "fin"))
    static("Stab_V_L", "Exterior", skin(fin.mirrored_x(), "fin"))
    zs = stations(RUD_Z[0] + g, RUD_Z[1] - g, 0.2)
    rr = []
    for z in zs:
        rr.append(ring(z, rud_hinge(z) + g, None, pchip(z, RUD_TE)))
    rud = outward(mk.loft(rr, None, cap_start=True, cap_end=True))
    rud.smooth_angle = 30.0
    for side, sx in (("R", 1.0), ("L", -1.0)):
        a, b = ((sx * fin_x(z), -rud_hinge(z), z) for z in (zs[0], zs[-1]))
        h = mk.vsub(b, a)
        if mk.vcross(h, AFT)[0] > 0:  # + trailing edge to the left
            h = mk.vmul(h, -1.0)
        pivot(f"Rudder_{side}", "Exterior", a, skin(rud.copy() if sx > 0 else rud.mirrored_x(), "fin"), hinge_axes=hinge_frame(h, AFT))
        CONTROLS.append(dict(node=f"Rudder_{side}", kind="rudder", surface=f"Stab_V_{side}", positive="trailing_edge_left", min_deg=-25.0,
                             max_deg=25.0, hinge=(a, b), command_sign=1.0))

    # flare dispensers ahead of the fins [plan: s 8.70 to 10.65, top z 0.51]
    def bvp():
        rr = []
        for s, zt in ((8.66, 0.335), (8.74, 0.40), (8.85, 0.445), (9.10, 0.465), (10.68, 0.512)):
            zb = body_z(s, 1.60) - 0.03
            w = 0.052
            xm = 1.605
            rr.append([(xm - w, -s, zb), (xm + w, -s, zb), (xm + w, -s, zt - 0.012), (xm + w - 0.012, -s, zt), (xm - w + 0.012, -s, zt), (xm - w, -s, zt - 0.012)])
        m = outward(mk.loft(rr, "Mat_Paint_Light", cap_start=True, cap_end=True))
        for s in stations(9.2, 10.55, 0.225):  # cartridge blocks
            m.add(mk.box((1.605, -s, pchip(s, [(9.1, 0.465), (10.68, 0.512)]) + 0.0005), (0.075, 0.185, 0.004), "Mat_Steel_Dark"))
        m.smooth_angle = 25.0
        return m

    two_sides("Flare_Dispenser", "Exterior", bvp)

    # warning receiver pods and the rudders' actuator fairings on the fins' outer faces [side view]
    def pods():
        out = []
        for z, s0, s1, r in ((2.22, 14.02, 14.92, 0.045), (2.40, 14.42, 14.80, 0.032)):
            x = fin_x(z) + 0.012
            n = s1 - s0
            out.append(mk.lathe([(1e-4, 0.0), (r * 0.55, -0.03 * n / 0.4), (r * 0.9, -0.16 * n), (r, -0.35 * n), (r, -0.80 * n), (r * 0.6, -0.93 * n), (r * 0.2, -n)],
                                (x, -s0, z), (0, 1, 0), 16, "Mat_Paint_Light", hint=(0, 0, 1)))
        for z in (1.02, 1.62):
            s = rud_hinge(z)
            for sg in (1,):
                out.append(mk.sphere((fin_x(z) + sg * 0.030, -s, z), 0.030, 12, 8, None, scale=(0.9, 6.0, 1.0)).set_mat("Mat_Paint_Dark"))
        m = merge(out)
        m.smooth_angle = 40.0
        return m

    two_sides("Fin_Pods", "Exterior", pods)
    dis = []
    for sx in (-1, 1):
        dis.append(mk.tube((sx * fin_x(1.95), -14.60, 1.95), (sx * fin_x(1.95), -14.88, 1.95), 0.006, 6, "Mat_Steel"))
        dis.append(mk.tube((sx * fin_x(2.22), -14.90, 2.22), (sx * fin_x(2.22), -15.10, 2.22), 0.006, 6, "Mat_Steel"))
    static("Fin_Aerials", "Exterior", merge(dis), lod=False)
    static("Tail_Light", "Exterior", mk.sphere((-fin_x(1.96), -14.63, 1.99), 0.022, 10, 8, "Mat_Lamp_White", scale=(1.0, 1.6, 1.0)))


# ----------------------------------------------------------------------------------------------
# Canopy: the same surface as the body above the sill, cut along the slanted arch
# ----------------------------------------------------------------------------------------------
ARCH_ST = 3.75  # crown of the windscreen arch [side view]
ARCH_K = 0.465  # metres aft per metre down
HOOD_HINGE_S = 5.84


def canopy_pt(st, j, off=0.0, side=1.0):
    """Point of column j on the arch whose crown is at station st; off: along the section's normal."""
    k = ARCH_K * blend(st, 2.95, 3.70) * (1 - blend(st, 3.9, 5.6))
    zt = pchip(st, S.ZT)
    s = st
    for _ in range(5):
        x, z = S.half(min(max(s, 2.931), 5.8695))[j]
        s = st + k * (zt - z)
    if off:
        h = S.half(s)
        a, b = h[max(j - 1, 0)], h[j + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        if j == 0:
            dx, dz = 1.0, 0.0
        n = math.hypot(dx, dz)
        x, z = x - dz / n * off, z + dx / n * off
    return (side * x, -s, z)


def canopy_arc(st, j1, off=0.0):
    return [canopy_pt(st, j, off, -1.0) for j in range(j1, 0, -1)] + [canopy_pt(st, j, off) for j in range(j1 + 1)]


def build_canopy():
    def up(m):
        for i in range(len(m.f)):
            n = face_normal(m, i)
            pts = [m.v[k] for k in m.f[i]]
            c = [sum(p[a] for p in pts) / len(pts) for a in range(3)]
            if n[0] * c[0] + n[2] * (c[2] - 0.6) < 0:
                m.f[i] = tuple(reversed(m.f[i]))
        return m

    def sheet(sts, j0, j1, mat, off=0.0):
        """Both sides between the columns j0 and j1 (j0 = 0: one piece over the top)."""
        if j0 == 0:
            m = mk.loft([canopy_arc(s, j1, off) for s in sts], mat, closed=False)
        else:
            m = merge([mk.loft([[canopy_pt(s, j, off, sd) for j in range(j0, j1 + 1)] for s in sts], mat, closed=False) for sd in (1.0, -1.0)])
        m.smooth_angle = 60.0
        return up(m)

    def band(sa, sb, j1, mat, th=0.026, off=0.005):
        a, b, c, d = canopy_arc(sa, j1, off), canopy_arc(sb, j1, off), canopy_arc(sb, j1, off - th), canopy_arc(sa, j1, off - th)
        m = mk.loft([a, b, c, d, a], mat, closed=False)
        m.smooth_angle = 35.0
        return m

    def rail(sts, j0, j1, mat):
        """Frame along the sill: outer face flush with the skin, inner face 24 mm inside."""
        parts = []
        for sd in (1.0, -1.0):
            rr = []
            for s in sts:
                o = [canopy_pt(s, j, 0.003, sd) for j in range(j0, j1 + 1)]
                rr.append(o + [canopy_pt(s, j, -0.024, sd) for j in range(j1, j0 - 1, -1)])
            r = outward(mk.loft(rr, mat, cap_start=True, cap_end=True))
            r.smooth_angle = 35.0
            parts.append(r)
        return merge(parts)

    ws = [2.934, 2.945, 2.96, 2.98, 3.01, 3.05, 3.10, 3.16, 3.23, 3.31, 3.40, 3.50, 3.60, 3.68, ARCH_ST]
    static("Windscreen", "Exterior", sheet(ws, 0, S.KS - 1, "Mat_Glass"), keep_normals=True)
    static("Windscreen_Frame", "Exterior", merge([rail(ws[2:], S.KS - 1, S.KS, "Mat_Paint_Dark"), band(ARCH_ST - 0.060, ARCH_ST - 0.002, S.KS, "Mat_Paint_Dark")]))
    hs = [ARCH_ST + 0.004] + stations(3.85, CANOPY_GLASS_END, 0.13)
    rear = stations(CANOPY_GLASS_END, COCKPIT[1] - 0.004, 0.09)
    hinge = (0.0, -HOOD_HINGE_S, pchip(HOOD_HINGE_S, S.ZT) - 0.10)
    pivot("Canopy", "Exterior", hinge, sheet(hs, 0, KG, "Mat_Glass"), keep_normals=True, extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": CANOPY_OPEN_DEG, "rest": 0.0, "kind": "canopy", "positive": "open"}})
    metal = _shell(sheet(rear, 0, S.KS, None), 0.014, "Mat_Cockpit_Grey")
    frame = [rail(hs + rear[1:3], KG, S.KS, "Mat_Paint_Dark"), band(ARCH_ST + 0.002, ARCH_ST + 0.050, S.KS, "Mat_Paint_Dark"),
             band(CANOPY_GLASS_END - 0.03, CANOPY_GLASS_END + 0.03, S.KS, "Mat_Paint_Dark"), skin(metal)]
    # three mirrors on the arch [photo cockpit_overall.jpg]
    for x, z in ((0.0, 0.0), (0.225, -0.085), (-0.225, -0.085)):
        c = (x, -ARCH_ST - 0.06, 1.243 + z)
        frame.append(mk.box(c, (0.100, 0.016, 0.044), "Mat_Panel_Black"))
        frame.append(mk.box((c[0], c[1] - 0.009, c[2]), (0.088, 0.003, 0.034), "Mat_Chrome"))
    node("Canopy_Frame", "Canopy", "mesh", origin=hinge, mesh=merge(frame))


CANOPY_OPEN_DEG = 28.0  # [side view with the hood raised]


# ----------------------------------------------------------------------------------------------
# Undercarriage: nose leg folds aft, main legs forward with the wheels turning flat [plan, photos]
# ----------------------------------------------------------------------------------------------
def _basis(d, w):
    """Orthonormal frame from the leg's direction and its wheel axle."""
    d = mk.vnorm(d)
    w = mk.vnorm(mk.vsub(w, mk.vmul(d, mk.vdot(w, d))))
    return (d, w, mk.vcross(d, w))


def _turn(b0, b1):
    """Axis and angle in degrees of the rotation taking the frame b0 to b1."""
    r = [[sum(b1[k][i] * b0[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    c = (r[0][0] + r[1][1] + r[2][2] - 1) / 2
    ax = (r[2][1] - r[1][2], r[0][2] - r[2][0], r[1][0] - r[0][1])
    return mk.vnorm(ax), math.degrees(math.atan2(mk.vlen(ax) / 2, c))


def build_gear():
    G = "Mat_Gear_Grey"
    hub = "Mat_Hub_Green"
    # --- main leg (right): cylinder with a trailing-link fork; the wheel stands outboard of it
    hp = P(*MAIN_HINGE)
    wx = TRACK / 2
    ax = P(wx, MAIN_S, CONTACT_Z_MAIN + MAIN_R)
    foot = P(1.315, MAIN_S - 0.01, CONTACT_Z_MAIN + MAIN_R + 0.02)
    leg = merge([
        mk.sphere(hp, 0.082, 18, 12, G),
        mk.tube(hp, mk.vlerp(hp, foot, 0.62), 0.068, 22, G),
        mk.tube(mk.vlerp(hp, foot, 0.60), mk.vlerp(hp, foot, 0.65), 0.080, 22, G),
        mk.tube(mk.vlerp(hp, foot, 0.60), mk.vlerp(hp, foot, 0.96), 0.048, 18, "Mat_Chrome"),
        mk.tube(mk.vlerp(hp, foot, 0.90), foot, 0.072, 18, G),
        mk.tube(mk.vadd(foot, (-0.05, 0, -0.02)), mk.vadd(ax, (0.10, 0, 0)), 0.045, 16, "Mat_Steel"),
        # torque links ahead of the oleo
        mk.obox(mk.vadd(mk.vlerp(hp, foot, 0.63), (0, 0.075, 0)), mk.vadd(mk.vlerp(hp, foot, 0.79), (0, 0.215, 0)), 0.055, 0.024, G, up=(0, 1, 0)),
        mk.obox(mk.vadd(mk.vlerp(hp, foot, 0.79), (0, 0.215, 0)), mk.vadd(mk.vlerp(hp, foot, 0.97), (0, 0.06, 0)), 0.055, 0.024, G, up=(0, 1, 0)),
        mk.tube(mk.vadd(ax, (-0.150, 0, 0)), mk.vadd(ax, (-0.085, 0, 0)), 0.185, 30, "Mat_Steel_Dark"),  # brake housing
        mk.tube(P(1.17, 10.11, -0.03), mk.vlerp(hp, foot, 0.36), 0.030, 14, G),  # drag brace, aft
        mk.tube(P(1.17, 10.11, -0.03), mk.vlerp(P(1.17, 10.11, -0.03), mk.vlerp(hp, foot, 0.36), 0.55), 0.045, 14, G),
        mk.polytube([mk.vadd(hp, (0.05, 0.08, -0.05)), mk.vadd(mk.vlerp(hp, foot, 0.5), (0.02, 0.085, 0.02)), mk.vadd(foot, (0.03, 0.09, 0.12)),
                     mk.vadd(ax, (-0.13, 0.10, 0.10))], 0.010, 6, "Mat_Black"),
    ])
    leg.smooth_angle = 35.0
    d0 = mk.vsub(ax, hp)
    dl = mk.vnorm(d0)
    ddx, ddz = MAIN_STOWED[0] - MAIN_HINGE[0], MAIN_STOWED[1] - MAIN_HINGE[2]
    r0 = mk.vlen(d0)
    ds = (ddx / r0, math.sqrt(r0 * r0 - ddx * ddx - ddz * ddz) / r0, ddz / r0)
    best = None
    for sg in (1.0, -1.0):
        # the axle keeps its angle to the leg; stowed it stands almost upright: the wheel lies flat
        up = (-0.10 * sg, 0.0, sg)
        up = mk.vnorm(mk.vsub(up, mk.vmul(ds, mk.vdot(up, ds))))
        axis, ang = _turn(_basis(dl, (1.0, 0.0, 0.0)), _basis(ds, up))
        if best is None or ang < best[1]:
            best = (axis, ang)
    axis, ang = best
    MUST["main_retract_deg"] = ang
    MUST["main_stowed"] = mk.rot_point(ax, axis, ang, hp)
    wheel = _wheel(ax, MAIN_R, MAIN_W, hub, 12)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * hp[0], hp[1], hp[2])
        h = axis if sx > 0 else (axis[0], -axis[1], -axis[2])  # mirror image of a rotation axis
        pivot(f"Gear_Main_{side}", "Exterior", o, leg if sx > 0 else leg.mirrored_x(), hinge_axes=_axis_frame(h), extras={"control": {
            "axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3), "rest": 0.0, "kind": "gear_retraction", "positive": "retract",
            "retracted_deg": round(ang, 3)}})
        pivot(f"Wheel_Main_{side}", f"Gear_Main_{side}", (sx * ax[0], ax[1], ax[2]), wheel if sx > 0 else wheel.mirrored_x(), hinge_axes=IDENT,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * wx, -MAIN_S, CONTACT_Z_MAIN),
              extras={"gear": {"radius_m": MAIN_R, "strut_travel_m": MAIN_TRAVEL, "spring_axis": "+Y"}})

    # --- nose leg: levered fork, twin wheels, mudguard
    hn = P(*NOSE_HINGE)
    an = P(0.0, NOSE_S, CONTACT_Z_NOSE + NOSE_R)
    knee = P(0.0, NOSE_S - 0.18, CONTACT_Z_NOSE + 2 * NOSE_R + 0.03)
    nl = merge([
        mk.tube(P(-0.20, NOSE_HINGE[1], NOSE_HINGE[2]), P(0.20, NOSE_HINGE[1], NOSE_HINGE[2]), 0.045, 16, G),
        mk.tube(P(-0.18, NOSE_HINGE[1], NOSE_HINGE[2]), mk.vlerp(hn, knee, 0.45), 0.028, 12, G),
        mk.tube(P(0.18, NOSE_HINGE[1], NOSE_HINGE[2]), mk.vlerp(hn, knee, 0.45), 0.028, 12, G),
        mk.tube(hn, mk.vlerp(hn, knee, 0.70), 0.062, 20, G),
        mk.tube(mk.vlerp(hn, knee, 0.66), mk.vlerp(hn, knee, 0.74), 0.078, 20, G),
        mk.tube(mk.vadd(mk.vlerp(hn, knee, 0.50), (0.0, 0.06, 0)), mk.vadd(mk.vlerp(hn, knee, 0.50), (0.0, 0.13, 0)), 0.055, 16, G),
        mk.disc(mk.vadd(mk.vlerp(hn, knee, 0.50), (0.0, 0.132, 0)), (0, 1, 0), 0.050, 16, "Mat_Lamp_White"),
        mk.polytube([mk.vadd(hn, (0.05, 0.05, -0.05)), mk.vadd(mk.vlerp(hn, knee, 0.5), (0.075, 0.02, 0)), mk.vadd(knee, (0.06, 0.03, 0.10))], 0.008, 6,
                    "Mat_Black"),
    ])
    nl.smooth_angle = 35.0
    guard = []  # mudguard behind the wheels, down to a rod across
    for a in range(-20, 111, 10):
        r = NOSE_R + 0.035
        aa = math.radians(a)
        guard.append([(x, an[1] - r * math.cos(aa), an[2] + r * math.sin(aa)) for x in (-0.25, 0.25)])
    gm = mk.loft(guard, "Mat_Gear_Grey", closed=False)
    gm.smooth_angle = 60.0
    lower = merge([
        mk.tube(mk.vlerp(hn, knee, 0.70), knee, 0.045, 16, "Mat_Chrome"),
        mk.tube(mk.vadd(knee, (0, 0, 0.12)), mk.vadd(knee, (0, 0, -0.06)), 0.062, 18, G),
        mk.obox(mk.vadd(knee, (0, 0, -0.02)), an, 0.060, 0.085, G),
        mk.tube(mk.vadd(an, (-0.265, 0, 0)), mk.vadd(an, (0.265, 0, 0)), 0.026, 14, "Mat_Steel"),
        mk.tube(mk.vadd(knee, (0, -0.02, 0.10)), mk.vadd(an, (0, -0.05, 0.16)), 0.028, 12, "Mat_Chrome"),
        gm,
    ])
    lower.smooth_angle = 35.0
    a0, b0 = mk.vsub(an, hn), mk.vsub(P(*NOSE_STOWED), hn)
    axis, ang = mk.vnorm(mk.vcross(a0, b0)), math.degrees(math.atan2(mk.vlen(mk.vcross(a0, b0)), mk.vdot(a0, b0)))
    MUST["nose_retract_deg"] = ang
    pivot("Gear_Nose", "Exterior", hn, nl, hinge_axes=_axis_frame(axis), extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3), "rest": 0.0, "kind": "gear_retraction", "positive": "retract",
        "retracted_deg": round(ang, 3)}})
    so = mk.vlerp(hn, knee, 0.70)
    pivot("Nose_Steer", "Gear_Nose", so, lower, hinge_axes=_axis_frame(mk.vsub(hn, knee)), extras={"control": {
        "axis": "X", "unit": "deg", "min": -NOSE_STEER_DEG, "max": NOSE_STEER_DEG, "rest": 0.0, "kind": "steering", "positive": "wheel_left"}})
    pair = merge([_wheel((sx * 0.170, an[1], an[2]), NOSE_R, NOSE_W, hub, 8) for sx in (-1, 1)])
    pair.smooth_angle = 40.0
    pivot("Wheel_Nose", "Nose_Steer", an, pair, hinge_axes=IDENT, extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
    point("Pt_Gear_Contact_Nose", (0.0, -NOSE_S, CONTACT_Z_NOSE),
          extras={"gear": {"radius_m": NOSE_R, "strut_travel_m": NOSE_TRAVEL, "spring_axis": "+Y"}})
    # folding drag brace ahead of the leg: lies in the bay with the gear up, swings down with the doors
    (_, bs, bz), bl = NOSE_BRACE
    bh = P(0.0, bs, bz)
    joint = mk.vlerp(hn, knee, 0.45)
    dv = mk.vsub(joint, bh)
    deg = math.degrees(math.atan2(-dv[2], -dv[1]))
    bl = mk.vlen(dv)
    brace = merge([mk.obox(bh, mk.vadd(bh, (0.0, -bl, 0.0)), 0.05, 0.05, G), mk.tube(mk.vadd(bh, (-0.07, 0, 0)), mk.vadd(bh, (0.07, 0, 0)), 0.035, 14, G)])
    brace.smooth_angle = 35.0
    pivot("Gear_Brace_Nose", "Exterior", bh, brace, hinge_axes=hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)), extras=_door_extras(round(deg, 2)))
    DOORS.append(("Gear_Brace_Nose", round(deg, 2)))
    build_doors()
    build_wheel_doors()
    build_wells()


DOORS = []


def build_doors():
    for side, sx in (("R", 1.0), ("L", -1.0)):
        for tag, bay, j_free, j_hinge, deg in (("Nose", NOSE_BAY, None, S.KN2, 88.0), ("Main", MAIN_BAY, None, S.KN1, 92.0)):
            m = _shell(MUST[f"door_{tag}_{side}"], 0.020, "Mat_Gear_Grey")
            pa, pb = body_pt(bay[0], j_hinge, sx), body_pt(bay[1], j_hinge, sx)
            h = mk.vsub(pb, pa)
            t = (-sx if tag == "Nose" else sx, 0.0, 0.0)  # towards the free edge
            if mk.vcross(h, t)[2] > 0:  # + opens downwards
                h = mk.vmul(h, -1.0)
            ribs = []
            for s in stations(bay[0] + 0.2, bay[1] - 0.2, 0.42):
                cols = range(S.KN2, S.KB + 1) if tag == "Nose" else range(S.KE2, S.KN1 + 1)
                line = [body_pt(s, j, sx) for j in cols]
                ribs.append(mk.polytube([(p[0], p[1], p[2] + 0.026) for p in line], 0.011, 6, "Mat_Gear_Grey"))
            mm = skin(m, "plan")
            mm.add(merge(ribs))
            name = f"Gear_Door_{tag}_{side}"
            pivot(name, "Exterior", pa, mm, hinge_axes=hinge_frame(h, t), extras=_door_extras(deg))
            DOORS.append((name, deg))


def build_wheel_doors():
    """Part of the nacelle's outer wall that folds down about its lower edge and carries the landing
    light at its front [photo pl4103_nacelle_left.jpg]."""
    v, f = [], []
    for q in MUST["wheel_door"]:
        f.append(tuple(range(len(v), len(v) + len(q))))
        v += q
    sk = from_faces(v, f)
    sk = mk.weld(sk)
    s0, s1 = WHEEL_DOOR_S
    pa, pb = ((x, -s, z) for s in (s0, s1) for x, z in [_outline(s)[WHEEL_DOOR_J]])
    m = _shell(sk, 0.022, "Mat_Gear_Grey")
    pts = [_outline(s0 + 0.16)[j] for j in (1, 3, 5)]
    for s in (s0 + 0.35, s0 + 0.80, s1 - 0.12):
        line = [_outline(s)[j] for j in range(0, WHEEL_DOOR_J + 1)]
        m.add(mk.polytube([(x - 0.030, -s, z) for x, z in line], 0.012, 6, "Mat_Gear_Grey"))
    c = (pts[0][0] - 0.10, -s0 - 0.20, pts[0][1] - 0.02)  # lamp: looks ahead once the door hangs down
    m.add(mk.tube(mk.vadd(c, (0, -0.07, 0)), c, 0.080, 20, "Mat_Gear_Grey"))
    m.add(mk.disc(mk.vadd(c, (0, 0.002, 0)), (0, 1, 0), 0.072, 20, "Mat_Lamp_White"))
    MUST["lamp"] = c
    h0, t = mk.vsub(pb, pa), (0.0, 0.0, 1.0)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        h = (sx * h0[0], h0[1], h0[2])
        if mk.vcross(h, t)[0] * sx < 0:  # + swings the upper edge outwards
            h = mk.vmul(h, -1.0)
        mm = skin(m.copy() if sx > 0 else m.mirrored_x())
        pivot(f"Gear_Door_Wheel_{side}", "Exterior", (sx * pa[0], pa[1], pa[2]), mm, hinge_axes=hinge_frame(h, t), extras=_door_extras(150.0))
        DOORS.append((f"Gear_Door_Wheel_{side}", 150.0))


def _well(rows, mat="Mat_Gear_Grey"):
    """Bay seen from below: loft of open sections (points from one lower edge over the roof to the
    other), closed at both ends; faces wound inwards."""
    m = mk.loft(rows, mat, closed=False)
    n = len(rows[0])
    for r in (0, len(rows) - 1):
        m.face(tuple(r * n + k for k in range(n)))
    cx = [sum(p[a] for r in rows for p in r) / (len(rows) * n) for a in range(3)]
    for i in range(len(m.f)):
        if mk.vdot(face_normal(m, i), mk.vsub(cx, m.v[m.f[i][0]])) < 0:
            m.f[i] = tuple(reversed(m.f[i]))
    m.smooth_angle = 20.0
    return m


def build_wells():
    g = "Mat_Gear_Grey"
    parts = []
    for sx in (1.0, -1.0):
        rows = []
        for s in stations(MAIN_BAY[0] + 0.01, MAIN_BAY[1] - 0.01, 0.25):
            (xi, zi), (xo, zo) = S.half(s)[S.KN1], S.half(s)[S.KE2]
            if WHEEL_DOOR_S[0] < s < WHEEL_DOOR_S[1]:
                xi, zi = _outline(s)[WHEEL_DOOR_J]
            top = min(body_z(s, 0.90), body_z(s, 1.50)) - 0.025
            zr = min(top, 0.36)
            # the wheel lies over the duct: the bay reaches inboard above the nacelle's outer wall
            rows.append([(xi - 0.045, -s, zi), (min(xi - 0.045, 1.17), -s, zi + 0.03), (min(xi - 0.045, 1.165), -s, -0.02), (0.80, -s, 0.03), (0.80, -s, zr), (xo - 0.03, -s, body_z(s, xo - 0.05) - 0.03), (xo - 0.012, -s, zo)])
        w = _well(rows)
        det = [mk.polytube([P(0.88 + 0.06 * k, 8.15, 0.30), P(0.90 + 0.06 * k, 9.2, 0.29), P(0.88 + 0.06 * k, 10.2, 0.27)], 0.012, 6, m_)
               for k, m_ in enumerate((g, "Mat_Steel", "Mat_Steel", "Mat_Black"))]
        det += [mk.box(P(1.30, s, body_z(s, 1.35) - 0.05), (0.62, 0.03, 0.04), g) for s in (8.3, 8.75, 9.2, 9.65, 10.1)]
        det.append(mk.tube(P(1.00, 10.05, MAIN_HINGE[2]), P(1.36, 10.05, MAIN_HINGE[2] + 0.02), 0.055, 18, g))  # trunnion
        m = merge([w] + det)
        parts.append(m if sx > 0 else m.mirrored_x())
    static("Gear_Well_Main_R", "Gear_Wells", parts[0], keep_normals=True)
    static("Gear_Well_Main_L", "Gear_Wells", parts[1], keep_normals=True)
    rows = []
    for s in stations(NOSE_BAY[0] + 0.01, NOSE_BAY[1] - 0.01, 0.25):
        x, z = S.half(s)[S.KN2]
        rows.append([(x - 0.004, -s, z), (x - 0.004, -s, 0.40), (-x + 0.004, -s, 0.40), (-x + 0.004, -s, z)])
    n = merge([_well(rows)] + [mk.box(P(0.0, s, 0.385), (0.56, 0.025, 0.03), g) for s in (6.0, 6.35, 6.7, 7.05, 7.35)]
              + [mk.polytube([P(0.22, 5.8, 0.36), P(0.23, 6.6, 0.36), P(0.20, 7.4, 0.36)], 0.011, 6, "Mat_Steel")])
    static("Gear_Well_Nose", "Gear_Wells", n, keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Small exterior parts
# ----------------------------------------------------------------------------------------------
def build_details():
    # infrared search and track head ahead of the windscreen, offset to starboard [plan, photo]
    z0 = body_z(2.70, 0.20)
    static("IRST", "Exterior", merge([
        mk.sphere((0.20, -2.70, z0 + 0.055), 0.088, 24, 16, "Mat_Irst_Glass"),
        mk.lathe([(0.100, -0.08), (0.100, 0.020), (0.090, 0.040)], (0.20, -2.70, z0), (0, 0, 1), 24, "Mat_Steel_Dark", hint=(1, 0, 0)),
        mk.sphere((0.20, -2.82, z0 + 0.015), 0.10, 18, 10, "Mat_Black", scale=(0.95, 2.0, 0.85))]))
    # whip aerial on the spine [side view: foot s 5.98, tip 6.32 at z 1.52], blades below
    zt = pchip(6.02, S.ZT)
    static("Aerial_Upper", "Exterior", _blade(5.97, 6.06, zt - 0.02, 6.28, 6.315, 1.52, 0.022).set_mat("Mat_White"))
    low = []
    for s0, s1, h in ((2.55, 2.68, 0.085), (2.80, 2.95, 0.10)):
        z = body_z(s0, 0.0, False)
        low.append(_blade(s0, s1, z + 0.01, s0 + 0.05, s1 - 0.01, z - h, 0.016))
    static("Aerials_Lower", "Exterior", merge(low).set_mat("Mat_Paint_Dark"))
    # odd-rods type interrogator aerials ahead of the windscreen are on the nose sides: angle-of-attack
    # vanes, temperature probe and the emergency pitot tube [photo pl4103_nose.jpg]
    pr = []
    for sx in (-1, 1):
        s, z = 2.42, 0.02
        x = body_x(s, z)
        pr.append(mk.tube((sx * (x - 0.01), -s, z), (sx * (x + 0.035), -s, z), 0.016, 10, "Mat_Steel"))
        pr.append(mk.plate([(0.02, 0.0), (-0.11, 0.0), (-0.09, 0.034), (0.0, 0.034)], 0.005, "Mat_Steel", (sx * (x + 0.030), -s, z - 0.017), (0, 1, 0), (0, 0, 1)))
    s, z = 2.62, 0.50
    x = body_x(s, z)
    pr.append(mk.tube((x - 0.02, -s, z), (x + 0.085, -s + 0.05, z), 0.012, 10, "Mat_Steel"))
    pr.append(mk.tube((x + 0.085, -s - 0.02, z), (x + 0.085, -s + 0.36, z), 0.011, 12, "Mat_Steel"))
    static("Air_Data_Probes", "Exterior", merge(pr))
    # GSh-301 30 mm gun in the port root extension [plan: muzzle s 3.45 to 3.90, x -0.58]
    gz = 0.105
    gx = -(body_x(3.68, gz) - 0.005)
    static("Gun_GSh301", "Exterior", merge([
        mk.sphere((gx, -3.70, gz), 0.10, 20, 12, "Mat_Black", scale=(0.42, 2.6, 0.55)),
        mk.tube((gx - 0.005, -3.62, gz), (gx + 0.02, -4.05, gz), 0.030, 14, "Mat_Steel_Dark"),
        mk.sphere((gx + 0.004, -3.93, gz), 0.10, 18, 10, "Mat_Steel", scale=(0.45, 1.7, 0.72))]))
    MUST["gun"] = (gx - 0.005, -3.60, gz)
    # formation of small intakes on the spine and nacelles [plan]: cooling scoops
    sc = []
    for sx in (-1, 1):
        for s, x, h in ((10.15, 0.60, 0.055),):
            z = body_z(s, x)
            sc.append(_blade(s, s + 0.42, z - 0.01, s + 0.12, s + 0.36, z + h, 0.07, sx * x))
    static("Scoops", "Exterior", merge(sc).set_mat("Mat_Paint_Light"))
    lamps = [mk.sphere((0.0, -7.9, pchip(7.9, S.ZT) + 0.006), 0.045, 14, 8, "Mat_Lamp_Red", scale=(1.0, 1.6, 0.9))]
    static("Beacon", "Exterior", merge(lamps))


def build_points():
    point("Pt_Eye", EYE)
    point("Pt_Head_Pivot", (EYE[0], EYE[1] - 0.09, EYE[2] - 0.10))
    for i, sx in ((1, -1.0), (2, 1.0)):
        point(f"Pt_Thrust_{i}", (sx * ENG_X, -NOZ_S[2], ENG_Z))
        point(f"Pt_Exhaust_{i}", (sx * ENG_X, -NOZ_S[2] - 0.02, ENG_Z))
    point("Pt_Chute", (0.0, -14.05, 0.0))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Gun", MUST["gun"])
    point("Pt_Landing_Light", (1.60, -8.30, -0.70))
    point("Pt_Cam_Chase", (0.0, -31.0, 5.0))
    point("Pt_Cam_Tail", (0.0, -15.2, 3.9))
    point("Pt_Cam_Wing_R", (6.9, -4.6, 1.4))
    point("Pt_Cam_Wing_L", (-6.9, -4.6, 1.4))


def build(with_cockpit=True):
    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay", "Gear_Wells"):
        node(g, "Aircraft")
    build_fuselage()
    build_nacelles()
    build_nozzles()
    build_beam()
    build_wing()
    build_tail()
    build_canopy()
    build_gear()
    build_details()
    build_points()
    if with_cockpit:
        import cockpit

        cockpit.build_cockpit()
    mass_and_colliders()
    return NODES


def mass_and_colliders():
    """Totals, fuel and the centre of mass (27.5 % MAC) are printed; the split is ASSUMED (README
    "Mass budget"). The equipment's station closes the balance: build.py checks the result."""
    B = MASS_BUDGET
    B.append(dict(part="powerplant_rd33_left", kg=1240.0, cg=(-0.84, -11.75, -0.27), size=(0.9, 4.2, 1.0)))
    B.append(dict(part="powerplant_rd33_right", kg=1240.0, cg=(0.84, -11.75, -0.27), size=(0.9, 4.2, 1.0)))
    B.append(dict(part="wing_with_flaps", kg=1180.0, nodes=["Wing_L", "Wing_R", "Flap_L_Mesh", "Flap_R_Mesh", "Aileron_L_Mesh", "Aileron_R_Mesh",
                                                          "LEF_Inner_L_Mesh", "LEF_Inner_R_Mesh", "LEF_Outer_L_Mesh", "LEF_Outer_R_Mesh"]))
    B.append(dict(part="fuselage_structure", kg=3050.0, cg=(0.0, -8.90, 0.05), size=(2.6, 11.0, 1.1)))
    B.append(dict(part="tailplane", kg=330.0, nodes=["Stab_H_L_Mesh", "Stab_H_R_Mesh"]))
    B.append(dict(part="fin_and_rudder_left", kg=190.0, nodes=["Stab_V_L", "Rudder_L_Mesh"]))
    B.append(dict(part="fin_and_rudder_right", kg=190.0, nodes=["Stab_V_R", "Rudder_R_Mesh"]))
    B.append(dict(part="main_gear", kg=620.0, nodes=["Gear_Main_L_Mesh", "Gear_Main_R_Mesh", "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    B.append(dict(part="nose_gear", kg=190.0, nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"]))
    B.append(dict(part="canopy_seat_cockpit", kg=480.0, cg=(0.0, -4.45, 0.50), size=(0.8, 2.4, 1.2)))
    B.append(dict(part="radar_sight_nose", kg=640.0, cg=(0.0, -1.95, 0.10), size=(0.7, 2.0, 0.7)))
    B.append(dict(part="gun_and_150_rounds", kg=230.0, cg=(0.0, -4.90, 0.15), size=(0.35, 2.0, 0.35)))
    B.append(dict(part="systems_hydraulic_electric_fuel_air", kg=EMPTY_KG - 9580.0, cg=(0.0, -EQUIPMENT_S, 0.15), size=(1.6, 6.5, 0.8)))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="pilot_equipped", kg=100.0, cg=(0.0, -4.55, 0.60), size=(0.5, 0.8, 1.0)))
    B.append(dict(part="oil_oxygen_residual_fuel_other", kg=75.0, cg=(0.0, -8.6, 0.0), size=(1.2, 4.0, 0.6)))
    B.append(dict(part="fuel_internal_4300_l", kg=FUEL_KG, cg=(0.0, -8.75, 0.20), size=(2.2, 4.6, 0.6)))

    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_box", shape="box", nodes=["Fuselage", "Nacelle_L", "Nacelle_R"]))
    for s in ("R", "L"):
        C.append(dict(name=f"COL_Wing_{s}_box", shape="box", nodes=[f"Wing_{s}", f"Flap_{s}_Mesh", f"Aileron_{s}_Mesh", f"LEF_Inner_{s}_Mesh", f"LEF_Outer_{s}_Mesh"]))
        C.append(dict(name=f"COL_StabH_{s}_box", shape="box", nodes=[f"Stab_H_{s}_Mesh"]))
        C.append(dict(name=f"COL_StabV_{s}_box", shape="box", nodes=[f"Stab_V_{s}", f"Rudder_{s}_Mesh"]))
        C.append(dict(name=f"COL_Gear_{s}_box", shape="box", nodes=[f"Gear_Main_{s}_Mesh", f"Wheel_Main_{s}_Mesh"]))
    C.append(dict(name="COL_Gear_Nose_box", shape="box", nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"]))


EQUIPMENT_S = 9.166
