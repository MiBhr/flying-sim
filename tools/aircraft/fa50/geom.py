"""KAI FA-50GF, Polish Air Force 5001: geometry of the aircraft.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the radome, Z = 0 on the engine axis (which is also the wing plane),
    X = 0 on the centreline. A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): side view of the Hobby 2000 sheet 48050, 194.5 px/m over
the published 13.14 m; top and bottom views of the same sheet, 90.7 px/m along and 90.2 px/m across
(published span 9.45 m over the wingtip launchers). Cross-check: the wing drawn there has 23.8 m2,
the published area is 23.69 m2. Sections come from the front photograph (README "Sections").
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, lerp, merge

AIRCRAFT_ID = "fa50"
AIRCRAFT_NAME = "KAI FA-50GF, Polish Air Force 5001"
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
AFT = (0.0, -1.0, 0.0)

# --- published [web] -------------------------------------------------------------------------
LENGTH = 13.14
SPAN = 9.45
HEIGHT = 4.82
WING_AREA_REF = 23.69
EMPTY_KG = 6470.0
MAX_TAKEOFF_KG = 12215.0
FUEL_KG = 2191.0

# --- wing [plan] -----------------------------------------------------------------------------
WING_LE0, WING_LE_SLOPE = 5.388, 0.699  # leading edge s = LE0 + slope * |x| (35 deg)
WING_TE = 9.592  # unswept trailing edge
WING_X0, WING_X1 = 0.80, 4.557  # inside the fuselage side .. inner face of the launcher
TC_ROOT, TC_TIP = 0.057, 0.045  # root [plan: the section drawn in the side view], tip ASSUMED
AF_WARP = math.log(0.30) / math.log(0.40)  # maximum thickness near 40 % chord (6-series like)
AF_CAMBER = 0.008  # [side view: the section's nose sits 5 cm below its middle]
LEF_X = (1.33, 4.50)
LEF_H = ((1.27, 6.91), (4.53, 8.98))  # hinge line (x, s)
FLAP_X = (0.945, 3.53)
FLAP_H = ((0.925, 8.82), (3.53, 9.25))
GAP = 0.008
RAIL_X = (4.560, 4.725)
RAIL_S = (7.20, 9.87)

# --- tail [plan] -----------------------------------------------------------------------------
STAB_X = (0.950, 2.615)
STAB_LE = (10.87, 12.51)
STAB_TE = (13.10, 12.96)
STAB_PIVOT_S = 11.90  # [side view: the round pivot fairing]
STAB_ANHEDRAL = 10.0  # deg [photographs: 9..12 deg]
STAB_TC = (0.050, 0.035)
FIN_Z = (0.42, 2.930, 3.124)  # root (inside the body), rudder top, tip cap top
FIN_LE = (10.105, 0.970, 0.963)  # station at height 0.970, metres aft per metre up (43.9 deg)
FIN_TE = (12.750, 0.980, 0.149)
RUD_H = ((11.950, 0.990), (12.724, 2.920))  # hinge (s, z)
RUD_Z = (0.990, 2.920)
FIN_TC = (0.045, 0.040)

# --- engine [web: GE data sheet; plan] --------------------------------------------------------
NOZ_S = (12.22, 12.44, 13.05)
NOZ_R = (0.470, 0.430, 0.250)
NOZ_OPEN_DEG = 10.5
N_PETALS = 12
FAN_R = 0.355  # inlet diameter 28 in
FAN_S = 8.75

# --- undercarriage [photo c03: 25.5x8.0-14 and 18x5.7-8 tyres, wheelbase 5.27 m; c18: track] ----
MAIN_R, MAIN_W = 0.324, 0.203
NOSE_R, NOSE_W = 0.229, 0.145
TRACK = 2.54
MAIN_S, NOSE_S = 8.43, 3.16
CONTACT_Z_MAIN, CONTACT_Z_NOSE = -1.81, -1.965
MAIN_TRAVEL, NOSE_TRAVEL = 0.28, 0.25
NOSE_STEER_DEG = 32.0  # ASSUMED
MAIN_HINGE = (0.62, 8.22, -0.58)  # x, s, z
MAIN_STOWED = (0.60, 7.18, -0.46)
NOSE_HINGE = (0.0, 3.27, -0.62)
NOSE_STOWED = (0.0, 2.02, -0.66)
NOSE_BAY = (1.72, 3.40)
MAIN_BAY = (6.80, 8.76)

# --- crew [side view: head boxes end at 0.51 and 0.79 m; top of the head-up display 0.44 m] -----
EYE_FRONT = (0.0, -3.66, 0.435)  # as far below the head box as the rear one, level with the display's top
EYE_REAR = (0.0, -5.28, 0.720)
HEADBOX_TOP = (0.51, 0.79)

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
MAP_S = (-0.05, 13.25)  # station range of all three maps
MAP_X = (-4.99, 4.99)  # top and bottom maps
MAP_Z = (-1.17, 3.265)  # side map: the left side fills the lower half, the right side the upper


def uv_top(p):
    return ((-p[1] - MAP_S[0]) / (MAP_S[1] - MAP_S[0]), (p[0] - MAP_X[0]) / (MAP_X[1] - MAP_X[0]))


def uv_side(p, right):
    v = (p[2] - MAP_Z[0]) / (MAP_Z[1] - MAP_Z[0])
    return ((-p[1] - MAP_S[0]) / (MAP_S[1] - MAP_S[0]), 0.5 * v + (0.5 if right else 0.0))


def skin(m, flat=None):
    """Assigns the paint maps by face normal (mesh wound outwards). flat = 'side' forces the side
    map (fin). Faces that already carry a material keep it."""
    for i in range(len(m.f)):
        if m.fm[i]:
            continue
        n = face_normal(m, i)
        pts = [m.v[k] for k in m.f[i]]
        if flat == "side" or (flat is None and abs(n[2]) < 0.55):
            right = n[0] > 0
            m.fm[i] = "Mat_Paint_Side"
            m.fuv[i] = tuple(uv_side(p, right) for p in pts)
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


# ----------------------------------------------------------------------------------------------
# Interpolation
# ----------------------------------------------------------------------------------------------
def pchip(x, table):
    """Monotone cubic through [(x, y), ...]; clamps at the ends."""
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    n = len(table)
    i = 0
    while table[i + 1][0] < x:
        i += 1

    def slope(k):
        return (table[k + 1][1] - table[k][1]) / (table[k + 1][0] - table[k][0])

    def tangent(k):
        if k == 0:
            return slope(0)
        if k == n - 1:
            return slope(n - 2)
        a, b = slope(k - 1), slope(k)
        if a * b <= 0:
            return 0.0
        h0, h1 = table[k][0] - table[k - 1][0], table[k + 1][0] - table[k][0]
        w1, w2 = 2 * h1 + h0, h1 + 2 * h0
        return (w1 + w2) / (w1 / a + w2 / b)

    (x0, y0), (x1, y1) = table[i], table[i + 1]
    h = x1 - x0
    t = (x - x0) / h
    m0, m1 = tangent(i) * h, tangent(i + 1) * h
    return ((2 * t ** 3 - 3 * t * t + 1) * y0 + (t ** 3 - 2 * t * t + t) * m0
            + (-2 * t ** 3 + 3 * t * t) * y1 + (t ** 3 - t * t) * m1)


# ----------------------------------------------------------------------------------------------
# Fuselage. Half section, keel to top:  A keel -> C widest point of the lower body -> D root of
# the strake / wing / shelf underside -> E its lower edge -> E2 its upper edge -> F canopy sill or
# spine base -> G top. A..C is a superellipse, E2..F and F..G are Hermite curves.
# ----------------------------------------------------------------------------------------------
JOIN_S = 5.93  # rear canopy arch: the forward body ends here, the aft body (full width) begins
BODY_END = 12.22

# keel, traced [side view]
ZB = [(0.0, -0.660), (0.041, -0.689), (0.103, -0.710), (0.165, -0.730), (0.288, -0.766),
      (0.411, -0.787), (0.535, -0.807), (0.658, -0.823), (0.843, -0.838), (1.09, -0.853),
      (1.34, -0.869), (1.80, -0.895), (2.13, -0.905), (2.46, -0.915), (2.95, -0.920),
      (3.45, -0.920), (3.94, -0.915), (4.60, -0.895), (5.08, -0.870), (5.42, -0.859),
      (6.08, -0.838), (6.90, -0.828), (7.40, -0.823), (9.20, -0.823), (9.80, -0.820),
      (10.19, -0.810), (10.36, -0.797), (10.68, -0.771), (11.01, -0.730), (11.34, -0.675),
      (11.67, -0.625), (12.00, -0.555), (12.22, -0.492)]
# top of the forward body: the nose, then the deck under the canopy (sill height)
ZT_F = [(0.0, -0.660), (0.041, -0.627), (0.103, -0.586), (0.165, -0.555), (0.226, -0.524),
        (0.288, -0.499), (0.411, -0.447), (0.535, -0.401), (0.658, -0.360), (0.781, -0.324),
        (0.905, -0.288), (1.09, -0.237), (1.275, -0.185), (1.50, -0.122), (1.80, -0.040),
        (2.00, 0.012), (2.20, 0.058), (2.60, 0.085), (2.95, 0.092), (3.37, 0.105), (4.19, 0.235),
        (4.79, 0.355), (5.93, 0.535)]
ZT_A = [(5.93, 0.938), (6.10, 0.930), (6.41, 0.900), (6.90, 0.843), (7.23, 0.802), (7.56, 0.761),
        (7.89, 0.725), (8.38, 0.699), (9.00, 0.680), (10.0, 0.645), (11.0, 0.590),
        (11.7, 0.535), (12.22, 0.480)]
# half width of the forward body [top view] and the height of its widest point
W_F = [(0.0, 0.0), (0.03, 0.045), (0.08, 0.075), (0.154, 0.112), (0.287, 0.180), (0.42, 0.225),
       (0.55, 0.268), (0.684, 0.305), (0.816, 0.338), (0.948, 0.362), (1.08, 0.388),
       (1.345, 0.424), (1.61, 0.454), (1.874, 0.482), (2.14, 0.500), (2.40, 0.514),
       (2.67, 0.526), (2.93, 0.538), (3.33, 0.545), (4.2, 0.545), (5.93, 0.540)]
ZS_F = [(0.0, -0.660), (0.42, -0.610), (0.948, -0.520), (1.345, -0.450), (1.90, -0.350),
        (2.40, -0.265), (2.93, -0.215), (3.36, -0.235), (3.80, -0.300), (4.50, -0.340),
        (5.93, -0.360)]
N1_F = [(0.0, 2.0), (1.0, 2.0), (2.5, 2.2), (3.4, 2.4), (5.93, 2.5)]
# strake edge [top view] and height [side view]
XE_F = [(3.36, 0.549), (3.60, 0.575), (3.92, 0.620), (4.25, 0.715), (4.52, 0.805), (4.80, 0.915),
        (5.05, 1.030), (5.29, 1.120), (5.60, 1.210), (5.93, 1.272)]
ZE_F = [(3.36, -0.180), (4.00, -0.160), (4.90, -0.122), (5.93, -0.092)]
# canopy sill half width [top view]
SILL_X = [(2.20, 0.0), (2.24, 0.085), (2.32, 0.150), (2.50, 0.235), (2.80, 0.335), (3.14, 0.415),
          (3.60, 0.455), (4.20, 0.466), (5.00, 0.442), (5.93, 0.372)]

# aft body keys: s, W=xs, zs, n1, D(x, z), E(x, z1, z2), F(x, z), angle at E2, angle at F
AFT_KEYS = [
    (5.93, 0.985, -0.46, 5.6, 0.975, -0.170, 1.272, -0.107, -0.077, 0.372, 0.535, 172, 112),
    (6.20, 0.982, -0.46, 5.6, 0.970, -0.150, 1.310, -0.090, -0.056, 0.352, 0.545, 172, 120),
    (6.36, 0.980, -0.46, 5.6, 0.968, -0.140, 1.320, -0.075, -0.045, 0.340, 0.548, 171, 126),
    (6.75, 0.972, -0.46, 5.4, 0.962, -0.110, 1.180, -0.060, -0.020, 0.315, 0.552, 165, 140),
    (7.20, 0.962, -0.46, 5.2, 0.955, -0.100, 1.000, -0.060, 0.020, 0.270, 0.556, 145, 155),
    (7.70, 0.953, -0.46, 5.0, 0.948, -0.110, 0.952, -0.090, 0.040, 0.220, 0.560, 125, 165),
    (8.60, 0.935, -0.44, 4.4, 0.930, -0.240, 0.935, -0.220, 0.060, 0.140, 0.560, 112, 172),
    (9.40, 0.870, -0.38, 3.5, 0.866, -0.250, 0.932, -0.225, 0.090, 0.135, 0.556, 125, 174),
    (9.80, 0.815, -0.33, 3.0, 0.812, -0.245, 0.932, -0.215, 0.115, 0.135, 0.553, 150, 174),
    (10.4, 0.730, -0.26, 2.5, 0.727, -0.225, 0.938, -0.200, 0.120, 0.135, 0.545, 172, 172),
    (11.0, 0.655, -0.20, 2.2, 0.653, -0.190, 0.945, -0.175, 0.118, 0.140, 0.530, 176, 170),
    (11.7, 0.555, -0.14, 2.05, 0.554, -0.135, 0.942, -0.130, 0.105, 0.150, 0.500, 178, 166),
    (12.22, 0.488, -0.10, 2.0, 0.490, -0.095, 0.936, -0.092, 0.092, 0.160, 0.452, 180, 161),
]
NA, NC, ND, NE, NF, NG = 22, 4, 7, 2, 14, 12  # points per curve


def aft_key(s, k):
    return pchip(s, [(r[0], r[k]) for r in AFT_KEYS])


def _super(xs, zs, zb, n, count):
    """Quarter superellipse from the keel (0, zb) to (xs, zs); points evenly spread in angle."""
    out = []
    for i in range(count + 1):
        a = math.pi / 2 * i / count
        out.append((xs * math.sin(a) ** (2.0 / n), zs - (zs - zb) * math.cos(a) ** (2.0 / n)))
    return out


def _hermite(p0, a0, p1, a1, count, k=1.0):
    d = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * k
    t0 = (d * math.cos(math.radians(a0)), d * math.sin(math.radians(a0)))
    t1 = (d * math.cos(math.radians(a1)), d * math.sin(math.radians(a1)))
    out = []
    for i in range(1, count + 1):
        t = i / count
        h00, h10 = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t
        h01, h11 = -2 * t ** 3 + 3 * t * t, t ** 3 - t * t
        out.append(tuple(h00 * p0[c] + h10 * t0[c] + h01 * p1[c] + h11 * t1[c] for c in (0, 1)))
    return out


def _line(p0, p1, count):
    return [(lerp(p0[0], p1[0], i / count), lerp(p0[1], p1[1], i / count))
            for i in range(1, count + 1)]


def blend(s, a, b):
    t = min(max((s - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def half_section_fwd(s):
    w, zb, zt, zs = pchip(s, W_F), pchip(s, ZB), pchip(s, ZT_F), pchip(s, ZS_F)
    c = (w, zs)
    k = blend(s, 3.30, 3.75)  # 0: plain oval nose, 1: strake on the side
    xe, ze = pchip(s, XE_F), pchip(s, ZE_F)
    if s < 3.36:
        xe, ze = w, zs
    d = (w + 0.001 * k, lerp(zs, ze - 0.055, k))
    e = (max(xe, w), lerp(zs, ze - 0.014, k))
    e2 = (max(xe, w), lerp(zs, ze + 0.014, k))
    # F: on the oval in the nose, at the canopy sill in the cockpit
    a = math.radians(52)
    fo = (w * math.cos(a), zs + (zt - zs) * math.sin(a))
    ao = math.degrees(math.atan2((zt - zs) * math.cos(a), -w * math.sin(a)))
    q = blend(s, 2.15, 2.95)
    f = (lerp(fo[0], pchip(s, SILL_X), q) if s > 2.2 else fo[0], lerp(fo[1], zt, q))
    af = lerp(ao, 112.0, q)
    ae = lerp(90.0, 158.0, k)
    ae = lerp(ae, 172.0, blend(s, 4.4, 5.9))
    pts = _super(w, zs, zb, pchip(s, N1_F), NA)
    pts += _line(c, d, NC) + _line(d, e, ND) + _line(e, e2, NE)
    pts += _hermite(e2, ae, f, af, NF)
    pts += _hermite(f, lerp(ao, 168.0, q), (0.0, zt + 0.012 * q), 180.0, NG)
    return pts


def half_section_aft(s):
    v = [aft_key(s, k) for k in range(1, 13)]
    w, zs, n1, dx, dz, ex, z1, z2, fx, fz, ae, af = v
    zb, zt = pchip(s, ZB), pchip(s, ZT_A)
    pts = _super(w, zs, zb, n1, NA)
    pts += _line((w, zs), (dx, dz), NC) + _line((dx, dz), (ex, z1), ND)
    pts += _line((ex, z1), (ex, z2), NE)
    pts += _hermite((ex, z2), ae, (fx, fz), af, NF)
    # spine: round behind the canopy, a low ridge further aft
    pts += _hermite((fx, fz), lerp(98.0, 135.0, blend(s, 5.93, 8.4)), (0.0, zt), 180.0, NG, 1.1)
    return pts


def half_section(s):
    return half_section_fwd(s) if s < JOIN_S else half_section_aft(s)


def ring(half, s):
    right = [(x, -s, z) for x, z in half]
    return right + [(-x, y, z) for x, y, z in reversed(right[1:-1])]


def body_z(s, x, top=True):
    """Height of the skin at station s and offset |x| (highest or lowest crossing)."""
    h = half_section(s)
    x = abs(x)
    best = None
    for (x0, z0), (x1, z1) in zip(h, h[1:]):
        if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9:
            z = lerp(z0, z1, (x - x0) / (x1 - x0))
            if best is None or (z > best if top else z < best):
                best = z
    return pchip(s, ZB) if best is None else best


def body_x(s, z):
    """Largest half width of the skin at station s and height z."""
    h = half_section(s)
    best = 0.0
    for (x0, z0), (x1, z1) in zip(h, h[1:]):
        if min(z0, z1) <= z <= max(z0, z1) and abs(z1 - z0) > 1e-9:
            best = max(best, lerp(x0, x1, (z - z0) / (z1 - z0)))
    return best


# ring-index ranges (right half) of the doors, as fractions of the A..C curve
J_NOSE = 5  # nose door: keel .. index 5 each side
J_MAIN = (4, 18)  # main door: index 4 (inboard, bottom) .. 18 (outboard, side)
COCKPIT = (2.95, 5.86)
IDX_F = NA + NC + ND + NE + NF  # index of F in the half section


def with_fixed(fixed, grid):
    """Stations of the grid that keep 2 cm clear of the fixed ones, plus the fixed ones."""
    return sorted(fixed + [round(g, 4) for g in grid if all(abs(g - f) > 0.02 for f in fixed)])


def build_fuselage():
    sts = with_fixed([0.0, 0.012, 0.03, 0.06, 0.10, 0.154, 0.22, 5.93, NOSE_BAY[0], 2.98, NOSE_BAY[1], *COCKPIT],
                     stations(0.30, 5.93, 0.075))
    n = 2 * IDX_F + 2 * NG
    m = mk.loft([ring(half_section_fwd(s), s) for s in sts], None)
    doors = {"Nose_Fwd": [], "Nose_Aft": [], "Main": []}
    keep = Mesh()
    keep.v = m.v

    def side_index(j):
        return j if j < n // 2 else n - 1 - j  # segment index counted from the keel on its side

    def take(target, src, i):
        target.append(src.f[i])

    for i, f in enumerate(m.f):
        r, j = divmod(i, n)
        s = (sts[r] + sts[r + 1]) / 2
        k = side_index(j)
        if COCKPIT[0] < s < COCKPIT[1] and k >= IDX_F:
            continue  # cockpit opening
        if NOSE_BAY[0] < s < NOSE_BAY[1] and k < J_NOSE:
            take(doors["Nose_Fwd" if s < 2.98 else "Nose_Aft"], m, i)
            continue
        keep.face(f)
    nose = compact(keep)
    fuse = mk.weld(nose)
    shells = {k: from_faces(m.v, v) for k, v in doors.items() if k != "Main"}

    sta = with_fixed([JOIN_S, BODY_END, *MAIN_BAY], stations(JOIN_S, BODY_END, 0.09))
    m = mk.loft([ring(half_section_aft(s), s) for s in sta], None)
    keep = Mesh()
    keep.v = m.v
    md = {"R": [], "L": []}
    for i, f in enumerate(m.f):
        r, j = divmod(i, n)
        s = (sta[r] + sta[r + 1]) / 2
        k = side_index(j)
        if MAIN_BAY[0] < s < MAIN_BAY[1] and J_MAIN[0] <= k < J_MAIN[1]:
            md["R" if j < n // 2 else "L"].append(f)
            continue
        keep.face(f)
    aft = mk.weld(compact(keep))
    # rear bulkhead round the nozzle
    end = ring(half_section_aft(BODY_END), BODY_END)
    cap = Mesh("Mat_Black")
    cap.v = list(end)
    cap.face(tuple(range(len(end))))
    for part in (fuse, aft):
        orient_body(part)
    # the wall behind the intakes: plain paint, the side map's lettering there belongs to the intake
    for i, f in enumerate(fuse.f):
        c = [sum(fuse.v[k][a] for k in f) / len(f) for a in range(3)]
        if -c[1] > 4.98 and c[2] < -0.15:
            fuse.fm[i] = "Mat_Paint_Plain"
    body = skin(merge([fuse, aft]))
    body.add(cap)
    body.smooth_angle = 38.0
    static("Fuselage", "Exterior", body)
    for k, sh in shells.items():
        MUST["door_" + k] = orient_body(sh)
    MUST["door_Main_R"] = orient_body(from_faces(m.v, md["R"]))
    MUST["door_Main_L"] = orient_body(from_faces(m.v, md["L"]))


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


def orient_body(m):
    """Winds the faces of an open body shell away from the body's axis."""
    for i in range(len(m.f)):
        n = face_normal(m, i)
        pts = [m.v[k] for k in m.f[i]]
        c = [sum(p[a] for p in pts) / len(pts) for a in range(3)]
        s = -c[1]
        zc = -0.25 if s > 2.6 else (pchip(s, ZB) + pchip(s, ZT_F)) / 2
        d = (c[0], 0.0, c[2] - zc)
        if abs(c[0]) > 0.55 and abs(n[2]) > 0.8:  # flat undersides and tops of strake and shelf
            e = -0.09 if s < 9 else 0.0
            d = (0.0, 0.0, c[2] - e if abs(c[2] - e) > 0.012 else n[2])
        if n[0] * d[0] + n[2] * d[2] < 0:
            m.f[i] = tuple(reversed(m.f[i]))
    return m


# ----------------------------------------------------------------------------------------------
# Intakes: raked D-shaped lips beside the fuselage, ducts to the engine face
# ----------------------------------------------------------------------------------------------
LIP_TOP_S, LIP_BOT_S = 5.03, 5.165  # [side view]
COWL_X = (0.605, 0.990)


def _cowl_ring(s, inset=0.0, shear=True, n=40):
    """Closed section of the intake at a station (right side): rounded box, rounder below."""
    x0, x1 = COWL_X[0] + inset, lerp(COWL_X[1], 0.985, blend(s, 5.1, 5.93)) - inset
    zt = lerp(-0.205, -0.150, blend(s, 5.03, 5.93)) - inset
    zb = pchip(max(s, 5.42), ZB) + inset
    cx, cz = (x0 + x1) / 2, (zt + zb) / 2
    hx, hz = (x1 - x0) / 2, (zt - zb) / 2
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, sn = math.cos(a), math.sin(a)
        e = 2.0 / 4.6 if sn > 0 else 2.0 / 3.4
        x = cx + hx * math.copysign(abs(c) ** e, c)
        z = cz + hz * math.copysign(abs(sn) ** e, sn)
        ds = (LIP_BOT_S - LIP_TOP_S) * (zt - z) / (zt - zb) * (1 - blend(s, 5.03, 5.75))
        out.append((x, -(s + (ds if shear else 0.0)), z))
    return out


def build_intakes():
    def cowl():
        rings = [_cowl_ring(s, i) for s, i in
                 [(5.034, 0.016), (5.030, 0.010), (5.032, 0.004), (5.045, 0.0)]]
        rings += [_cowl_ring(s) for s in stations(5.09, 5.96, 0.08)]
        m = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
        m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]  # the caps only gave the orientation
        m.smooth_angle = 40.0
        return m

    two_sides("Intake", "Exterior", cowl)

    def duct():
        rings = []
        n = 40
        for i, s in enumerate(stations(5.034, FAN_S, 0.12)):
            t = blend(s, 5.2, FAN_S - 0.15)
            base = _cowl_ring(min(s, 5.9), 0.016)
            ring_ = []
            for k in range(n):
                a = 2 * math.pi * k / n
                # both ducts merge into one round face: each fills its half circle at the fan
                ex, ez = FAN_R * math.cos(a), FAN_R * math.sin(a)
                ex = max(ex, 0.0)
                bx, by, bz = base[k]
                yy = by if i == 0 else -(s + (-by - min(s, 5.9)))
                ring_.append((lerp(bx, ex, t), yy, lerp(bz, ez, t)))
            rings.append(ring_)
        m = flip(outward(mk.loft(rings, "Mat_Duct_White", cap_start=True, cap_end=True)))
        m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
        for i, f in enumerate(m.f):  # white paint; the depth of the duct gets little light
            s = -sum(m.v[k][1] for k in f) / len(f)
            if s > 5.75:
                m.fm[i] = "Mat_Duct_Dim" if s < 6.7 else "Mat_Duct_Deep"
        m.smooth_angle = 50.0
        return m

    d = duct()
    static("Intake_Duct_R", "Engine_Bay", d, keep_normals=True)
    static("Intake_Duct_L", "Engine_Bay", d.mirrored_x(), keep_normals=True)
    # the boundary-layer gap between intake and fuselage is closed further aft
    static("Intake_Diverter", "Exterior", merge([
        mk.box((sx * 0.568, -5.44, -0.52), (0.066, 0.30, 0.60), "Mat_Steel_Dark") for sx in (-1, 1)]))
    # fan: hub, blades; it turns with the low-pressure spool
    c = (0.0, -FAN_S - 0.03, 0.0)
    fan = [mk.lathe([(1e-4, 0.20), (0.05, 0.16), (0.09, 0.06), (0.115, 0.0), (0.115, -0.10)], c,
                    (0, 1, 0), 24, "Mat_Steel", hint=(0, 0, 1))]
    for k in range(26):
        a = 2 * math.pi * k / 26
        blade = mk.Mesh("Mat_Steel_Dark")
        for r, tw, ch in ((0.11, 25, 0.055), (0.23, 45, 0.062), (0.345, 60, 0.068)):
            for sg in (-1, 1):
                dx = sg * ch * math.sin(math.radians(tw))
                dy = sg * ch * math.cos(math.radians(tw))
                blade.v.append((r * math.sin(a) + dx * math.cos(a), c[1] - 0.05 + dy,
                                r * math.cos(a) - dx * math.sin(a)))
        blade.face((0, 1, 3, 2))
        blade.face((2, 3, 5, 4))
        fan.append(blade)
    fm = merge(fan)
    pivot("Fan", "Engine_Bay", c, fm, keep_normals=True,
          extras={"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin"}})
    static("Fan_Case", "Engine_Bay", merge([
        mk.disc((0.0, -FAN_S - 0.16, 0.0), (0, 1, 0), FAN_R + 0.02, 40, "Mat_Black")]),
        keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Nozzle and afterburner
# ----------------------------------------------------------------------------------------------
def build_nozzle():
    s0, s1, s2 = NOZ_S
    r0, r1, r2 = NOZ_R
    ringm = mk.lathe([(r0 - 0.02, -s0 + 0.02), (r0, -s0), (lerp(r0, r1, 0.5) + 0.004, -(s0 + s1) / 2),
                      (r1, -s1), (r1 - 0.03, -s1), (r1 - 0.05, -s0 + 0.02)], (0, 0, 0), (0, 1, 0), 72,
                     "Mat_Nozzle", hint=(0, 0, 1))
    grooves = [mk.obox(_polar(r0 + 0.001, s0 + 0.01, a), _polar(r1 + 0.001, s1 - 0.005, a), 0.006,
                       0.004, "Mat_Black", up=_polar(1.0, 0.0, a))
               for a in [360.0 * k / 24 for k in range(24)]]
    static("Nozzle_Ring", "Exterior", merge([ringm] + grooves))
    names = []
    for k in range(N_PETALS):
        a = 360.0 * (k + 0.5) / N_PETALS
        lift = 0.004 if k % 2 else 0.0
        half = 180.0 / N_PETALS
        # wide enough to stay overlapped with the nozzle open
        grow = 1.32
        rows = []
        for i in range(7):
            t = i / 6
            s = lerp(s1 - 0.01, s2, t)
            bow = 0.020 * math.sin(math.pi * t)
            r = lerp(r1, r2, t) + bow + lift
            w = half * lerp(1.06, grow, t)
            rows.append([_polar(r, s, a + w * u) for u in (-1, -0.5, 0, 0.5, 1)])
        outer = [r for r in rows]
        inner = [[_scale_r(p, -0.016) for p in reversed(r)] for r in rows]
        m = outward(mk.loft([o + i for o, i in zip(outer, inner)], "Mat_Nozzle", cap_start=True,
                            cap_end=True))
        rib = mk.obox(_polar(r1 + 0.004 + lift, s1, a), _polar(r2 + 0.006 + lift, s2 - 0.02, a),
                      0.030, 0.008, "Mat_Nozzle_Light", up=_polar(1.0, 0.0, a))
        m.add(rib)
        m.smooth_angle = 30.0
        o = _polar(r1, s1, a)
        rad = _polar(1.0, 0.0, a)
        # + rotation opens the nozzle: the aft end moves outwards
        frame = hinge_frame(mk.vcross(AFT, rad), AFT)
        name = f"Nozzle_Petal_{k + 1:02d}"
        pivot(name, "Exterior", o, m, hinge_axes=frame, extras={"control": {
            "axis": "X", "unit": "deg", "min": 0.0, "max": NOZ_OPEN_DEG, "rest": 0.0,
            "kind": "nozzle", "positive": "open"}})
        names.append(name)
    MUST["petals"] = names
    # afterburner duct with liner corrugations, flame holder and turbine exit
    prof = []
    for i in range(41):
        s = lerp(10.55, s1 - 0.02, i / 40)
        prof.append((0.375 + 0.006 * math.sin(i * math.pi) + (0.004 if i % 2 else 0.0), -s))
    liner = flip(outward(mk.lathe(prof, (0, 0, 0), (0, 1, 0), 48, "Mat_Burnt", hint=(0, 0, 1))))
    liner.f, liner.fm, liner.fuv = liner.f[:-2], liner.fm[:-2], liner.fuv[:-2]
    static("Afterburner_Duct", "Engine_Bay", liner, keep_normals=True)
    fh = [mk.torus((0, -11.0, 0), (0, 1, 0), r, 0.012, 48, 6, "Mat_Burnt") for r in (0.13, 0.22, 0.31)]
    for k in range(12):
        fh.append(mk.tube(_polar(0.10, 11.0, 30 * k), _polar(0.35, 11.0, 30 * k), 0.008, 6,
                          "Mat_Burnt"))
    fh.append(mk.lathe([(1e-4, -11.05), (0.06, -10.95), (0.12, -10.75), (0.15, -10.60)], (0, 0, 0),
                       (0, 1, 0), 24, "Mat_Burnt", hint=(0, 0, 1)))
    fh.append(mk.disc((0, -10.58, 0), (0, -1, 0), 0.376, 40, "Mat_Steel_Dark"))
    static("Flame_Holder", "Engine_Bay", merge(fh))
    # exhaust plume of the afterburner, shown and stretched by the application
    plume = []
    for r0_, r1_, length, mat in ((0.33, 0.05, 3.6, "Mat_Flame_Outer"), (0.22, 0.02, 2.3, "Mat_Flame_Core")):
        pr = []
        for i in range(13):
            t = i / 12
            pr.append((lerp(r0_, r1_, t ** 1.4) * (1 + 0.08 * math.sin(7 * t)), -length * t))
        c = mk.lathe(pr, (0, 0, 0), (0, 1, 0), 28, mat, hint=(0, 0, 1))
        c.f, c.fm, c.fuv = c.f[:-2], c.fm[:-2], c.fuv[:-2]
        plume.append(c)
    fl = merge(plume).translate((0, -12.55, 0))
    node("Afterburner_Flame", "Exterior", origin=(0.0, -12.55, 0.0))
    node("Afterburner_Flame_Mesh", "Afterburner_Flame", "mesh", origin=(0.0, -12.55, 0.0), mesh=fl,
         hidden=True, lod=False, keep_normals=True)


def _polar(r, s, deg):
    a = math.radians(deg)
    return (r * math.sin(a), -s, r * math.cos(a))


def _scale_r(p, d):
    r = math.hypot(p[0], p[2])
    k = (r + d) / r
    return (p[0] * k, p[1], p[2] * k)


# ----------------------------------------------------------------------------------------------
# Wing
# ----------------------------------------------------------------------------------------------
def gross_wing_area():
    """Trapezoid carried through the fuselage to the centreline, tip to tip (the published area's
    definition; the exposed panels are measured from the meshes)."""
    c0 = WING_TE - WING_LE0
    ct = WING_TE - wing_le(WING_X1)
    return WING_X1 * (c0 + ct)


def reference_mac():
    """Mean aerodynamic chord of that trapezoid and the station of its leading edge."""
    c0, ct = WING_TE - WING_LE0, WING_TE - wing_le(WING_X1)
    k = ct / c0
    y = WING_X1 / 3 * (1 + 2 * k) / (1 + k)
    return 2 / 3 * c0 * (1 + k + k * k) / (1 + k), wing_le(y)


def _yt(c):
    c = min(max(c, 0.0), 1.0) ** AF_WARP
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1036 * c ** 4)


def wing_le(x):
    return WING_LE0 + WING_LE_SLOPE * abs(x)


def wing_pt(x, c, upper, dz=0.0):
    le = wing_le(x)
    chord = WING_TE - le
    t = abs(x) / WING_X1
    tc = lerp(TC_ROOT, TC_TIP, t)
    zc = AF_CAMBER * chord * 4 * c * (1 - c)
    # the drawn root section: nose slightly below the wing plane
    zc -= 0.030 * (1 - c) ** 3 * (1 - t)
    zt = tc * _yt(c) * chord + 0.0012
    return (x, -(le + c * chord), zc + (zt if upper else -zt) + dz)


def wing_z(x, s, upper=True, dz=0.0):
    le = wing_le(x)
    return wing_pt(x, min(max((s - le) / (WING_TE - le), 0.0), 1.0), upper, dz)[2]


def _c_line(x, line):
    (xa, sa), (xb, sb) = line
    s = lerp(sa, sb, (abs(x) - xa) / (xb - xa))
    le = wing_le(x)
    return (s - le) / (WING_TE - le)


def _cs(c0, c1, n=17):
    return [c0 + (c1 - c0) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def _wing_ring(x, c0, c1, round_front=False):
    cs = _cs(c0, c1)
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


def _pivot_pair(name, right, hinge, kind, lo, hi, surface, positive, sign_l=1.0, sign_r=1.0,
                fwd=False, kindname=None, flat=None, painted=True):
    """Hinged surface on both sides; + rotation is the same physical sense left and right."""
    a, b = hinge
    t = (0.0, 1.0, 0.0) if fwd else AFT
    for side, sx in (("R", 1.0), ("L", -1.0)):
        pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
        m = right.copy() if sx > 0 else right.mirrored_x()
        if painted:
            skin(m, flat)
        h = mk.vsub(pb, pa)
        if (mk.vcross(h, t)[2] > 0):  # + moves the free edge down
            h = mk.vmul(h, -1.0)
        pivot(f"{name}_{side}", "Exterior", pa, m, hinge_axes=hinge_frame(h, t))
        CONTROLS.append(dict(node=f"{name}_{side}", kind=kind, surface=f"{surface}_{side}",
                             positive=positive, min_deg=lo, max_deg=hi, hinge=(pa, pb),
                             command_sign=sign_r if sx > 0 else sign_l))


def build_wing():
    g = GAP
    lx0, lx1 = LEF_X
    fx0, fx1 = FLAP_X
    cuts = sorted(set([WING_X0, fx0 - g, fx0 + g, lx0 - g, lx0 + g, fx1 - g, fx1 + g, lx1 - g,
                       lx1 + g, WING_X1]
                      + [round(v, 3) for v in stations(1.5, 3.4, 0.24) + stations(3.7, 4.4, 0.24)]))
    rings = []
    for x in cuts:
        c0 = _c_line(x, LEF_H) + g * 0.4 if lx0 < x < lx1 else 0.0
        c1 = _c_line(x, FLAP_H) - g * 0.4 if fx0 < x < fx1 else 1.0
        rings.append(_wing_ring(x, c0, c1))
    w = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
    w.smooth_angle = 28.0
    static("Wing_R", "Exterior", skin(w.copy()))
    static("Wing_L", "Exterior", skin(w.mirrored_x()))

    xs = stations(lx0 + 2 * g, lx1 - 2 * g, 0.24)
    lef = outward(mk.loft([_wing_ring(x, 0.0, _c_line(x, LEF_H) - g * 0.4) for x in xs], None,
                          cap_start=True, cap_end=True))
    lef.smooth_angle = 28.0
    _pivot_pair("LEF", lef, _hinge(LEF_H, xs[0], xs[-1]), "leading_edge_flap", -2.0, 25.0, "Wing",
                "leading_edge_down", fwd=True)
    xs = stations(fx0 + 2 * g, fx1 - 2 * g, 0.24)
    fl = outward(mk.loft([_wing_ring(x, _c_line(x, FLAP_H) + g * 0.4, 1.0, True) for x in xs], None,
                         cap_start=True, cap_end=True))
    fl.smooth_angle = 28.0
    _pivot_pair("Flaperon", fl, _hinge(FLAP_H, xs[0], xs[-1]), "flaperon", -23.0, 20.0, "Wing",
                "trailing_edge_down", sign_l=-1.0, sign_r=1.0)

    # wingtip launchers (AIM-9) [top view outline; side view: level with the wing plane]
    def rail():
        cx = (RAIL_X[0] + RAIL_X[1]) / 2
        out = [mk.lathe([(1e-4, 0.0), (0.030, -0.05), (0.052, -0.30), (0.062, -0.62), (0.062, -0.63)],
                        (cx + 0.020, -RAIL_S[0], 0.0), (0, 1, 0), 14, None, hint=(0, 0, 1))]
        prof = [(-0.082, -0.050), (0.0, -0.066), (0.0825, -0.050), (0.0825, 0.050), (0.0, 0.066),
                (-0.082, 0.050)]
        rr = []
        for s, k in ((7.72, 0.35), (7.80, 0.85), (8.0, 1.0), (9.44, 1.0), (9.62, 0.92), (9.87, 0.55)):
            shift = (1 - k) * 0.02
            rr.append([(cx + shift + x * k if k < 1 else cx + x, -s, z * k) for x, z in prof])
        body = mk.loft(rr, None, cap_start=True, cap_end=True)
        body.smooth_angle = 30.0
        out.append(outward(body))
        out.append(mk.obox((cx + 0.0905 - 0.012, -8.0, 0.0), (cx + 0.0905 - 0.012, -9.5, 0.0), 0.008,
                           0.05, "Mat_Steel_Dark"))
        m = merge(out)
        m.smooth_angle = 30.0
        return m

    two_sides("Tip_Launcher", "Exterior", rail)

    # sensor fairings on the leading edge [top view: 7.36..7.66 m, 2.96 m out; colour C]
    def rwr():
        s0 = 7.355
        x = 2.96
        z = wing_z(x, wing_le(x) + 0.05)
        return mk.lathe([(1e-4, 0.0), (0.030, -0.015), (0.045, -0.06), (0.047, -0.14), (0.035, -0.24),
                         (0.010, -0.34)], (x, -s0, z - 0.01), (0, 1, 0), 16, "Mat_Steel",
                        hint=(0, 0, 1))

    two_sides("Edge_Sensor", "Exterior", rwr)
    for side, sx, mat in (("R", 1.0, "Mat_Lamp_Green"), ("L", -1.0, "Mat_Lamp_Red")):
        static(f"Nav_Light_{side}", "Exterior",
               mk.sphere((sx * 0.985, -5.56, -0.495), 0.055, 12, 8, mat, scale=(0.45, 1.7, 0.6)))
    # static dischargers [top view: three per wing, three per tailplane, fin]
    dis = []
    for x in (3.77, 3.95, 4.28):
        dis.append(mk.tube((x, -WING_TE + 0.01, 0.0), (x, -WING_TE - 0.075, 0.0), 0.004, 5, "Mat_Black"))
    dm = merge(dis)
    static("Static_Dischargers_R", "Exterior", dm)
    static("Static_Dischargers_L", "Exterior", dm.mirrored_x())


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def build_tail():
    x0, x1 = STAB_X
    ca, sa = math.cos(math.radians(STAB_ANHEDRAL)), math.sin(math.radians(STAB_ANHEDRAL))
    pz = 0.0
    rings = []
    for k in range(9):
        t = k / 8
        x = lerp(x0, x1, t)
        le, te = lerp(*STAB_LE, t), lerp(*STAB_TE, t)
        tc = lerp(*STAB_TC, t)
        cs = _cs(0.0, 1.0, 15)
        dx = (x - x0)

        def p(c, sg):
            z = sg * (tc * _yt(c) * (te - le) + 0.001)
            return (x0 + dx + z * sa * 0, -(le + c * (te - le)), pz - dx * sa / ca + z)
        rings.append([p(c, 1) for c in cs] + [p(c, -1) for c in reversed(cs)])
    m = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
    m.smooth_angle = 28.0
    dis = [mk.tube((x, -13.02, -(x - x0) * sa / ca), (x, -13.12, -(x - x0) * sa / ca), 0.004, 5,
                   "Mat_Black") for x in (1.75, 2.1)]
    m.add(merge(dis))
    # all-moving: the pivot runs along the panel through the fairing seen in the side view
    a = (x0, -STAB_PIVOT_S, pz)
    b = (x1 - 0.45, -STAB_PIVOT_S, pz - (x1 - 0.45 - x0) * sa / ca)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
        mm = skin(m.copy() if sx > 0 else m.mirrored_x())
        h = mk.vsub(pb, pa)
        if mk.vcross(h, AFT)[2] > 0:
            h = mk.vmul(h, -1.0)
        pivot(f"Stab_H_{side}", "Exterior", pa, mm, hinge_axes=hinge_frame(h, AFT))
        CONTROLS.append(dict(node=f"Stab_H_{side}", kind="elevator", surface=f"Stab_H_{side}",
                             positive="trailing_edge_down", min_deg=-25.0, max_deg=15.0,
                             hinge=(pa, pb), command_sign=1.0))
        static(f"Stab_Pivot_{side}", "Exterior", mk.tube((sx * 0.90, -STAB_PIVOT_S, 0.0),
                                                       (sx * 0.955, -STAB_PIVOT_S, 0.0), 0.085, 24,
                                                       "Mat_Steel"))

    # fin with fixed tip cap and root fairing
    def fin_le(z):
        return FIN_LE[0] + (z - FIN_LE[1]) * FIN_LE[2]

    def fin_te(z):
        return FIN_TE[0] + (z - FIN_TE[1]) * FIN_TE[2]

    def rud_h(z):
        (s0, z0), (s1, z1) = RUD_H
        return s0 + (s1 - s0) * (z - z0) / (z1 - z0)

    def tc(z):
        return lerp(FIN_TC[0], FIN_TC[1], (z - FIN_Z[0]) / (FIN_Z[2] - FIN_Z[0]))

    def fin_ring(z, c0, c1, te=None):
        le = fin_le(z)
        chord = (fin_te(z) if te is None else te) - le
        cs = _cs((c0 - le) / chord if c0 else 0.0, (c1 - le) / chord if c1 else 1.0, 15)
        t = tc(z)
        rgt = [(t * _yt(c) * chord + 0.001, -(le + c * chord), z) for c in cs]
        return rgt + [(-x, y, zz) for x, y, zz in reversed(rgt)]

    def root_te(z):  # the rounded lower rear corner of the root fairing [side view]
        u = min(max((z - 0.505) / 0.40, 0.0), 1.0)
        return lerp(12.36, 12.735, math.sqrt(1 - (1 - u) ** 2))

    g = 0.004
    r = [fin_ring(z, None, None, root_te(z)) for z in (FIN_Z[0], 0.52, 0.58, 0.68, 0.80, 0.90, 0.98)]
    r += [fin_ring(z, None, rud_h(z) - g) for z in [RUD_Z[0]] + stations(RUD_Z[0] + 0.02, RUD_Z[1], 0.24)]
    r += [fin_ring(z, None, None, te) for z, te in ((FIN_Z[1], 13.145), (3.02, 13.145), (3.10, 13.145))]
    top = fin_ring(FIN_Z[2], None, None, 13.145)
    r.append([(p[0] * 0.35, p[1], p[2]) for p in top])
    fin = skin(outward(mk.loft(r, None, cap_start=True, cap_end=True)), "side")
    fin.smooth_angle = 28.0
    static("Stab_V", "Exterior", fin)
    zs = stations(RUD_Z[0] + g, RUD_Z[1] - g, 0.24)
    rr = [fin_ring(z, rud_h(z) + g, None) for z in zs]
    rud = skin(outward(mk.loft(rr, None, cap_start=True, cap_end=True)), "side")
    rud.smooth_angle = 28.0
    a, b = (0.0, -rud_h(zs[0]), zs[0]), (0.0, -rud_h(zs[-1]), zs[-1])
    h = mk.vsub(b, a)
    # + rotation: trailing edge to the left
    if mk.vcross(h, AFT)[0] > 0:
        h = mk.vmul(h, -1.0)
    pivot("Rudder", "Exterior", a, rud, hinge_axes=hinge_frame(h, AFT))
    CONTROLS.append(dict(node="Rudder", kind="rudder", surface="Stab_V", positive="trailing_edge_left",
                         min_deg=-30.0, max_deg=30.0, hinge=(a, b), command_sign=1.0))

    # dorsal fillet: from the spine up into the fin's leading edge [side view outline]
    prof = [(8.55, 0.700), (8.87, 0.715), (9.20, 0.750), (9.53, 0.807), (9.86, 0.900), (10.11, 0.975),
            (10.45, 1.02), (10.9, 1.05)]
    rf = []
    for s, zt in prof:
        hw = lerp(0.135, 0.075, blend(s, 8.55, 10.6))
        zb = 0.48
        row = []
        for k in range(13):
            a_ = math.pi * k / 12
            row.append((hw * math.cos(a_) * (1 - 0.35 * math.sin(a_)), -s, zb + (zt - zb) * max(math.sin(a_), 0.0) ** 0.8))
        rf.append(row)
    f = outward(mk.loft(rf, None, cap_start=True, cap_end=True))
    f.smooth_angle = 45.0
    static("Dorsal_Fillet", "Exterior", skin(f))
    # fin tip: anti-collision light and the small aerials on the trailing edge
    static("Beacon", "Exterior", mk.lathe([(0.030, 0.0), (0.028, 0.03), (0.018, 0.06), (1e-4, 0.075)],
                                          (0.0, -12.61, 3.118), (0, 0, 1), 14, "Mat_Lamp_Red",
                                          hint=(1, 0, 0)))
    static("Tail_Light", "Exterior", mk.lathe([(0.018, 0.0), (0.020, 0.06), (0.010, 0.10), (1e-4, 0.11)],
                                              (0.0, -12.70, 0.84), (0, -1, 0), 12, "Mat_Lamp_White",
                                              hint=(1, 0, 0)))

    # split airbrakes at the ends of the shelves [top view 12.28..13.07; side view wedge]
    s0, s1 = 12.285, 13.07
    xa, xb = 0.548, 0.932
    for up, tag, sg in ((True, "Upper", 1.0), (False, "Lower", -1.0)):
        def plate_(x):
            return [(x, -s0, sg * 0.003), (x, -s0, sg * 0.088), (x, -lerp(s0, s1, 0.5), sg * 0.062),
                    (x, -s1, sg * 0.030), (x, -s1, sg * 0.003)]
        pm = outward(mk.loft([plate_(x) for x in (xa, lerp(xa, xb, 0.5), xb)], None, cap_start=True,
                             cap_end=True))
        # inner face shows the red-brown primer-white honeycomb: plain white
        for i in range(len(pm.f)):
            n = face_normal(pm, i)
            if n[2] * sg < -0.9:
                pm.fm[i] = "Mat_Gear_White"
        pm.smooth_angle = 20.0
        for side, sx in (("R", 1.0), ("L", -1.0)):
            mm = skin(pm.copy() if sx > 0 else pm.mirrored_x())
            pa, pb = (sx * xa, -s0, sg * 0.080), (sx * xb, -s0, sg * 0.080)
            hd = mk.vsub(pb, pa)
            # + opens: the upper panel's end goes up, the lower one's down
            if mk.vcross(hd, AFT)[2] * sg < 0:
                hd = mk.vmul(hd, -1.0)
            pivot(f"Airbrake_{tag}_{side}", "Exterior", pa, mm, hinge_axes=hinge_frame(hd, AFT))
            CONTROLS.append(dict(node=f"Airbrake_{tag}_{side}", kind="airbrake", surface="Fuselage",
                                 positive="open", min_deg=0.0, max_deg=60.0, hinge=(pa, pb),
                                 command_sign=1.0))


# ----------------------------------------------------------------------------------------------
# Canopy: windscreen, front and rear canopy with slanted arches [side and top view]
# ----------------------------------------------------------------------------------------------
CAN_TOP = [(2.20, 0.066), (2.272, 0.103), (2.396, 0.175), (2.519, 0.242), (2.643, 0.308), (2.766, 0.375),
           (2.889, 0.442), (3.013, 0.509), (3.136, 0.576), (3.26, 0.627), (3.383, 0.674),
           (3.506, 0.706), (3.63, 0.740), (3.753, 0.768), (4.0, 0.817), (4.123, 0.838), (4.37, 0.879),
           (4.617, 0.905), (4.864, 0.925), (5.111, 0.941), (5.357, 0.951), (5.604, 0.951),
           (5.851, 0.942), (6.03, 0.934)]


def canopy_ring(ss, st, n=26, off=0.0):
    """Arch standing on the sill at station ss, its crown at station st."""
    xs, zs, zt = pchip(ss, SILL_X), pchip(ss, ZT_F) + 0.004, pchip(st, CAN_TOP)
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        c, sn = math.cos(a), max(math.sin(a), 0.0)
        bulge = 1.0 + 0.035 * math.sin(2 * min(a, math.pi - a)) * blend(ss, 2.9, 3.6)
        x = (xs + off) * math.copysign(abs(c) ** 0.92, c) * bulge
        z = zs + (zt + off - zs) * sn ** 0.92
        out.append((x, -lerp(ss, st, sn), z))
    return out


FRONT_ARCH = (3.37, 3.03)
MID_ARCH = (4.18, 4.18)
REAR_ARCH = (5.90, 6.00)


def build_canopy():
    def glass(rings, name, parent, **kw):
        m = mk.loft(rings, "Mat_Glass", closed=False)
        for i in range(len(m.f)):
            n = face_normal(m, i)
            pts = [m.v[k] for k in m.f[i]]
            c = [sum(p[a] for p in pts) / len(pts) for a in range(3)]
            if n[0] * c[0] + n[2] * (c[2] + 0.2) < 0:
                m.f[i] = tuple(reversed(m.f[i]))
        m.smooth_angle = 60.0
        return m

    ws = [canopy_ring(lerp(2.205, FRONT_ARCH[0], t), lerp(2.203, FRONT_ARCH[1], t))
          for t in (0.0, 0.015, 0.04, 0.08, 0.14, 0.22, 0.32, 0.44, 0.56, 0.68, 0.79, 0.90, 1.0)]
    static("Windscreen", "Exterior", glass(ws, "", ""), keep_normals=True)

    def arch(ss, st, w0, w1, mat="Mat_Canopy_Frame"):
        """Frame band between two arches, standing 6 mm proud, with an inner face."""
        a, b = canopy_ring(ss + w0, st + w0, off=0.006), canopy_ring(ss + w1, st + w1, off=0.006)
        c, d = canopy_ring(ss + w1, st + w1, off=-0.022), canopy_ring(ss + w0, st + w0, off=-0.022)
        m = mk.loft([a, b, c, d, a], mat, closed=False)
        m.smooth_angle = 35.0
        return m

    static("Windscreen_Frame", "Exterior", arch(*FRONT_ARCH, -0.050, 0.0))
    cr = []
    for (a, b), n in (((FRONT_ARCH, MID_ARCH), 7), ((MID_ARCH, REAR_ARCH), 12)):
        for k in range(n + (1 if b == REAR_ARCH else 0)):
            t = k / n
            cr.append(canopy_ring(lerp(a[0], b[0], t), lerp(a[1], b[1], t)))
    hinge = (0.0, -6.02, 0.56)
    body = glass(cr, "", "")
    frame = [arch(*FRONT_ARCH, 0.004, 0.050), arch(*MID_ARCH, -0.045, 0.045),
             arch(*REAR_ARCH, -0.085, 0.02)]
    # side rails along the sill
    for sx in (-1, 1):
        pts_o, pts_i = [], []
        for s in stations(FRONT_ARCH[0], REAR_ARCH[0], 0.12):
            x, z = pchip(s, SILL_X), pchip(s, ZT_F)
            pts_o.append([(sx * (x + 0.012), -s, z - 0.004), (sx * (x + 0.008), -s, z + 0.060),
                          (sx * (x - 0.020), -s, z + 0.060), (sx * (x - 0.024), -s, z - 0.004)])
        r = outward(mk.loft(pts_o, "Mat_Canopy_Frame", cap_start=True, cap_end=True))
        r.smooth_angle = 30.0
        frame.append(r)
    # mirrors and the detonating cord are not modelled (README)
    pivot("Canopy", "Exterior", hinge, body, keep_normals=True, extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": 38.0, "rest": 0.0, "kind": "canopy",
        "positive": "open"}})
    node("Canopy_Frame", "Canopy", "mesh", origin=hinge, mesh=merge(frame))


# ----------------------------------------------------------------------------------------------
# Undercarriage: nose leg folds forward, main legs swing forward and in [photos c01, c03, c17, c18]
# ----------------------------------------------------------------------------------------------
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


def _swing(h, d0, d1):
    """Axis (unit) and angle in degrees of the smallest rotation taking direction d0 to d1."""
    a, b = mk.vnorm(d0), mk.vnorm(d1)
    ax = mk.vcross(a, b)
    return mk.vnorm(ax), math.degrees(math.atan2(mk.vlen(ax), mk.vdot(a, b)))


def P(x, s, z):
    return (x, -s, z)


def build_gear():
    W = "Mat_Gear_White"
    # --- main leg (right): trailing cylinder from the fuselage out to the axle, two folding braces
    hp = P(*MAIN_HINGE)
    wx = TRACK / 2
    ax = P(wx, MAIN_S, CONTACT_Z_MAIN + MAIN_R)
    knee = P(wx - 0.16, MAIN_S - 0.02, CONTACT_Z_MAIN + MAIN_R + 0.02)
    leg = merge([
        mk.tube(mk.vadd(hp, (-0.10, 0.10, 0)), mk.vadd(hp, (0.10, -0.10, 0)), 0.075, 18, W),
        mk.tube(hp, mk.vlerp(hp, knee, 0.60), 0.062, 20, W),
        mk.tube(mk.vlerp(hp, knee, 0.60), mk.vlerp(hp, knee, 0.64), 0.072, 20, W),
        mk.tube(mk.vlerp(hp, knee, 0.55), knee, 0.045, 18, "Mat_Chrome"),
        mk.obox(knee, mk.vadd(ax, (0.02, 0, 0)), 0.085, 0.085, W),
        mk.tube(mk.vadd(ax, (-0.17, 0, 0)), mk.vadd(ax, (0.09, 0, 0)), 0.036, 16, "Mat_Steel"),
        # torque links behind the oleo
        mk.obox(mk.vadd(mk.vlerp(hp, knee, 0.62), (0, -0.075, 0)),
                mk.vadd(mk.vlerp(hp, knee, 0.80), (0, -0.20, 0)), 0.05, 0.022, W, up=(0, 1, 0)),
        mk.obox(mk.vadd(mk.vlerp(hp, knee, 0.80), (0, -0.20, 0)),
                mk.vadd(mk.vlerp(hp, knee, 0.97), (0, -0.06, 0)), 0.05, 0.022, W, up=(0, 1, 0)),
        # brake housing
        mk.tube(mk.vadd(ax, (-0.115, 0, 0)), mk.vadd(ax, (-0.055, 0, 0)), 0.150, 28, "Mat_Steel_Dark"),
        # brake and hydraulic lines
        mk.polytube([mk.vadd(hp, (0.02, 0.075, -0.05)), mk.vadd(mk.vlerp(hp, knee, 0.5), (0, 0.078, 0.02)),
                     mk.vadd(knee, (0, 0.07, 0.05)), mk.vadd(ax, (-0.09, 0.09, 0.08))], 0.009, 6, "Mat_Black"),
        mk.polytube([mk.vadd(hp, (0.05, 0.075, -0.05)), mk.vadd(mk.vlerp(hp, knee, 0.5), (0.03, 0.078, 0.02)),
                     mk.vadd(knee, (0.03, 0.06, 0.06))], 0.007, 6, "Mat_Steel"),
    ])
    leg.smooth_angle = 35.0
    brace = merge([
        mk.tube(P(0.86, 8.40, -0.42), mk.vlerp(hp, knee, 0.66), 0.035, 14, W),  # side brace
        mk.tube(P(0.86, 8.40, -0.42), mk.vlerp(P(0.86, 8.40, -0.42), mk.vlerp(hp, knee, 0.66), 0.5),
                0.047, 14, W),
        mk.tube(P(0.60, 7.62, -0.50), mk.vlerp(hp, knee, 0.42), 0.028, 12, "Mat_Steel"),  # actuator
        mk.tube(P(0.60, 7.62, -0.50), mk.vlerp(P(0.60, 7.62, -0.50), mk.vlerp(hp, knee, 0.42), 0.55),
                0.042, 12, W),
    ])
    leg.add(brace)
    d0 = mk.vsub(ax, hp)
    d1 = mk.vsub(P(*MAIN_STOWED), hp)
    axis, ang = _swing(hp, d0, d1)
    MUST["main_retract_deg"] = ang
    wheel = _wheel(ax, MAIN_R, MAIN_W)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * hp[0], hp[1], hp[2])
        h = axis if sx > 0 else (axis[0], -axis[1], -axis[2])  # mirror image of a rotation axis
        pivot(f"Gear_Main_{side}", "Exterior", o, leg if sx > 0 else leg.mirrored_x(),
              hinge_axes=_axis_frame(h),
              extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3),
                                  "rest": 0.0, "kind": "gear_retraction", "positive": "retract",
                                  "retracted_deg": round(ang, 3)}})
        wo = (sx * ax[0], ax[1], ax[2])
        pivot(f"Wheel_Main_{side}", f"Gear_Main_{side}", wo, wheel if sx > 0 else wheel.mirrored_x(), hinge_axes=IDENT,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * wx, -MAIN_S, CONTACT_Z_MAIN),
              extras={"gear": {"radius_m": MAIN_R, "strut_travel_m": MAIN_TRAVEL, "spring_axis": "+Y"}})

    # --- nose leg
    hn = P(*NOSE_HINGE)
    an = P(0.0, NOSE_S, CONTACT_Z_NOSE + NOSE_R)
    top = mk.vlerp(hn, an, 0.0)
    fork = P(0.0, NOSE_S + 0.02, CONTACT_Z_NOSE + 2 * NOSE_R + 0.06)
    nl = merge([
        mk.tube(P(-0.15, NOSE_HINGE[1], NOSE_HINGE[2]), P(0.15, NOSE_HINGE[1], NOSE_HINGE[2]), 0.045, 16, W),
        mk.tube(top, mk.vlerp(hn, fork, 0.62), 0.058, 20, W),
        mk.tube(mk.vlerp(hn, fork, 0.60), mk.vlerp(hn, fork, 0.66), 0.070, 20, W),
        mk.box(mk.vadd(mk.vlerp(hn, fork, 0.40), (0.0, -0.085, 0.0)), (0.16, 0.08, 0.16), W),  # steering unit
        mk.obox(mk.vlerp(hn, fork, 0.30), P(0.0, 2.93, -0.66), 0.06, 0.05, W),  # drag brace, forward
        mk.polytube([mk.vadd(hn, (0.03, 0.05, -0.05)), mk.vadd(mk.vlerp(hn, fork, 0.5), (0.06, 0.02, 0)),
                     mk.vadd(fork, (0.05, 0.03, 0.05))], 0.007, 6, "Mat_Black"),
        # taxi light on the leg
        mk.tube(mk.vadd(mk.vlerp(hn, fork, 0.52), (0.09, 0.05, 0)), mk.vadd(mk.vlerp(hn, fork, 0.52), (0.09, 0.10, 0)),
                0.045, 16, W),
        mk.disc(mk.vadd(mk.vlerp(hn, fork, 0.52), (0.09, 0.101, 0)), (0, 1, 0), 0.041, 16, "Mat_Lamp_White"),
    ])
    nl.smooth_angle = 35.0
    lower = merge([
        mk.tube(mk.vlerp(hn, fork, 0.62), fork, 0.038, 16, "Mat_Chrome"),
        mk.obox(fork, mk.vadd(fork, (0.105, 0.0, -0.02)), 0.07, 0.06, W, up=(0, 0, 1)),
        mk.obox(mk.vadd(fork, (0.100, 0.0, 0.0)), mk.vadd(an, (0.100, 0, 0)), 0.045, 0.060, W, up=(0, 1, 0)),
        mk.tube(mk.vadd(an, (-0.06, 0, 0)), mk.vadd(an, (0.115, 0, 0)), 0.026, 14, "Mat_Steel"),
        mk.obox(mk.vadd(mk.vlerp(hn, fork, 0.64), (0, -0.06, 0)), mk.vadd(mk.vlerp(hn, fork, 0.82), (0, -0.16, 0)),
                0.045, 0.018, W, up=(0, 1, 0)),
        mk.obox(mk.vadd(mk.vlerp(hn, fork, 0.82), (0, -0.16, 0)), mk.vadd(fork, (0, -0.04, 0)), 0.045, 0.018, W,
                up=(0, 1, 0)),
    ])
    lower.smooth_angle = 35.0
    axis, ang = _swing(hn, mk.vsub(an, hn), mk.vsub(P(*NOSE_STOWED), hn))
    MUST["nose_retract_deg"] = ang
    pivot("Gear_Nose", "Exterior", hn, nl, hinge_axes=_axis_frame(axis), extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3), "rest": 0.0,
        "kind": "gear_retraction", "positive": "retract", "retracted_deg": round(ang, 3)}})
    # steered part: + rotation about the leg's axis (upwards) turns the wheel to the left
    so = mk.vlerp(hn, fork, 0.62)
    pivot("Nose_Steer", "Gear_Nose", so, lower, hinge_axes=_axis_frame(mk.vsub(hn, fork)),
          extras={"control": {"axis": "X", "unit": "deg", "min": -NOSE_STEER_DEG, "max": NOSE_STEER_DEG, "rest": 0.0,
                              "kind": "steering", "positive": "wheel_left"}})
    pivot("Wheel_Nose", "Nose_Steer", an, _wheel(an, NOSE_R, NOSE_W, holes=6), hinge_axes=IDENT,
          extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
    point("Pt_Gear_Contact_Nose", (0.0, -NOSE_S, CONTACT_Z_NOSE),
          extras={"gear": {"radius_m": NOSE_R, "strut_travel_m": NOSE_TRAVEL, "spring_axis": "+Y"}})

    build_doors()
    build_wells()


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


DOORS = []


def build_doors():
    W = "Mat_Gear_White"
    for side, sx in (("R", 1.0), ("L", -1.0)):
        m = _shell(MUST[f"door_Main_{side}"], 0.022, W)
        # hinge along the upper, outboard edge
        sa, sb = MAIN_BAY
        pa = max((p for p in m.v if abs(-p[1] - sa) < 1e-6), key=lambda p: p[2])
        pb = max((p for p in m.v if abs(-p[1] - sb) < 1e-6), key=lambda p: p[2])
        h = mk.vsub(pb, pa)
        t = (-sx, 0.0, -0.6)
        # + opens: the free edge swings down and out
        if mk.vcross(h, t)[2] > 0:
            h = mk.vmul(h, -1.0)
        ribs = []
        for s in (7.1, 7.6, 8.1, 8.55):
            pts = [(x, z) for x, z in half_section_aft(s)[J_MAIN[0]:J_MAIN[1] + 1]]
            ribs.append(mk.polytube([(sx * (x - 0.03 * (x > 0.7)), -s, z + 0.03) for x, z in pts], 0.012, 6, W))
        mm = skin(m)
        mm.add(merge(ribs))
        name = f"Gear_Door_Main_{side}"
        pivot(name, "Exterior", pa, mm, hinge_axes=hinge_frame(h, t), extras=_door_extras(66.0))
        DOORS.append((name, 66.0))
    m = _shell(MUST["door_Nose_Fwd"], 0.018, W)
    pa = max((p for p in m.v if abs(-p[1] - NOSE_BAY[0]) < 1e-6), key=lambda p: p[0])
    pb = max((p for p in m.v if abs(-p[1] - 2.98) < 1e-6), key=lambda p: p[0])
    h = mk.vsub(pb, pa)
    t = (-1.0, 0.0, 0.0)
    if mk.vcross(h, t)[2] > 0:
        h = mk.vmul(h, -1.0)
    mm = skin(m)
    # landing light on the door's inner face [kit manual photograph]
    mm.add(mk.box((-0.02, -2.72, pchip(2.72, ZB) + 0.055), (0.15, 0.24, 0.05), "Mat_Steel_Dark"))
    mm.add(mk.box((-0.02, -2.72, pchip(2.72, ZB) + 0.083), (0.13, 0.21, 0.006), "Mat_Lamp_White"))
    pivot("Gear_Door_Nose", "Exterior", pa, mm, hinge_axes=hinge_frame(h, t), extras=_door_extras(95.0))
    DOORS.append(("Gear_Door_Nose", 95.0))
    # small rear nose door: hangs on the leg side, opens aft-down
    m = _shell(MUST["door_Nose_Aft"], 0.018, W)
    s1 = NOSE_BAY[1]
    zz = pchip(s1, ZB)
    pa = (0.0, -s1, zz)
    pivot("Gear_Door_Nose_Aft", "Exterior", pa, skin(m), hinge_axes=hinge_frame((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
          extras=_door_extras(82.0))
    DOORS.append(("Gear_Door_Nose_Aft", 82.0))


def _door_extras(deg):
    return {"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": deg, "rest": 0.0, "kind": "door",
                        "positive": "open"}}


def _well(x0, x1, s0, s1, ztop, zbot, zout=None):
    """Open-bottomed box seen from below; faces wound inwards. zout: bottom of the wall at x1."""
    zo = zbot if zout is None else zout
    v = [(x0, -s0, ztop), (x1, -s0, ztop), (x1, -s1, ztop), (x0, -s1, ztop),
         (x0, -s0, zbot), (x1, -s0, zo), (x1, -s1, zo), (x0, -s1, zbot)]
    m = Mesh("Mat_Gear_White")
    m.v = v
    for f in ((0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        m.face(f)
    c = ((x0 + x1) / 2, -(s0 + s1) / 2, (ztop + zbot) / 2)
    for i in range(len(m.f)):
        n = face_normal(m, i)
        p = m.v[m.f[i][0]]
        if mk.vdot(n, mk.vsub(c, p)) < 0:
            m.f[i] = tuple(reversed(m.f[i]))
    m.smooth_angle = 20.0
    return m


def build_wells():
    W = "Mat_Gear_White"
    parts = []
    for sx in (1.0, -1.0):
        w = _well(0.24, 0.875, MAIN_BAY[0] + 0.01, MAIN_BAY[1] - 0.01, -0.36, -0.79, -0.56)
        pipes = [mk.polytube([P(0.30 + 0.05 * k, 6.9, -0.40), P(0.32 + 0.05 * k, 7.7, -0.39), P(0.30 + 0.05 * k, 8.7, -0.40)],
                             0.011, 6, m_) for k, m_ in enumerate((W, "Mat_Steel", "Mat_Steel", "Mat_Black"))]
        pipes += [mk.box(P(0.56, s, -0.385), (0.66, 0.03, 0.05), W) for s in (7.15, 7.6, 8.05, 8.5)]
        pipes.append(mk.box(P(0.78, 7.35, -0.42), (0.14, 0.26, 0.12), "Mat_Steel_Dark"))
        g = merge([w] + pipes)
        parts.append(g if sx > 0 else g.mirrored_x())
    static("Gear_Well_Main_R", "Gear_Wells", parts[0], keep_normals=True)
    static("Gear_Well_Main_L", "Gear_Wells", parts[1], keep_normals=True)
    n = _well(-0.205, 0.205, NOSE_BAY[0] + 0.01, NOSE_BAY[1] - 0.01, -0.615, -0.86)
    n = merge([n] + [mk.box(P(0.0, s, -0.625), (0.40, 0.025, 0.03), W) for s in (1.95, 2.3, 2.65, 3.0)]
              + [mk.polytube([P(0.16, 1.8, -0.64), P(0.17, 2.5, -0.64), P(0.15, 3.3, -0.64)], 0.010, 6, "Mat_Steel")])
    static("Gear_Well_Nose", "Gear_Wells", n, keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Small exterior parts
# ----------------------------------------------------------------------------------------------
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


def build_details():
    # upper VHF blade [side view 8.0..8.46], belly blade [3.48..3.93], small fin 7.28
    static("Aerial_Upper", "Exterior", skin(_blade(8.02, 8.26, 0.690, 8.34, 8.455, 0.985), "side"))
    static("Aerial_Lower", "Exterior", skin(_blade(3.47, 3.76, -0.905, 3.83, 3.93, -1.205), "side"))
    static("Aerial_Small", "Exterior", skin(_blade(7.22, 7.31, 0.785, 7.27, 7.31, 0.860, 0.012), "side"))
    static("GPS_Dome", "Exterior", mk.sphere((0.0, -6.73, 0.862), 0.10, 20, 8, "Mat_Aerial_Grey", scale=(1.0, 1.1, 0.30)))
    # air-data probes: two cones on the nose sides, two pins below, one above [views, c18, c01]
    pr = []
    for sx in (-1, 1):
        s = 1.86
        x = body_x(s, -0.42)
        pr.append(mk.tube((sx * (x - 0.01), -s, -0.42), (sx * (x + 0.055), -s + 0.02, -0.42), 0.012, 10, "Mat_Steel"))
        pr.append(mk.lathe([(1e-4, 0.17), (0.007, 0.12), (0.011, 0.0), (0.011, -0.03)], (sx * (x + 0.055), -s, -0.42),
                           (0, 1, 0), 10, "Mat_Steel", hint=(0, 0, 1)))
    for s in (0.99, 1.62):
        z = pchip(s, ZB)
        pr.append(mk.lathe([(0.012, 0.01), (0.010, -0.03), (0.005, -0.075), (1e-4, -0.082)], (0.0, -s, z), (0, 0, 1), 10,
                           "Mat_Steel", hint=(1, 0, 0)))
    pr.append(_blade(1.93, 2.00, pchip(1.96, ZT_F) - 0.01, 1.955, 2.005, pchip(1.96, ZT_F) + 0.075, 0.03).set_mat("Mat_Steel_Dark"))
    static("Air_Data_Probes", "Exterior", merge(pr))
    MUST["pitot"] = (body_x(1.86, -0.42) + 0.055, -1.69, -0.42)
    # sensor window under the nose [side view 2.55..2.68]
    static("Belly_Sensor", "Exterior", mk.box((0.0, -2.61, pchip(2.61, ZB) - 0.022), (0.10, 0.11, 0.055), "Mat_Steel_Dark"))
    # arrester hook along the rear belly [side view 9.93..11.35; kit part A10]
    zb = pchip(9.93, ZB)
    hook = merge([
        mk.box((0.0, -9.62, zb + 0.005), (0.16, 0.80, 0.075), None),
        mk.tube((-0.05, -9.93, zb - 0.035), (0.05, -9.93, zb - 0.035), 0.035, 14, "Mat_Steel_Dark"),
        mk.polytube([(0.0, -9.94, zb - 0.035), (0.0, -10.6, zb - 0.005), (0.0, -11.18, zb + 0.085)], 0.018, 10, "Mat_Steel"),
        mk.obox((0.0, -11.16, zb + 0.080), (0.0, -11.34, zb + 0.125), 0.07, 0.035, "Mat_Steel_Dark"),
        mk.box((0.0, -11.25, pchip(11.25, ZB) + 0.01), (0.12, 0.35, 0.05), None),
    ])
    static("Arrester_Hook", "Exterior", skin(hook))
    for s in (11.38, 11.72):
        pass
    static("Aft_Fins_Lower", "Exterior", skin(merge([
        _blade(11.52, 11.60, pchip(11.55, ZB) + 0.01, 11.56, 11.61, pchip(11.55, ZB) - 0.055, 0.012),
        _blade(11.64, 11.74, pchip(11.7, ZB) + 0.01, 11.70, 11.755, pchip(11.7, ZB) - 0.075, 0.012)]), "side"))
    # M197 20 mm three-barrel gun in the left strake [web; top view 4.66..5.43 m, 0.74 m out]
    gx, gs, gz = -0.72, 4.74, 0.035
    zt = body_z(5.0, gx)
    port = merge([mk.sphere((gx, -5.0, zt - 0.03), 0.10, 20, 10, "Mat_Black", scale=(0.75, 3.4, 0.55))]
                 + [mk.tube((gx + 0.032 * math.cos(math.radians(a)), -4.82, zt + 0.018 + 0.032 * math.sin(math.radians(a))),
                            (gx + 0.032 * math.cos(math.radians(a)), -5.35, zt + 0.018 + 0.032 * math.sin(math.radians(a))), 0.014,
                            10, "Mat_Steel_Dark") for a in (90, 210, 330)]
                 + [mk.sphere((gx, -5.42, zt - 0.02), 0.11, 18, 9, "Mat_Aerial_Grey", scale=(0.85, 1.6, 0.75))])
    static("Gun_M197", "Exterior", port)
    MUST["gun"] = (gx, -4.82, zt + 0.02)
    # formation strips [side view], thin yellow-green panels
    st = []
    for sx in (-1, 1):
        for s0, s1, z0, z1 in ((2.43, 2.65, -0.42, -0.36),):
            xs = [body_x(s, (z0 + z1) / 2) + 0.004 for s in (s0, s1)]
            q = [(sx * xs[0], -s0, z0), (sx * xs[1], -s1, z0), (sx * xs[1], -s1, z1), (sx * xs[0], -s0, z1)]
            st.append(mk.quad(*(q if sx > 0 else reversed(q)), "Mat_Formation"))
        p0, p1 = (12.02, 1.88), (12.42, 2.66)
        for (sa, za), (sb, zb_) in ((p0, p1),):
            def fx(s, z):
                le = FIN_LE[0] + (z - FIN_LE[1]) * FIN_LE[2]
                te = FIN_TE[0] + (z - FIN_TE[1]) * FIN_TE[2]
                return 0.0435 * _yt((s - le) / (te - le)) * (te - le) + 0.004
            w = 0.035
            q = [(sx * fx(sa, za), -sa, za), (sx * fx(sa + w, za), -(sa + w), za), (sx * fx(sb + w, zb_), -(sb + w), zb_),
                 (sx * fx(sb, zb_), -sb, zb_)]
            st.append(mk.quad(*(q if sx > 0 else reversed(q)), "Mat_Formation"))
    static("Formation_Lights", "Exterior", merge(st), keep_normals=True, lod=False)


def build_points():
    point("Pt_Eye", EYE_FRONT)
    point("Pt_Eye_Rear", EYE_REAR)
    point("Pt_Head_Pivot", (EYE_FRONT[0], EYE_FRONT[1] - 0.09, EYE_FRONT[2] - 0.10))
    point("Pt_Thrust_1", (0.0, -NOZ_S[2], 0.0))
    point("Pt_Exhaust_1", (0.0, -NOZ_S[2] - 0.02, 0.0))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Gun", MUST["gun"])
    point("Pt_Landing_Light", (0.09, -3.05, -1.05))
    point("Pt_Refuel_Panel", (-0.95, -7.7, -0.5))
    point("Pt_Cam_Chase", (0.0, -27.0, 4.2))
    point("Pt_Cam_Tail", (0.0, -13.6, 3.9))
    point("Pt_Cam_Wing_R", (5.6, -3.2, 1.2))
    point("Pt_Cam_Wing_L", (-5.6, -3.2, 1.2))


def build():
    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay", "Gear_Wells"):
        node(g, "Aircraft")
    build_fuselage()
    build_intakes()
    build_nozzle()
    build_wing()
    build_tail()
    build_canopy()
    build_gear()
    build_details()
    build_points()
    import cockpit

    cockpit.build_cockpit()
    mass_and_colliders()
    return NODES


def mass_and_colliders():
    """Empty 6470 kg, engine 1035 kg and fuel 2191 kg are published; the split of the rest is
    ASSUMED (README "Mass budget"). The equipment's station sets the centre of mass at 35 % MAC."""
    B = MASS_BUDGET
    B.append(dict(part="powerplant_f404_with_accessories", kg=1180.0, cg=(0.0, -10.55, 0.0), size=(0.9, 3.91, 0.9)))
    B.append(dict(part="wing_with_flaps", kg=790.0, nodes=["Wing_L", "Wing_R", "Flaperon_L_Mesh", "Flaperon_R_Mesh",
                                                        "LEF_L_Mesh", "LEF_R_Mesh", "Tip_Launcher_L", "Tip_Launcher_R"]))
    B.append(dict(part="fuselage_structure", kg=1690.0, cg=(0.0, -7.45, -0.12), size=(1.5, 11.0, 1.2)))
    B.append(dict(part="tailplane", kg=190.0, nodes=["Stab_H_L_Mesh", "Stab_H_R_Mesh"]))
    B.append(dict(part="fin_and_rudder", kg=165.0, nodes=["Stab_V", "Rudder_Mesh"]))
    B.append(dict(part="main_gear", kg=360.0, nodes=["Gear_Main_L_Mesh", "Gear_Main_R_Mesh", "Wheel_Main_L_Mesh",
                                                     "Wheel_Main_R_Mesh"]))
    B.append(dict(part="nose_gear", kg=110.0, nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"]))
    B.append(dict(part="canopy_seats_cockpit", kg=430.0, cg=(0.0, -4.35, 0.12), size=(0.9, 3.4, 1.2)))
    B.append(dict(part="radar_avionics_nose", kg=420.0, cg=(0.0, -1.55, -0.40), size=(0.7, 1.7, 0.7)))
    B.append(dict(part="gun_m197_installation", kg=135.0, cg=(0.0, -5.6, -0.05), size=(0.35, 1.9, 0.35)))
    B.append(dict(part="systems_hydraulic_electric_fuel_air", kg=1000.0, cg=(0.0, -7.60, -0.15), size=(1.4, 6.0, 0.9)))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="crew_2_equipped", kg=200.0, cg=(0.0, -4.55, 0.15), size=(0.5, 2.2, 1.0)))
    B.append(dict(part="fuel_internal_2655_l", kg=FUEL_KG, cg=(0.0, -7.80, 0.08), size=(1.7, 3.6, 0.8)))

    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_box", shape="box", nodes=["Fuselage"], clip=(0.99, None)))
    C.append(dict(name="COL_Wing_R_box", shape="box", nodes=["Wing_R", "Flaperon_R_Mesh", "LEF_R_Mesh", "Tip_Launcher_R"]))
    C.append(dict(name="COL_Wing_L_box", shape="box", nodes=["Wing_L", "Flaperon_L_Mesh", "LEF_L_Mesh", "Tip_Launcher_L"]))
    C.append(dict(name="COL_StabH_R_box", shape="box", nodes=["Stab_H_R_Mesh"]))
    C.append(dict(name="COL_StabH_L_box", shape="box", nodes=["Stab_H_L_Mesh"]))
    C.append(dict(name="COL_StabV_box", shape="box", nodes=["Stab_V", "Rudder_Mesh"]))
    C.append(dict(name="COL_Gear_R_box", shape="box", nodes=["Gear_Main_R_Mesh", "Wheel_Main_R_Mesh"]))
    C.append(dict(name="COL_Gear_L_box", shape="box", nodes=["Gear_Main_L_Mesh", "Wheel_Main_L_Mesh"]))
    C.append(dict(name="COL_Gear_Nose_box", shape="box", nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"]))
