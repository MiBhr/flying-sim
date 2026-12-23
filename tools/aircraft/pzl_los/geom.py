"""PZL.37B Łoś 72.114 "M": registries, helpers, wing and tail; build() calls the rest.

Everything is in the AUTHORING DATUM frame:
    +X right wing (starboard), +Y nose, +Z up, metres;
    Y = 0 at the tip of the nose, Z = 0 on the axis of the rear fuselage and tailplane, X = 0 on the centreline.
    A station s (metres aft of the datum) is y = -s.
build.py later moves everything to the centre of mass. The measurements are in plan_data.py; the fuselage is in
geom_body.py, engines and undercarriage in geom_power.py, the crew stations in cockpit.py and cabin.py.
"""

import math

import plan_data as P
from lib import meshkit as mk
from lib.meshkit import Mesh, interp, lerp, merge

AIRCRAFT_ID = "pzl_los"
AIRCRAFT_NAME = 'PZL.37B Łoś 72.114 "M", 17. Eskadra Bombowa'
SCHEMA = 1
IDENT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
HINGE_GAP = 0.008
HALF = P.HALF

MUST = {}  # numbers that other modules read back
NODES = {}  # name -> dict(parent, kind, origin, axes, mesh, extras, lod, mods, hidden)
MASS_BUDGET = []  # dict(part, kg, nodes=[...]) or dict(part, kg, cg=(..), size=(..))
CONTROLS = []  # flight-control descriptions for extras.fsim.controls
COLLIDERS = []  # dict(name, shape, nodes=[...])


# ----------------------------------------------------------------------------------------------
# Registries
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


def child_mesh(name, pivot_name, mesh, **kw):
    """A further mesh moving with a pivot, in the pivot's _Mesh frame."""
    n = NODES[pivot_name + "_Mesh"]
    return node(name, pivot_name, "mesh", origin=n["origin"], axes=n["axes"], mesh=mesh, **kw)


def point(name, origin, parent="Aircraft", axes=IDENT, extras=None):
    return node(name, parent, origin=origin, axes=axes, extras=extras)


def control(axis, lo, hi, kind, positive, unit="deg", rest=0.0, **more):
    return {"control": {"axis": axis, "unit": unit, "min": lo, "max": hi, "rest": rest, "kind": kind,
                        "positive": positive, **more}}


SPIN = {"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}}


def both(fn):
    """fn(side name, sign) for the starboard and the port side."""
    for side, sx in (("R", 1.0), ("L", -1.0)):
        fn(side, sx)


def sided(m, sx):
    return m if sx > 0 else m.mirrored_x()


def hinge_frame(h, t):
    """Frame whose local X is the hinge axis h; t points to the trailing edge.

    Positive rotation about local X moves the trailing edge towards h x t.
    """
    x = mk.vnorm(h)
    y = mk.vnorm(mk.vsub(mk.vmul(t, -1.0), mk.vmul(x, mk.vdot(mk.vmul(t, -1.0), x))))
    z = mk.vcross(x, y)
    return (x, y, z)


def door_frame(h, t):
    """Hinge frame for a door whose free edge points along t: positive rotation swings it down."""
    if mk.vcross(h, t)[2] > 0:
        h = mk.vmul(h, -1.0)
    return hinge_frame(h, t)


def stations(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * k / n for k in range(n + 1)]


def curve(table):
    """Monotone cubic (Fritsch-Carlson) through [(x, y)]; constant outside the table."""
    n = len(table)
    h = [table[i + 1][0] - table[i][0] for i in range(n - 1)]
    d = [(table[i + 1][1] - table[i][1]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else
                  3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
                  for i in range(1, n - 1)] + [d[-1]]

    def at(x):
        if x <= table[0][0]:
            return table[0][1]
        if x >= table[-1][0]:
            return table[-1][1]
        i = next(k for k in range(n - 1) if x <= table[k + 1][0])
        t = (x - table[i][0]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * table[i][1] + t * (1 - t) ** 2 * h[i] * m[i]
                + t * t * (3 - 2 * t) * table[i + 1][1] + t * t * (t - 1) * h[i] * m[i + 1])
    return at


# ----------------------------------------------------------------------------------------------
# Cutting openings into a skin
# ----------------------------------------------------------------------------------------------
def face_info(m, i):
    """Centroid and unit normal (Newell) of face i."""
    pts = [m.v[k] for k in m.f[i]]
    c = tuple(sum(p[a] for p in pts) / len(pts) for a in range(3))
    nx = ny = nz = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        nx += (p[1] - q[1]) * (p[2] + q[2])
        ny += (p[2] - q[2]) * (p[0] + q[0])
        nz += (p[0] - q[0]) * (p[1] + q[1])
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return c, (nx / ln, ny / ln, nz / ln)


def paint(m, fn):
    """Per-face material from fn(centroid, normal); the mesh must be wound outwards."""
    for i in range(len(m.f)):
        m.fm[i] = fn(*face_info(m, i))
    return m


def subset(m, keep):
    """New mesh with the faces whose index is in keep (unused vertices dropped)."""
    out = Mesh(m.mat)
    out.smooth_angle, out.uv_axis = m.smooth_angle, m.uv_axis
    remap = {}
    for i in sorted(keep):
        idx = []
        for k in m.f[i]:
            if k not in remap:
                remap[k] = len(out.v)
                out.v.append(m.v[k])
            idx.append(remap[k])
        out.face(idx, m.fm[i], m.fuv[i])
    return out


def prism(outline, axis):
    """Planes (point, inward normal) of the prism over a convex outline, seen along x, y or z.

    axis "x": outline of (s, z); "y": (x, z); "z": (x, s)."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    pts = outline if area > 0 else outline[::-1]
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = (a[1] - b[1], b[0] - a[0])  # to the left of a -> b: inwards
        ln = math.hypot(*n)
        n = (n[0] / ln, n[1] / ln)
        if axis == "x":
            out.append(((0.0, -a[0], a[1]), (0.0, -n[0], n[1])))
        elif axis == "y":
            out.append(((a[0], 0.0, a[1]), (n[0], 0.0, n[1])))
        else:
            out.append(((a[0], -a[1], 0.0), (n[0], -n[1], 0.0)))
    return out


def rounded(x0, y0, x1, y1, r, n=3):
    """Rectangle with rounded corners as a convex outline."""
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def ring_outline(cx, cy, r, n=20):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def cut(m, planes, tag, sel=lambda c, n: True):
    """Splits the faces of m along the convex region bounded by planes and tags those inside.

    The tag goes to Mesh.fm. Neighbouring faces get the new vertices too, so the skin stays closed.
    `sel(centroid, normal)` limits the cut, for example to one side."""
    eps = 1e-6
    split = {}

    def mid(i, j, di, dj):
        key = (min(i, j), max(i, j))
        if key not in split:
            split[key] = len(m.v)
            m.v.append(mk.vlerp(m.v[i], m.v[j], di / (di - dj)))
        return split[key]

    def dist(k, pl):
        return mk.vdot(mk.vsub(m.v[k], pl[0]), pl[1])

    cand, rest = [], []
    for i in range(len(m.f)):
        c, n = face_info(m, i)
        outside = any(all(dist(k, pl) < eps for k in m.f[i]) for pl in planes)
        (rest if outside or not sel(c, n) else cand).append((m.f[i], m.fm[i]))
    for pl in planes:
        nxt = []
        for f, mat in cand:
            d = [dist(k, pl) for k in f]
            if all(x > -eps for x in d):
                nxt.append((f, mat))
                continue
            if all(x < eps for x in d):
                rest.append((f, mat))
                continue
            ins, out = [], []
            for a in range(len(f)):
                b = (a + 1) % len(f)
                if d[a] > -eps:
                    ins.append(f[a])
                if d[a] < eps:
                    out.append(f[a])
                if (d[a] > eps and d[b] < -eps) or (d[a] < -eps and d[b] > eps):
                    k = mid(f[a], f[b], d[a], d[b])
                    ins.append(k)
                    out.append(k)
            if len(out) > 2:
                rest.append((tuple(out), mat))
            if len(ins) > 2:
                nxt.append((tuple(ins), mat))
        cand = nxt

    def chain(i, j):
        k = split.get((min(i, j), max(i, j)))
        return [i] if k is None else chain(i, k) + chain(k, j)

    faces = rest + [(f, tag) for f, _ in cand]
    m.f = [tuple(k for a in range(len(f)) for k in chain(f[a], f[(a + 1) % len(f)])) for f, _ in faces]
    m.fm = [t for _, t in faces]
    m.fuv = [None] * len(m.f)
    if not cand:
        raise ValueError(f"cut {tag}: nothing inside the region")
    return m


def take(m, tag):
    """The faces with a tag, as their own mesh, and those left."""
    tags = tag if isinstance(tag, (set, tuple, list)) else (tag,)
    a = subset(m, [i for i, t in enumerate(m.fm) if t in tags])
    b = subset(m, [i for i, t in enumerate(m.fm) if t not in tags])
    return a, b


def ribbon(path, normals, width, thick, mat):
    """Flat strip along a path lying on a surface with the given normals: glazing bars, straps."""
    rings = []
    for i, (p, n) in enumerate(zip(path, normals)):
        t = mk.vsub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)])
        n = mk.vnorm(n)
        side = mk.vnorm(mk.vcross(t, n))
        a, b = mk.vmul(side, width / 2), mk.vmul(n, thick)
        rings.append([mk.vsub(p, a), mk.vadd(p, a), mk.vadd(mk.vadd(p, a), b), mk.vadd(mk.vsub(p, a), b)])
    m = mk.loft(rings, mat, cap_start=True, cap_end=True)
    m.smooth_angle = 30.0
    return m


# ----------------------------------------------------------------------------------------------
# Wing: aerofoil No. 743 (JD-12/P.37), greatest thickness at 40 % of the chord
# ----------------------------------------------------------------------------------------------
def _profile(m=0.40, d1=0.315):
    """Half thickness of a section whose greatest thickness (1) lies at m: a round-nosed curve in front of it,
    a cubic with a closed trailing edge behind (the modified four-digit construction of Stack and von Doenhoff,
    NACA Report 492). The coordinates of No. 743 were not found; thickness, its place and the share above and
    below the chord line are the published ones."""
    r1 = (1 - m) ** 2 / (2 * d1 * (1 - m) - 0.6)
    a0 = 0.2969
    a = (a0, 0.3 / m - 15 / 8 * a0 / math.sqrt(m) - m / (10 * r1), -0.3 / m ** 2 + 5 / 4 * a0 / m ** 1.5 + 1 / (5 * r1),
         0.1 / m ** 3 - 0.375 * a0 / m ** 2.5 - 1 / (10 * r1 * m))
    d2 = (0.3 - 2 * (1 - m) * d1) / (1 - m) ** 2
    d3 = (-0.2 + (1 - m) * d1) / (1 - m) ** 3

    def at(c):
        c = min(max(c, 0.0), 1.0)
        if c < m:
            return 10 * (a[0] * math.sqrt(c) + a[1] * c + a[2] * c * c + a[3] * c ** 3)
        q = 1.0 - c
        return 10 * (d1 * q + d2 * q * q + d3 * q ** 3)
    return at


_shape = _profile()


def _yt4(c):
    """NACA four-digit half thickness, greatest value 0.5; closed trailing edge (tail surfaces)."""
    c = min(max(c, 0.0), 1.0)
    return 5 * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3 - 0.1036 * c ** 4)


def _camber(c):
    p = P.CAMBER_AT
    h = P.UPPER - P.TC_ROOT / 2
    return h * (2 * p * c - c * c) / p ** 2 if c < p else h * (1 - 2 * p + 2 * p * c - c * c) / (1 - p) ** 2


def _tip_k(x, x0, power, root):
    u = min(max(abs(x) - x0, 0.0) / (HALF - x0), 1.0)
    return max(1.0 - u ** power, 0.0) ** root


def _tip_u(x):
    """0 at the joint of the wing tip, 1 at its end: the section closes like sqrt(1 - u^2)."""
    return min(max(abs(x) - P.TIP_LE_X0, 0.0) / (HALF - P.TIP_LE_X0), 1.0)


def wing_le(x):
    s = P.LE0 + P.LE_SLOPE * max(abs(x) - P.CENTRE_X, 0.0)
    return P.TIP_S - (P.TIP_S - s) * _tip_k(x, P.TIP_LE_X0, 2.3, 0.52)


def wing_te_straight(x):
    s = P.TE2 - P.TE_SLOPE * (abs(x) - P.FILLET[-1][0])
    return P.TIP_S + (s - P.TIP_S) * _tip_k(x, P.TIP_TE_X0, 2.4, 0.43)


_fillet = curve([(x, s - (P.TE2 - P.TE_SLOPE * (x - P.FILLET[-1][0]))) for x, s in P.FILLET])


def wing_te(x):
    """Trailing edge with the fillet that runs into the fuselage."""
    return wing_te_straight(x) + (_fillet(abs(x)) if abs(x) < P.FILLET[-1][0] else 0.0)


def wing_le_te(x):
    return wing_le(x), wing_te(x)


def wing_tc(x):
    return lerp(P.TC_ROOT, P.TC_TIP, min(abs(x) / HALF, 1.0))


def wing_z0(x):
    """Height of the leading edge."""
    return P.WING_Z0 + max(abs(x) - P.JOINT_X, 0.0) * math.tan(math.radians(P.DIHEDRAL))


FILLET_FROM = 0.55


def wing_pt(x, c, upper, dz=0.0):
    """Point of the wing at span x, part c of the chord (0 = leading edge), upper or lower surface."""
    le, te = wing_le_te(x)
    ref = wing_te_straight(x) - le
    ds = c * (te - le)
    f, lift = c, 0.0
    if te - le > ref + 1e-6:  # the fillet stretches the rear of the section and lifts its end (section F-F)
        full = (te - le) / ref
        q = ds / ref
        if q > FILLET_FROM:
            w = (q - FILLET_FROM) / (full - FILLET_FROM)
            f, lift = FILLET_FROM + w * (1 - FILLET_FROM), 0.09 * (te - le - ref) * w * w
        else:
            f = q
    # the straight wing's chord sets the thickness; the rounded tip closes it with the outline
    solid = P.TE2 - P.TE_SLOPE * (abs(x) - P.FILLET[-1][0]) - (P.LE0 + P.LE_SLOPE * max(abs(x) - P.CENTRE_X, 0.0))
    k = math.sqrt(max(1.0 - _tip_u(x) ** 2, 0.0))
    t = wing_tc(x) * 0.5 * _shape(f) * solid * k
    zc = _camber(f) * solid * k + (t if upper else -t) + lift
    a = math.radians(P.INCIDENCE)
    drop = (le - (P.LE0 + P.LE_SLOPE * max(abs(x) - P.CENTRE_X, 0.0)))  # the tip lies on the wing's chord plane
    return (x, -(le + ds * math.cos(a) + zc * math.sin(a)), wing_z0(x) + zc * math.cos(a) - (ds + drop) * math.sin(a) + dz)


def c_at(x, s):
    le, te = wing_le_te(x)
    return (s - le) / max(te - le, 1e-6)


def wing_surface_z(x, s, upper, dz=0.0):
    return wing_pt(x, min(max(c_at(x, s), 0.0), 1.0), upper, dz)[2]


def chord_line_z(x, s):
    return (wing_surface_z(x, s, True) + wing_surface_z(x, s, False)) / 2


def _cos(a, b, n):
    return [a + (b - a) * (1 - math.cos(math.pi * k / (n - 1))) / 2 for k in range(n)]


def flap_hinge_s(x):
    return interp(abs(x), P.FLAP_HINGE)


def flap_te_s(x):
    return P.FLAP_IN_TE if abs(x) <= P.FLAP_IN_X[1] else wing_te(x) - 0.006


def aileron_hinge_s(x):
    (x0, s0), (x1, s1) = P.AILERON_HINGE
    return s0 + (s1 - s0) * (abs(x) - x0) / (x1 - x0)


SLAT_LOW = 0.030  # the slat wraps round the leading edge to this part of the chord below
E = 1e-4


def slat_c(x):
    x = min(abs(x), P.SLAT_OUT[1])  # beyond them the same part of the chord
    le, te = wing_le_te(x)
    return interp(x, P.SLAT_C) / (te - le)


def _slat_path(x):
    """The nose of the section from below the leading edge round to the slat's rear edge above."""
    hi = slat_c(x)
    low = [wing_pt(x, c, False) for c in _cos(0.0, SLAT_LOW, 7)[::-1]]
    return low + [wing_pt(x, hi * (k / 12) ** 1.8, True) for k in range(1, 13)]


def _under_slat(x, n, gap):
    """The wing's own nose under the slat: a rounded edge set back from the leading edge."""
    a, b = wing_pt(x, SLAT_LOW, False), wing_pt(x, slat_c(x), True)
    c = wing_pt(x, 0.012, True)
    c = (x, c[1] - 0.030, c[2] + 0.010)
    out = []
    for k in range(n):
        t = k / (n - 1)
        w = 4 * t * (1 - t) * gap
        out.append((x, lerp(lerp(a[1], c[1], t), lerp(c[1], b[1], t), t) - w, lerp(lerp(a[2], c[2], t), lerp(c[2], b[2], t), t) - w))
    return out


def _wing_ring(x, slat, flap, aileron):
    """Section of the wing: every ring has the same points at the same places, whatever is cut out of it."""
    nose = _under_slat(x, 19, 0.004) if slat else _slat_path(x)
    c1 = c_at(x, aileron_hinge_s(x)) - HINGE_GAP / 2 / (wing_te(x) - wing_le(x)) if aileron else 1.0
    up = [wing_pt(x, min(c, c1), True) for c in _cos(slat_c(x), 1.0, 24)[1:]]
    ch = min(c_at(x, flap_hinge_s(x)), 0.97)
    cf = min(max(c_at(x, flap_te_s(x)), ch + 0.01), 1.0 - 2 * E)
    low = []
    for c in _cos(SLAT_LOW, ch, 18)[1:] + [ch + E] + [lerp(ch, cf, k / 5) for k in range(1, 5)] + [cf, cf + E, lerp(cf, 1.0, 0.5)]:
        p = wing_pt(x, min(c, c1), False)
        if flap and ch < c <= cf:  # the upper skin stays above an open split flap
            q = wing_pt(x, c, True)
            p = (x, p[1], max(p[2], q[2] - 0.010 - 0.35 * max(q[2] - p[2], 0.0) * (1 - (c - ch) / (cf - ch))))
        low.append(p)
    return nose + up + low[::-1]


def section_ring(pt, x, c0, c1, n=18, nose=0.0):
    """Closed section between two chord parts; nose > 0 rounds the front of a control surface."""
    cs = _cos(c0, c1, n)
    ring = [pt(x, c, True) for c in cs] + [pt(x, c, False) for c in reversed(cs)]
    a, b = ring[-1], ring[0]
    for k in range(1, 5):  # from the lower front corner round to the upper one
        t = math.pi * k / 5
        p = mk.vlerp(a, b, (1 - math.cos(t)) / 2)
        ring.append((p[0], p[1] + nose * mk.vlen(mk.vsub(b, a)) * math.sin(t), p[2]))
    return ring


def _lofted(rings, start=True, end=True, axis=2):
    m = mk.weld(mk.loft(rings, "Mat_Skin", cap_start=start, cap_end=end), 1e-6)
    m.smooth_angle, m.uv_axis = 40.0, axis
    return m


def _between(xs, a, b):
    return [x for x in xs if a + 0.03 < x < b - 0.03]


def build_wing():
    g = HINGE_GAP / 2
    slats, flaps = (P.SLAT_IN, P.SLAT_OUT), (P.FLAP_IN_X, P.FLAP_OUT_X)
    edges = sorted({*(x for r in (*slats, *flaps) for x in r), *P.AILERON_X})
    root = 0.42

    def ring(x, probe):
        inside = lambda r: r[0] < probe < r[1]
        return _wing_ring(x, any(map(inside, slats)), any(map(inside, flaps)), inside(P.AILERON_X))
    marks = [root, *edges]
    rings = []
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        lo, hi = a + (g if i else 0.0), b - g
        step = 0.13 if a < 1.8 else 0.30
        for x in [lo, *_between(stations(a, b, step) + ([P.JOINT_X - 0.02, P.JOINT_X + 0.02] if a < P.JOINT_X < b else []), a, b), hi]:
            rings.append((x, ring(x, (a + b) / 2)))
    rings.sort(key=lambda r: r[0])
    x0 = P.AILERON_X[1]
    tip = [x0 + (HALF - x0) * math.sin(math.radians(a)) for a in (2, 14, 27, 39, 50, 60, 68, 75, 81, 85.5, 88.5, 90)]
    w = _lofted([r for _, r in rings] + [_wing_ring(x, False, False, False) for x in tip], end=False)
    low = lambda c, n: n[2] < -0.3 and c[2] < chord_line_z(c[0], -c[1])
    cells = []
    for i, (a, b) in enumerate(P.WING_CELLS):
        for k, (p, q) in enumerate(((a, (a + b) / 2), ((a + b) / 2, b))):
            tag = f"cell{i + 1}{'ab'[k]}"
            cut(w, prism([(p, P.BOMB_S[0]), (q, P.BOMB_S[0]), (q, P.BOMB_S[1]), (p, P.BOMB_S[1])], "z"), tag, low)
            cells.append((tag, f"{i + 1}{'ab'[k]}", p if k == 0 else q, k == 0))
    r = P.WHEEL_R + 0.06  # room for the wheels in the wing, hidden by the nacelle
    cut(w, prism([(P.GEAR_X - 0.40, P.REAR_DOOR[0] + 0.02), (P.GEAR_X + 0.40, P.REAR_DOOR[0] + 0.02), (P.GEAR_X + 0.40, P.REAR_DOOR[1] - 0.02),
                  (P.GEAR_X - 0.40, P.REAR_DOOR[1] - 0.02)], "z"), "well", low)
    del r
    doors = {}
    for tag, key, hinge_x, first in cells:
        doors[key], w = take(w, tag)
        doors[key] = (doors[key], hinge_x, first)
    _, w = take(w, "well")
    both(lambda side, sx: static(f"Wing_{side}", "Exterior", sided(w, sx)))
    _wing_doors(doors)

    aft = (0.0, -1.0, 0.0)

    def hinged(name, kind, line, up, lo, hi, mesh, x0, x1):
        """A control turning about the line of span x0 to x1: `line(x)` its station, up = -1 on the lower skin."""
        ha, hb = (_hinge_at(x, line(x), up) for x in (x0, x1))

        def make(side, sx):
            a, b = ((sx * h[0], h[1], h[2]) for h in (ha, hb))
            d = mk.vsub(b, a) if sx > 0 else mk.vsub(a, b)
            n = f"{name}_{side}"
            pivot(n, "Exterior", a, sided(mesh, sx), hinge_axes=hinge_frame(d, aft))
            CONTROLS.append(dict(node=n, kind=kind, surface=f"Wing_{side}", positive="trailing_edge_down", min_deg=lo, max_deg=hi,
                                 hinge=(a, b), command_sign=-1.0 if kind == "aileron" and sx < 0 else 1.0))
        both(make)

    def flap(name, x0, x1):
        """Split flap: the lower skin behind the hinge with a thin wedge of structure over it."""
        rows = []
        xs = [x0 + g, *_between(sorted([*stations(x0, x1, 0.30), P.JOINT_X]), x0, x1), x1 - g]
        for x in xs:
            ch, cf = c_at(x, flap_hinge_s(x)) + 0.002, c_at(x, flap_te_s(x)) - 0.002
            cs = [lerp(ch, cf, k / 6) for k in range(7)]
            low = [wing_pt(x, c, False) for c in cs]
            top = []
            for k, c in enumerate(cs):
                q = wing_pt(x, c, True)
                room = max(q[2] - low[k][2] - 0.016, 0.003)
                top.append((x, low[k][1], low[k][2] + min(0.045 * math.sin(math.pi * min(0.12 + 0.88 * k / 6, 1.0)) + 0.004, room)))
            rows.append(low + top[::-1])
        return _lofted(rows)

    def fixed_tab(m):
        """Bent by hand on the ground: a strip behind the trailing edge [plan]."""
        x0, x1 = P.AILERON_TAB_X
        p = [wing_pt(x, 1.0, True) for x in (x0 + 0.02, x1)]
        r = [[mk.vadd(q, d) for d in ((0, 0.012, -0.002), (0, 0.012, 0.002), (0, -0.030, 0.001), (0, -0.030, -0.001))] for q in p]
        return m.add(mk.loft(r, "Mat_Skin", cap_start=True, cap_end=True))
    hinged("Flap_Inner", "flap", flap_hinge_s, -1.0, 0.0, 60.0, flap("in", *P.FLAP_IN_X), *P.FLAP_IN_X)
    hinged("Flap_Outer", "flap", flap_hinge_s, -1.0, 0.0, 60.0, flap("out", *P.FLAP_OUT_X), *P.FLAP_OUT_X)
    ax = [P.AILERON_X[0] + g, *_between(stations(*P.AILERON_X, 0.22), *P.AILERON_X), P.AILERON_X[1] - g]
    am = _lofted([section_ring(wing_pt, x, c_at(x, aileron_hinge_s(x)) + g / (wing_te(x) - wing_le(x)), 1.0, 14, 0.35) for x in ax])
    hinged("Aileron", "aileron", aileron_hinge_s, 0.0, -28.0, 14.0, fixed_tab(am), *P.AILERON_X)
    _slats()
    _wing_details()


def _hinge_at(x, s, up):
    c = c_at(x, s)
    a, b = wing_pt(x, c, True), wing_pt(x, c, False)
    return (x, a[1], lerp((a[2] + b[2]) / 2, b[2], -up))


def _wing_doors(doors):
    """Two leaves under each of the four bomb cells of a wing root, hinged along the ribs."""
    s0, s1 = P.BOMB_S
    names = []
    for key in sorted(doors):
        m, hx, first = doors[key]
        m.set_mat("Mat_Skin")
        m.smooth_angle, m.uv_axis = 40.0, 2
        a, b = (wing_pt(hx, c_at(hx, s), False) for s in (s0, s1))
        k = 1.0 if first else -1.0

        def make(side, sx, a=a, b=b, m=m, key=key, k=k):
            pa, pb = ((sx * p[0], p[1], p[2]) for p in (a, b))
            pivot(f"Bomb_Door_{side}_{key}", "Exterior", pa, sided(m, sx), hinge_axes=door_frame(mk.vsub(pb, pa), (k * sx, 0.0, 0.0)),
                  mods=[("solidify", 0.004, "Mat_Interior")], extras=control("X", 0.0, 85.0, "door", "open"))
            names.append(f"Bomb_Door_{side}_{key}")
        both(make)
    MUST["wing_bomb_doors"] = names


def _slats():
    """Automatic slats in two parts a side; each slides forwards and down off the nose of the wing."""
    g = HINGE_GAP / 2
    names = []
    for name, (x0, x1) in (("Slat_Inner", P.SLAT_IN), ("Slat_Outer", P.SLAT_OUT)):
        xs = [x0 + g, *_between(stations(x0, x1, 0.30), x0, x1), x1 - g]
        m = _lofted([_slat_path(x) + _under_slat(x, 19, 0.0)[1:-1][::-1] for x in xs])
        a, b = wing_pt(x0, 0.0, True), wing_pt(x1, 0.0, True)

        def make(side, sx, a=a, b=b, m=m, name=name):
            o = mk.vlerp(a, b, 0.5)
            d = mk.vnorm(mk.vsub(b, a))
            x = (1.0, sx * d[1], sx * d[2])
            t = math.radians(-22.0)  # the tracks lead forwards and down
            pivot(f"{name}_{side}", "Exterior", (sx * o[0], o[1], o[2]), sided(m, sx),
                  hinge_axes=hinge_frame(x, (0.0, -math.cos(t), -math.sin(t))),
                  extras=control("Z", -0.085, 0.0, "slat", "retracted", "m", travel_note="automatic, moved by the air"))
            names.append(f"{name}_{side}")
        both(make)
    MUST["slats"] = names


def _wing_details():
    """Oil-cooler intakes under the centre section, lights, walkway, mass balances of the ailerons."""
    parts = []
    for x0, x1 in P.COOLER_X:  # a shallow chin intake under the leading edge, outlet slot behind it [plan, section E-E]
        mid, w = (x0 + x1) / 2, (x1 - x0) / 2
        rows = []
        for s, depth in ((P.LE0 + 0.035, 0.075), (P.LE0 + 0.02, 0.095), (P.LE0 + 0.05, 0.110), (P.LE0 + 0.16, 0.112), (P.LE0 + 0.30, 0.095), (P.LE0 + 0.43, 0.062), (P.LE0 + 0.50, 0.040)):
            row = []
            for k in range(13):
                u = -1 + 2 * k / 12
                px = mid + w * u
                row.append((px, -s, wing_surface_z(px, max(s, P.LE0 + 0.012), False) - depth * (1 - abs(u) ** 5) + 0.004))
            rows.append(row)
        parts.append(mk.loft(rows, "Mat_Skin", closed=False))
        dark = []
        for s in (P.LE0 + 0.040, P.LE0 + 0.495):
            dark.append(mk.Mesh("Mat_Black"))
            n = 13
            top = [(mid + w * (-1 + 2 * k / 12), -s, wing_surface_z(mid + w * (-1 + 2 * k / 12), s, False) + 0.004) for k in range(n)]
            d = 0.070 if s < P.LE0 + 0.1 else 0.036
            low = [(p[0], p[1], p[2] - d * (1 - abs(-1 + 2 * k / 12) ** 5)) for k, p in enumerate(top)]
            front = low + top[::-1]  # a thin plate, closed, so that both sides of the aircraft get the same one
            m = 2 * n
            dark[-1].v = front + [(p[0], p[1] - 0.003, p[2]) for p in front]
            dark[-1].face(range(m))
            dark[-1].face(range(2 * m - 1, m - 1, -1))
            for k in range(m):
                dark[-1].face((k, k + m, (k + 1) % m + m, (k + 1) % m))
        parts += dark
    det = merge(parts)
    det.smooth_angle = 50.0
    both(lambda side, sx: static(f"Oil_Cooler_{side}", "Exterior", sided(det, sx), mods=[("solidify", 0.003, "Mat_Steel_Dark")]))

    x0, x1, s0, s1 = P.WALKWAY
    static("Walkway", "Exterior", mk.sheet(lambda i, j: (lerp(x0, x1, j), -lerp(s0, s1, i), wing_surface_z(lerp(x0, x1, j), lerp(s0, s1, i), True, 0.003)),
                                           40, 3, "Mat_Walkway"), keep_normals=True)

    def lights(side, sx):
        p = wing_pt(HALF - 0.055, 0.35, True)
        static(f"Nav_Light_{side}", "Exterior", mk.sphere((sx * p[0], p[1], p[2] + 0.004), 0.030, 12, 8,
                                                          "Mat_Lamp_Green" if sx > 0 else "Mat_Lamp_Red", (0.8, 1.7, 0.8)))
    both(lights)
    balances = []  # two mass balances in the slot of each aileron [plan]
    for x in (P.AILERON_X[0] + 0.64, P.AILERON_X[1] - 0.86):
        p = _hinge_at(x, aileron_hinge_s(x), -1.0)
        balances.append(merge([mk.tube(p, mk.vadd(p, (0, 0.115, -0.055)), 0.008, 8, "Mat_Steel"),
                               mk.tube(mk.vadd(p, (-0.030, 0.12, -0.057)), mk.vadd(p, (0.030, 0.12, -0.057)), 0.017, 12, "Mat_Steel_Dark")]))
    bal = merge(balances)
    both(lambda side, sx: child_mesh(f"Aileron_{side}_Balance", f"Aileron_{side}", sided(bal, sx)))
    # flare chamber in the right wing tip: four muzzles in a small plate [description; its exact place is assumed]
    x, s = P.TIP_JOINT_X + 0.16, P.LE0 + 1.75
    z = wing_surface_z(x, s, False)
    static("Flare_Chamber", "Exterior", merge([mk.box((x, -s, z - 0.001), (0.17, 0.17, 0.006), "Mat_Steel_Dark")]
                                              + [mk.tube((x + a, -s + b, z), (x + a, -s + b, z - 0.006), 0.026, 14, "Mat_Black") for a in (-0.04, 0.04) for b in (-0.04, 0.04)]))


# ----------------------------------------------------------------------------------------------
# Tail
# ----------------------------------------------------------------------------------------------
def _line(p, x):
    (x0, s0), (x1, s1) = p
    return s0 + (s1 - s0) * (abs(x) - x0) / (x1 - x0)


STAB_TIP_S = P.st(12.33)


def _stab_k(x):
    """Rounding of the tips outside the fins."""
    return _tail_round(min(max(abs(x) - P.FIN_X, 0.0) / (P.STAB_HALF - P.FIN_X), 1.0))


def _tail_round(u):
    return math.sqrt(max(1.0 - u ** 2.1, 0.0))


def stab_le(x):
    return STAB_TIP_S - (STAB_TIP_S - _line(P.STAB_LE, x)) * _stab_k(x)


def stab_te(x):
    return STAB_TIP_S + (_line(P.STAB_TE, x) - STAB_TIP_S) * _stab_k(x)


def elev_te(x):
    """The outer corner of the elevator is cut away for the rudder."""
    x0, x1, s1 = P.ELEV_CUT
    return min(stab_te(x), lerp(stab_te(x0), s1, max(abs(x) - x0, 0.0) / (x1 - x0)))


def stab_at(x, s, upper):
    le, te = stab_le(x), stab_te(x)
    f = (s - le) / max(te - le, 1e-6)
    u = min(max(abs(x) - P.FIN_X, 0.0) / (P.STAB_HALF - P.FIN_X), 1.0)
    chord = _line(P.STAB_TE, x) - _line(P.STAB_LE, x)
    t = P.STAB_TC * _yt4(f) * chord * math.sqrt(max(1 - u * u, 0.0))
    return (x, -s, P.STAB_Z + (t if upper else -t))


_FIN_LE_D = _FIN_TE_D = None


def _dense(table):
    """Smooth outline through the measured points: resampled along its length, then read by height."""
    out = []
    n = len(table)
    for i in range(n - 1):
        p0, p1, p2, p3 = table[max(i - 1, 0)], table[i], table[i + 1], table[min(i + 2, n - 1)]
        for k in range(8):
            t = k / 8
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(table[-1])
    mono = [out[0]]
    for p in out[1:]:
        if p[0] > mono[-1][0] + 1e-6:
            mono.append(p)
    mono[-1] = table[-1]
    return mono


_FIN_LE_D, _FIN_TE_D = _dense(P.FIN_LE), _dense(P.FIN_TE)
FIN_ZMIN, FIN_ZMAX = P.FIN_LE[0][0], P.FIN_LE[-1][0]


def fin_le(z):
    return interp(z, _FIN_LE_D)


def fin_te(z):
    return interp(z, _FIN_TE_D)


def fin_pt(z, s, outer):
    """Fin section at height z; its centre plane is x = FIN_X."""
    le, te = fin_le(z), fin_te(z)
    f = (s - le) / max(te - le, 1e-6)
    top, base = P.RUD_HORN_Z, 0.0
    u = max(z - top, 0.0) / (FIN_ZMAX - top) if z > top else max(base - z, 0.0) / (base - FIN_ZMIN)
    t = lerp(P.FIN_T[0], P.FIN_T[1], min(max(z, 0.0) / P.la(1.5), 1.0)) * math.sqrt(max(1 - u * u, 0.0)) * _yt4(f)
    return (P.FIN_X + (t if outer else -t), -s, z)


def fin_x_surface(s, z):
    return fin_pt(z, min(max(s, fin_le(z)), fin_te(z)), True)[0]


def _tail_ring(pt, x, s0, s1, n=18, nose=0.0):
    return section_ring(lambda v, c, up: pt(v, lerp(s0, s1, c), up), x, 0.0, 1.0, n, nose)


def cone_s(x):
    """Station at which the half width of the tail cone has shrunk to x."""
    t = P.FUS_HW
    for (s0, w0), (s1, w1) in zip(t[::-1][1:], t[::-1]):
        if w1 <= x <= w0:
            return s1 + (s0 - s1) * (x - w1) / (w0 - w1)
    return P.STAB_HINGE


def build_tail():
    g = HINGE_GAP / 2
    h = P.STAB_HINGE
    x1 = P.ELEV_CUT[1]
    xs = [0.0, 0.10, 0.2] + stations(0.28, x1, 0.26)
    rings = [_tail_ring(stab_at, x, stab_le(x), h - g, 22) for x in xs]
    tip = [P.FIN_X + (P.STAB_HALF - P.FIN_X) * math.sin(math.radians(a)) for a in (0, 12, 25, 38, 50, 61, 70, 78, 84, 88, 90)]
    # outside the elevator the section runs on to the trailing edge: the ring at its end is there twice
    rings += [_tail_ring(stab_at, x, stab_le(x), stab_te(x), 22) for x in [x1 + g, *tip]]
    sm = _lofted(rings, end=False)
    both(lambda side, sx: static(f"Stab_H_{side}", "Exterior", sided(sm, sx)))
    t0, t1 = P.ELEV_TAB_X
    ts = P.ELEV_TAB_S

    def front(x):
        return max(h + g, cone_s(x - 0.018)) if x < 0.18 else h + g
    ex = [0.032, 0.05, 0.075, 0.10, 0.125, t0 - g, t0 + g, *_between(stations(t0, t1, 0.2), t0, t1), t1 - g, t1 + g,
          *_between(stations(t1, P.ELEV_CUT[0], 0.2), t1, P.ELEV_CUT[0]), P.ELEV_CUT[0], P.ELEV_CUT[0] + 0.12, x1 - g]
    em = _lofted([_tail_ring(stab_at, x, front(x), ts - g if t0 < x < t1 else elev_te(x), 14, 0.5 if front(x) < h + 0.02 else 0.05) for x in ex])
    tm = _lofted([_tail_ring(stab_at, x, ts + g, stab_te(x), 6, 0.3) for x in stations(t0 + g, t1 - g, 0.25)])

    def elevator(side, sx):
        a, b = (sx * t0, -h, P.STAB_Z), (sx * x1, -h, P.STAB_Z)
        fr = hinge_frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
        pivot(f"Elevator_{side}", "Exterior", a, sided(em, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Elevator_{side}", kind="elevator", surface=f"Stab_H_{side}", positive="trailing_edge_down",
                             min_deg=-25.0, max_deg=20.0, hinge=(a, b), command_sign=1.0))
        a, b = (sx * t0, -ts, P.STAB_Z), (sx * t1, -ts, P.STAB_Z)
        if sx < 0:  # the pilot's tab to port, the automatic one to starboard [detail 1]
            pivot("Trim_Elevator_L", "Elevator_L", a, sided(tm, sx), hinge_axes=fr)
            CONTROLS.append(dict(node="Trim_Elevator_L", kind="trim_tab", surface="Stab_H_L", positive="trailing_edge_down",
                                 min_deg=-15.0, max_deg=15.0, hinge=(a, b), command_sign=1.0))
        else:
            pivot("Tab_Elevator_R", "Elevator_R", a, sided(tm, sx), hinge_axes=fr,
                  extras=control("X", -15.0, 15.0, "balance_tab", "trailing_edge_down", ratio_to_elevator=-0.5))
    both(elevator)

    zh = P.RUD_HORN_Z
    rh = P.RUD_HINGE
    zr = next(z for z, s in _FIN_TE_D if s > rh + 0.05)  # below it the fin has no rudder
    n = 20
    low = [FIN_ZMIN + (zr - FIN_ZMIN) * (1 - math.cos(math.pi / 2 * k / 8)) for k in range(8)]
    fz = stations(zr, zh - 2 * g, 0.12)
    fm = _lofted([_tail_ring(fin_pt, z, fin_le(z), fin_te(z), n) for z in [*low, zr]]
                 + [_tail_ring(fin_pt, z, fin_le(z), rh - g, n) for z in [zr + 1e-3, *fz[1:]]], start=False, axis=0)
    rs, z0, z1 = P.RUD_TAB
    rz = [zr + 2 * g, zr + 0.03, zr + 0.07, *_between(stations(zr + 0.07, z0, 0.1), zr + 0.07, z0), z0 - g, z0 + g, *_between(stations(z0, z1, 0.12), z0, z1), z1 - g, z1 + g,
          *_between(stations(z1, zh, 0.1), z1, zh), zh]
    rings = [_tail_ring(fin_pt, z, rh + g, rs - g if z0 < z < z1 else fin_te(z), n, 0.5) for z in rz]
    horn = [zh + (FIN_ZMAX - zh) * math.sin(math.radians(a)) for a in (0, 12, 24, 36, 47, 57, 66, 74, 80, 85, 88.5, 90)]
    rings += [_tail_ring(fin_pt, z, fin_le(z), fin_te(z), n) for z in horn]
    rm = _lofted(rings, end=False, axis=0)
    rt = _lofted([_tail_ring(fin_pt, z, rs + g, fin_te(z), 6, 0.3) for z in stations(z0 + g, z1 - g, 0.15)], axis=0)

    def fin(side, sx):
        static(f"Stab_V_{side}", "Exterior", sided(fm, sx))
        fr = hinge_frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0))
        x = sx * P.FIN_X
        pivot(f"Rudder_{side}", "Exterior", (x, -rh, (z0 + z1) / 2), sided(rm, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Rudder_{side}", kind="rudder", surface=f"Stab_V_{side}", positive="trailing_edge_left",
                             min_deg=-20.0, max_deg=20.0, hinge=((x, -rh, zh), (x, -rh, zr + 0.03)), command_sign=1.0))
        pivot(f"Trim_Rudder_{side}", f"Rudder_{side}", (x, -rs, (z0 + z1) / 2), sided(rt, sx), hinge_axes=fr)
        CONTROLS.append(dict(node=f"Trim_Rudder_{side}", kind="rudder_tab", surface=f"Stab_V_{side}", positive="trailing_edge_left",
                             min_deg=-15.0, max_deg=15.0, hinge=((x, -rs, z1), (x, -rs, z0)), command_sign=1.0))
    both(fin)


# ----------------------------------------------------------------------------------------------
# Markings: sheets just over the skin that carry the drawings of art.py
# ----------------------------------------------------------------------------------------------
def flip(r):
    return (r[2], r[1], r[0], r[3])


def decal(name, parent, fn, rect, nu, nv, mirror=False, child=False):
    """Sheet fn(i, j) with i to the reader's right and j up; mirror makes the port copy of it."""
    m = mk.sheet(fn, nu, nv, "Mat_Markings", lambda i, j: (lerp(rect[0], rect[2], i), lerp(rect[1], rect[3], j)))
    m = m.mirrored_x() if mirror else m
    (child_mesh if child else static)(name, parent, m, keep_normals=True)


# squares of the wings: (centre x, centre station, side), read on the book plan's top and bottom views; to port and
# to starboard they stand at different places above the wing
SQUARE_UP_R = (P.la(5.52), P.st(4.86), 0.60)
SQUARE_UP_L = (P.la(8.06), P.st(4.80), 0.60)
SQUARE_LOW = (P.la(6.90), P.st(4.72), 1.10)


def build_markings():
    import geom_body as B

    uv = MUST["uv"]
    off = 0.003

    def wing_sheet(sq, upper):
        """Read from behind above the wing, from in front below it."""
        cx, cs, a = sq
        h = a / 2

        def fn(i, j):
            x = lerp(cx - h, cx + h, i)
            s = lerp(cs + h, cs - h, j) if upper else lerp(cs - h, cs + h, j)
            x = x if upper else lerp(cx + h, cx - h, i)
            return (x, -s, wing_surface_z(x, s, upper, off if upper else -off))
        return fn
    n = 14
    decal("Wing_R_Square_Upper_Markings", "Exterior", wing_sheet(SQUARE_UP_R, True), uv["square_wing"], n, n)
    decal("Wing_L_Square_Upper_Markings", "Exterior", wing_sheet(SQUARE_UP_L, True), flip(uv["square_wing"]), n, n, True)
    decal("Wing_R_Square_Lower_Markings", "Exterior", wing_sheet(SQUARE_LOW, False), uv["square_wing"], n, n)
    decal("Wing_L_Square_Lower_Markings", "Exterior", wing_sheet(SQUARE_LOW, False), flip(uv["square_wing"]), n, n, True)

    def fin_sheet(s0, s1, z0, z1):  # seen from starboard the nose is on the right
        return lambda i, j: (fin_x_surface(lerp(s1, s0, i), lerp(z0, z1, j)) + off, -lerp(s1, s0, i), lerp(z0, z1, j))

    def fin(side, sx):
        f = (lambda r: r) if sx > 0 else flip
        z = P.la(0.98)
        h = 0.225
        c = P.st(12.665)
        decal(f"Rudder_{side}_Square_Markings", f"Rudder_{side}", fin_sheet(c - h, c + h, z - h, z + h), f(uv["square_tail"]), 10, 10, sx < 0, True)
        s0, s1 = P.st(11.72), P.st(12.24)
        w = s1 - s0
        decal(f"Stab_V_{side}_Name_Markings", "Exterior", fin_sheet(s0, s1, P.la(0.93), P.la(0.93) + w * 0.476), f(uv["name"]), 8, 4, sx < 0)
        c, h = (P.st(11.90)), 0.13
        decal(f"Stab_V_{side}_Badge_Markings", "Exterior", fin_sheet(c - h, c + h, P.la(0.55), P.la(0.55) + 2 * h), f(uv["badge"]), 6, 6, sx < 0)

        def body(s0, s1, z0, z1, tilt=0.0):
            def fn(i, j):
                s, zz = lerp(s1, s0, i), lerp(z0, z1, j) + tilt * (0.5 - i) * (s1 - s0)
                p, _ = B.side_pt(s, zz, 1.0, off)
                return p
            return fn
        s0, s1 = P.st(10.02), P.st(10.02) + 0.78
        decal(f"Fuselage_{side}_Serial_Markings", "Exterior", body(s0, s1, P.la(-0.075), P.la(-0.075) + 0.17), f(uv["serial"]), 16, 4, sx < 0)
        s0 = P.st(9.02)
        decal(f"Fuselage_{side}_Letter_Markings", "Exterior", body(s0, s0 + 0.32, P.la(-0.14), P.la(-0.14) + 0.46), f(uv["letter"]), 8, 10, sx < 0)
    both(fin)


def build():
    """Fill the registries. MUST['uv'] / MUST['uv_dials'] (atlas rectangles) must be set first."""
    for k in ("uv", "uv_dials"):
        if k not in MUST:
            raise ValueError(f"geom.build: MUST['{k}'] (texture atlas rectangles) is not set")
    import cabin
    import cockpit
    import geom_body as GB
    import geom_power as GP

    node("Aircraft", None)
    for g in ("Exterior", "Cockpit", "Engine_Bay"):
        node(g, "Aircraft")
    GB.build_fuselage()
    build_wing()
    build_tail()
    build_markings()
    GP.build_power()
    GP.build_gear()
    cockpit.build_cockpit()
    cabin.build_cabin()
    build_points()
    build_budget()
    build_colliders()
    return NODES


def build_points():
    eye = MUST["eye_pilot"]
    point("Pt_Eye", eye)
    for k in ("nose", "dorsal", "ventral"):
        point(f"Pt_Eye_{k.capitalize()}", MUST[f"eye_{k}"])
    point("Pt_Head_Pivot", (eye[0], eye[1] - 0.09, eye[2] - 0.10))
    point("Pt_Pitot", MUST["pitot"])
    point("Pt_Landing_Light", MUST["landing_light"])
    point("Pt_Cam_Chase", (0.0, -31.0, 4.8))
    point("Pt_Cam_Tail", (0.0, -15.5, 2.6))
    point("Pt_Cam_Wing_R", (8.0, -2.0, 1.4))
    point("Pt_Cam_Wing_L", (-8.0, -2.0, 1.4))


def build_budget():
    """Published: empty, fuel, crew, bombs and the normal take-off mass. The weight statement of the parts was not found:
    their shares are estimates for the class [assumed], with the engines at their published mass."""
    B = MASS_BUDGET

    def add(part, kg, nodes=None, cg=None, size=None, **kw):
        d = dict(part=part, kg=kg, **kw)
        d.update(dict(nodes=nodes) if nodes else dict(cg=cg, size=size))
        B.append(d)

    def lr(*names):
        return [f"{n.replace('*', s)}" for n in names for s in ("L", "R")]
    for s, sx in (("L", -1.0), ("R", 1.0)):  # the corrugated box carries the weight: 38 % of the chord
        add(f"wing_{s}", 610.0, cg=(sx * 3.35, -4.62, -0.25), size=(7.8, 1.9, 0.34))
    add("tail_unit", 165.0, lr("Stab_H_*", "Stab_V_*", "Elevator_*_Mesh", "Rudder_*_Mesh"))
    add("fuselage", 640.0, cg=(0.0, -5.15, 0.05), size=(1.0, 11.0, 1.6))
    add("main_gear", 420.0, lr("Gear_Main_*_Mesh", "Gear_Oleo_Main_*_Mesh", "Wheel_Main_*_Mesh"))
    add("tail_skid", 22.0, ["Tail_Skid_Mesh"], centreline=True)
    add("nacelles", 210.0, lr("Nacelle_*", "Cowl_*"))
    add("engines", 2 * 460.0, lr("Engine_*"))
    add("engine_accessories", 190.0, lr("Engine_Mount_*"))
    add("propellers", 2 * 160.0, ["Prop_1_Mesh", "Prop_2_Mesh"])
    add("oil_system", 60.0, lr("Oil_Tank_*"))
    add("fuel_system", 130.0, MUST["fuel_tank_nodes"])
    add("controls_hydraulics", 175.0, cg=(0.0, -4.6, -0.1), size=(6.0, 8.0, 0.6))
    add("instruments_electrical", 125.0, cg=(0.0, -3.6, 0.1), size=(3.0, 4.0, 0.8))
    add("radio", 48.0, ["Radio_Set"], centreline=True)
    add("armament_fixed", 90.0, cg=(0.0, -5.3, 0.1), size=(0.6, 9.0, 1.0))
    add("bomb_gear", 110.0, lr("Bomb_Racks_Wing_*"))
    rest = P.EMPTY_KG - sum(b["kg"] for b in B)
    if not 50 < rest < 150:
        raise ValueError(f"mass budget: {rest:.0f} kg left over for the furnishings")
    add("furnishings", rest, cg=(0.0, -4.3, 0.0), size=(0.9, 6.5, 0.9))
    MUST["empty_parts"] = len(B)
    for who, c in MUST["crew"].items():
        add(f"crew_{who}", P.CREW_KG / 4, cg=(0.0, c[1], c[2]), size=(0.45, 0.5, 1.0))
    add("oil", P.OIL_KG, lr("Oil_Tank_*"))
    litres = 1.0 / sum((P.TANKS_L["front"], 2 * P.TANKS_L["wing"], 2 * P.TANKS_L["nacelle"]))
    add("fuel_front", P.FUEL_KG * P.TANKS_L["front"] * litres, ["Fuel_Tank_Front"], centreline=True)
    add("fuel_wing", P.FUEL_KG * 2 * P.TANKS_L["wing"] * litres, lr("Fuel_Tank_Wing_*"))
    add("fuel_nacelle", P.FUEL_KG * 2 * P.TANKS_L["nacelle"] * litres, lr("Fuel_Tank_Nacelle_*"))
    add("bombs_wing", 16 * P.BOMBS_KG / 20, lr("Bombs_Wing_*"))
    add("bombs_fuselage", 4 * P.BOMBS_KG / 20, ["Bombs_Fuselage"], centreline=True)
    # ammunition, flares, parachutes and equipment make up the published normal mass
    add("ammunition_equipment", P.NORMAL_KG - sum(b["kg"] for b in B), cg=(0.0, -5.0, 0.0), size=(0.8, 8.0, 0.8))


def build_colliders():
    def add(name, shape, *nodes):
        COLLIDERS.append(dict(name=name, shape=shape, nodes=list(nodes)))

    add("COL_Fuselage_capsule", "capsule", "Fuselage")
    for s in ("R", "L"):
        add(f"COL_Wing_{s}_box", "box", f"Wing_{s}", f"Aileron_{s}_Mesh")
    for s in ("R", "L"):
        add(f"COL_Nacelle_{s}_box", "box", f"Nacelle_{s}", f"Cowl_{s}")
    add("COL_StabH_box", "box", "Stab_H_L", "Stab_H_R", "Elevator_L_Mesh", "Elevator_R_Mesh")
    for s in ("R", "L"):
        add(f"COL_StabV_{s}_box", "box", f"Stab_V_{s}", f"Rudder_{s}_Mesh")
    add("COL_Prop_1_box", "box", "Prop_1_Mesh")
    add("COL_Prop_2_box", "box", "Prop_2_Mesh")
    for s in ("R", "L"):
        add(f"COL_Gear_{s}_box", "box", f"Gear_Main_{s}_Mesh", f"Wheel_Main_{s}_Mesh")
    add("COL_Tail_Skid_box", "box", "Tail_Skid_Mesh")
