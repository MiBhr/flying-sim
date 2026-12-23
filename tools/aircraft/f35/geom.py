"""Lockheed Martin F-35A "Husarz", Polish Air Force 3502: geometry of the aircraft.

build() fills the registries below. Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the nose, Z = 0 at the height of that tip, X = 0 on the centreline.
    A station s (metres aft of the datum) is y = -s.
build.py later re-bases everything to the centre of mass.

Calibration [plan] (README "Calibration"): the three-view reads 0.02218 m per pixel over the published
15.7 m; lateral dimensions are scaled by 0.990 to the published span. Sections come from the front view
and from front photographs (README "Sections").
"""

import math

from lib import meshkit as mk
from lib.meshkit import Mesh, lerp, merge

AIRCRAFT_ID = "f35"
AIRCRAFT_NAME = "Lockheed Martin F-35A Husarz, Polish Air Force 3502"
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
AFT = (0.0, -1.0, 0.0)

# --- published [web] -------------------------------------------------------------------------
WING_AREA_REF = 42.7
MAX_TAKEOFF_KG = 27000.0
FUEL_KG = 8278.0

# --- wing: published span and area with the sweeps of [5]; within 8 cm of the drawing [plan] ----
WING_LE0, WING_LE_SLOPE = 6.420, 0.678  # leading edge s = LE0 + slope * |x| (34.1 deg)
WING_TE0, WING_TE_SLOPE = 12.848, -0.231  # trailing edge, swept 13 deg forward
WING_X0, WING_X1 = 1.45, 5.335
WING_Z = 0.200  # wing plane [front view]
# leading edge of the root extension ahead of the trapezoid [top view]: (x, s)
LERX = [(1.45, 6.30), (1.70, 6.62), (1.79, 6.85), (1.90, 7.27), (2.02, 7.51), (2.13, 7.74), (2.22, 7.925)]
TC_ROOT, TC_TIP = 0.060, 0.045  # ASSUMED (no section is published)
AF_WARP = math.log(0.30) / math.log(0.40)  # maximum thickness near 40 % chord (6-series like)
AF_CAMBER = 0.008  # ASSUMED
LEF_X = (2.37, 5.300)
LEF_H = ((2.37, 8.455), (5.30, 10.440))  # hinge line (x, s) [top view]
FLAP_X = (1.84, 4.72)
FLAP_H = ((1.84, 11.720), (4.72, 11.030))
GAP = 0.008

# --- tail [plan] -----------------------------------------------------------------------------
STAB_X = (1.735, 3.640)
STAB_LE0, STAB_LE_SLOPE = 11.638, 0.681  # s of the leading edge = LE0 + slope * x
STAB_TE0, STAB_TE_SLOPE = 15.945, -0.250
STAB_IN = ((0.84, 14.30), (1.66, 14.07))  # front edge of the part behind the boom (x, s)
STAB_PIVOT_S = 13.95  # just ahead of the end of the boom
STAB_Z = 0.050
STAB_ANHEDRAL = 0.0
STAB_TC = (0.050, 0.040)
FIN_CANT = 0.356  # metres outwards per metre up (19.6 deg) [front view]
FIN_X0, FIN_Z0 = 1.440, 0.355
FIN_LE = (11.53, 0.922)  # station at FIN_Z0, metres aft per metre up
FIN_TE = (13.810, 0.507)
FIN_Z = (0.17, 2.600)
RUD_H = ((13.460, 0.450), (14.530, 2.600))  # hinge (s, z)
RUD_Z = (0.470, 2.585)
FIN_TC = (0.050, 0.040)
FIN_CANT_DEG = math.degrees(math.atan(FIN_CANT))

# --- engine [plan; F135 overall length 5.59 m, web] ---------------------------------------------
ENG_Z = 0.150
NOZ_S = (13.30, 13.45, 14.18)
NOZ_R = (0.655, 0.635, 0.385)
NOZ_OPEN_DEG = 9.0
N_PETALS = 15
FAN_R = 0.580  # ESTIMATE
FAN_S = 8.60

# --- undercarriage [web 5: wheelbase 6.02, track 4.34; wheel radii read on photographs] ---------
MAIN_R, MAIN_W = 0.405, 0.280
NOSE_R, NOSE_W = 0.300, 0.190
TRACK = 4.34
MAIN_S, NOSE_S = 10.07, 4.05
CONTACT_Z = -1.780
MAIN_TRAVEL, NOSE_TRAVEL = 0.32, 0.30  # ASSUMED
NOSE_STEER_DEG = 60.0  # ASSUMED
MAIN_HINGE = (1.880, 9.98, -0.035)  # x, s, z
MAIN_STOWED = (1.72, 8.80, -0.05)
NOSE_HINGE = (0.0, 4.12, -0.29)
NOSE_STOWED_Z = -0.295
NOSE_BAY = (2.45, 4.35)
MAIN_BAY = (8.05, 10.40)
WEAPON_BAY = (6.30, 10.40)  # [side view, belly photograph]

EYE = (0.0, -3.42, 1.075)

MUST = {}
NODES = {}
MASS_BUDGET = []
CONTROLS = []
COLLIDERS = []
DOORS = []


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
MAP_S = (-0.05, 15.80)  # station range of all three maps
MAP_X = (-5.50, 5.50)  # top and bottom maps
MAP_Z = (-1.20, 2.76)  # side map: the left side fills the lower half, the right side the upper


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


def left_of(m):
    """Mirror image of a painted right-hand part: same faces and seams, the left side's own paint."""
    out = m.mirrored_x()
    for i, mat in enumerate(out.fm):
        uv = out.fuv[i]
        if mat == "Mat_Paint_Side":
            out.fuv[i] = tuple((u, v + (-0.5 if v >= 0.5 else 0.5)) for u, v in uv)
        elif mat in ("Mat_Paint_Top", "Mat_Paint_Bottom"):
            out.fuv[i] = tuple((u, 1.0 - v) for u, v in uv)
    return out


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
    m = skin(build())
    static(name + "_R", parent, m, **kw)
    static(name + "_L", parent, left_of(m), **kw)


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

# ----------------------------------------------------------------------------------------------
# Fuselage. Two lofts of half sections, keel to top. The forward body carries the nose, the cockpit
# and the bumps in front of the intakes; the centre body starts as the two cowls at the raked intake
# lips, joins the forward body along the chine and takes over completely at JOIN_S.
# ----------------------------------------------------------------------------------------------
JOIN_S = 6.20
BODY_END = 13.35

# keel of the forward body [side view]; the sensor window under the nose is a separate part
ZB = [(0.0, 0.0), (0.03, -0.022), (0.08, -0.052), (0.15, -0.092), (0.27, -0.155), (0.53, -0.268), (0.80, -0.378),
      (1.06, -0.440), (1.33, -0.485), (1.60, -0.515), (1.86, -0.535), (2.40, -0.572), (2.93, -0.602),
      (3.46, -0.628), (4.00, -0.645), (4.79, -0.690), (5.32, -0.735), (5.86, -0.810), (6.20, -0.855)]
# crown of the nose, then the canopy sill [side view], then the crown behind the canopy
ZT_NOSE = [(0.0, 0.0), (0.03, 0.020), (0.08, 0.046), (0.15, 0.080), (0.27, 0.130), (0.53, 0.240), (0.80, 0.330),
           (1.06, 0.400), (1.33, 0.470), (1.60, 0.555), (1.95, 0.665)]
CAN_S = (1.95, 4.85)
SILL_X = [(1.95, 0.0), (1.99, 0.075), (2.08, 0.155), (2.20, 0.235), (2.40, 0.335), (2.66, 0.430), (3.00, 0.515),
          (3.40, 0.550), (3.80, 0.535), (4.20, 0.460), (4.50, 0.330), (4.70, 0.180), (4.80, 0.075), (4.85, 0.0)]
SILL_Z = [(1.95, 0.665), (2.10, 0.625), (2.40, 0.555), (2.70, 0.505), (2.93, 0.485), (3.20, 0.530), (3.60, 0.640),
          (4.00, 0.765), (4.40, 0.915), (4.60, 1.045), (4.75, 1.190), (4.85, 1.285)]
ZT_F = ZT_NOSE[:-1] + SILL_Z  # used by build.py for the cockpit check
ZT_A = [(4.85, 1.285), (5.32, 1.240), (5.86, 1.215), (6.40, 1.150), (7.30, 1.125), (8.30, 1.110), (9.05, 1.090),
        (10.10, 1.045), (11.18, 1.020), (12.00, 0.985), (12.60, 0.925), (13.35, 0.805)]
CAN_TOP = [(1.95, 0.680), (2.02, 0.735), (2.13, 0.830), (2.40, 1.010), (2.66, 1.180), (2.93, 1.290), (3.19, 1.345),
           (3.60, 1.362), (3.99, 1.352), (4.26, 1.335), (4.60, 1.308), (4.85, 1.290)]
# chine: widest line of the nose; from s = 4.69 the line along which cowl and forward body meet;
# further aft the foot of the round cover over the engine: (s, x, z) [top, front, side view]
CHINE = [(0.0, 0.0, 0.0), (0.03, 0.026, 0.0), (0.08, 0.055, 0.0), (0.20, 0.120, 0.0), (0.42, 0.230, 0.0),
         (0.64, 0.337, 0.0), (0.86, 0.424, 0.0), (1.09, 0.478, 0.0), (1.31, 0.510, 0.004), (1.75, 0.566, 0.020),
         (2.19, 0.617, 0.048), (2.64, 0.673, 0.090), (3.08, 0.717, 0.138), (3.52, 0.772, 0.190), (3.97, 0.830, 0.250),
         (4.41, 0.945, 0.330), (4.69, 1.030, 0.390), (5.10, 0.990, 0.475), (5.60, 0.905, 0.600), (6.20, 0.835, 0.700),
         (7.00, 0.850, 0.650), (8.00, 0.850, 0.560), (9.00, 0.820, 0.490), (10.0, 0.780, 0.450), (11.3, 0.735, 0.420),
         (12.0, 0.710, 0.415), (12.7, 0.690, 0.395), (13.35, 0.662, 0.330)]
CHX = [(s, x) for s, x, _ in CHINE]
CHZ = [(s, z) for s, _, z in CHINE]
# direction of the skin just above the chine, degrees (90 = upright)
CH_ANG = [(0.0, 98.0), (1.90, 100.0), (3.00, 112.0), (4.20, 126.0), (4.85, 138.0), (6.20, 143.0), (7.00, 142.0),
          (8.00, 134.0), (9.00, 122.0), (10.0, 112.0), (11.3, 104.0), (13.35, 98.0)]
# lower corner of the forward body: virtual corner as a share of the half width, and its rounding
LOW_X = [(0.0, 0.80), (1.5, 0.80), (3.0, 0.76), (4.2, 0.66), (4.9, 0.60), (6.2, 0.72)]

# centre body: s, corner x, side top (x, z), rounding, underside root (x, z), edge x, z1, z2, angle above the
# edge, angle arriving at the chine line. The first three rows are the cowl from its lip.
AFT_KEYS = [
    (4.28, 1.170, 1.448, 0.150, 0.06, 1.455, 0.165, 1.460, 0.175, 0.185, 154, 154),
    (4.65, 1.185, 1.640, 0.080, 0.24, 1.670, 0.110, 1.690, 0.135, 0.160, 128, 162),
    (5.30, 1.185, 1.690, 0.020, 0.38, 1.705, 0.060, 1.720, 0.090, 0.130, 112, 163),
    (6.20, 1.160, 1.725, -0.02, 0.45, 1.742, 0.020, 1.762, 0.060, 0.120, 106, 158),
    (7.00, 1.160, 1.735, -0.04, 0.45, 1.752, 0.020, 1.772, 0.070, 0.160, 106, 158),
    (8.00, 1.170, 1.715, -0.10, 0.45, 1.725, 0.000, 1.735, 0.050, 0.220, 114, 160),
    (9.00, 1.180, 1.695, -0.10, 0.45, 1.705, 0.000, 1.715, 0.050, 0.260, 132, 166),
    (10.0, 1.150, 1.655, -0.10, 0.50, 1.675, 0.000, 1.700, 0.040, 0.300, 152, 172),
    (10.6, 1.100, 1.550, -0.14, 0.60, 1.600, -0.05, 1.720, 0.030, 0.310, 166, 176),
    (11.3, 1.000, 1.220, -0.18, 0.80, 1.270, -0.13, 1.750, 0.000, 0.310, 173, 178),
    (12.0, 0.860, 0.880, -0.24, 0.95, 0.910, -0.21, 1.750, -0.04, 0.270, 176, 178),
    (12.7, 0.750, 0.755, -0.20, 1.00, 0.780, -0.18, 1.745, -0.04, 0.225, 176, 172),
    (13.35, 0.668, 0.670, -0.12, 1.00, 0.690, -0.10, 1.730, -0.03, 0.185, 175, 172),
]
ZB_A = [(4.28, -0.490), (4.65, -0.600), (5.30, -0.735), (5.86, -0.825), (6.20, -0.855), (6.40, -0.865), (7.00, -0.868),
        (8.30, -0.850), (9.05, -0.872), (10.10, -0.870), (11.0, -0.850), (11.7, -0.815), (12.24, -0.765), (12.78, -0.675),
        (13.10, -0.595), (13.35, -0.515)]

LOW_F = (5, 17)  # segments of the lower curve of the forward body, split at the nose bay's edge
LOW_A = (3, 6, 9, 5)  # centre body: keel strip, inner bay door, outer bay door, side
NC, ND, NE, NF, NG = 2, 5, 2, 16, 13
IDX_F = sum(LOW_F) + NF  # canopy sill in the forward section
IA_E2 = sum(LOW_A) + NC + ND + NE
IA_CH = IA_E2 + NF  # chine line in the centre section
NOSE_DOOR_X = 0.285
BAY_X = (0.24, 0.76)


def resample(p, count):
    """The polyline with `count` equal segments by arc length; without its first point."""
    acc = [0.0]
    for a, b in zip(p, p[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out, k = [], 0
    for i in range(1, count + 1):
        t = acc[-1] * i / count
        while k < len(p) - 2 and acc[k + 1] < t:
            k += 1
        d = acc[k + 1] - acc[k]
        u = min(max((t - acc[k]) / d, 0.0), 1.0) if d > 1e-12 else 1.0
        out.append((lerp(p[k][0], p[k + 1][0], u), lerp(p[k][1], p[k + 1][1], u)))
    return out


def split_at(p, u):
    """Splits a polyline at the share u of its length."""
    acc = [0.0]
    for a, b in zip(p, p[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    t = acc[-1] * u
    for k in range(len(p) - 1):
        if acc[k + 1] >= t - 1e-12:
            d = acc[k + 1] - acc[k]
            f = (t - acc[k]) / d if d > 1e-12 else 0.0
            m = (lerp(p[k][0], p[k + 1][0], f), lerp(p[k][1], p[k + 1][1], f))
            return p[:k + 1] + [m], [m] + p[k + 1:]
    return p, [p[-1], p[-1]]


def split_x(p, x):
    """Splits a polyline that starts on the centreline where it first reaches |x|."""
    for k in range(len(p) - 1):
        if p[k + 1][0] >= x:
            d = p[k + 1][0] - p[k][0]
            f = (x - p[k][0]) / d if d > 1e-12 else 0.0
            m = (x, lerp(p[k][1], p[k + 1][1], f))
            return p[:k + 1] + [m], [m] + p[k + 1:]
    raise ValueError(f"curve does not reach x = {x}")


def corner(k, v, c, f, n=40):
    """K -> C with the virtual corner V rounded over the share f of both legs (a circle for f = 1
    and square legs). Returns the curve and the index at which the rounding ends."""
    p0 = (lerp(v[0], k[0], f), lerp(v[1], k[1], f))
    p1 = (lerp(v[0], c[0], f), lerp(v[1], c[1], f))
    h = 0.5523
    a, b = (lerp(p0[0], v[0], h), lerp(p0[1], v[1], h)), (lerp(p1[0], v[0], h), lerp(p1[1], v[1], h))
    out = [(lerp(k[0], p0[0], i / 12), lerp(k[1], p0[1], i / 12)) for i in range(12)]
    for i in range(n + 1):
        t = i / n
        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        out.append(tuple(w[0] * p0[q] + w[1] * a[q] + w[2] * b[q] + w[3] * p1[q] for q in (0, 1)))
    end = len(out) - 1
    out += [(lerp(p1[0], c[0], i / 8), lerp(p1[1], c[1], i / 8)) for i in range(1, 9)]
    return out, end


def crown(s):
    """Skin from the chine line over the top behind the canopy, shared by both lofts."""
    c = (pchip(s, CHX), pchip(s, CHZ))
    return [c] + _hermite(c, pchip(s, CH_ANG), (0.0, pchip(s, ZT_A)), 180.0, 48, 1.12)


def upper_fwd(s):
    """Upper curve of the forward body and the share of its length at which it is split."""
    c = (pchip(s, CHX), pchip(s, CHZ))
    if s >= CAN_S[1]:
        return crown(s), lerp(1.0, 0.55, blend(s, CAN_S[1], 5.6))
    zt = pchip(s, ZT_NOSE)
    n = 1.92  # slightly peaked oval [nose photograph]
    oval = [(c[0] * max(math.cos(math.pi / 2 * i / 48), 0.0) ** (2 / n), c[1] + (zt - c[1]) * math.sin(math.pi / 2 * i / 48) ** (2 / n))
            for i in range(49)]
    if s <= CAN_S[0]:
        return oval, lerp(0.55, 1.0, blend(s, 1.0, CAN_S[0]))
    f = (pchip(s, SILL_X), pchip(s, SILL_Z))
    end = lerp(lerp(180.0, 118.0, blend(s, 1.95, 2.45)), 170.0, blend(s, 4.0, 4.85))
    side = [c] + _hermite(c, pchip(s, CH_ANG), f, end, 48)
    return side, None  # split exactly at the sill


def half_section_fwd(s):
    w, zc, zb = pchip(s, CHX), pchip(s, CHZ), pchip(s, ZB)
    low, _ = corner((0.0, zb), (w * pchip(s, LOW_X), zb), (w, zc), 1.0)
    # bump ahead of the intake that turns the boundary layer aside [front view, photographs]
    amp = 0.165 * math.exp(-((s - 4.72) / (0.42 if s < 4.72 else 0.75)) ** 2)
    low = [(x + amp * math.exp(-((z - 0.02) / 0.23) ** 2) * min(x / 0.5, 1.0) if x > 0 else x, z) for x, z in low]
    a, b = split_x(low, min(NOSE_DOOR_X, 0.44 * w)) if w > 1e-9 else (low, low)
    pts = [(0.0, zb)] + resample(a, LOW_F[0]) + resample(b, LOW_F[1])
    up, share = upper_fwd(s)
    if share is None:
        f = up[-1]
        deck = [(f[0] * (1 - i / NG), f[1] + 0.006 * math.sin(math.pi / 2 * i / NG)) for i in range(1, NG + 1)]
        return pts + resample(up, NF) + deck
    p, q = split_at(up, share)
    return pts + resample(p, NF) + resample(q, NG)


def aft_key(s, k):
    return pchip(s, [(r[0], r[k]) for r in AFT_KEYS])


def lower_aft(s, chine=None):
    """Centre section from the keel to the chine line. chine: that point, if not at the same station."""
    xl, xc, zc, f, dx, dz, ex, z1, z2, ae, af = (aft_key(s, k) for k in range(1, 12))
    zb = pchip(s, ZB_A)
    low, end = corner((0.0, zb), (xl, zb), (xc, zc), f)
    side = low[end:]
    a, rest = split_x(low[:end + 1], BAY_X[0])
    b, c = split_x(rest, min(BAY_X[1], 0.72 * low[end][0]))
    pts = [(0.0, zb)]
    for part, n in zip((a, b, c, side), LOW_A):
        pts += resample(part, n)
    pts += _line((xc, zc), (dx, dz), NC) + _line((dx, dz), (ex, z1), ND) + _line((ex, z1), (ex, z2), NE)
    q = chine or (pchip(s, CHX), pchip(s, CHZ))
    return pts + _hermite((ex, z2), ae, q, af, NF)


def half_section_aft(s):
    return lower_aft(s) + resample(crown(s), NG)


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

def with_fixed(fixed, grid):
    """Stations of the grid that keep 2 cm clear of the fixed ones, plus the fixed ones."""
    return sorted(fixed + [round(g, 4) for g in grid if all(abs(g - f) > 0.02 for f in fixed)])


def body_loft(section, sts):
    """Closed loft of full rings, wound outwards, without its end caps."""
    m = outward(mk.loft([ring(section(s), s) for s in sts], None, cap_start=True, cap_end=True))
    m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
    return m


COCKPIT = (2.30, 4.50)  # opening under the canopy


def build_fuselage():
    sts = with_fixed([0.0, 0.03, 0.08, 0.15, 0.22, 1.95, 1.99, 2.03, 2.08, 4.80, 4.85, *NOSE_BAY, *COCKPIT, JOIN_S],
                     stations(0.30, JOIN_S, 0.075))
    m = body_loft(half_section_fwd, sts)
    n = 2 * (IDX_F + NG)
    keep, doors = [], {"Nose_R": [], "Nose_L": []}
    deck = []

    def side_index(j):
        return j if j < n // 2 else n - 1 - j  # segment index counted from the keel on its side

    for i, f in enumerate(m.f):
        r, j = divmod(i, n)
        s, k = (sts[r] + sts[r + 1]) / 2, side_index(j)
        if COCKPIT[0] < s < COCKPIT[1] and k >= IDX_F:
            continue
        if NOSE_BAY[0] < s < NOSE_BAY[1] and k < LOW_F[0]:
            doors["Nose_R" if j < n // 2 else "Nose_L"].append(f)
        elif CAN_S[0] < s < CAN_S[1] and k >= IDX_F:
            deck.append(f)
        else:
            keep.append(f)
    fore = mk.weld(from_faces(m.v, keep))
    under = from_faces(m.v, deck)
    under.mat = "Mat_Panel_Black"
    under.fm = ["Mat_Panel_Black"] * len(under.f)
    shells = {k: from_faces(m.v, v) for k, v in doors.items()}

    sta = with_fixed([JOIN_S, BODY_END, *MAIN_BAY, *WEAPON_BAY], stations(JOIN_S, BODY_END, 0.10))
    m = body_loft(half_section_aft, sta)
    n = 2 * (IA_CH + NG)
    j0, j1, j2 = LOW_A[0], LOW_A[0] + LOW_A[1], sum(LOW_A[:3])
    keep = []
    for nm in ("Inner", "Outer"):
        doors.update({f"{nm}_R": [], f"{nm}_L": []})
    for i, f in enumerate(m.f):
        r, j = divmod(i, n)
        s, k = (sta[r] + sta[r + 1]) / 2, side_index(j)
        side = "R" if j < n // 2 else "L"
        if WEAPON_BAY[0] < s < WEAPON_BAY[1] and j0 <= k < j2:
            doors[("Inner_" if k < j1 else "Outer_") + side].append(f)
        elif MAIN_BAY[0] < s < MAIN_BAY[1] and j2 <= k < IA_E2 - NE:
            continue  # main wheel bay, covered by the fairing under the wing root
        else:
            keep.append(f)
    aft = mk.weld(from_faces(m.v, keep))
    shells.update({k: from_faces(m.v, v) for k, v in doors.items() if not k.startswith("Nose")})
    body = skin(merge([fore, aft]))
    body.add(under)
    cap = Mesh("Mat_Black")
    cap.v = ring(half_section_aft(BODY_END), BODY_END)
    cap.face(tuple(range(len(cap.v))))
    body.add(cap)
    body.smooth_angle = 34.0
    static("Fuselage", "Exterior", body)
    MUST["shells"] = shells

    # booms beside the nozzle that carry the tailplane [top view, side view]
    def boom():
        rows = []
        for s in stations(13.30, 14.24, 0.09):
            t = (s - 13.30) / 0.94
            xi, xo = lerp(0.690, 0.835, t), lerp(1.732, 1.672, t)
            zi0, zi1 = lerp(-0.100, -0.045, t), lerp(0.325, 0.150, t)
            zo0, zo1 = lerp(-0.030, -0.030, t), lerp(0.185, 0.128, t)
            aft = lerp(0.0, 0.060, t)  # the end follows the front edge of the tailplane's inner part
            row = []
            for (xa, za), (xb, zb) in (((xi, zi0), (xo, zo0)), ((xo, zo0), (xo, zo1)), ((xo, zo1), (xi, zi1)), ((xi, zi1), (xi, zi0))):
                k = 8 if abs(xb - xa) > 0.1 else 4
                for i in range(k):
                    x, z = lerp(xa, xb, i / k), lerp(za, zb, i / k)
                    row.append((x, -(s + aft * (1.70 - x) / 0.86 * 3.4 - aft * 2.2), z))
            rows.append(row)
        b = outward(mk.loft(rows, None, cap_start=True, cap_end=True))
        b.smooth_angle = 34.0
        return b

    two_sides("Boom", "Exterior", boom)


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


# ----------------------------------------------------------------------------------------------
# Intakes: raked lips without a diverter, cowls that become the centre body, ducts to the fan
# ----------------------------------------------------------------------------------------------
LIP_S = 4.28
LIP_SHEAR = (0.41, 0.0, 0.64, 1.05)  # aft of the foremost corner: chine, edge, lower corner, inboard end
LIP = ((1.030, 0.390), (1.460, 0.180), (1.170, -0.490), (0.600, -0.490))  # [front view], from the inside


def cowl_ring(s):
    """Right-hand cowl from its inboard end under the body to the chine line."""
    left = 1.0 - (s - LIP_S) / (JOIN_S - LIP_S)
    sc = s + LIP_SHEAR[0] * left
    h = lower_aft(s, (pchip(sc, CHX) - 0.004, pchip(sc, CHZ) - 0.002))
    j1, j2 = LOW_A[0] + LOW_A[1], sum(LOW_A[:3])
    out = []
    # inboard end: tucked into the forward body
    sb = s + LIP_SHEAR[3] * left
    fz = body_z(min(sb, JOIN_S - 1e-6), 0.46, False)
    out.append((0.46, -sb, fz + 0.03 * min(1.0, 4 * left)))
    for k in range(j1, IA_CH + 1):
        x, z = h[k]
        if k <= j2:
            sh = lerp(LIP_SHEAR[3], LIP_SHEAR[2], (k - j1) / (j2 - j1))
        elif k <= IA_E2:
            sh = LIP_SHEAR[2] * (1 - (k - j2) / (IA_E2 - j2))
        else:
            sh = LIP_SHEAR[0] * (k - IA_E2) / NF
        out.append((x, -(s + sh * left), z))
    return out


def build_intakes():
    def cowl():
        rows = [cowl_ring(s) for s in with_fixed([LIP_S, 4.30, 4.34, JOIN_S], stations(4.42, JOIN_S, 0.09))]
        m = mk.loft(rows, None, closed=False)
        # wound outwards: the outer side faces away from the centreline
        i = next(i for i in range(len(m.f)) if abs(face_normal(m, i)[0]) > 0.6 and m.v[m.f[i][0]][0] > 1.6)
        if face_normal(m, i)[0] < 0:
            flip(m)
        m.smooth_angle = 34.0
        return m

    two_sides("Intake", "Exterior", cowl)

    def duct():
        b, a, c, d = LIP
        front = []
        for p, q, sp, sq, k in ((b, a, 0, 1, 9), (a, c, 1, 2, 12), (c, d, 2, 3, 9), (d, b, 3, 0, 10)):
            for i in range(k):
                t = i / k
                front.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t), lerp(LIP_SHEAR[sp], LIP_SHEAR[sq], t)))
        fan = [(FAN_R * math.sin(math.pi * i / 30), ENG_Z + FAN_R * math.cos(math.pi * i / 30)) for i in range(30)]
        fan += [(0.0, ENG_Z - FAN_R + 2 * FAN_R * i / 10) for i in range(10)]
        rows = []
        for s in with_fixed([LIP_S, FAN_S], stations(LIP_S, FAN_S, 0.14)):
            t = blend(s, 4.5, FAN_S - 0.2)
            left = 1.0 - (s - LIP_S) / (FAN_S - LIP_S)
            rows.append([(lerp(x, fx, t), -(s + sh * left), lerp(z, fz, t)) for (x, z, sh), (fx, fz) in zip(front, fan)])
        m = flip(outward(mk.loft(rows, "Mat_Duct_White", cap_start=True, cap_end=True)))
        m.f, m.fm, m.fuv = m.f[:-2], m.fm[:-2], m.fuv[:-2]
        for i in range(len(m.f)):  # the depth of the duct gets little light
            k = i // len(front)
            m.fm[i] = "Mat_Paint_Plain" if k < 6 else "Mat_Duct_Dim" if k < 11 else "Mat_Duct_Deep"
        m.smooth_angle = 50.0
        return m

    d = duct()

    def blend_in():
        """Skin between the belly and the inner lower edge of the cowl, and between the inner edge of the
        inlet and the side of the body: there is no gap there, the inlet has no diverter [photographs]."""
        rows = [cowl_ring(s)[1] for s in with_fixed([LIP_S, 4.30, 4.34, JOIN_S], stations(4.42, JOIN_S, 0.09))]
        s_lead, first = 4.75, rows[0]
        lead = (body_x(s_lead, first[2]) - 0.002, -s_lead, first[2])
        edge = [mk.vlerp(lead, first, i / 6) for i in range(6)] + rows
        under = []
        for x, y, z in edge:
            half = [q for q in half_section_fwd(min(-y, JOIN_S - 1e-6)) if q[0] < x - 1e-3 and q[1] < z + 0.25]
            # the tangent from the edge to the section of the body
            a = max(half, key=lambda q: (z - q[1]) / (x - q[0]))
            under.append([(lerp(a[0], x, i / 6), y, lerp(a[1], z, i / 6) - 0.0015) for i in range(7)])
        m = mk.loft(under, None, closed=False)
        if face_normal(m, len(m.f) // 2)[2] > 0:
            flip(m)
        b, _, _, c = LIP
        side = []
        for i in range(11):
            t = i / 10
            x, z, sh = lerp(b[0], c[0], t), lerp(b[1], c[1], t), lerp(LIP_SHEAR[0], LIP_SHEAR[3], t)
            s = LIP_S + sh
            f = s - lerp(0.26, LIP_S + LIP_SHEAR[3] - s_lead, t)  # its front edge lies on the body
            side.append([(x, -s, z), (min(body_x(f, z), x) - 0.004, -f, z)])
        w = mk.loft(side, None, closed=False)
        if face_normal(w, 5)[1] < 0:
            flip(w)
        m.add(w)
        m.smooth_angle = 34.0
        return m

    two_sides("Intake_Blend", "Exterior", blend_in, keep_normals=True)
    static("Intake_Duct_R", "Engine_Bay", d, keep_normals=True)
    static("Intake_Duct_L", "Engine_Bay", d.mirrored_x(), keep_normals=True)
    # fan: hub and blades; it turns with the low-pressure spool
    c = (0.0, -FAN_S - 0.03, ENG_Z)
    fan = [mk.lathe([(1e-4, 0.30), (0.07, 0.24), (0.13, 0.10), (0.165, 0.0), (0.165, -0.12)], c, (0, 1, 0), 24, "Mat_Steel",
                    hint=(0, 0, 1))]
    for k in range(28):
        a = 2 * math.pi * k / 28
        blade = mk.Mesh("Mat_Steel_Dark")
        for r, tw, ch in ((0.16, 25, 0.075), (0.37, 45, 0.085), (FAN_R - 0.012, 60, 0.095)):
            for sg in (-1, 1):
                dx, dy = sg * ch * math.sin(math.radians(tw)), sg * ch * math.cos(math.radians(tw))
                blade.v.append((r * math.sin(a) + dx * math.cos(a), c[1] - 0.07 + dy, ENG_Z + r * math.cos(a) - dx * math.sin(a)))
        blade.face((0, 1, 3, 2))
        blade.face((2, 3, 5, 4))
        fan.append(blade)
    pivot("Fan", "Engine_Bay", c, merge(fan), keep_normals=True,
          extras={"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin"}})
    static("Fan_Case", "Engine_Bay", mk.disc((0.0, -FAN_S - 0.22, ENG_Z), (0, 1, 0), FAN_R + 0.02, 40, "Mat_Black"), keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Nozzle and afterburner
# ----------------------------------------------------------------------------------------------
def _polar(r, s, deg):
    a = math.radians(deg)
    return (r * math.sin(a), -s, ENG_Z + r * math.cos(a))


def _radial(deg):
    a = math.radians(deg)
    return (math.sin(a), 0.0, math.cos(a))


def build_nozzle():
    s0, s1, s2 = NOZ_S
    r0, r1, r2 = NOZ_R
    o = (0.0, 0.0, ENG_Z)
    parts = [mk.lathe([(r0 - 0.03, -s0 + 0.04), (r0, -s0), (r0 - 0.004, -(s0 + 0.06)), (r1, -s1), (r1 - 0.03, -s1),
                       (r1 - 0.05, -s0 + 0.04)], o, (0, 1, 0), 75, "Mat_Nozzle_Light", hint=(0, 0, 1))]
    # saw-tooth edge of the skin over the nozzle [top view, tail photograph]
    teeth = Mesh("Mat_Paint_Plain")
    for k in range(N_PETALS * 2):
        a, w = 360.0 * k / (2 * N_PETALS), 180.0 / (2 * N_PETALS)
        i = len(teeth.v)
        teeth.v += [_polar(r0 + 0.012, s0 + 0.045, a - w), _polar(r0 + 0.012, s0 + 0.045, a + w), _polar(r0 + 0.004, s0 + 0.135, a)]
        teeth.face((i, i + 1, i + 2))
        if mk.vdot(face_normal(teeth, k), _radial(a)) < 0:
            teeth.f[-1] = tuple(reversed(teeth.f[-1]))
    static("Nozzle_Teeth", "Exterior", teeth, keep_normals=True)
    static("Nozzle_Ring", "Exterior", merge(parts))
    names = []
    for k in range(N_PETALS):
        a = 360.0 * (k + 0.5) / N_PETALS
        lift = 0.005 if k % 2 else 0.0
        half = 180.0 / N_PETALS
        rows = []
        # share of the length, share of the width: the flap ends in a point [tail photograph, engine photograph]
        for t, wd in ((0.0, 1.06), (0.2, 1.10), (0.4, 1.15), (0.6, 1.21), (0.8, 1.28), (0.86, 1.0), (0.93, 0.55), (1.0, 0.06)):
            r = lerp(r1, r2, t) + 0.030 * math.sin(math.pi * min(t, 1.0)) + lift
            rows.append([_polar(r, lerp(s1 - 0.015, s2, t), a + half * wd * u) for u in (-1, -0.5, 0, 0.5, 1)])
        inner = [[_scale_r(p, -0.016) for p in reversed(r)] for r in rows]
        m = outward(mk.loft([p + q for p, q in zip(rows, inner)], "Mat_Nozzle", cap_start=True, cap_end=True))
        # raised centre rib with sloping flanks
        rib = mk.obox(_polar(r1 + 0.010 + lift, s1, a), _polar(lerp(r1, r2, 0.82) + 0.022 + lift, lerp(s1, s2, 0.82), a), 0.070, 0.010,
                      "Mat_Nozzle_Light", up=_radial(a))
        m.add(rib)
        m.smooth_angle = 30.0
        frame = hinge_frame(mk.vcross(AFT, _radial(a)), AFT)  # + rotation opens: the aft end moves outwards
        name = f"Nozzle_Petal_{k + 1:02d}"
        pivot(name, "Exterior", _polar(r1, s1, a), m, hinge_axes=frame, extras={"control": {
            "axis": "X", "unit": "deg", "min": 0.0, "max": NOZ_OPEN_DEG, "rest": 0.0, "kind": "nozzle", "positive": "open"}})
        names.append(name)
    MUST["petals"] = names
    prof = [(0.555 + (0.005 if i % 2 else 0.0), -lerp(11.3, s1 - 0.02, i / 40)) for i in range(41)]
    liner = flip(outward(mk.lathe(prof, o, (0, 1, 0), 48, "Mat_Burnt", hint=(0, 0, 1))))
    liner.f, liner.fm, liner.fuv = liner.f[:-2], liner.fm[:-2], liner.fuv[:-2]
    static("Afterburner_Duct", "Engine_Bay", liner, keep_normals=True)
    fh = [mk.torus((0, -11.75, ENG_Z), (0, 1, 0), r, 0.016, 48, 6, "Mat_Burnt") for r in (0.20, 0.34, 0.47)]
    fh += [mk.tube(_polar(0.15, 11.75, 24 * k), _polar(0.53, 11.75, 24 * k), 0.011, 6, "Mat_Burnt") for k in range(15)]
    fh.append(mk.lathe([(1e-4, -11.80), (0.09, -11.68), (0.18, -11.45), (0.22, -11.32)], o, (0, 1, 0), 24, "Mat_Burnt", hint=(0, 0, 1)))
    fh.append(mk.disc((0, -11.31, ENG_Z), (0, -1, 0), 0.556, 40, "Mat_Steel_Dark"))
    static("Flame_Holder", "Engine_Bay", merge(fh))
    # exhaust plume of the afterburner, shown and stretched by the application
    plume = []
    fo = (0.0, -13.55, ENG_Z)
    for ra, rb, length, mat in ((0.50, 0.07, 5.2, "Mat_Flame_Outer"), (0.33, 0.03, 3.4, "Mat_Flame_Core")):
        pr = [(lerp(ra, rb, (i / 12) ** 1.4) * (1 + 0.08 * math.sin(7 * i / 12)), -length * i / 12) for i in range(13)]
        c = mk.lathe(pr, fo, (0, 1, 0), 28, mat, hint=(0, 0, 1))
        c.f, c.fm, c.fuv = c.f[:-2], c.fm[:-2], c.fuv[:-2]
        plume.append(c)
    node("Afterburner_Flame", "Exterior", origin=fo)
    node("Afterburner_Flame_Mesh", "Afterburner_Flame", "mesh", origin=fo, mesh=merge(plume), hidden=True, lod=False, keep_normals=True)


def _scale_r(p, d):
    r = math.hypot(p[0], p[2] - ENG_Z)
    k = (r + d) / r
    return (p[0] * k, p[1], ENG_Z + (p[2] - ENG_Z) * k)


# ----------------------------------------------------------------------------------------------
# Wing
# ----------------------------------------------------------------------------------------------
def gross_wing_area():
    """Trapezoid carried through the fuselage to the centreline, tip to tip (the published area's
    definition; the exposed panels are measured from the meshes)."""
    ct = WING_TE0 - WING_LE0 + (WING_TE_SLOPE - WING_LE_SLOPE) * WING_X1
    return WING_X1 * (WING_TE0 - WING_LE0 + ct)


def reference_mac():
    """Mean aerodynamic chord of that trapezoid and the station of its leading edge."""
    c0 = WING_TE0 - WING_LE0
    k = (c0 + (WING_TE_SLOPE - WING_LE_SLOPE) * WING_X1) / c0
    y = WING_X1 / 3 * (1 + 2 * k) / (1 + k)
    return 2 / 3 * c0 * (1 + k + k * k) / (1 + k), WING_LE0 + WING_LE_SLOPE * y


def _yt(c):
    c = min(max(c, 0.0), 1.0) ** AF_WARP
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3
                - 0.1036 * c ** 4)



def wing_le(x):
    x = abs(x)
    return mk.interp(x, LERX) if x < LERX[-1][0] else WING_LE0 + WING_LE_SLOPE * x


def wing_te(x):
    # inboard of the flap the edge runs straight across into the body side
    return WING_TE0 + WING_TE_SLOPE * max(abs(x), FLAP_X[0])


def tip_k(d, r):
    """Thickness factor at the distance d from a tip that closes over the length r (half ellipse)."""
    return 1.0 if d >= r else math.sqrt(max(1.0 - ((r - d) / r) ** 2, 0.0))


WING_TIP_R = 0.045


def wing_pt(x, c, upper, dz=0.0):
    le, te = wing_le(x), wing_te(x)
    chord = te - le
    t = min(max((abs(x) - 2.2) / (WING_X1 - 2.2), 0.0), 1.0)
    tc = lerp(TC_ROOT, TC_TIP, t) * min(1.0, 4.65 / chord)  # the root extension adds chord, not thickness
    k = tip_k(WING_X1 - abs(x), WING_TIP_R)
    zc = WING_Z + 0.05 * abs(x) / WING_X1 + AF_CAMBER * chord * 4 * c * (1 - c)  # [front view: 5 cm higher at the tip]
    zt = (tc * _yt(c) * chord + 0.0014) * k
    return (x, -(le + c * chord), zc + (zt if upper else -zt) + dz)


def wing_z(x, s, upper=True, dz=0.0):
    le = wing_le(x)
    return wing_pt(x, min(max((s - le) / (wing_te(x) - le), 0.0), 1.0), upper, dz)[2]


def _c_line(x, line):
    (xa, sa), (xb, sb) = line
    s = lerp(sa, sb, (abs(x) - xa) / (xb - xa))
    le = wing_le(x)
    return (s - le) / (wing_te(x) - le)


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
        m = skin(right.copy(), flat) if painted else right.copy()
        if sx < 0:
            m = left_of(m)
        h = mk.vsub(pb, pa)
        if (mk.vcross(h, t)[2] > 0):  # + moves the free edge down
            h = mk.vmul(h, -1.0)
        pivot(f"{name}_{side}", "Exterior", pa, m, hinge_axes=hinge_frame(h, t))
        CONTROLS.append(dict(node=f"{name}_{side}", kind=kind, surface=f"{surface}_{side}",
                             positive=positive, min_deg=lo, max_deg=hi, hinge=(pa, pb),
                             command_sign=sign_r if sx > 0 else sign_l))

TIP_XS = [WING_X1 - WING_TIP_R * (1 - math.sin(math.radians(a))) for a in (0, 25, 45, 60, 72, 82, 90)]


def build_wing():
    g = GAP
    lx0, lx1 = LEF_X
    fx0, fx1 = FLAP_X
    fixed = [WING_X0, 1.70, 1.79, fx0 - g, fx0 + g, 1.90, 2.02, 2.13, 2.22, lx0 - g, lx0 + g, fx1 - g, fx1 + g]
    cuts = with_fixed(fixed, stations(2.5, 4.6, 0.24) + [4.95, 5.15, 5.25]) + TIP_XS
    cuts = sorted(set(round(c, 5) for c in cuts))
    rings = []
    for x in cuts:
        c0 = _c_line(x, LEF_H) + g * 0.25 if lx0 < x < WING_X1 + 1 else 0.0
        c1 = _c_line(x, FLAP_H) - g * 0.25 if fx0 < x < fx1 else 1.0
        rings.append(_wing_ring(x, c0, c1))
    w = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
    w.smooth_angle = 28.0
    static("Wing_R", "Exterior", skin(w.copy()))
    static("Wing_L", "Exterior", skin(w.mirrored_x()))

    xs = stations(lx0 + 2 * g, WING_X1 - WING_TIP_R, 0.24) + TIP_XS[1:]  # the flap runs out to the tip [top view]
    lef = outward(mk.loft([_wing_ring(x, 0.0, _c_line(x, LEF_H) - g * 0.25) for x in xs], None, cap_start=True, cap_end=True))
    lef.smooth_angle = 28.0
    _pivot_pair("LEF", lef, _hinge(LEF_H, xs[0], WING_X1 - 2 * WING_TIP_R), "leading_edge_flap", -3.0, 35.0, "Wing",
                "leading_edge_down", fwd=True)
    xs = stations(fx0 + 2 * g, fx1 - 2 * g, 0.24)
    fl = outward(mk.loft([_wing_ring(x, _c_line(x, FLAP_H) + g * 0.25, 1.0, True) for x in xs], None, cap_start=True, cap_end=True))
    fl.smooth_angle = 28.0
    _pivot_pair("Flaperon", fl, _hinge(FLAP_H, xs[0], xs[-1]), "flaperon", -30.0, 30.0, "Wing", "trailing_edge_down",
                sign_l=-1.0, sign_r=1.0)

    # fairing under the wing root that houses the main wheel [front view, side view, belly photograph]
    sts = with_fixed([7.15, 12.05, *MAIN_BAY], stations(7.15, 12.05, 0.12))
    rows = []
    for s in sts:
        d = math.sqrt(max(blend(s, 7.15, 8.45), 0.0)) * (1 - blend(s, 10.2, 12.05)) ** 0.8
        xo = lerp(1.80, 2.36, blend(s, 7.3, 8.5)) - 0.45 * blend(s, 10.4, 12.05)
        zi = lerp(-0.02, -0.515, d)
        # start on the side of the centre body, end under the wing
        x_in = body_x(max(s, JOIN_S), zi) - 0.012
        zo = wing_z(min(xo, 2.9), s, False) + 0.012
        mid = [(lerp(x_in, xo, u), lerp(zi, zo, u) + d * b) for u, b in ((0.30, -0.030), (0.62, -0.095), (0.86, -0.110))]
        ctrl = [(x_in, zi)] + mid + [(xo, zo)]
        dense = []
        for i in range(len(ctrl) - 1):  # Catmull-Rom through the control points
            p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
            for q in range(8):
                t = q / 8
                dense.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                          + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
        dense.append(ctrl[-1])
        rows.append([(x, -s, z) for x, z in [dense[0]] + resample(dense, 16)])
    def fairing_z(s, x):
        i = max(k for k, v in enumerate(sts[:-1]) if v <= s + 1e-9)
        t = (s - sts[i]) / (sts[i + 1] - sts[i])
        zs = [pchip(x, [(q[0], q[2]) for q in rows[k]]) for k in (i, i + 1)]
        return lerp(*zs, t)

    MUST["fairing_z"] = fairing_z
    m = mk.loft(rows, None, closed=False)
    if face_normal(m, 5)[2] > 0:
        flip(m)
    nseg = 16
    keep, inner, outer = [], [], []
    for i, f in enumerate(m.f):
        r, j = divmod(i, nseg)
        s = (sts[r] + sts[r + 1]) / 2
        if MAIN_BAY[0] < s < MAIN_BAY[1] and j < 15:
            (inner if j < 6 else outer).append(f)
        else:
            keep.append(f)
    fa = from_faces(m.v, keep)
    fa.smooth_angle = 34.0
    two_sides("Wheel_Fairing", "Exterior", lambda: fa, keep_normals=True)
    MUST["shells"]["Main_Inner"], MUST["shells"]["Main_Outer"] = from_faces(m.v, inner), from_faces(m.v, outer)

    for side, sx, mat in (("R", 1.0, "Mat_Lamp_Green"), ("L", -1.0, "Mat_Lamp_Red")):
        s = 10.72  # navigation light in the tip [top view]
        z = WING_Z + 0.052
        static(f"Nav_Light_{side}", "Exterior", mk.sphere((sx * (WING_X1 - 0.022), -s, z), 0.12, 14, 8, mat, scale=(0.23, 1.0, 0.24)))


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
STAB_TIP_R = 0.035


def stab_half(x, s):
    """Half thickness of the tailplane at x, station s."""
    le, te = STAB_LE0 + STAB_LE_SLOPE * x, STAB_TE0 + STAB_TE_SLOPE * x
    t = (x - STAB_X[0]) / (STAB_X[1] - STAB_X[0])
    return (lerp(*STAB_TC, max(t, 0.0)) * _yt((s - le) / (te - le)) * (te - le) + 0.0012) * tip_k(STAB_X[1] - x, STAB_TIP_R)


def build_tail():
    xs = stations(STAB_X[0], STAB_X[1] - STAB_TIP_R, 0.22) + [STAB_X[1] - STAB_TIP_R * (1 - math.sin(math.radians(a)))
                                                            for a in (25, 45, 60, 72, 82, 90)]
    rings = []
    for x in xs:
        le, te = STAB_LE0 + STAB_LE_SLOPE * x, STAB_TE0 + STAB_TE_SLOPE * x
        ss = [le + c * (te - le) for c in _cs(0.0, 1.0, 17)]
        rings.append([(x, -s, STAB_Z + stab_half(x, s)) for s in ss] + [(x, -s, STAB_Z - stab_half(x, s)) for s in reversed(ss)])
    m = outward(mk.loft(rings, None, cap_start=True, cap_end=True))
    # the part behind the boom moves with the tailplane: blunt in front, sharp at the trailing edge [top view]
    (xa, sa), (xb, sb) = STAB_IN
    rings = []
    for x in [xa, 0.87, 0.905, 0.94, 0.98, 1.10, 1.25, 1.40, 1.55, xb, STAB_X[0] + 0.002]:
        f = lerp(sa, sb, min((x - xa) / (xb - xa), 1.0)) + 0.012
        te = STAB_TE0 + STAB_TE_SLOPE * x if x >= 0.98 else lerp(sa + 0.05, STAB_TE0 + STAB_TE_SLOPE * 0.98, (x - xa) / (0.98 - xa))
        u = (x - xa) / (STAB_X[0] - xa)
        up, lo = [], []
        for c in (0.0, 0.006, 0.02, 0.05, 0.12, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0):
            s = f + c * (te - f)
            te_l = STAB_TE0 + STAB_TE_SLOPE * max(x, 0.98)
            blunt = 0.088 * max((te_l - s) / (te_l - f), 0.0) ** 0.9 + 0.0012
            h = lerp(blunt, stab_half(max(x, STAB_X[0]), min(s, te_l)), u ** 2)
            h *= (0.80, 0.93, 0.985, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0)[len(up)]
            up.append((x, -s, STAB_Z + h))
            lo.append((x, -s, STAB_Z - h))
        rings.append(up + lo[::-1])
    m.add(outward(mk.loft(rings, None, cap_start=True, cap_end=True)))
    m.smooth_angle = 28.0
    for side, sx in (("R", 1.0), ("L", -1.0)):
        pa, pb = (sx * 1.20, -STAB_PIVOT_S, STAB_Z), (sx * 2.90, -STAB_PIVOT_S, STAB_Z)
        mm = skin(m.copy()) if sx > 0 else left_of(skin(m.copy()))
        h = mk.vsub(pb, pa)
        if mk.vcross(h, AFT)[2] > 0:
            h = mk.vmul(h, -1.0)
        pivot(f"Stab_H_{side}", "Exterior", pa, mm, hinge_axes=hinge_frame(h, AFT))
        CONTROLS.append(dict(node=f"Stab_H_{side}", kind="elevator", surface=f"Stab_H_{side}", positive="trailing_edge_down",
                             min_deg=-30.0, max_deg=20.0, hinge=(pa, pb), command_sign=1.0))

    # canted fins: sections lie in horizontal planes, thickness is measured across the cant
    cant = math.atan(FIN_CANT)

    def fin_x(z):
        return FIN_X0 + (z - FIN_Z0) * FIN_CANT

    def fin_le(z):
        return FIN_LE[0] + (z - FIN_Z0) * FIN_LE[1]

    def fin_te(z):
        return FIN_TE[0] + (z - FIN_Z0) * FIN_TE[1]

    def rud_h(z):
        (s0, z0), (s1, z1) = RUD_H
        return s0 + (s1 - s0) * (z - z0) / (z1 - z0)

    def fin_ring(z, c0=None, c1=None):
        le, chord = fin_le(z), fin_te(z) - fin_le(z)
        cs = _cs((c0 - le) / chord if c0 else 0.0, (c1 - le) / chord if c1 else 1.0, 17)
        tc = lerp(*FIN_TC, (z - FIN_Z[0]) / (FIN_Z[1] - FIN_Z[0]))
        k = tip_k(FIN_Z[1] - z, 0.035)
        out, inn = [], []
        for c in cs:
            h = (tc * _yt(c) * chord + 0.0012) * k
            out.append((fin_x(z) + h * math.cos(cant), -(le + c * chord), z - h * math.sin(cant)))
            inn.append((fin_x(z) - h * math.cos(cant), -(le + c * chord), z + h * math.sin(cant)))
        return out + inn[::-1]

    MUST["fin"] = (fin_x, fin_le, fin_te, cant)
    g = 0.005
    tips = [FIN_Z[1] - 0.035 * (1 - math.sin(math.radians(a))) for a in (0, 25, 45, 60, 75, 90)]

    def paint(m):
        """Markings on the outer face only; the inner face is plain [photographs]."""
        for i in range(len(m.f)):
            if face_normal(m, i)[0] < 0.2:
                m.fm[i] = "Mat_Paint_Fin"
        return skin(m, "side")

    r = [fin_ring(z) for z in (FIN_Z[0], 0.30, RUD_Z[0] - 0.012)]
    r += [fin_ring(z, None, rud_h(z) - g) for z in stations(RUD_Z[0] - 0.010, tips[0], 0.22) + tips[1:]]
    fin = outward(mk.loft(r, None, cap_start=True, cap_end=True))
    fin.smooth_angle = 28.0
    rr = [fin_ring(z, rud_h(z) + g) for z in stations(RUD_Z[0], tips[0], 0.22) + tips[1:]]
    rud = mk.weld(outward(mk.loft(rr, None, cap_start=True)))
    rud.smooth_angle = 33.0
    paint(fin)
    paint(rud)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        static(f"Stab_V_{side}", "Exterior", fin if sx > 0 else left_of(fin))
        pa, pb = ((sx * fin_x(z), -rud_h(z), z) for z in (RUD_Z[0], tips[0] - 0.02))
        h = mk.vsub(pb, pa)
        if mk.vcross(h, AFT)[0] > 0:  # + rotation: trailing edge to the left
            h = mk.vmul(h, -1.0)
        pivot(f"Rudder_{side}", "Exterior", pa, rud if sx > 0 else left_of(rud), hinge_axes=hinge_frame(h, AFT))
        CONTROLS.append(dict(node=f"Rudder_{side}", kind="rudder", surface=f"Stab_V_{side}", positive="trailing_edge_left",
                             min_deg=-30.0, max_deg=30.0, hinge=(pa, pb), command_sign=1.0))

    # root fairing: a low fillet between boom and fin [front view, tail photograph]
    def fillet():
        rows = []
        for s in stations(11.35, 14.02, 0.12):
            w = 0.16 * math.sqrt(max(math.sin(math.pi * min(max((s - 11.30) / 2.80, 0.0), 1.0)), 0.0)) + 0.01
            zb = body_z(min(s, BODY_END), 1.40) - 0.05
            zt = zb + 0.06 + 0.75 * w
            rows.append([(1.40 + 0.06 + w * math.cos(math.pi * k / 10) * (1 - 0.55 * math.sin(math.pi * k / 10)), -s,
                          zb + (zt - zb) * max(math.sin(math.pi * k / 10), 0.0)) for k in range(11)])
        f = outward(mk.loft(rows, None, cap_start=True, cap_end=True))
        f.smooth_angle = 45.0
        return f

    two_sides("Fin_Fillet", "Exterior", fillet)


# ----------------------------------------------------------------------------------------------
# Canopy: one piece, hinged in front, with the bow inside the glass [photographs]
# ----------------------------------------------------------------------------------------------
def canopy_ring(s, n=28, off=0.0):
    xs, zs, zt = pchip(s, SILL_X), pchip(s, SILL_Z), pchip(s, CAN_TOP)
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        c, sn = math.cos(a), max(math.sin(a), 0.0)
        out.append((max(xs + off, 0.0) * math.copysign(abs(c) ** (2 / 1.86), c), -s, zs + max(zt + off - zs, 0.001) * sn ** (2 / 1.86)))
    return out


def build_canopy():
    sts = [1.952, 1.965, 1.99, 2.03, 2.08, 2.14, 2.22] + stations(2.32, 4.52, 0.11) + [4.60, 4.68, 4.75, 4.80, 4.83, 4.848]
    glass = mk.loft([canopy_ring(s) for s in sts], "Mat_Glass", closed=False)
    i = next(i for i in range(len(glass.f)) if abs(face_normal(glass, i)[2]) > 0.9)
    if face_normal(glass, i)[2] < 0:
        flip(glass)
    glass.smooth_angle = 60.0
    hinge = P(0.0, CAN_S[0], pchip(CAN_S[0], SILL_Z) - 0.03)
    frame = []
    for sx in (-1, 1):  # edge band along the sill, outside and inside
        rows = []
        for s in with_fixed([1.97, 4.83], stations(2.02, 4.80, 0.10)):
            x, z = pchip(s, SILL_X), pchip(s, SILL_Z)
            arc = canopy_ring(s)
            q = arc[2]
            if s > 4.6 or s < 2.1:
                q = arc[1]
            rows.append([(sx * (x + 0.007), -s, z - 0.006), (sx * (abs(q[0]) + 0.006), -s, q[2] + 0.004),
                         (sx * max(abs(q[0]) - 0.014, 0.0), -s, q[2]), (sx * max(x - 0.022, 0.0), -s, z - 0.006)])
        r = outward(mk.loft(rows, "Mat_Canopy_Frame", cap_start=True, cap_end=True))
        r.smooth_angle = 30.0
        frame.append(r)
    sb = 2.98  # windscreen bow
    a, b = canopy_ring(sb - 0.030, off=-0.006), canopy_ring(sb + 0.030, off=-0.006)
    c, d = canopy_ring(sb + 0.030, off=-0.045), canopy_ring(sb - 0.030, off=-0.045)
    bow = mk.loft([a, b, c, d, a], "Mat_Panel_Black", closed=False)
    bow.smooth_angle = 35.0
    frame.append(bow)
    pivot("Canopy", "Exterior", hinge, glass, hinge_axes=((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)), keep_normals=True,
          extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": 40.0, "rest": 0.0, "kind": "canopy", "positive": "open"}})
    node("Canopy_Frame", "Canopy", "mesh", origin=hinge, mesh=merge(frame))


# ----------------------------------------------------------------------------------------------
# Undercarriage: nose leg folds forward, main legs swing forward while the wheel turns flat [photographs]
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

def _axis_angle(rot):
    """Axis and angle in degrees of a rotation given by its three image vectors (columns)."""
    tr = rot[0][0] + rot[1][1] + rot[2][2]
    ang = math.acos(min(max((tr - 1) / 2, -1.0), 1.0))
    ax = (rot[1][2] - rot[2][1], rot[2][0] - rot[0][2], rot[0][1] - rot[1][0])
    return mk.vnorm(ax), math.degrees(ang)


def _frame(d, n):
    a = mk.vnorm(d)
    b = mk.vnorm(mk.vsub(n, mk.vmul(a, mk.vdot(n, a))))
    return a, b, mk.vcross(a, b)


def _turn(d0, n0, d1, n1):
    """Rotation that takes direction d0 to d1 and, as well as possible, n0 to n1."""
    f0, f1 = _frame(d0, n0), _frame(d1, n1)
    cols = []
    for e in IDENT:
        k = [mk.vdot(e, v) for v in f0]
        cols.append(tuple(sum(k[i] * f1[i][c] for i in range(3)) for c in range(3)))
    return _axis_angle(cols)


def build_gear():
    W = "Mat_Gear_White"
    hp = P(*MAIN_HINGE)
    wx = TRACK / 2
    ax = P(wx, MAIN_S, CONTACT_Z + MAIN_R)
    knee = P(1.935, MAIN_S - 0.01, CONTACT_Z + MAIN_R + 0.03)
    mid = mk.vlerp(hp, knee, 0.60)
    leg = merge([
        mk.tube(mk.vadd(hp, (-0.16, 0.0, 0)), mk.vadd(hp, (0.16, 0.0, 0)), 0.085, 18, W),
        mk.tube(hp, mid, 0.078, 22, W, r1=0.066),
        mk.tube(mid, mk.vlerp(hp, knee, 0.66), 0.072, 22, W),
        mk.tube(mk.vlerp(hp, knee, 0.55), mk.vlerp(hp, knee, 0.90), 0.056, 18, "Mat_Chrome"),
        mk.tube(mk.vlerp(hp, knee, 0.88), mk.vadd(knee, (0, 0, -0.09)), 0.078, 18, W),
        mk.tube(mk.vadd(knee, (-0.09, 0, -0.03)), mk.vadd(ax, (0.11, 0, 0)), 0.048, 16, "Mat_Steel"),
        # torque links ahead of the oleo [rollout photograph]
        mk.obox(mk.vadd(mk.vlerp(hp, knee, 0.60), (0, 0.10, 0)), mk.vadd(mk.vlerp(hp, knee, 0.76), (0, 0.24, 0)), 0.07, 0.030, W, up=(0, 1, 0)),
        mk.obox(mk.vadd(mk.vlerp(hp, knee, 0.76), (0, 0.24, 0)), mk.vadd(mk.vlerp(hp, knee, 0.95), (0, 0.08, 0)), 0.07, 0.030, W, up=(0, 1, 0)),
        mk.tube(mk.vadd(ax, (-0.165, 0, 0)), mk.vadd(ax, (-0.080, 0, 0)), 0.200, 30, "Mat_Steel_Dark"),  # brake housing
        mk.polytube([mk.vadd(hp, (0.03, -0.10, -0.10)), mk.vadd(mk.vlerp(hp, knee, 0.5), (0.02, -0.10, 0)),
                     mk.vadd(knee, (0.02, -0.09, 0.10)), mk.vadd(ax, (-0.13, -0.10, 0.10))], 0.011, 6, "Mat_Black"),
        mk.polytube([mk.vadd(hp, (-0.04, -0.10, -0.10)), mk.vadd(mk.vlerp(hp, knee, 0.5), (-0.03, -0.10, 0)),
                     mk.vadd(knee, (-0.03, -0.08, 0.12))], 0.008, 6, "Mat_Steel"),
        # drag brace and side brace
        mk.tube(P(1.62, 9.90, -0.10), mk.vlerp(hp, knee, 0.42), 0.040, 14, W),
        mk.tube(P(1.86, 9.30, -0.12), mk.vlerp(hp, knee, 0.50), 0.036, 14, W),
        mk.tube(P(1.86, 9.30, -0.12), mk.vlerp(P(1.86, 9.30, -0.12), mk.vlerp(hp, knee, 0.50), 0.55), 0.050, 14, W),
    ])
    leg.smooth_angle = 35.0
    # the wheel lies flat in its bay, a little higher outboard, as the fairing over it does
    axis, ang = _turn(mk.vsub(ax, hp), (1.0, 0.0, 0.0), mk.vsub(P(*MAIN_STOWED), hp), (0.40, 0.0, -1.0))
    MUST["main_retract_deg"] = ang
    wheel = _wheel(ax, MAIN_R, MAIN_W)
    for side, sx in (("R", 1.0), ("L", -1.0)):
        o = (sx * hp[0], hp[1], hp[2])
        h = axis if sx > 0 else (axis[0], -axis[1], -axis[2])  # mirror image of a rotation axis
        pivot(f"Gear_Main_{side}", "Exterior", o, leg if sx > 0 else leg.mirrored_x(), hinge_axes=_axis_frame(h),
              extras={"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3), "rest": 0.0, "kind": "gear_retraction",
                                  "positive": "retract", "retracted_deg": round(ang, 3)}})
        wo = (sx * ax[0], ax[1], ax[2])
        pivot(f"Wheel_Main_{side}", f"Gear_Main_{side}", wo, wheel if sx > 0 else wheel.mirrored_x(), hinge_axes=IDENT,
              extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        point(f"Pt_Gear_Contact_Main_{side}", (sx * wx, -MAIN_S, CONTACT_Z),
              extras={"gear": {"radius_m": MAIN_R, "strut_travel_m": MAIN_TRAVEL, "spring_axis": "+Y"}})

    hn = P(*NOSE_HINGE)
    an = P(0.0, NOSE_S, CONTACT_Z + NOSE_R)
    fork = P(0.0, NOSE_S + 0.01, CONTACT_Z + 2 * NOSE_R + 0.10)
    lamp = mk.vadd(mk.vlerp(hn, fork, 0.50), (0.0, 0.0, 0.0))
    nl = merge([
        mk.tube(P(-0.22, NOSE_HINGE[1], NOSE_HINGE[2]), P(0.22, NOSE_HINGE[1], NOSE_HINGE[2]), 0.055, 16, W),
        mk.tube(hn, mk.vlerp(hn, fork, 0.70), 0.072, 20, W),
        mk.tube(mk.vlerp(hn, fork, 0.66), mk.vlerp(hn, fork, 0.78), 0.098, 22, W),  # steering unit
        mk.obox(mk.vlerp(hn, fork, 0.42), P(0.0, 3.55, -0.36), 0.09, 0.06, W),  # drag brace, forward
        mk.tube(P(-0.17, 4.05, -0.34), mk.vlerp(hn, fork, 0.40), 0.026, 12, W),
        mk.tube(P(0.17, 4.05, -0.34), mk.vlerp(hn, fork, 0.40), 0.026, 12, W),
        mk.polytube([mk.vadd(hn, (0.04, -0.07, -0.05)), mk.vadd(mk.vlerp(hn, fork, 0.5), (0.08, -0.03, 0)), mk.vadd(fork, (0.07, -0.03, 0.08))],
                    0.009, 6, "Mat_Black"),
        mk.tube(mk.vadd(lamp, (0, 0.05, 0)), mk.vadd(lamp, (0, 0.115, 0)), 0.068, 18, W),  # landing light [rollout photograph]
        mk.disc(mk.vadd(lamp, (0, 0.116, 0)), (0, 1, 0), 0.060, 18, "Mat_Lamp_White"),
    ])
    nl.smooth_angle = 35.0
    lower = merge([
        mk.tube(mk.vlerp(hn, fork, 0.74), fork, 0.046, 16, "Mat_Chrome"),
        mk.obox(mk.vadd(fork, (0.05, 0, 0)), mk.vadd(fork, (-0.17, 0.0, -0.01)), 0.09, 0.08, W, up=(0, 0, 1)),
        mk.obox(mk.vadd(fork, (-0.155, 0.0, 0.02)), mk.vadd(an, (-0.155, 0, -0.04)), 0.055, 0.085, W, up=(0, 1, 0)),
        mk.tube(mk.vadd(an, (-0.185, 0, 0)), mk.vadd(an, (0.07, 0, 0)), 0.032, 14, "Mat_Steel"),
        mk.obox(mk.vadd(mk.vlerp(hn, fork, 0.78), (0, -0.09, 0)), mk.vadd(mk.vlerp(hn, fork, 0.89), (0, -0.19, 0)), 0.055, 0.022, W, up=(0, 1, 0)),
        mk.obox(mk.vadd(mk.vlerp(hn, fork, 0.89), (0, -0.19, 0)), mk.vadd(fork, (0, -0.05, 0.02)), 0.055, 0.022, W, up=(0, 1, 0)),
    ])
    lower.smooth_angle = 35.0
    d0 = mk.vsub(an, hn)
    z1 = NOSE_STOWED_Z - NOSE_HINGE[2]
    axis, ang = _swing(hn, d0, (0.0, math.sqrt(mk.vdot(d0, d0) - z1 * z1), z1))
    MUST["nose_retract_deg"] = ang
    pivot("Gear_Nose", "Exterior", hn, nl, hinge_axes=_axis_frame(axis), extras={"control": {
        "axis": "X", "unit": "deg", "min": 0.0, "max": round(ang, 3), "rest": 0.0, "kind": "gear_retraction", "positive": "retract",
        "retracted_deg": round(ang, 3)}})
    # steered part: + rotation about the leg's axis (upwards) turns the wheel to the left
    pivot("Nose_Steer", "Gear_Nose", mk.vlerp(hn, fork, 0.74), lower, hinge_axes=_axis_frame(mk.vsub(hn, fork)),
          extras={"control": {"axis": "X", "unit": "deg", "min": -NOSE_STEER_DEG, "max": NOSE_STEER_DEG, "rest": 0.0, "kind": "steering",
                              "positive": "wheel_left"}})
    pivot("Wheel_Nose", "Nose_Steer", an, _wheel(an, NOSE_R, NOSE_W, holes=8), hinge_axes=IDENT,
          extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
    point("Pt_Gear_Contact_Nose", (0.0, -NOSE_S, CONTACT_Z),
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

def _door(name, shell, sx, bay, outer, thick, deg, gear, saw=0.0):
    """Door cut out of a skin (right-hand shell), hinged along its inboard or outboard edge."""
    m = _shell(shell, thick, "Mat_Gear_White")

    def edge(s):
        # the bay's end may fall between stations: take the ring nearest to it
        near = min((abs(-p[1] - s) for p in m.v))
        ps = [p for p in m.v if abs(abs(-p[1] - s) - near) < 1e-6]
        return (max if outer else min)(ps, key=lambda p: abs(p[0]))

    pa, pb = ((sx * p[0], p[1], p[2]) for p in (edge(bay[0]), edge(bay[1])))
    h = mk.vsub(pb, pa)
    t = (-sx if outer else sx, 0.0, 0.0)
    if mk.vcross(h, t)[2] > 0:  # + opens: the free edge swings down
        h = mk.vmul(h, -1.0)
    # stiffeners on the inner face [gear photographs]
    xs = [abs(p[0]) for p in m.v]
    lo, hi = min(xs), max(xs)
    ribs = []
    for s in stations(bay[0] + 0.15, bay[1] - 0.15, 0.45):
        near = min((abs(-p[1] - s) for p in shell.v))
        ps = sorted({(round(abs(p[0]), 4), p[2], p[1]) for p in shell.v if abs(abs(-p[1] - s) - near) < 1e-6})
        ps = [p for p in ps if lo + 0.04 < p[0] < hi - 0.04]
        if len(ps) > 2:
            ribs.append(mk.polytube([(p[0], p[2], p[1] + thick + 0.012) for p in ps], 0.013, 5, "Mat_Gear_White"))
    mm = skin(m)
    if ribs:
        mm.add(merge(ribs))
    if sx < 0:
        mm = left_of(mm)
    pivot(name, "Exterior", pa, mm, hinge_axes=hinge_frame(h, t), extras=_door_extras(deg))
    DOORS.append((name, deg))


def build_doors():
    sh = MUST["shells"]
    for side, sx in (("R", 1.0), ("L", -1.0)):
        _door(f"Gear_Door_Nose_{side}", sh["Nose_R"], sx, NOSE_BAY, True, 0.018, 82.0, True)
        _door(f"Gear_Door_Main_{side}", sh["Main_Outer"], sx, MAIN_BAY, True, 0.022, 88.0, True)
        _door(f"Gear_Door_Main_Inner_{side}", sh["Main_Inner"], sx, MAIN_BAY, False, 0.022, 70.0, True)
        _door(f"Bay_Door_Inner_{side}", sh["Inner_R"], sx, WEAPON_BAY, False, 0.030, 85.0, False)
        _door(f"Bay_Door_Outer_{side}", sh["Outer_R"], sx, WEAPON_BAY, True, 0.030, 80.0, False)


def _door_extras(deg):
    return {"control": {"axis": "X", "unit": "deg", "min": 0.0, "max": deg, "rest": 0.0, "kind": "door",
                        "positive": "open"}}


def _well(x0, x1, s0, s1, ztop, skin_z):
    """Open-bottomed box seen from below; faces wound inwards. Its walls end just inside the skin,
    whose height is skin_z(s, x)."""
    loop = [(lerp(x0, x1, i / 12), s0) for i in range(12)] + [(x1, lerp(s0, s1, i / 16)) for i in range(16)]
    loop += [(lerp(x1, x0, i / 12), s1) for i in range(12)] + [(x0, lerp(s1, s0, i / 16)) for i in range(16)]
    n = len(loop)
    m = Mesh("Mat_Gear_White")
    m.v = [(x, -s, ztop) for x, s in loop] + [(x, -s, min(skin_z(s, x) + 0.030, ztop)) for x, s in loop]
    m.face(tuple(range(n)))
    for i in range(n):
        j = (i + 1) % n
        if min(m.v[i][2] - m.v[i + n][2], m.v[j][2] - m.v[j + n][2]) > 1e-6:
            m.face((i, j, j + n, i + n))
    c = ((x0 + x1) / 2, -(s0 + s1) / 2, min(p[2] for p in m.v) / 2 + ztop / 2)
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
        w = _well(1.405, 2.13, MAIN_BAY[0] + 0.01, MAIN_BAY[1] - 0.01, 0.045, MUST["fairing_z"])
        d = [mk.polytube([P(1.50 + 0.05 * k, 8.15, 0.015), P(1.52 + 0.05 * k, 9.2, 0.015), P(1.50 + 0.05 * k, 10.3, 0.015)], 0.011, 6, m_)
             for k, m_ in enumerate((W, "Mat_Steel", "Mat_Steel", "Mat_Black"))]
        d += [mk.box(P(1.765, s, 0.025), (0.70, 0.03, 0.04), W) for s in (8.4, 8.9, 9.4, 9.9)]
        g = merge([w] + d)
        parts.append(g if sx > 0 else g.mirrored_x())
    static("Gear_Well_Main_R", "Gear_Wells", parts[0], keep_normals=True)
    static("Gear_Well_Main_L", "Gear_Wells", parts[1], keep_normals=True)
    n = _well(-NOSE_DOOR_X + 0.004, NOSE_DOOR_X - 0.004, NOSE_BAY[0] + 0.01, NOSE_BAY[1] - 0.01, -0.005, lambda s, x: body_z(s, x, False))
    n = merge([n] + [mk.box(P(0.0, s, -0.02), (0.55, 0.025, 0.03), W) for s in (2.7, 3.0, 3.3, 3.6, 3.9)]
              + [mk.polytube([P(0.24, 2.5, -0.06), P(0.25, 3.4, -0.06), P(0.22, 4.3, -0.06)], 0.010, 6, "Mat_Steel")])
    static("Gear_Well_Nose", "Gear_Wells", n, keep_normals=True)
    # weapon bays: empty, with their frames and lines [belly photograph]
    s0, s1 = WEAPON_BAY
    w = _well(BAY_X[0] + 0.004, 1.30, s0 + 0.01, s1 - 0.01, -0.475, lambda s, x: body_z(s, x, False))
    d = [mk.box(P(0.77, s, -0.495), (1.04, 0.04, 0.05), W) for s in stations(6.7, 10.0, 0.55)]
    d += [mk.polytube([P(x, 6.4, -0.52), P(x + 0.03, 8.0, -0.515), P(x, 10.3, -0.52)], r, 6, m_)
          for x, r, m_ in ((0.34, 0.016, W), (0.42, 0.010, "Mat_Steel"), (1.12, 0.014, "Mat_Black"), (1.19, 0.010, "Mat_Steel"))]
    d.append(mk.box(P(0.72, 8.3, -0.525), (0.14, 2.6, 0.06), "Mat_Steel_Dark"))  # ejector rack
    g = merge([w] + d)
    static("Weapon_Bay_R", "Gear_Wells", g, keep_normals=True)
    static("Weapon_Bay_L", "Gear_Wells", g.mirrored_x(), keep_normals=True)


# ----------------------------------------------------------------------------------------------
# Small exterior parts
# ----------------------------------------------------------------------------------------------
def blister(s0, s1, x, hw, height, sink=0.03, peak=0.40, skew=1.0):
    """Flat teardrop on the upper surface; x is the offset of its axis."""
    rows = []
    for s in stations(s0, s1, (s1 - s0) / 16):
        t = min(max((s - s0) / (s1 - s0), 0.0), 1.0)
        u = t / peak * 0.5 if t < peak else 0.5 + (t - peak) / (1 - peak) * 0.5
        k = max(math.sin(math.pi * u), 0.0) ** skew + 0.002
        rows.append([])
        for i in range(13):
            a = math.pi * i / 12
            px = x + hw * k * math.cos(a)
            z = body_z(s, px) - sink
            rows[-1].append((px, -s, z + (sink + height * k) * max(math.sin(a), 0.0) ** 0.8))
    m = outward(mk.loft(rows, None, cap_start=True, cap_end=True))
    m.smooth_angle = 45.0
    return m


def build_details():
    # electro-optical sensor window under the nose: flat facets that meet in a keel [nose photographs]
    z0 = -0.665
    v = [P(0.0, 1.17, pchip(1.17, ZB) + 0.015), P(0.0, 1.42, -0.600), P(0.0, 1.66, z0), P(0.0, 1.98, pchip(1.98, ZB) - 0.008)]
    for s, x in ((1.34, 0.165), (1.62, 0.215), (1.90, 0.150)):
        v.append(P(x, s, body_z(s, x, False) + 0.012))
    faces = [(0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 6), (2, 6, 3)]
    e = Mesh("Mat_Sensor_Glass")
    e.v = v + [(-p[0], p[1], p[2]) for p in v]
    for f in faces:
        e.face(f)
        e.face(tuple(k + len(v) for k in reversed(f)))
    for i in range(len(e.f)):
        if face_normal(e, i)[2] > 0:
            e.f[i] = tuple(reversed(e.f[i]))
    e.smooth_angle = 1.0
    static("EOTS_Window", "Exterior", e, keep_normals=True)
    edges = [mk.polytube([e.v[a], e.v[b]], 0.0045, 6, "Mat_Paint_Plain") for a, b in
             ((0, 1), (1, 2), (2, 3), (1, 5), (1, 5 + len(v)), (2, 5), (2, 5 + len(v)), (0, 4), (4, 5), (5, 6), (6, 3),
              (0, 4 + len(v)), (4 + len(v), 5 + len(v)), (5 + len(v), 6 + len(v)), (6 + len(v), 3))]
    static("EOTS_Frame", "Exterior", merge(edges))
    # small infrared cameras around the airframe [nose photograph: ahead of the canopy and on the sides]
    cams = [mk.box(P(0.13, 1.80, body_z(1.80, 0.13) - 0.009), (0.09, 0.11, 0.03), "Mat_Sensor_Glass")]
    static("DAS_Window", "Exterior", merge(cams))
    # arrester hook housing under the engine [side view]
    rows = []
    for s, k in ((10.72, 0.03), (10.85, 0.30), (11.05, 0.72), (11.25, 0.94), (11.44, 1.0), (11.70, 0.96), (12.0, 0.84), (12.3, 0.66), (12.6, 0.44), (12.85, 0.05)):
        zb = pchip(s, ZB_A)
        hw = 0.20 + 0.16 * k
        rows.append([(hw * math.cos(math.pi * i / 12) * (1 - 0.18 * math.sin(math.pi * i / 12)), -s,
                      zb + 0.05 - (0.05 + 0.235 * k) * max(math.sin(math.pi * i / 12), 0.0) ** 0.55) for i in range(13)])
    hk = outward(mk.loft(rows, None, cap_start=True, cap_end=True))
    hk.smooth_angle = 40.0
    static("Hook_Housing", "Exterior", skin(hk))
    # gun fairing on the left shoulder only [rollout photograph]; the muzzle door is closed
    static("Gun_Fairing", "Exterior", skin(blister(6.35, 8.75, -1.28, 0.19, 0.085, peak=0.45)))
    MUST["gun"] = (-1.28, -6.45, body_z(6.45, -1.28) + 0.03)
    up = blister(9.05, 10.05, 1.22, 0.085, 0.055, peak=0.25)  # [top view: one on either side]
    static("Upper_Blister_R", "Exterior", skin(up.copy()))
    static("Upper_Blister_L", "Exterior", skin(up.mirrored_x()))
    # flush air-data ports on the nose sides [side view 2.67 m aft, tone of the photographs]
    pr = []
    for sx in (-1, 1):
        for s, z in ((1.42, 0.16), (1.42, -0.22)):
            pr.append(mk.tube((sx * (body_x(s, z) - 0.01), -s, z), (sx * (body_x(s, z) + 0.002), -s, z), 0.014, 12, "Mat_Steel_Dark"))
    static("Air_Data_Ports", "Exterior", merge(pr))
    MUST["pitot"] = (body_x(1.42, 0.16), -1.42, 0.16)
    # formation strips: fin, intake side, wing [photographs, three-view]
    st = []
    fin_x, fin_le, fin_te, cant = MUST["fin"]
    for sx in (-1, 1):
        q = []
        for s, z in ((12.18, 0.93), (12.235, 0.90), (12.80, 1.50), (12.745, 1.53)):
            le, te = fin_le(z), fin_te(z)
            h = 0.047 * _yt((s - le) / (te - le)) * (te - le) + 0.004
            q.append((sx * (fin_x(z) + h * math.cos(cant)), -s, z - h * math.sin(cant)))
        st.append(mk.quad(*(q if sx > 0 else reversed(q)), "Mat_Formation"))
        for s0, s1 in ((5.05, 5.35), (5.50, 5.85)):
            z = -0.085
            q = [(sx * (cowl_x(s, zz) + 0.005), -s, zz) for s, zz in ((s0, z - 0.02), (s1, z - 0.02), (s1, z + 0.02), (s0, z + 0.02))]
            st.append(mk.quad(*(q if sx > 0 else reversed(q)), "Mat_Formation"))
        q = [(sx * x, -s, wing_z(x, s, True) + 0.004) for x, s in ((2.98, 9.42), (3.02, 9.47), (3.68, 9.93), (3.64, 9.88))]
        st.append(mk.quad(*(q if sx < 0 else reversed(q)), "Mat_Formation"))
    for m in st:  # each strip faces away from the body
        n = face_normal(m, 0)
        c = m.v[0]
        out = (math.copysign(1.0, c[0]), 0.0, 0.0) if abs(n[0]) > 0.5 else (0.0, 0.0, 1.0)
        if mk.vdot(n, out) < 0:
            m.f[0] = tuple(reversed(m.f[0]))
    static("Formation_Lights", "Exterior", merge(st), keep_normals=True, lod=False)


def cowl_x(s, z):
    """Outer half width of the cowl at the true station s."""
    best, last = 0.0, None
    for u in stations(LIP_S, JOIN_S, 0.02):
        r = cowl_ring(u)
        for p, q in zip(r, r[1:]):
            if min(p[2], q[2]) <= z <= max(p[2], q[2]) and abs(q[2] - p[2]) > 1e-9:
                t = (z - p[2]) / (q[2] - p[2])
                if p[0] > 1.2 and abs(lerp(-p[1], -q[1], t) - s) < 0.03:
                    best = max(best, lerp(p[0], q[0], t))
    return best


def build_points():
    point("Pt_Eye", EYE)
    point("Pt_Head_Pivot", (EYE[0], EYE[1] - 0.09, EYE[2] - 0.10))
    point("Pt_Thrust_1", (0.0, -NOZ_S[2], ENG_Z))
    point("Pt_Exhaust_1", (0.0, -NOZ_S[2] - 0.02, ENG_Z))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Gun", MUST["gun"])
    point("Pt_Landing_Light", (0.0, -3.95, -0.70))
    point("Pt_Cam_Chase", (0.0, -31.0, 5.0))
    point("Pt_Cam_Tail", (0.0, -16.6, 3.6))
    point("Pt_Cam_Wing_R", (6.6, -4.4, 1.6))
    point("Pt_Cam_Wing_L", (-6.6, -4.4, 1.6))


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
    """Empty mass 13 290 kg and internal fuel 8278 kg are published; the split of the empty mass is
    ASSUMED (README "Mass budget"). The stations put the centre of mass near 34 % of the chord."""
    B = MASS_BUDGET
    wing = [f"{n}_{s}" for s in "LR" for n in ("Wing",)] + [f"{n}_{s}_Mesh" for s in "LR" for n in ("Flaperon", "LEF")]
    B.append(dict(part="powerplant_f135_with_accessories", kg=2450.0, cg=(0.0, -11.30, ENG_Z), size=(1.2, 5.3, 1.2)))
    B.append(dict(part="wing_with_flaps", kg=1900.0, nodes=wing))
    B.append(dict(part="fuselage_structure", kg=3500.0, cg=(0.0, -8.90, 0.05), size=(2.6, 12.0, 1.7)))
    B.append(dict(part="tailplane", kg=420.0, nodes=["Stab_H_L_Mesh", "Stab_H_R_Mesh"]))
    B.append(dict(part="fins_and_rudders", kg=400.0, nodes=["Stab_V_L", "Stab_V_R", "Rudder_L_Mesh", "Rudder_R_Mesh"]))
    B.append(dict(part="main_gear", kg=720.0, nodes=["Gear_Main_L_Mesh", "Gear_Main_R_Mesh", "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh"]))
    B.append(dict(part="nose_gear", kg=180.0, nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"], centreline=True))
    B.append(dict(part="canopy_seat_cockpit", kg=420.0, cg=(0.0, -3.35, 0.50), size=(1.0, 2.6, 1.3)))
    B.append(dict(part="radar_sensors_avionics_nose", kg=700.0, cg=(0.0, -1.60, -0.02), size=(0.9, 2.2, 0.8)))
    B.append(dict(part="gun_gau22_installation", kg=230.0, cg=(0.0, -7.40, 0.25), size=(0.4, 2.3, 0.4)))
    B.append(dict(part="systems_electric_actuation_thermal_fuel", kg=2370.0, cg=(0.0, -9.00, -0.05), size=(2.4, 7.0, 1.1)))
    MUST["empty_parts"] = len(B)
    B.append(dict(part="pilot_equipped", kg=110.0, cg=(0.0, -3.45, 0.62), size=(0.5, 0.8, 1.2)))
    B.append(dict(part="fuel_internal", kg=FUEL_KG, cg=(0.0, -9.55, 0.28), size=(4.4, 5.4, 0.8)))

    C = COLLIDERS
    C.append(dict(name="COL_Fuselage_box", shape="box", nodes=["Fuselage"]))
    for s in "RL":
        C.append(dict(name=f"COL_Wing_{s}_box", shape="box", nodes=[f"Wing_{s}", f"Flaperon_{s}_Mesh", f"LEF_{s}_Mesh"]))
        C.append(dict(name=f"COL_StabH_{s}_box", shape="box", nodes=[f"Stab_H_{s}_Mesh"]))
        C.append(dict(name=f"COL_StabV_{s}_box", shape="box", nodes=[f"Stab_V_{s}", f"Rudder_{s}_Mesh"]))
        C.append(dict(name=f"COL_Gear_{s}_box", shape="box", nodes=[f"Gear_Main_{s}_Mesh", f"Wheel_Main_{s}_Mesh"]))
    C.append(dict(name="COL_Gear_Nose_box", shape="box", nodes=["Gear_Nose_Mesh", "Nose_Steer_Mesh", "Wheel_Nose_Mesh"]))
